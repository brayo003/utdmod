package com.utdmod.reference.phase4;

import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.reference.path.PathParityHarness;
import com.utdmod.reference.region.RegionParityHarness;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Locale;
import java.util.Properties;
import java.util.stream.Stream;

/**
 * Phase 4 wrapper for the F09 region-lifecycle and F10 path-decision fixture suites.
 *
 * <p>Runs the existing production-oracle/reference-model harnesses into a Phase 4 output directory
 * so no Phase 3 artifact is overwritten. The harnesses are verification suites, not world mutation.
 */
public final class Phase4Fixtures {
    public static final String RUNNER_VERSION = "phase4-fixtures-v1";

    private Phase4Fixtures() {}

    public static void main(String[] args) throws Exception {
        Path repoRoot = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        String family = null;
        Path outputDir = null;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--family" -> family = args[++i];
                case "--out" -> outputDir = repoRoot.resolve(args[++i]).normalize();
                default -> throw new IllegalArgumentException("unknown argument: " + args[i]);
            }
        }
        if (family == null || outputDir == null) {
            throw new IllegalArgumentException(
                "usage: Phase4Fixtures --family F09|F10 --out <dir>");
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

        Properties info = new Properties();
        info.setProperty("runner", "phase4-fixtures");
        info.setProperty("runner.version", RUNNER_VERSION);
        info.setProperty("experiment.family", family);
        info.setProperty("experiment.class", "CLASS_A");
        info.setProperty("contract.sha256", contract.manifestSha256);
        info.setProperty("contract.entries", Integer.toString(contract.entries));
        info.setProperty("reference.source.sha256", Phase4Run.hashTree(
            repoRoot.resolve("simulation_lab/reference/java")));
        info.setProperty("git.commit", gitCommit(repoRoot));
        info.setProperty("fixture.dir", family.equals("F09")
            ? "simulation_lab/reference/fixtures/phase3/regions"
            : "simulation_lab/reference/fixtures/phase3/paths");
        info.setProperty("fixture.sha256", Phase4Run.hashTree(repoRoot.resolve(
            family.equals("F09")
                ? "simulation_lab/reference/fixtures/phase3/regions"
                : "simulation_lab/reference/fixtures/phase3/paths")));

        if (family.equals("F09")) {
            RegionParityHarness.Summary summary = RegionParityHarness.run(repoRoot, outputDir);
            info.setProperty("fixtures", Integer.toString(summary.fixtures));
            info.setProperty("refreshes", Integer.toString(summary.refreshes));
            info.setProperty("comparisons", Long.toString(summary.comparisons));
            info.setProperty("failures", Integer.toString(summary.failures));
            info.setProperty("failed.checks", String.join(" | ", summary.failedChecks));
            System.out.printf(Locale.ROOT,
                "REGION SUMMARY: fixtures=%d refreshes=%d comparisons=%d failures=%d%n",
                summary.fixtures, summary.refreshes, summary.comparisons, summary.failures);
            if (summary.failures > 0) {
                info.store(Files.newOutputStream(outputDir.resolve("run_info.properties")),
                    "UTD Phase 4 fixture run");
                System.exit(1);
            }
        } else if (family.equals("F10")) {
            PathParityHarness.Summary summary = PathParityHarness.run(repoRoot, outputDir);
            info.setProperty("fixtures", Integer.toString(summary.fixtures));
            info.setProperty("comparisons", Long.toString(summary.comparisons));
            info.setProperty("failures", Integer.toString(summary.failures));
            info.setProperty("failed.checks", String.join(" | ", summary.failedChecks));
            System.out.printf(Locale.ROOT,
                "PATH SUMMARY: fixtures=%d comparisons=%d failures=%d%n",
                summary.fixtures, summary.comparisons, summary.failures);
            if (summary.failures > 0) {
                info.store(Files.newOutputStream(outputDir.resolve("run_info.properties")),
                    "UTD Phase 4 fixture run");
                System.exit(1);
            }
        } else {
            throw new IllegalArgumentException("family must be F09 or F10, got " + family);
        }

        info.store(Files.newOutputStream(outputDir.resolve("run_info.properties")),
            "UTD Phase 4 fixture run");
        System.out.println("output.dir=" + repoRoot.relativize(outputDir));
    }

    private static String gitCommit(Path repoRoot) throws IOException {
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
    }
}
