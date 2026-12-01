package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase A2: the dirty integration queue records every substrate mutation, coalesces repeats and
 * preserves first-dirty order, without changing the production candidate set.
 */
class DirtyIntegrationQueueTest {

    @Test
    void createAndUpdateCoalesceIntoOneEntry() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        DirtyIntegrationQueue queue = new DirtyIntegrationQueue(boundary);
        ChunkPos pos = new ChunkPos(0, 0);

        boundary.createIfAbsent(pos, "test");
        boundary.recordInPlaceMutation(pos, "test");

        assertEquals(1, queue.size());
        assertEquals(2L, queue.observedEvents());
        DirtyIntegrationQueue.DirtyEntry entry = queue.entries().get(0);
        assertEquals(pos, entry.position());
        assertEquals(1L, entry.firstVersion());
        assertEquals(2L, entry.latestVersion());
        assertTrue(entry.types().contains(SubstrateMutationBoundary.MutationType.CREATED));
        assertTrue(entry.types().contains(SubstrateMutationBoundary.MutationType.UPDATED));
    }

    @Test
    void everyMutationTypeIsRecorded() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        DirtyIntegrationQueue queue = new DirtyIntegrationQueue(boundary);
        ChunkPos pos = new ChunkPos(1, 1);

        boundary.restore(pos, new SubstrateState(), "restore");
        boundary.markLoaded(pos, "load");
        boundary.markUnloaded(pos, "unload");
        boundary.remove(pos, "remove");

        Set<SubstrateMutationBoundary.MutationType> types = queue.entries().get(0).types();
        assertTrue(types.contains(SubstrateMutationBoundary.MutationType.RESTORED));
        assertTrue(types.contains(SubstrateMutationBoundary.MutationType.LOADED));
        assertTrue(types.contains(SubstrateMutationBoundary.MutationType.UNLOADED));
        assertTrue(types.contains(SubstrateMutationBoundary.MutationType.REMOVED));
    }

    @Test
    void drainReturnsFirstDirtyOrderAndClears() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        DirtyIntegrationQueue queue = new DirtyIntegrationQueue(boundary);
        ChunkPos a = new ChunkPos(5, 0);
        ChunkPos b = new ChunkPos(6, 0);
        ChunkPos c = new ChunkPos(7, 0);

        boundary.createIfAbsent(c, "test");
        boundary.createIfAbsent(a, "test");
        boundary.createIfAbsent(b, "test");
        boundary.recordInPlaceMutation(c, "test");

        List<ChunkPos> drained = queue.drain();

        assertEquals(List.of(c, a, b), drained);
        assertTrue(queue.isEmpty());
        assertEquals(0, queue.size());
        assertEquals(4L, queue.observedEvents(), "event count survives a drain");
        assertTrue(queue.entries().isEmpty());
    }

    @Test
    void removeDropsOnePositionOnly() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        DirtyIntegrationQueue queue = new DirtyIntegrationQueue(boundary);
        ChunkPos a = new ChunkPos(0, 0);
        ChunkPos b = new ChunkPos(1, 0);
        boundary.createIfAbsent(a, "test");
        boundary.createIfAbsent(b, "test");

        queue.remove(a);

        assertEquals(1, queue.size());
        assertFalse(queue.contains(a));
        assertTrue(queue.contains(b));
        queue.clear();
        assertTrue(queue.isEmpty());
    }

    @Test
    void detachStopsReceivingEvents() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        DirtyIntegrationQueue queue = new DirtyIntegrationQueue(boundary);
        boundary.createIfAbsent(new ChunkPos(0, 0), "test");
        assertEquals(1, queue.size());

        queue.detach();
        boundary.createIfAbsent(new ChunkPos(1, 0), "test");

        assertEquals(1, queue.size(), "no new entries after detach");
        assertEquals(1L, queue.observedEvents());
    }

    @Test
    void chunkTensionDataWiresTheQueueToItsBoundary() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(2, 3);

        data.getOrCreateSubstrateState(pos);

        assertEquals(1, data.getDirtyIntegrationCount());
        assertTrue(data.getDirtyIntegrationPositions().contains(pos));
        assertTrue(data.getDirtyIntegrationEventCount() >= 1L);

        List<ChunkPos> drained = data.drainDirtyIntegrationPositions();
        assertEquals(List.of(pos), drained);
        assertEquals(0, data.getDirtyIntegrationCount());
    }

    @Test
    void drainPresentFiltersRemovedPositions() throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos removed = new ChunkPos(0, 0);

        data.getOrCreateSubstrateState(removed);
        Thread.sleep(5L);
        data.pruneInactive(1L);
        assertNull(data.getSubstrateState(removed));

        ChunkPos kept = new ChunkPos(10, 10);
        data.getOrCreateSubstrateState(kept);

        List<ChunkPos> present = data.drainPresentDirtyIntegrationPositions();

        assertEquals(List.of(kept), present);
    }

    @Test
    void faultyExternalObserverDoesNotStarveTheQueue() {
        ChunkTensionData data = new ChunkTensionData();
        data.addSubstrateMutationObserver(event -> {
            throw new IllegalStateException("observer failure");
        });

        data.getOrCreateSubstrateState(new ChunkPos(0, 0));

        assertEquals(1, data.getDirtyIntegrationCount());
    }

    @Test
    void chunkTensionDataExposesEpochLifecycle() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(4, 4);
        data.getOrCreateSubstrateState(pos);

        IntegrationEpoch epoch = data.beginIntegrationEpoch(List.of(pos), 123L);
        assertSame(epoch, data.getActiveIntegrationEpoch());
        assertNull(data.getLastIntegrationEpoch());
        assertEquals(1L, epoch.epochId());
        assertEquals(123L, epoch.startedTick());
        assertEquals(0.0, epoch.frozenState(pos).getActivation(), 0.0);

        assertThrows(IllegalStateException.class,
            () -> data.beginIntegrationEpoch(List.of(pos), 124L),
            "a second epoch must not open while one is active");

        epoch.stageRemaining((position, snapshot) -> snapshot.get(position));
        epoch.commit((position, next) -> { }, 125L);
        data.finishIntegrationEpoch(epoch);

        assertNull(data.getActiveIntegrationEpoch());
        assertSame(epoch, data.getLastIntegrationEpoch());

        IntegrationEpoch open = data.beginIntegrationEpoch(List.of(pos), 126L);
        assertThrows(IllegalStateException.class, () -> data.finishIntegrationEpoch(open),
            "an open epoch must not be silently abandoned");
        assertSame(open, data.getActiveIntegrationEpoch());
        open.abort();
        data.finishIntegrationEpoch(open);
        assertEquals(2L, data.getLastIntegrationEpoch().epochId());
    }

    @Test
    void epochIdsIncreaseAcrossEpochs() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        IntegrationEpoch first = data.beginIntegrationEpoch(List.of(pos), 0L);
        first.stageRemaining((position, snapshot) -> snapshot.get(position));
        first.commit((position, next) -> { }, 0L);
        data.finishIntegrationEpoch(first);

        IntegrationEpoch second = data.beginIntegrationEpoch(List.of(pos), 0L);
        second.stageRemaining((position, snapshot) -> snapshot.get(position));
        second.commit((position, next) -> { }, 0L);
        data.finishIntegrationEpoch(second);

        assertEquals(first.epochId() + 1, second.epochId());
    }
}
