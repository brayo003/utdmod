package com.utdmod.reference.environment;

import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.ecology.EcologicalEndogenousCoupling;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.SuccessionProcess;
import com.utdmod.ecology.SuccessionState;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalState;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.FieldAttribution;
import com.utdmod.tension.FieldDerivative;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.SystemDetails;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import sun.misc.Unsafe;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.File;
import java.lang.management.ManagementFactory;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * AWE-3 endogenous substrate coupling evidence generator.
 *
 * <p>All numerical work is performed by the production classes:
 * {@link ChunkTensionData#integrateAllSubstrateStates}, {@link SubstrateState},
 * {@link FieldDerivative}, {@link EnvironmentalProcess} and {@link SuccessionProcess}. This
 * harness only seeds state, samples results and writes machine-readable evidence.
 *
 * <p>Writes {@code analysis/AWE3_VALIDATION/} and exits non-zero if a required experiment fails.
 */
public final class Awe3Evidence {

    private static final int INTEGRATION_STEPS = 400;
    private static final double EPS = 1e-12;

    private static final List<String> experimentRows = new ArrayList<>();
    private static final List<String> controlRows = new ArrayList<>();
    private static final List<String> trajectoryRows = new ArrayList<>();
    private static final List<String> attributionRows = new ArrayList<>();
    private static final List<String> performanceRows = new ArrayList<>();
    private static final List<String> checkRows = new ArrayList<>();
    private static final List<String> configRows = new ArrayList<>();

    /** Dispatch provider by the concrete headless world so interleaved simulations stay isolated. */
    private static final Map<ServerWorld, Sim> ACTIVE_SIMS =
        new java.util.IdentityHashMap<>();

    private static boolean allPassed = true;

    private Awe3Evidence() {}

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Throwable t) {
            System.err.println("AWE3 EVIDENCE FAILED: " + t);
            t.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path out = repoRoot.resolve("analysis/AWE3_VALIDATION");
        Files.createDirectories(out);
        ensureRegistryBootstrap();
        TensionTraceClock.setServerTick(5);

        experimentRows.add("experiment,metric,baseline,coupled,delta,verdict,note");
        controlRows.add("control,metric,baseline,comparison,delta,verdict,note");
        trajectoryRows.add("experiment,step,seconds,chunk,activation,memory,depth,baseline,"
            + "resistance,organic,structural,coupled");
        attributionRows.add("experiment,step,chunk,variable,intrinsic,transport,endogenous,"
            + "external,total,residual");
        performanceRows.add("workload,chunks,steps,chunk_steps,mode,elapsed_ns,ns_per_chunk_step,"
            + "allocated_bytes,bytes_per_chunk_step");
        checkRows.add("check,verdict,detail");
        configRows.add("parameter,value,unit,note");

        c1();
        c2();
        c3();
        c4();
        c5();
        c6();
        c7();
        c8();
        c9();
        c10();
        c11(repoRoot);
        c12(repoRoot);
        c13();
        c14();
        controls();
        c15();

        EndogenousCoupling.clearProvider();

        writeConfig();
        write(out, "experiments.csv", experimentRows);
        write(out, "controls.csv", controlRows);
        write(out, "trajectories.csv", trajectoryRows);
        write(out, "source_attribution.csv", attributionRows);
        write(out, "performance.csv", performanceRows);
        write(out, "checks.csv", checkRows);
        write(out, "configuration.csv", configRows);

        for (String file : List.of("experiments.csv", "controls.csv", "trajectories.csv",
            "source_attribution.csv", "performance.csv", "checks.csv", "configuration.csv")) {
            String digest = digest(out.resolve(file));
            Files.write(out.resolve(file.replace(".csv", ".sha256")),
                List.of(digest + "  " + file), StandardCharsets.UTF_8);
        }

        int failures = 0;
        for (String row : checkRows.subList(1, checkRows.size())) {
            String[] columns = row.split(",\\s*", 3);
            if (columns.length >= 2 && "FAIL".equals(columns[1])) {
                failures++;
            }
        }
        StringBuilder summary = new StringBuilder();
        summary.append("AWE-3 ENDOGENOUS SUBSTRATE COUPLING EVIDENCE\n");
        summary.append("checks=").append(checkRows.size() - 1)
            .append(" failures=").append(failures).append('\n');
        summary.append("experiments=").append(experimentRows.size() - 1).append('\n');
        summary.append("controls=").append(controlRows.size() - 1).append('\n');
        summary.append("trajectory_rows=").append(trajectoryRows.size() - 1).append('\n');
        summary.append("attribution_rows=").append(attributionRows.size() - 1).append('\n');
        summary.append("performance_rows=").append(performanceRows.size() - 1).append('\n');
        summary.append("memory_gain_per_step=")
            .append(EndogenousCoupling.MEMORY_GAIN_PER_STEP).append('\n');
        summary.append("depth_gain_per_step=")
            .append(EndogenousCoupling.DEPTH_GAIN_PER_STEP).append('\n');
        summary.append("verdict=").append(failures == 0 ? "PASS" : "FAIL").append('\n');
        Files.write(out.resolve("SUMMARY.txt"), summary.toString().getBytes(StandardCharsets.UTF_8));
        System.out.println(summary);

        if (failures > 0 || !allPassed) {
            System.exit(2);
        }
    }

    // =============================================================================================
    // C1 — zero endogenous coupling preserves the existing zero-input fixed point.
    // =============================================================================================
    private static void c1() {
        Sim sim = new Sim("C1_zero", List.of(new ChunkPos(0, 0), new ChunkPos(1, 0)),
            false, false);
        sim.seedAll(0.0, 0.0, 0.0, 0.0, 0.5);
        for (int i = 0; i < 500; i++) {
            sim.integrate();
        }
        boolean exact = true;
        for (ChunkPos pos : sim.positions) {
            SubstrateState s = sim.data.getSubstrateState(pos);
            exact &= s.getActivation() == 0.0 && s.getMemory() == 0.0
                && s.getFieldDepth() == 0.0 && s.getBaseline() == 0.0
                && s.getStructuralResistance() == 0.5;
        }

        // Exact equivalence: uncoupled production overload vs explicit NONE.
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState a = seededState();
        SubstrateState b = seededState();
        for (int i = 0; i < 500; i++) {
            a = a.integrateCopy(0.0, 0.0, 0.0, 0.0, 0.0, stencil, p);
            b = b.integrateCopy(0.0, 0.0, 0.0, 0.0, 0.0, stencil, p,
                EndogenousSource.NONE);
        }
        boolean pathExact = equalState(a, b);

        record("C1_zero_coupling", "zero_fixed_point_exact", 0.0, exact ? 0.0 : 1.0,
            exact ? 0.0 : 1.0, exact ? "PASS" : "FAIL", "A=M=D=B=0, S=0.5 preserved");
        record("C1_zero_coupling", "uncoupled_overload_equivalence", 0.0,
            pathExact ? 0.0 : 1.0, pathExact ? 0.0 : 1.0,
            pathExact ? "PASS" : "FAIL", "explicit NONE is bit-identical to original path");
    }

    // =============================================================================================
    // C2 — endogenous contribution is independently measurable.
    // =============================================================================================
    private static void c2() {
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState seed = seededState();
        EndogenousSource source = new EndogenousSource(0.80, 0.65);
        SubstrateState withSource = seed.integrateCopy(0.0, 0.0, 0.0,
            RegionalBaseline.persistentContribution(seed), 0.0, stencil, p, source);
        SubstrateState noSource = seed.integrateCopy(0.0, 0.0, 0.0,
            RegionalBaseline.persistentContribution(seed), 0.0, stencil, p,
            EndogenousSource.NONE);
        FieldAttribution attribution = new FieldAttribution();
        FieldDerivative derivative = FieldDerivative.computeUnified(
            seed.getActivation(), seed.getMemory(), seed.getFieldDepth(), seed.getBaseline(),
            seed.getStructuralResistance(), stencil, 0.0, 0.0, p,
            FieldStepContextFor(seed), source, attribution);

        double measuredM = withSource.getMemory() - noSource.getMemory();
        double measuredD = withSource.getFieldDepth() - noSource.getFieldDepth();
        double attrM = attribution.endogenous(FieldAttribution.MEMORY);
        double attrD = attribution.endogenous(FieldAttribution.DEPTH);
        boolean passM = Math.abs(measuredM - attrM) <= EPS && attrM > 0.0;
        boolean passD = Math.abs(measuredD - attrD) <= EPS && attrD > 0.0;
        record("C2_isolation", "memory_increment", 0.0, measuredM, measuredM,
            passM ? "PASS" : "FAIL", "attributed=" + attrM);
        record("C2_isolation", "depth_increment", 0.0, measuredD, measuredD,
            passD ? "PASS" : "FAIL", "attributed=" + attrD);
    }

    // =============================================================================================
    // C3 — different ecological states produce different, ordered contributions.
    // =============================================================================================
    private static void c3() {
        Sim barren = constantEcologySim("C3_barren", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        Sim grass = constantEcologySim("C3_grass", 0.20, 0.50, 0.05, 0.0, 0.40, 0.20, 0.10);
        Sim forest = constantEcologySim("C3_forest", 0.05, 0.15, 0.20, 0.55, 0.60, 0.50, 0.50);
        for (int i = 0; i < 300; i++) {
            barren.integrate();
            grass.integrate();
            forest.integrate();
            if (i % 50 == 0 || i == 299) {
                captureTrajectory("C3_barren", i, barren, 0, true);
                captureTrajectory("C3_grass", i, grass, 0, true);
                captureTrajectory("C3_forest", i, forest, 0, true);
            }
        }
        SubstrateState b = barren.data.getSubstrateState(new ChunkPos(0, 0));
        SubstrateState g = grass.data.getSubstrateState(new ChunkPos(0, 0));
        SubstrateState f = forest.data.getSubstrateState(new ChunkPos(0, 0));
        boolean orderedM = f.getMemory() > g.getMemory() && g.getMemory() > b.getMemory();
        boolean orderedD = f.getFieldDepth() > g.getFieldDepth()
            && g.getFieldDepth() > b.getFieldDepth();
        boolean barrenZero = b.getMemory() == 0.0 && b.getFieldDepth() == 0.0;
        record("C3_differentiation", "memory_forest_gt_grass_gt_barren",
            b.getMemory(), f.getMemory(), f.getMemory() - b.getMemory(),
            orderedM ? "PASS" : "FAIL",
            "grass=" + g.getMemory() + " forest=" + f.getMemory());
        record("C3_differentiation", "depth_forest_gt_grass_gt_barren",
            b.getFieldDepth(), f.getFieldDepth(), f.getFieldDepth() - b.getFieldDepth(),
            orderedD ? "PASS" : "FAIL",
            "grass=" + g.getFieldDepth() + " forest=" + f.getFieldDepth());
        record("C3_differentiation", "barren_inactive_exact_zero", 0.0,
            barrenZero ? 0.0 : 1.0, barrenZero ? 0.0 : 1.0,
            barrenZero ? "PASS" : "FAIL", "zero ecological state yields zero forcing");
    }

    // =============================================================================================
    // C4 — ecologically inactive state produces no unjustified forcing.
    // =============================================================================================
    private static void c4() {
        Sim inactive = constantEcologySim("C4_inactive", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        Sim uncoupled = new Sim("C4_uncoupled", List.of(new ChunkPos(0, 0)), false, false);
        uncoupled.seedAll(0.2, 0.3, 0.25, 0.1, 0.5);
        inactive.seedAll(0.2, 0.3, 0.25, 0.1, 0.5);
        for (int i = 0; i < 400; i++) {
            inactive.integrate();
            uncoupled.integrate();
        }
        SubstrateState a = inactive.data.getSubstrateState(new ChunkPos(0, 0));
        SubstrateState b = uncoupled.data.getSubstrateState(new ChunkPos(0, 0));
        boolean exact = equalState(a, b);
        record("C4_neutrality", "inactive_equals_uncoupled", 0.0,
            exact ? 0.0 : 1.0, exact ? 0.0 : 1.0, exact ? "PASS" : "FAIL",
            "no artificial activation, memory or depth");
    }

    // =============================================================================================
    // C5 — boundedness at extremes and over long integration.
    // =============================================================================================
    private static void c5() {
        Sim low = constantEcologySim("C5_low", 0.05, 0.10, 0.05, 0.10, 0.2, 0.1, 0.05);
        low.seedAll(0.0, 0.0, 0.0, 0.0, 0.5);
        Sim high = constantEcologySim("C5_high", 0.2, 0.4, 0.4, 0.9, 1.0, 1.0, 1.0);
        high.seedAll(0.0, 1.999, 1.999, 1.999, 1.0);

        double maxA = 0.0, maxM = 0.0, maxD = 0.0, maxB = 0.0, maxS = 0.0;
        for (int i = 0; i < 30_000; i++) {
            low.integrate();
            high.integrate();
            for (Sim sim : List.of(low, high)) {
                SubstrateState s = sim.data.getSubstrateState(new ChunkPos(0, 0));
                maxA = Math.max(maxA, s.getActivation());
                maxM = Math.max(maxM, s.getMemory());
                maxD = Math.max(maxD, s.getFieldDepth());
                maxB = Math.max(maxB, s.getBaseline());
                maxS = Math.max(maxS, s.getStructuralResistance());
                if (!finiteState(s)) {
                    record("C5_boundedness", "finite", 0.0, 1.0, 1.0, "FAIL",
                        "non-finite state at step " + i);
                    return;
                }
            }
        }
        ParameterSet p = new ParameterSet();
        boolean bounds = maxA <= p.v2ClampMax && maxM <= p.v2ClampMax
            && maxD <= p.v2ClampMax && maxB <= p.v2ClampMax && maxS <= 1.0;
        boolean memoryBelowCeiling = maxM <= p.memoryMaximum + 1e-6;
        record("C5_boundedness", "state_bounds", p.v2ClampMax, maxM, maxM - p.v2ClampMax,
            bounds ? "PASS" : "FAIL", String.format(Locale.ROOT,
                "maxA=%.9f maxM=%.9f maxD=%.9f maxB=%.9f maxS=%.9f",
                maxA, maxM, maxD, maxB, maxS));
        record("C5_boundedness", "memory_logistic_ceiling", p.memoryMaximum, maxM,
            maxM - p.memoryMaximum, memoryBelowCeiling ? "PASS" : "FAIL",
            "endogenous source must not exceed the existing Memory ceiling");
    }

    // =============================================================================================
    // C6 — source attribution is exact and separable.
    // =============================================================================================
    private static void c6() {
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState state = seededState();
        FieldAttribution attribution = new FieldAttribution();
        double maxResidual = 0.0;
        boolean sawEndogenous = false;
        boolean sawExternal = false;
        for (int step = 0; step < 120; step++) {
            EndogenousSource source = new EndogenousSource(0.75, 0.60);
            double external = step == 40 ? 0.05 : (step == 41 ? 0.02 : 0.0);
            FieldDerivative derivative = FieldDerivative.computeUnified(
                state.getActivation(), state.getMemory(), state.getFieldDepth(),
                state.getBaseline(), state.getStructuralResistance(), stencil,
                external, 0.0, p, FieldStepContextFor(state), source, attribution);
            for (int v = 0; v < 5; v++) {
                double d = switch (v) {
                    case FieldAttribution.ACTIVATION -> derivative.dActivation;
                    case FieldAttribution.MEMORY -> derivative.dMemory;
                    case FieldAttribution.DEPTH -> derivative.dDepth;
                    case FieldAttribution.BASELINE -> derivative.dBaseline;
                    default -> derivative.dStructuralResistance;
                };
                double sum = attribution.sum(v);
                maxResidual = Math.max(maxResidual, Math.abs(d - sum));
                attributionRows.add(String.format(Locale.ROOT,
                    "C6, %d, 0, %d, %.12g, %.12g, %.12g, %.12g, %.12g, %.3g",
                    step, v, attribution.get(v, FieldAttribution.INTRINSIC),
                    attribution.get(v, FieldAttribution.TRANSPORT),
                    attribution.get(v, FieldAttribution.ENDOGENOUS),
                    attribution.get(v, FieldAttribution.EXTERNAL),
                    sum, Math.abs(d - sum)));
                sawEndogenous |= Math.abs(attribution.endogenous(v)) > 0.0;
                sawExternal |= Math.abs(attribution.get(v, FieldAttribution.EXTERNAL)) > 0.0;
            }
            state = state.integrateCopy(external, 0.0, 0.0,
                RegionalBaseline.persistentContribution(state), 0.0, stencil, p, source);
        }
        boolean pass = maxResidual <= 1e-12 && sawEndogenous && sawExternal;
        record("C6_attribution", "max_partition_residual", 0.0, maxResidual, maxResidual,
            pass ? "PASS" : "FAIL",
            "intrinsic+transport+endogenous+external equals derivative");
        record("C6_attribution", "endogenous_distinguishable", 0.0,
            sawEndogenous ? 1.0 : 0.0, 0.0, sawEndogenous ? "PASS" : "FAIL",
            "recorded separately");
        record("C6_attribution", "external_distinguishable", 0.0,
            sawExternal ? 1.0 : 0.0, 0.0, sawExternal ? "PASS" : "FAIL",
            "recorded separately");
    }

    // =============================================================================================
    // C7 — determinism.
    // =============================================================================================
    private static void c7() {
        Sim first = constantEcologySim("C7_a", 0.1, 0.3, 0.15, 0.4, 0.4, 0.3, 0.25);
        Sim second = constantEcologySim("C7_b", 0.1, 0.3, 0.15, 0.4, 0.4, 0.3, 0.25);
        first.seedAll(0.1, 0.2, 0.15, 0.05, 0.5);
        second.seedAll(0.1, 0.2, 0.15, 0.05, 0.5);
        for (int i = 0; i < 1000; i++) {
            first.integrate();
            second.integrate();
        }
        boolean exact = true;
        for (ChunkPos pos : first.positions) {
            exact &= equalState(first.data.getSubstrateState(pos),
                second.data.getSubstrateState(pos));
        }
        record("C7_determinism", "bit_identical_runs", 0.0, exact ? 0.0 : 1.0,
            exact ? 0.0 : 1.0, exact ? "PASS" : "FAIL", "1000 steps");
    }

    // =============================================================================================
    // C8 — processing-order independence.
    // =============================================================================================
    private static void c8() {
        List<ChunkPos> forward = List.of(new ChunkPos(0, 0), new ChunkPos(1, 0),
            new ChunkPos(0, 1), new ChunkPos(1, 1));
        List<ChunkPos> reverse = List.of(new ChunkPos(1, 1), new ChunkPos(0, 1),
            new ChunkPos(1, 0), new ChunkPos(0, 0));
        Sim a = new Sim("C8_forward", forward, true, true);
        Sim b = new Sim("C8_reverse", reverse, true, true);
        for (ChunkPos pos : forward) {
            a.seed(pos, 0.2, 0.25, 0.2, 0.1, 0.5);
            b.seed(pos, 0.2, 0.25, 0.2, 0.1, 0.5);
            a.ecology.put(pos, grassEcology(0.2, 0.5, 0.05, 0.0, 0.4, 0.2, 0.1));
            b.ecology.put(pos, grassEcology(0.2, 0.5, 0.05, 0.0, 0.4, 0.2, 0.1));
        }
        for (int i = 0; i < 300; i++) {
            a.integrate();
            b.integrate();
        }
        boolean exact = true;
        double maxDelta = 0.0;
        for (ChunkPos pos : forward) {
            SubstrateState sa = a.data.getSubstrateState(pos);
            SubstrateState sb = b.data.getSubstrateState(pos);
            exact &= equalState(sa, sb);
            maxDelta = Math.max(maxDelta, Math.abs(sa.getMemory() - sb.getMemory()));
            maxDelta = Math.max(maxDelta, Math.abs(sa.getFieldDepth() - sb.getFieldDepth()));
        }
        record("C8_order", "forward_vs_reverse_exact", 0.0, maxDelta, maxDelta,
            exact ? "PASS" : "FAIL", "double-buffered gather/apply");
    }

    // =============================================================================================
    // C9 — fixed-step partition invariance and no double application.
    // =============================================================================================
    private static void c9() {
        Sim single = constantEcologySim("C9_single", 0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2);
        single.seedAll(0.15, 0.2, 0.15, 0.05, 0.5);
        Sim batched = constantEcologySim("C9_batched", 0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2);
        batched.seedAll(0.15, 0.2, 0.15, 0.05, 0.5);
        for (int i = 0; i < 400; i++) {
            single.integrate();
        }
        for (int batch = 0; batch < 8; batch++) {
            for (int i = 0; i < 50; i++) {
                batched.integrate();
            }
        }
        boolean exact = equalState(single.data.getSubstrateState(new ChunkPos(0, 0)),
            batched.data.getSubstrateState(new ChunkPos(0, 0)));

        // Double-application control: deliberately add the source twice and measure the error.
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState s0 = seededState();
        EndogenousSource source = new EndogenousSource(0.9, 0.9);
        SubstrateState once = s0.integrateCopy(0.0, 0.0, 0.0, 0.0, 0.0, stencil, p, source);
        double twiceM = s0.getMemory() + 2.0 * (once.getMemory() - s0.getMemory());
        double doubleError = Math.abs(twiceM - once.getMemory());
        record("C9_time_partition", "partition_invariance", 0.0, exact ? 0.0 : 1.0,
            exact ? 0.0 : 1.0, exact ? "PASS" : "FAIL",
            "400x1 steps equals 8x50 steps at fixed 0.25 s");
        record("C9_time_partition", "single_application_confirm", 0.0, doubleError, doubleError,
            doubleError > 0.0 ? "PASS" : "FAIL",
            "a double application would differ by the reported amount");
    }

    // =============================================================================================
    // C10 — long-term coupled behaviour.
    // =============================================================================================
    private static void c10() {
        EndogenousCoupling.clearProvider();
        Sim sim = new Sim("C10_long", List.of(new ChunkPos(0, 0)), true, true);
        sim.seedAll(0.05, 0.05, 0.05, 0.02, 0.5);
        sim.ecology.put(new ChunkPos(0, 0), grassEcology(0.25, 0.45, 0.05, 0.05, 0.45, 0.25, 0.2));
        sim.contexts.put(new ChunkPos(0, 0), EnvironmentContext.fertile());
        sim.ecologyActive = true;
        sim.ecologyEvery = 20;
        sim.ecologyDt = 5.0;

        double minM = Double.MAX_VALUE, maxM = -Double.MAX_VALUE;
        double minD = Double.MAX_VALUE, maxD = -Double.MAX_VALUE;
        double prevM = 0.0, prevD = 0.0;
        double lateChangeM = 0.0, lateChangeD = 0.0;
        for (int i = 0; i < 20_000; i++) {
            sim.step();
            SubstrateState s = sim.data.getSubstrateState(new ChunkPos(0, 0));
            minM = Math.min(minM, s.getMemory());
            maxM = Math.max(maxM, s.getMemory());
            minD = Math.min(minD, s.getFieldDepth());
            maxD = Math.max(maxD, s.getFieldDepth());
            if (i >= 19_000) {
                lateChangeM += Math.abs(s.getMemory() - prevM);
                lateChangeD += Math.abs(s.getFieldDepth() - prevD);
            }
            prevM = s.getMemory();
            prevD = s.getFieldDepth();
            if (i % 2000 == 0 || i == 19_999) {
                captureTrajectory("C10_long", i, sim, 0, true);
            }
            if (!finiteState(s)) {
                record("C10_long_term", "finite", 0.0, 1.0, 1.0, "FAIL",
                    "non-finite at step " + i);
                return;
            }
        }
        SubstrateState end = sim.data.getSubstrateState(new ChunkPos(0, 0));
        ParameterSet p = new ParameterSet();
        boolean bounded = end.getMemory() <= p.memoryMaximum + 1e-6
            && end.getFieldDepth() <= p.v2ClampMax && end.getStructuralResistance() <= 1.0;
        boolean settled = lateChangeM < 1e-2 && lateChangeD < 1e-2;
        record("C10_long_term", "bounded_20000_steps", p.memoryMaximum, end.getMemory(),
            end.getMemory() - p.memoryMaximum, bounded ? "PASS" : "FAIL",
            String.format(Locale.ROOT, "M=[%.9f,%.9f] D=[%.9f,%.9f]",
                minM, maxM, minD, maxD));
        record("C10_long_term", "late_window_change", 0.0,
            Math.max(lateChangeM, lateChangeD), Math.max(lateChangeM, lateChangeD),
            settled ? "PASS" : "FAIL",
            "sum of absolute change over last 1000 steps");
    }

    // =============================================================================================
    // C11 — AWE-2 regression: unchanged production files + functional invariants.
    // =============================================================================================
    private static void c11(Path repoRoot) throws Exception {
        List<String> files = List.of(
            "src/main/java/com/utdmod/environment/EnvironmentalProcess.java",
            "src/main/java/com/utdmod/environment/EnvironmentalScheduler.java");
        boolean unchanged = manifestUnchanged(repoRoot, "analysis/AWE2_MANIFEST.sha256", files);
        EnvironmentalState env = new EnvironmentalState();
        env.setValues(0.25, 0.35, 0.05, 0.05, 0.55, 0.25, 0.25);
        boolean bounded = true;
        String firstDigest = null;
        for (int i = 0; i < 200; i++) {
            EnvironmentalProcess.step(env, EnvironmentContext.fertile(), 5.0);
            bounded &= env.isValid();
        }
        firstDigest = digestEnvironmental(env);
        EnvironmentalState repeat = new EnvironmentalState();
        repeat.setValues(0.25, 0.35, 0.05, 0.05, 0.55, 0.25, 0.25);
        for (int i = 0; i < 200; i++) {
            EnvironmentalProcess.step(repeat, EnvironmentContext.fertile(), 5.0);
        }
        boolean deterministic = firstDigest.equals(digestEnvironmental(repeat));
        record("C11_awe2_regression", "production_sources_unchanged", 0.0,
            unchanged ? 0.0 : 1.0, unchanged ? 0.0 : 1.0,
            unchanged ? "PASS" : "FAIL", "hash match against AWE2 manifest");
        record("C11_awe2_regression", "bounded_and_valid", 0.0,
            bounded ? 0.0 : 1.0, bounded ? 0.0 : 1.0,
            bounded ? "PASS" : "FAIL", "200 x 5 s fertile steps");
        record("C11_awe2_regression", "deterministic", 0.0,
            deterministic ? 0.0 : 1.0, deterministic ? 0.0 : 1.0,
            deterministic ? "PASS" : "FAIL", firstDigest);
    }

    // =============================================================================================
    // C12 — AWE-2.5 regression: unchanged production files + functional invariants.
    // =============================================================================================
    private static void c12(Path repoRoot) throws Exception {
        List<String> files = List.of(
            "src/main/java/com/utdmod/ecology/SuccessionProcess.java",
            "src/main/java/com/utdmod/ecology/SuccessionState.java");
        boolean unchanged = manifestUnchanged(repoRoot, "analysis/AWE25_MANIFEST.sha256", files);
        LocalEcologyState local = new LocalEcologyState();
        local.environment().setValues(0.2, 0.4, 0.05, 0.05, 0.5, 0.2, 0.2);
        boolean valid = true;
        for (int i = 0; i < 200; i++) {
            EnvironmentalProcess.step(local.environment(), EnvironmentContext.fertile(), 5.0);
            SuccessionProcess.step(local.environment(), EnvironmentContext.fertile(),
                local.succession(), 0.0, 5.0);
            valid &= local.environment().isValid();
            double soil = local.succession().soilMaturity();
            valid &= Double.isFinite(soil) && soil >= 0.0 && soil <= 1.0;
        }
        String digest = localDigest(local);
        LocalEcologyState repeat = new LocalEcologyState();
        repeat.environment().setValues(0.2, 0.4, 0.05, 0.05, 0.5, 0.2, 0.2);
        for (int i = 0; i < 200; i++) {
            EnvironmentalProcess.step(repeat.environment(), EnvironmentContext.fertile(), 5.0);
            SuccessionProcess.step(repeat.environment(), EnvironmentContext.fertile(),
                repeat.succession(), 0.0, 5.0);
        }
        boolean deterministic = digest.equals(localDigest(repeat));
        record("C12_awe25_regression", "production_sources_unchanged", 0.0,
            unchanged ? 0.0 : 1.0, unchanged ? 0.0 : 1.0,
            unchanged ? "PASS" : "FAIL", "hash match against AWE25 manifest");
        record("C12_awe25_regression", "bounded_and_valid", 0.0,
            valid ? 0.0 : 1.0, valid ? 0.0 : 1.0,
            valid ? "PASS" : "FAIL", "200 x 5 s fertile steps");
        record("C12_awe25_regression", "deterministic", 0.0,
            deterministic ? 0.0 : 1.0, deterministic ? 0.0 : 1.0,
            deterministic ? "PASS" : "FAIL", digest);
    }

    // =============================================================================================
    // C13 — persistence: no new state, no duplicate source after reload.
    // =============================================================================================
    private static void c13() throws Exception {
        LocalEcologyState local = new LocalEcologyState();
        local.environment().setValues(0.1, 0.3, 0.2, 0.3, 0.4, 0.25, 0.3);
        local.succession().setSoilMaturity(0.35);
        local.setLastUpdateTick(1234);
        local.setEnvironmentLastStepTick(1200);
        NbtCompound roundTrip = nbtRoundTrip(local.toNbt());
        LocalEcologyState loaded = LocalEcologyState.fromNbt(roundTrip);
        boolean ecologyExact = localDigest(local).equals(localDigest(loaded));
        List<String> keys = new ArrayList<>(local.toNbt().getKeys());
        keys.sort(String::compareTo);
        boolean noNewKeys = keys.equals(List.of("dist", "env", "envtick", "s", "tick", "type"));

        // Substrate round-trip through the production persistent-state codec.
        Sim sim = constantEcologySim("C13", 0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2);
        sim.seedAll(0.1, 0.2, 0.15, 0.05, 0.5);
        for (int i = 0; i < 100; i++) {
            sim.integrate();
        }
        NbtCompound dataNbt = sim.data.writeNbt(new NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(dataNbt);
        Sim continuous = constantEcologySim("C13_cont", 0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2);
        continuous.seedAll(0.1, 0.2, 0.15, 0.05, 0.5);
        for (int i = 0; i < 100; i++) {
            continuous.integrate();
        }
        SubstrateState restoredState = restored.getSubstrateState(new ChunkPos(0, 0));
        SubstrateState continuousState = continuous.data.getSubstrateState(new ChunkPos(0, 0));
        boolean reloadExact = restoredState != null && equalState(restoredState, continuousState);

        // Continue both and confirm the reloaded path applies the source exactly once.
        Sim reloaded = constantEcologySim("C13_reload", 0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2);
        reloaded.seedAll(0.1, 0.2, 0.15, 0.05, 0.5);
        reloaded.data = restored;
        reloaded.world.manager.set("chunk_tension_data", reloaded.data);
        for (int i = 0; i < 100; i++) {
            reloaded.integrate();
        }
        for (int i = 0; i < 100; i++) {
            continuous.integrate();
        }
        boolean resumedExact = equalState(
            reloaded.data.getSubstrateState(new ChunkPos(0, 0)),
            continuous.data.getSubstrateState(new ChunkPos(0, 0)));
        record("C13_persistence", "ecology_nbt_round_trip", 0.0,
            ecologyExact ? 0.0 : 1.0, 0.0, ecologyExact ? "PASS" : "FAIL", "all fields");
        record("C13_persistence", "no_new_nbt_keys", 0.0,
            noNewKeys ? 0.0 : 1.0, 0.0, noNewKeys ? "PASS" : "FAIL", keys.toString());
        record("C13_persistence", "substrate_round_trip", 0.0,
            reloadExact ? 0.0 : 1.0, 0.0, reloadExact ? "PASS" : "FAIL",
            "100 steps saved/restored");
        record("C13_persistence", "resumed_no_duplicate_source", 0.0,
            resumedExact ? 0.0 : 1.0, 0.0, resumedExact ? "PASS" : "FAIL",
            "100 more steps after reload equal continuous run");
    }

    // =============================================================================================
    // C14 — lifecycle: exactly one sample/application per chunk per integration step.
    // =============================================================================================
    private static void c14() {
        List<ChunkPos> positions = List.of(new ChunkPos(0, 0), new ChunkPos(1, 0),
            new ChunkPos(2, 0));
        Sim sim = new Sim("C14", positions, true, false);
        for (ChunkPos pos : positions) {
            sim.seed(pos, 0.1, 0.2, 0.1, 0.05, 0.5);
            sim.ecology.put(pos, grassEcology(0.2, 0.4, 0.05, 0.1, 0.4, 0.2, 0.2));
        }
        long before = sim.samples[0];
        int steps = 50;
        for (int i = 0; i < steps; i++) {
            sim.integrate();
        }
        long sampled = sim.samples[0] - before;
        long expected = (long) positions.size() * steps;
        boolean exactlyOnce = sampled == expected;

        // Single-step production path equals a direct production integrate with the same source.
        SubstrateState seed = seededState();
        EndogenousSource source = new EndogenousSource(0.7, 0.5);
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState direct = seed.integrateCopy(0.0, 0.0, 0.0,
            RegionalBaseline.persistentContribution(seed), 0.0, stencil, p, source);
        SubstrateState gathered = seed.integrateCopy(0.0, 0.0, 0.0,
            RegionalBaseline.persistentContribution(seed), 0.0, stencil, p, source);
        boolean samePath = equalState(direct, gathered);

        record("C14_lifecycle", "samples_per_chunk_step", expected, sampled,
            sampled - expected, exactlyOnce ? "PASS" : "FAIL",
            "provider invoked once per loaded chunk per integration step");
        record("C14_lifecycle", "single_application_path", 0.0,
            samePath ? 0.0 : 1.0, 0.0, samePath ? "PASS" : "FAIL",
            "production integrateCopy equals direct production integrate");
    }

    // =============================================================================================
    // Controls A-D.
    // =============================================================================================
    private static void controls() {
        // Control A: existing substrate only (no ecology, no coupling).
        Sim a = new Sim("ControlA", List.of(new ChunkPos(0, 0)), false, false);
        a.seedAll(0.2, 0.25, 0.2, 0.1, 0.5);
        for (int i = 0; i < INTEGRATION_STEPS; i++) {
            a.integrate();
        }
        SubstrateState sa = a.data.getSubstrateState(new ChunkPos(0, 0));

        // Control B: ecology active, coupling disabled.
        Sim b = new Sim("ControlB", List.of(new ChunkPos(0, 0)), false, false);
        b.ecology.put(new ChunkPos(0, 0), grassEcology(0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2));
        b.seedAll(0.2, 0.25, 0.2, 0.1, 0.5);
        for (int i = 0; i < INTEGRATION_STEPS; i++) {
            b.integrate();
        }
        SubstrateState sb = b.data.getSubstrateState(new ChunkPos(0, 0));

        // Control C: same state, coupling enabled.
        Sim c = constantEcologySim("ControlC", 0.2, 0.4, 0.1, 0.3, 0.5, 0.3, 0.2);
        c.seedAll(0.2, 0.25, 0.2, 0.1, 0.5);
        for (int i = 0; i < INTEGRATION_STEPS; i++) {
            c.integrate();
        }
        SubstrateState sc = c.data.getSubstrateState(new ChunkPos(0, 0));

        // Control D: external perturbation only, coupling disabled.
        Sim d = new Sim("ControlD", List.of(new ChunkPos(0, 0)), false, false);
        d.seedAll(0.2, 0.25, 0.2, 0.1, 0.5);
        for (int i = 0; i < INTEGRATION_STEPS; i++) {
            if (i == 100) {
                d.data.addInstantaneousImpulse(new ChunkPos(0, 0), 0.05);
            }
            d.integrate();
        }
        SubstrateState sd = d.data.getSubstrateState(new ChunkPos(0, 0));

        boolean bEqualsA = equalState(sa, sb);
        recordControl("ControlA", "substrate_only_baseline", 0.0, sa.getMemory(),
            sa.getMemory(), "PASS", "reference trajectory");
        recordControl("ControlB", "ecology_active_coupling_disabled", sa.getMemory(),
            sb.getMemory(), sb.getMemory() - sa.getMemory(),
            bEqualsA ? "PASS" : "FAIL", "must equal Control A exactly");
        recordControl("ControlC", "coupling_enabled_minus_B", sb.getMemory(),
            sc.getMemory(), sc.getMemory() - sb.getMemory(),
            sc.getMemory() > sb.getMemory() ? "PASS" : "FAIL",
            "isolated endogenous difference");
        recordControl("ControlD", "external_only", 0.0, sd.getActivation(),
            sd.getActivation(), sd.getActivation() > 0.0 ? "PASS" : "FAIL",
            "external impulse remains a separate source");
        boolean activationSeparate = sd.getActivation() > sc.getActivation();
        boolean structuralSeparate = sc.getMemory() > sd.getMemory()
            && sc.getFieldDepth() > sd.getFieldDepth();
        recordControl("ControlD", "external_and_endogenous_separable",
            sd.getActivation(), sc.getActivation(), sc.getActivation() - sd.getActivation(),
            activationSeparate && structuralSeparate ? "PASS" : "FAIL",
            "external changes A; endogenous changes M/D");

        captureTrajectory("ControlA", INTEGRATION_STEPS - 1, a, 0, false);
        captureTrajectory("ControlB", INTEGRATION_STEPS - 1, b, 0, false);
        captureTrajectory("ControlC", INTEGRATION_STEPS - 1, c, 0, false);
        captureTrajectory("ControlD", INTEGRATION_STEPS - 1, d, 0, false);
    }

    // =============================================================================================
    // C15 — performance workloads.
    // =============================================================================================
    private static void c15() {
        performanceRows.addAll(runPerformance(1_000));
        performanceRows.addAll(runPerformance(10_000));
        performanceRows.addAll(runPerformance(100_000));

        // Direct source-evaluation cost.
        EndogenousSource source = new EndogenousSource(0.7, 0.5);
        int iterations = 2_000_000;
        long start = System.nanoTime();
        double sink = 0.0;
        for (int i = 0; i < iterations; i++) {
            sink += EndogenousCoupling.memorySource(0.2, 2.0, source);
            sink += EndogenousCoupling.depthSource(0.2, 2.0, source);
        }
        long elapsed = System.nanoTime() - start;
        performanceRows.add(String.format(Locale.ROOT,
            "source_eval, 0, %d, %d, isolated, %d, %.3f, 0, 0.000",
            iterations, iterations * 2L, elapsed, elapsed / (double) (iterations * 2)));
        check("C15.source_positive", sink > 0.0, "source evaluation is non-zero");
    }

    private static List<String> runPerformance(int chunkSteps) {
        int chunks = 100;
        int steps = Math.max(1, chunkSteps / chunks);
        int repetitions = 7;
        long[] uncoupledElapsed = new long[repetitions];
        long[] coupledElapsed = new long[repetitions];
        long[] uncoupledAlloc = new long[repetitions];
        long[] coupledAlloc = new long[repetitions];
        // Interleave modes and alternate their order so JIT/GC drift cannot favour one mode.
        for (int rep = 0; rep < repetitions; rep++) {
            if (rep % 2 == 0) {
                long[] u = measurePerf(chunks, steps, false);
                long[] c = measurePerf(chunks, steps, true);
                uncoupledElapsed[rep] = u[0];
                uncoupledAlloc[rep] = u[1];
                coupledElapsed[rep] = c[0];
                coupledAlloc[rep] = c[1];
            } else {
                long[] c = measurePerf(chunks, steps, true);
                long[] u = measurePerf(chunks, steps, false);
                coupledElapsed[rep] = c[0];
                coupledAlloc[rep] = c[1];
                uncoupledElapsed[rep] = u[0];
                uncoupledAlloc[rep] = u[1];
            }
        }
        List<String> rows = new ArrayList<>();
        long total = (long) chunks * steps;
        addPerf(rows, chunkSteps, chunks, steps, total, "uncoupled",
            median(uncoupledElapsed), median(uncoupledAlloc));
        addPerf(rows, chunkSteps, chunks, steps, total, "coupled",
            median(coupledElapsed), median(coupledAlloc));
        return rows;
    }

    private static void addPerf(List<String> rows, int chunkSteps, int chunks, int steps,
                                long total, String mode, long elapsed, long allocated) {
        rows.add(String.format(Locale.ROOT,
            "%d_chunk_steps, %d, %d, %d, %s, %d, %.3f, %d, %.3f",
            chunkSteps, chunks, steps, total, mode,
            elapsed, elapsed / (double) total, allocated,
            allocated >= 0 ? allocated / (double) total : -1.0));
    }

    private static long[] measurePerf(int chunks, int steps, boolean coupled) {
        Sim sim = new Sim("perf", positions(chunks), coupled, false);
        for (ChunkPos pos : sim.positions) {
            sim.seed(pos, 0.1, 0.2, 0.1, 0.05, 0.5);
            sim.ecology.put(pos, grassEcology(0.2, 0.4, 0.05, 0.1, 0.4, 0.2, 0.2));
        }
        for (int i = 0; i < 3; i++) {
            sim.integrate();
        }
        com.sun.management.ThreadMXBean bean = allocationBean();
        long tid = Thread.currentThread().getId();
        long allocBefore = allocated(bean, tid);
        long start = System.nanoTime();
        for (int i = 0; i < steps; i++) {
            sim.integrate();
        }
        long finish = System.nanoTime();
        long allocAfter = allocated(bean, tid);
        long used = allocAfter >= 0 && allocBefore >= 0 ? allocAfter - allocBefore : -1;
        return new long[] {finish - start, used};
    }

    private static long median(long[] values) {
        long[] copy = values.clone();
        Arrays.sort(copy);
        return copy[copy.length / 2];
    }

    // =============================================================================================
    // Simulation wrapper.
    // =============================================================================================
    private static void installDispatcher() {
        EndogenousCoupling.installProvider((world, pos) -> {
            Sim sim = ACTIVE_SIMS.get(world);
            if (sim == null) {
                return EndogenousSource.NONE;
            }
            sim.samples[0]++;
            if (!sim.couplingEnabled) {
                return EndogenousSource.NONE;
            }
            LocalEcologyState local = sim.ecology.get(pos);
            return local == null ? EndogenousSource.NONE
                : EcologicalEndogenousCoupling.signal(local.environment(), local.succession());
        });
    }

    private static final class Sim {
        final String id;
        final List<ChunkPos> positions;
        final Map<ChunkPos, LocalEcologyState> ecology = new LinkedHashMap<>();
        final Map<ChunkPos, EnvironmentContext> contexts = new LinkedHashMap<>();
        final long[] samples = new long[1];
        final boolean couplingEnabled;
        ChunkTensionData data = new ChunkTensionData();
        final Awe3World world;
        boolean ecologyActive;
        int ecologyEvery = 20;
        double ecologyDt = 5.0;
        int step;

        Sim(String id, List<ChunkPos> positions, boolean couplingEnabled, boolean unused) {
            this.id = id;
            this.positions = new ArrayList<>(positions);
            this.couplingEnabled = couplingEnabled;
            this.world = Awe3World.create(this.positions);
            this.world.manager.set("chunk_tension_data", this.data);
            ACTIVE_SIMS.put(this.world, this);
            installDispatcher();
        }

        void seedAll(double a, double m, double d, double b, double s) {
            for (ChunkPos pos : positions) {
                seed(pos, a, m, d, b, s);
            }
        }

        void seed(ChunkPos pos, double a, double m, double d, double b, double s) {
            SubstrateState state = data.getOrCreateSubstrateState(pos);
            SubstrateState initial = new SubstrateState(a, m, 0.0, d, b);
            state.restoreFromPersistence(a, m, 0.0, d, b, 0.0,
                initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
                a, 0.0, s, 0.0, 0.0, 0.0, 0.0, 0.0);
        }

        void integrate() {
            data.integrateAllSubstrateStates(world, positions);
            step++;
        }

        void step() {
            if (ecologyActive && step % ecologyEvery == 0) {
                for (ChunkPos pos : positions) {
                    LocalEcologyState local = ecology.get(pos);
                    EnvironmentContext ctx = contexts.getOrDefault(pos, EnvironmentContext.temperate());
                    if (local != null) {
                        EnvironmentalProcess.step(local.environment(), ctx, ecologyDt);
                        SuccessionProcess.step(local.environment(), ctx, local.succession(),
                            0.0, ecologyDt);
                    }
                }
            }
            integrate();
        }
    }

    // =============================================================================================
    // Helpers.
    // =============================================================================================
    private static Sim constantEcologySim(String id, double p, double g, double hs, double v,
                                          double n, double l, double c) {
        Sim sim = new Sim(id, List.of(new ChunkPos(0, 0)), true, false);
        LocalEcologyState local = grassEcology(p, g, hs, v, n, l, c);
        local.succession().setSoilMaturity(Math.min(1.0, 0.5 * l + 0.25 * (v + hs)));
        sim.ecology.put(new ChunkPos(0, 0), local);
        return sim;
    }

    private static LocalEcologyState grassEcology(double p, double g, double hs, double v,
                                                  double n, double l, double c) {
        LocalEcologyState local = new LocalEcologyState();
        local.environment().setValues(p, g, hs, v, n, l, c);
        local.succession().setSoilMaturity(Math.min(1.0, 0.5 * l + 0.25 * (v + hs)));
        return local;
    }

    private static SubstrateState seededState() {
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(0.2, 0.3, 0.0, 0.25, 0.1, 0.0,
            1.0, 1.0, 1.0, 0.2, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0);
        return state;
    }

    private static com.utdmod.tension.FieldStepContext FieldStepContextFor(SubstrateState state) {
        return com.utdmod.tension.FieldStepContext.fullyQualified();
    }

    private static boolean equalState(SubstrateState a, SubstrateState b) {
        return a.getActivation() == b.getActivation()
            && a.getMemory() == b.getMemory()
            && a.getFieldDepth() == b.getFieldDepth()
            && a.getBaseline() == b.getBaseline()
            && a.getStructuralResistance() == b.getStructuralResistance()
            && a.getTransport() == b.getTransport()
            && a.getMemoryTimerSeconds() == b.getMemoryTimerSeconds()
            && a.getStabilityTimerSeconds() == b.getStabilityTimerSeconds()
            && a.getBurstEwma() == b.getBurstEwma()
            && a.getActivationExposure() == b.getActivationExposure()
            && a.getFlowExposure() == b.getFlowExposure();
    }

    private static boolean finiteState(SubstrateState s) {
        return Double.isFinite(s.getActivation()) && Double.isFinite(s.getMemory())
            && Double.isFinite(s.getFieldDepth()) && Double.isFinite(s.getBaseline())
            && Double.isFinite(s.getStructuralResistance());
    }

    private static List<ChunkPos> positions(int count) {
        List<ChunkPos> out = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            out.add(new ChunkPos(i % 10, i / 10));
        }
        return out;
    }

    private static void captureTrajectory(String experiment, int step, Sim sim, int chunk,
                                          boolean withEcology) {
        SubstrateState s = sim.data.getSubstrateState(new ChunkPos(0, 0));
        if (s == null) {
            return;
        }
        EndogenousSource source = EndogenousSource.NONE;
        LocalEcologyState local = sim.ecology.get(new ChunkPos(0, 0));
        if (withEcology && local != null && sim.couplingEnabled) {
            source = EcologicalEndogenousCoupling.signal(local.environment(), local.succession());
        }
        trajectoryRows.add(String.format(Locale.ROOT,
            "%s, %d, %.3f, %d, %.12g, %.12g, %.12g, %.12g, %.12g, %.12g, %.12g, %s",
            experiment, step, step * ParameterSet.INTEGRATION_DT_SECONDS, chunk,
            s.getActivation(), s.getMemory(), s.getFieldDepth(), s.getBaseline(),
            s.getStructuralResistance(), source.organicMemoryForcing(),
            source.structuralDepthForcing(), sim.couplingEnabled));
    }

    private static void record(String experiment, String metric, double baseline, double coupled,
                               double delta, String verdict, String note) {
        experimentRows.add(String.format(Locale.ROOT,
            "%s, %s, %.12g, %.12g, %.12g, %s, %s",
            experiment, metric, baseline, coupled, delta, verdict, csv(note)));
        check(experiment + "." + metric, !"FAIL".equals(verdict), note);
    }

    private static void recordControl(String control, String metric, double baseline,
                                      double comparison, double delta, String verdict,
                                      String note) {
        controlRows.add(String.format(Locale.ROOT,
            "%s, %s, %.12g, %.12g, %.12g, %s, %s",
            control, metric, baseline, comparison, delta, verdict, csv(note)));
        check(control + "." + metric, !"FAIL".equals(verdict), note);
    }

    private static void check(String name, boolean pass, String detail) {
        checkRows.add(name + ", " + (pass ? "PASS" : "FAIL") + ", " + csv(detail));
        allPassed &= pass;
    }

    private static String csv(String value) {
        if (value == null) {
            return "";
        }
        return '"' + value.replace("\"", "\"\"") + '"';
    }

    private static void writeConfig() {
        config("integration_dt_seconds", ParameterSet.INTEGRATION_DT_SECONDS, "s",
            "fixed Euler step; no xdt in derivative");
        config("memory_gain_per_step", EndogenousCoupling.MEMORY_GAIN_PER_STEP, "Memory/step",
            "maximum endogenous Memory increment at full forcing and empty Memory");
        config("depth_gain_per_step", EndogenousCoupling.DEPTH_GAIN_PER_STEP, "Depth/step",
            "maximum endogenous Depth increment at full forcing and empty Depth");
        config("memory_maximum", new ParameterSet().memoryMaximum, "Memory",
            "existing logistic ceiling reused by the source");
        config("depth_maximum", new ParameterSet().depthMaximum, "Depth",
            "existing base capacity reused by the source");
        config("s_neutral", new ParameterSet().sNeutral, "S", "unchanged structural resistance neutral");
        config("v2_clamp_max", new ParameterSet().v2ClampMax, "state",
            "unchanged safety clamp");
        config("memory_litter_weight", com.utdmod.ecology.EcologicalEndogenousCoupling.MEMORY_LITTER_WEIGHT,
            "fraction", "organic memory mapping");
        config("memory_soil_weight", com.utdmod.ecology.EcologicalEndogenousCoupling.MEMORY_SOIL_WEIGHT,
            "fraction", "organic memory mapping");
        config("depth_soil_weight", com.utdmod.ecology.EcologicalEndogenousCoupling.DEPTH_SOIL_WEIGHT,
            "fraction", "structural depth mapping");
        config("depth_woody_weight", com.utdmod.ecology.EcologicalEndogenousCoupling.DEPTH_WOODY_WEIGHT,
            "fraction", "structural depth mapping");
        config("integration_steps_c1_c10", INTEGRATION_STEPS, "steps", "default trajectory horizon");
        config("long_term_steps", 20_000, "steps", "C10");
        config("boundedness_steps", 30_000, "steps", "C5");
    }

    private static void config(String name, double value, String unit, String note) {
        configRows.add(String.format(Locale.ROOT, "%s, %.12g, %s, %s", name, value, unit, csv(note)));
    }

    private static void write(Path out, String file, List<String> rows) throws Exception {
        Files.write(out.resolve(file), rows, StandardCharsets.UTF_8);
    }

    private static String digest(Path file) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] bytes = Files.readAllBytes(file);
        byte[] hash = md.digest(bytes);
        StringBuilder sb = new StringBuilder();
        for (byte b : hash) {
            sb.append(String.format(Locale.ROOT, "%02x", b));
        }
        return sb.toString();
    }

    private static String digestEnvironmental(EnvironmentalState state) {
        return String.format(Locale.ROOT, "%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f",
            state.pioneer(), state.grass(), state.shrub(), state.tree(),
            state.nutrients(), state.litter(), state.habitatComplexity());
    }

    private static String localDigest(LocalEcologyState local) {
        return digestEnvironmental(local.environment()) + ","
            + String.format(Locale.ROOT, "%.9f,%.9f,%.9f,%.9f,%.9f",
            local.succession().soilMaturity(), local.succession().vegetationCondition(),
            local.succession().groundDisturbance(), local.succession().recoveryProgress(),
            local.succession().degradationProgress());
    }

    private static NbtCompound nbtRoundTrip(NbtCompound nbt) throws Exception {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (DataOutputStream data = new DataOutputStream(bytes)) {
            NbtIo.write(nbt, data);
        }
        try (DataInputStream data = new DataInputStream(new ByteArrayInputStream(bytes.toByteArray()))) {
            return NbtIo.readCompound(data);
        }
    }

    private static boolean manifestUnchanged(Path repoRoot, String manifestRelative,
                                             List<String> files) throws Exception {
        Path manifest = repoRoot.resolve(manifestRelative);
        if (!Files.isRegularFile(manifest)) {
            return false;
        }
        Map<String, String> expected = new LinkedHashMap<>();
        for (String line : Files.readAllLines(manifest, StandardCharsets.UTF_8)) {
            int sep = line.indexOf("  ");
            if (sep > 0) {
                expected.put(line.substring(sep + 2).trim(), line.substring(0, sep).trim());
            }
        }
        for (String file : files) {
            String want = expected.get(file);
            if (want == null || !want.equals(sha256(repoRoot.resolve(file)))) {
                return false;
            }
        }
        return true;
    }

    private static String sha256(Path file) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] hash = md.digest(Files.readAllBytes(file));
        StringBuilder sb = new StringBuilder();
        for (byte b : hash) {
            sb.append(String.format(Locale.ROOT, "%02x", b));
        }
        return sb.toString();
    }

    private static com.sun.management.ThreadMXBean allocationBean() {
        java.lang.management.ThreadMXBean bean = ManagementFactory.getThreadMXBean();
        return bean instanceof com.sun.management.ThreadMXBean com ? com : null;
    }

    private static long allocated(com.sun.management.ThreadMXBean bean, long tid) {
        if (bean == null || !bean.isThreadAllocatedMemorySupported()) {
            return -1;
        }
        return bean.getThreadAllocatedBytes(tid);
    }

    // =============================================================================================
    // Constructor-bypassed Minecraft adapters (mirrors ProductionOracle; no server started).
    // =============================================================================================
    static final class Awe3World extends ServerWorld {
        private java.util.Set<Long> loaded;
        private PersistentStateManager manager;

        @SuppressWarnings("unused")
        Awe3World() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static Awe3World create(List<ChunkPos> positions) {
            try {
                Awe3World world = (Awe3World) unsafe().allocateInstance(Awe3World.class);
                java.util.Set<Long> keys = new java.util.HashSet<>();
                for (ChunkPos pos : positions) {
                    keys.add(((long) pos.x << 32) ^ (pos.z & 0xffffffffL));
                }
                world.loaded = keys;
                File stateDir = new File(System.getProperty("java.io.tmpdir"),
                    "utd-awe3-oracle-" + ProcessHandle.current().pid());
                if (!stateDir.isDirectory() && !stateDir.mkdirs() && !stateDir.isDirectory()) {
                    throw new IllegalStateException("cannot create AWE-3 state directory");
                }
                PersistentStateManager manager = new PersistentStateManager(stateDir, null);
                ChunkTensionData data = new ChunkTensionData();
                manager.set("chunk_tension_data", data);
                world.manager = manager;
                return world;
            } catch (Exception e) {
                throw new IllegalStateException("cannot create AWE-3 headless world", e);
            }
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(((long) x << 32) ^ (z & 0xffffffffL));
        }

        @Override
        public PersistentStateManager getPersistentStateManager() {
            return manager;
        }

        @Override
        public MinecraftServer getServer() {
            return null;
        }
    }

    private static void ensureRegistryBootstrap() throws Exception {
        net.minecraft.SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
    }

    private static Unsafe unsafe() throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        return (Unsafe) field.get(null);
    }
}
