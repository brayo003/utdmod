package com.utdmod.reference;

import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.tension.ParameterSet;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.List;
import java.util.Locale;
import java.util.Properties;

/**
 * CLI entry point for the headless production-reference simulator.
 *
 * <p>Exit codes: 0 success, 2 contract mismatch, 3 configuration/usage error.
 */
public final class ReferenceMain {
    private ReferenceMain() {}

    public static void main(String[] args) {
        try {
            run(args);
        } catch (IllegalArgumentException e) {
            System.err.println("CONFIG ERROR: " + e.getMessage());
            System.exit(3);
        } catch (Exception e) {
            System.err.println("REFERENCE RUN FAILED: " + e);
            e.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(String[] args) throws Exception {
        Path repoRoot = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path configPath = repoRoot.resolve("simulation_lab/reference/fixtures/phase1_smoke.properties");
        Path outOverride = null;
        boolean contractOnly = false;

        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--config" -> configPath = repoRoot.resolve(args[++i]).normalize();
                case "--out" -> outOverride = repoRoot.resolve(args[++i]).normalize();
                case "--contract-only" -> contractOnly = true;
                default -> throw new IllegalArgumentException("unknown argument: " + args[i]);
            }
        }

        ContractVerifier.Check contract = ContractVerifier.verify(
            repoRoot, ContractVerifier.defaultManifest(repoRoot));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            System.err.println("Refusing to run: production source contract changed. "
                + "Review the diff, then explicitly refresh via "
                + "'gradlew refreshReferenceContract -PconfirmContractRefresh=true'.");
            System.exit(2);
        }
        if (contractOnly) {
            return;
        }

        if (com.utdmod.config.UTDConfig.substrateGameplayTuningEnabled) {
            throw new IllegalStateException(
                "substrateGameplayTuningEnabled=true is not a production-reference configuration");
        }

        ReferenceConfig config = ReferenceConfig.load(configPath, repoRoot);
        Path outputDir = outOverride != null ? outOverride : config.outputDir;
        Files.createDirectories(outputDir);

        ParameterSet parameters = ParameterSet.runtime();
        String parameterHash = ParameterSnapshot.hash(parameters);
        Path parametersFile = outputDir.resolve("parameters.txt");
        ParameterSnapshot.write(parameters, parametersFile);

        Path trajectory = outputDir.resolve("trajectory.csv");
        ReferenceRunner.Summary summary;
        try (StepCsvWriter writer = new StepCsvWriter(trajectory)) {
            summary = ReferenceRunner.run(config, contract.manifestSha256, parameterHash, writer);
        }
        String trajectoryHash = Hashing.sha256(trajectory);

        Files.writeString(outputDir.resolve("trajectory.sha256"),
            trajectoryHash + "  trajectory.csv\n", StandardCharsets.UTF_8);

        Properties info = new Properties();
        info.setProperty("experiment.id", config.experimentId);
        info.setProperty("experiment.family", config.family);
        info.setProperty("experiment.class", config.experimentClass);
        info.setProperty("config.path", repoRoot.relativize(configPath).toString());
        info.setProperty("config.sha256", Hashing.sha256(configPath));
        info.setProperty("contract.sha256", contract.manifestSha256);
        info.setProperty("contract.entries", Integer.toString(contract.entries));
        info.setProperty("parameter.sha256", parameterHash);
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
        info.setProperty("final.loaded.materialized", Integer.toString(summary.loadedMaterializedFinal));
        info.setProperty("trajectory.sha256", trajectoryHash);
        info.setProperty("warnings", String.join(" | ", summary.warnings));
        // Nondeterministic metadata is deliberately isolated from trajectory.csv.
        info.setProperty("generated.at.utc", Instant.now().toString());
        Path infoFile = outputDir.resolve("run_info.properties");
        try (var out = Files.newOutputStream(infoFile)) {
            info.store(out, "UTD reference run metadata (deterministic trajectory is trajectory.csv)");
        }

        System.out.println("EXPERIMENT: " + config.describe());
        System.out.printf(Locale.ROOT,
            "integration.steps=%d records=%d globalTension=%.12f%n",
            summary.integrationSteps, summary.records, summary.finalGlobalTension);
        System.out.println("output.dir=" + repoRoot.relativize(outputDir));
        System.out.println("trajectory.sha256=" + trajectoryHash);
        for (String warning : summary.warnings) {
            System.out.println("WARNING: " + warning);
        }
        System.out.println("CONTRACT: " + contract.manifestSha256);
        System.out.println("PARAMETERS: " + parameterHash);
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
