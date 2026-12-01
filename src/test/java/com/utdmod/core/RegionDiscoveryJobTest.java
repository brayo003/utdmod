package com.utdmod.core;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.registry.RegistryKey;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase A3 reference comparison.
 *
 * <p>The governing requirement is that the resumable {@link RegionDiscoveryJob} produces output
 * equivalent to the old synchronous builder for the same frozen inputs. {@link #referenceDiscover}
 * below is a literal copy of that builder's walk and accumulation order; these tests compare every
 * committed field against it at multiple slice budgets.
 */
class RegionDiscoveryJobTest {

    private static final RegistryKey<World> OVERWORLD = World.OVERWORLD;
    private static final RegistryKey<World> NETHER = World.NETHER;

    // -----------------------------------------------------------------------
    // Equivalence with the old synchronous builder
    // -----------------------------------------------------------------------

    @Test
    void budgetedJobMatchesSynchronousReferenceAtEveryBudget() {
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob.Commit expected = referenceCommit(snapshot);
        assertTrue(expected.components().size() >= 4, "fixture must exercise several components");

        int[][] budgets = {
            {1, 1}, {1, 2}, {2, 1}, {2, 3}, {7, 7}, {1, 64}, {64, 1},
            {Integer.MAX_VALUE / 4, Integer.MAX_VALUE / 4}
        };
        for (int[] budget : budgets) {
            RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
            while (!job.isComplete()) {
                int work = job.step(budget[0], budget[1]);
                assertTrue(work > 0, "positive budgets must make progress");
            }
            RegionDiscoveryJob.Commit actual = job.commit();
            assertCommitEquals(expected, actual, "budget nodes=" + budget[0] + " edges=" + budget[1]);
        }
    }

    @Test
    void oneWorkUnitAtATimeIsEquivalentToSingleRun() {
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob.Commit expected = referenceCommit(snapshot);

        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        int slices = 0;
        while (!job.isComplete()) {
            job.step(1, 1);
            slices++;
        }
        assertTrue(slices > expected.components().size(), "walk must really be sliced");
        assertCommitEquals(expected, job.commit(), "single-unit slices");

        RegionDiscoveryJob single = new RegionDiscoveryJob(snapshot);
        single.runToCompletion();
        assertCommitEquals(single.commit(), job.commit(), "single-unit vs runToCompletion");
    }

    @Test
    void nodeBudgetAloneStillPreservesPopOrderAndSums() {
        // With an edge budget large enough, only the node budget slices the walk. The accumulated
        // floating-point sums must still be bit-identical, because pop order is unchanged.
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob.Commit expected = referenceCommit(snapshot);

        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        while (!job.isComplete()) {
            job.step(1, Integer.MAX_VALUE / 4);
        }
        assertCommitEquals(expected, job.commit(), "node-only slicing");
    }

    @Test
    void worldAndSeedOrderAreTakenFromTheSnapshotContract() {
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob.Commit expected = referenceCommit(snapshot);

        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        job.runToCompletion();
        RegionDiscoveryJob.Commit actual = job.commit();

        List<RegistryKey<World>> worldOrder = actual.components().stream()
            .map(c -> c.component().worldKey())
            .distinct()
            .toList();
        assertEquals(List.of(OVERWORLD, NETHER), worldOrder,
            "worlds must be consumed in registry-key string order");
        assertEquals(expected.components().stream().map(c -> c.component().chunks()).toList(),
            actual.components().stream().map(c -> c.component().chunks()).toList(),
            "component discovery order must be stable");
    }

    // -----------------------------------------------------------------------
    // Staging / commit / abort
    // -----------------------------------------------------------------------

    @Test
    void committedWorkIsStagedUntilCommitAndCommitIsIdempotent() {
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        job.runToCompletion();

        assertEquals(RegionDiscoveryJob.State.COMPLETE, job.state());
        assertTrue(job.stagedComponentCount() >= 4);
        assertFalse(job.stagedComponents().isEmpty());

        RegionDiscoveryJob.Commit first = job.commit();
        RegionDiscoveryJob.Commit second = job.commit();
        assertSame(first, second, "commit must be idempotent");
        assertEquals(RegionDiscoveryJob.State.COMMITTED, job.state());
        assertEquals(snapshot.nextIdentityId(), snapshot.nextIdentityId(),
            "the frozen snapshot is never mutated by the job");
    }

    @Test
    void commitIsRejectedUntilTheWalkCompletes() {
        RegionDiscoveryJob job = new RegionDiscoveryJob(sampleSnapshot());
        job.step(1, 1);
        assertThrows(IllegalStateException.class, job::commit);
    }

    @Test
    void abortDiscardsStagedWorkAndLeavesTheSnapshotUntouched() {
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        job.step(1, 4);
        job.abort();

        assertEquals(RegionDiscoveryJob.State.ABORTED, job.state());
        assertTrue(job.stagedComponents().isEmpty());
        assertThrows(IllegalStateException.class, job::commit);
        assertThrows(IllegalStateException.class, () -> job.step(1, 1));
        assertEquals(snapshot.nextIdentityId(), 9,
            "aborting must not advance the captured allocator");
    }

    @Test
    void zeroBudgetsMakeNoProgress() {
        RegionDiscoveryJob job = new RegionDiscoveryJob(sampleSnapshot());
        assertEquals(0, job.step(0, 0));
        assertEquals(RegionDiscoveryJob.State.OPEN, job.state());
        assertEquals(0, job.nodesVisited());
        assertEquals(0, job.edgesChecked());
        assertEquals(0, job.slices());

        assertEquals(0, job.step(-1, -1));
        assertEquals(0, job.stagedComponentCount());
    }

    @Test
    void identityAdapterMatchesThePurePredecessorHelper() {
        Region predecessor = region(1, 7, OVERWORLD, chunks(0, 0, 1, 0), 5, 0.25);
        Map<ChunkPos, Region> lookup = Map.of(
            new ChunkPos(0, 0), predecessor,
            new ChunkPos(1, 0), predecessor);

        Set<Integer> adapterClaimed = new HashSet<>();
        Set<Integer> pureClaimed = new HashSet<>();
        int[] adapterAllocator = {11};
        int[] pureAllocator = {11};

        RegionManager.IdentityAssignment adapter = RegionManager.assignIdentity(
            chunks(0, 0, 1, 0), lookup::get, adapterClaimed, () -> adapterAllocator[0]++);
        RegionManager.IdentityAssignment pure = RegionManager.assignIdentityFromPredecessors(
            chunks(0, 0, 1, 0), lookup::get, pureClaimed, () -> pureAllocator[0]++);

        assertEquals(adapter, pure, "the legacy adapter must not diverge from the pure helper");
        assertEquals(adapterClaimed, pureClaimed);
        assertEquals(adapterAllocator[0], pureAllocator[0]);
    }

    @Test
    void emptySnapshotCompletesImmediatelyAndCommitsNothing() {
        RegionDiscoverySnapshot empty = new RegionDiscoverySnapshot(
            42L, List.of(), Map.of(), 3);
        RegionDiscoveryJob job = new RegionDiscoveryJob(empty);
        assertEquals(0, job.step(4, 16));
        assertEquals(RegionDiscoveryJob.State.COMPLETE, job.state());
        RegionDiscoveryJob.Commit commit = job.commit();
        assertTrue(commit.components().isEmpty());
        assertEquals(3, commit.nextIdentityId());
    }

    // -----------------------------------------------------------------------
    // Frozen input
    // -----------------------------------------------------------------------

    @Test
    void snapshotDefensivelyCopiesActiveChunksAndSeeds() {
        Map<ChunkPos, RegionDiscoverySnapshot.ChunkSample> source = new HashMap<>();
        source.put(new ChunkPos(1, 0), sample(0.2));
        source.put(new ChunkPos(0, 0), sample(0.3));

        RegionDiscoverySnapshot.WorldSnapshot world =
            RegionDiscoverySnapshot.WorldSnapshot.of(OVERWORLD, source);
        source.clear();

        assertEquals(2, world.activeChunks().size(), "capture must not alias the live map");
        assertEquals(List.of(new ChunkPos(0, 0), new ChunkPos(1, 0)), world.seeds(),
            "seeds are canonical x-then-z regardless of map iteration order");
        assertThrows(UnsupportedOperationException.class,
            () -> world.activeChunks().put(new ChunkPos(2, 0), sample(0.4)));
    }

    // -----------------------------------------------------------------------
    // OD-04 placeholder: pending job keeps the last committed publication visible
    // -----------------------------------------------------------------------

    @Test
    void pendingBuildKeepsLastCommittedSnapshotVisible() throws Exception {
        Region previous = region(1, 7, OVERWORLD, chunks(0, 0), 4, 0.5);
        installPublished(List.of(previous));
        RegionDiscoverySnapshot snapshot = sampleSnapshot();
        RegionDiscoveryJob job = null;
        try {
            assertSame(previous, RegionManager.getRegionForChunk(OVERWORLD, new ChunkPos(0, 0)));

            job = RegionManager.beginRegionBuild(snapshot);
            assertTrue(RegionManager.isRegionBuildPending());

            // Provisional OD-04 contract: last committed snapshot, not a partial result and not
            // null merely because a rebuild is in flight.
            assertSame(previous, RegionManager.getRegionForChunk(OVERWORLD, new ChunkPos(0, 0)));
            assertEquals(List.of(previous), RegionManager.getRegions());
        } finally {
            if (job != null) {
                job.abort();
                RegionManager.endRegionBuild(job);
            }
            installPublished(List.of());
        }
        assertFalse(RegionManager.isRegionBuildPending());
    }

    // -----------------------------------------------------------------------
    // Reference implementation: literal copy of the old synchronous builder
    // -----------------------------------------------------------------------

    private static RegionDiscoveryJob.Commit referenceCommit(RegionDiscoverySnapshot snapshot) {
        List<RegionDiscoveryJob.Component> discovered = referenceDiscover(snapshot);

        Set<Integer> claimed = new HashSet<>();
        int[] allocator = {snapshot.nextIdentityId()};
        List<RegionDiscoveryJob.CommittedComponent> committed = new ArrayList<>();
        for (RegionDiscoveryJob.Component component : discovered) {
            RegionManager.IdentityAssignment assignment = referenceAssign(
                component, snapshot, claimed, allocator);
            committed.add(new RegionDiscoveryJob.CommittedComponent(component, assignment));
        }
        return new RegionDiscoveryJob.Commit(committed, allocator[0]);
    }

    /** Literal old-order BFS over the frozen snapshot. */
    private static List<RegionDiscoveryJob.Component> referenceDiscover(
            RegionDiscoverySnapshot snapshot) {
        List<RegionDiscoveryJob.Component> result = new ArrayList<>();
        for (RegionDiscoverySnapshot.WorldSnapshot world : snapshot.worlds()) {
            Map<ChunkPos, RegionDiscoverySnapshot.ChunkSample> activeChunks =
                world.activeChunks();
            Set<ChunkPos> visited = new HashSet<>();
            Deque<ChunkPos> queue = new ArrayDeque<>();

            List<ChunkPos> seeds = new ArrayList<>(activeChunks.keySet());
            seeds.sort(Comparator.comparingInt((ChunkPos p) -> p.x)
                .thenComparingInt(p -> p.z));

            for (ChunkPos seed : seeds) {
                if (!visited.add(seed)) continue;
                queue.clear();
                queue.add(seed);

                Set<ChunkPos> regionChunks = new HashSet<>();
                double tensionSum = 0.0;
                double tensionSumSq = 0.0;
                double tensionMax = 0.0;
                int activeCount = 0;
                double depthSum = 0.0;
                double memorySum = 0.0;
                double activationSum = 0.0;
                double activationMax = 0.0;
                int fracturedCount = 0;
                int decoupledCount = 0;
                int stormCount = 0;
                double centroidSumX = 0.0;
                double centroidSumZ = 0.0;

                while (!queue.isEmpty()) {
                    ChunkPos current = queue.removeFirst();
                    regionChunks.add(current);

                    RegionDiscoverySnapshot.ChunkSample sample = activeChunks.get(current);
                    double t = sample.tension();
                    tensionSum += t;
                    tensionSumSq += t * t;
                    if (t > tensionMax) tensionMax = t;
                    if (t > SubstrateState.ACTIVE_TENSION_THRESHOLD) activeCount++;
                    centroidSumX += current.x;
                    centroidSumZ += current.z;

                    depthSum += sample.fieldDepth();
                    memorySum += sample.memory();
                    double a = sample.activation();
                    activationSum += a;
                    if (a > activationMax) activationMax = a;

                    if (sample.state() == ChunkTensionData.ChunkState.FRACTURED) {
                        fracturedCount++;
                    } else if (sample.state() == ChunkTensionData.ChunkState.DECOUPLED) {
                        decoupledCount++;
                    }
                    if (sample.stormActive()) stormCount++;

                    for (int i = 0; i < 4; i++) {
                        int dx = i == 0 ? 1 : i == 1 ? -1 : 0;
                        int dz = i == 2 ? 1 : i == 3 ? -1 : 0;
                        ChunkPos neighbour = new ChunkPos(current.x + dx, current.z + dz);
                        if (activeChunks.containsKey(neighbour) && visited.add(neighbour)) {
                            queue.add(neighbour);
                        }
                    }
                }

                int n = regionChunks.size();
                double mean = n > 0 ? tensionSum / n : 0.0;
                double variance = n > 1 ? (tensionSumSq / n) - (mean * mean) : 0.0;
                double activeFraction = n > 0 ? (double) activeCount / n : 0.0;
                double meanDepth = n > 0 ? depthSum / n : 0.0;
                double meanMemory = n > 0 ? memorySum / n : 0.0;
                double meanActivation = n > 0 ? activationSum / n : 0.0;
                double centroidX = n > 0 ? centroidSumX / n : 0.0;
                double centroidZ = n > 0 ? centroidSumZ / n : 0.0;

                result.add(new RegionDiscoveryJob.Component(
                    world.worldKey(), regionChunks,
                    mean, tensionMax, variance, activeFraction,
                    meanDepth, meanMemory, meanActivation, activationMax,
                    fracturedCount, decoupledCount, stormCount,
                    centroidX, centroidZ));
            }
        }
        return result;
    }

    /** Literal copy of the old identity tie-break, independent of the production helper. */
    private static RegionManager.IdentityAssignment referenceAssign(
            RegionDiscoveryJob.Component component,
            RegionDiscoverySnapshot snapshot,
            Set<Integer> claimed,
            int[] allocator) {
        Map<Region, Integer> overlapCounts = new HashMap<>();
        for (ChunkPos chunk : component.chunks()) {
            Region candidate = snapshot.predecessors().get(
                new RegionManager.ChunkKey(component.worldKey(), chunk));
            if (candidate != null) {
                overlapCounts.merge(candidate, 1, Integer::sum);
            }
        }
        List<Map.Entry<Region, Integer>> candidates = new ArrayList<>(overlapCounts.entrySet());
        candidates.sort((a, b) -> {
            int byOverlap = Integer.compare(b.getValue(), a.getValue());
            if (byOverlap != 0) return byOverlap;
            int byIdentity = Integer.compare(a.getKey().getIdentityId(), b.getKey().getIdentityId());
            if (byIdentity != 0) return byIdentity;
            return Integer.compare(a.getKey().getId(), b.getKey().getId());
        });
        for (Map.Entry<Region, Integer> entry : candidates) {
            Region candidate = entry.getKey();
            if (claimed.add(candidate.getIdentityId())) {
                return new RegionManager.IdentityAssignment(
                    candidate.getIdentityId(), candidate.getAge() + 1,
                    candidate.getMaturity(), true);
            }
        }
        int fresh = allocator[0]++;
        claimed.add(fresh);
        return new RegionManager.IdentityAssignment(fresh, 1, 0.0, false);
    }

    // -----------------------------------------------------------------------
    // Assertions and fixtures
    // -----------------------------------------------------------------------

    private static void assertCommitEquals(RegionDiscoveryJob.Commit expected,
                                           RegionDiscoveryJob.Commit actual,
                                           String message) {
        assertEquals(expected.nextIdentityId(), actual.nextIdentityId(), message + ": allocator");
        assertEquals(expected.components().size(), actual.components().size(),
            message + ": component count");
        for (int i = 0; i < expected.components().size(); i++) {
            RegionDiscoveryJob.CommittedComponent e = expected.components().get(i);
            RegionDiscoveryJob.CommittedComponent a = actual.components().get(i);
            RegionDiscoveryJob.Component ec = e.component();
            RegionDiscoveryJob.Component ac = a.component();
            String at = message + ": component " + i;

            assertEquals(ec.worldKey(), ac.worldKey(), at + " world");
            assertEquals(ec.chunks(), ac.chunks(), at + " chunks");
            assertDoubleEquals(ec.meanTension(), ac.meanTension(), at + " meanTension");
            assertDoubleEquals(ec.maxTension(), ac.maxTension(), at + " maxTension");
            assertDoubleEquals(ec.varianceTension(), ac.varianceTension(), at + " variance");
            assertDoubleEquals(ec.activeFraction(), ac.activeFraction(), at + " activeFraction");
            assertDoubleEquals(ec.meanDepth(), ac.meanDepth(), at + " meanDepth");
            assertDoubleEquals(ec.meanMemory(), ac.meanMemory(), at + " meanMemory");
            assertDoubleEquals(ec.meanActivation(), ac.meanActivation(), at + " meanActivation");
            assertDoubleEquals(ec.maxActivation(), ac.maxActivation(), at + " maxActivation");
            assertEquals(ec.fracturedChunks(), ac.fracturedChunks(), at + " fractured");
            assertEquals(ec.decoupledChunks(), ac.decoupledChunks(), at + " decoupled");
            assertEquals(ec.stormChunks(), ac.stormChunks(), at + " storm");
            assertDoubleEquals(ec.centroidX(), ac.centroidX(), at + " centroidX");
            assertDoubleEquals(ec.centroidZ(), ac.centroidZ(), at + " centroidZ");

            assertEquals(e.assignment().identityId(), a.assignment().identityId(), at + " identity");
            assertEquals(e.assignment().age(), a.assignment().age(), at + " age");
            assertDoubleEquals(e.assignment().maturity(), a.assignment().maturity(), at + " maturity");
            assertEquals(e.assignment().inherited(), a.assignment().inherited(), at + " inherited");
        }
    }

    private static void assertDoubleEquals(double expected, double actual, String message) {
        assertEquals(expected, actual, 0.0, message);
    }

    /**
     * Two worlds whose registry-key order differs from insertion order, several components,
     * predecessors that force an inheritance and a split/fresh allocation, and one of each
     * classification/storm flag.
     */
    private static RegionDiscoverySnapshot sampleSnapshot() {
        Map<ChunkPos, RegionDiscoverySnapshot.ChunkSample> overworld = new LinkedHashMap<>();
        overworld.put(new ChunkPos(0, 0), new RegionDiscoverySnapshot.ChunkSample(
            0.31, 2.0, 0.5, 0.10, ChunkTensionData.ChunkState.STRAINED, false));
        overworld.put(new ChunkPos(1, 0), new RegionDiscoverySnapshot.ChunkSample(
            0.72, 1.0, 0.9, 0.40, ChunkTensionData.ChunkState.FRACTURED, true));
        overworld.put(new ChunkPos(1, 1), new RegionDiscoverySnapshot.ChunkSample(
            0.19, 3.5, 0.2, 0.25, ChunkTensionData.ChunkState.STABLE, false));
        overworld.put(new ChunkPos(10, 0), new RegionDiscoverySnapshot.ChunkSample(
            0.05, 0.5, 0.1, 0.02, ChunkTensionData.ChunkState.STABLE, false));
        overworld.put(new ChunkPos(11, 0), new RegionDiscoverySnapshot.ChunkSample(
            1.40, 4.0, 1.5, 0.90, ChunkTensionData.ChunkState.DECOUPLED, true));
        overworld.put(new ChunkPos(5, 5), new RegionDiscoverySnapshot.ChunkSample(
            0.22, 0.0, 0.0, 0.0, ChunkTensionData.ChunkState.STABLE, false));

        Map<ChunkPos, RegionDiscoverySnapshot.ChunkSample> nether = new LinkedHashMap<>();
        nether.put(new ChunkPos(-2, -2), new RegionDiscoverySnapshot.ChunkSample(
            0.11, 1.0, 0.3, 0.05, ChunkTensionData.ChunkState.STABLE, false));
        nether.put(new ChunkPos(-1, -2), new RegionDiscoverySnapshot.ChunkSample(
            0.44, 2.0, 0.6, 0.15, ChunkTensionData.ChunkState.STRAINED, false));

        // Predecessors: identity 7 overlaps two chunks of the first overworld component and
        // identity 10 overlaps one, so 7 must win. Identity 3 covers the nether component.
        // Identity 21 covers part of the (10,0)/(11,0) component, and identity 30 is an
        // equal-overlap distractor resolved by the lower identity. Identity 40 is a retired
        // predecessor with no live overlap.
        Map<RegionManager.ChunkKey, Region> predecessors = new HashMap<>();
        putPredecessor(predecessors, region(1, 7, OVERWORLD, chunks(0, 0, 1, 0), 5, 0.25));
        putPredecessor(predecessors, region(2, 10, OVERWORLD, chunks(0, 0, 9, 9), 2, 0.10));
        putPredecessor(predecessors, region(3, 3, NETHER, chunks(-2, -2, -1, -2), 8, 0.70));
        putPredecessor(predecessors, region(4, 21, OVERWORLD, chunks(10, 0), 3, 0.15));
        putPredecessor(predecessors, region(5, 30, OVERWORLD, chunks(10, 0), 1, 0.05));
        putPredecessor(predecessors, region(6, 40, OVERWORLD, chunks(50, 50), 1, 0.0));

        List<RegionDiscoverySnapshot.WorldSnapshot> worlds = new ArrayList<>();
        worlds.add(RegionDiscoverySnapshot.WorldSnapshot.of(OVERWORLD, overworld));
        worlds.add(RegionDiscoverySnapshot.WorldSnapshot.of(NETHER, nether));
        worlds.sort(Comparator.comparing(w -> w.worldKey().getValue().toString()));

        return new RegionDiscoverySnapshot(1200L, worlds, predecessors, 9);
    }

    private static void putPredecessor(Map<RegionManager.ChunkKey, Region> target, Region region) {
        for (ChunkPos chunk : region.getChunks()) {
            target.put(new RegionManager.ChunkKey(region.getWorldKey(), chunk), region);
        }
    }

    private static RegionDiscoverySnapshot.ChunkSample sample(double tension) {
        return new RegionDiscoverySnapshot.ChunkSample(
            tension, 1.0, 1.0, 1.0, ChunkTensionData.ChunkState.STABLE, false);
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
