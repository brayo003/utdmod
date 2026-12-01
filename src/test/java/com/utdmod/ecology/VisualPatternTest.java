package com.utdmod.ecology;

import com.utdmod.ecology.VisualPattern.Cover;
import org.junit.jupiter.api.Test;

import java.util.EnumSet;
import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Tests for the deterministic spatial presentation layer.
 *
 * <p>These pin the properties the visual system depends on, and nothing about succession itself:
 * <ul>
 *   <li>the pattern is a pure function of world coordinates and state, so it is stable across
 *       reload and independent of sampling order;</li>
 *   <li>intact and refuge fields are smooth and mutually independent, so refuges are not just the
 *       high tail of the same patches;</li>
 *   <li>a degraded state produces a <b>mixed</b> region (bare + transitional + intact), never a
 *       uniform conversion;</li>
 *   <li>thinning always extends beyond exposure, producing a transitional band;</li>
 *   <li>recovery coverage rises with the recovery ladder and responds to regeneration/stability,
 *       and ground recovers on a different front from undergrowth.</li>
 * </ul>
 *
 * <p>The grid sizes are deliberately small enough for a unit test while large enough to make a
 * "uniform region" failure statistically obvious.
 */
class VisualPatternTest {

    private static final long SEED = 1265230654L;
    private static final int GRID = 96;

    @Test
    void hashIsStableAndSensitiveToEveryInput() {
        long base = VisualPattern.hash(SEED, 10, 64, -20, 7L);
        assertEquals(base, VisualPattern.hash(SEED, 10, 64, -20, 7L));
        assertNotEquals(base, VisualPattern.hash(SEED + 1, 10, 64, -20, 7L), "world seed matters");
        assertNotEquals(base, VisualPattern.hash(SEED, 11, 64, -20, 7L), "x matters");
        assertNotEquals(base, VisualPattern.hash(SEED, 10, 65, -20, 7L), "y matters");
        assertNotEquals(base, VisualPattern.hash(SEED, 10, 64, -19, 7L), "z matters");
        assertNotEquals(base, VisualPattern.hash(SEED, 10, 64, -20, 8L), "salt matters");
    }

    @Test
    void hash01StaysInUnitInterval() {
        for (int x = -40; x < 40; x++) {
            for (int z = -40; z < 40; z++) {
                double value = VisualPattern.hash01(SEED, x, 0, z, 3L);
                assertTrue(value >= 0.0 && value < 1.0, "hash01 out of range: " + value);
            }
        }
    }

    @Test
    void fieldsStayInUnitInterval() {
        for (int x = -60; x < 60; x += 3) {
            for (int z = -60; z < 60; z += 3) {
                double intact = VisualPattern.intactnessField(SEED, x, z);
                double refuge = VisualPattern.refugeField(SEED, x, z);
                assertTrue(intact >= 0.0 && intact <= 1.0, "intactness out of range: " + intact);
                assertTrue(refuge >= 0.0 && refuge <= 1.0, "refuge out of range: " + refuge);
            }
        }
    }

    @Test
    void intactnessFieldIsSpatiallyCoherentNotSaltAndPepper() {
        double adjacent = 0.0;
        double distant = 0.0;
        int count = 0;
        for (int x = 0; x < 40; x++) {
            for (int z = 0; z < 40; z++) {
                double here = VisualPattern.intactnessField(SEED, x, z);
                adjacent += Math.abs(here - VisualPattern.intactnessField(SEED, x + 1, z));
                distant += Math.abs(here - VisualPattern.intactnessField(SEED, x + 23, z + 17));
                count++;
            }
        }
        adjacent /= count;
        distant /= count;
        assertTrue(adjacent < distant / 2.0,
            "patches must be coherent: adjacent diff " + adjacent + " vs distant diff " + distant);
        assertTrue(adjacent > 0.0, "the field must actually vary, not be constant");
    }

    @Test
    void refugeFieldIsIndependentOfIntactnessField() {
        double[] intact = new double[GRID * GRID];
        double[] refuge = new double[GRID * GRID];
        int i = 0;
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                intact[i] = VisualPattern.intactnessField(SEED, x, z);
                refuge[i] = VisualPattern.refugeField(SEED, x, z);
                i++;
            }
        }
        double correlation = Math.abs(pearson(intact, refuge));
        assertTrue(correlation < 0.5,
            "refuges must not be a restatement of the exposure field; |r|=" + correlation);
    }

    @Test
    void exposureTargetIsZeroAtHealthyAndMonotoneInSeverity() {
        assertEquals(0.0, VisualPattern.exposureTarget(0, 1.0, 0.0), 1e-12);
        double previous = -1.0;
        for (int severity = 1; severity <= 4; severity++) {
            double target = VisualPattern.exposureTarget(severity, 1.0, 0.0);
            assertTrue(target > previous, "exposure target must increase with severity");
            assertTrue(target < 1.0, "a degraded state must never authorise total conversion");
            previous = target;
        }
    }

    @Test
    void thinningAlwaysExtendsBeyondExposureAtEverySeverity() {
        for (int severity = 1; severity <= 4; severity++) {
            double exposure = VisualPattern.exposureTarget(severity, 1.0, 0.0);
            double thinning = VisualPattern.thinningTarget(severity, 0.0);
            assertTrue(thinning > exposure,
                "severity " + severity + ": thinning " + thinning + " must exceed exposure " + exposure);
        }
    }

    @Test
    void degradationPlanIsDeterministic() {
        VisualPattern.DegradationPlan first = VisualPattern.degradationPlan(
            SEED, 137, -219, 4, 1.0, 0.0, true);
        VisualPattern.DegradationPlan second = VisualPattern.degradationPlan(
            SEED, 137, -219, 4, 1.0, 0.0, true);
        assertEquals(first, second, "the same coordinate and state must yield the same plan");
    }

    @Test
    void healthySeverityAuthorisesNothing() {
        VisualPattern.DegradationPlan plan = VisualPattern.degradationPlan(
            SEED, 5, 5, 0, 1.0, 0.0, false);
        assertFalse(plan.thinCover());
        assertFalse(plan.exposeGround());
        assertFalse(plan.deadBush());
        assertFalse(plan.scar());
    }

    @Test
    void fracturedRegionIsMixedNotUniform() {
        int exposed = 0;
        int thinned = 0;
        int intact = 0;
        int total = 0;
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                VisualPattern.DegradationPlan plan = VisualPattern.degradationPlan(
                    SEED, x, z, 4, 1.0, 0.0, false);
                if (plan.exposeGround()) exposed++;
                if (plan.thinCover()) thinned++;
                if (!plan.thinCover()) intact++;
                total++;
            }
        }
        double exposedFraction = exposed / (double) total;
        double thinnedFraction = thinned / (double) total;
        assertTrue(exposedFraction > 0.15 && exposedFraction < 0.80,
            "a fractured region must not become a uniform dirt field; exposed=" + exposedFraction);
        assertTrue(thinnedFraction > exposedFraction,
            "thinned cover must form a transitional band wider than the bare patches");
        assertTrue(intact > 0, "some columns must remain intact");
        assertTrue(thinned - exposed > total * 0.05,
            "there must be a real transitional band, not an all-or-nothing split");
    }

    @Test
    void degradedRegionContainsMultipleSimultaneousConditions() {
        boolean sawBare = false;
        boolean sawTransitional = false;
        boolean sawIntact = false;
        for (int x = 0; x < GRID && !(sawBare && sawTransitional && sawIntact); x++) {
            for (int z = 0; z < GRID; z++) {
                VisualPattern.DegradationPlan plan = VisualPattern.degradationPlan(
                    SEED, x, z, 3, 0.8, 0.2, false);
                sawBare |= plan.exposeGround();
                sawTransitional |= plan.transitional();
                sawIntact |= !plan.thinCover();
            }
        }
        assertTrue(sawBare, "bare patches must exist");
        assertTrue(sawTransitional, "sparse transitional patches must exist");
        assertTrue(sawIntact, "intact patches must coexist with degradation");
    }

    @Test
    void refugesSuppressExposureAndSurviveInsideAFracturedRegion() {
        int highRefugeTotal = 0;
        int highRefugeExposed = 0;
        int lowRefugeTotal = 0;
        int lowRefugeExposed = 0;
        int survivingRefuges = 0;
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                double refuge = VisualPattern.refugeField(SEED, x, z);
                VisualPattern.DegradationPlan plan = VisualPattern.degradationPlan(
                    SEED, x, z, 4, 1.0, 0.0, false);
                if (refuge > 0.70) {
                    highRefugeTotal++;
                    if (plan.exposeGround()) highRefugeExposed++;
                    if (!plan.exposeGround()) survivingRefuges++;
                } else if (refuge < 0.30) {
                    lowRefugeTotal++;
                    if (plan.exposeGround()) lowRefugeExposed++;
                }
            }
        }
        assertTrue(survivingRefuges > 0, "at least one refuge must survive inside a fractured region");
        double highRate = highRefugeExposed / (double) highRefugeTotal;
        double lowRate = lowRefugeExposed / (double) lowRefugeTotal;
        assertTrue(highRate < lowRate * 0.5,
            "refuges must suppress exposure: high=" + highRate + " low=" + lowRate);
    }

    @Test
    void recoveryGroundCoverageRisesWithTheRecoveryLadder() {
        double previous = -1.0;
        for (int index = 1; index <= 4; index++) {
            double target = VisualPattern.recoveryGroundTarget(index, 1.0, 1.0);
            assertTrue(target > previous, "recovery ground coverage must increase with the ladder");
            assertTrue(target <= 1.0, "coverage is a fraction");
            previous = target;
        }
    }

    @Test
    void recoveryRespondsToRegenerationAndStability() {
        double poor = VisualPattern.recoveryGroundTarget(3, 0.1, 0.1);
        double good = VisualPattern.recoveryGroundTarget(3, 0.9, 0.9);
        assertTrue(good > poor,
            "recovery must respond to regeneration potential and stability: " + good + " vs " + poor);
    }

    @Test
    void recoveryCoverageLagsGroundCoverage() {
        for (int index = 1; index <= 4; index++) {
            double ground = VisualPattern.recoveryGroundTarget(index, 0.5, 0.5);
            double cover = VisualPattern.recoveryCoverTarget(index, 0.5, 0.5);
            assertTrue(cover < ground,
                "undergrowth must re-establish after ground at index " + index);
        }
    }

    @Test
    void recoveryPlanIsDeterministic() {
        VisualPattern.RecoveryPlan first = VisualPattern.recoveryPlan(SEED, -47, 88, 3, 0.6, 0.4);
        VisualPattern.RecoveryPlan second = VisualPattern.recoveryPlan(SEED, -47, 88, 3, 0.6, 0.4);
        assertEquals(first, second);
    }

    @Test
    void recoveryGroundAndCoverRecoverOnDifferentFronts() {
        boolean groundOnly = false;
        boolean coverOnly = false;
        for (int x = 0; x < GRID && !(groundOnly && coverOnly); x++) {
            for (int z = 0; z < GRID; z++) {
                VisualPattern.RecoveryPlan plan = VisualPattern.recoveryPlan(SEED, x, z, 3, 0.8, 0.8);
                groundOnly |= plan.restoreGround() && plan.cover() == Cover.NONE;
                coverOnly |= !plan.restoreGround() && plan.cover() != Cover.NONE;
            }
        }
        assertTrue(groundOnly, "some columns restore ground before undergrowth returns");
        assertTrue(coverOnly, "cover and ground fronts must not coincide exactly");
    }

    @Test
    void recoveryProducesMultipleCoverTypesButIsDeterministic() {
        Set<Cover> types = EnumSet.noneOf(Cover.class);
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                Cover cover = VisualPattern.recoveryCover(SEED, x, z, 4);
                types.add(cover);
                assertEquals(cover, VisualPattern.recoveryCover(SEED, x, z, 4),
                    "cover choice must be deterministic");
            }
        }
        assertTrue(types.size() >= 3, "recovery must not use a single uniform cover type: " + types);
    }

    @Test
    void settledRecoveryGateIsPartialAndDeterministic() {
        int restored = 0;
        int total = 0;
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                boolean allowed = VisualPattern.settledRecoveryGate(SEED, x, z);
                assertEquals(allowed, VisualPattern.settledRecoveryGate(SEED, x, z));
                if (allowed) restored++;
                total++;
            }
        }
        double fraction = restored / (double) total;
        assertTrue(fraction > 0.7 && fraction < 1.0,
            "settled recovery must be broad but still spatially varied; fraction=" + fraction);
    }

    @Test
    void flowerVarietyIsBoundedAndVaried() {
        Set<Integer> varieties = new HashSet<>();
        for (int x = 0; x < 40; x++) {
            for (int z = 0; z < 40; z++) {
                int variety = VisualPattern.flowerVariety(SEED, x, z);
                assertTrue(variety >= 0 && variety < 4);
                varieties.add(variety);
            }
        }
        assertEquals(4, varieties.size(), "all flower variants should appear over a region");
    }

    @Test
    void stepSeedChangesWithIdentityAndStepSoChunkRotationIsDeterministic() {
        long a = VisualPattern.stepSeed(SEED, 1, 100);
        assertEquals(a, VisualPattern.stepSeed(SEED, 1, 100));
        assertNotEquals(a, VisualPattern.stepSeed(SEED, 2, 100));
        assertNotEquals(a, VisualPattern.stepSeed(SEED, 1, 101));
    }

    @Test
    void differentWorldSeedsProduceDifferentPatterns() {
        int differences = 0;
        for (int x = 0; x < 20; x++) {
            for (int z = 0; z < 20; z++) {
                if (VisualPattern.intactnessField(SEED, x, z)
                    != VisualPattern.intactnessField(SEED + 17, x, z)) {
                    differences++;
                }
            }
        }
        assertTrue(differences > 380, "patterns must depend on the world seed");
    }

    private static double pearson(double[] a, double[] b) {
        double meanA = 0.0;
        double meanB = 0.0;
        for (int i = 0; i < a.length; i++) {
            meanA += a[i];
            meanB += b[i];
        }
        meanA /= a.length;
        meanB /= b.length;
        double covariance = 0.0;
        double varianceA = 0.0;
        double varianceB = 0.0;
        for (int i = 0; i < a.length; i++) {
            double da = a[i] - meanA;
            double db = b[i] - meanB;
            covariance += da * db;
            varianceA += da * da;
            varianceB += db * db;
        }
        if (varianceA == 0.0 || varianceB == 0.0) {
            return 0.0;
        }
        return covariance / Math.sqrt(varianceA * varianceB);
    }
}
