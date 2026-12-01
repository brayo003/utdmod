package com.utdmod.reference.path;

import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.InterpretationThresholds;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.Map;
import java.util.function.Predicate;

/**
 * Independent reproduction of the production path-formation decision chain.
 *
 * <p>Inputs are production {@link SubstrateState} objects. This class re-implements the
 * corridor arithmetic, road-formation tendency, intent ladder, eligibility gate, step count and
 * corridor-direction neighbour selection so they can be compared with the real
 * {@code SubstrateInterpretationEngine}, {@code GrassWearActuator} and
 * {@code SpatialBehaviorHelper} through {@code PathProductionOracle}.
 *
 * <p>The world mutation policy is modelled separately by {@link PathMutationEmulator}; this class
 * only covers the numerical decision layer.
 */
public final class ReferencePathModel {
    public static final double CORRIDOR_STRENGTH_THRESHOLD = 1e-6;
    public static final double ROAD_FORMATION_THRESHOLD = 0.45;

    public static final double ACTIVATION_PERSIST = InterpretationThresholds.ACTIVATION_PERSIST;
    public static final double MEMORY_PERSIST = InterpretationThresholds.MEMORY_PERSIST;
    public static final double READINESS_HIGH = InterpretationThresholds.READINESS_HIGH;
    public static final double TRANSPORT_CORRIDOR = InterpretationThresholds.TRANSPORT_CORRIDOR;
    public static final double FIELD_DEPTH_SETTLED = InterpretationThresholds.FIELD_DEPTH_SETTLED;
    public static final double LOCAL_DENSITY_SETTLE = InterpretationThresholds.LOCAL_DENSITY_SETTLE;
    public static final double GRADIENT_FRONTIER = InterpretationThresholds.GRADIENT_FRONTIER;
    public static final int PERSISTENCE_TICKS = InterpretationThresholds.PERSISTENCE_TICKS;

    private static final int[][] CARDINAL = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    private static final int[][] EMPIRICAL_CARDINAL = {{0, -1}, {0, 1}, {-1, 0}, {1, 0}};

    private ReferencePathModel() {}

    /** Semantics subset required by the path decision chain. */
    public static final class Semantics {
        public final double activation;
        public final double memory;
        public final double transport;
        public final double fieldDepth;
        public final double readiness;
        public final double capacity;
        public final double convergence;
        public final double evidence;
        public final double localGradient;
        public final double localDensity;
        public final double avgNeighborTransport;
        public final double corridorStrength;
        public final double transportBiasX;
        public final double transportBiasZ;
        public final double collapseTendency;
        public final double recoveryState;
        public final double tradeTendency;
        public final double roadFormationTendency;
        public final double activationLaplacian;

        Semantics(double activation, double memory, double transport, double fieldDepth,
                  double readiness, double capacity, double convergence, double evidence,
                  double localGradient, double localDensity, double avgNeighborTransport,
                  double corridorStrength, double transportBiasX, double transportBiasZ,
                  double collapseTendency, double recoveryState, double tradeTendency,
                  double roadFormationTendency, double activationLaplacian) {
            this.activation = activation;
            this.memory = memory;
            this.transport = transport;
            this.fieldDepth = fieldDepth;
            this.readiness = readiness;
            this.capacity = capacity;
            this.convergence = convergence;
            this.evidence = evidence;
            this.localGradient = localGradient;
            this.localDensity = localDensity;
            this.avgNeighborTransport = avgNeighborTransport;
            this.corridorStrength = corridorStrength;
            this.transportBiasX = transportBiasX;
            this.transportBiasZ = transportBiasZ;
            this.collapseTendency = collapseTendency;
            this.recoveryState = recoveryState;
            this.tradeTendency = tradeTendency;
            this.roadFormationTendency = roadFormationTendency;
            this.activationLaplacian = activationLaplacian;
        }
    }

    public static Semantics semantics(ChunkPos pos, SubstrateState center,
                                      Map<ChunkPos, SubstrateState> snapshot) {
        double activation = center.getActivation();
        double memory = center.getMemory();
        double transport = center.getTransport();
        double fieldDepth = center.getFieldDepth();
        double baseline = center.getBaseline();
        double readiness = center.getReadiness();
        double capacity = center.getCapacity();
        double convergence = center.getConvergence();
        double evidence = computeEvidence(activation, memory, fieldDepth, transport, baseline);

        double aGrad = 0.0, mGrad = 0.0, dGrad = 0.0;
        double sumA = 0.0, sumM = 0.0, sumD = 0.0;
        double sumTransport = 0.0;
        int transportCount = 0;
        int neighbourCount = 0;
        for (int[] dir : EMPIRICAL_CARDINAL) {
            SubstrateState neighbour = snapshot.get(new ChunkPos(pos.x + dir[0], pos.z + dir[1]));
            if (neighbour == null) continue;
            aGrad = Math.max(aGrad, Math.abs(neighbour.getActivation() - activation));
            mGrad = Math.max(mGrad, Math.abs(neighbour.getMemory() - memory));
            dGrad = Math.max(dGrad, Math.abs(neighbour.getFieldDepth() - fieldDepth));
            sumA += neighbour.getActivation();
            sumM += neighbour.getMemory();
            sumD += neighbour.getFieldDepth();
            neighbourCount++;
        }
        double localGradient = Math.max(aGrad, Math.max(mGrad, dGrad));
        double activationLaplacian = neighbourCount > 0 ? (sumA / neighbourCount) - activation : 0.0;

        int activeDensity = 0;
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                SubstrateState state = snapshot.get(new ChunkPos(pos.x + dx, pos.z + dz));
                if (state != null && state.getActivation() >= ACTIVATION_PERSIST) {
                    activeDensity++;
                }
                if (state != null) {
                    sumTransport += state.getTransport();
                    transportCount++;
                }
            }
        }
        double localDensity = activeDensity / 9.0;
        double avgNeighborTransport = transportCount > 0 ? sumTransport / transportCount : 0.0;

        double corridorStrength = computeCorridorStrength(pos, center, snapshot);
        double[] bias = computeTransportBias(pos, center, snapshot);

        double ecologicalStress = clamp01(
            evidence * readiness * 0.55 + localGradient * 8.0 + (1.0 - capacity) * 0.25);
        double migrationPressure = clamp01(
            (1.0 - capacity) * 0.50 + localGradient * 4.0 + readiness * 0.20);
        double recoveryState = clamp01((1.0 - memory / Math.max(0.01, memory + 1.0)) * 0.40
            + capacity * 0.35 + convergence * 0.25);
        double roadFormationTendency = clamp01(
            corridorStrength * 12.0 + transport * 0.35 + activation * 0.15);
        double tradeTendency = clamp01(corridorStrength * 10.0 + memory * 0.25 + capacity * 0.25);
        double collapseTendency = clamp01(
            memory * 0.35 + (1.0 - capacity) * 0.35 + readiness * 0.30);
        // ecologicalStress and migrationPressure are computed only to preserve the production
        // expression order; they are not used by intent selection below.
        if (ecologicalStress < 0.0 || migrationPressure < 0.0) {
            throw new AssertionError("unreachable");
        }

        return new Semantics(activation, memory, transport, fieldDepth, readiness, capacity,
            convergence, evidence, localGradient, localDensity, avgNeighborTransport,
            corridorStrength, bias[0], bias[1], collapseTendency, recoveryState,
            tradeTendency, roadFormationTendency, activationLaplacian);
    }

    /** Exact reproduction of the production intent ladder. */
    public static IntentType inferIntent(Semantics semantics, int persistenceTicks) {
        double act = semantics.activation;
        double mem = semantics.memory;
        double depth = semantics.fieldDepth;
        double readiness = semantics.readiness;
        double trans = semantics.transport;

        if (semantics.collapseTendency > 0.72 && persistenceTicks >= 2) {
            return IntentType.COLLAPSE;
        }
        if (semantics.recoveryState > 0.65 && mem > MEMORY_PERSIST && persistenceTicks >= 2) {
            return IntentType.RECOVER;
        }
        if (act >= ACTIVATION_PERSIST
            && mem >= MEMORY_PERSIST
            && depth >= FIELD_DEPTH_SETTLED
            && semantics.localDensity >= LOCAL_DENSITY_SETTLE
            && persistenceTicks >= PERSISTENCE_TICKS) {
            return IntentType.CREATE_SETTLEMENT;
        }
        if (act >= ACTIVATION_PERSIST
            && mem >= MEMORY_PERSIST * 2.0
            && persistenceTicks >= PERSISTENCE_TICKS) {
            return IntentType.CONTINUE_MINING;
        }
        if (act >= ACTIVATION_PERSIST
            && semantics.corridorStrength >= TRANSPORT_CORRIDOR * 2.0
            && mem >= MEMORY_PERSIST
            && persistenceTicks >= PERSISTENCE_TICKS) {
            return IntentType.INITIATE_TRADE;
        }
        if (semantics.corridorStrength >= TRANSPORT_CORRIDOR
            && act >= ACTIVATION_PERSIST * 0.5
            && persistenceTicks >= PERSISTENCE_TICKS) {
            return IntentType.CREATE_ROAD;
        }
        if (act >= ACTIVATION_PERSIST
            && semantics.localGradient >= GRADIENT_FRONTIER
            && semantics.avgNeighborTransport > trans * 0.5
            && persistenceTicks >= 2) {
            return IntentType.ENGAGE_COMBAT;
        }
        if (act >= ACTIVATION_PERSIST
            && readiness >= READINESS_HIGH
            && semantics.localGradient >= GRADIENT_FRONTIER * 0.5
            && mem >= MEMORY_PERSIST
            && persistenceTicks >= PERSISTENCE_TICKS) {
            return IntentType.EXPAND_TERRITORY;
        }
        if (act >= ACTIVATION_PERSIST * 0.3
            && semantics.localGradient >= GRADIENT_FRONTIER * 0.3
            && persistenceTicks >= 2) {
            return IntentType.EXPLORE;
        }
        if (act >= ACTIVATION_PERSIST * 0.2
            && act < ACTIVATION_PERSIST
            && trans > 0.0) {
            return IntentType.WANDER;
        }
        return null;
    }

    /** Authoritative eligibility: CREATE_ROAD intent OR corridor OR road-formation threshold. */
    public static boolean isEligible(double corridorStrength, double roadFormationTendency,
                                     IntentType intent) {
        return intent == IntentType.CREATE_ROAD
            || corridorStrength >= CORRIDOR_STRENGTH_THRESHOLD
            || roadFormationTendency >= ROAD_FORMATION_THRESHOLD;
    }

    public static int steps(double roadFormationTendency, IntentType intent) {
        int steps = Math.max(1, (int) Math.ceil(roadFormationTendency * 8.0));
        if (intent == IntentType.INITIATE_TRADE || intent == IntentType.CREATE_ROAD) {
            steps = Math.max(steps, 4);
        }
        return steps;
    }

    /** Resolved horizontal corridor step from local + loaded neighbour semantics. */
    public record Direction(int stepX, int stepZ, double strength) {}

    /**
     * Exact reproduction of {@code SpatialBehaviorHelper.resolveCorridorDirection}.
     *
     * <p>{@code semanticsByChunk} must contain semantics for the local chunk and for any loaded
     * neighbour that production would resolve through {@code InterpretationService}.
     * {@code intentsByChunk} carries the neighbour primary intents used by the road/trade link
     * test; may be null for a local-only resolution.
     */
    public static Direction resolveDirection(ChunkPos origin, Semantics self,
                                             Map<ChunkPos, Semantics> semanticsByChunk,
                                             Map<ChunkPos, IntentType> intentsByChunk,
                                             Predicate<ChunkPos> loaded) {
        double biasX = self.transportBiasX;
        double biasZ = self.transportBiasZ;
        double strength = self.corridorStrength;

        for (int[] dir : CARDINAL) {
            ChunkPos neighbourPos = new ChunkPos(origin.x + dir[0], origin.z + dir[1]);
            if (!loaded.test(neighbourPos)) continue;
            Semantics neighbour = semanticsByChunk == null ? null : semanticsByChunk.get(neighbourPos);
            if (neighbour == null) continue;
            double neighbourStrength = neighbour.corridorStrength;
            boolean tradeLink = self.tradeTendency > 0.35 && neighbour.tradeTendency > 0.35;
            IntentType neighbourIntent = intentsByChunk == null ? null : intentsByChunk.get(neighbourPos);
            boolean roadLink = neighbourStrength > TRANSPORT_CORRIDOR
                || neighbourIntent == IntentType.CREATE_ROAD
                || neighbourIntent == IntentType.INITIATE_TRADE;
            if (neighbourStrength > strength * 0.75 || tradeLink || roadLink) {
                biasX += dir[0] * neighbourStrength;
                biasZ += dir[1] * neighbourStrength;
                strength = Math.max(strength, neighbourStrength);
            }
        }

        int stepX = (int) Math.signum(biasX);
        int stepZ = (int) Math.signum(biasZ);
        if (stepX == 0 && stepZ == 0) {
            stepX = self.activationLaplacian >= 0 ? 1 : -1;
        }
        return new Direction(stepX, stepZ, strength);
    }

    public static double computeCorridorStrength(ChunkPos pos, SubstrateState center,
                                                 Map<ChunkPos, SubstrateState> snapshot) {
        double centerTransport = center.getTransport();
        double incoming = 0.0;
        double outgoing = 0.0;
        for (int[] dir : EMPIRICAL_CARDINAL) {
            SubstrateState state = snapshot.get(new ChunkPos(pos.x + dir[0], pos.z + dir[1]));
            if (state == null) continue;
            double neighbourTransport = state.getTransport();
            incoming += Math.max(0.0, neighbourTransport - centerTransport);
            outgoing += Math.max(0.0, centerTransport - neighbourTransport);
        }
        return (incoming + outgoing) / 4.0;
    }

    public static double[] computeTransportBias(ChunkPos pos, SubstrateState center,
                                                Map<ChunkPos, SubstrateState> snapshot) {
        double biasX = 0.0;
        double biasZ = 0.0;
        double centerTransport = center.getTransport();
        for (int[] dir : CARDINAL) {
            SubstrateState state = snapshot.get(new ChunkPos(pos.x + dir[0], pos.z + dir[1]));
            if (state == null) continue;
            double delta = state.getTransport() - centerTransport;
            biasX += dir[0] * delta;
            biasZ += dir[1] * delta;
        }
        double mag = Math.hypot(biasX, biasZ);
        if (mag > 1e-6) {
            biasX /= mag;
            biasZ /= mag;
        }
        return new double[] {biasX, biasZ};
    }

    private static double computeEvidence(double activation, double memory, double fieldDepth,
                                          double transport, double baseline) {
        double magnitude = Math.max(0.0, activation) + Math.max(0.0, memory)
            + Math.max(0.0, fieldDepth) + Math.max(0.0, transport) + Math.abs(baseline);
        if (!Double.isFinite(magnitude) || magnitude <= 0.0) {
            return 0.0;
        }
        return 1.0 - Math.exp(-magnitude / SubstrateState.EVIDENCE_REFERENCE);
    }

    private static double clamp01(double value) {
        return Math.max(0.0, Math.min(1.0, value));
    }
}
