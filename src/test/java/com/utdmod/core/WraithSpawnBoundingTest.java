package com.utdmod.core;

import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * C4 coverage: the Wraith and serpent spawn triggers in {@link TensionServerTick} no longer perform
 * unbounded per-tick full-state / full-entity iteration (check.txt §C4 "Wraith spawn scan").
 *
 * <p>The spawn triggers need a live {@code MinecraftServer}/{@code ServerWorld}, which this headless
 * programme does not start. As with the C1 structural tests, the bounding contract is asserted
 * against the production source and the declared constants. No gameplay formula is tested here —
 * the probability shape is covered unchanged by {@code SpawnProbabilityTest}.
 */
class WraithSpawnBoundingTest {

    private static final Path TICK =
        Path.of("src/main/java/com/utdmod/core/TensionServerTick.java");

    private static int readIntField(String name) throws Exception {
        Field field = TensionServerTick.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.getInt(null);
    }

    // ---- constants are genuine, positive bounds -----------------------------------------------

    @Test
    void wraithBudgetAndCadencesArePositiveAndBounded() throws Exception {
        int budget = readIntField("WRAITH_SCAN_BUDGET");
        assertTrue(budget > 0, "WRAITH_SCAN_BUDGET must be positive");
        assertTrue(budget < 4096, "WRAITH_SCAN_BUDGET must be a real bound, not effectively unbounded");

        int rebuildBudget = readIntField("WRAITH_CANDIDATE_SCAN_BUDGET");
        assertTrue(rebuildBudget > 0, "the incremental rebuild budget must be positive");
        assertTrue(rebuildBudget < 4096,
            "WRAITH_CANDIDATE_SCAN_BUDGET must be a real bound, not effectively unbounded");

        assertTrue(readIntField("WRAITH_CANDIDATE_REFRESH_TICKS") > 1,
            "candidate refresh must be a multi-tick cadence, not every tick");
        assertTrue(readIntField("WRAITH_COUNT_REFRESH_TICKS") > 1,
            "population-count refresh must be a multi-tick cadence");
        assertTrue(readIntField("SERPENT_PRESENCE_REFRESH_TICKS") > 1,
            "serpent-presence refresh must be a multi-tick cadence");
    }

    // ---- per-tick body is budgeted, not a full-state pass -------------------------------------

    @Test
    void wraithPerTickLoopUsesTheBudgetAndRotatingCursor() throws Exception {
        String src = Files.readString(TICK);
        String body = methodBody(src, "private static void tickWraithSpawns(");

        assertTrue(body.contains("WRAITH_SCAN_BUDGET"),
            "the per-tick body must be bounded by WRAITH_SCAN_BUDGET");
        assertTrue(body.contains("st.cursor"),
            "a persisted rotating cursor is required for fairness across ticks");
        assertTrue(body.contains("st.cursor >= total"),
            "the cursor must wrap fairly rather than restart at the same prefix");
        assertFalse(body.contains("getSubstrateStatesView()"),
            "the per-tick body must not iterate the full substrate view; that belongs to the "
                + "cadence-gated incremental WraithCandidateRebuild");
    }

    @Test
    void candidateRebuildIsCadenceGatedIncrementalAndDeterministic() throws Exception {
        String src = Files.readString(TICK);
        String body = methodBody(src, "private static void tickWraithSpawns(");

        assertTrue(body.contains("new WraithCandidateRebuild(data, sw)"),
            "the incremental rebuild must be started from the per-tick body when due");
        assertTrue(body.contains("st.rebuild.step(WRAITH_CANDIDATE_SCAN_BUDGET)"),
            "the rebuild must be advanced under an explicit per-step budget");
        assertTrue(body.contains("candidatesRefreshedAt"),
            "the rebuild must be gated by a refresh timestamp");
        assertFalse(body.contains("getSubstrateStatesView()"),
            "the per-tick body must not synchronously scan the full substrate view");

        String rebuild = methodBody(src, "private static final class WraithCandidateRebuild");
        assertTrue(rebuild.contains("getSubstrateStatesView()"),
            "the frozen position list is captured once, inside the incremental rebuild");
        assertTrue(rebuild.contains("int step(int budget)"),
            "the rebuild must expose a bounded step");
        assertTrue(rebuild.contains(".sort("),
            "candidate ordering must be deterministic for reproducible evaluation");
    }

    // ---- serpent presence is cadence-gated, not a per-tick entity scan -------------------------

    @Test
    void serpentPresenceIsCadenceGatedNotPerTick() throws Exception {
        String src = Files.readString(TICK);
        String body = methodBody(src, "private static void tickSerpentSpawns(");

        assertTrue(body.contains("SERPENT_PRESENCE_REFRESH_TICKS"),
            "serpent presence must be refreshed on a cadence, not every tick");
        assertTrue(body.contains("serpentPresenceRefreshedAt"),
            "presence must be gated by a refresh timestamp");
        assertFalse(body.contains("iterateEntities()"),
            "the per-tick serpent body must not scan entities directly");
    }

    @Test
    void entityScansAreConfinedToTheCachedHelpers() throws Exception {
        String src = Files.readString(TICK);
        String count = methodBody(src, "private static int countWraiths(");
        assertTrue(count.contains("iterateEntities()"),
            "the cached wraith-count helper owns the entity scan");

        String serpent = methodBody(src, "private static boolean isSerpentPresent(");
        assertTrue(serpent.contains("iterateEntities()"),
            "the presence helper owns the entity scan");
    }

    /**
     * Extract the source text of a method/helper starting at {@code signaturePrefix} up to the
     * matching closing brace at column zero.
     */
    private static String methodBody(String source, String signaturePrefix) {
        int start = source.indexOf(signaturePrefix);
        assertTrue(start >= 0, "method not found: " + signaturePrefix);
        int end = source.indexOf("\n    }\n", start);
        assertTrue(end > start, "method body end not found for: " + signaturePrefix);
        return source.substring(start, end);
    }
}
