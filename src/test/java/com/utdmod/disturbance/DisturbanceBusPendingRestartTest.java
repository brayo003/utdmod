package com.utdmod.disturbance;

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
 * NBX-2.2 — Disturbance bus pending-packet restart test.
 *
 * <p>Verifies that three pending packets survive an NBT round-trip (simulating a server restart)
 * and are delivered in insertion order by {@code applyLocal}/{@code applyRegional}, with the bus
 * empty after all packets are retired.
 *
 * <p>Closes coverage gap D-04 from {@code OUTSTANDING_ISSUES_REGISTER.md}: headless coverage
 * of the {@link DisturbanceBus} serialize-deserialize-replay path.
 */
class DisturbanceBusPendingRestartTest {

    private static final String WORLD = "minecraft:overworld";
    private static final DisturbanceBus.Key KEY = new DisturbanceBus.Key(WORLD, 5, -3);

    @BeforeAll
    static void initGameVersion() {
        net.minecraft.SharedConstants.createGameVersion();
    }

    // -----------------------------------------------------------------------------------------
    // 1. Three pending packets survive NBT round-trip
    // -----------------------------------------------------------------------------------------

    @Test
    void threePendingPacketsSurviveNbtRoundTrip() {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY, 10L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        state.bus().accept(KEY, 11L, DisturbanceInterpreter.EventType.MINING, 0.3, false);
        state.bus().accept(KEY, 12L, DisturbanceInterpreter.EventType.FIRE, 0.8, true);

        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        assertEquals(3, restored.bus().pendingCount(KEY),
            "all three pending packets must survive the NBT round-trip");
        assertEquals(4L, restored.bus().nextSequence(KEY),
            "the next-sequence counter must be restored to 4 (one past the last assigned)");
    }

    // -----------------------------------------------------------------------------------------
    // 2. replayPending delivers in insertion order
    // -----------------------------------------------------------------------------------------

    @Test
    void localConsumerReceivesPacketsInInsertionOrder() {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY, 10L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        state.bus().accept(KEY, 11L, DisturbanceInterpreter.EventType.MINING, 0.3, false);
        state.bus().accept(KEY, 12L, DisturbanceInterpreter.EventType.FIRE, 0.8, true);

        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        List<Long> deliveredSequences = new ArrayList<>();
        restored.bus().applyLocal(KEY, packet -> deliveredSequences.add(packet.sequenceStart()));

        assertEquals(3, deliveredSequences.size(),
            "local consumer must receive all three packets");
        assertEquals(1L, deliveredSequences.get(0), "first delivered packet must have sequence 1");
        assertEquals(2L, deliveredSequences.get(1), "second delivered packet must have sequence 2");
        assertEquals(3L, deliveredSequences.get(2), "third delivered packet must have sequence 3");
    }

    @Test
    void regionalConsumerReceivesOnlyRegionalCounterPacketsInOrder() {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        // Packet 1: FORESTRY, regional=true  → regional consumer sees it
        state.bus().accept(KEY, 10L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        // Packet 2: MINING, regional=false   → regional consumer skips it
        state.bus().accept(KEY, 11L, DisturbanceInterpreter.EventType.MINING, 0.3, false);
        // Packet 3: FIRE, regional=true      → regional consumer sees it
        state.bus().accept(KEY, 12L, DisturbanceInterpreter.EventType.FIRE, 0.8, true);

        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        List<Long> regionalSequences = new ArrayList<>();
        restored.bus().applyRegional(KEY, packet -> regionalSequences.add(packet.sequenceStart()));

        assertEquals(2, regionalSequences.size(),
            "regional consumer must receive only the two regional-counter packets");
        assertEquals(1L, regionalSequences.get(0));
        assertEquals(3L, regionalSequences.get(1));
    }

    // -----------------------------------------------------------------------------------------
    // 3. Bus is empty after all packets are retired
    // -----------------------------------------------------------------------------------------

    @Test
    void busIsEmptyAfterBothConsumersApplyAndRetire() {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(KEY, 10L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        state.bus().accept(KEY, 11L, DisturbanceInterpreter.EventType.MINING, 0.3, false);
        state.bus().accept(KEY, 12L, DisturbanceInterpreter.EventType.FIRE, 0.8, true);

        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        // Both consumers must have applied before retire is meaningful
        restored.bus().applyRegional(KEY, packet -> { });
        restored.bus().applyLocal(KEY, packet -> { });
        int retired = restored.bus().retire(KEY);

        assertEquals(3, retired, "all three packets must be retired after both consumers apply");
        assertEquals(0, restored.bus().pendingCount(KEY),
            "pending queue must be empty after retire");
        assertTrue(restored.bus().energyInvariantHolds(), restored.bus().describe());
    }
}
