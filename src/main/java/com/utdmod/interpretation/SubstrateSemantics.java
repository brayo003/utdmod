package com.utdmod.interpretation;

/**
 * Semantic description of substrate state at a chunk.
 * All values are read-only interpretations — never written back to the field.
 *
 * <p>Schema v1 adds contract fields from
 * {@code UTD_INTERPRETATION_AND_MULTI_ASPECT_API_V1}: normalized activation/memory/
 * {@code deepHistory}/resistance/regionalPressure. Raw Depth remains on
 * {@link com.utdmod.tension.SubstrateState#getFieldDepth()} and {@link #depthRaw}.
 */
public final class SubstrateSemantics {
  /** Matches {@link DepthNormalization#SCHEMA_VERSION}. */
  public final int schemaVersion;
  /** Normalized semantic activation {@code A/(1+A)}. */
  public final double activation;
  /** Normalized semantic memory {@code M/(1+M)}. */
  public final double memory;
  /** Normalized deep history {@code clamp(D / D_REFERENCE, 0, 1)}. */
  public final double deepHistory;
  /** Structural resistance in [0,1]; 0.5 = neutral. */
  public final double resistance;
  /** Regional baseline pressure proxy in [0,1]. */
  public final double regionalPressure;
  /** Raw Depth ledger (not rescaled). Prefer this for legacy actuators. */
  public final double depthRaw;

  public final double ecologicalStress;
  public final double environmentalStability;
  public final double migrationPressure;
  public final double corridorStrength;
  public final double territorialPressure;
  public final double recoveryState;
  public final double prosperityPotential;
  public final double explorationTendency;
  public final double conflictTendency;
  public final double settlementTendency;
  public final double roadFormationTendency;
  public final double tradeTendency;
  public final double expansionTendency;
  public final double collapseTendency;

  public final double localGradient;
  public final double localDensity;
  public final double avgNeighborTransport;
  public final double transportBiasX;
  public final double transportBiasZ;

  /**
   * Full schema-v1 constructor.
   */
  public SubstrateSemantics(
      int schemaVersion,
      double activation, double memory, double deepHistory,
      double resistance, double regionalPressure, double depthRaw,
      double ecologicalStress, double environmentalStability, double migrationPressure,
      double corridorStrength, double territorialPressure, double recoveryState,
      double prosperityPotential, double explorationTendency, double conflictTendency,
      double settlementTendency, double roadFormationTendency, double tradeTendency,
      double expansionTendency, double collapseTendency,
      double localGradient, double localDensity, double avgNeighborTransport,
      double transportBiasX, double transportBiasZ) {
    this.schemaVersion = schemaVersion;
    this.activation = activation;
    this.memory = memory;
    this.deepHistory = deepHistory;
    this.resistance = resistance;
    this.regionalPressure = regionalPressure;
    this.depthRaw = depthRaw;
    this.ecologicalStress = ecologicalStress;
    this.environmentalStability = environmentalStability;
    this.migrationPressure = migrationPressure;
    this.corridorStrength = corridorStrength;
    this.territorialPressure = territorialPressure;
    this.recoveryState = recoveryState;
    this.prosperityPotential = prosperityPotential;
    this.explorationTendency = explorationTendency;
    this.conflictTendency = conflictTendency;
    this.settlementTendency = settlementTendency;
    this.roadFormationTendency = roadFormationTendency;
    this.tradeTendency = tradeTendency;
    this.expansionTendency = expansionTendency;
    this.collapseTendency = collapseTendency;
    this.localGradient = localGradient;
    this.localDensity = localDensity;
    this.avgNeighborTransport = avgNeighborTransport;
    this.transportBiasX = transportBiasX;
    this.transportBiasZ = transportBiasZ;
  }

  /**
   * Backward-compatible constructor for tests/helpers that only set derived gameplay
   * semantics. Contract fields default to schema v1 zeros / neutral resistance.
   */
  public SubstrateSemantics(
      double ecologicalStress, double environmentalStability, double migrationPressure,
      double corridorStrength, double territorialPressure, double recoveryState,
      double prosperityPotential, double explorationTendency, double conflictTendency,
      double settlementTendency, double roadFormationTendency, double tradeTendency,
      double expansionTendency, double collapseTendency,
      double localGradient, double localDensity, double avgNeighborTransport,
      double transportBiasX, double transportBiasZ) {
    this(DepthNormalization.SCHEMA_VERSION,
        0.0, 0.0, 0.0, 0.5, 0.0, 0.0,
        ecologicalStress, environmentalStability, migrationPressure,
        corridorStrength, territorialPressure, recoveryState,
        prosperityPotential, explorationTendency, conflictTendency,
        settlementTendency, roadFormationTendency, tradeTendency,
        expansionTendency, collapseTendency,
        localGradient, localDensity, avgNeighborTransport,
        transportBiasX, transportBiasZ);
  }
}
