package com.utdmod.reference.region;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.TensionThresholds;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Predicate;

/**
 * Independent reproduction of {@code RegionManager.refresh} aggregation semantics.
 *
 * <p>The substrate state, local-tension observation model, chunk-state map and thresholds are
 * the production objects. This class re-implements only the connected-component walk, aggregate
 * arithmetic, inheritance and state classification, so it can be compared cell-for-cell with
 * the production {@code RegionManager} through the headless region oracle.
 *
 * <p>Region identifiers are allocated per refresh (1..N in traversal order). They are not
 * persistent identities. Continuity is carried by best chunk overlap with the previous refresh,
 * exactly as in production.
 */
public final class ReferenceRegionModel {
    private static final int[] DX = {1, -1, 0, 0};
    private static final int[] DZ = {0, 0, 1, -1};

    /** Copied from production {@code Region.MATURITY_ALPHA} (private constant). */
    public static final double MATURITY_ALPHA = 0.005;
    /** Copied from production {@code Region.FRACTURED_DENSITY_BONUS}. */
    public static final double FRACTURED_DENSITY_BONUS = 0.10;
    /** Copied from production {@code Region.STORM_DENSITY_BONUS}. */
    public static final double STORM_DENSITY_BONUS = 0.14;

    private static final Comparator<ChunkPos> ORDER =
        Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z);

    private ReferenceRegionModel() {}

    /** Read-only world view needed by the region aggregation. */
    public static final class WorldView {
        public final Map<ChunkPos, SubstrateState> states;
        public final Predicate<ChunkPos> loaded;
        public final Map<ChunkPos, ChunkTensionData.ChunkState> chunkStates;
        public final Set<ChunkPos> stormChunks;

        public WorldView(Map<ChunkPos, SubstrateState> states,
                         Predicate<ChunkPos> loaded,
                         Map<ChunkPos, ChunkTensionData.ChunkState> chunkStates,
                         Set<ChunkPos> stormChunks) {
            this.states = states;
            this.loaded = loaded;
            this.chunkStates = chunkStates;
            this.stormChunks = stormChunks;
        }
    }

    /** Immutable region aggregate. */
    public static final class RegionView {
        public final int id;
        /**
         * Stable cross-refresh identity. Production assigns this in {@code RegionManager};
         * the reference model reproduces the same claimed-once inheritance so split siblings
         * do not alias one predecessor.
         */
        public final int identityId;
        public final List<ChunkPos> chunks;
        public final int chunkCount;
        public final double meanTension;
        public final double maxTension;
        public final double varianceTension;
        public final double activeFraction;
        public final double meanDepth;
        public final double meanMemory;
        public final double meanActivation;
        public final double maxActivation;
        public final int fracturedChunks;
        public final int decoupledChunks;
        public final int stormChunks;
        public final double centroidX;
        public final double centroidZ;
        public final int age;
        public final long lastUpdatedTick;
        public final double maturity;
        public final double potential;
        public final String state;

        RegionView(int id, int identityId, Set<ChunkPos> chunks,
                   double meanTension, double maxTension, double varianceTension,
                   double activeFraction, double meanDepth, double meanMemory,
                   double meanActivation, double maxActivation,
                   int fracturedChunks, int decoupledChunks, int stormChunks,
                   double centroidX, double centroidZ,
                   int age, long lastUpdatedTick, double maturity, double potential,
                   String state) {
            List<ChunkPos> sorted = new ArrayList<>(chunks);
            sorted.sort(ORDER);
            this.chunks = Collections.unmodifiableList(sorted);
            this.chunkCount = sorted.size();
            this.id = id;
            this.identityId = identityId;
            this.meanTension = meanTension;
            this.maxTension = maxTension;
            this.varianceTension = varianceTension;
            this.activeFraction = activeFraction;
            this.meanDepth = meanDepth;
            this.meanMemory = meanMemory;
            this.meanActivation = meanActivation;
            this.maxActivation = maxActivation;
            this.fracturedChunks = fracturedChunks;
            this.decoupledChunks = decoupledChunks;
            this.stormChunks = stormChunks;
            this.centroidX = centroidX;
            this.centroidZ = centroidZ;
            this.age = age;
            this.lastUpdatedTick = lastUpdatedTick;
            this.maturity = maturity;
            this.potential = potential;
            this.state = state;
        }

        /** Canonical chunk-set key, independent of region id and traversal order. */
        public String key() {
            StringBuilder sb = new StringBuilder();
            for (ChunkPos pos : chunks) {
                sb.append(pos.x).append(',').append(pos.z).append(';');
            }
            return sb.toString();
        }

        public Set<ChunkPos> chunkSet() {
            return new LinkedHashSet<>(chunks);
        }

        @Override
        public String toString() {
            return "RegionView{id=" + id + ", chunks=" + chunks + ", age=" + age
                + ", maturity=" + maturity + ", state=" + state + '}';
        }
    }

    /**
     * One refresh. {@code previous} is the region list from the preceding refresh (possibly
     * empty). Returns regions in traversal order with identifiers restarting at 1.
     */
    public static List<RegionView> refresh(WorldView world, List<RegionView> previous, long tick) {
        Map<ChunkPos, RegionView> previousByChunk = new HashMap<>();
        for (RegionView region : previous) {
            for (ChunkPos pos : region.chunks) {
                previousByChunk.put(pos, region);
            }
        }

        Map<ChunkPos, Double> activeChunks = new HashMap<>();
        for (Map.Entry<ChunkPos, SubstrateState> entry : world.states.entrySet()) {
            ChunkPos pos = entry.getKey();
            if (!world.loaded.test(pos)) {
                continue;
            }
            double t = SubstrateObservationModel.computeLocalTension(entry.getValue());
            if (t > TensionThresholds.CHUNK_REGION_FORMATION_THRESHOLD) {
                activeChunks.put(pos, t);
            }
        }
        if (activeChunks.isEmpty()) {
            return List.of();
        }

        List<RegionView> regions = new ArrayList<>();
        Set<ChunkPos> visited = new HashSet<>();
        Deque<ChunkPos> queue = new ArrayDeque<>();
        Set<Integer> claimedIdentities = new HashSet<>();
        int nextId = 1;
        int nextIdentity = previous.stream().mapToInt(r -> r.identityId).max().orElse(0) + 1;

        // Production discovers components from sorted seeds. Without this, the sibling that
        // inherits a split predecessor would depend on HashMap iteration order.
        List<ChunkPos> seeds = new ArrayList<>(activeChunks.keySet());
        seeds.sort(ORDER);
        for (ChunkPos seed : seeds) {
            if (!visited.add(seed)) {
                continue;
            }
            queue.clear();
            queue.add(seed);

            Set<ChunkPos> regionChunks = new LinkedHashSet<>();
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

                double t = activeChunks.get(current);
                tensionSum += t;
                tensionSumSq += t * t;
                if (t > tensionMax) tensionMax = t;
                if (t > SubstrateState.ACTIVE_TENSION_THRESHOLD) activeCount++;
                centroidSumX += current.x;
                centroidSumZ += current.z;

                SubstrateState ss = world.states.get(current);
                if (ss != null) {
                    depthSum += ss.getFieldDepth();
                    memorySum += ss.getMemory();
                    double a = ss.getActivation();
                    activationSum += a;
                    if (a > activationMax) activationMax = a;
                }

                ChunkTensionData.ChunkState state = world.chunkStates.getOrDefault(
                    current, ChunkTensionData.ChunkState.STABLE);
                if (state == ChunkTensionData.ChunkState.FRACTURED) fracturedCount++;
                else if (state == ChunkTensionData.ChunkState.DECOUPLED) decoupledCount++;
                if (world.stormChunks.contains(current)) stormCount++;

                for (int i = 0; i < DX.length; i++) {
                    ChunkPos neighbor = new ChunkPos(current.x + DX[i], current.z + DZ[i]);
                    if (activeChunks.containsKey(neighbor) && visited.add(neighbor)) {
                        queue.add(neighbor);
                    }
                }
            }

            int n = regionChunks.size();
            double mean = tensionSum / n;
            double variance = n > 1 ? (tensionSumSq / n) - (mean * mean) : 0.0;
            double activeFraction = (double) activeCount / n;
            double meanDepth = depthSum / n;
            double meanMemory = memorySum / n;
            double meanActivation = activationSum / n;
            double centroidX = centroidSumX / n;
            double centroidZ = centroidSumZ / n;

            Map<RegionView, Integer> overlapCounts = new HashMap<>();
            for (ChunkPos chunk : regionChunks) {
                RegionView candidate = previousByChunk.get(chunk);
                if (candidate != null) {
                    overlapCounts.merge(candidate, 1, Integer::sum);
                }
            }
            List<Map.Entry<RegionView, Integer>> candidates = new ArrayList<>(overlapCounts.entrySet());
            candidates.sort((a, b) -> {
                int byOverlap = Integer.compare(b.getValue(), a.getValue());
                if (byOverlap != 0) return byOverlap;
                int byIdentity = Integer.compare(a.getKey().identityId, b.getKey().identityId);
                if (byIdentity != 0) return byIdentity;
                return Integer.compare(a.getKey().id, b.getKey().id);
            });

            RegionView best = null;
            for (Map.Entry<RegionView, Integer> candidate : candidates) {
                if (claimedIdentities.add(candidate.getKey().identityId)) {
                    best = candidate.getKey();
                    break;
                }
            }

            int age = 1;
            double inheritedMaturity = 0.0;
            int identityId;
            if (best != null) {
                age = best.age + 1;
                inheritedMaturity = best.maturity;
                identityId = best.identityId;
            } else {
                identityId = nextIdentity++;
                claimedIdentities.add(identityId);
            }

            double sizeScale = Math.sqrt(Math.max(1, n));
            double fracturedDensity = fracturedCount / (double) n;
            double stormDensity = stormCount / (double) n;
            double potential = mean * sizeScale
                * (1.0 + FRACTURED_DENSITY_BONUS * fracturedDensity
                    + STORM_DENSITY_BONUS * stormDensity);
            double maturity = Math.max(0.0, inheritedMaturity);
            maturity += MATURITY_ALPHA * (potential - maturity);

            String state = classify(mean, n, fracturedCount, maturity, age);
            regions.add(new RegionView(nextId++, identityId, regionChunks,
                mean, tensionMax, variance, activeFraction,
                meanDepth, meanMemory, meanActivation, activationMax,
                fracturedCount, decoupledCount, stormCount,
                centroidX, centroidZ, age, tick, maturity, potential, state));
        }
        return List.copyOf(regions);
    }

    /** Exact reproduction of {@code Region.getState()} ordering and thresholds. */
    public static String classify(double meanTension, int chunkCount, int fracturedChunks,
                                  double maturity, int age) {
        if (maturity > 2.25 && age > 3200) {
            return "ANCIENT";
        }
        if (meanTension >= TensionThresholds.CHUNK_FRACTURED_THRESHOLD && chunkCount >= 6
            && fracturedChunks >= Math.max(1, chunkCount / 8)) {
            return "FRACTURED";
        }
        if (meanTension >= TensionThresholds.CHUNK_STRAINED_THRESHOLD
            || maturity > 0.5 || age > 900) {
            return "STRAINED";
        }
        if (meanTension >= 0.35 || maturity > 0.35) {
            return "GROWING";
        }
        return "DORMANT";
    }

    public static List<ChunkPos> sortedChunks(Set<ChunkPos> chunks) {
        List<ChunkPos> sorted = new ArrayList<>(chunks);
        sorted.sort(ORDER);
        return sorted;
    }
}
