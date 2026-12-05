package com.utdmod.tension.experiments;

import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.Test;

import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * Phase 3 experiments: D decay sensitivity and extent distinguishability.
 *
 * <p>EXP-3.1: D half-life sweep — what v3FieldDepthDecay value produces M &lt; D lifetime
 * ordering and week-scale structural persistence?
 * <p>EXP-3.2: Extent distinguishability via E — does a bounded E accumulator let the
 * system distinguish small/medium/large excavations and rate-vs-volume histories?
 */
public class Phase3DepthAndExtentExperiments {

    private static final Path OUT = Paths.get(
        "analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase3");
    private static final double STEP_SECONDS = 0.25;
    private static final double STONE_IMPULSE = 0.042;
    /** One in-game day = 20 real minutes = 1200 s = 4800 steps. */
    private static final double INGAME_DAY_STEPS = 4800.0;

    private static String fmt(double v) {
        if (!Double.isFinite(v)) return "NaN";
        if (Math.abs(v) < 1e-9) return "0.000000";
        return String.format("%.6f", v);
    }

    // -----------------------------------------------------------------------
    // EXP-3.1 D decay sensitivity sweep
    // -----------------------------------------------------------------------

    /**
     * Drive the substrate with a standard saturating burst (400 blocks, 100 s), then
     * relax and record D at multiple horizons under different v3FieldDepthDecay values.
     *
     * <p>Also records the horizon at which D &lt; M (M measured in coupled relax), to
     * confirm temporal hierarchy A &lt; M &lt; D for each decay candidate.
     *
     * <p>Candidates: current (2.0E-5), 2× slower (1.0E-5), 5× slower (4.0E-6), 10× slower
     * (2.0E-6). Note: depthSelfDamping (1.0E-4) and depthErosionGain are not changed
     * — the effective rate seen by the full equation includes those; the parameter
     * sweep is on v3FieldDepthDecay only to isolate its contribution.
     */
    @Test
    void exp3_1_depthDecaySensitivity() throws Exception {
        // days at which we record D and M
        double[] horizonDays = {0.5, 1, 2, 3, 7, 14, 30, 90};
        double[] decayValues = {2.0e-5, 1.0e-5, 5.0e-6, 2.0e-6, 1.0e-6};
        // Also sweep depthSelfDamping alongside v3FieldDepthDecay for context
        // (keeping depthSelfDamping at production 1.0E-4 for all; that's the dominant term)
        StringBuilder sb = new StringBuilder(
            "decay,blocks,D_at_burst_end,M_at_burst_end");
        for (double h : horizonDays) sb.append(",D_at_").append(fmt(h)).append("d,M_at_").append(fmt(h)).append("d");
        sb.append(",D_below_M_day\n");

        for (double decay : decayValues) {
            for (int blocks : new int[]{100, 400}) {
                ParameterSet p = new ParameterSet();
                p.v3FieldDepthDecay = decay;
                SpatialStencil stencil = new SpatialStencil();
                SubstrateState s = new SubstrateState();

                // Drive burst
                int burstSteps = (int) (100.0 / STEP_SECONDS);
                double perStep = (blocks * STONE_IMPULSE) / (double) burstSteps;
                for (int i = 0; i < burstSteps; i++) {
                    s.applyUnifiedFieldStep(perStep, 0.0, stencil, p);
                }
                double dBurst = s.getFieldDepth(), mBurst = s.getMemory();
                sb.append(fmt(decay)).append(',').append(blocks)
                  .append(',').append(fmt(dBurst)).append(',').append(fmt(mBurst));

                // Relax
                double dBelowM = -1.0;
                double[] dHorizon = new double[horizonDays.length];
                double[] mHorizon = new double[horizonDays.length];
                int maxHorizonSteps = (int) (horizonDays[horizonDays.length - 1] * INGAME_DAY_STEPS);
                int hi = 0;
                for (int i = 0; i < maxHorizonSteps; i++) {
                    s.applyUnifiedFieldStep(0.0, 0.0, stencil, p);
                    double day = (i + 1) / INGAME_DAY_STEPS;
                    if (hi < horizonDays.length && day >= horizonDays[hi] - 1e-9) {
                        dHorizon[hi] = s.getFieldDepth();
                        mHorizon[hi] = s.getMemory();
                        hi++;
                    }
                    if (dBelowM < 0 && s.getFieldDepth() < s.getMemory() && s.getMemory() > 1e-6) {
                        dBelowM = day;
                    }
                }
                for (int i = 0; i < horizonDays.length; i++) {
                    sb.append(',').append(fmt(dHorizon[i])).append(',').append(fmt(mHorizon[i]));
                }
                sb.append(',').append(fmt(dBelowM)).append('\n');
            }
        }
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve("exp3_1_depth_decay_sensitivity.csv")))) {
            w.print(sb);
        }
    }

    // -----------------------------------------------------------------------
    // EXP-3.2 Disturbance-extent distinguishability via E accumulator
    // -----------------------------------------------------------------------

    /**
     * Bounded monotone extent accumulator E (the proposed Phase 3 addition).
     * E lives alongside A/M/D/B/S but is not a substrate field (no derivative coupling
     * into A/M/D); it records cumulative physical disturbance via block-removal events.
     *
     * <p>Update rule: {@code E_next = min(Emax, E + blocks_this_step * Eperblock)}
     * where Eperblock = 1/EMAX_BLOCKS normalises to [0,1] over EMAX_BLOCKS blocks.
     * Recovery: none (permanent record — the question is whether *any* excavation occurred,
     * not whether it was recent). Design decision to be confirmed in Phase 3 findings.
     *
     * <p>This experiment DOES NOT modify production code; it simulates E as a local
     * variable alongside the actual SubstrateState evolution to test distinguishability.
     */
    @Test
    void exp3_2_extentDistinguishability() throws Exception {
        double EMAX_BLOCKS = 500.0; // 500 blocks = fully disturbed chunk (saturating)
        double EMAX = 1.0;
        StringBuilder sb = new StringBuilder(
            "scenario,blocks,duration_s,rate_bps,final_E,final_D,final_M,D_at_7d,M_at_7d\n");
        SpatialStencil stencil = new SpatialStencil();

        // Scenarios from the Phase 3 protocol (compare by E and D/M at short+long horizon)
        Object[][] scenarios = {
            // {name, blocks, duration_s}
            {"small_20b_20s",   20,   20.0},
            {"medium_200b_20s", 200,  20.0},
            {"large_400b_20s",  400,  20.0},
            // Same volume at different rates
            {"100b_20s_fast",   100,  20.0},
            {"100b_200s_slow",  100,  200.0},
            // Spatial patterns: same total blocks in one chunk vs split across 2 chunks
            // (approximated as single-chunk here; spatial would require multiple state instances)
            {"50b_distributed", 50,   100.0},
            {"50b_concentrated",50,   20.0},
            // Repeated small vs one large
            {"4x50b_1200s",     200,  1200.0}, // 4 × 50-block events over 20 min, interleaved
            {"200b_1pulse",     200,  20.0},
        };

        for (Object[] sc : scenarios) {
            String name = (String)sc[0];
            int blocks = (int)sc[1];
            double duration = (double)sc[2];
            int burstSteps = (int) Math.max(1, duration / STEP_SECONDS);
            double perStep = (blocks * STONE_IMPULSE) / burstSteps;
            double ePerBlock = EMAX / EMAX_BLOCKS;

            ParameterSet p = new ParameterSet();
            // Use corrected depth decay (target from EXP-3.1 — will use 2.0E-6 as a placeholder;
            // corrected by Phase 3 decision before implementation)
            p.v3FieldDepthDecay = 2.0e-6;
            SubstrateState s = new SubstrateState();
            double E = 0.0;

            // For 4x50 scenario: 4 bursts of 50 blocks with 300 s gaps
            boolean repeated = name.startsWith("4x50");
            if (repeated) {
                for (int rep = 0; rep < 4; rep++) {
                    int bSteps = (int)(20.0 / STEP_SECONDS);
                    double bPerStep = 50 * STONE_IMPULSE / bSteps;
                    for (int i = 0; i < bSteps; i++) {
                        s.applyUnifiedFieldStep(bPerStep, 0.0, stencil, p);
                        double blkThisStep = bPerStep / STONE_IMPULSE;
                        E = Math.min(EMAX, E + blkThisStep * ePerBlock);
                    }
                    if (rep < 3) {
                        int gapSteps = (int)(300.0 / STEP_SECONDS);
                        for (int i = 0; i < gapSteps; i++) s.applyUnifiedFieldStep(0.0, 0.0, stencil, p);
                    }
                }
            } else {
                for (int i = 0; i < burstSteps; i++) {
                    s.applyUnifiedFieldStep(perStep, 0.0, stencil, p);
                    double blkThisStep = perStep / STONE_IMPULSE;
                    E = Math.min(EMAX, E + blkThisStep * ePerBlock);
                }
            }
            double eFinal = E, dFinal = s.getFieldDepth(), mFinal = s.getMemory();
            double rateBps = blocks / duration;

            // Relax 7 in-game days
            int relaxSteps = (int)(7 * INGAME_DAY_STEPS);
            for (int i = 0; i < relaxSteps; i++) s.applyUnifiedFieldStep(0.0, 0.0, stencil, p);
            sb.append(name).append(',').append(blocks).append(',').append(duration)
              .append(',').append(fmt(rateBps))
              .append(',').append(fmt(eFinal))
              .append(',').append(fmt(dFinal))
              .append(',').append(fmt(mFinal))
              .append(',').append(fmt(s.getFieldDepth()))
              .append(',').append(fmt(s.getMemory()))
              .append('\n');
        }

        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve("exp3_2_extent_distinguishability.csv")))) {
            w.print(sb);
        }
    }
}
