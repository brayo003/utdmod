package com.utdmod.marl.phase4corrective;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.MinecraftObservation;
import com.utdmod.marl.MinecraftObservationAdapter;
import com.utdmod.mob.ZombieSubstrateContributionConfig;
import com.utdmod.mob.ZombieSubstrateContributionService;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import sun.misc.Unsafe;

import java.io.File;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Corrective headless harness. Wraps the same authoritative production classes as Phase 4:
 * ChunkTensionData integration/publication, MinecraftObservationAdapter and
 * ZombieSubstrateContributionService.applyCounts. No UTD equation is reimplemented.
 */
public final class CorrectiveSubstrateHarness {
    public static final double HARNESS_PER_ZOMBIE = 0.02;
    public static final int HARNESS_MAX_ZOMBIES = 16;
    public static final double HARNESS_MAX_IMPULSE = 0.32;
    public static final int HARNESS_COOLDOWN_TICKS = 0;

    private static boolean bootstrapped;
    private static File tempDir;
    private static boolean savedConfig;
    private static boolean savedEnabled;
    private static double savedPerZombie;
    private static int savedMaxZombies;
    private static double savedMaxImpulse;
    private static int savedCooldown;
    private static boolean savedModal;

    private final HeadlessWorld world;
    private final ChunkTensionData data;
    private long tick;
    private int contributionCalls;
    private int contributionReportedChunks;
    private double contributionTotalImpulse;

    public CorrectiveSubstrateHarness() throws Exception {
        ensureBootstrap();
        saveGlobalsOnce();
        UTDConfig.modalEnabled = false;
        data = new ChunkTensionData();
        PersistentStateManager manager = new PersistentStateManager(tempDir(), null);
        manager.set("chunk_tension_data", data);
        world = HeadlessWorld.create(manager);
        tick = 0L;
    }

    public static synchronized void ensureBootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
        bootstrapped = true;
    }

    private static synchronized void saveGlobalsOnce() {
        if (savedConfig) return;
        savedConfig = true;
        savedEnabled = ZombieSubstrateContributionConfig.enabled;
        savedPerZombie = ZombieSubstrateContributionConfig.perZombie;
        savedMaxZombies = ZombieSubstrateContributionConfig.maxZombiesPerChunk;
        savedMaxImpulse = ZombieSubstrateContributionConfig.maxImpulsePerChunk;
        savedCooldown = ZombieSubstrateContributionConfig.cooldownTicks;
        savedModal = UTDConfig.modalEnabled;
    }

    public static synchronized void restoreGlobals() {
        if (!savedConfig) return;
        ZombieSubstrateContributionConfig.enabled = savedEnabled;
        ZombieSubstrateContributionConfig.perZombie = savedPerZombie;
        ZombieSubstrateContributionConfig.maxZombiesPerChunk = savedMaxZombies;
        ZombieSubstrateContributionConfig.maxImpulsePerChunk = savedMaxImpulse;
        ZombieSubstrateContributionConfig.cooldownTicks = savedCooldown;
        UTDConfig.modalEnabled = savedModal;
        savedConfig = false;
    }

    private static synchronized File tempDir() {
        if (tempDir == null) {
            tempDir = new File(System.getProperty("java.io.tmpdir"),
                "utd-phase4c-" + ProcessHandle.current().pid() + "-" + System.nanoTime());
            if (!tempDir.isDirectory() && !tempDir.mkdirs() && !tempDir.isDirectory()) {
                throw new IllegalStateException("cannot create temp dir " + tempDir);
            }
        }
        return tempDir;
    }

    private static Unsafe unsafe() throws Exception {
        Field f = Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        return (Unsafe) f.get(null);
    }

    static final class HeadlessWorld extends ServerWorld {
        @SuppressWarnings("unused")
        HeadlessWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        private PersistentStateManager manager;
        static HeadlessWorld create(PersistentStateManager manager) throws Exception {
            HeadlessWorld w = (HeadlessWorld) unsafe().allocateInstance(HeadlessWorld.class);
            w.manager = manager;
            return w;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return true; }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return 0L; }
    }

    public ChunkTensionData data() { return data; }
    public long tick() { return tick; }
    public int contributionCalls() { return contributionCalls; }
    public int contributionReportedChunks() { return contributionReportedChunks; }
    public double contributionTotalImpulse() { return contributionTotalImpulse; }

    /** Apply one bounded production contribution to one target chunk. */
    public Map<String, Object> applyContribution(ChunkPos pos, int count, boolean enabled, long atTick) {
        return applyContributionMulti(Map.of(pos, count), enabled, atTick);
    }

    /** Apply bounded production contributions to one or more chunks through applyCounts. */
    public Map<String, Object> applyContributionMulti(Map<ChunkPos, Integer> counts, boolean enabled, long atTick) {
        ZombieSubstrateContributionService.resetForTests();
        ZombieSubstrateContributionConfig.enabled = enabled;
        ZombieSubstrateContributionConfig.perZombie = HARNESS_PER_ZOMBIE;
        ZombieSubstrateContributionConfig.maxZombiesPerChunk = HARNESS_MAX_ZOMBIES;
        ZombieSubstrateContributionConfig.maxImpulsePerChunk = HARNESS_MAX_IMPULSE;
        ZombieSubstrateContributionConfig.cooldownTicks = HARNESS_COOLDOWN_TICKS;
        Map<ChunkPos, Integer> requested = new LinkedHashMap<>();
        for (Map.Entry<ChunkPos, Integer> e : counts.entrySet()) {
            requested.put(e.getKey(), e.getValue());
        }
        ZombieSubstrateContributionService.ContributionReport report =
            ZombieSubstrateContributionService.applyCounts(data, requested, atTick);
        contributionCalls++;
        contributionReportedChunks += report.contributedChunks();
        contributionTotalImpulse += report.totalImpulse();
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("call_tick", atTick);
        m.put("enabled_requested", enabled);
        if (requested.size() == 1) {
            ChunkPos only = requested.keySet().iterator().next();
            m.put("target_chunk", List.of(only.x, only.z));
            m.put("requested_count", requested.get(only));
        }
        List<Map<String, Object>> targets = new ArrayList<>();
        for (Map.Entry<ChunkPos, Integer> e : requested.entrySet()) {
            Map<String, Object> t = new LinkedHashMap<>();
            t.put("chunk", List.of(e.getKey().x, e.getKey().z));
            t.put("count", e.getValue());
            targets.add(t);
        }
        m.put("requested_targets", targets);
        m.put("input_chunks", report.inputChunks());
        m.put("contributed_chunks", report.contributedChunks());
        m.put("skipped_cooldown", report.skippedCooldown());
        m.put("skipped_zero", report.skippedZero());
        m.put("total_impulse", report.totalImpulse());
        Map<String, Double> byChunk = new LinkedHashMap<>();
        for (Map.Entry<ChunkPos, Double> e : report.impulsesByChunk().entrySet()) {
            byChunk.put(e.getKey().x + "," + e.getKey().z, e.getValue());
        }
        m.put("impulses_by_chunk", byChunk);
        return m;
    }

    /** Advance one canonical 5-tick integration step through production ChunkTensionData. */
    public void integrateStep(List<ChunkPos> candidates, long atTick) {
        tick = atTick;
        TensionTraceClock.setServerTick(atTick);
        data.integrateAllSubstrateStates(world, candidates);
    }

    /** Sample production published snapshot through the real MinecraftObservationAdapter. */
    public double[] sampleCompactSubstrate(int chunkX, int chunkZ) {
        double ex = chunkX * 16.0 + 8.0;
        double ez = chunkZ * 16.0 + 8.0;
        MinecraftObservation obs = MinecraftObservationAdapter.sample(
            data, chunkX, chunkZ, ex, ez, tick);
        double[] f = obs.features();
        int[] blocks = {0, 3, 4};
        double[] out = new double[CorrectiveContracts.SUBSTRATE_DIM];
        int o = 0;
        for (int block : blocks) {
            int base = block * 6;
            out[o++] = f[base];
            out[o++] = f[base + 1];
        }
        return out;
    }

    public long publishedEpochId() { return data.getPublishedEpochId(); }
    public long publishedTick() { return data.getPublishedTick(); }

    public Map<String, Object> publishedSample(ChunkPos pos) {
        Map<ChunkPos, SubstrateState> snapshot = data.getPublishedSubstrateView();
        SubstrateState s = snapshot.get(pos);
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("chunk", List.of(pos.x, pos.z));
        m.put("published_epoch_id", data.getPublishedEpochId());
        m.put("published_tick", data.getPublishedTick());
        if (s == null) {
            m.put("present", false);
        } else {
            m.put("present", true);
            m.put("activation", s.getActivation());
            m.put("memory", s.getMemory());
            m.put("field_depth", s.getFieldDepth());
            m.put("baseline", s.getBaseline());
            m.put("transport", s.getTransport());
        }
        return m;
    }

    public Map<String, Object> probeChunks(List<ChunkPos> chunks) {
        Map<ChunkPos, SubstrateState> snapshot = data.getPublishedSubstrateView();
        List<Map<String, Object>> out = new ArrayList<>();
        for (ChunkPos pos : chunks) {
            out.add(publishedSample(pos));
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("published_epoch_id", data.getPublishedEpochId());
        m.put("published_tick", data.getPublishedTick());
        m.put("chunks", out);
        return m;
    }
}
