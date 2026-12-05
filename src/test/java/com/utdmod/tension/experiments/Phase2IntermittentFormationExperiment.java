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
import java.util.Random;

/**
 * EXP-2.5: memory formation under INTERMITTENT (campaign-realistic) disturbance.
 *
 * <p>Exp-2.1 used constant per-step input, which overstates formation: the production
 * qualification timer requires A to stay above threshold for 10 continuous seconds, and
 * bursty real mining (Poisson block arrivals) makes A dip below threshold between events.
 * This experiment models the campaign regime directly:
 *
 * <ul>
 *   <li>Mining: Poisson block arrivals at 0.2 / 0.5 / 1.0 blocks/s, stone impulse 0.042,
 *       with the production rate-escalation multiplier (recentRate + 1 per block,
 *       multiplier 1 + 0.12·rate).</li>
 *   <li>PRE-A1 movement: discarded entirely below the 0.01 sq displacement floor
 *       (Baritone pathing ~0.6-0.7 m/s) — the campaign regime.</li>
 *   <li>POST-A1 movement: walking counted, 0.003/tick on ~80% of ticks (pauses).</li>
 * </ul>
 *
 * Deterministic seed (4711) per scenario so results are reproducible.
 */
public class Phase2IntermittentFormationExperiment {

    private static final Path OUT = Paths.get(
        "analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase2");
    private static final double STEP_SECONDS = 0.25;
    private static final double STONE_IMPULSE = 0.042;

    private static String fmt(double v) {
        return Double.isFinite(v) ? String.format("%.6f", v) : "NaN";
    }

    /**
     * @param blocksPerSecond Poisson mining rate
     * @param walkPerTick     movement impulse per tick (0 = pre-A1 discarded)
     * @param walkDuty       fraction of ticks with movement
     * @param escalation     whether the mining rate multiplier is applied
     */
    private static double[] runIntermittent(ParameterSet p, double blocksPerSecond,
                                             double walkPerTick, double walkDuty,
                                             boolean escalation, int steps, long seed) {
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState s = new SubstrateState();
        Random rng = new Random(seed);
        double recentRate = 0.0;
        double peakA = 0, peakM = 0;
        int firstMStep = -1;
        double mAfterFirstHourMinus1s = 0;
        for (int i = 0; i < steps; i++) {
            double ext = 0.0;
            // Poisson arrivals: expected blocks this step
            double lambda = blocksPerSecond * STEP_SECONDS;
            int blocks = 0;
            double u = rng.nextDouble();
            // small-rate Poisson approximation via inverse CDF
            double pmf = Math.exp(-lambda), cum = pmf;
            while (u > cum && blocks < 20) { blocks++; cum += pmf * Math.pow(lambda, blocks) / factorial(blocks); }
            for (int b = 0; b < blocks; b++) {
                double mult = escalation ? (1.0 + 0.12 * recentRate) : 1.0;
                ext += STONE_IMPULSE * mult;
                recentRate += 1.0;
            }
            if (walkPerTick > 0 && rng.nextDouble() < walkDuty) ext += walkPerTick * 5.0;
            s.applyUnifiedFieldStep(ext, 0.0, stencil, p);
            // production decay: rate * 0.98 per step, entries < 0.01 removed
            recentRate *= 0.980;
            if (recentRate < 0.01) recentRate = 0.0;
            if (s.getMemory() > 1e-6 && firstMStep < 0) firstMStep = i;
            peakA = Math.max(peakA, s.getActivation());
            peakM = Math.max(peakM, s.getMemory());
        }
        return new double[]{firstMStep >= 0 ? (firstMStep + 1) * STEP_SECONDS : -1,
            peakA, peakM, s.getMemory(), s.getFieldDepth()};
    }

    private static double factorial(int n) {
        double f = 1.0;
        for (int i = 2; i <= n; i++) f *= i;
        return f;
    }

    @Test
    void exp2_5_intermittent() throws IOException {
        StringBuilder sb = new StringBuilder(
            "threshold,mining_bps,movement,escalation,time_to_first_M_s,peak_A,peak_M,end_M,end_D\n");
        double[] thresholds = {0.008, 0.010, 0.012, 0.02};
        String[][] regimes = {
            // name, bps, walkPerTick, walkDuty
            {"preA1_baritone_nomove", "0.5", "0", "0"},
            {"preA1_baritone_nomove_sparse", "0.2", "0", "0"},
            {"preA1_baritone_nomove_dense", "1.0", "0", "0"},
            {"postA1_walk_duty80", "0.5", "0.003", "0.8"},
            {"postA1_walk_duty80_sparse", "0.2", "0.003", "0.8"},
            {"postA1_walk_duty80_nomine", "0", "0.003", "0.8"},
        };
        for (double th : thresholds) {
            for (String[] parts : regimes) {
                ParameterSet p = new ParameterSet();
                p.memoryFormationThreshold = th;
                for (boolean esc : new boolean[]{true}) {
                    double[] r = runIntermittent(p, Double.parseDouble(parts[1]),
                        Double.parseDouble(parts[2]), Double.parseDouble(parts[3]),
                        esc, 4800 /* 1200 s */, 4711);
                    sb.append(fmt(th)).append(',').append(parts[1]).append(',')
                      .append(parts[0]).append(',').append(esc).append(',')
                      .append(fmt(r[0])).append(',').append(fmt(r[1])).append(',')
                      .append(fmt(r[2])).append(',').append(fmt(r[3])).append(',')
                      .append(fmt(r[4])).append('\n');
                }
            }
        }
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(
                OUT.resolve("exp2_5_intermittent_formation.csv")))) {
            w.print(sb);
        }
    }

}
