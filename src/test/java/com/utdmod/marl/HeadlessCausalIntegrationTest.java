package com.utdmod.marl;

import com.utdmod.core.TensionTraceClock;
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
import java.nio.file.Files;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Headless causal integration using the real Java substrate integration/publication path.
 * No Minecraft server or client is launched. Fake world only supplies chunk-loaded state and
 * a PersistentStateManager for the real {@link ChunkTensionData}.
 */
class HeadlessCausalIntegrationTest {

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
        previousModal = com.utdmod.config.UTDConfig.modalEnabled;
        com.utdmod.config.UTDConfig.modalEnabled = false;
        ZombieSubstrateContributionConfig.reset();
        ZombieSubstrateContributionService.resetForTests();
    }

    @AfterEach
    void tearDown() {
        TensionTraceClock.setServerTick(previousTick);
        com.utdmod.config.UTDConfig.modalEnabled = previousModal;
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
            "utd-marl-causal-" + label + "-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("cannot create temp dir " + dir);
        }
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        return new Harness(HeadlessWorld.create(manager), data);
    }

    private static final class ThresholdPolicy implements MinecraftSkeletonPolicy {
        private final double activationThreshold;
        ThresholdPolicy(double activationThreshold) { this.activationThreshold = activationThreshold; }
        @Override public String policyId() { return "headless-threshold-fixture"; }
        @Override public String observationSchemaId() { return MinecraftObservationContract.SCHEMA_ID; }
        @Override public String actionSchemaId() { return SkeletonActionContract.SCHEMA_ID; }
        @Override public MinecraftPolicyOutput decide(MinecraftObservation o, long tick) {
            SkeletonAction action = o.features()[0] > activationThreshold
                ? SkeletonAction.FIRE : SkeletonAction.HOLD;
            return new MinecraftPolicyOutput(action, 10L, "threshold");
        }
    }

    private static SkeletonActionContext fireReadyContext(long tick) {
        return new SkeletonActionContext(true, true, true, true, false, false,
            tick, Long.MIN_VALUE, Long.MIN_VALUE);
    }

    @Test
    void zombieContributionChangesPublishedSubstrateObservationAndDrivesAction() throws Exception {
        ChunkPos center = new ChunkPos(0, 0);
        TensionTraceClock.setServerTick(1L);

        // Negative control: contribution disabled, but integrated through same real path.
        Harness baseline = harness("baseline");
        ZombieSubstrateContributionConfig.setEnabled(false);
        var disabledReport = ZombieSubstrateContributionService.applyCounts(
            baseline.data(), Map.of(center, 8), 1L);
        assertEquals(0, disabledReport.contributedChunks());
        baseline.data().integrateAllSubstrateStates(baseline.world(), List.of(center));
        MinecraftObservation baselineObs = MinecraftObservationAdapter.sample(
            baseline.data(), 0, 0, 8.0, 8.0, 1L);
        assertEquals(1L, baselineObs.publishedEpochId(),
            "real integration must publish an epoch snapshot");
        assertTrue(baselineObs.chunkPresent(0));
        double baselineA = baselineObs.features()[0];

        // Causal arm: bounded zombie contribution enabled through authoritative impulse path.
        Harness boosted = harness("boosted");
        ZombieSubstrateContributionConfig.setEnabled(true);
        var report = ZombieSubstrateContributionService.applyCounts(boosted.data(), Map.of(center, 8), 1L);
        assertEquals(1, report.contributedChunks());
        assertEquals(0.008, report.totalImpulse(), 1e-15);
        boosted.data().integrateAllSubstrateStates(boosted.world(), List.of(center));
        MinecraftObservation boostedObs = MinecraftObservationAdapter.sample(
            boosted.data(), 0, 0, 8.0, 8.0, 1L);
        double boostedA = boostedObs.features()[0];
        assertTrue(boostedA > baselineA,
            "zombie contribution must causally raise published activation: "
                + boostedA + " vs " + baselineA);
        assertTrue(boostedA - baselineA < 0.05,
            "effect must remain bounded: delta=" + (boostedA - baselineA));

        // Fixture policy (NOT trained/recovered) reacts to observed activation: HOLD -> FIRE.
        double mid = (baselineA + boostedA) / 2.0;
        ThresholdPolicy policy = new ThresholdPolicy(mid);
        MarlTelemetry telemetry = new MarlTelemetry();
        MarlSkeletonController controller = new MarlSkeletonController(policy, telemetry, 5);
        UUID id = UUID.randomUUID();
        SkeletonDecision holdDecision = controller.decide(id, "minecraft:skeleton", 1L,
            0, 0, baselineObs, fireReadyContext(1L));
        assertEquals(SkeletonAction.HOLD, holdDecision.effectiveAction());
        assertEquals(DecisionStatus.HOLD, holdDecision.status());
        SkeletonDecision fireDecision = controller.decide(id, "minecraft:skeleton", 2L,
            0, 0, boostedObs, fireReadyContext(2L));
        assertEquals(SkeletonAction.FIRE, fireDecision.effectiveAction());
        assertEquals(DecisionStatus.APPLIED, fireDecision.status());
        assertEquals(1, telemetry.snapshot().applied());

        // Same published observation fed to recovered policy: blocked, HOLD only.
        RecoveredSkeletonPolicy recovered = new RecoveredSkeletonPolicy(MarlModel.loadBundled());
        MarlSkeletonController blocked = new MarlSkeletonController(recovered, new MarlTelemetry(), 5);
        SkeletonDecision blockedDecision = blocked.decide(id, "minecraft:skeleton", 3L,
            0, 0, boostedObs, fireReadyContext(3L));
        assertFalse(blocked.compatibility().compatible());
        assertEquals(SkeletonAction.HOLD, blockedDecision.effectiveAction());
        assertEquals(DecisionStatus.FALLBACK, blockedDecision.status());
        assertTrue(blockedDecision.reason().startsWith("POLICY_INCOMPATIBLE"));
    }
}
