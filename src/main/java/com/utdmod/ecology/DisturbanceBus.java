package com.utdmod.ecology;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtList;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.function.Consumer;

/**
 * Durable, dimension-aware disturbance packet bus.
 *
 * <p>This is the production form of the contract in
 * {@code analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/FINAL_DESIGN_DECISIONS.md} §3.
 * It is intentionally a plain in-memory object: the caller owns the atomic persistence boundary.
 * {@link com.utdmod.core.RegionPersistentState} embeds one instance in the single
 * {@code utd_region_state.dat} compound so that packet creation, the pending queue, the two
 * consumer acknowledgements and both consumer ecosystems are committed by one atomic save.
 *
 * <h2>Identity</h2>
 * <p>A packet is identified by {@code (world, chunkX, chunkZ, sequence)}. The sequence is monotonic
 * per dimension-and-chunk pair, starts at {@link #FIRST_SEQUENCE}, and is never reused. Timestamps,
 * event type and energy are metadata, never identity.
 *
 * <h2>Independent consumers</h2>
 * <p>{@code regionalThrough} and {@code localThrough} are independent contiguous high-water marks.
 * A packet is applied only when its sequence range is beyond that consumer's own mark. A packet is
 * retired only after both marks have passed it.
 *
 * <h2>Energy</h2>
 * <p>{@link #acceptedEnergy} is the energy offered to the bus, {@link #appliedEnergy} is the energy
 * actually delivered to each consumer, and {@link #lostEnergy} is every explicit discard (per-step
 * excess, queue overflow, corrupt record). For each consumer:
 *
 * <pre>
 * accepted = notYetAppliedPending + applied + lost
 * </pre>
 *
 * <p>{@link #energyInvariantMismatch()} checks exactly that identity. Nothing is silently clamped:
 * an event above {@link DisturbanceInterpreter#MAX_PER_STEP} is accepted in full, the carried
 * portion is bounded, and the excess is recorded as loss.
 *
 * <p>Compaction merges only a contiguous run of packets that neither consumer has applied and that
 * share the same event type and regional-counter disposition. That merge preserves total energy and
 * event multiplicity for both consumers. When a merge is impossible and the per-chunk cap is
 * exceeded, the oldest packet is dropped explicitly: its not-yet-applied energy is moved to
 * {@link #lostEnergy}, the responsible acknowledgement is advanced past it, and the drop is counted.
 * Nothing is silently discarded and a packet that one consumer already applied is never re-charged.
 */
public final class DisturbanceBus {

    /** Bus schema version, independent of the host persistent-state schema. */
    public static final int SCHEMA_VERSION = 1;
    /** First sequence assigned to a chunk. Zero is reserved for "no acknowledgement yet". */
    public static final long FIRST_SEQUENCE = 1L;
    /** Highest usable sequence. The next accept after this is rejected instead of wrapping. */
    public static final long MAX_SEQUENCE = Long.MAX_VALUE - 1L;
    /** Default bound on distinct chunks with a pending queue. */
    public static final int MAX_PENDING_CHUNKS = 4096;
    /** Default bound on pending packets per chunk. */
    public static final int MAX_PACKETS_PER_CHUNK = 64;
    /** Bound on packets handled by a single replay/drain call, so one call cannot block a tick. */
    public static final int MAX_DRAIN_PER_CALL = 256;
    /** Bound on the number of logical events a single aggregate packet may represent. */
    public static final int MAX_AGGREGATE_EVENTS = 4096;

    private static final String KEY_SCHEMA = "schemaVersion";
    private static final String KEY_NEXT = "nextSequence";
    private static final String KEY_ACKS = "acks";
    private static final String KEY_PENDING = "pending";
    private static final String KEY_ACCEPTED = "accepted";
    private static final String KEY_APPLIED = "applied";
    private static final String KEY_RETIRED = "retired";
    private static final String KEY_LOST = "lostEnergy";
    private static final String KEY_REJECTED = "rejected";
    private static final String KEY_DUPLICATES = "duplicates";
    private static final String KEY_OVERFLOW = "overflowDropped";
    private static final String KEY_CORRUPT = "corruptDropped";
    private static final String KEY_RETIRED_PACKETS = "retiredPackets";
    private static final String KEY_CLAMPED = "clampedExcess";

    // ---------------------------------------------------------------------------------------------
    // Value types
    // ---------------------------------------------------------------------------------------------

    /** Stable dimension-and-chunk key. Ordered so serialization and tests are deterministic. */
    public record Key(String world, int x, int z) implements Comparable<Key> {
        public Key {
            if (world == null || world.isBlank()) {
                throw new IllegalArgumentException("world key must not be blank");
            }
        }

        public static Key of(net.minecraft.registry.RegistryKey<net.minecraft.world.World> world,
                             net.minecraft.util.math.ChunkPos pos) {
            if (world == null || pos == null) {
                throw new IllegalArgumentException("world and chunk must not be null");
            }
            return new Key(world.getValue().toString(), pos.x, pos.z);
        }

        @Override
        public int compareTo(Key other) {
            int byWorld = world.compareTo(other.world);
            if (byWorld != 0) return byWorld;
            int byX = Integer.compare(x, other.x);
            if (byX != 0) return byX;
            return Integer.compare(z, other.z);
        }
    }

    /**
     * One disturbance packet.
     *
     * <p>{@code sequenceStart..sequenceEnd} is the inclusive sequence range represented. A single
     * event has start == end and {@code count == 1}. A compacted run keeps its original boundaries,
     * its total event count, and the per-event average energy; the total energy
     * {@code energy * count} is exactly the energy of the original run.
     */
    public record Packet(Key key,
                         long sequenceStart,
                         long sequenceEnd,
                         long worldTick,
                         String typeLabel,
                         double energy,
                         long count,
                         boolean regionalCounter) {

        public Packet {
            if (key == null || sequenceStart < FIRST_SEQUENCE || sequenceEnd < sequenceStart
                || count < 1 || count > MAX_AGGREGATE_EVENTS
                || !Double.isFinite(energy) || energy < 0.0) {
                throw new IllegalArgumentException("invalid packet");
            }
        }

        public DisturbanceInterpreter.EventType type() {
            return typeLabel == null || typeLabel.isEmpty() ? null : parseType(typeLabel);
        }

        public double totalEnergy() {
            return energy * (double) count;
        }

        public boolean isAggregate() {
            return count > 1 || sequenceStart != sequenceEnd;
        }
    }

    /** Independent contiguous acknowledgements for one chunk. Zero means "nothing applied". */
    public record Ack(long regionalThrough, long localThrough) {
        public static final Ack NONE = new Ack(0L, 0L);
    }

    /** Mutable per-key energy ledger. */
    public static final class Energy {
        public double regional;
        public double local;

        public Energy() {}

        public Energy(double regional, double local) {
            this.regional = regional;
            this.local = local;
        }

        public void add(double regionalDelta, double localDelta) {
            this.regional += regionalDelta;
            this.local += localDelta;
        }

        public Energy copy() {
            return new Energy(regional, local);
        }
    }

    // ---------------------------------------------------------------------------------------------
    // State
    // ---------------------------------------------------------------------------------------------

    private int schemaVersion = SCHEMA_VERSION;
    private final Map<Key, Long> nextSequence = new LinkedHashMap<>();
    private final Map<Key, Ack> acks = new LinkedHashMap<>();
    private final Map<Key, ArrayDeque<Packet>> pending = new LinkedHashMap<>();
    private final Map<Key, Energy> acceptedEnergy = new HashMap<>();
    private final Map<Key, Energy> appliedEnergy = new HashMap<>();
    private final Map<Key, Energy> retiredEnergy = new HashMap<>();
    private final Energy lostEnergy = new Energy();
    private long rejected;
    private long duplicates;
    private long overflowDropped;
    private long corruptDropped;
    private long retiredPackets;
    private long clampedExcess;

    public int schemaVersion() {
        return schemaVersion;
    }

    public long rejectedCount() {
        return rejected;
    }

    public long duplicateCount() {
        return duplicates;
    }

    public long overflowDroppedCount() {
        return overflowDropped;
    }

    public long corruptDroppedCount() {
        return corruptDropped;
    }

    public long retiredPacketCount() {
        return retiredPackets;
    }

    public long clampedExcessCount() {
        return clampedExcess;
    }

    public Energy lostEnergy() {
        return lostEnergy.copy();
    }

    public Energy acceptedEnergy(Key key) {
        return copyOf(acceptedEnergy, key);
    }

    /** Energy actually delivered to each consumer for {@code key}. */
    public Energy appliedEnergy(Key key) {
        return copyOf(appliedEnergy, key);
    }

    /** Energy of packets for {@code key} that have been retired by both consumers (audit). */
    public Energy retiredEnergy(Key key) {
        return copyOf(retiredEnergy, key);
    }

    private static Energy copyOf(Map<Key, Energy> source, Key key) {
        Energy energy = source.get(key);
        return energy == null ? new Energy() : energy.copy();
    }

    public long nextSequence(Key key) {
        return nextSequence.getOrDefault(key, FIRST_SEQUENCE);
    }

    public Ack ack(Key key) {
        return acks.getOrDefault(key, Ack.NONE);
    }

    public boolean hasPending(Key key) {
        ArrayDeque<Packet> queue = pending.get(key);
        return queue != null && !queue.isEmpty();
    }

    /** Deterministic snapshot of every chunk key that currently owns at least one packet. */
    public Set<Key> pendingKeys() {
        List<Key> keys = new ArrayList<>();
        for (Map.Entry<Key, ArrayDeque<Packet>> entry : pending.entrySet()) {
            if (entry.getValue() != null && !entry.getValue().isEmpty()) {
                keys.add(entry.getKey());
            }
        }
        Collections.sort(keys);
        return new java.util.LinkedHashSet<>(keys);
    }

    /** Deterministic copy of the pending queue for one chunk, ascending by sequence. */
    public List<Packet> pending(Key key) {
        ArrayDeque<Packet> queue = pending.get(key);
        if (queue == null || queue.isEmpty()) {
            return List.of();
        }
        List<Packet> copy = new ArrayList<>(queue);
        copy.sort(Comparator.comparingLong(Packet::sequenceStart));
        return copy;
    }

    public int pendingCount(Key key) {
        ArrayDeque<Packet> queue = pending.get(key);
        return queue == null ? 0 : queue.size();
    }

    public int pendingChunkCount() {
        int count = 0;
        for (ArrayDeque<Packet> queue : pending.values()) {
            if (queue != null && !queue.isEmpty()) count++;
        }
        return count;
    }

    /** Energy still waiting for the named consumer, excluding packets it has already applied. */
    public double pendingEnergy(Key key, boolean regional) {
        Ack ack = ack(key);
        long through = regional ? ack.regionalThrough() : ack.localThrough();
        double total = 0.0;
        for (Packet packet : pending(key)) {
            if (packet.sequenceEnd() <= through) continue;
            if (regional && !packet.regionalCounter()) continue;
            total += packet.totalEnergy();
        }
        return total;
    }

    // ---------------------------------------------------------------------------------------------
    // Accept
    // ---------------------------------------------------------------------------------------------

    /**
     * Accept one physical disturbance event into the bus.
     *
     * <p>Invalid input (null key, non-finite or negative energy) is rejected and counted; it does
     * not create a packet. Energy above {@link DisturbanceInterpreter#MAX_PER_STEP} is accepted in
     * full for the ledger, the carried portion is bounded, and the excess is recorded as explicit
     * loss. Sequence exhaustion is rejected explicitly; it never wraps or reuses a sequence.
     *
     * @return the accepted packet, or {@code null} when the event was rejected
     */
    public Packet accept(Key key, long worldTick, DisturbanceInterpreter.EventType type,
                         double energy, boolean regionalCounter) {
        if (key == null || !Double.isFinite(energy) || energy < 0.0) {
            rejected++;
            return null;
        }
        long sequence = nextSequence.getOrDefault(key, FIRST_SEQUENCE);
        if (sequence > MAX_SEQUENCE) {
            rejected++;
            return null;
        }
        // Defensive duplicate check: a sequence already represented in the queue is never accepted
        // twice. This protects a merge/split or a manual replay from fabricating a duplicate.
        if (containsSequence(key, sequence)) {
            duplicates++;
            return null;
        }
        nextSequence.put(key, sequence + 1L);

        // The full offered energy enters the ledger. Only the bounded per-event portion is carried.
        double carried = energy;
        if (carried > DisturbanceInterpreter.MAX_PER_STEP) {
            double excess = carried - DisturbanceInterpreter.MAX_PER_STEP;
            carried = DisturbanceInterpreter.MAX_PER_STEP;
            lostEnergy.add(regionalCounter ? excess : 0.0, excess);
            clampedExcess++;
        }
        acceptedEnergy.computeIfAbsent(key, ignored -> new Energy())
            .add(regionalCounter ? energy : 0.0, energy);

        Packet packet = new Packet(key, sequence, sequence, worldTick,
            type == null ? "" : type.label(), carried, 1L, regionalCounter);
        ensureChunkCapacity(key);
        pending.computeIfAbsent(key, ignored -> new ArrayDeque<>()).addLast(packet);
        compact(key);
        return packet;
    }

    private boolean containsSequence(Key key, long sequence) {
        ArrayDeque<Packet> queue = pending.get(key);
        if (queue == null) return false;
        for (Packet packet : queue) {
            if (sequence >= packet.sequenceStart() && sequence <= packet.sequenceEnd()) {
                return true;
            }
        }
        return false;
    }

    // ---------------------------------------------------------------------------------------------
    // Consumer application
    // ---------------------------------------------------------------------------------------------

    /**
     * Apply every packet for {@code key} the regional consumer has not yet acknowledged.
     *
     * <p>The applier is called only for packets that carry a regional counter. Packets without one
     * still advance the regional mark, because that consumer is not responsible for them and the
     * packet must be retirable once the local consumer has applied it. The mark advances only after
     * the applier returns, so a thrown applier leaves the packet unacknowledged and replayable.
     *
     * @return number of packets handled (applied or explicitly skipped as not regional)
     */
    public int applyRegional(Key key, Consumer<Packet> applier) {
        return apply(key, true, applier);
    }

    /**
     * Apply every packet for {@code key} the local consumer has not yet acknowledged. The applier is
     * called once per packet; an aggregate packet carries its full multiplicity in
     * {@link Packet#count()} and the applier must replay that many unit events.
     *
     * @return number of packets applied
     */
    public int applyLocal(Key key, Consumer<Packet> applier) {
        return apply(key, false, applier);
    }

    private int apply(Key key, boolean regional, Consumer<Packet> applier) {
        List<Packet> packets = pending(key);
        if (packets.isEmpty()) {
            return 0;
        }
        Ack current = ack(key);
        long regionalThrough = current.regionalThrough();
        long localThrough = current.localThrough();
        int handled = 0;
        for (Packet packet : packets) {
            long through = regional ? regionalThrough : localThrough;
            if (packet.sequenceEnd() <= through) {
                continue;
            }
            boolean responsible = regional ? packet.regionalCounter() : true;
            if (responsible) {
                if (applier == null) {
                    // No regional consumer is available (for example, the chunk has no region yet).
                    // Stop at the first responsible packet: the acknowledgement must stay behind it
                    // so the packet is replayed once the consumer becomes available.
                    break;
                }
                // If this throws, the acknowledgement below is not reached and the packet is
                // replayed from the last successful boundary on the next call.
                applier.accept(packet);
                appliedEnergy.computeIfAbsent(key, ignored -> new Energy())
                    .add(regional ? packet.totalEnergy() : 0.0,
                        regional ? 0.0 : packet.totalEnergy());
            }
            if (regional) {
                regionalThrough = packet.sequenceEnd();
            } else {
                localThrough = packet.sequenceEnd();
            }
            acks.put(key, new Ack(regionalThrough, localThrough));
            handled++;
            if (handled >= MAX_DRAIN_PER_CALL) {
                break;
            }
        }
        return handled;
    }

    /** Retire every packet whose sequence range has passed both acknowledgements. */
    public int retire(Key key) {
        ArrayDeque<Packet> queue = pending.get(key);
        if (queue == null || queue.isEmpty()) {
            return 0;
        }
        Ack current = ack(key);
        int removed = 0;
        java.util.Iterator<Packet> iterator = queue.iterator();
        while (iterator.hasNext()) {
            Packet packet = iterator.next();
            if (packet.sequenceEnd() <= current.regionalThrough()
                && packet.sequenceEnd() <= current.localThrough()) {
                Energy retired = retiredEnergy.computeIfAbsent(key, ignored -> new Energy());
                retired.add(packet.regionalCounter() ? packet.totalEnergy() : 0.0,
                    packet.totalEnergy());
                iterator.remove();
                removed++;
                retiredPackets++;
            }
        }
        if (queue.isEmpty()) {
            pending.remove(key);
        }
        return removed;
    }

    // ---------------------------------------------------------------------------------------------
    // Capacity, compaction and loss accounting
    // ---------------------------------------------------------------------------------------------

    private void ensureChunkCapacity(Key key) {
        if (!pending.containsKey(key) && pending.size() >= MAX_PENDING_CHUNKS) {
            evictOldestChunk();
        }
    }

    /**
     * Bring one chunk's queue back under {@link #MAX_PACKETS_PER_CHUNK}.
     *
     * <p>First merge the longest contiguous run of unapplied packets of the same type and
     * regional-counter disposition into one aggregate packet. That is energy- and
     * multiplicity-preserving. If no run can be merged (or merging is insufficient), drop the oldest
     * packet explicitly: its energy is moved to {@link #lostEnergy()} for every consumer that had not
     * yet applied it, and that consumer's ack is advanced past the dropped range so the queue cannot
     * stall on an event that no longer exists. Every drop is counted.
     */
    private void compact(Key key) {
        ArrayDeque<Packet> queue = pending.get(key);
        if (queue == null || queue.size() <= MAX_PACKETS_PER_CHUNK) {
            return;
        }
        while (queue.size() > MAX_PACKETS_PER_CHUNK) {
            if (!mergeOneRun(key, queue)) {
                dropOldest(key, queue);
            }
        }
        if (queue.isEmpty()) {
            pending.remove(key);
        }
    }

    private boolean mergeOneRun(Key key, ArrayDeque<Packet> queue) {
        Ack ack = ack(key);
        long appliedBoundary = Math.max(ack.regionalThrough(), ack.localThrough());
        List<Packet> list = new ArrayList<>(queue);
        int bestStart = -1;
        int bestLength = 0;
        for (int i = 0; i < list.size(); ) {
            if (list.get(i).sequenceStart() <= appliedBoundary) {
                i++;
                continue;
            }
            int j = i;
            long runCount = 0L;
            while (j < list.size() && list.get(j).sequenceStart() > appliedBoundary) {
                if (j > i && !adjacentSameKind(list.get(j - 1), list.get(j))) {
                    break;
                }
                long nextCount = runCount + list.get(j).count();
                if (nextCount > MAX_AGGREGATE_EVENTS) {
                    break;
                }
                runCount = nextCount;
                j++;
            }
            int length = j - i;
            if (length > bestLength) {
                bestLength = length;
                bestStart = i;
            }
            i = Math.max(j, i + 1);
        }
        if (bestLength < 2) {
            return false;
        }
        List<Packet> run = list.subList(bestStart, bestStart + bestLength);
        long start = run.get(0).sequenceStart();
        long end = run.get(run.size() - 1).sequenceEnd();
        long count = 0;
        double totalEnergy = 0.0;
        for (Packet packet : run) {
            count += packet.count();
            totalEnergy += packet.totalEnergy();
        }
        Packet merged = new Packet(run.get(0).key(), start, end,
            run.get(run.size() - 1).worldTick(), run.get(0).typeLabel(),
            totalEnergy / (double) count, count, run.get(0).regionalCounter());

        List<Packet> rebuilt = new ArrayList<>(list.size() - bestLength + 1);
        rebuilt.addAll(list.subList(0, bestStart));
        rebuilt.add(merged);
        rebuilt.addAll(list.subList(bestStart + bestLength, list.size()));
        queue.clear();
        queue.addAll(rebuilt);
        return true;
    }

    private static boolean adjacentSameKind(Packet a, Packet b) {
        return a.sequenceEnd() + 1L == b.sequenceStart()
            && a.regionalCounter() == b.regionalCounter()
            && Objects.equals(a.typeLabel(), b.typeLabel());
    }

    private void dropOldest(Key key, ArrayDeque<Packet> queue) {
        Packet packet = queue.pollFirst();
        if (packet != null) {
            discard(key, packet);
        }
    }

    /**
     * Remove one packet and account the removal exactly once per consumer.
     *
     * <p>A consumer that already applied the packet keeps the energy in its applied ledger; a
     * consumer that had not applied it receives an explicit loss and its acknowledgement advances
     * past the dropped range.
     */
    private void discard(Key key, Packet packet) {
        overflowDropped++;
        Ack current = ack(key);
        long regional = current.regionalThrough();
        long local = current.localThrough();
        double total = packet.totalEnergy();
        if (packet.sequenceEnd() > regional) {
            if (packet.regionalCounter()) {
                lostEnergy.regional += total;
            }
            regional = packet.sequenceEnd();
        }
        if (packet.sequenceEnd() > local) {
            lostEnergy.local += total;
            local = packet.sequenceEnd();
        }
        if (regional != current.regionalThrough() || local != current.localThrough()) {
            acks.put(key, new Ack(regional, local));
        }
    }

    /** Evict the oldest chunk queue when the distinct-chunk cap is reached. Explicitly lossy. */
    private void evictOldestChunk() {
        Key oldest = null;
        long oldestStart = Long.MAX_VALUE;
        for (Map.Entry<Key, ArrayDeque<Packet>> entry : pending.entrySet()) {
            ArrayDeque<Packet> queue = entry.getValue();
            if (queue == null || queue.isEmpty()) continue;
            Packet first = queue.peekFirst();
            if (first == null) continue;
            if (first.sequenceStart() < oldestStart
                || (first.sequenceStart() == oldestStart
                    && (oldest == null || entry.getKey().compareTo(oldest) < 0))) {
                oldestStart = first.sequenceStart();
                oldest = entry.getKey();
            }
        }
        if (oldest == null) return;
        ArrayDeque<Packet> queue = pending.remove(oldest);
        if (queue == null) return;
        for (Packet packet : queue) {
            discard(oldest, packet);
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Audit
    // ---------------------------------------------------------------------------------------------

    /** True when {@code accepted = not-yet-applied + applied + lost} for both consumers. */
    public boolean energyInvariantHolds() {
        return energyInvariantMismatch() <= 1e-9;
    }

    /** Largest absolute invariant violation, for assertions and the report. */
    public double energyInvariantMismatch() {
        return energyInvariantGlobalMismatch();
    }

    /** Global identity: sum(accepted) = not-yet-applied pending + applied + lost, per consumer. */
    public boolean energyInvariantGlobalHolds() {
        return Math.abs(energyInvariantGlobalMismatch()) <= 1e-9;
    }

    public double energyInvariantGlobalMismatch() {
        double acceptedRegional = 0.0;
        double acceptedLocal = 0.0;
        double appliedRegional = 0.0;
        double appliedLocal = 0.0;
        double pendingRegional = 0.0;
        double pendingLocal = 0.0;
        Set<Key> keys = new HashSet<>();
        keys.addAll(acceptedEnergy.keySet());
        keys.addAll(appliedEnergy.keySet());
        keys.addAll(pending.keySet());
        for (Key key : keys) {
            Energy accepted = copyOf(acceptedEnergy, key);
            Energy applied = copyOf(appliedEnergy, key);
            acceptedRegional += accepted.regional;
            acceptedLocal += accepted.local;
            appliedRegional += applied.regional;
            appliedLocal += applied.local;
            pendingRegional += pendingEnergy(key, true);
            pendingLocal += pendingEnergy(key, false);
        }
        double regional = acceptedRegional - (pendingRegional + appliedRegional + lostEnergy.regional);
        double local = acceptedLocal - (pendingLocal + appliedLocal + lostEnergy.local);
        return Math.max(Math.abs(regional), Math.abs(local));
    }

    // ---------------------------------------------------------------------------------------------
    // Serialization
    // ---------------------------------------------------------------------------------------------

    public NbtCompound toNbt() {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt(KEY_SCHEMA, SCHEMA_VERSION);

        NbtList next = new NbtList();
        for (Key key : sortedKeys(nextSequence.keySet())) {
            NbtCompound entry = keyNbt(key);
            entry.putLong("next", nextSequence.getOrDefault(key, FIRST_SEQUENCE));
            next.add(entry);
        }
        nbt.put(KEY_NEXT, next);

        NbtList ackList = new NbtList();
        for (Key key : sortedKeys(acks.keySet())) {
            NbtCompound entry = keyNbt(key);
            Ack ack = acks.getOrDefault(key, Ack.NONE);
            entry.putLong("regional", ack.regionalThrough());
            entry.putLong("local", ack.localThrough());
            ackList.add(entry);
        }
        nbt.put(KEY_ACKS, ackList);

        NbtList pendingList = new NbtList();
        for (Key key : sortedKeys(pending.keySet())) {
            for (Packet packet : pending(key)) {
                NbtCompound entry = keyNbt(key);
                entry.putLong("start", packet.sequenceStart());
                entry.putLong("end", packet.sequenceEnd());
                entry.putLong("tick", packet.worldTick());
                entry.putString("type", packet.typeLabel() == null ? "" : packet.typeLabel());
                entry.putDouble("energy", packet.energy());
                entry.putLong("count", packet.count());
                entry.putBoolean("regional", packet.regionalCounter());
                pendingList.add(entry);
            }
        }
        nbt.put(KEY_PENDING, pendingList);

        nbt.put(KEY_ACCEPTED, energyList(acceptedEnergy));
        nbt.put(KEY_APPLIED, energyList(appliedEnergy));
        nbt.put(KEY_RETIRED, energyList(retiredEnergy));

        NbtCompound lost = new NbtCompound();
        lost.putDouble("regional", lostEnergy.regional);
        lost.putDouble("local", lostEnergy.local);
        nbt.put(KEY_LOST, lost);

        nbt.putLong(KEY_REJECTED, rejected);
        nbt.putLong(KEY_DUPLICATES, duplicates);
        nbt.putLong(KEY_OVERFLOW, overflowDropped);
        nbt.putLong(KEY_CORRUPT, corruptDropped);
        nbt.putLong(KEY_RETIRED_PACKETS, retiredPackets);
        nbt.putLong(KEY_CLAMPED, clampedExcess);
        return nbt;
    }

    private NbtList energyList(Map<Key, Energy> source) {
        NbtList list = new NbtList();
        for (Key key : sortedKeys(source.keySet())) {
            Energy energy = source.get(key);
            if (energy == null) continue;
            NbtCompound entry = keyNbt(key);
            entry.putDouble("regional", energy.regional);
            entry.putDouble("local", energy.local);
            list.add(entry);
        }
        return list;
    }

    private static NbtCompound keyNbt(Key key) {
        NbtCompound nbt = new NbtCompound();
        nbt.putString("world", key.world());
        nbt.putInt("x", key.x());
        nbt.putInt("z", key.z());
        return nbt;
    }

    private static List<Key> sortedKeys(Set<Key> keys) {
        List<Key> sorted = new ArrayList<>(keys);
        Collections.sort(sorted);
        return sorted;
    }

    public static DisturbanceBus fromNbt(NbtCompound nbt) {
        DisturbanceBus bus = new DisturbanceBus();
        if (nbt == null) {
            return bus;
        }
        bus.schemaVersion = nbt.contains(KEY_SCHEMA, NbtElement.INT_TYPE)
            ? Math.max(1, nbt.getInt(KEY_SCHEMA)) : SCHEMA_VERSION;

        NbtList next = nbt.getList(KEY_NEXT, NbtElement.COMPOUND_TYPE);
        for (int i = 0; i < next.size(); i++) {
            NbtCompound entry = next.getCompound(i);
            Key key = readKey(entry);
            if (key == null) continue;
            long value = entry.getLong("next");
            if (value < FIRST_SEQUENCE || value > MAX_SEQUENCE + 1L) continue;
            bus.nextSequence.put(key, value);
        }

        NbtList ackList = nbt.getList(KEY_ACKS, NbtElement.COMPOUND_TYPE);
        for (int i = 0; i < ackList.size(); i++) {
            NbtCompound entry = ackList.getCompound(i);
            Key key = readKey(entry);
            if (key == null) continue;
            long regional = clampAck(entry.getLong("regional"));
            long local = clampAck(entry.getLong("local"));
            bus.acks.put(key, new Ack(regional, local));
        }

        NbtList pendingList = nbt.getList(KEY_PENDING, NbtElement.COMPOUND_TYPE);
        for (int i = 0; i < pendingList.size(); i++) {
            NbtCompound entry = pendingList.getCompound(i);
            Key key = readKey(entry);
            if (key == null) {
                bus.corruptDropped++;
                continue;
            }
            long start = entry.getLong("start");
            long end = entry.getLong("end");
            long count = entry.getLong("count");
            double energy = entry.getDouble("energy");
            String type = entry.getString("type");
            boolean regional = entry.getBoolean("regional");
            if (start < FIRST_SEQUENCE || end < start || end > MAX_SEQUENCE
                || count < 1 || count > MAX_AGGREGATE_EVENTS
                || !Double.isFinite(energy) || energy < 0.0
                || (type != null && !type.isEmpty() && parseType(type) == null)) {
                // Never fabricate a packet from malformed data. The gap is explicit corruption.
                bus.corruptDropped++;
                continue;
            }
            if (bus.containsSequence(key, start)
                || bus.containsSequence(key, end)) {
                bus.duplicates++;
                continue;
            }
            Packet packet = new Packet(key, start, end, entry.getLong("tick"),
                type == null ? "" : type, energy, count, regional);
            bus.pending.computeIfAbsent(key, ignored -> new ArrayDeque<>()).addLast(packet);
        }

        bus.readEnergyList(nbt.getList(KEY_ACCEPTED, NbtElement.COMPOUND_TYPE), bus.acceptedEnergy);
        bus.readEnergyList(nbt.getList(KEY_APPLIED, NbtElement.COMPOUND_TYPE), bus.appliedEnergy);
        bus.readEnergyList(nbt.getList(KEY_RETIRED, NbtElement.COMPOUND_TYPE), bus.retiredEnergy);

        NbtCompound lost = nbt.getCompound(KEY_LOST);
        bus.lostEnergy.regional = sanitizeEnergy(lost.getDouble("regional"));
        bus.lostEnergy.local = sanitizeEnergy(lost.getDouble("local"));

        bus.rejected = Math.max(0L, nbt.getLong(KEY_REJECTED));
        bus.duplicates += Math.max(0L, nbt.getLong(KEY_DUPLICATES));
        bus.overflowDropped = Math.max(0L, nbt.getLong(KEY_OVERFLOW));
        bus.corruptDropped += Math.max(0L, nbt.getLong(KEY_CORRUPT));
        bus.retiredPackets = Math.max(0L, nbt.getLong(KEY_RETIRED_PACKETS));
        bus.clampedExcess = Math.max(0L, nbt.getLong(KEY_CLAMPED));

        // A restored allocator must never reissue a sequence already present or already acked.
        Set<Key> keys = new HashSet<>();
        keys.addAll(bus.nextSequence.keySet());
        keys.addAll(bus.acks.keySet());
        keys.addAll(bus.pending.keySet());
        for (Key key : keys) {
            long highest = bus.acks.getOrDefault(key, Ack.NONE).regionalThrough();
            highest = Math.max(highest, bus.acks.getOrDefault(key, Ack.NONE).localThrough());
            ArrayDeque<Packet> queue = bus.pending.get(key);
            if (queue != null) {
                for (Packet packet : queue) {
                    highest = Math.max(highest, packet.sequenceEnd());
                }
            }
            long nextValue = Math.max(bus.nextSequence.getOrDefault(key, FIRST_SEQUENCE),
                highest + 1L);
            bus.nextSequence.put(key, Math.min(nextValue, MAX_SEQUENCE + 1L));
        }
        return bus;
    }

    private void readEnergyList(NbtList list, Map<Key, Energy> target) {
        for (int i = 0; i < list.size(); i++) {
            NbtCompound entry = list.getCompound(i);
            Key key = readKey(entry);
            if (key == null) {
                corruptDropped++;
                continue;
            }
            target.put(key, new Energy(
                sanitizeEnergy(entry.getDouble("regional")),
                sanitizeEnergy(entry.getDouble("local"))));
        }
    }

    private static long clampAck(long value) {
        if (value < 0L) return 0L;
        return Math.min(value, MAX_SEQUENCE);
    }

    private static double sanitizeEnergy(double value) {
        return Double.isFinite(value) && value >= 0.0 ? value : 0.0;
    }

    private static Key readKey(NbtCompound entry) {
        if (!entry.contains("world", NbtElement.STRING_TYPE)
            || !entry.contains("x", NbtElement.INT_TYPE)
            || !entry.contains("z", NbtElement.INT_TYPE)) {
            return null;
        }
        String world = entry.getString("world");
        if (world == null || world.isBlank()) {
            return null;
        }
        return new Key(world, entry.getInt("x"), entry.getInt("z"));
    }

    private static DisturbanceInterpreter.EventType parseType(String label) {
        if (label == null || label.isEmpty()) {
            return null;
        }
        for (DisturbanceInterpreter.EventType type : DisturbanceInterpreter.EventType.values()) {
            if (type.label().equals(label)) {
                return type;
            }
        }
        return null;
    }

    /** Deep copy used by {@code RegionPersistentState.fromNbt}. */
    public void copyFrom(DisturbanceBus source) {
        if (source == null || source == this) return;
        this.schemaVersion = source.schemaVersion;
        this.nextSequence.clear();
        this.nextSequence.putAll(source.nextSequence);
        this.acks.clear();
        this.acks.putAll(source.acks);
        this.pending.clear();
        for (Map.Entry<Key, ArrayDeque<Packet>> entry : source.pending.entrySet()) {
            this.pending.put(entry.getKey(), new ArrayDeque<>(entry.getValue()));
        }
        copyEnergy(source.acceptedEnergy, this.acceptedEnergy);
        copyEnergy(source.appliedEnergy, this.appliedEnergy);
        copyEnergy(source.retiredEnergy, this.retiredEnergy);
        this.lostEnergy.regional = source.lostEnergy.regional;
        this.lostEnergy.local = source.lostEnergy.local;
        this.rejected = source.rejected;
        this.duplicates = source.duplicates;
        this.overflowDropped = source.overflowDropped;
        this.corruptDropped = source.corruptDropped;
        this.retiredPackets = source.retiredPackets;
        this.clampedExcess = source.clampedExcess;
    }

    private static void copyEnergy(Map<Key, Energy> source, Map<Key, Energy> target) {
        target.clear();
        for (Map.Entry<Key, Energy> entry : source.entrySet()) {
            target.put(entry.getKey(), entry.getValue().copy());
        }
    }

    /** Deterministic one-line summary for diagnostics and the completion report. */
    public String describe() {
        return "bus{schema=" + schemaVersion
            + " chunks=" + pendingChunkCount()
            + " pending=" + pending.values().stream().mapToInt(ArrayDeque::size).sum()
            + " rejected=" + rejected
            + " duplicates=" + duplicates
            + " overflow=" + overflowDropped
            + " corrupt=" + corruptDropped
            + " retired=" + retiredPackets
            + " clamped=" + clampedExcess
            + " lostRegional=" + lostEnergy.regional
            + " lostLocal=" + lostEnergy.local
            + " invariantMismatch=" + energyInvariantGlobalMismatch()
            + '}';
    }
}
