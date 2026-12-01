package com.utdmod.reference.phase4;

import com.utdmod.reference.Hashing;
import com.utdmod.reference.ParameterSnapshot;
import com.utdmod.reference.ReferenceConfig;
import com.utdmod.reference.ReferenceRunner;
import com.utdmod.reference.StepCsvWriter;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.experiment.ExperimentClass;
import com.utdmod.reference.experiment.ParameterOverrideSession;
import com.utdmod.reference.util.SimpleProperties;
import com.utdmod.tension.ParameterSet;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Stream;

/**
 * Phase 4 execution wrapper for one CLASS A or CLASS B reference run.
 *
 * <p>This class never edits production code, equations or defaults. It reproduces the
 * {@code ReferenceMain} output contract and adds Phase 4 provenance fields (initial and schedule
 * section hashes, reference-source tree hash, runner version). It refuses to overwrite an existing
 * run directory.
 */
public final class Phase4Run {
    public static final String RUNNER_VERSION = "phase4-runner-v1";

    private static final Set<String> INITIAL_KEYS = Set.of(
        "grid.width", "grid.height", "grid.loaded",
        "initial.default", "initial.materialize", "initial.cell", "initial.timers");
    private static final Set<String> SCHEDULE_KEYS = Set.of(
        "ticks", "integration.every", "snapshot.mode", "modal.enabled",
        "input", "input.range", "input.series", "aspect");

    private Phase4Run() {}

    public static void main(String[] args) throws Exception {
        Path repoRoot = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path configPath = null;
        Path outputDir = null;
        String runId = null;
        List<String> overrides = new ArrayList<>();

        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--config" -> configPath = repoRoot.resolve(args[++i]).normalize();
                case "--out" -> outputDir = repoRoot.resolve(args[++i]).normalize();
                case "--run-id" -> runId = args[++i];
                case "--override" -> overrides.add(args[++i]);
                default -> throw new IllegalArgumentException("unknown argument: " + args[i]);
            }
        }
        if (configPath == null || outputDir == null) {
            throw new IllegalArgumentException("usage: Phase4Run --config <file> --out <dir> "
                + "[--run-id <id>] [--override key=value]...");
        }
        if (Files.exists(outputDir)) {
            try (Stream<Path> stream = Files.list(outputDir)) {
                if (stream.findAny().isPresent()) {
                    throw new IllegalStateException("refusing to overwrite existing run: " + outputDir);
                }
            }
        }
        Files.createDirectories(outputDir);

        ContractVerifier.Check contract = ContractVerifier.verify(
            repoRoot, ContractVerifier.defaultManifest(repoRoot));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            throw new IllegalStateException("production source contract changed");
        }

        ReferenceConfig config = ReferenceConfig.load(configPath, repoRoot);
        boolean classB = "CLASS_B".equalsIgnoreCase(config.experimentClass);
        if (!classB && !overrides.isEmpty()) {
            throw new IllegalArgumentException(
                "parameter overrides are only legal for CLASS_B; config class="
                    + config.experimentClass);
        }
        if (classB && overrides.isEmpty()) {
            throw new IllegalArgumentException("CLASS_B run requires at least one --override");
        }

        String defaultParameterHash = ParameterSnapshot.hash(ParameterSet.runtime());
        Map<String, String> parsedOverrides = ParameterOverrideSession.parse(overrides);
        ParameterOverrideSession session = null;
        try {
            if (classB) {
                session = ParameterOverrideSession.open(ExperimentClass.CLASS_B, parsedOverrides);
            }
            ParameterSet parameters = session == null ? ParameterSet.runtime() : session.active();
            String parameterHash = ParameterSnapshot.hash(parameters);
            ParameterSnapshot.write(parameters, outputDir.resolve("parameters.txt"));

            Path trajectory = outputDir.resolve("trajectory.csv");
            ReferenceRunner.Summary summary;
            try (StepCsvWriter writer = new StepCsvWriter(trajectory)) {
                summary = ReferenceRunner.run(config, contract.manifestSha256, parameterHash, writer);
            }
            String trajectoryHash = Hashing.sha256(trajectory);
            Files.writeString(outputDir.resolve("trajectory.sha256"),
                trajectoryHash + "  trajectory.csv\n", StandardCharsets.UTF_8);

            SimpleProperties props = SimpleProperties.load(configPath);
            Properties info = new Properties();
            info.setProperty("runner", "phase4");
            info.setProperty("runner.version", RUNNER_VERSION);
            info.setProperty("run.id", runId == null ? outputDir.getFileName().toString() : runId);
            info.setProperty("experiment.id", config.experimentId);
            info.setProperty("experiment.family", config.family);
            info.setProperty("experiment.class", config.experimentClass);
            info.setProperty("config.path", repoRoot.relativize(configPath).toString());
            info.setProperty("config.sha256", Hashing.sha256(configPath));
            info.setProperty("config.hash", Hashing.sha256(configPath));
            info.setProperty("initial.hash", sectionHash(props, INITIAL_KEYS));
            info.setProperty("schedule.hash", sectionHash(props, SCHEDULE_KEYS));
            info.setProperty("contract.sha256", contract.manifestSha256);
            info.setProperty("contract.entries", Integer.toString(contract.entries));
            info.setProperty("parameter.sha256", parameterHash);
            info.setProperty("parameter.default.sha256", defaultParameterHash);
            info.setProperty("parameter.overrides", String.join(",", overrides));
            info.setProperty("reference.source.sha256", hashTree(
                repoRoot.resolve("simulation_lab/reference/java")));
            info.setProperty("reference.resources.sha256", hashTree(
                repoRoot.resolve("simulation_lab/reference/resources")));
            info.setProperty("git.branch", gitBranch(repoRoot));
            info.setProperty("git.commit", gitCommit(repoRoot));
            info.setProperty("grid.width", Integer.toString(config.width));
            info.setProperty("grid.height", Integer.toString(config.height));
            info.setProperty("grid.loaded", config.allLoaded ? "all" : "explicit");
            info.setProperty("ticks", Long.toString(config.totalTicks));
            info.setProperty("integration.every", Integer.toString(config.integrationEvery));
            info.setProperty("integration.dt.seconds",
                Double.toString(ParameterSet.INTEGRATION_DT_SECONDS));
            info.setProperty("modal.enabled", Boolean.toString(config.modalEnabled));
            info.setProperty("snapshot.mode", config.snapshotMode);
            info.setProperty("integration.steps", Long.toString(summary.integrationSteps));
            info.setProperty("records", Long.toString(summary.records));
            info.setProperty("inputs.applied", Long.toString(summary.appliedInputs));
            info.setProperty("inputs.excluded", Long.toString(summary.excludedInputs));
            info.setProperty("inputs.forestry.neighbor.out_of_grid",
                Long.toString(summary.outOfGridImpulses));
            info.setProperty("region.refresh.hooks", Long.toString(summary.regionRefreshHooks));
            info.setProperty("diagnostics.hooks", Long.toString(summary.diagnosticsHooks));
            info.setProperty("final.global.tension", Double.toString(summary.finalGlobalTension));
            info.setProperty("final.loaded.materialized",
                Integer.toString(summary.loadedMaterializedFinal));
            info.setProperty("trajectory.sha256", trajectoryHash);
            info.setProperty("warnings", String.join(" | ", summary.warnings));
            info.setProperty("java.version", System.getProperty("java.version"));
            info.setProperty("java.vendor", System.getProperty("java.vendor"));
            info.setProperty("os.name", System.getProperty("os.name"));
            info.setProperty("os.arch", System.getProperty("os.arch"));
            info.setProperty("generated.at.utc", Instant.now().toString());
            try (var out = Files.newOutputStream(outputDir.resolve("run_info.properties"))) {
                info.store(out, "UTD Phase 4 run metadata; deterministic trajectory is trajectory.csv");
            }

            System.out.println("EXPERIMENT: " + config.describe());
            System.out.printf(Locale.ROOT,
                "integration.steps=%d records=%d globalTension=%.12f%n",
                summary.integrationSteps, summary.records, summary.finalGlobalTension);
            System.out.println("output.dir=" + repoRoot.relativize(outputDir));
            System.out.println("trajectory.sha256=" + trajectoryHash);
            System.out.println("CONTRACT: " + contract.manifestSha256);
            System.out.println("PARAMETERS: " + parameterHash);
            System.out.println("PARAMETERS.DEFAULT: " + defaultParameterHash);
            System.out.println("OVERRIDES: " + overrides);
        } finally {
            if (session != null) {
                session.close();
            }
        }
    }

    private static String sectionHash(SimpleProperties props, Set<String> keys) {
        TreeMap<String, List<String>> selected = new TreeMap<>();
        for (String key : keys) {
            if (props.has(key)) {
                selected.put(key, new ArrayList<>(props.all(key)));
            }
        }
        StringBuilder canonical = new StringBuilder();
        for (Map.Entry<String, List<String>> entry : selected.entrySet()) {
            for (String value : entry.getValue()) {
                canonical.append(entry.getKey()).append('=').append(value).append('\n');
            }
        }
        return Hashing.sha256(canonical.toString().getBytes(StandardCharsets.UTF_8));
    }

    /** Deterministic hash of a directory tree (relative path + content hash, sorted). */
    public static String hashTree(Path path) throws IOException {
        if (!Files.exists(path)) {
            return "missing";
        }
        if (Files.isRegularFile(path)) {
            return Hashing.sha256(path);
        }
        List<String> lines = new ArrayList<>();
        try (Stream<Path> stream = Files.walk(path)) {
            stream.filter(Files::isRegularFile).sorted().forEach(file -> {
                try {
                    String relative = path.relativize(file).toString().replace('\\', '/');
                    lines.add(relative + "  " + Hashing.sha256(file));
                } catch (IOException e) {
                    throw new IllegalStateException(e);
                }
            });
        }
        lines.sort(String::compareTo);
        return Hashing.sha256(String.join("\n", lines).getBytes(StandardCharsets.UTF_8));
    }

    private static String gitBranch(Path repoRoot) {
        try {
            Path head = repoRoot.resolve(".git/HEAD");
            if (!Files.isRegularFile(head)) {
                return "unknown";
            }
            String value = Files.readString(head, StandardCharsets.UTF_8).trim();
            if (value.startsWith("ref: ")) {
                return value.substring(5).trim();
            }
            return value;
        } catch (IOException e) {
            return "unknown";
        }
    }

    private static String gitCommit(Path repoRoot) {
        try {
            Path head = repoRoot.resolve(".git/HEAD");
            if (!Files.isRegularFile(head)) {
                return "unknown";
            }
            String value = Files.readString(head, StandardCharsets.UTF_8).trim();
            if (value.startsWith("ref: ")) {
                Path ref = repoRoot.resolve(".git").resolve(value.substring(5).trim());
                if (Files.isRegularFile(ref)) {
                    return Files.readString(ref, StandardCharsets.UTF_8).trim();
                }
            }
            return value;
        } catch (IOException e) {
            return "unknown";
        }
    }
}
