package com.utdmod.tension;

import com.utdmod.replay.OfflineFieldReplay;
import com.utdmod.replay.ScenarioCatalog;
import com.utdmod.replay.SemanticReplayEvent;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Stage E acceptance gates that exercise the production field path via
 * {@link OfflineFieldReplay} / {@link SubstrateState} (handoff §8 items not already
 * covered solely by Stage B–D suites).
 *
 * <p>Machine-readable matrix lives in
 * {@code docs/implementation/field_contract_stage_e_gates.json}.
 */
public class StageEAcceptanceGateTest {

    @Test
    void oneMiningActionRaisesBriefAWithoutMeaningfulScar() {
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(
            ScenarioCatalog.oneMiningAction(), 80, 1, true);
        double peakA = r.trajectory.stream().mapToDouble(s -> s.activation).max().orElse(0.0);
        // Production stone mining (0.042) yields small A after S attenuation + Euler step.
        assertTrue(peakA > 1e-3, "Single mining action must briefly raise A: peakA=" + peakA);
        assertTrue(r.finalState.getActivation() < peakA,
            "A must decay after the single impulse");
        assertTrue(r.finalState.getMemory() < 0.05,
            "One event must not form meaningful Memory: M=" + r.finalState.getMemory());
        assertTrue(r.finalState.getFieldDepth() < 0.02,
            "One event must not meaningfully scar Depth: D=" + r.finalState.getFieldDepth());
    }

    @Test
    void sustainedMiningBuildsMoreActivationThanSparseEqualCount() {
        OfflineFieldReplay.Result sustained = OfflineFieldReplay.run(
            ScenarioCatalog.sustainedMining(), 160, 40, false);
        OfflineFieldReplay.Result sparse = OfflineFieldReplay.run(
            ScenarioCatalog.sparseMining(), 960, 120, false);

        double peakSustained = sustained.trajectory.stream()
            .mapToDouble(s -> s.activation).max().orElse(0.0);
        double peakSparse = sparse.trajectory.stream()
            .mapToDouble(s -> s.activation).max().orElse(0.0);
        assertTrue(peakSustained > peakSparse,
            "Sustained mining should peak A higher than equal-count sparse mining (sustained="
                + peakSustained + ", sparse=" + peakSparse + ")");
        assertTrue(sparse.finalState.getFieldDepth() >= 0.0);
        // Sparse still accumulates some Depth history without needing sustained Memory.
        assertTrue(sparse.finalState.getFieldDepth() > 0.0
                || sparse.trajectory.stream().anyMatch(s -> s.depth > 1e-6),
            "Sparse repeated mining must leave a non-zero Depth trail somewhere");
    }

    @Test
    void recoveryAFasterThanMFasterThanD() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();

        // Drive: sustained impulses.
        for (int i = 0; i < 200; i++) {
            state.applyUnifiedFieldStep(0.05, 0.0, stencil, params);
        }
        double aPeak = state.getActivation();
        double mPeak = state.getMemory();
        double dPeak = state.getFieldDepth();
        assertTrue(aPeak > 0.05, "Need elevated A before recovery window");
        assertTrue(mPeak > 0.01 || dPeak > 0.0, "Need M or D history before recovery window");

        // Idle recovery.
        for (int i = 0; i < 80; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }
        double aAfter = state.getActivation();
        double mAfter = state.getMemory();
        double dAfter = state.getFieldDepth();

        double aFrac = aPeak > 1e-9 ? aAfter / aPeak : 0.0;
        double mFrac = mPeak > 1e-9 ? mAfter / mPeak : 1.0;
        double dFrac = dPeak > 1e-9 ? dAfter / dPeak : 1.0;

        assertTrue(aFrac < mFrac + 0.05,
            "A should decay at least as fast as M (aFrac=" + aFrac + ", mFrac=" + mFrac + ")");
        if (dPeak > 1e-4 && mPeak > 1e-4) {
            assertTrue(mFrac <= dFrac + 0.15,
                "M should not out-persist D (mFrac=" + mFrac + ", dFrac=" + dFrac + ")");
        }
        assertTrue(dAfter >= 0.0 && Double.isFinite(dAfter));
    }

    @Test
    void longRunningMineStaysBounded() {
        List<SemanticReplayEvent> events = ScenarioCatalog.longRunningMine();
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 2500, 50, true);
        SubstrateState s = r.finalState;
        ParameterSet params = new ParameterSet();
        double peakA = r.trajectory.stream().mapToDouble(t -> t.activation).max().orElse(0.0);
        double peakD = r.trajectory.stream().mapToDouble(t -> t.depth).max().orElse(0.0);
        assertTrue(Double.isFinite(s.getActivation()) && s.getActivation() <= params.v2ClampMax);
        assertTrue(Double.isFinite(s.getMemory()) && s.getMemory() <= params.v2ClampMax);
        assertTrue(Double.isFinite(s.getFieldDepth()) && s.getFieldDepth() <= params.v2ClampMax);
        assertTrue(s.getStructuralResistance() >= 0.0 && s.getStructuralResistance() <= 1.0);
        assertTrue(peakA > 1e-3, "Long quarry should elevate A somewhere: peakA=" + peakA);
        assertTrue(peakD > 0.0 || s.getFieldDepth() > 0.0,
            "Long quarry should accumulate Depth: peakD=" + peakD + " finalD=" + s.getFieldDepth());
    }

    @Test
    void performanceSmokeTenThousandSteps() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        long t0 = System.nanoTime();
        for (int i = 0; i < 10_000; i++) {
            double impulse = (i % 11 == 0) ? 0.04 : 0.0;
            state.applyUnifiedFieldStep(impulse, 0.0, stencil, params);
        }
        long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;
        assertTrue(Double.isFinite(state.getActivation()));
        // Soft budget: single-chunk Euler must stay cheap on CI/dev machines.
        assertTrue(elapsedMs < 5_000L,
            "10k single-chunk steps should finish under 5s; took " + elapsedMs + "ms");
    }
}
