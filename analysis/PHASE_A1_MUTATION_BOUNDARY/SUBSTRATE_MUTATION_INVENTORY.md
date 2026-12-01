# Substrate Mutation Inventory (pre-A1 → A1 routing)

**Purpose:** enumerate every path that creates, updates, removes, restores, prunes, loads, unloads or persists per-chunk substrate field state, and show where each path enters the A1 boundary.

**Scope rule:** "substrate field state" means the `Map<ChunkPos, SubstrateState>` owned by `ChunkTensionData` (the A/M/D/B/S field). Satellite records are listed separately because they share the chunk key but are not field state.

---

## 1. Ownership

| Owner | Responsibility |
|---|---|
| `ChunkTensionData` | Per-world `PersistentState` container; owns the field map, satellite maps, NBT load/save and TTL pruning. |
| `SubstrateMutationBoundary` | Sole structural writer of the field map; versions and classifies every change. |
| `SubstrateState` | Mutable field object; in-place field step and persistence restore notify a transient listener. |
| `TensionManager` | Static cross-world incremental metric aggregates; consumes contribution deltas. |
| `TensionServerTick` | Server tick pipeline: candidate selection, integration, interpretation, actuators, pruning. |
| `UTDMod` | Fabric chunk load/unload lifecycle registration. |

## 2. Creation paths

| # | Path | Trigger / cadence | Pre-A1 write | A1 route | Event / class |
|---|---|---|---|---|---|
| C1 | `ChunkTensionData.getOrCreateSubstrateState` | Called by impulses, traversal, modal input, HUD, commands | `computeIfAbsent` | `boundary.createIfAbsent` | `CREATED` / `TRANSIENT` |
| C2 | `ChunkTensionData.addInstantaneousImpulse` | Mining, forestry, combat, movement, sleep relief, events | Lazy `getOrCreate` | C1 | `CREATED` / `TRANSIENT` |
| C3 | `ChunkTensionData.addTraversalExposureToChunk` | Player movement segments | Lazy `getOrCreate` | C1 | `CREATED` / `TRANSIENT` |
| C4 | `ChunkTensionData.getOrCreateSpatialTraffic` | Spatial road/traffic segment | Lazy `getOrCreate` | C1 | `CREATED` / `TRANSIENT` |
| C5 | `ChunkTensionData.addModalContribution` | Aspect input when modal enabled | Lazy `getOrCreate` | C1 | `CREATED` / `TRANSIENT` |
| C6 | `ChunkTensionData.integrateAllSubstrateStates` | Every 5 ticks; candidate absent from tick-start snapshot | `substrateStates.put` in apply phase | `boundary.replace` | `CREATED` / `LIVE` |
| C7 | `ChunkTensionData.fromNbt` | World load / persistence restore | `substrateStates.put` | `boundary.restore` | `RESTORED` / `DORMANT` |

Callers of C1/C2/C3/C4/C5 include:

- `ChunkTensionManager.addMiningTension`, `addForestryTension`, `addSlaughterTension`, `getOrCreateSubstrateState`
- `ResearchPerturbationBridge.applyLocalPerturbation` (movement, mining, forestry, combat, exploration, sleep)
- `PlayerStateIntegrator`
- `TensionEvents`
- `SubstrateEventSink.apply`
- `TensionServerTick` HUD readout (every 40 ticks)
- `ExperimentCommands`, `ServerConsoleTestCommands`
- Unit tests

## 3. Update paths

| # | Path | Trigger / cadence | Pre-A1 write | A1 route | Event / class |
|---|---|---|---|---|---|
| U1 | `ChunkTensionData.integrateAllSubstrateStates` apply loop | Every 5 ticks per loaded candidate | `substrateStates.put(pos, next)` | `boundary.replace` | `UPDATED` / `LIVE` |
| U2 | `SubstrateState.applyUnifiedFieldStep` | Inside integration on the state copy | Direct field mutation + listener | Listener → metrics + `recordInPlaceMutation` | `UPDATED` / unchanged |
| U3 | `SubstrateState.restoreFromPersistence` | NBT restore, tests, replay fixtures | Direct field mutation + listener | Listener → metrics + `recordInPlaceMutation` | `UPDATED` / unchanged |
| U4 | `SubstrateState.setBaseline` | Diagnostics/tests; now listener-aware | Direct field mutation, **no listener** | Direct mutation + listener | `UPDATED` / unchanged |
| U5 | `ChunkTensionData.onChunkLoaded` | Fabric `CHUNK_LOAD` | Contribution tracking only | `markLoaded`, then contribution tracking | `LOADED` / `LIVE` |

Notes:

- In-place events are emitted only while a state is live and has the metric listener attached. This is the only subset that evolves outside replacement.
- Duplicate `LOADED`/`UNLOADED` notifications for an unchanged retention class are suppressed to avoid false dirty signals.

## 4. Removal paths

| # | Path | Trigger / cadence | Pre-A1 write | A1 route | Event / class |
|---|---|---|---|---|---|
| R1 | `ChunkTensionData.pruneInactive` | Every ~5 minutes (`20*60*5` ticks) and explicit command/test calls | `substrateStates.remove(pos)` | `boundary.remove` | `REMOVED` / none |
| R2 | `ChunkTensionData.onChunkUnloaded` | Fabric `CHUNK_UNLOAD` | **Retains** state; clears listener | `markUnloaded` | `UNLOADED` / `DORMANT` |

R1 also removes every satellite record for the chunk and the metric contribution. R2 deliberately does **not** remove the field state; this is the existing dormant-retention behaviour.

No other production removal of field state exists. World discard relies on the `PersistentState` being dropped with the world; there is no in-map clear at server stop.

## 5. Restore and persistence paths

| # | Path | Direction | Pre-A1 behaviour | A1 routing |
|---|---|---|---|---|
| P1 | `ChunkTensionData.writeNbt` | memory → NBT | Unions/sorts all per-chunk keys; reads substrate map directly | Reads `boundary.readOnlyView()`; no mutation |
| P2 | `ChunkTensionData.fromNbt` | NBT → memory | Validates fields, constructs `SubstrateState`, puts directly | `boundary.restore` |
| P3 | `ChunkTensionData.getLastAccessMs` / TTL fields | metadata → NBT | Persisted separately | unchanged (not field state) |

Persistence schema and `FIELD_CONTRACT_VERSION` are unchanged by A1.

## 6. Load / unload paths

| # | Path | Registration | A1 routing |
|---|---|---|---|
| L1 | `UTDMod` `ServerChunkEvents.CHUNK_LOAD` | Fabric | `ChunkTensionData.onChunkLoaded` → `boundary.markLoaded` |
| L2 | `UTDMod` `ServerChunkEvents.CHUNK_UNLOAD` | Fabric | `ChunkTensionData.onChunkUnloaded` → `boundary.markUnloaded` |

Load/unload changes metric membership independently of field mutation. A1 makes that transition observable; it does not yet maintain a separate membership index.

## 7. Read/exposure paths

| API | Pre-A1 exposure | A1 exposure | Callers |
|---|---|---|---|
| `getSubstrateStatesView()` | Mutable backing `Map` | `Collections.unmodifiableMap` live view | `TensionManager` event scans; `RegionManager.refresh`/dormant restore; `RegionDiagnosticsManager.refresh`; `InterpretationService`; `ReplayAnalysisSupport`; `ServerHarnessObservationSource`; `UTDEnvironmentApi.snapshot`; `TensionServerTick.tickWraithSpawns`; `ChunkTensionData.writeNbt` / integration (now boundary-internal) |
| `getActiveChunkPositions()` | Mutable live key set | Immutable key snapshot | `ResearchObserver.tick`; `ExperimentTelemetry`; `ExperimentLogger` field summary/run summary |
| `getSubstrateState(pos)` | Live mutable object | Unchanged (controlled read of field state) | HUD, wraith entity, actuators, diagnostics, metrics, tests |
| `getLocalTension(pos)` | Derived read | Unchanged | Commands, diagnostics, `ChunkTensionManager` |

## 8. Direct-access audit

After A1, `grep -n "substrateStates" src/main/java/com/utdmod/tension/ChunkTensionData.java` returns only a historical comment. No production source outside `ChunkTensionData` references the field map by name.

Structural writes are confined to `SubstrateMutationBoundary`: `states.put` / `states.remove` appear only inside `createIfAbsent`, `replace`, `restore` and `remove`.

## 9. Satellite records (not field state)

These remain directly managed by `ChunkTensionData` and are intentionally outside the A1 boundary:

- `chunkStates` (classification)
- `recentMiningRate`
- `stormActive`
- `contaminationPeak`, `contaminationLevel`
- `instantaneousImpulses` (pending input)
- `modalStates`
- `lastAccessMs` (TTL metadata)
- `traversalExposure`, `traversalAxisX`, `traversalAxisZ`
- `spatialTraffic`
- `metricContributions` (incremental metrics)
- `quarantinedChunks` (unsupported NBT records)

A future phase may route input queues and modal state through a comparable boundary if their bounded-work design requires it.
