package com.utdmod.reference.experiment;

import com.utdmod.reference.Hashing;
import com.utdmod.reference.ParameterSnapshot;
import com.utdmod.reference.ReferenceConfig;
import com.utdmod.reference.util.SimpleProperties;
import com.utdmod.tension.ParameterSet;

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
 * Reproducibility manifest for one F01–F14 specification (Phase 3F).
 *
 * <p>Records the exact contract, specification, configuration, initial-condition, schedule and
 * effective-parameter hashes, plus framework version, seed, replication and verification status.
 * A manifest never claims that a scientific sweep ran: {@code output.hash = not_run} and
 * {@code sweep.status = NOT_RUN} are written by the framework, which only validates definitions.
 */
public final class ExperimentRunManifest {
    public static final String FRAMEWORK_VERSION = "phase3-framework-v1";
    public static final String NOT_RUN = "not_run";
    public static final String NOT_APPLICABLE = "not_applicable";
    public static final String VERIFICATION_STATUS = "SPEC_VALIDATED_NO_SWEEP";

    private static final Set<String> INITIAL_KEYS = Set.of(
        "grid.width", "grid.height", "grid.loaded",
        "initial.default", "initial.materialize", "initial.cell", "initial.timers");
    private static final Set<String> SCHEDULE_KEYS = Set.of(
        "ticks", "integration.every", "snapshot.mode", "modal.enabled",
        "input", "input.range", "input.series", "aspect");

    public final String id;
    public final String family;
    public final String experimentClass;
    public final String declaredReadiness;
    public final String effectiveReadiness;
    public final String runner;
    public final String configKind;
    public final String configPath;
    public final String seed;
    public final int replication;
    public final String contractHash;
    public final String specHash;
    public final String configHash;
    public final String initialHash;
    public final String scheduleHash;
    public final String parameterHash;
    public final String outputHash;
    public final String verificationStatus;
    public final List<String> parameterOverrides;
    public final List<String> requiredMechanisms;

    private ExperimentRunManifest(String id, String family, String experimentClass,
                                  String declaredReadiness, String effectiveReadiness,
                                  String runner, String configKind, String configPath,
                                  String seed, int replication, String contractHash,
                                  String specHash, String configHash, String initialHash,
                                  String scheduleHash, String parameterHash, String outputHash,
                                  String verificationStatus, List<String> parameterOverrides,
                                  List<String> requiredMechanisms) {
        this.id = id;
        this.family = family;
        this.experimentClass = experimentClass;
        this.declaredReadiness = declaredReadiness;
        this.effectiveReadiness = effectiveReadiness;
        this.runner = runner;
        this.configKind = configKind;
        this.configPath = configPath;
        this.seed = seed;
        this.replication = replication;
        this.contractHash = contractHash;
        this.specHash = specHash;
        this.configHash = configHash;
        this.initialHash = initialHash;
        this.scheduleHash = scheduleHash;
        this.parameterHash = parameterHash;
        this.outputHash = outputHash;
        this.verificationStatus = verificationStatus;
        this.parameterOverrides = List.copyOf(parameterOverrides);
        this.requiredMechanisms = List.copyOf(requiredMechanisms);
    }

    public static ExperimentRunManifest build(Path root, ExperimentSpec spec,
                                              String contractHash) throws Exception {
        Path config = spec.resolvedConfig(root);
        boolean isFile = Files.isRegularFile(config);
        SimpleProperties props = isFile ? SimpleProperties.load(config) : null;

        String configHash = hashPath(config);
        String initialHash = props == null ? NOT_APPLICABLE : sectionHash(props, INITIAL_KEYS);
        String scheduleHash = props == null ? NOT_APPLICABLE : sectionHash(props, SCHEDULE_KEYS);
        String parameterHash = parameterHash(spec);

        return new ExperimentRunManifest(
            spec.id,
            spec.family,
            spec.experimentClass.name(),
            spec.readiness,
            spec.readiness,
            spec.runner,
            spec.configKind,
            spec.configPath,
            spec.seed,
            spec.replication,
            contractHash,
            Hashing.sha256(spec.specPath),
            configHash,
            initialHash,
            scheduleHash,
            parameterHash,
            NOT_RUN,
            VERIFICATION_STATUS,
            spec.parameterOverrides,
            spec.requiredMechanisms);
    }

    /** Rebuild with the readiness computed by the framework (declared readiness is retained). */
    public ExperimentRunManifest withEffectiveReadiness(String readiness) {
        return new ExperimentRunManifest(id, family, experimentClass, declaredReadiness,
            readiness, runner, configKind, configPath, seed, replication, contractHash,
            specHash, configHash, initialHash, scheduleHash, parameterHash, outputHash,
            verificationStatus, parameterOverrides, requiredMechanisms);
    }

    public ExperimentRunManifest withOutput(String hash, String status) {
        return new ExperimentRunManifest(id, family, experimentClass, declaredReadiness,
            effectiveReadiness, runner, configKind, configPath, seed, replication, contractHash,
            specHash, configHash, initialHash, scheduleHash, parameterHash, hash, status,
            parameterOverrides, requiredMechanisms);
    }

    /** Effective parameter hash, using the guarded session when the family declares overrides. */
    private static String parameterHash(ExperimentSpec spec) throws Exception {
        boolean mayOverride = spec.experimentClass == ExperimentClass.CLASS_B
            || (spec.experimentClass == ExperimentClass.CLASS_C
                && !spec.parameterOverrides.isEmpty());
        if (!mayOverride) {
            return ParameterSnapshot.hash(ParameterSet.runtime());
        }
        Map<String, String> overrides =
            ParameterOverrideSession.parse(spec.parameterOverrides);
        try (ParameterOverrideSession session =
                 ParameterOverrideSession.open(ExperimentClass.CLASS_B, overrides)) {
            return ParameterSnapshot.hash(session.active());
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

    /** Deterministic hash of a file or directory tree (relative path + content hash, sorted). */
    public static String hashPath(Path path) throws IOException {
        if (Files.isRegularFile(path)) {
            return Hashing.sha256(path);
        }
        if (!Files.isDirectory(path)) {
            throw new IOException("cannot hash missing path: " + path);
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

    public Map<String, String> properties() {
        Map<String, String> out = new LinkedHashMap<>();
        out.put("manifest.version", "1");
        out.put("framework.version", FRAMEWORK_VERSION);
        out.put("experiment.id", id);
        out.put("experiment.family", family);
        out.put("experiment.class", experimentClass);
        out.put("readiness.declared", declaredReadiness);
        out.put("readiness.effective", effectiveReadiness);
        out.put("runner", runner);
        out.put("config.kind", configKind);
        out.put("config.path", configPath);
        out.put("seed", seed);
        out.put("replication", Integer.toString(replication));
        out.put("contract.hash", contractHash);
        out.put("spec.hash", specHash);
        out.put("config.hash", configHash);
        out.put("initial.hash", initialHash);
        out.put("schedule.hash", scheduleHash);
        out.put("parameter.hash", parameterHash);
        out.put("output.hash", outputHash);
        out.put("verification.status", verificationStatus);
        out.put("sweep.status", "NOT_RUN");
        out.put("required.mechanisms", String.join(",", requiredMechanisms));
        out.put("parameter.overrides", String.join(",", parameterOverrides));
        out.put("point.count", Integer.toString(ExperimentSpec.POINT_COUNT));
        return out;
    }

    public void write(Path target) throws IOException {
        StringBuilder out = new StringBuilder();
        for (Map.Entry<String, String> entry : properties().entrySet()) {
            out.append(entry.getKey()).append(" = ").append(entry.getValue()).append('\n');
        }
        Files.createDirectories(target.getParent());
        Files.writeString(target, out.toString(), StandardCharsets.UTF_8);
    }

    public String summaryRow() {
        return String.join(",", id, family, experimentClass, declaredReadiness,
            effectiveReadiness, seed, Integer.toString(replication), contractHash,
            specHash, configHash, initialHash, scheduleHash, parameterHash, outputHash,
            verificationStatus);
    }

    public static String summaryHeader() {
        return "id,family,class,declared_readiness,effective_readiness,seed,replication,"
            + "contract_hash,spec_hash,config_hash,initial_hash,schedule_hash,parameter_hash,"
            + "output_hash,verification_status\n";
    }

    public static String describe(ExperimentRunManifest manifest) {
        return String.format(Locale.ROOT,
            "%s %s %s readiness=%s parameter=%s",
            manifest.id, manifest.family, manifest.experimentClass,
            manifest.effectiveReadiness, manifest.parameterHash);
    }

    /** Convenience for tests: ensure the configuration parses for reference-config families. */
    public static void requireParses(Path root, ExperimentSpec spec) throws IOException {
        if ("reference_config".equals(spec.configKind)) {
            ReferenceConfig.load(spec.resolvedConfig(root), root);
        }
    }
}
