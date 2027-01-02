package com.utdmod.marl.comm;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Versioned skeleton contribution ledger attached to {@code ChunkTensionData}.
 *
 * <p>Working entries are mutated only on the server thread through the authoritative
 * {@code SubstrateEventSink}. Published entries are an immutable snapshot replaced
 * atomically with each completed substrate epoch. Consumers must read only the
 * published snapshot.
 */
public final class SkeletonContributionLedger {
    public static final int MAX_ENTRIES = 4096;
    private static final double MIN_RETAINED_MAGNITUDE = 0.01;

    private final Map<Long, SkeletonContribution> working = new LinkedHashMap<>();
    private volatile Map<Long, SkeletonContribution> published = Map.of();
    private long nextLedgerId = 1L;
    private long expiredCount;
    private long publishedEpoch = 0L;

    public synchronized long allocateId() {
        return nextLedgerId++;
    }

    /** Accept a processed entry into the working ledger. */
    public synchronized SkeletonContribution accept(SkeletonContributionPayload payload,
                                                    long tick) {
        if (payload == null) return null;
        if (working.size() >= MAX_ENTRIES) {
            // Bound memory by dropping the oldest working entry deterministically.
            long oldest = Long.MAX_VALUE;
            for (SkeletonContribution entry : working.values()) {
                oldest = Math.min(oldest, entry.ledgerId());
            }
            working.remove(oldest);
        }
        long id = allocateId();
        SkeletonContribution entry = new SkeletonContribution(
            id, id, payload.contributorId(), payload.contributorType(), payload.kind(),
            payload.originChunk(), payload.originChunk(), payload.createdTick(), 0L,
            payload.magnitude(), SkeletonContributionStatus.PROCESSED, 0L,
            payload.expiresAtTick(), payload.receiverId(), 0);
        working.put(id, entry);
        return entry;
    }

    /**
     * Integration-cadence lifecycle step: expire stale entries, decay magnitude, and
     * propagate unpropagated entries to loaded cardinal neighbour chunks.
     */
    public synchronized void advance(long tick, double decayFactor, boolean propagationEnabled,
                                     int maxHops, double propagationDecay,
                                     java.util.function.BiPredicate<Integer, Integer> isChunkLoaded) {
        advance(tick, decayFactor, propagationEnabled, maxHops, propagationDecay,
            isChunkLoaded, null);
    }

    public synchronized void advance(long tick, double decayFactor, boolean propagationEnabled,
                                     int maxHops, double propagationDecay,
                                     java.util.function.BiPredicate<Integer, Integer> isChunkLoaded,
                                     java.util.function.Predicate<ChunkPos> includeChunk) {
        List<SkeletonContribution> snapshot = new ArrayList<>(working.values());
        List<SkeletonContribution> additions = new ArrayList<>();
        List<Long> removals = new ArrayList<>();
        for (SkeletonContribution entry : snapshot) {
            if (includeChunk != null && !includeChunk.test(entry.chunk())) continue;
            if (entry.isStale(tick)) {
                removals.add(entry.ledgerId());
                expiredCount++;
                continue;
            }
            double decayed = entry.magnitude() * decayFactor;
            SkeletonContribution updated = entry.withMagnitude(decayed);
            if (decayed < MIN_RETAINED_MAGNITUDE) {
                removals.add(entry.ledgerId());
                expiredCount++;
                continue;
            }
            if (propagationEnabled && entry.hop() < maxHops && entry.propagatedTick() == 0L
                && isChunkLoaded != null) {
                updated = updated.withPropagatedTick(tick);
                int[][] offsets = {{0, -1}, {0, 1}, {-1, 0}, {1, 0}};
                for (int[] off : offsets) {
                    int nx = entry.chunk().x + off[0];
                    int nz = entry.chunk().z + off[1];
                    if (!isChunkLoaded.test(nx, nz)) continue;
                    ChunkPos neighbor = new ChunkPos(nx, nz);
                    if (includeChunk != null && !includeChunk.test(neighbor)) continue;
                    if (neighbor.equals(entry.originChunk())) continue;
                    if (neighbor.equals(entry.chunk())) continue;
                    if (hasCoverage(snapshot, additions, entry.originId(), neighbor)) continue;
                    long id = allocateId();
                    double propagatedMagnitude = Math.max(MIN_RETAINED_MAGNITUDE,
                        updated.magnitude() * propagationDecay);
                    additions.add(new SkeletonContribution(
                        id, entry.originId(), entry.contributorId(), entry.contributorType(),
                        entry.kind(), entry.originChunk(), neighbor, entry.createdTick(), 0L,
                        propagatedMagnitude, SkeletonContributionStatus.PROCESSED, 0L,
                        entry.expiresAtTick(), entry.receiverId(), entry.hop() + 1));
                }
            }
            working.put(entry.ledgerId(), updated);
        }
        for (Long id : removals) working.remove(id);
        for (SkeletonContribution addition : additions) {
            if (working.size() >= MAX_ENTRIES) break;
            working.put(addition.ledgerId(), addition);
        }
    }

    private static boolean hasCoverage(List<SkeletonContribution> snapshot,
                                       List<SkeletonContribution> additions,
                                       long originId, ChunkPos chunk) {
        for (SkeletonContribution e : snapshot) {
            if (e.originId() == originId && e.chunk().equals(chunk)) return true;
        }
        for (SkeletonContribution e : additions) {
            if (e.originId() == originId && e.chunk().equals(chunk)) return true;
        }
        return false;
    }

    /**
     * Atomically publish the current working ledger for a completed substrate epoch.
     * Working entries are marked PUBLISHED with the epoch id; the published map is
     * immutable and includes only non-expired entries.
     */
    public synchronized Map<Long, SkeletonContribution> publish(long epochId, long tick) {
        Map<Long, SkeletonContribution> snapshot = new LinkedHashMap<>();
        List<Long> expired = new ArrayList<>();
        for (Map.Entry<Long, SkeletonContribution> e : working.entrySet()) {
            SkeletonContribution entry = e.getValue();
            if (entry.isStale(tick)
                || entry.magnitude() < MIN_RETAINED_MAGNITUDE) {
                expired.add(e.getKey());
                expiredCount++;
                continue;
            }
            SkeletonContribution pub = entry.withPublished(epochId);
            e.setValue(pub);
            snapshot.put(pub.ledgerId(), pub);
        }
        for (Long id : expired) working.remove(id);
        this.published = Collections.unmodifiableMap(snapshot);
        this.publishedEpoch = epochId;
        return this.published;
    }

    /** Restore a persisted working entry during NBT load. */
    public synchronized void acceptRestored(SkeletonContribution entry) {
        if (entry == null || entry.contributorId() == null || entry.kind() == null) return;
        if (entry.ledgerId() < 1L) return;
        working.put(entry.ledgerId(), entry);
        nextLedgerId = Math.max(nextLedgerId, entry.ledgerId() + 1L);
    }

    public synchronized List<SkeletonContribution> workingEntries() {
        return Collections.unmodifiableList(new ArrayList<>(working.values()));
    }

    public List<SkeletonContribution> publishedEntries() {
        return new ArrayList<>(published.values());
    }

    public List<SkeletonContribution> publishedForChunk(ChunkPos chunk) {
        if (chunk == null) return List.of();
        List<SkeletonContribution> out = new ArrayList<>();
        for (SkeletonContribution entry : published.values()) {
            if (chunk.equals(entry.chunk())) out.add(entry);
        }
        return out;
    }

    public List<SkeletonContribution> workingForChunk(ChunkPos chunk) {
        if (chunk == null) return List.of();
        synchronized (this) {
            List<SkeletonContribution> out = new ArrayList<>();
            for (SkeletonContribution entry : working.values()) {
                if (chunk.equals(entry.chunk())) out.add(entry);
            }
            return out;
        }
    }

    public long publishedEpoch() { return publishedEpoch; }

    public synchronized long expiredCount() { return expiredCount; }

    public synchronized int workingSize() { return working.size(); }

    public int publishedSize() { return published.size(); }

    public synchronized void clear() {
        working.clear();
        published = Map.of();
        expiredCount = 0L;
        publishedEpoch = 0L;
        nextLedgerId = 1L;
    }

    // ---- Persistence (optional extension; older records simply have no entries) ----

    public synchronized NbtCompound toNbt() {
        NbtList list = new NbtList();
        for (SkeletonContribution entry : working.values()) {
            NbtCompound c = new NbtCompound();
            c.putLong("ledgerId", entry.ledgerId());
            c.putLong("originId", entry.originId());
            c.putString("contributorId", entry.contributorId().toString());
            c.putString("contributorType", entry.contributorType());
            c.putString("kind", entry.kind().name());
            c.putInt("originX", entry.originChunk().x);
            c.putInt("originZ", entry.originChunk().z);
            c.putInt("chunkX", entry.chunk().x);
            c.putInt("chunkZ", entry.chunk().z);
            c.putLong("createdTick", entry.createdTick());
            c.putLong("propagatedTick", entry.propagatedTick());
            c.putDouble("magnitude", entry.magnitude());
            c.putString("status", entry.status().name());
            c.putLong("epochId", entry.epochId());
            c.putLong("expiresAtTick", entry.expiresAtTick());
            if (entry.receiverId() != null) {
                c.putString("receiverId", entry.receiverId().toString());
            }
            c.putInt("hop", entry.hop());
            list.add(c);
        }
        NbtCompound nbt = new NbtCompound();
        nbt.putLong("nextLedgerId", nextLedgerId);
        nbt.putLong("expiredCount", expiredCount);
        nbt.putLong("publishedEpoch", publishedEpoch);
        nbt.put("entries", list);
        return nbt;
    }

    public static SkeletonContributionLedger fromNbt(NbtCompound nbt) {
        SkeletonContributionLedger ledger = new SkeletonContributionLedger();
        if (nbt == null) return ledger;
        long maxId = 0L;
        NbtList list = nbt.getList("entries", 10);
        for (int i = 0; i < list.size(); i++) {
            NbtCompound c = list.getCompound(i);
            try {
                UUID contributor = UUID.fromString(c.getString("contributorId"));
                UUID receiver = c.contains("receiverId")
                    ? UUID.fromString(c.getString("receiverId")) : null;
                ContributionKind kind = ContributionKind.valueOf(c.getString("kind"));
                SkeletonContributionStatus status =
                    SkeletonContributionStatus.valueOf(c.getString("status"));
                SkeletonContribution entry = new SkeletonContribution(
                    c.getLong("ledgerId"), c.getLong("originId"), contributor,
                    c.getString("contributorType"), kind,
                    new ChunkPos(c.getInt("originX"), c.getInt("originZ")),
                    new ChunkPos(c.getInt("chunkX"), c.getInt("chunkZ")),
                    c.getLong("createdTick"), c.getLong("propagatedTick"),
                    c.getDouble("magnitude"), status, c.getLong("epochId"),
                    c.getLong("expiresAtTick"), receiver, c.getInt("hop"));
                if (!Double.isFinite(entry.magnitude()) || entry.magnitude() <= 0.0) continue;
                ledger.working.put(entry.ledgerId(), entry);
                maxId = Math.max(maxId, entry.ledgerId());
            } catch (RuntimeException ignored) {
                // Skip malformed extension entries without disturbing core substrate records.
            }
        }
        ledger.nextLedgerId = Math.max(1L, Math.max(maxId + 1L, nbt.getLong("nextLedgerId")));
        ledger.expiredCount = Math.max(0L, nbt.getLong("expiredCount"));
        ledger.publishedEpoch = Math.max(0L, nbt.getLong("publishedEpoch"));
        return ledger;
    }
}
