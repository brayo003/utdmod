# A7 — Differential Test Evidence

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## 1. Principle

Spec §11 requires that every production path changed by the programme has a **differential** test
against the previous implementation or an independently defined reference — not only self-consistency.
This document records, per changed path, what differential evidence exists and — honestly — where it
is weak or absent.

## 2. Path-by-path

### 2.1 Region discovery / resumable rebuild (Workstream D) — **STRONG differential** `[TEST]`

`RegionDiscoveryBoundedWorkTest.graphLargerThanTheBudgetCompletesAcrossMultipleSlicesAndMatchesSingleShot`
builds a 70×70 grid (4,900 chunks > the default node budget), drives a `RegionDiscoveryJob` in bounded
slices, and compares `job.commit()` to an independent `runToCompletion()` single-shot walk of the same
snapshot via `assertCommitEquals(...)`. The bounded multi-slice output is **identical** to the
synchronous reference. `[TEST]`

Harness corroboration: `runRegionBoundedDiscovery` →
`BOUNDED-DISCOVERY: refreshes=47 pending_observed=true bounded_regions=1 single_shot_regions=1 equivalent=true` → `PASS`.
`[MEASURED]` (`analysis/POST_G_COMPLETION_PROGRAMME/data/region_bounded_discovery.csv`, sha256
`5e10dc5f…`, unchanged).

### 2.2 Region diagnostics resumable scan (A7.3) — **WEAK differential; documented** `[SRC]` `[TEST]`

The legacy synchronous full-scan method no longer exists (it was replaced in place), so there is no
side-by-side legacy-vs-new differential for diagnostics. Evidence is:
- structural + behavioural: `RegionDiagnosticsBoundedWorkTest` asserts the resumable job, a real finite
  budget, atomic publication (published map only on completion), and no work before the due cadence;
- the aggregation formula itself is unchanged (`RegionSnapshot`/`Agg` derivation carries the same
  thresholds);
- the global AWE-7 numerical digest is unchanged (see §3), which exercises the interpretation/region
  paths but **not** the diagnostics aggregates directly.

**Honest gap:** a direct differential proving the bounded diagnostics aggregates equal the legacy
synchronous aggregates is **not** instrumented. Recommended follow-up: add a headless differential
comparing `RegionDiagnosticsManager` bounded-vs-legacy-synchronous aggregates. Recorded as a
limitation, not a PASS of equivalence.

### 2.3 Wraith candidate rebuild (A7.1) — **WEAK differential; documented** `[SRC]` `[TEST]`

`collectWraithCandidates` (the legacy synchronous full-state rebuild) has been **removed** from
production; it is replaced by `WraithCandidateRebuild`. There is therefore no runtime legacy-vs-new
differential. Evidence is:
- `WraithSpawnBoundingTest` asserts the rebuild is cadence-gated, incremental, budgeted and
  **deterministically ordered** (sorted on `finish()`), and that the per-tick loop uses the budget and
  rotating cursor;
- `SpawnProbabilityTest` continues to cover the spawn-probability shape;
- the previous candidate list keeps being evaluated until the new one completes, so eligibility is
  never partially visible.

**Honest gap:** a differential asserting the incremental rebuild's eligible set is byte-identical to
the legacy synchronous scan's eligible set is not instrumented. Recommended follow-up: a headless
differential over a fixed substrate population. Recorded as a limitation.

### 2.4 Scheduler budget (A6) — **behaviour-preserving by construction** `[SRC]` `[TEST]`

`TickBudget` accounting is non-binding (aggregate ceiling = sum of finite ceilings = 21,313; the
`record(...)` calls never truncate). Differential risk is therefore nil in the current configuration.
`TickBudgetTest` asserts an `UNBOUNDED`/`record` path is never truncated.

### 2.5 Retention (A5) — **differential vs legacy TTL** `[TEST]`

`SubstrateRetentionManagerTest` exercises the new lifecycle against an in-memory context double and
asserts losslessness, determinism and no-accidental-loss. It does not replace `pruneInactive` (which
remains the production path), so there is no production behaviour change to differ against.

### 2.6 Dirty-candidate integration (Workstream B) — **STRONG differential available, switch BLOCKED** `[MEASURED]`

`DirtyQueueDivergenceHarness` compares the existing full-scan integration against the candidate
dirty-queue integration across 7 scenarios × 3 variants, recording candidate-set divergence, missed/
extra updates and per-variable differences. Full detail in `B_OD02_DIVERGENCE_EVIDENCE.md`. The
production switch is `[BLOCKED]` pending OD-02.

## 3. Global numerical differential — AWE-7 digest `[MEASURED]`

`./gradlew runAwe7Validation` was re-run against the current production source (with all A5/A6/A7
wiring in place):
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS integrated_chain=PASS live_minecraft=NOT EXERCISED`.
`analysis/FINAL_PRE_LIVE_CLOSURE/AWE7_ISOLATED_NUMERICAL.csv` sha256
`2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` — **byte-identical** to the
pre-programme AWE-7 evidence (`analysis/AWE7_VALIDATION/numerical.csv`, POST_G manifest entry
`AWE7_ISOLATED_NUMERICAL.csv`). The summary `f4ee705c…` is likewise byte-identical. This demonstrates
the A5/A6/A7c changes are numerically inert for the integrated chain the harness exercises.

## 4. Summary

| Path | Differential strength |
|------|------------------------|
| D region discovery | STRONG (bounded == single-shot commit) |
| A7.3 diagnostics | WEAK — documented gap |
| A7.1 wraith | WEAK — documented gap |
| A6 scheduler | Behaviour-preserving by construction |
| A5 retention | Engine-level tests; no production change |
| B dirty integration | STRONG evidence; production switch BLOCKED (OD-02) |
| Global numeric | AWE-7 digest byte-identical |

`PRE-17` (differential regression passes or approved divergence recorded) is **PARTIAL**: strong where
instrumented; two weak gaps and one owner-blocked path are recorded rather than claimed.
