package com.utdmod.core;

import com.utdmod.diag.DiagnosticLogs;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.TensionThresholds;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 8×8 chunk region diagnostics built from loaded substrate entries.
 *
 * <p><b>A7.3 bounded refresh.</b> The legacy implementation re-scanned every retained substrate
 * state synchronously on one tick. That is now a <em>resumable bounded scan</em>: a refresh job is
 * started every {@code refresh} call and advanced by at most {@link #scanBudget} substrate entries
 * per tick. Per-entry evaluation (derived tension, chunk classification, storm flag) — the dominant
 * cost — is therefore bounded per tick regardless of retained-state cardinality.
 *
 * <p><b>Publication / freshness contract.</b> The published {@link #get(int, int)} snapshot is only
 * replaced when a refresh job <em>completes</em>. While a refresh is in flight the previous complete
 * snapshot continues to be served (never a partial result), and {@link #isRefreshInProgress()}
 * reports the staleness. The published snapshot's age is at most one scan plus the age of the
 * snapshot it replaced.
 *
 * <p><b>Known residual.</b> Freezing the position list at job start is a single O(N) reference copy
 * (no per-entry simulation work) performed once per refresh cycle, not per tick. Eliminating it
 * entirely requires an incrementally-maintained per-region aggregate, which is deferred because the
 * satellite classification/storm records are not part of the substrate mutation boundary and would
 * otherwise drift. Documented in {@code A7_FULL_TRAVERSAL_AUDIT.md}.
 */
public final class RegionDiagnosticsManager {

    public static final int REGION_SIZE = 8;

    /** Maximum substrate entries evaluated per refresh step. */
    private static final int DEFAULT_SCAN_BUDGET = 512;

    /** Cadence at which a new (bounded) diagnostic sample is started. */
    static final int REFRESH_INTERVAL_TICKS = 200;

    private static int scanBudget = DEFAULT_SCAN_BUDGET;

    public enum EcoState {
        CALM,
        STRAINED,
        FRACTURED
    }

    public static final class RegionSnapshot {
        public final int regionX;
        public final int regionZ;
        public final double avg;
        public final double max;
        public final int strained;
        public final int fractured;
        public final boolean storm;
        /** 0–1 estimate from regional tension only (no entity scans). */
        public final double hostileBias;

        RegionSnapshot(int regionX, int regionZ, double avg, double max, int strained, int fractured, boolean storm, double hostileBias) {
            this.regionX = regionX;
            this.regionZ = regionZ;
            this.avg = avg;
            this.max = max;
            this.strained = strained;
            this.fractured = fractured;
            this.storm = storm;
            this.hostileBias = hostileBias;
        }

        public EcoState ecoState() {
            if (max > TensionThresholds.CHUNK_FRACTURED_THRESHOLD) return EcoState.FRACTURED;
            if (avg > TensionThresholds.CHUNK_STRAINED_THRESHOLD) return EcoState.STRAINED;
            return EcoState.CALM;
        }
    }

    private static final Map<Long, RegionSnapshot> CACHE = new HashMap<>(256);
    private static long lastSampleTick = Long.MIN_VALUE;

    /** In-flight resumable refresh, or {@code null} when idle. */
    private static RefreshJob activeRefresh;
    /** Tick at which the current (or last) refresh job was started. */
    private static long lastRefreshStartedAt = Long.MIN_VALUE;

    private RegionDiagnosticsManager() {}

    private static long pack(int rx, int rz) {
        return (((long) rx) << 32) | (rz & 0xffffffffL);
    }

    public static RegionSnapshot get(int chunkX, int chunkZ) {
        int rx = Math.floorDiv(chunkX, REGION_SIZE);
        int rz = Math.floorDiv(chunkZ, REGION_SIZE);
        return CACHE.get(pack(rx, rz));
    }

    /** Neighboring 8×8 region center (chunk coords of region origin) with highest avg; fallback this region. */
    public static ChunkPos movingTowardHotterRegion(int regionX, int regionZ) {
        RegionSnapshot here = CACHE.get(pack(regionX, regionZ));
        double best = here != null ? here.avg : 0.0;
        int bx = regionX;
        int bz = regionZ;
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                if (dx == 0 && dz == 0) continue;
                RegionSnapshot s = CACHE.get(pack(regionX + dx, regionZ + dz));
                if (s != null && s.avg > best) {
                    best = s.avg;
                    bx = regionX + dx;
                    bz = regionZ + dz;
                }
            }
        }
        return new ChunkPos(bx, bz);
    }

    private static double tensionHostileBias(double avg, double max, boolean storm) {
        return Math.min(1.0, Math.max(0.0, (avg - 0.55) * 0.32 + max * 0.12 + (storm ? 0.14 : 0.0)));
    }

    private static final class Agg {
        double sum;
        int n;
        double max;
        int strained;
        int fractured;
        boolean storm;
    }

    /**
     * Advance the bounded diagnostics refresh. Called every server tick: when idle and the
     * {@link #REFRESH_INTERVAL_TICKS} cadence has elapsed a new job is started, then the job is
     * advanced by at most {@link #scanBudget} substrate entries. The result is published atomically
     * only when the job completes; meanwhile the previous complete snapshot keeps being served.
     */
    public static void refresh(MinecraftServer server, long tick) {
        if (activeRefresh == null) {
            boolean due = lastRefreshStartedAt == Long.MIN_VALUE
                || tick - lastRefreshStartedAt >= REFRESH_INTERVAL_TICKS;
            if (!due) return;
            activeRefresh = new RefreshJob(server);
            lastRefreshStartedAt = tick;
        }
        activeRefresh.step(scanBudget);
        TickBudget.record(TickBudget.Subsystem.REGION_DIAGNOSTICS, activeRefresh.lastStepUnits);
        if (activeRefresh.isComplete()) {
            Map<Long, RegionSnapshot> published = activeRefresh.publish(tick);
            CACHE.clear();
            CACHE.putAll(published);
            lastSampleTick = tick;
            activeRefresh = null;
        }
    }

    /** True while a resumable refresh is in flight (published snapshot is older than the live state). */
    public static boolean isRefreshInProgress() {
        return activeRefresh != null;
    }

    public static long getLastSampleTick() {
        return lastSampleTick;
    }

    /** Test seam: shrink or shape the per-step scan budget. */
    static void setScanBudgetForTesting(int budget) {
        scanBudget = Math.max(1, budget);
    }

    /** Test seam: restore the production scan budget. */
    static void resetScanBudget() {
        scanBudget = DEFAULT_SCAN_BUDGET;
    }

    /** Test seam: drop any in-flight refresh and clear published state. */
    static void resetForTesting() {
        activeRefresh = null;
        lastRefreshStartedAt = Long.MIN_VALUE;
        CACHE.clear();
        lastSampleTick = Long.MIN_VALUE;
    }

    /**
     * One resumable scan. Walks a frozen per-world position list under a per-step budget, then
     * derives the region snapshots on completion. All boundary work per {@link #step(int)} call is
     * bounded by the budget; the frozen list is captured once at construction.
     */
    private static final class RefreshJob {
        private final List<WorldScan> worldScans = new ArrayList<>();
        private final Map<Long, Agg> aggs = new HashMap<>(128);
        private int worldIndex;
        /** Substrate entries evaluated by the most recent {@link #step(int)} call (A6 accounting). */
        int lastStepUnits;

        RefreshJob(MinecraftServer server) {
            for (ServerWorld sw : server.getWorlds()) {
                // Frozen reference snapshot of retained positions for this world. This is the one
                // O(N) reference copy per refresh cycle; per-entry evaluation is budgeted below.
                List<ChunkPos> frozen = new ArrayList<>(
                    ChunkTensionData.getServerState(sw).getSubstrateStatesView().keySet());
                worldScans.add(new WorldScan(sw, frozen));
            }
        }

        void step(int budget) {
            int remaining = budget;
            int units = 0;
            while (remaining > 0 && worldIndex < worldScans.size()) {
                WorldScan scan = worldScans.get(worldIndex);
                int advanced = scan.advance(this, remaining);
                remaining -= advanced;
                units += advanced;
                if (scan.isDone()) {
                    worldIndex++;
                } else {
                    break; // budget exhausted within this world
                }
            }
            lastStepUnits = units;
        }

        boolean isComplete() {
            return worldIndex >= worldScans.size();
        }

        void accumulate(ServerWorld sw, ChunkPos pos) {
            if (!sw.isChunkLoaded(pos.x, pos.z)) return;
            com.utdmod.tension.SubstrateState state =
                ChunkTensionData.getServerState(sw).getSubstrateState(pos);
            if (state == null) return;
            double t = SubstrateObservationModel.computeLocalTension(state);
            if (t <= 0.0) return;
            int rx = Math.floorDiv(pos.x, REGION_SIZE);
            int rz = Math.floorDiv(pos.z, REGION_SIZE);
            long key = pack(rx, rz);
            Agg a = aggs.computeIfAbsent(key, k -> new Agg());
            a.sum += t;
            a.n++;
            a.max = Math.max(a.max, t);
            ChunkTensionData data = ChunkTensionData.getServerState(sw);
            ChunkTensionData.ChunkState st = data.getChunkState(pos);
            if (st == ChunkTensionData.ChunkState.FRACTURED || st == ChunkTensionData.ChunkState.DECOUPLED) {
                a.fractured++;
            } else if (st == ChunkTensionData.ChunkState.STRAINED) {
                a.strained++;
            }
            if (data.isStormActive(pos)) {
                a.storm = true;
            }
        }

        Map<Long, RegionSnapshot> publish(long tick) {
            Map<Long, RegionSnapshot> out = new HashMap<>(aggs.size() * 2);
            for (Map.Entry<Long, Agg> e : aggs.entrySet()) {
                Agg a = e.getValue();
                if (a.n <= 0) continue;
                long key = e.getKey();
                int rx = (int) (key >> 32);
                int rz = (int) key;
                double avg = a.sum / a.n;
                double hostileBias = tensionHostileBias(avg, a.max, a.storm);
                out.put(key, new RegionSnapshot(rx, rz, avg, a.max, a.strained, a.fractured, a.storm, hostileBias));
                DiagnosticLogs.region(tick, rx, rz, avg, a.max, a.strained, a.fractured, a.storm, hostileBias);
            }
            return out;
        }
    }

    private static final class WorldScan {
        private final ServerWorld world;
        private final List<ChunkPos> positions;
        private int cursor;

        WorldScan(ServerWorld world, List<ChunkPos> positions) {
            this.world = world;
            this.positions = positions;
        }

        boolean isDone() {
            return cursor >= positions.size();
        }

        /** Evaluate up to {@code budget} entries; @return the number actually evaluated. */
        int advance(RefreshJob job, int budget) {
            int n = 0;
            while (n < budget && cursor < positions.size()) {
                job.accumulate(world, positions.get(cursor));
                cursor++;
                n++;
            }
            return n;
        }
    }
}
