# DIFFERENTIAL_TEST_PLAN

Workstream: **EPOCH_SLICED_INTEGRATION**
Status: `[SRC]` plan. Executed harness results are in `DIFFERENTIAL_RESULTS.md`.

Mission §6 mandates an isolated headless differential comparison between the proposed epoch-sliced
scheduler and the unmodified full-scan reference, **before** any production switch. This document
defines that experiment.

---

## 1. Non-negotiable constraints

- Production integration path is **not modified** during this stage. `[SRC]`
- Both implementations receive identical: initial substrate states, chunk positions and loaded
  membership, perturbation inputs and timing, logical integration epochs, neighbour topology, region
  configuration, ecological configuration, and seeds. `[SRC]`
- The full-scan reference remains available and unmodified for comparison. `[SRC]`
- No Minecraft client/server is launched; no world is loaded; B-27 remains unauthorized. `[SRC]`

---

## 2. Harness architecture

New isolated headless classes in the `reference` source set
(`simulation_lab/reference/java/com/utdmod/reference/epoch/`):

- `EpochSlicedScheduler` — the experimental scheduler. Owns an `IntegrationEpoch` plus an
  `EpochInputSnapshot`; exposes `slice(budget)` and `commitIfComplete()`.
- `EpochSlicedDifferentialHarness` — drives both paths over one scenario and compares trajectories.

The scheduler reuses the production classes (`ChunkTensionData`, `IntegrationEpoch`, `SubstrateState`,
`SpatialStencil`, `SubstrateTransport`, `RegionalBaseline`, `EndogenousCoupling`) and replicates the
**exact** body of `computeNextSubstrateState` with live reads replaced by frozen inputs. When the
scheduler uses a single full slice, its output is asserted bit-identical to
`ChunkTensionData.integrateAllSubstrateStates` (the reference). This self-check proves the replica is
faithful before any sliced comparison is trusted.

The headless `ServerWorld` adapter (`OracleWorld`) is reused from
`DirtyQueueDivergenceHarness` (constructor-bypassed via `Unsafe`, overrides `isChunkLoaded`,
`getPersistentStateManager`, `getTime`).

---

## 3. Reference definition

**Reference (`FULL`)** `[SRC]`: per logical step,
`data.integrateAllSubstrateStates(world, collectLoadedIntegrationCandidates(isLoaded))` — the exact
production path (single-slice epoch, commit in the same call).

The scenario grid: 576 chunks (24×24), entire grid loaded; 60 logical steps; tick per step = 5.

---

## 4. Scheduler under test — variants

| Variant | Slice budget per tick | Purpose |
|---|---|---|
| `SLICED_FULL` | ≥ candidates (one slice) | **Anchor A** — must be bit-identical to `FULL`. |
| `SLICED_4` | ⌈candidates/4⌉ (≈4 ticks/epoch) | Anchor B — keep-up slicing. |
| `SLICED_10` | ⌈candidates/10⌉ (≈10 ticks/epoch) | Deliberate backlog: cadence < 5-tick window. |

All sliced variants freeze inputs at epoch start (`EpochInputSnapshot`). `SLICED_FULL` proves the
freeze is behaviour-neutral; `SLICED_4`/`SLICED_10` test bounding.

To keep the scheduler's wall clock aligned with the reference (so that a "keep-up" run is
comparable step-for-step), the harness advances the server tick by 5 per logical step and, within a
step, runs the scheduler for 5 sub-ticks of `budget` work each; a step's commit is attributed to the
step in which it began. `SLICED_10` will not finish within 5 sub-ticks → backlog forms → measurable
step lag.

---

## 5. Scenarios

**Seven baseline scenarios** (identical to the existing dirty-queue experiment, baseline for
reproducibility):

1. `sparse` — a handful of separated impulses.
2. `dense` — many chunks perturbed across the whole grid.
3. `coupled` — one contiguous 5×5 block perturbed at once.
4. `boundary` — impulses on the grid edge.
5. `multi_region` — two separated clusters.
6. `dormant` — perturbed early, then left to relax.
7. `repeated` — the same chunk hammered across the run.

**Added cases** (mission §6):

8. `continuous` — impulses applied every step to a moving region (perturbation during in-progress
   epoch).
9. `multi_mutation_same_chunk` — several impulses to the same chunk within one epoch.
10. `neighbour_change` — impulses that change a chunk's neighbours mid-run.
11. `load_unload` — a subregion toggled loaded/unloaded during the run.
12. `interrupt_recovery` — an epoch force-aborted mid-staging, then the scheduler recovers.
13. `backlog_catchup` — an artificially large budget deficit, then recovery.
14. `region_boundary` — impulses straddling region boundaries.
15. `split_merge` — two clusters approaching/merging then separating.
16. `succession` — long low-level forcing to exercise memory/depth accumulation.
17. `actuator_eligibility` — strong sustained forcing to push chunks toward actuator thresholds.

---

## 6. Outputs compared (mission §6)

Per comparable chunk, per logical step, per variable:

- **Substrate**: Activation (A), Memory (M), Depth (D), Baseline (B), Structural Resistance (S).
- **Dynamics**: Transport, local tension.
- **Spatial**: neighbour interactions via stencil sign (captured through the above fields).
- **Regions / ecology**: whether downstream discrete decisions differ — captured as the
  Classification/state-threshold crossing count derived from local tension (a proxy for
  actuator eligibility; no live actuator is invoked headless).

Recorded metrics:

- maximum absolute error, mean absolute error, RMS error;
- accumulated trajectory deviation;
- number and proportion of divergent chunks;
- first step at which divergence occurs;
- whether differences persist, accumulate or disappear;
- whether downstream discrete decisions differ.

Full **per-step time-series** CSV is preserved (not only final values).

---

## 7. Machine-readable outputs

- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_diff_timeseries.csv`
- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_diff_summary.csv`
- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_diff_performance.csv`
- `analysis/EPOCH_SLICED_INTEGRATION/data/epoch_scheduler_selfcheck.csv`

---

## 8. Acceptance principle

Per mission §6: **no numerical tolerance is invented.** The first question is whether the scheduler
*reproduces* the reference under identical logical conditions.

- If `SLICED_FULL` and `SLICED_4` (keep-up) produce **zero** difference on every variable at every
  step, equivalence is established for the keep-up regime.
- If a keep-up run diverges, the exact source is identified (input-freeze vs slicing) and the design
  is revised.
- `SLICED_10` (deliberate backlog) is **expected** to diverge in wall-clock alignment; this is a
  *temporal* result, reported as a cadence limitation, not a numerical drift.

If equivalence is impossible under the scheduling model, that is reported plainly and no PASS is
forced.
