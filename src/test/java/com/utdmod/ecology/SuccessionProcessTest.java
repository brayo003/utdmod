package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalState;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** AWE-2.5 succession: establishment, competition, history, bounds, determinism, persistence. */
class SuccessionProcessTest {

    private static final EnvironmentContext DESERT =
        EnvironmentContext.of(0.95, 0.05, 0.35, 0.25, 0.02);

    private static EnvironmentalState state(double p, double g, double hs, double v,
                                            double n, double l) {
        EnvironmentalState s = new EnvironmentalState();
        s.setValues(p, g, hs, v, n, l, 0.0);
        return s;
    }

    private static void steps(EnvironmentalState env, EnvironmentContext ctx, SuccessionState s,
                              int count, double dt) {
        for (int i = 0; i < count; i++) {
            SuccessionProcess.step(env, ctx, s, 0.0, dt);
        }
    }

    // ---- Primary establishment ----------------------------------------------------------------

    @Test
    void primaryEstablishmentOccursFromZeroCoverInASuitableEnvironment() {
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState s = new SuccessionState();
        assertEquals(0.0, env.totalCover(), 0.0);

        steps(env, EnvironmentContext.fertile(), s, 600, 1.0);

        assertTrue(env.pioneer() > 0.0, "pioneer must establish from zero cover");
        assertTrue(env.totalCover() > 0.30, "cover must develop, got " + env.totalCover());
        assertTrue(s.soilMaturity() > 0.20, "soil must develop from real organic input");
        assertEquals(0.0, SuccessionProcess.legacy(state(0, 0, 0, 0, 0, 0)), 0.0);
    }

    @Test
    void hostileEnvironmentArrestsEstablishment() {
        // Production path: AWE-2 turnover runs alongside succession, so establishment is measured
        // against mortality and decomposition rather than accumulating unopposed.
        EnvironmentalState env = state(0, 0, 0, 0, 0.10, 0.0);
        SuccessionState s = new SuccessionState();
        for (int i = 0; i < 3000; i++) {
            EnvironmentalProcess.step(env, DESERT, 1.0);
            SuccessionProcess.step(env, DESERT, s, 0.0, 1.0);
        }
        assertTrue(env.totalCover() < 0.02,
            "desert must stay sparse, got " + env.totalCover());
        assertEquals(0.0, env.tree(), 1e-9);
        assertTrue(env.isValid(), env.toString());
    }

    @Test
    void noOrganicInputMeansNoSoilDevelopment() {
        // envSuit = 0, so neither establishment nor soil formation can start.
        EnvironmentContext hostile = EnvironmentContext.of(0.0, 0.0, 1.0, 0.0, 0.0);
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState s = new SuccessionState();
        steps(env, hostile, s, 1000, 1.0);
        assertEquals(0.0, env.totalCover(), 0.0);
        assertEquals(0.0, s.soilMaturity(), 0.0);
    }

    @Test
    void zeroNutrientsPreventEstablishmentEvenInAFertileContext() {
        EnvironmentalState env = state(0, 0, 0, 0, 0.0, 0.0);
        SuccessionState s = new SuccessionState();
        steps(env, EnvironmentContext.fertile(), s, 1000, 1.0);
        assertEquals(0.0, env.totalCover(), 0.0);
        assertEquals(0.0, s.soilMaturity(), 0.0);
    }

    // ---- Secondary succession / legacy --------------------------------------------------------

    @Test
    void retainedLegacyAcceleratesRecoveryAtMatchedCover() {
        EnvironmentalState developed = state(0.05, 0.35, 0.12, 0.08, 0.35, 0.40);
        SuccessionState legacy = new SuccessionState();
        legacy.setSoilMaturity(0.80);
        double removed = SuccessionProcess.applyDisturbance(developed, legacy, 1.0);
        assertTrue(removed > 0.0);

        EnvironmentalState fresh = state(developed.pioneer(), developed.grass(),
            developed.shrub(), developed.tree(), developed.nutrients(), 0.0);
        SuccessionState noLegacy = new SuccessionState();

        int legacyTime = timeToCover(developed, EnvironmentContext.fertile(), legacy, 0.80, 600);
        int freshTime = timeToCover(fresh, EnvironmentContext.fertile(), noLegacy, 0.80, 600);

        assertTrue(legacyTime > 0 && freshTime > 0);
        assertTrue(legacyTime < freshTime,
            "legacy recovery (" + legacyTime + "s) must be faster than fresh (" + freshTime + "s)");
        assertTrue(legacyTime <= freshTime * 0.85,
            "legacy advantage must be measurable, not marginal");
    }

    @Test
    void disturbanceRetainsLitterAndSoilRatherThanResettingTheSite() {
        EnvironmentalState env = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.30);
        SuccessionState s = new SuccessionState();
        s.setSoilMaturity(0.70);
        double litterBefore = env.litter();
        double coverBefore = env.totalCover();

        double removed = SuccessionProcess.applyDisturbance(env, s, 1.0);

        assertEquals(coverBefore - env.totalCover(), removed, 1e-9);
        assertTrue(env.litter() > litterBefore, "dead biomass must become litter, not vanish");
        assertTrue(s.soilMaturity() > 0.0, "disturbance must not erase all soil memory");
        assertTrue(s.soilMaturity() < 0.70, "severe disturbance must reduce soil maturity");
    }

    @Test
    void disturbanceSeverityIsMonotonic() {
        EnvironmentalState mild = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.30);
        EnvironmentalState severe = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.30);
        SuccessionState mildSoil = new SuccessionState();
        SuccessionState severeSoil = new SuccessionState();
        mildSoil.setSoilMaturity(0.70);
        severeSoil.setSoilMaturity(0.70);

        double mildRemoved = SuccessionProcess.applyDisturbance(mild, mildSoil, 0.2);
        double severeRemoved = SuccessionProcess.applyDisturbance(severe, severeSoil, 1.0);

        assertTrue(severeRemoved > mildRemoved);
        assertTrue(severeSoil.soilMaturity() < mildSoil.soilMaturity());
    }

    // ---- Competition / replacement ------------------------------------------------------------

    @Test
    void competitionIsConditionDependentNotAUniversalSequence() {
        EnvironmentalState fertile = state(0, 0, 0, 0, 0.50, 0.0);
        EnvironmentalState temperate = state(0, 0, 0, 0, 0.50, 0.0);
        EnvironmentalState barren = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState sf = new SuccessionState();
        SuccessionState st = new SuccessionState();
        SuccessionState sb = new SuccessionState();

        for (int i = 0; i < 2000; i++) {
            SuccessionProcess.step(fertile, EnvironmentContext.fertile(), sf, 0.0, 1.0);
            SuccessionProcess.step(temperate, EnvironmentContext.temperate(), st, 0.0, 1.0);
            SuccessionProcess.step(barren, EnvironmentContext.barren(), sb, 0.0, 1.0);
        }

        assertTrue(fertile.tree() > fertile.grass(), "fertile should favour trees");
        assertTrue(temperate.grass() > temperate.tree(), "temperate should favour grass");
        assertTrue(barren.tree() < 0.01, "barren must not develop trees");
        assertTrue(barren.pioneer() >= barren.tree(), "barren should be pioneer/grass dominated");
        assertFalse(Math.abs(fertile.tree() - temperate.tree()) < 1e-6,
            "contexts must not converge to the same community");
    }

    @Test
    void replacementConservesCoverWhenNoEstablishmentIsPossible() {
        // Cover exactly at capacity 1.0: headroom is zero, so only transfers can occur.
        EnvironmentalState env = state(0.25, 0.50, 0.25, 0.0, 0.80, 0.0);
        SuccessionState s = new SuccessionState();
        s.setSoilMaturity(0.8);
        double before = env.totalCover();
        SuccessionProcess.Report report =
            SuccessionProcess.step(env, EnvironmentContext.fertile(), s, 0.0, 0.5);
        assertEquals(0.0, report.establishment(), 1e-12);
        assertEquals(before, env.totalCover(), 1e-9,
            "replacement must be a pure cover transfer");
        assertTrue(report.replacement() >= 0.0);
    }

    @Test
    void establishmentPaysItsNutrientCostAndNeverOverdraws() {
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState s = new SuccessionState();
        double n0 = env.nutrients();
        SuccessionProcess.Report report =
            SuccessionProcess.step(env, EnvironmentContext.fertile(), s, 0.0, 1.0);
        assertTrue(report.establishment() > 0.0);
        assertEquals(n0 - env.nutrients(), report.establishmentCost(), 1e-9);
        assertTrue(env.nutrients() >= 0.0);

        // A starving environment cannot establish beyond its nutrient budget.
        EnvironmentalState poor = state(0, 0, 0, 0, 0.001, 0.0);
        SuccessionProcess.Report poorReport =
            SuccessionProcess.step(poor, EnvironmentContext.fertile(), new SuccessionState(), 0.0, 1.0);
        assertTrue(poorReport.establishmentCost() <= 0.001 + 1e-12);
        assertTrue(poor.nutrients() >= 0.0);
    }

    // ---- Bounds, determinism, order -----------------------------------------------------------

    @Test
    void boundsHoldAcrossContextsAndStates() {
        EnvironmentContext[] contexts = {
            EnvironmentContext.fertile(), EnvironmentContext.temperate(),
            EnvironmentContext.barren(), DESERT,
            EnvironmentContext.of(0.30, 0.45, 0.98, 0.18, 0.10)
        };
        for (int a = 0; a <= 4; a++) {
            for (int b = 0; b <= 4; b++) {
                for (EnvironmentContext ctx : contexts) {
                    EnvironmentalState env = state(a * 0.05, b * 0.05,
                        (a % 3) * 0.05, (b % 3) * 0.05,
                        (a + b) * 0.05, (a % 4) * 0.05);
                    SuccessionState s = new SuccessionState();
                    s.setSoilMaturity((a + b) * 0.05);
                    for (int i = 0; i < 100; i++) {
                        SuccessionProcess.Report r =
                            SuccessionProcess.step(env, ctx, s, (i % 5) * 0.1, 0.75);
                        assertTrue(Double.isFinite(r.establishment()));
                        assertTrue(r.establishment() >= 0.0);
                        assertTrue(r.replacement() >= 0.0);
                        assertTrue(r.disturbanceLoss() >= 0.0);
                    }
                    assertTrue(env.isValid(), env.toString());
                    assertTrue(env.totalCover() <= 1.0 + 1e-9);
                    assertTrue(s.soilMaturity() >= 0.0 && s.soilMaturity() <= 1.0);
                }
            }
        }
    }

    @Test
    void identicalInputsProduceIdenticalOutput() {
        EnvironmentalState a = state(0.05, 0.10, 0.02, 0.01, 0.40, 0.10);
        EnvironmentalState b = state(0.05, 0.10, 0.02, 0.01, 0.40, 0.10);
        SuccessionState sa = new SuccessionState();
        SuccessionState sb = new SuccessionState();
        sa.setSoilMaturity(0.3);
        sb.setSoilMaturity(0.3);
        for (int i = 0; i < 1500; i++) {
            SuccessionProcess.step(a, EnvironmentContext.temperate(), sa, 0.0, 0.5);
            SuccessionProcess.step(b, EnvironmentContext.temperate(), sb, 0.0, 0.5);
        }
        assertArrayEquals(a.toArray(), b.toArray(), 0.0);
        assertEquals(sa.soilMaturity(), sb.soilMaturity(), 0.0);
    }

    @Test
    void processingOrderDoesNotChangeResults() {
        int count = 20;
        Map<String, EnvironmentalState> forward = new LinkedHashMap<>();
        Map<String, EnvironmentalState> reverse = new LinkedHashMap<>();
        Map<String, SuccessionState> forwardState = new LinkedHashMap<>();
        Map<String, SuccessionState> reverseState = new LinkedHashMap<>();
        for (int i = 0; i < count; i++) {
            forward.put("c" + i, varied(i));
            reverse.put("c" + i, varied(i));
            forwardState.put("c" + i, new SuccessionState());
            reverseState.put("c" + i, new SuccessionState());
        }
        for (int step = 0; step < 300; step++) {
            for (String key : forward.keySet()) {
                SuccessionProcess.step(forward.get(key), EnvironmentContext.temperate(),
                    forwardState.get(key), 0.0, 0.5);
            }
            List<String> keys = new ArrayList<>(reverse.keySet());
            java.util.Collections.reverse(keys);
            for (String key : keys) {
                SuccessionProcess.step(reverse.get(key), EnvironmentContext.temperate(),
                    reverseState.get(key), 0.0, 0.5);
            }
        }
        for (String key : forward.keySet()) {
            assertArrayEquals(forward.get(key).toArray(), reverse.get(key).toArray(), 0.0, key);
            assertEquals(forwardState.get(key).soilMaturity(),
                reverseState.get(key).soilMaturity(), 0.0, key);
        }
    }

    // ---- Persistence, time step, guards -------------------------------------------------------

    @Test
    void evolvedStateSurvivesLocalNbtRoundTrip() {
        LocalEcologyState local = new LocalEcologyState();
        local.environment().setValues(0.05, 0.10, 0.02, 0.01, 0.40, 0.10, 0.0);
        for (int i = 0; i < 400; i++) {
            SuccessionProcess.step(local.environment(), EnvironmentContext.fertile(),
                local.succession(), 0.0, 0.5);
        }
        local.setLastUpdateTick(123L);
        local.setEnvironmentLastStepTick(120L);

        LocalEcologyState restored = LocalEcologyState.fromNbt(local.toNbt());

        assertArrayEquals(local.environment().toArray(), restored.environment().toArray(), 0.0);
        assertEquals(local.succession().soilMaturity(),
            restored.succession().soilMaturity(), 0.0);
        assertEquals(local.succession().stage(), restored.succession().stage());

        SuccessionProcess.step(local.environment(), EnvironmentContext.fertile(),
            local.succession(), 0.0, 5.0);
        SuccessionProcess.step(restored.environment(), EnvironmentContext.fertile(),
            restored.succession(), 0.0, 5.0);
        assertArrayEquals(local.environment().toArray(), restored.environment().toArray(), 0.0);
    }

    @Test
    void missingSoilKeyMigratesToZeroAndKeepsLegacyReadable() {
        LocalEcologyState legacy = LocalEcologyState.fromNbt(new net.minecraft.nbt.NbtCompound());
        assertEquals(0.0, legacy.succession().soilMaturity(), 0.0);
        assertFalse(legacy.environment().isInitialized());
    }

    @Test
    void timeStepPartitioningStaysWithinDocumentedTolerance() {
        EnvironmentalState coarse = state(0, 0, 0, 0, 0.50, 0.0);
        EnvironmentalState fine = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState coarseState = new SuccessionState();
        SuccessionState fineState = new SuccessionState();

        SuccessionProcess.step(coarse, EnvironmentContext.fertile(), coarseState, 0.0, 30.0);
        for (int i = 0; i < 60; i++) {
            SuccessionProcess.step(fine, EnvironmentContext.fertile(), fineState, 0.0, 0.5);
        }

        double coverDiff = Math.abs(coarse.totalCover() - fine.totalCover());
        double soilDiff = Math.abs(coarseState.soilMaturity() - fineState.soilMaturity());
        assertTrue(coverDiff < 0.02, "cover partition difference " + coverDiff);
        assertTrue(soilDiff < 0.01, "soil partition difference " + soilDiff);
    }

    @Test
    void largeIntervalAndInvalidInputsAreBoundedNoOps() {
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState s = new SuccessionState();
        SuccessionProcess.Report report =
            SuccessionProcess.step(env, EnvironmentContext.fertile(), s, 0.0, 1_000_000.0);
        assertEquals(SuccessionProcess.MAX_ELAPSED_SECONDS, report.elapsedSeconds(), 0.0);
        assertTrue(report.substeps() <= SuccessionProcess.MAX_SUBSTEPS);
        assertTrue(env.isValid());

        EnvironmentalState uninitialized = new EnvironmentalState();
        assertEquals(SuccessionProcess.Report.ZERO,
            SuccessionProcess.step(uninitialized, EnvironmentContext.fertile(),
                new SuccessionState(), 0.0, 1.0));
        assertEquals(SuccessionProcess.Report.ZERO,
            SuccessionProcess.step(env, null, s, 0.0, 1.0));
        assertEquals(SuccessionProcess.Report.ZERO,
            SuccessionProcess.step(env, EnvironmentContext.fertile(), s, 0.0, 0.0));
        assertEquals(SuccessionProcess.Report.ZERO,
            SuccessionProcess.step(env, EnvironmentContext.fertile(), s, 0.0, Double.NaN));
    }

    private static int timeToCover(EnvironmentalState env, EnvironmentContext ctx,
                                   SuccessionState s, double target, int maxSeconds) {
        // Mirrors the production order: AWE-2 turnover first, then succession on the same interval.
        for (int i = 1; i <= maxSeconds; i++) {
            EnvironmentalProcess.step(env, ctx, 1.0);
            SuccessionProcess.step(env, ctx, s, 0.0, 1.0);
            if (env.totalCover() >= target) {
                return i;
            }
        }
        return -1;
    }

    private static EnvironmentalState varied(int i) {
        return state(0.02 + (i % 5) * 0.03, 0.05 + (i % 4) * 0.04,
            (i % 3) * 0.03, (i % 2) * 0.02,
            0.10 + (i % 6) * 0.08, (i % 4) * 0.05);
    }
}
