package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionManager;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.core.TensionTraceLogger;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.diag.DiagnosticLogs;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.experiment.ExperimentTelemetry;
import com.utdmod.marl.comm.SkeletonContribution;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionLedger;
import com.utdmod.replay.SemanticFieldSnapshot;
import com.utdmod.replay.SemanticTelemetry;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtList;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateManager;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Stores local tension data per chunk, persisted across world saves.
 */
public class ChunkTensionData extends PersistentState {
    public enum ChunkState {
        STABLE,
        STRAINED,
        FRACTURED,
        DECOUPLED
    }

    // Tension thresholds for state transitions (shared with TensionThresholds)
    private static final double T1 = TensionThresholds.CHUNK_STRAINED_THRESHOLD;
    /** FRACTURED: sustained regional mining (~2–4 min hotspot). */
    private static final double T2 = TensionThresholds.CHUNK_FRACTURED_THRESHOLD;
    private static final double T3 = TensionThresholds.CHUNK_DECOUPLED_THRESHOLD;
    /** Downgrade hysteresis so states persist briefly as tension falls (spatial memory). */
    private static final double STATE_HYSTERESIS = TensionThresholds.CHUNK_STATE_HYSTERESIS;

    /**
     * Current per-chunk serialization contract. Version 1 is the legacy unversioned format;
     * version 2 added the extended substrate observables and structural resistance;
     * version 3 added the chunk-level traversal-exposure ledger; version 4 adds the
     * spatially distributed traffic ledger (see {@link SpatialTrafficLedger}). The number
     * only changes when the on-disk field contract changes.
     */
    public static final int FIELD_CONTRACT_VERSION = 5;
    /** Oldest version that has an explicit, lossless-enough migration path. */
    private static final int MIN_SUPPORTED_CONTRACT_VERSION = 1;
    private static final String CONTRACT_VERSION_KEY = "fieldContractVersion";
    private static final String LAST_ACCESS_KEY = "lastAccessMs";

    /**
     * Half-life of the persisted traversal-exposure ledger (game seconds).
     *
     * <p>Traversal exposure is not part of the A/M/D/B/S field contract. It is a
     * separate, slowly decaying record of how much horizontal player movement has
     * occurred in a chunk. It exists so repeated foot traffic can be distinguished
     * from a single pass: the field's Activation relaxes with a ~17 s time constant,
     * so consecutive passes through the same chunk do not accumulate in A, while a
     * worn trail is a much slower physical record. Version 3 adds this ledger with
     * defaults of 0 for v1/v2 records, which is the correct "no recorded traffic"
     * migration.
     */
    public static final double TRAVERSAL_HALF_LIFE_SECONDS = 1800.0;
    /** Per-integration-step decay factor for traversal exposure (DT = 0.25 s). */
    static final double TRAVERSAL_DECAY_PER_STEP =
        Math.pow(0.5, ParameterSet.INTEGRATION_DT_SECONDS / TRAVERSAL_HALF_LIFE_SECONDS);
    /** Entries below this exposure are treated as fully relaxed and removed. */
    static final double TRAVERSAL_PRUNE_EPSILON = 1e-3;

    /**
     * Half-life of durable physical road wear (game seconds). Movement exposure decays
     * quickly (30 min) so it reflects recent traffic; physical wear outlives it far longer so
     * an established road does not vanish the moment the player stops. 6 hours keeps an
     * established route recognisable for a long play session while still allowing genuinely
     * abandoned trails to recover.
     */
    public static final double SPATIAL_WEAR_HALF_LIFE_SECONDS = 21600.0;
    /** Per-integration-step decay factor for durable spatial wear. */
    static final double SPATIAL_WEAR_DECAY_PER_STEP =
        Math.pow(0.5, ParameterSet.INTEGRATION_DT_SECONDS / SPATIAL_WEAR_HALF_LIFE_SECONDS);

    public static final PersistentState.Type<ChunkTensionData> TYPE = new PersistentState.Type<>(
        ChunkTensionData::new,
        ChunkTensionData::fromNbt,
        null // DataFixer, null for now
    );

    // Map of ChunkPos to chunk state
    private final Map<ChunkPos, ChunkState> chunkStates = new HashMap<>();
    // Map of ChunkPos to recent mining activity (decays over time)
    private final Map<ChunkPos, Double> recentMiningRate = new HashMap<>();
    // Map of ChunkPos to storm active state
    private final Map<ChunkPos, Boolean> stormActive = new HashMap<>();
    // Contamination memory (slow recovery); persisted per chunk
    private final Map<ChunkPos, Double> contaminationPeak = new HashMap<>();
    /** 0 none, 1 medium (>=CONTAMINATION_MEDIUM_THRESHOLD), 2 heavy (>=CONTAMINATION_HEAVY_THRESHOLD) */
    private final Map<ChunkPos, Byte> contaminationLevel = new HashMap<>();
    // First-class substrate state mirroring the laboratory activation/memory/transport/field-depth
    // structure. All access to this map is routed through the observable mutation boundary.
    private final SubstrateMutationBoundary substrateBoundary = new SubstrateMutationBoundary();
    // Change-driven candidate set fed by the boundary (Phase A2). Observability/design only:
    // production integration still consumes the full loaded candidate list.
    private final DirtyIntegrationQueue dirtyIntegrationQueue =
        new DirtyIntegrationQueue(substrateBoundary);
    private long nextIntegrationEpochId = 1L;
    private IntegrationEpoch activeIntegrationEpoch;
    private IntegrationEpoch lastIntegrationEpoch;
    // Published state: immutable snapshot of the last fully committed integration epoch.
    // Ordinary readers (InterpretationService) see this, never the in-progress working state.
    // Replaced atomically after each successful epoch commit.
    private volatile Map<ChunkPos, SubstrateState> publishedSubstrateSnapshot;
    private volatile long publishedEpochId;
    private volatile long publishedTick;
    // Experiment-scoped integration ownership. When set, the global production scheduler
    // neither integrates nor advances contribution-ledger entries inside this square region;
    // the active experiment publishes those epochs through the authoritative integration path.
    private volatile boolean experimentRegionActive;
    private volatile int experimentRegionCenterX;
    private volatile int experimentRegionCenterZ;
    private volatile int experimentRegionRadius;
    /**
     * Versioned skeleton contribution ledger. Updated only through the authoritative
     * SubstrateEventSink; publication is atomic with each completed substrate epoch.
     */
    private final SkeletonContributionLedger skeletonContributions = new SkeletonContributionLedger();
    /** Contributions from currently loaded chunks only; global aggregates are updated by deltas. */
    private final Map<ChunkPos, TensionManager.MetricContribution> metricContributions = new HashMap<>();
    private transient ServerWorld metricWorld;
    // Persisted traversal ledger: accumulated horizontal player movement and the axis it used.
    // Separate from the A/M/D/B/S field (see TRAVERSAL_HALF_LIFE_SECONDS).
    private final Map<ChunkPos, Double> traversalExposure = new HashMap<>();
    private final Map<ChunkPos, Double> traversalAxisX = new HashMap<>();
    private final Map<ChunkPos, Double> traversalAxisZ = new HashMap<>();
    // Spatially distributed traffic ledger: 4x4 cells per chunk. Attributes movement to the
    // surface location actually traversed, enabling curved/branching/variable-width routes.
    private final Map<ChunkPos, SpatialTrafficLedger> spatialTraffic = new HashMap<>();
    // Transient per-tick impulses consumed during substrate integration.
    private final Map<ChunkPos, Double> instantaneousImpulses = new HashMap<>();
    // Transient per-cadence physical block-removal equivalents consumed during
    // substrate integration into the extent ledger E (D-4 fix, 2026-12-03).
    private final Map<ChunkPos, Double> pendingExtentBlocks = new HashMap<>();
    // Modal state per chunk (aspect intensities)
    private final Map<ChunkPos, ModalState> modalStates = new HashMap<>();
    // Map of ChunkPos to last access timestamp (ms) for TTL-based pruning
    private final Map<ChunkPos, Long> lastAccessMs = new HashMap<>();
    // World-time TTL: last world-tick at which this chunk was touched.
    // Preferred over wall-clock (D-7 fix, 2026-12-03): server downtime does not
    // consume the retention budget. Set to load-time on migration from v1-v4 records.
    private final Map<ChunkPos, Long> lastAccessWorldTicks = new HashMap<>();
    // Current world tick, pushed by TensionServerTick each game tick (D-7 fix).
    private volatile long currentWorldTick = 0L;
    /**
     * Records whose contract version/coordinates could not be interpreted safely.
     * They are kept verbatim and re-emitted on the next save so a version downgrade or a
     * corrupted hand-edited record cannot be silently destroyed by a save cycle. They are
     * never interpreted as current-schema field state.
     */
    private final List<NbtCompound> quarantinedChunks = new ArrayList<>();

    public static ChunkTensionData getServerState(ServerWorld world) {
        PersistentStateManager manager = world.getPersistentStateManager();
        ChunkTensionData data = manager.getOrCreate(TYPE, "chunk_tension_data");
        data.metricWorld = world;
        return data;
    }

    /** Called by Fabric chunk lifecycle events; no unloaded chunk is requested or loaded. */
    public void onChunkLoaded(ChunkPos pos, ServerWorld world) {
        metricWorld = world;
        SubstrateState state = substrateBoundary.get(pos);
        if (state != null) {
            substrateBoundary.markLoaded(pos, "chunk_loaded");
            trackMetricContribution(pos, state);
        }
    }

    /** Remove a chunk's contribution before its state leaves the loaded world. */
    public void onChunkUnloaded(ChunkPos pos) {
        TensionManager.removeMetricContribution(metricContributions.remove(pos));
        SubstrateState state = substrateBoundary.get(pos);
        if (state != null) {
            state.setMutationListener(null);
            substrateBoundary.markUnloaded(pos, "chunk_unloaded");
        }
    }

    private void trackMetricContribution(ChunkPos pos, SubstrateState state) {
        if (metricWorld == null || !metricWorld.isChunkLoaded(pos.x, pos.z)) return;
        if (metricContributions.containsKey(pos)) return;
        metricContributions.put(pos, TensionManager.metricContribution(state));
        TensionManager.addMetricContribution(metricContributions.get(pos));
        state.setMutationListener(() -> {
            if (metricWorld == null || !metricWorld.isChunkLoaded(pos.x, pos.z)
                    || substrateBoundary.get(pos) != state) return;
            TensionManager.MetricContribution previous = metricContributions.put(
                pos, TensionManager.metricContribution(state));
            TensionManager.removeMetricContribution(previous);
            TensionManager.addMetricContribution(metricContributions.get(pos));
            substrateBoundary.recordInPlaceMutation(pos, "in_place_field_update");
        });
    }

    /** Structurally read-only view of the substrate map; see {@link SubstrateMutationBoundary}. */
    public java.util.Set<ChunkPos> getActiveChunkPositions() {
        return substrateBoundary.positionSnapshot();
    }

    public SubstrateState getOrCreateSubstrateState(ChunkPos pos) {
        touch(pos);
        SubstrateState state = substrateBoundary.createIfAbsent(pos, "get_or_create");
        trackMetricContribution(pos, state);
        return state;
    }

    public SubstrateState getSubstrateState(ChunkPos pos) {
        touch(pos);
        return substrateBoundary.get(pos);
    }

    /** Structurally read-only live view. Callers must not mutate the returned states. */
    public Map<ChunkPos, SubstrateState> getSubstrateStatesView() {
        return substrateBoundary.readOnlyView();
    }

    /** Register an observer for every substrate creation/update/restore/remove/load/unload. */
    public Runnable addSubstrateMutationObserver(SubstrateMutationBoundary.Observer observer) {
        return substrateBoundary.addObserver(observer);
    }

    /** Monotonic version of the most recent substrate boundary change. */
    public long getSubstrateMutationVersion() {
        return substrateBoundary.currentVersion();
    }

    /** Version of the last substrate boundary change for {@code pos}, or {@code 0}. */
    public long getSubstrateMutationVersion(ChunkPos pos) {
        return substrateBoundary.versionOf(pos);
    }

    /** Current retention class for {@code pos}, or {@code null} when no state exists. */
    public SubstrateMutationBoundary.RetentionClass getSubstrateRetentionClass(ChunkPos pos) {
        return substrateBoundary.retentionOf(pos);
    }

    /** Immutable population counts by retention class. */
    public Map<SubstrateMutationBoundary.RetentionClass, Integer> getSubstrateRetentionCounts() {
        return substrateBoundary.retentionCounts();
    }

    // ---- Phase A2: dirty candidate queue and integration epochs ----

    /** Change-driven candidate queue fed by the substrate mutation boundary. */
    public DirtyIntegrationQueue getDirtyIntegrationQueue() {
        return dirtyIntegrationQueue;
    }

    /** Number of positions currently queued as dirty since the last drain. */
    public int getDirtyIntegrationCount() {
        return dirtyIntegrationQueue.size();
    }

    /** Dirty positions in first-dirty order. Immutable snapshot. */
    public Set<ChunkPos> getDirtyIntegrationPositions() {
        return dirtyIntegrationQueue.positions();
    }

    /** Total boundary events observed by the dirty queue, including coalesced repeats. */
    public long getDirtyIntegrationEventCount() {
        return dirtyIntegrationQueue.observedEvents();
    }

    /** Drain the dirty queue and return positions in first-dirty order. */
    public List<ChunkPos> drainDirtyIntegrationPositions() {
        return dirtyIntegrationQueue.drain();
    }

    /**
     * Drain the dirty queue but keep only positions that still have a live substrate state.
     * Removals are reported as dirty and then filtered here so callers cannot integrate a
     * position that no longer exists.
     */
    public List<ChunkPos> drainPresentDirtyIntegrationPositions() {
        List<ChunkPos> drained = dirtyIntegrationQueue.drain();
        List<ChunkPos> present = new ArrayList<>(drained.size());
        for (ChunkPos pos : drained) {
            if (substrateBoundary.contains(pos)) {
                present.add(pos);
            }
        }
        return present;
    }

    /**
     * Freeze a tick-start snapshot and open an integration epoch over {@code candidates}.
     *
     * <p>The snapshot copies every live substrate state and adds a default state for any
     * candidate that does not have one yet, matching the previous inline gather phase exactly.
     *
     * @throws IllegalStateException if another epoch is still open
     */
    public IntegrationEpoch beginIntegrationEpoch(List<ChunkPos> candidates, long startTick) {
        if (activeIntegrationEpoch != null
                && activeIntegrationEpoch.state() == IntegrationEpoch.State.OPEN) {
            throw new IllegalStateException("integration epoch "
                + activeIntegrationEpoch.epochId() + " is still open");
        }
        IntegrationEpoch epoch = IntegrationEpoch.freeze(nextIntegrationEpochId++, candidates,
            substrateBoundary.readOnlyView(), startTick);
        activeIntegrationEpoch = epoch;
        return epoch;
    }

    /** The currently open epoch, or {@code null} when none is open. */
    public IntegrationEpoch getActiveIntegrationEpoch() {
        return activeIntegrationEpoch;
    }

    /** The most recently committed or aborted epoch, or {@code null}. */
    public IntegrationEpoch getLastIntegrationEpoch() {
        return lastIntegrationEpoch;
    }

    /**
     * Close an epoch that has already been committed or aborted. Calling this for a still-open
     * epoch is an error: an epoch must never be silently abandoned.
     */
    public void finishIntegrationEpoch(IntegrationEpoch epoch) {
        if (epoch == null) {
            return;
        }
        if (epoch.state() == IntegrationEpoch.State.OPEN) {
            throw new IllegalStateException("integration epoch " + epoch.epochId() + " is open");
        }
        if (activeIntegrationEpoch == epoch) {
            activeIntegrationEpoch = null;
            lastIntegrationEpoch = epoch;
        }
    }

    // ---- Published state layer (Workstream C completion) ----

    /**
     * Atomically publish the current substrate boundary state as the last completed epoch.
     * After this call, {@link #getPublishedSubstrateView()} returns a frozen snapshot that
     * represents exactly one fully committed integration epoch. The snapshot is immutable
     * to ordinary readers. An incomplete, interrupted or aborted epoch does not call this.
     */
    void publishEpochSnapshot(long epochId, long tick) {
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        for (Map.Entry<ChunkPos, SubstrateState> entry : substrateBoundary.readOnlyView().entrySet()) {
            snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
        }
        // Atomic publication: all three fields are written together on the server thread.
        skeletonContributions.publish(epochId, tick);
        this.publishedSubstrateSnapshot = java.util.Collections.unmodifiableMap(snapshot);
        this.publishedEpochId = epochId;
        this.publishedTick = tick;
    }

    /**
     * Bounded publication used by {@link ProductionEpochScheduler}.
     *
     * <p>Instead of copying the full substrate boundary (O(N_all)), this copies only the
     * positions that were actually staged (and thus changed) in the given epoch. All
     * other positions are carried forward from the previous published snapshot unchanged.
     *
     * <p>Cost: O(N_staged) snapshot copies, where N_staged ≤ N_loaded ≤ N_all.
     * For the default divisor=1, N_staged = N_loaded (all candidates staged). For larger
     * divisors, only the slice's positions are updated per tick (future use).
     *
     * <p>Must be called on the server thread only, after a successful epoch commit.
     */
    void publishEpochSnapshotFromScheduler(IntegrationEpoch epoch, long tick) {
        // Start from the previous published snapshot if available; otherwise empty.
        Map<ChunkPos, SubstrateState> previous = publishedSubstrateSnapshot;
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>(
            previous != null ? previous : java.util.Collections.emptyMap());

        // Overwrite only the staged (changed) positions with fresh frozen copies.
        int publishedCount = 0;
        for (ChunkPos pos : epoch.stagedPositions()) {
            SubstrateState live = substrateBoundary.readOnlyView().get(pos);
            if (live != null) {
                snapshot.put(pos, live.snapshotCopy());
                publishedCount++;
            }
        }

        skeletonContributions.publish(epoch.epochId(), tick);
        this.publishedSubstrateSnapshot = java.util.Collections.unmodifiableMap(snapshot);
        this.publishedEpochId = epoch.epochId();
        this.publishedTick = tick;
        com.utdmod.core.TickBudget.record(com.utdmod.core.TickBudget.Subsystem.PUBLICATION, publishedCount);
    }

    /** Versioned skeleton contribution ledger (working + published views). */
    public SkeletonContributionLedger getSkeletonContributionLedger() {
        return skeletonContributions;
    }

    /** Published contribution snapshot for a chunk; never reads working state. */
    public List<SkeletonContribution> getPublishedSkeletonContributions(ChunkPos pos) {
        return skeletonContributions.publishedForChunk(pos);
    }

    /**
     * Integration-cadence lifecycle update for contribution entries. Called once per
     * substrate integration boundary; publication happens with the epoch commit.
     */
    public void advanceSkeletonContributions(ServerWorld world, long tick) {
        advanceSkeletonContributions(world, tick, null);
    }

    /** Advances only ledger entries whose chunk matches {@code includeChunk}; null means all. */
    public void advanceSkeletonContributions(ServerWorld world, long tick,
            java.util.function.Predicate<ChunkPos> includeChunk) {
        skeletonContributions.advance(
            tick,
            SkeletonContributionConfig.decayFactor,
            SkeletonContributionConfig.propagationEnabled,
            SkeletonContributionConfig.propagationMaxHops,
            SkeletonContributionConfig.propagationDecay,
            (x, z) -> world == null || world.isChunkLoaded(x, z),
            includeChunk);
    }

    // ---- Production scheduler lifecycle ----

    private ProductionEpochScheduler productionScheduler;

    /**
     * Initialise the production epoch scheduler for this world. Called once at server start.
     * With divisor=1 (default), behaviour is numerically equivalent to
     * {@link #integrateAllSubstrateStates}.
     */
    public void initProductionScheduler(net.minecraft.server.world.ServerWorld world, int divisor) {
        this.productionScheduler = new ProductionEpochScheduler(this, world, divisor);
    }

    /** Returns the production scheduler, or null if not yet initialised. */
    public ProductionEpochScheduler getProductionScheduler() {
        return productionScheduler;
    }

    /**
     * Read-only view of the last completed published state. This is the state that
     * {@link com.utdmod.interpretation.InterpretationService} should read from.
     * Returns the working state if no epoch has been published yet (startup / first tick).
     */
    public Map<ChunkPos, SubstrateState> getPublishedSubstrateView() {
        Map<ChunkPos, SubstrateState> snapshot = publishedSubstrateSnapshot;
        return snapshot != null ? snapshot : substrateBoundary.readOnlyView();
    }

    /** Monotonically increasing identity of the last published epoch, or 0 if none. */
    public long getPublishedEpochId() {
        return publishedEpochId;
    }

    /**
     * Reserve epoch identifiers at or above {@code minimumNext} for the synchronous
     * integration path. Used by experiment-scoped initialization so a publication made after
     * the production scheduler has advanced cannot move the epoch id backwards.
     */
    public long reserveNextIntegrationEpochId(long minimumNext) {
        if (minimumNext > nextIntegrationEpochId) {
            nextIntegrationEpochId = minimumNext;
        }
        return nextIntegrationEpochId;
    }

    /** Marks an experiment-owned chunk region excluded from global scheduler integration. */
    public void setExperimentIntegrationRegion(int originChunkX, int originChunkZ, int radius) {
        if (radius < 0) throw new IllegalArgumentException("radius must be non-negative");
        this.experimentRegionCenterX = originChunkX;
        this.experimentRegionCenterZ = originChunkZ;
        this.experimentRegionRadius = radius;
        this.experimentRegionActive = true;
    }

    public void clearExperimentIntegrationRegion() {
        this.experimentRegionActive = false;
    }

    public boolean hasExperimentIntegrationRegion() {
        return experimentRegionActive;
    }

    public boolean isExperimentOwned(ChunkPos pos) {
        return pos != null && isExperimentOwned(pos.x, pos.z);
    }

    public boolean isExperimentOwned(int chunkX, int chunkZ) {
        if (!experimentRegionActive) return false;
        int radius = experimentRegionRadius;
        return Math.abs(chunkX - experimentRegionCenterX) <= radius
            && Math.abs(chunkZ - experimentRegionCenterZ) <= radius;
    }

    /** Server tick at which the last epoch was published, or 0 if none. */
    public long getPublishedTick() {
        return publishedTick;
    }

    /**
     * Persisted TTL access timestamp for diagnostics/tests, without touching it.
     *
     * @return epoch millis, or {@code -1} when the chunk has no recorded access
     */
    public long getLastAccessMs(ChunkPos pos) {
        Long value = lastAccessMs.get(pos);
        return value == null ? -1L : value;
    }

    /** Number of unsupported/malformed records preserved verbatim across saves. */
    public int getQuarantinedChunkCount() {
        return quarantinedChunks.size();
    }

    public double getLocalTension(ChunkPos pos) {
        SubstrateState ss = substrateBoundary.get(pos);
        return ss != null ? SubstrateObservationModel.computeLocalTension(ss) : 0.0;
    }

    public double getRecentMiningRate(ChunkPos pos) {
        return recentMiningRate.getOrDefault(pos, 0.0);
    }

    public void setRecentMiningRate(ChunkPos pos, double rate) {
        if (rate <= 0.0) {
            recentMiningRate.remove(pos);
        } else {
            recentMiningRate.put(pos, rate);
        }
        touch(pos);
        markDirty();
    }

    public boolean isStormActive(ChunkPos pos) {
        touch(pos);
        return stormActive.getOrDefault(pos, false);
    }

    public void setStormActive(ChunkPos pos, boolean active) {
        if (!active) {
            stormActive.remove(pos);
        } else {
            stormActive.put(pos, true);
        }
        markDirty();
    }

    public ChunkState getChunkState(ChunkPos pos) {
        touch(pos);
        return chunkStates.getOrDefault(pos, ChunkState.STABLE);
    }

    /**
     * Update ChunkState classification from the derived tension metric.
     * Called by TensionServerTick after computing T(x) from substrate.
     * No tension value is stored — classification only.
     */
    public void updateChunkClassification(ChunkPos pos, double tension, ServerWorld world) {
        ChunkState oldState = getChunkState(pos);
        if (tension <= 0.0) {
            chunkStates.remove(pos);
            stormActive.remove(pos);
        } else {
            updateContaminationMemory(pos, tension);
            ChunkState newState = calculateState(tension, oldState);
            if (newState != oldState) {
                chunkStates.put(pos, newState);
                long wtick = world != null ? world.getTime() : TensionTraceClock.getServerTick();
                com.utdmod.diag.DiagnosticLogs.tensionState(
                    pos, oldState, newState, tension, wtick,
                    "STATE_HYSTERESIS=" + STATE_HYSTERESIS);
                if (world != null) {
                    ExperimentTelemetry.onChunkStateTransition(pos, oldState, newState, tension, wtick);
                    triggerStateTransitionEffects(world, pos, oldState, newState);
                }
            }
        }
        touch(pos);
        markDirty();
    }

    public void addInstantaneousImpulse(ChunkPos pos, double amount) {
        // Removed negative-value rejection to enable sleep relief (negative impulses).
        // Signed impulses are aggregated using Double::sum, which correctly handles
        // both positive and negative values. The production clamp in SubstrateState
        // ensures activation cannot go below zero after integration.
        //
        // Lazy substrate creation: TensionServerTick schedules integration exclusively from
        // The substrate boundary's key set. Without creating state here, impulses on virgin / neighbor
        // chunks would remain queued forever and never be consumed.
        getOrCreateSubstrateState(pos);
        instantaneousImpulses.merge(pos, amount, Double::sum);
    }

    /**
     * Record horizontal player movement through {@code pos} for the traversal ledger.
     *
     * <p>Exposure accumulates in block-distance units, so a slow walk and a sprint
     * over the same line deposit the same exposure. The two axis ledgers accumulate
     * absolute movement along X and Z; they are used to choose the dominant wear axis
     * without imposing a direction on a route that is used both ways.
     *
     * @param pos      chunk containing the player this tick
     * @param dx       horizontal X displacement this tick (blocks)
     * @param dz       horizontal Z displacement this tick (blocks)
     */
    public void addTraversalExposure(ChunkPos pos, double dx, double dz) {
        if (pos == null || !Double.isFinite(dx) || !Double.isFinite(dz)) {
            return;
        }
        double distance = Math.hypot(dx, dz);
        if (distance < 1e-4) {
            return;
        }
        addTraversalExposureToChunk(pos, distance, Math.abs(dx), Math.abs(dz));
    }

    /**
     * Record a movement segment into every chunk it actually crosses.
     *
     * <p>{@link #addTraversalExposure(ChunkPos, double, double)} assigns the whole tick to
     * the destination chunk. At a chunk border that loses the short part of the tick that
     * began in the previous chunk, so two exact edge-to-edge traversals measured about
     * 31.7 instead of the intended 32.0 block-distance units. Splitting the segment at
     * chunk boundaries preserves the "block-distance" definition and the 32.0 calibration.
     */
    public void addTraversalExposureSegment(double fromX, double fromZ, double toX, double toZ) {
        if (!Double.isFinite(fromX) || !Double.isFinite(fromZ)
            || !Double.isFinite(toX) || !Double.isFinite(toZ)) {
            return;
        }
        double dx = toX - fromX;
        double dz = toZ - fromZ;
        double total = Math.hypot(dx, dz);
        if (total < 1e-4) {
            return;
        }

        java.util.ArrayList<Double> cuts = new java.util.ArrayList<>(6);
        cuts.add(0.0);
        cuts.add(1.0);
        addChunkBoundaryCuts(fromX, dx, cuts);
        addChunkBoundaryCuts(fromZ, dz, cuts);
        java.util.Collections.sort(cuts);

        for (int i = 0; i + 1 < cuts.size(); i++) {
            double t0 = cuts.get(i);
            double t1 = cuts.get(i + 1);
            if (t1 - t0 < 1e-9) continue;
            double tm = (t0 + t1) * 0.5;
            double sx = fromX + dx * tm;
            double sz = fromZ + dz * tm;
            ChunkPos pos = new ChunkPos(BlockPos.ofFloored(sx, 0, sz));
            double fraction = t1 - t0;
            addTraversalExposureToChunk(pos, total * fraction,
                Math.abs(dx) * fraction, Math.abs(dz) * fraction);
        }
    }

    private static void addChunkBoundaryCuts(double origin, double delta,
                                             java.util.List<Double> cuts) {
        if (Math.abs(delta) < 1e-12) return;
        double low = Math.min(origin, origin + delta);
        double high = Math.max(origin, origin + delta);
        long first = (long) Math.floor(low / 16.0);
        long last = (long) Math.floor(high / 16.0);
        for (long boundary = first + 1; boundary <= last; boundary++) {
            double t = (boundary * 16.0 - origin) / delta;
            if (t > 1e-9 && t < 1.0 - 1e-9) {
                cuts.add(t);
            }
        }
    }

    private void addTraversalExposureToChunk(ChunkPos pos, double distance,
                                             double axisX, double axisZ) {
        // Ensure the chunk participates in interpretation/actuation even before it has
        // a substrate impulse of its own.
        getOrCreateSubstrateState(pos);
        traversalExposure.merge(pos, distance, Double::sum);
        traversalAxisX.merge(pos, axisX, Double::sum);
        traversalAxisZ.merge(pos, axisZ, Double::sum);
    }

    public double getTraversalExposure(ChunkPos pos) {
        return traversalExposure.getOrDefault(pos, 0.0);
    }

    public double getTraversalAxisX(ChunkPos pos) {
        return traversalAxisX.getOrDefault(pos, 0.0);
    }

    public double getTraversalAxisZ(ChunkPos pos) {
        return traversalAxisZ.getOrDefault(pos, 0.0);
    }

    /** Spatial traffic ledger for a chunk, or {@code null} when none has been recorded. */
    public SpatialTrafficLedger getSpatialTraffic(ChunkPos pos) {
        return spatialTraffic.get(pos);
    }

    /** Create (if absent) and return the spatial traffic ledger for a chunk. */
    public SpatialTrafficLedger getOrCreateSpatialTraffic(ChunkPos pos) {
        // Ensure the chunk participates in integration/actuation even before it has a substrate
        // impulse of its own (mirrors addTraversalExposureToChunk).
        getOrCreateSubstrateState(pos);
        return spatialTraffic.computeIfAbsent(pos, ignored -> new SpatialTrafficLedger());
    }

    /**
     * Record a movement segment into the spatial cells it actually crosses, splitting at chunk
     * boundaries exactly like {@link #addTraversalExposureSegment} so a border tick is not lost
     * and each part is attributed to the correct neighbouring chunk.
     */
    public void addSpatialTrafficSegment(double fromX, double fromZ, double toX, double toZ) {
        if (!Double.isFinite(fromX) || !Double.isFinite(fromZ)
            || !Double.isFinite(toX) || !Double.isFinite(toZ)) {
            return;
        }
        double dx = toX - fromX;
        double dz = toZ - fromZ;
        double total = Math.hypot(dx, dz);
        if (total < 1e-4) {
            return;
        }

        java.util.ArrayList<Double> cuts = new java.util.ArrayList<>(6);
        cuts.add(0.0);
        cuts.add(1.0);
        addChunkBoundaryCuts(fromX, dx, cuts);
        addChunkBoundaryCuts(fromZ, dz, cuts);
        java.util.Collections.sort(cuts);

        for (int i = 0; i + 1 < cuts.size(); i++) {
            double t0 = cuts.get(i);
            double t1 = cuts.get(i + 1);
            if (t1 - t0 < 1e-9) continue;
            double tm = (t0 + t1) * 0.5;
            double sx = fromX + dx * tm;
            double sz = fromZ + dz * tm;
            ChunkPos pos = new ChunkPos(BlockPos.ofFloored(sx, 0, sz));
            getOrCreateSpatialTraffic(pos).addSegment(
                fromX + dx * t0, fromZ + dz * t0,
                fromX + dx * t1, fromZ + dz * t1);
        }
    }

    /**
     * Apply one integration-step of exponential decay to the traversal ledger.
     * Package-private for direct lifecycle tests; production calls it from
     * {@link #integrateAllSubstrateStates}.
     */
    void decayTraversalExposure() {
        applyTraversalDecay(TRAVERSAL_DECAY_PER_STEP);
        // Spatial traffic: movement exposure decays with the shared traversal half-life,
        // durable physical wear with the much longer spatial-wear half-life.
        spatialTraffic.values().forEach(ledger ->
            ledger.decay(TRAVERSAL_DECAY_PER_STEP, SPATIAL_WEAR_DECAY_PER_STEP));
        spatialTraffic.entrySet().removeIf(entry -> entry.getValue().isEmpty());
    }

    /** Test/diagnostic seam with an explicit factor. */
    void applyTraversalDecay(double factor) {
        if (!(factor >= 0.0 && factor <= 1.0)) {
            return;
        }
        traversalExposure.replaceAll((pos, value) -> value * factor);
        traversalAxisX.replaceAll((pos, value) -> value * factor);
        traversalAxisZ.replaceAll((pos, value) -> value * factor);
        traversalExposure.entrySet().removeIf(e -> e.getValue() < TRAVERSAL_PRUNE_EPSILON);
        traversalAxisX.entrySet().removeIf(e -> e.getValue() < TRAVERSAL_PRUNE_EPSILON);
        traversalAxisZ.entrySet().removeIf(e -> e.getValue() < TRAVERSAL_PRUNE_EPSILON);
    }

    /**
     * Add a modal contribution for a specific aspect.
     * This is separate from the general impulse and does not affect FieldDerivative.
     */
    public void addModalContribution(ChunkPos pos, AspectType aspect, double intensity) {
        if (!UTDConfig.modalEnabled) {
            return;  // No-op when modal is disabled
        }
        // Ensure the chunk enters the integration candidate set so modal.integrateStep runs.
        getOrCreateSubstrateState(pos);
        ModalState modal = modalStates.computeIfAbsent(pos, ignored -> new ModalState());
        modal.addInput(aspect, intensity);
    }

    /**
     * Chunks that currently have a queued (unconsumed) instantaneous impulse.
     * Used by tests and diagnostics; production scheduling relies on substrate-state
     * presence after {@link #addInstantaneousImpulse}.
     */
    public java.util.Set<ChunkPos> getPendingImpulsePositions() {
        return java.util.Collections.unmodifiableSet(instantaneousImpulses.keySet());
    }

    /**
     * Collect loaded chunks that participate in the next integration pass.
     * Candidates are substrate-state keys (created lazily on impulse / modal touch).
     */
    public java.util.List<ChunkPos> collectLoadedIntegrationCandidates(
            java.util.function.BiPredicate<Integer, Integer> isChunkLoaded) {
        java.util.List<ChunkPos> out = new java.util.ArrayList<>();
        for (ChunkPos pos : substrateBoundary.positionSnapshot()) {
            if (isChunkLoaded == null || isChunkLoaded.test(pos.x, pos.z)) {
                out.add(pos);
            }
        }
        return out;
    }

    public ModalState getOrCreateModalState(ChunkPos pos) {
        touch(pos);
        return modalStates.computeIfAbsent(pos, ignored -> new ModalState());
    }

    public ModalState getModalState(ChunkPos pos) {
        touch(pos);
        return modalStates.get(pos);
    }

    /**
     * Multiplier applied to linear decay term (smaller = slower recovery) when contamination memory active.
     */
    public double getContaminationDecayMultiplier(ChunkPos pos) {
        byte lv = contaminationLevel.getOrDefault(pos, (byte) 0);
        return lv >= 2 ? 0.38 : lv >= 1 ? 0.68 : 1.0;
    }

    public double getContaminationPeak(ChunkPos pos) {
        return contaminationPeak.getOrDefault(pos, 0.0);
    }

    public int getContaminationLevel(ChunkPos pos) {
        return contaminationLevel.getOrDefault(pos, (byte) 0);
    }

    public double consumeInstantaneousImpulse(ChunkPos pos) {
        double impulse = instantaneousImpulses.getOrDefault(pos, 0.0);
        instantaneousImpulses.remove(pos);
        return impulse;
    }

    /**
     * Accrue physical disturbance extent for a chunk (D-4 fix; nonlinear recalibration 2026-12-04).
     *
     * <p>{@code blocks} are block-removal equivalents for the event: 1 per mined
     * block, 25 per mature felled tree, 10 per young tree. The accrual is consumed at
     * the next integration step into the nonlinear monotone ledger E via the saturating
     * exponential E_new = 1 - (1 - E_old) * exp(-deltaX / K), K=10000. E is permanent
     * (no decay): physical removal does not heal; ecological recovery responds to the
     * scar rather than reducing it.
     */
    public void addPhysicalExtent(ChunkPos pos, double blocks) {
        if (blocks <= 0.0) {
            return;
        }
        getOrCreateSubstrateState(pos);
        pendingExtentBlocks.merge(pos, blocks, Double::sum);
    }

    /** Consume the pending extent accrual for this chunk (integration step). */
    public double consumePendingExtent(ChunkPos pos) {
        Double blocks = pendingExtentBlocks.remove(pos);
        return blocks == null ? 0.0 : blocks;
    }

    // ---- World-time retention clock (D-7 fix) ----

    /** Current world tick, maintained by TensionServerTick (monotonic per world). */
    public long getWorldTick() {
        return currentWorldTick;
    }

    /**
     * Push the current world tick. Called once per game tick by the server tick
     * handler. The first push with a positive value also performs the one-time
     * load migration: any chunk whose world-time access stamp is still the
     * zero sentinel (v1-v4 records, or no stamp) is stamped with the current
     * world tick, so every migrated chunk starts with a full retention budget.
     */
    public void setWorldTick(long worldTick) {
        if (worldTick <= 0) {
            return;
        }
        if (currentWorldTick == 0L) {
            for (java.util.Map.Entry<ChunkPos, Long> e : lastAccessWorldTicks.entrySet()) {
                if (e.getValue() == null || e.getValue() == 0L) {
                    e.setValue(worldTick);
                }
            }
        }
        if (worldTick > currentWorldTick) {
            currentWorldTick = worldTick;
        }
    }

    /** World-time last-access stamp for a chunk (migration: load-time when absent). */
    public long getLastAccessWorldTicks(ChunkPos pos) {
        Long v = lastAccessWorldTicks.get(pos);
        return v == null ? 0L : v;
    }

    public void clearInstantaneousImpulses() {
        instantaneousImpulses.clear();
    }

    /**
     * Synchronous gather/apply substrate integration for all scheduled chunks.
     * Reads neighbour state from a tick-start snapshot; writes all updates after every
     * derivative has been computed (laboratory-style double-buffer semantics).
     *
     * <p>Phase A2: the gather and apply phases are expressed as an {@link IntegrationEpoch}.
     * Production stages every candidate and commits in this same call, so field values and
     * apply order are unchanged from the previous inline implementation.
     */
    public void integrateAllSubstrateStates(ServerWorld world, Iterable<ChunkPos> positions) {
        integrateAllSubstrateStates(world, positions, null);
    }

    /** Integration variant restricting contribution-ledger lifecycle to matching chunks. */
    public void integrateAllSubstrateStates(ServerWorld world, Iterable<ChunkPos> positions,
            java.util.function.Predicate<ChunkPos> contributionFilter) {
        advanceSkeletonContributions(world, TensionTraceClock.getServerTick(), contributionFilter);
        ParameterSet parameters = ParameterSet.runtime();

        List<ChunkPos> candidates = new ArrayList<>();
        for (ChunkPos pos : positions) {
            candidates.add(pos);
        }

        // Frozen tick-start snapshot: copies of every live state plus a default for any
        // candidate that has no state yet. Identical to the previous inline gather phase.
        IntegrationEpoch epoch = beginIntegrationEpoch(
            candidates, TensionTraceClock.getServerTick());

        // Decay recentMiningRate for all chunks (every integration step = every 5 ticks).
        // Exponential decay with half-life ~35 steps (175 ticks ≈ 8.75 s at 20 TPS).
        // This prevents the rate multiplier from growing unboundedly — a miner who
        // pauses briefly gets no lasting escalation. Sustained rapid mining still builds
        // a meaningful multiplier while active.
        // Decay factor per step: exp(-ln2/35) ≈ 0.980.
        final double MINING_RATE_DECAY = 0.980;
        recentMiningRate.replaceAll((pos, rate) -> rate * MINING_RATE_DECAY);
        recentMiningRate.entrySet().removeIf(e -> e.getValue() < 0.01);

        // Traversal exposure relaxes on the same integration cadence as substrate.
        decayTraversalExposure();

        // Stage every loaded candidate from the frozen snapshot, in candidate order. A stager
        // returning null means "skip" (unloaded chunk); the cursor still advances.
        long telemetryTick;
        try {
            epoch.stageRemaining((pos, snapshot) -> {
                if (!world.isChunkLoaded(pos.x, pos.z)) {
                    return null;
                }
                return computeNextSubstrateState(world, pos, snapshot.asMap(), parameters);
            });

            telemetryTick = TensionTraceClock.getServerTick();
            epoch.commit(
                (pos, next) -> applyIntegratedSubstrateState(world, pos, next, telemetryTick),
                telemetryTick);
        } catch (RuntimeException failure) {
            // Never leave an epoch open: a later tick must not inherit a half-staged epoch.
            if (epoch.state() == IntegrationEpoch.State.OPEN) {
                epoch.abort();
            }
            throw failure;
        } finally {
            finishIntegrationEpoch(epoch);
        }

        if (epoch.stagedCount() > 0) {
            // Publish the completed epoch's state atomically for downstream readers.
            publishEpochSnapshot(epoch.epochId(), telemetryTick);
            markDirty();
        }

        // Modal integration pass (after general substrate)
        if (UTDConfig.modalEnabled) {
            long modalStart = System.nanoTime();
            ModalParams modalParams = new ModalParams();
            boolean anyModalUpdated = false;
            for (ChunkPos pos : candidates) {
                if (!world.isChunkLoaded(pos.x, pos.z)) {
                    continue;
                }
                ModalState modal = getOrCreateModalState(pos);
                modal.integrateStep(modalParams);
                touch(pos);
                anyModalUpdated = true;
            }
            long modalElapsedNs = System.nanoTime() - modalStart;
            com.utdmod.experiment.ExperimentLogger.recordModalIntegrationTiming(modalElapsedNs);
            if (anyModalUpdated) {
                markDirty();
            }
        }

        // Semantic snapshots after substrate apply + modal step so values share one phase.
        // Contract: integration_phase = post_substrate_post_modal (modal may be null/absent
        // when modalEnabled is false — then aspect maps are empty).
        final boolean semanticTelemetryOn = SemanticTelemetry.isEnabled();
        if (semanticTelemetryOn && epoch.stagedCount() > 0) {
            for (Map.Entry<ChunkPos, SubstrateState> entry : epoch.stagedView().entrySet()) {
                ChunkPos cp = entry.getKey();
                SemanticTelemetry.recordFieldSnapshot(SemanticFieldSnapshot.from(
                    telemetryTick, cp.x, cp.z, entry.getValue(), modalStates.get(cp),
                    SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL));
            }
        }
    }

    /**
     * Compute the next state for one candidate from the frozen epoch snapshot.
     *
     * <p>This is the exact body of the previous inline compute loop, extracted so the epoch can
     * stage it without changing values or ordering.
     */
    private SubstrateState computeNextSubstrateState(ServerWorld world, ChunkPos pos,
                                                     Map<ChunkPos, SubstrateState> snapshot,
                                                     ParameterSet parameters) {
        SubstrateState current = snapshot.get(pos);
        if (current == null) {
            current = new SubstrateState();
        }
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, current, snapshot);
        double incomingTransport = SubstrateTransport.computeIncoming(pos, current, parameters, snapshot);
        double absoluteThroughput = SubstrateTransport.computeAbsoluteThroughput(
            pos, current, parameters, snapshot);
        RegionalBaseline.AspectHistoryLookup aspectLookup = samplePos -> {
            ModalState m = modalStates.get(samplePos);
            return m == null ? 0.0 : m.meanExposure();
        };
        double regionalBaseline = RegionalBaseline.mooreNeighborhoodTarget(
            pos, current, snapshot::get, aspectLookup,
            parameters.baselineAspectHistoryWeight, parameters.baselineRegionRadius);
        ModalState localModal = modalStates.get(pos);
        double aspectExposure = localModal == null ? 0.0 : localModal.meanExposure();
        double externalInput = consumeInstantaneousImpulse(pos);
        if (UTDConfig.substrateGameplayTuningEnabled) {
            externalInput += UTDConfig.substrateLocalTensionBias * getLocalTension(pos);
        }
        // Extent accrual for this integration step (D-4 fix): consume pending block-removal
        // equivalents and pass them into the substrate state for the bounded E ledger.
        double extentBlocks = consumePendingExtent(pos);
        // AWE-3: sample the endogenous ecological contribution exactly once for this chunk
        // on this integration step. A null/absent provider yields NONE, which is bit-exact
        // with the uncoupled baseline.
        EndogenousSource endogenous = EndogenousCoupling.sample(world, pos);
        return current.integrateCopy(
            externalInput, incomingTransport, absoluteThroughput, regionalBaseline,
            aspectExposure, stencil, parameters, endogenous, null, extentBlocks);
    }

    /**
     * Apply one staged state and its bookkeeping. This is the exact body of the previous inline
     * apply loop, extracted so the epoch commits atomically through one committer.
     */
    private void applyIntegratedSubstrateState(ServerWorld world, ChunkPos pos,
                                               SubstrateState next, long telemetryTick) {
        SubstrateState previous = substrateBoundary.replace(pos, next, "integration_apply");
        if (previous != null) previous.setMutationListener(null);
        TensionManager.removeMetricContribution(metricContributions.remove(pos));
        trackMetricContribution(pos, next);
        touch(pos);
        ExperimentLogger.logSubstrateSnapshot(telemetryTick, world, pos, next);
        // Patch B: per-step forced snapshot for designated diagnostic chunks only.
        // The periodic guard is bypassed for these chunks so every integration step is visible.
        if (ExperimentLogger.isDiagnosticChunk(pos)) {
            ExperimentLogger.logSubstrateSnapshot(telemetryTick, world, pos, next, true);
        }
        if (Boolean.getBoolean("utd.diag.substrate")) {
            DiagnosticLogs.substrateSnapshot(telemetryTick, pos, next);
        }
    }

    /**
     * @deprecated use {@link #integrateAllSubstrateStates} for tick integration.
     */
    @Deprecated
    public void updateSubstrateState(ChunkPos pos, double tension, ServerWorld world) {
        integrateAllSubstrateStates(world, List.of(pos));
    }

    public void tickContaminationMemory(ChunkPos pos, double tension, long worldTick) {
        if (tension > TensionThresholds.CONTAMINATION_DECAY_GUARD) return;
        int slot = Math.floorMod(pos.x + pos.z * 31, 200);
        if (worldTick % 200 != slot) return;
        Byte lv = contaminationLevel.get(pos);
        if (lv == null || lv <= 0) return;
        if (tension < TensionThresholds.CONTAMINATION_DECAY_CLEAR) {
            contaminationLevel.put(pos, (byte) (lv - 1));
            markDirty();
        }
    }

    private void updateContaminationMemory(ChunkPos pos, double tension) {
        if (tension <= 0.0) return;
        contaminationPeak.merge(pos, tension, Math::max);
        byte lv = contaminationLevel.getOrDefault(pos, (byte) 0);
        if (tension >= TensionThresholds.CONTAMINATION_HEAVY_THRESHOLD) {
            contaminationLevel.put(pos, (byte) 2);
        } else if (tension >= TensionThresholds.CONTAMINATION_MEDIUM_THRESHOLD) {
            contaminationLevel.put(pos, (byte) Math.max(1, lv));
        }
    }

    /**
     * Record access to a chunk for TTL-based pruning.
     */
    private void touch(ChunkPos pos) {
        if (pos == null) return;
        lastAccessMs.put(pos, System.currentTimeMillis());
        lastAccessWorldTicks.put(pos, currentWorldTick);
    }

    /**
     * Prune entries not touched within the given world-time budget (D-7 fix, 2026-12-03).
     *
     * <p>Retention is measured in <em>world time</em> (monotonic per world, persisted by
     * vanilla): server shutdown/downtime does not consume the budget, and an unloaded
     * chunk's frozen state survives restarts. Chunks never touched in world time
     * (migrated records) are treated as touched at load.
     *
     * <p>Guards (world ticks): base timeout as passed by the caller; high derived
     * tension (≥ {@link TensionThresholds#PRUNE_HIGH_TENSION_GUARD}) extends to
     * 12 in-game days; contamination level 1/2 extends to 15/18 in-game days.
     * One in-game day = 24,000 world ticks.
     */
    public int pruneInactiveWorld(long timeoutTicks) {
        if (timeoutTicks <= 0) return 0;
        long now = currentWorldTick;
        int removed = 0;
        java.util.List<ChunkPos> toRemove = new java.util.ArrayList<>();
        for (java.util.Map.Entry<ChunkPos, Long> e : lastAccessWorldTicks.entrySet()) {
            ChunkPos pos = e.getKey();
            long last = e.getValue() != null ? e.getValue() : 0L;
            long age = now - last;
            if (age < 0) age = 0;
            SubstrateState ss = substrateBoundary.get(pos);
            double t = ss != null ? SubstrateObservationModel.computeLocalTension(ss) : 0.0;
            int cLv = getContaminationLevel(pos);
            long effectiveTimeout = timeoutTicks;
            if (t >= TensionThresholds.PRUNE_HIGH_TENSION_GUARD) {
                effectiveTimeout = Math.max(effectiveTimeout, 12L * 24000L);
            }
            if (cLv >= 2) {
                effectiveTimeout = Math.max(effectiveTimeout, 18L * 24000L);
            } else if (cLv >= 1) {
                effectiveTimeout = Math.max(effectiveTimeout, 15L * 24000L);
            }
            if (age > effectiveTimeout) toRemove.add(pos);
        }
        for (ChunkPos pos : toRemove) {
            SubstrateState removedState = substrateBoundary.remove(pos, "ttl_prune");
            if (removedState != null) removedState.setMutationListener(null);
            TensionManager.removeMetricContribution(metricContributions.remove(pos));
            chunkStates.remove(pos);
            recentMiningRate.remove(pos);
            stormActive.remove(pos);
            lastAccessMs.remove(pos);
            lastAccessWorldTicks.remove(pos);
            contaminationPeak.remove(pos);
            contaminationLevel.remove(pos);
            instantaneousImpulses.remove(pos);
            pendingExtentBlocks.remove(pos);
            modalStates.remove(pos);
            traversalExposure.remove(pos);
            traversalAxisX.remove(pos);
            traversalAxisZ.remove(pos);
            spatialTraffic.remove(pos);
            removed++;
        }
        if (removed > 0) {
            markDirty();
            TensionTraceLogger.traceSystem(
                TensionTraceClock.getServerTick(), "CHUNK_PRUNE",
                "removed=" + removed + " timeoutTicks=" + timeoutTicks + " worldTick=" + now,
                TensionManager.getTension(), "ttl_prune");
        }
        return removed;
    }

    /**
     * Wall-clock prune (legacy). Retained for compatibility with older call sites and
     * tests; the production scheduler now calls {@link #pruneInactiveWorld}. Chunks
     * without a wall-clock stamp are compared against load time.
     */
    public int pruneInactive(long timeoutMs) {
        if (timeoutMs <= 0) return 0;
        long now = System.currentTimeMillis();
        int removed = 0;
        java.util.List<ChunkPos> toRemove = new java.util.ArrayList<>();
        for (java.util.Map.Entry<ChunkPos, Long> e : lastAccessMs.entrySet()) {
            ChunkPos pos = e.getKey();
            long age = now - e.getValue();
            // Use derived tension for TTL extension
            SubstrateState ss = substrateBoundary.get(pos);
            double t = ss != null ? SubstrateObservationModel.computeLocalTension(ss) : 0.0;
            int cLv = getContaminationLevel(pos);
            long effectiveTimeout = timeoutMs;
            if (t >= TensionThresholds.PRUNE_HIGH_TENSION_GUARD) effectiveTimeout = Math.max(effectiveTimeout, 4L * 60L * 60L * 1000L);
            if (cLv >= 2)  effectiveTimeout = Math.max(effectiveTimeout, 6L * 60L * 60L * 1000L);
            else if (cLv >= 1) effectiveTimeout = Math.max(effectiveTimeout, 5L * 60L * 60L * 1000L);
            if (age > effectiveTimeout) toRemove.add(pos);
        }
        for (ChunkPos pos : toRemove) {
            SubstrateState removedState = substrateBoundary.remove(pos, "ttl_prune");
            if (removedState != null) removedState.setMutationListener(null);
            TensionManager.removeMetricContribution(metricContributions.remove(pos));
            chunkStates.remove(pos);
            recentMiningRate.remove(pos);
            stormActive.remove(pos);
            lastAccessMs.remove(pos);
            lastAccessWorldTicks.remove(pos);
            contaminationPeak.remove(pos);
            contaminationLevel.remove(pos);
            instantaneousImpulses.remove(pos);
            pendingExtentBlocks.remove(pos);
            modalStates.remove(pos);
            traversalExposure.remove(pos);
            traversalAxisX.remove(pos);
            traversalAxisZ.remove(pos);
            spatialTraffic.remove(pos);
            removed++;
        }
        if (removed > 0) {
            markDirty();
            TensionTraceLogger.traceSystem(
                TensionTraceClock.getServerTick(), "CHUNK_PRUNE",
                "removed=" + removed + " timeoutMs=" + timeoutMs,
                TensionManager.getTension(), "ttl_prune");
        }
        return removed;
    }

    private void triggerStateTransitionEffects(ServerWorld world, ChunkPos pos, ChunkState oldState, ChunkState newState) {
        if (newState == ChunkState.FRACTURED && oldState != ChunkState.DECOUPLED) {
            // Spawn smoke particles in the chunk when it becomes FRACTURED
            for (int i = 0; i < 5; i++) {
                double x = (pos.x << 4) + world.random.nextDouble() * 16;
                double z = (pos.z << 4) + world.random.nextDouble() * 16;
                double y = world.getTopY() + 10; // Above ground level
                // Note: In a real implementation, you'd send particle packets to clients
                // For now, just log
                System.out.printf("[UTDMod] FRACTURED effect: smoke at %.1f, %.1f, %.1f%n", x, y, z);
            }
        }
    }

    private ChunkState calculateState(double tension, ChunkState current) {
        if (tension <= 0) return ChunkState.STABLE;
        if (tension >= T3) return ChunkState.DECOUPLED;
        if (current == ChunkState.DECOUPLED && tension >= T3 - STATE_HYSTERESIS) {
            return ChunkState.DECOUPLED;
        }
        if (tension >= T2) return ChunkState.FRACTURED;
        if (current == ChunkState.FRACTURED && tension >= T2 - STATE_HYSTERESIS) {
            return ChunkState.FRACTURED;
        }
        if (tension >= T1) return ChunkState.STRAINED;
        if (current == ChunkState.STRAINED && tension >= T1 - STATE_HYSTERESIS) {
            return ChunkState.STRAINED;
        }
        return ChunkState.STABLE;
    }

    @Override
    public NbtCompound writeNbt(NbtCompound nbt) {
        NbtList chunkList = new NbtList();

        // Serialize the UNION of every per-chunk map. The previous implementation iterated only
        // the substrate map, so a valid chunk-only record (legacy localTensions / chunk-state-only)
        // was silently dropped on the first save after load.
        Set<ChunkPos> positions = new LinkedHashSet<>();
        positions.addAll(substrateBoundary.readOnlyView().keySet());
        positions.addAll(chunkStates.keySet());
        positions.addAll(recentMiningRate.keySet());
        positions.addAll(stormActive.keySet());
        positions.addAll(contaminationPeak.keySet());
        positions.addAll(contaminationLevel.keySet());
        positions.addAll(modalStates.keySet());
        positions.addAll(lastAccessMs.keySet());
        positions.addAll(traversalExposure.keySet());
        positions.addAll(traversalAxisX.keySet());
        positions.addAll(traversalAxisZ.keySet());
        positions.addAll(spatialTraffic.keySet());

        // Stable ordering makes repeated saves deterministic for the same live state.
        List<ChunkPos> ordered = new ArrayList<>(positions);
        ordered.sort(Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z));

        for (ChunkPos pos : ordered) {
            SubstrateState ss = substrateBoundary.get(pos);
            NbtCompound chunkNbt = new NbtCompound();
            chunkNbt.putInt("x", pos.x);
            chunkNbt.putInt("z", pos.z);
            // Read the map directly: getChunkState() calls touch(), and a save must not mutate
            // live simulation/retention state.
            chunkNbt.putInt("state", chunkStates.getOrDefault(pos, ChunkState.STABLE).ordinal());
            chunkNbt.putDouble("miningRate", recentMiningRate.getOrDefault(pos, 0.0));
            chunkNbt.putDouble("cPeak", contaminationPeak.getOrDefault(pos, 0.0));
            chunkNbt.putByte("cLv", contaminationLevel.getOrDefault(pos, (byte) 0));
            chunkNbt.putBoolean("stormActive", stormActive.getOrDefault(pos, false));
            Long access = lastAccessMs.get(pos);
            if (access != null) {
                chunkNbt.putLong(LAST_ACCESS_KEY, access);
            }
            chunkNbt.putInt(CONTRACT_VERSION_KEY, FIELD_CONTRACT_VERSION);

            double tExposure = traversalExposure.getOrDefault(pos, 0.0);
            if (tExposure > 0.0 || traversalAxisX.containsKey(pos) || traversalAxisZ.containsKey(pos)) {
                chunkNbt.putDouble("tExposure", tExposure);
                chunkNbt.putDouble("tAxisX", traversalAxisX.getOrDefault(pos, 0.0));
                chunkNbt.putDouble("tAxisZ", traversalAxisZ.getOrDefault(pos, 0.0));
            }

            // Spatial traffic ledger (contract v4+). Sparse: only populated cells are emitted,
            // and an entirely empty ledger emits nothing (the correct "no attributed traffic"
            // representation for v1–v3 records).
            SpatialTrafficLedger spatial = spatialTraffic.get(pos);
            if (spatial != null && !spatial.isEmpty()) {
                chunkNbt.put("spatialTraffic", spatial.toNbt());
            }

            if (ss != null) {
                chunkNbt.putDouble("sActivation", ss.getActivation());
                chunkNbt.putDouble("sMemory", ss.getMemory());
                chunkNbt.putDouble("sTransport", ss.getTransport());
                chunkNbt.putDouble("sFieldDepth", ss.getFieldDepth());
                chunkNbt.putDouble("sBaseline", ss.getBaseline());
                chunkNbt.putDouble("sExternalInput", ss.getExternalInput());
                chunkNbt.putDouble("sReadiness", ss.getReadiness());
                chunkNbt.putDouble("sRadius", ss.getRadius());
                chunkNbt.putDouble("sCapacity", ss.getCapacity());
                chunkNbt.putDouble("sPeakActivation", ss.getPeakActivation());
                chunkNbt.putDouble("sConvergence", ss.getConvergence());
                chunkNbt.putDouble("sResistance", ss.getStructuralResistance());
                chunkNbt.putDouble("sMemoryTimer", ss.getMemoryTimerSeconds());
                chunkNbt.putDouble("sStabilityTimer", ss.getStabilityTimerSeconds());
                chunkNbt.putDouble("sBurstEwma", ss.getBurstEwma());
                chunkNbt.putDouble("sActivationExposure", ss.getActivationExposure());
                chunkNbt.putDouble("sFlowExposure", ss.getFlowExposure());
                // Extent ledger E (contract v5, D-4 fix). Absent on v1-v4 records = 0.
                chunkNbt.putDouble("sExtent", ss.getExtent());
                // World-time last access (D-7 fix). Absent on v1-v4 records: load-time migration.
                Long accessWorld = lastAccessWorldTicks.get(pos);
                if (accessWorld != null) {
                    chunkNbt.putLong("lastAccessWorldTicks", accessWorld);
                }
            }

            // Modal state is part of the existing record. UTDConfig.modalEnabled gates modal
            // simulation/input, not the durability of state that has already been recorded.
            // Dropping it here made a config change destructive.
            ModalState modal = modalStates.get(pos);
            if (modal != null) {
                chunkNbt.put("modal", modal.toNbt());
            }

            chunkList.add(chunkNbt);
        }

        // Unsupported records are re-emitted byte-for-byte so a save cycle cannot destroy data
        // written by a newer/unknown schema.
        for (NbtCompound quarantined : quarantinedChunks) {
            chunkList.add(quarantined.copy());
        }

        nbt.put("substrateChunks", chunkList);
        if (skeletonContributions.workingSize() > 0 || skeletonContributions.publishedSize() > 0) {
            nbt.put("skeletonContributions", skeletonContributions.toNbt());
        }
        return nbt;
    }

    public static ChunkTensionData fromNbt(NbtCompound nbt) {
        ChunkTensionData data = new ChunkTensionData();
        // Support both current and legacy list keys for forward/backward compat on load.
        NbtList chunkList = nbt.contains("substrateChunks")
            ? nbt.getList("substrateChunks", 10)
            : nbt.getList("localTensions", 10);
        long loadTimeMs = System.currentTimeMillis();

        for (int i = 0; i < chunkList.size(); i++) {
            NbtCompound chunkNbt = chunkList.getCompound(i);

            Integer contractVersion = readContractVersion(chunkNbt);
            if (contractVersion == null) {
                data.quarantine(chunkNbt, "unsupported_or_malformed_contract_version");
                continue;
            }
            if (!chunkNbt.contains("x", NbtElement.INT_TYPE)
                || !chunkNbt.contains("z", NbtElement.INT_TYPE)) {
                data.quarantine(chunkNbt, "missing_or_non_integer_coordinates");
                continue;
            }

            int x = chunkNbt.getInt("x");
            int z = chunkNbt.getInt("z");
            ChunkPos pos = new ChunkPos(x, z);
            int stateOrdinal = chunkNbt.getInt("state");
            // D1 fix: Validate stateOrdinal bounds before accessing enum values array
            ChunkState state;
            if (stateOrdinal >= 0 && stateOrdinal < ChunkState.values().length) {
                state = ChunkState.values()[stateOrdinal];
            } else {
                // Fallback to STABLE for invalid ordinals (negative, out-of-range, or missing)
                // This prevents ArrayIndexOutOfBoundsException on corrupted or hand-edited saves
                state = ChunkState.STABLE;
            }
            data.chunkStates.put(pos, state);
            // D2 fix: Validate miningRate is finite before storing
            double miningRate = chunkNbt.getDouble("miningRate");
            if (Double.isFinite(miningRate) && miningRate > 0) {
                data.recentMiningRate.put(pos, miningRate);
            }
            if (chunkNbt.getBoolean("stormActive")) data.stormActive.put(pos, true);
            // D2 fix: Validate cPeak is finite before storing
            if (chunkNbt.contains("cPeak")) {
                double cPeak = chunkNbt.getDouble("cPeak");
                if (Double.isFinite(cPeak)) {
                    data.contaminationPeak.put(pos, cPeak);
                }
            }
            if (chunkNbt.contains("cLv")) data.contaminationLevel.put(pos, chunkNbt.getByte("cLv"));

            // TTL metadata: preserve the persisted access time. Loading does NOT reset age.
            // A legacy record without a timestamp is migrated explicitly to load time (the
            // earliest time this process could know about the chunk), never to zero.
            long accessMs = loadTimeMs;
            if (chunkNbt.contains(LAST_ACCESS_KEY, NbtElement.LONG_TYPE)) {
                long persisted = chunkNbt.getLong(LAST_ACCESS_KEY);
                if (persisted > 0) {
                    accessMs = persisted;
                }
            }
            data.lastAccessMs.put(pos, accessMs);
            // World-time access stamp (contract v5, D-7 fix). Absent on older records:
            // stamp 0 and let the first world-clock push backfill to load-time world
            // ticks (one-time migration; wall-clock values cannot be mapped to world
            // time, so the chunk receives a full new-TTL budget).
            long accessWorld = 0L;
            if (chunkNbt.contains("lastAccessWorldTicks", NbtElement.LONG_TYPE)) {
                long persisted = chunkNbt.getLong("lastAccessWorldTicks");
                if (persisted > 0) {
                    accessWorld = persisted;
                }
            }
            data.lastAccessWorldTicks.put(pos, accessWorld);

            // Traversal ledger (contract v3+). Missing keys on v1/v2 records mean
            // "no recorded traffic", which is the correct lossless-enough migration.
            if (chunkNbt.contains("tExposure", NbtElement.DOUBLE_TYPE)) {
                double exposure = chunkNbt.getDouble("tExposure");
                double axisX = chunkNbt.contains("tAxisX", NbtElement.DOUBLE_TYPE)
                    ? chunkNbt.getDouble("tAxisX") : 0.0;
                double axisZ = chunkNbt.contains("tAxisZ", NbtElement.DOUBLE_TYPE)
                    ? chunkNbt.getDouble("tAxisZ") : 0.0;
                if (Double.isFinite(exposure) && exposure > 0.0) {
                    data.traversalExposure.put(pos, exposure);
                }
                if (Double.isFinite(axisX) && axisX > 0.0) {
                    data.traversalAxisX.put(pos, axisX);
                }
                if (Double.isFinite(axisZ) && axisZ > 0.0) {
                    data.traversalAxisZ.put(pos, axisZ);
                }
            }

            // Spatial traffic ledger (contract v4+). Missing key on v1–v3 records means
            // "no attributed traffic", the correct lossless-enough migration.
            if (chunkNbt.contains("spatialTraffic", NbtElement.COMPOUND_TYPE)) {
                SpatialTrafficLedger ledger =
                    SpatialTrafficLedger.fromNbt(chunkNbt.getCompound("spatialTraffic"));
                if (!ledger.isEmpty()) {
                    data.spatialTraffic.put(pos, ledger);
                }
            }

            if (chunkNbt.contains("sActivation")) {
                // D2 fix: Validate all substrate state values are finite before using them
                double sActivation = chunkNbt.getDouble("sActivation");
                double sMemory = chunkNbt.getDouble("sMemory");
                double sTransport = chunkNbt.getDouble("sTransport");
                double sFieldDepth = chunkNbt.getDouble("sFieldDepth");
                double sBaseline = chunkNbt.contains("sBaseline") ? chunkNbt.getDouble("sBaseline") : 0.0;

                // Default to 0.0 for non-finite substrate state values
                if (!Double.isFinite(sActivation)) sActivation = 0.0;
                if (!Double.isFinite(sMemory)) sMemory = 0.0;
                if (!Double.isFinite(sTransport)) sTransport = 0.0;
                if (!Double.isFinite(sFieldDepth)) sFieldDepth = 0.0;
                if (!Double.isFinite(sBaseline)) sBaseline = 0.0;

                SubstrateState loaded = new SubstrateState(sActivation, sMemory, sTransport, sFieldDepth, sBaseline);

                // D2 fix: Validate derived observables and metadata are finite before restoring
                double sExternalInput = chunkNbt.contains("sExternalInput") ? chunkNbt.getDouble("sExternalInput") : 0.0;
                double sReadiness = chunkNbt.contains("sReadiness") ? chunkNbt.getDouble("sReadiness") : loaded.getReadiness();
                double sRadius = chunkNbt.contains("sRadius") ? chunkNbt.getDouble("sRadius") : loaded.getRadius();
                double sCapacity = chunkNbt.contains("sCapacity") ? chunkNbt.getDouble("sCapacity") : loaded.getCapacity();
                double sPeakActivation = chunkNbt.contains("sPeakActivation") ? chunkNbt.getDouble("sPeakActivation") : loaded.getPeakActivation();
                double sConvergence = chunkNbt.contains("sConvergence") ? chunkNbt.getDouble("sConvergence") : loaded.getConvergence();
                // Missing sResistance → neutral 0.5 (field contract). Explicit 0.0 is preserved.
                double sResistance = chunkNbt.contains("sResistance") ? chunkNbt.getDouble("sResistance") : 0.5;

                // Default to constructor-calculated values for non-finite derived observables
                if (!Double.isFinite(sExternalInput)) sExternalInput = 0.0;
                if (!Double.isFinite(sReadiness)) sReadiness = loaded.getReadiness();
                if (!Double.isFinite(sRadius)) sRadius = loaded.getRadius();
                if (!Double.isFinite(sCapacity)) sCapacity = loaded.getCapacity();
                if (!Double.isFinite(sPeakActivation)) sPeakActivation = loaded.getPeakActivation();
                if (!Double.isFinite(sConvergence)) sConvergence = loaded.getConvergence();
                if (!Double.isFinite(sResistance)) sResistance = 0.5;

                double sMemoryTimer = chunkNbt.contains("sMemoryTimer") ? chunkNbt.getDouble("sMemoryTimer") : 0.0;
                double sStabilityTimer = chunkNbt.contains("sStabilityTimer") ? chunkNbt.getDouble("sStabilityTimer") : 0.0;
                double sBurstEwma = chunkNbt.contains("sBurstEwma") ? chunkNbt.getDouble("sBurstEwma") : 0.0;
                double sActivationExposure = chunkNbt.contains("sActivationExposure")
                    ? chunkNbt.getDouble("sActivationExposure") : 0.0;
                double sFlowExposure = chunkNbt.contains("sFlowExposure")
                    ? chunkNbt.getDouble("sFlowExposure") : 0.0;
                if (!Double.isFinite(sMemoryTimer)) sMemoryTimer = 0.0;
                if (!Double.isFinite(sStabilityTimer)) sStabilityTimer = 0.0;
                if (!Double.isFinite(sBurstEwma)) sBurstEwma = 0.0;
                if (!Double.isFinite(sActivationExposure)) sActivationExposure = 0.0;
                if (!Double.isFinite(sFlowExposure)) sFlowExposure = 0.0;
                // Extent ledger E (contract v5, D-4 fix). v1-v4 records migrate to 0:
                // no physical extent was recorded under the old schema.
                double sExtent = chunkNbt.contains("sExtent")
                    ? chunkNbt.getDouble("sExtent") : 0.0;
                if (!Double.isFinite(sExtent) || sExtent < 0.0) sExtent = 0.0;
                if (sExtent > 1.0) sExtent = 1.0;

                loaded.restoreFromPersistence(sActivation, sMemory, sTransport, sFieldDepth, sBaseline,
                                               sExternalInput, sReadiness, sRadius, sCapacity,
                                               sPeakActivation, sConvergence, sResistance,
                                               sMemoryTimer, sStabilityTimer, sBurstEwma,
                                               sActivationExposure, sFlowExposure, sExtent);
                data.substrateBoundary.restore(pos, loaded, "nbt_restore");
            } else {
                // Legacy chunk-only record: keep the chunk metadata but never fabricate
                // substrate values. fromNbt must not create a SubstrateState out of absent fields.
            }

            // Modal state loading is independent of substrate presence and of modalEnabled.
            // v1→v2 field migration happens inside ModalState.fromNbt.
            if (chunkNbt.contains("modal")) {
                data.modalStates.put(pos, ModalState.fromNbt(chunkNbt.getCompound("modal")));
            }
            // If "modal" key is absent: no ModalState entry created.
            // getOrCreateModalState() will return a fresh zero-initialized ModalState.
        }
        if (nbt.contains("skeletonContributions", NbtElement.COMPOUND_TYPE)) {
            SkeletonContributionLedger restored = SkeletonContributionLedger.fromNbt(
                nbt.getCompound("skeletonContributions"));
            for (SkeletonContribution entry : restored.workingEntries()) {
                data.skeletonContributions.acceptRestored(entry);
            }
        }
        return data;
    }

    /**
     * @return the supported contract version, or {@code null} when the record must be quarantined
     */
    private static Integer readContractVersion(NbtCompound chunkNbt) {
        if (!chunkNbt.contains(CONTRACT_VERSION_KEY)) {
            // Unversioned legacy records are the original v1 contract.
            return MIN_SUPPORTED_CONTRACT_VERSION;
        }
        if (!chunkNbt.contains(CONTRACT_VERSION_KEY, NbtElement.INT_TYPE)) {
            return null; // malformed type
        }
        int version = chunkNbt.getInt(CONTRACT_VERSION_KEY);
        if (version < MIN_SUPPORTED_CONTRACT_VERSION || version > FIELD_CONTRACT_VERSION) {
            return null; // unsupported older or future schema
        }
        return version;
    }

    private void quarantine(NbtCompound chunkNbt, String reason) {
        quarantinedChunks.add(chunkNbt.copy());
        int x = chunkNbt.contains("x", NbtElement.INT_TYPE) ? chunkNbt.getInt("x") : Integer.MIN_VALUE;
        int z = chunkNbt.contains("z", NbtElement.INT_TYPE) ? chunkNbt.getInt("z") : Integer.MIN_VALUE;
        String version = chunkNbt.contains(CONTRACT_VERSION_KEY)
            ? chunkNbt.get(CONTRACT_VERSION_KEY).toString()
            : "missing";
        DiagnosticLogs.persistenceQuarantine(reason, x, z, version);
    }
}
