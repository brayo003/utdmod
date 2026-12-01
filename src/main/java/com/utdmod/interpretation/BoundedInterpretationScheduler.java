package com.utdmod.interpretation;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TickBudget;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Bounded, resumable interpretation scheduler.
 *
 * <p>Each substrate epoch commit triggers a new interpretation job via {@link #onSubstrateCommit}.
 * The job holds a frozen snapshot of the published substrate state and processes positions in
 * deterministic bounded slices across server ticks. When all positions are processed the result
 * is atomically committed to {@link InterpretationService#LATEST}.
 *
 * <p>Stale-state contract:
 * <ul>
 *   <li>Consumers always receive the last <em>fully completed</em> interpretation snapshot.</li>
 *   <li>A newer substrate epoch supersedes the current in-progress job. The in-progress (partial)
 *       map is discarded. The previous completed snapshot is retained until the new job commits.</li>
 *   <li>The substrate epoch ID from which the snapshot was derived is recorded and exposed.</li>
 *   <li>Consumers can compare {@link #publishedSubstrateEpoch()} against
 *       {@link ChunkTensionData#getPublishedEpochId()} to detect staleness.</li>
 *   <li>A partially completed interpretation is never presented as current.</li>
 * </ul>
 *
 * <p>Server-thread only. Not thread-safe.
 */
public final class BoundedInterpretationScheduler {

    /** Default slice budget (positions per tick). Chosen to keep interpretation under ~2 ms/tick. */
    public static final int DEFAULT_BUDGET = 128;

    private final ServerWorld world;
    private final ChunkTensionData data;
    private final BehaviorSelector selector;
    private final int budget;
    private final java.util.function.BiPredicate<Integer, Integer> isLoadedPredicate;

    public BoundedInterpretationScheduler(ServerWorld world, ChunkTensionData data,
                                          BehaviorSelector selector, int budget) {
        this.world    = world;
        this.data     = data;
        this.selector = selector;
        this.budget   = Math.max(1, budget);
        this.isLoadedPredicate = world != null
            ? (x, z) -> world.isChunkLoaded(x, z)
            : (x, z) -> false;
    }

    /** Package-private constructor for unit tests — supply an explicit chunk-loaded predicate. */
    BoundedInterpretationScheduler(java.util.function.BiPredicate<Integer, Integer> isLoadedPredicate,
                                   ChunkTensionData data, BehaviorSelector selector, int budget) {
        this.world             = null;
        this.data              = data;
        this.selector          = selector;
        this.budget            = Math.max(1, budget);
        this.isLoadedPredicate = isLoadedPredicate;
    }

    // ---- Active job ----
    private List<ChunkPos> jobPositions;
    private Map<ChunkPos, SubstrateState> jobSnapshot;
    private long jobSubstrateEpoch;
    private long jobStartTick;
    private int cursor;
    /** In-progress (not yet committed) results. */
    private Map<ChunkPos, ChunkInterpretation> inProgress;

    // ---- Published result ----
    private volatile Map<ChunkPos, ChunkInterpretation> published = Map.of();
    private volatile long publishedSubstrateEpoch;
    private volatile long publishedTick;

    // ---- Observability ----
    private long committedJobs;
    private long supersededJobs;
    private long totalSlices;
    private long totalPositionsProcessed;
    private int maxPositionsPerSlice;
    private long maxBacklogDepth;
    private int currentBacklogDepth;

    // ---- Public lifecycle ----

    /**
     * Called immediately after a substrate epoch commits. Starts a new interpretation job.
     * If a job is already in progress, it is superseded (discarded).
     *
     * @param positions the candidate list from the committed epoch
     * @param substrateEpoch the epoch ID of the just-committed substrate epoch
     * @param tick current server tick
     */
    public void onSubstrateCommit(List<ChunkPos> positions,
                                  Map<ChunkPos, SubstrateState> snapshot,
                                  long substrateEpoch, long tick) {
        if (jobPositions != null) {
            // A job was in progress — supersede it.
            supersededJobs++;
        }
        jobPositions      = positions;
        jobSnapshot       = snapshot;
        jobSubstrateEpoch = substrateEpoch;
        jobStartTick      = tick;
        cursor            = 0;
        inProgress        = new HashMap<>(positions.size() * 2);

        currentBacklogDepth = 1;
        maxBacklogDepth = Math.max(maxBacklogDepth, currentBacklogDepth);
    }

    /**
     * Run one bounded slice. Returns true if the job committed on this call.
     * Records work units in {@link TickBudget}.
     */
    public boolean runSlice(long tick) {
        if (jobPositions == null) return false;

        int limit = Math.min(cursor + budget, jobPositions.size());
        int processed = 0;
        long t0 = System.nanoTime();

        while (cursor < limit) {
            ChunkPos pos = jobPositions.get(cursor++);
            if (!isLoadedPredicate.test(pos.x, pos.z)) continue;
            SubstrateState substrate = jobSnapshot.get(pos);
            if (substrate == null) continue;

            BehaviorSelector.ChunkPosKey key = new BehaviorSelector.ChunkPosKey(pos.x, pos.z);
            int persistence = selector.persistenceFor(key);
            SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                pos, substrate, jobSnapshot);
            GameplayIntent candidate = SubstrateInterpretationEngine.inferIntent(
                tick, pos, substrate, semantics, persistence);
            GameplayIntent intent = selector.select(tick, key, candidate);

            ModalSemantics modalSemantics = null;
            if (UTDConfig.modalEnabled) {
                ModalState modal = data.getModalState(pos);
                modalSemantics = ModalInterpretationEngine.compute(modal);
            }

            ChunkInterpretation interp = new ChunkInterpretation(
                pos, substrate, SpatialStencil.fromChunkNeighbors(pos, substrate, jobSnapshot),
                semantics, intent, modalSemantics,
                data.getTraversalExposure(pos), data.getTraversalAxisX(pos),
                data.getTraversalAxisZ(pos));
            inProgress.put(pos, interp);
            ExperimentLogger.logInterpretationSnapshot(tick, world, interp);
            processed++;
        }

        long nanos = System.nanoTime() - t0;
        totalSlices++;
        totalPositionsProcessed += processed;
        maxPositionsPerSlice = Math.max(maxPositionsPerSlice, processed);
        TickBudget.record(TickBudget.Subsystem.INTERPRETATION, processed);
        TickBudget.recordDuration(nanos);

        if (cursor >= jobPositions.size()) {
            commit(tick);
            return true;
        }
        return false;
    }

    /**
     * Reset state for a world that is unloading.
     */
    public void clearWorld() {
        jobPositions  = null;
        jobSnapshot   = null;
        inProgress    = null;
        cursor        = 0;
        currentBacklogDepth = 0;
    }

    // ---- Published result accessors ----

    /** Last fully committed interpretation snapshot. Never null; empty map before first commit. */
    public Map<ChunkPos, ChunkInterpretation> latest() { return published; }

    /** Substrate epoch ID of the last committed interpretation. 0 before first commit. */
    public long publishedSubstrateEpoch() { return publishedSubstrateEpoch; }

    /** Server tick at which the last interpretation was committed. */
    public long publishedTick() { return publishedTick; }

    // ---- Observability ----

    /** Whether an interpretation job is currently in progress. */
    public boolean isActive() { return jobPositions != null; }

    /** Fraction of the current job completed (0.0–1.0), or 1.0 if no job is active. */
    public double currentJobProgress() {
        if (jobPositions == null || jobPositions.isEmpty()) return 1.0;
        return (double) cursor / jobPositions.size();
    }

    /** Age of the current in-progress job in ticks. 0 if no job is active. */
    public long currentJobAgeTicks() {
        if (jobPositions == null) return 0;
        return Math.max(0, TensionTraceClock.getServerTick() - jobStartTick);
    }

    public long committedJobs()          { return committedJobs; }
    public long supersededJobs()         { return supersededJobs; }
    public long totalSlices()            { return totalSlices; }
    public long totalPositionsProcessed(){ return totalPositionsProcessed; }
    public int  maxPositionsPerSlice()   { return maxPositionsPerSlice; }
    public long maxBacklogDepth()        { return maxBacklogDepth; }
    public int  currentBacklogDepth()    { return currentBacklogDepth; }

    // ---- Internal ----

    private void commit(long tick) {
        published             = Collections.unmodifiableMap(inProgress);
        publishedSubstrateEpoch = jobSubstrateEpoch;
        publishedTick         = tick;
        committedJobs++;
        currentBacklogDepth   = 0;
        // Clear job state
        jobPositions = null;
        jobSnapshot  = null;
        inProgress   = null;
        cursor       = 0;
    }
}
