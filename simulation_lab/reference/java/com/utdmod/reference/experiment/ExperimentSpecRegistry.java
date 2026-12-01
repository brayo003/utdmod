package com.utdmod.reference.experiment;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Stream;

/**
 * Discovers the F01–F14 experiment specifications.
 *
 * <p>A family specification lives at
 * {@code simulation_lab/reference/experiments/<family>/experiment.properties}. The registry never
 * executes a family; it only loads and orders the specifications.
 */
public final class ExperimentSpecRegistry {
    public static final List<String> EXPECTED_IDS = List.of(
        "F01", "F02", "F03", "F04", "F05", "F06", "F07",
        "F08", "F09", "F10", "F11", "F12", "F13", "F14");

    private ExperimentSpecRegistry() {}

    public static List<ExperimentSpec> scan(Path root) throws IOException {
        Path experimentsDir = root.resolve("simulation_lab/reference/experiments");
        if (!Files.isDirectory(experimentsDir)) {
            throw new IOException("experiment directory not found: " + experimentsDir);
        }
        List<Path> specFiles = new ArrayList<>();
        try (Stream<Path> stream = Files.list(experimentsDir)) {
            stream.filter(Files::isDirectory)
                .map(dir -> dir.resolve("experiment.properties"))
                .filter(Files::isRegularFile)
                .sorted()
                .forEach(specFiles::add);
        }
        List<ExperimentSpec> specs = new ArrayList<>();
        for (Path specFile : specFiles) {
            specs.add(ExperimentSpec.load(specFile));
        }
        specs.sort((a, b) -> a.id.compareTo(b.id));
        return List.copyOf(specs);
    }

    /** Duplicate ids, missing expected ids and unexpected ids. */
    public static List<String> coverageProblems(List<ExperimentSpec> specs) {
        List<String> problems = new ArrayList<>();
        Map<String, Integer> counts = new TreeMap<>();
        for (ExperimentSpec spec : specs) {
            counts.merge(spec.id, 1, Integer::sum);
        }
        for (String id : EXPECTED_IDS) {
            Integer count = counts.get(id);
            if (count == null) {
                problems.add("missing experiment specification for " + id);
            } else if (count > 1) {
                problems.add("duplicate experiment specification for " + id
                    + " (" + count + " specifications)");
            }
        }
        for (String id : counts.keySet()) {
            if (!EXPECTED_IDS.contains(id)) {
                problems.add("unexpected experiment specification id: " + id);
            }
        }
        if (specs.size() != EXPECTED_IDS.size()) {
            problems.add("expected " + EXPECTED_IDS.size() + " specifications, found " + specs.size());
        }
        return problems;
    }

    public static Map<String, ExperimentSpec> byId(List<ExperimentSpec> specs) {
        Map<String, ExperimentSpec> out = new LinkedHashMap<>();
        for (ExperimentSpec spec : specs) {
            out.put(spec.id, spec);
        }
        return out;
    }
}
