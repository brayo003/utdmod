package com.utdmod.marl.phase10;

import static org.junit.jupiter.api.Assertions.*;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.marl.phase9.Phase9ObservationContract;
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
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.BiPredicate;

/** Focused Phase 10C regressions: shared observation parity and settled execution semantics. */
class Phase10CObservationParityAndSettlementTest {
    private static boolean bootstrapped;
    private long previousTick;
    private boolean previousModal;

    private static synchronized void bootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true); initialized.setBoolean(null, true); bootstrapped = true;
    }

    private static Unsafe unsafe() throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true); return (Unsafe) field.get(null);
    }

    private static final class FixtureWorld extends ServerWorld {
        private PersistentStateManager manager;
        private long time;
        private BiPredicate<Integer, Integer> loaded = (x, z) -> true;
        @SuppressWarnings("unused") FixtureWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        static FixtureWorld create(PersistentStateManager manager,
                                   BiPredicate<Integer, Integer> loaded) throws Exception {
            FixtureWorld world = (FixtureWorld) unsafe().allocateInstance(FixtureWorld.class);
            world.manager = manager; world.loaded = loaded; return world;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return loaded.test(x, z); }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return time; }
    }

    private static ChunkTensionData newData() {
        return new ChunkTensionData();
    }

    private static FixtureWorld newWorld(ChunkTensionData data, BiPredicate<Integer, Integer> loaded)
            throws Exception {
        File dir = Files.createTempDirectory("phase10c-parity-").toFile();
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        return FixtureWorld.create(manager, loaded);
    }

    @BeforeEach void setUp() {
        previousTick = TensionTraceClock.getServerTick();
        previousModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = false;
        SkeletonContributionConfig.reset();
        SkeletonContributionService.resetForTests();
        Phase10ExecutionTracker.resetForTests();
    }

    @AfterEach void tearDown() {
        Phase10ExecutionTracker.resetForTests();
        SkeletonContributionService.resetForTests();
        SkeletonContributionConfig.reset();
        TensionTraceClock.setServerTick(previousTick);
        UTDConfig.modalEnabled = previousModal;
    }

    // ---- Investigation A: experiment-scoped substrate initializer ----

    @Test void sharedInitializerTouchesOnlyLoadedCandidatesAndPublishesBeforeObservation() throws Exception {
        bootstrap();
        TensionTraceClock.setServerTick(5L);
        ChunkTensionData data = newData();
        FixtureWorld world = newWorld(data, (x, z) -> Math.abs(x) <= 2 && Math.abs(z) <= 2);
        data.setExperimentIntegrationRegion(0, 0, Phase10ExperimentSubstrate.REGION_RADIUS_CHUNKS);
        Phase10ExperimentSubstrate.Initialization init =
            Phase10ExperimentSubstrate.initialize(data, world, 0, 0);

        List<ChunkPos> expectedCandidates = new ArrayList<>();
        for (int dx = -4; dx <= 4; dx++) for (int dz = -4; dz <= 4; dz++)
            expectedCandidates.add(new ChunkPos(dx, dz));
        assertEquals(expectedCandidates, init.candidates(), "dx outer / dz inner deterministic order");
        assertEquals(81, init.candidates().size());
        assertEquals(25, init.materialized().size());
        assertEquals(0, init.existing().size());
        assertEquals(56, init.unloaded().size());
        assertEquals(25, data.getSubstrateStatesView().size(),
            "only loaded candidates may be materialized; unloaded chunks are never fabricated");
        assertNull(data.getSubstrateState(new ChunkPos(4, 4)));
        assertNull(data.getSubstrateState(new ChunkPos(-3, 0)));
        assertEquals(25, data.getPublishedSubstrateView().size());
        assertTrue(init.publishedEpochId() >= 1L, "epoch must be committed before any observation");
        assertEquals(5L, init.publishedTick());

        // Exact five-position presence calculation at loaded-boundary chunk (2,2):
        // SELF present, N present, S absent, W present, E absent.
        Phase10Observation obs = Phase10OrdinaryObservation.sample(data, 2, 2,
            2 * 16.0 + 8.0, 2 * 16.0 + 8.0, 5L, 0, 0, 0, 0.2,
            UUID.fromString("a1000000-0000-0000-0000-000000000001"), Phase9Channels.FULL);
        assertEquals(91, obs.dimension());
        assertEquals(init.publishedEpochId(), obs.publishedEpochId());
        assertArrayEquals(new double[]{1.0, 1.0, 0.0, 1.0, 0.0},
            java.util.Arrays.copyOfRange(obs.features(), 50, 55), 0.0);
        assertTrue(obs.observedContributionIds().isEmpty(),
            "contribution history starts with an empty published ledger");

        // No missing chunk is ever marked present and no state outside the 9x9 region exists.
        assertNull(data.getSubstrateState(new ChunkPos(5, 0)));
        assertTrue(data.getPublishedSkeletonContributions(new ChunkPos(0, 0)).isEmpty());
    }

    @Test void initializerPreservesExistingStatesAndKeepsMonotonicEpochIdentity() throws Exception {
        bootstrap();
        TensionTraceClock.setServerTick(7L);
        ChunkTensionData data = newData();
        FixtureWorld world = newWorld(data, (x, z) -> true);
        var existing = data.getOrCreateSubstrateState(new ChunkPos(0, 0));
        data.reserveNextIntegrationEpochId(12L);
        data.setExperimentIntegrationRegion(0, 0, Phase10ExperimentSubstrate.REGION_RADIUS_CHUNKS);
        Phase10ExperimentSubstrate.Initialization init =
            Phase10ExperimentSubstrate.initialize(data, world, 0, 0);
        assertEquals(1, init.existing().size());
        assertEquals(80, init.materialized().size());
        assertNotNull(existing, "pre-existing state must exist before initialization");
        assertNotNull(data.getSubstrateState(new ChunkPos(0, 0)),
            "pre-existing state at the same chunk must remain present after integration");
        assertTrue(init.publishedEpochId() >= 12L,
            "epoch identifiers must not move backwards after prior production publication");
        assertTrue(data.getPublishedSubstrateView().containsKey(new ChunkPos(0, 0)));
    }

    @Test void headlessAndProductionOrdinarySemanticsAgreeForAllEighteenFeatures() throws Exception {
        bootstrap();
        Phase10Environment env = new Phase10Environment("FULL", "standard", 101002L, 0);
        Map<String, Object> reset = env.resetResult();
        int bit = ((Number) reset.get("evaluator_bit_a")).intValue();
        double cue = bit == 1 ? 0.90 : 0.20;
        double[] headless = (double[]) reset.get("observation");
        double[] production = Phase10TaskObservationAdapter.ordinaryFeatures(0, 0, 0, 0, 0, cue);
        assertArrayEquals(java.util.Arrays.copyOf(headless, 18), production, 0.0);
        for (int feature = 0; feature < 18; feature++)
            assertEquals(headless[feature], production[feature], 0.0, "feature " + feature);
    }

    // ---- Investigation C: shared 18-D ordinary feature semantics ----

    @Test void featureFifteenUsesZeroDistanceOneAndSignedAxisSemantics() {
        // Stage 0 target is (originX, originZ - 1).
        assertEquals(1.0, Phase10OrdinaryObservation.features(0, 0, -1, 0, 0, 0.2)[15], 0.0,
            "zero distance must be 1.0, matching the frozen headless semantics");
        assertEquals(-1.0, Phase10OrdinaryObservation.features(0, 1, -1, 0, 0, 0.2)[15], 0.0);
        assertEquals(1.0, Phase10OrdinaryObservation.features(0, -1, -1, 0, 0, 0.2)[15], 0.0);
        assertEquals(-1.0, Phase10OrdinaryObservation.features(0, 0, 0, 0, 0, 0.2)[15], 0.0);
        assertEquals(1.0, Phase10OrdinaryObservation.features(0, 0, -2, 0, 0, 0.2)[15], 0.0);
        // Equal-magnitude diagonal tie uses the z component sign, exactly as headless did.
        assertEquals(-1.0, Phase10OrdinaryObservation.features(0, 1, 0, 0, 0, 0.2)[15], 0.0);
        assertEquals(1.0, Phase10OrdinaryObservation.features(0, -1, -2, 0, 0, 0.2)[15], 0.0);
        assertEquals(1.0, Phase10OrdinaryObservation.features(1, 0, 0, 0, 0, 0.6)[15], 0.0,
            "stage 1 target equals origin having no spatial offset => zero-distance sentinel");
    }

    @Test void ordinaryFeaturesCoverEverySlotCueAndStageNeutralSemantics() {
        for (int stage = 0; stage < 6; stage++) {
            for (double cue : new double[]{0.2, 0.6, 0.9}) {
                double[] f = Phase10OrdinaryObservation.features(stage, 0, 0, 0, 0, cue);
                assertEquals(18, f.length);
                assertEquals(1.0, f[0], 0.0); assertEquals(1.0, f[1], 0.0);
                double expectedDx = stage == 4 || stage == 5 ? 0.5 : 0.0;
                double expectedDz = stage == 0 || stage == 2 ? -0.5 : 0.0;
                double expectedDistance = stage == 1 || stage == 3 ? 0.0 : 0.5;
                assertEquals(expectedDistance, f[2], 0.0);
                assertEquals(expectedDx, f[3], 0.0);
                assertEquals(expectedDz, f[4], 0.0);
                assertEquals(1.0, f[5], 0.0); assertEquals(1.0, f[6], 0.0);
                assertEquals(0.0, f[7], 0.0); assertEquals(1.0, f[8], 0.0);
                assertEquals(0.0, f[9], 0.0); assertEquals(1.0, f[10], 0.0);
                assertEquals(1.0, f[11], 0.0); assertEquals(0.0, f[12], 0.0);
                assertEquals(1.0, f[13], 0.0); assertEquals(cue, f[14], 0.0);
                assertEquals(1.0, f[16], 0.0); assertEquals(0.0, f[17], 0.0);
            }
        }
        // Neutral cue is independent from private cues; private cue isolation changes only slot 14.
        double[] low = Phase10OrdinaryObservation.features(2, 0, 0, 0, 0, 0.2);
        double[] high = Phase10OrdinaryObservation.features(2, 0, 0, 0, 0, 0.9);
        double[] neutral = Phase10OrdinaryObservation.features(2, 0, 0, 0, 0, 0.6);
        assertEquals(0.2, low[14], 0.0); assertEquals(0.9, high[14], 0.0);
        assertEquals(0.6, neutral[14], 0.0);
        for (int i = 0; i < 18; i++) if (i != 14) {
            assertEquals(low[i], high[i], 0.0);
            assertEquals(low[i], neutral[i], 0.0);
        }
        assertThrows(IllegalArgumentException.class, () ->
            Phase10OrdinaryObservation.features(0, 0, 0, 0, 0, 0.7));
    }

    @Test void observationProducedFromSharedBuilderSatisfiesFullNinetyOneDimensionalContract() throws Exception {
        bootstrap();
        TensionTraceClock.setServerTick(9L);
        ChunkTensionData data = newData();
        FixtureWorld world = newWorld(data, (x, z) -> Math.abs(x) <= 1 && Math.abs(z) <= 1);
        data.setExperimentIntegrationRegion(0, 0, Phase10ExperimentSubstrate.REGION_RADIUS_CHUNKS);
        Phase10ExperimentSubstrate.initialize(data, world, 0, 0);
        UUID agent = UUID.fromString("b2000000-0000-0000-0000-000000000002");
        for (int stage = 0; stage < 6; stage++) {
            Phase10Observation obs = Phase10OrdinaryObservation.sample(data, 0, 0,
                8.0, 8.0, 9L, stage, 0, 0, 0.6, agent, Phase9Channels.FULL);
            assertEquals(91, obs.dimension());
            assertEquals(Phase10ObservationContract.SCHEMA_ID, obs.schemaId());
            assertEquals(9L, obs.sampledServerTick());
            assertEquals(agent, obs.receiverId());
            assertEquals(stage, obs.stageId());
            for (int s = 0; s < 6; s++)
                assertEquals(s == stage ? 1.0 : 0.0, obs.features()[Phase10ObservationContract.stageIndex(s)], 0.0);
            // Target absent means no target entity; the frozen task cue still occupies feature 14.
            assertEquals(0.6, obs.features()[14], 0.0);
            assertArrayEquals(new double[]{1, 1, 1, 1, 1},
                java.util.Arrays.copyOfRange(obs.features(), 50, 55), 0.0);
            assertTrue(obs.observedContributionIds().isEmpty());
        }
    }

    // ---- Investigation B: physical settlement state machine ----

    private static Phase10ExecutionTracker.Sample sample(double x, double z, boolean idle,
            boolean following, boolean finished, boolean targetNear) {
        return new Phase10ExecutionTracker.Sample(true, x, 64.0, z, true,
            idle, following, finished, targetNear, false);
    }

    private static final class Capture implements Phase10ExecutionTracker.CompletionListener {
        final List<Phase10ExecutionTracker.ExecutionResult> results = new ArrayList<>();
        @Override public void completed(Phase10ExecutionTracker.ExecutionResult result) {
            results.add(result);
        }
    }

    @Test void activeNavigationOrDriftCannotCompleteBeforeStabilityWindow() {
        UUID id = UUID.randomUUID();
        Capture capture = new Capture();
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) ->
            sample(1.0, 0.0, false, true, false, false)); // inside tolerance but still moving
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "d1", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, capture);
        for (long tick = 2L; tick <= 80L; tick++) Phase10ExecutionTracker.tick(null, tick);
        assertTrue(capture.results.isEmpty(), "active navigation must not complete");

        // Position inside tolerance and navigation idle, but drifting > 0.05 resets the anchor.
        Phase10ExecutionTracker.resetForTests();
        Capture drifting = new Capture();
        final long[] ticker = {0L};
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) -> {
            double x = 1.0 + (ticker[0]++ % 2 == 0 ? 0.0 : 0.10);
            return sample(x, 0.0, true, false, true, false);
        });
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "d2", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, drifting);
        for (long tick = 2L; tick <= 60L; tick++) Phase10ExecutionTracker.tick(null, tick);
        assertTrue(drifting.results.isEmpty(), "drifting position must keep resetting stability");
        assertEquals(1, Phase10ExecutionTracker.pendingCount());
    }

    @Test void stableArrivalCompletesExactlyOnceAfterFiveConsecutiveTicks() {
        UUID id = UUID.randomUUID();
        Capture capture = new Capture();
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) ->
            sample(1.0, 0.0, true, false, true, false));
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "d1", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, capture);
        for (long tick = 2L; tick <= 5L; tick++) {
            Phase10ExecutionTracker.tick(null, tick);
            assertTrue(capture.results.isEmpty(), "stage cannot transition before settlement at tick " + tick);
        }
        Phase10ExecutionTracker.tick(null, 6L);
        assertEquals(1, capture.results.size());
        var result = capture.results.get(0);
        assertTrue(result.destinationReached());
        assertNull(result.failureReason());
        assertEquals(0, Phase10ExecutionTracker.pendingCount());
        Phase10ExecutionTracker.tick(null, 7L);
        assertEquals(1, capture.results.size(), "settlement callback must fire only once");
    }

    @Test void leavingToleranceResetsTheRequiredStabilitySamples() {
        UUID id = UUID.randomUUID();
        Capture capture = new Capture();
        final long[] sampleIndex = {0L};
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) -> {
            long i = sampleIndex[0]++;
            if (i < 2) return sample(1.0, 0.0, true, false, true, false); // two stable samples
            if (i == 2) return sample(5.0, 0.0, true, false, true, false); // outside tolerance -> reset
            return sample(1.0, 0.0, true, false, true, false);
        });
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "d1", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, capture);
        Phase10ExecutionTracker.tick(null, 2L);
        Phase10ExecutionTracker.tick(null, 3L);
        Phase10ExecutionTracker.tick(null, 4L); // tolerance reset
        for (long tick = 5L; tick <= 8L; tick++) {
            Phase10ExecutionTracker.tick(null, tick);
            assertTrue(capture.results.isEmpty(), "must require five fresh stable samples after reset");
        }
        Phase10ExecutionTracker.tick(null, 9L);
        assertEquals(1, capture.results.size());
        assertTrue(capture.results.get(0).destinationReached());
    }

    @Test void newCommandSupersedesOldCallbackAndOldCannotComplete() {
        UUID id = UUID.randomUUID();
        Capture oldCapture = new Capture();
        Capture newCapture = new Capture();
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) ->
            sample(tx, tz, true, false, true, false));
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "old", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, oldCapture);
        Phase10ExecutionTracker.tick(null, 2L);
        Phase10ExecutionTracker.recordCommandForTests("ep", 1, "new", id,
            SkeletonAction.APPROACH, 5, 64, 0, 5, 5, 3L, newCapture);
        assertEquals(1, oldCapture.results.size());
        assertEquals("SUPERSEDED_BY_NEW_COMMAND", oldCapture.results.get(0).failureReason());
        assertFalse(oldCapture.results.get(0).destinationReached());
        for (long tick = 4L; tick <= 9L; tick++) Phase10ExecutionTracker.tick(null, tick);
        assertEquals(1, oldCapture.results.size(), "superseded command can never complete");
        assertEquals(1, newCapture.results.size());
        assertTrue(newCapture.results.get(0).destinationReached());
        assertEquals(0, Phase10ExecutionTracker.pendingCount());
    }

    @Test void entityDisappearanceFailsClosedImmediately() {
        UUID id = UUID.randomUUID();
        Capture capture = new Capture();
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) ->
            Phase10ExecutionTracker.Sample.absent());
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "d1", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, capture);
        Phase10ExecutionTracker.tick(null, 2L);
        assertEquals(1, capture.results.size());
        assertEquals("ENTITY_UNAVAILABLE", capture.results.get(0).failureReason());
        assertFalse(capture.results.get(0).destinationReached());
        assertEquals(0, Phase10ExecutionTracker.pendingCount());
    }

    @Test void navigationTimeoutFailsClosedAndStageNeverTransitions() {
        UUID id = UUID.randomUUID();
        Capture capture = new Capture();
        Phase10ExecutionTracker.setEntitySamplerForTests((w, a, tx, tz) ->
            sample(0.0, 0.0, false, true, false, false));
        Phase10ExecutionTracker.recordCommandForTests("ep", 0, "d1", id,
            SkeletonAction.RETREAT, 0, 64, 0, 0, 0, 1L, capture);
        for (long tick = 2L; tick < 221L; tick++) {
            Phase10ExecutionTracker.tick(null, tick);
            assertTrue(capture.results.isEmpty(), "no transition before timeout");
        }
        Phase10ExecutionTracker.tick(null, 221L);
        assertEquals(1, capture.results.size());
        assertEquals("DESTINATION_NOT_REACHED_AT_NAVIGATION_DEADLINE",
            capture.results.get(0).failureReason());
        assertFalse(capture.results.get(0).destinationReached());
        assertEquals(0, Phase10ExecutionTracker.pendingCount());
    }
}
