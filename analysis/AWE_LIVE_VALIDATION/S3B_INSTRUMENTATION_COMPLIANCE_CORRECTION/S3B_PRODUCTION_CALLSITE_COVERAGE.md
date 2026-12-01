# S3-B Production Call-Site Coverage (Corrective Requirement F)

Scope: verify that the seven required S3-B event types are emitted by the **real production
call sites**, not only by the headless smoke fixture.

This document was produced by read-only source inspection of the current working tree
(HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`, working tree modified only by the additive
observational corrections described in the top-level report). No ecological semantics were
changed to make any branch observable.

Legend:
- **Host** = the `SuccessionTelemetry` emitter method that builds and submits the record.
- **Call site** = the production file + enclosing method that invokes the host.
- **Gate** = the condition under which the record is emitted.

The single shared gate for every domain is `SuccessionTelemetry.enabled()` →
`SemanticTelemetry.isEnabled()`. When the gate is `false` the trace carriers
(`groundTraceOrNull()`, `awe5TraceOrNull()`, `terrainTraceOrNull()`) return `null`, the host
returns immediately, and **no allocation, read, or record occurs**.

---

## Domain 1 — Succession decision and transition

| Item | Value |
|------|-------|
| Host | `SuccessionTelemetry.recordSuccessionTransition` (`src/main/java/com/utdmod/ecology/SuccessionTelemetry.java:104`) |
| Call site (region) | `RegionEcologyManager.onEndServerTick(MinecraftServer)` (`src/main/java/com/utdmod/ecology/RegionEcologyManager.java:1449`) |
| Call site (local) | `RegionEcologyManager.onEndServerTick(MinecraftServer)` (`src/main/java/com/utdmod/ecology/RegionEcologyManager.java:1575`) |
| Decision point | Immediately after `SuccessionModel.update(...)` returns the `Transition branch`; the pre-update `StateView` was captured **before** the call |
| Gate | `telem` (resolved once per region step) |
| Branches covered | Region-level succession (once per region step) and local-level succession (once per active chunk) |
| Branch without event? | No. Every production `SuccessionModel.update(...)` call is immediately paired with a transition record while `telem` is true |
| Can it throw / block / alter? | No. Builds an immutable `LinkedHashMap` and calls the (now non-blocking) `SemanticTelemetry.record(Map)`. It reads no world state and mutates no succession variable |

## Domain 2 — Disturbance decomposition

| Item | Value |
|------|-------|
| Host | `SuccessionTelemetry.recordDisturbanceDecomposition` (`SuccessionTelemetry.java:167`) |
| Call site | `RegionEcologyManager.onEndServerTick` (`RegionEcologyManager.java:1564`) |
| Decision point | After the pre-update reads and after `local.consumeFreshDisturbance()` plus gated neighbour pressure are computed, and **before** `local.decayDisturbance(...)` |
| Gate | `telem` (local scope only) |
| Branches covered | Single local branch; every active-chunk local update emits |
| Branch without event? | No. Region-level disturbance feeds Domain 1 (the region transition record) rather than a separate decomposition record — documented, not silently dropped |
| Can it throw / block / alter? | No. Reads only already-computed `double` values |

## Domain 3 — Recovery support and regeneration

| Item | Value |
|------|-------|
| Host | `SuccessionTelemetry.recordRecoverySupport` (`SuccessionTelemetry.java:210`) |
| Call site | `RegionEcologyManager.onEndServerTick` (`RegionEcologyManager.java:1568`) |
| Decision point | Same boundary as Domain 2; carries `substrateState.meanTension()`, `lowTensionTicks`, `RECOVERY_MIN_LOW_TENSION_TICKS`, `recoverySupport`, `neighbourRecovery`, `localRecovery`, `preView.regenerationPotential()`, `CHUNK_STRAINED_THRESHOLD` |
| Gate | `telem` (local scope only) |
| Branches covered | Single local branch; every active-chunk local update emits |
| Branch without event? | No |
| Can it throw / block / alter? | No. Reads only |

## Domain 4 — Ground-restoration branch and mutation

| Item | Value |
|------|-------|
| Host | `SuccessionTelemetry.recordGroundRestoration` (`SuccessionTelemetry.java:274`); `recordGroundMutationPersistence` (`SuccessionTelemetry.java:544`) for accepted mutations |
| Call sites | `RegionEcologyManager.onEndServerTick` no-surface path (`RegionEcologyManager.java:1610`); `RegionEcologyManager.recordGroundTrace` (`RegionEcologyManager.java:2016`, `:2020`) invoked from `RegionEcologyManager.applySuccessionAction` (`:1950`, `:1967`, `:1981`, `:1999`) |
| Decision point | At each restoration-branch decision inside `applySuccessionAction`, and at the column loop when no surface column resolves |

Branches (all emitted; not-evaluated routes are emitted explicitly per Req B):

| Branch | Emitted at | `decision_state` | Notes |
|--------|-----------|------------------|-------|
| `no_surface` | `:1610` | `NOT_EVALUATED` | `non_evaluation_reason = "no_eligible_surface_column"` |
| `ancient_or_mature` | `:1943` | `NOT_EVALUATED` | reason `ancient_policy_route_restoration_not_evaluated` / `mature_stage_route_restoration_not_evaluated` |
| `degradation` | `:1988` | `NOT_EVALUATED` | `selected_action = "degrade_severity_<n>"`, reason `degradation_route_restoration_not_evaluated` |
| `recovery_stage` | `:2213` | `EVALUATED_ELIGIBLE` / `EVALUATED_REJECTED` | `applyRecoveryStage` sets `eligible = plan.restoreGround()`; on eligibility attempts the mutation |
| `recovery_settled` | `:2376` | `EVALUATED_ELIGIBLE` / `EVALUATED_REJECTED` | `applyRecovery` |
| `growing` | `:2254`/`:2268`/`:2285` | `EVALUATED_*` | `applyGrowing` (incl. `surface_already_grass_block`, `surface_not_transitional_soil`) |

- Emission conditions: `telem`; `recordGroundMutationPersistence` additionally requires
  `trace.accepted == TRUE` and a non-null resulting block.
- Branch without event? Every `applySuccessionAction` invocation emits exactly one
  ground-restoration record via `recordGroundTrace`; the pre-dispatch `no_surface` path is the
  only early `continue` and emits its own record.
- Can it throw / block / alter? `applySuccessionAction` performs the world mutation exactly as
  before; the trace is filled but is never read by the decision logic. `restoreGroundToGrass`'s
  return value drove `applied` **before** instrumentation existed.

## Domain 5 — AWE-5 actuator gate

| Item | Value |
|------|-------|
| Host | `SuccessionTelemetry.recordVegetationActuator` (`SuccessionTelemetry.java:674`) |
| Call site | `EcologicalVegetationActuator.actuate(ServerWorld, ChunkInterpretation)` (`src/main/java/com/utdmod/field/EcologicalVegetationActuator.java:115`) |
| Decision point | A `finally` block wrapping `actuateInstrumented(...)`; the trace accumulates every gate decision (args valid, chunk loaded, substrate authorised, cooldown, local state, establishes, site eligible) and the final `outcome` |
| Gate | `telem` — `awe5TraceOrNull()` returns `null` otherwise. Emitted for **every** `actuate` call, including the exception path (`outcome = "EXCEPTION"`) |
| Branches covered | All gate rejection returns (`THRESHOLD_NOT_MET`, `NO_TARGET`) and the placement path set `rejection_reason` / gate flags; the `finally` guarantees one record per invocation |
| Branch without event? | No — `finally` covers all returns and exceptions |
| Can it throw / block / alter? | No. Reads only; the trace never influences the returned `ActuatorOutcome`; counters unchanged |

## Domain 6 — Scheduler selection and skip outcomes

| Item | Value |
|------|-------|
| Host | `SuccessionTelemetry.recordSchedulerSelection` (13-arg) (`SuccessionTelemetry.java:352`) |
| Call site | `RegionEcologyManager.onEndServerTick` chunk-selection step (`RegionEcologyManager.java:1476` selected loop; `:1502` negative loop) |
| Decision point | At the selection/execution boundary itself (never inferred from a later state record) |
| Gate | `telem` |
| Branch coverage | `SELECTION_SELECTED_EXECUTED` (`:1479`), `SELECTION_SELECTED_SKIPPED` with `skip_reason="chunk_not_loaded"` (`:1480`), `SELECTION_NOT_SELECTED` with `skip_reason="not_selected_this_step_region_budget"` (`:1505`) |
| Branch without event? | No for the region processed this step |
| Can it throw / block / alter? | No. `selectedChunks` is computed exactly as before (`selectChunks(...)`); the instrumentation only iterates the same list and the region membership. Cadence, ranking, budget, and order are unchanged |

**Documented coverage limitation (not fabricated).** `SELECTION_NOT_IN_CANDIDATE_SET` and
`SELECTION_UNOBSERVABLE` are defined in `SuccessionTelemetry` but are **not emitted by
production**. Production processes a single region per region step, so it can only enumerate that
region's own membership. A queried target chunk that appears in **no** scheduler record for a step
is classified `NOT_IN_CANDIDATE_SET` by the offline analysis (never guessed); a selection decision
the architecture cannot observe is classified `UNOBSERVABLE`. Surfacing this positively would
require a semantic scheduler change, which this task does not authorize.

## Domain 7 — Subsequent terrain observation / persistence

| Item | Value |
|------|-------|
| Hosts | `recordTerrainPersistenceCapture` (`SuccessionTelemetry.java:514`), `recordGroundMutationPersistence` (`:544`), `observeTerrainAfterMutation` (`:565+` riport), `recordTerrainPersistence` (`:440`) |
| Call sites | `RegionEcologyManager.snapshotLocalForPersistence()` persistence hook (`RegionEcologyManager.java:825`, phase `persistence_capture`); `onEndServerTick` column loop `observeTerrainAfterMutation` (`:1621`, phase `subsequent_observation`); `recordGroundTrace` `recordGroundMutationPersistence` (`:2020`, phase `mutation_capture`, accepted mutations only) |
| Decision points | (a) state-layer snapshot at the persistence hook; (b) the exact moment an accepted mutation produced a resulting block; (c) a later re-visit of the same position, before the next dispatch |
| Gate | `telem`; mutation capture additionally requires acceptance; subsequent observation requires the position to be registered |
| Schema separation | Five distinct dimensions are recorded separately: succession recovery (`succession_recovery`), restoration action selected (`restoration_action_selected`), block mutation accepted (`block_mutation_accepted`), same-session persistence (`same_session_terrain_persistence`, established only by a later observation), disk-save/reload persistence (`disk_save_reload_persistence = NOT_TESTED`). No single boolean conflates these; `ground_restored` is deliberately absent |
| Branch without event? | When no accepted mutation exists for a position, nothing is emitted for it (correct — there is no result to establish) |
| Can it throw / block / alter? | No. The observation registry is bounded (`TERRAIN_EXPECTATIONS_MAX = 8192`) with insertion-order eviction, is never read by a decision, and only performs `blockId(world, pos)` reads |

---

## Direct production-callsite vs synthetic fixture tests

| Domain | Test kind | Evidence |
|--------|-----------|----------|
| D5 AWE-5 actuator | **Direct production call** | `EcologicalVegetationActuatorTest` (15 tests) invokes the real `EcologicalVegetationActuator.actuate(...)` and therefore executes the production `finally` emission path (telemetry disabled by default; the emission is a no-op) |
| D1–D4, D6, D7 | **Synthetic emitter tests** + **source-string guards** | `S3BInstrumentationTelemetryTest` (18) drives each host emitter with fabricated views; `RegionEcologyVisualWiringTest` (5) asserts the exact production call-site source strings (`succession.isRecovering()`, `succession.stage().index()`, the `ANCIENT || isMature()` route) are present |

**Honest limitation.** The production host for D1–D4, D6, D7 is
`RegionEcologyManager.onEndServerTick(MinecraftServer)`, which requires a live `MinecraftServer`
and `ServerWorld`. These are not available in the headless offline test harness, so those call
sites are covered by (i) synthetic emitter tests that prove the emitter's output contract and
(ii) source-inspection guards that prove the call sites exist in the production method at the
stated lines. The emitters themselves are invoked with values read from production state; no
emitter is exercised end-to-end through the live scheduler in this offline task. This gap is
reported rather than papered over.

## Instrumentation cannot throw, block, or alter simulation

For every domain the emitter: (1) allocates only when the gate is enabled, (2) writes into a
`LinkedHashMap`, and (3) submits via the bounded non-blocking `SemanticTelemetry.record(Map)`.
The server tick thread performs **no** disk I/O, no flush, and no blocking queue operation
(see `S3B_NONBLOCKING_WRITER_REPORT.md` and `S3BNonBlockingPersistTest`). No emitter return value
is consumed by any decision, mutation, counter, or ordering.
