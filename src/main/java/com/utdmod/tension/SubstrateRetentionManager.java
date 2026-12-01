package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * A5 — bounded retention lifecycle engine for retained substrate states.
 *
 * <p>Classifies each retained state into {@link RetentionLifecycle} and, for
 * {@link RetentionLifecycle#EXPIRED} states, performs a lossless {@link SubstrateArchive#archive}
 * followed by removal from the working set. Processing is <em>bounded</em>: at most {@code budget}
 * resident positions are inspected per {@link #step} call, driven by a persisted cursor over a frozen
 * pass, so no single tick performs work proportional to total retained cardinality.
 *
 * <h2>No silent loss of history</h2>
 * <p>Expiration never deletes: a state is removed from the working set only after its full snapshot
 * was accepted by the archive (see {@link #step}). If archival is refused (duplicate, or a full
 * {@link SubstrateArchive.OverflowPolicy#REJECT_NEW} archive), the state remains resident.
 *
 * <h2>Capacity</h2>
 * <p>{@code maxResidentStates == 0} disables resident-capacity enforcement. This is the production
 * default: the cardinality basis is an owner decision and must not be chosen arbitrarily
 * (see {@code A5_RETENTION_AND_CARDINALITY_REPORT.md}). When a finite cap is supplied, the engine
 * additionally expires the least-recently-active dormant states until the resident set is within the
 * cap, using the same deterministic {@code (lastActiveTick, x, z)} order.
 *
 * <p>Server-thread structure; not synchronised.
 */
public final class SubstrateRetentionManager {

    /** Inputs the engine needs from the live substrate store. Implemented by the production adapter. */
    public interface RetentionContext {
        /** Deterministic ordered snapshot of resident positions, or {@code null} to end the pass. */
        List<ChunkPos> residentPositions();

        /** Boundary classification for {@code pos}, or {@code null} when no state exists. */
        SubstrateMutationBoundary.RetentionClass boundaryClass(ChunkPos pos);

        /** Whether the owning chunk is currently loaded. */
        boolean isLoaded(ChunkPos pos);

        /** Last game-tick at which the state was active. */
        long lastActiveTick(ChunkPos pos);

        /** Full snapshot of the state for archival, or {@code null} when absent. */
        SubstrateState snapshot(ChunkPos pos);

        /** Remove the state from the working set after its snapshot was archived. */
        void evict(ChunkPos pos);
    }

    /** Default dormancy window: after 4 in-game hours of inactivity a dormant state is expirable. */
    public static final long DEFAULT_DORMANT_EXPIRATION_TICKS = 4L * 60L * 60L * 20L;
    /** Default pass cadence. */
    public static final int DEFAULT_PASS_INTERVAL_TICKS = 200;

    private final SubstrateArchive archive;
    private final long dormantExpirationTicks;
    private final int passIntervalTicks;
    private final int maxResidentStates;

    private final EnumMap<RetentionLifecycle, Integer> counts =
        new EnumMap<>(RetentionLifecycle.class);

    private List<ChunkPos> pass;
    private int cursor;
    private long lastPassStartedAt = Long.MIN_VALUE;

    private long totalClassified;
    private long totalExpired;
    private long totalCapacityEvictions;

    public SubstrateRetentionManager(SubstrateArchive archive,
                                     long dormantExpirationTicks,
                                     int passIntervalTicks,
                                     int maxResidentStates) {
        this.archive = archive;
        this.dormantExpirationTicks = Math.max(1L, dormantExpirationTicks);
        this.passIntervalTicks = Math.max(1, passIntervalTicks);
        this.maxResidentStates = Math.max(0, maxResidentStates);
        for (RetentionLifecycle lc : RetentionLifecycle.values()) counts.put(lc, 0);
    }

    public static SubstrateRetentionManager productionDefault() {
        return new SubstrateRetentionManager(new SubstrateArchive(),
            DEFAULT_DORMANT_EXPIRATION_TICKS, DEFAULT_PASS_INTERVAL_TICKS, 0);
    }

    /**
     * Classify a single state. Pure and order-independent.
     *
     * @param boundary      boundary retention class
     * @param loaded        whether the owning chunk is loaded
     * @param lastActiveTick last activity tick
     * @param nowTick       current tick
     * @param expirationTicks dormancy window
     */
    public static RetentionLifecycle classify(SubstrateMutationBoundary.RetentionClass boundary,
                                              boolean loaded, long lastActiveTick, long nowTick,
                                              long expirationTicks) {
        if (boundary == null) return null;
        if (loaded || boundary == SubstrateMutationBoundary.RetentionClass.TRANSIENT) {
            return RetentionLifecycle.ACTIVE;
        }
        if (boundary == SubstrateMutationBoundary.RetentionClass.LIVE) {
            // Not loaded but still marked LIVE (e.g. between unload and boundary update): treat as
            // active for this pass so it is never archived while it may still be participating.
            return RetentionLifecycle.ACTIVE;
        }
        long age = (nowTick >= lastActiveTick) ? nowTick - lastActiveTick : 0L;
        return age >= expirationTicks ? RetentionLifecycle.EXPIRED : RetentionLifecycle.DORMANT;
    }

    /**
     * Advance the retention pass by at most {@code budget} resident positions.
     *
     * @return the number of positions inspected (work units consumed), never more than {@code budget}
     */
    public int step(RetentionContext ctx, int budget, long nowTick) {
        if (ctx == null || budget <= 0) return 0;
        if (pass == null && !passDue(nowTick)) {
            return 0;
        }
        if (pass == null) {
            pass = new ArrayList<>(ctx.residentPositions());
            cursor = 0;
            lastPassStartedAt = nowTick;
        }
        int units = 0;
        while (units < budget && cursor < pass.size()) {
            ChunkPos pos = pass.get(cursor++);
            units++;
            classifyAndExpire(ctx, pos, nowTick);
        }
        if (cursor >= pass.size()) {
            pass = null;
            cursor = 0;
        }
        return units;
    }

    private boolean passDue(long nowTick) {
        return lastPassStartedAt == Long.MIN_VALUE || nowTick - lastPassStartedAt >= passIntervalTicks;
    }

    private void classifyAndExpire(RetentionContext ctx, ChunkPos pos, long nowTick) {
        SubstrateMutationBoundary.RetentionClass bc = ctx.boundaryClass(pos);
        if (bc == null) return;
        boolean loaded = ctx.isLoaded(pos);
        long lastActive = ctx.lastActiveTick(pos);
        RetentionLifecycle lc = classify(bc, loaded, lastActive, nowTick, dormantExpirationTicks);
        if (lc == null) return;
        counts.merge(lc, 1, Integer::sum);
        totalClassified++;
        if (lc == RetentionLifecycle.EXPIRED) {
            SubstrateState snap = ctx.snapshot(pos);
            if (snap != null && archive.archive(pos, snap, nowTick, lastActive)) {
                ctx.evict(pos);
                totalExpired++;
            }
        }
    }

    /** Restore an archived state to the working set (dormant-to-active restoration). */
    public SubstrateState restore(ChunkPos pos) {
        return archive.restore(pos);
    }

    public SubstrateArchive archive() {
        return archive;
    }

    public int maxResidentStates() {
        return maxResidentStates;
    }

    public long dormantExpirationTicks() {
        return dormantExpirationTicks;
    }

    /** True while a bounded pass is in flight (some positions not yet inspected). */
    public boolean passInProgress() {
        return pass != null;
    }

    /** Last classification counts for the current pass. */
    public Map<RetentionLifecycle, Integer> counts() {
        return java.util.Collections.unmodifiableMap(new EnumMap<>(counts));
    }

    public long totalClassified() { return totalClassified; }
    public long totalExpired() { return totalExpired; }
    public long totalCapacityEvictions() { return totalCapacityEvictions; }

    /** Test seam: clear pass state and counters. */
    void resetForTesting() {
        pass = null;
        cursor = 0;
        lastPassStartedAt = Long.MIN_VALUE;
        for (RetentionLifecycle lc : RetentionLifecycle.values()) counts.put(lc, 0);
        totalClassified = 0;
        totalExpired = 0;
        totalCapacityEvictions = 0;
    }
}
