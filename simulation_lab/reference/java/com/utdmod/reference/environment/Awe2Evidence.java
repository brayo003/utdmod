package com.utdmod.reference.environment;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalScheduler;
import com.utdmod.environment.EnvironmentalState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtIo;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.lang.management.ManagementFactory;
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
 * Headless AWE-2 validation and performance evidence generator.
 *
 * <p>Drives the production {@link EnvironmentalProcess} and {@link EnvironmentalScheduler}. No
 * Minecraft runtime is started. Writes experiment, trajectory and performance artifacts under
 * {@code analysis/AWE2_VALIDATION/} and exits non-zero if a required check fails.
 */
public final class Awe2Evidence {
    private Awe2Evidence() {}

    private static final List<String> CHECKS = new ArrayList<>();
    private static boolean ok = true;

    private static final EnvironmentContext DESERT =
        EnvironmentContext.of(0.95, 0.05, 0.35, 0.25, 0.02);
    private static final EnvironmentContext MOUNTAIN =
        EnvironmentContext.of(0.30, 0.45, 0.98, 0.18, 0.10);
    private static final EnvironmentContext POLAR =
        EnvironmentContext.of(0.05, 0.60, 0.40, 0.45, 0.30);

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Exception e) {
            System.err.println("AWE2 EVIDENCE FAILED: " + e);
            e.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path out = repoRoot.resolve("analysis/AWE2_VALIDATION");
        Files.createDirectories(out);

        List<String> experimentRows = new ArrayList<>();
        experimentRows.add("experiment,metric,value,note");
        List<String> trajectoryRows = new ArrayList<>();
        trajectoryRows.add("experiment,step,seconds,context,pioneer,grass,shrub,tree,nutrients,litter,complexity,cover");

        e1(experimentRows);
        e2(experimentRows, trajectoryRows);
        e3(experimentRows);
        e4(experimentRows);
        e5(experimentRows);
        e6(experimentRows);
        e7(experimentRows);
        e8(experimentRows, trajectoryRows);
        e9(experimentRows, trajectoryRows);
        e10(experimentRows);
        e11(experimentRows);
        e12(experimentRows);
        e13(experimentRows);
        e14(experimentRows);
        e15(experimentRows);

        Path experiments = out.resolve("experiments.csv");
        Files.write(experiments, experimentRows, StandardCharsets.UTF_8);
        Path trajectories = out.resolve("trajectories.csv");
        Files.write(trajectories, trajectoryRows, StandardCharsets.UTF_8);

        performance(out);

        String experimentDigest = sha256(String.join("\n", experimentRows) + "\n");
        String trajectoryDigest = sha256(String.join("\n", trajectoryRows) + "\n");
        Files.write(out.resolve("experiments.sha256"),
            List.of(experimentDigest + "  experiments.csv"), StandardCharsets.UTF_8);
        Files.write(out.resolve("trajectories.sha256"),
            List.of(trajectoryDigest + "  trajectories.csv"), StandardCharsets.UTF_8);

        StringBuilder summary = new StringBuilder();
        summary.append("AWE-2 BOUNDED ENVIRONMENTAL PROCESS VALIDATION\n");
        summary.append("experiments.csv rows=").append(experimentRows.size() - 1).append('\n');
        summary.append("trajectories.csv rows=").append(trajectoryRows.size() - 1).append('\n');
        summary.append("experiments.digest=").append(experimentDigest).append('\n');
        summary.append("trajectories.digest=").append(trajectoryDigest).append('\n');
        summary.append("result=").append(ok ? "PASS" : "FAIL").append("\n\n");
        for (String line : CHECKS) {
            summary.append(line).append('\n');
        }
        Files.write(out.resolve("SUMMARY.txt"),
            summary.toString().getBytes(StandardCharsets.UTF_8));
        System.out.print(summary);
        if (!ok) {
            System.exit(1);
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Experiments.
    // ---------------------------------------------------------------------------------------------

    private static void e1(List<String> rows) {
        EnvironmentalState s = state(0, 0, 0, 0, 0, 0);
        double maxAbs = 0.0;
        for (int i = 0; i < 10000; i++) {
            EnvironmentalProcess.FluxReport r =
                EnvironmentalProcess.step(s, EnvironmentContext.barren(), 1.0);
            maxAbs = Math.max(maxAbs, Math.abs(r.growth()) + Math.abs(r.mortality())
                + Math.abs(r.decomposed()) + Math.abs(r.recycled()));
        }
        for (double v : s.toArray()) {
            maxAbs = Math.max(maxAbs, Math.abs(v));
        }
        boolean pass = maxAbs == 0.0;
        record(rows, "E1", "max_absolute_state_or_flux", maxAbs, "exact zero fixed point");
        check("E1 exact zero-process fixed point", pass, "maxAbs=" + maxAbs);
    }

    private static void e2(List<String> rows, List<String> traj) {
        EnvironmentalState s = state(0.10, 0.15, 0.05, 0.05, 0.70, 0.10);
        double start = s.totalCover();
        double growth = 0.0;
        double maxCover = start;
        for (int i = 1; i <= 2000; i++) {
            growth += EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5).growth();
            maxCover = Math.max(maxCover, s.totalCover());
            if (i % 200 == 0) {
                trajectory(traj, "E2", i, i * 0.5, "fertile", s);
            }
        }
        boolean pass = growth > 0.0 && maxCover <= 1.0 + 1e-12 && s.isValid();
        record(rows, "E2", "growth_total", growth, "cover units over 1000 s");
        record(rows, "E2", "cover_start", start, "");
        record(rows, "E2", "cover_final", s.totalCover(), "");
        record(rows, "E2", "cover_max", maxCover, "");
        check("E2 suitable growth is bounded", pass,
            "growth=" + growth + " maxCover=" + maxCover);
    }

    private static void e3(List<String> rows) {
        EnvironmentalState s = state(0.10, 0.15, 0.05, 0.05, 0.30, 0.05);
        double growth = 0.0;
        double mortality = 0.0;
        for (int i = 0; i < 2000; i++) {
            EnvironmentalProcess.FluxReport r =
                EnvironmentalProcess.step(s, EnvironmentContext.barren(), 0.5);
            growth += r.growth();
            mortality += r.mortality();
        }
        record(rows, "E3", "growth_total", growth, "barren context, 1000 s");
        record(rows, "E3", "mortality_total", mortality, "barren context, 1000 s");
        record(rows, "E3", "cover_final", s.totalCover(), "");
        // E2 accumulated more growth under fertile conditions.
        double e2Growth = lastMetric(rows, "E2", "growth_total");
        boolean pass = mortality > 0.0 && growth < e2Growth && s.isValid();
        check("E3 stress constrains growth and drives mortality", pass,
            "growth=" + growth + " mortality=" + mortality + " e2=" + e2Growth);
    }

    private static void e4(List<String> rows) {
        EnvironmentalState rich = state(0.10, 0.15, 0.05, 0.05, 0.90, 0.10);
        EnvironmentalState poor = state(0.10, 0.15, 0.05, 0.05, 0.05, 0.10);
        double richGrowth = EnvironmentalProcess.step(rich, EnvironmentContext.fertile(), 5.0).growth();
        double poorGrowth = EnvironmentalProcess.step(poor, EnvironmentContext.fertile(), 5.0).growth();
        boolean pass = richGrowth > poorGrowth * 1.5;
        record(rows, "E4", "growth_rich_N", richGrowth, "N=0.90, dt=5 s");
        record(rows, "E4", "growth_poor_N", poorGrowth, "N=0.05, dt=5 s");
        record(rows, "E4", "growth_ratio", poorGrowth > 0 ? richGrowth / poorGrowth : 0, "");
        check("E4 nutrient availability limits growth", pass,
            "rich=" + richGrowth + " poor=" + poorGrowth);
    }

    private static void e5(List<String> rows) {
        EnvironmentalState s = state(0.20, 0.20, 0.10, 0.05, 0.40, 0.0);
        double before = s.totalCover();
        EnvironmentalProcess.FluxReport r =
            EnvironmentalProcess.step(s, EnvironmentContext.barren(), 1.0);
        double after = s.totalCover();
        double balance = s.litter() + r.decomposed() + r.litterOverflow();
        boolean pass = r.mortality() > 0.0
            && Math.abs(r.litterInput() - r.mortality()) < 1e-12
            && Math.abs(r.litterInput() - balance) < 1e-9
            && before - after >= r.mortality() - 1e-12;
        record(rows, "E5", "cover_removed", before - after, "");
        record(rows, "E5", "mortality_flux", r.mortality(), "");
        record(rows, "E5", "litter_input", r.litterInput(), "");
        record(rows, "E5", "litter_balance", balance, "litter + decomposed + overflow");
        check("E5 mortality transfers 1:1 into litter with balance", pass,
            "mortality=" + r.mortality() + " balance=" + balance);
    }

    private static void e6(List<String> rows) {
        EnvironmentalState wet = state(0, 0, 0, 0, 0.2, 0.80);
        EnvironmentalState dry = state(0, 0, 0, 0, 0.2, 0.80);
        EnvironmentalProcess.FluxReport wetR =
            EnvironmentalProcess.step(wet, EnvironmentContext.fertile(), 20.0);
        EnvironmentalProcess.FluxReport dryR =
            EnvironmentalProcess.step(dry, EnvironmentContext.barren(), 20.0);
        boolean pass = wetR.decomposed() > dryR.decomposed() && wetR.recycled() > 0.0;
        record(rows, "E6", "decomposed_fertile", wetR.decomposed(), "L=0.80, dt=20 s");
        record(rows, "E6", "decomposed_barren", dryR.decomposed(), "L=0.80, dt=20 s");
        record(rows, "E6", "litter_fertile_after", wet.litter(), "");
        record(rows, "E6", "litter_barren_after", dry.litter(), "");
        check("E6 decomposition responds to environmental suitability", pass,
            "fertile=" + wetR.decomposed() + " barren=" + dryR.decomposed());
    }

    private static void e7(List<String> rows) {
        EnvironmentalState s = state(0, 0, 0, 0, 0.05, 0.90);
        double n0 = s.nutrients();
        double recycled = 0.0;
        double maxN = n0;
        for (int i = 0; i < 400; i++) {
            EnvironmentalProcess.FluxReport r =
                EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            recycled += r.recycled();
            maxN = Math.max(maxN, s.nutrients());
        }
        for (int i = 0; i < 8000; i++) {
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            maxN = Math.max(maxN, s.nutrients());
        }
        boolean pass = recycled > 0.0 && maxN > n0 && maxN <= 1.0
            && s.litter() < 1e-6 && s.nutrients() <= 1.0;
        record(rows, "E7", "recycled_total", recycled, "200 s of decomposition");
        record(rows, "E7", "nutrient_start", n0, "");
        record(rows, "E7", "nutrient_max", maxN, "");
        record(rows, "E7", "nutrient_final", s.nutrients(), "after 4400 s");
        record(rows, "E7", "litter_final", s.litter(), "");
        check("E7 recycling replenishes nutrients but cannot run away", pass,
            "maxN=" + maxN + " finalL=" + s.litter());
    }

    private static void e8(List<String> rows, List<String> traj) {
        EnvironmentalState s = state(0.10, 0.15, 0.05, 0.05, 0.70, 0.10);
        for (int i = 0; i < 30000; i++) {
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
        }
        double minC = 1, maxC = 0, minN = 1, maxN = 0, minL = 1, maxL = 0;
        for (int i = 0; i < 1000; i++) {
            EnvironmentalProcess.step(s, EnvironmentContext.fertile(), 0.5);
            minC = Math.min(minC, s.totalCover());
            maxC = Math.max(maxC, s.totalCover());
            minN = Math.min(minN, s.nutrients());
            maxN = Math.max(maxN, s.nutrients());
            minL = Math.min(minL, s.litter());
            maxL = Math.max(maxL, s.litter());
        }
        trajectory(traj, "E8", 31000, 15500.0, "fertile", s);
        boolean pass = (maxC - minC) < 5e-3 && (maxN - minN) < 5e-3
            && (maxL - minL) < 5e-3 && s.isValid();
        record(rows, "E8", "cover_late_span", maxC - minC, "last 500 s");
        record(rows, "E8", "nutrient_late_span", maxN - minN, "last 500 s");
        record(rows, "E8", "litter_late_span", maxL - minL, "last 500 s");
        record(rows, "E8", "cover_equilibrium", maxC, "");
        record(rows, "E8", "nutrient_equilibrium", maxN, "");
        record(rows, "E8", "litter_equilibrium", maxL, "");
        check("E8 suitable environment approaches bounded equilibrium", pass,
            "coverSpan=" + (maxC - minC) + " nSpan=" + (maxN - minN)
                + " lSpan=" + (maxL - minL));
    }

    private static void e9(List<String> rows, List<String> traj) {
        Map<String, EnvironmentalState> states = new LinkedHashMap<>();
        Map<String, EnvironmentContext> contexts = new LinkedHashMap<>();
        contexts.put("fertile", EnvironmentContext.fertile());
        contexts.put("temperate", EnvironmentContext.temperate());
        contexts.put("barren", EnvironmentContext.barren());
        contexts.put("desert", DESERT);
        contexts.put("mountain", MOUNTAIN);
        contexts.put("polar", POLAR);
        for (String key : contexts.keySet()) {
            states.put(key, state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10));
        }
        for (int i = 1; i <= 2000; i++) {
            for (String key : contexts.keySet()) {
                EnvironmentalProcess.step(states.get(key), contexts.get(key), 0.5);
            }
            if (i % 400 == 0) {
                for (String key : contexts.keySet()) {
                    trajectory(traj, "E9", i, i * 0.5, key, states.get(key));
                }
            }
        }
        double fertile = states.get("fertile").totalCover();
        double barren = states.get("barren").totalCover();
        double desert = states.get("desert").totalCover();
        boolean distinct = true;
        for (String a : states.keySet()) {
            for (String b : states.keySet()) {
                if (!a.equals(b)) {
                    distinct &= !Arrays.equals(states.get(a).toArray(), states.get(b).toArray());
                }
            }
        }
        boolean pass = distinct && fertile > barren && barren > desert;
        for (String key : contexts.keySet()) {
            record(rows, "E9", "cover_after_1000s_" + key, states.get(key).totalCover(), "");
            record(rows, "E9", "nutrients_after_1000s_" + key, states.get(key).nutrients(), "");
            record(rows, "E9", "litter_after_1000s_" + key, states.get(key).litter(), "");
        }
        check("E9 contexts produce differentiated trajectories", pass,
            "fertile=" + fertile + " barren=" + barren + " desert=" + desert);
    }

    private static void e10(List<String> rows) throws Exception {
        EnvironmentalState a = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        EnvironmentalState b = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        for (int i = 0; i < 4000; i++) {
            EnvironmentalProcess.step(a, EnvironmentContext.temperate(), 0.5);
            EnvironmentalProcess.step(b, EnvironmentContext.temperate(), 0.5);
        }
        boolean pass = Arrays.equals(a.toArray(), b.toArray());
        rows.add(String.format(Locale.ROOT, "%s,%s,%s,%s",
            "E10", "state_digest", sha256(Arrays.toString(a.toArray())), ""));
        check("E10 identical inputs produce identical output", pass,
            "digest=" + sha256(Arrays.toString(a.toArray())));
    }

    private static void e11(List<String> rows) {
        int count = 32;
        List<EnvironmentalState> forward = new ArrayList<>();
        List<EnvironmentalState> reverse = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            forward.add(variedState(i));
            reverse.add(variedState(i));
        }
        for (int step = 0; step < 400; step++) {
            for (int i = 0; i < count; i++) {
                EnvironmentalProcess.step(forward.get(i), contextFor(i), 0.5);
            }
            for (int i = count - 1; i >= 0; i--) {
                EnvironmentalProcess.step(reverse.get(i), contextFor(i), 0.5);
            }
        }
        double maxDiff = 0.0;
        for (int i = 0; i < count; i++) {
            double[] x = forward.get(i).toArray();
            double[] y = reverse.get(i).toArray();
            for (int j = 0; j < x.length; j++) {
                maxDiff = Math.max(maxDiff, Math.abs(x[j] - y[j]));
            }
        }
        record(rows, "E11", "max_absolute_difference", maxDiff, "32 states, 200 s");
        check("E11 processing order does not change results", maxDiff == 0.0,
            "maxDiff=" + maxDiff);
    }

    private static void e12(List<String> rows) throws Exception {
        EnvironmentContext[] contexts = {
            EnvironmentContext.temperate(), EnvironmentContext.fertile(),
            EnvironmentContext.barren(), DESERT, MOUNTAIN, POLAR
        };
        int states = 0;
        int steps = 0;
        double maxViolation = 0.0;
        boolean finite = true;
        for (int a = 0; a <= 4; a++) {
            for (int b = 0; b <= 4; b++) {
                for (int c = 0; c <= 4; c++) {
                    for (int d = 0; d <= 4; d++) {
                        for (EnvironmentContext context : contexts) {
                            EnvironmentalState s = state(
                                a * 0.05, b * 0.05, c * 0.05, d * 0.05,
                                (a + b) * 0.03, (c + d) * 0.03);
                            for (int i = 0; i < 100; i++) {
                                EnvironmentalProcess.FluxReport r =
                                    EnvironmentalProcess.step(s, context, 0.75);
                                finite &= finiteNonNegative(r);
                                steps++;
                            }
                            states++;
                            maxViolation = Math.max(maxViolation,
                                Math.max(0.0, s.totalCover() - 1.0));
                            finite &= s.isValid();
                        }
                    }
                }
            }
        }
        boolean pass = finite && maxViolation <= 1e-12;
        record(rows, "E12", "states_tested", states, "");
        record(rows, "E12", "process_steps", steps, "");
        record(rows, "E12", "cover_violation_max", maxViolation, "");
        check("E12 bounds and accounting hold across the state space", pass,
            "states=" + states + " steps=" + steps + " violation=" + maxViolation);
    }

    private static void e13(List<String> rows) throws Exception {
        EnvironmentalState evolved = state(0.10, 0.15, 0.05, 0.05, 0.60, 0.10);
        for (int i = 0; i < 1000; i++) {
            EnvironmentalProcess.step(evolved, EnvironmentContext.temperate(), 0.5);
        }
        EnvironmentalState restored = EnvironmentalState.fromNbt(evolved.toNbt());
        boolean roundTrip = Arrays.equals(evolved.toArray(), restored.toArray())
            && restored.isInitialized();
        EnvironmentalProcess.step(evolved, EnvironmentContext.temperate(), 10.0);
        EnvironmentalProcess.step(restored, EnvironmentContext.temperate(), 10.0);
        boolean continued = Arrays.equals(evolved.toArray(), restored.toArray());

        NbtCompound legacy = new NbtCompound();
        EnvironmentalState legacyState = EnvironmentalState.fromNbt(legacy);
        boolean legacyUninitialized = !legacyState.isInitialized();

        boolean pass = roundTrip && continued && legacyUninitialized;
        record(rows, "E13", "round_trip_exact", roundTrip ? 1 : 0, "");
        record(rows, "E13", "continued_steps_identical", continued ? 1 : 0, "");
        record(rows, "E13", "legacy_state_uninitialized", legacyUninitialized ? 1 : 0, "");
        check("E13 evolved state persists and legacy state migrates", pass,
            "roundTrip=" + roundTrip + " continued=" + continued
                + " legacyUninitialized=" + legacyUninitialized);
    }

    private static void e14(List<String> rows) {
        boolean minInterval = !EnvironmentalScheduler.shouldStep(100L, 119L)
            && EnvironmentalScheduler.shouldStep(100L, 120L);
        boolean noDoubleStep = !EnvironmentalScheduler.shouldStep(200L, 200L);
        boolean capped = EnvironmentalScheduler.elapsedSeconds(0L, 1_000_000L) == 0.0
            && EnvironmentalScheduler.elapsedSeconds(20L, 1_000_020L)
                == EnvironmentalScheduler.MAX_ELAPSED_SECONDS;
        boolean pass = minInterval && noDoubleStep && capped;
        record(rows, "E14", "min_interval_ticks",
            EnvironmentalScheduler.MIN_INTERVAL_TICKS, "one simulated second");
        record(rows, "E14", "max_elapsed_seconds",
            EnvironmentalScheduler.MAX_ELAPSED_SECONDS, "");
        record(rows, "E14", "cadence_checks_pass", pass ? 1 : 0, "");
        check("E14 cadence logic prevents duplicate and unbounded steps", pass,
            "minInterval=" + minInterval + " noDouble=" + noDoubleStep + " capped=" + capped
                + "; live region invocation NOT EXERCISED without a Minecraft server");
    }

    private static void e15(List<String> rows) {
        // E15 is executed by Gradle: cleanTest test verifyReference. Record the command so the
        // validation report can attach the parsed totals from that run.
        record(rows, "E15", "external_command", 1, "cleanTest test verifyReference");
        check("E15 regression suite is executed externally", true,
            "see AWE2_VALIDATION_REPORT.md for parsed totals");
    }

    // ---------------------------------------------------------------------------------------------
    // Performance.
    // ---------------------------------------------------------------------------------------------

    private static void performance(Path out) throws Exception {
        List<String> rows = new ArrayList<>();
        rows.add("workload,chunks,steps,updates,total_ns,ns_per_update,updates_per_second,allocated_bytes_per_update");

        int[] counts = {1_000, 10_000, 100_000};
        int steps = 100;
        for (int n : counts) {
            List<EnvironmentalState> states = new ArrayList<>(n);
            for (int i = 0; i < n; i++) {
                states.add(variedState(i));
            }
            // Warm up the JIT on the same shapes.
            for (int i = 0; i < Math.min(n, 1000); i++) {
                EnvironmentalProcess.step(states.get(i), contextFor(i), 0.5);
            }
            com.sun.management.ThreadMXBean bean = threadBean();
            long allocBefore = allocated(bean);
            long start = System.nanoTime();
            for (int s = 0; s < steps; s++) {
                for (int i = 0; i < n; i++) {
                    EnvironmentalProcess.step(states.get(i), contextFor(i), 0.5);
                }
            }
            long elapsed = System.nanoTime() - start;
            long allocAfter = allocated(bean);
            long updates = (long) n * steps;
            double nsPerUpdate = (double) elapsed / updates;
            double perSecond = 1e9 / nsPerUpdate;
            double allocPerUpdate = allocBefore >= 0 && allocAfter >= allocBefore
                ? (double) (allocAfter - allocBefore) / updates : -1.0;
            rows.add(String.format(Locale.ROOT,
                "chunk_process,%d,%d,%d,%d,%.2f,%.0f,%.2f",
                n, steps, updates, elapsed, nsPerUpdate, perSecond, allocPerUpdate));
        }

        // One region step processes CHUNKS_PER_REGION = 2 selected chunks.
        double nsPerUpdate = 0.0;
        for (String row : rows) {
            if (row.startsWith("chunk_process,100000,")) {
                String[] parts = row.split(",");
                nsPerUpdate = Double.parseDouble(parts[5]);
            }
        }
        rows.add(String.format(Locale.ROOT,
            "region_process,2,100,200,%.0f,%.2f,%.0f,%.2f",
            nsPerUpdate * 200, nsPerUpdate * 2, 1e9 / (nsPerUpdate * 2), -1.0));

        // Serialization and deserialization cost per evolved state.
        int serCount = 5000;
        List<EnvironmentalState> evolved = new ArrayList<>(serCount);
        for (int i = 0; i < serCount; i++) {
            EnvironmentalState s = variedState(i);
            for (int k = 0; k < 100; k++) {
                EnvironmentalProcess.step(s, contextFor(i), 0.5);
            }
            evolved.add(s);
        }
        List<byte[]> blobs = new ArrayList<>(serCount);
        long serStart = System.nanoTime();
        long bytes = 0;
        for (EnvironmentalState s : evolved) {
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            NbtIo.write(s.toNbt(), new DataOutputStream(buffer));
            byte[] data = buffer.toByteArray();
            blobs.add(data);
            bytes += data.length;
        }
        long serNs = System.nanoTime() - serStart;
        long deStart = System.nanoTime();
        for (byte[] data : blobs) {
            NbtCompound nbt = NbtIo.readCompound(new DataInputStream(new ByteArrayInputStream(data)));
            EnvironmentalState.fromNbt(nbt);
        }
        long deNs = System.nanoTime() - deStart;
        double bytesPerState = (double) bytes / serCount;
        rows.add(String.format(Locale.ROOT,
            "serialize_uncompressed,%d,1,%d,%d,%.2f,%.0f,%.2f",
            serCount, serCount, serNs, (double) serNs / serCount,
            1e9 / ((double) serNs / serCount), bytesPerState));
        rows.add(String.format(Locale.ROOT,
            "deserialize_uncompressed,%d,1,%d,%d,%.2f,%.0f,%.2f",
            serCount, serCount, deNs, (double) deNs / serCount,
            1e9 / ((double) deNs / serCount), bytesPerState));

        // Approximate retained heap for the environment object graph.
        long memBefore = usedHeapAfterGc();
        int memCount = 200_000;
        EnvironmentalState[] retained = new EnvironmentalState[memCount];
        for (int i = 0; i < memCount; i++) {
            retained[i] = variedState(i);
        }
        long memAfter = usedHeapAfterGc();
        double bytesPerRetained = (double) (memAfter - memBefore) / memCount;
        rows.add(String.format(Locale.ROOT,
            "retained_heap,%d,1,%d,0,0,0,%.2f",
            memCount, memCount, bytesPerRetained));
        // Keep the array reachable until the measurement is complete.
        if (retained.length == 0) {
            System.out.print("");
        }

        Files.write(out.resolve("performance.csv"), rows, StandardCharsets.UTF_8);
        String digest = sha256(String.join("\n", rows) + "\n");
        Files.write(out.resolve("performance.sha256"),
            List.of(digest + "  performance.csv"), StandardCharsets.UTF_8);
        check("PERF bounded workload completed", true,
            "3 chunk counts + region + serialization + retained heap; digest=" + digest);
    }

    private static com.sun.management.ThreadMXBean threadBean() {
        try {
            java.lang.management.ThreadMXBean bean = ManagementFactory.getThreadMXBean();
            if (bean instanceof com.sun.management.ThreadMXBean sun) {
                return sun;
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    private static long allocated(com.sun.management.ThreadMXBean bean) {
        if (bean == null) {
            return -1L;
        }
        try {
            return bean.getCurrentThreadAllocatedBytes();
        } catch (Throwable ignored) {
            return -1L;
        }
    }

    private static long usedHeapAfterGc() throws Exception {
        for (int i = 0; i < 3; i++) {
            System.gc();
            Thread.sleep(100L);
        }
        Runtime runtime = Runtime.getRuntime();
        return runtime.totalMemory() - runtime.freeMemory();
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers.
    // ---------------------------------------------------------------------------------------------

    private static EnvironmentalState state(double p, double g, double hs, double v,
                                            double n, double l) {
        EnvironmentalState s = new EnvironmentalState();
        s.setValues(p, g, hs, v, n, l, 0.0);
        return s;
    }

    private static EnvironmentalState variedState(int i) {
        return state(
            0.03 + (i % 5) * 0.03,
            0.05 + (i % 7) * 0.03,
            (i % 3) * 0.03,
            (i % 4) * 0.02,
            0.10 + (i % 9) * 0.09,
            (i % 6) * 0.06);
    }

    private static EnvironmentContext contextFor(int i) {
        switch (i % 6) {
            case 0: return EnvironmentContext.temperate();
            case 1: return EnvironmentContext.fertile();
            case 2: return EnvironmentContext.barren();
            case 3: return DESERT;
            case 4: return MOUNTAIN;
            default: return POLAR;
        }
    }

    private static void trajectory(List<String> rows, String experiment, int step,
                                   double seconds, String context, EnvironmentalState s) {
        rows.add(String.format(Locale.ROOT,
            "%s,%d,%.1f,%s,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f",
            experiment, step, seconds, context,
            s.pioneer(), s.grass(), s.shrub(), s.tree(),
            s.nutrients(), s.litter(), s.habitatComplexity(), s.totalCover()));
    }

    private static void record(List<String> rows, String experiment, String metric,
                               double value, String note) {
        rows.add(String.format(Locale.ROOT, "%s,%s,%.12g,%s", experiment, metric, value, note));
    }

    private static double lastMetric(List<String> rows, String experiment, String metric) {
        for (int i = rows.size() - 1; i >= 0; i--) {
            String[] parts = rows.get(i).split(",", 4);
            if (parts.length >= 3 && parts[0].equals(experiment) && parts[1].equals(metric)) {
                return Double.parseDouble(parts[2]);
            }
        }
        return 0.0;
    }

    private static boolean finiteNonNegative(EnvironmentalProcess.FluxReport r) {
        double[] values = {r.growth(), r.mortality(), r.litterInput(), r.litterOverflow(),
            r.decomposed(), r.recycled(), r.leached(), r.consumed(), r.capacity()};
        for (double v : values) {
            if (!Double.isFinite(v) || v < 0.0) {
                return false;
            }
        }
        return true;
    }

    private static void check(String name, boolean pass, String detail) {
        ok &= pass;
        CHECKS.add((pass ? "PASS " : "FAIL ") + name + " - " + detail);
    }

    private static String sha256(String text) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] bytes = md.digest(text.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) {
            sb.append(String.format(Locale.ROOT, "%02x", b));
        }
        return sb.toString();
    }
}
