package com.utdmod.provenance;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.ParameterSet;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.ModContainer;
import net.fabricmc.loader.api.metadata.ModMetadata;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Properties;
import java.util.TreeMap;

/**
 * Builds the immutable per-session provenance record that ties an experimental telemetry
 * session to the exact implementation that generated it.
 *
 * <p><b>Scope.</b> This class answers a single question: <em>which implementation and which
 * effective configuration produced these records?</em> It does not validate the substrate
 * theory, does not re-identify coefficients, and does not alter numerical behaviour. It is
 * purely observational.
 *
 * <p><b>Two identity layers, deliberately kept separate:</b>
 * <ul>
 *   <li><b>Build-time identity</b> — the {@code utd_build_provenance.properties} manifest
 *       embedded in the jar by the Gradle {@code generateBuildProvenance} task (git commit,
 *       branch, dirty status, source fingerprint, build id/timestamp, version).</li>
 *   <li><b>Loaded identity</b> — the artifact path and the SHA-256 of the class bytes that
 *       the runtime <em>actually loaded</em> for the active substrate update path.</li>
 * </ul>
 * The manifest is read from the loaded artifact, never from the working tree, so a stale jar
 * cannot report the current source state.
 *
 * <p><b>Unavailability.</b> Any field that cannot be determined is recorded explicitly under
 * {@code unavailable}; it is never silently replaced with a default or zero.
 */
public final class SessionProvenance {

    /** Classpath resource embedded by the Gradle build (see build.gradle). */
    public static final String MANIFEST_RESOURCE = "utd_build_provenance.properties";

    /** Schema version for the provenance record itself. */
    public static final int PROVENANCE_SCHEMA_VERSION = 1;

    /**
     * Live integration cadence in server ticks ({@code TensionServerTick} integrates when
     * {@code tickCounter % 5 == 0}).
     */
    public static final int INTEGRATION_CADENCE_TICKS = 5;

    /**
     * Sentinel written for any identity field that could not be determined. It is a reserved
     * value in this schema; a field is never silently replaced with a plausible default.
     */
    static final String UNAVAILABLE = "unavailable";

    /**
     * Classes that contribute directly to the active depth derivative or its inputs.
     * Paths are classpath entry names, resolved from the loaded artifact.
     */
    public static final List<String> ACTIVE_PATH_CLASSES = List.of(
        "com/utdmod/tension/ChunkTensionData.class",
        "com/utdmod/tension/SubstrateState.class",
        "com/utdmod/tension/FieldDerivative.class",
        "com/utdmod/tension/SpatialStencil.class",
        "com/utdmod/tension/ParameterSet.class",
        "com/utdmod/tension/RegionalBaseline.class",
        "com/utdmod/tension/SubstrateTransport.class"
    );

    private static volatile Map<String, Object> cachedRecord;
    private static volatile String cachedConfigHash;

    private SessionProvenance() {}

    /**
     * Returns the immutable provenance record for the current JVM session, computing it once.
     * Repeated calls return the identical cached instance — the record cannot change midway
     * through a session. Use {@link #hasEffectiveConfigDrifted()} to detect a mid-session
     * configuration change.
     */
    public static synchronized Map<String, Object> capture() {
        if (cachedRecord == null) {
            String runtimeVersion = runtimeModVersion();
            cachedRecord = build(
                readManifest(SessionProvenance.class.getClassLoader()),
                runtimeVersion,
                detectLoadedArtifact(),
                loadedClassFingerprints(),
                runtimeEnvironment(runtimeVersion),
                effectiveConfigSection());
            cachedConfigHash = hashOf(configSubset(effectiveConfigSection()));
        }
        return cachedRecord;
    }

    /** Clears the per-session cache (test helper and explicit session reset). */
    public static synchronized void resetCache() {
        cachedRecord = null;
        cachedConfigHash = null;
    }

    /**
     * True when the live effective model configuration no longer matches the configuration
     * frozen into the provenance record (e.g. a coupling preset was applied after session
     * start). Used to emit an explicit integrity warning rather than silently diverging.
     */
    public static synchronized boolean hasEffectiveConfigDrifted() {
        if (cachedRecord == null || cachedConfigHash == null) {
            return false;
        }
        return !cachedConfigHash.equals(hashOf(configSubset(effectiveConfigSection())));
    }

    // ------------------------------------------------------------------
    // Assembly (pure with respect to its arguments — unit-testable headlessly)
    // ------------------------------------------------------------------

    /**
     * Assembles the provenance record from already-collected inputs. Deliberately free of
     * Fabric/Minecraft types so the assembly and mismatch logic can be exercised in tests.
     *
     * <p>Every section is scanned for the {@link #UNAVAILABLE} sentinel after assembly; the
     * resulting {@code unavailable} list is what gates {@code provenance_complete} and
     * {@code provenance_verified}. A missing field therefore can never read as complete.
     *
     * @param manifest            parsed build manifest, or {@code null} when absent
     * @param runtimeVersion      version reported by the loaded mod metadata, or {@code null}
     * @param artifact            loaded-artifact descriptor (see {@link #detectLoadedArtifact()})
     * @param classFingerprints   loaded class SHA-256 map (may be empty)
     * @param runtimeEnvironment  runtime environment section (see {@link #runtimeEnvironment(String)})
     * @param effectiveConfig     effective runtime configuration section
     */
    public static Map<String, Object> build(Map<String, String> manifest,
                                            String runtimeVersion,
                                            Map<String, Object> artifact,
                                            Map<String, String> classFingerprints,
                                            Map<String, Object> runtimeEnvironment,
                                            Map<String, Object> effectiveConfig) {
        Map<String, Object> record = new LinkedHashMap<>();
        record.put("event", "semantic_provenance");
        record.put("provenance_schema_version", PROVENANCE_SCHEMA_VERSION);

        // ---- A. Source identity ----
        boolean manifestPresent = manifest != null && !manifest.isEmpty();
        Map<String, Object> source = new LinkedHashMap<>();
        source.put("manifest_present", manifestPresent);
        if (manifestPresent) {
            source.put("git_commit", valueOrUnavailable(manifest.get("git.commit")));
            source.put("git_branch", valueOrUnavailable(manifest.get("git.branch")));
            source.put("git_dirty", valueOrUnavailable(manifest.get("git.dirty")));
            source.put("git_dirty_tree", valueOrUnavailable(manifest.get("git.dirty.tree")));
            source.put("source_fingerprint", valueOrUnavailable(manifest.get("source.fingerprint")));
            source.put("source_file_count", valueOrUnavailable(manifest.get("source.file.count")));
            source.put("build_timestamp", valueOrUnavailable(manifest.get("build.timestamp")));
            source.put("build_id", valueOrUnavailable(manifest.get("build.id")));
            source.put("utd_version", valueOrUnavailable(manifest.get("utd.version")));
        }
        record.put("source", source);

        // ---- B. Executable identity ----
        Map<String, Object> executable = new LinkedHashMap<>();
        if (artifact == null) {
            executable.put("loaded_artifact_type", UNAVAILABLE);
        } else {
            executable.putAll(artifact);
        }
        if (classFingerprints == null || classFingerprints.isEmpty()) {
            executable.put("loaded_class_sha256", Map.of());
        } else {
            executable.put("loaded_class_sha256", new TreeMap<>(classFingerprints));
        }
        record.put("executable", executable);

        // ---- C. Runtime environment ----
        Map<String, Object> runtime = runtimeEnvironment == null ? new LinkedHashMap<>() : runtimeEnvironment;
        record.put("runtime", runtime);

        // ---- D. Effective model configuration ----
        Map<String, Object> config = effectiveConfig == null ? new LinkedHashMap<>() : effectiveConfig;
        record.put("config", config);

        // ---- Cross-checks / integrity ----
        String manifestVersion = manifest == null ? null : manifest.get("utd.version");
        boolean versionMatches = manifestPresent && manifestVersion != null
            && runtimeVersion != null && manifestVersion.equals(runtimeVersion);
        record.put("manifest_version_matches_runtime", versionMatches);
        if (manifestPresent && !versionMatches) {
            record.put("integrity_warning",
                "manifest utd.version=" + manifestVersion + " does not match loaded mod version=" + runtimeVersion);
        }

        // Class fingerprint comparison
        String classFingerprintComparison;
        if (manifest != null && manifest.containsKey("class.hash.stage")) {
            String stage = manifest.get("class.hash.stage");
            if ("runtime_loaded".equals(stage)) {
                // Build manifest indicates runtime-loaded stage, but build-time fingerprints
                // are not stored in the manifest. Runtime fingerprints are computed but cannot
                // be compared against a build-time baseline.
                classFingerprintComparison = "COMPARISON_NOT_POSSIBLE";
                record.put("class_fingerprint_comparison", classFingerprintComparison);
                record.put("class_fingerprint_reason",
                    "Build manifest class.hash.stage=runtime_loaded but build-time fingerprints not stored");
            } else {
                classFingerprintComparison = "COMPARISON_NOT_POSSIBLE";
                record.put("class_fingerprint_comparison", classFingerprintComparison);
                record.put("class_fingerprint_reason",
                    "Build manifest class.hash.stage=" + stage + " (unexpected value)");
            }
        } else if (manifest == null) {
            classFingerprintComparison = "BUILD_FINGERPRINT_MISSING";
            record.put("class_fingerprint_comparison", classFingerprintComparison);
        } else {
            classFingerprintComparison = "COMPARISON_NOT_POSSIBLE";
            record.put("class_fingerprint_comparison", classFingerprintComparison);
            record.put("class_fingerprint_reason",
                "Build manifest does not contain class.hash.stage field");
        }

        // ---- Explicit unavailability (never silently defaulted) ----
        List<String> unavailable = new ArrayList<>();
        if (!manifestPresent) {
            unavailable.add("source.manifest");
        }
        if (classFingerprints == null || classFingerprints.isEmpty()) {
            unavailable.add("executable.loaded_class_sha256");
        }
        if (!"MATCH".equals(classFingerprintComparison) && !"MISMATCH".equals(classFingerprintComparison)) {
            unavailable.add("executable.class_fingerprint_comparison");
        }
        collectUnavailable("source", source, unavailable);
        collectUnavailable("executable", executable, unavailable);
        collectUnavailable("runtime", runtime, unavailable);
        collectUnavailable("config", config, unavailable);

        record.put("unavailable", List.copyOf(unavailable));
        record.put("capture_failures", List.of());
        // A record is "complete" only when every required identity field was obtained.
        record.put("provenance_complete", unavailable.isEmpty());
        // "Verified" additionally requires an independent cross-check (manifest ↔ loaded version).
        record.put("provenance_verified", unavailable.isEmpty() && versionMatches);
        return record;
    }

    // ------------------------------------------------------------------
    // Live collectors (Fabric / runtime dependent; all failures are explicit)
    // ------------------------------------------------------------------

    /** Parses the build manifest from the given class loader, or returns null when absent. */
    public static Map<String, String> readManifest(ClassLoader loader) {
        if (loader == null) {
            return null;
        }
        try (InputStream in = loader.getResourceAsStream(MANIFEST_RESOURCE)) {
            if (in == null) {
                return null;
            }
            Properties props = new Properties();
            props.load(in);
            Map<String, String> out = new LinkedHashMap<>();
            for (String key : props.stringPropertyNames()) {
                out.put(key, props.getProperty(key));
            }
            return out;
        } catch (Exception e) {
            return null;
        }
    }

    /** Loaded mod version from Fabric metadata, or null when unavailable. */
    private static String runtimeModVersion() {
        return modVersion("utdmod");
    }

    private static String modVersion(String modId) {
        try {
            Optional<ModContainer> container = FabricLoader.getInstance().getModContainer(modId);
            if (container.isEmpty()) {
                return null;
            }
            ModMetadata metadata = container.get().getMetadata();
            return metadata == null ? null : metadata.getVersion().getFriendlyString();
        } catch (Throwable ignored) {
            return null;
        }
    }

    /**
     * Describes the artifact actually loaded by the runtime, using the Fabric mod origin
     * (not the filesystem path of any jar that merely happens to exist).
     */
    public static Map<String, Object> detectLoadedArtifact() {
        Map<String, Object> out = new LinkedHashMap<>();
        try {
            Optional<ModContainer> container = FabricLoader.getInstance().getModContainer("utdmod");
            if (container.isEmpty()) {
                out.put("loaded_artifact_type", "unavailable");
                out.put("loaded_artifact_reason", "mod container 'utdmod' not found");
                return out;
            }
            List<Path> paths = container.get().getOrigin().getPaths();
            if (paths == null || paths.isEmpty()) {
                out.put("loaded_artifact_type", "unavailable");
                out.put("loaded_artifact_reason", "mod origin exposed no paths");
                return out;
            }
            Path first = paths.get(0);
            out.put("loaded_artifact_path", first.toAbsolutePath().toString());
            out.put("loaded_artifact_count", paths.size());
            if (Files.isRegularFile(first)) {
                out.put("loaded_artifact_type", "file");
                out.put("loaded_artifact_filename", first.getFileName().toString());
                String hash = sha256File(first);
                out.put("running_jar_sha256", hash != null ? hash : "unavailable");
                if (hash == null) {
                    out.put("loaded_artifact_reason", "hashing the loaded file failed");
                }
            } else if (Files.isDirectory(first)) {
                // Development environment: the runtime loads class directories, not a jar.
                out.put("loaded_artifact_type", "directory");
                out.put("running_jar_sha256", "unavailable");
                out.put("loaded_artifact_reason",
                    "runtime loaded class directories (development environment); no single jar is loaded");
            } else {
                out.put("loaded_artifact_type", "unavailable");
                out.put("loaded_artifact_reason", "loaded artifact path is neither a file nor a directory");
            }
        } catch (Throwable t) {
            out.put("loaded_artifact_type", "unavailable");
            out.put("loaded_artifact_reason", "artifact detection failed: " + t.getClass().getSimpleName());
        }
        return out;
    }

    /**
     * SHA-256 of the loaded bytecode for each class on the active substrate update path.
     * These bytes are the ones the JVM actually executed, so they identify the running
     * implementation regardless of how the artifact was assembled.
     */
    public static Map<String, String> loadedClassFingerprints() {
        Map<String, String> out = new TreeMap<>();
        ClassLoader loader = SessionProvenance.class.getClassLoader();
        for (String entry : ACTIVE_PATH_CLASSES) {
            try (InputStream in = loader.getResourceAsStream(entry)) {
                if (in == null) {
                    out.put(entry, "unavailable");
                    continue;
                }
                out.put(entry, sha256Bytes(in.readAllBytes()));
            } catch (Exception e) {
                out.put(entry, "unavailable");
            }
        }
        return out;
    }

    /** Collects the runtime environment section; unresolvable fields carry the sentinel. */
    static Map<String, Object> runtimeEnvironment(String runtimeVersion) {
        Map<String, Object> runtime = new LinkedHashMap<>();
        runtime.put("minecraft_version", valueOrUnavailable(modVersion("minecraft")));
        runtime.put("fabric_loader_version", valueOrUnavailable(modVersion("fabricloader")));
        runtime.put("fabric_api_version", valueOrUnavailable(modVersion("fabric-api")));
        runtime.put("java_version", valueOrUnavailable(System.getProperty("java.version")));
        runtime.put("java_vendor", valueOrUnavailable(System.getProperty("java.vendor")));
        runtime.put("os_name", valueOrUnavailable(System.getProperty("os.name")));
        runtime.put("os_arch", valueOrUnavailable(System.getProperty("os.arch")));
        runtime.put("utd_runtime_version", valueOrUnavailable(runtimeVersion));
        // Reported separately from the jar's declared metadata so a mismatch is visible.
        runtime.put("utd_mod_metadata_version", valueOrUnavailable(modVersion("utdmod")));
        return runtime;
    }

    /**
     * Captures the effective runtime model configuration: the values actually consumed by the
     * active update path, alongside the declared config values and the override state so that
     * declared / effective / constructor-default / override can be distinguished.
     */
    public static Map<String, Object> effectiveConfigSection() {
        ParameterSet p = ParameterSet.runtime();
        Map<String, Object> c = new LinkedHashMap<>();
        c.put("substrate_gameplay_tuning_enabled", UTDConfig.substrateGameplayTuningEnabled);
        c.put("config_overrides_applied", UTDConfig.substrateGameplayTuningEnabled);
        c.put("runtime_mode", UTDConfig.substrateGameplayTuningEnabled ? "TUNED" : "LAB");
        c.put("integration_dt_seconds", ParameterSet.INTEGRATION_DT_SECONDS);
        c.put("integration_cadence_ticks", INTEGRATION_CADENCE_TICKS);

        // Depth derivative (effective values).
        c.put("effective_depthMaximum", p.depthMaximum);
        c.put("effective_depthCapacityFromMemory", p.depthCapacityFromMemory);
        c.put("effective_v2ClampMax", p.v2ClampMax);
        c.put("effective_depthErosionGain", p.depthErosionGain);
        c.put("effective_v3FieldDepthDecay", p.v3FieldDepthDecay);
        c.put("effective_depthSelfDamping", p.depthSelfDamping);
        c.put("effective_v3FieldDepthDiffusionGain", p.v3FieldDepthDiffusionGain);
        c.put("effective_depthLedgerActivationGain", p.depthLedgerActivationGain);
        c.put("effective_depthLedgerMemoryGain", p.depthLedgerMemoryGain);
        c.put("effective_depthLedgerFlowGain", p.depthLedgerFlowGain);
        c.put("effective_depthLedgerAspectGain", p.depthLedgerAspectGain);
        c.put("effective_depthLedgerOrganizationGain", p.depthLedgerOrganizationGain);
        c.put("effective_depthLedgerBaselineGain", p.depthLedgerBaselineGain);
        c.put("effective_activationExposureTauSeconds", p.activationExposureTauSeconds);
        c.put("effective_flowExposureTauSeconds", p.flowExposureTauSeconds);

        // Inputs to the derivative / ledger.
        c.put("effective_v2TransportGain", p.v2TransportGain);
        c.put("effective_v3DepthTransportGain", p.v3DepthTransportGain);
        c.put("effective_v3FieldDepthEffectK", p.v3FieldDepthEffectK);
        c.put("effective_baselineAspectHistoryWeight", p.baselineAspectHistoryWeight);
        c.put("effective_baselineRegionRadius", p.baselineRegionRadius);
        c.put("effective_aspectSusceptibilityGain", p.aspectSusceptibilityGain);
        c.put("effective_sResistanceRho", p.sResistanceRho);
        c.put("effective_sBurstEwmaTauSeconds", p.sBurstEwmaTauSeconds);
        c.put("effective_memoryQualificationSeconds", p.memoryQualificationSeconds);
        c.put("effective_memoryFormationRampSeconds", p.memoryFormationRampSeconds);

        // Declared config-file values (may differ from effective in LAB mode).
        Map<String, Object> declared = new LinkedHashMap<>();
        declared.put("substrateTransportGain", UTDConfig.substrateTransportGain);
        declared.put("substrateFieldDepthGain", UTDConfig.substrateFieldDepthGain);
        declared.put("substrateFieldDepthDecay", UTDConfig.substrateFieldDepthDecay);
        declared.put("substrateFieldDepthRadius", UTDConfig.substrateFieldDepthRadius);
        declared.put("substrateFieldDepthEffectK", UTDConfig.substrateFieldDepthEffectK);
        declared.put("substrateClampMax", UTDConfig.substrateClampMax);
        declared.put("modalEnabled", UTDConfig.modalEnabled);
        declared.put("semanticTelemetryEnabled", UTDConfig.semanticTelemetryEnabled);
        declared.put("semanticTelemetryPersist", UTDConfig.semanticTelemetryPersist);
        c.put("declared_config_values", declared);
        return c;
    }

    // ------------------------------------------------------------------
    // Helpers
    // ------------------------------------------------------------------

    /** Stable subset of the config section used for drift detection (ignores exposure filters). */
    private static Map<String, Object> configSubset(Map<String, Object> config) {
        Map<String, Object> subset = new TreeMap<>();
        for (Map.Entry<String, Object> e : config.entrySet()) {
            if (e.getValue() instanceof Number || e.getValue() instanceof Boolean || e.getValue() instanceof String) {
                subset.put(e.getKey(), e.getValue());
            }
        }
        return subset;
    }

    private static String hashOf(Map<String, Object> map) {
        StringBuilder sb = new StringBuilder();
        for (Map.Entry<String, Object> e : new TreeMap<>(map).entrySet()) {
            sb.append(e.getKey()).append('=').append(e.getValue()).append('\n');
        }
        return sha256Bytes(sb.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
    }

    /** Returns the value, or the {@link #UNAVAILABLE} sentinel when it is null/blank. */
    private static Object valueOrUnavailable(String value) {
        return value == null || value.isBlank() ? UNAVAILABLE : value;
    }

    /** Adds {@code prefix.key} for every entry holding the sentinel, recursing into maps. */
    private static void collectUnavailable(String prefix, Map<?, ?> section, List<String> out) {
        if (section == null) {
            return;
        }
        for (Map.Entry<?, ?> e : section.entrySet()) {
            String key = prefix + "." + e.getKey();
            Object v = e.getValue();
            if (UNAVAILABLE.equals(v)) {
                out.add(key);
            } else if (v instanceof Map<?, ?> nested) {
                collectUnavailable(key, nested, out);
            }
        }
    }

    static String sha256File(Path path) {
        try (InputStream in = Files.newInputStream(path)) {
            return sha256Bytes(in.readAllBytes());
        } catch (Exception e) {
            return null;
        }
    }

    static String sha256Bytes(byte[] bytes) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(bytes);
            StringBuilder sb = new StringBuilder(hash.length * 2);
            for (byte b : hash) {
                sb.append(Character.forDigit((b >> 4) & 0xF, 16));
                sb.append(Character.forDigit(b & 0xF, 16));
            }
            return sb.toString();
        } catch (Exception e) {
            return null;
        }
    }
}
