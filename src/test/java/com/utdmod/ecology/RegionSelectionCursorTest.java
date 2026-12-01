package com.utdmod.ecology;

import com.utdmod.core.Region;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase A4 reference comparison for bounded spatial selection.
 *
 * <p>The old {@code selectChunks} is reproduced literally below. The cursor is required to:
 * <ul>
 *   <li>return that exact prefix when a cycle starts with the same seed;</li>
 *   <li>reproduce the full old permutation over one cycle, visiting every member once;</li>
 *   <li>roll over deterministically into the next cycle;</li>
 *   <li>invalidate only when membership actually changes;</li>
 *   <li>keep small-region and empty-result behaviour unchanged.</li>
 * </ul>
 */
class RegionSelectionCursorTest {

    @BeforeEach
    void resetState() {
        RegionEcologyManager.resetTransientCaches();
    }

    @Test
    void freshCursorFirstSelectionMatchesLegacyForEverySeed() {
        Region region = region(7, chunks(0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0));
        long[] seeds = {0L, 1L, -1L, 12345L, Long.MIN_VALUE, Long.MAX_VALUE,
            0x5EEDL, 0x9E3779B97F4A7C15L};

        for (long seed : seeds) {
            RegionSelectionCursor cursor = RegionSelectionCursor.fresh(
                region.getChunks(), region.getMembershipFingerprint(), seed);
            assertEquals(legacySelect(region.getChunks(), 2, seed), cursor.next(2, seed),
                "seed " + seed);
        }
    }

    @Test
    void fullCycleEqualsLegacyPermutationAndCoversEveryMemberOnce() {
        Set<ChunkPos> members = chunks(
            0, 0, 1, 0, 2, 0, 3, 0, 4, 0,
            0, 1, 1, 1, 2, 1, 3, 1, 4, 1, 5, 4);
        Region region = region(11, members);
        long seed = 0xC0FFEEL;

        RegionSelectionCursor cursor = RegionSelectionCursor.fresh(
            region.getChunks(), region.getMembershipFingerprint(), seed);
        List<ChunkPos> cycle = new ArrayList<>();
        for (int i = 0; i < members.size(); i++) {
            cycle.addAll(cursor.next(1, seed));
        }

        assertEquals(legacyPermutation(region.getChunks(), seed), cycle,
            "one full cycle must equal the old Fisher-Yates order");
        assertEquals(region.getChunkCount(), new HashSet<>(cycle).size(),
            "every member selected exactly once");
        assertEquals(region.getChunks(), new HashSet<>(cycle));
    }

    @Test
    void managerUsesCycleOffsetsInsteadOfReseedingEveryCall() {
        Set<ChunkPos> members = chunks(
            0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0);
        Region region = region(13, members);
        long cycleSeed = 0x1234L;
        long laterSeed = 0xABCDL;

        List<ChunkPos> permutation = legacyPermutation(region.getChunks(), cycleSeed);
        assertEquals(permutation.subList(0, 2),
            RegionEcologyManager.selectChunks(region, 2, cycleSeed));
        assertEquals(permutation.subList(2, 4),
            RegionEcologyManager.selectChunks(region, 2, laterSeed),
            "second call must continue the cycle, not reseed");
        assertEquals(permutation.subList(4, 6),
            RegionEcologyManager.selectChunks(region, 2, laterSeed));
    }

    @Test
    void rolloverTakesTailThenNextCycleHeadUsingRolloverSeed() {
        Set<ChunkPos> members = chunks(
            0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0);
        Region region = region(17, members);
        long cycleSeed = 0x1111L;
        long rolloverSeed = 0x2222L;

        List<ChunkPos> first = legacyPermutation(region.getChunks(), cycleSeed);
        List<ChunkPos> second = legacyPermutation(region.getChunks(), rolloverSeed);

        assertEquals(first.subList(0, 2), RegionEcologyManager.selectChunks(region, 2, cycleSeed));
        assertEquals(first.subList(2, 4), RegionEcologyManager.selectChunks(region, 2, -1L));
        assertEquals(first.subList(4, 6), RegionEcologyManager.selectChunks(region, 2, -2L));
        assertEquals(List.of(first.get(6), second.get(0)),
            RegionEcologyManager.selectChunks(region, 2, rolloverSeed),
            "tail of the old cycle then head of the new cycle");
        assertEquals(second.subList(1, 3),
            RegionEcologyManager.selectChunks(region, 2, -3L));
    }

    @Test
    void membershipChangeRebuildsButSameMembershipDoesNot() {
        Set<ChunkPos> setA = chunks(0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0);
        Set<ChunkPos> setB = chunks(0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 9, 9);
        long seedA = 0xAAAA1L;
        long seedB = 0xBBBB2L;
        long seedC = 0xCCCC3L;

        Region a1 = region(19, setA);
        assertEquals(legacySelect(a1.getChunks(), 2, seedA),
            RegionEcologyManager.selectChunks(a1, 2, seedA));

        // Same identity and membership, new Region object: cursor must stay valid (O(1) check).
        Region a2 = region(19, setA);
        List<ChunkPos> continued = RegionEcologyManager.selectChunks(a2, 2, seedB);
        assertEquals(legacyPermutation(a1.getChunks(), seedA).subList(2, 4), continued,
            "same membership must continue the existing cycle");

        // Changed membership: rebuild and restart with the caller's seed.
        Region b1 = region(19, setB);
        assertEquals(legacySelect(b1.getChunks(), 2, seedC),
            RegionEcologyManager.selectChunks(b1, 2, seedC));

        Object built = RegionEcologyManager.runtimeSnapshot().get("selection_cursors_built");
        assertEquals(2L, ((Number) built).longValue(),
            "one cursor for A and one rebuild for B");
    }

    @Test
    void insertionOrderDoesNotChangeTheFingerprint() {
        Set<ChunkPos> forward = new LinkedHashSet<>(chunks(0, 0, 1, 0, 2, 0, 3, 0));
        Set<ChunkPos> reverse = new LinkedHashSet<>();
        List<ChunkPos> ordered = new ArrayList<>(forward);
        for (int i = ordered.size() - 1; i >= 0; i--) {
            reverse.add(ordered.get(i));
        }

        assertEquals(region(1, forward).getMembershipFingerprint(),
            region(1, reverse).getMembershipFingerprint());

        Set<ChunkPos> changed = new HashSet<>(forward);
        changed.remove(new ChunkPos(3, 0));
        changed.add(new ChunkPos(99, 99));
        assertNotEquals(region(1, forward).getMembershipFingerprint(),
            region(1, changed).getMembershipFingerprint());
    }

    @Test
    void representativeMembershipChangesAreAlwaysDetected() {
        Random random = new Random(0xA4A4L);
        for (int trial = 0; trial < 500; trial++) {
            Set<ChunkPos> base = new HashSet<>();
            int size = 3 + random.nextInt(30);
            while (base.size() < size) {
                base.add(new ChunkPos(random.nextInt(40) - 20, random.nextInt(40) - 20));
            }
            Set<ChunkPos> changed = new HashSet<>(base);
            changed.remove(changed.iterator().next());
            changed.add(new ChunkPos(1000 + trial, -1000 - trial));

            assertNotEquals(region(1, base).getMembershipFingerprint(),
                region(1, changed).getMembershipFingerprint(),
                "trial " + trial);
        }
    }

    @Test
    void smallRegionStillReturnsAllMembersWithNoCursor() {
        Set<ChunkPos> members = chunks(0, 0, 1, 0);
        Region region = region(23, members);

        assertEquals(new ArrayList<>(region.getChunks()),
            RegionEcologyManager.selectChunks(region, 2, 0x5EEDL));
        assertEquals(0, ((Number) RegionEcologyManager.runtimeSnapshot()
            .get("selection_cursors")).intValue(),
            "small regions must not allocate a cursor");
    }

    @Test
    void zeroLimitReturnsEmpty() {
        Region region = region(29, chunks(0, 0, 1, 0, 2, 0, 3, 0));
        assertTrue(RegionEcologyManager.selectChunks(region, 0, 1L).isEmpty());
    }

    @Test
    void identicalCallSequencesAreDeterministic() {
        Set<ChunkPos> members = chunks(
            0, 0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6, 0, 7, 0, 8, 0);
        long[] seeds = {3L, 5L, 8L, 13L, 21L, 34L};

        List<List<ChunkPos>> first = runSequence(members, seeds);
        RegionEcologyManager.resetTransientCaches();
        List<List<ChunkPos>> second = runSequence(members, seeds);

        assertEquals(first, second);
    }

    @Test
    void workAccountingShowsOnePermutationPerCycleOverManySelections() {
        Set<ChunkPos> members = grid(1024);
        Region region = region(37, members);
        int limit = 2;
        int calls = 10_000;
        int callsPerCycle = members.size() / limit;

        RegionSelectionCursor cursor = RegionSelectionCursor.fresh(
            region.getChunks(), region.getMembershipFingerprint(), 0x5EEDL);
        for (int i = 0; i < calls; i++) {
            assertEquals(limit, cursor.next(limit, 0x1000L + i, region.getChunks()).size());
        }

        assertEquals(calls, cursor.selectionsServed(), "every call served from the cursor");
        assertEquals(calls / callsPerCycle, cursor.cyclesCompleted(),
            "one cycle per full pass over the membership");
        assertEquals(1 + calls / callsPerCycle, cursor.permutationsBuilt(),
            "one initial permutation plus one per rollover; never one per call");
    }

    @Test
    void managerCountersExposeBoundedSelectionWork() {
        Set<ChunkPos> members = grid(1024);
        Region region = region(41, members);
        int limit = 2;
        int calls = 10_000;
        int callsPerCycle = members.size() / limit;

        for (int i = 0; i < calls; i++) {
            RegionEcologyManager.selectChunks(region, limit, 0x2000L + i);
        }

        java.util.Map<String, Object> snapshot = RegionEcologyManager.runtimeSnapshot();
        assertEquals(1, ((Number) snapshot.get("selection_cursors")).intValue());
        assertEquals(1L, ((Number) snapshot.get("selection_cursors_built")).longValue(),
            "same membership keeps one cursor for the whole run");
        assertEquals((long) calls, ((Number) snapshot.get("selection_calls")).longValue());
        assertEquals((long) (calls / callsPerCycle),
            ((Number) snapshot.get("selection_cycle_rollovers")).longValue());
    }

    private static List<List<ChunkPos>> runSequence(Set<ChunkPos> members, long[] seeds) {
        Region region = region(31, members);
        List<List<ChunkPos>> out = new ArrayList<>();
        for (long seed : seeds) {
            out.add(RegionEcologyManager.selectChunks(region, 2, seed));
        }
        return out;
    }

    // -----------------------------------------------------------------------
    // Literal old implementation and fixtures
    // -----------------------------------------------------------------------

    private static List<ChunkPos> legacySelect(Set<ChunkPos> chunks, int limit, long seed) {
        List<ChunkPos> all = new ArrayList<>(chunks);
        if (all.size() <= limit) {
            return all;
        }
        List<ChunkPos> result = new ArrayList<>(limit);
        int[] order = identityOrder(all.size());
        shuffle(order, seed);
        for (int i = 0; i < limit; i++) {
            result.add(all.get(order[i]));
        }
        return result;
    }

    private static List<ChunkPos> legacyPermutation(Set<ChunkPos> chunks, long seed) {
        List<ChunkPos> all = new ArrayList<>(chunks);
        int[] order = identityOrder(all.size());
        shuffle(order, seed);
        List<ChunkPos> result = new ArrayList<>(all.size());
        for (int index : order) {
            result.add(all.get(index));
        }
        return result;
    }

    private static int[] identityOrder(int size) {
        int[] order = new int[size];
        for (int i = 0; i < size; i++) {
            order[i] = i;
        }
        return order;
    }

    private static void shuffle(int[] order, long seed) {
        long state = seed;
        for (int i = order.length - 1; i > 0; i--) {
            state = state * 1103515245L + 12345L;
            int j = (int) ((state >>> 16) % (i + 1));
            int tmp = order[i];
            order[i] = order[j];
            order[j] = tmp;
        }
    }

    /** Deterministic distinct membership of exactly {@code count} chunks. */
    private static Set<ChunkPos> grid(int count) {
        Set<ChunkPos> set = new LinkedHashSet<>();
        for (int i = 0; i < count; i++) {
            set.add(new ChunkPos(i % 32, i / 32));
        }
        return set;
    }

    private static Set<ChunkPos> chunks(int... xz) {
        Set<ChunkPos> set = new LinkedHashSet<>();
        for (int i = 0; i < xz.length; i += 2) {
            set.add(new ChunkPos(xz[i], xz[i + 1]));
        }
        return set;
    }

    private static Region region(int identityId, Set<ChunkPos> chunks) {
        return new Region(
            1, identityId, World.OVERWORLD, chunks,
            0.1, 0.2, 0.01, 0.5,
            0.02, 0.03, 0.04, 0.05,
            0, 0, 0,
            0.0, 0.0, 1, 100L, 0.0);
    }
}
