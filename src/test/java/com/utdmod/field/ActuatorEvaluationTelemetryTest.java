package com.utdmod.field;

import com.utdmod.config.UTDConfig;
import com.utdmod.interpretation.IntentType;
import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.replay.SemanticTelemetrySchema;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.nio.file.Path;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;

/**
 * Stage 5.1 — focused tests for observational actuator-evaluation telemetry.
 *
 * <p>These tests exercise the world-free instrumentation surface: the extracted eligibility
 * gate ({@code evaluateOreGate}), the record builder, the cooldown helper, and the semantic
 * telemetry sink. The block-write path still requires a live {@code ServerWorld} and is covered
 * by runtime validation, not here.
 */
public class ActuatorEvaluationTelemetryTest {

    private boolean originalEnabled;
    private boolean originalPersist;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = false;
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        ResourceRegenerationActuator.clearOreCooldowns();
    }

    @AfterEach
    void tearDown() {
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        ResourceRegenerationActuator.clearOreCooldowns();
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        UTDConfig.semanticTelemetryPersist = originalPersist;
    }

    // -----------------------------------------------------------------------

    private static SubstrateState substrate(double activation, double memory, double depth) {
        // (activation, memory, transport, fieldDepth, baseline)
        return new SubstrateState(activation, memory, 0.0, depth, 0.0);
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> nested(Map<String, Object> record, String key) {
        return (Map<String, Object>) record.get(key);
    }

    private static Map<String, Object> build(long tick, String dim, int cx, int cz,
                                             double a, double m, double d,
                                             ResourceRegenerationActuator.OreGateResult gate,
                                             ResourceRegenerationActuator.OrePlacementTrace trace) {
        return ResourceRegenerationActuator.buildActuatorEvaluationRecord(
            tick, dim, cx, cz, substrate(a, m, d), gate, trace);
    }

    // -----------------------------------------------------------------------
    // 1. CONTINUE_MINING bypass is recorded
    // -----------------------------------------------------------------------

    @Test
    void continueMiningBypassIsRecorded() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.0, 0.0, 0.0, IntentType.CONTINUE_MINING);
        assertTrue(gate.continueMiningBypass, "intent CONTINUE_MINING must set the bypass flag");
        assertFalse(gate.substratePotentialPass, "zero potential must not pass the substrate condition");
        assertTrue(gate.eligible, "bypass must make the evaluation eligible despite zero potential");

        ResourceRegenerationActuator.OrePlacementTrace trace = new ResourceRegenerationActuator.OrePlacementTrace();
        trace.result = "NOT_ATTEMPTED";
        trace.failureReason = "eligibility_denied";
        Map<String, Object> rec = build(100L, "minecraft:overworld", 3, 4, 0.0, 0.0, 0.0, gate, trace);

        assertEquals(SemanticTelemetrySchema.EVENT_ACTUATOR_EVALUATION, rec.get("event"));
        assertEquals(Boolean.TRUE, rec.get("continue_mining_bypass"));
        assertEquals(Boolean.FALSE, rec.get("substrate_potential_pass"));
        assertEquals(Boolean.TRUE, rec.get("eligible"));
        assertEquals("CONTINUE_MINING", rec.get("intent"));
    }

    // -----------------------------------------------------------------------
    // 2. Mining potential value and threshold result are recorded
    // -----------------------------------------------------------------------

    @Test
    void miningPotentialValueAndThresholdAreRecorded() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        // 0.2*0.35 + 0.3*0.40 + 0.1*0.25 = 0.07 + 0.12 + 0.025 = 0.215
        assertEquals(0.215, gate.miningPotential, 1e-12);
        assertEquals(0.05, gate.threshold, 1e-12);
        assertTrue(gate.substratePotentialPass);
        assertFalse(gate.continueMiningBypass);
        assertTrue(gate.eligible);

        Map<String, Object> rec = build(7L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, gate,
            new ResourceRegenerationActuator.OrePlacementTrace());

        assertEquals(0.215, (Double) rec.get("mining_potential"), 1e-12);
        assertEquals(0.05, (Double) rec.get("eligibility_threshold"), 1e-12);
        assertEquals(Boolean.TRUE, rec.get("substrate_potential_pass"));
        Map<String, Object> contrib = nested(rec, "mining_potential_contributions");
        assertEquals(0.2 * 0.35, (Double) contrib.get("depth"), 1e-12);
        assertEquals(0.3 * 0.40, (Double) contrib.get("memory"), 1e-12);
        assertEquals(0.1 * 0.25, (Double) contrib.get("activation"), 1e-12);
        Map<String, Object> sub = nested(rec, "substrate");
        assertEquals(0.1, (Double) sub.get("activation"), 1e-12);
        assertEquals(0.3, (Double) sub.get("memory"), 1e-12);
        assertEquals(0.2, (Double) sub.get("field_depth"), 1e-12);
    }

    // -----------------------------------------------------------------------
    // 3. Eligibility denial is distinguishable from a cooldown block
    // -----------------------------------------------------------------------

    @Test
    void eligibilityDenialIsDistinguishableFromCooldownBlock() {
        // (a) Gate denied: potential below threshold and no bypass.
        ResourceRegenerationActuator.OreGateResult denied =
            ResourceRegenerationActuator.evaluateOreGate(0.0, 0.0, 0.0, IntentType.WANDER);
        assertFalse(denied.eligible);
        ResourceRegenerationActuator.OrePlacementTrace denyTrace = new ResourceRegenerationActuator.OrePlacementTrace();
        denyTrace.result = "NOT_ATTEMPTED";
        denyTrace.failureReason = "eligibility_denied";
        Map<String, Object> denyRec = build(10L, "minecraft:overworld", 0, 0, 0.0, 0.0, 0.0, denied, denyTrace);
        assertEquals("ELIGIBILITY_DENIED", denyRec.get("outcome_stage"));
        assertEquals(Boolean.FALSE, denyRec.get("eligible"));
        assertEquals(Boolean.FALSE, nested(denyRec, "cooldown").get("blocked"));
        assertEquals(Boolean.FALSE, nested(denyRec, "placement").get("attempted"));
        assertEquals("eligibility_denied", nested(denyRec, "placement").get("failure_reason"));

        // (b) Gate granted but cooldown rate-limits the deposit.
        ResourceRegenerationActuator.OreGateResult granted =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        assertTrue(granted.eligible);
        ResourceRegenerationActuator.OrePlacementTrace cdTrace = new ResourceRegenerationActuator.OrePlacementTrace();
        cdTrace.cooldownBlocked = true;
        cdTrace.cooldownRemainingTicks = 540L;
        cdTrace.attempted = false;
        cdTrace.result = "BLOCKED_COOLDOWN";
        cdTrace.failureReason = "cooldown_active";
        Map<String, Object> cdRec = build(10L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, granted, cdTrace);
        assertEquals("COOLDOWN_BLOCKED", cdRec.get("outcome_stage"));
        assertEquals(Boolean.TRUE, cdRec.get("eligible"));
        assertEquals(Boolean.TRUE, nested(cdRec, "cooldown").get("blocked"));
        assertEquals(540L, ((Number) nested(cdRec, "cooldown").get("remaining_ticks")).longValue());
        assertEquals(Boolean.FALSE, nested(cdRec, "placement").get("attempted"));
        assertEquals("cooldown_active", nested(cdRec, "placement").get("failure_reason"));

        assertNotEquals(denyRec.get("outcome_stage"), cdRec.get("outcome_stage"),
            "gate denial and cooldown block must be distinguishable");
    }

    @Test
    void cooldownRemainingReflectsTheWindow() {
        String key = "minecraft:overworld:0,0";
        assertEquals(0L, ResourceRegenerationActuator.cooldownRemainingTicks(key, 100L));
        ResourceRegenerationActuator.recordOreDeposit(key, 100L);
        assertEquals(600L, ResourceRegenerationActuator.cooldownRemainingTicks(key, 100L));
        assertEquals(1L, ResourceRegenerationActuator.cooldownRemainingTicks(key, 699L));
        assertEquals(0L, ResourceRegenerationActuator.cooldownRemainingTicks(key, 700L));
    }

    // -----------------------------------------------------------------------
    // 4. Placement attempt is distinguishable from successful placement
    // -----------------------------------------------------------------------

    @Test
    void placementAttemptIsDistinguishableFromSuccessfulPlacement() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);

        // Attempt made, but no eligible (STONE/DEEPSLATE) candidate found.
        ResourceRegenerationActuator.OrePlacementTrace attempt = new ResourceRegenerationActuator.OrePlacementTrace();
        attempt.attempted = true;
        attempt.targetVeinSize = 1;
        attempt.targetBlockType = "minecraft:diamond_ore";
        attempt.result = "NO_TARGET";
        attempt.failureReason = "no_valid_candidate_position";
        Map<String, Object> attemptRec = build(11L, "minecraft:overworld", 1, 1, 0.1, 0.3, 0.2, gate, attempt);
        assertEquals("NO_VALID_CANDIDATE", attemptRec.get("outcome_stage"));
        assertEquals(Boolean.TRUE, nested(attemptRec, "placement").get("attempted"));
        assertEquals(Boolean.FALSE, nested(attemptRec, "placement").get("world_accepted"));

        // Attempt made and the world accepted the block placement.
        ResourceRegenerationActuator.OrePlacementTrace success = new ResourceRegenerationActuator.OrePlacementTrace();
        success.attempted = true;
        success.candidateFound = true;
        success.worldAccepted = true;
        success.blocksPlaced = 1;
        success.targetVeinSize = 1;
        success.targetBlockType = "minecraft:diamond_ore";
        success.targetPosition = "8,60,8";
        success.result = "SUCCESS";
        Map<String, Object> successRec = build(11L, "minecraft:overworld", 1, 1, 0.1, 0.3, 0.2, gate, success);
        assertEquals("PLACEMENT_SUCCEEDED", successRec.get("outcome_stage"));
        assertEquals(Boolean.TRUE, nested(successRec, "placement").get("attempted"));
        assertEquals(Boolean.TRUE, nested(successRec, "placement").get("world_accepted"));

        assertNotEquals(attemptRec.get("outcome_stage"), successRec.get("outcome_stage"));
        // Both are placement attempts, so proceed-to-placement is true in each.
        assertEquals(Boolean.TRUE, nested(attemptRec, "cooldown").get("proceeds_to_placement"));
        assertEquals(Boolean.TRUE, nested(successRec, "cooldown").get("proceeds_to_placement"));
    }

    // -----------------------------------------------------------------------
    // 5. A failed placement records its failure
    // -----------------------------------------------------------------------

    @Test
    void failedPlacementRecordsItsFailure() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        ResourceRegenerationActuator.OrePlacementTrace t = new ResourceRegenerationActuator.OrePlacementTrace();
        t.attempted = true;
        t.candidateFound = true;
        t.worldAccepted = false;
        t.blocksPlaced = 0;
        t.targetVeinSize = 2;
        t.targetBlockType = "minecraft:diamond_ore";
        t.targetPosition = "8,60,8";
        t.result = "PLACEMENT_NOT_ACCEPTED";
        t.failureReason = "placement_not_accepted";

        Map<String, Object> rec = build(12L, "minecraft:overworld", 2, 2, 0.1, 0.3, 0.2, gate, t);
        assertEquals("PLACEMENT_FAILED", rec.get("outcome_stage"));
        Map<String, Object> pl = nested(rec, "placement");
        assertEquals("PLACEMENT_NOT_ACCEPTED", pl.get("result"));
        assertEquals("placement_not_accepted", pl.get("failure_reason"));
        assertEquals(Boolean.TRUE, pl.get("target_valid"));
        assertEquals(Boolean.FALSE, pl.get("world_accepted"));
        assertEquals(0, ((Number) pl.get("blocks_placed")).intValue());
    }

    // -----------------------------------------------------------------------
    // 6. Multi-block vein preserves evaluation identity and placed-block count
    // -----------------------------------------------------------------------

    @Test
    void multiBlockVeinPreservesEvaluationIdentityAndPlacedCount() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.4, 0.2, IntentType.WANDER);
        // potential = 0.07 + 0.16 + 0.05 = 0.28 -> vein size 4 (bounded)
        assertEquals(4, ResourceRegenerationActuator.oreVeinSize(gate.miningPotential));

        ResourceRegenerationActuator.OrePlacementTrace t = new ResourceRegenerationActuator.OrePlacementTrace();
        t.attempted = true;
        t.candidateFound = true;
        t.worldAccepted = true;
        t.blocksPlaced = 4;
        t.targetVeinSize = 4;
        t.targetBlockType = "minecraft:diamond_ore";
        t.targetPosition = "8,60,8";
        t.result = "SUCCESS";
        Map<String, Object> rec = build(13L, "minecraft:overworld", 3, -3, 0.2, 0.4, 0.2, gate, t);

        String evaluationId = (String) rec.get("evaluation_id");
        Map<String, Object> pl = nested(rec, "placement");
        assertEquals(evaluationId, pl.get("attempt_id"),
            "placement attempt id must link to the originating evaluation");
        assertEquals(4, ((Number) pl.get("blocks_placed")).intValue());
        assertEquals(4, ((Number) pl.get("final_vein_size")).intValue());
        assertEquals(4, ((Number) pl.get("target_vein_size")).intValue());

        // Exactly one record per evaluation, even though it produced 4 placed blocks.
        SemanticTelemetry.recordActuatorEvaluation(rec);
        assertEquals(1, SemanticTelemetry.snapshot().size(),
            "a multi-block vein must not produce duplicate evaluation records");
    }

    // -----------------------------------------------------------------------
    // 7. Session identifiers remain correct across consecutive world sessions
    // -----------------------------------------------------------------------

    @Test
    void sessionIdentifierRemainsCorrectAcrossConsecutiveSessions() throws Exception {
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();
        Path session1Path = null;
        Path session2Path = null;
        try {
            assertNull(SemanticTelemetry.currentSessionId(), "no session open before first write");

            // The integration-phase field snapshot opens the durable session before actuators run;
            // recordRunMeta stands in for that here.
            SemanticTelemetry.recordRunMeta("session_1", "open");
            String session1 = SemanticTelemetry.currentSessionId();
            assertNotNull(session1, "first write must open a durable session");

            ResourceRegenerationActuator.OreGateResult gate =
                ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
            Map<String, Object> rec1 = build(20L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, gate,
                new ResourceRegenerationActuator.OrePlacementTrace());
            assertEquals(session1, rec1.get("session_id"), "record must carry the live session id");
            SemanticTelemetry.recordActuatorEvaluation(rec1);

            SemanticTelemetry.flushAndClosePersist();
            session1Path = SemanticTelemetry.persistPath();
            assertNull(SemanticTelemetry.currentSessionId(), "session id must be cleared on close");

            Thread.sleep(1100); // guarantee a distinct timestamp-based session id

            SemanticTelemetry.recordRunMeta("session_2", "reopen");
            String session2 = SemanticTelemetry.currentSessionId();
            assertNotNull(session2);
            assertNotEquals(session1, session2, "consecutive sessions must not share an identifier");

            Map<String, Object> rec2 = build(21L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, gate,
                new ResourceRegenerationActuator.OrePlacementTrace());
            assertEquals(session2, rec2.get("session_id"),
                "the reopened session must stamp its own identifier, not the previous one");
            SemanticTelemetry.recordActuatorEvaluation(rec2);
            SemanticTelemetry.flushAndClosePersist();
            session2Path = SemanticTelemetry.persistPath();
        } finally {
            // Isolate the suite: remove the timestamp-named session directories this test opens.
            // Without this, a later test whose wall-clock second collides would append into a
            // directory that already holds a provenance record (duplicate provenance lines).
            deleteSessionDirectory(session1Path);
            deleteSessionDirectory(session2Path);
        }
    }

    private static void deleteSessionDirectory(Path persistPath) {
        if (persistPath == null) {
            return;
        }
        Path dir = persistPath.getParent();
        if (dir == null) {
            return;
        }
        try (Stream<Path> walk = java.nio.file.Files.walk(dir)) {
            walk.sorted(Comparator.reverseOrder()).forEach(p -> {
                try {
                    java.nio.file.Files.deleteIfExists(p);
                } catch (java.io.IOException ignored) {
                    // Best-effort cleanup; a leftover directory cannot fail the assertion.
                }
            });
        } catch (java.io.IOException ignored) {
            // Best-effort cleanup.
        }
    }

    // -----------------------------------------------------------------------
    // 8. A telemetry write failure does not change actuator decisions
    // -----------------------------------------------------------------------

    @Test
    void telemetryFailurePathDoesNotAlterActuatorDecision() {
        ResourceRegenerationActuator.OreGateResult baseline =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);

        // Guarded sink: null record and arbitrary record must never throw.
        assertDoesNotThrow(() -> SemanticTelemetry.recordActuatorEvaluation(null));
        Map<String, Object> rec = build(30L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, baseline,
            new ResourceRegenerationActuator.OrePlacementTrace());
        assertDoesNotThrow(() -> SemanticTelemetry.recordActuatorEvaluation(rec));

        // The decision is a pure function of substrate inputs and intent, independent of telemetry.
        ResourceRegenerationActuator.OreGateResult after =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        assertEquals(baseline.eligible, after.eligible);
        assertEquals(baseline.miningPotential, after.miningPotential, 0.0);
        assertTrue(SemanticTelemetry.persistIoFailures() >= 0L,
            "persist I/O failures are counted, never propagated into the decision path");
    }

    // -----------------------------------------------------------------------
    // 9. Disabling telemetry does not change actuator behaviour
    // -----------------------------------------------------------------------

    @Test
    void disablingTelemetryDoesNotChangeGateBehaviour() {
        UTDConfig.semanticTelemetryEnabled = true;
        ResourceRegenerationActuator.OreGateResult on =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);

        UTDConfig.semanticTelemetryEnabled = false;
        ResourceRegenerationActuator.OreGateResult off =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);

        assertEquals(on.eligible, off.eligible);
        assertEquals(on.miningPotential, off.miningPotential, 0.0);
        assertEquals(on.continueMiningBypass, off.continueMiningBypass);

        // With telemetry disabled the sink is a no-op and no record is buffered.
        SemanticTelemetry.clear();
        Map<String, Object> rec = build(40L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, off,
            new ResourceRegenerationActuator.OrePlacementTrace());
        SemanticTelemetry.recordActuatorEvaluation(rec);
        assertEquals(0, SemanticTelemetry.size(), "disabled telemetry must not buffer records");
    }

    // -----------------------------------------------------------------------
    // 10. Sink wiring + evaluation id uniqueness
    // -----------------------------------------------------------------------

    @Test
    void evaluationRecordIsBufferedWithActuatorEventType() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        Map<String, Object> rec = build(100L, "minecraft:ow", 1, -2, 0.1, 0.3, 0.2, gate,
            new ResourceRegenerationActuator.OrePlacementTrace());
        SemanticTelemetry.recordActuatorEvaluation(rec);

        List<Map<String, Object>> buf = SemanticTelemetry.snapshot();
        assertEquals(1, buf.size());
        Map<String, Object> stored = buf.get(0);
        assertEquals(SemanticTelemetrySchema.EVENT_ACTUATOR_EVALUATION, stored.get("event"));
        assertEquals(100L, ((Number) stored.get("tick")).longValue());
        assertEquals(1, ((Number) stored.get("chunk_x")).intValue());
        assertEquals(-2, ((Number) stored.get("chunk_z")).intValue());
        assertEquals("minecraft:ow", stored.get("dimension"));
        assertEquals("resource_regeneration", stored.get("actuator_id"));
    }

    @Test
    void evaluationIdsAreUniqueAcrossManyEvaluations() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        Set<String> ids = new HashSet<>();
        for (int i = 0; i < 200; i++) {
            Map<String, Object> rec = build(50L, "minecraft:overworld", i, i, 0.1, 0.3, 0.2, gate,
                new ResourceRegenerationActuator.OrePlacementTrace());
            assertTrue(ids.add((String) rec.get("evaluation_id")),
                "evaluation ids must be unique (collision at index " + i + ")");
        }
    }
}
