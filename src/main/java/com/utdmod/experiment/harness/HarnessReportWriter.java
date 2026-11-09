package com.utdmod.experiment.harness;

import java.util.List;
import java.util.Map;

/** Renders a human-readable Markdown report from a record and its analysis. */
public final class HarnessReportWriter {

  private HarnessReportWriter() {}

  @SuppressWarnings("unchecked")
  public static String write(HarnessRecord record, Map<String, Object> analysis) {
    StringBuilder sb = new StringBuilder();
    sb.append("# UTD Experiment Report — ").append(record.experimentId()).append('\n').append('\n');

    HarnessMetadata md = record.metadata;
    sb.append("## Identity\n\n");
    sb.append("| field | value |\n|---|---|\n");
    row(sb, "protocol", md.protocolType.name());
    row(sb, "protocol_id", record.protocolId());
    row(sb, "final_state", record.finalState.name());
    row(sb, "completion_reason", md.completionReason);
    row(sb, "world_seed", md.worldSeed);
    row(sb, "dimension", md.dimensionId);
    row(sb, "minecraft_version", md.minecraftVersion);
    row(sb, "fabric_loader_version", md.fabricLoaderVersion);
    row(sb, "fabric_api_version", md.fabricApiVersion);
    row(sb, "utd_version", md.utdVersion);
    row(sb, "provenance_id", md.provenanceId);
    row(sb, "start_coordinates", md.startX + ", " + md.startY + ", " + md.startZ);
    row(sb, "start_tick", String.valueOf(md.startTick));
    row(sb, "end_tick", String.valueOf(md.endTick));
    sb.append('\n');

    sb.append("## Chunks\n\n");
    sb.append("- target: ").append(HarnessControls.keys(md.targetChunks)).append('\n');
    sb.append("- observation: ").append(HarnessControls.keys(md.observationChunks)).append('\n');
    sb.append("- control: ").append(HarnessControls.keys(md.controlChunks)).append('\n');
    sb.append('\n');

    sb.append("## Intervention\n\n");
    sb.append("```\n").append(HarnessJson.write(record.protocol.get("intervention"))).append("\n```\n\n");
    sb.append("Completion: ").append(analysis.get("intervention_completion")).append("\n\n");

    sb.append("## Initial Substrate State\n\n");
    if (md.initialSubstrateState.isEmpty()) {
      sb.append("_No baseline substrate state captured._\n\n");
    } else {
      for (Map.Entry<String, Map<String, Double>> e : md.initialSubstrateState.entrySet()) {
        sb.append("- `").append(e.getKey()).append("`: ").append(e.getValue()).append('\n');
      }
      sb.append('\n');
    }

    sb.append("## Lifecycle Transitions\n\n");
    sb.append("| from | to | tick | reason |\n|---|---|---|---|\n");
    for (Map<String, Object> t : record.transitions) {
      sb.append("| ").append(t.get("from")).append(" | ").append(t.get("to"))
          .append(" | ").append(t.get("tick")).append(" | ").append(t.get("reason"))
          .append(" |\n");
    }
    sb.append('\n');

    sb.append("## Recovery\n\n");
    sb.append("```\n").append(HarnessJson.write(analysis.get("recovery"))).append("\n```\n\n");

    sb.append("## Intervention vs Control\n\n");
    sb.append("```\n").append(HarnessJson.write(analysis.get("intervention_vs_control")))
        .append("\n```\n\n");

    sb.append("## Spatial Response (by chunk distance from target)\n\n");
    Object spatial = analysis.get("spatial_response");
    if (spatial instanceof Map<?, ?> sm
        && sm.get("by_chunk") instanceof List<?> rows) {
      sb.append("| chunk | role | distance | baseline A | peak A | delta A |\n");
      sb.append("|---|---|---|---|---|---|\n");
      for (Object r : rows) {
        Map<String, Object> row = (Map<String, Object>) r;
        sb.append("| (").append(row.get("chunk_x")).append(',').append(row.get("chunk_z")).append(") | ")
            .append(row.get("role")).append(" | ")
            .append(row.get("distance_from_target_chunks")).append(" | ")
            .append(fmt(row.get("baseline_activation"))).append(" | ")
            .append(fmt(row.get("peak_activation"))).append(" | ")
            .append(fmt(row.get("delta_activation"))).append(" |\n");
      }
    }
    sb.append('\n');

    sb.append("## Missing / Invalid Observations\n\n");
    sb.append("```\n").append(HarnessJson.write(analysis.get("missing_observations")))
        .append("\n```\n\n");

    sb.append("## Reproducibility\n\n");
    sb.append("```\n").append(HarnessJson.write(analysis.get("reproducibility")))
        .append("\n```\n\n");

    sb.append("## Interpretation Notes\n\n");
    sb.append("- ").append(analysis.get("note")).append('\n');
    sb.append("- Missing telemetry is recorded as invalid, never coerced to zero.\n");
    sb.append("- Requested actions are not treated as completed actions.\n");
    return sb.toString();
  }

  private static void row(StringBuilder sb, String k, String v) {
    sb.append("| ").append(k).append(" | ").append(v == null ? "" : v).append(" |\n");
  }

  private static String fmt(Object o) {
    if (o == null) return "";
    if (o instanceof Number n) return String.format("%.6f", n.doubleValue());
    return String.valueOf(o);
  }
}
