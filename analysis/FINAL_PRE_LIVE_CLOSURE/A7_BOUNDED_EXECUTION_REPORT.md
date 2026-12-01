# A7 — Bounded Execution Report

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## 1. Scope

Remediation of the recurring full-state traversals identified in `A7_FULL_TRAVERSAL_AUDIT.md`, and
verification that each remediated path preserves its semantics.

## 2. A7.1 — Wraith spawning (`TensionServerTick`) `[SRC]` `[TEST]`

- **Eligibility conditions (unchanged):** chunk loaded; chunk state ≠ `STABLE`; `SubstrateState != null`;
  `SubstrateObservationModel.computeLocalTension(state) > 0.0`.
- **State fields used:** `ChunkState`, the derived local tension (from activation/memory/depth). `[SRC]`
- **Pre-existing bound:** the *per-tick evaluation* was already bounded to `WRAITH_SCAN_BUDGET = 64`
  with a persisted rotating cursor; the **400-tick candidate-list rebuild**
  (`collectWraithCandidates`) still scanned every retained state. `[SRC]`
- **Change:** the rebuild is now `WraithCandidateRebuild`, a resumable job that walks a frozen
  position list under `WRAITH_CANDIDATE_SCAN_BUDGET = 256` positions/tick and publishes the
  (deterministically sorted) eligible set only on completion. The previous candidate list keeps being
  evaluated until the new one completes, so **candidate visibility is never partial**. `[SRC]`
- **Semantics preserved:** eligibility filters, the spawn-probability shape, the 5-wraith cap and the
  one-attempt-per-world-per-tick rule are unchanged. When the eligible set exceeds the per-tick
  budget the evaluated probability carries the set-to-budget weight (`sliceWeight ≤ 8`) so the
  expected spawn rate is preserved. `[SRC]`
- **No force-loading; deterministic ordering** on `finish()`. `[SRC]`
- **Verification:** `WraithSpawnBoundingTest` (5 tests, all pass). `[TEST]`

## 3. A7.3 — Region diagnostics (`RegionDiagnosticsManager`) `[SRC]` `[TEST]`

- **Nature of diagnostics:** exact 8×8 per-region aggregates derived from retained substrate states,
  previously computed by a synchronous full-state rebuild (`CACHE.clear()` then iterate all states). `[SRC]`
- **Change:** `refresh(server, tick)` now advances a resumable `RefreshJob` by at most
  `DEFAULT_SCAN_BUDGET = 512` substrate entries per call, only starting a new job once the
  `REFRESH_INTERVAL_TICKS = 200` cadence has elapsed. `CACHE` is replaced **only** when the job
  completes (`publish(tick)`), so incomplete refreshes are never presented as completed results. `[SRC]`
- **Snapshot freshness:** `isRefreshInProgress()` and `getLastSampleTick()` expose staleness; `get(...)`
  continues to serve the previous complete snapshot while a refresh is in flight. `[SRC]`
- **Does not block region simulation:** the refresh is stepped from the tick hook and never blocks the
  region graph. `[SRC]`
- **Residual:** one O(N) reference copy per refresh cycle (documented; see audit §Residual references).
- **Verification:** `RegionDiagnosticsBoundedWorkTest` (4 tests) + `TickBudgetTest` accounting tests. `[TEST]`

## 4. A7.2 — Interpretation (`InterpretationService`) `[BLOCKED]`

`[SRC]` `InterpretationService.interpretWorld` still iterates `data.getSubstrateStatesView().entrySet()`
(line 28) each 5-tick epoch. Per spec §7, this path **must** be coordinated with Workstream B (the
integration queue / two-layer state model) and Workstream C (completed-epoch publication); introducing
a second, independent dirty queue is explicitly forbidden. Because B and C are `[BLOCKED]` on OD-02
(owner approval to switch the integration path), A7.2 is **NOT remediated** in this programme.
`PRE-07` is accordingly **BLOCKED**, not PASS.

## 5. Workstream D (pre-existing) — region discovery `[SRC]` `[TEST]`

`[SRC]` `RegionManager.refresh` already steps a resumable `RegionDiscoveryJob`
(`job.step(discoveryNodeBudget, discoveryEdgeBudget)`, 4096 nodes / 16384 edges) and retains the
previous published snapshot until atomic commit. The programme additionally wires this work into the
scheduler (`TickBudget.record(REGION_DISCOVERY, nodes+edges)`). See `D_RESUMABLE_REGION_REBUILD_REPORT.md`.

## 6. Bound ledger (per recurring subsystem)

| Subsystem | Per-tick bound after this programme | Source |
|-----------|-------------------------------------|--------|
| Substrate integration | **unbounded** (candidate scan) — B/OD-02 | `[BLOCKED]` |
| Global tension metrics | O(1) deltas | `[SRC]` |
| Region discovery | 4096 nodes + 16384 edges per step, across ticks | `[SRC]` |
| Region diagnostics | 512 entries/tick, resumable | `[SRC]` |
| Interpretation | **unbounded** — C/B | `[BLOCKED]` |
| Ecological actuators | 1 dispatch per interpreted chunk | `[SRC]` |
| Wraith spawning | 64 evaluated + 256 rebuild-step positions/tick | `[SRC]` |
| Serpent spawning | 1 presence refresh per cadence | `[SRC]` |
| Retention/archival | bounded `step(budget)` engine (unwired) | `[SRC]` `[TEST]` |

## 7. Acceptance

| Criterion | Status |
|-----------|--------|
| PRE-06 wraith spawning no longer performs unbounded full-state scans | **PASS** |
| PRE-07 interpretation no longer performs unbounded full-state scans | **BLOCKED** (B/C, OD-02) |
| PRE-08 region diagnostics no longer performs unbounded full-state scans | **PASS** |
| PRE-09 other recurring unbounded traversals inventoried and resolved | **PARTIAL** — inventoried (full inventory); #5/#1 remain blocked |

## 8. Limitations

- The frozen-reference O(N) copy residual per bounded cycle remains (documented).
- Interpretation and integration candidate collection remain full-state scans pending B/C.
- `[RUNTIME-UNVERIFIED]` — no live behaviour exercised.
