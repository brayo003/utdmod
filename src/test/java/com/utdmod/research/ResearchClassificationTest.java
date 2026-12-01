package com.utdmod.research;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Phase 9 telemetry-classification tests.
 *
 * <p>Forestry: a log that belongs to an already-broken tree keeps the reduced neighbouring-log
 * impulse class ({@code matureTree=false}) but must be labelled {@code felled_log}. Phase 8
 * reported grown-tree logs under {@code sapling_tree}; that label is reserved for a genuine
 * sapling-class event.
 *
 * <p>Exploration: the new {@link PerturbationType#EXPLORATION} pathway must contribute no
 * aspect vector. It is a substrate perturbation only; it must not silently alter mining,
 * forestry or combat aspect balances.
 */
class ResearchClassificationTest {

    @Test
    void initialGrownTreeLogIsLabelledMatureTree() {
        assertEquals("mature_tree", ResearchPerturbationBridge.resolveForestryDetail(true, null));
    }

    @Test
    void sameTreeLogIsLabelledFelledLogNotSapling() {
        assertEquals("felled_log",
            ResearchPerturbationBridge.resolveForestryDetail(false, "felled_log"),
            "Adjacent logs of an already-broken grown tree must not be reported as saplings");
    }

    @Test
    void genuineSaplingEventKeepsSaplingLabel() {
        assertEquals("sapling_tree", ResearchPerturbationBridge.resolveForestryDetail(false, null));
    }

    @Test
    void blankDetailFallsBackToClassDefault() {
        assertEquals("mature_tree", ResearchPerturbationBridge.resolveForestryDetail(true, "  "));
        assertEquals("sapling_tree", ResearchPerturbationBridge.resolveForestryDetail(false, ""));
    }

    @Test
    void explicitDetailAlwaysWins() {
        assertEquals("custom", ResearchPerturbationBridge.resolveForestryDetail(true, "custom"));
        assertEquals("custom", ResearchPerturbationBridge.resolveForestryDetail(false, "custom"));
    }

    @Test
    void explorationPerturbationExistsAndContributesNoAspects() {
        double[] vector = AspectContributionTable.forPerturbationType(PerturbationType.EXPLORATION);

        assertNotNull(vector);
        assertEquals(com.utdmod.tension.AspectType.COUNT, vector.length);
        for (int i = 0; i < vector.length; i++) {
            assertEquals(0.0, vector[i], 0.0,
                "EXPLORATION must not contribute aspect " + com.utdmod.tension.AspectType.values()[i]);
        }
    }

    @Test
    void movementAlsoRemainsAspectNeutral() {
        double[] movement = AspectContributionTable.forPerturbationType(PerturbationType.MOVEMENT);
        double[] exploration = AspectContributionTable.forPerturbationType(PerturbationType.EXPLORATION);

        assertArrayEquals(movement, exploration,
            "Exploration shares movement's aspect-neutral class so it cannot double-count aspects");
    }
}
