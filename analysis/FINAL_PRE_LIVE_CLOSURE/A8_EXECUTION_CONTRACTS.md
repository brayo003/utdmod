# A8 — Execution contracts

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: A8 (check.txt §11)
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Tag discipline: `[SRC]` · `[TEST]` · `[INFER]` · `[BLOCKED]` · `[RUNTIME-UNVERIFIED]`.

This document consolidates the execution contracts introduced or relied upon by A5–A7 and B/C/D.
It is a description of contracts, not a new implementation.

---

## 1. Epoch visibility

### 1.1 Working state vs published state

`[SRC]` `IntegrationEpoch` (`src/main/java/com/utdmod/tension/IntegrationEpoch.java`) is the vehicle:
- a **frozen tick-start snapshot** of the substrate field, captured once at epoch start;
- a resumable calculation cursor (`stage(int, PositionStager)`);
- staged next states held off to the side until commit.

`[INFER]` **Production does not yet separate a reader-visible "published" buffer from the live
working map.** `commit(...)` applies staged states directly to the live substrate map, and readers
(`InterpretationService`, actuators, API, telemetry) read the live map
(`ChunkTensionData.getSubstrateStatesView()`). The distinct two-layer model (OD-03 Option A) is
**not** established in production because Workstream B/C are blocked (see §5).

### 1.2 Atomic commit

`[SRC]` `IntegrationEpoch.commit(...)` is the single application point; an epoch that is not fully
staged cannot commit and an `ABORTED` epoch is terminal (staged work discarded).
`ChunkTensionData.integrateAllSubstrateStates(...)` never leaves an epoch open: it aborts on
exception and calls `finishIntegrationEpoch(epoch)` in a `finally` (`ChunkTensionData.java#L693-L731`).

### 1.3 Snapshot freshness

`[SRC]` The frozen snapshot is captured exactly once per epoch; staging never re-reads live state.
`[INFER]` Because readers still consume the live map, "freshness" as a *reader-visible* guarantee
is not yet defined in production; it is part of the blocked C contract.

### 1.4 Failed-epoch behaviour

`[SRC]` A failed/interrupted epoch is aborted and discarded (`State.ABORTED`); no staged state is
applied; the previously committed field remains.

### 1.5 Pending updates

`[INFER]` Under the current design, staged (pending) updates are invisible until commit, but since
there is no separate published buffer, "pending" is a within-call staging concept, not a
reader-visible epoch lag in production.

### 1.6 Restart behaviour

`[SRC]` Substrate state persists through the boundary/NBT path; on load, `ensureHydrated(...)`
re-derives the field. `[INFER]` Explicit published-epoch restart semantics are part of the blocked
C contract.

---

## 2. Pending-region query semantics (Workstream D)

`[SRC]` `RegionManager` (`src/main/java/com/utdmod/core/RegionManager.java`):

| Question (check.txt §11) | Contract |
| --- | --- |
| What callers see during an in-flight rebuild | the **last committed** region snapshot (`publishedRegions`); a partial graph is never exposed. `getRegionForChunk(...)`/`getRegions()` are unchanged until commit. |
| Whether old region snapshots remain visible | Yes — the previous published snapshot remains visible until the atomic commit (`OD-04`). |
| How pending topology changes are represented | A change arriving mid-rebuild is **queued**: `activeJob` is resumed, a second `beginRegionBuild(...)` throws, and the change is observed by the next refresh after commit. |
| What happens after failed rebuilds | `job.commit()` is refused until the walk completes; an `ABORTED` job is discarded; nothing partial is published. |

`[SRC]` `abortPendingRegionBuild()` (wired into `SERVER_STOPPING`, `UTDMod.java#L119-L123`)
discards an in-flight job without publishing. Full evidence: `D_RESUMABLE_REGION_REBUILD_REPORT.md`,
`D_REGION_REBUILD_TEST_EVIDENCE.md`.

---

## 3. Retention guarantees (Workstream A5)

`[SRC]` `RetentionLifecycle` states:

| State | Definition |
| --- | --- |
| `ACTIVE` | Loaded and participating in normal simulation this tick. |
| `DORMANT` | Retained for continuity/memory/recovery; age below the expiration window. |
| `EXPIRED` | No longer eligible for active processing; awaiting a defined retention action (archive). |
| `ARCHIVED` | Historical information preserved through `SubstrateArchive`; no longer resident. |

| Aspect | Contract |
| --- | --- |
| Capacity policy | `SubstrateArchive.OverflowPolicy { UNBOUNDED, REJECT_NEW, EVICT_OLDEST }`; **production default = UNBOUNDED**. |
| Archival guarantees | `archive(...)` is duplicate-suppressed; entries store a `snapshotCopy()` (no aliasing); deterministic order `(lastActiveTick, x, z)`. |
| Restoration semantics | `SubstrateArchive.restore(pos)` returns the archived state; counters `totalArchived/totalEvicted/totalRejected/totalRestored/totalDuplicateSuppressed`. |
| Historical continuity | The entire persisted `SubstrateState` record is archived losslessly; no field dropped. |
| Overflow behaviour | `REJECT_NEW` rejects rather than dropping; `EVICT_OLDEST` evicts deterministically. An `EXPIRED` state is archived **before** eviction and evicted **only if** archival was accepted. |
| Production enforcement | **`[BLOCKED]`** — eviction/cap enforcement is disabled by default (`maxResident = 0`) pending owner cardinality policy; the retention pass is not wired to the tick loop. |

Full evidence: `A5_RETENTION_AND_CARDINALITY_REPORT.md`, `A5_RETENTION_TEST_EVIDENCE.md`.

---

## 4. Scheduler budget policy (Workstream A6)

`[SRC]` `TickBudget` (`src/main/java/com/utdmod/core/TickBudget.java`).

`Work unit` = one elementary subsystem item (one chunk-state update; one graph node/edge visit; one
substrate entry evaluated; one wraith scan step or candidate evaluated; one retained state
classified).

Per-subsystem ceilings `[SRC]`:

| Subsystem | Ceiling |
| --- | --- |
| `SUBSTRATE_INTEGRATION` | `UNBOUNDED` (B / OD-02) |
| `GLOBAL_METRICS` | `UNBOUNDED` (O(1) deltas) |
| `REGION_DISCOVERY` | `4096 + 16384` |
| `REGION_DIAGNOSTICS` | `512` |
| `INTERPRETATION` | `UNBOUNDED` (B / C) |
| `ECOLOGICAL_ACTUATORS` | `UNBOUNDED` (per interpreted chunk) |
| `WRAITH_SPAWNING` | `64 + 256` |
| `SERPENT_SPAWNING` | `1` |
| `RETENTION_ARCHIVAL` | `UNBOUNDED` (declared when A5 wired) |

| Aspect | Contract |
| --- | --- |
| Aggregate budget | `aggregateCap` = sum of finite ceilings = **21,313** (non-binding by design). |
| Queue fairness | Each bounded subsystem keeps its own persisted cursor (region job, diagnostics `worldIndex`, wraith rebuild cursor), so a shortfall this tick resumes next tick rather than restarting. |
| Backlog handling | Shortfall is recorded as `deferred(subsystem)`; `budgetExhaustions` counts exhausted requests; `maxObservedAggregate` records the peak. |
| Starvation prevention | Persisted cursors rotate work across ticks; fixed subsystem declaration order gives a deterministic schedule. |
| Observability | `TickBudgetDiagnostics.maybeLog(tick)` emits one bounded line per 600 ticks (O(#subsystems)); disable via `utd.diag.schedulerBudget=false`. |
| Overflow and cancellation | Deferral recording only (bounded); cancellation is subsystem-local (e.g. `abortPendingRegionBuild()`); `begin(tick)` resets the window each tick. |
| Enforced aggregate limit | **`[BLOCKED]`** — the enforced aggregate MSPT ceiling is OD-01 and is unapproved. |

Full evidence: `A6_GLOBAL_SCHEDULER_REPORT.md`, `A6_OD01_THRESHOLD_PROPOSAL.md`,
`A6_SCHEDULER_TEST_EVIDENCE.md`.

---

## 5. Contract status vs owner decisions

| Contract area | Production status | Gate |
| --- | --- | --- |
| Epoch vehicle (freeze/stage/commit) | implemented `[SRC]` | — |
| Two-layer working/published readers | not established in production | B/OD-02 → C |
| Pending-region query semantics | implemented (`OD-04`) | — |
| Retention lifecycle/archive | implemented; enforcement disabled | owner cardinality policy |
| Scheduler per-subsystem budgets | implemented; aggregate non-binding | OD-01 |

`[RUNTIME-UNVERIFIED]` No live-server contract exercise; B-27 unauthorized.
