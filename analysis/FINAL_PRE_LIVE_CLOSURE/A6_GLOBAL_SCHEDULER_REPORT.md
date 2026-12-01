# A6 — Global Scheduler Budgets and Observability

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## 1. Objective

Provide a coherent execution-budget architecture: per-subsystem and aggregate per-tick work ceilings,
deferral/backlog accounting, deterministic scheduling, and bounded observability, without altering the
numerical simulation.

## 2. Pre-existing state (audited)

`[SRC]` There was **no** global scheduler budget. Each subsystem carried a local cadence and, in some
cases, a local limit (wraith scan 64, region discovery 4096 nodes / 16384 edges, ecology 1 region/4 t).
There was no unified work-unit model, no aggregate per-tick ceiling, no deferral accounting and no
per-subsystem workload observability.

## 3. Implementation

### 3.1 `TickBudget` — `src/main/java/com/utdmod/core/TickBudget.java` `[SRC]`

Work unit = one elementary subsystem item (one chunk-state update; one graph node/edge visit; one
substrate entry evaluated; one wraith scan step or candidate evaluated; one retained state classified).

`enum Subsystem` (declaration order = deterministic schedule):
`SUBSTRATE_INTEGRATION, GLOBAL_METRICS, REGION_DISCOVERY, REGION_DIAGNOSTICS, INTERPRETATION,
ECOLOGICAL_ACTUATORS, WRAITH_SPAWNING, SERPENT_SPAWNING, RETENTION_ARCHIVAL`.

Declared per-subsystem ceilings `[SRC]`:

| Subsystem | Ceiling | Basis |
|-----------|---------|-------|
| `SUBSTRATE_INTEGRATION` | `UNBOUNDED` | bounded by Workstream B / OD-02 |
| `GLOBAL_METRICS` | `UNBOUNDED` | O(1) maintained deltas |
| `REGION_DISCOVERY` | `4096 + 16384` | `RegionManager` node + edge budget per step |
| `REGION_DIAGNOSTICS` | `512` | `RegionDiagnosticsManager` scan budget |
| `INTERPRETATION` | `UNBOUNDED` | bounded by Workstream B / C |
| `ECOLOGICAL_ACTUATORS` | `UNBOUNDED` | one dispatch per interpreted chunk |
| `WRAITH_SPAWNING` | `64 + 256` | `WRAITH_SCAN_BUDGET + WRAITH_CANDIDATE_SCAN_BUDGET` |
| `SERPENT_SPAWNING` | `1` | one presence refresh per cadence pass |
| `RETENTION_ARCHIVAL` | `UNBOUNDED` | declared by A5 when wired |

`UNBOUNDED = Integer.MAX_VALUE`. `aggregateCap` = sum of the finite ceilings = **21,313** today.

API: `begin(long tick)` (resets per-tick arrays + exhaustion count, increments `scheduledTicks`),
`tryConsume(subsystem, requested)` (clamps to the per-subsystem and aggregate remainder, records
shortfall as deferred, an exhausted request records a rejection), `record(subsystem, units)`
(never truncated — used for observational reporting of already-bounded work),
`recordDuration(nanos)`, and accessors (`consumed/cap/deferred/rejected/aggregateConsumed/aggregateCap/
aggregateRemaining/budgetExhaustions/maxObservedAggregate/scheduledTicks/lastDurationNanos`) plus
`Snapshot` (`public static Snapshot snapshot()`) which returns a bounded immutable view.

**Non-binding by design:** because `aggregateCap` equals the sum of the finite ceilings, the aggregate
ceiling cannot truncate work under current production configuration. Accounting is therefore purely
observational and cannot change numerical results. A tighter aggregate ceiling is precisely OD-01 and
requires owner approval (§6).

### 3.2 `TickBudgetDiagnostics` — `src/main/java/com/utdmod/core/TickBudgetDiagnostics.java` `[SRC]`

Bounded observability. `maybeLog(long tick)` emits **one** log line per `LOG_INTERVAL_TICKS = 600`
ticks via `UTDMod.LOGGER.info`, cost O(#subsystems) = O(9). Disable via system property
`utd.diag.schedulerBudget=false`. Self-referential cost is not counted as a work subsystem, so
observability cannot itself introduce unbounded workload.

### 3.3 Production wiring — `src/main/java/com/utdmod/core/TensionServerTick.java` `[SRC]`

| Call site | What is recorded |
|-----------|------------------|
| `onEndServerTick` (`:165`) | `TickBudget.begin(tickCounter)` opens the per-tick window; `schedulerStartNanos = System.nanoTime()` |
| `onEndServerTick` (`:281`) | `TickBudget.recordDuration(System.nanoTime() - schedulerStartNanos)` then `TickBudgetDiagnostics.maybeLog(tickCounter)` |
| `RegionManager.refresh` (`:403`) | `REGION_DISCOVERY` ← nodes+edges visited this step (finite) |
| `RegionDiagnosticsManager.refresh` (`:152`) | `REGION_DIAGNOSTICS` ← `activeRefresh.lastStepUnits` (finite) |
| `tickWraithSpawns` (`:517`, `:544`) | `WRAITH_SPAWNING` ← candidate rebuild step + candidates evaluated |
| `tickSerpentSpawns` (`:649`) | `SERPENT_SPAWNING` ← 1 per presence refresh |

This is the mechanism by which "a subsystem cannot evade the global budget simply because it has its
own internal loop": each bounded subsystem reports its actual work.

## 4. Observability inventory (spec §6 "Required observability")

| Required metric | Provided by |
|-----------------|-------------|
| Work consumed per subsystem | `consumed(subsystem)` / `Snapshot.consumedBySubsystem` |
| Aggregate work consumed | `aggregateConsumed` |
| Remaining budget | `aggregateRemaining` / `Snapshot.aggregateRemaining` |
| Queue depth | subsystem-local (e.g. region job pending; diagnostics `isRefreshInProgress()`; wraith rebuild in-flight) |
| Oldest pending item age | subsystem-local (job start tick; `RegionDiagnosticsManager.getLastSampleTick()`) |
| Work deferred | `deferred(subsystem)` / `Snapshot.deferredBySubsystem` |
| Work completed | `consumed` (record calls) |
| Work rejected | `rejected(subsystem)` / `Snapshot.rejectedBySubsystem` |
| Budget exhaustion count | `budgetExhaustions` |
| Maximum observed per-tick workload | `maxObservedAggregate` |
| Scheduler execution duration | `lastDurationNanos` / `Snapshot.durationNanos` |
| Backlog growth/recovery | deferred vs consumed deltas in the periodic log line |

## 5. Determinism, fairness, cancellation

- **Deterministic scheduling:** fixed subsystem declaration order; per-tick arrays; no wall-clock in
  scheduling decisions. `[SRC]`
- **Fairness / starvation prevention:** each bounded subsystem keeps its own persisted cursor
  (region job, diagnostics `worldIndex`, wraith rebuild cursor/rotating evaluation cursor), so a
  budget-shortfall this tick is resumed next tick rather than restarted. `[SRC]`
- **Cancellation / lifecycle:** region discovery exposes `abortPendingRegionBuild()` (wired into server
  shutdown) and diagnostics/wraith rebuilds are replaced on the next cadence; `begin(tick)` resets the
  window each tick. `[SRC]` `[TEST]`
- **Queue capacity / overflow:** subsystem-local (see A7/A5); the global layer's overflow behaviour is
  deferral recording plus `budgetExhaustions`, both bounded. `[SRC]`

## 6. Owner decision — OD-01

The acceptable aggregate MSPT threshold at a specified loaded-region count is **not adopted** here.
See `A6_OD01_THRESHOLD_PROPOSAL.md` for the measured, evidence-based proposal. **The owner must
approve the threshold; OD-01 is not accepted.**

## 7. Acceptance

| Criterion | Status | Basis |
|-----------|--------|-------|
| PRE-04 global scheduler budgets implemented | **PASS** | `TickBudget` caps + wiring (`[SRC]`, `[TEST]`) |
| PRE-05 scheduler observability available and bounded | **PASS** | `TickBudgetDiagnostics` cadence-gated; `Snapshot` bounded (`[SRC]`, `[TEST]`) |
| OD-01 threshold resolved | **BLOCKED** | proposal produced, not approved |

## 8. Limitations

- The aggregate ceiling is currently non-binding (sum-of-finite-ceilings); the *enforced* aggregate
  limit is OD-01 and is unapproved.
- `SUBSTRATE_INTEGRATION` and `INTERPRETATION` ceilings are `UNBOUNDED` pending B/OD-02 and C.
- `ECOLOGICAL_ACTUATORS`, `GLOBAL_METRICS` are inherently bounded by interpreted-chunk count / O(1)
  deltas but declare `UNBOUNDED` ceilings (no artificial cap imposed).
- `[RUNTIME-UNVERIFIED]` — no live tick timing measured; the harness measurements in
  `AWE8_RAW_MEASUREMENTS.csv` are headless component timings, not live MSPT.
