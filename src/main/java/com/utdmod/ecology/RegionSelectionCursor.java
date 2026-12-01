package com.utdmod.ecology;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Persistent spatial-selection cursor for one region identity (Phase A4).
 *
 * <p>The previous implementation copied every member chunk into a list and ran a full reverse
 * Fisher–Yates shuffle on every invocation, only to consume the first {@code limit} entries. This
 * cursor keeps a shuffled cycle for the region and advances an offset, so a normal invocation is
 * O(limit) and does no region-sized allocation.
 *
 * <p><strong>Cycle equivalence.</strong> The cycle permutation is produced by the exact same
 * Fisher–Yates swap sequence the old implementation used, from the same canonical member order
 * ({@code new ArrayList<>(region.getChunks())}) and the same seed. Therefore the first
 * {@code limit} entries after a (re)start are identical to the old selection for that seed. A full
 * cycle visits every member exactly once, so spatial coverage and work conservation are preserved.
 *
 * <p><strong>Deliberate semantic change.</strong> The old code used a new seed every invocation.
 * The cursor uses the seed of the invocation that starts a cycle, then advances offsets within
 * that cycle. On rollover it starts the next cycle from the rollover invocation's seed. This is the
 * bounded-work contract approved for A4; it is documented as such in the phase evidence.
 *
 * <p><strong>Invalidation.</strong> A cursor is valid only while the region's cardinality and
 * order-independent membership fingerprint match. The fingerprint is computed once by
 * {@link com.utdmod.core.Region} at construction, so validation is O(1) and never rescans members.
 *
 * <p><strong>Threading:</strong> server thread only, like the ecology manager that owns it.
 */
final class RegionSelectionCursor {

    private final long membershipFingerprint;
    private final ChunkPos[] members;
    private final ChunkPos[] permutation;
    private final int memberCount;

    private int offset;
    private int cyclesCompleted;
    private int permutationsBuilt;
    private long selectionsServed;

    private RegionSelectionCursor(long membershipFingerprint, ChunkPos[] members,
                                  int cyclesCompleted, int permutationsBuilt,
                                  long selectionsServed) {
        this.membershipFingerprint = membershipFingerprint;
        this.members = members;
        this.memberCount = members.length;
        this.permutation = members.clone();
        this.cyclesCompleted = cyclesCompleted;
        this.permutationsBuilt = permutationsBuilt;
        this.selectionsServed = selectionsServed;
    }

    /**
     * Start a cursor at the beginning of a shuffled cycle.
     *
     * @param members     member set in the region's canonical iteration order
     * @param fingerprint membership fingerprint from {@link com.utdmod.core.Region}
     * @param seed        cycle seed; the first selection is equivalent to the old algorithm for it
     */
    static RegionSelectionCursor fresh(Set<ChunkPos> members, long fingerprint, long seed) {
        Objects.requireNonNull(members, "members");
        ChunkPos[] canonical = members.toArray(new ChunkPos[0]);
        RegionSelectionCursor cursor = new RegionSelectionCursor(
            fingerprint, canonical, 0, 1, 0L);
        shuffle(cursor.permutation, seed);
        return cursor;
    }

    /** O(1) membership compatibility check. */
    boolean isValidFor(com.utdmod.core.Region region) {
        return region != null
            && region.getChunkCount() == memberCount
            && region.getMembershipFingerprint() == membershipFingerprint;
    }

    /**
     * Return the next {@code limit} members in cycle order, wrapping into a new cycle when the
     * current one is exhausted. A rollover rebuilds one permutation (O(N)); all other calls are
     * O(limit).
     *
     * @param limit          selection budget for this invocation
     * @param seed           seed used only if a new cycle must start during this call
     * @param currentMembers current region membership for a rollover rebuild, or {@code null} to
     *                       reuse the order captured when the cursor started
     */
    List<ChunkPos> next(int limit, long seed, Set<ChunkPos> currentMembers) {
        if (limit <= 0 || memberCount == 0) {
            return List.of();
        }
        int wanted = Math.min(limit, memberCount);
        List<ChunkPos> result = new ArrayList<>(wanted);
        while (result.size() < wanted) {
            if (offset >= memberCount) {
                cyclesCompleted++;
                startCycle(seed, currentMembers);
            }
            int take = Math.min(wanted - result.size(), memberCount - offset);
            for (int i = 0; i < take; i++) {
                result.add(permutation[offset + i]);
            }
            offset += take;
        }
        selectionsServed++;
        return result;
    }

    /** Overload that keeps the order captured when the cursor was created. */
    List<ChunkPos> next(int limit, long seed) {
        return next(limit, seed, null);
    }

    private void startCycle(long seed, Set<ChunkPos> currentMembers) {
        if (currentMembers != null && currentMembers.size() == memberCount) {
            // Fill from the current canonical iteration order; reuse the existing arrays so the
            // rollover adds no region-sized allocation.
            currentMembers.toArray(permutation);
            System.arraycopy(permutation, 0, members, 0, memberCount);
        } else {
            System.arraycopy(members, 0, permutation, 0, memberCount);
        }
        shuffle(permutation, seed);
        offset = 0;
        permutationsBuilt++;
    }

    /**
     * Exact copy of the old Fisher–Yates loop, applied to elements rather than indices. Swapping
     * elements with the same partner sequence is equivalent to shuffling indices and then reading
     * {@code all[order[i]]}.
     */
    private static void shuffle(ChunkPos[] order, long seed) {
        long state = seed;
        for (int i = order.length - 1; i > 0; i--) {
            state = state * 1103515245L + 12345L;
            int j = (int) ((state >>> 16) % (i + 1));
            ChunkPos tmp = order[i];
            order[i] = order[j];
            order[j] = tmp;
        }
    }

    // ---- Observability ----

    int memberCount() {
        return memberCount;
    }

    long membershipFingerprint() {
        return membershipFingerprint;
    }

    int offset() {
        return offset;
    }

    int cyclesCompleted() {
        return cyclesCompleted;
    }

    int permutationsBuilt() {
        return permutationsBuilt;
    }

    long selectionsServed() {
        return selectionsServed;
    }

    /** Unmodifiable view of the current cycle order; for reference tests and diagnostics. */
    List<ChunkPos> permutationSnapshot() {
        return Collections.unmodifiableList(java.util.Arrays.asList(
            java.util.Arrays.copyOf(permutation, permutation.length)));
    }
}
