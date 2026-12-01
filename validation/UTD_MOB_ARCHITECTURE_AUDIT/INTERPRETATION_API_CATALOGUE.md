# Interpretation API Catalogue (UTD → Mob)

**Audit:** Section D — build the UTD-to-mob API catalogue.
**Type:** read-only, source-grounded. Every signature below was read from the cited file.
**Evidence tags:** `VERIFIED IN SOURCE`, `REGISTERED`, `RUNTIME VALIDATED`, `UNTESTED`, `INACTIVE`, `PROPOSED`.

---

## 1. How to read this catalogue

Columns:
- **Inputs** — parameters the caller must supply.
- **Cadence** — how often the value changes / is refreshed.
- **Cached?** — whether the value is a cached snapshot or computed on the call.
- **Entity-AI safe?** — whether it is safe to call from entity AI tick code (no force-load, no re-entrancy, no world mutation).
- **Loaded chunk?** — whether a loaded chunk is required.
- **Scope** — chunk / region / world / global.
- **Validated?** — runtime evidence status.
- **Adapter?** — whether it is a suitable base for a mob-conditioning adapter.

---

## 2. Tier A — Stable, versioned public API

### 2.1 `com.utdmod.api.UTDEnvironmentApi` — `API_VERSION = 1`
**File:** `src/main/java/com/utdmod/api/UTDEnvironmentApi.java` — `VERIFIED IN SOURCE` (this is the only class declaring an explicit API version).

| Member | Signature / type | Inputs | Cadence | Cached? | Entity-AI safe? | Loaded chunk? | Scope | Validated? | Adapter? |
|---|---|---|---|---|---|---|---|---|---|
| `Availability` | `enum { AVAILABLE, NO_REGION, CHUNK_UNLOADED, UNAVAILABLE }` | — | — | — | — | — | — | VERIFIED | — |
| `EnvironmentSnapshot` | `record(...)` fields: `localTension, activation, memory, fieldDepth, transport, structuralResistance, traversalExposure, regionIdentity, regionState, regionAge, regionMaturity, regionChunks, treesCut, blocksMined, firesStarted, structuresBuilt, animalsKilled, cropsHarvested` | — | per snapshot call | computed on call | **Yes** (never force-loads) | No (returns `CHUNK_UNLOADED`) | chunk (+ region summary) | REGISTERED | **Yes — primary candidate** |
| `snapshot(ServerWorld, ChunkPos)` | `EnvironmentSnapshot` | world, pos | per call | computed on call (reads `ChunkTensionData` + `RegionManager`) | Yes | No | chunk | REGISTERED | **Yes** |
| `registerRegionChangeListener(...)` / `notifyRegionChange(...)` | listener registration + callback | listener | on region change | n/a | Yes (event-driven) | n/a | region | REGISTERED | Yes (region-change reactions) |

**Assessment:** This is the **only** documented/versioned extension surface for other systems. It is the correct long-term entry point for a mob adapter, but it is **coarser** than the interpretation bundle (it exposes tension, A/M/D/transport, resistance, traversal exposure, region aggregates — **not** the 20 semantic channels or the intent). `Availability.NO_REGION` is returned when a chunk has no region, so a mob adapter must tolerate "no region yet".

### 2.2 Substrate event API (`com.utdmod.api`)
**Files:** `api/SubstrateEvent.java`, `api/SubstrateEventSink.java`, `api/SubstrateEventValidator.java` — `VERIFIED IN SOURCE`.

| Member | Purpose | Notes |
|---|---|---|
| `SubstrateEvent` | Immutable event describing a substrate perturbation (typed) | Producer-side; used by events to feed the field |
| `SubstrateEventSink` | Sink interface to submit events | Extension point for injecting activity |
| `SubstrateEventValidator` | Validation of event payloads | Guards event ID uniqueness / bounds |

**Assessment:** genuine extension surface for *writing* into the field (input side), **not** for reading interpreted semantics. Not a mob-conditioning source.

---

## 3. Tier B — Public-by-convention (cross-package, not versioned)

These classes are `public` and used across packages, but carry **no** compatibility guarantee.

### 3.1 `com.utdmod.interpretation.InterpretationService`
**File:** `interpretation/InterpretationService.java` — `VERIFIED IN SOURCE`.

| Member | Signature | Inputs | Cadence | Cached? | Entity-AI safe? | Loaded chunk? | Scope | Validated? | Adapter? |
|---|---|---|---|---|---|---|---|---|---|
| `interpretWorld(ServerWorld, Iterable<ChunkPos>)` | `Map<ChunkPos, ChunkInterpretation>` | world, positions | every substrate pass (5 t) | builds + stores `LATEST` | No (batch, writes `LATEST`) | implicit (positions are loaded) | world batch | RUNTIME VALIDATED | No (driver-only) |
| `get(ServerWorld, ChunkPos)` | `ChunkInterpretation` or `null` | world, pos | 5 t | **Yes** (reads `LATEST`) | **Yes** (read-only map lookup) | No | chunk | RUNTIME VALIDATED | **Yes** |
| `latestForWorld(ServerWorld)` | `Map<ChunkPos, ChunkInterpretation>` | world | 5 t | Yes | Yes (returns internal map — read-only use) | No | world | RUNTIME VALIDATED | Yes |
| `clearWorld(ServerWorld)` | `void` | world | teardown | clears cache | — | — | world | REGISTERED | No |

### 3.2 `com.utdmod.interpretation.ChunkInterpretation` — the per-chunk bundle
**File:** `interpretation/ChunkInterpretation.java` — `VERIFIED IN SOURCE`. Immutable; fields are `public final`.

| Field | Type | Meaning | Adapter? |
|---|---|---|---|
| `chunkPos` | `ChunkPos` | owning chunk | Yes |
| `substrate` | `SubstrateState` | the **snapshot copy** of the field | Yes (read-only: getters) |
| `stencil` | `SpatialStencil` | gradient/laplacian/curvature bundle | Yes |
| `semantics` | `SubstrateSemantics` | 20 semantic channels | **Yes — primary** |
| `primaryIntent` | `GameplayIntent` (nullable) | selected intent, or null | **Yes — primary** |
| `modalSemantics` | `ModalSemantics` (nullable) | modal vector; null unless `modalEnabled` | Yes (nullable!) |
| `traversalExposure` | `double` | accumulated foot-traffic distance | Yes |
| `traversalAxisX` / `traversalAxisZ` | `double` | dominant movement-axis components | Yes |

### 3.3 `com.utdmod.interpretation.SubstrateSemantics` (schema v1)
**File:** `interpretation/SubstrateSemantics.java` — `VERIFIED IN SOURCE`. Fields (all `public final`):
`schemaVersion, activation, memory, deepHistory, resistance, regionalPressure, depthRaw, ecologicalStress, environmentalStability, migrationPressure, corridorStrength, territorialPressure, recoveryState, prosperityPotential, explorationTendency, conflictTendency, settlementTendency, roadFormationTendency, tradeTendency, expansionTendency, collapseTendency, localGradient, localDensity, avgNeighborTransport, transportBiasX, transportBiasZ`.

- Most channels are `clamp01(...)` combinations of A/M/D/baseline/capacity/convergence/gradient (formulas in `SubstrateInterpretationEngine.computeSemantics`).
- **Adapter suitability: highest.** These are the semantic outputs the existing `MobBehaviorActuator` already consumes.

### 3.4 `com.utdmod.interpretation.GameplayIntent` + `IntentType`
**Files:** `interpretation/GameplayIntent.java`, `interpretation/IntentType.java` — `VERIFIED IN SOURCE`.
- `GameplayIntent` = `(long tick, int chunkX, int chunkZ, IntentType type, double confidence, String reason, int persistenceTicks)`.
- `IntentType ∈ { EXPLORE, WANDER, CONTINUE_MINING, ENGAGE_COMBAT, CREATE_SETTLEMENT, CREATE_ROAD, INITIATE_TRADE, EXPAND_TERRITORY, RECOVER, COLLAPSE }`.
- **Adapter suitability: high** as a coarse behavioural mode; **but** `primaryIntent` is `null` when no gate fires — an adapter must define a null/ambient path.

### 3.5 `com.utdmod.interpretation.SpatialBehaviorHelper` (spatial + wear utilities)
**File:** `interpretation/SpatialBehaviorHelper.java` — `VERIFIED IN SOURCE`.

| Member | Returns | Notes | Adapter? |
|---|---|---|---|
| `isChunkLoaded(ServerWorld, ChunkPos)` / `isChunkLoaded(ServerWorld, int, int)` | `boolean` | gate used by every actuator | Yes (mandatory guard) |
| `resolveCorridorDirection(ServerWorld, ChunkInterpretation)` | direction step (x,z) or null | reads neighbour `InterpretationService.get(...)` | Yes (movement steering) |
| `resolvePathDirection(ServerWorld, ChunkInterpretation)` | direction | traversal-axis authoritative | Yes |
| `corridorTarget(...)`, `fleeFromCorridor(...)` | target positions | used by mob actuator | Yes |
| `wearCorridorSegment/ wearColumnTo/ wearPathAtY(...)` | worn position/count | **world mutation** — grass_wear only | No (mutation) |
| `findSurfaceBlock(...)`, `isPathEligibleBlock(...)` | block info | read-only helpers | Yes (read) |

### 3.6 Actuator framework
**Files:** `field/FieldActuator.java`, `field/FieldActuatorRegistry.java` — `VERIFIED IN SOURCE`.
- `FieldActuator`: `ActuatorOutcome actuate(ServerWorld, ChunkInterpretation)` + `String getId()`.
- `FieldActuatorRegistry`: `register(FieldActuator)`, `actuateAll(ServerWorld, ChunkInterpretation)`, `initialize()` (7 registrations in fixed order).
- **Extension stance:** adding a new actuator is possible via `register`, but `initialize()` clears the map — a third-party actuator registered before `UTDMod.onInitialize` runs would be wiped. **No public "append actuator" path exists.** (`PROPOSED`: a non-clearing register or a documented extension hook.)

### 3.7 Core state classes (readable, not an API)
- `tension/SubstrateState` — getters for A/M/transport/D/baseline/externalInput/readiness/radius/capacity/peakActivation/convergence/structuralResistance + aux timers; `snapshotCopy()`, `computeLocalTension()`; static `computeEvidence/computeReadiness/computeDestinationCapacity`. **Read-only access is safe.** `DEPRECATED` mutators (`updateFromLocalTension`, `updateWithTransport`, `advance`) throw `UnsupportedOperationException` — do not call.
- `tension/ChunkTensionData` — `getServerState(ServerWorld)`, `getSubstrateState(pos)`, `getOrCreateSubstrateState(pos)`, `getSubstrateStatesView()`, `getTraversalExposure/AxisX/AxisZ(pos)`, `getSpatialTraffic(pos)`, `getChunkState(pos)`, `getModalState(pos)`, `getLocalTension(pos)`. State ownership is here.
- `tension/SubstrateObservationModel` — pure: `computeLocalTension`, `computeReadiness`, `computePotential`, `computeDanger`.

---

## 4. Tier C — Internal / experimental (do not use from mobs)

| Area | Examples | Stance |
|---|---|---|
| Experiment harness | `experiment/harness/*`, `experiment/ExperimentLogger`, `experiment/ActuatorOutcome` | Instrumentation; `UNTESTED` as an extension surface. `ActuatorOutcome` enum is used by actuators (SUCCESS/NO_CHANGE/NO_TARGET/FAILED/ALREADY_PRESENT/THRESHOLD_NOT_MET/UNKNOWN). |
| Replay/telemetry | `replay/SemanticTelemetry`, `replay/SemanticFieldSnapshot`, `replay/SemanticTelemetrySchema` | Opt-in (`UTDConfig.semanticTelemetryEnabled=false`); observational only. |
| Diagnostics | `diag/*`, `debug/AIDebugLogger` | Instrumentation. |
| Networking | `network/*Packet` | Client sync/presentation. |
| Research | `research/*`, `research/player/*` | Baritone-driven research bots (reflective factory to avoid a hard Baritone link). |

---

## 5. Tier D — Missing APIs (gaps a mob adapter would need)

Tagged `PROPOSED` (not present in source):

1. **Per-entity conditioning query.** No API answers "what should *this* mob do in *this* chunk right now?" — the actuator derives it inline. A mob would have to re-read `InterpretationService.get(...)` + re-apply the same thresholds.
2. **Stable semantic accessor independent of the actuator pass.** `interpretation.get(...)` returns the last cached bundle, which is only refreshed while the world is ticking. There is no documented "get interpretation, refreshing if stale" call.
3. **Intent-confidence contract for consumers.** `primaryIntent` may be null and `persistenceTicks`/`confidence` semantics are undocumented for consumers.
4. **Modifier namespace.** The attribute-modifier UUIDs in `MobBehaviorActuator` are private constants; a second consumer cannot know which modifier it owns vs UTD's.
5. **Actuator extension registration.** See §3.6 — no append path.
6. **Region-scoped aggregate API.** `UTDEnvironmentApi` exposes some region fields per-chunk; there is no `regionSnapshot(Region)`.

---

## 6. Catalogue summary (which APIs are genuinely usable *by mobs today*)

| Rank | API | Usable by mobs today? | Evidence |
|---|---|---|---|
| 1 | `SubstrateSemantics` (via `ChunkInterpretation`) | **Yes** — read-only, cached, entity-AI safe | VERIFIED IN SOURCE |
| 2 | `GameplayIntent` / `IntentType` | **Yes** (nullable — handle ambient) | VERIFIED IN SOURCE |
| 3 | `InterpretationService.get(world,pos)` | **Yes** — the intended read entry point | VERIFIED IN SOURCE |
| 4 | `UTDEnvironmentApi.snapshot(...)` | **Yes** — versioned, no force-load | VERIFIED IN SOURCE / REGISTERED |
| 5 | `SpatialBehaviorHelper` read helpers | **Yes** — with `isChunkLoaded` guard | VERIFIED IN SOURCE |
| 6 | `SubstrateState` getters | **Yes** — read-only | VERIFIED IN SOURCE |
| 7 | `ModalSemantics` | **Conditional** — null unless `modalEnabled` | VERIFIED IN SOURCE |
| 8 | `FieldActuatorRegistry.register` | **No** — cleared by `initialize()` | VERIFIED IN SOURCE |
