package com.utdmod.ecology;

import com.utdmod.core.Region;
import com.utdmod.core.RegionState;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Focused regression tests for the owner-approved S3-B recovery correction.
 *
 * <p>They pin the corrected semantics:
 * <ol>
 *   <li>Region age alone cannot force STRAINED.</li>
 *   <li>Lifetime history/memory cannot pin STRAINED once the substrate has recovered.</li>
 *   <li>Sustained low tension releases a STRAINED region to RECOVERY even at high stress.</li>
 *   <li>Genuine substrate stress still escalates and still interrupts recovery.</li>
 *   <li>Stress evolves once per region step and saturates at MAX_STRESS.</li>
 *   <li>Recovery ground restoration precedes dead-bush clearing and scales with the ladder.</li>
 *   <li>Neighbour disturbance spreads only into undisturbed units (Rule N, uniform-recovery
 *       correction): already-degraded / recovering units receive no neighbour pressure.</li>
 *   <li>Only active (fresh) disturbance drives the succession ladder; decaying local memory cannot
 *       pin it (Rule M).</li>
 *   <li>Restoration routing follows the unit's genuine local recovery state (Rule R).</li>
 * </ol>
 */
class S3BRecoveryCorrectionTest {

    private static Region region(double meanTension, double meanMemory, int age, double maturity) {
        return new Region(1, World.OVERWORLD, Set.of(new ChunkPos(0, 0)),
            meanTension, meanTension, 0.0, 1.0,
            0.02, meanMemory, 0.01, 0.03,
            0, 0, 0, 0.0, 0.0, age, 100L, maturity);
    }

    private static RegionEcologyManager.RegionalSubstrateState substrate(
            double meanTension, double meanMemory) {
        return new RegionEcologyManager.RegionalSubstrateState(meanTension, 0.08, meanMemory, 0.02);
    }

    private static RegionHistory historyWithCuts(int cuts) {
        RegionHistory history = new RegionHistory();
        for (int i = 0; i < cuts; i++) {
            history.recordTreeCut();
        }
        return history;
    }

    @Test
    void ageAloneDoesNotForceStrained() {
        Region old = region(0.12, 0.66, 50_000, 0.10);
        assertNotEquals(RegionState.STRAINED, old.getState(),
            "region age is a refresh counter, not ecological pressure");
        assertEquals(RegionState.DORMANT, old.getState(),
            "a low-tension, low-maturity old region must fall back to DORMANT");
    }

    @Test
    void elevatedMaturityStillForcesStrained() {
        Region mature = region(0.12, 0.10, 10, 0.60);
        assertEquals(RegionState.STRAINED, mature.getState(),
            "maturity remains a legitimate broad-state driver");
    }

    @Test
    void sustainedLowTensionReleasesHistoryBearingStrainedRegion() {
        EcologyPolicy policy = RegionEcologyManager.selectPolicy(
            RegionState.STRAINED, historyWithCuts(47), substrate(0.12, 0.66), 20, 40);
        assertEquals(EcologyPolicy.RECOVERY, policy,
            "sustained substrate recovery must release a lifetime-history-bearing region");
    }

    @Test
    void lifetimeHistoryAndMemoryCannotEscalateWithoutSubstrateStress() {
        EcologyPolicy policy = RegionEcologyManager.selectPolicy(
            RegionState.STRAINED, historyWithCuts(47), substrate(0.12, 0.66), 20, 0);
        assertNotEquals(EcologyPolicy.STRAINED, policy,
            "history and memory alone must not pin STRAINED");
    }

    @Test
    void genuineSubstrateStressStillEscalates() {
        EcologyPolicy policy = RegionEcologyManager.selectPolicy(
            RegionState.STRAINED, historyWithCuts(47), substrate(0.50, 0.66), 8, 0);
        assertEquals(EcologyPolicy.STRAINED, policy,
            "high tension with deep memory must still escalate");
    }

    @Test
    void renewedPressureInterruptsRecovery() {
        EcologyPolicy policy = RegionEcologyManager.selectPolicy(
            RegionState.STRAINED, historyWithCuts(47), substrate(0.50, 0.66), 4, 0);
        assertNotEquals(EcologyPolicy.RECOVERY, policy,
            "a reset low-tension counter must interrupt recovery");
    }

    @Test
    void stressAccumulatesOncePerRegionStepAndSaturates() {
        assertEquals(1, RegionEcologyManager.nextStress(RegionState.STRAINED, false, 0));
        assertEquals(20, RegionEcologyManager.nextStress(RegionState.STRAINED, false, 20));
        assertEquals(20, RegionEcologyManager.nextStress(RegionState.FRACTURED, false, 19));
        assertEquals(4, RegionEcologyManager.nextStress(RegionState.DORMANT, false, 5));
        assertEquals(4, RegionEcologyManager.nextStress(RegionState.STRAINED, true, 5));
        assertEquals(0, RegionEcologyManager.nextStress(RegionState.STRAINED, true, 0));
    }

    @Test
    void recoveryGroundPrecedesDeadBushClearingAndScalesWithTheLadder() {
        VisualPattern.RecoveryPlan none = VisualPattern.recoveryPlan(12345L, 0, 7, 0, 1.0, 1.0);
        assertEquals(VisualPattern.RecoveryPlan.KEEP, none,
            "recovery index 0 authorises no ground restoration");

        double earlyTarget = VisualPattern.recoveryGroundTarget(1, 1.0, 1.0);
        double matureTarget = VisualPattern.recoveryGroundTarget(4, 1.0, 1.0);
        assertTrue(earlyTarget > 0.0, "EARLY_RECOVERY must authorise some ground");
        assertTrue(matureTarget >= earlyTarget, "MATURE_RECOVERY must not authorise less ground");

        int restoring = 0;
        for (int x = 0; x < 64; x++) {
            for (int z = 0; z < 64; z++) {
                VisualPattern.RecoveryPlan plan = VisualPattern.recoveryPlan(12345L, x, z, 1, 1.0, 1.0);
                assertEquals(plan.restoreGround(), plan.clearDeadBush(),
                    "dead-bush clearing is gated by the ground-restoration front");
                if (plan.restoreGround()) restoring++;
            }
        }
        assertTrue(restoring > 0, "EARLY_RECOVERY must restore ground on some columns");
    }

    // ---------------------------------------------------------------------------------------------
    // S3-B Rule N: neighbour pressure spreads only into undisturbed units.
    //
    // History:
    //   - Addendum C (contrast): suppressed only when own > mean + Δ. Failed in uniform clearings.
    //   - Intermediate spread-only (own >= mean suppress): opened uniform interiors, but as soon as
    //     one unit advanced slightly ahead of still-degraded neighbours, pressure returned,
    //     degrade() reset recoveryProgress, and the clearing ping-ponged (RERUN3 evidence).
    //   - This rule: already-degraded / recovering units (own > TRANSITION_DELTA) never receive
    //     neighbour pressure. Spread remains only for undisturbed ground at a healthier/degraded
    //     boundary. No coefficient, rate, or threshold changes.
    // ---------------------------------------------------------------------------------------------

    @Test
    void transitionZoneSuppressesNeighbourPressureWhenUnitIsMoreDegradedThanNeighbourhood() {
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(3.0, 1.0, 0.3),
            "an already-degraded unit never receives neighbour pressure");
    }

    @Test
    void transitionZoneSuppressesNeighbourPressureInsideAUniformDegradedArea() {
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(3.0, 3.0, 0.3),
            "the interior of a uniformly degraded area must not keep neighbour pressure");
    }

    @Test
    void transitionZoneSpreadsNeighbourPressureIntoUndisturbedHealthierGround() {
        assertEquals(0.25,
            SuccessionModel.transitionZoneNeighbourPressure(0.0, 3.0, 0.25),
            "undisturbed ground next to a degraded neighbourhood still receives spatial spread");
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(1.0, 3.0, 0.25),
            "an already-disturbed unit does not receive neighbour pressure even if healthier than mean");
    }

    @Test
    void transitionZoneIsUndisturbedSpreadOnlyAtTheDocumentedBoundary() {
        double delta = SpatialEcology.TRANSITION_DELTA;
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(0.0, 0.0, 0.2),
            "a healthy neighbourhood exports no pressure into healthy ground");
        // own > Δ is the disturbed ceiling (strict). Values in (0, Δ] remain in the undisturbed
        // floating-point band and may still receive spread from a worse neighbourhood.
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(delta * 2.0, 3.0, 0.2),
            "above the undisturbed ceiling the unit is treated as already disturbed");
        assertEquals(0.2,
            SuccessionModel.transitionZoneNeighbourPressure(0.0, delta * 2.0, 0.2),
            "undisturbed ground strictly healthier than a disturbed neighbourhood receives spread");
    }

    @Test
    void healthyDegradedBoundarySpreadsIntoTheHealthierSideOnly() {
        // Undisturbed ground adjacent to a degraded neighbourhood receives the spread; the
        // degraded unit on the other side of the same boundary does not.
        double pressure = SpatialEcology.neighbourDisturbance(new double[] {3.0}, 0.35);
        assertTrue(pressure > 0.0, "precondition: the degraded neighbourhood exports a pressure");

        assertEquals(pressure,
            SuccessionModel.transitionZoneNeighbourPressure(0.0, 3.0, pressure), 1e-12,
            "the undisturbed side of the boundary receives the spread");
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(3.0, 3.0, pressure), 1e-12,
            "the degraded side of the boundary keeps no inward neighbour pressure");
    }

    @Test
    void partiallyRecoveredUnitIsNotPingPongedByStillDegradedNeighbours() {
        // RERUN3 residual: own≈3.877, mean≈3.877 after a RECOVER step re-admitted pressure under
        // the intermediate Rule N and reset recoveryProgress. The undisturbed-only gate must keep
        // gated pressure at 0 for any still-degraded recovering unit.
        double pressure = 0.3392560585001802;
        double own = 3.8769735576783715;
        double mean = 3.877212097144917;
        assertEquals(0.0,
            SuccessionModel.transitionZoneNeighbourPressure(own, mean, pressure), 1e-12,
            "partial recovery must not re-admit neighbour pressure into a still-degraded unit");

        SuccessionState unit = new SuccessionState();
        unit.setStage(SuccessionModel.Stage.EARLY_RECOVERY);
        unit.setDegradationProgress(3.9493420531616823);
        unit.setRecoveryProgress(0.07236849548331084);
        unit.setRegenerationPotential(0.481070985588441);
        double gated = SuccessionModel.transitionZoneNeighbourPressure(
            SpatialEcology.severity(unit), mean, pressure);
        assertEquals(0.0, gated, 1e-12);
        double beforeRec = unit.recoveryProgress();
        SuccessionModel.Transition branch = SuccessionModel.update(unit, gated, 0.6224645523748871, 1032L);
        assertEquals(SuccessionModel.Transition.RECOVER, branch,
            "with gated pressure 0 the unit continues recovering instead of ping-ponging");
        assertTrue(unit.recoveryProgress() >= beforeRec,
            "recovery progress must not be reset by neighbour contrast alone");
    }

    @Test
    void edgeInwardRecoveryBreaksTheAbsorbingDegradedState() {
        double pressure = SpatialEcology.neighbourDisturbance(new double[] {1.0}, 0.35);
        assertTrue(pressure > 0.0, "precondition: the neighbour exports a positive pressure");

        SuccessionState gated = new SuccessionState();
        gated.setDegradationProgress(3.0);
        gated.setRegenerationPotential(0.5);
        double gatedBefore = gated.degradationProgress();
        SuccessionModel.update(gated,
            SuccessionModel.transitionZoneNeighbourPressure(SpatialEcology.severity(gated), 1.0, pressure),
            1.0, 1L);
        assertTrue(gated.degradationProgress() < gatedBefore,
            "the boundary unit recovers inward instead of being held degraded");

        SuccessionState ungated = new SuccessionState();
        ungated.setDegradationProgress(3.0);
        ungated.setRegenerationPotential(0.5);
        double ungatedBefore = ungated.degradationProgress();
        SuccessionModel.update(ungated, pressure, 1.0, 1L);
        assertTrue(ungated.degradationProgress() > ungatedBefore,
            "without the gate the same neighbour pressure degrades the boundary unit (the R2 lock)");
    }

    @Test
    void uniformDegradedInteriorRecoversOnceActiveDisturbanceStops() {
        double pressure = SpatialEcology.neighbourDisturbance(new double[] {3.0}, 0.35);

        SuccessionState interior = new SuccessionState();
        interior.setDegradationProgress(3.0);
        interior.setRegenerationPotential(0.5);
        // Rule N: uniformly degraded neighbours export no inward pressure for this unit.
        double gated = SuccessionModel.transitionZoneNeighbourPressure(
            SpatialEcology.severity(interior), 3.0, pressure);
        assertEquals(0.0, gated, 1e-12,
            "the uniform interior keeps no neighbour pressure under the undisturbed-spread rule");
        double before = interior.degradationProgress();
        SuccessionModel.update(interior, gated, 1.0, 1L);
        assertTrue(interior.degradationProgress() < before,
            "with no active disturbance the uniform interior now recovers instead of staying locked");
    }

    @Test
    void uniformFieldRecoveryIsMonotonicAcrossManyStepsWithoutHealthyBoundary() {
        // No healthy/degraded transition seed: neighbours remain at the same degraded severity as
        // the unit (a uniform clearing). The unit must accumulate recovery without DEGRADE resets.
        SuccessionState unit = new SuccessionState();
        unit.setStage(SuccessionModel.Stage.FRACTURED);
        unit.setDegradationProgress(4.0);
        unit.setRegenerationPotential(0.0);
        unit.setGroundDisturbance(1.0);
        unit.setVegetationCondition(0.0);
        unit.setEcologicalStability(0.0);

        double support = 0.615;
        double prevRec = 0.0;
        for (int step = 1; step <= 40; step++) {
            double own = SpatialEcology.severity(unit);
            // Uniform field: neighbours share the unit's current severity (no contrast seed).
            double neighbourPressure = SpatialEcology.neighbourDisturbance(
                new double[] {own, own, own, own}, 0.35);
            double gated = SuccessionModel.transitionZoneNeighbourPressure(own, own, neighbourPressure);
            assertEquals(0.0, gated, 1e-12, "step " + step + ": uniform field keeps gated pressure 0");
            SuccessionModel.Transition branch = SuccessionModel.update(unit, gated, support, step);
            assertNotEquals(SuccessionModel.Transition.DEGRADE, branch,
                "step " + step + ": uniform recovery must not re-enter DEGRADE without fresh disturbance");
            assertTrue(unit.recoveryProgress() + 1e-12 >= prevRec
                    || unit.stage() == SuccessionModel.Stage.HEALTHY,
                "step " + step + ": recovery progress must be monotonic in a uniform field");
            prevRec = unit.recoveryProgress();
            if (unit.stage() == SuccessionModel.Stage.HEALTHY) {
                break;
            }
        }
        assertTrue(unit.isRecovering() || unit.stage() == SuccessionModel.Stage.HEALTHY,
            "after sustained support the unit must be recovering or healed");
        assertTrue(unit.recoveryProgress() > 0.2 || unit.stage() == SuccessionModel.Stage.HEALTHY,
            "uniform endogenous recovery must accumulate material progress without a contrast seed");
    }

    @Test
    void healthyUndisturbedUnitDoesNotSpontaneouslyRecoverOrDegradeFromZeroSupport() {
        SuccessionState healthy = new SuccessionState();
        healthy.setStage(SuccessionModel.Stage.HEALTHY);
        healthy.setDegradationProgress(0.0);
        healthy.setRecoveryProgress(0.0);
        healthy.setRegenerationPotential(1.0);
        SuccessionModel.Transition branch = SuccessionModel.update(healthy, 0.0, 0.0, 1L);
        assertEquals(SuccessionModel.Transition.HOLD, branch);
        assertEquals(SuccessionModel.Stage.HEALTHY, healthy.stage());
        assertEquals(0.0, healthy.degradationProgress(), 1e-12);
    }

    @Test
    void gateSuppressesOnlyNeighbourPressureNotOwnDisturbance() {
        SuccessionState disturbed = new SuccessionState();
        disturbed.setDegradationProgress(1.0);
        disturbed.setRegenerationPotential(0.5);
        double gatedNeighbour = SuccessionModel.transitionZoneNeighbourPressure(
            SpatialEcology.severity(disturbed), 0.0, 0.0875);
        assertEquals(0.0, gatedNeighbour, "a healthier neighbourhood suppresses the neighbour term only");
        double before = disturbed.degradationProgress();
        SuccessionModel.update(disturbed, 0.5 + gatedNeighbour, 1.0, 1L);
        assertTrue(disturbed.degradationProgress() > before,
            "the unit's own disturbance still degrades it");
    }

    // ---------------------------------------------------------------------------------------------
    // S3-B Rule M: only active (fresh) disturbance drives the succession ladder.
    //
    // The manager composes the ladder's disturbance input as
    //   E_active = consumeFreshDisturbance() + gatedNeighbourPressure
    // and never feeds the decaying localDisturbance memory. These tests pin that composition at the
    // accumulator level, where it is world-free.
    // ---------------------------------------------------------------------------------------------

    @Test
    void freshActiveDisturbanceStillInterruptsOngoingRecovery() {
        LocalEcologyState local = new LocalEcologyState();
        local.succession().setStage(SuccessionModel.degradationStageFor(2.0));
        local.succession().setDegradationProgress(2.0);
        local.succession().setRegenerationPotential(0.5);

        SuccessionModel.update(local.succession(), 0.0, 1.0, 1L);
        assertTrue(local.succession().isRecovering(),
            "precondition: with no active disturbance and positive support the unit begins recovery");

        // A fresh event this step is active energy and must break the recovery.
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.FIRE);
        double active = local.consumeFreshDisturbance();
        assertTrue(active > 0.0, "a fresh event is active disturbance");
        SuccessionModel.update(local.succession(), active, 1.0, 2L);
        assertEquals(0.0, local.succession().recoveryProgress(), 1e-12,
            "fresh active disturbance discards accumulated recovery progress");
        assertTrue(local.succession().isDegrading(),
            "fresh active disturbance re-selects the degradation branch");
    }

    @Test
    void decayingHistoricalMemoryCannotPermanentlyBlockRecovery() {
        LocalEcologyState local = new LocalEcologyState();
        local.succession().setStage(SuccessionModel.degradationStageFor(2.0));
        local.succession().setDegradationProgress(2.0);
        local.succession().setRegenerationPotential(0.5);

        // A past disturbance leaves a large decaying memory trace, but its active event has already
        // been consumed on the step it occurred.
        local.addDisturbance(1.0, DisturbanceInterpreter.EventType.FIRE);
        local.consumeFreshDisturbance();
        assertTrue(local.localDisturbance() > 0.0, "precondition: the decaying memory persists");

        // Next step: no fresh event, and (Rule N) no neighbour spread in a uniform interior.
        double active = local.consumeFreshDisturbance();
        assertEquals(0.0, active, 1e-12,
            "the active ladder input excludes the decaying memory accumulator");
        double before = local.succession().degradationProgress();
        SuccessionModel.update(local.succession(), active, 1.0, 2L);
        assertTrue(local.succession().degradationProgress() < before,
            "decaying historical memory must not permanently block recovery");
    }

    // ---------------------------------------------------------------------------------------------
    // S3-B Rule R: restoration routing follows genuine local recovery.
    //
    // applySuccessionAction is a live-world method (it writes blocks), so its routing predicate is
    // pinned here through its world-free inputs, and the guard itself is asserted structurally in
    // RegionEcologyVisualWiringTest.
    // ---------------------------------------------------------------------------------------------

    @Test
    void blendedDegradationStageDoesNotHideAGenuinelyRecoveringUnit() {
        // A unit mid-recovery (degradation 3.0, recovery 1.5 -> own severity 1.5) surrounded by fully
        // degraded neighbours (severity 4.0): the blend pulls the effective stage up into the
        // degradation family. Rule R requires routing by the unit's OWN succession state, which is
        // recovery-family, so a blended degradation stage must not re-present it as degradation.
        SuccessionState state = new SuccessionState();
        state.setStage(SuccessionModel.Stage.DEVELOPING_RECOVERY);
        state.setDegradationProgress(3.0);
        state.setRecoveryProgress(1.5);

        SuccessionModel.Stage effective = SpatialEcology.effectiveStage(
            state, new double[] {4, 4, 4, 4}, 0.35);
        assertTrue(effective.isDegradation(),
            "precondition: the blend presents the recovering unit as degradation-family");
        assertTrue(state.isRecovering(),
            "Rule R: the authoritative local state is recovery-family, so routing must favour recovery");
    }

    @Test
    void matureUnitIsNeverBlendedOrMisrouted() {
        // ANCIENT/mature stability: a mature unit keeps its own stage regardless of neighbours and
        // reports as mature, so the router's ANCIENT guard applies before any recovery routing.
        SuccessionState ancient = new SuccessionState();
        ancient.setStage(SuccessionModel.Stage.ANCIENT);
        assertEquals(SuccessionModel.Stage.ANCIENT,
            SpatialEcology.effectiveStage(ancient, new double[] {4, 4, 4, 4}, 0.35),
            "maturity is a stable condition; neighbours cannot degrade it");
        assertTrue(ancient.isMature());
    }
}
