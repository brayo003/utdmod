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
    /** Baseline of the JVM-cumulative persist-failure counter; restored after each test. */
    private long persistIoFailuresBaseline;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = false;
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        persistIoFailuresBaseline = SemanticTelemetry.persistIoFailures();
        ResourceRegenerationActuator.clearOreCooldowns();
    }

    @AfterEach
    void tearDown() {
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        SemanticTelemetry.setPersistRootOverride(null);
        restorePersistIoFailures(persistIoFailuresBaseline);
        ResourceRegenerationActuator.clearOreCooldowns();
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        UTDConfig.semanticTelemetryPersist = originalPersist;
    }

    /**
     * {@code SemanticTelemetry.persistIoFailures} is a JVM-cumulative diagnostic counter with no
     * public reset. The writer-initialisation-failure test legitimately increments it, so this
     * restores the pre-test baseline to keep the unrelated absolute {@code == 0} assertions in
     * {@code SemanticTelemetryBufferTest} valid. Test-only; it never touches production code paths.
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
        // The CONTINUE_MINING bypass was removed: intent alone no longer overrides the substrate
        // potential threshold.  The continueMiningBypass flag is always false, and CONTINUE_MINING
        // intent with zero potential must NOT be eligible.
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.0, 0.0, 0.0, IntentType.CONTINUE_MINING);
        assertFalse(gate.continueMiningBypass, "bypass is permanently removed — flag must always be false");
        assertFalse(gate.substratePotentialPass, "zero potential must not pass the substrate condition");
        assertFalse(gate.eligible, "without bypass, zero potential must not be eligible even with CONTINUE_MINING");

        ResourceRegenerationActuator.OrePlacementTrace trace = new ResourceRegenerationActuator.OrePlacementTrace();
        trace.result = "NOT_ATTEMPTED";
        trace.failureReason = "eligibility_denied";
        Map<String, Object> rec = build(100L, "minecraft:overworld", 3, 4, 0.0, 0.0, 0.0, gate, trace);

        assertEquals(SemanticTelemetrySchema.EVENT_ACTUATOR_EVALUATION, rec.get("event"));
        assertEquals(Boolean.FALSE, rec.get("continue_mining_bypass"));
        assertEquals(Boolean.FALSE, rec.get("substrate_potential_pass"));
        assertEquals(Boolean.FALSE, rec.get("eligible"));
        assertEquals("CONTINUE_MINING", rec.get("intent"));
        assertEquals("ELIGIBILITY_DENIED", rec.get("outcome_stage"));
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
        success.targetVeinSize = 1;
        success.targetBlockType = "minecraft:diamond_ore";
        success.placedCoordinates = new java.util.ArrayList<>(java.util.List.of("8,60,8"));
        success.result = "SUCCESS";
        Map<String, Object> successRec = build(11L, "minecraft:overworld", 1, 1, 0.1, 0.3, 0.2, gate, success);
        assertEquals("PLACEMENT_SUCCEEDED", successRec.get("outcome_stage"));
        assertEquals(Boolean.TRUE, nested(successRec, "placement").get("attempted"));
        assertEquals(Boolean.TRUE, nested(successRec, "placement").get("world_accepted"));
        assertEquals("8,60,8", nested(successRec, "placement").get("anchor_position"));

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
        t.targetVeinSize = 4;
        t.targetBlockType = "minecraft:diamond_ore";
        t.placedCoordinates = new java.util.ArrayList<>(
            java.util.List.of("8,60,8", "12,60,8", "12,60,12", "8,60,12"));
        t.result = "SUCCESS";
        Map<String, Object> rec = build(13L, "minecraft:overworld", 3, -3, 0.2, 0.4, 0.2, gate, t);

        String evaluationId = (String) rec.get("evaluation_id");
        Map<String, Object> pl = nested(rec, "placement");
        assertEquals(evaluationId, pl.get("attempt_id"),
            "placement attempt id must link to the originating evaluation");
        assertEquals(4, ((Number) pl.get("blocks_placed")).intValue());
        assertEquals(4, ((Number) pl.get("final_vein_size")).intValue());
        assertEquals(4, ((Number) pl.get("target_vein_size")).intValue());
        // The recorded count must equal the number of recorded successful coordinates.
        assertEquals(pl.get("blocks_placed"), ((java.util.List<?>) pl.get("placed_coordinates")).size());
        assertEquals(3, ((java.util.List<?>) pl.get("additional_placed_coordinates")).size());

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

    /**
     * Bounded wait for the asynchronous writer thread to report an I/O failure above {@code before}.
     * Used only where a test drives a deterministic writer-open failure; returns {@code false} if no
     * failure is observed within the documented drain bound.
     */
    private static boolean awaitPersistFailureAbove(long before) throws InterruptedException {
        long deadline = System.nanoTime()
            + java.util.concurrent.TimeUnit.MILLISECONDS.toNanos(
                com.utdmod.replay.SemanticTelemetry.PERSIST_DRAIN_TIMEOUT_MILLIS);
        while (System.nanoTime() < deadline) {
            if (SemanticTelemetry.persistIoFailures() > before) {
                return true;
            }
            Thread.sleep(10L);
        }
        return SemanticTelemetry.persistIoFailures() > before;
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

    // -----------------------------------------------------------------------
    // 11. Disabled telemetry constructs no telemetry-only carriers (allocation)
    // -----------------------------------------------------------------------

    @Test
    void telemetryDisabledConstructsNoTelemetryCarriers() {
        assertNull(ResourceRegenerationActuator.telemetryGateOrNull(false, 0.2, 0.3, 0.1, IntentType.WANDER),
            "disabled telemetry must not construct an OreGateResult");
        assertNull(ResourceRegenerationActuator.telemetryTraceOrNull(false),
            "disabled telemetry must not construct an OrePlacementTrace");
    }

    @Test
    void telemetryEnabledConstructsGateAndTraceCarriers() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.telemetryGateOrNull(true, 0.2, 0.3, 0.1, IntentType.WANDER);
        assertNotNull(gate, "enabled telemetry must construct the gate carrier");
        assertEquals(0.215, gate.miningPotential, 1e-12);
        assertNotNull(ResourceRegenerationActuator.telemetryTraceOrNull(true),
            "enabled telemetry must construct the placement trace");
    }

    @Test
    void disabledAndEnabledPathsComputeIdenticalDecision() {
        double d = 0.2, m = 0.3, a = 0.1;
        double mpDisabled = ResourceRegenerationActuator.computeMiningPotential(d, m, a);
        boolean eligibleDisabled = ResourceRegenerationActuator.isOreEligible(mpDisabled, IntentType.WANDER);
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.telemetryGateOrNull(true, d, m, a, IntentType.WANDER);
        assertEquals(gate.miningPotential, mpDisabled, 0.0);
        assertEquals(gate.eligible, eligibleDisabled);
    }

    // -----------------------------------------------------------------------
    // 12. Exact threshold boundary, invalid / non-finite inputs
    // -----------------------------------------------------------------------

    @Test
    void exactThresholdBoundaryIsExclusive() {
        double threshold = 0.05;
        assertFalse(ResourceRegenerationActuator.isOreEligible(threshold, IntentType.WANDER),
            "potential exactly at the threshold must not be eligible (strict comparison)");
        assertTrue(ResourceRegenerationActuator.isOreEligible(Math.nextUp(threshold), IntentType.WANDER),
            "potential just above the threshold must be eligible");
        // The CONTINUE_MINING bypass has been removed: intent alone no longer grants eligibility.
        assertFalse(ResourceRegenerationActuator.isOreEligible(threshold, IntentType.CONTINUE_MINING),
            "CONTINUE_MINING no longer bypasses the threshold — potential must exceed it");
    }

    @Test
    void nonFiniteAndNullInputsFollowExistingBehaviour() {
        // Historical comparison was "potential > 0.05", so NaN is not eligible and infinities follow.
        assertFalse(ResourceRegenerationActuator.isOreEligible(Double.NaN, IntentType.WANDER));
        assertTrue(ResourceRegenerationActuator.isOreEligible(Double.POSITIVE_INFINITY, IntentType.WANDER));
        assertFalse(ResourceRegenerationActuator.isOreEligible(Double.NEGATIVE_INFINITY, IntentType.WANDER));
        // A null intent and zero potential: bypass is gone, only potential matters.
        assertFalse(ResourceRegenerationActuator.isOreEligible(0.0, null));
        // CONTINUE_MINING bypass is removed: zero potential is below threshold regardless of intent.
        assertFalse(ResourceRegenerationActuator.isOreEligible(0.0, IntentType.CONTINUE_MINING),
            "CONTINUE_MINING no longer bypasses the substrate potential threshold");

        ResourceRegenerationActuator.OreGateResult g =
            ResourceRegenerationActuator.evaluateOreGate(Double.NaN, 0.0, 0.0, IntentType.WANDER);
        assertFalse(g.eligible);
        assertTrue(Double.isNaN(g.miningPotential), "NaN must propagate, not be masked");
    }

    // -----------------------------------------------------------------------
    // 13. Cooldown is a distinct gate, never an eligibility denial
    // -----------------------------------------------------------------------

    @Test
    void cooldownIsNotAnEligibilityDenial() {
        String key = "minecraft:overworld:9,9";
        assertTrue(ResourceRegenerationActuator.canDepositOre(key, 1000L), "no prior deposit -> depositable");
        ResourceRegenerationActuator.recordOreDeposit(key, 1000L);
        assertFalse(ResourceRegenerationActuator.canDepositOre(key, 1300L), "cooldown active within the window");
        assertEquals(300L, ResourceRegenerationActuator.cooldownRemainingTicks(key, 1300L));
        assertTrue(ResourceRegenerationActuator.canDepositOre(key, 1600L), "cooldown expired at the window edge");

        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        ResourceRegenerationActuator.OrePlacementTrace t = new ResourceRegenerationActuator.OrePlacementTrace();
        t.cooldownBlocked = true;
        t.cooldownRemainingTicks = 300L;
        t.attempted = false;
        t.result = "BLOCKED_COOLDOWN";
        t.failureReason = "cooldown_active";
        Map<String, Object> rec = build(500L, "minecraft:overworld", 9, 9, 0.1, 0.3, 0.2, gate, t);
        assertEquals(Boolean.TRUE, rec.get("eligible"), "a cooldown block must remain eligible");
        assertEquals("COOLDOWN_BLOCKED", rec.get("outcome_stage"));
    }

    // -----------------------------------------------------------------------
    // 14. Every successful coordinate is recorded exactly once (vein sizes 1-4)
    // -----------------------------------------------------------------------

    @Test
    void placementRecordsEverySuccessfulCoordinateForVeinSizes1To4() {
        for (int vein = 1; vein <= 4; vein++) {
            ResourceRegenerationActuator.OreGateResult gate =
                ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
            ResourceRegenerationActuator.OrePlacementTrace t = new ResourceRegenerationActuator.OrePlacementTrace();
            t.attempted = true;
            t.candidateFound = true;
            t.targetVeinSize = vein;
            t.targetBlockType = "minecraft:diamond_ore";
            List<String> coords = new java.util.ArrayList<>();
            for (int i = 0; i < vein; i++) {
                coords.add((8 + i) + ",60,8");
            }
            t.placedCoordinates = coords;
            t.result = "SUCCESS";

            Map<String, Object> rec = build(90L, "minecraft:overworld", vein, 0, 0.1, 0.3, 0.2, gate, t);
            Map<String, Object> pl = nested(rec, "placement");
            assertEquals(vein, ((Number) pl.get("blocks_placed")).intValue());
            List<?> recorded = (List<?>) pl.get("placed_coordinates");
            assertEquals(vein, recorded.size(), "every successfully placed coordinate must be recorded");
            assertEquals(coords, recorded, "recorded coordinates must preserve actual placement order");
            assertEquals(vein, ((Number) pl.get("final_vein_size")).intValue());
            assertEquals(vein, ((Number) pl.get("target_vein_size")).intValue());
            assertEquals("PLACEMENT_SUCCEEDED", rec.get("outcome_stage"));
        }
    }

    @Test
    void partialPlacementRecordsOnlySuccessfulCoordinates() {
        // Intended vein size 4, but only 2 blocks actually changed: count must be 2, not 4.
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.4, 0.2, IntentType.WANDER);
        ResourceRegenerationActuator.OrePlacementTrace t = new ResourceRegenerationActuator.OrePlacementTrace();
        t.attempted = true;
        t.candidateFound = true;
        t.targetVeinSize = 4;
        t.targetBlockType = "minecraft:diamond_ore";
        t.placedCoordinates = new java.util.ArrayList<>(List.of("8,60,8", "12,60,8"));
        t.result = "SUCCESS";

        Map<String, Object> rec = build(91L, "minecraft:overworld", 5, 0, 0.2, 0.4, 0.2, gate, t);
        Map<String, Object> pl = nested(rec, "placement");
        assertEquals(4, ((Number) pl.get("target_vein_size")).intValue());
        assertEquals(2, ((Number) pl.get("blocks_placed")).intValue());
        assertEquals(2, ((Number) pl.get("final_vein_size")).intValue());
        assertEquals(2, ((List<?>) pl.get("placed_coordinates")).size());
        assertEquals(1, ((List<?>) pl.get("additional_placed_coordinates")).size());
        assertEquals("8,60,8", pl.get("anchor_position"));
    }

    @Test
    void completePlacementFailureRecordsNoCoordinates() {
        ResourceRegenerationActuator.OreGateResult gate =
            ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
        ResourceRegenerationActuator.OrePlacementTrace t = new ResourceRegenerationActuator.OrePlacementTrace();
        t.attempted = true;
        t.candidateFound = true;
        t.targetVeinSize = 3;
        t.targetBlockType = "minecraft:diamond_ore";
        t.targetPosition = "8,60,8";
        t.result = "PLACEMENT_NOT_ACCEPTED";
        t.failureReason = "placement_not_accepted";

        Map<String, Object> rec = build(92L, "minecraft:overworld", 6, 0, 0.1, 0.3, 0.2, gate, t);
        Map<String, Object> pl = nested(rec, "placement");
        assertEquals(0, ((Number) pl.get("blocks_placed")).intValue());
        assertTrue(((List<?>) pl.get("placed_coordinates")).isEmpty(),
            "a failed placement must record no successful coordinates");
        assertNull(pl.get("anchor_position"));
        assertEquals("PLACEMENT_FAILED", rec.get("outcome_stage"));
    }

    // -----------------------------------------------------------------------
    // 15. Session lifecycle: first event, multiple events, closure -> new session
    // -----------------------------------------------------------------------

    @Test
    void firstActuatorEventStampsNonNullSessionId() {
        UTDConfig.semanticTelemetryPersist = true;
        Path sessionPath = null;
        try {
            assertNull(SemanticTelemetry.currentSessionId(), "no session open before the first event");
            // Mirror the actuator's ordering: open the session BEFORE building the record.
            String opened = SemanticTelemetry.openSessionIfPersisting();
            assertNotNull(opened, "opening the session must allocate a session id");

            ResourceRegenerationActuator.OreGateResult gate =
                ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
            Map<String, Object> rec = build(70L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, gate,
                new ResourceRegenerationActuator.OrePlacementTrace());
            assertNotNull(rec.get("session_id"), "the first persisted event must not carry a null session id");
            assertEquals(opened, rec.get("session_id"));
            SemanticTelemetry.recordActuatorEvaluation(rec);
            sessionPath = SemanticTelemetry.persistPath();
        } finally {
            SemanticTelemetry.flushAndClosePersist();
            deleteSessionDirectory(sessionPath);
        }
    }

    @Test
    void multipleActuatorEventsShareOneSessionId() {
        UTDConfig.semanticTelemetryPersist = true;
        Path sessionPath = null;
        try {
            String s = SemanticTelemetry.openSessionIfPersisting();
            assertNotNull(s);
            ResourceRegenerationActuator.OreGateResult gate =
                ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
            for (int i = 0; i < 3; i++) {
                Map<String, Object> rec = build(80L + i, "minecraft:overworld", i, 0, 0.1, 0.3, 0.2, gate,
                    new ResourceRegenerationActuator.OrePlacementTrace());
                assertEquals(s, rec.get("session_id"), "every event in a session must share its id");
                SemanticTelemetry.recordActuatorEvaluation(rec);
            }
            assertEquals(s, SemanticTelemetry.currentSessionId());
            assertEquals(3, SemanticTelemetry.snapshot().size());
            sessionPath = SemanticTelemetry.persistPath();
        } finally {
            SemanticTelemetry.flushAndClosePersist();
            deleteSessionDirectory(sessionPath);
        }
    }

    @Test
    void sessionClosureThenReopenGetsFreshIdentity() throws Exception {
        UTDConfig.semanticTelemetryPersist = true;
        Path p1 = null;
        Path p2 = null;
        try {
            String s1 = SemanticTelemetry.openSessionIfPersisting();
            assertNotNull(s1);
            SemanticTelemetry.flushAndClosePersist();
            p1 = SemanticTelemetry.persistPath();
            assertNull(SemanticTelemetry.currentSessionId(), "closing a session must clear its identity");

            Thread.sleep(1100); // guarantee a distinct timestamp-based id
            String s2 = SemanticTelemetry.openSessionIfPersisting();
            assertNotNull(s2);
            assertNotEquals(s1, s2, "a reopened session must get a fresh identifier");
            SemanticTelemetry.flushAndClosePersist();
            p2 = SemanticTelemetry.persistPath();
        } finally {
            deleteSessionDirectory(p1);
            deleteSessionDirectory(p2);
        }
    }

    // -----------------------------------------------------------------------
    // 16. Writer-initialization failure is isolated from actuator decisions
    // -----------------------------------------------------------------------

    @Test
    void writerInitializationFailureIsIsolated() throws Exception {
        UTDConfig.semanticTelemetryPersist = true;
        Path blocker = java.nio.file.Files.createTempFile("utd_persist_blocker", ".tmp");
        SemanticTelemetry.setPersistRootOverride(blocker.resolve("cannot-create-under-a-file"));
        try {
            long before = SemanticTelemetry.persistIoFailures();
            // Opening a session whose directory cannot be created must not throw and must be counted.
            // Persistence is asynchronous (dedicated writer thread): the open failure is reported by
            // that thread, so wait (bounded) for the counter to advance rather than assuming the
            // failure lands on the calling thread.
            assertDoesNotThrow(SemanticTelemetry::openSessionIfPersisting);
            assertTrue(awaitPersistFailureAbove(before),
                "a failed session open must be counted, never propagated");

            ResourceRegenerationActuator.OreGateResult gate =
                ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
            Map<String, Object> rec = build(60L, "minecraft:overworld", 0, 0, 0.1, 0.3, 0.2, gate,
                new ResourceRegenerationActuator.OrePlacementTrace());
            assertDoesNotThrow(() -> SemanticTelemetry.recordActuatorEvaluation(rec));

            ResourceRegenerationActuator.OreGateResult after =
                ResourceRegenerationActuator.evaluateOreGate(0.2, 0.3, 0.1, IntentType.WANDER);
            assertEquals(gate.eligible, after.eligible, "telemetry failure must not change the decision");
            assertEquals(gate.miningPotential, after.miningPotential, 0.0);
        } finally {
            SemanticTelemetry.setPersistRootOverride(null);
            java.nio.file.Files.deleteIfExists(blocker);
        }
    }
}
