package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Accumulated, machine-readable record of one experiment run. */
public final class HarnessRecord {

  public final HarnessMetadata metadata;
  public final Map<String, Object> protocol;
  public final List<HarnessObservation> observations = new ArrayList<>();
  /** Lifecycle transitions: from → to with tick and reason. */
  public final List<Map<String, Object>> transitions = new ArrayList<>();
  public HarnessInterventionOutcome outcome;
  public HarnessLifecycleState finalState = HarnessLifecycleState.INITIALIZING;
  /** Set when a phase produced no usable telemetry for its target chunks. */
  public final List<String> missingDataWarnings = new ArrayList<>();

  public HarnessRecord(HarnessMetadata metadata, HarnessProtocol protocol) {
    this.metadata = metadata;
    this.protocol = protocol.toMap();
  }

  public String experimentId() {
    return metadata.experimentId;
  }

  public String protocolId() {
    Object v = protocol.get("protocol_id");
    return v == null ? "unknown" : v.toString();
  }

  public void addTransition(String from, String to, long tick, String reason) {
    Map<String, Object> t = new LinkedHashMap<>();
    t.put("from", from);
    t.put("to", to);
    t.put("tick", tick);
    t.put("reason", reason);
    transitions.add(t);
  }

  public void addObservation(HarnessObservation obs) {
    observations.add(obs);
  }

  /** Observations for a chunk within a phase, in tick order. */
  public List<HarnessObservation> observationsFor(ChunkPos chunk, String phase) {
    List<HarnessObservation> out = new ArrayList<>();
    for (HarnessObservation o : observations) {
      if (o.chunk.equals(chunk) && o.phase.equals(phase)) {
        out.add(o);
      }
    }
    return out;
  }

  /** Observations for a role within a phase, in tick order. */
  public List<HarnessObservation> observationsForRole(String role, String phase) {
    List<HarnessObservation> out = new ArrayList<>();
    for (HarnessObservation o : observations) {
      if (o.role.equals(role) && o.phase.equals(phase)) {
        out.add(o);
      }
    }
    return out;
  }

  public Set<ChunkPos> observedChunks() {
    Set<ChunkPos> out = new LinkedHashSet<>();
    for (HarnessObservation o : observations) {
      out.add(o.chunk);
    }
    return out;
  }

  public Map<String, Object> toMap() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("metadata", metadata.toMap());
    m.put("protocol", new LinkedHashMap<>(protocol));
    m.put("final_state", finalState.name());
    m.put("transitions", new ArrayList<>(transitions));
    m.put("outcome", outcome == null
        ? HarnessInterventionOutcome.notExecuted(metadata.startTick, "no outcome recorded").toMap()
        : outcome.toMap());
    m.put("missing_data_warnings", new ArrayList<>(missingDataWarnings));
    List<Map<String, Object>> obsMaps = new ArrayList<>();
    for (HarnessObservation o : observations) {
      obsMaps.add(o.toMap());
    }
    m.put("observations", obsMaps);
    m.put("observation_count", observations.size());
    return m;
  }
}
