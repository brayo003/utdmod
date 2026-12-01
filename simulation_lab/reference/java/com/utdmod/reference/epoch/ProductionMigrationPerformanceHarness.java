package com.utdmod.reference.epoch;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ProductionEpochScheduler;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import sun.misc.Unsafe;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

/**
 * Headless production-migration performance campaign.
 *
 * <p>Measures {@link ProductionEpochScheduler} (divisor=1, synchronous-equivalent) against
 * the original synchronous {@link ChunkTensionData#integrateAllSubstrateStates} reference
 * at four substrate-chunk scales: 144, 576, 2304, 9216 (16 / 64 / 256 / 1024 regions at 9
 * chunks/region).
 *
 * <p>Each scale runs 60 logical integration steps with 5 sub-ticks per step (matching the
 * production 5-tick cadence). No Minecraft client or server is launched. B-27 is not executed.
 */
public final class ProductionMigrationPerformanceHarness {

    static final String OUT_DIR = "analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/data";

    /** Region counts → substrate chunks = regions × CHUNKS_PER_REGION. */
    private static final int[] REGION_COUNTS = {16, 64, 256, 1024};
    private static final int CHUNKS_PER_REGION = 9;
    private static final int STEPS = 60;
    private static final int TICKS_PER_STEP = 5;

    public static void main(String[] args) throws Exception {
        ensureRegistryBootstrap();
        Files.createDirectories(Path.of(OUT_DIR));

        StringBuilder csv = new StringBuilder();
        csv.append("regions,chunks,variant,steps,totalWorkUnits,maxWorkUnitsPerSlice,")
           .append("sliceInvocations,meanSliceMicros,p95SliceMicros,p99SliceMicros,maxSliceMicros,")
           .append("totalWallMillis,maxBacklogDepth,finalBacklogDepth,abortedEpochs\n");

        for (int regions : REGION_COUNTS) {
            int chunks = regions * CHUNKS_PER_REGION;
            System.out.printf("PERF: regions=%-4d  chunks=%-5d%n", regions, chunks);

            long refWall = runSynchronousReference(chunks);
            csv.append(String.format(Locale.ROOT,
                "%d,%d,SYNCHRONOUS_REFERENCE,%d,0,0,0,0.0000,0.0000,0.0000,0.0000,%d,0,0,0%n",
                regions, chunks, STEPS, refWall));
            System.out.printf("  SYNCHRONOUS_REFERENCE  wall=%d ms%n", refWall);

            PerfResult prod = runProductionScheduler(chunks, 1);
            csv.append(String.format(Locale.ROOT,
                "%d,%d,PRODUCTION_SCHEDULER_D1,%d,%d,%d,%d,%.4f,%.4f,%.4f,%.4f,%d,%d,%d,%d%n",
                regions, chunks, STEPS,
                prod.totalWorkUnits, prod.maxWorkUnitsPerSlice, prod.sliceInvocations,
                prod.meanMicros, prod.p95Micros, prod.p99Micros, prod.maxMicros,
                prod.wallMs, prod.maxBacklog, prod.finalBacklog, prod.aborted));
            System.out.printf("  PRODUCTION_SCHEDULER_D1 wall=%d ms  mean=%.0f µs  p99=%.0f µs  maxBacklog=%d%n",
                prod.wallMs, prod.meanMicros, prod.p99Micros, prod.maxBacklog);
        }

        String path = OUT_DIR + "/production_migration_performance.csv";
        Files.writeString(Path.of(path), csv.toString());
        System.out.println("wrote " + path);
    }

    // ---- Synchronous reference ----

    private static long runSynchronousReference(int chunks) throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        List<ChunkPos> candidates = makeCandidates(chunks);
        Set<Long> loadedKeys = candidateKeys(candidates);
        PersistentStateManager mgr = makeMgr();
        OracleWorld world = OracleWorld.create(loadedKeys, mgr);
        seed(data, candidates);

        long wall0 = System.currentTimeMillis();
        for (int step = 0; step < STEPS; step++) {
            TensionTraceClock.setServerTick(step * (long) TICKS_PER_STEP);
            List<ChunkPos> loaded = data.collectLoadedIntegrationCandidates(
                (x, z) -> world.isChunkLoaded(x, z));
            data.integrateAllSubstrateStates(world, loaded);
        }
        return System.currentTimeMillis() - wall0;
    }

    // ---- Production scheduler ----

    private static PerfResult runProductionScheduler(int chunks, int divisor) throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        List<ChunkPos> candidates = makeCandidates(chunks);
        Set<Long> loadedKeys = candidateKeys(candidates);
        PersistentStateManager mgr = makeMgr();
        OracleWorld world = OracleWorld.create(loadedKeys, mgr);
        seed(data, candidates);

        data.initProductionScheduler(world, divisor);
        ProductionEpochScheduler scheduler = data.getProductionScheduler();

        List<Long> sliceTimes = new ArrayList<>(STEPS * TICKS_PER_STEP);
        long wall0 = System.currentTimeMillis();

        for (int step = 0; step < STEPS; step++) {
            for (int sub = 0; sub < TICKS_PER_STEP; sub++) {
                long tick = step * (long) TICKS_PER_STEP + sub;
                TensionTraceClock.setServerTick(tick);
                if (sub == 0) {
                    scheduler.onBoundary(tick);
                }
                long t0 = System.nanoTime();
                scheduler.runSlice(tick);
                sliceTimes.add(System.nanoTime() - t0);
            }
        }
        long wallMs = System.currentTimeMillis() - wall0;

        return new PerfResult(scheduler, sliceTimes, wallMs);
    }

    // ---- Helpers ----

    private static List<ChunkPos> makeCandidates(int count) {
        int side = (int) Math.ceil(Math.sqrt(count));
        List<ChunkPos> list = new ArrayList<>(count);
        outer:
        for (int x = 0; x < side * 2; x++) {
            for (int z = 0; z < side * 2; z++) {
                list.add(new ChunkPos(x, z));
                if (list.size() == count) break outer;
            }
        }
        return list;
    }

    private static Set<Long> candidateKeys(List<ChunkPos> positions) {
        Set<Long> set = new HashSet<>(positions.size() * 2);
        for (ChunkPos p : positions) set.add(key(p.x, p.z));
        return set;
    }

    private static long key(int x, int z) {
        return (((long) x) << 32) ^ (z & 0xFFFFFFFFL);
    }

    private static PersistentStateManager makeMgr() throws Exception {
        java.io.File stateDir = new java.io.File(System.getProperty("java.io.tmpdir"), "utd-perf-tmp");
        stateDir.mkdirs();
        return new PersistentStateManager(stateDir, null);
    }

    private static void seed(ChunkTensionData data, List<ChunkPos> candidates) {
        Random rng = new Random(42L);
        for (ChunkPos pos : candidates) {
            SubstrateState s = data.getOrCreateSubstrateState(pos);
            s.restoreFromPersistence(
                rng.nextDouble() * 0.3,  // activation
                rng.nextDouble() * 0.1,  // memory
                0.0, 0.0,                // transport, fieldDepth
                rng.nextDouble() * 0.05, // baseline
                0.0,                     // externalInput
                0.0, 0.0, 0.0,           // readiness, radius, capacity
                rng.nextDouble() * 0.3,  // peakActivation
                0.0,                     // convergence
                0.5,                     // structuralResistance
                0.0, 0.0, 0.0, 0.0, 0.0 // timers/exposures
            );
        }
    }

    private static void ensureRegistryBootstrap() throws Exception {
        net.minecraft.SharedConstants.createGameVersion();
        Field initialized = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        initialized.setAccessible(true);
        initialized.setBoolean(null, true);
    }

    private static Unsafe unsafe() throws Exception {
        Field f = Unsafe.class.getDeclaredField("theUnsafe");
        f.setAccessible(true);
        return (Unsafe) f.get(null);
    }

    // ---- Result carrier ----

    private static final class PerfResult {
        final long totalWorkUnits;
        final int maxWorkUnitsPerSlice;
        final long sliceInvocations;
        final double meanMicros, p95Micros, p99Micros, maxMicros;
        final long wallMs;
        final long maxBacklog;
        final int finalBacklog;
        final long aborted;

        PerfResult(ProductionEpochScheduler sched, List<Long> nanosList, long wallMs) {
            this.totalWorkUnits     = sched.totalWorkUnits();
            this.maxWorkUnitsPerSlice = sched.maxWorkUnitsPerSlice();
            this.sliceInvocations   = sched.sliceInvocations();
            this.wallMs             = wallMs;
            this.maxBacklog         = sched.maxBacklogDepth();
            this.finalBacklog       = sched.backlogDepth();
            this.aborted            = sched.abortedEpochs();

            double[] us = nanosList.stream().mapToDouble(n -> n / 1000.0).toArray();
            Arrays.sort(us);
            this.meanMicros = Arrays.stream(us).average().orElse(0);
            this.p95Micros  = us.length > 0 ? us[Math.min((int)(us.length * 0.95), us.length - 1)] : 0;
            this.p99Micros  = us.length > 0 ? us[Math.min((int)(us.length * 0.99), us.length - 1)] : 0;
            this.maxMicros  = us.length > 0 ? us[us.length - 1] : 0;
        }
    }

    // ---- OracleWorld (constructor-bypassed ServerWorld adapter) ----

    static final class OracleWorld extends ServerWorld {
        private Set<Long> loaded;
        private PersistentStateManager manager;

        @SuppressWarnings("unused")
        OracleWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed adapter");
        }

        static OracleWorld create(Set<Long> loaded, PersistentStateManager manager) throws Exception {
            OracleWorld w = (OracleWorld) unsafe().allocateInstance(OracleWorld.class);
            w.loaded  = loaded;
            w.manager = manager;
            return w;
        }

        @Override public boolean isChunkLoaded(int x, int z) {
            return loaded.contains(key(x, z));
        }

        @Override public PersistentStateManager getPersistentStateManager() { return manager; }

        @Override public long getTime() { return TensionTraceClock.getServerTick(); }

        private static long key(int x, int z) { return (((long) x) << 32) ^ (z & 0xFFFFFFFFL); }
    }
}
