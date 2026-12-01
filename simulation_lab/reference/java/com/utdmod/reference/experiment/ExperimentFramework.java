package com.utdmod.reference.experiment;

import com.utdmod.reference.ReferenceConfig;
import com.utdmod.reference.contract.ContractVerifier;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Stream;

/**
 * Phase 3F/3G/3H experiment-definition framework.
 *
 * <p>Validates the canonical 15-point specification for every F01–F14 family, enforces CLASS
 * separation, computes mechanism-derived readiness, parses every declared configuration, records
 * a reproducibility manifest and writes readiness tables. It never executes a family sweep.
 */
public final class ExperimentFramework {
    public static final String READY = ExperimentSpec.READY;
    public static final String BLOCKED = ExperimentSpec.BLOCKED;
    public static final String NOT_IMPLEMENTED = ExperimentSpec.NOT_IMPLEMENTED;

    private static final Map<String, String> MECHANISMS;
    private static final Map<String, String> RUNNERS;

    static {
        Map<String, String> mechanisms = new LinkedHashMap<>();
        mechanisms.put("field_integration", READY);
        mechanisms.put("substrate_modes", READY);
        mechanisms.put("activation_dynamics", READY);
        mechanisms.put("memory_dynamics", READY);
        mechanisms.put("field_depth_dynamics", READY);
        mechanisms.put("spatial_transport", READY);
        mechanisms.put("regional_baseline", READY);
        mechanisms.put("global_tension", READY);
        mechanisms.put("modal_dynamics", READY);
        mechanisms.put("region_lifecycle", READY);
        mechanisms.put("persistence", READY);
        mechanisms.put("path_eligibility", READY);
        mechanisms.put("actuator_decisions", READY);
        mechanisms.put("event_magnitudes", READY);
        mechanisms.put("event_aspects", READY);
        mechanisms.put("parameter_override_session", READY);
        // Mechanisms that are implemented and catalogued but cannot execute headlessly.
        mechanisms.put("path_world_mutation", BLOCKED);
        mechanisms.put("actuator_world_mutation", BLOCKED);
        mechanisms.put("event_entry_hooks", BLOCKED);
        mechanisms.put("runtime_world", BLOCKED);
        MECHANISMS = Map.copyOf(mechanisms);

        Map<String, String> runners = new LinkedHashMap<>();
        runners.put("reference_config", READY);
        runners.put("region_fixture", READY);
        runners.put("path_fixture", READY);
        RUNNERS = Map.copyOf(runners);
    }

    private ExperimentFramework() {}

    public static Map<String, String> mechanismReadiness() {
        return MECHANISMS;
    }

    public static Map<String, String> runnerReadiness() {
        return RUNNERS;
    }

    public static final class Summary {
        public int experiments;
        public long checks;
        public int failures;
        public int classA;
        public int classB;
        public int classC;
        public int classD;
        public final Map<String, Integer> readinessCounts = new TreeMap<>();
        public final List<String> failedChecks = new ArrayList<>();
    }

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("simulation_lab/reference/reports/phase3/experiments");
        Files.createDirectories(out);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing experiment framework validation: contract changed.");
            System.exit(2);
        }

        Summary summary = run(root, out);
        System.out.printf(Locale.ROOT,
            "EXPERIMENT FRAMEWORK: experiments=%d checks=%d failures=%d classes[A=%d,B=%d,C=%d,D=%d] %s%n",
            summary.experiments, summary.checks, summary.failures,
            summary.classA, summary.classB, summary.classC, summary.classD,
            summary.readinessCounts);
        for (String failure : summary.failedChecks) {
            System.out.println("  FAIL " + failure);
        }
        if (summary.failures > 0) {
            System.exit(1);
        }
    }

    public static Summary run(Path root, Path outputDir) throws Exception {
        Summary summary = new Summary();
        Files.createDirectories(outputDir);

        ContractVerifier.Check contract = ContractVerifier.verify(
            root, ContractVerifier.defaultManifest(root));
        check(summary, "contract", contract.ok,
            contract.ok ? "ok" : contract.problems.toString());

        List<ExperimentSpec> specs = ExperimentSpecRegistry.scan(root);
        summary.experiments = specs.size();
        List<String> coverage = ExperimentSpecRegistry.coverageProblems(specs);
        for (String problem : coverage) {
            fail(summary, problem);
        }

        StringBuilder manifestCsv = new StringBuilder(ExperimentRunManifest.summaryHeader());
        StringBuilder readinessCsv = new StringBuilder(
            "id,family,class,declared_readiness,effective_readiness,scope,mechanisms,runner,"
                + "config_kind,status\n");
        Map<String, List<ExperimentSpec>> familyIds = new TreeMap<>();

        for (ExperimentSpec spec : specs) {
            List<String> problems = spec.problems(root);
            for (String problem : problems) {
                fail(summary, spec.id + ": " + problem);
            }
            check(summary, spec.id + ".spec_valid", problems.isEmpty(),
                problems.isEmpty() ? "valid" : problems.toString());

            switch (spec.experimentClass) {
                case CLASS_A -> summary.classA++;
                case CLASS_B -> summary.classB++;
                case CLASS_C -> summary.classC++;
                case CLASS_D -> summary.classD++;
            }
            familyIds.computeIfAbsent(spec.family, ignored -> new ArrayList<>()).add(spec);

            String runnerStatus = RUNNERS.get(spec.runner);
            check(summary, spec.id + ".runner_known", runnerStatus != null,
                runnerStatus == null ? "unknown runner " + spec.runner : runnerStatus);
            String expectedConfigKind = switch (spec.runner) {
                case "reference_config" -> "reference_config";
                case "region_fixture", "path_fixture" -> "fixture_directory";
                default -> null;
            };
            check(summary, spec.id + ".runner_config_kind",
                expectedConfigKind != null && expectedConfigKind.equals(spec.configKind),
                "runner=" + spec.runner + " config.kind=" + spec.configKind);

            String effectiveReadiness = effectiveReadiness(spec, summary);
            check(summary, spec.id + ".readiness_matches_mechanisms",
                effectiveReadiness.equals(spec.readiness),
                "declared=" + spec.readiness + " mechanism=" + effectiveReadiness);
            summary.readinessCounts.merge(effectiveReadiness, 1, Integer::sum);

            validateConfig(root, spec, summary);
            validateClassRules(spec, summary);

            ExperimentRunManifest manifest = ExperimentRunManifest.build(
                root, spec, contract.manifestSha256).withEffectiveReadiness(effectiveReadiness);
            Path manifestPath = outputDir.resolve(spec.id).resolve("run_manifest.properties");
            manifest.write(manifestPath);
            check(summary, spec.id + ".manifest_written", Files.isRegularFile(manifestPath),
                manifestPath.toString());

            Path runOutput = outputDir.resolve(spec.id).resolve("trajectory.csv");
            Path sweepOutput = outputDir.resolve(spec.id).resolve("sweep").resolve("trajectory.csv");
            boolean sweepRan = Files.exists(runOutput) || Files.exists(sweepOutput);
            check(summary, spec.id + ".no_sweep_executed", !sweepRan,
                sweepRan ? "unexpected trajectory.csv" : "no trajectory output");

            manifestCsv.append(manifest.summaryRow()).append('\n');
            readinessCsv.append(spec.id).append(',').append(spec.family).append(',')
                .append(spec.experimentClass.name()).append(',')
                .append(spec.readiness).append(',').append(effectiveReadiness).append(',')
                .append(escape(spec.readinessScope)).append(',')
                .append(String.join(";", spec.requiredMechanisms)).append(',')
                .append(spec.runner).append(',').append(spec.configKind).append(',')
                .append(effectiveReadiness).append('\n');
        }

        // CLASS separation: one family id must map to exactly one class.
        for (Map.Entry<String, List<ExperimentSpec>> entry : familyIds.entrySet()) {
            Set<ExperimentClass> classes = new java.util.LinkedHashSet<>();
            for (ExperimentSpec spec : entry.getValue()) {
                classes.add(spec.experimentClass);
            }
            check(summary, entry.getKey() + ".class_separation", classes.size() == 1,
                "classes=" + classes);
        }
        check(summary, "class_population_present",
            summary.classA + summary.classB + summary.classC + summary.classD == summary.experiments,
            "counted=" + (summary.classA + summary.classB + summary.classC + summary.classD)
                + " experiments=" + summary.experiments);

        Files.writeString(outputDir.resolve("framework_summary.csv"),
            manifestCsv.toString(), StandardCharsets.UTF_8);
        Files.writeString(outputDir.resolve("readiness.csv"),
            readinessCsv.toString(), StandardCharsets.UTF_8);
        Files.writeString(outputDir.resolve("mechanism_readiness.csv"),
            mechanismCsv(), StandardCharsets.UTF_8);
        return summary;
    }

    private static String effectiveReadiness(ExperimentSpec spec, Summary summary) {
        int worst = 0;
        for (String mechanism : spec.requiredMechanisms) {
            String status = MECHANISMS.get(mechanism);
            if (status == null) {
                fail(summary, spec.id + ": unknown required mechanism '" + mechanism + "'");
                status = NOT_IMPLEMENTED;
            }
            worst = Math.max(worst, rank(status));
        }
        return switch (worst) {
            case 0 -> READY;
            case 1 -> BLOCKED;
            default -> NOT_IMPLEMENTED;
        };
    }

    private static int rank(String status) {
        return switch (status) {
            case READY -> 0;
            case BLOCKED -> 1;
            case NOT_IMPLEMENTED -> 2;
            default -> 3;
        };
    }

    private static void validateConfig(Path root, ExperimentSpec spec, Summary summary)
        throws IOException {
        Path config = spec.resolvedConfig(root);
        check(summary, spec.id + ".config_exists", Files.exists(config),
            config.toString());

        switch (spec.configKind) {
            case "reference_config" -> {
                try {
                    ReferenceConfig parsed = ReferenceConfig.load(config, root);
                    check(summary, spec.id + ".config_parses", true, parsed.experimentId);
                    check(summary, spec.id + ".config_family_matches",
                        spec.family.equals(parsed.family),
                        "spec=" + spec.family + " config=" + parsed.family);
                    check(summary, spec.id + ".config_class_matches",
                        spec.experimentClass.name().equals(parsed.experimentClass),
                        "spec=" + spec.experimentClass + " config=" + parsed.experimentClass);
                    check(summary, spec.id + ".config_grid_valid",
                        parsed.width >= 1 && parsed.height >= 1,
                        parsed.width + "x" + parsed.height);
                } catch (RuntimeException | IOException e) {
                    fail(summary, spec.id + ".config_parses: " + e.getMessage());
                }
            }
            case "fixture_directory" -> {
                if (!Files.isDirectory(config)) {
                    fail(summary, spec.id + ".fixture_directory: not a directory " + config);
                } else {
                    try (Stream<Path> stream = Files.list(config)) {
                        long count = stream.filter(p -> p.toString().endsWith(".properties")).count();
                        check(summary, spec.id + ".fixture_directory_nonempty", count > 0,
                            count + " fixtures");
                    }
                }
            }
            case "catalog" -> check(summary, spec.id + ".catalog_exists",
                Files.isRegularFile(config), config.toString());
            default -> fail(summary, spec.id + ".unknown_config_kind: " + spec.configKind);
        }
    }

    private static void validateClassRules(ExperimentSpec spec, Summary summary) throws Exception {
        switch (spec.experimentClass) {
            case CLASS_A -> check(summary, spec.id + ".class_a_no_overrides",
                spec.parameterOverrides.isEmpty(),
                spec.parameterOverrides.toString());
            case CLASS_B -> {
                check(summary, spec.id + ".class_b_has_overrides",
                    !spec.parameterOverrides.isEmpty(), "none");
                Map<String, String> overrides =
                    ParameterOverrideSession.parse(spec.parameterOverrides);
                try (ParameterOverrideSession session =
                         ParameterOverrideSession.open(ExperimentClass.CLASS_B, overrides)) {
                    check(summary, spec.id + ".class_b_session_opens",
                        session.active() != null, session.applied().toString());
                } catch (RuntimeException e) {
                    fail(summary, spec.id + ".class_b_session_opens: " + e.getMessage());
                }
            }
            case CLASS_C -> {
                // Exploratory runs may override; when they do, the same guarded session applies.
                if (!spec.parameterOverrides.isEmpty()) {
                    Map<String, String> overrides =
                        ParameterOverrideSession.parse(spec.parameterOverrides);
                    try (ParameterOverrideSession session =
                             ParameterOverrideSession.open(ExperimentClass.CLASS_B, overrides)) {
                        check(summary, spec.id + ".class_c_session_opens",
                            session.active() != null, session.applied().toString());
                    }
                }
            }
            case CLASS_D -> check(summary, spec.id + ".class_d_runtime_dependency",
                !spec.runtimeDependency.isBlank(), spec.runtimeDependency);
        }
    }

    private static String mechanismCsv() {
        StringBuilder out = new StringBuilder("mechanism,status\n");
        for (Map.Entry<String, String> entry : new TreeMap<>(MECHANISMS).entrySet()) {
            out.append(entry.getKey()).append(',').append(entry.getValue()).append('\n');
        }
        return out.toString();
    }

    private static String escape(String value) {
        return value.replace(',', ';');
    }

    private static void check(Summary summary, String name, boolean ok, String detail) {
        summary.checks++;
        if (!ok) {
            summary.failures++;
            summary.failedChecks.add(name + " [" + detail + "]");
        }
    }

    private static void fail(Summary summary, String message) {
        summary.checks++;
        summary.failures++;
        summary.failedChecks.add(message);
    }
}
