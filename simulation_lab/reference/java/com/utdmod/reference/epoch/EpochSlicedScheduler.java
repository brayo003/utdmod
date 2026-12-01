package com.utdmod.reference.epoch;

import com.utdmod.config.UTDConfig;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.IntegrationEpoch;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SubstrateTransport;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Experimental epoch-sliced full-coverage integration scheduler (EPOCH_SLICED_INTEGRATION).
 *
 * <p>This is an <strong>isolated headless</strong> scheduler used only by the differential harness.
 * It does NOT modify the production integration path. It reuses the production
 * {@link IntegrationEpoch} (frozen snapshot, deterministic cursor, staged states, atomic commit)
 * and adds the two things a multi-tick epoch needs:
 *
 * <ol>
 *   <li><b>Input freezing.</b> The four inputs that production reads live during staging
 *       (instantaneous impulses, modal aspect exposure, endogenous ecology, local-tension bias)
 *       are captured once, at the logical boundary, so that a slice running several ticks later
 *       sees exactly the value production would have seen on the boundary tick.</li>
 *   <li><b>Bounded slicing + backlog.</b> Candidates are processed in slices of at most
 *       {@code budget} per tick; logical steps that arrive while an epoch is still open are queued
 *       (never dropped, merged or slowed) and executed serially.</li>
 * </ol>
 *
 * <p>The staging body is a faithful replica of
 * {@code ChunkTensionData.computeNextSubstrateState} (see SOURCE_TRACE_AND_SEMANTICS.md §1.4) with
 * every live read replaced by the frozen input for that position. Committing installs each staged
 * state back into the live {@link ChunkTensionData} map. With a single full slice the emitted field
 * sequence is bit-identical to {@code ChunkTensionData.integrateAllSubstrateStates}.
 *
 * <p>Server-thread only. Not thread-safe.
 */
public final class EpochSlicedScheduler {

    /** One logical integration step captured at its boundary. */
    private static final class PreparedStep {
        final int index;
        final long boundaryTick;
        final List<ChunkPos> candidates;
        final int budget;
        final Map<ChunkPos, Double> impulses;
        final Map<ChunkPos, Double> aspect;
        final Map<ChunkPos, EndogenousSource> endogenous;
        final Map<ChunkPos, Double> localTension;
        IntegrationEpoch epoch;

        PreparedStep(int index, long boundaryTick, List<ChunkPos> candidates, int budget,
                     Map<ChunkPos, Double> impulses, Map<ChunkPos, Double> aspect,
                     Map<ChunkPos, EndogenousSource> endogenous,
                     Map<ChunkPos, Double> localTension) {
            this.index = index;
            this.boundaryTick = boundaryTick;
            this.candidates = candidates;
            this.budget = budget;
            this.impulses = impulses;
            this.aspect = aspect;
            this.endogenous = endogenous;
            this.localTension = localTension;
        }
    }

    private final ChunkTensionData data;
    private final ServerWorld world;
    private final ParameterSet parameters;
    private final int divisor; // slices per epoch target; budget = ceil(N / divisor)

    private final Deque<PreparedStep> backlog = new ArrayDeque<>();
    private PreparedStep active;

    private long nextEpochId = 1L;
    private long committedSteps;

    // Observability
    private long totalWorkUnits;
    private int maxWorkUnitsPerSlice;
    private long sliceInvocations;
    private long maxBacklogDepth;
    private long abortedEpochs;
    private final List<Long> sliceNanos = new ArrayList<>();
    private final List<Integer> sliceWork = new ArrayList<>();
    private long currentTick;

    public EpochSlicedScheduler(ChunkTensionData data, ServerWorld world, int divisor) {
        this.data = data;
        this.world = world;
        this.parameters = ParameterSet.runtime();
        this.divisor = Math.max(1, divisor);
    }

    /** Number of logical steps fully committed so far (the scheduler's aligned step count). */
    public long committedSteps() {
        return committedSteps;
    }

    public int backlogDepth() {
        return backlog.size() + (active != null ? 1 : 0);
    }

    public long pendingStepCount() {
        return backlog.size() + (active != null ? 1 : 0);
    }

    public long oldestPendingAgeTicks() {
        PreparedStep head = active != null ? active : backlog.peekFirst();
        return head == null ? 0L : Math.max(0L, currentTick - head.boundaryTick);
    }

    public long totalWorkUnits() {
        return totalWorkUnits;
    }

    public int maxWorkUnitsPerSlice() {
        return maxWorkUnitsPerSlice;
    }

    public long sliceInvocations() {
        return sliceInvocations;
    }

    public long maxBacklogDepth() {
        return maxBacklogDepth;
    }

    public long abortedEpochs() {
        return abortedEpochs;
    }

    public List<Long> sliceNanos() {
        return sliceNanos;
    }

    public List<Integer> sliceWork() {
        return sliceWork;
    }

    /** Capture a logical step at its boundary tick. Never blocks; appends to the backlog. */
    public void onBoundary(int stepIndex, long tick) {
        currentTick = tick;
        List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates(
            (x, z) -> world.isChunkLoaded(x, z));
        int budget = candidates.isEmpty()
            ? 1
            : (int) Math.max(1L, (candidates.size() + (long) divisor - 1L) / divisor);
        PreparedStep step = new PreparedStep(stepIndex, tick, candidates, budget,
            captureImpulses(candidates), captureAspect(candidates),
            captureEndogenous(candidates), captureLocalTension(candidates));
        backlog.addLast(step);
        maxBacklogDepth = Math.max(maxBacklogDepth, backlogDepth());
        if (active == null) {
            beginNext();
        }
    }

    /** Run one bounded slice for the current tick. */
    public void runSlice(long tick) {
        currentTick = tick;
        if (active == null || active.epoch == null) {
            return;
        }
        long start = System.nanoTime();
        int processed = active.epoch.stage(active.budget, this::computeNext);
        long nanos = System.nanoTime() - start;

        sliceInvocations++;
        totalWorkUnits += processed;
        maxWorkUnitsPerSlice = Math.max(maxWorkUnitsPerSlice, processed);
        sliceNanos.add(nanos);
        sliceWork.add(processed);

        if (active.epoch.isComplete()) {
            commitActive(tick);
        }
    }

    /**
     * Abort the active epoch once it has performed {@code afterSlices} slices, then re-queue the
     * same logical step, to exercise aborted-epoch isolation. Used by the interrupt-recovery
     * scenario only.
     */
    public void abortActiveOnce(int expectedStep, int afterSlices) {
        if (active == null || active.index != expectedStep) {
            return;
        }
        if (active.epoch == null || active.epoch.slices() != afterSlices) {
            return;
        }
        if (active.epoch.state() == IntegrationEpoch.State.OPEN) {
            active.epoch.abort();
            abortedEpochs++;
        }
        // The step is still at the front of the backlog (never polled).
        // Clear active and re-freeze so processing can resume with a fresh epoch.
        active.epoch = null;
        active = null;
        beginNext();
    }

    private void beginNext() {
        PreparedStep step = backlog.peekFirst();
        if (step == null) {
            active = null;
            return;
        }
        // The working field is unchanged while staging (only commits mutate it), so freezing here
        // yields the same snapshot as freezing at the logical boundary.
        step.epoch = IntegrationEpoch.freeze(nextEpochId++, step.candidates,
            data.getSubstrateStatesView(), currentTick);
        active = step;
    }

    private void commitActive(long tick) {
        IntegrationEpoch epoch = active.epoch;
        epoch.commit((pos, next) -> install(pos, next), tick);
        committedSteps++;
        backlog.pollFirst();
        active = null;
        if (!backlog.isEmpty()) {
            beginNext();
        }
    }

    // ------------------------------------------------------------------
    // Frozen-input capture
    // ------------------------------------------------------------------

    private Map<ChunkPos, Double> captureImpulses(List<ChunkPos> candidates) {
        Map<ChunkPos, Double> map = new HashMap<>();
        for (ChunkPos pos : candidates) {
            map.put(pos, data.consumeInstantaneousImpulse(pos));
        }
        return map;
    }

    private Map<ChunkPos, Double> captureAspect(List<ChunkPos> candidates) {
        // Regional baseline reads aspect for the candidate and its Moore neighbourhood.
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

    // ------------------------------------------------------------------
    // Staging body (faithful replica of computeNextSubstrateState)
    // ------------------------------------------------------------------

    private SubstrateState computeNext(ChunkPos pos, IntegrationEpoch.Snapshot snapshot) {
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return null;
        }
        SubstrateState current = snapshot.get(pos);
        if (current == null) {
            current = new SubstrateState();
        }
        Map<ChunkPos, SubstrateState> snap = snapshot.asMap();
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, current, snap);
        double incomingTransport = SubstrateTransport.computeIncoming(pos, current, parameters, snap);
        double absoluteThroughput = SubstrateTransport.computeAbsoluteThroughput(
            pos, current, parameters, snap);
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
        return current.integrateCopy(
            externalInput, incomingTransport, absoluteThroughput, regionalBaseline,
            aspectExposure, stencil, parameters, endogenous);
    }

    private void install(ChunkPos pos, SubstrateState next) {
        SubstrateState live = data.getOrCreateSubstrateState(pos);
        live.restoreFromPersistence(
            next.getActivation(), next.getMemory(), next.getTransport(), next.getFieldDepth(),
            next.getBaseline(), next.getExternalInput(), next.getReadiness(), next.getRadius(),
            next.getCapacity(), next.getPeakActivation(), next.getConvergence(),
            next.getStructuralResistance(), next.getMemoryTimerSeconds(),
            next.getStabilityTimerSeconds(), next.getBurstEwma(),
            next.getActivationExposure(), next.getFlowExposure());
    }
}
