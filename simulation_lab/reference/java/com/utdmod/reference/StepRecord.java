package com.utdmod.reference;

import java.util.ArrayList;
import java.util.List;

/**
 * One deterministic observation row. Nullable {@link Double} fields are genuinely
 * unavailable in Phase 1 and serialize as an empty CSV cell — never as zero.
 */
public final class StepRecord {
    public String experimentId = "";
    public String family = "";
    public String experimentClass = "";
    public String contractHash = "";
    public String parameterHash = "";

    public long integrationStep;
    public long serverTick;
    public double simTimeSeconds;
    public int chunkX;
    public int chunkZ;
    public boolean loaded;
    public boolean materialized = true;

    public double activation;
    public double memory;
    public double depth;
    public double baseline;
    public double structuralResistance;

    public Double externalInput;
    public Double impulse;
    public Double burstEwma;
    public Double memoryTimerSeconds;
    public Double stabilityTimerSeconds;
    public Double memoryGate;
    public Double stabilityGate;
    public Double coherenceGate;
    public Double organization;

    public Double dActivation;
    public Double dMemory;
    public Double dDepth;
    public Double dBaseline;
    public Double dResistance;

    public Double sBuild;
    public Double sRecenter;
    public Double sImpulseLoss;
    public Double sBurstLoss;

    public Double incomingTransport;
    public Double transport;
    public Double absoluteThroughput;
    public Double regionalTarget;
    public Double aspectExposure;
    public Double activationExposure;
    public Double flowExposure;

    public Double activationGradient;
    public Double memoryGradient;
    public Double depthGradient;
    public Double activationLaplacian;
    public Double memoryLaplacian;
    public Double depthLaplacian;

    public Double localTension;
    public Double globalTension;
    public int loadedNeighborCount;

    public Double corridorStrength;
    public Double roadTendency;

    public double[] aspectIntensityChannels = new double[com.utdmod.tension.AspectType.COUNT];
    public double[] aspectExposureChannels = new double[com.utdmod.tension.AspectType.COUNT];

    public Double regionId;
    public Double regionSize;
    public Double regionAgeTicks;
    public Double regionMaturity;
    public Double regionMeanTension;
    public String regionState;

    public Double pathEligible;
    public String pathDenial;
    public Double pathWear;

    public final List<String> unavailable = new ArrayList<>();

    public static String[] header() {
        List<String> h = new ArrayList<>(List.of(
            "experiment_id", "family", "class", "contract_hash", "parameter_hash",
            "integration_step", "server_tick", "sim_time_s", "chunk_x", "chunk_z",
            "loaded", "materialized",
            "A", "M", "D", "B", "S",
            "external_input", "impulse", "burst_ewma", "memory_timer_s", "stability_timer_s",
            "memory_gate", "stability_gate", "coherence_gate", "organization",
            "dA", "dM", "dD", "dB", "dS",
            "s_build", "s_recenter", "s_impulse_loss", "s_burst_loss",
            "incoming_transport", "transport", "abs_throughput", "regional_target",
            "aspect_exposure", "activation_exposure", "flow_exposure",
            "activation_gradient", "memory_gradient", "depth_gradient",
            "activation_laplacian", "memory_laplacian", "depth_laplacian",
            "local_tension", "global_tension", "loaded_neighbor_count",
            "corridor_strength", "road_tendency"
        ));
        for (com.utdmod.tension.AspectType aspect : com.utdmod.tension.AspectType.values()) {
            h.add("aspect_" + aspect.contractId + "_intensity");
            h.add("aspect_" + aspect.contractId + "_exposure");
        }
        h.addAll(List.of(
            "region_id", "region_size", "region_age_ticks", "region_maturity",
            "region_mean_tension", "region_state",
            "path_eligible", "path_denial", "path_wear", "unavailable"
        ));
        return h.toArray(new String[0]);
    }

    public String[] row() {
        List<String> r = new ArrayList<>(List.of(
            experimentId, family, experimentClass, contractHash, parameterHash,
            Long.toString(integrationStep), Long.toString(serverTick), d(simTimeSeconds),
            Integer.toString(chunkX), Integer.toString(chunkZ),
            Boolean.toString(loaded), Boolean.toString(materialized),
            d(activation), d(memory), d(depth), d(baseline), d(structuralResistance),
            d(externalInput), d(impulse), d(burstEwma), d(memoryTimerSeconds), d(stabilityTimerSeconds),
            d(memoryGate), d(stabilityGate), d(coherenceGate), d(organization),
            d(dActivation), d(dMemory), d(dDepth), d(dBaseline), d(dResistance),
            d(sBuild), d(sRecenter), d(sImpulseLoss), d(sBurstLoss),
            d(incomingTransport), d(transport), d(absoluteThroughput), d(regionalTarget),
            d(aspectExposure), d(activationExposure), d(flowExposure),
            d(activationGradient), d(memoryGradient), d(depthGradient),
            d(activationLaplacian), d(memoryLaplacian), d(depthLaplacian),
            d(localTension), d(globalTension), Integer.toString(loadedNeighborCount),
            d(corridorStrength), d(roadTendency)
        ));
        for (int i = 0; i < com.utdmod.tension.AspectType.COUNT; i++) {
            r.add(d(aspectIntensityChannels[i]));
            r.add(d(aspectExposureChannels[i]));
        }
        r.addAll(List.of(
            d(regionId), d(regionSize), d(regionAgeTicks), d(regionMaturity),
            d(regionMeanTension), regionState == null ? "" : regionState,
            d(pathEligible), pathDenial == null ? "" : pathDenial, d(pathWear),
            String.join(";", unavailable)
        ));
        return r.toArray(new String[0]);
    }

    private static String d(double value) {
        return Double.toString(value);
    }

    private static String d(Double value) {
        return value == null ? "" : Double.toString(value);
    }
}
