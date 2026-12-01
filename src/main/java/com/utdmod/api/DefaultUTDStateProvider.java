package com.utdmod.api;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.core.TensionManager;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.ecology.EcologicalEndogenousCoupling;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.RegionHistory;
import com.utdmod.environment.EnvironmentalState;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.GameplayIntent;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;

import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Default read-only {@link UTDStateProvider}.
 *
 * <p>Every read path is defensive: it copies out of the owning manager, never exposes a mutable
 * internal object, never force-loads a chunk, and never creates state merely to answer a query.
 */
final class DefaultUTDStateProvider implements UTDStateProvider {

    static final DefaultUTDStateProvider INSTANCE = new DefaultUTDStateProvider();

    private static final List<CapabilityDescriptor> CAPABILITIES = List.of(
        new CapabilityDescriptor(CAPABILITY_SUBSTRATE, 1),
        new CapabilityDescriptor(CAPABILITY_SEMANTICS, 1),
        new CapabilityDescriptor(CAPABILITY_MODAL, 1),
        new CapabilityDescriptor(CAPABILITY_ECOLOGY, 1),
        new CapabilityDescriptor(CAPABILITY_ENDOGENOUS_COUPLING, 1),
        new CapabilityDescriptor(CAPABILITY_REGION, 1),
        new CapabilityDescriptor(CAPABILITY_GLOBAL, 1));

    private DefaultUTDStateProvider() {}

    @Override
    public int getApiVersion() {
        return API_VERSION;
    }

    @Override
    public Collection<CapabilityDescriptor> getCapabilities() {
        return CAPABILITIES;
    }

    private static void requireServerThread(ServerWorld world, String method) {
        if (world == null) {
            return;
        }
        MinecraftServer server = world.getServer();
        if (server != null && !server.isOnThread()) {
            throw new IllegalStateException(
                "UTDStateProvider." + method + " must be called on the server thread");
        }
    }

    @Override
    public Optional<SubstrateSnapshot> getSubstrate(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getSubstrate");
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return Optional.empty();
        }
        String worldId = world.getRegistryKey().getValue().toString();
        long tick = world.getTime();
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        SubstrateState substrate = data.getSubstrateStatesView().get(pos);
        if (substrate == null) {
            return Optional.of(SubstrateSnapshot.uninitialized(worldId, pos.x, pos.z, tick));
        }
        double tension = SubstrateObservationModel.computeLocalTension(substrate);
        double exposure = data.getTraversalExposure(pos);
        return Optional.of(new SubstrateSnapshot(
            SnapshotAvailability.AVAILABLE, worldId, pos.x, pos.z, tick,
            substrate.getActivation(), substrate.getMemory(), substrate.getFieldDepth(),
            substrate.getTransport(), substrate.getStructuralResistance(),
            substrate.getBaseline(), tension, exposure));
    }

    @Override
    public Optional<ModalSnapshot> getModal(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getModal");
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return Optional.empty();
        }
        String worldId = world.getRegistryKey().getValue().toString();
        long tick = world.getTime();
        if (!UTDConfig.modalEnabled) {
            return Optional.of(ModalSnapshot.unavailable(worldId, pos.x, pos.z, tick));
        }
        ChunkInterpretation interp = InterpretationService.get(world, pos);
        if (interp == null || interp.modalSemantics == null) {
            return Optional.of(ModalSnapshot.uninitialized(worldId, pos.x, pos.z, tick));
        }
        com.utdmod.interpretation.ModalSemantics m = interp.modalSemantics;
        java.util.LinkedHashMap<String, Double> sig = new java.util.LinkedHashMap<>();
        m.aspectSignature.forEach((k, v) -> sig.put(k.name(), v));
        return Optional.of(new ModalSnapshot(
            SnapshotAvailability.AVAILABLE, worldId, pos.x, pos.z, tick,
            m.dominantAspect == null ? "NONE" : m.dominantAspect.name(),
            m.dominanceMagnitude,
            m.secondaryAspect == null ? "NONE" : m.secondaryAspect.name(),
            m.totalIntensity,
            java.util.Collections.unmodifiableMap(sig)));
    }

    @Override
    public Optional<EndogenousCouplingSnapshot> getEndogenousCoupling(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getEndogenousCoupling");
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return Optional.empty();
        }
        String worldId = world.getRegistryKey().getValue().toString();
        long tick = world.getTime();
        LocalEcologyState local = RegionEcologyManager.localEcologyStateFor(world, pos);
        if (local == null) {
            return Optional.of(EndogenousCouplingSnapshot.uninitialized(worldId, pos.x, pos.z, tick));
        }
        EndogenousSource signal = EcologicalEndogenousCoupling.signal(
            local.environment(), local.succession());
        return Optional.of(new EndogenousCouplingSnapshot(
            SnapshotAvailability.AVAILABLE, worldId, pos.x, pos.z, tick,
            signal.organicMemoryForcing(), signal.structuralDepthForcing(), signal.isZero()));
    }

    @Override
    public Optional<SemanticSnapshot> getSemantics(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getSemantics");
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return Optional.empty();
        }
        String worldId = world.getRegistryKey().getValue().toString();
        long tick = world.getTime();
        ChunkInterpretation interpretation = InterpretationService.get(world, pos);
        if (interpretation == null || interpretation.semantics == null) {
            return Optional.of(SemanticSnapshot.uninitialized(worldId, pos.x, pos.z, tick));
        }
        SubstrateSemantics s = interpretation.semantics;
        GameplayIntent intent = interpretation.primaryIntent;
        return Optional.of(new SemanticSnapshot(
            SnapshotAvailability.AVAILABLE, worldId, pos.x, pos.z, tick, s.schemaVersion,
            s.activation, s.memory, s.deepHistory, s.resistance, s.regionalPressure, s.depthRaw,
            s.ecologicalStress, s.environmentalStability, s.migrationPressure,
            s.corridorStrength, s.territorialPressure, s.recoveryState,
            s.prosperityPotential, s.explorationTendency, s.conflictTendency,
            s.settlementTendency, s.roadFormationTendency, s.tradeTendency,
            s.expansionTendency, s.collapseTendency,
            s.localGradient, s.localDensity, s.avgNeighborTransport,
            s.transportBiasX, s.transportBiasZ,
            intent == null ? "NONE" : intent.type.name(),
            intent == null ? 0.0 : intent.confidence,
            intent == null || intent.reason == null ? "" : intent.reason,
            intent == null ? 0 : intent.persistenceTicks));
    }

    @Override
    public Optional<EcologySnapshot> getEcology(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getEcology");
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return Optional.empty();
        }
        String worldId = world.getRegistryKey().getValue().toString();
        long tick = world.getTime();
        LocalEcologyState local = RegionEcologyManager.localEcologyStateFor(world, pos);
        if (local == null) {
            return Optional.of(EcologySnapshot.uninitialized(worldId, pos.x, pos.z, tick));
        }
        EnvironmentalState environment = local.environment();
        return Optional.of(new EcologySnapshot(
            SnapshotAvailability.AVAILABLE, worldId, pos.x, pos.z, tick,
            local.succession().stage().name(),
            local.succession().stage().index(),
            local.succession().stage().family().name(),
            local.succession().degradationProgress(),
            local.succession().recoveryProgress(),
            local.succession().groundDisturbance(),
            local.succession().vegetationCondition(),
            local.succession().regenerationPotential(),
            local.succession().ecologicalStability(),
            local.succession().soilMaturity(),
            local.succession().lastSuccessionUpdate(),
            environment.isInitialized(),
            environment.pioneer(), environment.grass(), environment.shrub(), environment.tree(),
            environment.nutrients(), environment.litter(), environment.habitatComplexity(),
            local.localDisturbance(),
            local.dominantType() == null ? null : local.dominantType().label(),
            local.lastUpdateTick(), local.environmentLastStepTick()));
    }

    @Override
    public Optional<RegionSnapshot> getRegion(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getRegion");
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return Optional.empty();
        }
        String worldId = world.getRegistryKey().getValue().toString();
        long tick = world.getTime();
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        SubstrateState substrate = data.getSubstrateStatesView().get(pos);
        if (substrate == null) {
            return Optional.of(RegionSnapshot.uninitialized(worldId, pos.x, pos.z, tick));
        }
        Region region = RegionManager.getRegionForChunk(world, pos);
        if (region == null) {
            return Optional.of(RegionSnapshot.noRegion(worldId, pos.x, pos.z, tick));
        }
        RegionHistory history = RegionEcologyManager.historyState(region.getIdentityId());
        if (history == null) {
            history = new RegionHistory();
        }
        return Optional.of(new RegionSnapshot(
            SnapshotAvailability.AVAILABLE, worldId, pos.x, pos.z, tick,
            region.getIdentityId(), region.getState().name(), region.getAge(), region.getMaturity(),
            region.getMeanTension(), region.getMaxTension(), region.getVarianceTension(),
            region.getActiveFraction(), region.getMeanDepth(), region.getMeanMemory(),
            region.getMeanActivation(), region.getFracturedChunks(),
            region.getCentroidX(), region.getCentroidZ(), region.getChunkCount(),
            history.getTreesCut(), history.getBlocksMined(), history.getFiresStarted(),
            history.getStructuresBuilt(), history.getAnimalsKilled(), history.getCropsHarvested(),
            history.getAge()));
    }

    @Override
    public Optional<GlobalSnapshot> getGlobal(ServerWorld world) {
        if (world == null) {
            return Optional.empty();
        }
        requireServerThread(world, "getGlobal");
        return Optional.of(new GlobalSnapshot(
            SnapshotAvailability.AVAILABLE,
            world.getRegistryKey().getValue().toString(),
            world.getTime(),
            TensionManager.getTension(),
            TensionManager.getMaxTension(),
            TensionManager.getVariance(),
            TensionManager.getActiveFraction(),
            TensionManager.getMeanDepth(),
            TensionManager.getMeanMemory(),
            TensionManager.isStormActive(),
            TensionManager.getCorruptionLevel(),
            com.utdmod.core.RegionManager.getRegions().size()));
    }
}
