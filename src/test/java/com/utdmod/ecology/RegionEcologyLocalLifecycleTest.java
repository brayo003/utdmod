package com.utdmod.ecology;

import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;

/**
 * Tests for the live manager's chunk-local unit lifecycle: creation/peeking, restore/snapshot round
 * trips, and the bounded retention/eviction policy.
 *
 * <p>These use fabricated world keys rather than a live server: the local-unit store is keyed by
 * world + chunk alone, so the lifecycle can be verified without one.
 */
class RegionEcologyLocalLifecycleTest {

    private static final RegistryKey<World> OVERWORLD =
        RegistryKey.of(RegistryKeys.WORLD, new Identifier("minecraft", "overworld"));
    private static final RegistryKey<World> NETHER =
        RegistryKey.of(RegistryKeys.WORLD, new Identifier("minecraft", "the_nether"));

    @BeforeEach
    void reset() {
        RegionEcologyManager.resetTransientCaches();
    }

    private static RegionEcologyManager.LocalKey key(int x, int z) {
        return RegionEcologyManager.LocalKey.of(OVERWORLD, new ChunkPos(x, z));
    }

    @Test
    void getOrCreateLocalIsIdempotentAndCreatesAHealthyDefault() {
        LocalEcologyState first = RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(0, 0), 1L);
        assertEquals(SuccessionModel.Stage.HEALTHY, first.succession().stage());
        assertEquals(1, RegionEcologyManager.localUnitCount());

        first.succession().setDegradationProgress(2.0);
        LocalEcologyState second = RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(0, 0), 2L);
        assertSame(first, second, "the same chunk must yield the same unit, not a new one");
        assertEquals(2.0, second.succession().degradationProgress(), 1e-12);
    }

    @Test
    void peekLocalDoesNotCreate() {
        assertNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(3, 3)));
        assertEquals(0, RegionEcologyManager.localUnitCount());
    }

    @Test
    void restoredUnitIsStoredAsADefensiveCopy() {
        LocalEcologyState source = new LocalEcologyState();
        source.succession().setDegradationProgress(2.0);
        source.setLastUpdateTick(10L);

        RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, 9, 9, source);
        // Mutating the caller's object must not alter the stored unit.
        source.succession().setDegradationProgress(4.0);

        LocalEcologyState stored = RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(9, 9));
        assertNotNull(stored);
        assertEquals(2.0, stored.succession().degradationProgress(), 1e-12);
        assertEquals(10L, stored.lastUpdateTick());
    }

    @Test
    void restoreRejectsNullArguments() {
        RegionEcologyManager.restoreLocalFromPersistence(null, 1, 1, new LocalEcologyState());
        RegionEcologyManager.restoreLocalFromPersistence(OVERWORLD, 1, 1, null);
        assertEquals(0, RegionEcologyManager.localUnitCount());
    }

    @Test
    void snapshotIsDeterministicallyOrderedAndCopied() {
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(1, 0), 0L);
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(0, 2), 0L);
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(0, 1), 0L);

        List<RegionEcologyManager.LocalSnapshot> snapshot = RegionEcologyManager.snapshotLocalForPersistence();
        assertEquals(3, snapshot.size());
        assertEquals(0, snapshot.get(0).x());
        assertEquals(1, snapshot.get(0).z());
        assertEquals(0, snapshot.get(1).x());
        assertEquals(2, snapshot.get(1).z());
        assertEquals(1, snapshot.get(2).x());

        // Snapshots are copies: mutating one must not touch the live store.
        snapshot.get(0).state().succession().setDegradationProgress(3.5);
        assertEquals(0.0, RegionEcologyManager.peekLocal(
            OVERWORLD, new ChunkPos(0, 1)).succession().degradationProgress(), 1e-12);
    }

    @Test
    void snapshotRoundTripsThroughRestore() {
        LocalEcologyState unit = RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(5, 5), 0L);
        unit.succession().setStage(SuccessionModel.Stage.DEGRADED);
        unit.succession().setDegradationProgress(2.3);
        unit.addDisturbance(0.4, DisturbanceInterpreter.EventType.FIRE);

        List<RegionEcologyManager.LocalSnapshot> snapshot = RegionEcologyManager.snapshotLocalForPersistence();
        RegionEcologyManager.resetTransientCaches();
        assertEquals(0, RegionEcologyManager.localUnitCount());

        for (RegionEcologyManager.LocalSnapshot entry : snapshot) {
            RegionEcologyManager.restoreLocalFromPersistence(
                entry.world(), entry.x(), entry.z(), entry.state());
        }
        LocalEcologyState restored = RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(5, 5));
        assertNotNull(restored);
        assertEquals(unit.toString(), restored.toString());
    }

    @Test
    void aDifferentWorldIsADifferentUnit() {
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(0, 0), 0L)
            .succession().setDegradationProgress(3.0);
        assertEquals(0.0, RegionEcologyManager.getOrCreateLocal(
            NETHER, new ChunkPos(0, 0), 0L).succession().degradationProgress(), 1e-12,
            "the same chunk coordinates in another dimension are a separate unit");
        assertEquals(2, RegionEcologyManager.localUnitCount());
    }

    @Test
    void pruneRetainsLiveAndYoungUnitsAndEvictsAbandonedOnes() {
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(0, 0), 0L); // live
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(1, 0), 0L); // abandoned
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(2, 0), 0L); // abandoned

        long tick = RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + 1L;
        RegionEcologyManager.pruneLocalCaches(Set.of(key(0, 0)), tick);

        assertNotNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(0, 0)),
            "a live unit is never evicted");
        assertNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(1, 0)),
            "an abandoned unit past the grace window is evicted");
        assertNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(2, 0)));
        assertEquals(1, RegionEcologyManager.localUnitCount());
    }

    @Test
    void pruneKeepsAnAbandonedUnitWithinTheGraceWindow() {
        RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(4, 0),
            RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS);

        RegionEcologyManager.pruneLocalCaches(Set.of(),
            RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS);

        assertNotNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(4, 0)),
            "a recently unloaded chunk keeps its ecological condition");
    }

    @Test
    void pruningEnforcesTheHardCapAndNeverEvictsALiveUnit() {
        int overflow = RegionEcologyManager.MAX_LOCAL_UNITS + 3;
        // (0,0) is the oldest by position but is marked live; the cap must spare it.
        for (int x = 0; x < overflow; x++) {
            RegionEcologyManager.getOrCreateLocal(OVERWORLD, new ChunkPos(x, 0), 0L);
        }
        RegionEcologyManager.pruneLocalCaches(Set.of(key(0, 0)), 0L);

        assertEquals(RegionEcologyManager.MAX_LOCAL_UNITS, RegionEcologyManager.localUnitCount(),
            "the live store must stay bounded");
        assertNotNull(RegionEcologyManager.peekLocal(OVERWORLD, new ChunkPos(0, 0)),
            "a live unit is never evicted to satisfy the cap");
    }
}
