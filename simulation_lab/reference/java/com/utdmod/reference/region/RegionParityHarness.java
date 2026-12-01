package com.utdmod.reference.region;

import com.utdmod.core.Region;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.util.SimpleProperties;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Predicate;
import java.util.stream.Stream;

/**
 * Phase 3A region verification: production {@code RegionManager.refresh} versus the independent
 * reference aggregation, plus explicit lifecycle and classification fixtures.
 */
public final class RegionParityHarness {
    private static final double TOLERANCE = 1e-12;

    private RegionParityHarness() {}

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase3/regions");
        Files.createDirectories(out);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing region verification: production source contract changed.");
            System.exit(2);
        }

        Summary summary = run(root, out);
        System.out.printf(java.util.Locale.ROOT,
            "REGION SUMMARY: fixtures=%d refreshes=%d comparisons=%d failures=%d%n",
            summary.fixtures, summary.refreshes, summary.comparisons, summary.failures);
        for (String failure : summary.failedChecks) {
            System.out.println("  FAIL " + failure);
        }
        if (summary.failures > 0) {
            System.exit(1);
        }
    }

    public static final class Summary {
        public int fixtures;
        public int refreshes;
        public long comparisons;
        public int failures;
        public final List<String> failedChecks = new ArrayList<>();
    }

    public static Summary run(Path root, Path outputDir) throws Exception {
        Summary summary = new Summary();
        Path fixtureDir = root.resolve("simulation_lab/reference/fixtures/phase3/regions");
        Files.createDirectories(outputDir);
        List<Path> fixtures = new ArrayList<>();
        try (Stream<Path> stream = Files.list(fixtureDir)) {
            stream.filter(p -> p.toString().endsWith(".properties")).sorted().forEach(fixtures::add);
        }
        StringBuilder summaryCsv = new StringBuilder("fixture,refreshes,comparisons,failures\n");
        for (Path fixture : fixtures) {
            FixtureResult result = runFixture(fixture, outputDir);
            summary.fixtures++;
            summary.refreshes += result.refreshes;
            summary.comparisons += result.comparisons;
            summary.failures += result.failures;
            summary.failedChecks.addAll(result.failedChecks);
            summaryCsv.append(result.name).append(',').append(result.refreshes).append(',')
                .append(result.comparisons).append(',').append(result.failures).append('\n');
        }

        // Direct classification checks cover thresholds that are impossible to reach by
        // repeatedly refreshing a fixture (ANCIENT needs age > 3200).
        ClassificationResult classification = verifyClassification();
        summary.comparisons += classification.comparisons;
        summary.failures += classification.failures;
        summary.failedChecks.addAll(classification.failedChecks);
        summaryCsv.append("state_classification,0,").append(classification.comparisons)
            .append(',').append(classification.failures).append('\n');

        Files.writeString(outputDir.resolve("region_summary.csv"), summaryCsv.toString(),
            StandardCharsets.UTF_8);
        return summary;
    }

    private static final class FixtureResult {
        String name;
        int refreshes;
        long comparisons;
        int failures;
        final List<String> failedChecks = new ArrayList<>();
    }

    private static FixtureResult runFixture(Path fixture, Path outputDir) throws Exception {
        SimpleProperties props = SimpleProperties.load(fixture);
        FixtureResult result = new FixtureResult();
        result.name = props.required("case");

        RegionProductionOracle oracle = RegionProductionOracle.create();
        Map<ChunkPos, double[]> cells = new LinkedHashMap<>();
        Set<ChunkPos> chunkStatesSeeded = new HashSet<>();
        List<Long> refreshes = new ArrayList<>();
        for (String value : props.all("refresh")) {
            refreshes.add(Long.parseLong(value.trim()));
        }
        Collections.sort(refreshes);

        boolean loadedAll = "all".equalsIgnoreCase(props.scalar("loaded", "all"));
        Set<ChunkPos> explicitLoaded = parsePositions(props.scalar("loaded", "all"));
        applyLoaded(oracle, loadedAll, explicitLoaded, cells);

        List<ReferenceRegionModel.RegionView> previous = List.of();
        StringBuilder csv = new StringBuilder(
            "fixture,tick,metric,production,reference,abs_diff,pass\n");

        for (long tick : refreshes) {
            for (String value : props.all("cell." + tick)) {
                double[] v = SimpleProperties.csvDoubles(value, 7, "cell." + tick);
                ChunkPos pos = new ChunkPos((int) v[0], (int) v[1]);
                cells.put(pos, new double[] {v[2], v[3], v[4], v[5], v[6]});
                oracle.seedCell((int) v[0], (int) v[1], v[2], v[3], v[4], v[5], v[6]);
            }
            if (props.has("loaded." + tick)) {
                explicitLoaded = parsePositions(props.scalar("loaded." + tick, "all"));
                loadedAll = "all".equalsIgnoreCase(props.scalar("loaded." + tick, "all"));
            }
            applyLoaded(oracle, loadedAll, explicitLoaded, cells);

            for (String value : props.all("chunkstate." + tick)) {
                String[] p = SimpleProperties.csv(value);
                ChunkPos pos = new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1]));
                oracle.seedChunkState(pos,
                    com.utdmod.tension.ChunkTensionData.ChunkState.valueOf(p[2]));
                chunkStatesSeeded.add(pos);
            }
            for (String value : props.all("storm." + tick)) {
                String[] p = SimpleProperties.csv(value);
                oracle.setStorm(new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1])), true);
            }

            List<ReferenceRegionModel.RegionView> production = oracle.refresh(tick);
            List<ReferenceRegionModel.RegionView> reference =
                ReferenceRegionModel.refresh(oracle.worldView(), previous, tick);
            previous = reference;
            result.refreshes++;

            compareRegionLists(result, csv, result.name, tick, production, reference);
            verifyIds(result, result.name, tick, "production", production);
            verifyIds(result, result.name, tick, "reference", reference);
            verifyExpectation(result, props, result.name, tick, production);
        }

        Files.writeString(outputDir.resolve(result.name + ".csv"), csv.toString(),
            StandardCharsets.UTF_8);
        return result;
    }

    private static void applyLoaded(RegionProductionOracle oracle, boolean loadedAll,
                                    Set<ChunkPos> explicit, Map<ChunkPos, double[]> cells) {
        if (loadedAll) {
            Set<ChunkPos> all = new HashSet<>(cells.keySet());
            // For the unloaded-boundary fixture, the explicit list still applies even when
            // the default is "all". The fixture overrides with loaded.<tick>.
            Set<Long> keys = new java.util.HashSet<>();
            for (ChunkPos pos : all) {
                keys.add(key(pos.x, pos.z));
            }
            oracle.setLoaded(keys);
        } else {
            Set<Long> keys = new java.util.HashSet<>();
            for (ChunkPos pos : explicit) {
                keys.add(key(pos.x, pos.z));
            }
            oracle.setLoaded(keys);
        }
    }

    private static long key(int x, int z) {
        return (((long) x) << 32) ^ (z & 0xffffffffL);
    }

    private static Set<ChunkPos> parsePositions(String value) {
        Set<ChunkPos> out = new TreeSet<>((a, b) -> a.x != b.x
            ? Integer.compare(a.x, b.x) : Integer.compare(a.z, b.z));
        if (value == null || value.isBlank() || "all".equalsIgnoreCase(value)) {
            return out;
        }
        for (String token : value.split(";")) {
            String t = token.trim();
            if (t.isEmpty()) continue;
            String[] p = SimpleProperties.csv(t);
            out.add(new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1])));
        }
        return out;
    }

    private static void compareRegionLists(FixtureResult result, StringBuilder csv,
                                           String fixture, long tick,
                                           List<ReferenceRegionModel.RegionView> production,
                                           List<ReferenceRegionModel.RegionView> reference) {
        Map<String, ReferenceRegionModel.RegionView> prodByKey = new LinkedHashMap<>();
        for (ReferenceRegionModel.RegionView r : production) prodByKey.put(r.key(), r);
        Map<String, ReferenceRegionModel.RegionView> refByKey = new LinkedHashMap<>();
        for (ReferenceRegionModel.RegionView r : reference) refByKey.put(r.key(), r);

        compare(result, csv, fixture, tick, "region_count",
            production.size(), reference.size(), 0.0);
        if (!prodByKey.keySet().equals(refByKey.keySet())) {
            fail(result, "region chunk-set mismatch at tick " + tick
                + " production=" + prodByKey.keySet() + " reference=" + refByKey.keySet());
            return;
        }
        for (Map.Entry<String, ReferenceRegionModel.RegionView> e : prodByKey.entrySet()) {
            ReferenceRegionModel.RegionView p = e.getValue();
            ReferenceRegionModel.RegionView r = refByKey.get(e.getKey());
            String prefix = "[" + p.key() + "]";
            compare(result, csv, fixture, tick, prefix + "size", p.chunkCount, r.chunkCount, 0.0);
            compare(result, csv, fixture, tick, prefix + "mean_tension", p.meanTension, r.meanTension, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "max_tension", p.maxTension, r.maxTension, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "variance", p.varianceTension, r.varianceTension, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "active_fraction", p.activeFraction, r.activeFraction, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "mean_depth", p.meanDepth, r.meanDepth, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "mean_memory", p.meanMemory, r.meanMemory, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "mean_activation", p.meanActivation, r.meanActivation, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "max_activation", p.maxActivation, r.maxActivation, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "fractured", p.fracturedChunks, r.fracturedChunks, 0.0);
            compare(result, csv, fixture, tick, prefix + "decoupled", p.decoupledChunks, r.decoupledChunks, 0.0);
            compare(result, csv, fixture, tick, prefix + "storm", p.stormChunks, r.stormChunks, 0.0);
            compare(result, csv, fixture, tick, prefix + "centroid_x", p.centroidX, r.centroidX, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "centroid_z", p.centroidZ, r.centroidZ, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "age", p.age, r.age, 0.0);
            compare(result, csv, fixture, tick, prefix + "maturity", p.maturity, r.maturity, TOLERANCE);
            compare(result, csv, fixture, tick, prefix + "potential", p.potential, r.potential, TOLERANCE);
            boolean stateEqual = p.state.equals(r.state);
            csv.append(fixture).append(',').append(tick).append(',').append(prefix)
                .append("state,").append(p.state).append(',').append(r.state).append(",,")
                .append(stateEqual).append('\n');
            result.comparisons++;
            if (!stateEqual) {
                fail(result, "region state mismatch at tick " + tick
                    + " production=" + p.state + " reference=" + r.state);
            }
        }
    }

    private static void compare(FixtureResult result, StringBuilder csv, String fixture, long tick,
                                String metric, double production, double reference, double tolerance) {
        double diff = Math.abs(production - reference);
        boolean pass = diff <= tolerance;
        csv.append(fixture).append(',').append(tick).append(',').append(metric).append(',')
            .append(production).append(',').append(reference).append(',')
            .append(diff).append(',').append(pass).append('\n');
        result.comparisons++;
        if (!pass) {
            fail(result, metric + " at tick " + tick + ": production=" + production
                + " reference=" + reference + " diff=" + diff + " tol=" + tolerance);
        }
    }

    private static void compare(FixtureResult result, StringBuilder csv, String fixture, long tick,
                                String metric, int production, int reference, double tolerance) {
        compare(result, csv, fixture, tick, metric, (double) production, (double) reference, tolerance);
    }

    private static void verifyIds(FixtureResult result, String fixture, long tick,
                                  String source, List<ReferenceRegionModel.RegionView> regions) {
        Set<Integer> ids = new TreeSet<>();
        for (ReferenceRegionModel.RegionView region : regions) {
            if (!ids.add(region.id)) {
                fail(result, fixture + " duplicate " + source + " region id " + region.id
                    + " at tick " + tick);
            }
        }
        for (int expected = 1; expected <= regions.size(); expected++) {
            if (!ids.contains(expected)) {
                fail(result, fixture + " " + source + " region ids are not 1..N at tick "
                    + tick + ": " + ids);
                return;
            }
        }
    }

    private static void verifyExpectation(FixtureResult result, SimpleProperties props,
                                          String fixture, long tick,
                                          List<ReferenceRegionModel.RegionView> regions) {
        String expected = props.scalar("expect." + tick, null);
        if (expected == null) {
            return;
        }
        Map<String, String> tokens = new LinkedHashMap<>();
        for (String token : expected.split(";")) {
            String t = token.trim();
            if (t.isEmpty()) continue;
            int eq = t.indexOf('=');
            tokens.put(t.substring(0, eq), t.substring(eq + 1));
        }
        if (tokens.containsKey("regions")) {
            int want = Integer.parseInt(tokens.get("regions"));
            if (regions.size() != want) {
                fail(result, fixture + " tick " + tick + " expected " + want
                    + " regions, got " + regions.size());
            }
        }
        if (tokens.containsKey("sizes")) {
            List<Integer> want = ints(tokens.get("sizes"));
            List<Integer> got = new ArrayList<>();
            for (ReferenceRegionModel.RegionView r : regions) got.add(r.chunkCount);
            Collections.sort(got);
            if (!got.equals(want)) {
                fail(result, fixture + " tick " + tick + " expected sizes " + want + ", got " + got);
            }
        }
        if (tokens.containsKey("ages")) {
            List<Integer> want = ints(tokens.get("ages"));
            List<Integer> got = new ArrayList<>();
            for (ReferenceRegionModel.RegionView r : regions) got.add(r.age);
            Collections.sort(got);
            if (!got.equals(want)) {
                fail(result, fixture + " tick " + tick + " expected ages " + want + ", got " + got);
            }
        }
        if (tokens.containsKey("states")) {
            List<String> want = new ArrayList<>(List.of(tokens.get("states").split(",")));
            List<String> got = new ArrayList<>();
            for (ReferenceRegionModel.RegionView r : regions) got.add(r.state);
            Collections.sort(want);
            Collections.sort(got);
            if (!got.equals(want)) {
                fail(result, fixture + " tick " + tick + " expected states " + want + ", got " + got);
            }
        }
    }

    private static List<Integer> ints(String value) {
        List<Integer> out = new ArrayList<>();
        if (value == null || value.isBlank()) return out;
        for (String s : value.split(",")) {
            out.add(Integer.parseInt(s.trim()));
        }
        Collections.sort(out);
        return out;
    }

    private static void fail(FixtureResult result, String message) {
        result.failures++;
        result.failedChecks.add(message);
    }

    private static final class ClassificationResult {
        long comparisons;
        int failures;
        final List<String> failedChecks = new ArrayList<>();
    }

    private static ClassificationResult verifyClassification() {
        ClassificationResult result = new ClassificationResult();
        checkClass(result, "DORMANT", 0.10, 1, 0, 0.0, 1);
        checkClass(result, "GROWING", 0.10, 1, 0, 0.40, 1);
        checkClass(result, "STRAINED", 0.36, 1, 0, 0.0, 1);
        checkClass(result, "STRAINED", 0.10, 1, 0, 0.0, 901);
        checkClass(result, "FRACTURED", 0.65, 8, 1, 0.0, 1);
        checkClass(result, "ANCIENT", 0.10, 1, 0, 2.30, 3201);
        return result;
    }

    private static void checkClass(ClassificationResult result, String expected,
                                   double mean, int chunkCount, int fractured,
                                   double maturity, int age) {
        Set<ChunkPos> chunks = new HashSet<>();
        for (int i = 0; i < chunkCount; i++) {
            chunks.add(new ChunkPos(i, 0));
        }
        Region region = new Region(1, World.OVERWORLD, chunks,
            mean, mean, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0,
            fractured, 0, 0,
            0.0, 0.0, age, age, maturity);
        String production = region.getState().name();
        String reference = ReferenceRegionModel.classify(
            mean, chunkCount, fractured, region.getMaturity(), age);
        result.comparisons++;
        if (!expected.equals(production) || !expected.equals(reference)) {
            result.failures++;
            result.failedChecks.add("classification expected " + expected
                + " production=" + production + " reference=" + reference);
        }
    }
}
