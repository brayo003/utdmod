package com.utdmod.marl.phase2;

import com.utdmod.marl.DecisionStatus;
import com.utdmod.marl.MarlSkeletonConfig;
import com.utdmod.marl.MarlSkeletonController;
import com.utdmod.marl.MarlTelemetry;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonActionContext;
import com.utdmod.marl.SkeletonActionContract;
import com.utdmod.marl.SkeletonDecision;
import org.junit.jupiter.api.Test;

import java.util.Properties;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** Phase 2 controller schema/validation/cooldown/telemetry/config tests. */
class Phase2ControllerTest {
    private static final UUID A = UUID.fromString("10000000-0000-0000-0000-000000000001");
    private static final UUID B = UUID.fromString("10000000-0000-0000-0000-000000000002");

    private static Phase2Observation obs(double[] combat) {
        double[] full = new double[55];
        System.arraycopy(combat, 0, full, 0, Math.min(18, combat.length));
        for (int b = 0; b < 5; b++) full[50 + b] = 1.0;
        return new Phase2Observation(Phase2ObservationContract.SCHEMA_FULL, full,
            7L, 35L, 35L, 0, 0, 8.0, 8.0, 0b11111, false);
    }

    private static double[] combat(double health, boolean fireReady, boolean target) {
        double[] c = new double[18];
        c[0] = target ? 1.0 : 0.0;
        c[1] = target ? 1.0 : 0.0;
        c[2] = 0.25;
        c[3] = 0.25;
        c[4] = 0.0;
        c[5] = target ? 1.0 : 0.0;
        c[6] = 1.0;
        c[10] = 1.0;
        c[11] = fireReady ? 1.0 : 0.0;
        c[13] = health;
        c[14] = target ? 1.0 : 0.0;
        c[15] = 0.8;
        c[16] = 1.0;
        c[17] = 0.0;
        return c;
    }

    private static SkeletonActionContext ctx(boolean target, boolean los, boolean bow, long tick) {
        return new SkeletonActionContext(target, los, bow, true, false, false,
            tick, Long.MIN_VALUE, Long.MIN_VALUE);
    }

    @Test
    void configDefaultsRecoveredDisabledAndOptInPhase2() {
        MarlSkeletonConfig.reset();
        assertFalse(MarlSkeletonConfig.enabled);
        assertEquals(MarlSkeletonConfig.MODE_RECOVERED, MarlSkeletonConfig.policyMode);
        assertFalse(MarlSkeletonConfig.isPhase2Enabled());

        Properties p = new Properties();
        p.setProperty(MarlSkeletonConfig.KEY_POLICY_MODE, "phase2");
        MarlSkeletonConfig.load(p);
        assertTrue(MarlSkeletonConfig.isPhase2Enabled());
        assertFalse(MarlSkeletonConfig.enabled, "policy mode must not enable the controller");

        Properties bad = new Properties();
        bad.setProperty(MarlSkeletonConfig.KEY_POLICY_MODE, "bogus");
        MarlSkeletonConfig.load(bad);
        assertEquals(MarlSkeletonConfig.MODE_RECOVERED, MarlSkeletonConfig.policyMode);
        MarlSkeletonConfig.reset();
    }

    @Test
    void bundledPhase2PolicyIsCompatibleAndObservationsUseExactSchema() {
        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        Phase2MlpSkeletonPolicy policy = new Phase2MlpSkeletonPolicy(model);
        MarlSkeletonController controller = MarlSkeletonController.forPhase2(
            policy, new MarlTelemetry(), 5);
        assertTrue(controller.isPhase2());
        assertTrue(controller.phase2Compatibility().compatible());
        assertEquals(model.modelId() + ":" + model.modelVersion(), controller.policyId());

        // Compatible policy but wrong observation schema is rejected.
        SkeletonDecision schemaReject = controller.decidePhase2(A, "minecraft:skeleton", 1L,
            0, 0, Phase2ObservationAdapter.combatOnly(combat(1.0, true, true)),
            ctx(true, true, true, 1L));
        assertEquals(DecisionStatus.FALLBACK, schemaReject.status());
        assertTrue(schemaReject.reason().startsWith("OBSERVATION_SCHEMA_MISMATCH"));
        assertEquals(SkeletonAction.HOLD, schemaReject.effectiveAction());
        assertEquals(Phase2ObservationContract.SCHEMA_COMBAT, schemaReject.observationSchemaId());

        // Null / non-finite observations fail closed to HOLD.
        SkeletonDecision nullObs = controller.decidePhase2(A, "minecraft:skeleton", 10L,
            0, 0, null, ctx(true, true, true, 10L));
        assertEquals("OBSERVATION_NULL", nullObs.reason());
        double[] bad = combat(1.0, true, true);
        bad[2] = Double.NaN;
        SkeletonDecision nonFinite = controller.decidePhase2(A, "minecraft:skeleton", 20L,
            0, 0, obs(bad), ctx(true, true, true, 20L));
        assertEquals("OBSERVATION_NON_FINITE", nonFinite.reason());

        // Null action context rejected.
        SkeletonDecision nullCtx = controller.decidePhase2(A, "minecraft:skeleton", 30L,
            0, 0, obs(combat(1.0, true, true)), null);
        assertEquals("ACTION_CONTEXT_NULL", nullCtx.reason());
    }

    @Test
    void phase2PolicyAppliesValidationCooldownsAndPerEntityIsolation() {
        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        Phase2MlpSkeletonPolicy policy = new Phase2MlpSkeletonPolicy(model);
        MarlTelemetry telemetry = new MarlTelemetry();
        MarlSkeletonController controller = MarlSkeletonController.forPhase2(policy, telemetry, 5);

        // Find a combat context in which the real model requests FIRE and one for HOLD.
        Phase2Observation fireObs = null;
        for (double health = 0.2; health <= 1.0; health += 0.05) {
            for (boolean ready : new boolean[]{true, false}) {
                Phase2Observation candidate = obs(combat(health, ready, true));
                if (policy.decide(candidate, 1L).requestedAction() == SkeletonAction.FIRE) {
                    fireObs = candidate;
                    break;
                }
            }
            if (fireObs != null) break;
        }
        assertNotNull(fireObs, "trained model must select FIRE in some combat context");

        SkeletonDecision applied = controller.decidePhase2(A, "minecraft:skeleton", 1L,
            0, 0, fireObs, ctx(true, true, true, 1L));
        assertEquals(SkeletonAction.FIRE, applied.requestedAction());
        assertEquals(SkeletonAction.FIRE, applied.effectiveAction());
        assertEquals(DecisionStatus.APPLIED, applied.status());
        assertEquals("ACTION_ALLOWED", applied.reason());
        assertEquals(model.modelId() + ":" + model.modelVersion(), applied.policyId());
        assertEquals(Phase2ObservationContract.SCHEMA_FULL, applied.observationSchemaId());
        assertEquals(7L, applied.publishedEpochId());
        assertTrue(applied.inferenceNanos() >= 0);

        // Same entity within decision cooldown is blocked; other entity is independent.
        SkeletonDecision blocked = controller.decidePhase2(A, "minecraft:skeleton", 2L,
            0, 0, fireObs, ctx(true, true, true, 2L));
        assertEquals(DecisionStatus.FALLBACK, blocked.status());
        assertEquals("DECISION_COOLDOWN", blocked.reason());
        assertEquals(SkeletonAction.HOLD, blocked.effectiveAction());
        SkeletonDecision other = controller.decidePhase2(B, "minecraft:skeleton", 2L,
            0, 0, fireObs, ctx(true, true, true, 2L));
        assertEquals(DecisionStatus.APPLIED, other.status());
        assertEquals(SkeletonAction.FIRE, other.effectiveAction());

        // After decision cooldown (tick 7) but inside fire cooldown (tick 21) FIRE is rejected.
        SkeletonDecision fireCd = controller.decidePhase2(A, "minecraft:skeleton", 7L,
            0, 0, fireObs, ctx(true, true, true, 7L));
        assertEquals("FIRE_COOLDOWN", fireCd.reason());
        assertEquals(DecisionStatus.FALLBACK, fireCd.status());

        MarlTelemetry.Snapshot snap = telemetry.snapshot();
        assertEquals(4, snap.decisions());
        assertEquals(2, snap.applied());
        assertEquals(2, snap.fallback());
        assertTrue(snap.fallbackActionValidation() >= 2);
        assertEquals(StateCount(controller), 2);
    }

    private static int StateCount(MarlSkeletonController c) { return c.stateCount(); }

    @Test
    void incompatibleSchemaPolicyNeverInvokedAndThrowingPolicyFailsClosed() {
        // Policy claims combat schema; controller requires full 55-D schema.
        final int[] calls = {0};
        Phase2SkeletonPolicy wrongSchema = new Phase2SkeletonPolicy() {
            @Override public String policyId() { return "fixture-wrong-schema"; }
            @Override public String modelVersion() { return "v"; }
            @Override public String observationSchemaId() {
                return Phase2ObservationContract.SCHEMA_COMBAT;
            }
            @Override public String actionSchemaId() { return SkeletonActionContract.SCHEMA_ID; }
            @Override public Phase2PolicyOutput decide(Phase2Observation o, long tick) {
                calls[0]++;
                return new Phase2PolicyOutput(SkeletonAction.FIRE, 1L, "x", null);
            }
        };
        MarlTelemetry telemetry = new MarlTelemetry();
        MarlSkeletonController c = MarlSkeletonController.forPhase2(wrongSchema, telemetry, 5);
        assertFalse(c.phase2Compatibility().compatible());
        SkeletonDecision d = c.decidePhase2(A, "minecraft:skeleton", 1L, 0, 0,
            obs(combat(1.0, true, true)), ctx(true, true, true, 1L));
        assertEquals(DecisionStatus.FALLBACK, d.status());
        assertTrue(d.reason().startsWith("POLICY_INCOMPATIBLE"));
        assertEquals(0, calls[0], "incompatible policy must not be invoked");
        assertEquals(1, telemetry.snapshot().fallbackPolicyIncompatible());

        Phase2SkeletonPolicy throwing = new Phase2SkeletonPolicy() {
            @Override public String policyId() { return "fixture-throwing"; }
            @Override public String modelVersion() { return "v"; }
            @Override public String observationSchemaId() {
                return Phase2ObservationContract.SCHEMA_FULL;
            }
            @Override public String actionSchemaId() { return SkeletonActionContract.SCHEMA_ID; }
            @Override public Phase2PolicyOutput decide(Phase2Observation o, long tick) {
                throw new Phase2InferenceException(
                    Phase2InferenceException.Reason.NON_FINITE_LOGITS, "synthetic");
            }
        };
        MarlSkeletonController ct = MarlSkeletonController.forPhase2(throwing, new MarlTelemetry(), 5);
        SkeletonDecision fail = ct.decidePhase2(A, "minecraft:skeleton", 1L, 0, 0,
            obs(combat(1.0, true, true)), ctx(true, true, true, 1L));
        assertEquals(DecisionStatus.FALLBACK, fail.status());
        assertTrue(fail.reason().startsWith("POLICY_FAILURE_INFERENCE"));
        assertEquals(SkeletonAction.HOLD, fail.effectiveAction());
    }

    @Test
    void phase1ControllerDefaultsRemainIntact() {
        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        Phase2MlpSkeletonPolicy p2 = new Phase2MlpSkeletonPolicy(model);
        assertNotNull(p2.policyId());
        MarlSkeletonController p1 = new MarlSkeletonController(null, new MarlTelemetry(), 5);
        assertFalse(p1.isPhase2());
        assertFalse(p1.compatibility().compatible());
        assertEquals("none", p1.policyId());
    }
}
