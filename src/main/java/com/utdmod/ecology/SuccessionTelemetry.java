package com.utdmod.ecology;

import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.replay.SemanticTelemetrySchema;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * S3-B observational telemetry host (observation-only; never influences simulation).
 *
 * <p>This class builds the versioned semantic records required by the S3-B observational
 * instrumentation task and funnels them through the existing opt-in
 * {@link SemanticTelemetry} buffer. It is a <em>pure observer</em>: it reads values that the
 * production decision path has already computed or is about to consume, and it never mutates
 * ecological state, never consumes an accumulator, never changes a branch condition, never
 * reorders execution, and never consumes random numbers.
 *
 * <h2>Disabled-path guarantee</h2>
 * Every builder here is called only after the caller has checked {@link #enabled()} (the same
 * {@link com.utdmod.config.UTDConfig#semanticTelemetryEnabled} gate the rest of the telemetry
 * subsystem uses). When telemetry is disabled the callers allocate no carrier and read no extra
 * world state, so the live simulation path is unchanged. When enabled, a build failure or a
 * persistence failure can never propagate into a decision: {@link SemanticTelemetry} counts and
 * swallows them.
 *
 * <h2>Missing values</h2>
 * An unavailable value is recorded as {@code null} (serialised as JSON {@code null}) and is never
 * substituted with {@code 0}. Zero is a real measured value and must not be conflated with
 * "unknown".
 */
public final class SuccessionTelemetry {
    private SuccessionTelemetry() {}

    /** Monotonic local sequence across every S3-B record emitted in this JVM session. */
    private static final AtomicLong SEQUENCE = new AtomicLong();

    public static long nextSequence() {
        return SEQUENCE.incrementAndGet();
    }

    /** True when S3-B observational telemetry is enabled. Mirrors the shared telemetry gate. */
    public static boolean enabled() {
        return SemanticTelemetry.isEnabled();
    }

    /** Shared record preamble: event name, schema version, session id, monotonic sequence. */
    private static Map<String, Object> preamble(String event) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", event);
        m.put("schema_version", SemanticTelemetrySchema.VERSION);
        m.put("session_id", SemanticTelemetry.currentSessionId());
        m.put("event_seq", nextSequence());
        return m;
    }

    private static void putIdentity(Map<String, Object> m, String dimension, Integer regionId,
                                    Integer chunkX, Integer chunkZ) {
        m.put("dimension", dimension);
        m.put("region_id", regionId);
        m.put("chunk_x", chunkX);
        m.put("chunk_z", chunkZ);
    }

    // ---------------------------------------------------------------------------------------------
    // §6.1 Local succession transition
    // ---------------------------------------------------------------------------------------------

    /** Immutable view of the succession variables relevant to a transition, captured at a point in time. */
    public record StateView(
        String stage,
        String family,
        int stageIndex,
        double degradationProgress,
        double recoveryProgress,
        double regenerationPotential,
        double groundDisturbance,
        double vegetationCondition,
        double ecologicalStability) {

        public static StateView of(SuccessionState s) {
            if (s == null) {
                return null;
            }
            return new StateView(
                s.stage().name(),
                s.stage().family().name(),
                s.stage().index(),
                s.degradationProgress(),
                s.recoveryProgress(),
                s.regenerationPotential(),
                s.groundDisturbance(),
                s.vegetationCondition(),
                s.ecologicalStability());
        }
    }

    /**
     * Records one succession update (local-unit or regional scope). {@code pre} must be captured
     * before {@link SuccessionModel#update} and {@code post} after it; the branch is the value
     * returned by the model itself, not inferred from the state delta.
     */
    public static void recordSuccessionTransition(long tick, String scope, String dimension,
                                                  Integer regionId, Integer chunkX, Integer chunkZ,
                                                  SuccessionModel.Transition branch,
                                                  double disturbanceInput, double recoverySupportInput,
                                                  StateView pre, StateView post) {
        if (!enabled() || pre == null || post == null) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        m.put("tick", tick);
        putIdentity(m, dimension, regionId, chunkX, chunkZ);
        m.put("scope", scope);
        m.put("branch", branch == null ? null : branch.name());
        m.put("disturbance_input", disturbanceInput);
        m.put("recovery_support_input", recoverySupportInput);
        m.put("branch_reason", branchReason(branch, disturbanceInput, recoverySupportInput, pre));
        m.put("recovery_progress_reset", branch == SuccessionModel.Transition.DEGRADE);
        m.put("recovery_progress_increased", post.recoveryProgress() > pre.recoveryProgress());

        m.put("pre", stateViewMap(pre));
        m.put("post", stateViewMap(post));
        SemanticTelemetry.record(m);
    }

    private static String branchReason(SuccessionModel.Transition branch, double disturbance,
                                       double support, StateView pre) {
        if (branch == null) {
            return "unavailable";
        }
        return switch (branch) {
            case NULL_STATE -> "state_absent";
            case MATURE -> "stage_mature:" + pre.stage();
            case DEGRADE -> "disturbance_positive:" + disturbance;
            case RECOVER -> "no_disturbance_and_support_positive_and_degraded:" + support
                + ",degradation=" + pre.degradationProgress();
            case HOLD -> "no_disturbance_and_no_recovery_opportunity";
        };
    }

    private static Map<String, Object> stateViewMap(StateView v) {
        Map<String, Object> s = new LinkedHashMap<>();
        s.put("stage", v.stage());
        s.put("family", v.family());
        s.put("stage_index", v.stageIndex());
        s.put("degradation_progress", v.degradationProgress());
        s.put("recovery_progress", v.recoveryProgress());
        s.put("regeneration_potential", v.regenerationPotential());
        s.put("ground_disturbance", v.groundDisturbance());
        s.put("vegetation_condition", v.vegetationCondition());
        s.put("ecological_stability", v.ecologicalStability());
        return s;
    }

    // ---------------------------------------------------------------------------------------------
    // §6.2 Disturbance decomposition
    // ---------------------------------------------------------------------------------------------

    /**
     * Records the exact disturbance-energy decomposition at the local update boundary. Every
     * contribution is recorded separately; nothing is summed before it is recorded. The logging
     * does not consume, reset or duplicate any accumulator — the caller passes the already-consumed
     * values.
     */
    public static void recordDisturbanceDecomposition(long tick, String dimension, Integer regionId,
                                                      int chunkX, int chunkZ,
                                                      Double freshDisturbanceConsumed,
                                                      Double decayingMemory,
                                                      Double neighbourPressureBeforeGate,
                                                      Double neighbourPressureAfterGate,
                                                      Double activeDisturbance,
                                                      Double additionalContribution,
                                                      String additionalSource,
                                                      Double ownSeverity,
                                                      Double neighbourMeanSeverity,
                                                      boolean gateActive) {
        if (!enabled()) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION);
        m.put("tick", tick);
        putIdentity(m, dimension, regionId, chunkX, chunkZ);
        m.put("fresh_disturbance_consumed", freshDisturbanceConsumed);
        m.put("decaying_memory", decayingMemory);
        m.put("neighbour_pressure_before_gate", neighbourPressureBeforeGate);
        m.put("neighbour_pressure_after_gate", neighbourPressureAfterGate);
        m.put("active_disturbance", activeDisturbance);
        m.put("additional_contribution", additionalContribution);
        m.put("additional_source", additionalSource);
        m.put("own_severity", ownSeverity);
        m.put("neighbour_mean_severity", neighbourMeanSeverity);
        m.put("neighbour_gate_active", gateActive);
        m.put("fresh_source", "LocalEcologyState.consumeFreshDisturbance");
        m.put("memory_source", "LocalEcologyState.localDisturbance");
        m.put("neighbour_source", "SpatialEcology.neighbourDisturbance");
        SemanticTelemetry.record(m);
    }

    // ---------------------------------------------------------------------------------------------
    // §6.3 Recovery support and regeneration
    // ---------------------------------------------------------------------------------------------

    /**
     * Records the recovery-support / regeneration eligibility decision, with the gate inputs and
     * the exact reason when support is unavailable. {@code meanSubstrateTension} is null when no
     * regional substrate state exists (recorded as null, never as zero).
     */
    public static void recordRecoverySupport(long tick, String dimension, Integer regionId,
                                             int chunkX, int chunkZ,
                                             Double meanSubstrateTension,
                                             long lowTensionTickCount,
                                             long lowTensionThreshold,
                                             Double regionalSupport,
                                             Double neighbourRecoverySupport,
                                             double localRecoverySupport,
                                             Double regenerationPotential,
                                             double strainedThreshold) {
        if (!enabled()) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_RECOVERY_SUPPORT);
        m.put("tick", tick);
        putIdentity(m, dimension, regionId, chunkX, chunkZ);
        m.put("mean_substrate_tension", meanSubstrateTension);
        m.put("low_tension_tick_count", lowTensionTickCount);
        m.put("low_tension_threshold", lowTensionThreshold);
        m.put("strained_threshold", strainedThreshold);
        m.put("regional_recovery_support", regionalSupport);
        m.put("neighbour_recovery_support", neighbourRecoverySupport);
        m.put("local_recovery_support", localRecoverySupport);
        m.put("regeneration_potential", regenerationPotential);
        boolean supportEligible = meanSubstrateTension != null && lowTensionTickCount >= lowTensionThreshold;
        m.put("support_eligible", supportEligible);
        m.put("regeneration_eligible", regenerationPotential != null && regenerationPotential > 0.0);
        m.put("rejection_reason", supportEligible ? null
            : (meanSubstrateTension == null ? "no_regional_substrate"
                : "low_tension_ticks_below_threshold"));
        SemanticTelemetry.record(m);
    }

    // ---------------------------------------------------------------------------------------------
    // §6.4 Ground restoration (kept distinct from vegetation cover)
    // ---------------------------------------------------------------------------------------------

    /** World-free eligibility/outcome carrier for one ground-restoration opportunity. */
    public static final class GroundTrace {
        public String branch;
        public boolean evaluated;
        public Boolean eligible;
        public String rejectionReason;
        /**
         * Exact source-level reason the branch was not evaluated at all (Req B). Never fabricated:
         * when the source cannot establish one the caller sets {@link #UNRESOLVED_REASON}.
         */
        public String notEvaluatedReason;
        public String selectedAction;
        public String intendedBlock;
        public Boolean attempted;
        public Boolean accepted;
        public String preBlock;
        public String resultingBlock;
    }

    /** Explicit marker used when the source cannot establish a reason (never invent one). */
    public static final String UNRESOLVED_REASON = "UNKNOWN_UNRESOLVED";

    /** Returns a ground trace only when telemetry is enabled; null otherwise (no allocation). */
    public static GroundTrace groundTraceOrNull() {
        return enabled() ? new GroundTrace() : null;
    }

    public static void recordGroundRestoration(long tick, String dimension, Integer regionId,
                                               int chunkX, int chunkZ,
                                               Integer surfaceX, Integer surfaceY, Integer surfaceZ,
                                               GroundTrace trace) {
        if (!enabled() || trace == null) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_GROUND_RESTORATION);
        m.put("tick", tick);
        putIdentity(m, dimension, regionId, chunkX, chunkZ);
        m.put("surface_x", surfaceX);
        m.put("surface_y", surfaceY);
        m.put("surface_z", surfaceZ);
        m.put("branch", trace.branch);
        m.put("evaluated", trace.evaluated);
        m.put("eligible", trace.eligible);
        m.put("decision_state", decisionState(trace));
        m.put("eligibility_inputs", eligibilityInputs(trace));
        m.put("rejection_reason", trace.rejectionReason);
        m.put("non_evaluation_reason", trace.evaluated ? null : trace.notEvaluatedReason);
        m.put("selected_action", trace.selectedAction);
        m.put("intended_block", trace.intendedBlock);
        m.put("mutation_attempted", trace.attempted);
        m.put("mutation_accepted", trace.accepted);
        m.put("mutation_state", mutationState(trace));
        m.put("pre_block", trace.preBlock);
        m.put("resulting_block", trace.resultingBlock);
        m.put("world_mutated", Boolean.TRUE.equals(trace.accepted));
        SemanticTelemetry.record(m);
    }

    /**
     * Explicit trichotomy so a diagnostic can never conflate "evaluated and eligible",
     * "evaluated and rejected" and "not evaluated".
     */
    private static String decisionState(GroundTrace trace) {
        if (!trace.evaluated) {
            return "NOT_EVALUATED";
        }
        return Boolean.TRUE.equals(trace.eligible) ? "EVALUATED_ELIGIBLE" : "EVALUATED_REJECTED";
    }

    private static String mutationState(GroundTrace trace) {
        if (!Boolean.TRUE.equals(trace.attempted)) {
            return "NOT_ATTEMPTED";
        }
        return Boolean.TRUE.equals(trace.accepted) ? "ATTEMPTED_ACCEPTED" : "ATTEMPTED_REJECTED";
    }

    private static Map<String, Object> eligibilityInputs(GroundTrace trace) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("pre_block", trace.preBlock);
        e.put("selected_action", trace.selectedAction);
        return e;
    }

    // ---------------------------------------------------------------------------------------------
    // §6.6 Scheduler selection
    // ---------------------------------------------------------------------------------------------

    // Scheduler decision outcomes (Req D). A diagnostic must be able to tell a selected chunk from
    // one the scheduler never chose, and must not infer selection from a later state record.
    public static final String SELECTION_SELECTED_EXECUTED = "SELECTED_EXECUTED";
    public static final String SELECTION_SELECTED_SKIPPED = "SELECTED_SKIPPED";
    public static final String SELECTION_NOT_SELECTED = "NOT_SELECTED";
    public static final String SELECTION_NOT_IN_CANDIDATE_SET = "NOT_IN_CANDIDATE_SET";
    public static final String SELECTION_UNOBSERVABLE = "UNOBSERVABLE";

    /**
     * Records one chunk's selection/skip outcome for a region step. {@code queuePosition} is the
     * index of the chunk within the selected list (null when it was never queued).
     *
     * <p>{@code selectionOutcome} is the explicit scheduler decision (one of the
     * {@code SELECTION_*} constants) so a chunk the scheduler did not choose is never confused with
     * one whose decision could not be observed. {@code candidateCount} / {@code selectedCount}
     * record the selection context (region membership vs. this step's budget) without changing the
     * cadence, ranking, budget or ordering.
     */
    public static void recordSchedulerSelection(long tick, Integer regionId, String dimension,
                                                int chunkX, int chunkZ, Integer queuePosition,
                                                Boolean selected, boolean executed, boolean skipped,
                                                String skipReason, String selectionOutcome,
                                                Integer candidateCount, Integer selectedCount) {
        if (!enabled()) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION);
        m.put("tick", tick);
        putIdentity(m, dimension, regionId, chunkX, chunkZ);
        m.put("queue_position", queuePosition);
        m.put("selected", selected);
        m.put("update_executed", executed);
        m.put("skipped", skipped);
        m.put("skip_reason", skipReason);
        m.put("selection_outcome", selectionOutcome);
        m.put("candidate_count", candidateCount);
        m.put("selected_count", selectedCount);
        SemanticTelemetry.record(m);
    }

    // ---------------------------------------------------------------------------------------------
    // §6.7 Terrain persistence (Req C: five distinct dimensions, never conflated)
    // ---------------------------------------------------------------------------------------------

    /** Disk-save/reload persistence can never be demonstrated by offline instrumentation. */
    public static final String DISK_PERSISTENCE_NOT_TESTED = "NOT_TESTED";

    /**
     * World-free carrier for one terrain-persistence observation (Req C). It exists so that the
     * <em>five distinct dimensions</em> the specification requires are recorded in separate fields
     * and can never be collapsed into a single boolean:
     * <ol>
     *   <li>{@link #successionRecovery} — a succession-state property (never terrain evidence).</li>
     *   <li>{@link #restorationActionSelected} — the restoration action the branch selected.</li>
     *   <li>{@link #blockMutationAccepted} — whether a block mutation was actually accepted.</li>
     *   <li>{@code same_session_terrain_persistence} — whether the resulting block was re-observed
     *       unchanged at a later update in this session (emitted from {@link #blockRemainsPresent}).</li>
     *   <li>{@code disk_save_reload_persistence} — always {@link #DISK_PERSISTENCE_NOT_TESTED}.</li>
     * </ol>
     * A field that the current production observation point cannot establish is left {@code null}
     * with an explicit {@link #notObservableReason}, never guessed.
     */
    public static final class TerrainTrace {
        /** One of {@code persistence_capture}, {@code mutation_capture}, {@code subsequent_observation}. */
        public String phase;
        public Integer chunkX;
        public Integer chunkZ;
        // Item 1: local succession state.
        public String successionStage;
        public Double degradationProgress;
        public Double groundDisturbance;
        public Double vegetationCondition;
        public Boolean environmentInitialized;
        public Boolean successionRecovery;
        // Item 2 + 3 + 4: restoration decision and mutation attempt/result.
        public String restorationActionSelected;
        public Boolean mutationAttempted;
        public Boolean blockMutationAccepted;
        public String preBlock;
        // Item 5: resulting block identity.
        public String resultingBlock;
        // Item 6 + 7: position, chunk and the tick the mutation happened.
        public Integer surfaceX;
        public Integer surfaceY;
        public Integer surfaceZ;
        public Long mutationTick;
        // Item 8 + 9: a later observation of the same position and whether the block remains.
        public Boolean subsequentObserved;
        public String observedBlock;
        public Boolean blockRemainsPresent;
        // Item 10: the boundary the observation actually crossed.
        public String persistenceBoundary;
        /** Reason a dimension could not be observed at this point; null when all fields are observed. */
        public String notObservableReason;
    }

    /** Returns a terrain-persistence carrier only when telemetry is enabled; null otherwise. */
    public static TerrainTrace terrainTraceOrNull() {
        return enabled() ? new TerrainTrace() : null;
    }

    /**
     * Emits one terrain-persistence record. {@code ground_restored} is deliberately <em>not</em> a
     * field: succession recovery (dimension 1) is recorded separately and never reused as terrain
     * evidence. Disk persistence is always reported as {@link #DISK_PERSISTENCE_NOT_TESTED}.
     */
    public static void recordTerrainPersistence(long tick, Integer regionId, String dimension,
                                                TerrainTrace t) {
        if (!enabled() || t == null) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE);
        m.put("tick", tick);
        putIdentity(m, dimension, regionId, t.chunkX, t.chunkZ);
        m.put("phase", t.phase);
        // Dimension 1 — local succession state (succession recovery is a state property only).
        m.put("succession_stage", t.successionStage);
        m.put("degradation_progress", t.degradationProgress);
        m.put("ground_disturbance", t.groundDisturbance);
        m.put("vegetation_condition", t.vegetationCondition);
        m.put("environment_initialized", t.environmentInitialized);
        m.put("succession_recovery", t.successionRecovery);
        // Dimension 2 — restoration action selected.
        m.put("restoration_action_selected", t.restorationActionSelected);
        // Dimension 3 — block mutation accepted.
        m.put("mutation_attempted", t.mutationAttempted);
        m.put("block_mutation_accepted", t.blockMutationAccepted);
        m.put("pre_block", t.preBlock);
        // Dimension 5a — resulting block identity and position.
        m.put("resulting_block", t.resultingBlock);
        m.put("surface_x", t.surfaceX);
        m.put("surface_y", t.surfaceY);
        m.put("surface_z", t.surfaceZ);
        m.put("mutation_tick", t.mutationTick);
        // Dimension 4 — same-session terrain persistence, established only by a later observation.
        m.put("subsequent_observed", t.subsequentObserved);
        m.put("observed_block", t.observedBlock);
        m.put("block_remains_present", t.blockRemainsPresent);
        m.put("same_session_terrain_persistence", t.blockRemainsPresent);
        // Dimension 5 — disk-save/reload persistence: never claimed by offline instrumentation.
        m.put("disk_save_reload_persistence", DISK_PERSISTENCE_NOT_TESTED);
        m.put("persistence_boundary", t.persistenceBoundary);
        m.put("not_observable_reason", t.notObservableReason);
        SemanticTelemetry.record(m);
    }

    // --- Bounded expectation registry ------------------------------------------------------------
    /**
     * Correlates an accepted ground mutation with a later observation of the same position. Bounded
     * ({@link #TERRAIN_EXPECTATIONS_MAX}) and eviction is insertion-order, so it can never grow
     * without bound. Purely observational: it is never read by a decision and performs no world I/O.
     */
    public static final int TERRAIN_EXPECTATIONS_MAX = 8_192;

    private record TerrainExpectation(String expectedBlock, String stage, Boolean recovery,
                                      String action, long mutationTick, int x, int y, int z,
                                      int chunkX, int chunkZ) {}

    private static final java.util.LinkedHashMap<Long, TerrainExpectation> terrainExpectations =
        new java.util.LinkedHashMap<>();

    private static long blockPosKey(int x, int y, int z) {
        return ((long) (x & 0x3FFFFFF) << 38) | ((long) (z & 0x3FFFFFF) << 12) | (y & 0xFFF);
    }

    /** Test/diagnostic reset for the bounded terrain-observation registry. */
    public static synchronized void resetObservationState() {
        terrainExpectations.clear();
    }

    /** Current size of the bounded terrain-observation registry (diagnostic / bound check). */
    public static synchronized int terrainExpectationCount() {
        return terrainExpectations.size();
    }

    /**
     * Captures a persistence-capture observation of one local unit (state layer). The persistence
     * hook has no world handle, so the restoration/mutation/block dimensions are deliberately left
     * {@code null} with an explicit reason rather than being inferred from the succession state.
     */
    public static void recordTerrainPersistenceCapture(long tick, Integer regionId, String dimension,
                                                       int chunkX, int chunkZ, String stage,
                                                       Double degradationProgress,
                                                       Double groundDisturbance,
                                                       Double vegetationCondition,
                                                       Boolean environmentInitialized,
                                                       Boolean successionRecovery) {
        if (!enabled()) {
            return;
        }
        TerrainTrace t = new TerrainTrace();
        t.phase = "persistence_capture";
        t.chunkX = chunkX;
        t.chunkZ = chunkZ;
        t.successionStage = stage;
        t.degradationProgress = degradationProgress;
        t.groundDisturbance = groundDisturbance;
        t.vegetationCondition = vegetationCondition;
        t.environmentInitialized = environmentInitialized;
        t.successionRecovery = successionRecovery;
        t.persistenceBoundary = "state_layer_snapshot";
        t.notObservableReason = "persistence_hook_has_no_world_or_mutation_context";
        recordTerrainPersistence(tick, regionId, dimension, t);
    }

    /**
     * Records the exact moment an accepted ground mutation produced a resulting block, and
     * registers the position so a later visit can re-observe it. Called only when the mutation was
     * actually accepted.
     */
    public static void recordGroundMutationPersistence(long tick, Integer regionId, String dimension,
                                                       int x, int y, int z, String stage,
                                                       Boolean recovery, String restorationAction,
                                                       Boolean mutationAttempted, String preBlock,
                                                       String resultingBlock) {
        if (!enabled() || resultingBlock == null) {
            return;
        }
        TerrainTrace t = new TerrainTrace();
        t.phase = "mutation_capture";
        t.chunkX = x >> 4;
        t.chunkZ = z >> 4;
        t.surfaceX = x;
        t.surfaceY = y;
        t.surfaceZ = z;
        t.successionStage = stage;
        t.successionRecovery = recovery;
        t.restorationActionSelected = restorationAction;
        t.mutationAttempted = mutationAttempted;
        t.blockMutationAccepted = Boolean.TRUE;
        t.preBlock = preBlock;
        t.resultingBlock = resultingBlock;
        t.mutationTick = tick;
        t.persistenceBoundary = "in_session_block_write";
        recordTerrainPersistence(tick, regionId, dimension, t);
        noteAcceptedGroundMutation(x, y, z, resultingBlock, stage, recovery, restorationAction, tick);
    }

    private static synchronized void noteAcceptedGroundMutation(int x, int y, int z,
                                                                String expectedBlock, String stage,
                                                                Boolean recovery, String action,
                                                                long tick) {
        terrainExpectations.put(blockPosKey(x, y, z),
            new TerrainExpectation(expectedBlock, stage, recovery, action, tick, x, y, z, x >> 4, z >> 4));
        while (terrainExpectations.size() > TERRAIN_EXPECTATIONS_MAX) {
            java.util.Iterator<Long> it = terrainExpectations.keySet().iterator();
            it.next();
            it.remove();
        }
    }

    /**
     * If a prior accepted mutation is registered for the given position, emits a subsequent
     * observation record comparing the expected block with {@code observedBlock}. Returns true when
     * a record was emitted. The observation is in-memory only: it establishes same-session
     * persistence across updates, never disk persistence.
     */
    public static boolean observeTerrainAfterMutation(int x, int y, int z, long tick,
                                                      Integer regionId, String dimension,
                                                      String observedBlock) {
        if (!enabled()) {
            return false;
        }
        TerrainExpectation exp;
        synchronized (SuccessionTelemetry.class) {
            exp = terrainExpectations.get(blockPosKey(x, y, z));
        }
        if (exp == null) {
            return false;
        }
        TerrainTrace t = new TerrainTrace();
        t.phase = "subsequent_observation";
        t.chunkX = exp.chunkX();
        t.chunkZ = exp.chunkZ();
        t.surfaceX = x;
        t.surfaceY = y;
        t.surfaceZ = z;
        t.successionStage = exp.stage();
        t.successionRecovery = exp.recovery();
        t.restorationActionSelected = exp.action();
        t.blockMutationAccepted = Boolean.TRUE;
        t.resultingBlock = exp.expectedBlock();
        t.mutationTick = exp.mutationTick();
        t.subsequentObserved = Boolean.TRUE;
        t.observedBlock = observedBlock;
        t.blockRemainsPresent = exp.expectedBlock().equals(observedBlock);
        t.persistenceBoundary = "in_session_subsequent_update";
        recordTerrainPersistence(tick, regionId, dimension, t);
        return true;
    }

    // ---------------------------------------------------------------------------------------------
    // §6.5 AWE-5 ecological vegetation actuator
    // ---------------------------------------------------------------------------------------------

    /**
     * Observation carrier for one AWE-5 actuator invocation. Every field is written from a value the
     * production path has already computed or is about to consume; the carrier is never read by any
     * decision. Gate flags are tri-state: {@code null} means the gate was never reached (so the
     * failure cannot be attributed to it), {@code Boolean.TRUE}/{@code FALSE} are the actual result.
     */
    public static final class Awe5Trace {
        public Long tick;
        public String dimension;
        public Integer chunkX;
        public Integer chunkZ;
        public Integer targetX;
        public Integer targetY;
        public Integer targetZ;
        public Double vegetationCondition;
        public Double minVegetationCondition;
        public Double deepHistory;
        public Double memory;
        public Double ecologicalStress;
        public Double activation;
        public Double propagule;
        public Double regenerationPotential;
        public Double soilMaturity;
        public Integer stageIndex;
        public Integer lastLight;
        public String lastSiteRejection;
        public String decisionRationale;
        public String selectedAction;
        public String outcome;
        public String rejectionReason;
        public Boolean gateArgsValid;
        public Boolean gateChunkLoaded;
        public Boolean gateSubstrateAuthorised;
        public Boolean gateCooldown;
        public Boolean gateLocalState;
        public Boolean gateEstablishes;
        public Boolean gateSiteEligible;
    }

    /** Returns an AWE-5 trace only when telemetry is enabled; null otherwise (no allocation). */
    public static Awe5Trace awe5TraceOrNull() {
        return enabled() ? new Awe5Trace() : null;
    }

    /** Emits one AWE-5 actuator-evaluation record. Never changes an outcome or a counter. */
    public static void recordVegetationActuator(Awe5Trace t) {
        if (!enabled() || t == null) {
            return;
        }
        Map<String, Object> m = preamble(SemanticTelemetrySchema.EVENT_VEGETATION_ACTUATOR);
        m.put("actuator_id", "ecological_vegetation");
        m.put("tick", t.tick);
        m.put("dimension", t.dimension);
        m.put("chunk_x", t.chunkX);
        m.put("chunk_z", t.chunkZ);
        m.put("target_x", t.targetX);
        m.put("target_y", t.targetY);
        m.put("target_z", t.targetZ);
        m.put("vegetation_condition", t.vegetationCondition);
        m.put("min_vegetation_condition", t.minVegetationCondition);
        m.put("deep_history", t.deepHistory);
        m.put("memory", t.memory);
        m.put("ecological_stress", t.ecologicalStress);
        m.put("activation", t.activation);
        m.put("propagule_pressure", t.propagule);
        m.put("regeneration_potential", t.regenerationPotential);
        m.put("soil_maturity", t.soilMaturity);
        m.put("stage_index", t.stageIndex);
        m.put("last_light", t.lastLight);
        m.put("last_site_rejection", t.lastSiteRejection);
        m.put("gate_args_valid", t.gateArgsValid);
        m.put("gate_chunk_loaded", t.gateChunkLoaded);
        m.put("gate_substrate_authorised", t.gateSubstrateAuthorised);
        m.put("gate_cooldown_passed", t.gateCooldown);
        m.put("gate_local_state_available", t.gateLocalState);
        m.put("gate_decision_establishes", t.gateEstablishes);
        m.put("gate_site_eligible", t.gateSiteEligible);
        m.put("decision_rationale", t.decisionRationale);
        m.put("selected_action", t.selectedAction);
        m.put("outcome", t.outcome);
        m.put("rejection_reason", t.rejectionReason);
        SemanticTelemetry.record(m);
    }
}
