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
 * Sustained-load performance campaign: 300 integration steps per scale.
 * Tests backlog stability and cadence under prolonged operation.
 * No Minecraft client or server launched. B-27 not executed.
 */
public final class SustainedLoadPerformanceHarness {

    static final String OUT_DIR = "analysis/FINAL_AWE9_CLOSURE/data";

    private static final int[] REGION_COUNTS = {16, 64, 256, 1024};
    private static final int CHUNKS_PER_REGION = 9;
    private static final int STEPS = 300;
    private static final int TICKS_PER_STEP = 5;

    public static void main(String[] args) throws Exception {
        ensureRegistryBootstrap();
        Files.createDirectories(Path.of(OUT_DIR));

        StringBuilder csv = new StringBuilder();
        csv.append("regions,chunks,steps,variant,totalWorkUnits,maxWorkUnitsPerSlice,")
           .append("sliceInvocations,meanSliceMicros,p50SliceMicros,p95SliceMicros,p99SliceMicros,")
           .append("maxSliceMicros,totalWallMillis,maxBacklogDepth,finalBacklogDepth,abortedEpochs,")
           .append("committedSteps\n");

        for (int regions : REGION_COUNTS) {
            int chunks = regions * CHUNKS_PER_REGION;
            System.out.printf("SUSTAINED: regions=%-4d  chunks=%-5d%n", regions, chunks);

            long refWall = runSynchronousReference(chunks);
            csv.append(String.format(Locale.ROOT,
                "%d,%d,%d,SYNCHRONOUS_REFERENCE,0,0,0,0.0,0.0,0.0,0.0,0.0,%d,0,0,0,%d%n",
                regions, chunks, STEPS, refWall, STEPS));
            System.out.printf("  SYNC  wall=%d ms%n", refWall);

            SustainedResult prod = runProductionScheduler(chunks, 1);
            csv.append(String.format(Locale.ROOT,
                "%d,%d,%d,PRODUCTION_D1,%d,%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%d,%d,%d%n",
                regions, chunks, STEPS,
                prod.totalWorkUnits, prod.maxWorkUnitsPerSlice, prod.sliceInvocations,
                prod.meanMicros, prod.p50Micros, prod.p95Micros, prod.p99Micros, prod.maxMicros,
                prod.wallMs, prod.maxBacklog, prod.finalBacklog, prod.aborted, prod.committedSteps));
            System.out.printf("  PROD  wall=%d ms  mean=%.0f µs  p99=%.0f µs  maxBacklog=%d  committed=%d/%d%n",
                prod.wallMs, prod.meanMicros, prod.p99Micros, prod.maxBacklog, prod.committedSteps, STEPS);
        }

        String path = OUT_DIR + "/sustained_load_performance.csv";
        Files.writeString(Path.of(path), csv.toString());
        System.out.println("wrote " + path);
    }

    private static long runSynchronousReference(int chunks) throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        List<ChunkPos> candidates = makeCandidates(chunks);
        Set<Long> keys = candidateKeys(candidates);
        OracleWorld world = OracleWorld.create(keys, makeMgr());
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

    private static SustainedResult runProductionScheduler(int chunks, int divisor) throws Exception {
        ChunkTensionData data = new ChunkTensionData();
        List<ChunkPos> candidates = makeCandidates(chunks);
        Set<Long> keys = candidateKeys(candidates);
        OracleWorld world = OracleWorld.create(keys, makeMgr());
        seed(data, candidates);

        data.initProductionScheduler(world, divisor);
        ProductionEpochScheduler scheduler = data.getProductionScheduler();

        List<Long> sliceTimes = new ArrayList<>(STEPS * TICKS_PER_STEP);
        long wall0 = System.currentTimeMillis();
        for (int step = 0; step < STEPS; step++) {
            for (int sub = 0; sub < TICKS_PER_STEP; sub++) {
                long tick = step * (long) TICKS_PER_STEP + sub;
                TensionTraceClock.setServerTick(tick);
                if (sub == 0) scheduler.onBoundary(tick);
                long t0 = System.nanoTime();
                scheduler.runSlice(tick);
                sliceTimes.add(System.nanoTime() - t0);
            }
        }
        return new SustainedResult(scheduler, sliceTimes, System.currentTimeMillis() - wall0);
    }

    private static List<ChunkPos> makeCandidates(int count) {
        int side = (int) Math.ceil(Math.sqrt(count));
        List<ChunkPos> list = new ArrayList<>(count);
        outer: for (int x = 0; x < side * 2; x++)
            for (int z = 0; z < side * 2; z++) {
                list.add(new ChunkPos(x, z));
                if (list.size() == count) break outer;
            }
        return list;
    }

    private static Set<Long> candidateKeys(List<ChunkPos> positions) {
        Set<Long> set = new HashSet<>(positions.size() * 2);
        for (ChunkPos p : positions) set.add((((long) p.x) << 32) ^ (p.z & 0xFFFFFFFFL));
        return set;
    }

    private static PersistentStateManager makeMgr() throws Exception {
        java.io.File stateDir = new java.io.File(System.getProperty("java.io.tmpdir"), "utd-sustained-tmp");
        stateDir.mkdirs();
        return new PersistentStateManager(stateDir, null);
    }

    private static void seed(ChunkTensionData data, List<ChunkPos> candidates) {
        Random rng = new Random(99L);
        for (ChunkPos pos : candidates) {
            SubstrateState s = data.getOrCreateSubstrateState(pos);
            s.restoreFromPersistence(rng.nextDouble() * 0.3, rng.nextDouble() * 0.1,
                0.0, 0.0, rng.nextDouble() * 0.05, 0.0, 0.0, 0.0, 0.0,
                rng.nextDouble() * 0.3, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0);
        }
    }

    private static void ensureRegistryBootstrap() throws Exception {
        net.minecraft.SharedConstants.createGameVersion();
        Field init = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        init.setAccessible(true); init.setBoolean(null, true);
    }

    private static final class SustainedResult {
        final long totalWorkUnits; final int maxWorkUnitsPerSlice; final long sliceInvocations;
        final double meanMicros, p50Micros, p95Micros, p99Micros, maxMicros;
        final long wallMs; final long maxBacklog; final int finalBacklog;
        final long aborted; final long committedSteps;

        SustainedResult(ProductionEpochScheduler sched, List<Long> nanos, long wallMs) {
            this.totalWorkUnits = sched.totalWorkUnits();
            this.maxWorkUnitsPerSlice = sched.maxWorkUnitsPerSlice();
            this.sliceInvocations = sched.sliceInvocations();
            this.wallMs = wallMs;
            this.maxBacklog = sched.maxBacklogDepth();
            this.finalBacklog = sched.backlogDepth();
            this.aborted = sched.abortedEpochs();
            this.committedSteps = sched.committedSteps();
            double[] us = nanos.stream().mapToDouble(n -> n / 1000.0).toArray();
            Arrays.sort(us);
            int n = us.length;
            this.meanMicros = Arrays.stream(us).average().orElse(0);
            this.p50Micros  = n > 0 ? us[n / 2] : 0;
            this.p95Micros  = n > 0 ? us[Math.min((int)(n * 0.95), n - 1)] : 0;
            this.p99Micros  = n > 0 ? us[Math.min((int)(n * 0.99), n - 1)] : 0;
            this.maxMicros  = n > 0 ? us[n - 1] : 0;
        }
    }

    // Re-use OracleWorld pattern inline
    static final class OracleWorld extends ServerWorld {
        private Set<Long> loaded; private PersistentStateManager manager;
        @SuppressWarnings("unused") OracleWorld() {
            super(null,null,null,null,null,null,null,false,0L,List.of(),false,null);
            throw new AssertionError();
        }
        static OracleWorld create(Set<Long> loaded, PersistentStateManager mgr) throws Exception {
            Field f = Unsafe.class.getDeclaredField("theUnsafe"); f.setAccessible(true);
            Unsafe u = (Unsafe) f.get(null);
            OracleWorld w = (OracleWorld) u.allocateInstance(OracleWorld.class);
            w.loaded = loaded; w.manager = mgr; return w;
        }
        @Override public boolean isChunkLoaded(int x, int z) {
            return loaded.contains((((long) x) << 32) ^ (z & 0xFFFFFFFFL));
        }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public long getTime() { return TensionTraceClock.getServerTick(); }
    }
}
