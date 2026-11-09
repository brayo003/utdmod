package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Traverse a predefined route without intentional mining or construction. */
public final class MovementProtocol implements HarnessProtocol {
  private final List<ChunkPos> route;
  private final int baselineTicks;
  private final int interventionTicks;
  private final int observationTicks;
  private final int recoveryTicks;

  public MovementProtocol(List<ChunkPos> route) {
    this(route, DEFAULT_BASELINE_TICKS, DEFAULT_INTERVENTION_TICKS,
        DEFAULT_OBSERVATION_TICKS, DEFAULT_RECOVERY_TICKS);
  }

  public MovementProtocol(
      List<ChunkPos> route,
      int baselineTicks, int interventionTicks, int observationTicks, int recoveryTicks) {
    this.route = route == null ? List.of() : List.copyOf(route);
    this.baselineTicks = baselineTicks;
    this.interventionTicks = interventionTicks;
    this.observationTicks = observationTicks;
    this.recoveryTicks = recoveryTicks;
  }

  @Override public HarnessProtocolType type() { return HarnessProtocolType.MOVEMENT; }
  @Override public int baselineTicks() { return baselineTicks; }
  @Override public int interventionTicks() { return interventionTicks; }
  @Override public int observationTicks() { return observationTicks; }
  @Override public int recoveryTicks() { return recoveryTicks; }

  public List<ChunkPos> route() { return route; }

  @Override
  public String protocolId() {
    ChunkPos first = route.isEmpty() ? new ChunkPos(0, 0) : route.get(0);
    return "movement:waypoints=" + route.size() + ":start=(" + first.x + "," + first.z + ")";
  }

  @Override
  public HarnessInterventionSpec spec() {
    Map<String, Object> params = new LinkedHashMap<>();
    params.put("waypoint_count", route.size());
    ChunkPos target = route.isEmpty() ? new ChunkPos(0, 0) : route.get(route.size() - 1);
    List<ChunkPos> routeCopy = new ArrayList<>(route);
    return new HarnessInterventionSpec(
        HarnessProtocolType.MOVEMENT,
        target,
        routeCopy,
        "Traverse " + route.size() + " waypoints without mining or building",
        params);
  }
}
