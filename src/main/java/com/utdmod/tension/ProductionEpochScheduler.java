package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TickBudget;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Production epoch-sliced full-coverage integration scheduler.
 *
 * <p>This is the production implementation of the design validated in the
 * {@code EPOCH_SLICED_INTEGRATION} programme. It replaces the synchronous call to
 * {@link ChunkTensionData#integrateAllSubstrateStates} as the normal production path while
 * remaining numerically equivalent.
 *
 * <p>Key properties:
 * <ul>
 *   <li><b>Frozen inputs.</b> Instantaneous impulses, modal aspect exposure, endogenous
 *       ecology and local-tension bias are captured once at the logical boundary tick, so a
 *       slice running later sees the values that production would have seen on the boundary
 *       tick.</li>
 *   <li><b>Bounded slicing.</b> At most {@code budget = ceil(N / divisor)} candidates are
 *       staged per slice. With {@code divisor = 1} (default), every epoch completes in a
 *       single slice on the boundary tick — numerically identical to the synchronous path.</li>
 *   <li><b>No silent drops.</b> Logical steps that arrive while an epoch is in progress are
 *       queued in a backlog. They are never merged, skipped or slowed.</li>
 *   <li><b>Atomic publication.</b> {@link ChunkTensionData#publishEpochSnapshot} is called
 *       only after a successful commit. An aborted or partial epoch never publishes.</li>
 *   <li><b>TickBudget observability.</b> Work units and duration are recorded via
 *       {@link TickBudget} on every slice.</li>
 * </ul>
 *
 * <p>Server-thread only. Not thread-safe.
 */
public final class ProductionEpochScheduler {

    /** One logical integration step captured at its boundary. */
    private static final class PreparedStep {
        final long boundaryTick;
        final List<ChunkPos> candidates;
        final int budget;
        final Map<ChunkPos, Double> impulses;
        final Map<ChunkPos, Double> aspect;
        final Map<ChunkPos, EndogenousSource> endogenous;
        final Map<ChunkPos, Double> localTension;
        final Map<ChunkPos, Double> extentBlocks;
        IntegrationEpoch epoch;

        PreparedStep(long boundaryTick, List<ChunkPos> candidates, int budget,
                     Map<ChunkPos, Double> impulses, Map<ChunkPos, Double> aspect,
                     Map<ChunkPos, EndogenousSource> endogenous,
                     Map<ChunkPos, Double> localTension,
                     Map<ChunkPos, Double> extentBlocks) {
            this.boundaryTick = boundaryTick;
            this.candidates = candidates;
            this.budget = budget;
            this.impulses = impulses;
            this.aspect = aspect;
            this.endogenous = endogenous;
            this.localTension = localTension;
            this.extentBlocks = extentBlocks;
        }
    }

    private final ChunkTensionData data;
    private final ServerWorld world;
    private final ParameterSet parameters;

    /**
     * Slices per epoch. Budget per slice = ceil(N / divisor).
     * Default 1 = synchronous-equivalent (single full slice per epoch).
     */
    private final int divisor;

    private final Deque<PreparedStep> backlog = new ArrayDeque<>();
    private PreparedStep active;

    private long nextEpochId = 1L;
    private long committedSteps;
    private List<ChunkPos> lastCommittedCandidates = List.of();

    // ---- Observability ----
    private long lastSliceNanos;
    private long totalWorkUnits;
    private int maxWorkUnitsPerSlice;
    private long sliceInvocations;
    private long maxBacklogDepth;
    private long abortedEpochs;
    private long currentTick;

    public ProductionEpochScheduler(ChunkTensionData data, ServerWorld world, int divisor) {
        this.data = data;
        this.world = world;
        this.parameters = ParameterSet.runtime();
        this.divisor = Math.max(1, divisor);
    }

    // ---- Public lifecycle ----

    /**
     * Capture a logical integration step at its boundary tick. Never blocks.
     * Collects and freezes all inputs; enqueues to the backlog.
     * Called every 5 server ticks on the server thread.
     *
     * @return the number of candidates captured (for telemetry / logging)
     */
    public int onBoundary(long tick) {
        currentTick = tick;
        // While a Phase 10 experiment owns a chunk region, the experiment publishes those
        // epochs through the authoritative integration path. The global scheduler continues
        // to advance and integrate every chunk outside that experiment region.
        data.advanceSkeletonContributions(world, tick,
            pos -> !data.isExperimentOwned(pos));
        List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates(
            (x, z) -> world.isChunkLoaded(x, z) && !data.isExperimentOwned(x, z));
        int budget = candidates.isEmpty()
            ? 1
            : (int) Math.max(1L, (candidates.size() + (long) divisor - 1L) / divisor);
        PreparedStep step = new PreparedStep(tick, candidates, budget,
            captureImpulses(candidates), captureAspect(candidates),
            captureEndogenous(candidates), captureLocalTension(candidates),
            captureExtent(candidates));
        backlog.addLast(step);
        maxBacklogDepth = Math.max(maxBacklogDepth, backlogDepth());
        if (active == null) {
            beginNext();
        }
        return candidates.size();
    }

    /**
     * Run one bounded slice for the current tick. Records work units in {@link TickBudget}.
     * If the active epoch completes, commits and publishes atomically.
     * Returns true if an epoch was committed on this call.
     */
    public boolean runSlice(long tick) {
        currentTick = tick;
        if (active == null || active.epoch == null) {
            return false;
        }
        long start = System.nanoTime();
        int processed = active.epoch.stage(active.budget, this::computeNext);
        long nanos = System.nanoTime() - start;
        lastSliceNanos = nanos;

        sliceInvocations++;
        totalWorkUnits += processed;
        maxWorkUnitsPerSlice = Math.max(maxWorkUnitsPerSlice, processed);
        TickBudget.record(TickBudget.Subsystem.SUBSTRATE_INTEGRATION, processed);
        TickBudget.recordDuration(nanos);

        if (active.epoch.isComplete()) {
            commitActive(tick);
            return true;
        }
        return false;
    }

    /**
     * Abort any active epoch. Used on {@code SERVER_STOPPING} to prevent partially staged
     * state from persisting. The last published state is unaffected.
     */
    public void abortForShutdown() {
        if (active != null && active.epoch != null
                && active.epoch.state() == IntegrationEpoch.State.OPEN) {
            active.epoch.abort();
            abortedEpochs++;
        }
        active = null;
        backlog.clear();
    }

    // ---- Observability accessors ----

    /** Number of logical epochs fully committed since this scheduler was created. */
    public long committedSteps() { return committedSteps; }

    /**
     * Continue epoch identity after an externally published epoch (for example an
     * experiment-scoped initialization snapshot) so subsequent scheduler publications are
     * strictly newer than the externally published epoch.
     */
    public void continueAfterPublishedEpoch(long publishedEpochId) {
        if (publishedEpochId >= nextEpochId) {
            nextEpochId = publishedEpochId + 1L;
        }
    }

    /** Candidates from the most recently committed epoch. Used to drive interpretation. */
    public List<ChunkPos> lastCommittedCandidates() { return lastCommittedCandidates; }

    /** Current backlog depth (pending + active). */
    public int backlogDepth() {
        return backlog.size() + (active != null ? 1 : 0);
    }

    /** Age in ticks of the oldest pending step, or 0 if none. */
    public long oldestPendingAgeTicks() {
        PreparedStep head = active != null ? active : backlog.peekFirst();
        return head == null ? 0L : Math.max(0L, currentTick - head.boundaryTick);
    }

    public long totalWorkUnits()      { return totalWorkUnits; }
    public int  maxWorkUnitsPerSlice() { return maxWorkUnitsPerSlice; }
    public long sliceInvocations()    { return sliceInvocations; }
    public long maxBacklogDepth()     { return maxBacklogDepth; }
    public long abortedEpochs()       { return abortedEpochs; }
    public long lastSliceNanos()      { return lastSliceNanos; }

    // ---- Internal ----

    private void beginNext() {
        PreparedStep step = backlog.peekFirst();
        if (step == null) { active = null; return; }
        step.epoch = IntegrationEpoch.freeze(nextEpochId++, step.candidates,
            data.getSubstrateStatesView(), currentTick);
        active = step;
    }

    private void commitActive(long tick) {
        IntegrationEpoch epoch = active.epoch;
        List<ChunkPos> committed = new ArrayList<>(active.candidates);
        epoch.commit((pos, next) -> install(pos, next), tick);
        committedSteps++;
        lastCommittedCandidates = committed;

        // Publish the completed epoch's state atomically for downstream readers.
        if (epoch.stagedCount() > 0) {
            data.publishEpochSnapshotFromScheduler(epoch, tick);
        }

        backlog.pollFirst();
        active = null;
        if (!backlog.isEmpty()) {
            beginNext();
        }
    }

    // ---- Frozen-input capture ----

    private Map<ChunkPos, Double> captureImpulses(List<ChunkPos> candidates) {
        Map<ChunkPos, Double> map = new HashMap<>();
        for (ChunkPos pos : candidates) {
            map.put(pos, data.consumeInstantaneousImpulse(pos));
        }
        return map;
    }

    /** Extent accrual capture (D-4 fix): pending block-removal equivalents per candidate. */
    private Map<ChunkPos, Double> captureExtent(List<ChunkPos> candidates) {
        Map<ChunkPos, Double> map = new HashMap<>();
        for (ChunkPos pos : candidates) {
            map.put(pos, data.consumePendingExtent(pos));
        }
        return map;
    }

    private Map<ChunkPos, Double> captureAspect(List<ChunkPos> candidates) {
        Map<ChunkPos, Double> map = new HashMap<>();
        for (ChunkPos pos : candidates) {
            for (int dx = -1; dx <= 1; dx++) {
                for (int dz = -1; dz <= 1; dz++) {
                    ChunkPos p = new ChunkPos(pos.x + dx, pos.z + dz);
                    map.computeIfAbsent(p, this::meanExposureOf);
                }
            }
        }
        return map;
    }

    private double meanExposureOf(ChunkPos pos) {
        var modal = data.getModalState(pos);
        return modal == null ? 0.0 : modal.meanExposure();
    }

    private Map<ChunkPos, EndogenousSource> captureEndogenous(List<ChunkPos> candidates) {
        Map<ChunkPos, EndogenousSource> map = new HashMap<>();
        for (ChunkPos pos : candidates) {
            map.put(pos, EndogenousCoupling.sample(world, pos));
        }
        return map;
    }

    private Map<ChunkPos, Double> captureLocalTension(List<ChunkPos> candidates) {
        Map<ChunkPos, Double> map = new HashMap<>();
        for (ChunkPos pos : candidates) {
            map.put(pos, data.getLocalTension(pos));
        }
        return map;
    }

    // ---- Staging body (faithful replica of ChunkTensionData.computeNextSubstrateState) ----

    private SubstrateState computeNext(ChunkPos pos, IntegrationEpoch.Snapshot snapshot) {
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return null;
        }
        SubstrateState current = snapshot.get(pos);
        if (current == null) current = new SubstrateState();
        Map<ChunkPos, SubstrateState> snap = snapshot.asMap();
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, current, snap);
        double incomingTransport = SubstrateTransport.computeIncoming(pos, current, parameters, snap);
        double absoluteThroughput = SubstrateTransport.computeAbsoluteThroughput(pos, current, parameters, snap);
        RegionalBaseline.AspectHistoryLookup aspectLookup =
            p -> active.aspect.getOrDefault(p, 0.0);
        double regionalBaseline = RegionalBaseline.mooreNeighborhoodTarget(
            pos, current, snapshot::get, aspectLookup,
            parameters.baselineAspectHistoryWeight, parameters.baselineRegionRadius);
        double aspectExposure = active.aspect.getOrDefault(pos, 0.0);
        double externalInput = active.impulses.getOrDefault(pos, 0.0);
        if (UTDConfig.substrateGameplayTuningEnabled) {
            externalInput += UTDConfig.substrateLocalTensionBias
                * active.localTension.getOrDefault(pos, 0.0);
        }
        EndogenousSource endogenous = active.endogenous.getOrDefault(pos, EndogenousSource.NONE);
        double extentBlocks = active.extentBlocks.getOrDefault(pos, 0.0);
        return current.integrateCopy(
            externalInput, incomingTransport, absoluteThroughput, regionalBaseline,
            aspectExposure, stencil, parameters, endogenous, null, extentBlocks);
    }

    private void install(ChunkPos pos, SubstrateState next) {
        SubstrateState live = data.getOrCreateSubstrateState(pos);
        live.restoreFromPersistence(
            next.getActivation(), next.getMemory(), next.getTransport(), next.getFieldDepth(),
            next.getBaseline(), next.getExternalInput(), next.getReadiness(), next.getRadius(),
            next.getCapacity(), next.getPeakActivation(), next.getConvergence(),
            next.getStructuralResistance(), next.getMemoryTimerSeconds(),
            next.getStabilityTimerSeconds(), next.getBurstEwma(),
            next.getActivationExposure(), next.getFlowExposure(), next.getExtent());
    }
}
