package com.utdmod.marl.phase9;

import com.utdmod.marl.DecisionStatus;
import com.utdmod.marl.MarlSkeletonController;
import com.utdmod.marl.MarlTelemetry;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonActionContext;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.marl.comm.CoordinationEvaluation;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Properties;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** Phase 9 controller override-disable/fallback and 9E execution/telemetry tests. */
class Phase9ControllerAndExecutionTest {
    private static final UUID A = UUID.fromString("20000000-0000-0000-0000-000000000001");

    @AfterEach
    void tearDown() {
        Phase9Telemetry.resetForTests();
        Phase9TaskConfig.reset();
        Phase9ExecutionTracker.resetForTests();
    }

    private static Phase9Observation obs(long epoch, Phase2Sim sim) {
        double[] f = new double[Phase9ObservationContract.FULL_DIMENSION];
        // Cue the bundled policy strongly toward a concrete action by placing a target
        // signal east and ordinary target features.
        f[0] = 1.0;
        f[1] = 1.0;
        f[2] = 0.25;
        f[5] = 1.0;
        f[6] = 1.0;
        f[10] = 1.0;
        f[11] = 1.0;
        f[13] = 1.0;
        f[14] = 1.0;
        f[15] = 1.0;
        f[16] = 1.0;
        f[Phase9ObservationContract.utdFeatureIndex(4, 4)] = 0.9;
        return new Phase9Observation(Phase9ObservationContract.SCHEMA_ID, f, epoch, 20L,
            20L, 0, 0, 8.0, 8.0, 0b11111, A, Phase9Channels.FULL, List.of(11L));
    }

    private enum Phase2Sim { FULL, FULL_DATA_ALT }

    private static SkeletonActionContext ctx(long tick) {
        return new SkeletonActionContext(true, true, true, true, false, false,
            tick, Long.MIN_VALUE, Long.MIN_VALUE);
    }

    private static CoordinationEvaluation coordination(SkeletonAction recommended) {
        return new CoordinationEvaluation(true, "TEST_ELIGIBLE", recommended,
            "TARGET_INFORMATION", 0.99, 0.8, 1L, 10L, 0.7, true, List.of());
    }

    @Test
    void phase9NeverAppliesDeterministicCoordinationOverride() throws Exception {
        Phase9PolicyModel model = Phase9PolicyModel.loadBundled();
        Phase9MlpSkeletonPolicy policy = new Phase9MlpSkeletonPolicy(model);
        Phase9Observation observation = obs(7L, Phase2Sim.FULL);
        SkeletonAction learned = policy.decide(observation, 20L).requestedAction();
        // Choose a coordination recommendation that differs from the learned action.
        SkeletonAction override = learned == SkeletonAction.RETREAT
            ? SkeletonAction.APPROACH : SkeletonAction.RETREAT;

        MarlSkeletonController controller = MarlSkeletonController.forPhase9(
            policy, new MarlTelemetry(), 5);
        assertTrue(controller.isPhase9());
        assertFalse(controller.isPhase2());
        assertTrue(controller.phase9Compatibility().compatible());

        SkeletonDecision decision = controller.decidePhase9(A, "minecraft:skeleton", 20L,
            0, 0, observation, ctx(20L), coordination(override));
        assertEquals(learned, decision.requestedAction());
        assertEquals(learned, decision.effectiveAction());
        assertFalse(decision.coordinationApplied(),
            "Phase 9 learned action must not be overridden by deterministic coordination");
        assertEquals("PHASE9_DETERMINISTIC_OVERRIDE_DISABLED", decision.coordinationReason());
        assertEquals(override, decision.coordinationRecommendedAction());
        assertEquals(0.99, decision.coordinationSalience(), 0.0);
        assertEquals(List.of(11L), decision.observedContributionIds());
        assertNotNull(decision.actionProbabilities());
        assertEquals(7, decision.actionProbabilities().length);
        assertNotEquals(DecisionStatus.FALLBACK, decision.status());
    }

    @Test
    void phase9FailsClosedOnUnpublishedWrongSchemaNonFiniteAndNullContext() {
        Phase9MlpSkeletonPolicy policy = new Phase9MlpSkeletonPolicy(
            Phase9PolicyModel.loadBundled());
        MarlSkeletonController controller = MarlSkeletonController.forPhase9(
            policy, new MarlTelemetry(), 5);

        SkeletonDecision unpublished = controller.decidePhase9(A, "minecraft:skeleton", 1L,
            0, 0, obs(0L, Phase2Sim.FULL), ctx(1L), coordination(SkeletonAction.APPROACH));
        assertEquals(DecisionStatus.FALLBACK, unpublished.status());
        assertEquals("OBSERVATION_NOT_PUBLISHED", unpublished.reason());
        assertEquals(SkeletonAction.HOLD, unpublished.effectiveAction());
        assertFalse(unpublished.coordinationApplied());

        SkeletonDecision wrongSchema = controller.decidePhase9(A, "minecraft:skeleton", 2L,
            0, 0, null, ctx(2L), null);
        assertEquals("OBSERVATION_NULL", wrongSchema.reason());
        assertEquals(DecisionStatus.FALLBACK, wrongSchema.status());

        double[] bad = new double[Phase9ObservationContract.FULL_DIMENSION];
        bad[7] = Double.POSITIVE_INFINITY;
        SkeletonDecision nonFinite = controller.decidePhase9(A, "minecraft:skeleton", 3L,
            0, 0, new Phase9Observation(Phase9ObservationContract.SCHEMA_ID, bad, 1L, 1L, 1L,
                0, 0, 0.0, 0.0, 0, A, Phase9Channels.FULL, List.of()), ctx(3L), null);
        assertEquals("OBSERVATION_NON_FINITE", nonFinite.reason());
        assertEquals(DecisionStatus.FALLBACK, nonFinite.status());

        SkeletonDecision nullCtx = controller.decidePhase9(A, "minecraft:skeleton", 4L,
            0, 0, obs(1L, Phase2Sim.FULL), null, null);
        assertEquals("ACTION_CONTEXT_NULL", nullCtx.reason());
        assertEquals(DecisionStatus.FALLBACK, nullCtx.status());

        // Null policy is explicitly incompatible and fails closed.
        MarlSkeletonController nullPolicy = MarlSkeletonController.forPhase9(null,
            new MarlTelemetry());
        assertFalse(nullPolicy.phase9Compatibility().compatible());
        SkeletonDecision incompatible = nullPolicy.decidePhase9(A, "minecraft:skeleton", 5L,
            0, 0, obs(1L, Phase2Sim.FULL), ctx(5L), null);
        assertEquals(DecisionStatus.FALLBACK, incompatible.status());
        assertTrue(incompatible.reason().contains("POLICY_INCOMPATIBLE"));
    }

    @Test
    void classifyPhysicalStateDistinguishesObservedBlockedAndNoResponse() {
        // Movement: measured displacement is observed; zero displacement is blocked only
        // when collision/immobilization evidence exists, otherwise no physical response.
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.APPROACH, 1.0, 0.0,
                false, false, false, false));
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_BLOCKED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.APPROACH, 0.0, 0.0,
                true, false, false, false));
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_BLOCKED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.APPROACH, 0.0, 0.0,
                false, true, false, false));
        assertEquals(Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.APPROACH, 0.0, 0.0,
                false, false, false, false));
        // HOLD is a no-op, never "physical response observed".
        assertEquals(Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.HOLD, 5.0, 90.0,
                false, false, true, true));
        // AIM: orientation change observed; blocked on collision only.
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.AIM, 0.0, 5.0,
                false, false, false, false));
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_BLOCKED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.AIM, 0.0, 0.0,
                true, false, false, false));
        assertEquals(Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.AIM, 0.0, 0.0,
                false, false, false, false));
        // FIRE: hit/projectile/alignment observed; no effect otherwise.
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.FIRE, 0.0, 0.0,
                false, false, true, false));
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.FIRE, 0.0, 0.0,
                false, false, false, true));
        assertEquals(Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.FIRE, 0.0, 2.0,
                false, false, false, false));
        assertEquals(Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE,
            Phase9ExecutionTracker.classifyPhysicalState(SkeletonAction.FIRE, 0.0, 0.0,
                false, false, false, false));
        assertEquals(Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE,
            Phase9ExecutionTracker.classifyPhysicalState(null, 1.0, 1.0,
                false, false, true, true));
    }

    @Test
    void executionMeasurementRemainsOpenThroughGraceAndClosesAtDeadline() {
        long due = 100L;
        int grace = 7;
        assertFalse(Phase9ExecutionTracker.measurementDeadlineReached(due - 1, due, grace));
        assertFalse(Phase9ExecutionTracker.measurementDeadlineReached(due, due, grace));
        assertFalse(Phase9ExecutionTracker.measurementDeadlineReached(due + grace - 1, due, grace));
        assertTrue(Phase9ExecutionTracker.measurementDeadlineReached(due + grace, due, grace));
        assertTrue(Phase9ExecutionTracker.measurementDeadlineReached(due + grace + 1, due, grace));
        assertTrue(Phase9ExecutionTracker.measurementDeadlineReached(due, due, 0),
            "zero grace still closes after the due-tick sample");
    }

    @Test
    void telemetryRecordsDecisionAndNoCommandWithLinkedIds() throws Exception {
        Path tmp = Files.createTempFile("phase9-telemetry-", ".jsonl");
        try {
            Properties props = new Properties();
            props.setProperty(Phase9Telemetry.KEY_ENABLED, "true");
            props.setProperty(Phase9Telemetry.KEY_FILE, tmp.toString());
            Phase9Telemetry.configure(props);
            assertTrue(Phase9Telemetry.isEnabled());

            Phase9PolicyModel model = Phase9PolicyModel.loadBundled();
            Phase9MlpSkeletonPolicy policy = new Phase9MlpSkeletonPolicy(model);
            MarlSkeletonController controller = MarlSkeletonController.forPhase9(
                policy, new MarlTelemetry(), 5);
            Phase9Observation observation = obs(3L, Phase2Sim.FULL);
            SkeletonDecision decision = controller.decidePhase9(A, "minecraft:skeleton", 20L,
                0, 0, observation, ctx(20L), coordination(SkeletonAction.RETREAT));
            String decisionId = Phase9ExecutionTracker.newDecisionId(A, 20L);
            Phase9ExecutionTracker.recordDecision(decisionId, decision, observation,
                coordination(SkeletonAction.RETREAT), 20L);
            Phase9ExecutionTracker.recordNoCommand(decisionId, decision, 20L);

            String content = Files.readString(tmp, StandardCharsets.UTF_8);
            List<String> lines = content.lines().filter(l -> !l.isBlank()).toList();
            assertEquals(2, lines.size());
            assertTrue(lines.get(0).contains("\"event\":\"DECISION_SELECTED\""));
            assertTrue(lines.get(0).contains("\"decision_id\":\"" + decisionId + "\""));
            assertTrue(lines.get(0).contains("\"coordination_applied\":false"));
            assertTrue(lines.get(0).contains("PHASE9_DETERMINISTIC_OVERRIDE_DISABLED"));
            assertTrue(lines.get(0).contains("\"observation_published_only\":true"));
            assertTrue(lines.get(1).contains("\"event\":\"NO_PHYSICAL_RESPONSE\""));
            assertTrue(lines.get(1).contains("\"decision_id\":\"" + decisionId + "\""));
            assertTrue(lines.get(1).contains("\"physical_response_observed\":false"));
        } finally {
            Phase9Telemetry.resetForTests();
            Files.deleteIfExists(tmp);
        }
    }

    @Test
    void decisionAndExecutionIdsAreUniqueAndTaskConfigParses() {
        Phase9ExecutionTracker.resetForTests();
        String d1 = Phase9ExecutionTracker.newDecisionId(A, 1L);
        String d2 = Phase9ExecutionTracker.newDecisionId(A, 1L);
        assertNotEquals(d1, d2);
        assertTrue(d1.startsWith("dec-"));
        assertTrue(d2.startsWith("dec-"));
        assertEquals(0, Phase9ExecutionTracker.pendingCount());

        Properties props = new Properties();
        props.setProperty(Phase9TaskConfig.KEY_INTERVAL, "15");
        props.setProperty(Phase9TaskConfig.KEY_GRACE, "7");
        props.setProperty(Phase9TaskConfig.KEY_TASK_ENABLED, "true");
        props.setProperty(Phase9TaskConfig.KEY_TASK_ID, "collective_sync");
        props.setProperty(Phase9TaskConfig.KEY_ZONE_X, "12.5");
        props.setProperty(Phase9TaskConfig.KEY_ZONE_Y, "64");
        props.setProperty(Phase9TaskConfig.KEY_ZONE_Z, "-3.5");
        props.setProperty(Phase9TaskConfig.KEY_ZONE_RADIUS, "6");
        Phase9TaskConfig.load(props);
        assertEquals(15, Phase9TaskConfig.executionIntervalTicks);
        assertEquals(7, Phase9TaskConfig.executionGraceTicks);
        assertTrue(Phase9TaskConfig.taskEnabled);
        assertEquals("collective_sync", Phase9TaskConfig.taskId);
        assertEquals(12.5, Phase9TaskConfig.zoneX, 0.0);
        assertEquals(-3.5, Phase9TaskConfig.zoneZ, 0.0);
        assertEquals(6.0, Phase9TaskConfig.zoneRadius, 0.0);
    }
}
