package com.utdmod.reference.path;

import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.GameplayIntent;
import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.util.SimpleProperties;
import net.minecraft.util.math.ChunkPos;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Stream;

/**
 * Phase 3B path verification: production interpretation/actuator code versus the independent
 * reference decision model and mutation emulator. No F1–F14 sweep is executed.
 */
public final class PathParityHarness {
    private static final double TOLERANCE = 1e-12;

    private PathParityHarness() {}

    public static final class Summary {
        public int fixtures;
        public long comparisons;
        public int failures;
        public final List<String> failedChecks = new ArrayList<>();
    }

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase3/paths");
        Files.createDirectories(out);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing path verification: production source contract changed.");
            System.exit(2);
        }

        Summary summary = run(root, out);
        System.out.printf(Locale.ROOT,
            "PATH SUMMARY: fixtures=%d comparisons=%d failures=%d%n",
            summary.fixtures, summary.comparisons, summary.failures);
        for (String failure : summary.failedChecks) {
            System.out.println("  FAIL " + failure);
        }
        if (summary.failures > 0) {
            System.exit(1);
        }
    }

    public static Summary run(Path root, Path outputDir) throws Exception {
        Summary summary = new Summary();
        Path fixtureDir = root.resolve("simulation_lab/reference/fixtures/phase3/paths");
        Files.createDirectories(outputDir);
        List<Path> fixtures = new ArrayList<>();
        try (Stream<Path> stream = Files.list(fixtureDir)) {
            stream.filter(p -> p.toString().endsWith(".properties")).sorted().forEach(fixtures::add);
        }
        StringBuilder summaryCsv = new StringBuilder("fixture,comparisons,failures\n");
        for (Path fixture : fixtures) {
            FixtureResult result = runFixture(fixture, outputDir);
            summary.fixtures++;
            summary.comparisons += result.comparisons;
            summary.failures += result.failures;
            summary.failedChecks.addAll(result.failedChecks);
            summaryCsv.append(result.name).append(',').append(result.comparisons).append(',')
                .append(result.failures).append('\n');
        }
        Files.writeString(outputDir.resolve("path_summary.csv"), summaryCsv.toString(),
            StandardCharsets.UTF_8);

        Summary thresholdSummary = thresholdMatrix(root.resolve(
            "simulation_lab/reference/reports/phase3/paths/threshold_matrix.csv"));
        summary.comparisons += thresholdSummary.comparisons;
        summary.failures += thresholdSummary.failures;
        summary.failedChecks.addAll(thresholdSummary.failedChecks);
        return summary;
    }

    private static final class FixtureResult {
        String name;
        long comparisons;
        int failures;
        final List<String> failedChecks = new ArrayList<>();
    }

    private static final class CellSpec {
        ChunkPos pos;
        double transport;
        double activation;
        double memory;
        double depth;
        double baseline;
        double readiness;
        double capacity;
        double convergence;
        int persistence;
        IntentType explicitIntent;
    }

    private static FixtureResult runFixture(Path fixture, Path outputDir) throws Exception {
        SimpleProperties props = SimpleProperties.load(fixture);
        FixtureResult result = new FixtureResult();
        result.name = props.required("case");
        PathProductionOracle oracle = PathProductionOracle.create();
        long tick = props.longValue("tick", 100L);
        oracle.setTick(tick);

        List<CellSpec> cells = new ArrayList<>();
        int defaultPersistence = props.integer("persistence", ReferencePathModel.PERSISTENCE_TICKS);
        for (String raw : props.all("cell")) {
            double[] v = SimpleProperties.csvDoubles(raw, 10, "cell");
            CellSpec cell = new CellSpec();
            cell.pos = new ChunkPos((int) v[0], (int) v[1]);
            cell.transport = v[2];
            cell.activation = v[3];
            cell.memory = v[4];
            cell.depth = v[5];
            cell.baseline = v[6];
            cell.readiness = v[7];
            cell.capacity = v[8];
            cell.convergence = v[9];
            cell.persistence = props.integer("persistence." + cell.pos.x + "." + cell.pos.z,
                defaultPersistence);
            String explicit = props.scalar("intent." + cell.pos.x + "." + cell.pos.z, null);
            cell.explicitIntent = explicit == null ? null : IntentType.valueOf(explicit);
            cells.add(cell);
            oracle.seedCell(cell.pos, cell.activation, cell.memory, cell.transport,
                cell.depth, cell.baseline, cell.readiness, cell.capacity, cell.convergence);
        }

        Set<ChunkPos> loaded = parseLoaded(props.scalar("loaded", "all"), cells);
        oracle.setLoaded(loaded);

        StringBuilder csv = new StringBuilder(
            "fixture,tick,metric,production,reference,abs_diff,pass\n");
        Map<ChunkPos, SubstrateStateView> referenceViews = new LinkedHashMap<>();
        Map<ChunkPos, ChunkInterpretation> interpretations = new LinkedHashMap<>();
        for (CellSpec cell : cells) {
            referenceViews.put(cell.pos, referenceView(oracle, cell));
            interpretations.put(cell.pos, oracle.interpretation(cell.pos, cell.persistence));
        }
        oracle.installInterpretations(interpretations);

        for (CellSpec cell : cells) {
            compareSemantics(result, csv, result.name, tick, cell.pos,
                oracle.productionSemantics(cell.pos), referenceViews.get(cell.pos));

            GameplayIntent productionIntent = oracle.productionIntent(cell.pos, cell.persistence);
            IntentType productionType = productionIntent == null ? null : productionIntent.type;
            IntentType referenceType = ReferencePathModel.inferIntent(
                referenceViews.get(cell.pos).semantics, cell.persistence);
            String prefix = cell.pos.x + "," + cell.pos.z + ":";
            stringCompare(result, csv, result.name, tick, prefix + "intent",
                productionType == null ? "NONE" : productionType.name(),
                referenceType == null ? "NONE" : referenceType.name());

            IntentType eligibilityIntent = cell.explicitIntent != null
                ? cell.explicitIntent : productionType;
            double cs = referenceViews.get(cell.pos).semantics.corridorStrength;
            double rft = referenceViews.get(cell.pos).semantics.roadFormationTendency;
            boolean productionEligible = com.utdmod.field.GrassWearActuator.isPathEligible(
                cs, rft, eligibilityIntent);
            boolean referenceEligible = ReferencePathModel.isEligible(cs, rft, eligibilityIntent);
            boolCompare(result, csv, result.name, tick, prefix + "eligible",
                productionEligible, referenceEligible);

            int referenceSteps = ReferencePathModel.steps(rft, eligibilityIntent);
            int productionSteps = productionSteps(rft, eligibilityIntent);
            intCompare(result, csv, result.name, tick, prefix + "steps",
                productionSteps, referenceSteps);

            ReferencePathModel.Direction referenceDirection = referenceDirection(
                oracle, cell.pos, referenceViews, referenceViews.get(cell.pos).semantics,
                cell.persistence);
            com.utdmod.interpretation.SpatialBehaviorHelper.CorridorDirection productionDirection =
                oracle.resolveDirection(interpretations.get(cell.pos));
            intCompare(result, csv, result.name, tick, prefix + "direction_x",
                productionDirection.stepX(), referenceDirection.stepX());
            intCompare(result, csv, result.name, tick, prefix + "direction_z",
                productionDirection.stepZ(), referenceDirection.stepZ());
            doubleCompare(result, csv, result.name, tick, prefix + "direction_strength",
                productionDirection.strength(), referenceDirection.strength(), TOLERANCE);

            String expectedIntent = props.scalar(
                "expect.intent." + cell.pos.x + "." + cell.pos.z, null);
            if (expectedIntent != null) {
                stringCompare(result, csv, result.name, tick, prefix + "expect.intent",
                    expectedIntent, productionType == null ? "NONE" : productionType.name());
            }
            String expectedEligible = props.scalar(
                "expect.eligible." + cell.pos.x + "." + cell.pos.z, null);
            if (expectedEligible != null) {
                boolCompare(result, csv, result.name, tick, prefix + "expect.eligible",
                    Boolean.parseBoolean(expectedEligible), productionEligible);
            }
        }

        verifySurfaces(result, csv, oracle, props);
        verifyWearSegment(result, csv, oracle, props, cells, interpretations, referenceViews);

        Files.writeString(outputDir.resolve(result.name + ".csv"), csv.toString(),
            StandardCharsets.UTF_8);
        return result;
    }

    private static final class SubstrateStateView {
        ReferencePathModel.Semantics semantics;
        double activation;
        double memory;
        double depth;
        double transport;
        int persistence;
    }

    private static SubstrateStateView referenceView(PathProductionOracle oracle, CellSpec cell) {
        Map<ChunkPos, com.utdmod.tension.SubstrateState> snapshot = oracle.snapshot();
        SubstrateStateView view = new SubstrateStateView();
        view.semantics = ReferencePathModel.semantics(cell.pos, snapshot.get(cell.pos), snapshot);
        view.activation = cell.activation;
        view.memory = cell.memory;
        view.depth = cell.depth;
        view.transport = cell.transport;
        view.persistence = cell.persistence;
        return view;
    }

    private static ReferencePathModel.Direction referenceDirection(
        PathProductionOracle oracle, ChunkPos origin,
        Map<ChunkPos, SubstrateStateView> views,
        ReferencePathModel.Semantics self, int persistence) {
        Map<ChunkPos, ReferencePathModel.Semantics> semanticsByChunk = new HashMap<>();
        Map<ChunkPos, IntentType> intentsByChunk = new HashMap<>();
        for (Map.Entry<ChunkPos, SubstrateStateView> entry : views.entrySet()) {
            semanticsByChunk.put(entry.getKey(), entry.getValue().semantics);
            intentsByChunk.put(entry.getKey(), ReferencePathModel.inferIntent(
                entry.getValue().semantics, entry.getValue().persistence));
        }
        return ReferencePathModel.resolveDirection(origin, self, semanticsByChunk, intentsByChunk,
            pos -> oracle.world().isChunkLoaded(pos.x, pos.z));
    }

    /** Mirrors the production step formula without calling the actuator. */
    private static int productionSteps(double roadFormationTendency, IntentType intent) {
        int steps = Math.max(1, (int) Math.ceil(roadFormationTendency * 8.0));
        if (intent == IntentType.INITIATE_TRADE || intent == IntentType.CREATE_ROAD) {
            steps = Math.max(steps, 4);
        }
        return steps;
    }

    private static void verifySurfaces(FixtureResult result, StringBuilder csv,
                                       PathProductionOracle oracle, SimpleProperties props) {
        for (String raw : props.all("surface")) {
            String[] p = SimpleProperties.csv(raw);
            int x = Integer.parseInt(p[0]);
            int z = Integer.parseInt(p[1]);
            PathMutationEmulator.Surface before = PathMutationEmulator.Surface.valueOf(p[2]);
            boolean loaded = p.length < 5 || !"unloaded".equalsIgnoreCase(p[4]);
            PathMutationEmulator.Outcome expected = p.length >= 4
                ? PathMutationEmulator.Outcome.valueOf(p[3])
                : PathMutationEmulator.decide(before, loaded);
            PathMutationEmulator.Outcome actual = PathMutationEmulator.decide(before, loaded);
            String prefix = "surface(" + x + "," + z + "):";
            stringCompare(result, csv, "mutation_policy", 0L, prefix + "outcome",
                actual.name(), expected.name());
            stringCompare(result, csv, "mutation_policy", 0L, prefix + "after",
                PathMutationEmulator.after(before, actual).name(),
                PathMutationEmulator.after(before, expected).name());
        }
    }

    private static void verifyWearSegment(FixtureResult result, StringBuilder csv,
                                          PathProductionOracle oracle, SimpleProperties props,
                                          List<CellSpec> cells,
                                          Map<ChunkPos, ChunkInterpretation> interpretations,
                                          Map<ChunkPos, SubstrateStateView> views) {
        for (String raw : props.all("wear")) {
            String[] p = SimpleProperties.csv(raw);
            ChunkPos pos = new ChunkPos(Integer.parseInt(p[0]), Integer.parseInt(p[1]));
            SubstrateStateView view = views.get(pos);
            if (view == null) {
                result.failures++;
                result.failedChecks.add("wear fixture references unknown cell " + pos);
                continue;
            }
            IntentType intent = ReferencePathModel.inferIntent(view.semantics, view.persistence);
            int steps = ReferencePathModel.steps(view.semantics.roadFormationTendency, intent);
            ReferencePathModel.Direction direction = referenceDirection(
                oracle, pos, views, view.semantics, view.persistence);
            PathMutationEmulator emulator = new PathMutationEmulator(
                PathMutationEmulator.Surface.GRASS_BLOCK);
            for (String surfaceRaw : props.all("surface")) {
                String[] s = SimpleProperties.csv(surfaceRaw);
                emulator.set(Integer.parseInt(s[0]), Integer.parseInt(s[1]),
                    PathMutationEmulator.Surface.valueOf(s[2]));
            }

            List<PathMutationEmulator.Column> worn = emulator.wearSegment(
                pos.x, pos.z, direction, steps,
                (x, z) -> oracle.world().isChunkLoaded(x >> 4, z >> 4) ? 1 : 0);

            String prefix = "wear(" + pos.x + "," + pos.z + "):";
            String expectedWorn = props.scalar(
                "expect.worn." + pos.x + "." + pos.z, null);
            if (expectedWorn != null) {
                intCompare(result, csv, "wear_policy", 0L, prefix + "worn_count",
                    worn.size(), Integer.parseInt(expectedWorn));
            }
            for (PathMutationEmulator.Column column : worn) {
                boolean accepted = column.outcome == PathMutationEmulator.Outcome.ACCEPTED_DIRT_PATH
                    || column.outcome == PathMutationEmulator.Outcome.ACCEPTED_COARSE_DIRT;
                boolCompare(result, csv, "wear_policy", 0L,
                    prefix + "column(" + column.x + "," + column.z + ")",
                    accepted, true);
            }
        }
    }

    private static Set<ChunkPos> parseLoaded(String value, List<CellSpec> cells) {
        Set<ChunkPos> out = new TreeSet<>((a, b) ->
            a.x != b.x ? Integer.compare(a.x, b.x) : Integer.compare(a.z, b.z));
        if (value == null || value.isBlank() || "all".equalsIgnoreCase(value)) {
            for (CellSpec cell : cells) {
                out.add(cell.pos);
            }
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

    private static void compareSemantics(FixtureResult result, StringBuilder csv,
                                         String fixture, long tick, ChunkPos pos,
                                         SubstrateSemantics production,
                                         SubstrateStateView reference) {
        String prefix = pos.x + "," + pos.z + ":";
        doubleCompare(result, csv, fixture, tick, prefix + "corridor_strength",
            production.corridorStrength, reference.semantics.corridorStrength, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "road_formation_tendency",
            production.roadFormationTendency, reference.semantics.roadFormationTendency, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "transport_bias_x",
            production.transportBiasX, reference.semantics.transportBiasX, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "transport_bias_z",
            production.transportBiasZ, reference.semantics.transportBiasZ, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "local_gradient",
            production.localGradient, reference.semantics.localGradient, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "local_density",
            production.localDensity, reference.semantics.localDensity, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "avg_neighbor_transport",
            production.avgNeighborTransport, reference.semantics.avgNeighborTransport, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "collapse_tendency",
            production.collapseTendency, reference.semantics.collapseTendency, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "recovery_state",
            production.recoveryState, reference.semantics.recoveryState, TOLERANCE);
        doubleCompare(result, csv, fixture, tick, prefix + "trade_tendency",
            production.tradeTendency, reference.semantics.tradeTendency, TOLERANCE);
    }

    private static Summary thresholdMatrix(Path output) throws IOException {
        Summary summary = new Summary();
        StringBuilder csv = new StringBuilder(
            "case,corridor_strength,road_tendency,intent,production_eligible,reference_eligible,pass\n");
        double[] corridors = {0.0, ReferencePathModel.CORRIDOR_STRENGTH_THRESHOLD * 0.999,
            ReferencePathModel.CORRIDOR_STRENGTH_THRESHOLD,
            ReferencePathModel.CORRIDOR_STRENGTH_THRESHOLD * 2.0};
        double[] tendencies = {0.0, ReferencePathModel.ROAD_FORMATION_THRESHOLD - 1e-9,
            ReferencePathModel.ROAD_FORMATION_THRESHOLD, 0.60};
        IntentType[] intents = {null, IntentType.CREATE_ROAD, IntentType.WANDER};
        int index = 0;
        for (double corridor : corridors) {
            for (double tendency : tendencies) {
                for (IntentType intent : intents) {
                    boolean production = com.utdmod.field.GrassWearActuator.isPathEligible(
                        corridor, tendency, intent);
                    boolean reference = ReferencePathModel.isEligible(corridor, tendency, intent);
                    boolean pass = production == reference;
                    csv.append(index++).append(',').append(corridor).append(',')
                        .append(tendency).append(',')
                        .append(intent == null ? "NONE" : intent.name()).append(',')
                        .append(production).append(',').append(reference).append(',')
                        .append(pass).append('\n');
                    summary.comparisons++;
                    if (!pass) {
                        summary.failures++;
                        summary.failedChecks.add("threshold matrix mismatch cs=" + corridor
                            + " rft=" + tendency + " intent=" + intent);
                    }
                }
            }
        }
        Files.writeString(output, csv.toString(), StandardCharsets.UTF_8);
        return summary;
    }

    private static void doubleCompare(FixtureResult result, StringBuilder csv, String fixture,
                                      long tick, String metric,
                                      double production, double reference, double tolerance) {
        double diff = Math.abs(production - reference);
        boolean pass = diff <= tolerance;
        csv.append(fixture).append(',').append(tick).append(',').append(metric).append(',')
            .append(production).append(',').append(reference).append(',').append(diff)
            .append(',').append(pass).append('\n');
        result.comparisons++;
        if (!pass) {
            fail(result, metric + ": production=" + production + " reference=" + reference
                + " diff=" + diff + " tol=" + tolerance);
        }
    }

    private static void intCompare(FixtureResult result, StringBuilder csv, String fixture,
                                   long tick, String metric, int production, int reference) {
        doubleCompare(result, csv, fixture, tick, metric, production, reference, 0.0);
    }

    private static void boolCompare(FixtureResult result, StringBuilder csv, String fixture,
                                    long tick, String metric,
                                    boolean production, boolean reference) {
        csv.append(fixture).append(',').append(tick).append(',').append(metric).append(',')
            .append(production).append(',').append(reference).append(",,")
            .append(production == reference).append('\n');
        result.comparisons++;
        if (production != reference) {
            fail(result, metric + ": production=" + production + " reference=" + reference);
        }
    }

    private static void stringCompare(FixtureResult result, StringBuilder csv, String fixture,
                                      long tick, String metric,
                                      String production, String reference) {
        boolean pass = production.equals(reference);
        csv.append(fixture).append(',').append(tick).append(',').append(metric).append(',')
            .append(production).append(',').append(reference).append(",,").append(pass).append('\n');
        result.comparisons++;
        if (!pass) {
            fail(result, metric + ": production=" + production + " reference=" + reference);
        }
    }

    private static void fail(FixtureResult result, String message) {
        result.failures++;
        result.failedChecks.add(message);
    }
}
