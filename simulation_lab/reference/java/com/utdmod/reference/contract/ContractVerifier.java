package com.utdmod.reference.contract;

import com.utdmod.reference.Hashing;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * Verifies the pinned production-source contract before a reference run.
 *
 * <p>A mismatch is fatal for production-reference runs. The manifest is never
 * updated implicitly; refresh goes through {@link ContractRefresh} and the
 * dedicated {@code refreshReferenceContract} Gradle task.
 */
public final class ContractVerifier {
    private ContractVerifier() {}

    public static final class Check {
        public final boolean ok;
        public final String manifestSha256;
        public final int entries;
        public final List<String> problems;

        Check(boolean ok, String manifestSha256, int entries, List<String> problems) {
            this.ok = ok;
            this.manifestSha256 = manifestSha256;
            this.entries = entries;
            this.problems = List.copyOf(problems);
        }

        public String summary() {
            return (ok ? "CONTRACT OK" : "CONTRACT MISMATCH")
                + " entries=" + entries + " manifestSha256=" + manifestSha256;
        }
    }

    public static Check verify(Path repoRoot, Path manifest) throws IOException {
        List<String> problems = new ArrayList<>();
        if (!Files.isRegularFile(manifest)) {
            return new Check(false, "missing", 0,
                List.of("manifest not found: " + manifest));
        }
        String manifestHash = Hashing.sha256(manifest);
        int entries = 0;
        for (String raw : Files.readAllLines(manifest, StandardCharsets.UTF_8)) {
            String line = raw.trim();
            if (line.isEmpty() || line.startsWith("#")) {
                continue;
            }
            int sep = line.indexOf("  ");
            if (sep < 0) {
                problems.add("malformed manifest line: " + line);
                continue;
            }
            String expected = line.substring(0, sep).trim();
            String rel = line.substring(sep + 2).trim();
            entries++;
            Path source = repoRoot.resolve(rel);
            if (!Files.isRegularFile(source)) {
                problems.add("MISSING  " + rel);
                continue;
            }
            String actual = Hashing.sha256(source);
            if (!actual.equals(expected)) {
                problems.add("CHANGED  " + rel + "\n  expected " + expected + "\n  actual   " + actual);
            }
        }
        if (entries == 0) {
            problems.add("manifest contains no source entries");
        }
        return new Check(problems.isEmpty(), manifestHash, entries, problems);
    }

    public static Path defaultManifest(Path repoRoot) {
        return repoRoot.resolve("simulation_lab/reference/contract/source_hashes.txt");
    }
}
