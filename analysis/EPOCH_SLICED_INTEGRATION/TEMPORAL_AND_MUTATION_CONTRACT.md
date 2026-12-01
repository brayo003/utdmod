# TEMPORAL_AND_MUTATION_CONTRACT

Workstream: **EPOCH_SLICED_INTEGRATION**
Status: `[SRC]` contract specification derived from verified production semantics
(`SOURCE_TRACE_AND_SEMANTICS.md`). No production code was modified to produce this document.

This contract defines the temporal and mutation semantics a multi-tick, epoch-sliced scheduler must
preserve. It addresses mission §4.

---

## 1. The logical clock

`[SRC]` One integration **step** = one Euler step of `INTEGRATION_DT_SECONDS = 0.25 s`, executed at
each server tick where `tickCounter % 5 == 0`. Define:

- `logicalStep(tick) = floor(tick / 5)` — the count of integration steps the simulation *should* have
  executed by `tick`.
- The **logical time** of a step is its index, not the wall tick at which the arithmetic happens.

`[SRC]` `recentMiningRate` decay (×0.980) and traversal decay are applied once per **step**, so they
are functions of step count, not wall tick.

**Contract T1 — logical-step count is invariant.** The scheduler must execute exactly
`logicalStep(tick)` steps by wall tick `tick` whenever it is keeping up, and must never drop or merge a
step (mission §4).

---

## 2. External mutation ordering

`[SRC]` Today the epoch is single-tick, so mutating events cannot interleave. The effective production
ordering is:

- An impulse/perturbation added **before** the integration call is consumed by that step.
- An impulse/perturbation added **after** the call is consumed by the next step.

**Contract T2 — epoch-boundary ordering.** The scheduler's epoch-start boundary is the logical
boundary. All external mutations that arrive at or before epoch start belong to that epoch; all that
arrive after belong to the next logical epoch. Concretely, impulses are snapshotted and consumed at
epoch **start** (§3 of `SCHEDULER_DESIGN.md`), so a mutation that lands while the epoch is STAGING is
bound to the *next* epoch.

**Contract T3 — integrator writes are not external mutations.** The integrator's own apply-writes
(`substrateBoundary.replace(..., "integration_apply")`) must never be counted as external mutations
that re-dirty candidates for the current or next epoch. The scheduler's candidate source is the
**full loaded coverage** at epoch start, not a dirty queue, so self-redirtying cannot affect numerical
selection. `DirtyIntegrationQueue`, if retained, must be excluded from the numerical
candidate-selection path (mission §8.3).

---

## 3. Loaded / unloaded chunk semantics

`[SRC]` Preserved no-force-load contract: candidate collection only *reads* `isChunkLoaded`; no code
path force-loads a chunk to complete an epoch.

**Contract T4 — candidate loadability is re-checked at stage time.** A candidate that is unloaded at
its slice is skipped (`return null`) exactly as production does; the cursor still advances. `[SRC]`

Detailed cases:

| Case | Required behaviour |
|---|---|
| Candidate loaded at epoch start, unloaded before its slice | Skip at stage time (production semantics). Not committed. `[SRC]` |
| New chunk becomes loaded during an epoch | Not added to the active epoch's candidate list (candidates frozen at start). It participates in the **next** epoch. |
| Candidate's neighbour becomes unavailable | The neighbour's value is read from the **frozen snapshot** (captured at start); unloaded-at-start neighbours are simply absent (production treats missing neighbours as skipped in the mean/flux). `[SRC]` |
| Epoch interrupted by world shutdown | Abort the epoch (terminal `ABORTED`); published state remains the last committed epoch. `[SRC]` (`IntegrationEpoch.abort`) |

**Contract T5 — no use of a mutable neighbour read.** Because neighbours come from the frozen
snapshot, a chunk becoming loaded/unloaded mid-epoch cannot change any already-frozen result.

---

## 4. Logical-time backlog

If the previous epoch has not completed when a new 5-tick boundary arrives, the scheduler must:

1. **Not discard** the pending logical step → it is appended to `backlog`.
2. **Not merge** several logical steps into one calculation → every backlog entry gets its own
   `IntegrationEpoch`.
3. **Not silently slow the clock while claiming equivalence** → the lag must be *reported*, not hidden
   (see Contract T7).
4. **Not begin an overlapping epoch** from an inconsistent state → only one epoch is OPEN at a time
   (production already enforces this, `beginIntegrationEpoch` throws if one is OPEN). `[SRC]`

**Contract T6 — deterministic serial catch-up.** After an epoch commits, the scheduler immediately
begins the next backlog entry. The *sequence* of committed field states is therefore
`S0, S1, S2, …` in logical-step order regardless of wall-clock spacing.

**Contract T7 — backlog is observable, not concealed.** The scheduler exposes, per tick: backlog
depth, oldest pending step age (in ticks), and cumulative catch-up count. If the scheduler cannot
sustain the cadence, that is reported as a **performance limitation** (mission §4), never hidden.

**Contract T8 — cadence feasibility.** The scheduler can complete a step within the 5-tick window iff
`budget × 5 ≥ candidates` (with a slice per tick). When `budget × 5 < candidates`, backlog grows at
rate `(1 − budget×5/candidates)` steps per step, and wall-clock temporal semantics diverge. This is
measured in `PERFORMANCE_RESULTS.md`.

---

## 5. Divergence modes (for the differential)

Given the design, only two divergence mechanisms are possible:

1. **Backlog divergence** (temporal): the scheduler lags `logicalStep(tick)` because it cannot keep up.
   Detectable as a step-index misalignment between reference and scheduler trajectories.
2. **Input-freeze divergence** (numerical): if any of the four live inputs (§3 of the design) is *not*
   frozen, a slice that runs at a different tick reads a different value than production would. This
   is detectable even in the "keep-up" case.

If Anchors A and B of `SCHEDULER_DESIGN.md §7` hold and the scheduler keeps up, **neither** mode
occurs and the field trajectory is bit-identical to the reference.

---

## 6. What this contract does NOT decide

Per mission §11, the following remain **owner decisions**, not design choices:

- **OD-01**: the MSPT threshold at which a lag becomes unacceptable.
- **OD-02**: the numerical divergence tolerance for any *dirty-only* variant (not inherited by this
  design).
- **OD-09 / OD-10**: historical guard disposition and preservation anomaly.
- Whether the wall-clock phase shift introduced by multi-tick commits (bounded, consistent, one
  per step) is acceptable as a "temporal semantics" change is an **owner** call, reported in
  `OWNER_DECISIONS_REQUIRED.md`.

No MSPT threshold and no numerical tolerance is invented in this workstream.
