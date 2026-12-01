package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * A5 coverage: retention lifecycle classification, bounded archival, capacity semantics, duplicate
 * prevention, deterministic ordering and dormant-to-active restoration.
 *
 * <p>Driven by an in-memory {@link SubstrateRetentionManager.RetentionContext} double so the engine's
 * deterministic mechanics can be exercised headlessly, with no live world.
 */
class SubstrateRetentionManagerTest {

    // ---- classification -------------------------------------------------------------------

    @Test
    void activeWhenLoadedOrTransient() {
        assertEquals(RetentionLifecycle.ACTIVE, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.DORMANT, true, 0L, 10_000L, 100L));
        assertEquals(RetentionLifecycle.ACTIVE, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.TRANSIENT, false, 0L, 10_000L, 100L));
        assertEquals(RetentionLifecycle.ACTIVE, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.LIVE, false, 0L, 10_000L, 100L));
    }

    @Test
    void dormantWithinWindowAndExpiredBeyondIt() {
        // last active 50 ticks ago, window 100 -> dormant
        assertEquals(RetentionLifecycle.DORMANT, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.DORMANT, false, 9_950L, 10_000L, 100L));
        // last active 150 ticks ago, window 100 -> expired
        assertEquals(RetentionLifecycle.EXPIRED, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.DORMANT, false, 9_850L, 10_000L, 100L));
    }

    @Test
    void dormantToActiveRestoration() {
        // A dormant state becomes active again when its chunk reloads.
        assertEquals(RetentionLifecycle.DORMANT, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.DORMANT, false, 9_950L, 10_000L, 100L));
        assertEquals(RetentionLifecycle.ACTIVE, SubstrateRetentionManager.classify(
            SubstrateMutationBoundary.RetentionClass.DORMANT, true, 9_950L, 10_000L, 100L));
    }

    // ---- bounded work ---------------------------------------------------------------------

    @Test
    void stepIsBoundedByBudget() {
        Context ctx = new Context();
        for (int i = 0; i < 1_000; i++) ctx.add(new ChunkPos(i, 0), dormant(0L), false, 0L);

        SubstrateRetentionManager mgr = new SubstrateRetentionManager(
            new SubstrateArchive(), 100L, 1, 0);
        assertEquals(64, mgr.step(ctx, 64, 10_000L), "one step must inspect at most the budget");
        assertTrue(mgr.passInProgress(), "a pass over 1,000 positions is not finished after 64");
        assertEquals(1_000, totalClassifiedAcrossSteps(mgr, ctx, 64, 10_000L),
            "repeated bounded steps must eventually cover the whole retained set");
    }

    private long totalClassifiedAcrossSteps(SubstrateRetentionManager mgr, Context ctx,
                                            int budget, long now) {
        long processed = 64;
        int guard = 0;
        while (mgr.passInProgress() && guard++ < 1_000) {
            processed += mgr.step(ctx, budget, now);
        }
        return processed;
    }

    // ---- archival + expiration ------------------------------------------------------------

    @Test
    void expiredStateIsArchivedLosslesslyThenEvicted() {
        Context ctx = new Context();
        SubstrateState state = build(0.7, 0.3, 0.05, 0.4, 0.2);
        ctx.add(new ChunkPos(3, 4), state, false, 0L); // dormant, never active -> expired

        SubstrateRetentionManager mgr = new SubstrateRetentionManager(
            new SubstrateArchive(), 100L, 1, 0);
        mgr.step(ctx, 64, 10_000L);

        assertTrue(ctx.evicted.contains(new ChunkPos(3, 4)), "expired state must leave the resident set");
        SubstrateState restored = mgr.restore(new ChunkPos(3, 4));
        assertNotNull(restored, "archived history must be restorable");
        assertStateEquals(state, restored);
    }

    @Test
    void noAccidentalLossWhenArchivalRefused() {
        Context ctx = new Context();
        ctx.add(new ChunkPos(1, 1), dormant(0L), false, 0L);
        SubstrateArchive full = new SubstrateArchive(1, SubstrateArchive.OverflowPolicy.REJECT_NEW);
        full.archive(new ChunkPos(9, 9), dormant(0L), 5L, 5L); // fill it

        SubstrateRetentionManager mgr = new SubstrateRetentionManager(full, 100L, 1, 0);
        mgr.step(ctx, 64, 10_000L);

        assertFalse(ctx.evicted.contains(new ChunkPos(1, 1)),
            "a state whose archival was refused must remain resident (no silent loss)");
    }

    @Test
    void onePassArchivesDeterministicallyAndCoversEveryExpiredPosition() {
        Context ctx = new Context();
        for (int i = 0; i < 500; i++) ctx.add(new ChunkPos(i, 7), dormant(0L), false, 0L);
        SubstrateRetentionManager mgr = new SubstrateRetentionManager(
            new SubstrateArchive(), 100L, 1, 0);
        int guard = 0;
        do {
            mgr.step(ctx, 64, 10_000L);
        } while (mgr.passInProgress() && ++guard < 100);
        assertEquals(500, ctx.evicted.size(), "every expired position must be archived exactly once");
        assertEquals(500, mgr.archive().size());
    }

    // ---- deterministic ordering ------------------------------------------------------------

    @Test
    void archivedPositionsAreDeterministicallyOrdered() {
        SubstrateArchive archive = new SubstrateArchive();
        archive.archive(new ChunkPos(5, 0), dormant(50L), 100L, 50L);
        archive.archive(new ChunkPos(1, 0), dormant(10L), 100L, 10L);
        archive.archive(new ChunkPos(3, 0), dormant(30L), 100L, 30L);

        List<ChunkPos> ordered = archive.archivedPositions();
        assertEquals(new ChunkPos(1, 0), ordered.get(0));
        assertEquals(new ChunkPos(3, 0), ordered.get(1));
        assertEquals(new ChunkPos(5, 0), ordered.get(2));
    }

    // ---- duplicate prevention --------------------------------------------------------------

    @Test
    void duplicateArchivalIsSuppressed() {
        SubstrateArchive archive = new SubstrateArchive();
        assertTrue(archive.archive(new ChunkPos(2, 2), dormant(0L), 1L, 0L));
        assertFalse(archive.archive(new ChunkPos(2, 2), dormant(0L), 2L, 0L),
            "archiving the same position twice must be suppressed");
        assertEquals(1, archive.size());
        assertEquals(1L, archive.totalDuplicateSuppressed());
    }

    // ---- capacity / overflow ---------------------------------------------------------------

    @Test
    void rejectNewPolicyPreservesExistingHistory() {
        SubstrateArchive archive = new SubstrateArchive(2, SubstrateArchive.OverflowPolicy.REJECT_NEW);
        assertTrue(archive.archive(new ChunkPos(0, 0), dormant(0L), 1L, 0L));
        assertTrue(archive.archive(new ChunkPos(0, 1), dormant(0L), 1L, 0L));
        assertFalse(archive.archive(new ChunkPos(0, 2), dormant(0L), 1L, 0L),
            "full archive must reject a new entry under REJECT_NEW");
        assertEquals(2, archive.size(), "existing history must be preserved");
        assertEquals(1L, archive.totalRejected());
    }

    @Test
    void evictOldestPolicyAdmitsNewestWithinCapacity() {
        SubstrateArchive archive = new SubstrateArchive(2, SubstrateArchive.OverflowPolicy.EVICT_OLDEST);
        archive.archive(new ChunkPos(0, 0), dormant(0L), 1L, 10L);
        archive.archive(new ChunkPos(0, 1), dormant(0L), 1L, 20L);
        assertTrue(archive.archive(new ChunkPos(0, 2), dormant(0L), 1L, 30L));
        assertEquals(2, archive.size());
        assertFalse(archive.contains(new ChunkPos(0, 0)), "least-recently-active entry is evicted");
        assertTrue(archive.contains(new ChunkPos(0, 2)));
        assertEquals(1L, archive.totalEvicted());
    }

    @Test
    void unboundedArchiveNeverEvicts() {
        SubstrateArchive archive = new SubstrateArchive();
        assertFalse(archive.isFull());
        for (int i = 0; i < 10_000; i++) {
            assertTrue(archive.archive(new ChunkPos(i, 0), dormant(0L), 1L, i));
        }
        assertEquals(10_000, archive.size());
        assertEquals(0L, archive.totalEvicted(), "production default must never lose history");
    }

    // ---- persistence round-trip (archival integrity) ---------------------------------------

    @Test
    void archivedSnapshotPreservesAllPersistedFields() {
        SubstrateState original = build(0.9, 0.4, 0.07, 0.5, -0.1);
        SubstrateArchive archive = new SubstrateArchive();
        archive.archive(new ChunkPos(7, 7), original, 1L, 0L);
        SubstrateState restored = archive.get(new ChunkPos(7, 7)).state();
        assertStateEquals(original, restored);
    }

    // ---- helpers ---------------------------------------------------------------------------

    private static SubstrateState dormant(long lastActiveTick) {
        SubstrateState s = new SubstrateState();
        return s;
    }

    private static SubstrateState build(double a, double m, double t, double d, double b) {
        SubstrateState s = new SubstrateState(a, m, t, d, b);
        return s;
    }

    private static void assertStateEquals(SubstrateState expected, SubstrateState actual) {
        assertEquals(expected.getActivation(), actual.getActivation(), 0.0);
        assertEquals(expected.getMemory(), actual.getMemory(), 0.0);
        assertEquals(expected.getTransport(), actual.getTransport(), 0.0);
        assertEquals(expected.getFieldDepth(), actual.getFieldDepth(), 0.0);
        assertEquals(expected.getBaseline(), actual.getBaseline(), 0.0);
        assertEquals(expected.getStructuralResistance(), actual.getStructuralResistance(), 0.0);
    }

    /** In-memory retention context double. */
    private static final class Context implements SubstrateRetentionManager.RetentionContext {
        private final Map<ChunkPos, Entry> entries = new java.util.LinkedHashMap<>();
        private final List<ChunkPos> evicted = new ArrayList<>();

        void add(ChunkPos pos, SubstrateState state, boolean loaded, long lastActive) {
            entries.put(pos, new Entry(state, loaded, lastActive));
        }

        @Override
        public List<ChunkPos> residentPositions() {
            return new ArrayList<>(entries.keySet());
        }

        @Override
        public SubstrateMutationBoundary.RetentionClass boundaryClass(ChunkPos pos) {
            Entry e = entries.get(pos);
            if (e == null) return null;
            return e.loaded ? SubstrateMutationBoundary.RetentionClass.LIVE
                : SubstrateMutationBoundary.RetentionClass.DORMANT;
        }

        @Override
        public boolean isLoaded(ChunkPos pos) {
            Entry e = entries.get(pos);
            return e != null && e.loaded;
        }

        @Override
        public long lastActiveTick(ChunkPos pos) {
            Entry e = entries.get(pos);
            return e == null ? 0L : e.lastActive;
        }

        @Override
        public SubstrateState snapshot(ChunkPos pos) {
            Entry e = entries.get(pos);
            return e == null ? null : e.state;
        }

        @Override
        public void evict(ChunkPos pos) {
            if (entries.remove(pos) != null) evicted.add(pos);
        }

        private static final class Entry {
            final SubstrateState state;
            final boolean loaded;
            final long lastActive;
            Entry(SubstrateState state, boolean loaded, long lastActive) {
                this.state = state;
                this.loaded = loaded;
                this.lastActive = lastActive;
            }
        }
    }
}
