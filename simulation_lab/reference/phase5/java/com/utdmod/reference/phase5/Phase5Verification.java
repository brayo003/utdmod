package com.utdmod.reference.phase5;

import com.utdmod.config.UTDConfig;
import com.utdmod.reference.Hashing;
import com.utdmod.reference.ParameterSnapshot;
import com.utdmod.reference.ProductionOracle;
import com.utdmod.reference.ReferenceConfig;
import com.utdmod.reference.ReferenceRunner;
import com.utdmod.reference.StepRecord;
import com.utdmod.reference.StepCsvWriter;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.experiment.ExperimentClass;
import com.utdmod.reference.experiment.ParameterOverrideSession;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ParameterSet;

import net.minecraft.util.math.ChunkPos;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Stream;

/**
 * Phase 5 independent architecture verification.
 *
 * <p>Runs the reference orchestration and the production oracle over the same Phase 5
 * fixtures and compares every observable field at production tolerance. It also exercises
 * parameter-override isolation, measurement serialization and determinism. It never
 * modifies production code or Phase 4 artifacts.
 */
public final class Phase5Verification {
    public static final String RUNNER_VERSION = "phase5-verify-v1";
    private static final double ABS_TOL = 1e-12;
    private static final double REL_TOL = 1e-12;

    private Phase5Verification() {}

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/phase5/fixtures");
        for (int i = 0; i < args.length; i++) {
            if ("--out".equals(args[i])) {
                out = root.resolve(args[++i]).normalize();
            } else {
                throw new IllegalArgumentException("unknown argument: " + args[i]);
            }
        }
        Files.createDirectories(out);
        Path configDir = out.resolve("configs");
        Path resultDir = out.resolve("results");
        Files.createDirectories(resultDir);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            throw new IllegalStateException("production source contract changed");
        }

        List<Path> configs = new ArrayList<>();
        try (Stream<Path> stream = Files.list(configDir)) {
            stream.filter(p -> p.toString().endsWith(".properties")).sorted().forEach(configs::add);
        }

        List<String> rows = new ArrayList<>();
        rows.add("fixture,ticks,steps,cell_values,metric_values,unloaded_only,max_abs_diff,max_rel_diff,"
            + "step_match,candidate_match,status,detail");
        boolean all = true;
        for (Path configPath : configs) {
            Row row = verifyFixture(root, configPath);
            all &= row.pass;
            rows.add(String.format(Locale.ROOT,
                "%s,%d,%d,%d,%d,%d,%.17g,%.17g,%s,%s,%s,%s",
                row.id, row.ticks, row.steps, row.cells, row.metrics, row.unloadedOnly,
                row.maxAbs, row.maxRel, row.stepMatch, row.candidateMatch,
                row.pass ? "PASS" : "FAIL", row.detail.replace(',', ';')));
            System.out.printf(Locale.ROOT, "%s %s cells=%d metrics=%d maxAbs=%.3e maxRel=%.3e%n",
                row.pass ? "PASS" : "FAIL", row.id, row.cells, row.metrics, row.maxAbs, row.maxRel);
            if (!row.pass) {
                System.out.println("  " + row.detail);
            }
        }
        Files.write(resultDir.resolve("parity.csv"), rows, StandardCharsets.UTF_8);

        // ---- Parameter override isolation -------------------------------------
        List<String> isolation = new ArrayList<>();
        isolation.add("check,status,detail");
        String baselineHash = ParameterSnapshot.hash(ParameterSet.runtime());
        boolean okClose = true;
        String detailClose = "";
        try (ParameterOverrideSession session = ParameterOverrideSession.open(
                ExperimentClass.CLASS_B, Map.of("sBuildGain", "0.003"))) {
            String activeHash = ParameterSnapshot.hash(session.active());
            if (activeHash.equals(baselineHash)) {
                okClose = false;
                detailClose = "override did not change hash";
            }
        }
        String afterHash = ParameterSnapshot.hash(ParameterSet.runtime());
        boolean restored = afterHash.equals(baselineHash);
        isolation.add("override_session_restores_runtime," + (restored ? "PASS" : "FAIL") + ","
            + afterHash + (restored ? "" : " expected " + baselineHash));
        all &= restored;

        boolean classARejected = false;
        try {
            ParameterOverrideSession.open(ExperimentClass.CLASS_A, Map.of("sBuildGain", "0.003"));
        } catch (IllegalArgumentException expected) {
            classARejected = true;
        }
        isolation.add("class_a_override_rejected," + (classARejected ? "PASS" : "FAIL") + ",");
        all &= classARejected;

        boolean unknownRejected = false;
        try {
            ParameterOverrideSession.open(ExperimentClass.CLASS_B, Map.of("noSuchField", "1"));
        } catch (IllegalArgumentException expected) {
            unknownRejected = true;
        }
        isolation.add("unknown_override_rejected," + (unknownRejected ? "PASS" : "FAIL") + ",");
        all &= unknownRejected;
        Files.write(resultDir.resolve("state_isolation.csv"), isolation, StandardCharsets.UTF_8);

        // ---- Measurement serialization ---------------------------------------
        Path measure = resultDir.resolve("measurement_roundtrip.csv");
        List<StepRecord> recs = new ArrayList<>();
        Path single = configs.stream()
            .filter(p -> p.getFileName().toString().startsWith("V02_"))
            .findFirst().orElse(configs.get(0)).toAbsolutePath().normalize();
        ReferenceConfig mcfg = ReferenceConfig.load(single, root);
        ReferenceRunner.run(mcfg, "measure", "measure", recs::add);
        try (StepCsvWriter writer = new StepCsvWriter(measure)) {
            for (StepRecord r : recs) {
                writer.accept(r);
            }
        }
        List<String> mrows = new ArrayList<>();
        mrows.add("check,status,detail");
        List<String> lines = Files.readAllLines(measure);
        String header = lines.get(0);
        int idxPre = header.indexOf("derivatives_pre_step");
        boolean hasEmpty = lines.stream().skip(1).anyMatch(l -> l.contains(",,"));
        mrows.add("csv_contains_empty_for_unavailable," + (hasEmpty ? "PASS" : "FAIL") + ",");
        all &= hasEmpty;
        long parsedCount = lines.size() - 1;
        mrows.add("record_count_matches," + (parsedCount == recs.size() ? "PASS" : "FAIL") + ","
            + parsedCount + "/" + recs.size());
        all &= parsedCount == recs.size();
        Files.write(resultDir.resolve("measurement_checks.csv"), mrows, StandardCharsets.UTF_8);

        // ---- Determinism ------------------------------------------------------
        Path detDir = resultDir.resolve("determinism");
        Files.createDirectories(detDir);
        String h1 = runAndHash(root, single, detDir.resolve("run1.csv"));
        String h2 = runAndHash(root, single, detDir.resolve("run2.csv"));
        List<String> drows = new ArrayList<>();
        drows.add("check,status,detail");
        drows.add("trajectory_byte_identical," + (h1.equals(h2) ? "PASS" : "FAIL") + "," + h1 + "/" + h2);
        all &= h1.equals(h2);
        Files.write(resultDir.resolve("determinism.csv"), drows, StandardCharsets.UTF_8);

        // ---- Insertion-order invariance --------------------------------------
        Path v6a = configDir.resolve("V06a_insertion_order.properties");
        Path v6b = configDir.resolve("V06b_insertion_order.properties");
        List<String> orows = new ArrayList<>();
        orows.add("check,status,detail");
        if (Files.isRegularFile(v6a) && Files.isRegularFile(v6b)) {
            List<StepRecord> ra = new ArrayList<>();
            List<StepRecord> rb = new ArrayList<>();
            ReferenceRunner.run(ReferenceConfig.load(v6a, root), "ord", "ord", ra::add);
            ReferenceRunner.run(ReferenceConfig.load(v6b, root), "ord", "ord", rb::add);
            double maxDiff = 0.0;
            boolean sameShape = ra.size() == rb.size();
            if (sameShape) {
                for (int i = 0; i < ra.size(); i++) {
                    StepRecord x = ra.get(i);
                    StepRecord y = rb.get(i);
                    maxDiff = Math.max(maxDiff, Math.abs(x.activation - y.activation));
                    maxDiff = Math.max(maxDiff, Math.abs(x.memory - y.memory));
                    maxDiff = Math.max(maxDiff, Math.abs(x.depth - y.depth));
                    maxDiff = Math.max(maxDiff, Math.abs(x.baseline - y.baseline));
                    maxDiff = Math.max(maxDiff, Math.abs(x.structuralResistance - y.structuralResistance));
                }
            }
            boolean ok = sameShape && maxDiff == 0.0;
            orows.add("insertion_order_state_invariant," + (ok ? "PASS" : "FAIL") + ",maxDiff="
                + maxDiff + " records=" + ra.size() + "/" + rb.size());
            all &= ok;
        } else {
            orows.add("insertion_order_state_invariant,NOT_TESTED,missing fixture");
        }
        Files.write(resultDir.resolve("order_invariance.csv"), orows, StandardCharsets.UTF_8);

        System.out.println("PHASE5 VERIFY SUMMARY: fixtures=" + configs.size()
            + " status=" + (all ? "PASS" : "FAIL"));
        if (!all) {
            System.exit(1);
        }
    }

    private static String runAndHash(Path root, Path configPath, Path out) throws Exception {
        ReferenceConfig cfg = ReferenceConfig.load(configPath, root);
        List<StepRecord> recs = new ArrayList<>();
        ReferenceRunner.run(cfg, "det", "det", recs::add);
        try (StepCsvWriter writer = new StepCsvWriter(out)) {
            for (StepRecord r : recs) {
                writer.accept(r);
            }
        }
        return Hashing.sha256(out);
    }

    private static final class Row {
        String id;
        long ticks;
        long steps;
        long cells;
        long metrics;
        double maxAbs;
        double maxRel = 0.0;
        boolean stepMatch;
        boolean candidateMatch = true;
        boolean pass = true;
        long unloadedOnly = 0;
        String detail = "";
    }

    private static Row verifyFixture(Path root, Path configPath) throws Exception {
        ReferenceConfig config = ReferenceConfig.load(configPath, root);
        Row row = new Row();
        row.id = config.experimentId;
        row.ticks = config.totalTicks;

        boolean previousModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = config.modalEnabled;
        try {
            List<StepRecord> refs = new ArrayList<>();
            ReferenceRunner.Summary ref = ReferenceRunner.run(config, "verify", "verify", refs::add);
            ProductionOracle.Result prod = ProductionOracle.run(config);
            row.steps = prod.integrationSteps;
            row.stepMatch = ref.integrationSteps == prod.integrationSteps;
            if (!row.stepMatch) {
                row.pass = false;
                row.detail += "step mismatch ref=" + ref.integrationSteps
                    + " prod=" + prod.integrationSteps + ";";
            }

            Map<Long, List<StepRecord>> byTick = new LinkedHashMap<>();
            for (StepRecord r : refs) {
                byTick.computeIfAbsent(r.serverTick, k -> new ArrayList<>()).add(r);
            }

            for (Map.Entry<Long, Map<ChunkPos, ProductionOracle.CellState>> e
                    : prod.statesByTick.entrySet()) {
                long tick = e.getKey();
                List<StepRecord> rr = byTick.get(tick);
                if (rr == null) {
                    // The production capture includes persisted but un-integrated states.
                    // An empty tick with no reference records is a valid empty world, and a
                    // tick whose only states are unloaded non-candidates is accounted for in
                    // the final-state comparison below.
                    if (e.getValue().isEmpty()) {
                        continue;
                    }
                    boolean onlyUnloaded = e.getValue().values().stream().noneMatch(c -> c.loaded);
                    if (onlyUnloaded) {
                        row.unloadedOnly += e.getValue().size();
                        continue;
                    }
                    row.pass = false;
                    row.detail += "missing reference tick " + tick + ";";
                    continue;
                }
                Map<ChunkPos, StepRecord> byPos = new LinkedHashMap<>();
                for (StepRecord r : rr) {
                    byPos.put(new ChunkPos(r.chunkX, r.chunkZ), r);
                }
                Integer candidates = prod.candidateCountByTick.get(tick);
                if (candidates != null) {
                    long refLoaded = rr.stream().filter(x -> x.loaded).count();
                    if (refLoaded != candidates) {
                        row.candidateMatch = false;
                        row.pass = false;
                        row.detail += "candidate count t=" + tick + " ref=" + refLoaded
                            + " prod=" + candidates + ";";
                    }
                }
                Set<ChunkPos> positions = new LinkedHashSet<>(e.getValue().keySet());
                positions.addAll(byPos.keySet());
                for (ChunkPos pos : positions) {
                    ProductionOracle.CellState p = e.getValue().get(pos);
                    StepRecord r = byPos.get(pos);
                    if (p == null || r == null) {
                        // Unloaded, persisted states are not integration candidates and have
                        // no per-step reference record by construction. They are compared
                        // through the final-state union check instead.
                        if (p != null && !p.loaded) {
                            row.unloadedOnly++;
                            continue;
                        }
                        row.pass = false;
                        row.detail += "presence mismatch t=" + tick + " " + pos.x + "," + pos.z + ";";
                        continue;
                    }
                    compare(row, tick, pos, "A", p.activation, r.activation);
                    compare(row, tick, pos, "M", p.memory, r.memory);
                    compare(row, tick, pos, "D", p.depth, r.depth);
                    compare(row, tick, pos, "B", p.baseline, r.baseline);
                    compare(row, tick, pos, "S", p.structuralResistance, r.structuralResistance);
                    compare(row, tick, pos, "transport", p.transport, d(r.transport));
                    compare(row, tick, pos, "local_tension", p.localTension, d(r.localTension));
                    compare(row, tick, pos, "burst_ewma", p.burstEwma, d(r.burstEwma));
                    compare(row, tick, pos, "memory_timer", p.memoryTimerSeconds,
                        d(r.memoryTimerSeconds));
                    compare(row, tick, pos, "stability_timer", p.stabilityTimerSeconds,
                        d(r.stabilityTimerSeconds));
                    compare(row, tick, pos, "activation_exposure", p.activationExposure,
                        d(r.activationExposure));
                    compare(row, tick, pos, "flow_exposure", p.flowExposure, d(r.flowExposure));
                    compare(row, tick, pos, "loaded", p.loaded ? 1.0 : 0.0,
                        r.loaded ? 1.0 : 0.0);
                    for (AspectType a : AspectType.values()) {
                        compare(row, tick, pos, "aspect." + a.contractId + ".intensity",
                            p.aspectIntensity[a.index], r.aspectIntensityChannels[a.index]);
                        compare(row, tick, pos, "aspect." + a.contractId + ".exposure",
                            p.aspectExposure[a.index], r.aspectExposureChannels[a.index]);
                    }
                    row.cells++;
                }
                ProductionOracle.Metrics m = prod.metricsByTick.get(tick);
                if (m != null) {
                    List<StepRecord> loaded = new ArrayList<>();
                    for (StepRecord r : rr) {
                        if (r.loaded) loaded.add(r);
                    }
                    int n = loaded.size();
                    double sum = 0, sumSq = 0, max = 0, sumD = 0, maxD = 0, sumM = 0, sumA = 0;
                    int active = 0;
                    for (StepRecord r : loaded) {
                        double t = r.localTension;
                        sum += t;
                        sumSq += t * t;
                        max = Math.max(max, t);
                        sumD += r.depth;
                        maxD = Math.max(maxD, r.depth);
                        sumM += r.memory;
                        sumA += r.activation;
                        if (t > com.utdmod.tension.SubstrateState.ACTIVE_TENSION_THRESHOLD) active++;
                    }
                    double mean = n == 0 ? 0 : sum / n;
                    compareMetric(row, tick, "mean", m.mean, mean);
                    compareMetric(row, tick, "max", m.max, max);
                    compareMetric(row, tick, "variance", m.variance,
                        n == 0 ? 0 : sumSq / n - mean * mean);
                    compareMetric(row, tick, "active_fraction", m.activeFraction,
                        n == 0 ? 0 : (double) active / n);
                    compareMetric(row, tick, "mean_depth", m.meanDepth, n == 0 ? 0 : sumD / n);
                    compareMetric(row, tick, "max_depth", m.maxDepth, maxD);
                    compareMetric(row, tick, "mean_memory", m.meanMemory, n == 0 ? 0 : sumM / n);
                    compareMetric(row, tick, "mean_activation", m.meanActivation,
                        n == 0 ? 0 : sumA / n);
                }
            }

            // Final-state union comparison: this is the authoritative parity check for
            // persisted-but-unloaded states and out-of-grid forestry halo states, which are
            // not integration candidates and therefore have no per-step reference record.
            Map<ChunkPos, ProductionOracle.CellState> finalProd = null;
            for (Map.Entry<Long, Map<ChunkPos, ProductionOracle.CellState>> e
                    : prod.statesByTick.entrySet()) {
                finalProd = e.getValue();
            }
            if (finalProd == null) {
                finalProd = Map.of();
            }
            Set<ChunkPos> finalPositions = new LinkedHashSet<>(ref.finalStates.keySet());
            finalPositions.addAll(finalProd.keySet());
            for (ChunkPos pos : finalPositions) {
                var r = ref.finalStates.get(pos);
                ProductionOracle.CellState p = finalProd.get(pos);
                if (r == null || p == null) {
                    row.pass = false;
                    row.detail += "final presence mismatch " + pos.x + "," + pos.z + ";";
                    continue;
                }
                compare(row, config.totalTicks, pos, "final.A", p.activation, r.getActivation());
                compare(row, config.totalTicks, pos, "final.M", p.memory, r.getMemory());
                compare(row, config.totalTicks, pos, "final.D", p.depth, r.getFieldDepth());
                compare(row, config.totalTicks, pos, "final.B", p.baseline, r.getBaseline());
                compare(row, config.totalTicks, pos, "final.S", p.structuralResistance,
                    r.getStructuralResistance());
                compare(row, config.totalTicks, pos, "final.transport", p.transport,
                    r.getTransport());
                compare(row, config.totalTicks, pos, "final.burst_ewma", p.burstEwma,
                    r.getBurstEwma());
                compare(row, config.totalTicks, pos, "final.memory_timer", p.memoryTimerSeconds,
                    r.getMemoryTimerSeconds());
                compare(row, config.totalTicks, pos, "final.stability_timer",
                    p.stabilityTimerSeconds, r.getStabilityTimerSeconds());
                compare(row, config.totalTicks, pos, "final.activation_exposure",
                    p.activationExposure, r.getActivationExposure());
                compare(row, config.totalTicks, pos, "final.flow_exposure", p.flowExposure,
                    r.getFlowExposure());
                row.cells++;
            }
        } finally {
            UTDConfig.modalEnabled = previousModal;
        }
        return row;
    }

    private static void compareMetric(Row row, long tick, String name, double a, double b) {
        compare(row, tick, null, "metric." + name, a, b);
        row.metrics++;
    }

    private static void compare(Row row, long tick, ChunkPos pos, String field, double a, double b) {
        if (Double.isNaN(a) != Double.isNaN(b)) {
            row.pass = false;
            if (row.detail.length() < 400) {
                row.detail += field + " t=" + tick + " NaN mismatch;";
            }
            return;
        }
        if (Double.isNaN(a)) {
            return;
        }
        double abs = Math.abs(a - b);
        double scale = Math.max(Math.abs(a), Math.abs(b));
        double rel = scale == 0 ? 0 : abs / scale;
        double tol = Math.max(ABS_TOL, REL_TOL * scale);
        if (abs > tol) {
            row.pass = false;
            if (row.detail.length() < 400) {
                row.detail += String.format(Locale.ROOT,
                    "%s t=%d %s a=%.17g b=%.17g;", field, tick,
                    pos == null ? "metric" : pos.x + "," + pos.z, a, b);
            }
        }
        if (abs > row.maxAbs) {
            row.maxAbs = abs;
        }
        if (rel > row.maxRel) {
            row.maxRel = rel;
        }
    }

    private static double d(Double v) {
        return v == null ? Double.NaN : v;
    }
}
