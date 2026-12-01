package com.utdmod.api;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Contract tests for the middleware-facing read API.
 *
 * <p>World-bound snapshot values are validated in the Fabric server stage; these tests pin the
 * parts that must hold without a world: explicit unavailability, listener lifecycle, listener
 * isolation, and version visibility.
 */
class UTDEnvironmentApiTest {

    @Test
    void nullWorldYieldsExplicitUnavailableNotFakeZeros() {
        UTDEnvironmentApi.EnvironmentSnapshot snapshot =
            UTDEnvironmentApi.snapshot(null, new ChunkPos(4, -7));

        assertEquals(UTDEnvironmentApi.Availability.UNAVAILABLE, snapshot.availability());
        assertFalse(snapshot.hasRegion());
        assertEquals(4, snapshot.chunkX());
        assertEquals(-7, snapshot.chunkZ());
    }

    @Test
    void nullChunkIsUnavailable() {
        assertEquals(UTDEnvironmentApi.Availability.UNAVAILABLE,
            UTDEnvironmentApi.snapshot(null, null).availability());
    }

    @Test
    void listenerReceivesChangesAndCanUnregister() {
        int before = UTDEnvironmentApi.listenerCount();
        List<UTDEnvironmentApi.RegionChange> received = new ArrayList<>();
        Runnable handle = UTDEnvironmentApi.registerRegionChangeListener(received::add);

        assertEquals(before + 1, UTDEnvironmentApi.listenerCount());
        UTDEnvironmentApi.notifyRegionChange(new UTDEnvironmentApi.RegionChange(
            UTDEnvironmentApi.RegionChangeType.STATE_CHANGED, 7, "minecraft:overworld",
            "GROWING", "STRAINED", 12, 4, 0));

        assertEquals(1, received.size());
        assertEquals(7, received.get(0).identityId());
        assertEquals("STRAINED", received.get(0).newState());

        handle.run();
        assertEquals(before, UTDEnvironmentApi.listenerCount());
        UTDEnvironmentApi.notifyRegionChange(new UTDEnvironmentApi.RegionChange(
            UTDEnvironmentApi.RegionChangeType.DESTROYED, 8, "minecraft:overworld",
            "DORMANT", "NONE", 3, 1, 0));
        assertEquals(1, received.size(), "Unregistered listener must stop receiving");
    }

    @Test
    void faultyListenerCannotBreakOtherListenersOrTheServer() {
        AtomicInteger healthyCalls = new AtomicInteger();
        Runnable faulty = UTDEnvironmentApi.registerRegionChangeListener(change -> {
            throw new IllegalStateException("companion bug");
        });
        Runnable healthy = UTDEnvironmentApi.registerRegionChangeListener(change -> healthyCalls.incrementAndGet());
        try {
            assertDoesNotThrow(() -> UTDEnvironmentApi.notifyRegionChange(
                new UTDEnvironmentApi.RegionChange(
                    UTDEnvironmentApi.RegionChangeType.CREATED, 9, "minecraft:overworld",
                    "NONE", "GROWING", 1, 1, 0)));
            assertEquals(1, healthyCalls.get(), "A faulty companion must not suppress other listeners");
        } finally {
            faulty.run();
            healthy.run();
        }
    }

    @Test
    void apiVersionIsExplicit() {
        assertEquals(1, UTDEnvironmentApi.API_VERSION);
    }
}
