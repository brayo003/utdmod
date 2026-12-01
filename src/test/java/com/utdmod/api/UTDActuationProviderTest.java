package com.utdmod.api;

import com.utdmod.integration.IntegrationSourceRegistry;
import com.utdmod.integration.UTDIntegrationActuation;
import com.utdmod.tension.AspectType;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.EnumMap;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;

import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Coverage for the public {@link UTDActuationProvider} contract (check.txt §A2).
 *
 * <p>The gate's pre-world and dry-run paths are exercised behaviourally. Steps that require a live
 * {@code ServerWorld} (thread guard, loaded-chunk check, sink application) cannot be executed
 * headlessly, so they are anchored to the source contract — the same split used by
 * {@code IntegrationActuationCoreTest}. Their runtime acceptance belongs to the live campaign and
 * is deliberately not claimed here.
 */
class UTDActuationProviderTest {

    private static final Path PROVIDER =
        Path.of("src/main/java/com/utdmod/api/DefaultUTDActuationProvider.java");
    private static final Path GATE =
        Path.of("src/main/java/com/utdmod/integration/UTDIntegrationActuation.java");

    private final UTDActuationProvider provider = UTDActuationProvider.serverThreadProvider();

    @BeforeEach
    void setUp() {
        IntegrationSourceRegistry.clear();
        SubstrateSourceRegistry.clearAll();
        SubstrateSourceRegistry.enableEnforcement();
        UTDIntegrationActuation.resetRateLimits();
        UTDActuationProvider.clearOutcomes();
    }

    @AfterEach
    void tearDown() {
        IntegrationSourceRegistry.clear();
        SubstrateSourceRegistry.clearAll();
        UTDIntegrationActuation.resetRateLimits();
        UTDActuationProvider.clearOutcomes();
    }

    private static ActuationRequest request(String requestId, String sourceId) {
        return new ActuationRequest(requestId, null, sourceId,
            new Identifier("utdmod", "test_event"), new ChunkPos(0, 0),
            Map.of(), 0.4);
    }

    // ---- contract surface ------------------------------------------------------------------

    @Test
    void apiVersionIsStable() {
        assertEquals(1, UTDActuationProvider.API_VERSION);
        assertEquals(UTDActuationProvider.API_VERSION, provider.getApiVersion());
    }

    @Test
    void publicRejectReasonMirrorsGateReasonsExactly() {
        Set<String> publicNames = java.util.Arrays.stream(ActuationRejectReason.values())
            .map(Enum::name).collect(Collectors.toSet());
        Set<String> gateNames = java.util.Arrays.stream(UTDIntegrationActuation.RejectReason.values())
            .map(Enum::name).collect(Collectors.toSet());
        assertEquals(gateNames, publicNames,
            "the public reason enum must map one-to-one onto the gate's reasons");
    }

    // ---- validation (dry-run) --------------------------------------------------------------

    @Test
    void validateRejectsNullRequest() {
        ActuationValidation validation = provider.validate(null);
        assertFalse(validation.accepted());
        assertEquals(ActuationRejectReason.NO_WORLD, validation.rejectReason());
        assertNotNull(validation.detail());
    }

    @Test
    void validateRejectsUnregisteredSourceBeforeTouchingWorld() {
        ActuationValidation validation = provider.validate(request("r1", "utdmod:never_registered"));
        assertFalse(validation.accepted());
        assertEquals(ActuationRejectReason.UNREGISTERED_SOURCE, validation.rejectReason());
    }

    @Test
    void validateRejectsNullWorldForRegisteredSource() {
        IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL);
        ActuationValidation validation =
            provider.validate(request("r2", IntegrationSourceRegistry.SCRIPTOR_SPELL));
        assertFalse(validation.accepted());
        assertEquals(ActuationRejectReason.NO_WORLD, validation.rejectReason());
    }

    // ---- submission ------------------------------------------------------------------------

    @Test
    void submitRejectsNullRequest() {
        ActuationOutcome outcome = provider.submit(null);
        assertSame(ActuationOutcome.Status.REJECTED, outcome.status());
        assertFalse(outcome.accepted());
        assertEquals(ActuationRejectReason.NO_WORLD, outcome.rejectReason());
    }

    @Test
    void rejectedSubmissionNeverReportsSuccessAndIsRetrievable() {
        ActuationOutcome outcome =
            provider.submit(request("q-42", "utdmod:never_registered"));
        assertSame(ActuationOutcome.Status.REJECTED, outcome.status());
        assertEquals("q-42", outcome.requestId());
        assertEquals(ActuationRejectReason.UNREGISTERED_SOURCE, outcome.rejectReason());

        Optional<ActuationOutcome> retrieved = provider.getOutcome("q-42");
        assertTrue(retrieved.isPresent(), "a submitted outcome must be retrievable by request id");
        assertEquals(outcome, retrieved.get());
    }

    @Test
    void getOutcomeForUnknownIdIsEmpty() {
        assertTrue(provider.getOutcome("never-submitted").isEmpty());
        assertTrue(provider.getOutcome(null).isEmpty());
    }

    @Test
    void generatedRequestIdIsPresentWhenCallerSuppliesNone() {
        ActuationOutcome outcome = provider.submit(
            ActuationRequest.of(null, "utdmod:never_registered",
                new Identifier("utdmod", "test_event"), new ChunkPos(0, 0), Map.of(), 0.0));
        assertNotNull(outcome.requestId(), "the provider must allocate a correlation id on submit");
        assertTrue(provider.getOutcome(outcome.requestId()).isPresent());
    }

    @Test
    void repeatedRequestIdOverwritesDeterministically() {
        ActuationOutcome first = provider.submit(request("dup", "utdmod:never_registered"));
        ActuationOutcome second = provider.submit(request("dup", "utdmod:never_registered"));
        assertEquals(first, second, "identical repeated requests must be deterministic");
        assertEquals(1, provider.getOutcome("dup").stream().count());
        assertSame(ActuationOutcome.Status.REJECTED, provider.getOutcome("dup").orElseThrow().status());
    }

    @Test
    void outcomeHistoryIsBounded() {
        int overflow = DefaultUTDActuationProvider.MAX_RECORDED_OUTCOMES + 64;
        for (int i = 0; i < overflow; i++) {
            provider.submit(request("id-" + i, "utdmod:never_registered"));
        }
        assertTrue(DefaultUTDActuationProvider.INSTANCE.recordedOutcomeCount()
                <= DefaultUTDActuationProvider.MAX_RECORDED_OUTCOMES,
            "the outcome store must not grow without bound");
        assertTrue(provider.getOutcome("id-" + (overflow - 1)).isPresent(),
            "the most recent outcome must remain retrievable");
    }

    @Test
    void lifecycleInvalidationClearsOutcomes() {
        provider.submit(request("live", "utdmod:never_registered"));
        assertTrue(provider.getOutcome("live").isPresent());
        UTDActuationProvider.clearOutcomes();
        assertTrue(provider.getOutcome("live").isEmpty());
        assertEquals(0, DefaultUTDActuationProvider.INSTANCE.recordedOutcomeCount());
    }

    // ---- request immutability --------------------------------------------------------------

    @Test
    void requestDefensivelyCopiesAspectInputs() {
        EnumMap<AspectType, Double> mutable = new EnumMap<>(AspectType.class);
        mutable.put(AspectType.EXTRACTIVE, 0.5);
        ActuationRequest req = ActuationRequest.of(null, "utdmod:never_registered",
            new Identifier("utdmod", "test_event"), new ChunkPos(0, 0), mutable, 0.0);

        mutable.put(AspectType.COMBATIVE, 0.9); // mutate the caller's map afterwards
        assertEquals(1, req.aspectInputs().size(), "the request must not observe later mutation");
        assertFalse(req.aspectInputs().containsKey(AspectType.COMBATIVE));
    }

    @Test
    void requestNullAspectMapBecomesEmpty() {
        ActuationRequest req = ActuationRequest.of(null, "utdmod:never_registered",
            new Identifier("utdmod", "test_event"), new ChunkPos(0, 0), null, 0.0);
        assertNotNull(req.aspectInputs());
        assertTrue(req.aspectInputs().isEmpty());
    }

    // ---- structural: the public provider delegates to the existing mechanism ----------------

    @Test
    void providerDelegatesToExistingGate() throws Exception {
        String source = Files.readString(PROVIDER);
        assertTrue(source.contains("UTDIntegrationActuation.submit"),
            "submit must delegate to the existing bounded actuation mechanism");
        assertTrue(source.contains("UTDIntegrationActuation.validate"),
            "validate must delegate to the existing gate's dry-run");
    }

    @Test
    void gatePreservesSevenStepValidationChain() throws Exception {
        String source = Files.readString(GATE);
        assertTrue(source.contains("IntegrationSourceRegistry.isRegistered"), "step 1: source");
        assertTrue(source.contains("NO_WORLD"), "step 2: world");
        assertTrue(source.contains("isOnThread"), "step 3: server thread");
        assertTrue(source.contains("isChunkLoaded"), "step 4: loaded chunk");
        assertTrue(source.contains("CHUNK_UNLOADED"), "step 4: unloaded chunk rejected");
        assertTrue(source.contains("wouldAllow"), "step 5: read-only rate limit for dry-run");
        assertTrue(source.contains("SubstrateEventValidator.validate"), "step 6: actuation validation");
        assertTrue(source.contains("SubstrateEventSink.apply"), "step 7: sink submission");
        assertFalse(source.contains("getChunk("),
            "the gate must never force-load a chunk to satisfy a submission");
    }

    // ---- dual-registry consistency ---------------------------------------------------------

    @Test
    void integrationRegistrationMirrorsIntoPublicRegistry() {
        assertTrue(IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL));
        assertTrue(SubstrateSourceRegistry.isRegistered(IntegrationSourceRegistry.SCRIPTOR_SPELL),
            "a companion source must also be known to the sink's public registry");

        SubstrateSourceRegistry.clearAll();
        assertFalse(SubstrateSourceRegistry.isRegistered(IntegrationSourceRegistry.SCRIPTOR_SPELL));
        IntegrationSourceRegistry.resyncPublicRegistry();
        assertTrue(SubstrateSourceRegistry.isRegistered(IntegrationSourceRegistry.SCRIPTOR_SPELL),
            "resync must re-assert integration sources after the public registry is cleared");
    }
}
