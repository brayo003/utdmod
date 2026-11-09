package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Identity and environment metadata for a single experiment, per the Phase 1 requirement list.
 *
 * <p>Mutable only for fields that are unknown until later phases run: {@link #endTick},
 * {@link #initialSubstrateState} and {@link #completionReason}.
 */
public final class HarnessMetadata {

  /** Unique, monotonic-per-session experiment identifier. */
  public final String experimentId;
  public final HarnessProtocolType protocolType;

  public final String worldSeed;
  public final String dimensionId;
  public final String minecraftVersion;
  public final String fabricLoaderVersion;
  public final String fabricApiVersion;
  public final String utdVersion;
  public final String provenanceId;

  public final int startX;
  public final int startY;
  public final int startZ;

  public final List<ChunkPos> targetChunks;
  public final List<ChunkPos> observationChunks;
  public final List<ChunkPos> controlChunks;

  public final Map<String, Object> interventionParameters;
  public final List<String> telemetryRefs;

  public final long startTick;
  public long endTick = -1L;
  /** chunk key → raw substrate components captured at baseline. */
  public final Map<String, Map<String, Double>> initialSubstrateState = new LinkedHashMap<>();
  public String completionReason = "";

  private HarnessMetadata(Builder b) {
    this.experimentId = b.experimentId;
    this.protocolType = b.protocolType;
    this.worldSeed = b.worldSeed;
    this.dimensionId = b.dimensionId;
    this.minecraftVersion = b.minecraftVersion;
    this.fabricLoaderVersion = b.fabricLoaderVersion;
    this.fabricApiVersion = b.fabricApiVersion;
    this.utdVersion = b.utdVersion;
    this.provenanceId = b.provenanceId;
    this.startX = b.startX;
    this.startY = b.startY;
    this.startZ = b.startZ;
    this.targetChunks = List.copyOf(b.targetChunks);
    this.observationChunks = List.copyOf(b.observationChunks);
    this.controlChunks = List.copyOf(b.controlChunks);
    this.interventionParameters = new LinkedHashMap<>(b.interventionParameters);
    this.telemetryRefs = List.copyOf(b.telemetryRefs);
    this.startTick = b.startTick;
  }

  public Map<String, Object> toMap() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("experiment_id", experimentId);
    m.put("protocol_type", protocolType.name());
    m.put("world_seed", worldSeed);
    m.put("dimension", dimensionId);
    m.put("minecraft_version", minecraftVersion);
    m.put("fabric_loader_version", fabricLoaderVersion);
    m.put("fabric_api_version", fabricApiVersion);
    m.put("utd_version", utdVersion);
    m.put("provenance_id", provenanceId);
    Map<String, Object> start = new LinkedHashMap<>();
    start.put("x", startX);
    start.put("y", startY);
    start.put("z", startZ);
    m.put("starting_coordinates", start);
    m.put("target_chunks", chunkList(targetChunks));
    m.put("observation_chunks", chunkList(observationChunks));
    m.put("control_chunks", chunkList(controlChunks));
    m.put("intervention_parameters", new LinkedHashMap<>(interventionParameters));
    m.put("telemetry_refs", new ArrayList<>(telemetryRefs));
    m.put("start_tick", startTick);
    m.put("end_tick", endTick);
    m.put("initial_substrate_state", deepCopy(initialSubstrateState));
    m.put("completion_reason", completionReason);
    return m;
  }

  private static List<Map<String, Object>> chunkList(List<ChunkPos> chunks) {
    List<Map<String, Object>> out = new ArrayList<>();
    for (ChunkPos p : chunks) {
      Map<String, Object> c = new LinkedHashMap<>();
      c.put("x", p.x);
      c.put("z", p.z);
      out.add(c);
    }
    return out;
  }

  private static Map<String, Map<String, Double>> deepCopy(Map<String, Map<String, Double>> src) {
    Map<String, Map<String, Double>> out = new LinkedHashMap<>();
    for (Map.Entry<String, Map<String, Double>> e : src.entrySet()) {
      out.put(e.getKey(), new LinkedHashMap<>(e.getValue()));
    }
    return out;
  }

  public static Builder builder(String experimentId, HarnessProtocolType protocolType) {
    return new Builder(experimentId, protocolType);
  }

  public static final class Builder {
    private final String experimentId;
    private final HarnessProtocolType protocolType;
    private String worldSeed = "unknown";
    private String dimensionId = "minecraft:overworld";
    private String minecraftVersion = "unknown";
    private String fabricLoaderVersion = "unknown";
    private String fabricApiVersion = "unknown";
    private String utdVersion = "unknown";
    private String provenanceId = "unavailable";
    private int startX;
    private int startY;
    private int startZ;
    private final List<ChunkPos> targetChunks = new ArrayList<>();
    private final List<ChunkPos> observationChunks = new ArrayList<>();
    private final List<ChunkPos> controlChunks = new ArrayList<>();
    private final Map<String, Object> interventionParameters = new LinkedHashMap<>();
    private final List<String> telemetryRefs = new ArrayList<>();
    private long startTick;

    Builder(String experimentId, HarnessProtocolType protocolType) {
      this.experimentId = experimentId;
      this.protocolType = protocolType;
    }

    public Builder worldSeed(String v) { this.worldSeed = v; return this; }
    public Builder dimensionId(String v) { this.dimensionId = v; return this; }
    public Builder minecraftVersion(String v) { this.minecraftVersion = v; return this; }
    public Builder fabricLoaderVersion(String v) { this.fabricLoaderVersion = v; return this; }
    public Builder fabricApiVersion(String v) { this.fabricApiVersion = v; return this; }
    public Builder utdVersion(String v) { this.utdVersion = v; return this; }
    public Builder provenanceId(String v) { this.provenanceId = v; return this; }
    public Builder startCoordinates(int x, int y, int z) {
      this.startX = x; this.startY = y; this.startZ = z; return this;
    }
    public Builder addTargetChunk(ChunkPos p) { this.targetChunks.add(p); return this; }
    public Builder addObservationChunk(ChunkPos p) { this.observationChunks.add(p); return this; }
    public Builder addControlChunk(ChunkPos p) { this.controlChunks.add(p); return this; }
    public Builder interventionParameter(String k, Object v) {
      this.interventionParameters.put(k, v); return this;
    }
    public Builder addTelemetryRef(String ref) { this.telemetryRefs.add(ref); return this; }
    public Builder startTick(long v) { this.startTick = v; return this; }

    public HarnessMetadata build() {
      return new HarnessMetadata(this);
    }
  }
}
