package com.utdmod.experiment.harness;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Writes the two Phase 5 artifacts for a completed experiment:
 *
 * <ul>
 *   <li>{@code logs/utd_harness/<experimentId>/record.json} — machine-readable record
 *   <li>{@code logs/utd_harness/<experimentId>/report.md} — human-readable report
 * </ul>
 *
 * <p>Written next to, not instead of, the existing {@code logs/utd_experiments} telemetry produced
 * by {@code ExperimentLogger}. The harness reuses the existing telemetry systems; these files are
 * the experiment-level analysis layer.
 */
public final class HarnessArtifacts {

  public static final String ROOT = "logs/utd_harness";

  private HarnessArtifacts() {}

  public static Path directory(String experimentId) {
    return Paths.get(ROOT, sanitize(experimentId));
  }

  /** Writes both artifacts and returns the experiment directory. */
  public static Path write(HarnessRecord record, Map<String, Object> analysis) throws IOException {
    Path dir = directory(record.experimentId());
    Files.createDirectories(dir);

    Map<String, Object> machine = new LinkedHashMap<>();
    machine.put("record", record.toMap());
    machine.put("analysis", analysis);

    writeString(dir.resolve("record.json"), HarnessJson.write(machine));
    writeString(dir.resolve("report.md"), HarnessReportWriter.write(record, analysis));
    return dir;
  }

  private static void writeString(Path path, String content) throws IOException {
    Files.write(path, content.getBytes(StandardCharsets.UTF_8));
  }

  private static String sanitize(String id) {
    return id.replaceAll("[^a-zA-Z0-9._\\-]", "_");
  }
}
