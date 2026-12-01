package com.utdmod.reference.phase4;

import com.utdmod.reference.ParameterSnapshot;
import com.utdmod.reference.contract.ContractVerifier;
import com.utdmod.tension.ParameterSet;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

/**
 * Writes the production-default parameter snapshot and hashes used by the Phase 4 baseline.
 * This class does not execute a simulation and never mutates parameters.
 */
public final class Phase4Baseline {
    private Phase4Baseline() {}

    public static void main(String[] args) throws Exception {
        Path repoRoot = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path outputDir = null;
        for (int i = 0; i < args.length; i++) {
            if ("--out".equals(args[i])) {
                outputDir = repoRoot.resolve(args[++i]).normalize();
            } else {
                throw new IllegalArgumentException("unknown argument: " + args[i]);
            }
        }
        if (outputDir == null) {
            throw new IllegalArgumentException("usage: Phase4Baseline --out <dir>");
        }
        Files.createDirectories(outputDir);

        ContractVerifier.Check contract = ContractVerifier.verify(
            repoRoot, ContractVerifier.defaultManifest(repoRoot));
        System.out.println(contract.summary());
        if (!contract.ok) {
            contract.problems.forEach(p -> System.err.println("  " + p));
            throw new IllegalStateException("production source contract changed");
        }

        ParameterSet parameters = ParameterSet.runtime();
        ParameterSnapshot.write(parameters, outputDir.resolve("parameters.txt"));
        String hash = ParameterSnapshot.hash(parameters);
        Files.writeString(outputDir.resolve("parameter.sha256"),
            hash + "  parameters.txt\n", StandardCharsets.UTF_8);

        Properties info = new Properties();
        info.setProperty("contract.sha256", contract.manifestSha256);
        info.setProperty("contract.entries", Integer.toString(contract.entries));
        info.setProperty("parameter.sha256", hash);
        info.setProperty("parameter.count", Integer.toString(
            ParameterSnapshot.capture(parameters).size()));
        info.setProperty("sNeutral", Double.toString(parameters.sNeutral));
        info.setProperty("v2ActivationDecay", Double.toString(parameters.v2ActivationDecay));
        info.setProperty("java.version", System.getProperty("java.version"));
        info.setProperty("java.vendor", System.getProperty("java.vendor"));
        info.setProperty("os.name", System.getProperty("os.name"));
        info.setProperty("os.arch", System.getProperty("os.arch"));
        info.setProperty("user.dir", System.getProperty("user.dir"));
        try (var out = Files.newOutputStream(outputDir.resolve("baseline_info.properties"))) {
            info.store(out, "UTD Phase 4 baseline parameter metadata");
        }

        System.out.println("PARAMETERS: " + hash);
        System.out.println("output.dir=" + repoRoot.relativize(outputDir));
    }
}
