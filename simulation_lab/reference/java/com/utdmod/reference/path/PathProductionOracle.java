package com.utdmod.reference.path;

import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.GameplayIntent;
import com.utdmod.interpretation.InterpretationService;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SubstrateInterpretationEngine;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.reference.util.HeadlessBootstrap;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;

import java.io.File;
import java.lang.reflect.Field;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

/**
 * Headless production executor for the path-formation <b>decision</b> layer.
 *
 * <p>Semantics, intent inference, eligibility, step count and corridor-direction resolution are
 * executed by the real production classes. The adapter supplies an in-memory
 * {@link ServerWorld} subclass (no chunks, no server, no block registry) and a
 * {@link PersistentStateManager} holding the real {@link ChunkTensionData}.
 *
 * <p>The production block-mutation leg ({@code SpatialBehaviorHelper.wearPathAtY} and
 * {@code wearCorridorSegment}) cannot run under the reference classloader: touching
 * {@code net.minecraft.block.Blocks} initialises the block registry and fails with the known
 * {@code SimpleRegistry}/{@code RegistryEntry.Reference.setRegistryKey} access error that Fabric
 * normally resolves with access-widener bytecode transformation. Mutation is therefore modelled
 * by {@link PathMutationEmulator} and is explicitly <b>NOT VERIFIED</b> against Minecraft.
 */
public final class PathProductionOracle {
    private final ChunkTensionData data;
    private final OracleWorld world;
    private final Set<ChunkPos> loaded = new TreeSet<>((a, b) ->
        a.x != b.x ? Integer.compare(a.x, b.x) : Integer.compare(a.z, b.z));
    private long tick = 100L;

    private PathProductionOracle(ChunkTensionData data, OracleWorld world) {
        this.data = data;
        this.world = world;
    }

    public static PathProductionOracle create() throws Exception {
        HeadlessBootstrap.ensure();
        ChunkTensionData data = new ChunkTensionData();
        File stateDir = new File(System.getProperty("java.io.tmpdir"),
            "utd-reference-path-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!stateDir.isDirectory() && !stateDir.mkdirs() && !stateDir.isDirectory()) {
            throw new IllegalStateException("cannot create path oracle state directory: " + stateDir);
        }
        PersistentStateManager manager = new PersistentStateManager(stateDir, null);
        manager.set("chunk_tension_data", data);
        OracleWorld world = OracleWorld.create(manager);
        return new PathProductionOracle(data, world);
    }

    public OracleWorld world() {
        return world;
    }

    public ChunkTensionData data() {
        return data;
    }

    public void setTick(long tick) {
        this.tick = tick;
        world.tick = tick;
    }

    public void setLoaded(Set<ChunkPos> positions) {
        loaded.clear();
        loaded.addAll(positions);
        world.loaded.clear();
        world.loaded.addAll(positions);
    }

    public void seedCell(ChunkPos pos, double activation, double memory, double transport,
                         double depth, double baseline, double readiness, double capacity,
                         double convergence) {
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        state.restoreFromPersistence(activation, memory, transport, depth, baseline, 0.0,
            readiness, 0.0, capacity, activation, convergence);
    }

    public Map<ChunkPos, SubstrateState> snapshot() {
        return new LinkedHashMap<>(data.getSubstrateStatesView());
    }

    /** Production semantics for one chunk from the current substrate snapshot. */
    public SubstrateSemantics productionSemantics(ChunkPos pos) {
        Map<ChunkPos, SubstrateState> snapshot = snapshot();
        return SubstrateInterpretationEngine.computeSemantics(pos, snapshot.get(pos), snapshot);
    }

    /** Production explicit-persistence intent for one chunk. */
    public GameplayIntent productionIntent(ChunkPos pos, int persistenceTicks) {
        Map<ChunkPos, SubstrateState> snapshot = snapshot();
        SubstrateState state = snapshot.get(pos);
        SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(pos, state, snapshot);
        return SubstrateInterpretationEngine.inferIntent(
            tick, pos, state, semantics, persistenceTicks);
    }

    /** Builds a production interpretation with an explicit persistence count. */
    public ChunkInterpretation interpretation(ChunkPos pos, int persistenceTicks) {
        Map<ChunkPos, SubstrateState> snapshot = snapshot();
        SubstrateState state = snapshot.get(pos);
        SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(pos, state, snapshot);
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, state, snapshot);
        GameplayIntent intent = SubstrateInterpretationEngine.inferIntent(
            tick, pos, state, semantics, persistenceTicks);
        return new ChunkInterpretation(pos, state, stencil, semantics, intent, null);
    }

    /**
     * Installs interpretations into the production lookup map so
     * {@code SpatialBehaviorHelper.resolveCorridorDirection} can resolve loaded neighbours.
     */
    @SuppressWarnings("unchecked")
    public void installInterpretations(Map<ChunkPos, ChunkInterpretation> interpretations) {
        try {
            Field latest = InterpretationService.class.getDeclaredField("LATEST");
            latest.setAccessible(true);
            Map<ServerWorld, Map<ChunkPos, ChunkInterpretation>> map =
                (Map<ServerWorld, Map<ChunkPos, ChunkInterpretation>>) latest.get(null);
            map.put(world, new HashMap<>(interpretations));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("cannot install interpretations", e);
        }
    }

    public SpatialBehaviorHelper.CorridorDirection resolveDirection(ChunkInterpretation interpretation) {
        return SpatialBehaviorHelper.resolveCorridorDirection(world, interpretation);
    }

    /** In-memory world: no chunks, no server, no block registry. */
    public static final class OracleWorld extends ServerWorld {
        private PersistentStateManager manager;
        private Set<ChunkPos> loaded;
        private long tick;

        @SuppressWarnings("unused")
        OracleWorld() {
            super(null, null, null, null, null, null, null, false, 0L, java.util.List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleWorld create(PersistentStateManager manager) throws Exception {
            OracleWorld world = (OracleWorld) HeadlessBootstrap.unsafe().allocateInstance(OracleWorld.class);
            world.manager = manager;
            world.tick = 100L;
            world.loaded = new java.util.HashSet<>();
            return world;
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(new ChunkPos(x, z));
        }

        @Override
        public PersistentStateManager getPersistentStateManager() {
            return manager;
        }

        @Override
        public net.minecraft.registry.RegistryKey<World> getRegistryKey() {
            return World.OVERWORLD;
        }

        @Override
        public long getTime() {
            return tick;
        }
    }
}
