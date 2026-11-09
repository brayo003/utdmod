package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * One read-only observation of a chunk's active substrate variables at a specific game tick.
 *
 * <p>Immutable. Values are captured verbatim from the deterministic substrate field; nothing here
 * is written back. {@code valid == false} means the observation could not be taken (chunk not
 * loaded, no substrate state, or an integration step was skipped) — missing data is recorded
 * explicitly rather than silently defaulting to zero.
 *
 * <p>Every field that is not part of the persisted 5-component field (activation, memory, depth,
 * baseline, structural resistance) is a derived read-only interpretation:
 * organization/erosion come from {@code FieldDerivative} read-only helpers, diffusion is the
 * activation Laplacian magnitude, and stress/stability come from the interpretation layer.
 */
public final class HarnessObservation {
  public final long tick;
  /** Server tick / integration cadence (every 5 ticks). Server ticks are not integration steps. */
  public final long integrationStep;
  public final String phase;
  public final ChunkPos chunk;
  /** "target", "observation", "control" or "route". */
  public final String role;

  public final double activation;
  public final double memory;
  public final double depth;
  public final double organization;
  public final double transport;
  public final double regionalBaseline;
  public final double structuralResistance;
  public final double ecologicalStress;
  public final double environmentalStability;
  public final double diffusionContribution;
  public final double erosionContribution;
  public final String chunkState;

  public final boolean valid;
  public final String invalidReason;

  private HarnessObservation(Builder b) {
    this.tick = b.tick;
    this.integrationStep = b.integrationStep;
    this.phase = b.phase;
    this.chunk = b.chunk;
    this.role = b.role;
    this.activation = b.activation;
    this.memory = b.memory;
    this.depth = b.depth;
    this.organization = b.organization;
    this.transport = b.transport;
    this.regionalBaseline = b.regionalBaseline;
    this.structuralResistance = b.structuralResistance;
    this.ecologicalStress = b.ecologicalStress;
    this.environmentalStability = b.environmentalStability;
    this.diffusionContribution = b.diffusionContribution;
    this.erosionContribution = b.erosionContribution;
    this.chunkState = b.chunkState;
    this.valid = b.valid;
    this.invalidReason = b.invalidReason;
  }

  /** An observation recording that telemetry was requested but was unavailable. */
  public static HarnessObservation missing(
      long tick, ChunkPos chunk, String role, String phase, String reason) {
    return new Builder(tick, chunk, role, phase).invalid(reason).build();
  }

  public static Builder builder(long tick, ChunkPos chunk, String role, String phase) {
    return new Builder(tick, chunk, role, phase);
  }

  public Map<String, Object> toMap() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("tick", tick);
    m.put("integration_step", integrationStep);
    m.put("phase", phase);
    m.put("chunk_x", chunk.x);
    m.put("chunk_z", chunk.z);
    m.put("role", role);
    m.put("valid", valid);
    if (!valid) {
      m.put("invalid_reason", invalidReason);
      return m;
    }
    m.put("activation", activation);
    m.put("memory", memory);
    m.put("depth", depth);
    m.put("organization", organization);
    m.put("transport", transport);
    m.put("regional_baseline", regionalBaseline);
    m.put("structural_resistance", structuralResistance);
    m.put("ecological_stress", ecologicalStress);
    m.put("environmental_stability", environmentalStability);
    m.put("diffusion_contribution", diffusionContribution);
    m.put("erosion_contribution", erosionContribution);
    m.put("chunk_state", chunkState);
    return m;
  }

  @Override
  public String toString() {
    if (!valid) {
      return String.format("obs[t=%d %s %s (%d,%d)] INVALID(%s)",
          tick, phase, role, chunk.x, chunk.z, invalidReason);
    }
    return String.format("obs[t=%d %s %s (%d,%d)] A=%.4f M=%.4f D=%.4f O=%.4f T=%.4f B=%.4f",
        tick, phase, role, chunk.x, chunk.z,
        activation, memory, depth, organization, transport, regionalBaseline);
  }

  public static final class Builder {
    private final long tick;
    private final ChunkPos chunk;
    private final String role;
    private final String phase;
    private long integrationStep;
    private double activation;
    private double memory;
    private double depth;
    private double organization;
    private double transport;
    private double regionalBaseline;
    private double structuralResistance = 0.5;
    private double ecologicalStress;
    private double environmentalStability;
    private double diffusionContribution;
    private double erosionContribution;
    private String chunkState = "UNKNOWN";
    private boolean valid = true;
    private String invalidReason;

    Builder(long tick, ChunkPos chunk, String role, String phase) {
      this.tick = tick;
      this.chunk = chunk;
      this.role = role;
      this.phase = phase;
      this.integrationStep = tick / HarnessProtocol.INTEGRATION_CADENCE_TICKS;
    }

    public Builder integrationStep(long v) { this.integrationStep = v; return this; }
    public Builder activation(double v) { this.activation = v; return this; }
    public Builder memory(double v) { this.memory = v; return this; }
    public Builder depth(double v) { this.depth = v; return this; }
    public Builder organization(double v) { this.organization = v; return this; }
    public Builder transport(double v) { this.transport = v; return this; }
    public Builder regionalBaseline(double v) { this.regionalBaseline = v; return this; }
    public Builder structuralResistance(double v) { this.structuralResistance = v; return this; }
    public Builder ecologicalStress(double v) { this.ecologicalStress = v; return this; }
    public Builder environmentalStability(double v) { this.environmentalStability = v; return this; }
    public Builder diffusionContribution(double v) { this.diffusionContribution = v; return this; }
    public Builder erosionContribution(double v) { this.erosionContribution = v; return this; }
    public Builder chunkState(String v) { this.chunkState = v; return this; }

    public Builder invalid(String reason) {
      this.valid = false;
      this.invalidReason = reason;
      return this;
    }

    public HarnessObservation build() {
      return new HarnessObservation(this);
    }
  }
}
