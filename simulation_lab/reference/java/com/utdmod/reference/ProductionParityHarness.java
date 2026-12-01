package com.utdmod.reference;

import com.utdmod.config.UTDConfig;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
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

/**
 * Phase 2 production-versus-reference golden harness.
 *
 * <p>Runs the same configuration through (a) {@link ProductionOracle}, which executes the real
 * production gather/apply/input/global paths, and (b) {@link ReferenceRunner}. Every compared
 * quantity is written with production value, reference value, absolute/relative difference,
 * tolerance and pass/fail. Expected values are never taken from the reference runner.
 */
public final class ProductionParityHarness {
    private static final double ABS_TOL = 1e-12;
    private static final double REL_TOL = 1e-12;
    private static final Comparator<ChunkPos> ORDER =
        Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z);

    private ProductionParityHarness() {}

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase2");
        Path goldenDir = out.resolve("golden");
        Files.createDirectories(goldenDir);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing parity run: production source contract changed.");
            System.exit(2);
        }

        List<Path> configs = new ArrayList<>();
        if (args.length > 0) {
            for (String arg : args) {
                configs.add(root.resolve(arg).normalize());
            }
        } else {
            try (var stream = Files.walk(root.resolve("simulation_lab/reference/fixtures"), 2)) {
                stream.filter(p -> Files.isRegularFile(p)
                        && p.getFileName().toString().endsWith(".properties"))
                    .sorted()
                    .forEach(configs::add);
            }
        }

        List<String> summaryRows = new ArrayList<>();
        summaryRows.add("fixture,ticks,steps,cells_compared,max_abs_diff,max_rel_diff,worst_field,metrics_checked,status");
        boolean allPass = true;
        for (Path configPath : configs) {
            FixtureResult r = runFixture(root, configPath, goldenDir);
            allPass &= r.pass;
            summaryRows.add(String.format(Locale.ROOT,
                "%s,%d,%d,%d,%.17g,%.17g,%s,%d,%s",
                r.id, r.ticks, r.steps, r.cells, r.maxAbs, r.maxRel,
                r.worstField == null ? "" : r.worstField, r.metrics, r.pass ? "PASS" : "FAIL"));
            System.out.printf(Locale.ROOT,
                "%s %s cells=%d maxAbs=%.3e maxRel=%.3e worst=%s metrics=%d%n",
                r.pass ? "PASS" : "FAIL", r.id, r.cells, r.maxAbs, r.maxRel,
                r.worstField, r.metrics);
            if (!r.failures.isEmpty()) {
                for (String failure : r.failures.subList(0, Math.min(10, r.failures.size()))) {
                    System.out.println("  " + failure);
                }
            }
        }
        Files.write(out.resolve("parity_results.csv"), summaryRows, StandardCharsets.UTF_8);
        System.out.println();
        System.out.println("PARITY SUMMARY: fixtures=" + configs.size() + " status="
            + (allPass ? "PASS" : "FAIL"));
        if (!allPass) {
            System.exit(1);
        }
    }

    private static final class FixtureResult {
        String id;
        long ticks;
        long steps;
        long cells;
        long metrics;
        double maxAbs;
        double maxRel;
        String worstField;
        boolean pass = true;
        final List<String> failures = new ArrayList<>();
    }

    private static FixtureResult runFixture(Path root, Path configPath, Path goldenDir)
        throws Exception {
        ReferenceConfig config = ReferenceConfig.load(configPath, root);
        FixtureResult result = new FixtureResult();
        result.id = config.experimentId;
        result.ticks = config.totalTicks;

        boolean previousModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = config.modalEnabled;
        try {
            List<StepRecord> referenceRecords = new ArrayList<>();
            ReferenceRunner.Summary reference = ReferenceRunner.run(config,
                "phase2-contract", "phase2-parameters", referenceRecords::add);
            ProductionOracle.Result production = ProductionOracle.run(config);
            result.steps = production.integrationSteps;
            if (reference.integrationSteps != production.integrationSteps) {
                result.pass = false;
                result.failures.add("integration step count reference="
                    + reference.integrationSteps + " production=" + production.integrationSteps);
            }

            List<GoldenRow> rows = new ArrayList<>();
            compareInitial(config, referenceRecords, production, rows, result);
            compareIntegration(config, referenceRecords, production, rows, result);
            compareMetrics(config, referenceRecords, production, rows, result);
            compareFinal(reference, production, rows, result);

            Path golden = goldenDir.resolve(config.experimentId + ".csv");
            List<String> lines = new ArrayList<>();
            lines.add("tick,step,chunk_x,chunk_z,quantity,production,reference,abs_diff,rel_diff,tolerance,status");
            for (GoldenRow row : rows) {
                lines.add(row.toCsv());
            }
            Files.write(golden, lines, StandardCharsets.UTF_8);
            result.cells = rows.stream()
                .mapToLong(row -> row.quantity.startsWith("metric.") ? 0 : 1).sum();
            result.metrics = rows.stream()
                .mapToLong(row -> row.quantity.startsWith("metric.") ? 1 : 0).sum();
        } finally {
            UTDConfig.modalEnabled = previousModal;
        }
        return result;
    }

    private static void compareInitial(ReferenceConfig config, List<StepRecord> reference,
                                       ProductionOracle.Result production, List<GoldenRow> rows,
                                       FixtureResult result) {
        Map<ChunkPos, StepRecord> initialRef = new LinkedHashMap<>();
        for (StepRecord r : reference) {
            if (r.serverTick == 0 && r.integrationStep == 0) {
                initialRef.put(new ChunkPos(r.chunkX, r.chunkZ), r);
            }
        }
        Map<ChunkPos, ProductionOracle.CellState> initialProd = production.statesByTick.get(0L);
        if (initialProd == null) {
            result.pass = false;
            result.failures.add("production oracle missing tick 0");
            return;
        }
        Set<ChunkPos> positions = new LinkedHashSet<>();
        positions.addAll(initialRef.keySet());
        positions.addAll(initialProd.keySet());
        List<ChunkPos> sorted = new ArrayList<>(positions);
        sorted.sort(ORDER);
        for (ChunkPos pos : sorted) {
            StepRecord r = initialRef.get(pos);
            ProductionOracle.CellState p = initialProd.get(pos);
            if (r == null) {
                result.pass = false;
                result.failures.add("initial cell missing in reference: " + pos.x + "," + pos.z);
                continue;
            }
            if (p == null) {
                result.pass = false;
                result.failures.add("initial cell missing in production: " + pos.x + "," + pos.z);
                continue;
            }
            compareCell(0, 0, pos, r, p, rows, result);
        }
    }

    private static void compareIntegration(ReferenceConfig config, List<StepRecord> reference,
                                           ProductionOracle.Result production,
                                           List<GoldenRow> rows, FixtureResult result) {
        Map<Long, Map<ChunkPos, StepRecord>> refByTick = new LinkedHashMap<>();
        for (StepRecord r : reference) {
            // snapshot.mode=both also emits tick-level pre-step rows with the previous
            // integrationStep. Only modulo-integration ticks are post-step observations.
            if (r.integrationStep > 0
                && ReferenceTickLoop.isIntegrationTick(r.serverTick, config.integrationEvery)) {
                refByTick.computeIfAbsent(r.serverTick, k -> new LinkedHashMap<>())
                    .put(new ChunkPos(r.chunkX, r.chunkZ), r);
            }
        }
        for (Map.Entry<Long, Map<ChunkPos, StepRecord>> entry : refByTick.entrySet()) {
            long tick = entry.getKey();
            Map<ChunkPos, ProductionOracle.CellState> prod = production.statesByTick.get(tick);
            if (prod == null) {
                result.pass = false;
                result.failures.add("production oracle missing integration tick " + tick);
                continue;
            }
            Set<ChunkPos> referencePositions = new LinkedHashSet<>(entry.getValue().keySet());
            Set<ChunkPos> productionPositions = new LinkedHashSet<>();
            for (Map.Entry<ChunkPos, ProductionOracle.CellState> p : prod.entrySet()) {
                if (p.getValue().loaded) {
                    productionPositions.add(p.getKey());
                }
            }
            if (!referencePositions.equals(productionPositions)) {
                Set<ChunkPos> missing = new LinkedHashSet<>(productionPositions);
                missing.removeAll(referencePositions);
                Set<ChunkPos> extra = new LinkedHashSet<>(referencePositions);
                extra.removeAll(productionPositions);
                result.pass = false;
                result.failures.add("tick " + tick + " candidate set mismatch missing="
                    + missing + " extra=" + extra);
            }
            List<ChunkPos> sorted = new ArrayList<>(referencePositions);
            sorted.sort(ORDER);
            for (ChunkPos pos : sorted) {
                StepRecord r = entry.getValue().get(pos);
                ProductionOracle.CellState p = prod.get(pos);
                if (p == null) {
                    result.pass = false;
                    result.failures.add("tick " + tick + " production missing " + pos);
                    continue;
                }
                compareCell(tick, r.integrationStep, pos, r, p, rows, result);
            }
        }
    }

    private static void compareFinal(ReferenceRunner.Summary reference,
                                     ProductionOracle.Result production,
                                     List<GoldenRow> rows, FixtureResult result) {
        Map<ChunkPos, ProductionOracle.CellState> last = null;
        long lastTick = 0;
        for (Map.Entry<Long, Map<ChunkPos, ProductionOracle.CellState>> entry
            : production.statesByTick.entrySet()) {
            last = entry.getValue();
            lastTick = entry.getKey();
        }
        if (last == null) {
            result.pass = false;
            result.failures.add("production oracle has no final state");
            return;
        }
        Set<ChunkPos> positions = new LinkedHashSet<>(reference.finalStates.keySet());
        positions.addAll(last.keySet());
        List<ChunkPos> sorted = new ArrayList<>(positions);
        sorted.sort(ORDER);
        for (ChunkPos pos : sorted) {
            var ref = reference.finalStates.get(pos);
            ProductionOracle.CellState prod = last.get(pos);
            if (ref == null || prod == null) {
                result.pass = false;
                result.failures.add("final state presence mismatch at " + pos.x + "," + pos.z
                    + " reference=" + (ref != null) + " production=" + (prod != null));
                continue;
            }
            diff(lastTick, production.integrationSteps, pos, "final.A",
                prod.activation, ref.getActivation(), rows, result);
            diff(lastTick, production.integrationSteps, pos, "final.M",
                prod.memory, ref.getMemory(), rows, result);
            diff(lastTick, production.integrationSteps, pos, "final.D",
                prod.depth, ref.getFieldDepth(), rows, result);
            diff(lastTick, production.integrationSteps, pos, "final.B",
                prod.baseline, ref.getBaseline(), rows, result);
            diff(lastTick, production.integrationSteps, pos, "final.S",
                prod.structuralResistance, ref.getStructuralResistance(), rows, result);
        }
    }

    private static void compareMetrics(ReferenceConfig config, List<StepRecord> reference,
                                       ProductionOracle.Result production,
                                       List<GoldenRow> rows, FixtureResult result) {
        Map<Long, List<StepRecord>> byTick = new LinkedHashMap<>();
        for (StepRecord r : reference) {
            if (r.serverTick == 0 || (r.integrationStep > 0
                && ReferenceTickLoop.isIntegrationTick(r.serverTick, config.integrationEvery))) {
                byTick.computeIfAbsent(r.serverTick, k -> new ArrayList<>()).add(r);
            }
        }
        List<Long> ticks = new ArrayList<>(production.metricsByTick.keySet());
        ticks.sort(Long::compare);
        for (long tick : ticks) {
            if (!byTick.containsKey(tick)) {
                result.pass = false;
                result.failures.add("reference metrics missing tick " + tick);
                continue;
            }
            ProductionOracle.Metrics expected = production.metricsByTick.get(tick);
            if (expected == null) {
                result.pass = false;
                result.failures.add("production metrics missing tick " + tick);
                continue;
            }
            List<StepRecord> loaded = new ArrayList<>();
            for (StepRecord r : byTick.get(tick)) {
                if (r.loaded) {
                    loaded.add(r);
                }
            }
            double sum = 0.0;
            double sumSq = 0.0;
            double max = 0.0;
            double sumDepth = 0.0;
            double maxDepth = 0.0;
            double sumMemory = 0.0;
            double sumActivation = 0.0;
            int active = 0;
            for (StepRecord r : loaded) {
                double t = r.localTension;
                sum += t;
                sumSq += t * t;
                if (t > max) max = t;
                sumDepth += r.depth;
                if (r.depth > maxDepth) maxDepth = r.depth;
                sumMemory += r.memory;
                sumActivation += r.activation;
                if (t > SubstrateState.ACTIVE_TENSION_THRESHOLD) active++;
            }
            int n = loaded.size();
            double mean = n == 0 ? 0.0 : sum / n;
            double variance = n == 0 ? 0.0 : sumSq / n - mean * mean;
            double activeFraction = n == 0 ? 0.0 : (double) active / n;
            double meanDepth = n == 0 ? 0.0 : sumDepth / n;
            double meanMemory = n == 0 ? 0.0 : sumMemory / n;
            double meanActivation = n == 0 ? 0.0 : sumActivation / n;

            compareMetric(tick, "mean", expected.mean, mean, rows, result);
            compareMetric(tick, "max", expected.max, max, rows, result);
            compareMetric(tick, "variance", expected.variance, variance, rows, result);
            compareMetric(tick, "active_fraction", expected.activeFraction, activeFraction,
                rows, result);
            compareMetric(tick, "mean_depth", expected.meanDepth, meanDepth, rows, result);
            compareMetric(tick, "max_depth", expected.maxDepth, maxDepth, rows, result);
            compareMetric(tick, "mean_memory", expected.meanMemory, meanMemory, rows, result);
            compareMetric(tick, "mean_activation", expected.meanActivation, meanActivation,
                rows, result);
        }
    }

    private static void compareCell(long tick, long step, ChunkPos pos, StepRecord r,
                                    ProductionOracle.CellState p, List<GoldenRow> rows,
                                    FixtureResult result) {
        diff(tick, step, pos, "A", p.activation, r.activation, rows, result);
        diff(tick, step, pos, "M", p.memory, r.memory, rows, result);
        diff(tick, step, pos, "D", p.depth, r.depth, rows, result);
        diff(tick, step, pos, "B", p.baseline, r.baseline, rows, result);
        diff(tick, step, pos, "S", p.structuralResistance, r.structuralResistance, rows, result);
        diff(tick, step, pos, "transport", p.transport, d(r.transport), rows, result);
        diff(tick, step, pos, "local_tension", p.localTension, d(r.localTension), rows, result);
        diff(tick, step, pos, "burst_ewma", p.burstEwma, d(r.burstEwma), rows, result);
        diff(tick, step, pos, "memory_timer_s", p.memoryTimerSeconds,
            d(r.memoryTimerSeconds), rows, result);
        diff(tick, step, pos, "stability_timer_s", p.stabilityTimerSeconds,
            d(r.stabilityTimerSeconds), rows, result);
        diff(tick, step, pos, "activation_exposure", p.activationExposure,
            d(r.activationExposure), rows, result);
        diff(tick, step, pos, "flow_exposure", p.flowExposure,
            d(r.flowExposure), rows, result);
        diff(tick, step, pos, "loaded", p.loaded ? 1.0 : 0.0, r.loaded ? 1.0 : 0.0,
            rows, result);
        for (AspectType aspect : AspectType.values()) {
            diff(tick, step, pos, "aspect." + aspect.contractId + ".intensity",
                p.aspectIntensity[aspect.index], r.aspectIntensityChannels[aspect.index],
                rows, result);
            diff(tick, step, pos, "aspect." + aspect.contractId + ".exposure",
                p.aspectExposure[aspect.index], r.aspectExposureChannels[aspect.index],
                rows, result);
        }
    }

    private static void compareMetric(long tick, String name, double production, double reference,
                                      List<GoldenRow> rows, FixtureResult result) {
        diff(tick, 0, null, "metric." + name, production, reference, rows, result);
    }

    private static void diff(long tick, long step, ChunkPos pos, String quantity,
                             double production, double reference, List<GoldenRow> rows,
                             FixtureResult result) {
        double abs = Math.abs(production - reference);
        double scale = Math.max(Math.abs(production), Math.abs(reference));
        double rel = scale == 0.0 ? 0.0 : abs / scale;
        double tolerance = Math.max(ABS_TOL, REL_TOL * scale);
        boolean pass = abs <= tolerance;
        GoldenRow row = new GoldenRow();
        row.tick = tick;
        row.step = step;
        row.x = pos == null ? Integer.MIN_VALUE : pos.x;
        row.z = pos == null ? Integer.MIN_VALUE : pos.z;
        row.quantity = quantity;
        row.production = production;
        row.reference = reference;
        row.absDiff = abs;
        row.relDiff = rel;
        row.tolerance = tolerance;
        row.pass = pass;
        rows.add(row);
        if (abs > result.maxAbs) {
            result.maxAbs = abs;
            result.worstField = quantity;
        }
        if (rel > result.maxRel) {
            result.maxRel = rel;
        }
        if (!pass) {
            result.pass = false;
            if (result.failures.size() < 200) {
                result.failures.add(String.format(Locale.ROOT,
                    "tick=%d step=%d cell=%s,%s %s production=%.17g reference=%.17g abs=%.3e tol=%.3e",
                    tick, step, pos == null ? "metric" : pos.x, pos == null ? "metric" : pos.z,
                    quantity, production, reference, abs, tolerance));
            }
        }
    }

    private static double d(Double value) {
        return value == null ? 0.0 : value;
    }

    private static final class GoldenRow {
        long tick;
        long step;
        int x;
        int z;
        String quantity;
        double production;
        double reference;
        double absDiff;
        double relDiff;
        double tolerance;
        boolean pass;

        String toCsv() {
            return String.format(Locale.ROOT,
                "%d,%d,%s,%s,%s,%.17g,%.17g,%.3e,%.3e,%.3e,%s",
                tick, step, x == Integer.MIN_VALUE ? "" : Integer.toString(x),
                z == Integer.MIN_VALUE ? "" : Integer.toString(z), quantity,
                production, reference, absDiff, relDiff, tolerance, pass ? "PASS" : "FAIL");
        }
    }
}
