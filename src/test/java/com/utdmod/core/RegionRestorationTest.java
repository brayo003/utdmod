package com.utdmod.core;

import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for D5: persisting a region is not enough — a region whose substrate has
 * relaxed below the formation threshold must still be restored into the live set after a restart.
 *
 * <p>The pure membership rule and the membership-copy helper are tested here. The world-dependent
 * part (reading the durable store, sampling whatever substrate is present, preserving identity /
 * age / maturity) is exercised in the controlled restart experiment.
 */
class RegionRestorationTest {

    private static ChunkPos p(int x, int z) {
        return new ChunkPos(x, z);
    }

    @Test
    void onlyLoadedUnownedChunksAreRestorable() {
        Set<ChunkPos> record = new LinkedHashSet<>(Set.of(p(0, 0), p(1, 0), p(2, 0)));
        Set<ChunkPos> loaded = Set.of(p(0, 0), p(1, 0));
        Set<ChunkPos> owned = Set.of(p(1, 0));

        Set<ChunkPos> free = RegionManager.restorableChunks(record, loaded::contains, owned::contains);

        assertEquals(Set.of(p(0, 0)), free,
            "unloaded chunks are not materialised and owned chunks are not fought over");
    }

    @Test
    void aDormantRecordWithNoActiveComponentRestoresAllLoadedMembers() {
        Set<ChunkPos> record = Set.of(p(0, 0), p(1, 0), p(0, 1));
        Set<ChunkPos> free = RegionManager.restorableChunks(record, c -> true, c -> false);

        assertEquals(record, free);
    }

    @Test
    void fullyOwnedRecordIsNeverDuplicated() {
        Set<ChunkPos> record = Set.of(p(0, 0), p(1, 0));
        Set<ChunkPos> free = RegionManager.restorableChunks(record, c -> true, c -> true);
        assertTrue(free.isEmpty(), "an identity already covered by live regions must not duplicate");
    }

    @Test
    void unloadedWorldHasNothingToRestore() {
        Set<ChunkPos> record = Set.of(p(0, 0));
        assertTrue(RegionManager.restorableChunks(record, c -> false, c -> false).isEmpty());
    }

    @Test
    void nullInputsAreSafeAndYieldNothing() {
        assertTrue(RegionManager.restorableChunks(null, c -> true, c -> false).isEmpty());
        assertTrue(RegionManager.restorableChunks(Set.of(p(0, 0)), null, c -> false).isEmpty());
        assertTrue(RegionManager.restorableChunks(Set.of(p(0, 0)), c -> true, null).isEmpty());
    }

    @Test
    void extendingALiveIdentityKeepsIdentityAgeAndMaturity() {
        Region live = new Region(
            3, 42, World.OVERWORLD, Set.of(p(0, 0), p(1, 0)),
            0.12, 0.20, 0.001, 0.5,
            0.02, 0.03, 0.04, 0.05,
            0, 0, 0,
            0.5, 0.0, 17, 999L, 0.42);

        Region extended = live.withAdditionalChunks(Set.of(p(2, 0), p(1, 0)));

        assertEquals(42, extended.getIdentityId(), "restoration must not reissue identity");
        assertEquals(3, extended.getId());
        assertEquals(17, extended.getAge(), "restoration must not reset or age the identity");
        assertEquals(0.42, extended.getMaturity(), 0.0);
        assertEquals(Set.of(p(0, 0), p(1, 0), p(2, 0)), extended.getChunks());
        assertEquals(3, extended.getChunkCount());
        assertEquals(live.getState(), extended.getState(),
            "preserved age/maturity means the reported state is unchanged");
    }

    @Test
    void extendingWithOnlyKnownChunksReturnsTheSameInstance() {
        Region live = new Region(
            1, 7, World.OVERWORLD, Set.of(p(0, 0)),
            0.1, 0.1, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0,
            0, 0, 0,
            0.0, 0.0, 1, 0L, 0.0);

        assertSame(live, live.withAdditionalChunks(Set.of(p(0, 0))));
        assertSame(live, live.withAdditionalChunks(Set.of()));
        assertSame(live, live.withAdditionalChunks(null));
    }

    @Test
    void restoredRegionMembershipCannotOverlapAnotherRestoration() {
        Set<ChunkPos> firstRecord = Set.of(p(0, 0), p(1, 0));
        Set<ChunkPos> secondRecord = Set.of(p(1, 0), p(2, 0));
        Set<ChunkPos> owned = new HashSet<>();

        Set<ChunkPos> first = RegionManager.restorableChunks(firstRecord, c -> true, owned::contains);
        owned.addAll(first);
        Set<ChunkPos> second = RegionManager.restorableChunks(secondRecord, c -> true, owned::contains);

        assertTrue(java.util.Collections.disjoint(first, second),
            "two restoration passes must never claim the same chunk");
        assertEquals(Set.of(p(2, 0)), second);
        assertFalse(first.isEmpty());
    }

    // --- D5 lifecycle events: a persisted identity is a continuation, not a new region -------

    @Test
    void hydratedIdentityDiscoveredByThresholdIsNotReportedAsCreated() {
        // A region that remains above the formation threshold after a restart is materialised by
        // ordinary discovery, not by the dormant-restoration pass. It is still the same persisted
        // identity and must not emit CREATED.
        assertTrue(RegionManager.isRestoredContinuation(
                1, Set.of(), Set.of(1)), "hydrated identity must suppress CREATED");
    }

    @Test
    void dormantRestoredIdentityIsNotReportedAsCreated() {
        assertTrue(RegionManager.isRestoredContinuation(4, Set.of(4), Set.of()));
    }

    @Test
    void genuinelyNewIdentityIsStillReportedAsCreated() {
        assertFalse(RegionManager.isRestoredContinuation(9, Set.of(1), Set.of(1)),
            "an identity that was never persisted is a new region");
        assertFalse(RegionManager.isRestoredContinuation(9, null, null));
    }
}
