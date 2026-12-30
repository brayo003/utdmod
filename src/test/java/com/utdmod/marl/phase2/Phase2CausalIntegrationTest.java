package com.utdmod.marl.phase2;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.DecisionStatus;
import com.utdmod.marl.MarlModel;
import com.utdmod.marl.MarlSkeletonController;
import com.utdmod.marl.MarlTelemetry;
import com.utdmod.marl.MinecraftObservation;
import com.utdmod.marl.MinecraftObservationAdapter;
import com.utdmod.marl.MinecraftObservationContract;
import com.utdmod.marl.PolicyCompatibilityReport;
import com.utdmod.marl.RecoveredSkeletonPolicy;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonActionContext;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.marl.VanillaSkeletonActionExecutor;
import com.utdmod.mob.ZombieSubstrateContributionConfig;
import com.utdmod.mob.ZombieSubstrateContributionService;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Headless Phase 2 causal integration with the real Java substrate path and the
 * frozen, new Phase 2 policy. No Minecraft client/server is launched.
 */
class Phase2CausalIntegrationTest {
    private static boolean bootstrapped;
    private long previousTick;
    private boolean previousModal;

    private static synchronized void ensureBootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
        bootstrapped = true;
    }

    private static Unsafe unsafe() throws Exception {
        Field f = Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        return (Unsafe) f.get(null);
    }

    @BeforeEach
    void setUp() {
        previousTick = TensionTraceClock.getServerTick();
        previousModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = false;
        ZombieSubstrateContributionConfig.reset();
        ZombieSubstrateContributionService.resetForTests();
    }

    @AfterEach
    void tearDown() {
        TensionTraceClock.setServerTick(previousTick);
        UTDConfig.modalEnabled = previousModal;
        ZombieSubstrateContributionConfig.reset();
        ZombieSubstrateContributionService.resetForTests();
    }

    static final class HeadlessWorld extends ServerWorld {
        @SuppressWarnings("unused")
        HeadlessWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        private PersistentStateManager manager;
        static HeadlessWorld create(PersistentStateManager manager) throws Exception {
            HeadlessWorld w = (HeadlessWorld) unsafe().allocateInstance(HeadlessWorld.class);
            w.manager = manager;
            return w;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return true; }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return 0L; }
    }

    private record Harness(HeadlessWorld world, ChunkTensionData data) {}

    private static Harness harness(String label) throws Exception {
        ensureBootstrap();
        ChunkTensionData data = new ChunkTensionData();
        File dir = new File(System.getProperty("java.io.tmpdir"),
            "utd-p2-causal-" + label + "-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("cannot create temp dir " + dir);
        }
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        return new Harness(HeadlessWorld.create(manager), data);
    }

    private static double[] combat(double health, double targetHealth, boolean fireReady,
                                   double alignment, double distNorm) {
        double[] c = new double[18];
        c[0] = 1.0;
        c[1] = 1.0;
        c[2] = distNorm;
        c[3] = distNorm;
        c[4] = 0.0;
        c[5] = 1.0;
        c[6] = 1.0;
        c[8] = 1.0;
        c[10] = 1.0;
        c[11] = fireReady ? 1.0 : 0.0;
        c[12] = fireReady ? 0.0 : 1.0;
        c[13] = health;
        c[14] = targetHealth;
        c[15] = alignment;
        c[16] = 1.0;
        c[17] = 0.0;
        return c;
    }

    private static SkeletonActionContext ctx(long tick) {
        return new SkeletonActionContext(true, true, true, true, false, false,
            tick, Long.MIN_VALUE, Long.MIN_VALUE);
    }

    private static Phase2Observation masked(Phase2Observation o) {
        double[] f = o.features();
        for (int i = 18; i < f.length; i++) f[i] = 0.0;
        return new Phase2Observation(Phase2ObservationContract.SCHEMA_FULL, f,
            o.publishedEpochId(), o.publishedTick(), o.sampledServerTick(), o.chunkX(), o.chunkZ(),
            o.entityX(), o.entityZ(), 0, o.resourceSupported());
    }

    @Test
    void zombieContributionChangesRealPublishedSubstrateAndDrivesNewPolicy() throws Exception {
        ChunkPos center = new ChunkPos(0, 0);
        TensionTraceClock.setServerTick(1L);

        // Disabled control: no zombie impulse, but still real integration/publish.
        Harness baseline = harness("baseline");
        ZombieSubstrateContributionConfig.setEnabled(false);
        var disabledReport = ZombieSubstrateContributionService.applyCounts(
            baseline.data(), Map.of(center, 8), 1L);
        assertEquals(0, disabledReport.contributedChunks());
        baseline.data().integrateAllSubstrateStates(baseline.world(), List.of(center));
        double[] baseActivation = new double[5];
        Harness boosted = harness("boosted");
        ZombieSubstrateContributionConfig.setEnabled(true);
        var report = ZombieSubstrateContributionService.applyCounts(
            boosted.data(), Map.of(center, 8), 1L);
        assertEquals(1, report.contributedChunks());
        boosted.data().integrateAllSubstrateStates(boosted.world(), List.of(center));

        // Adapter path: real published state -> 55-D Phase 2 observation.
        double[] c0 = combat(1.0, 1.0, true, 0.8, 0.25);
        Phase2Observation baseObs0 = Phase2ObservationAdapter.sample(
            baseline.data(), 0, 0, 8.0, 8.0, 1L, c0);
        Phase2Observation boostObs0 = Phase2ObservationAdapter.sample(
            boosted.data(), 0, 0, 8.0, 8.0, 1L, c0);
        assertTrue(baseObs0.chunkPresent(0) && boostObs0.chunkPresent(0));
        assertTrue(boostObs0.publishedEpochId() >= 1L);
        double baseA = baseObs0.features()[18];
        double boostA = boostObs0.features()[18];
        assertTrue(boostA > baseA, "published activation must rise: " + boostA + " vs " + baseA);
        assertTrue(boostA - baseA < 0.05, "effect must stay bounded");
        // Only the substrate slice may differ; combat and presence are identical.
        double[] bf = baseObs0.features();
        double[] ef = boostObs0.features();
        for (int i = 0; i < 18; i++) assertEquals(bf[i], ef[i], 0.0);
        for (int i = 50; i < 55; i++) assertEquals(bf[i], ef[i], 0.0);
        boolean substrateDiffers = false;
        for (int i = 18; i < 50; i++) if (bf[i] != ef[i]) substrateDiffers = true;
        assertTrue(substrateDiffers, "substrate slice must change after zombie contribution");

        Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
        Phase2MlpSkeletonPolicy policy = new Phase2MlpSkeletonPolicy(model);
        assertTrue(MarlSkeletonController.forPhase2(policy, new MarlTelemetry(), 5)
            .phase2Compatibility().compatible());

        // Search a deterministic combat grid for a state where the real trained policy's
        // requested action differs purely because of the real substrate change.
        Phase2Observation sensitiveBase = null;
        Phase2Observation sensitiveBoost = null;
        Phase2Observation sensitiveMasked = null;
        SkeletonAction sensitiveBaseAction = null;
        SkeletonAction sensitiveBoostAction = null;
        boolean foundMaskedDifference = false;
        List<double[]> grid = new ArrayList<>();
        double[] distances = {0.09, 0.18, 0.31, 0.5, 0.75};
        double[] aligns = {-1.0, -0.4, 0.0, 0.5, 1.0};
        for (boolean ready : new boolean[]{true, false}) {
            for (double d : distances) {
                for (double al : aligns) {
                    for (double h : new double[]{0.25, 0.6, 1.0}) {
                        for (double th : new double[]{0.25, 0.6, 1.0}) {
                            grid.add(combat(h, th, ready, al, d));
                        }
                    }
                }
            }
        }
        Random rnd = new Random(20262029L);
        for (int i = 0; i < 1200; i++) {
            double[] c = new double[18];
            c[0] = 1.0;
            c[1] = rnd.nextDouble() < 0.9 ? 1.0 : 0.0;
            c[2] = rnd.nextDouble();
            c[3] = (rnd.nextDouble() * 2 - 1) * c[2];
            c[4] = (rnd.nextDouble() * 2 - 1) * c[2];
            c[5] = rnd.nextDouble() < 0.85 ? 1.0 : 0.0;
            c[6] = 1.0;
            c[7] = rnd.nextDouble() < 0.1 ? 1.0 : 0.0;
            c[8] = 1.0;
            c[9] = rnd.nextDouble() < 0.1 ? 1.0 : 0.0;
            c[10] = 1.0;
            c[11] = rnd.nextDouble() < 0.5 ? 1.0 : 0.0;
            c[12] = c[11] > 0.5 ? 0.0 : rnd.nextDouble();
            c[13] = 0.05 + 0.95 * rnd.nextDouble();
            c[14] = 0.05 + 0.95 * rnd.nextDouble();
            c[15] = rnd.nextDouble() * 2 - 1;
            double theta = rnd.nextDouble() * 2 * Math.PI;
            c[16] = Math.cos(theta);
            c[17] = Math.sin(theta);
            grid.add(c);
        }
        for (double[] c : grid) {
            Phase2Observation baseObs = Phase2ObservationAdapter.sample(
                baseline.data(), 0, 0, 8.0, 8.0, 1L, c);
            Phase2Observation boostObs = Phase2ObservationAdapter.sample(
                boosted.data(), 0, 0, 8.0, 8.0, 1L, c);
            Phase2Observation maskedObs = masked(boostObs);
            SkeletonAction ba = policy.decide(baseObs, 1L).requestedAction();
            SkeletonAction ea = policy.decide(boostObs, 1L).requestedAction();
            SkeletonAction ma = policy.decide(maskedObs, 1L).requestedAction();
            if (ea != ba && sensitiveBase == null) {
                sensitiveBase = baseObs;
                sensitiveBoost = boostObs;
                sensitiveMasked = maskedObs;
                sensitiveBaseAction = ba;
                sensitiveBoostAction = ea;
            }
            if (ea != ma) foundMaskedDifference = true;
            if (sensitiveBase != null && foundMaskedDifference) break;
        }
        assertNotNull(sensitiveBase,
            "real Phase 2 policy must exhibit a substrate-driven action change somewhere");
        assertTrue(foundMaskedDifference,
            "substrate masking must also change some real policy action");
        assertNotEquals(sensitiveBaseAction, sensitiveBoostAction,
            "disabled vs zombie-contributed real substrate must change policy action");

        // Controller path on the causally sensitive state.
        MarlTelemetry telemetry = new MarlTelemetry();
        MarlSkeletonController controller = MarlSkeletonController.forPhase2(policy, telemetry, 5);
        UUID id = UUID.fromString("20000000-0000-0000-0000-000000000001");
        SkeletonDecision baseDecision = controller.decidePhase2(id, "minecraft:skeleton", 1L,
            0, 0, sensitiveBase, ctx(1L));
        assertEquals(sensitiveBaseAction, baseDecision.requestedAction());
        SkeletonDecision boostDecision = controller.decidePhase2(id, "minecraft:skeleton", 10L,
            0, 0, sensitiveBoost, ctx(10L));
        assertEquals(sensitiveBoostAction, boostDecision.requestedAction(),
            "controller decision must come from the bundled new policy, not a fixture");
        assertTrue(boostDecision.policyId().startsWith("phase2_B_seed2001"));
        assertTrue(boostDecision.policyId().contains(model.modelVersion()));
        assertEquals(Phase2ObservationContract.SCHEMA_FULL, boostDecision.observationSchemaId());
        assertEquals(boostObs0.publishedEpochId(), boostDecision.publishedEpochId());

        // Find a FIRE-requesting context for execute/cooldown-reject/subsequent-observation.
        Phase2Observation fireObs = null;
        for (double[] c : grid) {
            Phase2Observation candidate = Phase2ObservationAdapter.sample(
                boosted.data(), 0, 0, 8.0, 8.0, 1L, combat(c[13], c[14], true, c[15], c[2]));
            if (policy.decide(candidate, 1L).requestedAction() == SkeletonAction.FIRE) {
                fireObs = candidate;
                break;
            }
        }
        assertNotNull(fireObs, "trained policy must select FIRE for some real observation");
        MarlTelemetry loopTelemetry = new MarlTelemetry();
        MarlSkeletonController loop = MarlSkeletonController.forPhase2(policy, loopTelemetry, 5);
        UUID loopId = UUID.fromString("20000000-0000-0000-0000-000000000002");
        SkeletonDecision fired = loop.decidePhase2(loopId, "minecraft:skeleton", 20L,
            0, 0, fireObs, ctx(20L));
        assertEquals(SkeletonAction.FIRE, fired.requestedAction());
        assertEquals(SkeletonAction.FIRE, fired.effectiveAction());
        assertEquals(DecisionStatus.APPLIED, fired.status());
        assertEquals("ACTION_ALLOWED", fired.reason());
        // Simulated Java executor success recorded in telemetry; executor itself fails closed.
        loopTelemetry.recordExecution(true);
        assertFalse(VanillaSkeletonActionExecutor.apply(null, SkeletonAction.FIRE, null));
        loopTelemetry.recordExecution(false);
        assertEquals(1L, loopTelemetry.snapshot().executed());
        assertEquals(1L, loopTelemetry.snapshot().executionFailed());

        // Environment state change after execution -> subsequent observation changes.
        double[] afterCombat = fireObs.features().clone();
        double beforeTarget = afterCombat[14];
        afterCombat[14] = Math.max(0.0, beforeTarget - 0.25);
        afterCombat[11] = 0.0; // fire cooldown reflected in combat features
        afterCombat[12] = 0.25;
        Phase2Observation afterObs = Phase2ObservationAdapter.sample(
            boosted.data(), 0, 0, 8.0, 8.0, 25L, java.util.Arrays.copyOf(afterCombat, 18));
        assertNotEquals(beforeTarget, afterObs.features()[14], 1e-12);
        SkeletonDecision afterDecision = loop.decidePhase2(loopId, "minecraft:skeleton", 25L,
            0, 0, afterObs, ctx(25L));
        assertNotNull(afterDecision);
        assertTrue(afterDecision.effectiveAction() == SkeletonAction.HOLD
            || afterDecision.status() == DecisionStatus.APPLIED);

        // Validation rejection through controller: requesting FIRE again inside fire cooldown.
        SkeletonDecision rejected = loop.decidePhase2(loopId, "minecraft:skeleton", 26L,
            0, 0, fireObs, ctx(26L));
        assertNotEquals(DecisionStatus.APPLIED, rejected.status());
        // At tick 26 decision cooldown from previous fallback may dominate; the key
        // invariant is HOLD fallback, never an executed FIRE.
        assertEquals(SkeletonAction.HOLD, rejected.effectiveAction());
        assertEquals(DecisionStatus.FALLBACK, rejected.status());

        // Telemetry records requested vs effective, status/reason, schema, model id/version.
        var snap = loopTelemetry.snapshot();
        assertTrue(snap.decisions() >= 3);
        assertTrue(snap.applied() >= 1);
        assertTrue(snap.fallback() >= 1);
        assertTrue(loopTelemetry.events().stream().anyMatch(d ->
            d.requestedAction() == SkeletonAction.FIRE && d.effectiveAction() == SkeletonAction.FIRE
                && d.status() == DecisionStatus.APPLIED));
        assertTrue(loopTelemetry.events().stream().anyMatch(d ->
            d.effectiveAction() == SkeletonAction.HOLD && d.status() == DecisionStatus.FALLBACK
                && d.reason().contains("COOLDOWN")));
        assertTrue(loopTelemetry.events().stream().allMatch(d ->
            d.policyId().startsWith("phase2_B_seed2001") && d.policyId().contains("phase2-v1")
                && Phase2ObservationContract.SCHEMA_FULL.equals(d.observationSchemaId())));

        // Masked control observation is all zeros in substrate+presence and accepted with
        // finite inference (schema still exact; masking is an input, not a gate bypass).
        double[] mf = sensitiveMasked.features();
        for (int i = 18; i < 55; i++) assertEquals(0.0, mf[i], 0.0);
        Phase2InferenceResult maskedResult = Phase2Inference.infer(model, sensitiveMasked);
        assertTrue(Double.isFinite(maskedResult.value()));

        // Proof the policy is not the historical Stage 5E policy nor a fixture.
        MarlModel historical = MarlModel.loadBundled();
        RecoveredSkeletonPolicy recovered = new RecoveredSkeletonPolicy(historical);
        assertFalse(PolicyCompatibilityReport.check(recovered).compatible());
        assertNotEquals(historical.modelId(), model.modelId());
        assertFalse(historical.modelId().equals(model.modelId()));
        MinecraftObservation p1 = MinecraftObservationAdapter.sample(
            boosted.data(), 0, 0, 8.0, 8.0, 1L);
        assertTrue(p1.chunkPresent(0));
        assertEquals(MinecraftObservationContract.SCHEMA_ID, p1.schemaId());
        MarlSkeletonController blocked = new MarlSkeletonController(recovered, new MarlTelemetry(), 5);
        SkeletonDecision blockedDecision = blocked.decide(id, "minecraft:skeleton", 30L,
            0, 0, p1, ctx(30L));
        assertEquals(DecisionStatus.FALLBACK, blockedDecision.status());
        assertTrue(blockedDecision.reason().startsWith("POLICY_INCOMPATIBLE"));
    }
}
