package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * One integration epoch: a frozen tick-start snapshot of the substrate field, a resumable
 * calculation cursor, staged next states and a single atomic commit.
 *
 * <p>This is the contract Phase A2 introduces. It does <strong>not</strong> change the numerical
 * path by itself: production still stages every candidate and commits in the same synchronous
 * call, so the emitted field values and their apply order are unchanged. The value is structural:
 *
 * <ul>
 *   <li>the input snapshot is frozen once, explicitly, at epoch start;</li>
 *   <li>calculation can be sliced ({@link #stage(int, PositionStager)}) and resumed later without
 *       re-reading live state;</li>
 *   <li>no state is applied until {@link #commit(PositionCommitter, long)};</li>
 *   <li>an epoch that is not fully staged cannot commit;</li>
 *   <li>epoch identity, slice count, candidate/skip counts and start/commit ticks are observable.</li>
 * </ul>
 *
 * <p><strong>Threading:</strong> server thread only. Frozen values are mutable
 * {@link SubstrateState} copies; a {@link PositionStager} must treat them as read-only.
 *
 * <p><strong>Determinism:</strong> staged states are held in a {@link HashMap} populated in
 * candidate order, exactly like the previous inline gather/apply implementation, so commit
 * iteration order is preserved.
 */
public final class IntegrationEpoch {

    /** Lifecycle of an epoch. */
    public enum State {
        /** Accepting staging; may still commit. */
        OPEN,
        /** Applied through the committer; terminal. */
        COMMITTED,
        /** Discarded before commit; terminal. */
        ABORTED
    }

    /** Read-only view of the frozen tick-start field. Values must not be mutated. */
    public interface Snapshot {
        SubstrateState get(ChunkPos position);

        /** Unmodifiable map view. Values are frozen copies and must be treated as read-only. */
        Map<ChunkPos, SubstrateState> asMap();
    }

    /**
     * Computes the next state for one candidate from the frozen snapshot.
     *
     * <p>Returning {@code null} means the position is skipped for this epoch (for example an
     * unloaded chunk). The cursor still advances.
     */
    @FunctionalInterface
    public interface PositionStager {
        SubstrateState stage(ChunkPos position, Snapshot snapshot);
    }

    /** Applies one staged state. Called only from {@link #commit}. */
    @FunctionalInterface
    public interface PositionCommitter {
        void commit(ChunkPos position, SubstrateState next);
    }

    /** Immutable epoch outcome. */
    public record Result(long epochId, int candidates, int staged, int skipped, int slices,
                         long startedTick, long committedTick) {}

    private final long epochId;
    private final List<ChunkPos> candidates;
    private final Map<ChunkPos, SubstrateState> frozen;
    private final Snapshot snapshotView;
    private final Map<ChunkPos, SubstrateState> staged = new HashMap<>();
    private final Set<ChunkPos> skipped = new LinkedHashSet<>();
    private final long startedTick;

    private int cursor;
    private int slices;
    private State state = State.OPEN;
    private long committedTick = -1L;

    private IntegrationEpoch(long epochId, List<ChunkPos> candidates,
                             Map<ChunkPos, SubstrateState> frozen, long startedTick) {
        this.epochId = epochId;
        this.candidates = candidates;
        this.frozen = frozen;
        this.snapshotView = new Snapshot() {
            @Override
            public SubstrateState get(ChunkPos position) {
                return frozen.get(position);
            }

            @Override
            public Map<ChunkPos, SubstrateState> asMap() {
                return Collections.unmodifiableMap(frozen);
            }
        };
        this.startedTick = startedTick;
    }

    /**
     * Freeze a tick-start snapshot and create an epoch.
     *
     * <p>The snapshot is a value copy of every live substrate state plus an empty default for any
     * candidate that has no state yet. This is exactly the snapshot the previous inline
     * implementation built, so freezing here is behaviour-preserving.
     *
     * @param epochId        monotonic identifier assigned by the owning container
     * @param candidates     candidate positions in integration order (duplicates are preserved)
     * @param liveView       the boundary's read-only live map
     * @param startedTick    server tick at epoch start
     */
    public static IntegrationEpoch freeze(long epochId, Iterable<ChunkPos> candidates,
                                          Map<ChunkPos, SubstrateState> liveView,
                                          long startedTick) {
        Objects.requireNonNull(candidates, "candidates");
        Objects.requireNonNull(liveView, "liveView");

        Map<ChunkPos, SubstrateState> frozen = new HashMap<>();
        for (Map.Entry<ChunkPos, SubstrateState> entry : liveView.entrySet()) {
            frozen.put(entry.getKey(), entry.getValue().snapshotCopy());
        }

        List<ChunkPos> ordered = new ArrayList<>();
        for (ChunkPos pos : candidates) {
            if (pos == null) {
                continue;
            }
            ordered.add(pos);
            frozen.computeIfAbsent(pos, ignored -> new SubstrateState());
        }

        return new IntegrationEpoch(epochId, Collections.unmodifiableList(ordered),
            frozen, startedTick);
    }

    // ---- Staging ----

    /**
     * Stage up to {@code maxPositions} candidates in order.
     *
     * @return the number of candidates advanced (staged plus skipped)
     * @throws IllegalStateException if the epoch is no longer open
     */
    public int stage(int maxPositions, PositionStager stager) {
        ensureOpen();
        Objects.requireNonNull(stager, "stager");
        if (maxPositions <= 0) {
            return 0;
        }
        int processed = 0;
        while (processed < maxPositions && cursor < candidates.size()) {
            ChunkPos pos = candidates.get(cursor);
            // Compute before advancing so a throwing stager leaves a retryable cursor.
            SubstrateState next = stager.stage(pos, snapshotView);
            cursor++;
            processed++;
            if (next == null) {
                skipped.add(pos);
            } else {
                staged.put(pos, next);
            }
        }
        if (processed > 0) {
            slices++;
        }
        return processed;
    }

    /** Stage every remaining candidate in one slice. */
    public int stageRemaining(PositionStager stager) {
        return stage(remaining(), stager);
    }

    // ---- Commit ----

    /**
     * Apply every staged state through the committer, then close the epoch.
     *
     * @throws IllegalStateException if the epoch is not open or not fully staged
     */
    public Result commit(PositionCommitter committer, long commitTick) {
        ensureOpen();
        Objects.requireNonNull(committer, "committer");
        if (!isComplete()) {
            throw new IllegalStateException("integration epoch " + epochId + " has "
                + remaining() + " unprocessed candidate(s)");
        }
        for (Map.Entry<ChunkPos, SubstrateState> entry : staged.entrySet()) {
            committer.commit(entry.getKey(), entry.getValue());
        }
        state = State.COMMITTED;
        committedTick = commitTick;
        return new Result(epochId, candidates.size(), staged.size(), skipped.size(), slices,
            startedTick, committedTick);
    }

    /** Discard staged states. No state is applied. */
    public void abort() {
        ensureOpen();
        state = State.ABORTED;
        staged.clear();
    }

    // ---- Observability ----

    public long epochId() {
        return epochId;
    }

    public State state() {
        return state;
    }

    public long startedTick() {
        return startedTick;
    }

    public long committedTick() {
        return committedTick;
    }

    public int candidateCount() {
        return candidates.size();
    }

    public int cursor() {
        return cursor;
    }

    public int remaining() {
        return candidates.size() - cursor;
    }

    public boolean isComplete() {
        return cursor >= candidates.size();
    }

    /** Number of {@link #stage} calls that advanced at least one candidate. */
    public int slices() {
        return slices;
    }

    public int stagedCount() {
        return staged.size();
    }

    public int skippedCount() {
        return skipped.size();
    }

    public List<ChunkPos> candidateSnapshot() {
        return candidates;
    }

    public Set<ChunkPos> stagedPositions() {
        return Collections.unmodifiableSet(new LinkedHashSet<>(staged.keySet()));
    }

    public Set<ChunkPos> skippedPositions() {
        return Collections.unmodifiableSet(new LinkedHashSet<>(skipped));
    }

    /** Unmodifiable staged view; iteration order matches the commit order. */
    public Map<ChunkPos, SubstrateState> stagedView() {
        return Collections.unmodifiableMap(staged);
    }

    /** Size of the frozen tick-start snapshot. */
    public int snapshotSize() {
        return frozen.size();
    }

    /** Frozen state for {@code position}, or {@code null} if absent from the snapshot. */
    public SubstrateState frozenState(ChunkPos position) {
        return frozen.get(position);
    }

    /** Unmodifiable view of the frozen snapshot. Values must be treated as read-only. */
    public Map<ChunkPos, SubstrateState> frozenView() {
        return Collections.unmodifiableMap(frozen);
    }

    private void ensureOpen() {
        if (state != State.OPEN) {
            throw new IllegalStateException("integration epoch " + epochId + " is " + state);
        }
    }
}
