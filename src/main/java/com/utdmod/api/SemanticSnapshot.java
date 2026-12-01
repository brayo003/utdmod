package com.utdmod.api;

/**
 * Immutable, read-only semantic view of one chunk: the 26 {@code SubstrateSemantics} fields plus
 * the selected {@code GameplayIntent}, copied out of the last {@code ChunkInterpretation}.
 *
 * <p>Every numeric field is a derived interpretation (never written back to the field). When the
 * chunk is loaded but was not interpreted, or has no stored substrate, the snapshot is present with
 * {@link SnapshotAvailability#UNINITIALIZED} and all numeric fields are 0.
 *
 * @param availability        see {@link SnapshotAvailability}; never {@link SnapshotAvailability#NO_REGION}
 * @param worldId             registry id of the owning world, e.g. {@code "minecraft:overworld"}
 * @param chunkX              chunk x coordinate
 * @param chunkZ              chunk z coordinate
 * @param worldTick           world simulation time when the snapshot was taken
 * @param schemaVersion       interpretation schema version of the source semantics
 * @param activation          normalized semantic activation {@code A/(1+A)}
 * @param memory              normalized semantic memory {@code M/(1+M)}
 * @param deepHistory         normalized deep history {@code clamp(D/D_REFERENCE,0,1)}
 * @param resistance          structural resistance in {@code [0,1]}; 0.5 is neutral
 * @param regionalPressure    regional baseline pressure proxy in {@code [0,1]}
 * @param depthRaw            raw depth ledger (not rescaled)
 * @param ecologicalStress    derived ecological stress
 * @param environmentalStability derived environmental stability
 * @param migrationPressure   derived migration pressure
 * @param corridorStrength    derived corridor strength
 * @param territorialPressure derived territorial pressure
 * @param recoveryState       derived recovery state
 * @param prosperityPotential derived prosperity potential
 * @param explorationTendency derived exploration tendency
 * @param conflictTendency    derived conflict tendency
 * @param settlementTendency  derived settlement tendency
 * @param roadFormationTendency derived road-formation tendency
 * @param tradeTendency       derived trade tendency
 * @param expansionTendency   derived expansion tendency
 * @param collapseTendency    derived collapse tendency
 * @param localGradient       local substrate gradient
 * @param localDensity        local substrate density
 * @param avgNeighborTransport average neighbour transport
 * @param transportBiasX      transport bias on x
 * @param transportBiasZ      transport bias on z
 * @param intentType          selected gameplay intent type, or {@code "NONE"} when absent
 * @param intentConfidence    confidence of the selected intent in {@code [0,1]}
 * @param intentReason        human-readable reason for the selected intent
 * @param intentPersistenceTicks remaining persistence of the selected intent, in ticks
 */
public record SemanticSnapshot(
    SnapshotAvailability availability,
    String worldId,
    int chunkX,
    int chunkZ,
    long worldTick,
    int schemaVersion,
    double activation,
    double memory,
    double deepHistory,
    double resistance,
    double regionalPressure,
    double depthRaw,
    double ecologicalStress,
    double environmentalStability,
    double migrationPressure,
    double corridorStrength,
    double territorialPressure,
    double recoveryState,
    double prosperityPotential,
    double explorationTendency,
    double conflictTendency,
    double settlementTendency,
    double roadFormationTendency,
    double tradeTendency,
    double expansionTendency,
    double collapseTendency,
    double localGradient,
    double localDensity,
    double avgNeighborTransport,
    double transportBiasX,
    double transportBiasZ,
    String intentType,
    double intentConfidence,
    String intentReason,
    int intentPersistenceTicks
) {
    /** Present snapshot for a loaded chunk with no interpretation / no stored substrate. */
    public static SemanticSnapshot uninitialized(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new SemanticSnapshot(
            SnapshotAvailability.UNINITIALIZED, worldId, chunkX, chunkZ, worldTick, 0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            "NONE", 0.0, "", 0);
    }
}
