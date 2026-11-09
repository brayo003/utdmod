package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * A predefined, repeatable intervention request. This describes what the operator has been asked to
 * do — it is <em>not</em> evidence that the action happened. Actual completions are recorded
 * separately in {@link HarnessInterventionOutcome}.
 */
public final class HarnessInterventionSpec {
  public final HarnessProtocolType type;
  public final ChunkPos targetChunk;
  /** Ordered route for movement protocols (empty for mining/construction). */
  public final List<ChunkPos> route;
  public final String description;
  public final Map<String, Object> parameters;

  public HarnessInterventionSpec(
      HarnessProtocolType type,
      ChunkPos targetChunk,
      List<ChunkPos> route,
      String description,
      Map<String, Object> parameters) {
    this.type = type;
    this.targetChunk = targetChunk;
    this.route = route == null ? List.of() : List.copyOf(route);
    this.description = description == null ? "" : description;
    this.parameters = parameters == null
        ? Map.of()
        : Collections.unmodifiableMap(new LinkedHashMap<>(parameters));
  }

  public Map<String, Object> toMap() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("type", type.name());
    m.put("target_chunk_x", targetChunk.x);
    m.put("target_chunk_z", targetChunk.z);
    m.put("description", description);
    List<Map<String, Object>> routeMaps = new ArrayList<>();
    for (ChunkPos p : route) {
      Map<String, Object> r = new LinkedHashMap<>();
      r.put("x", p.x);
      r.put("z", p.z);
      routeMaps.add(r);
    }
    m.put("route", routeMaps);
    m.put("parameters", new LinkedHashMap<>(parameters));
    return m;
  }
}
