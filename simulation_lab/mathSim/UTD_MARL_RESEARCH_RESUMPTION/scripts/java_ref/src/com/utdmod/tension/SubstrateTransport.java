package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

import java.util.Map;
import java.util.function.Function;

/**
 * Transport kernel ported verbatim from simulation_lab GridSimulationV2.computeTransport.
 */
public final class SubstrateTransport {
    private SubstrateTransport() {}

    @FunctionalInterface
    public interface NeighborLookup {
        SubstrateState get(ChunkPos pos);
    }

    /**
     * Production incoming transport after intentional local (non-conservative) modifiers.
     * Pairwise edge flux alone is conservative; the A-sink and depth scaling below are
     * explicit local modifiers and will break graph-sum conservation — by design.
     */
    public static double computeIncoming(ChunkPos pos, SubstrateState center, ParameterSet parameters,
                                         NeighborLookup lookup) {
        double pairwise = computePairwiseNetFlux(pos, center, parameters, lookup);
        return applyLocalIncomingModifiers(pairwise, center.getActivation(), center.getFieldDepth(), parameters);
    }

    public static double computeIncoming(ChunkPos pos, SubstrateState center, ParameterSet parameters,
                                         Map<ChunkPos, SubstrateState> substrateStates) {
        return computeIncoming(pos, center, parameters, substrateStates::get);
    }

    /**
     * Symmetric pairwise net flux into {@code center} using production conductances,
     * <em>before</em> per-node A-sink / depth incoming modifiers.
     * Over a closed loaded graph, {@code sum_i F_i ≈ 0}.
     */
    public static double computePairwiseNetFlux(ChunkPos pos, SubstrateState center,
                                                ParameterSet parameters, NeighborLookup lookup) {
        return accumulateEdgeFlux(pos, center, parameters, lookup, false);
    }

    /**
     * Absolute edge throughput at {@code pos}: sum of |pairwise flux| over neighbors.
     * Used by the Depth ledger so inbound and outbound traffic cannot cancel.
     * Applies transport gain and depth modulation, but not the local A-sink used by net incoming,
     * so high-activation corridor nodes still record traffic history.
     */
    public static double computeAbsoluteThroughput(ChunkPos pos, SubstrateState center,
                                                   ParameterSet parameters, NeighborLookup lookup) {
        double absFlux = accumulateEdgeFlux(pos, center, parameters, lookup, true);
        absFlux *= parameters.v2TransportGain;
        absFlux *= (1.0 + parameters.v3DepthTransportGain
            * computeDepthModulation(center.getFieldDepth(), parameters));
        return absFlux;
    }

    /**
     * Local modifiers applied only to redistributive incoming used by Activation drive.
     * Documented non-conservative: destination capacity sink and depth scaling.
     */
    public static double applyLocalIncomingModifiers(double pairwiseNetFlux, double activation,
                                                     double fieldDepth, ParameterSet parameters) {
        double net = pairwiseNetFlux * parameters.v2TransportGain;
        net *= (1.0 - activation / (1.0 + activation));
        net *= (1.0 + parameters.v3DepthTransportGain * computeDepthModulation(fieldDepth, parameters));
        return net;
    }

    private static double accumulateEdgeFlux(ChunkPos pos, SubstrateState center,
                                             ParameterSet parameters, NeighborLookup lookup,
                                             boolean absolute) {
        double A = center.getActivation();
        double M = center.getMemory();
        double C = center.getFieldDepth();
        double B = center.getBaseline();

        double accum = 0.0;
        int maxSearchRadius = 1 + (int) Math.floor(parameters.v3FieldDepthRadius);
        for (int dz = -maxSearchRadius; dz <= maxSearchRadius; dz++) {
            for (int dx = -maxSearchRadius; dx <= maxSearchRadius; dx++) {
                if (dx == 0 && dz == 0) {
                    continue;
                }
                double distance = Math.hypot(dx, dz);
                if (distance > maxSearchRadius) {
                    continue;
                }
                ChunkPos neighborPos = new ChunkPos(pos.x + dx, pos.z + dz);
                SubstrateState neighborState = lookup.get(neighborPos);
                if (neighborState == null) {
                    continue;
                }
                double nA = neighborState.getActivation();
                double nM = neighborState.getMemory();
                double nC = neighborState.getFieldDepth();
                double nB = neighborState.getBaseline();

                int sourceRadius = 1 + (int) Math.floor(
                    parameters.v3FieldDepthRadius * nC / (nC + parameters.v3FieldDepthEffectK));
                int destRadius = 1 + (int) Math.floor(
                    parameters.v3FieldDepthRadius * C / (C + parameters.v3FieldDepthEffectK));
                int mutualRadius = Math.min(sourceRadius, destRadius);
                if (distance > mutualRadius) {
                    continue;
                }

                double neighborStim = nA / (1.0 + nA);
                neighborStim *= (1.0 + parameters.v2MemoryInfluence
                    * (nM / (nM + parameters.v2MemoryEffectK)));
                double localStim = A / (1.0 + A);
                localStim *= (1.0 + parameters.v2MemoryInfluence
                    * (M / (M + parameters.v2MemoryEffectK)));

                double weight;
                if (parameters.v3DistanceDecay > 0.0) {
                    weight = Math.exp(-distance / parameters.v3DistanceDecay);
                } else {
                    weight = 1.0 / (1.0 + distance);
                }

                double depthDiffFrom = Math.max(0.0, nC - C);
                double depthDiffTo = Math.max(0.0, C - nC);
                double gradientBoost = 1.0 + parameters.v3DepthGradientGain
                    * (depthDiffFrom + depthDiffTo) * 0.5;

                double stateModifier = computeTransportModifier(A, M, C, B, nA, nM, nC, nB, parameters);
                double stateModifierReverse = computeTransportModifier(nA, nM, nC, nB, A, M, C, B, parameters);
                double symStateModifier = (stateModifier + stateModifierReverse) * 0.5;

                double k_ij = neighborStim * weight * gradientBoost * symStateModifier;
                double k_ji = localStim * weight * gradientBoost * symStateModifier;
                double conductance = (k_ij + k_ji) * 0.5;
                double flux = conductance * (nA - A);
                accum += absolute ? Math.abs(flux) : flux;
            }
        }
        return accum;
    }

    public static double computeAbsoluteThroughput(ChunkPos pos, SubstrateState center,
                                                   ParameterSet parameters,
                                                   Map<ChunkPos, SubstrateState> substrateStates) {
        return computeAbsoluteThroughput(pos, center, parameters, substrateStates::get);
    }

    /**
     * Compute raw redistributive flux without damping factors.
     * Used for testing the graph-sum invariant.
     * Returns the net flux into the center cell from all neighbors.
     * This version uses a simplified symmetric radius for invariant testing.
     */
    public static double computeRawFlux(ChunkPos pos, SubstrateState center, ParameterSet parameters,
                                      NeighborLookup lookup) {
        double A = center.getActivation();
        double M = center.getMemory();
        double C = center.getFieldDepth();
        double B = center.getBaseline();

        double netFlux = 0.0;
        int maxSearchRadius = 1 + (int) Math.floor(parameters.v3FieldDepthRadius);
        for (int dz = -maxSearchRadius; dz <= maxSearchRadius; dz++) {
            for (int dx = -maxSearchRadius; dx <= maxSearchRadius; dx++) {
                if (dx == 0 && dz == 0) {
                    continue;
                }
                double distance = Math.hypot(dx, dz);
                if (distance > maxSearchRadius) {
                    continue;
                }
                ChunkPos neighborPos = new ChunkPos(pos.x + dx, pos.z + dz);
                SubstrateState neighborState = lookup.get(neighborPos);
                if (neighborState == null) {
                    continue;
                }
                double nA = neighborState.getActivation();
                double nM = neighborState.getMemory();
                double nC = neighborState.getFieldDepth();
                double nB = neighborState.getBaseline();
                
                // Use simple symmetric radius for invariant testing
                int baseRadius = 1 + (int) Math.floor(parameters.v3FieldDepthRadius);
                if (distance > baseRadius) {
                    continue;
                }
                
                // Simple symmetric conductance for invariant
                double weight;
                if (parameters.v3DistanceDecay > 0.0) {
                    weight = Math.exp(-distance / parameters.v3DistanceDecay);
                } else {
                    weight = 1.0 / (1.0 + distance);
                }
                
                // Symmetric conductance
                double k_ij = weight;
                double k_ji = weight;
                double conductance = (k_ij + k_ji) * 0.5;
                
                // Flux: F_ij = conductance * (A_source - A_dest)
                double flux = conductance * (nA - A);
                
                netFlux += flux;
            }
        }
        return netFlux;
    }

    static double computeTransportModifier(double activation, double memory, double depth, double baseline,
                                           double neighborActivation, double neighborMemory, double neighborDepth,
                                           double neighborBaseline, ParameterSet parameters) {
        double localState = activation + 0.35 * memory + 0.20 * depth + 0.15 * baseline;
        double neighborState = neighborActivation + 0.35 * neighborMemory + 0.20 * neighborDepth + 0.15 * neighborBaseline;
        double stateCompatibility = 1.0 + 0.20 * Math.tanh(neighborState - localState);
        double localEnergy = sigmoid(localState);
        double neighborEnergy = sigmoid(neighborState);
        double depthFeedback = computeDepthFeedback(depth, parameters);
        double stateTerm = 0.20 + 0.20 * localEnergy + 0.20 * neighborEnergy + 0.10 * stateCompatibility - 0.08 * depthFeedback;
        return clamp(stateTerm, 0.10, 1.20);
    }

    static double computeDepthModulation(double depth, ParameterSet parameters) {
        double saturatingDepth = Math.max(0.0, depth);
        double depthScale = Math.max(1e-6, parameters.v3FieldDepthEffectK);
        return Math.min(1.0, saturatingDepth / (saturatingDepth + depthScale));
    }

    static double computeDepthFeedback(double depth, ParameterSet parameters) {
        double depthScale = Math.max(1e-6, parameters.v3FieldDepthEffectK);
        return Math.min(1.0, depth / (depth + depthScale));
    }

    public static int computeTransportRadius(double fieldDepth, ParameterSet parameters) {
        double effectiveDepth = Math.max(0.0, fieldDepth);
        return 1 + (int) Math.floor(parameters.v3FieldDepthRadius * effectiveDepth / (effectiveDepth + parameters.v3FieldDepthEffectK));
    }

    private static double sigmoid(double x) {
        return 1.0 / (1.0 + Math.exp(-x));
    }

    private static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }
}
