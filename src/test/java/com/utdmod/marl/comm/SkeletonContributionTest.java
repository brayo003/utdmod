package com.utdmod.marl.comm;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.SubstrateEventSink;
import com.utdmod.api.SubstrateEventValidator;
import com.utdmod.api.SubstrateSourceRegistry;
import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.DecisionStatus;
import com.utdmod.marl.MarlSkeletonController;
import com.utdmod.marl.MarlTelemetry;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonActionContext;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.marl.phase2.Phase2Observation;
import com.utdmod.marl.phase2.Phase2ObservationContract;
import com.utdmod.marl.phase2.Phase2PolicyOutput;
import com.utdmod.marl.phase2.Phase2SkeletonPolicy;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** Headless contract tests for the versioned skeleton contribution pathway. */
class SkeletonContributionTest {
    private static final UUID A = UUID.fromString("20000000-0000-0000-0000-000000000001");
    private static final UUID B = UUID.fromString("20000000-0000-0000-0000-000000000002");
    private static final ChunkPos ORIGIN = new ChunkPos(0, 0);
    private static final ChunkPos EAST = new ChunkPos(1, 0);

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
        SkeletonContributionConfig.reset();
        SkeletonContributionService.resetForTests();
        MarlPhase8Telemetry.resetForTests();
        SubstrateSourceRegistry.clearAll();
        SubstrateSourceRegistry.enableEnforcement();
    }

    @AfterEach
    void tearDown() {
        TensionTraceClock.setServerTick(previousTick);
        UTDConfig.modalEnabled = previousModal;
        SkeletonContributionConfig.reset();
        SkeletonContributionService.resetForTests();
        MarlPhase8Telemetry.resetForTests();
        SubstrateSourceRegistry.clearAll();
        SubstrateSourceRegistry.enableEnforcement();
        System.clearProperty("utd.phase8.telemetry_file");
        System.clearProperty("utd.phase8.telemetry_dir");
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
            "utd-comm-" + label + "-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory()) {
            throw new IllegalStateException("cannot create temp dir " + dir);
        }
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        return new Harness(HeadlessWorld.create(manager), data);
    }

    private static SkeletonContributionPayload payload(UUID contributor, ContributionKind kind,
                                                       ChunkPos chunk, long created, long expires,
                                                       double magnitude) {
        return new SkeletonContributionPayload(contributor, "minecraft:skeleton", kind,
            chunk, created, expires, magnitude, null);
    }

    private static SubstrateEvent eventFor(SkeletonContributionPayload p, double disturbance) {
        return new SubstrateEvent(
            Identifier.tryParse(SkeletonContributionProtocol.sourceId(p.contributorId())),
            SkeletonContributionProtocol.MAPPING_VERSION,
            SkeletonContributionProtocol.EVENT_TYPE,
            new Identifier("minecraft", "overworld"),
            p.originChunk(), p.createdTick(), Map.of(), disturbance, p);
    }

    @Test
    void configDefaultsAreOffAndUnsafeValuesFallBackToDefaults() {
        SkeletonContributionConfig.reset();
        assertFalse(SkeletonContributionConfig.enabled);
        assertFalse(SkeletonContributionConfig.coordinationEnabled);
        assertEquals(SkeletonContributionConfig.DEFAULT_TTL_TICKS,
            SkeletonContributionConfig.ttlTicks);
        assertEquals(SkeletonContributionConfig.DEFAULT_DECAY_FACTOR,
            SkeletonContributionConfig.decayFactor, 0.0);
        assertEquals(SkeletonContributionConfig.DEFAULT_PROPAGATION_HOPS,
            SkeletonContributionConfig.propagationMaxHops);

        Properties p = new Properties();
        p.setProperty(SkeletonContributionConfig.KEY_ENABLED, "true");
        p.setProperty(SkeletonContributionConfig.KEY_TTL_TICKS, "999999");
        p.setProperty(SkeletonContributionConfig.KEY_DECAY_FACTOR, "NaN");
        p.setProperty(SkeletonContributionConfig.KEY_PROPAGATION_HOPS, "-4");
        p.setProperty(SkeletonContributionConfig.KEY_COORDINATION_ENABLED, "true");
        SkeletonContributionConfig.load(p);
        assertTrue(SkeletonContributionConfig.enabled);
        assertTrue(SkeletonContributionConfig.coordinationEnabled);
        assertEquals(SkeletonContributionConfig.DEFAULT_TTL_TICKS,
            SkeletonContributionConfig.ttlTicks);
        assertEquals(SkeletonContributionConfig.DEFAULT_DECAY_FACTOR,
            SkeletonContributionConfig.decayFactor, 0.0);
        assertEquals(SkeletonContributionConfig.DEFAULT_PROPAGATION_HOPS,
            SkeletonContributionConfig.propagationMaxHops);
    }

    @Test
    void validatorEnforcesDeterministicMappingAndStrictProvenance() {
        SkeletonContributionPayload p = payload(A, ContributionKind.THREAT_DETECTED,
            ORIGIN, 10L, 110L, 0.8);
        double expected = SkeletonContributionConfig.disturbanceMagnitude(
            p.kind(), p.magnitude());
        assertEquals(expected, ContributionKind.THREAT_DETECTED.disturbanceWeight()
            * p.magnitude() * SkeletonContributionConfig.DEFAULT_IMPULSE_SCALE, 1e-12);
        assertTrue(SubstrateEventValidator.validate(eventFor(p, expected)).accepted);
        assertEquals(SubstrateEventValidator.RejectReason.INVALID_CONTRIBUTION,
            SubstrateEventValidator.validate(eventFor(p, expected + 0.1)).reason);
        SubstrateEvent wrongSource = new SubstrateEvent(
            new Identifier("utdmod", "skeleton_wrong"),
            SkeletonContributionProtocol.MAPPING_VERSION,
            SkeletonContributionProtocol.EVENT_TYPE,
            new Identifier("minecraft", "overworld"),
            ORIGIN, p.createdTick(), Map.of(), expected, p);
        assertEquals(SubstrateEventValidator.RejectReason.INVALID_CONTRIBUTION,
            SubstrateEventValidator.validate(wrongSource).reason);
        SkeletonContributionPayload badExpiry = payload(A, ContributionKind.THREAT_DETECTED,
            ORIGIN, 10L, 10L, 0.8);
        assertEquals(SubstrateEventValidator.RejectReason.INVALID_CONTRIBUTION,
            SubstrateEventValidator.validate(eventFor(badExpiry, expected)).reason);
        SkeletonContributionPayload wrongChunk = payload(A, ContributionKind.THREAT_DETECTED,
            EAST, 10L, 110L, 0.8);
        SubstrateEvent wrongOrigin = new SubstrateEvent(
            Identifier.tryParse(SkeletonContributionProtocol.sourceId(A)),
            SkeletonContributionProtocol.MAPPING_VERSION,
            SkeletonContributionProtocol.EVENT_TYPE,
            new Identifier("minecraft", "overworld"),
            ORIGIN, wrongChunk.createdTick(), Map.of(), expected, wrongChunk);
        assertEquals(SubstrateEventValidator.RejectReason.INVALID_CONTRIBUTION,
            SubstrateEventValidator.validate(wrongOrigin).reason);
    }

    @Test
    void sinkAcceptsContributionIntoWorkingLedgerAndInjectsRealImpulseWithPerUuidRateLimit()
            throws Exception {
        SkeletonContributionConfig.setEnabled(true);
        Harness h = harness("sink");
        SkeletonContributionPayload a1 = payload(A, ContributionKind.ENGAGEMENT_ACTIVE,
            ORIGIN, 10L, 110L, 0.8);
        SubstrateEventSink.ApplyResult r1 = SkeletonContributionService.submit(h.world(), a1);
        assertTrue(r1.applied, r1.detail);
        assertTrue(r1.ledgerId > 0);
        double expectedImpulse = SkeletonContributionConfig.disturbanceMagnitude(
            a1.kind(), a1.magnitude());
        assertEquals(expectedImpulse, h.data().consumeInstantaneousImpulse(ORIGIN), 1e-12);
        assertEquals(1, h.data().getSkeletonContributionLedger().workingSize());
        assertEquals(0, h.data().getPublishedSkeletonContributions(ORIGIN).size(),
            "working entry must not be published before an epoch commits");

        // Same UUID inside 5-tick window: rejected by per-source rate limit, no new ledger entry.
        SubstrateEventSink.ApplyResult r2 = SkeletonContributionService.submit(h.world(), a1);
        assertFalse(r2.applied);
        assertEquals(SubstrateEventValidator.RejectReason.UNREGISTERED_SOURCE,
            r2.rejectReason);
        assertEquals(1, h.data().getSkeletonContributionLedger().workingSize());

        // Different UUID same tick has an independent source id and is accepted.
        SkeletonContributionPayload b1 = payload(B, ContributionKind.TARGET_INFORMATION,
            ORIGIN, 10L, 110L, 0.8);
        SubstrateEventSink.ApplyResult r3 = SkeletonContributionService.submit(h.world(), b1);
        assertTrue(r3.applied, r3.detail);
        assertEquals(2, h.data().getSkeletonContributionLedger().workingSize());
    }

    @Test
    void publishIsAtomicAndAdvanceDecaysExpiresAndPropagatesCardinally() throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        SkeletonContributionLedger ledger = data.getSkeletonContributionLedger();
        SkeletonContribution e1 = ledger.accept(
            payload(A, ContributionKind.THREAT_DETECTED, ORIGIN, 10L, 200L, 0.8), 10L);
        assertNotNull(e1);
        ledger.publish(1L, 10L);
        assertEquals(1, ledger.publishedSize());
        assertEquals(SkeletonContributionStatus.PUBLISHED,
            ledger.publishedForChunk(ORIGIN).get(0).status());
        assertEquals(1L, ledger.publishedForChunk(ORIGIN).get(0).epochId());

        // New working entry after publication is not visible until the next publish.
        ledger.accept(payload(B, ContributionKind.LOCAL_DANGER, ORIGIN, 11L, 200L, 0.8), 11L);
        assertEquals(1, ledger.publishedSize(), "published snapshot must stay frozen");
        assertEquals(2, ledger.workingSize());

        // Advance decays magnitude and injects cardinal neighbour propagation with provenance.
        SkeletonContributionLedger isolated = new SkeletonContributionLedger();
        isolated.accept(payload(A, ContributionKind.THREAT_DETECTED, ORIGIN, 10L, 200L, 0.8), 10L);
        isolated.advance(15L, 0.85, true, 1, 0.5, (x, z) -> true);
        List<SkeletonContribution> originEntries = isolated.workingForChunk(ORIGIN);
        assertEquals(1, originEntries.size());
        assertEquals(0.68, originEntries.get(0).magnitude(), 1e-9);
        List<SkeletonContribution> eastEntries = isolated.workingForChunk(EAST);
        assertEquals(1, eastEntries.size());
        SkeletonContribution propagated = eastEntries.get(0);
        assertEquals(ORIGIN, propagated.originChunk());
        assertEquals(EAST, propagated.chunk());
        assertEquals(1, propagated.hop());
        assertEquals(0.34, propagated.magnitude(), 1e-9);
        assertEquals(ContributionKind.THREAT_DETECTED, propagated.kind());
        assertEquals(A, propagated.contributorId());
        // Diagonal chunk must never receive propagation.
        assertTrue(isolated.workingForChunk(new ChunkPos(1, 1)).isEmpty());
        // Unloaded neighbour predicate prevents propagation.
        SkeletonContributionLedger unloaded = new SkeletonContributionLedger();
        unloaded.accept(payload(A, ContributionKind.THREAT_DETECTED, ORIGIN, 10L, 200L, 0.8), 10L);
        unloaded.advance(15L, 0.85, true, 1, 0.5, (x, z) -> x == 0 && z == 0);
        assertEquals(0, unloaded.workingForChunk(EAST).size());
        assertTrue(unloaded.workingForChunk(new ChunkPos(-1, 0)).isEmpty());

        // Expiry at TTL removes the entry and increments expired counter.
        SkeletonContributionLedger expiring = new SkeletonContributionLedger();
        expiring.accept(payload(A, ContributionKind.ENGAGEMENT_ACTIVE, ORIGIN, 10L, 20L, 0.8), 10L);
        expiring.advance(20L, 1.0, false, 0, 0.5, (x, z) -> true);
        assertEquals(0, expiring.workingSize());
        assertEquals(1L, expiring.expiredCount());

        // Persistence round-trip retains ledger provenance and counters.
        SkeletonContributionLedger persisted = new SkeletonContributionLedger();
        persisted.accept(payload(A, ContributionKind.ENGAGEMENT_ACTIVE, ORIGIN, 10L, 200L, 0.8), 10L);
        persisted.publish(3L, 10L);
        SkeletonContributionLedger restored = SkeletonContributionLedger.fromNbt(persisted.toNbt());
        assertEquals(1, restored.workingSize());
        assertEquals(persisted.workingEntries().get(0).contributorId(),
            restored.workingEntries().get(0).contributorId());
        assertEquals(persisted.workingEntries().get(0).kind(),
            restored.workingEntries().get(0).kind());
        assertEquals(3L, restored.publishedEpoch());
    }

    @Test
    void integrationBoundaryPublishesLedgerAtomicallyWithSubstrateEpoch() throws Exception {
        TensionTraceClock.setServerTick(10L);
        Harness h = harness("publish");
        SkeletonContributionConfig.setEnabled(true);
        SkeletonContributionConfig.setPropagationMaxHops(1);
        SkeletonContributionService.submit(h.world(),
            payload(A, ContributionKind.ENGAGEMENT_ACTIVE, ORIGIN, 10L, 200L, 0.8));
        assertTrue(h.data().getPublishedSubstrateView().containsKey(ORIGIN));
        assertEquals(0, h.data().getPublishedSkeletonContributions(ORIGIN).size());
        TensionTraceClock.setServerTick(15L);
        h.data().integrateAllSubstrateStates(h.world(), List.of(ORIGIN));
        long epoch = h.data().getPublishedEpochId();
        assertTrue(epoch >= 1L);
        List<SkeletonContribution> published = h.data().getPublishedSkeletonContributions(ORIGIN);
        assertEquals(1, published.size());
        assertEquals(epoch, published.get(0).epochId());
        assertEquals(SkeletonContributionStatus.PUBLISHED, published.get(0).status());
        // Cross-chunk propagation: origin contribution published for EAST too.
        List<SkeletonContribution> propagated = h.data().getPublishedSkeletonContributions(EAST);
        assertEquals(1, propagated.size());
        assertEquals(ORIGIN, propagated.get(0).originChunk());
        assertEquals(1, propagated.get(0).hop());
        assertTrue(h.data().getPublishedSkeletonContributions(new ChunkPos(1, 1)).isEmpty());
    }

    @Test
    void coordinationReadsOnlyPublishedStateExcludesSelfAndHonoursAblationAndStaleness()
            throws Exception {
        TensionTraceClock.setServerTick(10L);
        Harness h = harness("coord");
        SkeletonContributionConfig.setEnabled(true);
        SkeletonContributionConfig.setPropagationEnabled(false);
        SkeletonContributionConfig.setCoordinationEnabled(true);
        SkeletonContributionConfig.setCoordinationThreshold(0.2);
        // Receiver context allows movement and aiming, so a dominant threat recommends RETREAT.
        SkeletonActionContext ctx = new SkeletonActionContext(true, true, true, true,
            false, false, 20L, Long.MIN_VALUE, Long.MIN_VALUE);

        // Before any contribution publishes, coordination is ineligible.
        h.data().integrateAllSubstrateStates(h.world(), List.of(ORIGIN));
        CoordinationEvaluation empty = SkeletonCoordinationLayer.evaluate(
            h.data(), B, ORIGIN, 20L, ctx);
        assertFalse(empty.eligible());
        assertEquals("BELOW_THRESHOLD", empty.reason());

        // Self-only contribution must not give the contributor salience.
        SkeletonContributionService.submit(h.world(),
            payload(B, ContributionKind.ENGAGEMENT_ACTIVE, ORIGIN, 10L, 200L, 0.8));
        h.data().integrateAllSubstrateStates(h.world(), List.of(ORIGIN));
        CoordinationEvaluation selfOnly = SkeletonCoordinationLayer.evaluate(
            h.data(), B, ORIGIN, 20L, ctx);
        assertFalse(selfOnly.eligible());
        assertEquals("BELOW_THRESHOLD", selfOnly.reason());
        assertTrue(selfOnly.observed().size() >= 1);
        assertTrue(selfOnly.observed().stream()
            .allMatch(c -> B.equals(c.contributorId())));

        // Contribution from A becomes visible to B only after publication, conditioned on
        // published substrate activation.
        SkeletonContributionService.submit(h.world(),
            payload(A, ContributionKind.ENGAGEMENT_ACTIVE, ORIGIN, 12L, 200L, 0.8));
        h.data().integrateAllSubstrateStates(h.world(), List.of(ORIGIN));
        CoordinationEvaluation eval = SkeletonCoordinationLayer.evaluate(
            h.data(), B, ORIGIN, 20L, ctx);
        assertTrue(eval.eligible(), eval.reason());
        assertEquals(SkeletonAction.RETREAT, eval.recommendedAction());
        assertTrue(eval.publishedSubstratePresent());
        assertEquals(eval.rawLedgerSalience() * (1.0 + Math.min(1.0,
            Math.max(0.0, eval.publishedActivation()))), eval.salience(), 1e-12);
        assertTrue(eval.observed().stream().anyMatch(c -> A.equals(c.contributorId())));

        // Ablation: coordination layer disabled yields no recommendation despite state.
        SkeletonContributionConfig.setCoordinationEnabled(false);
        CoordinationEvaluation ablated = SkeletonCoordinationLayer.evaluate(
            h.data(), B, ORIGIN, 20L, ctx);
        assertFalse(ablated.eligible());
        assertEquals("COORDINATION_DISABLED", ablated.reason());

        // Stale entries are excluded after expiry tick.
        SkeletonContributionConfig.setCoordinationEnabled(true);
        CoordinationEvaluation stale = SkeletonCoordinationLayer.evaluate(
            h.data(), B, ORIGIN, 200L, ctx);
        assertFalse(stale.eligible());
        assertEquals("BELOW_THRESHOLD", stale.reason());
    }

    @Test
    void controllerPreservesPolicyDecisionAndRecordsCoordinationOverride() {
        final class HoldPolicy implements Phase2SkeletonPolicy {
            @Override public String policyId() { return "fixture-hold"; }
            @Override public String modelVersion() { return "v1"; }
            @Override public String observationSchemaId() {
                return Phase2ObservationContract.SCHEMA_FULL;
            }
            @Override public String actionSchemaId() {
                return com.utdmod.marl.SkeletonActionContract.SCHEMA_ID;
            }
            @Override public Phase2PolicyOutput decide(Phase2Observation o, long tick) {
                double[] probs = new double[]{0, 0, 0, 0, 0, 0, 1.0};
                return new Phase2PolicyOutput(SkeletonAction.HOLD, 1L, "hold", probs);
            }
        }
        double[] features = new double[55];
        for (int i = 0; i < 55; i++) features[i] = 0.1;
        Phase2Observation obs = new Phase2Observation(Phase2ObservationContract.SCHEMA_FULL,
            features, 4L, 20L, 20L, 0, 0, 8.0, 8.0, 0b11111, false);
        SkeletonActionContext ctx = new SkeletonActionContext(true, true, true, true,
            false, false, 20L, Long.MIN_VALUE, Long.MIN_VALUE);
        SkeletonContribution observed = new SkeletonContribution(9L, 9L, A, "minecraft:skeleton",
            ContributionKind.ENGAGEMENT_ACTIVE, ORIGIN, ORIGIN, 10L, 10L, 0.7,
            SkeletonContributionStatus.PUBLISHED, 4L, 200L, null, 0);
        CoordinationEvaluation coord = new CoordinationEvaluation(true, "SALIENCE_ABOVE_THRESHOLD",
            SkeletonAction.RETREAT, "ENGAGEMENT_ACTIVE", 0.9, 0.5, 4L, 20L, 0.8, true,
            List.of(observed));

        MarlSkeletonController controller = MarlSkeletonController.forPhase2(
            new HoldPolicy(), new MarlTelemetry(), 0);
        SkeletonDecision withoutCoord = controller.decidePhase2Coordinated(B,
            "minecraft:skeleton", 20L, 0, 0, obs, ctx, null);
        assertEquals(SkeletonAction.HOLD, withoutCoord.requestedAction());
        assertEquals(SkeletonAction.HOLD, withoutCoord.effectiveAction());
        assertFalse(withoutCoord.coordinationApplied());

        SkeletonDecision withCoord = controller.decidePhase2Coordinated(B,
            "minecraft:skeleton", 21L, 0, 0, obs, ctx, coord);
        assertEquals(SkeletonAction.HOLD, withCoord.requestedAction(),
            "policy requested action must be preserved");
        assertEquals(SkeletonAction.RETREAT, withCoord.effectiveAction());
        assertEquals(DecisionStatus.APPLIED, withCoord.status());
        assertTrue(withCoord.coordinationApplied());
        assertEquals("SALIENCE_ABOVE_THRESHOLD", withCoord.coordinationReason());
        assertEquals(SkeletonAction.RETREAT, withCoord.coordinationRecommendedAction());
        assertEquals(0.9, withCoord.coordinationSalience(), 1e-12);
        assertEquals(List.of(9L), withCoord.observedContributionIds());
        assertArrayEquals(new double[]{0, 0, 0, 0, 0, 0, 1.0},
            withCoord.actionProbabilities(), 0.0);
    }

    @Test
    void telemetryWritesFlushedJsonlWhenEnabled() throws Exception {
        Path dir = Files.createTempDirectory("utd-comm-telemetry");
        Path file = dir.resolve("telemetry.jsonl");
        Properties props = new Properties();
        props.setProperty(MarlPhase8Telemetry.KEY_ENABLED, "true");
        props.setProperty(MarlPhase8Telemetry.KEY_FILE, file.toString());
        MarlPhase8Telemetry.configure(props);
        assertTrue(MarlPhase8Telemetry.isEnabled());
        MarlPhase8Telemetry.event("contribution_accepted", MarlPhase8Telemetry.fields(
            "tick", 12L, "kind", "ENGAGEMENT_ACTIVE", "ledger_id", 3L));
        MarlPhase8Telemetry.close();
        assertTrue(Files.isRegularFile(file));
        String content = Files.readString(file, StandardCharsets.UTF_8);
        assertTrue(content.contains("\"event\":\"contribution_accepted\""));
        assertTrue(content.contains("\"kind\":\"ENGAGEMENT_ACTIVE\""));
        assertTrue(content.contains("\"ledger_id\":3"));
    }
}
