package com.utdmod.reference;

import com.utdmod.interpretation.SubstrateInterpretationEngine;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SubstrateTransport;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/**
 * Executes a {@link ReferenceConfig} on a {@link SyntheticGrid} using
 * {@link ReferenceIntegrator} (which delegates all dynamics to production classes).
 *
 * <p>Server ticks and integration steps are distinct: input is applied at server-tick
 * granularity, substrate integration fires every {@code integration.every} ticks (default 5),
 * and region/global hooks follow their production cadences (20 / 200 ticks, every tick).
 */
public final class ReferenceRunner {
    private ReferenceRunner() {}

    public static final class Summary {
        public long integrationSteps;
        public long records;
        public long appliedInputs;
        public long excludedInputs;
        public long outOfGridImpulses;
        public long regionRefreshHooks;
        public long diagnosticsHooks;
        public double finalGlobalTension;
        public final Map<ChunkPos, SubstrateState> finalStates = new LinkedHashMap<>();
        public final List<String> warnings = new ArrayList<>();
        public int loadedMaterializedFinal;
    }

    public static Summary run(ReferenceConfig config, String contractHash, String parameterHash,
                              Consumer<StepRecord> sink) {
        ParameterSet parameters = ParameterSet.runtime();
        Summary summary = new Summary();
        summary.warnings.addAll(ParameterSnapshot.effectiveOverrideWarnings(parameters));
        if (!config.modalEnabled) {
            summary.warnings.add("modal disabled: aspect channels remain at production zero (no-op)");
        }

        SyntheticGrid grid = new SyntheticGrid(config.width, config.height);
        for (ChunkPos pos : grid.allPositionsSorted()) {
            grid.setLoaded(pos.x, pos.z, config.isLoaded(pos.x, pos.z));
        }

        double[] defaultInitial = config.defaultInitial == null
            ? new double[] {0, 0, 0, 0, 0.5}
            : config.defaultInitial;
        if (config.materializeLoaded) {
            for (ChunkPos pos : grid.loadedPositionsSorted()) {
                grid.materialize(pos, defaultInitial[0], defaultInitial[1], defaultInitial[2],
                    defaultInitial[3], defaultInitial[4], 0, 0, 0, 0, 0);
            }
        }
        for (Map.Entry<Long, double[]> e : config.initialCells.entrySet()) {
            double[] v = e.getValue();
            grid.materialize(new ChunkPos(Keys.x(e.getKey()), Keys.z(e.getKey())),
                v[0], v[1], v[2], v[3], v[4], 0, 0, 0, 0, 0);
        }
        for (Map.Entry<Long, double[]> e : config.initialTimers.entrySet()) {
            double[] v = e.getValue();
            grid.setTimers(new ChunkPos(Keys.x(e.getKey()), Keys.z(e.getKey())),
                v[0], v[1], v[2], v[3], v[4]);
        }

        ReferenceIntegrator integrator = new ReferenceIntegrator(parameters, config.modalEnabled);
        integrator.bind(grid);

        Map<Long, List<ScheduledInput>> inputsByTick = new LinkedHashMap<>();
        for (ScheduledInput input : config.schedule) {
            inputsByTick.computeIfAbsent(input.tick, k -> new ArrayList<>()).add(input);
        }
        Map<Long, List<ReferenceConfig.ExtraAspect>> aspectsByTick = new LinkedHashMap<>();
        for (Map.Entry<Long, List<ReferenceConfig.ExtraAspect>> e : config.extraAspects.entrySet()) {
            for (ReferenceConfig.ExtraAspect aspect : e.getValue()) {
                aspectsByTick.computeIfAbsent(aspect.tick, k -> new ArrayList<>()).add(aspect);
            }
        }

        long integrationStep = 0;
        for (ChunkPos pos : grid.materializedPositionsSorted()) {
            sink.accept(preStepRecord(config, grid, pos, contractHash, parameterHash, 0, 0));
            summary.records++;
        }

        for (long tick = 1; tick <= config.totalTicks; tick++) {
            List<ScheduledInput> scheduled = inputsByTick.get(tick);
            if (scheduled != null) {
                for (ScheduledInput input : scheduled) {
                    summary.appliedInputs++;
                    applyInput(config, grid, integrator, input, summary);
                }
            }
            List<ReferenceConfig.ExtraAspect> aspects = aspectsByTick.get(tick);
            if (aspects != null) {
                for (ReferenceConfig.ExtraAspect extra : aspects) {
                    ChunkPos pos = new ChunkPos(extra.chunkX, extra.chunkZ);
                    grid.getOrCreateState(pos);
                    integrator.addAspect(pos, extra.aspect, extra.value);
                }
            }

            boolean integrate = ReferenceTickLoop.isIntegrationTick(tick, config.integrationEvery);
            if (integrate) {
                integrationStep++;
                ReferenceIntegrator.StepResult result = integrator.step(grid, tick, integrationStep);
                for (ReferenceIntegrator.CellStep cell : result.cells) {
                    sink.accept(fromCell(config, grid, cell, contractHash, parameterHash,
                        integrationStep, tick));
                    summary.records++;
                }
            } else if ("tick".equals(config.snapshotMode) || "both".equals(config.snapshotMode)) {
                double global = grid.globalTension();
                for (ChunkPos pos : grid.materializedPositionsSorted()) {
                    StepRecord record = preStepRecord(config, grid, pos, contractHash, parameterHash,
                        integrationStep, tick);
                    record.globalTension = global;
                    sink.accept(record);
                    summary.records++;
                }
            }

            if (ReferenceTickLoop.isRegionRefreshTick(tick)) {
                summary.regionRefreshHooks++;
            }
            if (ReferenceTickLoop.isDiagnosticsTick(tick)) {
                summary.diagnosticsHooks++;
            }
        }

        for (ScheduledInput input : config.schedule) {
            if (input.tick < 0 || input.tick > config.totalTicks) {
                summary.excludedInputs++;
            }
        }

        summary.integrationSteps = integrationStep;
        summary.finalGlobalTension = grid.globalTension();
        summary.loadedMaterializedFinal = grid.loadedMaterializedCount();
        for (ChunkPos pos : grid.materializedPositionsSorted()) {
            summary.finalStates.put(pos, grid.find(pos).state.snapshotCopy());
        }
        return summary;
    }

    private static void applyInput(ReferenceConfig config, SyntheticGrid grid,
                                   ReferenceIntegrator integrator, ScheduledInput input,
                                   Summary summary) {
        ChunkPos pos = new ChunkPos(input.chunkX, input.chunkZ);
        grid.getOrCreateState(pos);

        if (input.type == InputType.CUSTOM && Double.isNaN(input.magnitudeOverride)) {
            throw new IllegalArgumentException("CUSTOM input requires an explicit magnitude: " + input);
        }

        if (input.type.isMining()) {
            // Phase 2 fix: the typed block id is authoritative when no explicit override was
            // supplied. Passing only the override silently remapped every MINING_* input to
            // the "stone" base.
            integrator.addMiningImpulse(pos,
                input.blockIdOverride != null ? input.blockIdOverride : input.type.blockId);
        } else {
            double base = input.baseMagnitude();
            if (!Double.isFinite(base)) {
                throw new IllegalArgumentException("non-finite input magnitude: " + input);
            }
            integrator.enqueueImpulse(pos, base);
            if (input.type.spreadToCardinalNeighbors) {
                int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
                for (int[] d : dirs) {
                    int nx = pos.x + d[0];
                    int nz = pos.z + d[1];
                    // Production materializes persisted halo states for out-of-grid
                    // neighbours too. They remain unloaded (never integrated) but are
                    // visible to snapshot/stencil/transport neighbour lookups.
                    ChunkPos neighbor = new ChunkPos(nx, nz);
                    grid.getOrCreateState(neighbor);
                    integrator.enqueueImpulse(neighbor,
                        base * InputType.FORESTRY_NEIGHBOR_FRACTION);
                    if (!config.inBounds(nx, nz)) {
                        summary.outOfGridImpulses++;
                    }
                }
            }
        }

        double[] aspects = input.type.aspectVector();
        for (AspectType aspect : AspectType.values()) {
            double value = aspects[aspect.index];
            if (value > 0.0) {
                integrator.addAspect(pos, aspect, value);
            }
        }
    }

    private static StepRecord preStepRecord(ReferenceConfig config, SyntheticGrid grid,
                                            ChunkPos pos, String contractHash,
                                            String parameterHash, long integrationStep,
                                            long serverTick) {
        SyntheticChunk chunk = grid.find(pos);
        SubstrateState state = chunk.state;
        Map<ChunkPos, SubstrateState> snapshot = grid.snapshotStates();
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, state, snapshot);
        double incoming = SubstrateTransport.computeIncoming(pos, state,
            ParameterSet.runtime(), snapshot);
        double absolute = SubstrateTransport.computeAbsoluteThroughput(pos, state,
            ParameterSet.runtime(), snapshot);
        Map<ChunkPos, ModalState> modals = grid.modalMap();
        RegionalBaseline.AspectHistoryLookup lookup = samplePos -> {
            ModalState modal = modals.get(samplePos);
            return modal == null ? 0.0 : modal.meanExposure();
        };
        double regional = RegionalBaseline.mooreNeighborhoodTarget(pos, state, snapshot::get, lookup,
            ParameterSet.runtime().baselineAspectHistoryWeight,
            ParameterSet.runtime().baselineRegionRadius);
        ModalState modal = chunk.modal;
        double aspectExposure = modal == null ? 0.0 : modal.meanExposure();

        StepRecord record = baseRecord(config, pos, contractHash, parameterHash,
            integrationStep, serverTick, chunk.loaded);
        record.activation = state.getActivation();
        record.memory = state.getMemory();
        record.depth = state.getFieldDepth();
        record.baseline = state.getBaseline();
        record.structuralResistance = state.getStructuralResistance();
        record.externalInput = 0.0;
        record.impulse = 0.0;
        record.burstEwma = state.getBurstEwma();
        record.memoryTimerSeconds = state.getMemoryTimerSeconds();
        record.stabilityTimerSeconds = state.getStabilityTimerSeconds();
        record.memoryGate = Gates.rampGate(state.getMemoryTimerSeconds(),
            ParameterSet.runtime().memoryQualificationSeconds,
            ParameterSet.runtime().memoryFormationRampSeconds);
        record.stabilityGate = Gates.rampGate(state.getStabilityTimerSeconds(),
            ParameterSet.runtime().sStabilityQualificationSeconds,
            ParameterSet.runtime().sStabilityRampSeconds);
        record.coherenceGate = Gates.coherence(stencil);
        record.organization = Gates.organization(stencil, incoming);
        record.incomingTransport = incoming;
        record.transport = state.getTransport();
        record.absoluteThroughput = absolute;
        record.regionalTarget = regional;
        record.aspectExposure = aspectExposure;
        record.activationExposure = state.getActivationExposure();
        record.flowExposure = state.getFlowExposure();
        record.activationGradient = stencil.activationGradient;
        record.memoryGradient = stencil.memoryGradient;
        record.depthGradient = stencil.depthGradient;
        record.activationLaplacian = stencil.activationLaplacian;
        record.memoryLaplacian = stencil.memoryLaplacian;
        record.depthLaplacian = stencil.depthLaplacian;
        record.localTension = SubstrateObservationModel.computeLocalTension(state);
        record.globalTension = grid.globalTension();
        record.loadedNeighborCount = grid.loadedNeighborCount4(pos);
        fillAspects(record, modal);
        SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
            pos, state, grid.liveStateMap());
        record.corridorStrength = semantics.corridorStrength;
        record.roadTendency = semantics.roadFormationTendency;
        record.unavailable.add("derivatives.pre_step");
        return record;
    }

    private static StepRecord fromCell(ReferenceConfig config, SyntheticGrid grid,
                                       ReferenceIntegrator.CellStep cell, String contractHash,
                                       String parameterHash, long integrationStep, long serverTick) {
        SyntheticChunk chunk = grid.find(cell.pos);
        SubstrateState next = cell.next;
        StepRecord record = baseRecord(config, cell.pos, contractHash, parameterHash,
            integrationStep, serverTick, cell.loaded);
        record.activation = next.getActivation();
        record.memory = next.getMemory();
        record.depth = next.getFieldDepth();
        record.baseline = next.getBaseline();
        record.structuralResistance = next.getStructuralResistance();
        record.externalInput = cell.externalInput;
        record.impulse = cell.impulse;
        record.burstEwma = next.getBurstEwma();
        record.memoryTimerSeconds = next.getMemoryTimerSeconds();
        record.stabilityTimerSeconds = next.getStabilityTimerSeconds();
        record.memoryGate = cell.memoryGate;
        record.stabilityGate = cell.stabilityGate;
        record.coherenceGate = cell.coherenceGate;
        record.organization = cell.organization;
        record.dActivation = cell.dA;
        record.dMemory = cell.dM;
        record.dDepth = cell.dD;
        record.dBaseline = cell.dB;
        record.dResistance = cell.dS;
        record.sBuild = cell.sBuild;
        record.sRecenter = cell.sRecenter;
        record.sImpulseLoss = cell.sImpulseLoss;
        record.sBurstLoss = cell.sBurstLoss;
        record.incomingTransport = cell.incomingTransport;
        record.transport = next.getTransport();
        record.absoluteThroughput = cell.absoluteThroughput;
        record.regionalTarget = cell.regionalTarget;
        record.aspectExposure = cell.aspectExposure;
        record.activationExposure = next.getActivationExposure();
        record.flowExposure = next.getFlowExposure();
        record.activationGradient = cell.activationGradient;
        record.memoryGradient = cell.memoryGradient;
        record.depthGradient = cell.depthGradient;
        record.activationLaplacian = cell.activationLaplacian;
        record.memoryLaplacian = cell.memoryLaplacian;
        record.depthLaplacian = cell.depthLaplacian;
        record.localTension = cell.localTension;
        record.globalTension = cell.globalTension;
        record.loadedNeighborCount = cell.loadedNeighborCount;
        record.corridorStrength = cell.corridorStrength;
        record.roadTendency = cell.roadTendency;
        fillAspects(record, chunk.modal);
        return record;
    }

    private static StepRecord baseRecord(ReferenceConfig config, ChunkPos pos,
                                         String contractHash, String parameterHash,
                                         long integrationStep, long serverTick, boolean loaded) {
        StepRecord record = new StepRecord();
        record.experimentId = config.experimentId;
        record.family = config.family;
        record.experimentClass = config.experimentClass;
        record.contractHash = contractHash;
        record.parameterHash = parameterHash;
        record.integrationStep = integrationStep;
        record.serverTick = serverTick;
        record.simTimeSeconds = serverTick / 20.0;
        record.chunkX = pos.x;
        record.chunkZ = pos.z;
        record.loaded = loaded;
        record.materialized = true;
        record.regionState = "NOT_IMPLEMENTED";
        record.pathDenial = "NOT_IMPLEMENTED";
        record.unavailable.add("region.id");
        record.unavailable.add("region.size");
        record.unavailable.add("region.age");
        record.unavailable.add("region.maturity");
        record.unavailable.add("region.mean_tension");
        record.unavailable.add("region.state");
        record.unavailable.add("path.eligibility");
        record.unavailable.add("path.wear");
        if (!config.modalEnabled) {
            record.unavailable.add("aspect.channels.modal_disabled");
        }
        return record;
    }

    private static void fillAspects(StepRecord record, ModalState modal) {
        if (modal == null) {
            return;
        }
        for (AspectType aspect : AspectType.values()) {
            record.aspectIntensityChannels[aspect.index] = modal.getIntensity(aspect);
            record.aspectExposureChannels[aspect.index] = modal.getExposure(aspect);
        }
    }
}
