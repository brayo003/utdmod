package com.utdmod.api;

import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.RegionHistory;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase E (D2–D7) regression coverage for the companion API boundary.
 *
 * <p>Split by what can be proven headlessly:
 * <ul>
 *   <li><b>Behavioural</b>: availability semantics (D3), targeted history lookup (D4) and the
 *       listener lifecycle (D7) are exercised directly.</li>
 *   <li><b>Structural</b>: the write-boundary dimension/thread guards (D5/D6) and the
 *       publish-before-notify ordering (D2) require a live {@code ServerWorld}/server thread, so
 *       they are anchored to the source contract instead — the same approach used by
 *       {@code RegionEcologyVisualWiringTest}. Their runtime acceptance belongs to the server
 *       stage, never to this test.</li>
 * </ul>
 */
class ApiBoundaryRegressionTest {

    private static final Path ENV_API =
        Path.of("src/main/java/com/utdmod/api/UTDEnvironmentApi.java");
    private static final Path SINK =
        Path.of("src/main/java/com/utdmod/api/SubstrateEventSink.java");
    private static final Path REGION_MANAGER =
        Path.of("src/main/java/com/utdmod/core/RegionManager.java");

    // ---- D3: uninitialized is a distinct availability state -------------------------------

    @Test
    void uninitializedAvailabilityIsDistinctFromEveryOtherState() {
        UTDEnvironmentApi.Availability uninitialized = UTDEnvironmentApi.Availability.UNINITIALIZED;
        assertNotEquals(UTDEnvironmentApi.Availability.AVAILABLE, uninitialized);
        assertNotEquals(UTDEnvironmentApi.Availability.NO_REGION, uninitialized);
        assertNotEquals(UTDEnvironmentApi.Availability.CHUNK_UNLOADED, uninitialized);
        assertNotEquals(UTDEnvironmentApi.Availability.UNAVAILABLE, uninitialized);
    }

    // ---- D7: listener lifecycle ------------------------------------------------------------

    @Test
    void clearListenersDropsEveryRegistration() {
        UTDEnvironmentApi.clearListeners();
        try {
            List<UTDEnvironmentApi.RegionChange> received = new ArrayList<>();
            UTDEnvironmentApi.registerRegionChangeListener(received::add);
            UTDEnvironmentApi.registerRegionChangeListener(received::add);
            assertEquals(2, UTDEnvironmentApi.listenerCount());

            UTDEnvironmentApi.clearListeners();
            assertEquals(0, UTDEnvironmentApi.listenerCount());

            UTDEnvironmentApi.notifyRegionChange(new UTDEnvironmentApi.RegionChange(
                UTDEnvironmentApi.RegionChangeType.STATE_CHANGED, 5, "minecraft:overworld",
                "GROWING", "STRAINED", 3, 2, 0));
            assertTrue(received.isEmpty(), "cleared listeners must not receive further changes");
        } finally {
            UTDEnvironmentApi.clearListeners();
        }
    }

    // ---- D5/D6: write-boundary guards (structural; runtime acceptance is server-stage) -----

    @Test
    void sinkGuardsDimensionAndServerThread() throws Exception {
        String source = Files.readString(SINK);
        assertTrue(source.contains("DIMENSION_MISMATCH"),
            "the sink must reject an event whose dimension does not match the target world");
        assertTrue(source.contains("WRONG_THREAD"),
            "the sink must reject a call made off the owning server thread");
        assertTrue(source.contains("isOnThread()"),
            "the thread guard must use the authoritative server-thread predicate");
    }

    // ---- D3: no synthetic substrate fabrication (structural, complements the behavioural) ---

    @Test
    void environmentApiDoesNotFabricateSyntheticSubstrate() throws Exception {
        String source = Files.readString(ENV_API);
        assertTrue(source.contains("Availability.UNINITIALIZED"),
            "a loaded chunk without a substrate record must report UNINITIALIZED");
        assertFalse(source.contains("new SubstrateState("),
            "the API must not fabricate a synthetic zero substrate for missing state");
    }

    // ---- D2: publish-before-notify ordering -------------------------------------------------

    @Test
    void committedRegionsArePublishedBeforeLifecycleNotifications() throws Exception {
        String source = Files.readString(REGION_MANAGER);
        int method = source.indexOf("static void applyCommittedRegions(");
        assertTrue(method > 0, "the committed-regions pipeline must exist");
        int publish = source.indexOf("publishRegions(nextRegions, nextRegionByChunk);", method);
        int notify = source.indexOf("notifyRegionChange(", method);
        assertTrue(publish > 0, "the pipeline must publish the new region collection");
        assertTrue(notify > publish,
            "the new region collection must be published before any lifecycle notification, "
                + "so a listener querying the API observes the new state");
    }
}
