package com.utdmod.reference;

import com.utdmod.core.TensionManager;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.research.PerturbationType;
import com.utdmod.research.ResearchPerturbationBridge;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ChunkTensionManager;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.SystemDetails;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import com.mojang.authlib.GameProfile;

import java.io.File;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Consumer;
import sun.misc.Unsafe;

/**
 * Production execution oracle for Phase 2 golden verification.
 *
 * <p>This is not a second implementation of the field equations. It invokes the actual
 * production {@link ChunkTensionData#integrateAllSubstrateStates(ServerWorld, Iterable)}
 * gather/apply pass, the actual {@link ChunkTensionManager} mining/forestry/combat input
 * paths, the actual {@link ResearchPerturbationBridge} aspect application, and the actual
 * {@link TensionManager#recompute(MinecraftServer)} global aggregation.
 *
 * <p>The only Minecraft-bound adapter is a pair of constructor-bypassed subclasses:
 * <ul>
 *   <li>{@link OracleWorld} supplies chunk-loaded membership and a seeded
 *       {@link PersistentStateManager} without a Minecraft server.</li>
 *   <li>{@link OracleServer} supplies the world list required by
 *       {@link TensionManager#recompute(MinecraftServer)}.</li>
 * </ul>
 * All temporal or block/entity semantics still come from the production methods listed above.
 *
 * <p>Movement, sleep, portal, enchant, ritual, bulk-build and deep-mining have no public
 * headless entry point because their production entry points require a player or block-use
 * event. The oracle therefore injects the same production impulse through
 * {@link ChunkTensionData#addInstantaneousImpulse(ChunkPos, double)} and applies the production
 * aspect vector through the bridge. Those event-pathway adapters are labelled PARTIAL in the
 * Phase 2 report; substrate response remains production execution.
 */
public final class ProductionOracle {
    private static final Comparator<ChunkPos> ORDER =
        Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z);

    // Production event magnitudes. Comments identify the authoritative call site.
    private static final double WALK = 0.0015;             // TensionServerTick.trackPlayerMovement
    private static final double SPRINT = 0.0022;           // TensionServerTick.trackPlayerMovement
    private static final double SWIM = 0.0020;             // TensionServerTick.trackPlayerMovement
    private static final double ELYTRA = 0.0035;           // TensionServerTick.trackPlayerMovement
    private static final double DEEP_MINING = 0.0015;      // TensionEvents.DEEP_MINING_TENSION
    private static final double SLEEP_RELIEF = -0.020;     // TensionEvents.SLEEP_LOCAL_RELIEF
    private static final double PORTAL = 0.050;            // TensionEvents.NETHER_PORTAL_TENSION
    private static final double ENCHANT = 0.010;           // TensionEvents.ENCHANTING_TENSION
    private static final double BULK = 0.010;              // TensionEvents.BULK_BUILD_TENSION
    private static final double RITUAL = 0.030;            // RitualBlock activation amount

    private ProductionOracle() {}

    public static final class CellState {
        public long tick;
        public long integrationStep;
        public ChunkPos pos;
        public boolean loaded;
        public boolean materialized;
        public double activation;
        public double memory;
        public double depth;
        public double baseline;
        public double structuralResistance;
        public double transport;
        public double localTension;
        public double burstEwma;
        public double memoryTimerSeconds;
        public double stabilityTimerSeconds;
        public double activationExposure;
        public double flowExposure;
        public final double[] aspectIntensity = new double[AspectType.COUNT];
        public final double[] aspectExposure = new double[AspectType.COUNT];
    }

    public static final class Metrics {
        public double mean;
        public double max;
        public double variance;
        public double activeFraction;
        public double meanDepth;
        public double maxDepth;
        public double meanMemory;
        public double meanActivation;
    }

    public static final class Result {
        public final Map<Long, Map<ChunkPos, CellState>> statesByTick = new LinkedHashMap<>();
        public final Map<Long, Metrics> metricsByTick = new LinkedHashMap<>();
        public final Map<Long, Integer> candidateCountByTick = new LinkedHashMap<>();
        public long integrationSteps;
        public long appliedInputs;
    }

    public static Result run(ReferenceConfig config) throws Exception {
        // ServerWorld's static fields touch Minecraft registries. This marks the registry
        // layer bootstrapped (the same boolean Bootstrap.initialize sets) and creates the
        // game version. It deliberately does not run the full content bootstrap, load a
        // world, start a server, or enter a tick loop.
        ensureRegistryBootstrap();
        Result result = new Result();
        Set<Long> loadedKeys = new TreeSet<>();
        for (int x = 0; x < config.width; x++) {
            for (int z = 0; z < config.height; z++) {
                if (config.isLoaded(x, z)) {
                    loadedKeys.add(Keys.of(x, z));
                }
            }
        }

        ChunkTensionData data = new ChunkTensionData();
        File stateDir = new File(System.getProperty("java.io.tmpdir"),
            "utd-reference-oracle-" + ProcessHandle.current().pid());
        if (!stateDir.isDirectory() && !stateDir.mkdirs() && !stateDir.isDirectory()) {
            throw new IllegalStateException("cannot create oracle state directory: " + stateDir);
        }
        PersistentStateManager manager = new PersistentStateManager(stateDir, null);
        manager.set("chunk_tension_data", data);
        OracleWorld world = OracleWorld.create(loadedKeys, manager);
        OracleServer server = OracleServer.create(world);

        seed(config, data);
        result.statesByTick.put(0L, capture(data, world, 0, 0));
        TensionManager.recompute(server);
        result.metricsByTick.put(0L, captureMetrics());

        Map<Long, List<ScheduledInput>> inputsByTick = new LinkedHashMap<>();
        for (ScheduledInput input : config.schedule) {
            inputsByTick.computeIfAbsent(input.tick, k -> new ArrayList<>()).add(input);
        }

        long step = 0;
        for (long tick = 1; tick <= config.totalTicks; tick++) {
            // Telemetry is not part of the numerical contract. Keeping the clock at a
            // non-snapshot tick prevents ExperimentLogger from initializing a file-backed run.
            TensionTraceClock.setServerTick(5);

            List<ScheduledInput> scheduled = inputsByTick.get(tick);
            if (scheduled != null) {
                for (ScheduledInput input : scheduled) {
                    applyProductionInput(data, world, input);
                    result.appliedInputs++;
                }
            }
            for (Map.Entry<Long, List<ReferenceConfig.ExtraAspect>> entry : config.extraAspects.entrySet()) {
                for (ReferenceConfig.ExtraAspect aspect : entry.getValue()) {
                    if (aspect.tick == tick) {
                        data.addModalContribution(new ChunkPos(aspect.chunkX, aspect.chunkZ),
                            aspect.aspect, aspect.value);
                    }
                }
            }

            if (ReferenceTickLoop.isIntegrationTick(tick, config.integrationEvery)) {
                step++;
                List<ChunkPos> candidates = data.collectLoadedIntegrationCandidates(
                    (x, z) -> world.isChunkLoaded(x, z));
                candidates.sort(ORDER);
                result.candidateCountByTick.put(tick, candidates.size());
                data.integrateAllSubstrateStates(world, candidates);
                result.statesByTick.put(tick, capture(data, world, tick, step));
                TensionManager.recompute(server);
                result.metricsByTick.put(tick, captureMetrics());
            }
        }

        result.integrationSteps = step;
        return result;
    }

    private static void seed(ReferenceConfig config, ChunkTensionData data) {
        double[] defaultInitial = config.defaultInitial == null
            ? new double[] {0, 0, 0, 0, 0.5}
            : config.defaultInitial;
        if (config.materializeLoaded) {
            for (int x = 0; x < config.width; x++) {
                for (int z = 0; z < config.height; z++) {
                    if (config.isLoaded(x, z)) {
                        seedState(data, new ChunkPos(x, z), defaultInitial, 0, 0, 0, 0, 0);
                    }
                }
            }
        }
        for (Map.Entry<Long, double[]> e : config.initialCells.entrySet()) {
            double[] v = e.getValue();
            seedState(data, new ChunkPos(Keys.x(e.getKey()), Keys.z(e.getKey())),
                v, 0, 0, 0, 0, 0);
        }
        for (Map.Entry<Long, double[]> e : config.initialTimers.entrySet()) {
            double[] v = e.getValue();
            ChunkPos pos = new ChunkPos(Keys.x(e.getKey()), Keys.z(e.getKey()));
            SubstrateState s = data.getOrCreateSubstrateState(pos);
            s.restoreFromPersistence(
                s.getActivation(), s.getMemory(), s.getTransport(), s.getFieldDepth(),
                s.getBaseline(), s.getExternalInput(), s.getReadiness(), s.getRadius(),
                s.getCapacity(), s.getPeakActivation(), s.getConvergence(),
                s.getStructuralResistance(),
                v[0], v[1], v[2], v[3], v[4]);
        }
    }

    private static void seedState(ChunkTensionData data, ChunkPos pos, double[] values,
                                  double memoryTimer, double stabilityTimer, double burst,
                                  double activationExposure, double flowExposure) {
        SubstrateState state = data.getOrCreateSubstrateState(pos);
        SubstrateState initial = new SubstrateState(values[0], values[1], 0.0, values[2], values[3]);
        state.restoreFromPersistence(
            values[0], values[1], 0.0, values[2], values[3], 0.0,
            initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
            values[0], 0.0, values[4],
            memoryTimer, stabilityTimer, burst, activationExposure, flowExposure);
        data.getOrCreateModalState(pos);
    }

    private static void applyProductionInput(ChunkTensionData data, OracleWorld world,
                                             ScheduledInput input) {
        ChunkPos pos = new ChunkPos(input.chunkX, input.chunkZ);
        InputType type = input.type;

        if (type.isMining()) {
            // Actual production input path, including the mining-rate multiplier.
            ChunkTensionManager.addMiningTension(world, pos,
                input.blockIdOverride != null ? input.blockIdOverride : type.blockId);
        } else if (type == InputType.FORESTRY_MATURE || type == InputType.FORESTRY_SAPLING) {
            // Actual production path: center + four cardinal neighbours, out-of-grid included.
            ChunkTensionManager.addForestryTension(world, pos, type == InputType.FORESTRY_MATURE);
        } else if (type == InputType.COMBAT || type == InputType.COMBAT_VILLAGER
            || type == InputType.COMBAT_GOLEM || type == InputType.COMBAT_BOSS) {
            ChunkTensionManager.addSlaughterTension(world, pos, type.detail);
        } else {
            double amount = switch (type) {
                case WALK -> WALK;
                case SPRINT -> SPRINT;
                case SWIM -> SWIM;
                case ELYTRA -> ELYTRA;
                case DEEP_MINING -> DEEP_MINING;
                case SLEEP_RELIEF -> SLEEP_RELIEF;
                case PORTAL -> PORTAL;
                case BULK_BUILD -> BULK;
                case ENCHANT -> ENCHANT;
                case RITUAL -> RITUAL;
                case CUSTOM -> input.baseMagnitude();
                default -> input.baseMagnitude();
            };
            data.addInstantaneousImpulse(pos, amount);
        }

        if (type.perturbationType != null) {
            ResearchPerturbationBridge.applyAspectContributions(
                data, pos, type.perturbationType, type.detail);
        }
    }

    private static Map<ChunkPos, CellState> capture(ChunkTensionData data, OracleWorld world,
                                                    long tick, long step) {
        Map<ChunkPos, CellState> out = new LinkedHashMap<>();
        List<ChunkPos> positions = new ArrayList<>(data.getSubstrateStatesView().keySet());
        positions.sort(ORDER);
        for (ChunkPos pos : positions) {
            SubstrateState s = data.getSubstrateState(pos);
            if (s == null) continue;
            CellState c = new CellState();
            c.tick = tick;
            c.integrationStep = step;
            c.pos = pos;
            c.loaded = world.isChunkLoaded(pos.x, pos.z);
            c.materialized = true;
            c.activation = s.getActivation();
            c.memory = s.getMemory();
            c.depth = s.getFieldDepth();
            c.baseline = s.getBaseline();
            c.structuralResistance = s.getStructuralResistance();
            c.transport = s.getTransport();
            c.localTension = com.utdmod.tension.SubstrateObservationModel.computeLocalTension(s);
            c.burstEwma = s.getBurstEwma();
            c.memoryTimerSeconds = s.getMemoryTimerSeconds();
            c.stabilityTimerSeconds = s.getStabilityTimerSeconds();
            c.activationExposure = s.getActivationExposure();
            c.flowExposure = s.getFlowExposure();
            ModalState modal = data.getModalState(pos);
            if (modal != null) {
                for (AspectType aspect : AspectType.values()) {
                    c.aspectIntensity[aspect.index] = modal.getIntensity(aspect);
                    c.aspectExposure[aspect.index] = modal.getExposure(aspect);
                }
            }
            out.put(pos, c);
        }
        return out;
    }

    private static Metrics captureMetrics() {
        Metrics m = new Metrics();
        m.mean = TensionManager.getTension();
        m.max = TensionManager.getMaxTension();
        m.variance = TensionManager.getVariance();
        m.activeFraction = TensionManager.getActiveFraction();
        m.meanDepth = TensionManager.getMeanDepth();
        m.maxDepth = TensionManager.getMaxDepth();
        m.meanMemory = TensionManager.getMeanMemory();
        m.meanActivation = TensionManager.getMeanActivation();
        return m;
    }

    // ---------------------------------------------------------------------
    // Constructor-bypassed Minecraft adapters.
    // ---------------------------------------------------------------------

    static final class OracleWorld extends ServerWorld {
        private Set<Long> loaded;
        private PersistentStateManager manager;
        private long tick;

        @SuppressWarnings("unused")
        OracleWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleWorld create(Set<Long> loaded, PersistentStateManager manager) throws Exception {
            OracleWorld world = (OracleWorld) unsafe().allocateInstance(OracleWorld.class);
            world.loaded = loaded;
            world.manager = manager;
            return world;
        }

        @Override
        public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(Keys.of(x, z));
        }

        @Override
        public PersistentStateManager getPersistentStateManager() {
            return manager;
        }

        @Override
        public MinecraftServer getServer() {
            return OracleServer.CURRENT;
        }

        @Override
        public long getTime() {
            return tick;
        }
    }

    static final class OracleServer extends MinecraftServer {
        static volatile OracleServer CURRENT;
        private List<ServerWorld> worlds = List.of();

        @SuppressWarnings("unused")
        OracleServer() {
            super(null, null, null, null, null, null, null, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleServer create(ServerWorld world) throws Exception {
            OracleServer server = (OracleServer) unsafe().allocateInstance(OracleServer.class);
            server.worlds = List.of(world);
            CURRENT = server;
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
