package com.utdmod.api;

/**
 * Immutable, read-only ecological view of one chunk: every {@code SuccessionState} and
 * {@code EnvironmentalState} field of the local ecological unit, plus the unit's own bookkeeping.
 *
 * <p>When the chunk is loaded but has no recorded local unit, the snapshot is present with
 * {@link SnapshotAvailability#UNINITIALIZED} and all numeric fields are 0 — the provider never
 * creates a unit merely to answer a query.
 *
 * @param availability           see {@link SnapshotAvailability}
 * @param worldId                registry id of the owning world
 * @param chunkX                 chunk x coordinate
 * @param chunkZ                 chunk z coordinate
 * @param worldTick              world simulation time when the snapshot was taken
 * @param stage                  succession stage name
 * @param stageIndex             ordinal index of the succession stage
 * @param family                 succession family name (for example a degradation or recovery family)
 * @param degradationProgress    accumulated degradation severity index
 * @param recoveryProgress       accumulated recovery index
 * @param groundDisturbance      physical ground disturbance in {@code [0,1]}
 * @param vegetationCondition    vegetation presence in {@code [0,1]}; 1 is fully vegetated
 * @param regenerationPotential  readiness to recover in {@code [0,1]}
 * @param ecologicalStability    resistance to renewed degradation in {@code [0,1]}
 * @param soilMaturity           soil development / ecological legacy index in {@code [0,1]}
 * @param lastSuccessionUpdate   server tick of the last succession step
 * @param environmentInitialized whether the environmental process state has been seeded
 * @param pioneer                pioneer organism abundance in {@code [0,1]}
 * @param grass                  grass / herbaceous abundance in {@code [0,1]}
 * @param shrub                  shrub abundance in {@code [0,1]}
 * @param tree                   tree / larger vegetation biomass in {@code [0,1]}
 * @param nutrients              available nutrients in {@code [0,1]}
 * @param litter                 organic litter in {@code [0,1]}
 * @param habitatComplexity      structural complexity in {@code [0,1]}
 * @param localDisturbance       recent undecayed local disturbance energy
 * @param dominantType           most significant recent local disturbance type, or {@code null}
 * @param lastUpdateTick         server tick of the last local step
 * @param environmentLastStepTick server tick of the last environmental step; 0 = never
 */
public record EcologySnapshot(
    SnapshotAvailability availability,
    String worldId,
    int chunkX,
    int chunkZ,
    long worldTick,
    String stage,
    int stageIndex,
    String family,
    double degradationProgress,
    double recoveryProgress,
    double groundDisturbance,
    double vegetationCondition,
    double regenerationPotential,
    double ecologicalStability,
    double soilMaturity,
    long lastSuccessionUpdate,
    boolean environmentInitialized,
    double pioneer,
    double grass,
    double shrub,
    double tree,
    double nutrients,
    double litter,
    double habitatComplexity,
    double localDisturbance,
    String dominantType,
    long lastUpdateTick,
    long environmentLastStepTick
) {
    /** Present snapshot for a loaded chunk with no recorded local ecological unit. */
    public static EcologySnapshot uninitialized(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new EcologySnapshot(
            SnapshotAvailability.UNINITIALIZED, worldId, chunkX, chunkZ, worldTick,
            "NONE", 0, "NONE",
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0L,
            false,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, null, 0L, 0L);
    }
}
