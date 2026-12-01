package com.utdmod.reference;

import com.utdmod.config.UTDConfig;
import com.utdmod.interpretation.SubstrateInterpretationEngine;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.FieldDerivative;
import com.utdmod.tension.FieldStepContext;
import com.utdmod.tension.ModalParams;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SubstrateTransport;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Explicit reproduction of the production gather/apply substrate integration sequence.
 *
 * <p>Every state transition, derivative, gate, timer, clamp and spatial operator is executed
 * by the real production classes. Only the Minecraft-bound orchestration (world/chunk lookup,
 * impulse queues, telemetry) is reproduced here. See {@code PRODUCTION_CONTRACT.md}.
 */
public final class ReferenceIntegrator {
    private static final double MINING_RATE_DECAY = 0.980;

    private final ParameterSet parameters;
    private final boolean modalEnabled;
    private final Map<Long, Double> miningRate = new LinkedHashMap<>();
    private final Map<Long, Double> pendingImpulses = new LinkedHashMap<>();
    private final ModalParams modalParams = new ModalParams();

    public ReferenceIntegrator(ParameterSet parameters, boolean modalEnabled) {
        this.parameters = parameters;
        this.modalEnabled = modalEnabled;
    }

    public ParameterSet parameters() {
        return parameters;
    }

    public boolean modalEnabled() {
        return modalEnabled;
    }

    public void enqueueImpulse(ChunkPos pos, double amount) {
        pendingImpulses.merge(Keys.of(pos.x, pos.z), amount, Double::sum);
    }

    /** Production {@code ChunkTensionManager.addMiningTension} impulse + rate tracker. */
    public void addMiningImpulse(ChunkPos pos, String blockId) {
        long key = Keys.of(pos.x, pos.z);
        double base = InputType.miningBase(blockId == null ? "stone" : blockId);
        double currentRate = miningRate.getOrDefault(key, 0.0);
        double applied = base * (1.0 + currentRate * 0.12);
        miningRate.put(key, currentRate + 1.0);
        enqueueImpulse(pos, applied);
    }

    public void addAspect(ChunkPos pos, com.utdmod.tension.AspectType aspect, double value) {
        if (!modalEnabled || aspect == null) {
            return;
        }
        if (boundGrid == null) {
            throw new IllegalStateException("integrator not bound to a grid");
        }
        // Parity with ChunkTensionData.addModalContribution: touching modal also
        // schedules the chunk by materializing a substrate state.
        boundGrid.getOrCreateState(pos);
        boundGrid.getOrCreateModal(pos).addInput(aspect, value);
    }

    private SyntheticGrid boundGrid;

    public void bind(SyntheticGrid grid) {
        this.boundGrid = grid;
    }

    private double consumeImpulse(ChunkPos pos) {
        Double value = pendingImpulses.remove(Keys.of(pos.x, pos.z));
        return value == null ? 0.0 : value;
    }

    private void decayMiningRates() {
        List<Long> remove = new ArrayList<>();
        for (Map.Entry<Long, Double> e : miningRate.entrySet()) {
            double next = e.getValue() * MINING_RATE_DECAY;
            if (next < 0.01) {
                remove.add(e.getKey());
            } else {
                e.setValue(next);
            }
        }
        for (Long key : remove) {
            miningRate.remove(key);
        }
    }

    public static final class CellStep {
        public ChunkPos pos;
        public boolean loaded;
        public double prevA, prevM, prevD, prevB, prevS;
        public SubstrateState next;

        public double externalInput;
        public double impulse;
        public double coherenceGate;
        public double organization;
        public double memoryGate;
        public double stabilityGate;

        public double incomingTransport;
        public double absoluteThroughput;
        public double regionalTarget;
        public double aspectExposure;

        public double activationGradient;
        public double memoryGradient;
        public double depthGradient;
        public double activationLaplacian;
        public double memoryLaplacian;
        public double depthLaplacian;

        public double dA, dM, dD, dB, dS;
        public double sBuild, sRecenter, sImpulseLoss, sBurstLoss;

        public double localTension;
        public double globalTension;
        public int loadedNeighborCount;
        public double corridorStrength;
        public double roadTendency;
    }

    public static final class StepResult {
        public final List<CellStep> cells;
        public final double globalTension;

        StepResult(List<CellStep> cells, double globalTension) {
            this.cells = List.copyOf(cells);
            this.globalTension = globalTension;
        }
    }

    public StepResult step(SyntheticGrid grid, long serverTick, long integrationStep) {
        bind(grid);
        Map<ChunkPos, SubstrateState> snapshot = grid.snapshotStates();
        Map<ChunkPos, ModalState> modals = grid.modalMap();
        decayMiningRates();

        List<ChunkPos> positions = grid.integrationCandidates();
        Map<ChunkPos, SubstrateState> nextStates = new LinkedHashMap<>();
        List<CellStep> cells = new ArrayList<>(positions.size());

        for (ChunkPos pos : positions) {
            SubstrateState current = snapshot.get(pos);
            if (current == null) {
                current = new SubstrateState();
            }

            SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, current, snapshot);
            double incoming = SubstrateTransport.computeIncoming(pos, current, parameters, snapshot);
            double absoluteThroughput = SubstrateTransport.computeAbsoluteThroughput(
                pos, current, parameters, snapshot);

            final Map<ChunkPos, ModalState> modalLookup = modals;
            RegionalBaseline.AspectHistoryLookup aspectLookup = samplePos -> {
                ModalState m = modalLookup.get(samplePos);
                return m == null ? 0.0 : m.meanExposure();
            };
            double regionalTarget = RegionalBaseline.mooreNeighborhoodTarget(
                pos, current, snapshot::get, aspectLookup,
                parameters.baselineAspectHistoryWeight, parameters.baselineRegionRadius);

            ModalState localModal = modals.get(pos);
            double aspectExposure = localModal == null ? 0.0 : localModal.meanExposure();

            double external = consumeImpulse(pos);
            if (UTDConfig.substrateGameplayTuningEnabled) {
                // Production-only gameplay bias; inactive in reference defaults.
                external += UTDConfig.substrateLocalTensionBias * current.computeLocalTension();
            }

            double prevA = current.getActivation();
            double prevM = current.getMemory();
            double prevD = current.getFieldDepth();
            double prevB = current.getBaseline();
            double prevS = current.getStructuralResistance();

            double coherence = Gates.coherence(stencil);
            double organization = Gates.organization(stencil, incoming);

            SubstrateState next = current.integrateCopy(
                external, incoming, absoluteThroughput, regionalTarget,
                aspectExposure, stencil, parameters);
            nextStates.put(pos, next);

            double memoryGate = Gates.rampGate(next.getMemoryTimerSeconds(),
                parameters.memoryQualificationSeconds, parameters.memoryFormationRampSeconds);
            double stabilityGate = Gates.rampGate(next.getStabilityTimerSeconds(),
                parameters.sStabilityQualificationSeconds, parameters.sStabilityRampSeconds);

            FieldStepContext ctx = new FieldStepContext(
                memoryGate, stabilityGate, next.getBurstEwma(), coherence,
                Math.max(0.0, external), next.getActivationExposure(), next.getFlowExposure(),
                Math.max(0.0, regionalTarget), Math.max(0.0, aspectExposure));
            FieldDerivative derivative = FieldDerivative.computeUnified(
                prevA, prevM, prevD, prevB, prevS, stencil, external, incoming, parameters, ctx);

            double recenter = -(prevS - parameters.sNeutral) * parameters.sRecenterRate;
            double impulseExcess = Math.max(0.0, Math.max(0.0, external) - parameters.sImpulseThreshold);
            double impulseLoss = parameters.sImpulseGain * impulseExcess * impulseExcess;
            double burstExcess = Math.max(0.0, next.getBurstEwma() - parameters.sBurstRateThreshold);
            double burstLoss = parameters.sBurstGain * burstExcess * burstExcess;
            double build = derivative.dStructuralResistance - recenter + impulseLoss + burstLoss;

            CellStep cell = new CellStep();
            cell.pos = pos;
            cell.loaded = grid.isLoaded(pos);
            cell.prevA = prevA;
            cell.prevM = prevM;
            cell.prevD = prevD;
            cell.prevB = prevB;
            cell.prevS = prevS;
            cell.next = next;
            cell.externalInput = external;
            cell.impulse = Math.max(0.0, external);
            cell.coherenceGate = coherence;
            cell.organization = organization;
            cell.memoryGate = memoryGate;
            cell.stabilityGate = stabilityGate;
            cell.incomingTransport = incoming;
            cell.absoluteThroughput = absoluteThroughput;
            cell.regionalTarget = regionalTarget;
            cell.aspectExposure = aspectExposure;
            cell.activationGradient = stencil.activationGradient;
            cell.memoryGradient = stencil.memoryGradient;
            cell.depthGradient = stencil.depthGradient;
            cell.activationLaplacian = stencil.activationLaplacian;
            cell.memoryLaplacian = stencil.memoryLaplacian;
            cell.depthLaplacian = stencil.depthLaplacian;
            cell.dA = derivative.dActivation;
            cell.dM = derivative.dMemory;
            cell.dD = derivative.dDepth;
            cell.dB = derivative.dBaseline;
            cell.dS = derivative.dStructuralResistance;
            cell.sBuild = build;
            cell.sRecenter = recenter;
            cell.sImpulseLoss = impulseLoss;
            cell.sBurstLoss = burstLoss;
            cell.loadedNeighborCount = grid.loadedNeighborCount4(pos);
            cells.add(cell);
        }

        grid.apply(nextStates);

        // Production modal pass runs after substrate apply, over the same loaded positions.
        if (modalEnabled) {
            for (ChunkPos pos : positions) {
                grid.getOrCreateModal(pos).integrateStep(modalParams);
            }
        }

        double globalTension = grid.globalTension();
        Map<ChunkPos, SubstrateState> post = grid.liveStateMap();
        for (CellStep cell : cells) {
            cell.localTension = SubstrateObservationModelLocal.tension(cell.next);
            cell.globalTension = globalTension;
            SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
                cell.pos, cell.next, post);
            cell.corridorStrength = semantics.corridorStrength;
            cell.roadTendency = semantics.roadFormationTendency;
        }
        return new StepResult(cells, globalTension);
    }

    /** Tiny indirection so the production observation call is obvious and traceable. */
    private static final class SubstrateObservationModelLocal {
        static double tension(SubstrateState state) {
            return com.utdmod.tension.SubstrateObservationModel.computeLocalTension(state);
        }
    }
}
