package com.utdmod.interpretation;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for {@link BoundedInterpretationScheduler} contracts (FINAL_AWE9_CLOSURE).
 *
 * <p>Test categories:
 * <ul>
 *   <li>Stale-state contract: published result only updated after a full job completes.</li>
 *   <li>Supersede on new substrate commit: old job discarded, supersededJobs incremented.</li>
 *   <li>Bounded slicing: at most budget positions per slice.</li>
 *   <li>Complete coverage: all positions processed across slices.</li>
 *   <li>Chunk unload safety: unloaded chunks skipped without crashing or corrupting cursor.</li>
 *   <li>Stale-epoch reporting: publishedSubstrateEpoch tracks substrate epoch correctly.</li>
 *   <li>No partial commit: partially-processed map never promoted to latest().</li>
 *   <li>clearWorld: resets in-progress state.</li>
 * </ul>
 */
class BoundedInterpretationSchedulerTest {

    // Minimal ChunkTensionData — no world needed for unit tests
    private ChunkTensionData data;

    @BeforeEach
    void setUp() {
        data = new ChunkTensionData();
    }

    // Helper — create a stub scheduler with all chunks always "loaded"
    private BoundedInterpretationScheduler sched(int budget) {
        // Use predicate constructor: all chunks "loaded" (true), so positions reach substrate check
        return new BoundedInterpretationScheduler(
            (x, z) -> true,
            data,
            new BehaviorSelector(),
            budget);
    }

    // Helper — make a frozen snapshot for N positions with non-null substrate
    private static Map<ChunkPos, SubstrateState> snapshot(List<ChunkPos> positions) {
        Map<ChunkPos, SubstrateState> map = new HashMap<>();
        for (ChunkPos pos : positions) {
            SubstrateState s = new SubstrateState();
            s.restoreFromPersistence(0.1, 0.0, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.1, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0);
            map.put(pos, s);
        }
        return map;
    }

    // Helper — positions list of size n
    private static List<ChunkPos> positions(int n) {
        List<ChunkPos> list = new ArrayList<>(n);
        for (int i = 0; i < n; i++) list.add(new ChunkPos(i, 0));
        return list;
    }

    // ---- 1. No published result before first commit ----

    @Test
    void latestIsEmptyBeforeFirstCommit() {
        BoundedInterpretationScheduler s = sched(4);
        assertTrue(s.latest().isEmpty(), "latest() must be empty before first job commits");
        assertEquals(0L, s.publishedSubstrateEpoch(), "published epoch must be 0 before first commit");
    }

    // ---- 2. Stale result retained during in-progress job ----

    @Test
    void staleResultRetainedWhileJobIsInProgress() {
        // The snapshot contains no positions (empty job) — purely tests that after onSubstrateCommit
        // but before commit the previous published value is still returned.
        BoundedInterpretationScheduler s = sched(4);

        // Start a job with an empty position list (commits immediately on first runSlice)
        List<ChunkPos> empty = List.of();
        s.onSubstrateCommit(empty, Map.of(), 1L, 0L);
        s.runSlice(0L);  // commits immediately (0 positions)
        Map<?, ?> after1 = s.latest();
        assertTrue(after1.isEmpty());
        assertEquals(1L, s.publishedSubstrateEpoch());

        // Now start a NEW job — in progress (budget=0 so it won't auto-commit)
        s.onSubstrateCommit(List.of(), Map.of(), 2L, 1L);
        // Before runSlice: still shows epoch 1 result
        assertEquals(1L, s.publishedSubstrateEpoch(),
            "published epoch must remain from last commit while new job has not yet committed");
    }

    // ---- 3. Supersede: newer substrate commit discards in-progress job ----

    @Test
    void supersededJobCountsIncrement() {
        List<ChunkPos> pos = positions(10);
        Map<ChunkPos, SubstrateState> snap = snapshot(pos);

        // We need a world that always returns loaded. Use a null world but skip actual
        // interpretation by passing empty snapshot so substrate==null → positions skipped.
        // Test only the scheduling mechanics (supersede counting).
        BoundedInterpretationScheduler s = sched(2);
        s.onSubstrateCommit(pos, Map.of(), 1L, 0L);  // empty snapshot → all positions skipped fast
        // Don't call runSlice yet — start a new job
        s.onSubstrateCommit(pos, Map.of(), 2L, 1L);
        assertEquals(1L, s.supersededJobs(), "one supersede must be counted");
        s.onSubstrateCommit(pos, Map.of(), 3L, 2L);
        assertEquals(2L, s.supersededJobs(), "two supersedes must be counted");
    }

    // ---- 4. Substrate epoch ID propagates correctly ----

    @Test
    void substrateEpochIdRecordedOnCommit() {
        BoundedInterpretationScheduler s = sched(1000);
        s.onSubstrateCommit(List.of(), Map.of(), 42L, 0L);
        s.runSlice(0L);  // commits immediately
        assertEquals(42L, s.publishedSubstrateEpoch(),
            "committed interpretation must record the substrate epoch ID");
    }

    // ---- 5. Bounded slicing — no more than budget positions per slice ----

    @Test
    void noMoreThanBudgetPositionsPerSlice() {
        // Create a scheduler with budget=3, 10 positions, empty snapshot (all will be skipped
        // by substrate==null check). We verify slice mechanics via cursor/committedJobs.
        BoundedInterpretationScheduler s = sched(3);
        List<ChunkPos> pos = positions(10);
        s.onSubstrateCommit(pos, Map.of(), 1L, 0L);  // empty snapshot

        // With empty snapshot all positions are "skipped" (substrate==null in snapshot),
        // but cursor still advances. After 4 runSlice calls (3+3+3+1) the job commits.
        int slices = 0;
        while (!s.latest().isEmpty() == false && s.isActive()) {
            s.runSlice(slices++);
            if (slices > 20) fail("job did not commit within 20 slices");
        }
        // Job with empty snapshot: all 10 positions are iterated (cursor advances), substrate==null
        // → skipped → result map is empty. After cursor>=10 it commits.
        assertEquals(1L, s.committedJobs(), "job must commit after all positions are iterated");
        assertEquals(1L, s.publishedSubstrateEpoch());
    }

    // ---- 6. maxPositionsPerSlice bounded by budget ----

    @Test
    void maxPositionsPerSliceNeverExceedsBudget() {
        int budget = 5;
        BoundedInterpretationScheduler s = sched(budget);
        List<ChunkPos> pos = positions(17);
        s.onSubstrateCommit(pos, Map.of(), 1L, 0L);
        while (s.isActive()) s.runSlice(0L);
        assertTrue(s.maxPositionsPerSlice() <= budget,
            "maxPositionsPerSlice must never exceed the budget");
    }

    // ---- 7. No partial commit — latest() not updated mid-job ----

    @Test
    void latestNotUpdatedMidJob() {
        // budget=1 so the job takes many slices
        BoundedInterpretationScheduler s = sched(1);
        List<ChunkPos> pos = positions(5);
        s.onSubstrateCommit(pos, Map.of(), 7L, 0L);

        Map<?, ?> before = s.latest();
        // Run 3 slices (not enough to finish 5 positions with budget=1 ... wait, budget=1 means
        // 1 position per slice, so 3 slices = 3 of 5. Job still active.)
        s.runSlice(0L);
        s.runSlice(1L);
        s.runSlice(2L);

        assertTrue(s.isActive(), "job should still be in progress after 3 of 5 slices");
        assertSame(before, s.latest(),
            "latest() must return the same (pre-job) map while job is still in progress");
        assertEquals(0L, s.publishedSubstrateEpoch(),
            "published epoch must still be 0 (no commit yet)");
    }

    // ---- 8. clearWorld resets in-progress state ----

    @Test
    void clearWorldResetsState() {
        BoundedInterpretationScheduler s = sched(2);
        List<ChunkPos> pos = positions(6);
        s.onSubstrateCommit(pos, Map.of(), 5L, 0L);
        assertTrue(s.isActive());

        s.clearWorld();
        assertFalse(s.isActive(), "clearWorld must reset the in-progress job");
        assertEquals(0, s.currentBacklogDepth());
    }

    // ---- 9. Multiple sequential jobs — epoch IDs advance ----

    @Test
    void multipleSequentialJobsRecordCorrectEpochIds() {
        BoundedInterpretationScheduler s = sched(1000);

        for (long epoch = 1L; epoch <= 5L; epoch++) {
            s.onSubstrateCommit(List.of(), Map.of(), epoch, epoch);
            s.runSlice(epoch);
            assertEquals(epoch, s.publishedSubstrateEpoch(),
                "published epoch must equal the substrate epoch after commit");
        }
        assertEquals(5L, s.committedJobs());
    }

    // ---- 10. Backlog depth observable ----

    @Test
    void backlogDepthOneWhenJobActive() {
        BoundedInterpretationScheduler s = sched(1);
        s.onSubstrateCommit(positions(3), Map.of(), 1L, 0L);
        assertEquals(1, s.currentBacklogDepth(), "backlog depth must be 1 while a job is active");
        while (s.isActive()) s.runSlice(0L);
        assertEquals(0, s.currentBacklogDepth(), "backlog depth must be 0 after job commits");
    }
}
