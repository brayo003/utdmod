package com.utdmod.reference.epoch;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import sun.misc.Unsafe;

import java.io.File;
import java.io.IOException;
import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.function.BiConsumer;

/**
 * EPOCH_SLICED_INTEGRATION differential harness.
 *
 * <p>Compares the experimental {@link EpochSlicedScheduler} against the unmodified production
 * full-scan reference ({@link ChunkTensionData#integrateAllSubstrateStates}) under identical inputs.
 * No Minecraft server/client/world is started; the field equations are production code and the only
 * adapter is a constructor-bypassed {@link ServerWorld} that supplies chunk-loaded membership.
 *
 * <p>Three scheduler variants (divisor = slices per epoch target):
 * <ul>
 *   <li>{@code SLICED_FULL} (divisor 1): one full slice — Anchor A, must be bit-identical.</li>
 *   <li>{@code SLICED_4}  (divisor 4): keep-up slicing — Anchor B.</li>
 *   <li>{@code SLICED_10} (divisor 10): deliberate backlog / cadence limit.</li>
 * </ul>
 */
public final class EpochSlicedDifferentialHarness {

    private static final Comparator<ChunkPos> ORDER =
        Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z);

    private static final int GRID = 24;                 // 576 chunks
    private static final int STEPS = 60;                // logical epochs
    private static final long TICK_PER_STEP = 5L;
    private static final int SLICES_PER_TICK = 5;

    private static final double INIT_ACTIVATION = 0.030;
    private static final double INIT_MEMORY = 0.080;
    private static final double INIT_DEPTH = 0.030;
    private static final double INIT_BASELINE = 0.030;
    private static final double INIT_RESISTANCE = 0.550;

    private static final String[] VARIABLES = {
        "activation", "memory", "depth", "baseline", "structuralResistance",
        "transport", "localTension"
    };

    private static final String OUT_DIR = "analysis/EPOCH_SLICED_INTEGRATION/data";
    private static final String TIMESERIES_CSV = OUT_DIR + "/epoch_diff_timeseries.csv";
    private static final String SUMMARY_CSV = OUT_DIR + "/epoch_diff_summary.csv";
    private static final String PERF_CSV = OUT_DIR + "/epoch_diff_performance.csv";
    private static final String SELFCHECK_CSV = OUT_DIR + "/epoch_scheduler_selfcheck.csv";

    private EpochSlicedDifferentialHarness() {}

    // ------------------------------------------------------------------
    // Model
    // ------------------------------------------------------------------

    private record Impulse(int step, int x, int z, double amount) {}

    /** Per-step loaded-membership mutator (default no-op). */
    interface LoadSchedule {
        void apply(int step, Set<Long> loaded);
    }

    private static final class Scenario {
        final String name;
        final List<Impulse> schedule;
        final LoadSchedule load;
        final int abortStep; // 0 = none

        Scenario(String name, List<Impulse> schedule, LoadSchedule load, int abortStep) {
            this.name = name;
            this.schedule = schedule;
            this.load = load == null ? (s, l) -> {} : load;
            this.abortStep = abortStep;
        }
    }

    private record Snapshot(Map<ChunkPos, double[]> cells) {}

    private record RunResult(List<Snapshot> trajectory, long[] committedPerStep, long wallNanos) {}

    // ------------------------------------------------------------------
    // Main
    // ------------------------------------------------------------------

    public static void main(String[] args) throws Exception {
        ensureRegistryBootstrap();
        EndogenousCoupling.clearProvider();

        File tmp = new File(System.getProperty("java.io.tmpdir"),
            "utd-epoch-diff-" + ProcessHandle.current().pid());
        if (!tmp.isDirectory() && !tmp.mkdirs() && !tmp.isDirectory()) {
            throw new IllegalStateException("cannot create harness tmp dir: " + tmp);
        }
        File stateDir = new File(tmp, "state-" + System.nanoTime());
        if (!stateDir.mkdirs() && !stateDir.isDirectory()) {
            throw new IllegalStateException("cannot create harness state dir: " + stateDir);
        }
        PersistentStateManager manager = new PersistentStateManager(stateDir, null);

        Set<Long> base = new LinkedHashSet<>();
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                base.add(key(x, z));
            }
        }

        StringBuilder timeseries = new StringBuilder(
            "scenario,variant,step,variable,nComparable,maxAbs,meanAbs,rms,committedSteps\n");
        StringBuilder summary = new StringBuilder(
            "scenario,variant,variable,totalSteps,firstDivergenceStep,finalMaxAbs,finalMeanAbs,"
                + "finalRms,maxAbsAllSteps,accumulatedTrajectoryDeviation,chunksDivergedFinal,"
                + "chunksComparableFinal,sequenceAlignedMaxAbs,finalCommittedStep,finalLagSteps\n");
        StringBuilder perf = new StringBuilder(
            "scenario,variant,steps,totalWorkUnits,maxWorkUnitsPerSlice,sliceInvocations,"
                + "meanSliceMicros,p95SliceMicros,p99SliceMicros,maxSliceMicros,totalWallMillis,"
                + "maxBacklogDepth,finalBacklogDepth,oldestPendingAgeTicks,abortedEpochs\n");
        StringBuilder selfcheck = new StringBuilder(
            "scenario,variant,maxAbsAnyVariable,equal\n");

        List<Scenario> scenarios = buildScenarios();

        for (Scenario scenario : scenarios) {
            Set<Long> refLoaded = new LinkedHashSet<>(base);
            RunResult full = runReference(refLoaded, scenario, manager);
            writePerfReference(perf, scenario, full);

            for (int divisor : new int[] {1, 4, 10}) {
                String variant = divisor == 1 ? "SLICED_FULL"
                    : divisor == 4 ? "SLICED_4" : "SLICED_10";
                Set<Long> schedLoaded = new LinkedHashSet<>(base);
                RunResult sched = runScheduler(schedLoaded, scenario, divisor, manager);
                compare(scenario, variant, full, sched, timeseries, summary, selfcheck);
                writePerfScheduler(perf, scenario, variant, sched);
                System.out.printf(Locale.ROOT,
                    "EPOCH-DIFF: scenario=%-22s variant=%-11s finalMaxAbsA=%.6g "
                        + "finalLagSteps=%d committed=%d/%d%n",
                    scenario.name, variant, finalMaxAbs(full, sched, 0),
                    STEPS - sched.committedPerStep[STEPS], sched.committedPerStep[STEPS], STEPS);
            }
        }

        write(TIMESERIES_CSV, timeseries.toString());
        write(SUMMARY_CSV, summary.toString());
        write(PERF_CSV, perf.toString());
        write(SELFCHECK_CSV, selfcheck.toString());
        System.out.println("EPOCH-DIFFERENTIAL: COMPLETE");
        System.out.println("wrote " + TIMESERIES_CSV);
        System.out.println("wrote " + SUMMARY_CSV);
        System.out.println("wrote " + PERF_CSV);
        System.out.println("wrote " + SELFCHECK_CSV);
    }

    // ------------------------------------------------------------------
    // Reference run (production full scan)
    // ------------------------------------------------------------------

    private static RunResult runReference(Set<Long> loaded, Scenario scenario,
                                          PersistentStateManager manager) {
        ChunkTensionData data = new ChunkTensionData();
        seed(data, loaded);
        OracleWorld world = createWorld(loaded, manager);

        Map<Integer, List<Impulse>> byStep = group(scenario.schedule);
        List<Snapshot> trajectory = new ArrayList<>();
        trajectory.add(capture(data));
        long[] committed = new long[STEPS + 1];

        long wallStart = System.nanoTime();
        for (int step = 1; step <= STEPS; step++) {
            scenario.load.apply(step, loaded);
            TensionTraceClock.setServerTick(step * TICK_PER_STEP);
            applyImpulses(data, byStep.get(step));
            List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates(
                (x, z) -> loaded.contains(key(x, z)));
            data.integrateAllSubstrateStates(world, candidates);
            committed[step] = step;
            trajectory.add(capture(data));
        }
        long wallNanos = System.nanoTime() - wallStart;
        return new RunResult(trajectory, committed, wallNanos);
    }

    // ------------------------------------------------------------------
    // Scheduler run (experimental)
    // ------------------------------------------------------------------

    private static RunResult runScheduler(Set<Long> loaded, Scenario scenario, int divisor,
                                          PersistentStateManager manager) {
        ChunkTensionData data = new ChunkTensionData();
        seed(data, loaded);
        OracleWorld world = createWorld(loaded, manager);
        EpochSlicedScheduler scheduler = new EpochSlicedScheduler(data, world, divisor);

        Map<Integer, List<Impulse>> byStep = group(scenario.schedule);
        List<Snapshot> trajectory = new ArrayList<>();
        trajectory.add(capture(data));
        long[] committed = new long[STEPS + 1];

        long wallStart = System.nanoTime();
        for (int step = 1; step <= STEPS; step++) {
            scenario.load.apply(step, loaded);
            long tick = step * TICK_PER_STEP;
            TensionTraceClock.setServerTick(tick);
            applyImpulses(data, byStep.get(step));
            scheduler.onBoundary(step, tick);
            for (int sub = 0; sub < SLICES_PER_TICK; sub++) {
                scheduler.runSlice(tick);
                if (scenario.abortStep == step && sub == 0) {
                    scheduler.abortActiveOnce(step, 1);
                }
            }
            committed[step] = scheduler.committedSteps();
            trajectory.add(capture(data));
        }
        long wallNanos = System.nanoTime() - wallStart;
        LAST_SCHEDULER.set(scheduler);
        return new RunResult(trajectory, committed, wallNanos);
    }

    private static final ThreadLocal<EpochSlicedScheduler> LAST_SCHEDULER = new ThreadLocal<>();

    // ------------------------------------------------------------------
    // Comparison
    // ------------------------------------------------------------------

    private static void compare(Scenario scenario, String variant, RunResult full, RunResult sched,
                                StringBuilder timeseries, StringBuilder summary,
                                StringBuilder selfcheck) {
        int lastStep = Math.min(full.trajectory().size(), sched.trajectory().size()) - 1;
        double[] maxAll = new double[VARIABLES.length];
        double[] sumMean = new double[VARIABLES.length];
        int[] stepCount = new int[VARIABLES.length];
        int[] firstDiverge = new int[VARIABLES.length];
        java.util.Arrays.fill(firstDiverge, -1);
        double overallMaxAny = 0.0;

        for (int step = 1; step <= lastStep; step++) {
            Snapshot a = full.trajectory().get(step);
            Snapshot b = sched.trajectory().get(step);
            for (int v = 0; v < VARIABLES.length; v++) {
                double[] stats = diffStats(a, b, v);
                timeseries.append(String.format(Locale.ROOT,
                    "%s,%s,%d,%s,%.0f,%.10g,%.10g,%.10g,%d%n",
                    scenario.name, variant, step, VARIABLES[v], stats[3],
                    stats[0], stats[1], stats[2], sched.committedPerStep()[step]));
                maxAll[v] = Math.max(maxAll[v], stats[0]);
                sumMean[v] += stats[1];
                stepCount[v]++;
                if (firstDiverge[v] < 0 && stats[0] > 0.0) {
                    firstDiverge[v] = step;
                }
                overallMaxAny = Math.max(overallMaxAny, stats[0]);
            }
        }

        // Sequence-alignment check: does the scheduler's committed state at step k equal the
        // reference state at the scheduler's committed step index? If yes, the *sequence* of field
        // states is identical and only wall-clock alignment (lag) differs.
        double sequenceAlignedMax = 0.0;
        for (int step = 1; step <= lastStep; step++) {
            long m = Math.min(sched.committedPerStep()[step], lastStep);
            Snapshot a = full.trajectory().get((int) m);
            Snapshot b = sched.trajectory().get(step);
            for (int v = 0; v < VARIABLES.length; v++) {
                sequenceAlignedMax = Math.max(sequenceAlignedMax, diffStats(a, b, v)[0]);
            }
        }

        Snapshot lastA = full.trajectory().get(lastStep);
        Snapshot lastB = sched.trajectory().get(lastStep);
        for (int v = 0; v < VARIABLES.length; v++) {
            double[] stats = diffStats(lastA, lastB, v);
            int diverged = divergentChunks(lastA, lastB, v);
            summary.append(String.format(Locale.ROOT,
                "%s,%s,%s,%d,%d,%.10g,%.10g,%.10g,%.10g,%.10g,%d,%d,%.10g,%d,%d%n",
                scenario.name, variant, VARIABLES[v], lastStep, firstDiverge[v],
                stats[0], stats[1], stats[2], maxAll[v],
                stepCount[v] == 0 ? 0.0 : sumMean[v] / stepCount[v],
                diverged, (int) stats[3], sequenceAlignedMax,
                sched.committedPerStep()[lastStep], lastStep - sched.committedPerStep()[lastStep]));
        }
        selfcheck.append(String.format(Locale.ROOT, "%s,%s,%.10g,%b%n",
            scenario.name, variant, overallMaxAny, overallMaxAny == 0.0));
    }

    /** Returns [maxAbs, meanAbs, rms, nComparable]. */
    private static double[] diffStats(Snapshot a, Snapshot b, int v) {
        double maxAbs = 0.0;
        double sumAbs = 0.0;
        double sumSq = 0.0;
        int n = 0;
        for (Map.Entry<ChunkPos, double[]> e : a.cells().entrySet()) {
            double[] other = b.cells().get(e.getKey());
            if (other == null) {
                continue;
            }
            double diff = Math.abs(e.getValue()[v] - other[v]);
            maxAbs = Math.max(maxAbs, diff);
            sumAbs += diff;
            sumSq += diff * diff;
            n++;
        }
        double meanAbs = n == 0 ? 0.0 : sumAbs / n;
        double rms = n == 0 ? 0.0 : Math.sqrt(sumSq / n);
        return new double[] {maxAbs, meanAbs, rms, n};
    }

    private static int divergentChunks(Snapshot a, Snapshot b, int v) {
        int diverged = 0;
        for (Map.Entry<ChunkPos, double[]> e : a.cells().entrySet()) {
            double[] other = b.cells().get(e.getKey());
            if (other == null) {
                continue;
            }
            if (Math.abs(e.getValue()[v] - other[v]) > 0.0) {
                diverged++;
            }
        }
        return diverged;
    }

    private static double finalMaxAbs(RunResult full, RunResult sched, int variable) {
        int step = Math.min(full.trajectory().size(), sched.trajectory().size()) - 1;
        return diffStats(full.trajectory().get(step), sched.trajectory().get(step), variable)[0];
    }

    // ------------------------------------------------------------------
    // Performance rows
    // ------------------------------------------------------------------

    private static void writePerfReference(StringBuilder perf, Scenario scenario, RunResult run) {
        perf.append(String.format(Locale.ROOT,
            "%s,%s,%d,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%d,%d,%d%n",
            scenario.name, "FULL_REFERENCE", STEPS, 0, 0, 0,
            0.0, 0.0, 0.0, 0.0, run.wallNanos() / 1_000_000L,
            0, 0, 0, 0));
    }

    private static void writePerfScheduler(StringBuilder perf, Scenario scenario, String variant,
                                           RunResult run) {
        EpochSlicedScheduler s = LAST_SCHEDULER.get();
        List<Long> nanos = new ArrayList<>(s.sliceNanos());
        Collections.sort(nanos);
        double mean = nanos.isEmpty() ? 0.0 : avgMicros(nanos);
        perf.append(String.format(Locale.ROOT,
            "%s,%s,%d,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%d,%d,%d%n",
            scenario.name, variant, STEPS, s.totalWorkUnits(), s.maxWorkUnitsPerSlice(),
            s.sliceInvocations(), mean, percentileMicros(nanos, 0.95), percentileMicros(nanos, 0.99),
            maxMicros(nanos), run.wallNanos() / 1_000_000L,
            s.maxBacklogDepth(), s.backlogDepth(), s.oldestPendingAgeTicks(), s.abortedEpochs()));
    }

    private static double avgMicros(List<Long> sorted) {
        long sum = 0;
        for (long v : sorted) {
            sum += v;
        }
        return sorted.isEmpty() ? 0.0 : (sum / (double) sorted.size()) / 1000.0;
    }

    private static double percentileMicros(List<Long> sorted, double p) {
        if (sorted.isEmpty()) {
            return 0.0;
        }
        int idx = (int) Math.min(sorted.size() - 1, Math.floor(p * sorted.size()));
        return sorted.get(idx) / 1000.0;
    }

    private static double maxMicros(List<Long> sorted) {
        return sorted.isEmpty() ? 0.0 : sorted.get(sorted.size() - 1) / 1000.0;
    }

    // ------------------------------------------------------------------
    // Shared helpers
    // ------------------------------------------------------------------

    private static void applyImpulses(ChunkTensionData data, List<Impulse> impulses) {
        if (impulses == null) {
            return;
        }
        for (Impulse im : impulses) {
            data.addInstantaneousImpulse(new ChunkPos(im.x(), im.z()), im.amount());
        }
    }

    private static Map<Integer, List<Impulse>> group(List<Impulse> schedule) {
        Map<Integer, List<Impulse>> byStep = new TreeMap<>();
        for (Impulse im : schedule) {
            byStep.computeIfAbsent(im.step(), k -> new ArrayList<>()).add(im);
        }
        return byStep;
    }

    private static void seed(ChunkTensionData data, Set<Long> loaded) {
        for (long k : loaded) {
            ChunkPos pos = new ChunkPos((int) (k >> 32), (int) k);
            SubstrateState state = data.getOrCreateSubstrateState(pos);
            SubstrateState initial = new SubstrateState(
                INIT_ACTIVATION, INIT_MEMORY, 0.0, INIT_DEPTH, INIT_BASELINE);
            state.restoreFromPersistence(
                INIT_ACTIVATION, INIT_MEMORY, 0.0, INIT_DEPTH, INIT_BASELINE, 0.0,
                initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
                INIT_ACTIVATION, 0.0, INIT_RESISTANCE,
                0.0, 0.0, 0.0, 0.0, 0.0);
            data.getOrCreateModalState(pos);
        }
    }

    private static Snapshot capture(ChunkTensionData data) {
        Map<ChunkPos, double[]> cells = new LinkedHashMap<>();
        List<ChunkPos> positions = new ArrayList<>(data.getSubstrateStatesView().keySet());
        positions.sort(ORDER);
        for (ChunkPos pos : positions) {
            SubstrateState s = data.getSubstrateState(pos);
            if (s == null) {
                continue;
            }
            cells.put(pos, new double[] {
                s.getActivation(), s.getMemory(), s.getFieldDepth(), s.getBaseline(),
                s.getStructuralResistance(), s.getTransport(),
                SubstrateObservationModel.computeLocalTension(s)
            });
        }
        return new Snapshot(cells);
    }

    private static OracleWorld createWorld(Set<Long> loaded, PersistentStateManager manager) {
        try {
            return OracleWorld.create(loaded, manager);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private static long key(int x, int z) {
        return (((long) x) << 32) ^ (z & 0xffffffffL);
    }

    private static void write(String relativePath, String content) throws IOException {
        Path path = Path.of(relativePath);
        if (path.getParent() != null) {
            Files.createDirectories(path.getParent());
        }
        Files.writeString(path, content);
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

    // ------------------------------------------------------------------
    // Scenarios
    // ------------------------------------------------------------------

    private static List<Scenario> buildScenarios() {
        List<Scenario> scenarios = new ArrayList<>();

        scenarios.add(new Scenario("sparse", List.of(
            new Impulse(1, 4, 4, 0.20),
            new Impulse(1, 18, 18, 0.20),
            new Impulse(20, 10, 3, 0.15)), null, 0));

        List<Impulse> dense = new ArrayList<>();
        for (int x = 0; x < GRID; x += 2) {
            for (int z = 0; z < GRID; z += 2) {
                dense.add(new Impulse(1, x, z, 0.12));
            }
        }
        scenarios.add(new Scenario("dense", dense, null, 0));

        List<Impulse> coupled = new ArrayList<>();
        for (int x = 9; x <= 13; x++) {
            for (int z = 9; z <= 13; z++) {
                coupled.add(new Impulse(1, x, z, 0.25));
            }
        }
        scenarios.add(new Scenario("coupled", coupled, null, 0));

        scenarios.add(new Scenario("boundary", List.of(
            new Impulse(1, 0, 0, 0.30),
            new Impulse(1, GRID - 1, 0, 0.30),
            new Impulse(1, 0, GRID - 1, 0.30),
            new Impulse(1, GRID - 1, GRID - 1, 0.30)), null, 0));

        List<Impulse> multi = new ArrayList<>();
        for (int x = 2; x <= 6; x++) {
            for (int z = 2; z <= 6; z++) {
                multi.add(new Impulse(1, x, z, 0.22));
            }
        }
        for (int x = 16; x <= 20; x++) {
            for (int z = 16; z <= 20; z++) {
                multi.add(new Impulse(1, x, z, 0.22));
            }
        }
        scenarios.add(new Scenario("multi_region", multi, null, 0));

        List<Impulse> dormant = new ArrayList<>();
        for (int x = 8; x <= 12; x++) {
            for (int z = 8; z <= 12; z++) {
                dormant.add(new Impulse(1, x, z, 0.28));
            }
        }
        scenarios.add(new Scenario("dormant", dormant, null, 0));

        List<Impulse> repeated = new ArrayList<>();
        for (int step = 1; step <= STEPS; step += 4) {
            repeated.add(new Impulse(step, 12, 12, 0.08));
        }
        scenarios.add(new Scenario("repeated", repeated, null, 0));

        // 8. continuous: a moving region perturbed every step.
        List<Impulse> continuous = new ArrayList<>();
        for (int step = 1; step <= STEPS; step++) {
            int x = 2 + (step % 12);
            continuous.add(new Impulse(step, x, 6, 0.05));
            continuous.add(new Impulse(step, x + 1, 6, 0.05));
        }
        scenarios.add(new Scenario("continuous", continuous, null, 0));

        // 9. multi_mutation_same_chunk: several impulses to one chunk per step.
        List<Impulse> multiMut = new ArrayList<>();
        for (int step = 1; step <= STEPS; step += 2) {
            multiMut.add(new Impulse(step, 10, 10, 0.04));
            multiMut.add(new Impulse(step, 10, 10, 0.03));
            multiMut.add(new Impulse(step, 10, 10, 0.02));
        }
        scenarios.add(new Scenario("multi_mutation_same_chunk", multiMut, null, 0));

        // 10. neighbour_change: alternate perturbations on adjacent chunks.
        List<Impulse> neighbour = new ArrayList<>();
        for (int step = 1; step <= STEPS; step += 3) {
            neighbour.add(new Impulse(step, 12, 12, 0.10));
            neighbour.add(new Impulse(step, 13, 12, 0.10));
            neighbour.add(new Impulse(step + 1 <= STEPS ? step + 1 : step, 11, 12, 0.10));
        }
        scenarios.add(new Scenario("neighbour_change", neighbour, null, 0));

        // 11. load_unload: a subregion unloaded for steps 20..29 then reloaded.
        LoadSchedule toggle = (step, loaded) -> {
            boolean off = step >= 20 && step < 30;
            for (int x = 4; x <= 11; x++) {
                for (int z = 4; z <= 11; z++) {
                    long k = key(x, z);
                    if (off) {
                        loaded.remove(k);
                    } else {
                        loaded.add(k);
                    }
                }
            }
        };
        List<Impulse> lu = new ArrayList<>();
        for (int x = 4; x <= 11; x++) {
            for (int z = 4; z <= 11; z++) {
                lu.add(new Impulse(1, x, z, 0.18));
            }
        }
        scenarios.add(new Scenario("load_unload", lu, toggle, 0));

        // 12. interrupt_recovery: abort the step-10 epoch once mid-staging.
        List<Impulse> ir = new ArrayList<>();
        for (int x = 9; x <= 13; x++) {
            for (int z = 9; z <= 13; z++) {
                ir.add(new Impulse(1, x, z, 0.20));
            }
        }
        ir.add(new Impulse(10, 6, 6, 0.15));
        scenarios.add(new Scenario("interrupt_recovery", ir, null, 10));

        // 13. backlog_catchup: forced at step 30 by a burst that the SLICED_10 variant lags on.
        List<Impulse> bc = new ArrayList<>();
        for (int step = 1; step <= STEPS; step += 5) {
            bc.add(new Impulse(step, 7, 7, 0.12));
            bc.add(new Impulse(step, 16, 16, 0.12));
        }
        scenarios.add(new Scenario("backlog_catchup", bc, null, 0));

        // 14. region_boundary: impulses straddling a mid-grid line.
        List<Impulse> rb = new ArrayList<>();
        for (int step = 1; step <= 6; step++) {
            rb.add(new Impulse(step, 12, 5, 0.14));
            rb.add(new Impulse(step, 12, 18, 0.14));
        }
        scenarios.add(new Scenario("region_boundary", rb, null, 0));

        // 15. split_merge: two clusters approach then separate.
        List<Impulse> sm = new ArrayList<>();
        for (int step = 1; step <= 20; step++) {
            sm.add(new Impulse(step, 8 + (step / 4), 12, 0.10));
            sm.add(new Impulse(step, 15 - (step / 4), 12, 0.10));
        }
        scenarios.add(new Scenario("split_merge", sm, null, 0));

        // 16. succession: long low-level forcing for slow M/D accumulation.
        List<Impulse> succ = new ArrayList<>();
        for (int step = 1; step <= STEPS; step++) {
            succ.add(new Impulse(step, 6, 6, 0.06));
            succ.add(new Impulse(step, 6, 7, 0.06));
            succ.add(new Impulse(step, 7, 6, 0.06));
        }
        scenarios.add(new Scenario("succession", succ, null, 0));

        // 17. actuator_eligibility: strong sustained forcing toward thresholds.
        List<Impulse> act = new ArrayList<>();
        for (int step = 1; step <= 30; step++) {
            act.add(new Impulse(step, 11, 11, 0.30));
            act.add(new Impulse(step, 12, 11, 0.30));
        }
        scenarios.add(new Scenario("actuator_eligibility", act, null, 0));

        return scenarios;
    }

    // ------------------------------------------------------------------
    // Headless world adapter (no server, no world load)
    // ------------------------------------------------------------------

    static final class OracleWorld extends ServerWorld {
        private Set<Long> loaded;
        private PersistentStateManager manager;

        @SuppressWarnings("unused")
        OracleWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleWorld create(Set<Long> loaded, PersistentStateManager manager) throws Exception {
            OracleWorld world = (OracleWorld) unsafe().allocateInstance(OracleWorld.class);
            world.loaded = loaded;
            world.manager = manager;
            return world;
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(key(x, z));
        }

        @Override
        public PersistentStateManager getPersistentStateManager() {
            return manager;
        }

        @Override
        public long getTime() {
            return TensionTraceClock.getServerTick();
        }
    }

    // Unused import guard (BiConsumer kept for clarity of the LoadSchedule contract).
    @SuppressWarnings("unused")
    private static final BiConsumer<Scenario, Integer> UNUSED = (s, i) -> {};
}
