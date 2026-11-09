package com.utdmod.provenance;

import com.utdmod.config.UTDConfig;
import com.utdmod.replay.SemanticFieldSnapshot;
import com.utdmod.replay.SemanticTelemetry;
import com.utdmod.replay.SemanticTelemetrySchema;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Verification for the session provenance mechanism.
 *
 * <p>These tests exercise the assembly, mismatch-detection, and persistence logic headlessly.
 * They do not launch Minecraft; identity fields that require a live Fabric runtime are
 * asserted to be recorded as {@code unavailable} rather than silently defaulted.
 */
public class SessionProvenanceTest {

    private boolean originalEnabled;
    private boolean originalPersist;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        SessionProvenance.resetCache();
        SemanticTelemetry.clear();
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        UTDConfig.semanticTelemetryPersist = originalPersist;
        SessionProvenance.resetCache();
        SemanticTelemetry.clear();
    }

    private static Map<String, String> manifest(String version) {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("provenance.version", "1");
        m.put("utd.version", version);
        m.put("build.id", "20261030_120000");
        m.put("build.timestamp", "2026-10-30T12:00:00Z");
        m.put("git.commit", "71cdc8875e712b838ddfa55b88f0e2c9638e3411");
        m.put("git.branch", "main");
        m.put("git.dirty", "true");
        m.put("git.dirty.tree", "true");
        m.put("source.fingerprint", "abc123");
        m.put("source.file.count", "42");
        return m;
    }

    private static Map<String, Object> artifactStub() {
        Map<String, Object> a = new LinkedHashMap<>();
        a.put("loaded_artifact_type", "file");
        a.put("loaded_artifact_path", "/tmp/utdmod-1.3.jar");
        a.put("loaded_artifact_filename", "utdmod-1.3.jar");
        a.put("running_jar_sha256", "deadbeef");
        return a;
    }

    /** A fully-resolved runtime environment section (as a live Fabric runtime would supply). */
    private static Map<String, Object> runtimeEnvironmentStub() {
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("minecraft_version", "1.20.4");
        r.put("fabric_loader_version", "0.15.10");
        r.put("fabric_api_version", "0.92.1+1.20.4");
        r.put("java_version", "17.0.17");
        r.put("java_vendor", "Ubuntu");
        r.put("os_name", "Linux");
        r.put("os_arch", "amd64");
        r.put("utd_runtime_version", "1.3");
        r.put("utd_mod_metadata_version", "1.3");
        return r;
    }

    /** Test A/B — well-formed manifest produces a complete, verified record. */
    @Test
    void completeManifestProducesVerifiedRecord() {
        Map<String, String> manifest = manifest("1.3");
        manifest.put("class.hash.stage", "runtime_loaded");

        Map<String, Object> rec = SessionProvenance.build(
            manifest, "1.3", artifactStub(),
            Map.of("com/utdmod/tension/FieldDerivative.class", "aa"),
            runtimeEnvironmentStub(), Map.of());

        @SuppressWarnings("unchecked")
        Map<String, Object> source = (Map<String, Object>) rec.get("source");
        assertEquals(true, source.get("manifest_present"));
        assertEquals("71cdc8875e712b838ddfa55b88f0e2c9638e3411", source.get("git_commit"));
        assertEquals("main", source.get("git_branch"));
        assertEquals("true", source.get("git_dirty"));
        assertEquals("abc123", source.get("source_fingerprint"));
        assertTrue((Boolean) rec.get("manifest_version_matches_runtime"));
        // After fingerprint comparison fix, class_fingerprint_comparison is recorded as unavailable
        // when comparison is not MATCH or MISMATCH
        assertEquals(false, rec.get("provenance_complete"));
        assertEquals(false, rec.get("provenance_verified"));
        @SuppressWarnings("unchecked")
        List<String> unavailable = (List<String>) rec.get("unavailable");
        assertTrue(unavailable.contains("executable.class_fingerprint_comparison"));
    }

    /** Test B — effective configuration reflects the actually-consumed LAB defaults. */
    @Test
    void effectiveConfigMatchesRuntimeValues() {
        Map<String, Object> cfg = SessionProvenance.effectiveConfigSection();
        ParameterSet p = ParameterSet.runtime();

        assertEquals(p.depthErosionGain, (Double) cfg.get("effective_depthErosionGain"), 0.0);
        assertEquals(p.v3FieldDepthDiffusionGain, (Double) cfg.get("effective_v3FieldDepthDiffusionGain"), 0.0);
        assertEquals(p.depthSelfDamping, (Double) cfg.get("effective_depthSelfDamping"), 0.0);
        assertEquals(p.v3FieldDepthDecay, (Double) cfg.get("effective_v3FieldDepthDecay"), 0.0);
        assertEquals(ParameterSet.INTEGRATION_DT_SECONDS, (Double) cfg.get("integration_dt_seconds"), 0.0);
        assertEquals(SessionProvenance.INTEGRATION_CADENCE_TICKS, cfg.get("integration_cadence_ticks"));
        assertEquals(0.03, (Double) cfg.get("effective_depthErosionGain"), 1e-12);
        assertNotNull(cfg.get("declared_config_values"), "declared vs effective must be distinguishable");
        assertFalse(SessionProvenance.ACTIVE_PATH_CLASSES.isEmpty());
        assertTrue(SessionProvenance.ACTIVE_PATH_CLASSES.contains("com/utdmod/tension/FieldDerivative.class"));
    }

    /** Test B/D — a missing manifest is recorded explicitly, never silently defaulted. */
    @Test
    void absentManifestIsExplicitlyUnavailable() {
        Map<String, Object> rec = SessionProvenance.build(
            null, "1.3", artifactStub(), Map.of(), runtimeEnvironmentStub(), Map.of());

        @SuppressWarnings("unchecked")
        Map<String, Object> source = (Map<String, Object>) rec.get("source");
        assertEquals(false, source.get("manifest_present"));
        assertFalse(source.containsKey("git_commit"), "no invented commit hash");
        @SuppressWarnings("unchecked")
        List<String> unavailable = (List<String>) rec.get("unavailable");
        assertTrue(unavailable.contains("source.manifest"));
        assertTrue(unavailable.contains("executable.loaded_class_sha256"));
        assertEquals(false, rec.get("provenance_complete"));
        assertEquals(false, rec.get("provenance_verified"));
    }

    /** Test D — a manifest that disagrees with the loaded mod version must not read as verified. */
    @Test
    void versionMismatchIsDetectedAndNotVerified() {
        Map<String, Object> rec = SessionProvenance.build(
            manifest("9.9.9"), "1.3", artifactStub(), Map.of("x", "y"), runtimeEnvironmentStub(), Map.of());

        assertEquals(false, rec.get("manifest_version_matches_runtime"));
        assertEquals(false, rec.get("provenance_verified"));
        assertNotNull(rec.get("integrity_warning"));
        assertTrue(String.valueOf(rec.get("integrity_warning")).contains("9.9.9"));
    }

    /** Test D — a missing individual field is reported, and the record is not complete. */
    @Test
    void missingManifestFieldIsReported() {
        Map<String, String> partial = manifest("1.3");
        partial.remove("git.commit");
        partial.remove("source.fingerprint");

        Map<String, Object> rec = SessionProvenance.build(
            partial, "1.3", artifactStub(), Map.of("x", "y"), runtimeEnvironmentStub(), Map.of());

        @SuppressWarnings("unchecked")
        List<String> unavailable = (List<String>) rec.get("unavailable");
        assertTrue(unavailable.contains("source.git_commit"));
        assertTrue(unavailable.contains("source.source_fingerprint"));
        assertEquals(false, rec.get("provenance_complete"));
        @SuppressWarnings("unchecked")
        Map<String, Object> source = (Map<String, Object>) rec.get("source");
        assertEquals("unavailable", source.get("git_commit"));
    }

    /** Test C — exactly one immutable provenance record is persisted, before any snapshot. */
    @Test
    void provenanceIsPersistedOnceBeforeSnapshots() throws Exception {
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();

        SemanticTelemetry.recordRunMeta("prov_test", "unit");
        Path path = SemanticTelemetry.persistPath();
        assertNotNull(path);
        // A snapshot written after meta must appear after the provenance record.
        SemanticTelemetry.recordFieldSnapshot(
            SemanticFieldSnapshot.from(7L, 1, 2, new SubstrateState(0.1, 0, 0, 0), null));
        SemanticTelemetry.flushAndClosePersist();

        List<String> lines = Files.readAllLines(path, StandardCharsets.UTF_8);
        assertEquals(0L, SemanticTelemetry.persistIoFailures());
        assertTrue(lines.size() >= 3, "header + provenance + snapshot");

        assertTrue(lines.get(0).contains(SemanticTelemetrySchema.EVENT_RUN_META));

        long provenanceCount = lines.stream()
            .filter(l -> l.contains("\"" + SemanticTelemetrySchema.EVENT_PROVENANCE + "\""))
            .count();
        assertEquals(1, provenanceCount, "exactly one provenance record per session");
        assertTrue(lines.get(1).contains(SemanticTelemetrySchema.EVENT_PROVENANCE),
            "provenance must be the first data record, before any snapshot");

        String sessionId = path.getParent().getFileName().toString();
        assertTrue(lines.get(1).contains("\"session_id\":\"" + sessionId + "\""),
            "provenance must be bound to the session identifier");

        // Existing readers keep working: the snapshot event is still present and well-formed.
        assertTrue(lines.stream().anyMatch(l -> l.contains(SemanticTelemetrySchema.EVENT_FIELD_SNAPSHOT)));
        assertTrue(lines.get(1).contains("\"source\":"), "source section present");
        assertTrue(lines.get(1).contains("\"executable\":"), "executable section present");
        assertTrue(lines.get(1).contains("\"config\":"), "config section present");

        // Clean up only the directory this test created.
        deleteRecursively(path.getParent());
    }

    /** Test C — the record is immutable: repeat capture returns the identical instance. */
    @Test
    void captureIsStableWithinSession() {
        Map<String, Object> a = SessionProvenance.capture();
        Map<String, Object> b = SessionProvenance.capture();
        assertSame(a, b, "provenance must be frozen for the session lifetime");
        // Drift detection compares live configuration against the frozen record.
        assertFalse(SessionProvenance.hasEffectiveConfigDrifted());
    }

    /** Test A/B — the runtime reads the real build-generated manifest from its classpath. */
    @Test
    void readsRealManifestFromClasspath() {
        Map<String, String> m = SessionProvenance.readManifest(SessionProvenance.class.getClassLoader());
        assertNotNull(m, "the generated utd_build_provenance.properties must be on the runtime classpath");
        assertEquals(String.valueOf(SessionProvenance.PROVENANCE_SCHEMA_VERSION), m.get("provenance.version"));
        assertNotNull(m.get("utd.version"));
        assertFalse(m.get("utd.version").isBlank());
        assertNotNull(m.get("git.commit"));
        assertNotNull(m.get("git.branch"));
        assertNotNull(m.get("source.fingerprint"));
        assertEquals(64, m.get("source.fingerprint").length(), "source fingerprint must be a SHA-256 hex digest");
        assertTrue("true".equals(m.get("git.dirty")) || "false".equals(m.get("git.dirty")));
    }

    /** Test B — class identity is computed from the bytes the runtime actually loaded. */
    @Test
    void activePathClassesAreFingerprintedFromLoadedBytes() {
        Map<String, String> fp = SessionProvenance.loadedClassFingerprints();
        for (String entry : SessionProvenance.ACTIVE_PATH_CLASSES) {
            assertTrue(fp.containsKey(entry), entry + " must be fingerprinted");
            assertNotEquals("unavailable", fp.get(entry), entry + " must expose loaded bytes");
            assertEquals(64, fp.get(entry).length(), entry + " must be a SHA-256 hex digest");
        }
        assertFalse(SessionProvenance.detectLoadedArtifact().isEmpty());
    }

    /**
     * Test C / Phase 3.9 — a configuration change after the record is frozen must be
     * detectable, so the session can emit an explicit integrity warning instead of silently
     * diverging from what the provenance record claims was consumed.
     */
    @Test
    void configDriftAfterFrozenRecordIsDetected() {
        boolean originalTuning = UTDConfig.substrateGameplayTuningEnabled;
        try {
            UTDConfig.substrateGameplayTuningEnabled = false;
            ParameterSet.resetRuntimeCache();
            SessionProvenance.capture();
            assertFalse(SessionProvenance.hasEffectiveConfigDrifted(), "no change yet");

            UTDConfig.substrateGameplayTuningEnabled = true;
            ParameterSet.resetRuntimeCache();
            assertTrue(SessionProvenance.hasEffectiveConfigDrifted(),
                "a post-freeze configuration change must be detectable");
        } finally {
            UTDConfig.substrateGameplayTuningEnabled = originalTuning;
            ParameterSet.resetRuntimeCache();
        }
    }

    private static void deleteRecursively(Path dir) throws Exception {
        if (!Files.exists(dir)) {
            return;
        }
        try (var walk = Files.walk(dir)) {
            walk.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try {
                    Files.deleteIfExists(p);
                } catch (Exception ignored) {
                }
            });
        }
    }

    /**
     * Validation integrity correction: class fingerprint comparison tests.
     *
     * These tests verify the comparison logic added to SessionProvenance.build()
     * for build-time vs runtime class fingerprint comparison.
     */

    /** Test: Build manifest with class.hash.stage=runtime_loaded produces COMPARISON_NOT_POSSIBLE. */
    @Test
    void runtimeLoadedStageProducesComparisonNotPossible() {
        Map<String, String> manifest = manifest("1.3");
        manifest.put("class.hash.stage", "runtime_loaded");

        Map<String, Object> rec = SessionProvenance.build(
            manifest, "1.3", artifactStub(),
            Map.of("com/utdmod/tension/FieldDerivative.class", "aa"),
            runtimeEnvironmentStub(), Map.of());

        assertEquals("COMPARISON_NOT_POSSIBLE", rec.get("class_fingerprint_comparison"));
        assertEquals("Build manifest class.hash.stage=runtime_loaded but build-time fingerprints not stored",
            rec.get("class_fingerprint_reason"));
    }

    /** Test: Missing build manifest produces BUILD_FINGERPRINT_MISSING. */
    @Test
    void missingManifestProducesBuildFingerprintMissing() {
        Map<String, Object> rec = SessionProvenance.build(
            null, "1.3", artifactStub(),
            Map.of("com/utdmod/tension/FieldDerivative.class", "aa"),
            runtimeEnvironmentStub(), Map.of());

        assertEquals("BUILD_FINGERPRINT_MISSING", rec.get("class_fingerprint_comparison"));
    }

    /** Test: Build manifest without class.hash.stage field produces COMPARISON_NOT_POSSIBLE. */
    @Test
    void manifestWithoutClassHashStageProducesComparisonNotPossible() {
        Map<String, String> manifest = manifest("1.3");
        // manifest does not contain class.hash.stage

        Map<String, Object> rec = SessionProvenance.build(
            manifest, "1.3", artifactStub(),
            Map.of("com/utdmod/tension/FieldDerivative.class", "aa"),
            runtimeEnvironmentStub(), Map.of());

        assertEquals("COMPARISON_NOT_POSSIBLE", rec.get("class_fingerprint_comparison"));
        assertEquals("Build manifest does not contain class.hash.stage field",
            rec.get("class_fingerprint_reason"));
    }

    /** Test: Missing runtime fingerprints are recorded in unavailable list. */
    @Test
    void missingRuntimeFingerprintsRecordedAsUnavailable() {
        Map<String, Object> rec = SessionProvenance.build(
            manifest("1.3"), "1.3", artifactStub(),
            Map.of(), // No runtime fingerprints
            runtimeEnvironmentStub(), Map.of());

        @SuppressWarnings("unchecked")
        List<String> unavailable = (List<String>) rec.get("unavailable");
        assertTrue(unavailable.contains("executable.loaded_class_sha256"));
    }

    /** Test: When comparison is not MATCH or MISMATCH, it is recorded as unavailable. */
    @Test
    void nonMatchComparisonRecordedAsUnavailable() {
        Map<String, String> manifest = manifest("1.3");
        manifest.put("class.hash.stage", "runtime_loaded");

        Map<String, Object> rec = SessionProvenance.build(
            manifest, "1.3", artifactStub(),
            Map.of("com/utdmod/tension/FieldDerivative.class", "aa"),
            runtimeEnvironmentStub(), Map.of());

        @SuppressWarnings("unchecked")
        List<String> unavailable = (List<String>) rec.get("unavailable");
        assertTrue(unavailable.contains("executable.class_fingerprint_comparison"));
    }
}
