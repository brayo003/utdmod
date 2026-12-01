package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;

/**
 * Phase 7 persistence remediation: retired identity cache lifecycle.
 *
 * <p>Only transient per-identity caches are evicted. Live identities are never evicted; an
 * identity absent for less than the grace window keeps its state so a temporarily unloaded region
 * resumes cleanly. Eviction is separate from durable history (which does not yet exist).
 */
class RegionEcologyCacheLifecycleTest {

    @Test
    void temporaryAbsenceRetainsCachesWithinGrace() {
        long tick = 1_000L;
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9101, tick);
        history.recordAnimalKilled();
        history.recordAnimalKilled();

        long grace = RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS;
        RegionEcologyManager.pruneRetiredIdentityCaches(Set.of(), tick + grace / 2);

        RegionHistory retained = RegionEcologyManager.peekHistory(9101);
        assertNotNull(retained, "Temporary absence must not evict");
        assertEquals(2, retained.getAnimalsKilled());

        // The region returns: state is still there.
        RegionEcologyManager.pruneRetiredIdentityCaches(Set.of(9101), tick + grace + 10);
        assertNotNull(RegionEcologyManager.peekHistory(9101));
        assertEquals(2, RegionEcologyManager.peekHistory(9101).getAnimalsKilled());
    }

    @Test
    void permanentRetirementEvictsTransientCaches() {
        long tick = 2_000L;
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9102, tick);
        history.recordCropHarvested();

        RegionEcologyManager.pruneRetiredIdentityCaches(
            Set.of(), tick + RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + 1);

        assertNull(RegionEcologyManager.peekHistory(9102),
            "Identity absent beyond the grace window is evicted");
    }

    @Test
    void liveIdentitiesAreNeverEvicted() {
        long tick = 3_000L;
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9103, tick);
        history.recordTreeCut();

        RegionEcologyManager.pruneRetiredIdentityCaches(
            Set.of(9103), tick + RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS * 10);

        assertNotNull(RegionEcologyManager.peekHistory(9103));
        assertEquals(1, RegionEcologyManager.peekHistory(9103).getTreesCut());
    }

    @Test
    void evictedStateIsNotReassignedToANewIdentity() {
        long tick = 4_000L;
        RegionHistory old = RegionEcologyManager.getOrCreateHistory(9104, tick);
        old.recordAnimalKilled();
        old.recordAnimalKilled();
        old.recordAnimalKilled();

        RegionEcologyManager.pruneRetiredIdentityCaches(
            Set.of(), tick + RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS + 1);
        assertNull(RegionEcologyManager.peekHistory(9104));

        RegionHistory fresh = RegionEcologyManager.getOrCreateHistory(9105, tick + 20_000L);
        assertEquals(0, fresh.getAnimalsKilled(),
            "New identity must not inherit evicted state");
        assertEquals(0, fresh.getTreesCut());
    }

    @Test
    void repeatedLifecycleTransitionsRemainBoundedAndSafe() {
        long tick = 5_000L;
        long grace = RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS;
        int identity = 9110;

        RegionHistory history = RegionEcologyManager.getOrCreateHistory(identity, tick);
        history.recordBlocksMined();

        for (int cycle = 0; cycle < 50; cycle++) {
            // Temporarily absent, still inside grace.
            RegionEcologyManager.pruneRetiredIdentityCaches(Set.of(), tick + grace / 2);
            assertNotNull(RegionEcologyManager.peekHistory(identity));
            // Returns.
            RegionEcologyManager.pruneRetiredIdentityCaches(Set.of(identity), tick);
        }

        assertEquals(1, RegionEcologyManager.peekHistory(identity).getBlocksMined());

        // Permanent retirement.
        RegionEcologyManager.pruneRetiredIdentityCaches(Set.of(), tick + grace + 1);
        assertNull(RegionEcologyManager.peekHistory(identity));
    }
}
