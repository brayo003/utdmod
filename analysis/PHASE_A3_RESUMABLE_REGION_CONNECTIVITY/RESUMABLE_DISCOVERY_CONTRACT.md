# Resumable Region Discovery Contract (Phase A3)

This is the behavioural contract for `RegionDiscoverySnapshot` and `RegionDiscoveryJob`. It is
deliberately narrow: it covers only connectivity discovery and identity resolution. Restoration,
lifecycle events and publication stay in `RegionManager` and keep their previous semantics.

## 1. Input: frozen discovery snapshot

A build starts from exactly these captured values:

| Input | Source | Contract |
|-------|--------|----------|
| world list | `MinecraftServer.getWorlds()` | sorted by registry-key `toString()` |
| active chunk set | loaded chunks with `T > CHUNK_REGION_FORMATION_THRESHOLD` | frozen per world |
| tension | `SubstrateObservationModel.computeLocalTension(state)` at capture | used as the BFS key |
| field samples | `SubstrateState.getFieldDepth/getMemory/getActivation` at capture | frozen primitives |
| classification | `ChunkTensionData.getChunkState` at capture | `STABLE/STRAINED/FRACTURED/DECOUPLED` |
| storm flag | `ChunkTensionData.isStormActive` at capture | frozen boolean |
| seeds | active chunk positions | x ascending, then z ascending |
| predecessors | previously published chunk-to-region map | defensive copy, keyed by world+chunk |
| allocator | `RegionManager.nextIdentityId` at capture | advanced only by a successful commit |

The job never reads live substrate, chunk data or region maps. A build is therefore reproducible
from its snapshot.

## 2. Walk contract

The job preserves every ordering decision of the old synchronous builder:

- worlds in snapshot order;
- seeds in canonical x-then-z order;
- FIFO queue (`ArrayDeque.removeFirst`);
- neighbour order `+x, -x, +z, -z`;
- component finalisation when the queue empties;
- components staged in discovery order.

This is not cosmetic. Tension, depth, memory, activation and centroid sums are floating-point and
therefore order-dependent; identity claiming is order-dependent. The reference-comparison tests
assert zero-tolerance equality with a literal copy of the old walk.

## 3. Budget contract

`step(nodeBudget, edgeBudget)`:

- a **node unit** is charged once when a not-yet-started node is accumulated;
- an **edge unit** is charged once per adjacency check (`4` per fully processed node);
- the job may pause before starting a node or before checking the next neighbour;
- a partially processed node retains its accumulator and neighbour index, so resumption continues
  the node rather than restarting it;
- zero or negative budgets make no progress;
- positive budgets always make progress while work remains;
- `runToCompletion()` repeatedly steps with internal fixed budgets until the walk is complete.

Pausing is only allowed at those boundaries, which is what makes resumption order-preserving.

## 4. Commit contract

`commit()`:

- requires `State.COMPLETE`; an incomplete or aborted job throws;
- assigns identities in staged component order using the frozen predecessor map and allocator;
- uses the existing tie-break: strongest overlap, then lower predecessor `identityId`, then lower
  ephemeral `id`; each predecessor identity is claimed at most once per build;
- fresh identities come from a monotonic allocator and are never reused;
- returns an immutable `Commit` with components, assignments and the post-commit allocator;
- is idempotent: repeated calls return the same result;
- does not mutate the snapshot, the published region snapshot or any global allocator.

`abort()` discards staged components and leaves the allocator untouched. Terminal states are
`COMMITTED` and `ABORTED`; stepping or committing after them is rejected.

## 5. Production driver

`RegionManager.refresh` currently:

1. captures a snapshot;
2. starts a job (`beginRegionBuild`);
3. runs it to completion and commits;
4. ends the pending marker in a `finally`;
5. applies the committed components;
6. runs dormant restoration, lifecycle events and atomic publication synchronously;
7. performs the throttled persistence capture.

If commit or application fails, no publication occurs and the pending marker is cleared. The
previous published snapshot remains visible throughout.

## 6. Observability

- `RegionManager.isRegionBuildPending()`
- `RegionDiscoveryJob.state()`, `isComplete()`, `stagedComponentCount()`,
  `stagedComponents()`, `nodesVisited()`, `edgesChecked()`, `slices()`, `startedTick()`
- `RegionDiscoverySnapshot.activeChunkCount()`, `worlds()`, `predecessors()`,
  `nextIdentityId()`

## 7. Non-goals

- No mid-tick scheduling or backlog policy. Production completes the job in one call.
- No change to thresholds, statistics, restoration or publication.
- No persistence of snapshots, jobs or pending state.
- No OD-04 policy decision. See `OD04_PLACEHOLDER.md`.
