package com.utdmod.marl;

import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** Headless controller tests: per-entity independence, cooldown, fallback and telemetry. */
class MarlSkeletonControllerTest {

    private static final UUID A = UUID.fromString("00000000-0000-0000-0000-000000000001");
    private static final UUID B = UUID.fromString("00000000-0000-0000-0000-000000000002");

    private static MinecraftObservation obs(long epoch, double... overrides) {
        double[] f = new double[32];
        if (overrides != null) {
            for (int i = 0; i < Math.min(overrides.length, 32); i++) f[i] = overrides[i];
        }
        return new MinecraftObservation(MinecraftObservationContract.SCHEMA_ID, f,
            epoch, epoch * 5, epoch * 5, 0, 0, 2.0, 3.0, 0b11111, false);
    }

    private static SkeletonActionContext ctx(boolean target, boolean los, boolean bow, long tick) {
        return new SkeletonActionContext(target, los, bow, true, false, false,
            tick, Long.MIN_VALUE, Long.MIN_VALUE);
    }

    private static final class FixturePolicy implements MinecraftSkeletonPolicy {
        private final SkeletonAction action;
        private final String obsSchema;
        private int calls;
        FixturePolicy(SkeletonAction action) {
            this(action, MinecraftObservationContract.SCHEMA_ID);
        }
        FixturePolicy(SkeletonAction action, String obsSchema) {
            this.action = action;
            this.obsSchema = obsSchema;
        }
        @Override public String policyId() { return "fixture-policy"; }
        @Override public String observationSchemaId() { return obsSchema; }
        @Override public String actionSchemaId() { return SkeletonActionContract.SCHEMA_ID; }
        @Override public MinecraftPolicyOutput decide(MinecraftObservation observation, long tick) {
            calls++;
            return new MinecraftPolicyOutput(action, 42L, "fixture");
        }
    }

    @Test
    void compatiblePolicyAppliesActionsAndPerEntityCooldownsAreIndependent() {
        MarlTelemetry telemetry = new MarlTelemetry(16);
        FixturePolicy policy = new FixturePolicy(SkeletonAction.FIRE);
        MarlSkeletonController c = new MarlSkeletonController(policy, telemetry, 5);
        assertTrue(c.compatibility().compatible());

        SkeletonDecision da = c.decide(A, "minecraft:skeleton", 10, 0, 0, obs(1), ctx(true, true, true, 10));
        assertEquals(SkeletonAction.FIRE, da.effectiveAction());
        assertEquals(DecisionStatus.APPLIED, da.status());
        assertEquals("ACTION_ALLOWED", da.reason());
        assertTrue(da.inferenceNanos() >= 0);
        assertEquals(1, c.stateCount());

        // Same entity is held back by decision cooldown; entity B is unaffected.
        SkeletonDecision cooldown = c.decide(A, "minecraft:skeleton", 11, 0, 0, obs(2), ctx(true, true, true, 11));
        assertEquals(SkeletonAction.HOLD, cooldown.effectiveAction());
        assertEquals(DecisionStatus.FALLBACK, cooldown.status());
        assertEquals("DECISION_COOLDOWN", cooldown.reason());
        assertEquals(1, c.stateCount());

        // Because the failed request set a new decision cooldown, use a fresh tick beyond it.
        SkeletonDecision db = c.decide(B, "minecraft:skeleton", 16, 0, 0, obs(3), ctx(true, true, true, 16));
        assertEquals(SkeletonAction.FIRE, db.effectiveAction());
        assertEquals(DecisionStatus.APPLIED, db.status());
        assertEquals(2, c.stateCount());

        // Entity A after decision cooldown but inside fire cooldown => FIRE_COOLDOWN.
        SkeletonDecision fireCd = c.decide(A, "minecraft:skeleton", 25, 0, 0, obs(4), ctx(true, true, true, 25));
        assertEquals("FIRE_COOLDOWN", fireCd.reason());
        assertEquals(DecisionStatus.FALLBACK, fireCd.status());

        MarlTelemetry.Snapshot snap = telemetry.snapshot();
        assertEquals(4, snap.decisions());
        assertEquals(2, snap.applied());
        assertEquals(2, snap.fallback());
        assertTrue(snap.fallbackActionValidation() >= 2);
        assertEquals(4, snap.bufferedEvents());
        assertEquals(4, telemetry.events().size());
        c.removeEntity(A);
        assertEquals(1, c.stateCount());
        assertNull(c.stateSnapshot(A));
        c.clear();
        assertEquals(0, c.stateCount());
    }

    @Test
    void recoveredPolicyIsBlockedAndAlwaysReturnsHoldWithFallbackTelemetry() {
        MarlModel model = MarlModel.loadBundled();
        RecoveredSkeletonPolicy recovered = new RecoveredSkeletonPolicy(model);
        MarlTelemetry telemetry = new MarlTelemetry();
        MarlSkeletonController c = new MarlSkeletonController(recovered, telemetry, 5);
        assertFalse(c.compatibility().compatible());
        SkeletonDecision d1 = c.decide(A, "minecraft:skeleton", 1, 0, 0, obs(1),
            ctx(true, true, true, 1));
        assertEquals(SkeletonAction.HOLD, d1.requestedAction());
        assertEquals(SkeletonAction.HOLD, d1.effectiveAction());
        assertEquals(DecisionStatus.FALLBACK, d1.status());
        assertTrue(d1.reason().startsWith("POLICY_INCOMPATIBLE"));
        MarlTelemetry.Snapshot snap = telemetry.snapshot();
        assertEquals(1, snap.fallbackPolicyIncompatible());
        assertEquals(0, snap.applied());
    }

    @Test
    void invalidObservationNullContextAndThrowingPolicyFallBackToHold() {
        FixturePolicy good = new FixturePolicy(SkeletonAction.APPROACH);
        MarlTelemetry telemetry = new MarlTelemetry();
        MarlSkeletonController c = new MarlSkeletonController(good, telemetry, 0);
        SkeletonDecision nullObs = c.decide(A, "skeleton", 1, 0, 0, null,
            ctx(true, true, true, 1));
        assertEquals("OBSERVATION_NULL", nullObs.reason());
        assertEquals(DecisionStatus.FALLBACK, nullObs.status());

        MinecraftObservation badSchema = new MinecraftObservation("other-schema",
            new double[32], 1, 1, 1, 0, 0, 0, 0, 0, false);
        SkeletonDecision schema = c.decide(A, "skeleton", 2, 0, 0, badSchema,
            ctx(true, true, true, 2));
        assertTrue(schema.reason().startsWith("OBSERVATION_SCHEMA_MISMATCH"));

        double[] nan = new double[32];
        nan[0] = Double.NaN;
        MinecraftObservation nonFinite = new MinecraftObservation(
            MinecraftObservationContract.SCHEMA_ID, nan, 1, 1, 1, 0, 0, 0, 0, 1, false);
        SkeletonDecision nf = c.decide(A, "skeleton", 3, 0, 0, nonFinite,
            ctx(true, true, true, 3));
        assertEquals("OBSERVATION_NON_FINITE", nf.reason());

        SkeletonDecision nullCtx = c.decide(A, "skeleton", 4, 0, 0, obs(1), null);
        assertEquals("ACTION_CONTEXT_NULL", nullCtx.reason());

        MinecraftSkeletonPolicy throwing = new MinecraftSkeletonPolicy() {
            @Override public String policyId() { return "throwing"; }
            @Override public String observationSchemaId() { return MinecraftObservationContract.SCHEMA_ID; }
            @Override public String actionSchemaId() { return SkeletonActionContract.SCHEMA_ID; }
            @Override public MinecraftPolicyOutput decide(MinecraftObservation o, long tick) {
                throw new IllegalStateException("boom");
            }
        };
        MarlSkeletonController cThrow = new MarlSkeletonController(throwing, new MarlTelemetry(), 0);
        SkeletonDecision thrown = cThrow.decide(A, "skeleton", 5, 0, 0, obs(1),
            ctx(true, true, true, 5));
        assertTrue(thrown.reason().startsWith("POLICY_FAILURE"));
        assertEquals(SkeletonAction.HOLD, thrown.effectiveAction());
        assertEquals(DecisionStatus.FALLBACK, thrown.status());

        MarlTelemetry.Snapshot snap = telemetry.snapshot();
        assertEquals(4, snap.decisions());
        assertEquals(4, snap.fallback());
        assertEquals(3, snap.fallbackObservationInvalid());
        assertEquals(1, snap.fallbackActionValidation());
        assertEquals(0, snap.applied());
    }

    @Test
    void incompatiblePolicyShortCircuitsBeforeObservationSampling() {
        FixturePolicy wrongObs = new FixturePolicy(SkeletonAction.FIRE, "wrong-obs-schema");
        MarlSkeletonController c = new MarlSkeletonController(wrongObs, new MarlTelemetry(), 5);
        assertFalse(c.compatibility().compatible());
        SkeletonDecision d = c.decide(A, "skeleton", 1, 0, 0, null, null);
        assertEquals(DecisionStatus.FALLBACK, d.status());
        assertTrue(d.reason().startsWith("POLICY_INCOMPATIBLE"));
        assertEquals(0, wrongObs.calls, "incompatible policy must never be invoked");
    }

    @Test
    void telemetryBufferIsBoundedAndDropsOldest() {
        MarlTelemetry telemetry = new MarlTelemetry(3);
        MarlSkeletonController c = new MarlSkeletonController(
            new FixturePolicy(SkeletonAction.HOLD), telemetry, 0);
        for (long t = 1; t <= 5; t++) {
            c.decide(A, "skeleton", t, 0, 0, obs(t), ctx(true, true, true, t));
        }
        MarlTelemetry.Snapshot snap = telemetry.snapshot();
        assertEquals(5, snap.decisions());
        assertEquals(3, snap.bufferedEvents());
        assertEquals(2, snap.droppedEvents());
        assertEquals(3, telemetry.events().size());
        assertEquals(3L, telemetry.events().get(0).tick());
        assertEquals(5L, telemetry.events().get(2).tick());
        telemetry.clear();
        assertEquals(0, telemetry.snapshot().decisions());
    }

    @Test
    void executorFailsClosedForNullInputs() {
        assertFalse(VanillaSkeletonActionExecutor.apply(null, SkeletonAction.HOLD, null));
        assertFalse(VanillaSkeletonActionExecutor.apply(null, SkeletonAction.FIRE, null));
    }
}
