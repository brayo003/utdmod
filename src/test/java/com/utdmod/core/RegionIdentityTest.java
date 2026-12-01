package com.utdmod.core;

import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.Test;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for stable region identity.
 *
 * <p>{@code Region.id} is the telemetry/parity identifier and is re-assigned 1..N on every
 * refresh. Lifecycle, ecology history and player-entry tracking must key on
 * {@code identityId}, which survives refreshes. The legacy constructor defaults
 * {@code identityId == id} so existing callers keep their exact semantics.
 */
class RegionIdentityTest {

    @Test
    void legacyConstructorKeepsIdentityEqualToId() {
        Region region = legacyRegion(4);
        assertEquals(4, region.getId());
        assertEquals(4, region.getIdentityId());
    }

    @Test
    void identityIsIndependentOfEphemeralId() {
        Region region = new Region(
            1, 9876, World.OVERWORLD, Set.of(new ChunkPos(0, 0)),
            0.1, 0.2, 0.01, 0.5,
            0.02, 0.03, 0.04, 0.05,
            0, 0, 0,
            0.0, 0.0, 1, 100L, 0.0);

        assertEquals(1, region.getId());
        assertEquals(9876, region.getIdentityId());
        assertNotEquals(region.getId(), region.getIdentityId());
    }

    // -----------------------------------------------------------------------
    // Split / merge identity rules
    // -----------------------------------------------------------------------

    @Test
    void unchangedRegionKeepsIdentityAndAdvancesAge() {
        Region predecessor = region(1, 7, chunks(0, 0, 1, 0), 5, 0.25);
        Assignment a = assign(
            List.of(chunks(0, 0, 1, 0)), predecessors(predecessor), 8);

        assertEquals(7, a.identities.get(0), "Ordinary refresh must keep identity");
        assertTrue(a.inherited.get(0));
        assertEquals(6, a.ages.get(0), "Age continues from predecessor");
        assertEquals(0.25, a.maturities.get(0), 0.0);
    }

    @Test
    void splitIntoTwoGivesExactlyOneInheritorAndOneFreshIdentity() {
        Region predecessor = region(1, 7, chunks(0, 0, 1, 0), 5, 0.25);
        Assignment a = assign(
            List.of(chunks(0, 0), chunks(1, 0)), predecessors(predecessor), 8);

        assertEquals(7, a.identities.get(0), "Canonical (lowest x,z) sibling inherits");
        assertEquals(8, a.identities.get(1), "Sibling receives a fresh identity");
        assertTrue(a.inherited.get(0));
        assertFalse(a.inherited.get(1));
        assertEquals(1, a.identities.stream().filter(id -> id == 7).count(),
            "Predecessor identity may be claimed at most once");
        assertEquals(2, new HashSet<>(a.identities).size(), "No duplicate live identities");
    }

    @Test
    void splitIntoSeveralGivesOneInheritorAndFreshSiblings() {
        Region predecessor = region(1, 7, chunks(0, 0, 1, 0, 2, 0, 3, 0), 5, 0.25);
        Assignment a = assign(
            List.of(chunks(0, 0), chunks(1, 0), chunks(2, 0), chunks(3, 0)),
            predecessors(predecessor), 8);

        assertEquals(7, a.identities.get(0));
        assertEquals(List.of(8, 9, 10), a.identities.subList(1, 4));
        assertEquals(4, new HashSet<>(a.identities).size());
        assertEquals(1, a.identities.stream().filter(id -> id == 7).count());
    }

    @Test
    void equalOverlapTieIsDeterministicByLowerIdentity() {
        Region low = region(1, 10, chunks(0, 5), 1, 0.0);
        Region high = region(2, 20, chunks(5, 0), 1, 0.0);

        // Insertion order must not matter: the lower identity wins the equal-overlap tie.
        Assignment forward = assign(List.of(chunks(0, 5, 5, 0)), predecessors(low, high), 30);
        Assignment reverse = assign(List.of(chunks(0, 5, 5, 0)), predecessors(high, low), 30);

        assertEquals(10, forward.identities.get(0));
        assertEquals(10, reverse.identities.get(0));
        assertTrue(forward.inherited.get(0));
    }

    @Test
    void mergeInheritsStrongestOverlapAndRetiresTheOther() {
        Region strong = region(1, 3, chunks(0, 0, 1, 0), 2, 0.0);
        Region weak = region(2, 4, chunks(2, 0), 2, 0.0);

        Assignment a = assign(List.of(chunks(0, 0, 1, 0, 2, 0)), predecessors(strong, weak), 5);

        assertEquals(3, a.identities.get(0), "Largest overlap inherits");
        assertTrue(a.inherited.get(0));
        assertFalse(a.identities.contains(4), "Retired identity is not reused by the merged region");
    }

    @Test
    void regionDisappearanceAndRecreationDoesNotReuseIdentity() {
        Region predecessor = region(1, 7, chunks(0, 0), 1, 0.0);

        // A refresh with no active components assigns nothing; the predecessor retires.
        Assignment empty = assign(List.of(), predecessors(predecessor), 8);
        assertTrue(empty.identities.isEmpty());

        // A later component sees an empty predecessor map (the previous refresh was empty), so it
        // must be treated as genuinely new rather than resurrecting retired identity 7.
        Assignment recreated = assign(List.of(chunks(0, 0)), Map.of(), 8);
        assertEquals(8, recreated.identities.get(0));
        assertFalse(recreated.inherited.get(0));
    }

    @Test
    void repeatedSplitMergeCyclesKeepOneIdentityPerLiveRegion() {
        Region current = region(1, 1, chunks(0, 0, 1, 0, 2, 0), 1, 0.0);
        int next = 2;
        List<Region> live = List.of(current);
        Map<ChunkPos, Region> lookup = predecessors(live.toArray(Region[]::new));

        for (int cycle = 0; cycle < 200; cycle++) {
            boolean split = cycle % 2 == 0;
            List<Set<ChunkPos>> components;
            if (split) {
                components = List.of(chunks(0, 0), chunks(1, 0), chunks(2, 0));
            } else {
                components = List.of(chunks(0, 0, 1, 0, 2, 0));
            }
            Set<Integer> claimed = new HashSet<>();
            List<Integer> ids = new ArrayList<>();
            List<Region> nextLive = new ArrayList<>();
            for (int i = 0; i < components.size(); i++) {
                int alloc = next;
                RegionManager.IdentityAssignment assignment =
                    RegionManager.assignIdentity(components.get(i), lookup::get, claimed, () -> alloc);
                next = Math.max(next, alloc + 1);
                ids.add(assignment.identityId());
                nextLive.add(region(i + 1, assignment.identityId(), components.get(i),
                    assignment.age(), assignment.maturity()));
            }
            assertEquals(ids.size(), new HashSet<>(ids).size(), "No duplicate live identities");
            live = nextLive;
            lookup = predecessors(live.toArray(Region[]::new));
        }
    }

    @Test
    void tenThousandRandomizedTransitionsAreUniqueDeterministicAndNeverReuse() {
        long first = runRandomizedTransitions(0x5EEDL, 10_000);
        long second = runRandomizedTransitions(0x5EEDL, 10_000);
        assertEquals(first, second, "Randomized identity transitions must be reproducible");
    }

    /**
     * Drives the real {@link RegionManager#assignIdentity} over 10,000 deterministic random
     * connected-component transitions. Returns a digest of every assignment so the caller can
     * prove reproducibility.
     */
    private static long runRandomizedTransitions(long seed, int steps) {
        Random random = new Random(seed);
        Set<Integer> everAllocated = new HashSet<>();
        Map<ChunkPos, Region> lookup = Map.of();
        List<Region> live = List.of();
        int nextAlloc = 1;
        long digest = 17L;

        for (int step = 0; step < steps; step++) {
            double density = 0.12 + random.nextDouble() * 0.35;
            Set<ChunkPos> active = new LinkedHashSet<>();
            for (int x = 0; x < 10; x++) {
                for (int z = 0; z < 10; z++) {
                    if (random.nextDouble() < density) {
                        active.add(new ChunkPos(x, z));
                    }
                }
            }

            List<Set<ChunkPos>> components = components(active);
            Set<Integer> claimed = new HashSet<>();
            List<Integer> assigned = new ArrayList<>();
            List<Region> nextLive = new ArrayList<>();
            int inheritedCount = 0;

            for (int i = 0; i < components.size(); i++) {
                int alloc = nextAlloc;
                RegionManager.IdentityAssignment assignment =
                    RegionManager.assignIdentity(components.get(i), lookup::get, claimed, () -> alloc);
                if (assignment.inherited()) {
                    inheritedCount++;
                    assertTrue(live.stream().anyMatch(r -> r.getIdentityId() == assignment.identityId()),
                        "Inherited identity must belong to a previous live region");
                } else {
                    assertEquals(alloc, assignment.identityId(),
                        "Fresh identity must come from the allocator");
                    assertTrue(assignment.identityId() >= nextAlloc,
                        "Fresh allocation must be monotonic");
                    assertFalse(everAllocated.contains(assignment.identityId()),
                        "Retired/fresh identities must never be reused");
                    everAllocated.add(assignment.identityId());
                    nextAlloc = alloc + 1;
                }
                assigned.add(assignment.identityId());
                nextLive.add(region(i + 1, assignment.identityId(), components.get(i),
                    assignment.age(), assignment.maturity()));
                digest = digest * 31L + assignment.identityId();
            }

            assertEquals(assigned.size(), new HashSet<>(assigned).size(),
                "No duplicate live identities at step " + step);
            assertTrue(inheritedCount <= live.size(),
                "At most one identity per predecessor at step " + step);
            for (int id : assigned) {
                assertTrue(id > 0, "Identity must be positive");
            }

            live = nextLive;
            lookup = predecessors(live.toArray(Region[]::new));
            digest = digest * 31L + components.size();
        }
        return digest;
    }

    // -----------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------

    private static final class Assignment {
        final List<Integer> identities = new ArrayList<>();
        final List<Boolean> inherited = new ArrayList<>();
        final List<Integer> ages = new ArrayList<>();
        final List<Double> maturities = new ArrayList<>();
    }

    /**
     * Assigns identities to components in the supplied (canonical) order, mirroring production
     * refresh ordering, and returns the per-component result.
     */
    private static Assignment assign(List<Set<ChunkPos>> components,
                                     Map<ChunkPos, Region> lookup,
                                     int firstFresh) {
        Assignment result = new Assignment();
        Set<Integer> claimed = new HashSet<>();
        int[] next = {firstFresh};
        for (Set<ChunkPos> component : components) {
            RegionManager.IdentityAssignment assignment = RegionManager.assignIdentity(
                component, lookup::get, claimed, () -> next[0]++);
            result.identities.add(assignment.identityId());
            result.inherited.add(assignment.inherited());
            result.ages.add(assignment.age());
            result.maturities.add(assignment.maturity());
        }
        return result;
    }

    private static Map<ChunkPos, Region> predecessors(Region... regions) {
        Map<ChunkPos, Region> lookup = new LinkedHashMap<>();
        for (Region region : regions) {
            for (ChunkPos chunk : region.getChunks()) {
                lookup.put(chunk, region);
            }
        }
        return lookup;
    }

    private static List<Set<ChunkPos>> components(Set<ChunkPos> active) {
        Set<ChunkPos> visited = new HashSet<>();
        List<Set<ChunkPos>> result = new ArrayList<>();
        List<ChunkPos> sorted = new ArrayList<>(active);
        sorted.sort((a, b) -> a.x != b.x ? Integer.compare(a.x, b.x) : Integer.compare(a.z, b.z));

        for (ChunkPos seed : sorted) {
            if (!visited.add(seed)) continue;
            Set<ChunkPos> component = new LinkedHashSet<>();
            Deque<ChunkPos> queue = new ArrayDeque<>();
            queue.add(seed);
            while (!queue.isEmpty()) {
                ChunkPos current = queue.removeFirst();
                component.add(current);
                ChunkPos[] neighbors = {
                    new ChunkPos(current.x + 1, current.z),
                    new ChunkPos(current.x - 1, current.z),
                    new ChunkPos(current.x, current.z + 1),
                    new ChunkPos(current.x, current.z - 1)
                };
                for (ChunkPos neighbor : neighbors) {
                    if (active.contains(neighbor) && visited.add(neighbor)) {
                        queue.add(neighbor);
                    }
                }
            }
            result.add(component);
        }
        return result;
    }

    private static Set<ChunkPos> chunks(int... xz) {
        Set<ChunkPos> set = new LinkedHashSet<>();
        for (int i = 0; i < xz.length; i += 2) {
            set.add(new ChunkPos(xz[i], xz[i + 1]));
        }
        return set;
    }

    private static Region region(int id, int identityId, Set<ChunkPos> chunks, int age, double maturity) {
        return new Region(
            id, identityId, World.OVERWORLD, chunks,
            0.1, 0.2, 0.01, 0.5,
            0.02, 0.03, 0.04, 0.05,
            0, 0, 0,
            0.0, 0.0, age, 100L, maturity);
    }

    private static Region legacyRegion(int id) {
        return new Region(
            id, World.OVERWORLD, Set.of(new ChunkPos(0, 0)),
            0.1, 0.2, 0.01, 0.5,
            0.02, 0.03, 0.04, 0.05,
            0, 0, 0,
            0.0, 0.0, 1, 100L, 0.0);
    }
}
