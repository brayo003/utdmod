package com.utdmod.integration.jade;

import com.utdmod.api.SnapshotAvailability;
import com.utdmod.api.UTDEnvironmentApi.Availability;

/**
 * Companion-free, Minecraft-free projection of one chunk's UTD state for the Jade tooltip
 * (Phase G, G-E).
 *
 * <p>It carries exactly the fields the tooltip presents and nothing else, so the presentation policy
 * in {@link JadeTooltipModel} can be unit-tested headlessly without Jade or Minecraft types. The
 * server-side and client-side adapters only translate between this record and the wire format.
 *
 * <p>Substrate/region fields come from {@link com.utdmod.api.UTDEnvironmentApi}; succession/ecology
 * fields come from {@link com.utdmod.api.EcologySnapshot}. The two families carry independent
 * availability so a tooltip can say "substrate present, ecology uninitialized" without inventing a
 * zero ecology.
 *
 * <p>G-03 / S5-C addition: AWE-3 endogenous coupling fields are included so the tooltip can
 * cross-reference GM, GD and GS against the substrate Memory, Depth and Structural Resistance.
 *
 * @param substrateAvailability      substrate/region availability; never {@code null}
 * @param localTension               derived local tension T(x)
 * @param activation                 substrate activation A
 * @param memory                     substrate memory M
 * @param fieldDepth                 substrate field depth D
 * @param structuralResistance       substrate structural resistance
 * @param regionIdentity             region identity, 0 when there is no region
 * @param regionState                region state name, {@code NONE} when there is no region
 * @param regionAge                  region age in ticks
 * @param regionMaturity             region maturity
 * @param regionChunks               chunk count of the owning region
 * @param ecologyAvailability        ecology availability; never {@code null}
 * @param successionStage            succession stage name
 * @param ecologicalStability        resistance to renewed degradation in {@code [0,1]}
 * @param vegetationCondition        vegetation presence in {@code [0,1]}
 * @param degradationProgress        accumulated degradation severity index
 * @param recoveryProgress           accumulated recovery index
 * @param organicMemoryForcing       AWE-3 GM: organic legacy driver for field Memory in {@code [0,1]}
 * @param structuralDepthForcing     AWE-3 GD: persistent structural driver for field Depth in {@code [0,1]}
 * @param structuralResistanceForcing AWE-3 GS: ecological structural-integrity driver in {@code [0,1]}
 */
public record JadeSnapshotView(
    Availability substrateAvailability,
    double localTension,
    double activation,
    double memory,
    double fieldDepth,
    double structuralResistance,
    int regionIdentity,
    String regionState,
    int regionAge,
    double regionMaturity,
    int regionChunks,
    SnapshotAvailability ecologyAvailability,
    String successionStage,
    double ecologicalStability,
    double vegetationCondition,
    double degradationProgress,
    double recoveryProgress,
    double organicMemoryForcing,
    double structuralDepthForcing,
    double structuralResistanceForcing
) {

    /** Placeholder used when no authoritative state exists at all (no server world / off-thread). */
    public static JadeSnapshotView unavailable() {
        return new JadeSnapshotView(
            Availability.UNAVAILABLE, 0.0, 0.0, 0.0, 0.0, 0.0,
            0, "NONE", 0, 0.0, 0,
            SnapshotAvailability.UNAVAILABLE, "NONE", 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0);
    }

    /** Placeholder used when the queried chunk is not loaded (never force-loaded to answer). */
    public static JadeSnapshotView chunkUnloaded() {
        return new JadeSnapshotView(
            Availability.CHUNK_UNLOADED, 0.0, 0.0, 0.0, 0.0, 0.0,
            0, "NONE", 0, 0.0, 0,
            SnapshotAvailability.UNAVAILABLE, "NONE", 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0);
    }
}
