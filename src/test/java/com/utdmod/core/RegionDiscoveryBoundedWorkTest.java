package com.utdmod.core;

import com.utdmod.tension.ChunkTensionData;
import net.minecraft.registry.RegistryKey;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * C1 coverage: production {@link RegionManager#refresh} advances region discovery in bounded,
 * resumable slices instead of running the walk to completion in one call (check.txt §C1).
 *
 * <p>The end-to-end production path is proven by the reference harness
 * {@code RegionBoundedDiscoveryEvidence} (run via {@code ./gradlew runRegionBoundedDiscovery}),
 * which needs a world adapter. This class covers the deterministic mechanics that do not:
 * budget bound, multi-slice equivalence, the OD-04 "previous snapshot stays visible" contract,
 * and the shutdown/invalidation abort seam.
 */
class RegionDiscoveryBoundedWorkTest {

    private static final RegistryKey<World> OVERWORLD = World.OVERWORLD;
    private static final Path REGION_MANAGER =
        Path.of("src/main/java/com/utdmod/core/RegionManager.java");
    private static final Path UTD_MOD =
        Path.of("src/main/java/com/utdmod/UTDMod.java");

    @AfterEach
    void tearDown() throws Exception {
        RegionManager.abortPendingRegionBuild();
        RegionManager.resetDiscoveryBudget();
        installPublished(List.of());
    }

    // ---- production wiring (structural) ------------------------------------------------------

    @Test
    void refreshAdvancesBoundedStepsRatherThanRunningToCompletion() throws Exception {
        String source = Files.readString(REGION_MANAGER);
        assertTrue(source.contains("job.step(discoveryNodeBudget, discoveryEdgeBudget)"),
            "refresh must advance the job with an explicit node/edge budget");
        assertTrue(source.contains("if (!job.isComplete())"),
            "refresh must stop and retain the previous snapshot while the job is incomplete");
        assertFalse(source.contains("job.runToCompletion()"),
            "refresh must not run the discovery walk to completion in one call");
    }

    @Test
    void refreshResumesThePendingJobInsteadOfStartingANewOne() throws Exception {
        String source = Files.readString(REGION_MANAGER);
        int refresh = source.indexOf("public static void refresh(MinecraftServer server, long tick)");
        assertTrue(refresh >= 0, "refresh entry point must exist");
        int body = source.indexOf("RegionDiscoveryJob job = activeJob;", refresh);
        assertTrue(body > refresh, "refresh must resume the in-flight job from activeJob");
        assertTrue(source.contains("job = beginRegionBuild(snapshot)"),
            "a fresh build must only start when no job is pending");
    }

    @Test
    void abortIsWiredIntoServerShutdown() throws Exception {
        assertTrue(Files.readString(REGION_MANAGER)
                .contains("public static void abortPendingRegionBuild()"),
            "the abort seam must be public for the server lifecycle hook");
        assertTrue(Files.readString(UTD_MOD).contains("RegionManager.abortPendingRegionBuild()"),
            "SERVER_STOPPING must discard an in-flight discovery slice");
    }

    // ---- budget configuration ----------------------------------------------------------------

    @Test
    void defaultBudgetIsPositiveAndFinite() throws Exception {
        int nodes = readIntField("discoveryNodeBudget");
        int edges = readIntField("discoveryEdgeBudget");
        assertTrue(nodes > 0, "node budget must be positive");
        assertTrue(edges > 0, "edge budget must be positive");
        assertTrue(nodes < Integer.MAX_VALUE / 4, "node budget must be a real bound, not unbounded");
        assertTrue(edges < Integer.MAX_VALUE / 4, "edge budget must be a real bound, not unbounded");
    }

    @Test
    void budgetSeamClampsToPositiveAndResets() throws Exception {
        RegionManager.setDiscoveryBudgetForTesting(0, -5);
        assertEquals(1, readIntField("discoveryNodeBudget"), "zero must clamp to one");
        assertEquals(1, readIntField("discoveryEdgeBudget"), "negative must clamp to one");

        RegionManager.resetDiscoveryBudget();
        assertTrue(readIntField("discoveryNodeBudget") > 1, "reset must restore the production budget");
        assertTrue(readIntField("discoveryEdgeBudget") > 1, "reset must restore the production budget");
    }

    // ---- behaviour: bounded multi-slice completion -------------------------------------------

    @Test
    void graphLargerThanTheBudgetCompletesAcrossMultipleSlicesAndMatchesSingleShot()
            throws Exception {
        int nodes = readIntField("discoveryNodeBudget");
        int edges = readIntField("discoveryEdgeBudget");

        // A 70x70 solid grid has 4900 chunks, more than the default node budget, so a single
        // bounded slice cannot finish it.
        RegionDiscoverySnapshot snapshot = gridSnapshot(70, 70);

        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        int first = job.step(nodes, edges);
        assertTrue(first > 0, "the first bounded slice must consume work");
        assertFalse(job.isComplete(), "a graph larger than the budget must not finish in one slice");

        int slices = 1;
        while (!job.isComplete()) {
            job.step(nodes, edges);
            slices++;
        }
        assertTrue(slices > 1, "completion must require more than one bounded slice");
        RegionDiscoveryJob.Commit bounded = job.commit();

        RegionDiscoveryJob single = new RegionDiscoveryJob(snapshot);
        single.runToCompletion();
        RegionDiscoveryJob.Commit reference = single.commit();

        assertCommitEquals(reference, bounded,
            "bounded multi-slice output must be identical to the single-shot walk");
    }

    // ---- behaviour: OD-04 previous snapshot stays visible while pending ----------------------

    @Test
    void changesArrivingDuringRebuildAreQueuedNotPartiallyPublished() throws Exception {
        Region previous = region(1, 7, OVERWORLD, chunks(0, 0), 4, 0.5);
        installPublished(List.of(previous));

        RegionDiscoveryJob job = RegionManager.beginRegionBuild(gridSnapshot(70, 70));
        try {
            job.step(1, 1); // deliberately tiny: does not complete
            assertTrue(RegionManager.isRegionBuildPending());

            // A new substrate change arrives while the rebuild is in flight. No second concurrent
            // build may start (the change is queued behind the in-flight job), and nothing changes
            // about what external queries observe until the pending job commits.
            assertThrows(IllegalStateException.class,
                () -> RegionManager.beginRegionBuild(gridSnapshot(70, 70)),
                "a second rebuild cannot start while one is pending: the change is queued");
            assertSame(previous, RegionManager.getRegionForChunk(OVERWORLD, new ChunkPos(0, 0)),
                "OD-04: a queued change must not become visible before the pending job commits");
            assertEquals(List.of(previous), RegionManager.getRegions(),
                "no partial or queued region graph may be published mid-flight");
        } finally {
            job.abort();
            RegionManager.endRegionBuild(job);
        }
    }

    @Test
    void pendingBuildKeepsPreviousPublishedSnapshotVisible() throws Exception {
        Region previous = region(1, 7, OVERWORLD, chunks(0, 0), 4, 0.5);
        installPublished(List.of(previous));
        assertSame(previous, RegionManager.getRegionForChunk(OVERWORLD, new ChunkPos(0, 0)));

        RegionDiscoverySnapshot snapshot = gridSnapshot(70, 70);
        RegionDiscoveryJob job = RegionManager.beginRegionBuild(snapshot);
        try {
            job.step(1, 1); // deliberately tiny: does not complete
            assertTrue(RegionManager.isRegionBuildPending(), "the build must remain pending");
            assertSame(previous, RegionManager.getRegionForChunk(OVERWORLD, new ChunkPos(0, 0)),
                "OD-04: external queries must keep observing the last committed snapshot");
            assertEquals(List.of(previous), RegionManager.getRegions(),
                "no partial region graph may be published");
        } finally {
            job.abort();
            RegionManager.endRegionBuild(job);
        }
        assertFalse(RegionManager.isRegionBuildPending());
    }

    @Test
    void abortPendingRegionBuildDiscardsAnInFlightJob() {
        RegionDiscoveryJob job = RegionManager.beginRegionBuild(gridSnapshot(20, 20));
        job.step(1, 1);
        assertTrue(RegionManager.isRegionBuildPending());

        RegionManager.abortPendingRegionBuild();

        assertFalse(RegionManager.isRegionBuildPending(), "abort must clear the pending job");
        assertEquals(RegionDiscoveryJob.State.ABORTED, job.state(), "the walk must be discarded");
    }

    @Test
    void abortIsANoOpWhenNoJobIsPending() {
        assertFalse(RegionManager.isRegionBuildPending());
        RegionManager.abortPendingRegionBuild();
        assertFalse(RegionManager.isRegionBuildPending());
    }

    // ---- helpers -----------------------------------------------------------------------------

    private static int readIntField(String name) throws Exception {
        Field field = RegionManager.class.getDeclaredField(name);
        field.setAccessible(true);
        return field.getInt(null);
    }

    /** Solid {@code width x height} rectangle of active chunks in one connected component. */
    private static RegionDiscoverySnapshot gridSnapshot(int width, int height) {
        Map<ChunkPos, RegionDiscoverySnapshot.ChunkSample> overworld = new LinkedHashMap<>();
        for (int x = 0; x < width; x++) {
            for (int z = 0; z < height; z++) {
                overworld.put(new ChunkPos(x, z), new RegionDiscoverySnapshot.ChunkSample(
                    0.5, 1.0, 1.0, 1.0, ChunkTensionData.ChunkState.STABLE, false));
            }
        }
        List<RegionDiscoverySnapshot.WorldSnapshot> worlds = new ArrayList<>();
        worlds.add(RegionDiscoverySnapshot.WorldSnapshot.of(OVERWORLD, overworld));
        worlds.sort(Comparator.comparing(w -> w.worldKey().getValue().toString()));
        return new RegionDiscoverySnapshot(1000L, worlds, new LinkedHashMap<>(), 1);
    }

    private static void assertCommitEquals(RegionDiscoveryJob.Commit expected,
                                           RegionDiscoveryJob.Commit actual, String message) {
        assertEquals(expected.nextIdentityId(), actual.nextIdentityId(), message + " nextIdentityId");
        assertEquals(expected.components().size(), actual.components().size(), message + " component count");
        for (int i = 0; i < expected.components().size(); i++) {
            RegionDiscoveryJob.Component e = expected.components().get(i).component();
            RegionDiscoveryJob.Component a = actual.components().get(i).component();
            assertEquals(e.chunks(), a.chunks(), message + " chunks[" + i + "]");
            assertEquals(e.meanTension(), a.meanTension(), 0.0, message + " meanTension[" + i + "]");
            assertEquals(e.maxTension(), a.maxTension(), 0.0, message + " maxTension[" + i + "]");
            assertEquals(e.varianceTension(), a.varianceTension(), 0.0, message + " variance[" + i + "]");
            assertEquals(e.centroidX(), a.centroidX(), 0.0, message + " centroidX[" + i + "]");
            assertEquals(e.centroidZ(), a.centroidZ(), 0.0, message + " centroidZ[" + i + "]");
            assertEquals(expected.components().get(i).assignment().identityId(),
                actual.components().get(i).assignment().identityId(), message + " identity[" + i + "]");
        }
    }

    private static Set<ChunkPos> chunks(int... xz) {
        Set<ChunkPos> set = new HashSet<>();
        for (int i = 0; i < xz.length; i += 2) {
            set.add(new ChunkPos(xz[i], xz[i + 1]));
        }
        return set;
    }

    private static Region region(int id, int identityId, RegistryKey<World> worldKey,
                                 Set<ChunkPos> chunks, int age, double maturity) {
        return new Region(
            id, identityId, worldKey, chunks,
            0.1, 0.2, 0.01, 0.5,
            0.02, 0.03, 0.04, 0.05,
            0, 0, 0,
            0.0, 0.0, age, 100L, maturity);
    }

    /** The legacy reflective publication seam used by existing harnesses. */
    private static void installPublished(List<Region> published) throws Exception {
        Field field = RegionManager.class.getDeclaredField("regions");
        field.setAccessible(true);
        field.set(null, published);
    }
}
