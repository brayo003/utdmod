package com.utdmod.core;

import net.minecraft.registry.RegistryKey;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Resumable connected-component discovery for one {@link RegionDiscoverySnapshot} (Phase A3).
 *
 * <p>The old synchronous builder walked every active chunk in one call, accumulating component
 * statistics as it popped nodes from a FIFO queue. This job performs the same walk against a
 * frozen snapshot, but in bounded slices: {@link #step(int, int)} consumes at most a node budget
 * and an edge budget, then returns. State is retained between slices, so a later slice resumes at
 * the exact node/neighbour where the previous one stopped.
 *
 * <p><strong>Ordering is part of the contract.</strong> The old builder's sums are floating-point
 * and therefore order-dependent, and its identity allocation depends on component order. The job
 * preserves every ordering decision:
 * <ul>
 *   <li>worlds are consumed in snapshot order (registry-key string);</li>
 *   <li>seeds are consumed in canonical x-then-z order;</li>
 *   <li>the queue is FIFO ({@link ArrayDeque#removeFirst});</li>
 *   <li>neighbours are examined {@code +x, -x, +z, -z};</li>
 *   <li>components are staged in discovery order and committed in that same order.</li>
 * </ul>
 *
 * <p><strong>Atomicity.</strong> No identity is allocated and no staged component becomes visible
 * until {@link #commit()}. Aborting discards staged work and leaves the allocator untouched. A
 * job that is not fully stepped cannot commit.
 *
 * <p><strong>OD-04 confirmed contract.</strong> While a job is pending, external region queries
 * keep returning the last atomically committed publication. This class deliberately has no access
 * to the published snapshot; the owning {@link RegionManager} keeps the previous snapshot in
 * place until atomic commit, per the confirmed OD-04 decision.
 *
 * <p><strong>Threading:</strong> server thread only. A job is single-writer.
 */
public final class RegionDiscoveryJob {

    /** Lifecycle of the job. */
    public enum State {
        /** Accepting {@link #step} calls. */
        OPEN,
        /** Every world has been walked; may commit. */
        COMPLETE,
        /** Identities resolved and staged components published through {@link #commit()}; terminal. */
        COMMITTED,
        /** Discarded before commit; terminal. */
        ABORTED
    }

    /**
     * One discovered connected component with its derived statistics.
     *
     * <p>Field names and accumulation rules mirror the old synchronous builder exactly. Chunks are
     * an unmodifiable copy; no live state is retained.
     */
    public record Component(
        RegistryKey<World> worldKey,
        Set<ChunkPos> chunks,
        double meanTension,
        double maxTension,
        double varianceTension,
        double activeFraction,
        double meanDepth,
        double meanMemory,
        double meanActivation,
        double maxActivation,
        int fracturedChunks,
        int decoupledChunks,
        int stormChunks,
        double centroidX,
        double centroidZ) {

        public Component {
            Objects.requireNonNull(worldKey, "worldKey");
            chunks = Collections.unmodifiableSet(new HashSet<>(chunks));
        }

        public int chunkCount() {
            return chunks.size();
        }
    }

    /** A component plus the identity/age/maturity it inherits at commit. */
    public record CommittedComponent(Component component,
                                     RegionManager.IdentityAssignment assignment) {}

    /**
     * Immutable commit outcome.
     *
     * @param components      committed components in discovery order
     * @param nextIdentityId  allocator value after every fresh allocation
     */
    public record Commit(List<CommittedComponent> components, int nextIdentityId) {
        public Commit {
            components = List.copyOf(components);
        }
    }

    private static final int[] DX = {1, -1, 0, 0};
    private static final int[] DZ = {0, 0, 1, -1};

    private final RegionDiscoverySnapshot snapshot;

    private int worldIndex;
    private RegionDiscoverySnapshot.WorldSnapshot currentWorld;
    private int seedIndex;
    private final Set<ChunkPos> visited = new HashSet<>();
    private final Deque<ChunkPos> queue = new ArrayDeque<>();
    private int neighbourIndex;
    private boolean nodeStarted;

    private Set<ChunkPos> regionChunks;
    private double tensionSum;
    private double tensionSumSq;
    private double tensionMax;
    private int activeCount;
    private double depthSum;
    private double memorySum;
    private double activationSum;
    private double activationMax;
    private int fracturedCount;
    private int decoupledCount;
    private int stormCount;
    private double centroidSumX;
    private double centroidSumZ;

    private final List<Component> staged = new ArrayList<>();
    private State state = State.OPEN;
    private Commit committed;
    private int nodesVisited;
    private int edgesChecked;
    private int slices;

    public RegionDiscoveryJob(RegionDiscoverySnapshot snapshot) {
        this.snapshot = Objects.requireNonNull(snapshot, "snapshot");
    }

    // ---- Slicing ----

    /**
     * Advance the walk by at most {@code nodeBudget} distinct nodes and {@code edgeBudget}
     * adjacency checks.
     *
     * <p>The step pauses only at deterministic boundaries: before starting a node, or before
     * checking the next neighbour of the node already in progress. Resuming therefore preserves
     * the old FIFO pop order and, with it, floating-point accumulation order.
     *
     * <p>A budget of zero performs no work and makes no progress. Negative budgets are treated as
     * zero.
     *
     * @return work units consumed ({@code nodes + edges}); zero means the job was already
     *         complete or both budgets were zero
     * @throws IllegalStateException if the job is committed or aborted
     */
    public int step(int nodeBudget, int edgeBudget) {
        ensureOpen();
        if (state == State.COMPLETE) {
            return 0;
        }
        int nodes = Math.max(0, nodeBudget);
        int edges = Math.max(0, edgeBudget);
        int consumed = 0;

        while (true) {
            if (currentWorld == null) {
                if (worldIndex >= snapshot.worlds().size()) {
                    state = State.COMPLETE;
                    break;
                }
                currentWorld = snapshot.worlds().get(worldIndex++);
                seedIndex = 0;
                visited.clear();
                queue.clear();
                neighbourIndex = 0;
                nodeStarted = false;
            }

            if (queue.isEmpty()) {
                if (regionChunks != null) {
                    finishComponent();
                }
                if (seedIndex >= currentWorld.seeds().size()) {
                    currentWorld = null;
                    continue;
                }
                ChunkPos seed = currentWorld.seeds().get(seedIndex++);
                if (!visited.add(seed)) {
                    continue;
                }
                queue.add(seed);
                beginComponent();
            }

            ChunkPos node = queue.peekFirst();
            if (!nodeStarted) {
                if (nodes == 0) {
                    break;
                }
                nodes--;
                consumed++;
                nodeStarted = true;
                accumulate(node);
            }

            while (neighbourIndex < DX.length) {
                if (edges == 0) {
                    break;
                }
                edges--;
                consumed++;
                edgesChecked++;
                ChunkPos neighbour = new ChunkPos(node.x + DX[neighbourIndex],
                    node.z + DZ[neighbourIndex]);
                neighbourIndex++;
                if (currentWorld.activeChunks().containsKey(neighbour) && visited.add(neighbour)) {
                    queue.add(neighbour);
                }
            }
            if (neighbourIndex < DX.length) {
                break;
            }

            queue.removeFirst();
            neighbourIndex = 0;
            nodeStarted = false;
        }

        if (consumed > 0) {
            slices++;
        }
        return consumed;
    }

    /** Step with fixed internal slices until every world is walked. */
    public State runToCompletion() {
        while (state == State.OPEN) {
            step(4096, 16384);
        }
        return state;
    }

    // ---- Commit / abort ----

    /**
     * Resolve identities for every staged component and return the immutable commit result.
     *
     * <p>Identity assignment is pure and happens here, not during staging, so an abort cannot
     * leak a claimed predecessor or a fresh allocator value. Repeated calls are idempotent and
     * return the same result.
     *
     * @throws IllegalStateException if the walk is not complete or the job was aborted
     */
    public Commit commit() {
        if (state == State.COMMITTED) {
            return committed;
        }
        if (state == State.ABORTED) {
            throw new IllegalStateException("region discovery job is ABORTED");
        }
        if (state != State.COMPLETE) {
            throw new IllegalStateException("region discovery job is not complete: state=" + state);
        }

        Set<Integer> claimedIdentities = new HashSet<>();
        int[] allocator = {snapshot.nextIdentityId()};
        List<CommittedComponent> resolved = new ArrayList<>(staged.size());
        for (Component component : staged) {
            RegionManager.IdentityAssignment assignment =
                RegionManager.assignIdentityFromPredecessors(
                    component.chunks(),
                    chunk -> snapshot.predecessors().get(
                        new RegionManager.ChunkKey(component.worldKey(), chunk)),
                    claimedIdentities,
                    () -> allocator[0]++);
            resolved.add(new CommittedComponent(component, assignment));
        }
        committed = new Commit(resolved, allocator[0]);
        state = State.COMMITTED;
        return committed;
    }

    /** Discard staged work. The snapshot and the allocator are unaffected. */
    public void abort() {
        if (state == State.COMMITTED) {
            throw new IllegalStateException("region discovery job already committed");
        }
        state = State.ABORTED;
        staged.clear();
        queue.clear();
        visited.clear();
        currentWorld = null;
        regionChunks = null;
        nodeStarted = false;
        neighbourIndex = 0;
    }

    // ---- Accumulation ----

    private void beginComponent() {
        regionChunks = new HashSet<>();
        tensionSum = 0.0;
        tensionSumSq = 0.0;
        tensionMax = 0.0;
        activeCount = 0;
        depthSum = 0.0;
        memorySum = 0.0;
        activationSum = 0.0;
        activationMax = 0.0;
        fracturedCount = 0;
        decoupledCount = 0;
        stormCount = 0;
        centroidSumX = 0.0;
        centroidSumZ = 0.0;
    }

    private void accumulate(ChunkPos current) {
        regionChunks.add(current);

        RegionDiscoverySnapshot.ChunkSample sample = currentWorld.activeChunks().get(current);
        double t = sample.tension();
        tensionSum += t;
        tensionSumSq += t * t;
        if (t > tensionMax) tensionMax = t;
        if (t > com.utdmod.tension.SubstrateState.ACTIVE_TENSION_THRESHOLD) activeCount++;
        centroidSumX += current.x;
        centroidSumZ += current.z;

        depthSum += sample.fieldDepth();
        memorySum += sample.memory();
        double a = sample.activation();
        activationSum += a;
        if (a > activationMax) activationMax = a;

        if (sample.state() == com.utdmod.tension.ChunkTensionData.ChunkState.FRACTURED) {
            fracturedCount++;
        } else if (sample.state() == com.utdmod.tension.ChunkTensionData.ChunkState.DECOUPLED) {
            decoupledCount++;
        }
        if (sample.stormActive()) stormCount++;

        nodesVisited++;
    }

    private void finishComponent() {
        int n = regionChunks.size();
        double mean = n > 0 ? tensionSum / n : 0.0;
        double variance = n > 1 ? (tensionSumSq / n) - (mean * mean) : 0.0;
        double activeFraction = n > 0 ? (double) activeCount / n : 0.0;
        double meanDepth = n > 0 ? depthSum / n : 0.0;
        double meanMemory = n > 0 ? memorySum / n : 0.0;
        double meanActivation = n > 0 ? activationSum / n : 0.0;
        double centroidX = n > 0 ? centroidSumX / n : 0.0;
        double centroidZ = n > 0 ? centroidSumZ / n : 0.0;

        staged.add(new Component(
            currentWorld.worldKey(), regionChunks,
            mean, tensionMax, variance, activeFraction,
            meanDepth, meanMemory, meanActivation, activationMax,
            fracturedCount, decoupledCount, stormCount,
            centroidX, centroidZ));
        regionChunks = null;
    }

    // ---- Observability ----

    public State state() {
        return state;
    }

    public boolean isComplete() {
        return state == State.COMPLETE || state == State.COMMITTED;
    }

    public long startedTick() {
        return snapshot.tick();
    }

    public int stagedComponentCount() {
        return staged.size();
    }

    /** Staged components in discovery order; empty after abort. */
    public List<Component> stagedComponents() {
        return Collections.unmodifiableList(staged);
    }

    public int nodesVisited() {
        return nodesVisited;
    }

    public int edgesChecked() {
        return edgesChecked;
    }

    /** Number of {@link #step} calls that consumed at least one work unit. */
    public int slices() {
        return slices;
    }

    public RegionDiscoverySnapshot snapshot() {
        return snapshot;
    }

    private void ensureOpen() {
        if (state == State.COMMITTED) {
            throw new IllegalStateException("region discovery job is COMMITTED");
        }
        if (state == State.ABORTED) {
            throw new IllegalStateException("region discovery job is ABORTED");
        }
    }
}
