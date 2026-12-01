package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * AWE-6 retention-policy integration: transient cache entries and persistent autonomous history are
 * distinguished. A refreshed chunk that still has an AWE-1 environment must keep its state past the
 * transient grace window so dormant catch-up has something to advance.
 */
class RegionEcologyPersistentRetentionTest {

    private static final RegistryKey<World> OVERWORLD =
        RegistryKey.of(RegistryKeys.WORLD, new Identifier("minecraft", "overworld"));

    @BeforeEach
    void reset() {
        RegionEcologyManager.resetTransientCaches();
    }

    private static RegionEcologyManager.LocalKey key(int x, int z) {
        return RegionEcologyManager.LocalKey.of(OVERWORLD, new ChunkPos(x, z));
    }

    private static LocalEcologyState seeded(long seed) {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), seed, 0, 0, EnvironmentContext.fertile());
        local.succession().setSoilMaturity(0.42);
        local.setEnvironmentLastStepTick(1_000L);
        return local;
    }

    @Test
    void persistentAutonomousStateSurvivesTheTransientGraceWindow() {
        RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, 2, 3, seeded(41L));
        long tick = RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + 1L;
        RegionEcologyManager.pruneLocalCaches(Set.of(), tick);

        LocalEcologyState kept = RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(2, 3));
        assertNotNull(kept, "initialized ecology is durable state, not disposable cache");
        assertTrue(kept.environment().isInitialized());
        assertTrue(RegionEcologyManager.isPersistentLocalUnit(kept));
    }

    @Test
    void transientUnseededUnitIsStillEvictedAfterTheGraceWindow() {
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(4, 5), 0L);
        long tick = RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + 1L;
        RegionEcologyManager.pruneLocalCaches(Set.of(), tick);

        assertNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(4, 5)),
            "a unit with no autonomous history is disposable transient state");
    }

    @Test
    void liveUnitIsNeverEvictedEvenWhenPersistent() {
        LocalEcologyState local = seeded(43L);
        RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, 6, 7, local);
        RegionEcologyManager.pruneLocalCaches(Set.of(key(6, 7)),
            RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS * 10L);

        assertNotNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(6, 7)));
    }

    @Test
    void persistenceSnapshotIncludesBothPersistentAndTransientUnits() {
        RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, 8, 9, seeded(47L));
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(9, 9), 0L);

        assertEquals(2, RegionEcologyManager.snapshotLocalForPersistence().size());
        assertFalse(RegionEcologyManager.isPersistentLocalUnit(
            RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(9, 9))));
    }
}
