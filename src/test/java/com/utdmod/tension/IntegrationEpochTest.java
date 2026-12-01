package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase A2: the integration epoch freezes tick-start input, stages next states without applying
 * them, supports a resumable cursor, and commits atomically only when fully staged.
 *
 * <p>These tests exercise the contract directly; they do not require a live {@link
 * net.minecraft.server.world.ServerWorld}.
 */
class IntegrationEpochTest {

    private static SubstrateState state(double activation) {
        return new SubstrateState(activation, 0.0, 0.0, 0.0, 0.0);
    }

    private static List<ChunkPos> positions(int count) {
        List<ChunkPos> out = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            out.add(new ChunkPos(i, 0));
        }
        return out;
    }

    @Test
    void freezeCopiesLiveValuesAndAddsAbsentCandidates() {
        ChunkPos a = new ChunkPos(0, 0);
        ChunkPos b = new ChunkPos(1, 0);
        ChunkPos absent = new ChunkPos(2, 0);

        SubstrateState liveA = state(0.3);
        Map<ChunkPos, SubstrateState> live = new HashMap<>();
        live.put(a, liveA);
        live.put(b, state(0.6));

        IntegrationEpoch epoch = IntegrationEpoch.freeze(7L, List.of(a, b, absent), live, 100L);

        assertEquals(3, epoch.candidateCount());
        assertEquals(3, epoch.snapshotSize());
        assertEquals(0.3, epoch.frozenState(a).getActivation(), 0.0);
        assertNotNull(epoch.frozenState(absent), "absent candidate gets a default state");
        assertEquals(0.0, epoch.frozenState(absent).getActivation(), 0.0);

        // The snapshot is a value copy: later live mutation must not leak into it.
        liveA.setBaseline(0.9);
        assertEquals(0.0, epoch.frozenState(a).getBaseline(), 0.0,
            "frozen baseline must not follow the live object");

        // Replacing the live map entry must not affect the frozen map either.
        live.put(a, state(0.95));
        assertEquals(0.3, epoch.frozenState(a).getActivation(), 0.0);
    }

    @Test
    void frozenViewAndAsMapRejectStructuralMutation() {
        ChunkPos a = new ChunkPos(0, 0);
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, List.of(a), Map.of(), 0L);

        assertThrows(UnsupportedOperationException.class,
            () -> epoch.frozenView().put(new ChunkPos(9, 9), state(1.0)));
        assertThrows(UnsupportedOperationException.class, () -> epoch.frozenView().clear());

        epoch.stage(1, (pos, snapshot) -> {
            assertThrows(UnsupportedOperationException.class,
                () -> snapshot.asMap().put(new ChunkPos(9, 9), state(1.0)));
            return state(1.0);
        });
    }

    @Test
    void stagingHonoursBudgetAndTracksCursorAndSlices() {
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, positions(5), Map.of(), 0L);

        assertEquals(2, epoch.stage(2, (pos, snapshot) -> state(1.0)));
        assertEquals(2, epoch.stagedCount());
        assertEquals(3, epoch.remaining());
        assertEquals(2, epoch.cursor());
        assertEquals(1, epoch.slices());
        assertFalse(epoch.isComplete());

        assertEquals(2, epoch.stage(2, (pos, snapshot) -> state(1.0)));
        assertEquals(1, epoch.remaining());
        assertEquals(2, epoch.slices());

        assertEquals(1, epoch.stageRemaining((pos, snapshot) -> state(1.0)));
        assertTrue(epoch.isComplete());
        assertEquals(5, epoch.stagedCount());
        assertEquals(3, epoch.slices());

        assertEquals(0, epoch.stageRemaining((pos, snapshot) -> state(1.0)),
            "a completed cursor stages nothing more");
        assertEquals(3, epoch.slices(), "empty stages do not count as slices");
    }

    @Test
    void nullStageResultMarksSkippedButStillAdvances() {
        List<ChunkPos> candidates = positions(4);
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, candidates, Map.of(), 0L);

        epoch.stageRemaining((pos, snapshot) -> pos.x == 1 ? null : state(1.0));

        assertTrue(epoch.isComplete());
        assertEquals(3, epoch.stagedCount());
        assertEquals(1, epoch.skippedCount());
        assertEquals(1, epoch.skippedPositions().size());
        assertTrue(epoch.skippedPositions().contains(new ChunkPos(1, 0)));
    }

    @Test
    void commitRequiresAFullyStagedEpoch() {
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, positions(3), Map.of(), 0L);
        epoch.stage(1, (pos, snapshot) -> state(1.0));

        IllegalStateException error = assertThrows(IllegalStateException.class,
            () -> epoch.commit((pos, next) -> { }, 10L));
        assertTrue(error.getMessage().contains("2 unprocessed"),
            "error must report the remaining count: " + error.getMessage());
        assertEquals(IntegrationEpoch.State.OPEN, epoch.state());
    }

    @Test
    void commitAppliesEveryStagedStateExactlyOnce() {
        List<ChunkPos> candidates = positions(4);
        IntegrationEpoch epoch = IntegrationEpoch.freeze(9L, candidates, Map.of(), 5L);
        epoch.stageRemaining((pos, snapshot) -> state(pos.x + 1.0));

        Map<ChunkPos, Integer> applied = new HashMap<>();
        IntegrationEpoch.Result result = epoch.commit(
            (pos, next) -> applied.merge(pos, 1, Integer::sum), 42L);

        assertEquals(4, applied.size());
        for (Integer count : applied.values()) {
            assertEquals(1, count);
        }
        assertEquals(IntegrationEpoch.State.COMMITTED, epoch.state());
        assertEquals(9L, result.epochId());
        assertEquals(4, result.candidates());
        assertEquals(4, result.staged());
        assertEquals(0, result.skipped());
        assertEquals(42L, result.committedTick());
        assertEquals(5L, result.startedTick());
        assertEquals(42L, epoch.committedTick());
        assertEquals(1, epoch.slices());
    }

    @Test
    void commitIsDeterministicAndPassesStagedValuesThrough() {
        List<ChunkPos> candidates = positions(6);

        List<ChunkPos> orderA = new ArrayList<>();
        Map<ChunkPos, Double> valuesA = new HashMap<>();
        IntegrationEpoch epochA = IntegrationEpoch.freeze(1L, candidates, Map.of(), 0L);
        epochA.stageRemaining((pos, snapshot) -> state(pos.x * 0.25));
        epochA.commit((pos, next) -> {
            orderA.add(pos);
            valuesA.put(pos, next.getActivation());
        }, 0L);

        List<ChunkPos> orderB = new ArrayList<>();
        Map<ChunkPos, Double> valuesB = new HashMap<>();
        IntegrationEpoch epochB = IntegrationEpoch.freeze(2L, candidates, Map.of(), 0L);
        epochB.stageRemaining((pos, snapshot) -> state(pos.x * 0.25));
        epochB.commit((pos, next) -> {
            orderB.add(pos);
            valuesB.put(pos, next.getActivation());
        }, 0L);

        assertEquals(orderA, orderB, "same snapshot must commit in the same order");
        assertEquals(valuesA, valuesB);
        assertEquals(candidates.size(), orderA.size());
    }

    @Test
    void abortDiscardsStagedStateAndClosesTheEpoch() {
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, positions(3), Map.of(), 0L);
        epoch.stage(2, (pos, snapshot) -> state(1.0));

        epoch.abort();

        assertEquals(IntegrationEpoch.State.ABORTED, epoch.state());
        assertEquals(0, epoch.stagedCount());
        assertThrows(IllegalStateException.class,
            () -> epoch.commit((pos, next) -> { }, 1L));
        assertThrows(IllegalStateException.class,
            () -> epoch.stage(1, (pos, snapshot) -> state(1.0)));
        assertThrows(IllegalStateException.class, epoch::abort);
    }

    @Test
    void stagerFailureLeavesCursorRetryable() {
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, positions(2), Map.of(), 0L);

        assertThrows(IllegalStateException.class,
            () -> epoch.stageRemaining((pos, snapshot) -> {
                throw new IllegalStateException("boom");
            }));

        assertEquals(0, epoch.cursor(), "a failing stager must not advance the cursor");
        assertEquals(0, epoch.slices());

        epoch.stageRemaining((pos, snapshot) -> state(1.0));
        assertTrue(epoch.isComplete());
        assertEquals(2, epoch.stagedCount());
    }

    @Test
    void duplicateCandidatesAreCountedNotDeduplicated() {
        ChunkPos a = new ChunkPos(0, 0);
        IntegrationEpoch epoch = IntegrationEpoch.freeze(1L, List.of(a, a), Map.of(), 0L);

        assertEquals(2, epoch.candidateCount(), "duplicate candidates must be preserved");

        int[] invocations = {0};
        epoch.stageRemaining((pos, snapshot) -> {
            invocations[0]++;
            return state(1.0);
        });

        assertEquals(2, invocations[0], "the stager must run once per supplied candidate");
        assertEquals(2, epoch.cursor());
        assertEquals(1, epoch.stagedCount(), "the staged map is keyed by position");
    }

    @Test
    void freshEpochIsOpenAndNotCommitted() {
        IntegrationEpoch epoch = IntegrationEpoch.freeze(3L, positions(1), Map.of(), 17L);

        assertEquals(IntegrationEpoch.State.OPEN, epoch.state());
        assertEquals(3L, epoch.epochId());
        assertEquals(17L, epoch.startedTick());
        assertEquals(-1L, epoch.committedTick());
        assertEquals(0, epoch.cursor());
        assertEquals(1, epoch.remaining());
        assertFalse(epoch.isComplete());
        assertNull(epoch.frozenState(new ChunkPos(99, 99)));
    }
}
