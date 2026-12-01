package com.utdmod.environment;

import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** AWE-2 process behaviour, bounds, accounting and determinism (E1–E13 at the model level). */
class EnvironmentalProcessTest {

    private static EnvironmentalState state(double p, double g, double hs, double v,
                                            double n, double l) {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(p, g, hs, v, n, l, 0.0);
        return state;
    }

    private static double cover(EnvironmentalState s) {
        return s.totalCover();
    }

    // ---- E1 -----------------------------------------------------------------------------------

    @Test
    void e1EmptyEnvironmentIsAnExactFixedPoint() {
        EnvironmentalState s = state(0, 0, 0, 0, 0, 0);
        for (int i = 0; i < 1000; i++) {
            EnvironmentalProcess.FluxReport report =
                EnvironmentalProcess.step(s, EnvironmentContext.barren(), 1.0);
            assertEquals(0.0, report.growth(), 0.0);
            assertEquals(0.0, report.mortality(), 0.0);
            assertEquals(0.0, report.decomposed(), 0.0);
        }
        for (double value : s.toArray()) {
            assertEquals(0.0, value, 0.0);
        }
    }

    // ---- E2 -----------------------------------------------------------------------------------

    @Test
    void e2SuitableEnvironmentGrowsAndRemainsBounded() {
        EnvironmentalState s = state(0.10, 0.15, 0.05, 0.05, 0.70, 0.10);
        double start = cover(s);
        double totalGrowth = 0.0;
        for (int i = 0; i < 1200; i++) {
            totalGrowth += EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5).growth();
            assertTrue(s.isValid());
            assertTrue(cover(s) <= 1.0 + 1e-12);
        }
        assertTrue(totalGrowth > 0.0);
        assertTrue(cover(s) > start, "suitable environment must accumulate cover");
    }

    // ---- E3 -----------------------------------------------------------------------------------

    @Test
    void e3StressConstrainsGrowthAndRaisesMortality() {
        EnvironmentalState stressed = state(0.10, 0.15, 0.05, 0.05, 0.30, 0.05);
        EnvironmentalProcess.FluxReport harsh =
            EnvironmentalProcess.step(stressed, EnvironmentContext.barren(), 1.0);
        assertTrue(harsh.mortality() > 0.0);

        EnvironmentalState suitable = state(0.10, 0.15, 0.05, 0.05, 0.30, 0.05);
        EnvironmentalProcess.FluxReport good =
            EnvironmentalProcess.step(suitable, EnvironmentContext.fertile(), 1.0);

        assertTrue(good.growth() > harsh.growth(),
            "suitable growth must exceed stressed growth");
        assertTrue(harsh.growth() < 0.5 * good.growth(),
            "stress must materially constrain growth");
    }

    // ---- E4 -----------------------------------------------------------------------------------

    @Test
    void e4NutrientAvailabilityLimitsGrowth() {
        EnvironmentalState rich = state(0.10, 0.15, 0.05, 0.05, 0.90, 0.10);
        EnvironmentalState poor = state(0.10, 0.15, 0.05, 0.05, 0.05, 0.10);
        EnvironmentalProcess.FluxReport richReport =
            EnvironmentalProcess.step(rich, EnvironmentContext.fertile(), 5.0);
        EnvironmentalProcess.FluxReport poorReport =
            EnvironmentalProcess.step(poor, EnvironmentContext.fertile(), 5.0);
        assertTrue(richReport.growth() > poorReport.growth() * 1.5,
            "nutrient limitation must measurably reduce growth: rich="
                + richReport.growth() + " poor=" + poorReport.growth());
    }

    // ---- E5 -----------------------------------------------------------------------------------

    @Test
    void e5MortalityTransfersOneForOneIntoLitter() {
        EnvironmentalState s = state(0.20, 0.20, 0.10, 0.05, 0.40, 0.0);
        double before = cover(s);
        EnvironmentalProcess.FluxReport report =
            EnvironmentalProcess.step(s, EnvironmentContext.barren(), 1.0);
        double after = cover(s);

        assertTrue(report.mortality() > 0.0);
        assertEquals(report.mortality(), report.litterInput(), 1e-12,
            "litter input must equal the cover removed by mortality");
        assertTrue(before - after >= report.mortality() - 1e-12,
            "mortality cannot create cover");
        // Litter balance: input = litter retained + decomposed + overflow.
        assertEquals(report.litterInput(), s.litter() + report.decomposed() + report.litterOverflow(),
            1e-9, "litter pool must balance input against decomposition and overflow");
    }

    // ---- E6 -----------------------------------------------------------------------------------

    @Test
    void e6DecompositionDependsOnEnvironment() {
        EnvironmentalState wet = state(0, 0, 0, 0, 0.2, 0.80);
        EnvironmentalState dry = state(0, 0, 0, 0, 0.2, 0.80);
        EnvironmentalProcess.FluxReport wetReport =
            EnvironmentalProcess.step(wet, EnvironmentContext.fertile(), 20.0);
        EnvironmentalProcess.FluxReport dryReport =
            EnvironmentalProcess.step(dry, EnvironmentContext.barren(), 20.0);
        assertTrue(wetReport.decomposed() > dryReport.decomposed());
        assertTrue(wet.litter() < 0.80 && dry.litter() < 0.80);
        assertTrue(wetReport.recycled() > 0.0);
    }

    // ---- E7 -----------------------------------------------------------------------------------

    @Test
    void e7DecompositionRecyclesNutrientsWithoutUnboundedGrowth() {
        EnvironmentalState s = state(0, 0, 0, 0, 0.05, 0.90);
        double n0 = s.nutrients();
        double recycled = 0.0;
        double maxN = n0;
        for (int i = 0; i < 400; i++) {
            EnvironmentalProcess.FluxReport r =
                EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            recycled += r.recycled();
            maxN = Math.max(maxN, s.nutrients());
            assertTrue(s.nutrients() >= 0.0 && s.nutrients() <= 1.0);
            assertTrue(s.litter() >= 0.0 && s.litter() <= 1.0);
        }
        assertTrue(recycled > 0.0);
        assertTrue(maxN > n0, "decomposition must replenish available nutrients");
        assertTrue(maxN <= 1.0, "cycling must never exceed the nutrient cap");

        // Long run: with no new litter, the pool empties and nutrients stay bounded despite
        // continued leaching. Repeated cycling cannot manufacture resources.
        for (int i = 0; i < 8000; i++) {
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            assertTrue(s.nutrients() >= 0.0 && s.nutrients() <= 1.0);
        }
        assertEquals(0.0, s.litter(), 1e-6, "litter must fully decompose when production stops");
    }

    // ---- E8 -----------------------------------------------------------------------------------

    @Test
    void e8SuitableEnvironmentApproachesABoundedEquilibrium() {
        EnvironmentalState s = state(0.10, 0.15, 0.05, 0.05, 0.70, 0.10);
        for (int i = 0; i < 20000; i++) {
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            assertTrue(s.isValid());
        }
        double minCover = 1.0, maxCover = 0.0;
        double minN = 1.0, maxN = 0.0;
        double minL = 1.0, maxL = 0.0;
        for (int i = 0; i < 400; i++) {
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            minCover = Math.min(minCover, cover(s));
            maxCover = Math.max(maxCover, cover(s));
            minN = Math.min(minN, s.nutrients());
            maxN = Math.max(maxN, s.nutrients());
            minL = Math.min(minL, s.litter());
            maxL = Math.max(maxL, s.litter());
        }
        assertTrue(maxCover - minCover < 5e-3, "biomass must settle: span=" + (maxCover - minCover));
        assertTrue(maxN - minN < 5e-3, "nutrients must settle: span=" + (maxN - minN));
        assertTrue(maxL - minL < 5e-3, "litter must settle: span=" + (maxL - minL));
    }

    // ---- E9 -----------------------------------------------------------------------------------

    @Test
    void e9ContextsProduceDifferentiatedTrajectories() {
        EnvironmentalState fertile = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        EnvironmentalState barren = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        EnvironmentalState desert = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);

        for (int i = 0; i < 600; i++) {
            EnvironmentalProcess.step(fertile, EnvironmentContext.fertile(), 0.5);
            EnvironmentalProcess.step(barren, EnvironmentContext.barren(), 0.5);
            EnvironmentalProcess.step(desert, EnvironmentContext.of(0.95, 0.05, 0.35, 0.25, 0.02), 0.5);
        }

        assertFalse(java.util.Arrays.equals(fertile.toArray(), barren.toArray()));
        assertFalse(java.util.Arrays.equals(barren.toArray(), desert.toArray()));
        assertTrue(cover(fertile) > cover(barren),
            "fertile cover " + cover(fertile) + " should exceed barren " + cover(barren));
        assertTrue(cover(barren) > cover(desert),
            "barren cover " + cover(barren) + " should exceed desert " + cover(desert));
    }

    // ---- E10 ----------------------------------------------------------------------------------

    @Test
    void e10IdenticalInputsProduceIdenticalOutput() {
        EnvironmentalState a = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        EnvironmentalState b = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        for (int i = 0; i < 2000; i++) {
            EnvironmentalProcess.step(a, EnvironmentContext.temperate(), 0.5);
            EnvironmentalProcess.step(b, EnvironmentContext.temperate(), 0.5);
        }
        assertArrayEquals(a.toArray(), b.toArray(), 0.0);
    }

    // ---- E11 ----------------------------------------------------------------------------------

    @Test
    void e11ProcessingOrderDoesNotChangeResults() {
        Map<String, EnvironmentalState> forward = new LinkedHashMap<>();
        for (int i = 0; i < 24; i++) {
            EnvironmentalState s = state(0.05 + (i % 5) * 0.02, 0.08, 0.02, 0.02,
                0.2 + (i % 7) * 0.1, 0.05);
            forward.put("c" + i, s);
        }
        for (int step = 0; step < 200; step++) {
            for (EnvironmentalState s : forward.values()) {
                EnvironmentalProcess.step(s, EnvironmentContext.temperate(), 0.5);
            }
        }

        Map<String, EnvironmentalState> reverse = new LinkedHashMap<>();
        for (int i = 0; i < 24; i++) {
            EnvironmentalState s = state(0.05 + (i % 5) * 0.02, 0.08, 0.02, 0.02,
                0.2 + (i % 7) * 0.1, 0.05);
            reverse.put("c" + i, s);
        }
        for (int step = 0; step < 200; step++) {
            java.util.List<String> keys = new java.util.ArrayList<>(reverse.keySet());
            java.util.Collections.reverse(keys);
            for (String key : keys) {
                EnvironmentalProcess.step(reverse.get(key), EnvironmentContext.temperate(), 0.5);
            }
        }

        for (String key : forward.keySet()) {
            assertArrayEquals(forward.get(key).toArray(), reverse.get(key).toArray(), 0.0, key);
        }
    }

    // ---- E12 ----------------------------------------------------------------------------------

    @Test
    void e12BoundsAndAccountingHoldAcrossTheStateSpace() {
        EnvironmentContext[] contexts = {
            EnvironmentContext.temperate(), EnvironmentContext.fertile(),
            EnvironmentContext.barren(), EnvironmentContext.of(0.95, 0.05, 0.35, 0.25, 0.02),
            EnvironmentContext.of(0.30, 0.45, 0.98, 0.18, 0.10),
            EnvironmentContext.of(0.05, 0.60, 0.40, 0.45, 0.30)
        };
        for (int a = 0; a <= 4; a++) {
            for (int b = 0; b <= 4; b++) {
                for (int c = 0; c <= 4; c++) {
                    for (int d = 0; d <= 4; d++) {
                        for (EnvironmentContext context : contexts) {
                            EnvironmentalState s = state(
                                a * 0.05, b * 0.05, c * 0.05, d * 0.05,
                                (a + b) * 0.03, (c + d) * 0.03);
                            for (int step = 0; step < 100; step++) {
                                EnvironmentalProcess.FluxReport r =
                                    EnvironmentalProcess.step(s, context, 0.75);
                                assertFiniteNonNegative(r);
                            }
                            assertTrue(s.isValid(), s.toString());
                            assertTrue(s.totalCover() <= 1.0 + 1e-12);
                        }
                    }
                }
            }
        }
    }

    // ---- E13 ----------------------------------------------------------------------------------

    @Test
    void e13EvolvedStateSurvivesNbtRoundTrip() {
        EnvironmentalState evolved = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        for (int i = 0; i < 500; i++) {
            EnvironmentalProcess.step(evolved, EnvironmentContext.temperate(), 0.5);
        }
        EnvironmentalState restored = EnvironmentalState.fromNbt(evolved.toNbt());
        assertTrue(restored.isInitialized());
        assertArrayEquals(evolved.toArray(), restored.toArray(), 0.0);
        // Future steps from the restored state match the original.
        EnvironmentalProcess.step(evolved, EnvironmentContext.temperate(), 5.0);
        EnvironmentalProcess.step(restored, EnvironmentContext.temperate(), 5.0);
        assertArrayEquals(evolved.toArray(), restored.toArray(), 0.0);
    }

    @Test
    void uninitializedOrContextlessStatesAreNotStepped() {
        EnvironmentalState uninitialized = new EnvironmentalState();
        assertEquals(EnvironmentalProcess.FluxReport.ZERO,
            EnvironmentalProcess.step(uninitialized, EnvironmentContext.temperate(), 1.0));

        EnvironmentalState initialized = state(0.1, 0.1, 0.0, 0.0, 0.5, 0.0);
        double[] before = initialized.toArray();
        assertEquals(EnvironmentalProcess.FluxReport.ZERO,
            EnvironmentalProcess.step(initialized, null, 1.0));
        assertArrayEquals(before, initialized.toArray(), 0.0);
    }

    @Test
    void nonPositiveIntervalIsANoOp() {
        EnvironmentalState s = state(0.1, 0.1, 0.0, 0.0, 0.5, 0.0);
        double[] before = s.toArray();
        assertEquals(EnvironmentalProcess.FluxReport.ZERO,
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.0));
        assertEquals(EnvironmentalProcess.FluxReport.ZERO,
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), -1.0));
        assertEquals(EnvironmentalProcess.FluxReport.ZERO,
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), Double.NaN));
        assertArrayEquals(before, s.toArray(), 0.0);
    }

    @Test
    void largeIntervalIsCappedByBoundedSubsteps() {
        EnvironmentalState s = state(0.1, 0.1, 0.0, 0.0, 0.5, 0.0);
        EnvironmentalProcess.FluxReport report =
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 100000.0);
        assertEquals(EnvironmentalProcess.MAX_ELAPSED_SECONDS, report.elapsedSeconds(), 0.0);
        assertTrue(report.substeps() <= 60);
        assertTrue(s.isValid());
    }

    private static void assertFiniteNonNegative(EnvironmentalProcess.FluxReport r) {
        double[] values = {r.growth(), r.mortality(), r.litterInput(), r.litterOverflow(),
            r.decomposed(), r.recycled(), r.leached(), r.consumed(), r.capacity()};
        for (double value : values) {
            assertTrue(Double.isFinite(value) && value >= 0.0, "flux=" + value);
        }
    }
}
