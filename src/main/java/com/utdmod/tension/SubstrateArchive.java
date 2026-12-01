package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * A5 — lossless archive for expired substrate states.
 *
 * <p>Archival is the retention action for {@link RetentionLifecycle#EXPIRED} states. It is
 * <em>lossless</em>: the full {@link SubstrateState} (all persisted fields, via
 * {@link SubstrateState#snapshotCopy()}) is stored, so an archived state can be restored to
 * {@link RetentionLifecycle#DORMANT} without loss of history. Nothing is silently deleted by this
 * class.
 *
 * <h2>Determinism</h2>
 * <p>Insertion order is preserved (a {@link LinkedHashMap}), and the deterministic eviction /
 * enumeration order is {@code (lastActiveTick, x, z)} — never hash order.
 *
 * <h2>Capacity</h2>
 * <p>The archive capacity is expressed by {@link OverflowPolicy}. The production policy default is
 * {@link #UNBOUNDED} (no eviction), because the capacity basis is an owner decision (see
 * {@code A5_RETENTION_AND_CARDINALITY_REPORT.md}). When a finite capacity is configured, the
 * behaviour on overflow is <em>explicit and lossy only under the owner's chosen policy</em>:
 * {@link OverflowPolicy#REJECT_NEW} preserves existing history and refuses the new entry (the caller
 * keeps the state resident); {@link OverflowPolicy#EVICT_OLDEST} discards the least-recently-active
 * archived entry to admit the new one.
 */
public final class SubstrateArchive {

    /** Capacity / overflow behaviour when the archive is full. */
    public enum OverflowPolicy {
        /** No capacity enforcement; the archive grows with retained history. Production default. */
        UNBOUNDED,
        /** Refuse a new entry when full; existing history is preserved and the caller stays resident. */
        REJECT_NEW,
        /** Evict the least-recently-active archived entry to admit the new one. */
        EVICT_OLDEST
    }

    /** One archived state plus its provenance. */
    public record Entry(SubstrateState state, long archivedAtTick, long lastActiveTick) {}

    /** Deterministic eviction / enumeration order: oldest activity first, then coordinates. */
    private static final Comparator<Map.Entry<ChunkPos, Entry>> ORDER =
        (a, b) -> {
            int c = Long.compare(a.getValue().lastActiveTick(), b.getValue().lastActiveTick());
            if (c != 0) return c;
            ChunkPos pa = a.getKey(), pb = b.getKey();
            c = Integer.compare(pa.x, pb.x);
            return c != 0 ? c : Integer.compare(pa.z, pb.z);
        };

    private final Map<ChunkPos, Entry> entries = new LinkedHashMap<>();
    private final int capacity;
    private final OverflowPolicy policy;

    private long totalArchived;
    private long totalEvicted;
    private long totalRejected;
    private long totalRestored;
    private long totalDuplicateSuppressed;

    public SubstrateArchive() {
        this(0, OverflowPolicy.UNBOUNDED);
    }

    public SubstrateArchive(int capacity, OverflowPolicy policy) {
        this.capacity = Math.max(0, capacity);
        this.policy = policy == null ? OverflowPolicy.UNBOUNDED : policy;
    }

    /**
     * Archive {@code state} at {@code pos}. Duplicate archival of an already-archived position is
     * suppressed (idempotent) so a position cannot be archived twice.
     *
     * @return {@code true} when the entry was stored; {@code false} when it was suppressed as a
     *         duplicate or rejected by a full {@link OverflowPolicy#REJECT_NEW} archive.
     */
    public boolean archive(ChunkPos pos, SubstrateState state, long nowTick, long lastActiveTick) {
        if (pos == null || state == null) return false;
        if (entries.containsKey(pos)) {
            totalDuplicateSuppressed++;
            return false;
        }
        if (isFull() && policy == OverflowPolicy.REJECT_NEW) {
            totalRejected++;
            return false;
        }
        if (isFull() && policy == OverflowPolicy.EVICT_OLDEST) {
            evictOldest();
        }
        entries.put(pos, new Entry(state.snapshotCopy(), nowTick, lastActiveTick));
        totalArchived++;
        return true;
    }

    /** True when the archive is at a finite capacity. */
    public boolean isFull() {
        return policy != OverflowPolicy.UNBOUNDED && capacity > 0 && entries.size() >= capacity;
    }

    private void evictOldest() {
        Map.Entry<ChunkPos, Entry> oldest = null;
        for (Map.Entry<ChunkPos, Entry> e : entries.entrySet()) {
            if (oldest == null || ORDER.compare(e, oldest) < 0) oldest = e;
        }
        if (oldest != null) {
            entries.remove(oldest.getKey());
            totalEvicted++;
        }
    }

    /** Remove and return the archived state at {@code pos} for restoration, or {@code null}. */
    public SubstrateState restore(ChunkPos pos) {
        Entry e = entries.remove(pos);
        if (e == null) return null;
        totalRestored++;
        return e.state().snapshotCopy();
    }

    public boolean contains(ChunkPos pos) {
        return entries.containsKey(pos);
    }

    public Entry get(ChunkPos pos) {
        return entries.get(pos);
    }

    public int size() {
        return entries.size();
    }

    /** Archived positions in deterministic {@code (lastActiveTick, x, z)} order. */
    public List<ChunkPos> archivedPositions() {
        List<Map.Entry<ChunkPos, Entry>> ordered = new ArrayList<>(entries.entrySet());
        ordered.sort(ORDER);
        List<ChunkPos> result = new ArrayList<>(ordered.size());
        for (Map.Entry<ChunkPos, Entry> e : ordered) result.add(e.getKey());
        return Collections.unmodifiableList(result);
    }

    public int capacity() {
        return capacity;
    }

    public OverflowPolicy policy() {
        return policy;
    }

    // ---- Observability counters (cumulative) ----

    public long totalArchived() { return totalArchived; }
    public long totalEvicted() { return totalEvicted; }
    public long totalRejected() { return totalRejected; }
    public long totalRestored() { return totalRestored; }
    public long totalDuplicateSuppressed() { return totalDuplicateSuppressed; }
}
