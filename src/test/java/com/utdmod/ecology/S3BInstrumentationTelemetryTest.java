package com.utdmod.ecology;

import com.utdmod.config.UTDConfig;
import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.replay.SemanticTelemetrySchema;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * S3-B observational instrumentation — §8 verification suite.
 *
 * <p>These tests exercise the world-free instrumentation surface added by the S3-B observational
 * instrumentation task: the record builders in {@link SuccessionTelemetry}, the branch value
 * returned by {@link SuccessionModel#update}, and the interaction of every builder with the shared
 * {@link SemanticTelemetry} buffer. They prove that the instrumentation is <em>observational</em>:
 * it emits records whose fields faithfully reflect the production values, it stores an unavailable
 * value as {@code null} rather than {@code 0}, and it never changes a decision, a counter or the
 * deterministic evolution of ecological state.
 *
 * <p>The block-write paths (ground restoration, AWE-5 placement, scheduler stepping, terrain
 * persistence) require a live {@code ServerWorld}; here their decision carriers are driven directly
 * and their disabled-path allocation behaviour is asserted. Live-server verification is explicitly
 * out of scope for this task.
 */
class S3BInstrumentationTelemetryTest {

    private boolean originalEnabled;
    private boolean originalPersist;
    private long persistIoFailuresBaseline;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = false;
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.setPersistRootOverride(null);
        SemanticTelemetry.clear();
        SuccessionTelemetry.resetObservationState();
        persistIoFailuresBaseline = SemanticTelemetry.persistIoFailures();
    }

    @AfterEach
    void tearDown() {
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        SuccessionTelemetry.resetObservationState();
        SemanticTelemetry.setPersistRootOverride(null);
        restorePersistIoFailures(persistIoFailuresBaseline);
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        UTDConfig.semanticTelemetryPersist = originalPersist;
    }

    /**
     * {@code SemanticTelemetry.persistIoFailures} is a JVM-cumulative counter with no public reset.
     * The writer-initialisation-failure test legitimately increments it, so this restores the
     * pre-test baseline to keep the unrelated absolute assertions elsewhere valid. Test-only; it
     * never touches production code paths.
     */
    private static void restorePersistIoFailures(long value) {
        try {
            java.lang.reflect.Field field = SemanticTelemetry.class.getDeclaredField("persistIoFailures");
            field.setAccessible(true);
            field.setLong(null, value);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("could not restore persistIoFailures baseline", e);
        }
    }

    private static Map<String, Object> lastOf(String event) {
        List<Map<String, Object>> snap = SemanticTelemetry.snapshot();
        for (int i = snap.size() - 1; i >= 0; i--) {
            if (event.equals(snap.get(i).get("event"))) {
                return snap.get(i);
            }
        }
        throw new AssertionError("no buffered record for event " + event);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> nested(Map<String, Object> record, String key) {
        Object v = record.get(key);
        assertNotNull(v, "expected nested object under " + key);
        return (Map<String, Object>) v;
    }

    private static double d(Map<String, Object> record, String key) {
        Object v = record.get(key);
        assertNotNull(v, "expected a value under " + key);
        return ((Number) v).doubleValue();
    }

    // ---------------------------------------------------------------------------------------------
    // 1. Succession branch records correctly identify recover, degrade and hold
    // ---------------------------------------------------------------------------------------------

    @Test
    void successionBranchesAreRecordedFromTheReturnedValueNotInferred() {
        // DEGRADE
        SuccessionState degrading = new SuccessionState();
        degrading.setStage(SuccessionModel.degradationStageFor(1.0));
        degrading.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView preDeg = SuccessionTelemetry.StateView.of(degrading);
        SuccessionModel.Transition degBranch = SuccessionModel.update(degrading, 0.5, 0.0, 10L);
        assertEquals(SuccessionModel.Transition.DEGRADE, degBranch, "precondition: the model degrades");
        SuccessionTelemetry.recordSuccessionTransition(10L, "local", "minecraft:overworld", 1, 0, 0,
            degBranch, 0.5, 0.0, preDeg, SuccessionTelemetry.StateView.of(degrading));
        Map<String, Object> degRec = lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        assertEquals("DEGRADE", degRec.get("branch"));
        assertEquals(Boolean.TRUE, degRec.get("recovery_progress_reset"));
        assertTrue(String.valueOf(degRec.get("branch_reason")).startsWith("disturbance_positive"));

        // RECOVER
        SuccessionState recovering = new SuccessionState();
        recovering.setStage(SuccessionModel.degradationStageFor(1.0));
        recovering.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView preRec = SuccessionTelemetry.StateView.of(recovering);
        SuccessionModel.Transition recBranch = SuccessionModel.update(recovering, 0.0, 1.0, 20L);
        assertEquals(SuccessionModel.Transition.RECOVER, recBranch, "precondition: the model recovers");
        SuccessionTelemetry.recordSuccessionTransition(20L, "local", "minecraft:overworld", 1, 0, 0,
            recBranch, 0.0, 1.0, preRec, SuccessionTelemetry.StateView.of(recovering));
        Map<String, Object> recRec = lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        assertEquals("RECOVER", recRec.get("branch"));
        assertEquals(Boolean.FALSE, recRec.get("recovery_progress_reset"));
        assertEquals(Boolean.TRUE, recRec.get("recovery_progress_increased"));

        // HOLD
        SuccessionState holding = new SuccessionState();
        holding.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView preHold = SuccessionTelemetry.StateView.of(holding);
        SuccessionModel.Transition holdBranch = SuccessionModel.update(holding, 0.0, 0.0, 30L);
        assertEquals(SuccessionModel.Transition.HOLD, holdBranch, "precondition: the model holds");
        SuccessionTelemetry.recordSuccessionTransition(30L, "local", "minecraft:overworld", 1, 0, 0,
            holdBranch, 0.0, 0.0, preHold, SuccessionTelemetry.StateView.of(holding));
        Map<String, Object> holdRec = lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        assertEquals("HOLD", holdRec.get("branch"));
        assertEquals("no_disturbance_and_no_recovery_opportunity", holdRec.get("branch_reason"));

        // MATURE
        SuccessionState mature = new SuccessionState();
        SuccessionModel.markMature(mature);
        SuccessionTelemetry.StateView preMat = SuccessionTelemetry.StateView.of(mature);
        SuccessionModel.Transition matBranch = SuccessionModel.update(mature, 1.0, 1.0, 40L);
        assertEquals(SuccessionModel.Transition.MATURE, matBranch, "precondition: mature is stable");
        SuccessionTelemetry.recordSuccessionTransition(40L, "region", "minecraft:overworld", 1, null, null,
            matBranch, 1.0, 1.0, preMat, SuccessionTelemetry.StateView.of(mature));
        assertEquals("MATURE", lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION).get("branch"));
    }

    // ---------------------------------------------------------------------------------------------
    // 2. Pre-state and post-state fields are correct
    // ---------------------------------------------------------------------------------------------

    @Test
    void preAndPostStateAreCapturedFaithfully() {
        SuccessionState state = new SuccessionState();
        state.setStage(SuccessionModel.degradationStageFor(1.0));
        state.setDegradationProgress(1.0);
        state.setVegetationCondition(0.8);
        SuccessionTelemetry.StateView pre = SuccessionTelemetry.StateView.of(state);

        SuccessionModel.Transition branch = SuccessionModel.update(state, 0.5, 0.0, 10L);
        SuccessionTelemetry.recordSuccessionTransition(10L, "local", "minecraft:overworld", 7, 4, -3,
            branch, 0.5, 0.0, pre, SuccessionTelemetry.StateView.of(state));

        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        assertEquals(10L, ((Number) rec.get("tick")).longValue());
        assertEquals("local", rec.get("scope"));
        assertEquals("minecraft:overworld", rec.get("dimension"));
        assertEquals(7, ((Number) rec.get("region_id")).intValue());
        assertEquals(4, ((Number) rec.get("chunk_x")).intValue());
        assertEquals(-3, ((Number) rec.get("chunk_z")).intValue());
        assertEquals(SemanticTelemetrySchema.VERSION, rec.get("schema_version"));

        Map<String, Object> preMap = nested(rec, "pre");
        Map<String, Object> postMap = nested(rec, "post");
        assertEquals("EARLY_DISTURBANCE", preMap.get("stage"));
        assertEquals(1.0, d(preMap, "degradation_progress"), 0.0);
        assertEquals(0.8, d(preMap, "vegetation_condition"), 1e-12);
        // post reflects the degrade mutation (degradation strictly increased).
        assertTrue(d(postMap, "degradation_progress") > d(preMap, "degradation_progress"),
            "post degradation progress must reflect the mutation");
        assertTrue(d(postMap, "vegetation_condition") < d(preMap, "vegetation_condition"));
    }

    // ---------------------------------------------------------------------------------------------
    // 3. Recovery-progress reset is recorded without changing the reset
    // ---------------------------------------------------------------------------------------------

    @Test
    void recoveryProgressResetIsRecordedWithoutAlteringTheReset() {
        SuccessionState state = new SuccessionState();
        state.setStage(SuccessionModel.Stage.DEVELOPING_RECOVERY);
        state.setDegradationProgress(2.0);
        state.setRecoveryProgress(1.5);
        SuccessionTelemetry.StateView pre = SuccessionTelemetry.StateView.of(state);

        SuccessionModel.Transition branch = SuccessionModel.update(state, 0.5, 0.0, 10L);
        assertEquals(SuccessionModel.Transition.DEGRADE, branch);

        SuccessionTelemetry.recordSuccessionTransition(10L, "local", "minecraft:overworld", 1, 0, 0,
            branch, 0.5, 0.0, pre, SuccessionTelemetry.StateView.of(state));
        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);

        assertEquals(Boolean.TRUE, rec.get("recovery_progress_reset"));
        assertEquals(Boolean.FALSE, rec.get("recovery_progress_increased"));
        // The reset still happened in the state: logging observed it, it did not cause it.
        assertEquals(0.0, state.recoveryProgress(), 0.0);
        assertEquals(0.0, d(nested(rec, "post"), "recovery_progress"), 0.0);
        assertTrue(d(nested(rec, "pre"), "recovery_progress") > 0.0);
    }

    // ---------------------------------------------------------------------------------------------
    // 4. Fresh disturbance and memory are separately recorded
    // ---------------------------------------------------------------------------------------------

    @Test
    void freshDisturbanceAndDecayingMemoryAreRecordedSeparately() {
        SuccessionTelemetry.recordDisturbanceDecomposition(55L, "minecraft:overworld", 2, 1, 1,
            0.30, 0.70, 0.50, 0.20, 0.50, null, null, 1.0, 3.0, true);

        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION);
        assertEquals(SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION, rec.get("event"));
        assertEquals(0.30, d(rec, "fresh_disturbance_consumed"), 1e-12);
        assertEquals(0.70, d(rec, "decaying_memory"), 1e-12);
        assertEquals(0.50, d(rec, "neighbour_pressure_before_gate"), 1e-12);
        assertEquals(0.20, d(rec, "neighbour_pressure_after_gate"), 1e-12);
        assertEquals(0.50, d(rec, "active_disturbance"), 1e-12);
        assertEquals(Boolean.TRUE, rec.get("neighbour_gate_active"));
        assertNotNull(rec.get("fresh_source"));
        assertNotNull(rec.get("memory_source"));
        assertNotNull(rec.get("neighbour_source"));
        // The two accumulators are never summed into one another before recording.
        assertFalse(d(rec, "fresh_disturbance_consumed") == d(rec, "decaying_memory"),
            "fresh disturbance and decaying memory must be distinct recorded values");
    }

    // ---------------------------------------------------------------------------------------------
    // 5. Neighbour pressure before and after gating is recorded correctly
    // ---------------------------------------------------------------------------------------------

    @Test
    void neighbourPressureBeforeAndAfterGatingIsRecorded() {
        double before = 0.40;
        double after = 0.0; // uniformly degraded interior suppresses the neighbour term (Rule N)
        SuccessionTelemetry.recordDisturbanceDecomposition(60L, "minecraft:overworld", 3, 2, 2,
            0.0, 0.10, before, after, 0.0, null, null, 3.0, 3.0, false);

        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION);
        assertEquals(before, d(rec, "neighbour_pressure_before_gate"), 1e-12);
        assertEquals(after, d(rec, "neighbour_pressure_after_gate"), 1e-12);
        assertEquals(Boolean.FALSE, rec.get("neighbour_gate_active"));
        assertEquals(3.0, d(rec, "own_severity"), 1e-12);
        assertEquals(3.0, d(rec, "neighbour_mean_severity"), 1e-12);
    }

    // ---------------------------------------------------------------------------------------------
    // 6. Recovery support and regeneration are recorded without changing their calculations
    // ---------------------------------------------------------------------------------------------

    @Test
    void recoverySupportAndRegenerationAreRecordedWithGateReasons() {
        SuccessionTelemetry.recordRecoverySupport(70L, "minecraft:overworld", 1, 0, 0,
            0.12, 40L, 40L, 0.6, 0.2, 0.8, 0.5, 0.35);
        Map<String, Object> ok = lastOf(SemanticTelemetrySchema.EVENT_RECOVERY_SUPPORT);
        assertEquals(0.12, d(ok, "mean_substrate_tension"), 1e-12);
        assertEquals(40L, ((Number) ok.get("low_tension_tick_count")).longValue());
        assertEquals(40L, ((Number) ok.get("low_tension_threshold")).longValue());
        assertEquals(0.6, d(ok, "regional_recovery_support"), 1e-12);
        assertEquals(0.2, d(ok, "neighbour_recovery_support"), 1e-12);
        assertEquals(0.8, d(ok, "local_recovery_support"), 1e-12);
        assertEquals(Boolean.TRUE, ok.get("support_eligible"));
        assertNull(ok.get("rejection_reason"));

        // Below the low-tension gate: support is not eligible and the reason is explicit.
        SuccessionTelemetry.recordRecoverySupport(71L, "minecraft:overworld", 1, 0, 0,
            0.12, 3L, 40L, 0.0, 0.0, 0.0, 0.0, 0.35);
        Map<String, Object> short_ = lastOf(SemanticTelemetrySchema.EVENT_RECOVERY_SUPPORT);
        assertEquals(Boolean.FALSE, short_.get("support_eligible"));
        assertEquals("low_tension_ticks_below_threshold", short_.get("rejection_reason"));

        // No regional substrate: null tension, not zero.
        SuccessionTelemetry.recordRecoverySupport(72L, "minecraft:overworld", 1, 0, 0,
            null, 0L, 40L, 0.0, 0.0, 0.0, 0.0, 0.35);
        Map<String, Object> absent = lastOf(SemanticTelemetrySchema.EVENT_RECOVERY_SUPPORT);
        assertTrue(absent.containsKey("mean_substrate_tension"));
        assertNull(absent.get("mean_substrate_tension"));
        assertEquals("no_regional_substrate", absent.get("rejection_reason"));
    }

    // ---------------------------------------------------------------------------------------------
    // 7. Ground-restoration eligibility and rejection reasons are captured
    // ---------------------------------------------------------------------------------------------

    @Test
    void groundRestorationEligibilityAndRejectionAreCaptured() {
        SuccessionTelemetry.GroundTrace eligible = new SuccessionTelemetry.GroundTrace();
        eligible.branch = "recovery_stage";
        eligible.evaluated = true;
        eligible.eligible = true;
        eligible.selectedAction = "restore_ground_to_grass";
        eligible.intendedBlock = "minecraft:grass_block";
        eligible.preBlock = "minecraft:dirt";
        eligible.attempted = true;
        eligible.accepted = true;
        eligible.resultingBlock = "minecraft:grass_block";
        SuccessionTelemetry.recordGroundRestoration(80L, "minecraft:overworld", 1, 5, 6, 81, 64, 97, eligible);
        Map<String, Object> ok = lastOf(SemanticTelemetrySchema.EVENT_GROUND_RESTORATION);
        assertEquals("recovery_stage", ok.get("branch"));
        assertEquals(Boolean.TRUE, ok.get("evaluated"));
        assertEquals(Boolean.TRUE, ok.get("eligible"));
        assertNull(ok.get("rejection_reason"));
        assertEquals("restore_ground_to_grass", ok.get("selected_action"));
        assertEquals("minecraft:grass_block", ok.get("intended_block"));
        assertEquals(Boolean.TRUE, ok.get("mutation_attempted"));
        assertEquals(Boolean.TRUE, ok.get("mutation_accepted"));

        SuccessionTelemetry.GroundTrace rejected = new SuccessionTelemetry.GroundTrace();
        rejected.branch = "growing";
        rejected.evaluated = true;
        rejected.eligible = false;
        rejected.rejectionReason = "surface_not_transitional_soil";
        SuccessionTelemetry.recordGroundRestoration(81L, "minecraft:overworld", 1, 5, 6, 81, 64, 97, rejected);
        Map<String, Object> rej = lastOf(SemanticTelemetrySchema.EVENT_GROUND_RESTORATION);
        assertEquals(Boolean.FALSE, rej.get("eligible"));
        assertEquals("surface_not_transitional_soil", rej.get("rejection_reason"));
        assertEquals(Boolean.FALSE, rej.get("world_mutated"));
    }

    // ---------------------------------------------------------------------------------------------
    // 8. AWE-5 records the exact gate responsible for rejection
    // ---------------------------------------------------------------------------------------------

    @Test
    void awe5RecordsTheExactRejectingGate() {
        SuccessionTelemetry.Awe5Trace t = new SuccessionTelemetry.Awe5Trace();
        t.tick = 900L;
        t.dimension = "minecraft:overworld";
        t.chunkX = 3;
        t.chunkZ = -4;
        t.gateArgsValid = Boolean.TRUE;
        t.gateChunkLoaded = Boolean.TRUE;
        t.deepHistory = 0.30;
        t.memory = 0.10;
        t.ecologicalStress = 0.20;
        t.activation = 0.50;
        t.minVegetationCondition = 0.35;
        t.gateSubstrateAuthorised = Boolean.FALSE;
        t.rejectionReason = "substrate_not_authorised";
        t.outcome = "THRESHOLD_NOT_MET";
        SuccessionTelemetry.recordVegetationActuator(t);

        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_VEGETATION_ACTUATOR);
        assertEquals("ecological_vegetation", rec.get("actuator_id"));
        assertEquals(900L, ((Number) rec.get("tick")).longValue());
        assertEquals(0.35, d(rec, "min_vegetation_condition"), 1e-12);
        assertEquals(0.30, d(rec, "deep_history"), 1e-12);
        assertEquals("substrate_not_authorised", rec.get("rejection_reason"));
        assertEquals("THRESHOLD_NOT_MET", rec.get("outcome"));
        // Gate-by-gate: the gate that rejected is explicitly false; later gates were never reached.
        assertEquals(Boolean.TRUE, rec.get("gate_args_valid"));
        assertEquals(Boolean.TRUE, rec.get("gate_chunk_loaded"));
        assertEquals(Boolean.FALSE, rec.get("gate_substrate_authorised"));
        assertTrue(rec.containsKey("gate_cooldown_passed"));
        assertNull(rec.get("gate_cooldown_passed"), "an unreached gate must be null, not false");
        assertNull(rec.get("gate_local_state_available"));
        assertNull(rec.get("gate_decision_establishes"));
    }

    // ---------------------------------------------------------------------------------------------
    // 9. Scheduler selection records do not change scheduling
    // ---------------------------------------------------------------------------------------------

    @Test
    void schedulerSelectionIsRecordedWithoutTouchingPolicy() {
        SuccessionTelemetry.recordSchedulerSelection(1000L, 4, "minecraft:overworld", 12, -8, 0,
            Boolean.TRUE, true, false, null,
            SuccessionTelemetry.SELECTION_SELECTED_EXECUTED, 5, 2);
        Map<String, Object> selected = lastOf(SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION);
        assertEquals(1000L, ((Number) selected.get("tick")).longValue());
        assertEquals(4, ((Number) selected.get("region_id")).intValue());
        assertEquals(12, ((Number) selected.get("chunk_x")).intValue());
        assertEquals(-8, ((Number) selected.get("chunk_z")).intValue());
        assertEquals(0, ((Number) selected.get("queue_position")).intValue());
        assertEquals(Boolean.TRUE, selected.get("selected"));
        assertEquals(Boolean.TRUE, selected.get("update_executed"));
        assertEquals(Boolean.FALSE, selected.get("skipped"));
        assertNull(selected.get("skip_reason"));
        assertEquals("SELECTED_EXECUTED", selected.get("selection_outcome"));
        assertEquals(5, ((Number) selected.get("candidate_count")).intValue());
        assertEquals(2, ((Number) selected.get("selected_count")).intValue());

        SuccessionTelemetry.recordSchedulerSelection(1001L, 4, "minecraft:overworld", 13, -8, 1,
            Boolean.TRUE, false, true, "chunk_not_loaded",
            SuccessionTelemetry.SELECTION_SELECTED_SKIPPED, 5, 2);
        Map<String, Object> skipped = lastOf(SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION);
        assertEquals(1, ((Number) skipped.get("queue_position")).intValue());
        assertEquals(Boolean.TRUE, skipped.get("selected"));
        assertEquals(Boolean.FALSE, skipped.get("update_executed"));
        assertEquals(Boolean.TRUE, skipped.get("skipped"));
        assertEquals("chunk_not_loaded", skipped.get("skip_reason"));
        assertEquals("SELECTED_SKIPPED", skipped.get("selection_outcome"));
    }

    // ---------------------------------------------------------------------------------------------
    // 9b. Req D: a chunk the scheduler did not choose is distinguishable from a missing decision
    // ---------------------------------------------------------------------------------------------

    @Test
    void schedulerNegativeOutcomesAreDistinguishable() {
        // A member of the candidate set the budget did not select this step.
        SuccessionTelemetry.recordSchedulerSelection(1002L, 4, "minecraft:overworld", -20, -13, null,
            Boolean.FALSE, false, false, "not_selected_this_step_region_budget",
            SuccessionTelemetry.SELECTION_NOT_SELECTED, 7, 2);
        Map<String, Object> notSelected = lastOf(SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION);
        assertEquals("NOT_SELECTED", notSelected.get("selection_outcome"));
        assertEquals(Boolean.FALSE, notSelected.get("selected"));
        assertNull(notSelected.get("queue_position"), "a chunk never queued has no queue position");
        assertEquals(7, ((Number) notSelected.get("candidate_count")).intValue());
        assertEquals(2, ((Number) notSelected.get("selected_count")).intValue());

        // A queried target that is not a member of any processed region's candidate set.
        SuccessionTelemetry.recordSchedulerSelection(1003L, null, "minecraft:overworld", 999, 999, null,
            Boolean.FALSE, false, false, "not_in_any_processed_region_candidate_set",
            SuccessionTelemetry.SELECTION_NOT_IN_CANDIDATE_SET, null, null);
        assertEquals("NOT_IN_CANDIDATE_SET",
            lastOf(SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION).get("selection_outcome"));

        // A decision the instrumentation could not observe must be explicitly marked, never guessed.
        SuccessionTelemetry.recordSchedulerSelection(1004L, null, "minecraft:overworld", 998, 998, null,
            null, false, false, "selection_decision_not_observable",
            SuccessionTelemetry.SELECTION_UNOBSERVABLE, null, null);
        Map<String, Object> unobservable = lastOf(SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION);
        assertEquals("UNOBSERVABLE", unobservable.get("selection_outcome"));
        assertNull(unobservable.get("selected"));
    }

    // ---------------------------------------------------------------------------------------------
    // 10. Terrain mutation and persistence outcomes are distinguishable
    // ---------------------------------------------------------------------------------------------

    @Test
    void terrainMutationAndPersistenceOutcomesAreDistinguishable() {
        // Eligible but the write was rejected (TOCTOU): attempted true, accepted false.
        SuccessionTelemetry.GroundTrace attemptedRejected = new SuccessionTelemetry.GroundTrace();
        attemptedRejected.branch = "recovery_stage";
        attemptedRejected.evaluated = true;
        attemptedRejected.eligible = true;
        attemptedRejected.attempted = true;
        attemptedRejected.accepted = false;
        attemptedRejected.intendedBlock = "minecraft:grass_block";
        attemptedRejected.resultingBlock = "minecraft:dirt";
        SuccessionTelemetry.recordGroundRestoration(90L, "minecraft:overworld", 1, 0, 0, 1, 64, 1,
            attemptedRejected);
        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_GROUND_RESTORATION);
        assertEquals(Boolean.TRUE, rec.get("mutation_attempted"));
        assertEquals(Boolean.FALSE, rec.get("mutation_accepted"));
        assertEquals(Boolean.FALSE, rec.get("world_mutated"));
        assertEquals("minecraft:dirt", rec.get("resulting_block"));

        // Req C: the persistence record must keep the five dimensions separate. A state-layer
        // capture records succession state only; it must NOT claim terrain restoration or disk
        // persistence, and must never expose a conflating "ground_restored" boolean.
        SuccessionTelemetry.recordTerrainPersistenceCapture(91L, 1, "minecraft:overworld", 0, 0,
            "EARLY_RECOVERY", 0.0, 0.0, 0.5, Boolean.TRUE, Boolean.TRUE);
        Map<String, Object> capture = lastOf(SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE);
        assertEquals("persistence_capture", capture.get("phase"));
        assertEquals("EARLY_RECOVERY", capture.get("succession_stage"));
        // Dimension 1: succession recovery is a state property only.
        assertEquals(Boolean.TRUE, capture.get("succession_recovery"));
        // Dimensions 2/3/4: not inferable from the state layer, left null with an explicit reason.
        assertNull(capture.get("restoration_action_selected"));
        assertNull(capture.get("block_mutation_accepted"));
        assertNull(capture.get("same_session_terrain_persistence"));
        // Dimension 5: disk persistence is never claimed by offline instrumentation.
        assertEquals("NOT_TESTED", capture.get("disk_save_reload_persistence"));
        assertEquals("persistence_hook_has_no_world_or_mutation_context",
            capture.get("not_observable_reason"));
        assertFalse(capture.containsKey("ground_restored"),
            "no single boolean may conflate succession recovery with terrain persistence");

        // Missing succession state stays null rather than defaulting to false.
        SuccessionTelemetry.recordTerrainPersistenceCapture(92L, 1, "minecraft:overworld", 0, 0,
            null, null, null, null, null, null);
        Map<String, Object> unknown = lastOf(SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE);
        assertTrue(unknown.containsKey("succession_recovery"));
        assertNull(unknown.get("succession_recovery"), "an unavailable state must be null, not false");
    }

    // ---------------------------------------------------------------------------------------------
    // 10b. Req C: same-session terrain persistence is established only by a later observation
    // ---------------------------------------------------------------------------------------------

    @Test
    void terrainMutationAndSubsequentObservationEstablishSameSessionPersistence() {
        // An accepted ground mutation registers the position and emits a mutation_capture record.
        SuccessionTelemetry.recordGroundMutationPersistence(90L, 1, "minecraft:overworld",
            5, 64, 6, "EARLY_RECOVERY", Boolean.TRUE, "restore_ground_to_grass",
            Boolean.TRUE, "minecraft:dirt", "minecraft:grass_block");
        Map<String, Object> mutation = lastOf(SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE);
        assertEquals("mutation_capture", mutation.get("phase"));
        assertEquals("minecraft:grass_block", mutation.get("resulting_block"));
        assertEquals(Boolean.TRUE, mutation.get("block_mutation_accepted"));
        assertEquals(5, ((Number) mutation.get("surface_x")).intValue());
        assertEquals(64, ((Number) mutation.get("surface_y")).intValue());
        assertEquals(6, ((Number) mutation.get("surface_z")).intValue());
        assertNull(mutation.get("same_session_terrain_persistence"),
            "an accepted write alone is not persistence; it must be re-observed");

        // A later visit to the same position re-observes the block: same-session persistence only.
        assertTrue(SuccessionTelemetry.observeTerrainAfterMutation(5, 64, 6, 120L, 1,
            "minecraft:overworld", "minecraft:grass_block"));
        Map<String, Object> observed = lastOf(SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE);
        assertEquals("subsequent_observation", observed.get("phase"));
        assertEquals(Boolean.TRUE, observed.get("block_remains_present"));
        assertEquals(Boolean.TRUE, observed.get("same_session_terrain_persistence"));
        assertEquals("NOT_TESTED", observed.get("disk_save_reload_persistence"),
            "a re-observation crosses a session boundary, never a disk boundary");

        // A position with no registered mutation emits nothing (no fabricated observation).
        assertFalse(SuccessionTelemetry.observeTerrainAfterMutation(500, 64, 500, 121L, 1,
            "minecraft:overworld", "minecraft:grass_block"));
    }

    // ---------------------------------------------------------------------------------------------
    // 11. Missing values remain null/unavailable rather than becoming zero
    // ---------------------------------------------------------------------------------------------

    @Test
    void missingValuesRemainNullRatherThanZero() {
        SuccessionTelemetry.recordDisturbanceDecomposition(93L, "minecraft:overworld", 1, 0, 0,
            null, null, null, null, null, null, null, null, null, false);
        Map<String, Object> rec = lastOf(SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION);
        for (String key : List.of("fresh_disturbance_consumed", "decaying_memory",
            "neighbour_pressure_before_gate", "neighbour_pressure_after_gate",
            "active_disturbance", "additional_contribution", "own_severity")) {
            assertTrue(rec.containsKey(key), "field must be present: " + key);
            assertNull(rec.get(key), "missing value must be null (not zero): " + key);
        }

        // A succession record is simply not emitted when the pre/post state is unavailable.
        int before = SemanticTelemetry.size();
        SuccessionTelemetry.recordSuccessionTransition(94L, "local", "minecraft:overworld", 1, 0, 0,
            SuccessionModel.Transition.HOLD, 0.0, 0.0, null, null);
        assertEquals(before, SemanticTelemetry.size(),
            "an unavailable state must suppress the record rather than fabricate a state");
    }

    // ---------------------------------------------------------------------------------------------
    // 12. Logging failure does not alter ecological decisions
    // ---------------------------------------------------------------------------------------------

    @Test
    void loggingFailureDoesNotAlterEcologicalDecisions(@TempDir Path tmp) throws Exception {
        // Force writer-initialisation failure: the persist root is a regular file, so creating a
        // session directory under it must fail. The failure is counted and swallowed.
        Path asFile = tmp.resolve("not_a_directory");
        Files.writeString(asFile, "x");
        SemanticTelemetry.setPersistRootOverride(asFile);
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = true;

        long failuresBefore = SemanticTelemetry.persistIoFailures();

        SuccessionState state = new SuccessionState();
        state.setStage(SuccessionModel.degradationStageFor(1.0));
        state.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView pre = SuccessionTelemetry.StateView.of(state);
        SuccessionModel.Transition branch = SuccessionModel.update(state, 0.5, 0.0, 10L);
        SuccessionTelemetry.recordSuccessionTransition(10L, "local", "minecraft:overworld", 1, 0, 0,
            branch, 0.5, 0.0, pre, SuccessionTelemetry.StateView.of(state));
        SuccessionTelemetry.recordDisturbanceDecomposition(10L, "minecraft:overworld", 1, 0, 0,
            0.5, 0.0, 0.0, 0.0, 0.5, null, null, 1.0, null, false);

        assertEquals(SuccessionModel.Transition.DEGRADE, branch,
            "the decision is unchanged by a logging failure");
        assertTrue(d(nested(lastOf(SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION), "post"),
            "degradation_progress") > 1.0, "the state mutation is unchanged by a logging failure");
        assertTrue(awaitPersistFailureAbove(failuresBefore),
            "the persistence failure must be counted, not silently ignored");
    }

    /**
     * Bounded wait for the asynchronous writer thread to report an I/O failure above {@code before}.
     * Persistence is non-blocking, so the open failure is surfaced by the writer thread and must be
     * awaited rather than assumed to land on the calling thread.
     */
    private static boolean awaitPersistFailureAbove(long before) throws InterruptedException {
        long deadline = System.nanoTime()
            + java.util.concurrent.TimeUnit.MILLISECONDS.toNanos(
                SemanticTelemetry.PERSIST_DRAIN_TIMEOUT_MILLIS);
        while (System.nanoTime() < deadline) {
            if (SemanticTelemetry.persistIoFailures() > before) {
                return true;
            }
            Thread.sleep(10L);
        }
        return SemanticTelemetry.persistIoFailures() > before;
    }

    // ---------------------------------------------------------------------------------------------
    // 14. Logger shutdown preserves all records the implementation claims to have accepted
    // ---------------------------------------------------------------------------------------------

    @Test
    void shutdownPreservesEveryAcceptedRecord(@TempDir Path tmp) throws Exception {
        SemanticTelemetry.setPersistRootOverride(tmp);
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();

        // Establish the session before the first record so it carries a real session id.
        SemanticTelemetry.openSessionIfPersisting();
        String sessionId = SemanticTelemetry.currentSessionId();
        assertNotNull(sessionId, "persisting session must expose its id");

        SuccessionState s = new SuccessionState();
        s.setDegradationProgress(1.0);
        SuccessionTelemetry.StateView pre = SuccessionTelemetry.StateView.of(s);
        SuccessionModel.Transition branch = SuccessionModel.update(s, 0.5, 0.0, 1L);

        SuccessionTelemetry.recordSuccessionTransition(1L, "local", "minecraft:overworld", 1, 0, 0,
            branch, 0.5, 0.0, pre, SuccessionTelemetry.StateView.of(s));
        SuccessionTelemetry.recordDisturbanceDecomposition(1L, "minecraft:overworld", 1, 0, 0,
            0.5, 0.0, 0.0, 0.0, 0.5, null, null, null, null, false);
        SuccessionTelemetry.recordRecoverySupport(1L, "minecraft:overworld", 1, 0, 0,
            null, 0L, 40L, 0.0, 0.0, 0.0, null, 0.35);
        SuccessionTelemetry.recordSchedulerSelection(1L, 1, "minecraft:overworld", 0, 0, 0,
            Boolean.TRUE, true, false, null,
            SuccessionTelemetry.SELECTION_SELECTED_EXECUTED, 1, 1);
        SuccessionTelemetry.recordTerrainPersistenceCapture(1L, 1, "minecraft:overworld", 0, 0,
            null, null, null, null, null, null);

        long accepted = SemanticTelemetry.size();
        assertTrue(accepted >= 5, "expected the accepted records to be buffered");

        SemanticTelemetry.flushAndClosePersist();
        Path path = SemanticTelemetry.persistPath();
        assertNotNull(path, "persist path must be recorded");
        assertTrue(Files.exists(path));

        List<String> lines;
        try (var stream = Files.lines(path)) {
            lines = stream.filter(l -> !l.isBlank()).toList();
        }
        // Header + immutable provenance + every accepted record.
        assertTrue(lines.size() >= accepted, "every accepted record must be durable: "
            + lines.size() + " lines for " + accepted + " accepted records");
        String joined = String.join("\n", lines);
        for (String event : List.of(
            SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION,
            SemanticTelemetrySchema.EVENT_DISTURBANCE_DECOMPOSITION,
            SemanticTelemetrySchema.EVENT_RECOVERY_SUPPORT,
            SemanticTelemetrySchema.EVENT_SCHEDULER_SELECTION,
            SemanticTelemetrySchema.EVENT_TERRAIN_PERSISTENCE)) {
            assertTrue(joined.contains(event), "durable log must contain " + event);
        }
        assertTrue(joined.contains(sessionId), "every accepted record must carry the session id");
        assertEquals(0L, SemanticTelemetry.persistIoFailures(),
            "a clean shutdown must not report persistence failures");
    }

    // ---------------------------------------------------------------------------------------------
    // Disabled-path guarantee: no allocation and no emission when telemetry is off
    // ---------------------------------------------------------------------------------------------

    @Test
    void disabledPathAllocatesNothingAndEmitsNothing() {
        UTDConfig.semanticTelemetryEnabled = false;
        assertNull(SuccessionTelemetry.groundTraceOrNull(), "disabled: no ground trace carrier");
        assertNull(SuccessionTelemetry.awe5TraceOrNull(), "disabled: no AWE-5 trace carrier");

        SuccessionState s = new SuccessionState();
        SuccessionTelemetry.StateView view = SuccessionTelemetry.StateView.of(s);
        SuccessionTelemetry.recordSuccessionTransition(1L, "local", "minecraft:overworld", 1, 0, 0,
            SuccessionModel.Transition.HOLD, 0.0, 0.0, view, view);
        SuccessionTelemetry.recordDisturbanceDecomposition(1L, "minecraft:overworld", 1, 0, 0,
            0.0, 0.0, 0.0, 0.0, 0.0, null, null, null, null, false);
        assertEquals(0, SemanticTelemetry.size(), "disabled telemetry must emit nothing");
    }

    // ---------------------------------------------------------------------------------------------
    // §8.1 Behavioural equivalence: instrumentation is observation-only
    // ---------------------------------------------------------------------------------------------

    @Test
    void instrumentedAndUninstrumentedSuccessionRunsAreIdentical() {
        UTDConfig.semanticTelemetryEnabled = false;
        SuccessionState plain = runScenario(false);
        UTDConfig.semanticTelemetryEnabled = true;
        SemanticTelemetry.clear();
        SuccessionState instrumented = runScenario(true);
        assertStatesIdentical(plain, instrumented);
        assertTrue(SemanticTelemetry.size() > 0, "the instrumented run must have emitted records");
    }

    @Test
    void instrumentedAndUninstrumentedLocalDisturbanceRunsAreIdentical() {
        UTDConfig.semanticTelemetryEnabled = false;
        LocalEcologyState plain = runLocalScenario();
        UTDConfig.semanticTelemetryEnabled = true;
        LocalEcologyState instrumented = runLocalScenario();
        assertEquals(plain.localDisturbance(), instrumented.localDisturbance(), 0.0);
        assertStatesIdentical(plain.succession(), instrumented.succession());
    }

    /** A deterministic succession scenario; identical inputs must yield identical outputs. */
    private static SuccessionState runScenario(boolean telemetry) {
        SuccessionState s = new SuccessionState();
        long tick = 0L;
        for (int i = 0; i < 200; i++) {
            tick += SuccessionModel.UPDATE_INTERVAL_TICKS;
            double disturbance = (i % 7 == 0) ? 0.35 : 0.0;
            double support = (i % 5 == 0) ? 0.9 : 0.4;
            SuccessionTelemetry.StateView pre = telemetry ? SuccessionTelemetry.StateView.of(s) : null;
            SuccessionModel.Transition branch = SuccessionModel.update(s, disturbance, support, tick);
            if (telemetry) {
                SuccessionTelemetry.recordSuccessionTransition(tick, "local", "minecraft:overworld", 1,
                    0, 0, branch, disturbance, support, pre, SuccessionTelemetry.StateView.of(s));
            }
        }
        return s;
    }

    private static LocalEcologyState runLocalScenario() {
        LocalEcologyState local = new LocalEcologyState();
        long tick = 0L;
        for (int i = 0; i < 50; i++) {
            tick++;
            if (i % 3 == 0) {
                local.addDisturbance(0.4, DisturbanceInterpreter.EventType.FIRE);
            }
            double fresh = local.consumeFreshDisturbance();
            SuccessionModel.update(local.succession(), fresh, 0.5, tick);
            local.decayDisturbance(0.5);
        }
        return local;
    }

    private static void assertStatesIdentical(SuccessionState a, SuccessionState b) {
        assertEquals(a.stage(), b.stage(), "stage");
        assertEquals(a.degradationProgress(), b.degradationProgress(), 0.0, "degradationProgress");
        assertEquals(a.recoveryProgress(), b.recoveryProgress(), 0.0, "recoveryProgress");
        assertEquals(a.groundDisturbance(), b.groundDisturbance(), 0.0, "groundDisturbance");
        assertEquals(a.vegetationCondition(), b.vegetationCondition(), 0.0, "vegetationCondition");
        assertEquals(a.regenerationPotential(), b.regenerationPotential(), 0.0, "regenerationPotential");
        assertEquals(a.ecologicalStability(), b.ecologicalStability(), 0.0, "ecologicalStability");
        assertEquals(a.soilMaturity(), b.soilMaturity(), 0.0, "soilMaturity");
        assertEquals(a.lastSuccessionUpdate(), b.lastSuccessionUpdate(), "lastSuccessionUpdate");
    }
}
