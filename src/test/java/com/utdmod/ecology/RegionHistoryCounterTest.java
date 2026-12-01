package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

/**
 * Regional-history counter classification and isolation.
 *
 * <p>Counters: {@code treesCut}, {@code blocksMined}, {@code animalsKilled},
 * {@code cropsHarvested}, {@code firesStarted}, {@code structuresBuilt}. The last two were
 * unsupported through Phase 8; Phase 9 wires them through the post-use verification queues in
 * {@code TensionEvents} (the count is incremented only after the next tick observes the world
 * change). These tests cover the counter/identity semantics; the event wiring itself is validated
 * in the Fabric server stage.
 *
 * <p>Durable cross-restart history is provided by {@code RegionPersistentState}; see
 * {@code RegionPersistentStateTest} for the NBT round-trip.
 */
class RegionHistoryCounterTest {

    @Test
    void animalKillIncrementsExactlyOnceAndNothingElse() {
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9001, 0);

        history.recordAnimalKilled();

        assertEquals(1, history.getAnimalsKilled());
        assertEquals(0, history.getTreesCut());
        assertEquals(0, history.getBlocksMined());
        assertEquals(0, history.getCropsHarvested());
        assertEquals(0, history.getFiresStarted());
        assertEquals(0, history.getStructuresBuilt());
    }

    @Test
    void cropHarvestIncrementsExactlyOnceAndNothingElse() {
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9002, 0);

        history.recordCropHarvested();

        assertEquals(1, history.getCropsHarvested());
        assertEquals(0, history.getAnimalsKilled());
        assertEquals(0, history.getTreesCut());
        assertEquals(0, history.getBlocksMined());
        assertEquals(0, history.getFiresStarted());
        assertEquals(0, history.getStructuresBuilt());
    }

    @Test
    void treeCutAndBlockMinedRemainDistinct() {
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9003, 0);

        history.recordTreeCut();
        history.recordBlocksMined();
        history.recordBlocksMined();

        assertEquals(1, history.getTreesCut());
        assertEquals(2, history.getBlocksMined());
        assertEquals(0, history.getAnimalsKilled());
        assertEquals(0, history.getCropsHarvested());
    }

    @Test
    void fireAndStructureCountersIncrementIndependently() {
        RegionHistory history = RegionEcologyManager.getOrCreateHistory(9004, 0);

        history.recordFireStarted();
        history.recordStructureBuilt();
        history.recordStructureBuilt();

        assertEquals(1, history.getFiresStarted());
        assertEquals(2, history.getStructuresBuilt());
        assertEquals(0, history.getTreesCut());
        assertEquals(0, history.getBlocksMined());
        assertEquals(0, history.getAnimalsKilled());
        assertEquals(0, history.getCropsHarvested());
    }

    @Test
    void countersAreIndependentPerIdentity() {
        RegionHistory first = RegionEcologyManager.getOrCreateHistory(9010, 0);
        RegionHistory second = RegionEcologyManager.getOrCreateHistory(9011, 0);

        first.recordAnimalKilled();
        first.recordAnimalKilled();
        second.recordCropHarvested();

        assertEquals(2, first.getAnimalsKilled());
        assertEquals(0, first.getCropsHarvested());
        assertEquals(0, second.getAnimalsKilled());
        assertEquals(1, second.getCropsHarvested());
    }

    @Test
    void copyPreservesCountersForExplicitLineage() {
        RegionHistory history = new RegionHistory();
        history.recordTreeCut();
        history.recordBlocksMined();
        history.recordAnimalKilled();
        history.recordCropHarvested();
        history.recordFireStarted();
        history.recordStructureBuilt();
        history.setAge(12);

        RegionHistory copy = history.copy();

        assertEquals(1, copy.getTreesCut());
        assertEquals(1, copy.getBlocksMined());
        assertEquals(1, copy.getAnimalsKilled());
        assertEquals(1, copy.getCropsHarvested());
        assertEquals(1, copy.getFiresStarted());
        assertEquals(1, copy.getStructuresBuilt());
        assertEquals(12, copy.getAge());
    }

    @Test
    void identityTransitionDoesNotTransferCountsToFreshSibling() {
        RegionHistory predecessor = RegionEcologyManager.getOrCreateHistory(9020, 0);
        predecessor.recordTreeCut();
        predecessor.recordTreeCut();

        // A split sibling receives a fresh identity and therefore a fresh zero history.
        RegionHistory sibling = RegionEcologyManager.getOrCreateHistory(9021, 0);

        assertEquals(2, predecessor.getTreesCut());
        assertEquals(0, sibling.getTreesCut(),
            "History is keyed by identity and must not leak to a new sibling");
    }

    @Test
    void historyStateIsTargetedAndDefensive() {
        RegionHistory created = RegionEcologyManager.getOrCreateHistory(9100, 0);
        created.recordTreeCut();

        RegionHistory read = RegionEcologyManager.historyState(9100);
        assertEquals(1, read.getTreesCut());

        // Mutating the returned copy must not reach the stored history (D4 defensive copy).
        read.recordTreeCut();
        assertEquals(1, RegionEcologyManager.historyState(9100).getTreesCut(),
            "historyState must return a defensive copy, not a live reference");

        assertNull(RegionEcologyManager.historyState(999999),
            "an unknown identity has no history, so the targeted lookup returns null");
    }
}
