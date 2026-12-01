package com.utdmod.reference.experiment;

import com.utdmod.reference.util.SimpleProperties;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Canonical 15-point experiment specification (Phase 3F/3H).
 *
 * <p>The 15 points are:
 * <ol>
 *   <li>identity and class</li>
 *   <li>question</li>
 *   <li>hypothesis</li>
 *   <li>null / baseline</li>
 *   <li>independent variables</li>
 *   <li>controls</li>
 *   <li>initial conditions</li>
 *   <li>schedule</li>
 *   <li>duration and cadence</li>
 *   <li>grid and loaded set</li>
 *   <li>parameters</li>
 *   <li>replication and seed</li>
 *   <li>observables</li>
 *   <li>analysis and acceptance / failure / inconclusive criteria</li>
 *   <li>required mechanisms and limitations</li>
 * </ol>
 *
 * <p>Machine-readable keys duplicate only what the framework must validate: id, family, class,
 * readiness, runner, config, seed, replication, required mechanisms, runtime dependency,
 * parameter overrides and class justification.
 */
public final class ExperimentSpec {
    public static final int POINT_COUNT = 15;
    public static final String READY = "READY";
    public static final String BLOCKED = "BLOCKED";
    public static final String NOT_IMPLEMENTED = "NOT_IMPLEMENTED";
    public static final Set<String> READINESS_VALUES =
        Set.of(READY, BLOCKED, NOT_IMPLEMENTED);
    public static final Set<String> CONFIG_KINDS =
        Set.of("reference_config", "fixture_directory", "catalog");

    private static final Pattern ID_PATTERN = Pattern.compile("F\\d{2}");

    public final String id;
    public final String family;
    public final ExperimentClass experimentClass;
    public final String readiness;
    public final String readinessScope;
    public final String runner;
    public final String configKind;
    public final String configPath;
    public final String seed;
    public final int replication;
    public final String runtimeDependency;
    public final String classJustification;
    public final List<String> parameterOverrides;
    public final List<String> requiredMechanisms;
    public final Map<Integer, String> points;
    public final Path specPath;

    private ExperimentSpec(String id, String family, ExperimentClass experimentClass,
                           String readiness, String readinessScope, String runner,
                           String configKind, String configPath, String seed, int replication,
                           String runtimeDependency, String classJustification,
                           List<String> parameterOverrides, List<String> requiredMechanisms,
                           Map<Integer, String> points, Path specPath) {
        this.id = id;
        this.family = family;
        this.experimentClass = experimentClass;
        this.readiness = readiness;
        this.readinessScope = readinessScope;
        this.runner = runner;
        this.configKind = configKind;
        this.configPath = configPath;
        this.seed = seed;
        this.replication = replication;
        this.runtimeDependency = runtimeDependency;
        this.classJustification = classJustification;
        this.parameterOverrides = parameterOverrides;
        this.requiredMechanisms = requiredMechanisms;
        this.points = points;
        this.specPath = specPath;
    }

    public static ExperimentSpec load(Path specPath) throws IOException {
        SimpleProperties props = SimpleProperties.load(specPath);
        Map<Integer, String> points = new LinkedHashMap<>();
        for (int i = 1; i <= POINT_COUNT; i++) {
            points.put(i, props.scalar("point" + i, ""));
        }
        return new ExperimentSpec(
            props.scalar("id", "").trim(),
            props.scalar("family", "").trim(),
            ExperimentClass.parse(props.scalar("experiment.class", "")),
            props.scalar("readiness", "").trim().toUpperCase(java.util.Locale.ROOT),
            props.scalar("readiness.scope", "").trim(),
            props.scalar("runner", "").trim(),
            props.scalar("config.kind", "").trim(),
            props.scalar("config.path", "").trim(),
            props.scalar("seed", "").trim(),
            props.integer("replication", 0),
            props.scalar("runtime.dependency", "").trim(),
            props.scalar("class.justification", "").trim(),
            csvList(props.scalar("parameter.overrides", "")),
            csvList(props.scalar("required.mechanisms", "")),
            points,
            specPath.toAbsolutePath().normalize());
    }

    private static List<String> csvList(String value) {
        List<String> out = new ArrayList<>();
        if (value == null || value.isBlank()) {
            return out;
        }
        for (String token : value.split(",")) {
            String t = token.trim();
            if (!t.isEmpty()) {
                out.add(t);
            }
        }
        return out;
    }

    public String point(int index) {
        return points.getOrDefault(index, "");
    }

    public Path resolvedConfig(Path root) {
        return root.resolve(configPath).normalize();
    }

    /** Validation problems; empty means the specification is complete and internally consistent. */
    public List<String> problems(Path root) {
        List<String> problems = new ArrayList<>();
        if (!ID_PATTERN.matcher(id).matches()) {
            problems.add("id must match Fnn: " + id);
        }
        if (family.isBlank()) {
            problems.add("family is required");
        } else if (!family.startsWith(id + "_")) {
            problems.add("family must start with '" + id + "_': " + family);
        }
        if (!READINESS_VALUES.contains(readiness)) {
            problems.add("readiness must be READY|BLOCKED|NOT_IMPLEMENTED: " + readiness);
        }
        if (readinessScope.isBlank()) {
            problems.add("readiness.scope is required (state exactly what is ready or blocked)");
        }
        for (int i = 1; i <= POINT_COUNT; i++) {
            if (point(i).isBlank()) {
                problems.add("point" + i + " is required");
            }
        }
        if (seed.isBlank()) {
            problems.add("seed is required (use 'none' for deterministic no-randomness runs)");
        }
        if (replication < 1) {
            problems.add("replication must be >= 1");
        }
        if (runner.isBlank()) {
            problems.add("runner is required");
        }
        if (!CONFIG_KINDS.contains(configKind)) {
            problems.add("config.kind must be reference_config|fixture_directory|catalog: " + configKind);
        }
        if (configPath.isBlank()) {
            problems.add("config.path is required");
        } else {
            Path config = resolvedConfig(root);
            if (!Files.exists(config)) {
                problems.add("config.path does not exist: " + configPath);
            } else if ("reference_config".equals(configKind) && !Files.isRegularFile(config)) {
                problems.add("reference_config config.path must be a file: " + configPath);
            } else if ("fixture_directory".equals(configKind) && !Files.isDirectory(config)) {
                problems.add("fixture_directory config.path must be a directory: " + configPath);
            } else if ("catalog".equals(configKind) && !Files.isRegularFile(config)) {
                problems.add("catalog config.path must be a file: " + configPath);
            }
        }
        if (requiredMechanisms.isEmpty()) {
            problems.add("required.mechanisms is required");
        }
        if (classJustification.isBlank()) {
            problems.add("class.justification is required");
        }
        switch (experimentClass) {
            case CLASS_A -> {
                if (!parameterOverrides.isEmpty()) {
                    problems.add("CLASS_A must not declare parameter.overrides");
                }
            }
            case CLASS_B -> {
                if (parameterOverrides.isEmpty()) {
                    problems.add("CLASS_B must declare at least one parameter.override");
                }
            }
            case CLASS_C -> {
                // Exploratory experiments may or may not override; no extra requirement.
            }
            case CLASS_D -> {
                if (runtimeDependency.isBlank()) {
                    problems.add("CLASS_D must declare runtime.dependency");
                }
            }
        }
        return problems;
    }

    public Set<String> mechanismSet() {
        return new LinkedHashSet<>(requiredMechanisms);
    }
}
