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

/**
 * Phase 2 controlled experiments: memory formation and decay, measured against the
 * PRODUCTION substrate equations via {@link SubstrateState#applyUnifiedFieldStep}.
 *
 * <p>Protocol (see analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/): single isolated
 * chunk (zero stencil, no transport), production {@link ParameterSet} defaults, only
 * {@code memoryFormationThreshold} overridden per candidate. Disturbance models are the
 * measured campaign rates: stone impulse 0.042, walk 0.003/tick (A-1 x2), pre-A-1 walk
 * 0.0015/tick, integration cadence 5 ticks = one step per 0.25 s.
 *
 * <p>These are measurement experiments, not regression assertions: they must not fail on
 * observed values, only on structural impossibilities (NaN, negative state).
 * Outputs are written to
 * {@code analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase2/}.
 */
public class Phase2MemoryFormationExperiments {

    private static final Path OUT = Paths.get(
        "analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase2");

    /** One step = 0.25 s game time. */
    private static final double STEP_SECONDS = 0.25;

    /** Stone mining impulse (production ChunkTensionManager). */
    private static final double STONE_IMPULSE = 0.042;

    private static void writeCsv(String name, String content) throws IOException {
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve(name)))) {
            w.print(content);
        }
    }

    private static String fmt(double v) {
        return Double.isFinite(v) ? String.format("%.6f", v) : "NaN";
    }

    /** Drive one isolated chunk for {@code steps} steps at constant external input. */
    private static double[] runSteady(ParameterSet p, double extPerStep, int steps) {
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState s = new SubstrateState();
        double firstM = -1, peakM = 0, peakA = 0;
        int firstMStep = -1;
        for (int i = 0; i < steps; i++) {
            s.applyUnifiedFieldStep(extPerStep, 0.0, stencil, p);
            double a = s.getActivation(), m = s.getMemory();
            if (m > 1e-6 && firstMStep < 0) { firstMStep = i; firstM = m; }
            peakM = Math.max(peakM, m);
            peakA = Math.max(peakA, a);
            assert Double.isFinite(a) && Double.isFinite(m) : "non-finite field";
        }
        return new double[]{firstMStep >= 0 ? (firstMStep + 1) * STEP_SECONDS : -1.0,
            peakA, peakM, s.getActivation(), s.getMemory(), s.getFieldDepth()};
    }

    /** Burst of {@code blocks} stone blocks evenly over {@code seconds}, then relax. */
    private static double[] runBurst(ParameterSet p, int blocks, double seconds,
                                     double relaxSeconds) {
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState s = new SubstrateState();
        int burstSteps = (int) Math.round(seconds / STEP_SECONDS);
        double perStep = (blocks * STONE_IMPULSE) / Math.max(1, burstSteps);
        double peakM = 0, peakA = 0;
        int firstMStep = -1;
        for (int i = 0; i < burstSteps; i++) {
            s.applyUnifiedFieldStep(perStep, 0.0, stencil, p);
            if (s.getMemory() > 1e-6 && firstMStep < 0) firstMStep = i;
            peakM = Math.max(peakM, s.getMemory());
            peakA = Math.max(peakA, s.getActivation());
        }
        int relaxSteps = (int) Math.round(relaxSeconds / STEP_SECONDS);
        double mGateCross = -1, mHalf = -1, startM = s.getMemory();
        for (int i = 0; i < relaxSteps; i++) {
            s.applyUnifiedFieldStep(0.0, 0.0, stencil, p);
            if (mGateCross < 0 && s.getMemory() < 0.0417) mGateCross = (i + 1) * STEP_SECONDS;
            if (mHalf < 0 && s.getMemory() < startM / 2) mHalf = (i + 1) * STEP_SECONDS;
        }
        return new double[]{firstMStep >= 0 ? (firstMStep + 1) * STEP_SECONDS : -1,
            peakA, peakM, startM, mHalf, mGateCross, s.getMemory(), s.getFieldDepth()};
    }

    /**
     * EXP-2.1 threshold scan. For each candidate threshold, drive the campaign-realistic
     * disturbance mixes and record time-to-first-M, peak A/M, and end state.
     */
    @Test
    void exp2_1_thresholdScan() throws IOException {
        double[] thresholds = {0.008, 0.010, 0.012, 0.02, 0.05};
        // Disturbance mixes (external input per step):
        // walk_a1      : continuous walking, A-1 amended (0.003/tick x 5)
        // walk_pre     : pre-A-1 walking (0.0015/tick x 5) — the campaign regime
        // walk_slow    : Baritone-speed pathing now counted (0.002/tick x 5)
        // mine05       : 0.5 blocks/s stone mining, stationary (no movement counted)
        // mine05_walk  : 0.5 bps mining + pre-A-1 walking (realistic manual session)
        // mine1_esc    : 1 bps mining with rate escalation multiplier ~2
        // mine02       : 0.2 bps sparse manual mining
        String[][] mixes = {
            {"walk_a1", "0.015"},
            {"walk_pre", "0.0075"},
            {"walk_slow", "0.010"},
            {"mine05", "0.010500"},
            {"mine05_walk", "0.018"},
            {"mine1_esc", "0.021"},
            {"mine02", "0.0042"},
        };
        StringBuilder sb = new StringBuilder(
            "threshold,mix,time_to_first_M_s,peak_A,peak_M,end_A,end_M,end_D\n");
        for (double th : thresholds) {
            for (String[] mix : mixes) {
                ParameterSet p = new ParameterSet();
                p.memoryFormationThreshold = th;
                double[] r = runSteady(p, Double.parseDouble(mix[1]), 4000); // 1000 s
                sb.append(fmt(th)).append(',').append(mix[0]).append(',')
                  .append(fmt(r[0])).append(',').append(fmt(r[1])).append(',')
                  .append(fmt(r[2])).append(',').append(fmt(r[3])).append(',')
                  .append(fmt(r[4])).append(',').append(fmt(r[5])).append('\n');
            }
        }
        writeCsv("exp2_1_threshold_scan.csv", sb.toString());
    }

    /**
     * EXP-2.2 formation under burst disturbances (mining sessions), then relaxation.
     * 100-block burst over 20 s at threshold candidates + current.
     */
    @Test
    void exp2_2_burstFormation() throws IOException {
        StringBuilder sb = new StringBuilder(
            "threshold,blocks,duration_s,time_to_first_M_s,peak_A,peak_M,M_at_burst_end,"
            + "M_half_life_s,M_below_eco_gate_s,M_after_relax,D_after_relax\n");
        double[] thresholds = {0.008, 0.010, 0.012, 0.02};
        int[] blockCounts = {10, 100, 400};
        for (double th : thresholds) {
            for (int blocks : blockCounts) {
                for (double dur : new double[]{20.0, 100.0}) {
                    ParameterSet p = new ParameterSet();
                    p.memoryFormationThreshold = th;
                    double[] r = runBurst(p, blocks, dur, 86400); // 24 h relax
                    sb.append(fmt(th)).append(',').append(blocks).append(',').append(dur)
                      .append(',').append(fmt(r[0])).append(',').append(fmt(r[1])).append(',')
                      .append(fmt(r[2])).append(',').append(fmt(r[3])).append(',')
                      .append(fmt(r[4])).append(',').append(fmt(r[5])).append(',')
                      .append(fmt(r[6])).append(',').append(fmt(r[7])).append('\n');
                }
            }
        }
        writeCsv("exp2_2_burst_formation.csv", sb.toString());
    }

    /**
     * EXP-2.3 negative controls: zero input and sparse isolated events must never form M
     * at any candidate threshold (one isolated stone block every 60 s for 10 h).
     */
    @Test
    void exp2_3_negativeControls() throws IOException {
        SpatialStencil stencil = new SpatialStencil();
        StringBuilder sb = new StringBuilder("scenario,threshold,final_M,final_A\n");
        for (double th : new double[]{0.008, 0.010, 0.012, 0.02}) {
            // zero input, 10 h
            ParameterSet p = new ParameterSet();
            p.memoryFormationThreshold = th;
            SubstrateState s = new SubstrateState();
            for (int i = 0; i < 144000; i++) s.applyUnifiedFieldStep(0.0, 0.0, stencil, p);
            sb.append("zero_input_10h,").append(fmt(th)).append(',')
              .append(fmt(s.getMemory())).append(',').append(fmt(s.getActivation())).append('\n');
            // one stone block every 60 s, 10 h
            s = new SubstrateState();
            for (int i = 0; i < 144000; i++) {
                double ext = (i % 240 == 0) ? STONE_IMPULSE : 0.0; // every 60 s
                s.applyUnifiedFieldStep(ext, 0.0, stencil, p);
            }
            sb.append("isolated_block_60s,").append(fmt(th)).append(',')
              .append(fmt(s.getMemory())).append(',').append(fmt(s.getActivation())).append('\n');
        }
        writeCsv("exp2_3_negative_controls.csv", sb.toString());
    }

    /**
     * EXP-2.4 memory decay under controlled D and activity. Seeds M via sustained drive,
     * then decays with D pinned (isolated) or evolving (coupled).
     */
    @Test
    void exp2_4_decay() throws IOException {
        StringBuilder sb = new StringBuilder(
            "mode,pinned_D,activity_ext_per_step,seed_M,M_half_life_s,"
            + "M_below_eco_gate_s,M_at_6h,M_at_24h,D_at_24h\n");
        // Seed: 1 bps escalated mining for 600 s at threshold 0.008 (most permissive) so
        // M forms robustly, then stop and measure decay.
        for (double pinnedD : new double[]{0.0, 0.5, 1.5}) {
            for (double act : new double[]{0.0, 0.002, 0.006}) {
                ParameterSet p = new ParameterSet();
                p.memoryFormationThreshold = 0.008;
                SpatialStencil stencil = new SpatialStencil();
                SubstrateState s = new SubstrateState();
                for (int i = 0; i < 2400; i++) s.applyUnifiedFieldStep(0.021, 0.0, stencil, p);
                double seedM = s.getMemory();
                double half = -1, gate = -1;
                double t = 0;
                for (int i = 0; i < 345600; i++) { // 24 h
                    s.applyUnifiedFieldStep(act, 0.0, stencil, p);
                    // pin D for the "isolated" series by restoring it each step
                    s.restoreFromPersistence(s.getActivation(), s.getMemory(), 0.0, pinnedD,
                        s.getBaseline(), 0.0, s.getReadiness(), s.getRadius(), s.getCapacity(),
                        s.getPeakActivation(), s.getConvergence(), s.getStructuralResistance(),
                        s.getMemoryTimerSeconds(), s.getStabilityTimerSeconds(), s.getBurstEwma(),
                        s.getActivationExposure(), s.getFlowExposure());
                    t = (i + 1) * STEP_SECONDS;
                    if (half < 0 && s.getMemory() < seedM / 2) half = t;
                    if (gate < 0 && s.getMemory() < 0.0417) gate = t;
                    if (i == 86400 - 1) {
                        // record at 6 h
                    }
                }
                double m6 = -1;
                // rerun to capture 6h point (cheap; deterministic)
                SubstrateState s2 = new SubstrateState();
                for (int i = 0; i < 2400; i++) s2.applyUnifiedFieldStep(0.021, 0.0, stencil, p);
                for (int i = 0; i < 86400; i++) {
                    s2.applyUnifiedFieldStep(act, 0.0, stencil, p);
                    s2.restoreFromPersistence(s2.getActivation(), s2.getMemory(), 0.0, pinnedD,
                        s2.getBaseline(), 0.0, s2.getReadiness(), s2.getRadius(), s2.getCapacity(),
                        s2.getPeakActivation(), s2.getConvergence(), s2.getStructuralResistance(),
                        s2.getMemoryTimerSeconds(), s2.getStabilityTimerSeconds(), s2.getBurstEwma(),
                        s2.getActivationExposure(), s2.getFlowExposure());
                }
                m6 = s2.getMemory();
                sb.append("isolated_pinnedD,").append(fmt(pinnedD)).append(',').append(fmt(act))
                  .append(',').append(fmt(seedM)).append(',').append(fmt(half)).append(',')
                  .append(fmt(gate)).append(',').append(fmt(m6)).append(',')
                  .append(fmt(s.getMemory())).append(',').append(fmt(s.getFieldDepth()))
                  .append('\n');
            }
        }
        writeCsv("exp2_4_decay.csv", sb.toString());
    }
}
