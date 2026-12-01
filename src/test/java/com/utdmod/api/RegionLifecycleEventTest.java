package com.utdmod.api;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Coverage for the region lifecycle event unification (check.txt §A3).
 *
 * <p>Delivery, filtering and payload mapping are exercised behaviourally through the event provider.
 * The production wiring (both the legacy listener API and the unified provider, after atomic
 * publication) is anchored to the {@code RegionManager} source contract, because the connectivity
 * walk needs a live world.
 */
class RegionLifecycleEventTest {

    private static final Path REGION_MANAGER =
        Path.of("src/main/java/com/utdmod/core/RegionManager.java");

    @BeforeEach
    void setUp() {
        UTDEventProvider.clearSubscriptions();
    }

    @AfterEach
    void tearDown() {
        UTDEventProvider.clearSubscriptions();
    }

    @Test
    void allRegionLifecycleTypesAreSupported() {
        var supported = UTDEventProvider.instance().getSupportedEventTypes();
        assertTrue(supported.contains(UTDEventType.REGION_CREATED));
        assertTrue(supported.contains(UTDEventType.REGION_DESTROYED));
        assertTrue(supported.contains(UTDEventType.REGION_MERGED));
        assertTrue(supported.contains(UTDEventType.REGION_STATE_CHANGED));
    }

    @Test
    void regionEventCarriesIdentityAndStateTransition() {
        UTDEvent ev = UTDEvent.regionEvent(UTDEventType.REGION_STATE_CHANGED, "minecraft:overworld",
            500L, 7, "HEALTHY", "STRAINED", 120, 9, 0);
        assertEquals(UTDEventType.REGION_STATE_CHANGED, ev.type());
        assertEquals("minecraft:overworld", ev.worldId());
        assertEquals(500L, ev.worldTick());
        assertEquals(7, ev.regionIdentity());
        assertEquals("HEALTHY", ev.previousRegionState());
        assertEquals("STRAINED", ev.newRegionState());
        assertEquals(120, ev.regionAge());
        assertEquals(9, ev.regionChunkCount());
        assertEquals(0, ev.mergedIntoIdentity());
        // Chunk-scoped and non-region fields are zero/empty for a region event.
        assertEquals(0, ev.chunkX());
        assertEquals(0, ev.chunkZ());
        assertEquals(0.0, ev.disturbanceMagnitude());
        assertEquals("", ev.actuatorId());
    }

    @Test
    void mergedEventCarriesMergeTarget() {
        UTDEvent ev = UTDEvent.regionEvent(UTDEventType.REGION_MERGED, "minecraft:overworld",
            900L, 3, "STRAINED", "FRACTURED", 400, 4, 12);
        assertEquals(12, ev.mergedIntoIdentity());
    }

    @Test
    void regionLifecycleEventDeliveredToSubscriber() {
        List<UTDEvent> received = new ArrayList<>();
        UTDEventProvider.instance().subscribe(EnumSet.of(UTDEventType.REGION_CREATED), received::add);

        UTDEvent ev = UTDEvent.regionEvent(UTDEventType.REGION_CREATED, "minecraft:overworld",
            10L, 1, "NONE", "HEALTHY", 0, 2, 0);
        UTDEventProvider.emit(ev);

        assertEquals(1, received.size());
        assertSame(ev, received.get(0));
    }

    @Test
    void regionLifecycleEventNotDeliveredToUnrelatedSubscriber() {
        List<UTDEvent> received = new ArrayList<>();
        UTDEventProvider.instance().subscribe(EnumSet.of(UTDEventType.REGION_DESTROYED), received::add);

        UTDEventProvider.emit(UTDEvent.regionEvent(UTDEventType.REGION_CREATED, "minecraft:overworld",
            10L, 1, "NONE", "HEALTHY", 0, 2, 0));

        assertTrue(received.isEmpty());
    }

    // ---- production wiring (structural) -----------------------------------------------------

    @Test
    void regionManagerDeliversToBothApis() throws Exception {
        String source = Files.readString(REGION_MANAGER);
        assertTrue(source.contains("dispatchRegionLifecycle"),
            "region lifecycle must route through one shared dispatch helper");
        assertTrue(source.contains("UTDEnvironmentApi.notifyRegionChange"),
            "the legacy RegionChangeListener API must be preserved");
        assertTrue(source.contains("UTDEventProvider.emit"),
            "the unified event provider must also receive region lifecycle events");
    }

    @Test
    void regionManagerMapsEveryLifecycleType() throws Exception {
        String source = Files.readString(REGION_MANAGER);
        assertTrue(source.contains("REGION_CREATED"));
        assertTrue(source.contains("REGION_DESTROYED"));
        assertTrue(source.contains("REGION_MERGED"));
        assertTrue(source.contains("REGION_STATE_CHANGED"));
    }

    @Test
    void notificationHappensAfterCommittedPublication() throws Exception {
        String source = Files.readString(REGION_MANAGER);
        int publish = source.indexOf("publishRegions(nextRegions, nextRegionByChunk)");
        int firstDispatch = source.indexOf("dispatchRegionLifecycle(");
        assertTrue(publish >= 0, "regions must be published atomically");
        assertTrue(firstDispatch > publish,
            "lifecycle notifications must occur only after committed state is published");
    }
}
