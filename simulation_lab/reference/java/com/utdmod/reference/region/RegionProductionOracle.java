package com.utdmod.reference.region;

import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.SystemDetails;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import com.mojang.authlib.GameProfile;
import sun.misc.Unsafe;

import java.io.File;
import java.io.OutputStream;
import java.io.PrintStream;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

/**
 * Headless execution of the real production {@link RegionManager#refresh(MinecraftServer, long)}
 * against a constructor-bypassed world.
 *
 * <p>This is deliberately an adapter only: candidate selection, connected components, aggregate
 * arithmetic, inheritance and classification are production code. The adapter supplies chunk
 * loaded membership, the persistent state manager and the world registry key. No world is
 * loaded and no server/client is started.
 *
 * <p>Static region state is process-wide. {@link #create()} resets it so each fixture starts
 * from a clean refresh history.
 */
public final class RegionProductionOracle {
    private final ChunkTensionData data;
    private final PersistentStateManager manager;
    private final OracleWorld world;
    private final OracleServer server;
    private final Set<Long> loaded = new HashSet<>();
    private long tick;

    private RegionProductionOracle(ChunkTensionData data, PersistentStateManager manager,
                                   OracleWorld world, OracleServer server) {
        this.data = data;
        this.manager = manager;
        this.world = world;
        this.server = server;
    }

    public static RegionProductionOracle create() throws Exception {
        ensureRegistryBootstrap();
        resetProductionRegionState();
        ChunkTensionData data = new ChunkTensionData();
        File stateDir = new File(System.getProperty("java.io.tmpdir"),
            "utd-reference-region-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
        if (!stateDir.isDirectory() && !stateDir.mkdirs() && !stateDir.isDirectory()) {
            throw new IllegalStateException("cannot create region oracle state directory: " + stateDir);
        }
        PersistentStateManager manager = new PersistentStateManager(stateDir, null);
        manager.set("chunk_tension_data", data);
        OracleWorld world = OracleWorld.create(manager);
        OracleServer server = OracleServer.create(world);
        RegionProductionOracle oracle = new RegionProductionOracle(data, manager, world, server);
        world.owner = oracle;
        return oracle;
    }

    public ChunkTensionData data() {
        return data;
    }

    public void setLoaded(Set<Long> loadedKeys) {
        loaded.clear();
        loaded.addAll(loadedKeys);
    }

    public void setLoaded(int x, int z, boolean isLoaded) {
        long key = (((long) x) << 32) ^ (z & 0xffffffffL);
        if (isLoaded) loaded.add(key); else loaded.remove(key);
    }

    public void seedCell(int x, int z, double activation, double memory,
                         double depth, double baseline, double resistance) {
        ChunkPos pos = new ChunkPos(x, z);
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        SubstrateState initial = new SubstrateState(activation, memory, 0.0, depth, baseline);
        state.restoreFromPersistence(
            activation, memory, 0.0, depth, baseline, 0.0,
            initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
            activation, 0.0, resistance,
            0.0, 0.0, 0.0, 0.0, 0.0);
    }

    @SuppressWarnings("unchecked")
    public void seedChunkState(ChunkPos pos, ChunkTensionData.ChunkState state) throws Exception {
        Field field = ChunkTensionData.class.getDeclaredField("chunkStates");
        field.setAccessible(true);
        ((Map<ChunkPos, ChunkTensionData.ChunkState>) field.get(data)).put(pos, state);
    }

    public void setStorm(ChunkPos pos, boolean active) {
        data.setStormActive(pos, active);
    }

    /** Runs one production region refresh at {@code tick}. Diagnostics output is suppressed. */
    public List<ReferenceRegionModel.RegionView> refresh(long tick) {
        this.tick = tick;
        PrintStream original = System.out;
        try {
            System.setOut(new PrintStream(OutputStream.nullOutputStream()));
            RegionManager.refresh(server, tick);
        } finally {
            System.setOut(original);
        }
        return capture();
    }

    public ReferenceRegionModel.WorldView worldView() {
        Map<ChunkPos, SubstrateState> states = data.getSubstrateStatesView();
        Map<ChunkPos, ChunkTensionData.ChunkState> chunkStates = new LinkedHashMap<>();
        Set<ChunkPos> storms = new HashSet<>();
        for (ChunkPos pos : states.keySet()) {
            chunkStates.put(pos, data.getChunkState(pos));
            if (data.isStormActive(pos)) {
                storms.add(pos);
            }
        }
        return new ReferenceRegionModel.WorldView(
            states, pos -> world.isChunkLoaded(pos.x, pos.z), chunkStates, storms);
    }

    public List<ReferenceRegionModel.RegionView> capture() {
        List<ReferenceRegionModel.RegionView> out = new ArrayList<>();
        for (Region region : RegionManager.getRegions()) {
            out.add(new ReferenceRegionModel.RegionView(
                region.getId(), region.getIdentityId(), region.getChunks(),
                region.getMeanTension(), region.getMaxTension(), region.getVarianceTension(),
                region.getActiveFraction(), region.getMeanDepth(), region.getMeanMemory(),
                region.getMeanActivation(), region.getMaxActivation(),
                region.getFracturedChunks(), region.getDecoupledChunks(), region.getStormChunks(),
                region.getCentroidX(), region.getCentroidZ(),
                region.getAge(), region.getLastUpdatedTick(), region.getMaturity(),
                region.getPotential(), region.getState().name()));
        }
        return out;
    }

    public Set<Long> loadedKeys() {
        return new TreeSet<>(loaded);
    }

    private static void resetProductionRegionState() throws Exception {
        Field regions = RegionManager.class.getDeclaredField("regions");
        regions.setAccessible(true);
        regions.set(null, List.of());
        for (String name : List.of("previousRegionByChunk", "previousRegionsById")) {
            Field field = RegionManager.class.getDeclaredField(name);
            field.setAccessible(true);
            ((Map<?, ?>) field.get(null)).clear();
        }
        Field nextIdentityId = RegionManager.class.getDeclaredField("nextIdentityId");
        nextIdentityId.setAccessible(true);
        nextIdentityId.setInt(null, 1);
        Field totalRegionsCreated = RegionManager.class.getDeclaredField("totalRegionsCreated");
        totalRegionsCreated.setAccessible(true);
        totalRegionsCreated.setInt(null, 0);
    }

    static final class OracleWorld extends ServerWorld {
        private PersistentStateManager manager;
        private RegionProductionOracle owner;

        @SuppressWarnings("unused")
        OracleWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleWorld create(PersistentStateManager manager) throws Exception {
            OracleWorld world = (OracleWorld) unsafe().allocateInstance(OracleWorld.class);
            world.manager = manager;
            return world;
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return owner.loaded.contains(key(x, z));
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
            return owner.tick;
        }

        private static long key(int x, int z) {
            return (((long) x) << 32) ^ (z & 0xffffffffL);
        }
    }

    static final class OracleServer extends MinecraftServer {
        private List<ServerWorld> worlds = List.of();

        @SuppressWarnings("unused")
        OracleServer() {
            super(null, null, null, null, null, null, null, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleServer create(ServerWorld world) throws Exception {
            OracleServer server = (OracleServer) unsafe().allocateInstance(OracleServer.class);
            server.worlds = List.of(world);
            return server;
        }

        @Override
        public Iterable<ServerWorld> getWorlds() {
            return worlds;
        }

        @Override
        protected boolean setupServer() {
            return true;
        }

        @Override
        public int getOpPermissionLevel() {
            return 0;
        }

        @Override
        public int getFunctionPermissionLevel() {
            return 0;
        }

        @Override
        public boolean shouldBroadcastRconToOps() {
            return false;
        }

        @Override
        public SystemDetails addExtraSystemDetails(SystemDetails details) {
            return details;
        }

        @Override
        public boolean isDedicated() {
            return false;
        }

        @Override
        public int getRateLimit() {
            return 0;
        }

        @Override
        public boolean isUsingNativeTransport() {
            return false;
        }

        @Override
        public boolean areCommandBlocksEnabled() {
            return false;
        }

        @Override
        public boolean isRemote() {
            return false;
        }

        @Override
        public boolean shouldBroadcastConsoleToOps() {
            return false;
        }

        @Override
        public boolean isHost(GameProfile profile) {
            return false;
        }
    }

    private static void ensureRegistryBootstrap() throws Exception {
        net.minecraft.SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
    }

    private static Unsafe unsafe() throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        return (Unsafe) field.get(null);
    }
}
