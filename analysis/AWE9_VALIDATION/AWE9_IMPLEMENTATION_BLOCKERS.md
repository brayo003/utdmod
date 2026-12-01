# AWE-9 Implementation Decision and Blockers — Initial Assessment (Superseded)

> **Revision notice:** the following assessment records the earlier pre-implementation decision. It is superseded by the implementation and verification work recorded below and in `AWE9_PERFORMANCE_AND_GATE_REPORT.md`.

## Decision

No production code was changed. AWE-9 requires the production source audit before refactoring and explicitly directs the agent to stop if an implementation decision threatens semantic correctness. The audit found that an apparently simple bounded queue, incremental aggregate or cardinality cap would either change the synchronous substrate update semantics or silently discard persistent dormant history. The current mutation APIs do not provide the hooks required to prove correctness.

This is not a claim that remediation is impossible. It means the complete refactor cannot safely be represented as a routine optimization without first resolving the architecture/data-ownership constraints listed below.

## Concrete blockers to safe implementation

1. **Mutation observability is absent.** `ChunkTensionData.getSubstrateStatesView()` returns the backing mutable map and `getActiveChunkPositions()` its mutable key set. `SubstrateState` is mutable and can be returned to callers. Writes occur in integration, NBT restore, pruning, impulse-driven creation and public state methods. Incremental totals or dirty indexes would be stale unless all mutation is routed through a controlled API and compatibility callers are migrated.
2. **Loaded membership is part of global metric semantics.** `TensionManager.recompute()` includes only chunks for which `world.isChunkLoaded` is true. No loaded/unloaded aggregate hooks currently exist. Incremental sums, maxima, active counts and storm hysteresis need exact membership transitions across every dimension.
3. **Substrate PDE is synchronous.** `integrateAllSubstrateStates` takes a deep snapshot and commits all computed states after the gather pass. A normal per-tick queue that commits one batch at a time observes mixed epochs and changes transport, stencil, baseline and endogenous coupling results. Preserving current semantics needs a staged, versioned epoch with atomic publication and a policy for impulses/world changes arriving during it.
4. **Region connectivity has nonlocal effects.** Removing one active chunk can split an arbitrarily large component. Current identity assignment, dormant restoration, lifecycle events and query publication operate on a whole refresh. Resumable BFS is possible, but requires staged old/new snapshots, mutation invalidation, consistency semantics, deterministic tie/identity rules and bounded publication.
5. **A hard substrate cap has no lossless backing store.** Substrate histories and related maps are persisted together in `ChunkTensionData`. TTL pruning intentionally retains high-tension or contaminated state for hours. An arbitrary cap, oldest-first eviction or rejected state creation loses behavior/history. There is no segmented archive or lazy restore layer to bound resident memory while preserving durable state.
6. **Spatial workload has a confirmed multiplicative lookup cost.** `getRegionForChunk` linearly scans all region objects despite an existing chunk membership map. This local issue is fixable, but alone cannot satisfy the overall gate. Region-wide deterministic selection and synchronous snapshot/exchange still require bounded strategy for arbitrarily large components.

## AWE-9 work not performed

Because the blockers affect the core semantics and persistence contract, no production implementation, new production tests, or AWE-9 scale campaign was started. In particular, no benchmark was run against a partial implementation. AWE-8 evidence remains unchanged. No Minecraft runtime was launched.

## Required next engineering decision

Before implementation, the architecture needs a documented decision for:

- Converting state access to controlled mutation/version APIs, including compatibility boundaries.
- Whether integration results may become visible only at atomic epoch boundaries, and how inputs arriving mid-epoch are assigned.
- Region query behavior while a split/merge job is pending and whether current old-snapshot semantics are acceptable.
- Lossless substrate archive/storage location and lazy reload policy, or explicit admission rejection semantics with user-visible behavior.
- Queue budgets and overflow/fairness policy once a maximum resident-state and connectivity model are defined.

After those contracts are settled, remediation can proceed subsystem-by-subsystem with differential tests, starting with an exact O(1) chunk-to-region lookup backed by `previousRegionByChunk`, then mutation observability/metrics, integration epochs, region jobs and retention storage. The performance gate must be rerun only after the integrated production path actually uses the new schedulers.

## Subsequent implementation and verification

The initial decision was revised after implementing the safe localized changes:

- Incremental global metrics were implemented with state mutation and chunk lifecycle hooks; differential tests pass.
- Region lookup and identity merge matching were indexed; `RegionMembershipIndexTest` passes.
- Spatial scaling was rerun at all four required scales; the 1,024-region spatial median improved from 151.972 ms to 2.216 ms in the latest headless sample.
- Full unit suite: 1,137 passed, 0 failed.
- AWE-7 rerun: 37 PASS, 0 FAIL, 1 NOT EXERCISED; deterministic digest unchanged.

These changes did not resolve the original integration-epoch, region-connectivity, scheduler-budget or retention/archive blockers. AWE-9 therefore remains INCOMPLETE; see the final gate report and acceptance matrix. No historical AWE-8 evidence was changed.
