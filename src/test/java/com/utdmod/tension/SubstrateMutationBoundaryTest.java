package com.utdmod.tension;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase A1: the substrate mutation boundary is the only write path for field state, and every
 * write is observable, versioned and retention-classified without changing field semantics.
 */
class SubstrateMutationBoundaryTest {

    @Test
    void createEmitsTransientAndAdvancesVersion() {
        ChunkTensionData data = new ChunkTensionData();
        List<SubstrateMutationBoundary.MutationEvent> events = new ArrayList<>();
        data.addSubstrateMutationObserver(events::add);
        ChunkPos pos = new ChunkPos(1, 2);

        SubstrateState state = data.getOrCreateSubstrateState(pos);

        assertNotNull(state);
        assertEquals(1, events.size());
        assertEquals(SubstrateMutationBoundary.MutationType.CREATED, events.get(0).type());
        assertEquals(pos, events.get(0).position());
        assertEquals(SubstrateMutationBoundary.RetentionClass.TRANSIENT,
            events.get(0).retentionClass());
        assertTrue(events.get(0).statePresent());
        assertEquals(1L, data.getSubstrateMutationVersion());
        assertEquals(1L, data.getSubstrateMutationVersion(pos));
    }

    @Test
    void duplicateCreateIsAReadAndEmitsNothing() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        SubstrateState first = data.getOrCreateSubstrateState(pos);
        long version = data.getSubstrateMutationVersion();

        int[] events = {0};
        data.addSubstrateMutationObserver(event -> events[0]++);
        SubstrateState second = data.getOrCreateSubstrateState(pos);

        assertEquals(first, second);
        assertEquals(0, events[0]);
        assertEquals(version, data.getSubstrateMutationVersion());
    }

    @Test
    void replacementMarksLiveAndPreservesContinuity() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        ChunkPos pos = new ChunkPos(3, 3);
        SubstrateState first = boundary.createIfAbsent(pos, "test");
        List<SubstrateMutationBoundary.MutationEvent> events = new ArrayList<>();
        boundary.addObserver(events::add);

        SubstrateState next = new SubstrateState(0.4, 0.2, 0.0, 0.1, 0.05);
        SubstrateState previous = boundary.replace(pos, next, "integration_apply");

        assertSame(first, previous);
        assertSame(next, boundary.get(pos));
        assertEquals(1, events.size());
        assertEquals(SubstrateMutationBoundary.MutationType.UPDATED, events.get(0).type());
        assertEquals(SubstrateMutationBoundary.RetentionClass.LIVE,
            boundary.retentionOf(pos));
    }

    @Test
    void unloadRetainsAndReloadRestoresLiveClass() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(4, 4);
        data.getOrCreateSubstrateState(pos);
        List<SubstrateMutationBoundary.MutationEvent> events = new ArrayList<>();
        data.addSubstrateMutationObserver(events::add);

        data.onChunkUnloaded(pos);

        assertEquals(SubstrateMutationBoundary.RetentionClass.DORMANT,
            data.getSubstrateRetentionClass(pos));
        assertEquals(SubstrateMutationBoundary.MutationType.UNLOADED, events.get(0).type());
        assertNotNull(data.getSubstrateState(pos), "unload must retain the field state");

        // Duplicate unload of an already-dormant state is a no-op notification.
        int afterFirstUnload = events.size();
        data.onChunkUnloaded(pos);
        assertEquals(afterFirstUnload, events.size(), "duplicate unload emits nothing");

        int before = events.size();
        // A load without an existing state is not a substrate mutation.
        data.onChunkLoaded(new ChunkPos(99, 99), null);
        assertEquals(before, events.size());

        data.onChunkLoaded(pos, null);
        assertEquals(SubstrateMutationBoundary.RetentionClass.LIVE,
            data.getSubstrateRetentionClass(pos));
        assertEquals(SubstrateMutationBoundary.MutationType.LOADED,
            events.get(events.size() - 1).type());

        // Duplicate load of an already-live state is a no-op notification.
        int afterFirstLoad = events.size();
        data.onChunkLoaded(pos, null);
        assertEquals(afterFirstLoad, events.size(), "duplicate load emits nothing");
    }

    @Test
    void persistenceRestoreIsDormantAndObservable() {
        ChunkTensionData original = new ChunkTensionData();
        ChunkPos first = new ChunkPos(0, 0);
        ChunkPos second = new ChunkPos(1, 0);
        original.getOrCreateSubstrateState(first);
        original.getOrCreateSubstrateState(second);

        ChunkTensionData loaded = ChunkTensionData.fromNbt(original.writeNbt(new NbtCompound()));

        assertEquals(SubstrateMutationBoundary.RetentionClass.DORMANT,
            loaded.getSubstrateRetentionClass(first));
        assertEquals(SubstrateMutationBoundary.RetentionClass.DORMANT,
            loaded.getSubstrateRetentionClass(second));
        assertEquals(2L, loaded.getSubstrateMutationVersion());
        assertEquals(2, loaded.getSubstrateRetentionCounts()
            .get(SubstrateMutationBoundary.RetentionClass.DORMANT));
        assertEquals(0, loaded.getSubstrateRetentionCounts()
            .get(SubstrateMutationBoundary.RetentionClass.LIVE));
    }

    @Test
    void pruneEmitsRemovalAndDropsRetentionBookkeeping() throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(7, 7);
        data.getOrCreateSubstrateState(pos);
        List<SubstrateMutationBoundary.MutationEvent> events = new ArrayList<>();
        data.addSubstrateMutationObserver(events::add);

        Thread.sleep(5L);
        int removed = data.pruneInactive(1L);

        assertEquals(1, removed);
        assertNull(data.getSubstrateState(pos));
        assertNull(data.getSubstrateRetentionClass(pos));
        assertEquals(SubstrateMutationBoundary.MutationType.REMOVED,
            events.get(events.size() - 1).type());
        assertEquals(0, data.getSubstrateRetentionCounts().values().stream()
            .mapToInt(Integer::intValue).sum());
    }

    @Test
    void readOnlyViewsRejectStructuralMutation() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(2, 2);
        data.getOrCreateSubstrateState(pos);

        Map<ChunkPos, SubstrateState> view = data.getSubstrateStatesView();
        assertThrows(UnsupportedOperationException.class,
            () -> view.put(new ChunkPos(9, 9), new SubstrateState()));
        assertThrows(UnsupportedOperationException.class, view::clear);
        assertThrows(UnsupportedOperationException.class,
            () -> data.getActiveChunkPositions().add(new ChunkPos(9, 9)));
    }

    @Test
    void faultyObserverCannotAbortMutation() {
        ChunkTensionData data = new ChunkTensionData();
        List<SubstrateMutationBoundary.MutationEvent> observed = new ArrayList<>();
        data.addSubstrateMutationObserver(event -> {
            throw new IllegalStateException("observer failure");
        });
        data.addSubstrateMutationObserver(observed::add);

        SubstrateState state = data.getOrCreateSubstrateState(new ChunkPos(5, 5));

        assertNotNull(state);
        assertEquals(1, observed.size());
        assertEquals(1, data.getSubstrateStatesView().size());
    }

    @Test
    void repeatedReplacementIncrementsVersionEachTime() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        ChunkPos pos = new ChunkPos(0, 0);
        boundary.createIfAbsent(pos, "test");
        boundary.replace(pos, new SubstrateState(0.1, 0.0, 0.0, 0.0, 0.0), "test");
        long afterFirst = boundary.currentVersion();
        boundary.replace(pos, new SubstrateState(0.2, 0.0, 0.0, 0.0, 0.0), "test");

        assertEquals(afterFirst + 1, boundary.currentVersion());
        assertEquals(boundary.currentVersion(), boundary.versionOf(pos));
    }

    @Test
    void inPlaceMutationIsObservableAtTheBoundary() {
        SubstrateMutationBoundary boundary = new SubstrateMutationBoundary();
        ChunkPos pos = new ChunkPos(0, 0);
        boundary.createIfAbsent(pos, "test");
        List<SubstrateMutationBoundary.MutationEvent> events = new ArrayList<>();
        boundary.addObserver(events::add);

        boundary.recordInPlaceMutation(pos, "in_place_field_update");

        assertEquals(1, events.size());
        assertEquals(SubstrateMutationBoundary.MutationType.UPDATED, events.get(0).type());
        assertEquals(SubstrateMutationBoundary.RetentionClass.TRANSIENT,
            events.get(0).retentionClass());
    }

    @Test
    void baselineSetterNotifiesAttachedListener() {
        SubstrateState state = new SubstrateState();
        int[] notifications = {0};
        state.setMutationListener(() -> notifications[0]++);

        state.setBaseline(0.3);

        assertEquals(1, notifications[0]);
        assertEquals(0.3, state.getBaseline(), 0.0);
    }

    @Test
    void separateWorldContainersHaveIndependentVersionStreams() {
        ChunkTensionData overworld = new ChunkTensionData();
        ChunkTensionData nether = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        overworld.getOrCreateSubstrateState(pos);
        overworld.getOrCreateSubstrateState(new ChunkPos(1, 0));
        nether.getOrCreateSubstrateState(pos);

        assertEquals(2L, overworld.getSubstrateMutationVersion());
        assertEquals(1L, nether.getSubstrateMutationVersion());
        assertFalse(overworld.getSubstrateStatesView() == nether.getSubstrateStatesView());
    }
}
