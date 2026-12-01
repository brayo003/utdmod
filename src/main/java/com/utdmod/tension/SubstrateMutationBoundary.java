package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

import java.util.Collections;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * The single controlled mutation boundary for the per-chunk substrate field map.
 *
 * <p>All creation, replacement, persistence restoration, removal and chunk lifecycle changes to
 * the {@link SubstrateState} map pass through this class. Each change advances a monotonic
 * version and emits a typed {@link MutationEvent} to registered {@link Observer}s. This gives the
 * later bounded-work phases a reliable change signal without requiring them to re-scan the whole
 * retained map.
 *
 * <p>This is a <strong>server-thread</strong> structure. It is intentionally not synchronised:
 * callers are the server tick, persistence load and chunk lifecycle callbacks. Observers run
 * synchronously on that thread and must not mutate the boundary re-entrantly. A faulty observer
 * is isolated and cannot abort the mutation.
 *
 * <p>Scope: the boundary governs the dynamical field state ({@link SubstrateState}). Satellite
 * per-chunk records (classification, storm flag, mining rate, contamination, modal state and the
 * traversal/spatial ledgers) remain owned and managed by {@link ChunkTensionData}; they are not
 * part of the A/M/D/B/S field contract.
 */
public final class SubstrateMutationBoundary {

    /** What changed at the boundary. */
    public enum MutationType {
        /** A previously absent substrate state was created. */
        CREATED,
        /** An existing substrate state was replaced or mutated in place. */
        UPDATED,
        /** A substrate state was installed from persisted NBT. */
        RESTORED,
        /** A substrate state was removed (TTL pruning). */
        REMOVED,
        /** The owning chunk became loaded while a state was already retained. */
        LOADED,
        /** The owning chunk unloaded; the state is retained. */
        UNLOADED
    }

    /**
     * Retention classification for a substrate state. This is descriptive observability for the
     * later retention/cardinality phase; it does not itself evict or archive anything.
     */
    public enum RetentionClass {
        /** Created at runtime for queued input and not yet integrated into the field. */
        TRANSIENT,
        /** Currently loaded and participating in integration. */
        LIVE,
        /** Retained but not loaded, pending reload or TTL pruning. */
        DORMANT
    }

    /**
     * Immutable description of one boundary change.
     *
     * @param type           kind of change
     * @param position       affected chunk
     * @param version        monotonic boundary version assigned to this change
     * @param retentionClass retention class after the change, or {@code null} after removal
     * @param statePresent   whether a substrate state exists after the change
     * @param cause          short diagnostic label identifying the mutation path
     */
    public record MutationEvent(MutationType type, ChunkPos position, long version,
                                RetentionClass retentionClass, boolean statePresent, String cause) {}

    /** Receives boundary changes in order. Exceptions are isolated. */
    @FunctionalInterface
    public interface Observer {
        void onMutation(MutationEvent event);
    }

    // HashMap preserves the map's established iteration characteristics; boundary semantics do
    // not depend on insertion order.
    private final Map<ChunkPos, SubstrateState> states = new HashMap<>();
    private final Map<ChunkPos, RetentionClass> retention = new HashMap<>();
    private final Map<ChunkPos, Long> versionByPosition = new HashMap<>();
    private final EnumMap<RetentionClass, Integer> retentionCounts =
        new EnumMap<>(RetentionClass.class);
    private final List<Observer> observers = new CopyOnWriteArrayList<>();

    private long version;

    public SubstrateMutationBoundary() {
        for (RetentionClass value : RetentionClass.values()) {
            retentionCounts.put(value, 0);
        }
    }

    // ---- Read-only access ----

    /**
     * Structurally read-only live view of the substrate map.
     *
     * <p>The map cannot be modified through this view. The {@link SubstrateState} values are live
     * field objects and must be treated as read-only by callers; in-place mutation is the
     * integration path's responsibility and is observed through the state mutation listener.
     */
    public Map<ChunkPos, SubstrateState> readOnlyView() {
        return Collections.unmodifiableMap(states);
    }

    /** Immutable snapshot of the current key set, safe to iterate while the boundary changes. */
    public Set<ChunkPos> positionSnapshot() {
        return Collections.unmodifiableSet(new LinkedHashSet<>(states.keySet()));
    }

    public SubstrateState get(ChunkPos position) {
        return states.get(position);
    }

    public boolean contains(ChunkPos position) {
        return states.containsKey(position);
    }

    public int size() {
        return states.size();
    }

    public boolean isEmpty() {
        return states.isEmpty();
    }

    /** Monotonic version of the most recent boundary change. */
    public long currentVersion() {
        return version;
    }

    /** Version of the last change for {@code position}, or {@code 0} when never observed. */
    public long versionOf(ChunkPos position) {
        Long value = versionByPosition.get(position);
        return value == null ? 0L : value;
    }

    /** Current retention class, or {@code null} when no state exists at {@code position}. */
    public RetentionClass retentionOf(ChunkPos position) {
        return retention.get(position);
    }

    /** Immutable copy of retention-class population counts. */
    public Map<RetentionClass, Integer> retentionCounts() {
        return Collections.unmodifiableMap(new EnumMap<>(retentionCounts));
    }

    public int stateCount(RetentionClass retentionClass) {
        return retentionCounts.getOrDefault(retentionClass, 0);
    }

    // ---- Observers ----

    /** @return a handle that unregisters the observer */
    public Runnable addObserver(Observer observer) {
        Objects.requireNonNull(observer, "observer");
        observers.add(observer);
        return () -> observers.remove(observer);
    }

    public int observerCount() {
        return observers.size();
    }

    // ---- Controlled mutations ----

    /**
     * Return the state at {@code position}, creating a {@link RetentionClass#TRANSIENT} state when
     * absent. A duplicate request for an existing state is a read and emits no event.
     */
    public SubstrateState createIfAbsent(ChunkPos position, String cause) {
        Objects.requireNonNull(position, "position");
        SubstrateState existing = states.get(position);
        if (existing != null) {
            return existing;
        }
        SubstrateState created = new SubstrateState();
        states.put(position, created);
        setRetention(position, RetentionClass.TRANSIENT);
        record(MutationType.CREATED, position, RetentionClass.TRANSIENT, true, cause);
        return created;
    }

    /**
     * Install an integrated/replacement state. The chunk is loaded when this is called, so the
     * resulting retention class is {@link RetentionClass#LIVE}.
     *
     * @return the previous state, or {@code null} when this was the first installation
     */
    public SubstrateState replace(ChunkPos position, SubstrateState next, String cause) {
        Objects.requireNonNull(position, "position");
        Objects.requireNonNull(next, "next");
        SubstrateState previous = states.put(position, next);
        setRetention(position, RetentionClass.LIVE);
        record(previous == null ? MutationType.CREATED : MutationType.UPDATED,
            position, RetentionClass.LIVE, true, cause);
        return previous;
    }

    /**
     * Install a state reconstructed from persisted NBT. The chunk is normally unloaded at load
     * time, so the resulting retention class is {@link RetentionClass#DORMANT}.
     */
    public SubstrateState restore(ChunkPos position, SubstrateState restored, String cause) {
        Objects.requireNonNull(position, "position");
        Objects.requireNonNull(restored, "restored");
        SubstrateState previous = states.put(position, restored);
        setRetention(position, RetentionClass.DORMANT);
        record(MutationType.RESTORED, position, RetentionClass.DORMANT, true, cause);
        return previous;
    }

    /**
     * Remove a state and its retention/version bookkeeping.
     *
     * @return the removed state, or {@code null} when nothing was present
     */
    public SubstrateState remove(ChunkPos position, String cause) {
        Objects.requireNonNull(position, "position");
        SubstrateState removed = states.remove(position);
        if (removed == null) {
            return null;
        }
        setRetention(position, null);
        versionByPosition.remove(position);
        record(MutationType.REMOVED, position, null, false, cause);
        return removed;
    }

    /**
     * Mark the chunk loaded. Emits an event only when a retained state exists.
     *
     * @return {@code true} when a state was present and marked live
     */
    public boolean markLoaded(ChunkPos position, String cause) {
        Objects.requireNonNull(position, "position");
        if (!states.containsKey(position)) {
            return false;
        }
        if (retention.get(position) == RetentionClass.LIVE) {
            return true; // duplicate load notification: already observable as live
        }
        setRetention(position, RetentionClass.LIVE);
        record(MutationType.LOADED, position, RetentionClass.LIVE, true, cause);
        return true;
    }

    /**
     * Mark the chunk unloaded while retaining its state. Emits an event only when a state exists.
     *
     * @return {@code true} when a state was present and marked dormant
     */
    public boolean markUnloaded(ChunkPos position, String cause) {
        Objects.requireNonNull(position, "position");
        if (!states.containsKey(position)) {
            return false;
        }
        if (retention.get(position) == RetentionClass.DORMANT) {
            return true; // duplicate unload notification: already dormant
        }
        setRetention(position, RetentionClass.DORMANT);
        record(MutationType.UNLOADED, position, RetentionClass.DORMANT, true, cause);
        return true;
    }

    /**
     * Record an in-place mutation of an already stored state (for example the integration step's
     * field update). The retention class is unchanged.
     */
    public void recordInPlaceMutation(ChunkPos position, String cause) {
        Objects.requireNonNull(position, "position");
        if (!states.containsKey(position)) {
            return;
        }
        record(MutationType.UPDATED, position, retention.get(position), true, cause);
    }

    // ---- Internals ----

    private void setRetention(ChunkPos position, RetentionClass next) {
        RetentionClass previous = retention.remove(position);
        if (previous != null) {
            retentionCounts.merge(previous, -1, Integer::sum);
        }
        if (next != null) {
            retention.put(position, next);
            retentionCounts.merge(next, 1, Integer::sum);
        }
    }

    private void record(MutationType type, ChunkPos position, RetentionClass retentionClass,
                        boolean statePresent, String cause) {
        version++;
        versionByPosition.put(position, version);
        MutationEvent event = new MutationEvent(type, position, version, retentionClass,
            statePresent, cause == null ? "" : cause);
        for (Observer observer : observers) {
            try {
                observer.onMutation(event);
            } catch (RuntimeException ignored) {
                // Observability must never abort the authoritative mutation.
            }
        }
    }
}
