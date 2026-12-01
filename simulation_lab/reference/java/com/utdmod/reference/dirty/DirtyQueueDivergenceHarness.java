package com.utdmod.reference.dirty;

import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.core.TensionTraceClock;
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
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/**
 * C2 (check.txt §6) — deterministic numerical-divergence harness for the proposed dirty-queue
 * substrate integration.
 *
 * <p>This harness measures; it does not change production behaviour. The full-scan path
 * ({@link ChunkTensionData#integrateAllSubstrateStates(ServerWorld, Iterable)} fed with
 * {@link ChunkTensionData#collectLoadedIntegrationCandidates}) is the numerical reference.
 *
 * <p>Three bounded candidate-set definitions are compared against that reference, all driven by
 * the same initial conditions, perturbations, timing and world inputs:
 *
 * <ul>
 *   <li><b>DIRTY_EXT</b> — the change-driven proposal: only positions that received an
 *       <em>external</em> mutation (gameplay impulse) since the previous integration step. This is
 *       the bounded scheduler OD-02 contemplates (integration's own apply-writes are excluded, so
 *       the set cannot re-dirty itself).</li>
 *   <li><b>DIRTY_R1</b> — DIRTY_EXT plus the one-ring Moore neighbourhood (the dependency closure
 *       of OD-02 step 1).</li>
 *   <li><b>DIRTY_R2</b> — DIRTY_EXT plus the two-ring neighbourhood (a richer closure, to show
 *       whether divergence collapses as the closure approaches full support).</li>
 * </ul>
 *
 * <p>No Minecraft server, client or world is started. The substrate field equations, candidate
 * collection and epoch commit are production code; the only adapter is a constructor-bypassed
 * {@link ServerWorld} that supplies chunk-loaded membership.
 */
public final class DirtyQueueDivergenceHarness {

    private static final Comparator<ChunkPos> ORDER =
        Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z);

    /** Grid is entirely loaded so the only bounded-work variable is the candidate definition. */
    private static final int GRID = 24;
    private static final int STEPS = 60;
    private static final long TICK_PER_STEP = 5L;

    /** Uniform initial field. Non-zero so untouched chunks evolve even without a perturbation. */
    private static final double INIT_ACTIVATION = 0.030;
    private static final double INIT_MEMORY = 0.080;
    private static final double INIT_DEPTH = 0.030;
    private static final double INIT_BASELINE = 0.030;
    private static final double INIT_RESISTANCE = 0.550;

    private static final String[] VARIABLES = {
        "activation", "memory", "depth", "baseline", "structuralResistance",
        "transport", "localTension"
    };

    private static final String OUT_DIR = "analysis/POST_G_COMPLETION_PROGRAMME/data";
    private static final String TIMESERIES_CSV = OUT_DIR + "/dirty_divergence_timeseries.csv";
    private static final String SUMMARY_CSV = OUT_DIR + "/dirty_divergence_summary.csv";
    private static final String PERF_CSV = OUT_DIR + "/dirty_divergence_performance.csv";

    private DirtyQueueDivergenceHarness() {}

    /** One perturbation: a production-style impulse applied on a chunk before step {@code step}. */
    private record Impulse(int step, int x, int z, double amount) {}

    private record Scenario(String name, List<Impulse> schedule) {}

    /** Per-chunk state vector captured after a step: [A, M, D, B, S, T, localTension]. */
    private record Snapshot(Map<ChunkPos, double[]> cells) {}

    private record RunResult(List<Snapshot> trajectory, long[] candidateCountsPerStep,
                             long totalCandidates, long wallNanos) {}

    public static void main(String[] args) throws Exception {
        ensureRegistryBootstrap();
        EndogenousCoupling.clearProvider();

        File tmp = new File(System.getProperty("java.io.tmpdir"),
            "utd-dirty-divergence-" + ProcessHandle.current().pid());
        if (!tmp.isDirectory() && !tmp.mkdirs() && !tmp.isDirectory()) {
            throw new IllegalStateException("cannot create harness tmp dir: " + tmp);
        }
        File stateDir = new File(tmp, "state-" + System.nanoTime());
        if (!stateDir.mkdirs() && !stateDir.isDirectory()) {
            throw new IllegalStateException("cannot create harness state dir: " + stateDir);
        }

        List<Scenario> scenarios = buildScenarios();
        Set<Long> loaded = new LinkedHashSet<>();
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                loaded.add(key(x, z));
            }
        }
        OracleWorld world = OracleWorld.create(loaded, new PersistentStateManager(stateDir, null));

        StringBuilder timeseries = new StringBuilder(
            "scenario,variant,step,variable,nComparable,maxAbs,meanAbs,rms\n");
        StringBuilder summary = new StringBuilder(
            "scenario,variant,variable,finalMaxAbs,finalMeanAbs,finalRms,"
                + "accumulatedTrajectoryDeviation,maxAbsAllSteps,meanAbsAllSteps,"
                + "chunksDivergedFinal,chunksComparableFinal\n");
        StringBuilder perf = new StringBuilder(
            "scenario,variant,steps,totalCandidates,meanCandidatesPerStep,wallMillis\n");

        for (Scenario scenario : scenarios) {
            RunResult full = run(world, loaded, scenario, Variant.FULL);
            writePerf(perf, scenario, full, Variant.FULL);
            for (Variant variant : List.of(Variant.DIRTY_EXT, Variant.DIRTY_R1,
                                           Variant.DIRTY_R2)) {
                RunResult candidate = run(world, loaded, scenario, variant);
                writePerf(perf, scenario, candidate, variant);
                compare(scenario, variant, full, candidate, timeseries, summary);
                System.out.printf(Locale.ROOT,
                    "DIVERGENCE: scenario=%-9s variant=%-9s finalMaxAbsA=%.6g "
                        + "finalMaxAbsS=%.6g meanCandidates=%.1f%n",
                    scenario.name(), variant.label,
                    finalMaxAbs(full, candidate, 0), finalMaxAbs(full, candidate, 4),
                    candidate.totalCandidates / (double) STEPS);
            }
        }

        write(TIMESERIES_CSV, timeseries.toString());
        write(SUMMARY_CSV, summary.toString());
        write(PERF_CSV, perf.toString());
        System.out.println("DIRTY-DIVERGENCE: PASS");
        System.out.println("wrote " + TIMESERIES_CSV);
        System.out.println("wrote " + SUMMARY_CSV);
        System.out.println("wrote " + PERF_CSV);
    }

    // ------------------------------------------------------------------
    // Candidate-set variants
    // ------------------------------------------------------------------

    private enum Variant {
        FULL("FULL"), DIRTY_EXT("DIRTY_EXT"), DIRTY_R1("DIRTY_R1"), DIRTY_R2("DIRTY_R2");

        final String label;

        Variant(String label) {
            this.label = label;
        }
    }

    private static RunResult run(OracleWorld world, Set<Long> loaded, Scenario scenario,
                                 Variant variant) {
        ChunkTensionData data = new ChunkTensionData();
        seed(data, loaded);

        Map<Integer, List<Impulse>> byStep = new TreeMap<>();
        for (Impulse impulse : scenario.schedule()) {
            byStep.computeIfAbsent(impulse.step(), k -> new ArrayList<>()).add(impulse);
        }

        List<Snapshot> trajectory = new ArrayList<>();
        trajectory.add(capture(data));
        long[] counts = new long[STEPS + 1];
        Set<ChunkPos> externallyDirty = new LinkedHashSet<>();

        long wallStart = System.nanoTime();
        for (int step = 1; step <= STEPS; step++) {
            TensionTraceClock.setServerTick(step * TICK_PER_STEP);
            List<Impulse> impulses = byStep.get(step);
            if (impulses != null) {
                for (Impulse impulse : impulses) {
                    ChunkPos pos = new ChunkPos(impulse.x(), impulse.z());
                    data.addInstantaneousImpulse(pos, impulse.amount());
                    externallyDirty.add(pos);
                }
            }

            List<ChunkPos> candidates = switch (variant) {
                case FULL -> data.collectLoadedIntegrationCandidates(
                    (x, z) -> loaded.contains(key(x, z)));
                case DIRTY_EXT -> new ArrayList<>(externallyDirty);
                case DIRTY_R1 -> expand(externallyDirty, loaded, 1);
                case DIRTY_R2 -> expand(externallyDirty, loaded, 2);
            };
            candidates.removeIf(p -> !loaded.contains(key(p.x, p.z)));
            candidates.sort(ORDER);
            counts[step] = candidates.size();

            data.integrateAllSubstrateStates(world, candidates);
            externallyDirty.clear();
            trajectory.add(capture(data));
        }
        long wallNanos = System.nanoTime() - wallStart;

        long total = 0;
        for (int step = 1; step <= STEPS; step++) {
            total += counts[step];
        }
        return new RunResult(trajectory, counts, total, wallNanos);
    }

    private static List<ChunkPos> expand(Set<ChunkPos> seeds, Set<Long> loaded, int ring) {
        Set<ChunkPos> out = new LinkedHashSet<>();
        for (ChunkPos seed : seeds) {
            for (int dx = -ring; dx <= ring; dx++) {
                for (int dz = -ring; dz <= ring; dz++) {
                    int x = seed.x + dx;
                    int z = seed.z + dz;
                    if (loaded.contains(key(x, z))) {
                        out.add(new ChunkPos(x, z));
                    }
                }
            }
        }
        return new ArrayList<>(out);
    }

    private static void seed(ChunkTensionData data, Set<Long> loaded) {
        for (long key : loaded) {
            ChunkPos pos = new ChunkPos((int) (key >> 32), (int) key);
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

    // ------------------------------------------------------------------
    // Divergence comparison
    // ------------------------------------------------------------------

    private static void compare(Scenario scenario, Variant variant, RunResult full,
                                RunResult candidate, StringBuilder timeseries,
                                StringBuilder summary) {
        double[] maxAll = new double[VARIABLES.length];
        double[] sumMean = new double[VARIABLES.length];
        int[] stepCount = new int[VARIABLES.length];

        int lastStep = Math.min(full.trajectory().size(), candidate.trajectory().size());
        for (int step = 0; step < lastStep; step++) {
            Snapshot a = full.trajectory().get(step);
            Snapshot b = candidate.trajectory().get(step);
            for (int v = 0; v < VARIABLES.length; v++) {
                double maxAbs = 0.0;
                double sumAbs = 0.0;
                double sumSq = 0.0;
                int n = 0;
                for (Map.Entry<ChunkPos, double[]> entry : a.cells().entrySet()) {
                    double[] other = b.cells().get(entry.getKey());
                    if (other == null) {
                        continue;
                    }
                    double diff = Math.abs(entry.getValue()[v] - other[v]);
                    maxAbs = Math.max(maxAbs, diff);
                    sumAbs += diff;
                    sumSq += diff * diff;
                    n++;
                }
                double meanAbs = n == 0 ? 0.0 : sumAbs / n;
                double rms = n == 0 ? 0.0 : Math.sqrt(sumSq / n);
                timeseries.append(String.format(Locale.ROOT,
                    "%s,%s,%d,%s,%d,%.10g,%.10g,%.10g%n",
                    scenario.name(), variant.label, step, VARIABLES[v], n, maxAbs, meanAbs, rms));
                maxAll[v] = Math.max(maxAll[v], maxAbs);
                sumMean[v] += meanAbs;
                stepCount[v]++;
            }
        }

        Snapshot lastA = full.trajectory().get(lastStep - 1);
        Snapshot lastB = candidate.trajectory().get(lastStep - 1);
        for (int v = 0; v < VARIABLES.length; v++) {
            double finalMaxAbs = 0.0;
            double finalSumAbs = 0.0;
            double finalSumSq = 0.0;
            int finalN = 0;
            int diverged = 0;
            for (Map.Entry<ChunkPos, double[]> entry : lastA.cells().entrySet()) {
                double[] other = lastB.cells().get(entry.getKey());
                if (other == null) {
                    continue;
                }
                double diff = Math.abs(entry.getValue()[v] - other[v]);
                finalMaxAbs = Math.max(finalMaxAbs, diff);
                finalSumAbs += diff;
                finalSumSq += diff * diff;
                if (diff > 0.0) {
                    diverged++;
                }
                finalN++;
            }
            double finalMeanAbs = finalN == 0 ? 0.0 : finalSumAbs / finalN;
            double finalRms = finalN == 0 ? 0.0 : Math.sqrt(finalSumSq / finalN);
            double accumulated = stepCount[v] == 0 ? 0.0 : sumMean[v] / stepCount[v];
            summary.append(String.format(Locale.ROOT,
                "%s,%s,%s,%.10g,%.10g,%.10g,%.10g,%.10g,%.10g,%d,%d%n",
                scenario.name(), variant.label, VARIABLES[v], finalMaxAbs, finalMeanAbs, finalRms,
                accumulated, maxAll[v], accumulated, diverged, finalN));
        }
    }

    /** Maximum absolute final-step difference for one variable across comparable chunks. */
    private static double finalMaxAbs(RunResult full, RunResult candidate, int variable) {
        int step = Math.min(full.trajectory().size(), candidate.trajectory().size()) - 1;
        Snapshot a = full.trajectory().get(step);
        Snapshot b = candidate.trajectory().get(step);
        double maxAbs = 0.0;
        for (Map.Entry<ChunkPos, double[]> entry : a.cells().entrySet()) {
            double[] other = b.cells().get(entry.getKey());
            if (other == null) {
                continue;
            }
            maxAbs = Math.max(maxAbs, Math.abs(entry.getValue()[variable] - other[variable]));
        }
        return maxAbs;
    }

    private static void writePerf(StringBuilder perf, Scenario scenario, RunResult run,
                                  Variant variant) {
        perf.append(String.format(Locale.ROOT, "%s,%s,%d,%d,%.4f,%d%n",
            scenario.name(), variant.label, STEPS, run.totalCandidates(),
            run.totalCandidates() / (double) STEPS, run.wallNanos() / 1_000_000L));
    }

    // ------------------------------------------------------------------
    // Scenarios
    // ------------------------------------------------------------------

    private static List<Scenario> buildScenarios() {
        List<Scenario> scenarios = new ArrayList<>();
        // Sparse disturbances: a handful of separated impulses.
        scenarios.add(new Scenario("sparse", List.of(
            new Impulse(1, 4, 4, 0.20),
            new Impulse(1, 18, 18, 0.20),
            new Impulse(20, 10, 3, 0.15))));
        // Dense disturbances: many chunks perturbed across the whole grid.
        List<Impulse> dense = new ArrayList<>();
        for (int x = 0; x < GRID; x += 2) {
            for (int z = 0; z < GRID; z += 2) {
                dense.add(new Impulse(1, x, z, 0.12));
            }
        }
        scenarios.add(new Scenario("dense", dense));
        // Neighbour-coupled changes: one contiguous 5x5 block perturbed at once.
        List<Impulse> coupled = new ArrayList<>();
        for (int x = 9; x <= 13; x++) {
            for (int z = 9; z <= 13; z++) {
                coupled.add(new Impulse(1, x, z, 0.25));
            }
        }
        scenarios.add(new Scenario("coupled", coupled));
        // Boundary conditions: impulses on the grid edge.
        scenarios.add(new Scenario("boundary", List.of(
            new Impulse(1, 0, 0, 0.30),
            new Impulse(1, GRID - 1, 0, 0.30),
            new Impulse(1, 0, GRID - 1, 0.30),
            new Impulse(1, GRID - 1, GRID - 1, 0.30))));
        // Multiple regions: two separated clusters.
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
        scenarios.add(new Scenario("multi_region", multi));
        // Dormant regions: perturb early, then let the field relax untouched for the rest.
        List<Impulse> dormant = new ArrayList<>();
        for (int x = 8; x <= 12; x++) {
            for (int z = 8; z <= 12; z++) {
                dormant.add(new Impulse(1, x, z, 0.28));
            }
        }
        scenarios.add(new Scenario("dormant", dormant));
        // Repeated perturbations: the same chunk hammered across the run.
        List<Impulse> repeated = new ArrayList<>();
        for (int step = 1; step <= STEPS; step += 4) {
            repeated.add(new Impulse(step, 12, 12, 0.08));
        }
        scenarios.add(new Scenario("repeated", repeated));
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
}
