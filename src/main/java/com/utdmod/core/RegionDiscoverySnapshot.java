package com.utdmod.core;

import com.utdmod.tension.ChunkTensionData;
import net.minecraft.registry.RegistryKey;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * Frozen inputs for one region-connectivity build (Phase A3).
 *
 * <p>The synchronous region builder used to read live substrate samples, chunk classification,
 * storm flags and predecessor identity while it walked the chunk graph. That made the build
 * impossible to slice: every step depended on state that could change underneath it. This
 * snapshot copies exactly the values the builder consumed, once, at build start. The resumable
 * {@link RegionDiscoveryJob} then works only from this immutable input.
 *
 * <p>The captured values are deliberately the same ones the old builder observed:
 * <ul>
 *   <li>active chunks are loaded chunks whose derived tension exceeds
 *       {@code CHUNK_REGION_FORMATION_THRESHOLD};</li>
 *   <li>{@link ChunkSample} holds the derived tension already used as the BFS key, plus the
 *       field depth/memory/activation samples and the chunk classification/storm flags;</li>
 *   <li>{@code seeds} is the canonical seed order (x ascending, then z ascending), because the
 *       old builder sorted seeds so split inheritance is deterministic;</li>
 *   <li>worlds are ordered by registry-key string, matching the old identity allocation order;</li>
 *   <li>{@code predecessors} is a copy of the previously published chunk-to-region map and
 *       {@code nextIdentityId} is the allocator value at capture time.</li>
 * </ul>
 *
 * <p><strong>Threading:</strong> capture and consume on the server thread. All accessors return
 * unmodifiable views; no method mutates the snapshot.
 */
public final class RegionDiscoverySnapshot {

    /** Immutable per-chunk sample. Values are read-only primitives. */
    public record ChunkSample(
        double tension,
        double fieldDepth,
        double memory,
        double activation,
        ChunkTensionData.ChunkState state,
        boolean stormActive) {

        public ChunkSample {
            Objects.requireNonNull(state, "state");
        }
    }

    /**
     * One world's frozen active-chunk set.
     *
     * <p>The constructor copies and canonicalises the input: the active map is defensively
     * copied, and {@code seeds} is derived by x-then-z ordering rather than trusting map
     * iteration order.
     */
    public record WorldSnapshot(
        RegistryKey<World> worldKey,
        Map<ChunkPos, ChunkSample> activeChunks,
        List<ChunkPos> seeds) {

        public WorldSnapshot {
            Objects.requireNonNull(worldKey, "worldKey");
            Objects.requireNonNull(activeChunks, "activeChunks");
            Map<ChunkPos, ChunkSample> copy = new HashMap<>(activeChunks);
            List<ChunkPos> ordered = new ArrayList<>(copy.keySet());
            ordered.sort(Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z));
            activeChunks = Collections.unmodifiableMap(copy);
            seeds = Collections.unmodifiableList(ordered);
        }

        /** Convenience factory that derives the canonical seed order itself. */
        public static WorldSnapshot of(RegistryKey<World> worldKey,
                                       Map<ChunkPos, ChunkSample> activeChunks) {
            return new WorldSnapshot(worldKey, activeChunks, List.of());
        }
    }

    private final long tick;
    private final List<WorldSnapshot> worlds;
    private final Map<RegionManager.ChunkKey, Region> predecessors;
    private final int nextIdentityId;

    /**
     * @param tick           server tick at capture
     * @param worlds         per-world active-chunk snapshots (canonicalised here by registry-key
     *                       string order)
     * @param predecessors   previously published chunk-to-region map (defensively copied)
     * @param nextIdentityId allocator value before any identity is assigned
     */
    public RegionDiscoverySnapshot(long tick, List<WorldSnapshot> worlds,
                                   Map<RegionManager.ChunkKey, Region> predecessors,
                                   int nextIdentityId) {
        Objects.requireNonNull(worlds, "worlds");
        Objects.requireNonNull(predecessors, "predecessors");
        List<WorldSnapshot> ordered = new ArrayList<>(worlds);
        ordered.sort(Comparator.comparing(w -> w.worldKey().getValue().toString()));
        this.tick = tick;
        this.worlds = Collections.unmodifiableList(ordered);
        this.predecessors = Collections.unmodifiableMap(new HashMap<>(predecessors));
        this.nextIdentityId = nextIdentityId;
    }

    public long tick() {
        return tick;
    }

    /** Frozen worlds in canonical build order. */
    public List<WorldSnapshot> worlds() {
        return worlds;
    }

    /** Unmodifiable predecessor lookup; keys include the world. */
    public Map<RegionManager.ChunkKey, Region> predecessors() {
        return predecessors;
    }

    /** Allocator value at capture; the job advances it only on commit. */
    public int nextIdentityId() {
        return nextIdentityId;
    }

    /** Total active chunks across all worlds. */
    public int activeChunkCount() {
        int total = 0;
        for (WorldSnapshot world : worlds) {
            total += world.activeChunks().size();
        }
        return total;
    }
}
