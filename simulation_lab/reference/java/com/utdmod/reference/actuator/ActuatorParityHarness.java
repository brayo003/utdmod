package com.utdmod.reference.actuator;

import com.utdmod.interpretation.IntentType;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.util.SimpleProperties;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.stream.Stream;

/**
 * Phase 3D actuator decision verification.
 *
 * <p>Production arithmetic is invoked through {@link ActuatorProductionOracle} (real
 * {@code ResourceRegenerationActuator} static helpers) and compared with
 * {@link ActuatorDecisionModel}. World mutation is out of scope and catalogued in
 * {@link ActuatorCatalog}.
 */
public final class ActuatorParityHarness {
    private static final String CROP_HEADER = "fixture,metric,model,expected,pass\n";

    private ActuatorParityHarness() {}

    public static final class Summary {
        public int fixtures;
        public long comparisons;
        public int failures;
        public final List<String> failedChecks = new ArrayList<>();
    }

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase3/actuators");
        Files.createDirectories(out);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing actuator verification: production source contract changed.");
            System.exit(2);
        }

        Summary summary = run(root, out);
        System.out.printf(Locale.ROOT,
            "ACTUATOR SUMMARY: fixtures=%d comparisons=%d failures=%d catalog_entries=%d%n",
            summary.fixtures, summary.comparisons, summary.failures,
            ActuatorCatalog.entries().size());
        for (String failure : summary.failedChecks) {
            System.out.println("  FAIL " + failure);
        }
        if (summary.failures > 0) {
            System.exit(1);
        }
    }

    public static Summary run(Path root, Path outputDir) throws Exception {
        Summary summary = new Summary();
        Path fixtureDir = root.resolve("simulation_lab/reference/fixtures/phase3/actuators");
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

        Summary catalog = catalogChecks();
        summary.comparisons += catalog.comparisons;
        summary.failures += catalog.failures;
        summary.failedChecks.addAll(catalog.failedChecks);
        summaryCsv.append("catalog_integrity,").append(catalog.comparisons).append(',')
            .append(catalog.failures).append('\n');

        Files.writeString(outputDir.resolve("actuator_summary.csv"), summaryCsv.toString(),
            StandardCharsets.UTF_8);
        return summary;
    }

    private static final class FixtureResult {
        String name;
        long comparisons;
        int failures;
        final List<String> failedChecks = new ArrayList<>();
    }

    private static FixtureResult runFixture(Path fixture, Path outputDir) throws Exception {
        SimpleProperties props = SimpleProperties.load(fixture);
        FixtureResult result = new FixtureResult();
        result.name = props.required("case");
        ActuatorProductionOracle production = ActuatorProductionOracle.create();
        production.clearOreCooldowns();
        StringBuilder csv = new StringBuilder(
            "fixture,metric,production,reference,abs_diff,pass\n");
        StringBuilder cropCsv = new StringBuilder(CROP_HEADER);

        for (String raw : props.all("dp")) {
            String[] p = SimpleProperties.csv(raw);
            double depth = Double.parseDouble(p[0]);
            double memory = Double.parseDouble(p[1]);
            double activation = Double.parseDouble(p[2]);
            IntentType intent = "NONE".equalsIgnoreCase(p[3]) ? null : IntentType.valueOf(p[3]);
            double productionPotential = production.miningPotential(depth, memory, activation);
            double referencePotential = ActuatorDecisionModel.miningPotential(
                depth, memory, activation);
            String prefix = "dp(" + depth + "," + memory + "," + activation + "):";
            doubleCompare(result, csv, result.name, prefix + "mining_potential",
                productionPotential, referencePotential, 0.0);
            boolean productionEligible = production.isOreEligible(productionPotential, intent);
            boolean referenceEligible = ActuatorDecisionModel.isOreEligible(
                referencePotential, intent);
            boolCompare(result, csv, result.name, prefix + "eligible",
                productionEligible, referenceEligible);
            if (p.length >= 5) {
                boolCompare(result, csv, result.name, prefix + "expect.eligible",
                    Boolean.parseBoolean(p[4]), productionEligible);
            }
        }

        for (String raw : props.all("potential")) {
            double potential = Double.parseDouble(raw.trim());
            String prefix = "potential(" + potential + "):";
            intCompare(result, csv, result.name, prefix + "target_y",
                production.oreTargetY(potential), ActuatorDecisionModel.oreTargetY(potential));
            intCompare(result, csv, result.name, prefix + "vein_size",
                production.oreVeinSize(potential), ActuatorDecisionModel.oreVeinSize(potential));
        }

        Map<String, Long> lastDeposit = new HashMap<>();
        for (String raw : props.all("deposit")) {
            String[] p = SimpleProperties.csv(raw);
            String key = p[0];
            long tick = Long.parseLong(p[1]);
            production.recordOreDeposit(key, tick);
            lastDeposit.put(key, tick);
        }
        for (String raw : props.all("check")) {
            String[] p = SimpleProperties.csv(raw);
            String key = p[0];
            long tick = Long.parseLong(p[1]);
            Long last = lastDeposit.get(key);
            String prefix = "check(" + key + "@" + tick + "):";
            boolCompare(result, csv, result.name, prefix + "can_deposit",
                production.canDepositOre(key, tick),
                ActuatorDecisionModel.canDepositOre(last, tick));
            longCompare(result, csv, result.name, prefix + "remaining",
                production.cooldownRemainingTicks(key, tick),
                ActuatorDecisionModel.cooldownRemaining(last, tick));
        }
        for (String raw : props.all("cleanup")) {
            long tick = Long.parseLong(raw.trim());
            int productionRemoved = production.cleanupExpiredOreCooldowns(tick);
            int referenceRemoved = 0;
            for (Map.Entry<String, Long> entry : lastDeposit.entrySet()) {
                if (ActuatorDecisionModel.cooldownExpiredForCleanup(entry.getValue(), tick)) {
                    referenceRemoved++;
                }
            }
            intCompare(result, csv, result.name, "cleanup@" + tick,
                productionRemoved, referenceRemoved);
            lastDeposit.entrySet().removeIf(entry ->
                ActuatorDecisionModel.cooldownExpiredForCleanup(entry.getValue(), tick));
        }

        for (String raw : props.all("crop")) {
            String[] p = SimpleProperties.csv(raw);
            double recovery = Double.parseDouble(p[0]);
            double capacity = Double.parseDouble(p[1]);
            double prosperity = Double.parseDouble(p[2]);
            IntentType intent = "NONE".equalsIgnoreCase(p[3]) ? null : IntentType.valueOf(p[3]);
            boolean expected = Boolean.parseBoolean(p[4]);
            boolean actual = ActuatorDecisionModel.cropGate(
                intent, recovery, capacity, prosperity);
            // The production crop gate is inline inside actuate() and touches the block registry,
            // so it cannot be executed headlessly. This is a reference-model-versus-hand-derived
            // expectation check (CLASS B), not production parity. It is written to a separate
            // CSV so the production-parity columns are never mislabelled.
            String metric = "crop(" + recovery + "," + capacity + "," + prosperity + ","
                + p[3] + ")";
            boolean pass = actual == expected;
            cropCsv.append(result.name).append(',').append(metric).append(',')
                .append(actual).append(',').append(expected).append(',').append(pass).append('\n');
            result.comparisons++;
            if (!pass) {
                fail(result, metric + ": model=" + actual + " expected=" + expected);
            }
        }

        if (cropCsv.length() > CROP_HEADER.length()) {
            Files.writeString(outputDir.resolve(result.name + "_gate_vs_expected.csv"),
                cropCsv.toString(), StandardCharsets.UTF_8);
        }
        Files.writeString(outputDir.resolve(result.name + ".csv"), csv.toString(),
            StandardCharsets.UTF_8);
        return result;
    }

    private static Summary catalogChecks() {
        Summary summary = new Summary();
        List<ActuatorCatalog.Entry> entries = ActuatorCatalog.entries();
        summary.comparisons++;
        if (entries.size() < 9) {
            summary.failures++;
            summary.failedChecks.add("actuator catalogue has fewer than 9 entries");
        }
        for (ActuatorCatalog.Entry entry : entries) {
            summary.comparisons++;
            if (entry.id() == null || entry.id().isBlank()
                || entry.decisionClass() == null || entry.mutationClass() == null
                || entry.trigger() == null || entry.feedback() == null) {
                summary.failures++;
                summary.failedChecks.add("incomplete catalogue entry: " + entry.id());
            }
        }
        return summary;
    }

    private static void doubleCompare(FixtureResult result, StringBuilder csv, String fixture,
                                      String metric, double production, double reference,
                                      double tolerance) {
        double diff = Math.abs(production - reference);
        boolean pass = diff <= tolerance;
        csv.append(fixture).append(',').append(metric).append(',').append(production).append(',')
            .append(reference).append(',').append(diff).append(',').append(pass).append('\n');
        result.comparisons++;
        if (!pass) {
            fail(result, metric + ": production=" + production + " reference=" + reference);
        }
    }

    private static void intCompare(FixtureResult result, StringBuilder csv, String fixture,
                                   String metric, int production, int reference) {
        doubleCompare(result, csv, fixture, metric, production, reference, 0.0);
    }

    private static void longCompare(FixtureResult result, StringBuilder csv, String fixture,
                                    String metric, long production, long reference) {
        doubleCompare(result, csv, fixture, metric, production, reference, 0.0);
    }

    private static void boolCompare(FixtureResult result, StringBuilder csv, String fixture,
                                    String metric, boolean production, boolean reference) {
        csv.append(fixture).append(',').append(metric).append(',').append(production).append(',')
            .append(reference).append(",,").append(production == reference).append('\n');
        result.comparisons++;
        if (production != reference) {
            fail(result, metric + ": production=" + production + " reference=" + reference);
        }
    }

    private static void fail(FixtureResult result, String message) {
        result.failures++;
        result.failedChecks.add(message);
    }
}
