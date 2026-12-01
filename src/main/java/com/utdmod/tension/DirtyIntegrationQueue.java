package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * Change-driven candidate set for substrate integration, fed by the Phase A1 mutation boundary.
 *
 * <p>Every boundary event (create, update, restore, remove, load, unload) marks the position
 * dirty. Repeated changes coalesce into one entry that keeps the first and latest version and the
 * set of mutation types observed since the last drain. Draining returns positions in
 * first-dirty order and clears the queue.
 *
 * <p>The queue is <strong>observability and design</strong> in Phase A2. Production integration
 * still consumes the full loaded candidate list, because restricting it to dirty positions would
 * change numerical semantics (a retained neighbour participates in spatial stencils, transport
 * and the regional baseline even when it did not change this tick). A bounded dirty-only
 * integration mode requires differential evidence and is a later phase.
 *
 * <p>Storage is one compact entry per dirty position, so the queue's population is bounded by the
 * number of distinct substrate positions rather than by event history.
 *
 * <p>Threading: server thread only.
 */
public final class DirtyIntegrationQueue implements SubstrateMutationBoundary.Observer {

    /** Immutable view of one coalesced dirty position. */
    public record DirtyEntry(ChunkPos position, long firstVersion, long latestVersion,
                             Set<SubstrateMutationBoundary.MutationType> types) {}

    /** Mutable accumulator; one instance per dirty position. */
    private static final class Dirty {
        private long firstVersion;
        private long latestVersion;
        private int typeMask;
    }

    private static final SubstrateMutationBoundary.MutationType[] TYPES =
        SubstrateMutationBoundary.MutationType.values();

    private final Map<ChunkPos, Dirty> dirty = new LinkedHashMap<>();
    private final Runnable detachHandle;
    private long observedEvents;

    /** Unattached queue, useful for isolated tests. */
    public DirtyIntegrationQueue() {
        this.detachHandle = null;
    }

    /** Create a queue and subscribe it to {@code boundary}. */
    public DirtyIntegrationQueue(SubstrateMutationBoundary boundary) {
        Objects.requireNonNull(boundary, "boundary");
        this.detachHandle = boundary.addObserver(this);
    }

    /** Stop receiving events when this queue was constructed with a boundary. */
    public void detach() {
        if (detachHandle != null) {
            detachHandle.run();
        }
    }

    @Override
    public void onMutation(SubstrateMutationBoundary.MutationEvent event) {
        observedEvents++;
        ChunkPos pos = event.position();
        Dirty entry = dirty.get(pos);
        if (entry == null) {
            entry = new Dirty();
            entry.firstVersion = event.version();
            dirty.put(pos, entry);
        }
        entry.latestVersion = event.version();
        entry.typeMask |= 1 << event.type().ordinal();
    }

    public boolean contains(ChunkPos position) {
        return dirty.containsKey(position);
    }

    public int size() {
        return dirty.size();
    }

    public boolean isEmpty() {
        return dirty.isEmpty();
    }

    /** Total number of boundary events observed, including coalesced repeats. */
    public long observedEvents() {
        return observedEvents;
    }

    /** Dirty positions in first-dirty order. Immutable snapshot. */
    public Set<ChunkPos> positions() {
        return Collections.unmodifiableSet(new LinkedHashSet<>(dirty.keySet()));
    }

    /** Immutable entry snapshot in first-dirty order. */
    public List<DirtyEntry> entries() {
        List<DirtyEntry> out = new ArrayList<>(dirty.size());
        for (Map.Entry<ChunkPos, Dirty> mapEntry : dirty.entrySet()) {
            Dirty entry = mapEntry.getValue();
            EnumSet<SubstrateMutationBoundary.MutationType> types =
                EnumSet.noneOf(SubstrateMutationBoundary.MutationType.class);
            for (SubstrateMutationBoundary.MutationType type : TYPES) {
                if ((entry.typeMask & (1 << type.ordinal())) != 0) {
                    types.add(type);
                }
            }
            out.add(new DirtyEntry(mapEntry.getKey(), entry.firstVersion,
                entry.latestVersion, Collections.unmodifiableSet(types)));
        }
        return Collections.unmodifiableList(out);
    }

    /** Return the dirty positions in first-dirty order and clear the queue. */
    public List<ChunkPos> drain() {
        List<ChunkPos> out = new ArrayList<>(dirty.keySet());
        clear();
        return out;
    }

    /** Drop one position without draining the rest. */
    public void remove(ChunkPos position) {
        dirty.remove(position);
    }

    public void clear() {
        dirty.clear();
    }
}
