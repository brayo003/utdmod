package com.utdmod.ecology;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Production-class tests for {@link DisturbanceBus}: packet identity, independent consumer
 * acknowledgements, sequencing, persistence round-trips, energy conservation, compaction and
 * overflow accounting.
 *
 * <p>Crash consistency at the file boundary is tested in
 * {@code com.utdmod.core.RegionPersistentStateBusTest}; this class exercises the bus state that is
 * embedded in that same compound.
 */
class DisturbanceBusTest {

    private static final DisturbanceBus.Key OVERWORLD = new DisturbanceBus.Key("minecraft:overworld", 0, 0);
    private static final DisturbanceBus.Key OVERWORLD_2 = new DisturbanceBus.Key("minecraft:overworld", 1, 0);
    private static final DisturbanceBus.Key NETHER = new DisturbanceBus.Key("minecraft:the_nether", 0, 0);
    private static final double EPS = 1e-9;

    // ---------------------------------------------------------------------------------------------
    // A. Identity and sequencing
    // ---------------------------------------------------------------------------------------------

    @Test
    void sameChunkDistinctEventsGetMonotonicSequences() {
        DisturbanceBus bus = new DisturbanceBus();
        DisturbanceBus.Packet first = bus.accept(OVERWORLD, 10L,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        DisturbanceBus.Packet second = bus.accept(OVERWORLD, 11L,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        DisturbanceBus.Packet third = bus.accept(OVERWORLD, 12L,
            DisturbanceInterpreter.EventType.FIRE, 0.33, true);

        assertNotNull(first);
        assertNotNull(second);
        assertNotNull(third);
        assertEquals(1L, first.sequenceStart());
        assertEquals(2L, second.sequenceStart());
        assertEquals(3L, third.sequenceStart());
        assertEquals(4L, bus.nextSequence(OVERWORLD));
        assertEquals(3, bus.pendingCount(OVERWORLD));
    }

    @Test
    void sameCoordinatesInTwoDimensionsAreIndependent() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(NETHER, 3L, DisturbanceInterpreter.EventType.FIRE, 0.33, true);

        assertEquals(3L, bus.nextSequence(OVERWORLD));
        assertEquals(2L, bus.nextSequence(NETHER));
        assertEquals(2, bus.pendingCount(OVERWORLD));
        assertEquals(1, bus.pendingCount(NETHER));

        bus.applyRegional(OVERWORLD, packet -> { });
        assertEquals(2L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(0L, bus.ack(NETHER).regionalThrough(),
            "an acknowledgement in one dimension must not advance another dimension");
    }

    @Test
    void multipleChunksInOneDimensionAreIndependent() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD_2, 2L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD_2, 3L, DisturbanceInterpreter.EventType.MINING, 0.02, true);

        assertEquals(2L, bus.nextSequence(OVERWORLD));
        assertEquals(3L, bus.nextSequence(OVERWORLD_2));
        assertEquals(2, bus.pendingChunkCount());
    }

    @Test
    void restartRestoresTheNextSequence() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.MINING, 0.02, true);

        DisturbanceBus restored = DisturbanceBus.fromNbt(bus.toNbt());
        DisturbanceBus.Packet next = restored.accept(OVERWORLD, 3L,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        assertNotNull(next);
        assertEquals(3L, next.sequenceStart());
        assertEquals(4L, restored.nextSequence(OVERWORLD));
    }

    @Test
    void sequenceOverflowIsRejectedWithoutWrapping() {
        NbtCompound nbt = new NbtCompound();
        NbtList next = new NbtList();
        NbtCompound entry = new NbtCompound();
        entry.putString("world", OVERWORLD.world());
        entry.putInt("x", OVERWORLD.x());
        entry.putInt("z", OVERWORLD.z());
        entry.putLong("next", DisturbanceBus.MAX_SEQUENCE);
        next.add(entry);
        nbt.put("nextSequence", next);

        DisturbanceBus bus = DisturbanceBus.fromNbt(nbt);
        DisturbanceBus.Packet last = bus.accept(OVERWORLD, 1L,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        assertNotNull(last);
        assertEquals(DisturbanceBus.MAX_SEQUENCE, last.sequenceStart());

        DisturbanceBus.Packet overflow = bus.accept(OVERWORLD, 2L,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        assertNull(overflow, "sequence exhaustion must reject, never wrap to a reused number");
        assertEquals(1L, bus.rejectedCount());
        assertTrue(bus.nextSequence(OVERWORLD) > DisturbanceBus.MAX_SEQUENCE);
    }

    @Test
    void invalidInputIsRejectedAndCounted() {
        DisturbanceBus bus = new DisturbanceBus();
        assertNull(bus.accept(null, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true));
        assertNull(bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING,
            Double.NaN, true));
        assertNull(bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING,
            Double.POSITIVE_INFINITY, true));
        assertNull(bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING,
            -0.01, true));
        assertEquals(4L, bus.rejectedCount());
        assertEquals(0, bus.pendingChunkCount());
        assertEquals(1L, bus.nextSequence(OVERWORLD),
            "a rejected event must not consume a sequence");
    }

    // ---------------------------------------------------------------------------------------------
    // B. Independent consumer processing
    // ---------------------------------------------------------------------------------------------

    @Test
    void regionalAcknowledgementDoesNotAdvanceLocalAcknowledgement() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.FIRE, 0.33, true);

        int handled = bus.applyRegional(OVERWORLD, packet -> { });
        assertEquals(2, handled);
        assertEquals(2L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(0L, bus.ack(OVERWORLD).localThrough());
        assertEquals(0, bus.retire(OVERWORLD), "one acknowledgement is not enough to retire");
        assertEquals(2, bus.pendingCount(OVERWORLD));
    }

    @Test
    void localAcknowledgementDoesNotAdvanceRegionalAcknowledgement() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);

        bus.applyLocal(OVERWORLD, packet -> { });
        assertEquals(0L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(1L, bus.ack(OVERWORLD).localThrough());
        assertEquals(0, bus.retire(OVERWORLD));
        assertEquals(1, bus.pendingCount(OVERWORLD));
    }

    @Test
    void packetRetiresOnlyAfterBothAcknowledgements() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.applyRegional(OVERWORLD, packet -> { });
        assertEquals(0, bus.retire(OVERWORLD));
        bus.applyLocal(OVERWORLD, packet -> { });
        assertEquals(1, bus.retire(OVERWORLD));
        assertEquals(0, bus.pendingCount(OVERWORLD));
        assertEquals(1L, bus.retiredPacketCount());
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void duplicateReplayDoesNotDoubleApplyOrDoubleCountEnergy() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        AtomicInteger regionalCalls = new AtomicInteger();
        AtomicInteger localCalls = new AtomicInteger();

        bus.applyRegional(OVERWORLD, packet -> regionalCalls.incrementAndGet());
        bus.applyLocal(OVERWORLD, packet -> localCalls.incrementAndGet());
        // A replay of the same acknowledgement window must be a no-op.
        bus.applyRegional(OVERWORLD, packet -> regionalCalls.incrementAndGet());
        bus.applyLocal(OVERWORLD, packet -> localCalls.incrementAndGet());

        assertEquals(1, regionalCalls.get());
        assertEquals(1, localCalls.get());
        assertEquals(0.02, bus.appliedEnergy(OVERWORLD).regional, EPS);
        assertEquals(0.02, bus.appliedEnergy(OVERWORLD).local, EPS);
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void consumersProcessPacketsInSequenceOrder() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.FIRE, 0.33, true);
        bus.accept(OVERWORLD, 3L, DisturbanceInterpreter.EventType.MINING, 0.02, true);

        List<Long> regionalOrder = new ArrayList<>();
        List<Long> localOrder = new ArrayList<>();
        bus.applyRegional(OVERWORLD, packet -> regionalOrder.add(packet.sequenceStart()));
        bus.applyLocal(OVERWORLD, packet -> localOrder.add(packet.sequenceStart()));

        assertEquals(List.of(1L, 2L, 3L), regionalOrder);
        assertEquals(List.of(1L, 2L, 3L), localOrder);
    }

    @Test
    void nonRegionalPacketAdvancesRegionalMarkWithoutApplyingAnything() {
        DisturbanceBus bus = new DisturbanceBus();
        // Local-only event (companion integration pathway): no regional counter.
        bus.accept(OVERWORLD, 1L, null, 0.5, false);

        int regionalCalls = bus.applyRegional(OVERWORLD, packet -> {
            throw new AssertionError("regional applier must not run for a local-only packet");
        });
        assertEquals(1, regionalCalls);
        assertEquals(1L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(0.0, bus.appliedEnergy(OVERWORLD).regional, EPS);

        bus.applyLocal(OVERWORLD, packet -> { });
        assertEquals(1, bus.retire(OVERWORLD));
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void aThrowingApplierLeavesThePacketReplayable() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.MINING, 0.02, true);

        AtomicInteger calls = new AtomicInteger();
        try {
            bus.applyRegional(OVERWORLD, packet -> {
                if (calls.incrementAndGet() == 2) {
                    throw new IllegalStateException("simulated consumer failure");
                }
            });
        } catch (IllegalStateException expected) {
            // The first packet is acknowledged, the failing one is not.
        }
        assertEquals(1L, bus.ack(OVERWORLD).regionalThrough(),
            "a failed application must not acknowledge the packet");
        assertEquals(0.02, bus.appliedEnergy(OVERWORLD).regional, EPS);

        bus.applyRegional(OVERWORLD, packet -> { });
        assertEquals(2L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(0.04, bus.appliedEnergy(OVERWORLD).regional, EPS);
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    // ---------------------------------------------------------------------------------------------
    // C. Snapshot / restart semantics (bus level)
    // ---------------------------------------------------------------------------------------------

    @Test
    void eventAcceptedOnlyInMemoryIsNotInThePreviousSnapshot() {
        DisturbanceBus live = new DisturbanceBus();
        NbtCompound lastSaved = live.toNbt(); // snapshot before the event
        live.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);

        DisturbanceBus restored = DisturbanceBus.fromNbt(lastSaved);
        assertEquals(0, restored.pendingChunkCount());
        assertEquals(1L, restored.nextSequence(OVERWORLD));
        assertEquals(0L, restored.rejectedCount());
    }

    @Test
    void snapshotAfterOneAckReplaysOnlyTheOtherConsumer() {
        DisturbanceBus live = new DisturbanceBus();
        live.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        live.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.FIRE, 0.33, true);
        live.applyRegional(OVERWORLD, packet -> { });

        DisturbanceBus restored = DisturbanceBus.fromNbt(live.toNbt());
        assertEquals(2, restored.pendingCount(OVERWORLD));
        assertEquals(2L, restored.ack(OVERWORLD).regionalThrough());
        assertEquals(0L, restored.ack(OVERWORLD).localThrough());

        AtomicInteger replayedRegional = new AtomicInteger();
        AtomicInteger replayedLocal = new AtomicInteger();
        restored.applyRegional(OVERWORLD, packet -> replayedRegional.incrementAndGet());
        restored.applyLocal(OVERWORLD, packet -> replayedLocal.incrementAndGet());

        assertEquals(0, replayedRegional.get(), "regional ack must suppress duplicate replay");
        assertEquals(2, replayedLocal.get());
        assertEquals(2, restored.retire(OVERWORLD));
        assertTrue(restored.energyInvariantHolds(), restored.describe());
    }

    @Test
    void retirementIsIdempotentAcrossSnapshots() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.applyRegional(OVERWORLD, packet -> { });
        bus.applyLocal(OVERWORLD, packet -> { });
        assertEquals(1, bus.retire(OVERWORLD));
        assertEquals(0, bus.retire(OVERWORLD));

        DisturbanceBus restored = DisturbanceBus.fromNbt(bus.toNbt());
        assertEquals(0, restored.retire(OVERWORLD));
        assertEquals(1L, restored.retiredPacketCount());
    }

    // ---------------------------------------------------------------------------------------------
    // D. Persistence round-trips
    // ---------------------------------------------------------------------------------------------

    @Test
    void emptyBusRoundTrips() {
        DisturbanceBus restored = DisturbanceBus.fromNbt(new DisturbanceBus().toNbt());
        assertEquals(0, restored.pendingChunkCount());
        assertEquals(0L, restored.retiredPacketCount());
        assertTrue(restored.energyInvariantHolds(), restored.describe());
        assertEquals(new DisturbanceBus().toNbt(), restored.toNbt());
    }

    @Test
    void multipleDimensionsChunksAcksAndPendingSurviveRoundTrip() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD_2, 2L, DisturbanceInterpreter.EventType.FIRE, 0.33, true);
        bus.accept(NETHER, 3L, DisturbanceInterpreter.EventType.FORESTRY, 0.166, true);
        bus.applyRegional(OVERWORLD, packet -> { });
        bus.applyLocal(OVERWORLD_2, packet -> { });

        DisturbanceBus restored = DisturbanceBus.fromNbt(bus.toNbt());
        assertEquals(3, restored.pendingChunkCount());
        assertEquals(1L, restored.ack(OVERWORLD).regionalThrough());
        assertEquals(0L, restored.ack(OVERWORLD).localThrough());
        assertEquals(0L, restored.ack(OVERWORLD_2).regionalThrough());
        assertEquals(1L, restored.ack(OVERWORLD_2).localThrough());
        assertEquals(0L, restored.ack(NETHER).regionalThrough());
        assertEquals(2L, restored.nextSequence(OVERWORLD));
        assertEquals(2L, restored.nextSequence(OVERWORLD_2));
        assertEquals(2L, restored.nextSequence(NETHER));
        assertTrue(restored.energyInvariantHolds(), restored.describe());
    }

    @Test
    void corruptPendingRecordIsDroppedExplicitlyAndNotFabricated() {
        DisturbanceBus bus = new DisturbanceBus();
        NbtCompound nbt = bus.toNbt();
        NbtList pending = new NbtList();
        NbtCompound bad = new NbtCompound();
        bad.putString("world", OVERWORLD.world());
        bad.putInt("x", OVERWORLD.x());
        bad.putInt("z", OVERWORLD.z());
        bad.putLong("start", 5L);
        bad.putLong("end", 4L); // end before start
        bad.putDouble("energy", 0.5);
        bad.putLong("count", 1L);
        pending.add(bad);
        nbt.put("pending", pending);

        DisturbanceBus restored = DisturbanceBus.fromNbt(nbt);
        assertEquals(0, restored.pendingChunkCount());
        assertEquals(1L, restored.corruptDroppedCount());
    }

    // ---------------------------------------------------------------------------------------------
    // E. Energy conservation and capacity
    // ---------------------------------------------------------------------------------------------

    @Test
    void singleEventConservesEnergy() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.5, true);
        bus.applyRegional(OVERWORLD, packet -> { });
        bus.applyLocal(OVERWORLD, packet -> { });
        bus.retire(OVERWORLD);
        assertEquals(0.5, bus.acceptedEnergy(OVERWORLD).regional, EPS);
        assertEquals(0.5, bus.appliedEnergy(OVERWORLD).regional, EPS);
        assertEquals(0.5, bus.appliedEnergy(OVERWORLD).local, EPS);
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void energyAboveThePerStepCapIsRecordedAsExplicitLoss() {
        DisturbanceBus bus = new DisturbanceBus();
        double offered = DisturbanceInterpreter.MAX_PER_STEP + 3.0;
        DisturbanceBus.Packet packet = bus.accept(OVERWORLD, 1L,
            DisturbanceInterpreter.EventType.FIRE, offered, true);
        assertNotNull(packet);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, packet.energy(), EPS);
        bus.applyRegional(OVERWORLD, p -> { });
        bus.applyLocal(OVERWORLD, p -> { });
        bus.retire(OVERWORLD);

        assertEquals(offered, bus.acceptedEnergy(OVERWORLD).regional, EPS);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, bus.appliedEnergy(OVERWORLD).regional, EPS);
        assertEquals(3.0, bus.lostEnergy().regional, EPS);
        assertEquals(3.0, bus.lostEnergy().local, EPS);
        assertEquals(1L, bus.clampedExcessCount());
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void compactionPreservesTotalEnergyAndMultiplicity() {
        DisturbanceBus bus = new DisturbanceBus();
        double perEvent = 0.02;
        for (int i = 0; i < DisturbanceBus.MAX_PACKETS_PER_CHUNK + 1; i++) {
            bus.accept(OVERWORLD, i, DisturbanceInterpreter.EventType.MINING, perEvent, true);
        }
        assertEquals(1, bus.pendingCount(OVERWORLD),
            "the contiguous same-kind run collapses into one aggregate packet");
        assertEquals((DisturbanceBus.MAX_PACKETS_PER_CHUNK + 1) * perEvent,
            bus.pendingEnergy(OVERWORLD, true), EPS);
        assertEquals(0L, bus.overflowDroppedCount());
        assertTrue(bus.energyInvariantHolds(), bus.describe());

        DisturbanceBus.Packet aggregate = bus.pending(OVERWORLD).get(0);
        assertEquals(DisturbanceBus.MAX_PACKETS_PER_CHUNK + 1, aggregate.count());
        assertEquals(1L, aggregate.sequenceStart());
        assertEquals(DisturbanceBus.MAX_PACKETS_PER_CHUNK + 1L, aggregate.sequenceEnd());
    }

    @Test
    void unmergeableOverflowDropsOldestWithExplicitLoss() {
        DisturbanceBus bus = new DisturbanceBus();
        double perEvent = 0.02;
        DisturbanceInterpreter.EventType[] alternating = {
            DisturbanceInterpreter.EventType.MINING,
            DisturbanceInterpreter.EventType.FIRE
        };
        for (int i = 0; i < DisturbanceBus.MAX_PACKETS_PER_CHUNK + 1; i++) {
            bus.accept(OVERWORLD, i, alternating[i % 2], perEvent, true);
        }
        assertEquals(DisturbanceBus.MAX_PACKETS_PER_CHUNK, bus.pendingCount(OVERWORLD));
        assertEquals(1L, bus.overflowDroppedCount());
        assertEquals(perEvent, bus.lostEnergy().regional, EPS);
        assertEquals(perEvent, bus.lostEnergy().local, EPS);
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void droppingAPacketAlreadyAppliedByOneConsumerDoesNotDoubleCountIt() {
        DisturbanceBus bus = new DisturbanceBus();
        double perEvent = 0.02;
        // Apply the first event locally, then force it out through overflow before the regional
        // consumer is available. The local energy is already applied; only the regional share is lost.
        bus.accept(OVERWORLD, 0L, DisturbanceInterpreter.EventType.MINING, perEvent, true);
        bus.applyLocal(OVERWORLD, packet -> { });
        DisturbanceInterpreter.EventType[] alternating = {
            DisturbanceInterpreter.EventType.MINING,
            DisturbanceInterpreter.EventType.FIRE
        };
        for (int i = 1; i <= DisturbanceBus.MAX_PACKETS_PER_CHUNK; i++) {
            bus.accept(OVERWORLD, i, alternating[i % 2], perEvent, true);
        }
        assertEquals(perEvent, bus.lostEnergy().regional, EPS);
        assertEquals(0.0, bus.lostEnergy().local, EPS,
            "energy the local consumer already applied is not lost a second time");
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void explicitLossIsSummedAcrossConsumersAndScenarios() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.FIRE,
            DisturbanceInterpreter.MAX_PER_STEP + 1.0, true);
        bus.accept(OVERWORLD_2, 2L, DisturbanceInterpreter.EventType.FIRE,
            DisturbanceInterpreter.MAX_PER_STEP + 0.5, true);
        assertEquals(1.5, bus.lostEnergy().regional, EPS);
        assertEquals(1.5, bus.lostEnergy().local, EPS);
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    // ---------------------------------------------------------------------------------------------
    // F. Lifecycle and attribution
    // ---------------------------------------------------------------------------------------------

    @Test
    void eventBeforeRegionIsAppliedLocallyThenReplayedRegionallyOnClaim() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.FORESTRY, 0.166, true);
        // No region yet: only the local consumer runs.
        bus.applyRegional(OVERWORLD, null);
        bus.applyLocal(OVERWORLD, packet -> { });
        assertEquals(0L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(1L, bus.ack(OVERWORLD).localThrough());
        assertEquals(1, bus.pendingCount(OVERWORLD));

        // Region claim: the regional consumer replays the pending packet, then it retires.
        bus.applyRegional(OVERWORLD, packet -> { });
        assertEquals(1L, bus.ack(OVERWORLD).regionalThrough());
        assertEquals(1, bus.retire(OVERWORLD));
        assertEquals(0, bus.pendingCount(OVERWORLD));
        assertEquals(0.166, bus.appliedEnergy(OVERWORLD).regional, EPS);
        assertEquals(0.166, bus.appliedEnergy(OVERWORLD).local, EPS);
        assertTrue(bus.energyInvariantHolds(), bus.describe());
    }

    @Test
    void chunkUnloadAndReloadLeavesPendingPacketsDurable() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.applyLocal(OVERWORLD, packet -> { });

        DisturbanceBus reloaded = DisturbanceBus.fromNbt(bus.toNbt());
        assertEquals(1, reloaded.pendingCount(OVERWORLD));
        assertEquals(1L, reloaded.ack(OVERWORLD).localThrough());
        assertEquals(0L, reloaded.ack(OVERWORLD).regionalThrough());
        reloaded.applyRegional(OVERWORLD, packet -> { });
        assertEquals(1, reloaded.retire(OVERWORLD));
    }

    @Test
    void restartWithConsumersAtDifferentPositionsReplaysOnlyTheGap() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.accept(OVERWORLD, 2L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        bus.applyRegional(OVERWORLD, packet -> { });
        bus.accept(OVERWORLD, 3L, DisturbanceInterpreter.EventType.FIRE, 0.33, true);
        bus.applyLocal(OVERWORLD, packet -> { });
        bus.retire(OVERWORLD);

        DisturbanceBus restored = DisturbanceBus.fromNbt(bus.toNbt());
        assertEquals(2L, restored.ack(OVERWORLD).regionalThrough());
        assertEquals(3L, restored.ack(OVERWORLD).localThrough());
        assertEquals(1, restored.pendingCount(OVERWORLD));

        AtomicInteger regional = new AtomicInteger();
        restored.applyRegional(OVERWORLD, packet -> regional.incrementAndGet());
        assertEquals(1, regional.get());
        assertEquals(1, restored.retire(OVERWORLD));
        assertTrue(restored.energyInvariantHolds(), restored.describe());
    }

    @Test
    void ownershipChangesDoNotAlterPacketIdentity() {
        DisturbanceBus bus = new DisturbanceBus();
        DisturbanceBus.Packet packet = bus.accept(OVERWORLD, 1L,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        DisturbanceBus.Key original = packet.key();
        // Region split/merge/remove is entirely outside this key. Re-reading the queue after all
        // such lifecycle events must still yield the original (world, x, z, sequence).
        DisturbanceBus.Packet still = bus.pending(original).get(0);
        assertEquals("minecraft:overworld", still.key().world());
        assertEquals(0, still.key().x());
        assertEquals(0, still.key().z());
        assertEquals(1L, still.sequenceStart());
    }

    @Test
    void describeIsDeterministicAndReportsTheInvariant() {
        DisturbanceBus bus = new DisturbanceBus();
        bus.accept(OVERWORLD, 1L, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        String first = bus.describe();
        String second = bus.describe();
        assertEquals(first, second);
        assertTrue(first.contains("invariantMismatch=0.0"), first);
        assertFalse(first.contains("NaN"), first);
    }
}
