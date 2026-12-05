# S4-G / S4-F / S4-D — Lifecycle, dimension isolation, scheduler

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 2, server-observable)
**Date:** 2026-12-05
**World:** `world_run1_s3b`, region identity=1 (overworld)
**Evidence:** LIVE OBSERVED (RCON + server log)
**Raw:** `RAW/S4G_live_census_20261205.txt`

## S4-G — Chunk lifecycle and dimension isolation
### Observed
- `forceload query` → **no force-loaded chunks**. Yet the region continued to be processed
  (see S4-A). UTD does not rely on vanilla force-load.
- Dimension-scoped execution does **not** scope the UTD command surface:
  - `execute in minecraft:the_nether run utdserver regions` → reports the **overworld**
    region (identity=1, world=minecraft:overworld).
  - `execute in minecraft:the_end run utdserver regions` → same overworld region.
  → `[UTD-REGION]`/`utdserver regions` report overworld/global state regardless of the
  executing dimension context. There is **no** per-dimension region listing exposed here.
- Only one dimension (overworld) has a UTD region; nether/end have none.

### Verdict: **PARTIAL / INCONCLUSIVE**
- "No cross-dimension contamination" **cannot be established**: no second-dimension region
  exists to test against, and the command surface does not surface per-dimension state.
- "Chunk unload/load during an epoch" **not exercised** (no epoch identifiers available; see S4-F).
- Class: **E (observability limitation)** + **D (reachability: no second-dimension region)**.

## S4-F — Active integration and interpretation lifecycle
### Observed
- `[UTD-ECOLOGY] registered=true`, scheduler clearly active: `region_steps=127839`,
  `selection_cycle_rollovers=51133`, counters advancing every sample.
- **Integration/scheduler telemetry IS emitted**, at periodic cadence:
  - `[FIELD]tick=…GlobalT=…Regions=1LargestRegion=5StormChunks=0FracturedChunks=0AverageRegionMaturity=…TotalRegionContribution=…` — every 20 ticks (25 700 lines over the run).
  - `[ECOLOGY-RUNTIME] registered=true regionSteps=…regionsProcessed=…regionalUpdates=…localUpdates=…blocksApplied=…regions=1 identity=1 state=… stage=HEALTHY T=… breakdown=Breakdown[forestry,mining,fire,construction,hunting,farming]` — every 60 s.
  - `[REGION_RECOVERING] region=1 state=DORMANT avg=… maturity=… stress=0`.
- **Interpretation layer IS observable** — the `[RESEARCH_OBSERVER]` layer emits live inferences:
  - "Repeated oscillations observed across the field; system showing cyclical dynamics." (×12 840)
  - "Field depth increasing steadily in Region 1. Long-term substrate restructuring underway." (×3 564)
  - "Previously active region 1 recovering while retaining historical memory." (×2 592)
  - "Oscillation inferred at tick N" (per-event).
- **No** `ProductionEpochScheduler` explicit epoch/backlog/abort lines: `grep` for
  `epoch|scheduler|backlog|abort|commit` returns nothing.

### Verdict: **PARTIAL PASS (scheduler + interpretation observed; epoch internals unobservable)**
- Item 1 (scheduler initialized): **SUPPORTED** — continuous `[FIELD]`/`[ECOLOGY-RUNTIME]` cadence.
- Item 4 (observe an active interpretation job): **SUPPORTED** — `[RESEARCH_OBSERVER]` inferences above.
- Items 3 and 10 (explicit **epoch** observation; backlog/abort diagnostics): **NOT satisable** —
  no epoch-level telemetry is emitted. Class **E** for those sub-items.
- Item 2 (synchronous fallback not silently handling integration): not distinguishable from logs.

### Raw
`RAW/S4F_telemetry_samples.txt` (tag census + `[FIELD]`/`[REGION_RECOVERING]`/`[ECOLOGY-RUNTIME]`/`[RESEARCH_OBSERVER]` samples).

## S4-D — Restart during pending work
### Observed
- A clean restart under active load was performed in batch 1 (S4-B):
  state and history (trees=5, mined=100) survived; no region reverted to default; the next
  epoch state was coherent. Autosave is atomic and frequent (85 `atomic_save_ok` in ~1.5 h,
  `[UTD-PERSIST]` ~1341–1354 bytes).
- However there is **no way to confirm an in-flight epoch** at shutdown (no epoch telemetry),
  so "restart during *pending* work" cannot be demonstrated to have actually caught pending work.

### Verdict: **INCONCLUSIVE**
Coherent restart under load is observed (supports robustness), but the specific "a partially
committed epoch is not restored" claim cannot be tested because epoch commit is not observable.

## Overall for this group
Three clear items surfaced: (1) the UTD command surface is **not dimension-scoped**;
(2) the scheduler and the `[RESEARCH_OBSERVER]` **interpretation** layer both emit live
telemetry, so those parts of S4-F are **observable**; but (3) **no explicit epoch-level
telemetry** (epoch id / backlog / abort / commit) is emitted, which blocks S4-F item 3/10
and part of S4-G/D. All are evidence-class findings, not code changes.
