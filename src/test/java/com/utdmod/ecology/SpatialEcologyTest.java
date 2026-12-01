package com.utdmod.ecology;

import com.utdmod.ecology.SuccessionModel.Stage;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Tests for the pure spatial-ecology layer: local severity, region-wide aggregation (mosaics), the
 * transition-zone blend, and the bounded neighbour-influence terms.
 *
 * <p>These are the world-free parts of spec PART IV C1–C4. They pin down that:
 * <ul>
 *   <li>one region can summarise several local conditions (mosaic) without any unit duplicating
 *       the regional counters;</li>
 *   <li>a boundary between different conditions forms gradually, and the interior of a uniform
 *       area is not artificially gradiented;</li>
 *   <li>neighbour influence is bounded, so it attenuates instead of cascading.</li>
 * </ul>
 */
class SpatialEcologyTest {

    // ---------------------------------------------------------------------------------------------
    // Severity and aggregation (mosaic)
    // ---------------------------------------------------------------------------------------------

    @Test
    void severityIsZeroForHealthyRecoveredAndMature() {
        assertEquals(0.0, SpatialEcology.severity(null), 1e-12);
        assertEquals(0.0, SpatialEcology.severity(new SuccessionState()), 1e-12);

        SuccessionState mature = new SuccessionState();
        mature.setStage(Stage.ANCIENT);
        mature.setDegradationProgress(3.0);
        assertEquals(0.0, SpatialEcology.severity(mature), 1e-12,
            "a mature condition is not degraded regardless of stale progress fields");
    }

    @Test
    void severityIsRelievedByRecoveryProgress() {
        SuccessionState state = new SuccessionState();
        state.setDegradationProgress(3.0);
        state.setRecoveryProgress(1.0);
        assertEquals(2.0, SpatialEcology.severity(state), 1e-12,
            "recovery genuinely lowers severity rather than being ignored");
    }

    @Test
    void summarizeAggregatesLocalUnitsIntoARegionWideSummary() {
        List<LocalEcologyState> units = new ArrayList<>();
        units.add(unit(new SuccessionState()));
        units.add(unit(degraded(2.0, 0.6, 0.5)));
        units.add(unit(degraded(2.0, 0.6, 0.5)));

        SpatialEcology.Summary summary = SpatialEcology.summarize(units);
        assertEquals(3, summary.units());
        assertEquals((0.0 + 2.0 + 2.0) / 3.0, summary.meanSeverity(), 1e-9);
        assertEquals((1.0 + 0.6 + 0.6) / 3.0, summary.meanVegetation(), 1e-9);
        assertEquals((1.0 + 0.5 + 0.5) / 3.0, summary.meanRegeneration(), 1e-9);
        assertEquals(Stage.DEGRADED, summary.dominant(),
            "the most frequent local stage becomes the region's dominant condition");
    }

    @Test
    void summarizeBreaksTiesDeterministicallyByOrdinal() {
        List<LocalEcologyState> units = new ArrayList<>();
        units.add(unit(new SuccessionState()));          // HEALTHY
        units.add(unit(degradeTo(2.0)));                 // DEGRADED

        // Both appear once; the earlier-ordinal stage must win, independent of iteration order.
        assertEquals(Stage.HEALTHY, SpatialEcology.summarize(units).dominant());
    }

    @Test
    void summarizeOfEmptyOrNullIsTheNeutralSummary() {
        assertSame(SpatialEcology.EMPTY_SUMMARY, SpatialEcology.summarize(null));
        assertSame(SpatialEcology.EMPTY_SUMMARY, SpatialEcology.summarize(new ArrayList<>()));
        assertEquals(0, SpatialEcology.EMPTY_SUMMARY.units());
        assertEquals(Stage.HEALTHY, SpatialEcology.EMPTY_SUMMARY.dominant());
    }

    @Test
    void summarizeIgnoresNullUnits() {
        List<LocalEcologyState> units = new ArrayList<>();
        units.add(null);
        units.add(unit(new SuccessionState()));
        SpatialEcology.Summary summary = SpatialEcology.summarize(units);
        assertEquals(1, summary.units());
        assertEquals(0.0, summary.meanSeverity(), 1e-12);
    }

    // ---------------------------------------------------------------------------------------------
    // Transition zones
    // ---------------------------------------------------------------------------------------------

    @Test
    void loneDisturbedChunkSurroundedByHealthyGroundRelaxesTowardRecovery() {
        SuccessionState own = degradeTo(3.0);
        // All four neighbours are untouched (severity 0).
        Stage effective = SpatialEcology.effectiveStage(
            own, new double[] {0, 0, 0, 0}, SpatialEcology.DEFAULT_NEIGHBOUR_WEIGHT);

        assertTrue(effective.isRecovery(),
            "a disturbed chunk with healthy surroundings relaxes toward recovery");
        assertEquals(Stage.DEVELOPING_RECOVERY, effective);
    }

    @Test
    void interiorOfAUniformClearingKeepsItsOwnStage() {
        SuccessionState own = degradeTo(2.5);
        Stage effective = SpatialEcology.effectiveStage(
            own, new double[] {2.5, 2.5, 2.5, 2.5}, SpatialEcology.DEFAULT_NEIGHBOUR_WEIGHT);

        assertEquals(own.stage(), effective,
            "uniformly disturbed neighbours must not paint an artificial gradient inside a clearing");
    }

    @Test
    void leadingEdgeOfDisturbanceIntoHealthyVegetationIsAMilderDegradationStage() {
        SuccessionState own = new SuccessionState(); // HEALTHY, severity 0
        // Neighbours are fully FRACTURED (severity 4).
        Stage effective = SpatialEcology.effectiveStage(
            own, new double[] {4, 4, 4, 4}, SpatialEcology.DEFAULT_NEIGHBOUR_WEIGHT);

        assertTrue(effective.isDegradation());
        assertEquals(Stage.EARLY_DISTURBANCE, effective,
            "the boundary takes a milder stage than the FRACTURED neighbour, forming a leading edge");
        assertTrue(effective.index() < Stage.FRACTURED.index());
    }

    @Test
    void neighbourhoodOrderDoesNotChangeTheEffectiveStage() {
        SuccessionState own = degradeTo(2.0);
        Stage a = SpatialEcology.effectiveStage(own, new double[] {0, 4, 0, 4}, 0.35);
        Stage b = SpatialEcology.effectiveStage(own, new double[] {4, 0, 4, 0}, 0.35);
        assertEquals(a, b, "the blend depends on the neighbourhood mean, not its ordering");
    }

    @Test
    void matureUnitIsNeverBlended() {
        SuccessionState ancient = new SuccessionState();
        ancient.setStage(Stage.ANCIENT);
        Stage effective = SpatialEcology.effectiveStage(
            ancient, new double[] {4, 4, 4, 4}, 1.0);
        assertEquals(Stage.ANCIENT, effective,
            "maturity is a stable condition; neighbours cannot degrade it");
    }

    @Test
    void noNeighbourInformationLeavesTheStageUnchanged() {
        SuccessionState own = degradeTo(3.0);
        assertEquals(own.stage(), SpatialEcology.effectiveStage(own, null, 0.35));
        assertEquals(own.stage(), SpatialEcology.effectiveStage(own, new double[0], 0.35));
    }

    @Test
    void degradedNeighboursNeverMakeAUnitHealthierAndHealthyNeighboursNeverMakeItWorse() {
        SuccessionState own = degradeTo(2.0);
        Stage worse = SpatialEcology.effectiveStage(own, new double[] {4, 4, 4, 4}, 0.35);
        Stage better = SpatialEcology.effectiveStage(own, new double[] {0, 0, 0, 0}, 0.35);

        assertTrue(worse.index() >= own.stage().index() || worse.isDegradation(),
            "more degraded neighbours cannot reduce severity");
        assertTrue(better.isRecovery(), "healthier neighbours cannot increase severity");
    }

    // ---------------------------------------------------------------------------------------------
    // Bounded neighbour influence
    // ---------------------------------------------------------------------------------------------

    @Test
    void recoverySupportIsWeightedAndBounded() {
        assertEquals(0.0, SpatialEcology.neighbourRecoverySupport(null, 0.35), 1e-12);
        assertEquals(0.0, SpatialEcology.neighbourRecoverySupport(new double[0], 0.35), 1e-12);
        assertEquals(0.35, SpatialEcology.neighbourRecoverySupport(
            new double[] {1, 1, 1, 1}, 0.35), 1e-12);
        assertEquals(SpatialEcology.NEIGHBOUR_INFLUENCE_MAX, SpatialEcology.neighbourRecoverySupport(
            new double[] {1, 1, 1, 1}, 1.0), 1e-12,
            "a neighbour may never contribute more than the influence cap");
    }

    @Test
    void disturbancePressureIsNormalisedAndBounded() {
        assertEquals(0.0, SpatialEcology.neighbourDisturbance(null, 0.35), 1e-12);
        // Severity 4 == MAX_PROGRESS normalises to 1.0, then * 0.35.
        assertEquals(0.35, SpatialEcology.neighbourDisturbance(
            new double[] {4, 4, 4, 4}, 0.35), 1e-9);
        assertEquals(SpatialEcology.NEIGHBOUR_INFLUENCE_MAX, SpatialEcology.neighbourDisturbance(
            new double[] {4, 4, 4, 4}, 1.0), 1e-12);
    }

    @Test
    void influenceUsesAtMostMaxNeighboursSoCostAndContributionAreBounded() {
        // Beyond MAX_NEIGHBOURS the extra values are ignored: the first four (all 4.0) decide.
        double[] eight = {4, 4, 4, 4, 0, 0, 0, 0};
        assertEquals(0.35, SpatialEcology.neighbourDisturbance(eight, 0.35), 1e-9);
        assertEquals(SpatialEcology.MAX_NEIGHBOURS, 4);
    }

    @Test
    void nonFiniteNeighbourValuesAreIgnored() {
        double value = SpatialEcology.neighbourRecoverySupport(
            new double[] {Double.NaN, 0.5, Double.POSITIVE_INFINITY}, 1.0);
        assertEquals(0.5, value, 1e-12, "only the finite neighbour contributes");
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------------------------

    private static LocalEcologyState unit(SuccessionState succession) {
        LocalEcologyState local = new LocalEcologyState();
        copyInto(succession, local.succession());
        return local;
    }

    private static SuccessionState degraded(double progress, double vegetation, double regeneration) {
        SuccessionState state = new SuccessionState();
        state.setDegradationProgress(progress);
        state.setStage(SuccessionModel.degradationStageFor(progress));
        state.setVegetationCondition(vegetation);
        state.setRegenerationPotential(regeneration);
        return state;
    }

    private static SuccessionState degradeTo(double progress) {
        SuccessionState state = new SuccessionState();
        state.setDegradationProgress(progress);
        state.setStage(SuccessionModel.degradationStageFor(progress));
        return state;
    }

    private static void copyInto(SuccessionState from, SuccessionState to) {
        to.setStage(from.stage());
        to.setDegradationProgress(from.degradationProgress());
        to.setRecoveryProgress(from.recoveryProgress());
        to.setGroundDisturbance(from.groundDisturbance());
        to.setVegetationCondition(from.vegetationCondition());
        to.setRegenerationPotential(from.regenerationPotential());
        to.setEcologicalStability(from.ecologicalStability());
        to.setLastSuccessionUpdate(from.lastSuccessionUpdate());
    }
}
