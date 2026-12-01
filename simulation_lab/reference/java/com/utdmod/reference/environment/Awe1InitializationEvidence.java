package com.utdmod.reference.environment;

import com.utdmod.environment.DeterministicNoise;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import com.utdmod.environment.EnvironmentalInitializer;
import com.utdmod.environment.EnvironmentalState;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Headless evidence generator for AWE-1 deterministic environmental initialization.
 *
 * <p>Uses the production {@link EnvironmentalInitializer} / {@link EnvironmentalState} classes and
 * no Minecraft runtime. It writes a deterministic table plus a machine-checkable summary and exits
 * non-zero if any required property fails.
 */
public final class Awe1InitializationEvidence {
    private Awe1InitializationEvidence() {}

    private static final long SEED = 0x5EED0FA1L;

    private static final Map<String, EnvironmentContext> CONTEXTS = new LinkedHashMap<>();

    static {
        CONTEXTS.put("temperate", EnvironmentContext.temperate());
        CONTEXTS.put("fertile", EnvironmentContext.fertile());
        CONTEXTS.put("barren", EnvironmentContext.barren());
        CONTEXTS.put("polar", EnvironmentContext.of(0.05, 0.60, 0.40, 0.45, 0.30));
        CONTEXTS.put("desert", EnvironmentContext.of(0.95, 0.05, 0.35, 0.25, 0.02));
        CONTEXTS.put("mountain", EnvironmentContext.of(0.30, 0.45, 0.98, 0.18, 0.10));
    }

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Exception e) {
            System.err.println("AWE1 EVIDENCE FAILED: " + e);
            e.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path outDir = repoRoot.resolve("analysis/AWE1_INITIALIZATION");
        Files.createDirectories(outDir);

        List<String> checks = new ArrayList<>();
        boolean ok = true;

        List<String> rows = buildRows();

        Path table = outDir.resolve("initialization.csv");
        Files.write(table, rows, StandardCharsets.UTF_8);

        // ---- P1 determinism ----------------------------------------------------------------
        EnvironmentalState a = EnvironmentalInitializer.initialize(
            SEED, 3, -4, EnvironmentContext.fertile());
        EnvironmentalState b = EnvironmentalInitializer.initialize(
            SEED, 3, -4, EnvironmentContext.fertile());
        ok &= check(checks, "P1 same inputs produce identical state",
            Arrays.equals(a.toArray(), b.toArray()),
            Arrays.toString(a.toArray()));

        // ---- P2 load-order independence ----------------------------------------------------
        int[][] coords = {{0, 0}, {1, 0}, {0, 1}, {5, -3}, {-2, 8}};
        Map<String, double[]> forward = new LinkedHashMap<>();
        Map<String, double[]> reverse = new LinkedHashMap<>();
        for (int[] c : coords) {
            forward.put(c[0] + "," + c[1], EnvironmentalInitializer
                .initialize(SEED, c[0], c[1], EnvironmentContext.temperate()).toArray());
        }
        for (int i = coords.length - 1; i >= 0; i--) {
            int[] c = coords[i];
            reverse.put(c[0] + "," + c[1], EnvironmentalInitializer
                .initialize(SEED, c[0], c[1], EnvironmentContext.temperate()).toArray());
        }
        boolean orderOk = true;
        for (String key : forward.keySet()) {
            orderOk &= Arrays.equals(forward.get(key), reverse.get(key));
        }
        ok &= check(checks, "P2 result independent of chunk load order", orderOk,
            "5 chunks evaluated in both orders");

        // ---- P3 seed-once lifecycle --------------------------------------------------------
        EnvironmentalState lifecycle = new EnvironmentalState();
        boolean seeded = EnvironmentalInitialization.ensureInitialized(
            lifecycle, SEED, 2, 2, EnvironmentContext.fertile());
        double[] afterSeed = lifecycle.toArray();
        lifecycle.setValues(0.01, 0.02, 0.03, 0.04, 0.9, 0.8, 0.7);
        double[] evolved = lifecycle.toArray();
        boolean reseeded = EnvironmentalInitialization.ensureInitialized(
            lifecycle, SEED + 1, -9, 9, EnvironmentContext.barren());
        ok &= check(checks, "P3a first call seeds", seeded && lifecycle.isInitialized(), "seeded=" + seeded);
        ok &= check(checks, "P3b second call is a no-op", !reseeded && Arrays.equals(evolved, lifecycle.toArray()),
            "reseeded=" + reseeded);
        ok &= check(checks, "P3c evolved state is not overwritten by the seed",
            !Arrays.equals(afterSeed, lifecycle.toArray()), "evolved values retained");

        EnvironmentalState deferred = new EnvironmentalState();
        boolean deferredResult = EnvironmentalInitialization.ensureInitialized(
            deferred, SEED, 0, 0, null);
        ok &= check(checks, "P4 unavailable context defers initialization",
            !deferredResult && !deferred.isInitialized(), "deferred=" + !deferredResult);

        // ---- P5 bounds and cover partition over the whole table ----------------------------
        boolean boundsOk = true;
        boolean coverOk = true;
        for (int x = -20; x <= 20; x += 2) {
            for (int z = -20; z <= 20; z += 2) {
                for (EnvironmentContext context : CONTEXTS.values()) {
                    EnvironmentalState s = EnvironmentalInitializer.initialize(SEED, x, z, context);
                    for (double v : s.toArray()) {
                        boundsOk &= Double.isFinite(v) && v >= 0.0 && v <= 1.0;
                    }
                    coverOk &= s.totalCover() <= 1.0 + 1e-12;
                }
            }
        }
        ok &= check(checks, "P5a all values bounded in [0,1]", boundsOk, "6 contexts x 441 chunks");
        ok &= check(checks, "P5b fractional cover P+G+Hs+V <= 1", coverOk, "no double-counted cover");

        // ---- P6 context sensitivity --------------------------------------------------------
        EnvironmentalState fertile = EnvironmentalInitializer.initialize(
            SEED, 0, 0, EnvironmentContext.fertile());
        EnvironmentalState barren = EnvironmentalInitializer.initialize(
            SEED, 0, 0, EnvironmentContext.barren());
        ok &= check(checks, "P6a fertile context has more nutrients than barren",
            fertile.nutrients() > barren.nutrients(),
            String.format(Locale.ROOT, "%.6f > %.6f", fertile.nutrients(), barren.nutrients()));
        ok &= check(checks, "P6b fertile context supports at least as much vegetation cover",
            fertile.totalCover() >= barren.totalCover(),
            String.format(Locale.ROOT, "%.6f >= %.6f", fertile.totalCover(), barren.totalCover()));

        // ---- P7 spatial coherence ----------------------------------------------------------
        double near = distance(
            EnvironmentalInitializer.initialize(SEED, 0, 0, EnvironmentContext.temperate()),
            EnvironmentalInitializer.initialize(SEED, 1, 0, EnvironmentContext.temperate()));
        double far = distance(
            EnvironmentalInitializer.initialize(SEED, 0, 0, EnvironmentContext.temperate()),
            EnvironmentalInitializer.initialize(SEED, 200, 200, EnvironmentContext.temperate()));
        ok &= check(checks, "P7 neighbouring chunks are more similar than distant chunks",
            near < far, String.format(Locale.ROOT, "near=%.6f far=%.6f", near, far));

        // ---- P8 NBT round-trip -------------------------------------------------------------
        EnvironmentalState persisted = EnvironmentalInitializer.initialize(
            SEED, 6, -6, CONTEXTS.get("desert"));
        EnvironmentalState restored = EnvironmentalState.fromNbt(persisted.toNbt());
        ok &= check(checks, "P8 NBT round-trip preserves the initialized state",
            restored.isInitialized() && Arrays.equals(persisted.toArray(), restored.toArray()),
            restored.toString());

        // ---- P9 determinism digest ---------------------------------------------------------
        String digest = sha256(String.join("\n", rows) + "\n");
        String repeatDigest = sha256(String.join("\n", buildRows()) + "\n");
        ok &= check(checks, "P9 reconstruction of the initialization table is bit-identical",
            digest.equals(repeatDigest), digest);

        // ---- Noise sanity ------------------------------------------------------------------
        double noise = DeterministicNoise.fbm(SEED, 0, 0, 12.0, 3);
        ok &= check(checks, "P10 noise sample is finite and bounded",
            Double.isFinite(noise) && noise >= 0.0 && noise <= 1.0,
            String.format(Locale.ROOT, "%.12f", noise));

        // ---- Write artifacts ---------------------------------------------------------------
        Files.write(outDir.resolve("initialization.sha256"),
            List.of(digest + "  initialization.csv"), StandardCharsets.UTF_8);

        StringBuilder summary = new StringBuilder();
        summary.append("AWE-1 DETERMINISTIC ENVIRONMENTAL INITIALIZATION\n");
        summary.append("seed=").append(SEED).append('\n');
        summary.append("contexts=").append(CONTEXTS.keySet()).append('\n');
        summary.append("rows=").append(rows.size() - 1).append('\n');
        summary.append("table=").append(table).append('\n');
        summary.append("digest=").append(digest).append('\n');
        summary.append("result=").append(ok ? "PASS" : "FAIL").append('\n');
        summary.append('\n');
        for (String line : checks) {
            summary.append(line).append('\n');
        }
        Files.write(outDir.resolve("SUMMARY.txt"),
            summary.toString().getBytes(StandardCharsets.UTF_8));

        System.out.print(summary);
        if (!ok) {
            System.exit(1);
        }
    }

    private static List<String> buildRows() {
        List<String> rows = new ArrayList<>();
        rows.add("context,seed,chunk_x,chunk_z,pioneer,grass,shrub,tree,nutrients,litter,complexity,cover,initialized");
        for (int x = -7; x <= 7; x++) {
            for (int z = -7; z <= 7; z++) {
                EnvironmentalState state = EnvironmentalInitializer.initialize(
                    SEED, x, z, EnvironmentContext.temperate());
                rows.add(row("temperate", SEED, x, z, state));
            }
        }
        for (Map.Entry<String, EnvironmentContext> entry : CONTEXTS.entrySet()) {
            EnvironmentalState state = EnvironmentalInitializer.initialize(
                SEED, 0, 0, entry.getValue());
            rows.add(row(entry.getKey(), SEED, 0, 0, state));
        }
        return rows;
    }

    private static boolean check(List<String> checks, String name, boolean ok, String detail) {
        checks.add((ok ? "PASS " : "FAIL ") + name + " - " + detail);
        return ok;
    }

    private static String row(String context, long seed, int x, int z, EnvironmentalState s) {
        return String.format(Locale.ROOT,
            "%s,%d,%d,%d,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%s",
            context, seed, x, z,
            s.pioneer(), s.grass(), s.shrub(), s.tree(),
            s.nutrients(), s.litter(), s.habitatComplexity(), s.totalCover(),
            s.isInitialized());
    }

    private static double distance(EnvironmentalState a, EnvironmentalState b) {
        double[] x = a.toArray();
        double[] y = b.toArray();
        double sum = 0.0;
        for (int i = 0; i < x.length; i++) {
            double d = x[i] - y[i];
            sum += d * d;
        }
        return Math.sqrt(sum);
    }

    /** Digest of the table as produced by this build. Pinned by the AWE-1 report. */
    private static String sha256(String text) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] bytes = md.digest(text.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) {
            sb.append(String.format(Locale.ROOT, "%02x", b));
        }
        return sb.toString();
    }
}
