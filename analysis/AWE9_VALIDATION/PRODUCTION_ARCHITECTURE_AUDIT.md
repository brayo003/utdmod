# AWE-9 Production Architecture Audit

## Scope and result

This is the baseline source audit required by AWE-9. It inspected the active server tick handlers, substrate state container and integrator, field state mutability, region construction and identity lifecycle, ecological scheduler/spatial exchange, dormant scheduler, interpretation/actuation, persistence and all source references found for the substrate map. Baseline findings below refer to the implementation before this AWE-9 work; the implementation delta is recorded at the end.

Relevant production paths:

```text
Fabric END_SERVER_TICK
  TensionServerTick.onEndServerTick
    player movement -> ChunkTensionData mutation/impulse
    every 5 ticks: tickSubstrate
      collectLoadedIntegrationCandidates (all substrate keys)
      integrateAllSubstrateStates (copy full substrate map; double-buffer calculate/apply)
      InterpretationService.interpretWorld (copy full substrate map)
      weather/presentation -> actuator dispatch -> chunk classification
    every 20 ticks: RegionManager.refresh
      scan all stored states -> active set -> synchronous connected components
      identity matching/lifecycle notifications -> persist region state
    every tick: TensionManager.recompute (baseline full scan; now incremental)
    every tick: tickWraithSpawns (entity and substrate-state traversal)
    conditional spawn path: TensionManager.triggerWraithEvent / triggerSerpentEvent
    every 200 ticks: RegionDiagnosticsManager.refresh (all substrate states)
    research/telemetry observers (some enumerate all active states)

Separate END_SERVER_TICK listener
  RegionEcologyManager.onEndServerTick
    every 4 ticks: select one region -> select at most 2 chunks
      initialize loaded units -> freeze local+neighbor snapshot
      succession/environment/dormant evolution -> bounded visual actions
      plan and commit conservative litter exchange
      periodic retention/cache pruning
```

## Full-state traversals and proportional collection work

| Path | Source | Cadence / cost | Consequence |
|---|---|---|---|
| Global substrate metric reduction | `TensionManager.recompute`, lines 50–78 | Every server tick; visits each state key, then filters loaded states | O(retained states) recurring tick work. |
| Wraith probability scan | `TensionServerTick.tickWraithSpawns`, lines 441–475 | Called every tick; traverses stored states unless entity cap short-circuits | Another O(retained states) path; its successful trigger calls another full scan. |
| Integration candidate discovery | `ChunkTensionData.collectLoadedIntegrationCandidates`, lines 459–467; caller `TensionServerTick.tickSubstrate`, lines 247–254 | Every 5 ticks; tests loaded status for every substrate key | O(retained states), allocates candidate list. |
| Integration snapshot | `ChunkTensionData.integrateAllSubstrateStates`, lines 511–519 | Every 5 ticks; deep snapshot copy of every substrate state | O(N) time and memory before computing candidates. Required today for simultaneous gather/apply semantics. |
| Interpretation snapshot | `InterpretationService.interpretWorld`, lines 24–34 | Every 5 ticks; deep snapshot of every state, even though requested outputs are only candidate positions | O(N) copy and memory. |
| Region discovery | `RegionManager.refresh`, lines 270–410 | Every 20 ticks; scans state map, creates active map, sorts all seeds, BFS over components, constructs region sets/indexes | Unbounded synchronous graph work. |
| Region lifecycle comparison | `RegionManager.refresh`, lines 422–488 | Compares previous and next region lists; nested streams and `containsAll` over memberships | Potential O(R² + membership comparisons) refresh cost. |
| Region lookup | `RegionManager.getRegionForChunk`, lines 111–120 | Linear scan through all regions and each chunk-membership set | Spatial neighbour operations multiply region-count cost. An already maintained chunk index exists (`previousRegionByChunk`, populated at lines 490–492) but lookup does not use it. |
| Wraith/serpent target selection | `TensionManager.triggerWraithEvent`, lines 165–191; `triggerSerpentEvent`, lines 197–221 | Conditional event; full substrate scan when triggered | Event-path full-state work, not every tick absent a trigger. |
| Periodic diagnostic aggregation | `RegionDiagnosticsManager.refresh`, lines 105–150 | Every 200 ticks; full loaded substrate scan and allocates region aggregates | Periodic O(N) work and logs. |
| Ecology selection | `RegionEcologyManager.selectChunks`, lines 1516–1537 | Every selected region step; copies all region chunk members and Fisher–Yates shuffles an N-sized array to choose 2 | O(chunks in one region) time/memory per region visit. |
| Ecology snapshot/topology lookup | `captureSpatialSnapshot`, lines 1044–1073; `planLitterExchanges`, lines 1085–1139; `getRegionForChunk`, lines 111–120 | Work nominally proportional to selected units × 4 neighbors, but each ownership query linearly scans regions; snapshot allocates copied states and litter plan allocates a set/list and sorts it | At many regions, ownership checks amplify; this is a strong source-supported candidate for the AWE-8 spatial rise. |
| Ecology cache pruning | `RegionEcologyManager.onEndServerTick`, lines 1500–1512, and `pruneLocalCaches`, lines 826–875 | Every 200 ticks; scans live regions/chunks and cache timestamps, then can sort all evictable units | Not constant work; `MAX_LOCAL_UNITS=32768` is not a strict cap when live units alone exceed it. |
| Persistence serialization | `ChunkTensionData.writeNbt`, lines 742–765; `RegionPersistentState` capture/write | Save-triggered; unions/sorts all per-chunk keys; regional state captures collections | Not ordinary every-tick work, but time/memory scales with persisted state. |

`RegionManager.getRegionForChunk` is an especially actionable spatial cost: its caller paths ask ownership for each neighbor while processing ecological snapshots and exchanges. The existing chunk membership map can make lookup expected O(1) after a refresh, but does not resolve the higher-level unbounded rebuild.

## State creation, mutation, removal and restoration

`ChunkTensionData` owns per-world maps (fields around lines 100–132): substrate states, state classifications, mining rates, storm/contamination state, modal fields, movement ledgers, pending impulses and last-access timestamps. Creation occurs through `getOrCreateSubstrateState` (143–146), impulses (239–250), traversal exposure (332–340), spatial traffic (359–365), modal input (436–444), player movement and other `ChunkTensionManager` callers. Integration computes replacement `SubstrateState` objects then puts them in the map (511–585). TTL pruning removes entries and their related per-chunk data (666–707). NBT restoration inserts states directly at `fromNbt` lines 840–1000 (substrate put at 986); serialization unions/sorts map keys at 742–765.

The state mutation boundary is not closed:

- `getSubstrateStatesView()` returns the mutable backing map (153–155); `getActiveChunkPositions()` returns its mutable key set (139–141).
- `getSubstrateState()` returns the mutable state object. `SubstrateState.applyUnifiedFieldStep` and `restoreFromPersistence` mutate public state fields through methods. A raw view is also passed to `ServerHarnessObservationSource` and read by other systems.
- `ChunkTensionData.integrateAllSubstrateStates` directly replaces entries; `fromNbt` and pruning directly put/remove entries.

An incremental aggregate or dirty queue cannot be kept correct until writes/removals are routed through a controlled mutation API or versioned observer. Merely instrumenting `getOrCreateSubstrateState` would miss in-place state mutation, direct map writes, restoration, and loaded/unloaded membership changes.

## Aggregate metrics and exactness requirements

`TensionManager.recompute` currently computes loaded-state mean tension, variance, max tension, mean depth, max depth, mean memory, mean activation and active fraction. It then applies global storm hysteresis and corruption thresholds. Additive sums/counts can be maintained if every mutation and loaded-state transition is observed. Exact maxima require an indexed multiset/heap with deletion validation or bounded recomputation; ordinary heap removal is not enough. Variance uses `sum(T²)/n - mean²`; incremental sums alter floating accumulation order relative to the current HashMap iteration and require differential tolerance. `world.isChunkLoaded` means chunk load/unload changes aggregate membership independently from state mutation. No chunk lifecycle subscription/index currently maintains this membership.

`TensionManager` aggregate fields are static globals over all server worlds. Any replacement must preserve cross-dimension aggregation and reset/reload behavior. Global storm hysteresis must be updated from the exact global mean, not independently per world.

## Integration semantics and scheduler constraints

The production substrate step is explicitly synchronous gather/apply: copy the tick-start state map; compute each requested loaded candidate against that shared snapshot; then replace all candidate states after calculation (`ChunkTensionData` 506–585). Spatial transport, stencil, baseline neighborhood and endogenous input read this old snapshot. A scheduler that processes a subset and immediately commits it would make later candidates observe mixed old/new state and alter numerical results. An equivalent bounded design needs a frozen integration epoch, resumable calculation cursor, staged next states and atomic epoch commit, while defining how new impulses/modal inputs and chunk load changes during that epoch are assigned. The current `ServerWorld` loaded predicate and ecological provider are sampled during work; replaying later can change inputs.

Also, the existing candidate list is not merely “dirty state”: substrate dynamics continue through dissipation, memory, baseline, transport and coupling even without fresh impulses. Any candidate scheduler must define continuing active/dormant evolution and fairness, not enqueue only newly changed states. A full-world immutable snapshot itself is O(N) even if derivative calculations are sliced; making snapshot creation bounded requires either versioned pages, immutable epoch roots or an equivalent storage redesign.

## Region membership and resumable connectivity constraints

Active chunks are those loaded chunks with tension above `CHUNK_REGION_FORMATION_THRESHOLD`; `RegionManager.refresh` deterministically sorts worlds and seed coordinates, performs four-cardinal BFS, computes summaries, inherits stable identity by maximum predecessor overlap with deterministic ties, restores persisted dormant region members, emits lifecycle/API events, publishes a replacement region list/index, then captures persistence. `Region` is an immutable membership/statistics snapshot with mutable age/maturity update. Consumers use `getRegions()` and `getRegionForChunk()` synchronously, including ecology and player-region transitions.

Region updates can involve a split of an arbitrarily large component when one chunk falls below threshold or unloads. Correct atomic staged replacement is feasible in principle but needs (a) dirty membership input tracking, (b) resumable BFS job state, (c) mutation/version invalidation policy, (d) old-snapshot query semantics during work, (e) deterministic ordering and identity assignment matching current behavior, and (f) bounded lifecycle/metadata/persistence publication. No such job or dirty index exists. `RegionManager.refresh` currently materializes whole replacement collections synchronously.

## Existing bounds and their actual scope

- `RegionEcologyManager`: one selected region per four ticks; two selected chunks; two visual block samples per selected chunk; four surface attempts per visual sample; local state cap nominally 32,768. The live scheduler’s region list itself and one region’s chunk set are unbounded. Cache-prune scans can exceed a tick budget.
- `DormantEvolution`: 120 seconds, 240 slices, 2,400 ticks per invocation, with exact timestamp remainder. This bounds one local unit’s catch-up, not the number of units visited per invocation if callers fan it out.
- `EnvironmentalProcess`: at most 30 seconds and 60 substeps per call; `EnvironmentalScheduler` caps ordinary elapsed interval at 30 seconds.
- `SpatialEcology`: at most four cardinal neighbours per local calculation.
- `TensionServerTick`: player movement discovery has a 4,096 discovered-chunk cap, but substrate integration has no candidate budget.
- `RegionPersistentState`: caps durable region records at 4,096 and local ecology records at 32,768; these caps concern that persistence type, not the separate substrate-state map. Local ecology’s policy can evict old persistent non-live history and can exceed nominal cap if all entries are live.
- There is no configured global per-tick budget/queue-depth/oldest-age instrumentation for substrate metrics, integration, connectivity or spatial work.

## Loaded-chunk safety

Inspected production integrations, region discovery, spatial snapshot/exchange, interpretation and actuator helper paths check `world.isChunkLoaded` before block/chunk access. No `setChunkForced`, chunk ticket, or force-load call was found in the searched core/tension/ecology/interpretation source. This is static source evidence; no live runtime validation is claimed. Deferred candidates must retain a no-force-load gate.

## Relevant invariants to preserve

1. Field integration uses the common pre-step snapshot and commits next states only after candidate calculations complete.
2. Existing `computeLocalTension`, global metric formulas, variance formula, storm hysteresis and corruption thresholds do not change.
3. Region components use loaded above-threshold chunks and four-cardinal adjacency; identity inheritance is deterministic and a predecessor identity is claimed at most once per refresh.
4. Region queries must never expose overlapping ownership; dormant restoration excludes unloaded/owned members.
5. Spatial ecological coupling uses pre-step snapshots, four cardinal neighbours, unloaded-neighbor exclusion, one conservative exchange per unordered pair, and deterministic plan ordering.
6. Dormant evolution advances persisted time exactly by processed ticks and retains remainder; a deferred update must not double-apply disturbance.
7. Persistence remains backward compatible; unknown/corrupt NBT records are quarantined rather than silently dropped.
8. World/dimension separation remains explicit in region/ecology keys while global substrate metrics aggregate across server worlds as currently defined.

## Exact source areas implicated

- `src/main/java/com/utdmod/core/TensionManager.java`: `recompute` (incrementalized), event target scans.
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`: backing maps/API, candidate collection, integration gather/apply, pruning, NBT restore/write.
- `src/main/java/com/utdmod/tension/SubstrateState.java`: mutable field state and persistence restoration.
- `src/main/java/com/utdmod/core/TensionServerTick.java`: tick order, candidate call, every-tick spawn scans, lifecycle cadence.
- `src/main/java/com/utdmod/core/RegionManager.java`: refresh, membership index, BFS, stable identity, persistence/lifecycle publication, linear lookup.
- `src/main/java/com/utdmod/core/Region.java`: immutable chunk membership/statistic snapshots and maturity lifecycle.
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`: region/chunk sampling, snapshots, spatial plan/commit, dormant step and retention.
- `src/main/java/com/utdmod/ecology/DormantEvolution.java`, `EnvironmentalScheduler.java`, `EnvironmentalProcess.java`: bounded per-unit time evolution.
- `src/main/java/com/utdmod/interpretation/InterpretationService.java`: full-map snapshot during the five-tick pipeline.
- `src/main/java/com/utdmod/core/RegionDiagnosticsManager.java`: periodic full-map diagnostics.
- `src/main/java/com/utdmod/core/RegionPersistentState.java`: bounded region/local persistence, migration, restore and retention semantics.

## Audit disposition


## AWE-9 implementation delta

- `TensionManager.recompute` now publishes maintained aggregates in O(1); state contribution deltas are maintained through transient `SubstrateState` mutation callbacks and chunk lifecycle events. Exact maxima use frequency maps so deletion does not trigger a full scan. `ChunkTensionData` updates/removes contributions on creation, integration replacement, chunk load/unload and pruning. Differential checks are in `IncrementalGlobalMetricsTest`.
- `RegionManager.getRegionForChunk` now uses an immutable published chunk-to-region index. Refresh publishes region records and membership index together; merge identity matching uses the indexed next membership. A compatibility seam retains the existing AWE-7 reflective harness contract.
- The unchanged AWE-8 headless workload was rerun with the indexed membership data populated. At 1,024 regions, spatial neighbour/litter exchange median measured 2.216 ms versus 151.972 ms in AWE-8. This is headless component evidence only.
- Full retained-state scans remain in integration candidate collection, integration snapshots, interpretation snapshots, region refresh, wraith evaluation, periodic diagnostics and some telemetry paths. Ecology chunk selection still copies/shuffles membership.
- No bounded integration queue, resumable region connectivity jobs, state cardinality policy/archive, or global scheduler budgets were implemented. Those remaining items prevent AWE-9 gate closure.
