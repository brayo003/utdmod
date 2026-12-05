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
 * PHASE 7.3 — bistability and hysteresis measurement under the PRODUCTION
 * equations. Controlled upward and downward external-input sweeps; equilibrium
 * branches, thresholds, return paths, initial-condition dependence.
 *
 * <p>This is a MEASUREMENT experiment: it must not fail on observed values.
 * The classification (bistability present / absent / inconclusive) is made in
 * the results document from the measured CSV, not forced by assertions.
 */
public class Phase7BistabilitySweep {

    private static final Path OUT = Paths.get(
        "analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase7");
    private static final double STEP = 0.25;

    private static String fmt(double v) {
        return Double.isFinite(v) ? String.format("%.6f", v) : "NaN";
    }

    /** Equilibrate at a constant external input; return final state. */
    private static SubstrateState equilibrate(SubstrateState seed, double ext,
                                              int steps, ParameterSet p, SpatialStencil st) {
        SubstrateState s = seed.snapshotCopy();
        for (int i = 0; i < steps; i++) {
            s.applyUnifiedFieldStep(ext, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
        }
        return s;
    }

    @Test
    void v7_3_bistabilityAndHysteresis() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder("phase,input,day_at_level,seed_M,A,M,D,B\n");

        // Sweep levels: 0 → 0.055 in 11 steps (up), then back down.
        double[] levels = new double[11];
        for (int i = 0; i < 11; i++) levels[i] = 0.0055 * i; // 0, 0.0055, ..., 0.055
        int eqSteps = 20 * 4800; // 20 in-game days per level (full M/D equilibration)

        SubstrateState up = new SubstrateState(); // virgin initial condition
        for (double lvl : levels) {
            up = equilibrate(up, lvl, eqSteps, p, st);
            sb.append("up,").append(fmt(lvl)).append(",20,0,")
              .append(fmt(up.getActivation())).append(',')
              .append(fmt(up.getMemory())).append(',')
              .append(fmt(up.getFieldDepth())).append(',')
              .append(fmt(up.getBaseline())).append('\n');
        }
        SubstrateState down = up.snapshotCopy();
        for (int i = levels.length - 1; i >= 0; i--) {
            down = equilibrate(down, levels[i], eqSteps, p, st);
            sb.append("down,").append(fmt(levels[i])).append(",20,high,")
              .append(fmt(down.getActivation())).append(',')
              .append(fmt(down.getMemory())).append(',')
              .append(fmt(down.getFieldDepth())).append(',')
              .append(fmt(down.getBaseline())).append('\n');
        }

        // Initial-condition dependence at a mid-low input: two seeds, identical input.
        double probeInput = 0.011; // ~sustained sparse mining level
        for (int day = 0; day <= 30; day += 5) {
            int targetSteps = day * 4800;
            // run both states to exactly `targetSteps` total steps each
            SubstrateState lo = new SubstrateState();
            SubstrateState hi = new SubstrateState();
            hi.restoreFromPersistence(0.01, 1.5, 0.0, 1.0, 0.5, 0.0, 0.3, 0.5, 0.6,
                0.5, 0.05, 0.5, 400.0, 900.0, 0.01, 0.03, 0.01, 0.0);
            for (int i = 0; i < targetSteps; i++) {
                lo.applyUnifiedFieldStep(probeInput, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
                hi.applyUnifiedFieldStep(probeInput, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
            }
            sb.append("initcond,").append(fmt(probeInput)).append(',').append(day).append(",0,")
              .append(fmt(lo.getActivation())).append(',')
              .append(fmt(lo.getMemory())).append(',')
              .append(fmt(lo.getFieldDepth())).append(',')
              .append(fmt(lo.getBaseline())).append('\n');
            sb.append("initcond,").append(fmt(probeInput)).append(',').append(day).append(",1.5,")
              .append(fmt(hi.getActivation())).append(',')
              .append(fmt(hi.getMemory())).append(',')
              .append(fmt(hi.getFieldDepth())).append(',')
              .append(fmt(hi.getBaseline())).append('\n');
        }
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve("v7_3_bistability_sweep.csv")))) {
            w.print(sb);
        }
    }
}
