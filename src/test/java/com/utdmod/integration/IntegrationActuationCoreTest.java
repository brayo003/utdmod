package com.utdmod.integration;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase G (G-B) coverage for the integration-layer actuation core.
 *
 * <p>Split by what can be proven headlessly:
 * <ul>
 *   <li><b>Behavioural</b>: the registered-source table, the per-source/per-chunk rate limiter, and
 *       the gate's pre-world reject paths are exercised directly.</li>
 *   <li><b>Structural</b>: the chunk-loaded check (no force-load), the server-thread guard and the
 *       delegation to {@code SubstrateEventSink} require a live {@code ServerWorld}, so they are
 *       anchored to the source contract instead. Their runtime acceptance belongs to the server
 *       stage, never to this test.</li>
 * </ul>
 */
class IntegrationActuationCoreTest {

    private static final Path GATE =
        Path.of("src/main/java/com/utdmod/integration/UTDIntegrationActuation.java");

    @AfterEach
    void reset() {
        IntegrationSourceRegistry.clear();
        UTDIntegrationActuation.resetRateLimits();
    }

    // ---- registered-source table -----------------------------------------------------------

    @Test
    void registerAcceptsValidIdsAndIsIdempotent() {
        assertTrue(IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL));
        assertFalse(IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL),
            "re-registering the same id must be a no-op");
        assertTrue(IntegrationSourceRegistry.register(IntegrationSourceRegistry.JUSTQUESTS_REWARD));
        assertTrue(IntegrationSourceRegistry.isRegistered(IntegrationSourceRegistry.SCRIPTOR_SPELL));
        assertTrue(IntegrationSourceRegistry.isRegistered(IntegrationSourceRegistry.JUSTQUESTS_REWARD));
        assertEquals(2, IntegrationSourceRegistry.registered().size());
    }

    @Test
    void registerRejectsMalformedIds() {
        assertFalse(IntegrationSourceRegistry.register(null));
        assertFalse(IntegrationSourceRegistry.register("BAD ID!"));
        assertFalse(IntegrationSourceRegistry.register("utdmod:Caps"),
            "uppercase path characters are not valid identifier syntax");
        assertFalse(IntegrationSourceRegistry.isRegistered("utdmod:never_registered"));
        assertNull(IntegrationSourceRegistry.registered().stream().filter("utdmod:never_registered"::equals).findAny().orElse(null));
    }

    @Test
    void gateRejectsUnregisteredSourceBeforeTouchingWorld() {
        UTDIntegrationActuation.Result result = UTDIntegrationActuation.submit(
            null, "utdmod:never_registered", null, null, null, 0.0, 0L);
        assertEquals(UTDIntegrationActuation.Status.REJECTED, result.status());
        assertEquals(UTDIntegrationActuation.RejectReason.UNREGISTERED_SOURCE, result.reason());
        assertNotNull(result.detail());
    }

    @Test
    void gateRejectsNullWorldForRegisteredSource() {
        IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL);
        UTDIntegrationActuation.Result result = UTDIntegrationActuation.submit(
            null, IntegrationSourceRegistry.SCRIPTOR_SPELL, null, null, null, 0.0, 0L);
        assertEquals(UTDIntegrationActuation.RejectReason.NO_WORLD, result.reason());
        assertFalse(result.accepted());
    }

    // ---- rate limiter ----------------------------------------------------------------------

    @Test
    void limiterAllowsOncePerIntervalPerChunk() {
        ActuationRateLimiter limiter = new ActuationRateLimiter(5L);
        assertTrue(limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", 1, 2, 100L),
            "first event is allowed");
        assertFalse(limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", 1, 2, 101L),
            "same source/chunk within the interval is blocked");
        assertFalse(limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", 1, 2, 104L),
            "still blocked before the interval elapses");
        assertTrue(limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", 1, 2, 105L),
            "allowed again exactly at the interval boundary");
    }

    @Test
    void limiterKeysAreIndependentPerChunkAndPerSource() {
        ActuationRateLimiter limiter = new ActuationRateLimiter(5L);
        assertTrue(limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", 0, 0, 10L));
        assertTrue(limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", 0, 1, 10L),
            "a different chunk is independent");
        assertTrue(limiter.allow("utdmod:scriptor_spell", "minecraft:the_nether", 0, 0, 10L),
            "a different dimension is independent");
        assertTrue(limiter.allow("utdmod:justquests_reward", "minecraft:overworld", 0, 0, 10L),
            "a different source is independent");
        assertEquals(4, limiter.trackedKeys());
        limiter.reset();
        assertEquals(0, limiter.trackedKeys());
    }

    @Test
    void limiterRemainsBoundedUnderManyDistinctChunks() {
        ActuationRateLimiter limiter = new ActuationRateLimiter(5L);
        for (int i = 0; i < 10_000; i++) {
            limiter.allow("utdmod:scriptor_spell", "minecraft:overworld", i, 0, i);
        }
        assertTrue(limiter.trackedKeys() <= 4096,
            "the limiter must not grow without bound");
    }

    // ---- structural: live-world paths ------------------------------------------------------

    @Test
    void gateChecksLoadedChunkWithoutForceLoading() throws Exception {
        String source = Files.readString(GATE);
        assertTrue(source.contains("isChunkLoaded"),
            "the gate must verify the target chunk is loaded");
        assertTrue(source.contains("CHUNK_UNLOADED"),
            "an unloaded chunk must be rejected, not force-loaded");
        assertFalse(source.contains("getChunk("),
            "the gate must never force-load a chunk to satisfy a submission");
    }

    @Test
    void gateGuardsServerThreadAndDelegatesToSink() throws Exception {
        String source = Files.readString(GATE);
        assertTrue(source.contains("isOnThread"),
            "the gate must reject off-thread submissions");
        assertTrue(source.contains("SubstrateEventSink.apply"),
            "accepted events must be applied through the existing core sink");
        assertTrue(source.contains("IntegrationSourceRegistry.isRegistered"),
            "the gate must consult the registered-source table");
    }

    @Test
    void resultCarriesNoSuccessWhenRejected() {
        UTDIntegrationActuation.Result rejected = UTDIntegrationActuation.submit(
            null, "utdmod:never_registered", null, null, null, 0.0, 0L);
        assertSame(UTDIntegrationActuation.Status.REJECTED, rejected.status());
        assertFalse(rejected.accepted());
    }
}
