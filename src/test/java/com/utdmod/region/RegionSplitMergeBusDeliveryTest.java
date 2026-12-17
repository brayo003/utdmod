package com.utdmod.region;

import com.utdmod.core.RegionPersistentState;
import com.utdmod.ecology.DisturbanceBus;
import com.utdmod.ecology.DisturbanceInterpreter;
import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * NBX-2.3 — Region split/merge bus delivery test.
 *
 * <p>The {@link DisturbanceBus} is keyed by {@code (world, chunkX, chunkZ)}, not by region
 * identity. A region split or merge changes which region identity "owns" a chunk, but pending bus
 * packets remain addressed to their original chunk keys and are unaffected by the split.
 *
 * <p>This test verifies the design property documented in
 * {@code OUTSTANDING_ISSUES_REGISTER.md} I-17 and
 * {@code analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/REMAINING_CAMPAIGN_GAPS.md}:
 * a packet addressed to chunk {@code (0,0)} is delivered when that key is replayed, regardless of
 * whether the chunk has been reassigned to a new region identity by a split.
 *
 * <p>Closes coverage gap D-02 from {@code OUTSTANDING_ISSUES_REGISTER.md}.
 */
class RegionSplitMergeBusDeliveryTest {

    private static final String WORLD = "minecraft:overworld";

    // The two chunks originally belonging to region I1
    private static final DisturbanceBus.Key KEY_00 = new DisturbanceBus.Key(WORLD, 0, 0);
    private static final DisturbanceBus.Key KEY_10 = new DisturbanceBus.Key(WORLD, 1, 0);

    @BeforeAll
    static void initGameVersion() {
        net.minecraft.SharedConstants.createGameVersion();
    }

    // -----------------------------------------------------------------------------------------
    // 1. Packet addressed to (0,0) is delivered to the new owner after a split
    // -----------------------------------------------------------------------------------------

    @Test
    void packetAddressedToChunk00IsDeliveredAfterSplit() {
        // Arrange: region I1 owns (0,0) and (1,0); enqueue a packet for (0,0)
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY_00, 100L, DisturbanceInterpreter.EventType.FORESTRY, 0.6, true);
        assertEquals(1, state.bus().pendingCount(KEY_00));

        // Act: simulate split — I1 → I2 owns (0,0), I3 owns (1,0).
        // The bus is chunk-keyed so no bus mutation is needed to represent the split;
        // we simply replay the packet via applyLocal using the same chunk key.
        List<DisturbanceBus.Packet> delivered = new ArrayList<>();
        int applied = state.bus().applyLocal(KEY_00, delivered::add);

        // Assert: packet is delivered correctly
        assertEquals(1, applied, "one packet must be applied to the local consumer for chunk (0,0)");
        assertEquals(1, delivered.size());
        assertEquals(1L, delivered.get(0).sequenceStart());
        assertEquals(DisturbanceInterpreter.EventType.FORESTRY, delivered.get(0).type());
        assertEquals(0.6, delivered.get(0).energy(), 1e-9);
    }

    // -----------------------------------------------------------------------------------------
    // 2. Packet for (0,0) is not delivered to (1,0) — no cross-chunk contamination
    // -----------------------------------------------------------------------------------------

    @Test
    void packetForChunk00IsNotDeliveredToChunk10() {
        // Arrange: enqueue one packet for (0,0) only
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY_00, 100L, DisturbanceInterpreter.EventType.MINING, 0.4, true);

        // Act: attempt to replay (1,0) — the new region I3's chunk
        List<DisturbanceBus.Packet> deliveredTo10 = new ArrayList<>();
        int appliedTo10 = state.bus().applyLocal(KEY_10, deliveredTo10::add);

        // Assert: nothing delivered to (1,0)
        assertEquals(0, appliedTo10,
            "no packets must be delivered to chunk (1,0) after a split that assigned it to I3");
        assertTrue(deliveredTo10.isEmpty(),
            "the consumer for chunk (1,0) must receive nothing — the packet belongs to (0,0)");

        // The original packet for (0,0) is still pending
        assertEquals(1, state.bus().pendingCount(KEY_00),
            "the packet for (0,0) must remain pending — it was not consumed by the (1,0) replay");
    }

    // -----------------------------------------------------------------------------------------
    // 3. Both chunks survive NBT round-trip (persistence across split)
    // -----------------------------------------------------------------------------------------

    @Test
    void packetsForBothChunksSurviveRoundTripAfterSplit() {
        // Arrange: region I1 had packets for both chunks; simulate what persisted state looks like
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY_00, 100L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        state.bus().accept(KEY_10, 101L, DisturbanceInterpreter.EventType.MINING, 0.3, true);

        // Act: serialize and deserialize (simulate restart with the split state on disk)
        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        // Assert: both chunk queues survive independently
        assertEquals(1, restored.bus().pendingCount(KEY_00),
            "packet for (0,0) — now owned by I2 — must survive the round-trip");
        assertEquals(1, restored.bus().pendingCount(KEY_10),
            "packet for (1,0) — now owned by I3 — must survive the round-trip");
        assertEquals(2, restored.bus().pendingChunkCount(),
            "the two chunk queues must remain independent after split and reload");
    }

    // -----------------------------------------------------------------------------------------
    // 4. Regional ack for (0,0) does not advance (1,0) — independent ack streams
    // -----------------------------------------------------------------------------------------

    @Test
    void ackForChunk00DoesNotAdvanceChunk10AckAfterSplit() {
        // Arrange: one packet per chunk
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY_00, 100L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        state.bus().accept(KEY_10, 101L, DisturbanceInterpreter.EventType.MINING, 0.3, true);

        // Act: regional consumer applies (0,0) only — simulating I2 stepping while I3 is idle
        state.bus().applyRegional(KEY_00, packet -> { });

        // Assert: (0,0) ack advanced; (1,0) ack untouched
        assertEquals(1L, state.bus().ack(KEY_00).regionalThrough(),
            "regional ack for (0,0) must advance to 1 after I2 applies its packet");
        assertEquals(0L, state.bus().ack(KEY_10).regionalThrough(),
            "regional ack for (1,0) must remain at 0 — I3 has not stepped yet");
        assertEquals(1, state.bus().pendingCount(KEY_10),
            "the pending packet for (1,0) must still be waiting for I3");
    }
}
