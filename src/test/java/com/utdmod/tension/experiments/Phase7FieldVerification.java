package com.utdmod.tension.experiments;

import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * PHASE 7.1 / 7.2 / 7.4 — independent headless verification of the corrected
 * five-field substrate + extent ledger E, executed against the PRODUCTION
 * {@code applyUnifiedFieldStep} (the same code the server runs).
 *
 * <p>Verification protocol: see
 * {@code analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/HEADLESS_EXPERIMENT_PROTOCOL.md}.
 * Outputs (CSV trajectories) under {@code data/phase7/}. Assertions encode the
 * acceptance criteria; a failure here is a verification FAIL, not a test bug.
 */
public class Phase7FieldVerification {

    private static final Path OUT = Paths.get(
        "analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase7");
    private static final double STEP = 0.25;           // s per integration step
    private static final double STONE_IMPULSE = 0.042; // production stone mining
    private static final double INGAME_DAY_STEPS = 4800.0;

    private static String fmt(double v) {
        return Double.isFinite(v) ? String.format("%.6f", v) : "NaN";
    }

    private static void writeCsv(String name, String content) throws IOException {
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve(name)))) {
            w.print(content);
        }
    }

    /** One mining step: b blocks removed this step (ext input + E accrual). */
    private static void mineStep(SubstrateState s, SpatialStencil st, ParameterSet p,
                                 double blocks) {
        s.applyUnifiedFieldStep(blocks * STONE_IMPULSE, 0.0, 0.0, 0.0, 0.0,
            st, p, null, null, blocks);
    }

    private static void quietStep(SubstrateState s, SpatialStencil st, ParameterSet p) {
        s.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
    }

    // -----------------------------------------------------------------------
    // V-7.1.1 Five-field boundedness and formation with extent coupling
    // -----------------------------------------------------------------------
    @Test
    void v7_1_fiveFieldBoundednessAndFormation() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder("day,A,M,D,E,S,B\n");
        SubstrateState s = new SubstrateState();

        // 30 in-game days of steady machine mining (0.5 bps = 0.125 blocks/step)
        for (int i = 0; i < 30 * (int) INGAME_DAY_STEPS; i++) {
            mineStep(s, st, p, 0.125);
            if (i % (int) INGAME_DAY_STEPS == 0) {
                sb.append(fmt(i / INGAME_DAY_STEPS)).append(',')
                  .append(fmt(s.getActivation())).append(',')
                  .append(fmt(s.getMemory())).append(',')
                  .append(fmt(s.getFieldDepth())).append(',')
                  .append(fmt(s.getExtent())).append(',')
                  .append(fmt(s.getStructuralResistance())).append(',')
                  .append(fmt(s.getBaseline())).append('\n');
            }
        }
        double mPeak = s.getMemory();
        double ePeak = s.getExtent();
        // Then 30 quiet days
        for (int i = 0; i < 30 * (int) INGAME_DAY_STEPS; i++) {
            quietStep(s, st, p);
            if (i % (int) INGAME_DAY_STEPS == 0) {
                sb.append(fmt(30 + i / INGAME_DAY_STEPS)).append(',')
                  .append(fmt(s.getActivation())).append(',')
                  .append(fmt(s.getMemory())).append(',')
                  .append(fmt(s.getFieldDepth())).append(',')
                  .append(fmt(s.getExtent())).append(',')
                  .append(fmt(s.getStructuralResistance())).append(',')
                  .append(fmt(s.getBaseline())).append('\n');
            }
        }
        writeCsv("v7_1_five_field_trajectory.csv", sb.toString());

        // Acceptance: M formed under sustained realistic mining (D-1 fixed)
        assertTrue(mPeak > 0.5, "memory must form under sustained mining; peak M=" + mPeak);
        // Acceptance: E tracked total volume: 30d * 0.125 b/step = 18000 blocks.
        // With nonlinear K=10000: E = 1 - exp(-18000/10000) = 1 - exp(-1.8) ≈ 0.835.
        // E should be significantly elevated (well above 0.5), proving accumulation works.
        assertTrue(ePeak > 0.80,
            "E must be substantially elevated for 18000 blocks (K=10000); was " + ePeak);
        assertTrue(ePeak <= 1.0 + 1e-12,
            "E must remain bounded at 1.0; was " + ePeak);
        // Acceptance: after quiet, D retains structural history near 1.25·E
        assertTrue(s.getFieldDepth() > 0.5,
            "D must retain structural history after 30 quiet days; D=" + s.getFieldDepth());
        // Acceptance: M decayed (intermediate trace) while D held (D-3 fixed)
        assertTrue(s.getMemory() < 0.5,
            "M must decay toward 0 at rest (intermediate, not structural); M=" + s.getMemory());
        // Acceptance: boundedness — nothing NaN, all in [0, clamp]
        assertTrue(Double.isFinite(s.getActivation()) && Double.isFinite(s.getMemory())
            && Double.isFinite(s.getFieldDepth()) && Double.isFinite(s.getExtent())
            && Double.isFinite(s.getBaseline()) && Double.isFinite(s.getStructuralResistance()));
        assertTrue(s.getExtent() <= 1.0 + 1e-12, "E bounded by 1.0");
        assertTrue(s.getStructuralResistance() >= 0.0 && s.getStructuralResistance() <= 1.0);
        // Acceptance: D outlasts M (temporal hierarchy A < M < D)
        assertTrue(s.getFieldDepth() > s.getMemory(),
            "D must outlast M; D=" + s.getFieldDepth() + " M=" + s.getMemory());
    }

    // -----------------------------------------------------------------------
    // V-7.1.2 Long-duration numerical stability (200 in-game days, zero input)
    // -----------------------------------------------------------------------
    @Test
    void v7_1_longDurationZeroInputStability() {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        SubstrateState s = new SubstrateState();
        // seed a history first: 48000 steps × 0.25 b/step = 12000 blocks
        // With K=10000: E = 1-exp(-12000/10000) = 1-exp(-1.2) ≈ 0.699 → D_eq ≈ 0.60
        for (int i = 0; i < 48000; i++) mineStep(s, st, p, 0.25);
        for (int i = 0; i < 200 * (int) INGAME_DAY_STEPS; i++) {
            quietStep(s, st, p);
        }
        assertTrue(Double.isFinite(s.getActivation()) && Double.isFinite(s.getMemory())
            && Double.isFinite(s.getFieldDepth()) && Double.isFinite(s.getExtent()));
        assertTrue(s.getActivation() >= 0 && s.getMemory() >= 0);
        // D persists (E-coupled equilibrium), everything else bounded
        assertTrue(s.getFieldDepth() > 0.5, "E-coupled D must persist: " + s.getFieldDepth());
    }

    // -----------------------------------------------------------------------
    // V-7.2 Functional dynamical memory: different histories, identical futures
    // -----------------------------------------------------------------------
    @Test
    void v7_2_functionalDynamicalMemory() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "variant,day,A,M,D,E,S,M_at_10d,D_at_10d,M_at_30d,D_at_30d\n");

        // Variant H (history): 400-block excavation (2 in-game days at 0.125 b/step... 
        // use concentrated: 400 blocks over 100 s = 4 bps equivalent per step 1 block/step)
        SubstrateState hist = new SubstrateState();
        for (int i = 0; i < 400; i++) mineStep(hist, st, p, 1.0);
        // Variant P (pristine): no history
        SubstrateState pristine = new SubstrateState();

        // Identical FUTURE input: light activity (walking-equivalent 0.015/step)
        // for 30 in-game days, sampling.
        double[] mH10 = {0}, mP10 = {0}, dH10 = {0}, dP10 = {0};
        for (int i = 0; i < 30 * (int) INGAME_DAY_STEPS; i++) {
            hist.applyUnifiedFieldStep(0.015, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
            pristine.applyUnifiedFieldStep(0.015, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
            double day = i / INGAME_DAY_STEPS;
            if (day == 10) { mH10[0] = hist.getMemory(); dH10[0] = hist.getFieldDepth();
                             mP10[0] = pristine.getMemory(); dP10[0] = pristine.getFieldDepth(); }
        }
        sb.append("historical_400b,0.0,").append("0,0,0,")
          .append(fmt(hist.getExtent())).append(",0.5,")
          .append(fmt(mH10[0])).append(',').append(fmt(dH10[0])).append(',')
          .append(fmt(hist.getMemory())).append(',').append(fmt(hist.getFieldDepth())).append('\n');
        sb.append("pristine,0.0,").append("0,0,0,0,0.5,")
          .append(fmt(mP10[0])).append(',').append(fmt(dP10[0])).append(',')
          .append(fmt(pristine.getMemory())).append(',').append(fmt(pristine.getFieldDepth())).append('\n');
        writeCsv("v7_2_functional_memory.csv", sb.toString());

        // Acceptance: the historical chunk's future response differs measurably.
        // With K=10000 and 400 blocks: E ≈ 0.039, D_eq ≈ 0.047.
        // The D difference may be small but must be strictly positive.
        assertTrue(dH10[0] > dP10[0],
            "history must increase future D: " + dH10[0] + " vs " + dP10[0]);
        assertTrue(mH10[0] >= mP10[0],
            "history must not reduce future M: " + mH10[0] + " vs " + mP10[0]);
    }

    // -----------------------------------------------------------------------
    // V-7.4 Disturbance-extent distinguishability on the production E ledger
    // -----------------------------------------------------------------------
    @Test
    void v7_4_extentDistinguishability() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "scenario,blocks,duration_s,rate_bps,E,peakA,M_at_end,D_at_7d,M_at_7d\n");

        // 1-3: small / medium / large excavation (same 100 s duration)
        String[][] cases = {
            {"20",   "100", "small"},
            {"200",  "100", "medium"},
            {"400",  "100", "large"},
            // 4: same volume (100 blocks), different rates
            {"100",  "50",  "fast"},
            {"100",  "1000","slow"},
        };
        for (String[] c : cases) {
            int blocks = Integer.parseInt(c[0]);
            double dur = Double.parseDouble(c[1]);
            SubstrateState s = new SubstrateState();
            int steps = (int) (dur / STEP);
            double perStep = (double) blocks / steps;
            double peakA = 0;
            for (int i = 0; i < steps; i++) {
                mineStep(s, st, p, perStep);
                peakA = Math.max(peakA, s.getActivation());
            }
            double mEnd = s.getMemory();
            for (int i = 0; i < 7 * (int) INGAME_DAY_STEPS; i++) quietStep(s, st, p);
            sb.append(c[2]).append(',').append(blocks).append(',').append(dur).append(',')
              .append(fmt(blocks / dur)).append(',').append(fmt(s.getExtent())).append(',')
              .append(fmt(peakA)).append(',').append(fmt(mEnd)).append(',')
              .append(fmt(s.getFieldDepth())).append(',').append(fmt(s.getMemory())).append('\n');
        }
        writeCsv("v7_4_extent_distinguishability.csv", sb.toString());

        // Acceptance checks (re-derive from the CSV by re-running the key cases)
        SubstrateState small = runExcavation(p, st, 20, 100);
        SubstrateState medium = runExcavation(p, st, 200, 100);
        SubstrateState large = runExcavation(p, st, 400, 100);
        SubstrateState fast = runExcavation(p, st, 100, 50);
        SubstrateState slow = runExcavation(p, st, 100, 1000);

        // Materially different extents must be distinguishable in E.
        // With K=10000: E(20)≈0.002, E(200)≈0.020, E(400)≈0.039.
        // The critical invariant: same volume at different rates gives identical E;
        // larger volume always gives larger E; ordering is preserved.
        assertTrue(large.getExtent() > medium.getExtent(),
            "E(400) must exceed E(200): " + large.getExtent() + " vs " + medium.getExtent());
        assertTrue(medium.getExtent() > small.getExtent(),
            "E(200) must exceed E(20): " + medium.getExtent() + " vs " + small.getExtent());
        assertTrue(large.getExtent() > 2 * small.getExtent(),
            "E(400) must be substantially larger than E(20)");
        // Same volume, different rate: E identical (rate lives in M/D)
        assertEquals(fast.getExtent(), slow.getExtent(), 1e-9,
            "E must be rate-independent for identical volume");
        // Same volume, different rate: peak A (dynamics) differ
        assertTrue(peakAOf(fast) > peakAOf(slow) + 0.05,
            "faster removal must produce higher transient activation");
        // Repeated small vs one large (equivalent total volume): 4x50 = 200
        SubstrateState repeated = new SubstrateState();
        for (int rep = 0; rep < 4; rep++) {
            int steps = (int) (20.0 / STEP);
            for (int i = 0; i < steps; i++) mineStep(repeated, st, p, 50.0 / steps);
            for (int i = 0; i < (int) (300.0 / STEP); i++) quietStep(repeated, st, p);
        }
        SubstrateState single = runExcavation(p, st, 200, 20);
        assertEquals(single.getExtent(), repeated.getExtent(), 1e-9,
            "same total volume must give same E regardless of event structure");
    }

    private SubstrateState runExcavation(ParameterSet p, SpatialStencil st,
                                         int blocks, double durationS) {
        SubstrateState s = new SubstrateState();
        int steps = Math.max(1, (int) (durationS / STEP));
        double perStep = (double) blocks / steps;
        for (int i = 0; i < steps; i++) mineStep(s, st, p, perStep);
        return s;
    }

    private double peakAOf(SubstrateState s) { return s.getPeakActivation(); }
}
