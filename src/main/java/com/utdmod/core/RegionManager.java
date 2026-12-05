package com.utdmod.core;

import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEvent;
import com.utdmod.api.UTDEventProvider;
import com.utdmod.api.UTDEventType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.TensionThresholds;
import com.utdmod.ecology.RegionEcologyManager;
import net.minecraft.registry.RegistryKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.function.Function;
import java.util.function.IntSupplier;
import java.util.function.Predicate;

/**
 * Builds and exposes live region aggregates from substrate state.
 * Regions are connected components of chunks whose derived tension T(x) exceeds the active threshold.
 * All statistics are computed from substrate variables — no legacy tension map is consulted.
 */
public final class RegionManager {
    private record PublishedRegions(List<Region> regions, Map<ChunkKey, Region> byChunk) {}

    /** Legacy reflective harness seam; normal production reads use the published snapshot. */
    private static volatile List<Region> regions = List.of();
    private static volatile PublishedRegions publishedRegions =
        new PublishedRegions(List.of(), Map.of());
    /**
     * The region-discovery job currently in flight, or {@code null}.
     *
     * <p>Publication remains atomic: the published snapshot is replaced only after a job commits.
     * While this field is non-null, external queries keep reading the last committed snapshot
     * (OD-04 confirmed contract; see {@link #getRegionForChunk(RegistryKey, ChunkPos)}).
     */
    private static volatile RegionDiscoveryJob activeJob;
    private static final Map<ChunkKey, Region> previousRegionByChunk = new HashMap<>();
    private static final Map<Integer, Region> previousRegionsById = new HashMap<>();
    /**
     * Monotonic allocator for {@link Region#getIdentityId()}. Never reused, so a region
     * identity cannot silently migrate from a destroyed component to an unrelated one.
     * The ephemeral {@link Region#getId()} 1..N contract is intentionally untouched.
     */
    private static int nextIdentityId = 1;
    /** Cumulative count of distinct region identities created this server session. */
    private static int totalRegionsCreated = 0;

    /** Server whose persisted regional state has already been hydrated into the static maps. */
    private static MinecraftServer hydratedServer;
    /**
     * Identities that existed in the durable store when this server instance was hydrated.
     *
     * <p>Only these are eligible for dormant restoration. Identities created during the current
     * session follow normal live-region lifecycle (including disappearance and split/merge
     * retirement); restoring them on every refresh would resurrect identities that were
     * deliberately retired and would duplicate split components. Across a restart, however, the
     * hydrated set is exactly the persisted history that must survive substrate relaxation.
     */
    private static final Set<Integer> hydratedIdentities = new HashSet<>();
    /** Last tick a periodic persistence capture ran; {@code -1} means never. */
    private static long lastPersistTick = -1L;
    /** ~30 s at 20 TPS between routine captures; graceful shutdown forces one. */
    private static final long PERSIST_INTERVAL_TICKS = 600L;

    /**
     * Per-refresh (C1) bound on region-discovery work: at most this many distinct chunk nodes
     * and this many adjacency checks are examined in a single {@link #refresh}. The walk is
     * resumable, so an oversized graph finishes across successive refresh ticks instead of
     * blocking one tick. Work per refresh is therefore O(nodeBudget + edgeBudget), never O(N).
     *
     * <p>The values equal the internal slice the old synchronous builder already used
     * ({@code runToCompletion()} stepped 4096/16384), so the per-call bound is not new — it is
     * merely now enforced against the live published pipeline rather than hidden inside a loop.
     */
    private static final int DEFAULT_DISCOVERY_NODE_BUDGET = 4096;
    private static final int DEFAULT_DISCOVERY_EDGE_BUDGET = 16384;
    private static int discoveryNodeBudget = DEFAULT_DISCOVERY_NODE_BUDGET;
    private static int discoveryEdgeBudget = DEFAULT_DISCOVERY_EDGE_BUDGET;

    /** Distinct region identities created since process start (cover-sheet "regions formed"). */
    public static int getTotalRegionsCreated() {
        return totalRegionsCreated;
    }

    /** Allocator seam for {@link RegionPersistentState}; never allocates. */
    static int peekNextIdentityId() {
        return nextIdentityId;
    }

    /** True once a server instance's persisted state has been hydrated this process. */
    static boolean isHydrated() {
        return hydratedServer != null;
    }

    private RegionManager() {}

    static final class ChunkKey {
        private final RegistryKey<World> worldKey;
        private final ChunkPos chunkPos;

        ChunkKey(RegistryKey<World> worldKey, ChunkPos chunkPos) {
            this.worldKey = worldKey;
            this.chunkPos = chunkPos;
        }

        @Override
        public boolean equals(Object o) {
            if (this == o) return true;
            if (!(o instanceof ChunkKey)) return false;
            ChunkKey other = (ChunkKey) o;
            return worldKey.equals(other.worldKey) && chunkPos.equals(other.chunkPos);
        }

        @Override
        public int hashCode() {
            return Objects.hash(worldKey, chunkPos);
        }
    }

    public static List<Region> getRegions() {
        return currentPublishedRegions().regions();
    }

    public static Region getRegionForChunk(ServerWorld world, ChunkPos chunkPos) {
        if (world == null || chunkPos == null) return null;
        return getRegionForChunk(world.getRegistryKey(), chunkPos);
    }

    /**
     * OD-04 confirmed query contract.
     *
     * <p>A region build is staged and committed atomically. While a discovery job is pending,
     * this method returns the <em>last committed</em> chunk-to-region snapshot — never a partial
     * result and never {@code null} solely because a rebuild is in flight.
     *
     * <p>This is the confirmed OD-04 behaviour: expose the previous committed region snapshot
     * until the replacement is complete and published atomically. Region information may
     * temporarily lag behind actual substrate changes; that lag is explicitly accepted as
     * preferable to an internally inconsistent region graph.
     */
    static Region getRegionForChunk(RegistryKey<World> worldKey, ChunkPos chunkPos) {
        if (worldKey == null || chunkPos == null) return null;
        PublishedRegions snapshot = currentPublishedRegions();
        return lookupRegion(worldKey, chunkPos, snapshot.byChunk());
    }

    /** Keep old test/harness reflection that installs {@code regions} consistent with the index. */
    private static PublishedRegions currentPublishedRegions() {
        PublishedRegions snapshot = publishedRegions;
        if (regions == snapshot.regions()) return snapshot;
        synchronized (RegionManager.class) {
            snapshot = publishedRegions;
            if (regions != snapshot.regions()) {
                Map<ChunkKey, Region> index = new HashMap<>();
                for (Region region : regions) {
                    for (ChunkPos chunk : region.getChunks()) {
                        index.put(new ChunkKey(region.getWorldKey(), chunk), region);
                    }
                }
                List<Region> immutable = Collections.unmodifiableList(new ArrayList<>(regions));
                snapshot = new PublishedRegions(immutable, Collections.unmodifiableMap(index));
                regions = immutable;
                publishedRegions = snapshot;
            }
        }
        return snapshot;
    }

    private static synchronized void publishRegions(List<Region> next,
                                                   Map<ChunkKey, Region> byChunk) {
        List<Region> immutable = Collections.unmodifiableList(next);
        regions = immutable;
        publishedRegions = new PublishedRegions(immutable, Collections.unmodifiableMap(byChunk));
    }

    static Region lookupRegion(RegistryKey<World> worldKey, ChunkPos chunkPos,
                               Map<ChunkKey, Region> index) {
        if (worldKey == null || chunkPos == null || index == null) return null;
        return index.get(new ChunkKey(worldKey, chunkPos));
    }

    static Region findMergeTarget(Region previous, Map<ChunkKey, Region> nextByChunk) {
        if (previous == null || nextByChunk == null || previous.getChunks().isEmpty()) return null;
        Region target = null;
        for (ChunkPos chunk : previous.getChunks()) {
            Region owner = nextByChunk.get(new ChunkKey(previous.getWorldKey(), chunk));
            if (owner == null || (target != null && target != owner)) return null;
            target = owner;
        }
        return target;
    }

    /**
     * Result of matching one new region component against the previous refresh.
     *
     * @param identityId stable identity to assign
     * @param age        inherited age (predecessor age + 1) or 1 for a fresh identity
     * @param maturity   inherited maturity or 0 for a fresh identity
     * @param inherited  true when the identity came from a predecessor
     */
    record IdentityAssignment(int identityId, int age, double maturity, boolean inherited) {}

    /**
     * Deterministically assign an identity to one new region component.
     *
     * <p>Rules:
     * <ul>
     *   <li>Choose the predecessor with the strongest chunk overlap.</li>
     *   <li>Equal overlaps are broken by the lower predecessor {@code identityId}, then the
     *       lower ephemeral {@code id}. Both are unique among live regions, so the tie-break is
     *       total and independent of map iteration order.</li>
     *   <li>A predecessor identity may be claimed at most once per refresh. If the strongest
     *       predecessor is already claimed, the next strongest unclaimed predecessor is used;
     *       if none remains, the component receives a fresh identity.</li>
     *   <li>Fresh identities come from a monotonic allocator and are never reused.</li>
     * </ul>
     *
     * <p>The caller must invoke this once per component in a deterministic component order (see
     * {@link #refresh}); the production refresh sorts world and seed iteration so a split's
     * canonical component (lowest x, then z) inherits.
     *
     * <p>Package-private and pure so the identity lifecycle can be exhaustively tested without a
     * live Minecraft server.
     */
    static IdentityAssignment assignIdentity(
            Set<ChunkPos> regionChunks,
            Function<ChunkPos, Region> predecessorLookup,
            Set<Integer> claimedIdentities,
            IntSupplier allocator) {
        return assignIdentityFromPredecessors(
            regionChunks, predecessorLookup, claimedIdentities, allocator);
    }

    /**
     * Pure identity-resolution core shared by the synchronous adapter and
     * {@link RegionDiscoveryJob#commit()}.
     *
     * <p>The caller supplies components in deterministic discovery order and a claimed-identity
     * set that starts empty for the build. This method only reads predecessors and the allocator;
     * it never mutates global region state, so it is safe to run before an atomic commit.
     */
    static IdentityAssignment assignIdentityFromPredecessors(
            Set<ChunkPos> regionChunks,
            Function<ChunkPos, Region> predecessorLookup,
            Set<Integer> claimedIdentities,
            IntSupplier allocator) {
        Map<Region, Integer> overlapCounts = new HashMap<>();
        for (ChunkPos chunk : regionChunks) {
            Region candidate = predecessorLookup.apply(chunk);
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
            if (claimedIdentities.add(candidate.getIdentityId())) {
                return new IdentityAssignment(
                    candidate.getIdentityId(),
                    candidate.getAge() + 1,
                    candidate.getMaturity(),
                    true);
            }
        }

        int fresh = allocator.getAsInt();
        claimedIdentities.add(fresh);
        return new IdentityAssignment(fresh, 1, 0.0, false);
    }

    /**
     * Whether an identity present in `nextRegions` with no live predecessor is nevertheless a
     * continuation of persisted state rather than a newly created region (D5).
     *
     * <p>Both materialisation paths count: identities rehydrated by the dormant-restoration pass
     * ({@code restored}) and identities inherited from the durable store by ordinary threshold
     * discovery ({@code hydrated}). Identity ids are never reused, so a hydrated id can only ever
     * denote its own continuation. Package-private and pure so the lifecycle rule is testable
     * without a live server.
     */
    static boolean isRestoredContinuation(int identityId, Set<Integer> restored,
                                          Set<Integer> hydrated) {
        if (restored != null && restored.contains(identityId)) {
            return true;
        }
        return hydrated != null && hydrated.contains(identityId);
    }

    /**
     * Hydrate persisted identity/ecology state once per server instance.
     *
     * <p>The hydration source is {@link RegionPersistentState}, which stores stable identity,
     * age, maturity, membership and ecology history. Reconstructed predecessors are placed in
     * {@link #previousRegionByChunk} so the first refresh after a restart inherits identity and
     * age exactly as a same-session refresh would. Without this, every reload restarted every
     * region at age 1 (Phase 8 restart defect).
     */
    static void ensureHydrated(MinecraftServer server) {
        if (hydratedServer == server) return;
        hydratedServer = server;
        publishRegions(List.of(), Map.of());
        activeJob = null;
        previousRegionByChunk.clear();
        previousRegionsById.clear();
        nextIdentityId = 1;
        totalRegionsCreated = 0;
        lastPersistTick = -1L;
        hydratedIdentities.clear();
        RegionEcologyManager.resetTransientCaches();

        RegionPersistentState state = RegionPersistentState.getServerState(server);
        if (state == null) {
            // Reference/headless server adapter without durable regional storage: behave exactly
            // as the pre-persistence implementation (fresh in-memory identity per process).
            return;
        }
        nextIdentityId = state.getNextIdentityId();
        totalRegionsCreated = state.getTotalRegionsCreated();
        int syntheticId = 1;
        for (RegionPersistentState.RegionRecord record : state.getRecords()) {
            hydratedIdentities.add(record.getIdentityId());
            // Only identity, chunks, age and maturity matter for inheritance. Derived field
            // statistics are intentionally zero: the live substrate is the source of truth and
            // is re-derived on the first refresh.
            Region restored = new Region(
                syntheticId++, record.getIdentityId(), record.getWorldKey(), record.getChunks(),
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0,
                record.getAge(), 0L, record.getMaturity());
            previousRegionsById.put(restored.getId(), restored);
            for (ChunkPos chunk : record.getChunks()) {
                previousRegionByChunk.put(new ChunkKey(record.getWorldKey(), chunk), restored);
            }
            RegionEcologyManager.restoreFromPersistence(record);
        }
        // Restore chunk-local ecological units. Keyed by world + chunk, so they are place-based
        // and independent of the region identity restored above.
        for (RegionPersistentState.LocalUnitRecord unit : state.getLocalUnits()) {
            RegionEcologyManager.restoreLocalFromPersistence(
                unit.getWorldKey(), unit.getX(), unit.getZ(), unit.getState());
        }
    }

    /** Force a persistence capture now (used by SERVER_STOPPING). */
    public static void persistNow(MinecraftServer server) {
        if (server == null) return;
        RegionPersistentState.persist(server);
        lastPersistTick = -1L;
    }

    /**
     * Rebuild live regions for this tick, in bounded slices (C1).
     *
     * <p>The resumable {@link RegionDiscoveryJob} is advanced by at most
     * {@link #DEFAULT_DISCOVERY_NODE_BUDGET} nodes and {@link #DEFAULT_DISCOVERY_EDGE_BUDGET}
     * adjacency checks per call. The job is persisted in {@link #activeJob} between ticks, so an
     * oversized graph finishes across successive refresh ticks rather than blocking a single tick.
     *
     * <p><strong>OD-04 confirmed contract.</strong> Until the job commits, external region
     * queries keep returning the last atomically published snapshot; a partial graph is never
     * exposed. When the job completes, the {@code commit() -> applyCommittedRegions()} pipeline
     * runs in the same call, so publication stays atomic and lifecycle events fire exactly once,
     * in the same order as the old synchronous builder.
     *
     * <p>Determinism is preserved: the walk against the frozen snapshot is deterministic and the
     * budget only decides <em>when</em> the result is published, never <em>what</em> it is.
     */
    public static void refresh(MinecraftServer server, long tick) {
        ensureHydrated(server);

        RegionDiscoveryJob job = activeJob;
        if (job == null) {
            RegionDiscoverySnapshot snapshot = captureDiscoverySnapshot(server, tick);
            job = beginRegionBuild(snapshot);
        }

        int nodesBefore = job.nodesVisited();
        int edgesBefore = job.edgesChecked();
        job.step(discoveryNodeBudget, discoveryEdgeBudget);
        // A6: report measured discovery work units (nodes + edges touched this step).
        TickBudget.record(TickBudget.Subsystem.REGION_DISCOVERY,
            job.nodesVisited() - nodesBefore + job.edgesChecked() - edgesBefore);

        if (!job.isComplete()) {
            // Budget exhausted before the walk finished: retain the previous published snapshot
            // (OD-04) and resume on the next eligible refresh tick.
            return;
        }

        RegionDiscoveryJob.Commit committed;
        try {
            committed = job.commit();
        } finally {
            endRegionBuild(job);
        }

        applyCommittedRegions(server, tick, committed);
    }

    /**
     * Discard any in-flight region-discovery job without publishing it (C1).
     *
     * <p>Used on server shutdown and when a world set changes out from under a pending walk: the
     * partially-built graph is thrown away and the next {@link #refresh} starts a fresh job from a
     * new snapshot. A committed job has already published and is cleared, so this is a no-op then.
     */
    public static void abortPendingRegionBuild() {
        RegionDiscoveryJob job = activeJob;
        if (job == null) {
            return;
        }
        if (job.state() == RegionDiscoveryJob.State.OPEN) {
            job.abort();
        }
        endRegionBuild(job);
    }

    /** Test seam: shrink or shape the per-refresh discovery budget. */
    static void setDiscoveryBudgetForTesting(int nodeBudget, int edgeBudget) {
        discoveryNodeBudget = Math.max(1, nodeBudget);
        discoveryEdgeBudget = Math.max(1, edgeBudget);
    }

    /** Test seam: restore the production discovery budget. */
    static void resetDiscoveryBudget() {
        discoveryNodeBudget = DEFAULT_DISCOVERY_NODE_BUDGET;
        discoveryEdgeBudget = DEFAULT_DISCOVERY_EDGE_BUDGET;
    }

    /**
     * True while a region-discovery job has been started but not yet committed or aborted.
     *
     * <p>Observability for the provisional OD-04 contract: a pending job never changes what
     * {@link #getRegionForChunk(RegistryKey, ChunkPos)} returns until it commits.
     */
    public static boolean isRegionBuildPending() {
        return activeJob != null;
    }

    /** Start a job and mark the build pending. Package-private so tests can hold one open. */
    static synchronized RegionDiscoveryJob beginRegionBuild(RegionDiscoverySnapshot snapshot) {
        if (activeJob != null) {
            throw new IllegalStateException("a region discovery job is already pending");
        }
        RegionDiscoveryJob job = new RegionDiscoveryJob(snapshot);
        activeJob = job;
        return job;
    }

    static synchronized void endRegionBuild(RegionDiscoveryJob job) {
        if (activeJob == job) {
            activeJob = null;
        }
    }

    /**
     * Freeze every input the connectivity walk consumes: active chunks, their derived tension and
     * field samples, chunk classification/storm flags, world order, predecessor lookup and the
     * identity allocator. Values are captured once so the job never re-reads live state.
     */
    static RegionDiscoverySnapshot captureDiscoverySnapshot(MinecraftServer server, long tick) {
        List<ServerWorld> worlds = new ArrayList<>();
        for (ServerWorld world : server.getWorlds()) {
            worlds.add(world);
        }

        List<RegionDiscoverySnapshot.WorldSnapshot> frozenWorlds = new ArrayList<>();
        for (ServerWorld world : worlds) {
            ChunkTensionData chunkData = ChunkTensionData.getServerState(world);
            Map<ChunkPos, SubstrateState> substrateView = chunkData.getSubstrateStatesView();

            // Active-chunk map: T(x) > formation threshold, chunk loaded.
            // Uses CHUNK_REGION_FORMATION_THRESHOLD (0.02) rather than CHUNK_STRAINED_THRESHOLD
            // (0.35) so regions can form from any meaningful substrate activity (forestry,
            // movement, moderate mining). Region STATE is still classified by Region.getState()
            // which applies the full STRAINED/FRACTURED thresholds — lowering this entry
            // condition only makes regions form; it does not lower the ecology action bar.
            Map<ChunkPos, RegionDiscoverySnapshot.ChunkSample> activeChunks = new HashMap<>();
            for (Map.Entry<ChunkPos, SubstrateState> entry : substrateView.entrySet()) {
                ChunkPos pos = entry.getKey();
                if (!world.isChunkLoaded(pos.x, pos.z)) continue;
                double t = SubstrateObservationModel.computeLocalTension(entry.getValue());
                if (t > TensionThresholds.CHUNK_REGION_FORMATION_THRESHOLD) {
                    SubstrateState ss = entry.getValue();
                    activeChunks.put(pos, new RegionDiscoverySnapshot.ChunkSample(
                        t, ss.getFieldDepth(), ss.getMemory(), ss.getActivation(),
                        chunkData.getChunkState(pos), chunkData.isStormActive(pos)));
                }
            }
            if (activeChunks.isEmpty()) continue;
            frozenWorlds.add(
                RegionDiscoverySnapshot.WorldSnapshot.of(world.getRegistryKey(), activeChunks));
        }

        return new RegionDiscoverySnapshot(tick, frozenWorlds,
            new HashMap<>(previousRegionByChunk), nextIdentityId);
    }

    /**
     * Apply one committed discovery result, then run the synchronous restoration, lifecycle and
     * publication pipeline. Nothing in this method is staged: by the time it runs the job has
     * committed, so the previous published snapshot remains visible up to {@link #publishRegions}.
     */
    private static void applyCommittedRegions(MinecraftServer server, long tick,
                                              RegionDiscoveryJob.Commit committed) {
        List<Region> nextRegions = new ArrayList<>();
        Map<ChunkKey, Region> nextRegionByChunk = new HashMap<>();
        // One predecessor identity may be inherited by at most one new region per refresh.
        Set<Integer> claimedIdentities = new HashSet<>();
        int nextId = 1;

        for (RegionDiscoveryJob.CommittedComponent committedComponent : committed.components()) {
            RegionDiscoveryJob.Component component = committedComponent.component();
            IdentityAssignment assignment = committedComponent.assignment();
            if (!assignment.inherited()) {
                totalRegionsCreated++;
            }

            Region region = new Region(
                nextId++,
                assignment.identityId(),
                component.worldKey(),
                component.chunks(),
                component.meanTension(), component.maxTension(), component.varianceTension(),
                component.activeFraction(),
                component.meanDepth(), component.meanMemory(), component.meanActivation(),
                component.maxActivation(),
                component.fracturedChunks(), component.decoupledChunks(), component.stormChunks(),
                component.centroidX(), component.centroidZ(),
                assignment.age(), tick, assignment.maturity()
            );
            region.updateMaturity(tick);
            nextRegions.add(region);
            claimedIdentities.add(assignment.identityId());

            for (ChunkPos chunk : component.chunks()) {
                nextRegionByChunk.put(new ChunkKey(component.worldKey(), chunk), region);
            }
        }
        nextIdentityId = committed.nextIdentityId();

        // Dormant-region restoration (D5). Region discovery above only builds components from
        // chunks whose derived tension exceeds the formation threshold, so a persisted region
        // whose substrate has relaxed below that threshold silently disappears after a restart.
        // Restore such identities from the durable store so ecological continuity survives.
        List<ServerWorld> worlds = new ArrayList<>();
        for (ServerWorld world : server.getWorlds()) {
            worlds.add(world);
        }
        Set<Integer> restoredIdentities = new HashSet<>();
        nextId = restorePersistedRegions(
            server, worlds, tick, nextId, nextRegions, nextRegionByChunk, claimedIdentities,
            restoredIdentities);

        // Lifecycle events — keyed by stable identity, not the ephemeral 1..N id.
        // Using the ephemeral id would emit a spurious CREATED/DESTROYED pair on every
        // refresh whenever traversal order shifted the 1..N numbering.
        List<Region> previousRegions = new ArrayList<>(currentPublishedRegions().regions());
        Map<Integer, Region> previousByIdentity = new HashMap<>();
        for (Region prev : previousRegions) {
            previousByIdentity.put(prev.getIdentityId(), prev);
        }
        Map<Integer, Region> nextByIdentity = new HashMap<>();
        previousRegionsById.clear();
        for (Region region : nextRegions) {
            previousRegionsById.put(region.getId(), region);
            nextByIdentity.put(region.getIdentityId(), region);
        }

        // Publish the new region collection BEFORE any lifecycle notification. A listener that
        // queries the API inside its callback must observe the new state, not the previous one.
        previousRegionByChunk.clear();
        previousRegionByChunk.putAll(nextRegionByChunk);
        publishRegions(nextRegions, nextRegionByChunk);

        // Claim-time replay: deliver every durable packet whose chunk now belongs to a published
        // region, through the regional consumer. Packets for chunks still without a region stay
        // pending; they are never dropped merely because the chunk was unloaded or unclaimed.
        RegionEcologyManager.replayPending(server);

        for (Region prev : previousRegions) {
            if (nextByIdentity.containsKey(prev.getIdentityId())) continue;
            Region mergedInto = findMergeTarget(prev, nextRegionByChunk);
            if (mergedInto != null) {
                com.utdmod.diag.DiagnosticLogs.regionMerged(prev.getIdentityId(), mergedInto.getIdentityId());
                dispatchRegionLifecycle(new UTDEnvironmentApi.RegionChange(
                        UTDEnvironmentApi.RegionChangeType.MERGED,
                        prev.getIdentityId(), prev.getWorldKey().getValue().toString(),
                        prev.getState().name(), mergedInto.getState().name(), prev.getAge(),
                        prev.getChunkCount(), mergedInto.getIdentityId()), tick);
            } else {
                com.utdmod.diag.DiagnosticLogs.regionDestroyed(prev.getIdentityId(), prev.getChunkCount());
                dispatchRegionLifecycle(new UTDEnvironmentApi.RegionChange(
                        UTDEnvironmentApi.RegionChangeType.DESTROYED,
                        prev.getIdentityId(), prev.getWorldKey().getValue().toString(),
                        prev.getState().name(), "NONE", prev.getAge(),
                        prev.getChunkCount(), 0), tick);
            }
        }

        for (Region region : nextRegions) {
            Region prev = previousByIdentity.get(region.getIdentityId());
            if (prev == null) {
                if (isRestoredContinuation(region.getIdentityId(), restoredIdentities,
                        hydratedIdentities)) {
                    // An identity that already existed in the durable store is a continuation,
                    // not a new region — whether it was materialised by dormant restoration or
                    // by ordinary threshold discovery. Emitting CREATED here would report a
                    // fresh region for the same persisted identity on every restart.
                    continue;
                }
                com.utdmod.diag.DiagnosticLogs.regionCreated(region.getIdentityId(), region.getChunkCount(), region.getState().name());
                dispatchRegionLifecycle(new UTDEnvironmentApi.RegionChange(
                        UTDEnvironmentApi.RegionChangeType.CREATED,
                        region.getIdentityId(), region.getWorldKey().getValue().toString(),
                        "NONE", region.getState().name(), region.getAge(),
                        region.getChunkCount(), 0), tick);
            } else if (!prev.getState().equals(region.getState())) {
                com.utdmod.diag.DiagnosticLogs.regionStateChanged(region.getIdentityId(), prev.getState().name(), region.getState().name());
                dispatchRegionLifecycle(new UTDEnvironmentApi.RegionChange(
                        UTDEnvironmentApi.RegionChangeType.STATE_CHANGED,
                        region.getIdentityId(), region.getWorldKey().getValue().toString(),
                        prev.getState().name(), region.getState().name(), region.getAge(),
                        region.getChunkCount(), 0), tick);
            }
        }

        // Routine durability capture. Throttled: rebuilding NBT every refresh (1 Hz) would be
        // needless churn; 30 s bounds the loss window while a graceful stop captures the exact
        // final state in SERVER_STOPPING.
        if (lastPersistTick < 0 || tick - lastPersistTick >= PERSIST_INTERVAL_TICKS) {
            RegionPersistentState.persist(server);
            lastPersistTick = tick;
        }
    }

    /**
     * Deliver one committed region-lifecycle transition to both the legacy
     * {@link UTDEnvironmentApi.RegionChangeListener} API (compatibility, unchanged) and the unified
     * {@link UTDEventProvider} ({@code REGION_CREATED} / {@code REGION_DESTROYED} /
     * {@code REGION_MERGED} / {@code REGION_STATE_CHANGED}).
     *
     * <p>Called only after the new region collection has been published (see
     * {@link #applyCommittedRegions}), so a listener that queries the API inside its callback
     * observes the committed state. A faulty listener in either API is silenced independently.
     */
    private static void dispatchRegionLifecycle(UTDEnvironmentApi.RegionChange change, long tick) {
        UTDEnvironmentApi.notifyRegionChange(change);
        UTDEventType type = switch (change.type()) {
            case CREATED -> UTDEventType.REGION_CREATED;
            case DESTROYED -> UTDEventType.REGION_DESTROYED;
            case MERGED -> UTDEventType.REGION_MERGED;
            case STATE_CHANGED -> UTDEventType.REGION_STATE_CHANGED;
        };
        UTDEventProvider.emit(UTDEvent.regionEvent(
            type,
            change.world(),
            tick,
            change.identityId(),
            change.previousState(),
            change.newState(),
            change.age(),
            change.chunkCount(),
            change.mergedIntoIdentity()));
    }

    /**
     * Chunks of a persisted record that are eligible for restoration: loaded in this process and
     * not already owned by an active or previously restored region.
     *
     * <p>Pure membership decision (no world access), so the no-duplicate/no-overlap rule is
     * unit-testable. Unloaded chunks are excluded rather than materialised, and owned chunks are
     * excluded rather than fought over.
     */
    static Set<ChunkPos> restorableChunks(Set<ChunkPos> recordChunks,
                                          Predicate<ChunkPos> loaded,
                                          Predicate<ChunkPos> owned) {
        Set<ChunkPos> free = new HashSet<>();
        if (recordChunks == null || loaded == null || owned == null) {
            return free;
        }
        for (ChunkPos chunk : recordChunks) {
            if (chunk != null && loaded.test(chunk) && !owned.test(chunk)) {
                free.add(chunk);
            }
        }
        return free;
    }

    /**
     * Restore persisted region identities that active-component discovery did not reproduce.
     *
     * <p>Runs deterministically in identity order over the records that existed when this server
     * instance was hydrated, after the per-world active pass. For each record whose world is
     * loaded:
     * <ul>
     *   <li>only loaded, currently unowned member chunks are restored, so an identity never
     *       duplicates an active region or overlaps another live region;</li>
     *   <li>if the identity is already live, the free members are merged into that region instead
     *       of creating a second region with the same identity;</li>
     *   <li>otherwise a region is rebuilt from the free members, preserving identity, age and
     *       maturity. Derived statistics use only substrate samples that are actually present —
     *       absent chunks are excluded from means, never counted as zero;</li>
     *   <li>only identities that were live at the last durable capture are eligible; a record
     *       retired by a later merge/split is retained but never resurrected;</li>
     *   <li>{@code totalRegionsCreated} is not incremented: this is continuity, not creation.</li>
     * </ul>
     *
     * @return the next ephemeral region id
     */
    private static int restorePersistedRegions(MinecraftServer server, List<ServerWorld> worlds,
                                               long tick, int nextId,
                                               List<Region> nextRegions,
                                               Map<ChunkKey, Region> nextRegionByChunk,
                                               Set<Integer> claimedIdentities,
                                               Set<Integer> restoredIdentities) {
        RegionPersistentState state = RegionPersistentState.getServerState(server);
        if (state == null) {
            return nextId;
        }
        // Resolve worlds from the already-enumerated list rather than server.getWorld(key):
        // reference/headless server adapters can supply getWorlds() without the internal worlds
        // map that getWorld() dereferences.
        Map<RegistryKey<World>, ServerWorld> loadedWorlds = new HashMap<>();
        for (ServerWorld candidate : worlds) {
            if (candidate != null) {
                loadedWorlds.put(candidate.getRegistryKey(), candidate);
            }
        }
        for (RegionPersistentState.RegionRecord record : state.getRecords()) {
            if (!hydratedIdentities.contains(record.getIdentityId())) {
                // Created during this session: normal lifecycle applies. Restoring it here would
                // resurrect an identity that disappeared or was retired by a split/merge.
                continue;
            }
            if (!record.isLive()) {
                // The last capture did not see this identity live. That is a retired identity
                // (merged/split away), not a dormant region lost by the discovery defect.
                // Retention rules remain authoritative and it is not resurrected.
                continue;
            }
            RegistryKey<World> worldKey = record.getWorldKey();
            ServerWorld world = loadedWorlds.get(worldKey);
            if (world == null) {
                continue; // world not loaded in this process: nothing to restore into
            }

            Set<ChunkPos> free = restorableChunks(
                record.getChunks(),
                chunk -> world.isChunkLoaded(chunk.x, chunk.z),
                chunk -> nextRegionByChunk.containsKey(new ChunkKey(worldKey, chunk)));
            if (free.isEmpty()) {
                continue;
            }

            Region live = null;
            for (Region candidate : nextRegions) {
                if (candidate.getIdentityId() == record.getIdentityId()) {
                    live = candidate;
                    break;
                }
            }
            if (live != null) {
                // Identity already live: absorb the loaded dormant members, never duplicate it.
                int index = nextRegions.indexOf(live);
                Region extended = live.withAdditionalChunks(free);
                if (extended != live) {
                    nextRegions.set(index, extended);
                    for (ChunkPos chunk : free) {
                        nextRegionByChunk.put(new ChunkKey(worldKey, chunk), extended);
                    }
                }
                claimedIdentities.add(record.getIdentityId());
                continue;
            }
            if (claimedIdentities.contains(record.getIdentityId())) {
                // Claimed by an active component that this pass cannot locate: do not duplicate.
                continue;
            }

            ChunkTensionData data = ChunkTensionData.getServerState(world);
            Map<ChunkPos, SubstrateState> substrateView =
                data == null ? Map.of() : data.getSubstrateStatesView();

            double tensionSum = 0.0;
            double tensionSumSq = 0.0;
            double tensionMax = 0.0;
            int tensionSamples = 0;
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

            List<ChunkPos> ordered = new ArrayList<>(free);
            ordered.sort(Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z));
            for (ChunkPos pos : ordered) {
                centroidSumX += pos.x;
                centroidSumZ += pos.z;

                SubstrateState ss = substrateView.get(pos);
                if (ss != null) {
                    double t = SubstrateObservationModel.computeLocalTension(ss);
                    tensionSum += t;
                    tensionSumSq += t * t;
                    if (t > tensionMax) tensionMax = t;
                    if (t > SubstrateState.ACTIVE_TENSION_THRESHOLD) activeCount++;
                    depthSum += ss.getFieldDepth();
                    memorySum += ss.getMemory();
                    double a = ss.getActivation();
                    activationSum += a;
                    if (a > activationMax) activationMax = a;
                    tensionSamples++;
                }
                if (data != null) {
                    ChunkTensionData.ChunkState chunkState = data.getChunkState(pos);
                    if (chunkState == ChunkTensionData.ChunkState.FRACTURED) fracturedCount++;
                    else if (chunkState == ChunkTensionData.ChunkState.DECOUPLED) decoupledCount++;
                    if (data.isStormActive(pos)) stormCount++;
                }
            }

            int n = free.size();
            double mean = tensionSamples > 0 ? tensionSum / tensionSamples : 0.0;
            double variance = tensionSamples > 1 ? (tensionSumSq / tensionSamples) - (mean * mean) : 0.0;
            double activeFraction = tensionSamples > 0 ? (double) activeCount / tensionSamples : 0.0;
            double meanDepth = tensionSamples > 0 ? depthSum / tensionSamples : 0.0;
            double meanMemory = tensionSamples > 0 ? memorySum / tensionSamples : 0.0;
            double meanActivation = tensionSamples > 0 ? activationSum / tensionSamples : 0.0;
            double centroidX = n > 0 ? centroidSumX / n : 0.0;
            double centroidZ = n > 0 ? centroidSumZ / n : 0.0;

            Region restored = new Region(
                nextId++,
                record.getIdentityId(),
                worldKey,
                free,
                mean, tensionMax, variance, activeFraction,
                meanDepth, meanMemory, meanActivation, activationMax,
                fracturedCount, decoupledCount, stormCount,
                centroidX, centroidZ,
                record.getAge(), tick, record.getMaturity()
            );
            // Deliberately no updateMaturity(): restoration must preserve persisted age/maturity
            // instead of re-aging the identity on every server start.
            nextRegions.add(restored);
            restoredIdentities.add(record.getIdentityId());
            claimedIdentities.add(record.getIdentityId());
            for (ChunkPos chunk : free) {
                nextRegionByChunk.put(new ChunkKey(worldKey, chunk), restored);
            }
        }
        return nextId;
    }
}
