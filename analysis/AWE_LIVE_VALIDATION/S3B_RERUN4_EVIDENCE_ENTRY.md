# S3-B RERUN4 — Evidence Entry (ledger reconciliation)

**Status:** Rule N correction **CONFIRMED** live; full S3-B gate **OUTSTANDING**.
S3-B is **not** marked PASS by this entry.

This entry separates the historical S3-B failures from the Rule N correction and
its RERUN4 confirmation, and records the outstanding full-gate validation.

## 1. Historical sequence (preserved, unchanged)

| Stage | Verdict | Evidence |
|---|---|---|
| Original S3-B (original build) | **FAIL — SOURCE-BUG** | `STAGE3/S3-B.md`, `DEFECT_REPORT.md` §A–C. Surface treatment PASS; recovery FAIL (permanent STRAINED latch: `age > 900`, stress 20, lifetime `treesCut >= 28`) |
| Addendum A correction | **FAIL — residual R2** | `STAGE3/S3-B_corrected.md` Part 1. Policy RECOVERY engaged; `visual_restored=0` after ~20,331 ticks |
| R2 transition-zone contrast rule | **FAIL — residual source-bug** | `STAGE3/S3-B_corrected.md` Part 2. Uniform lock; contrast gate never fires; all 7 censuses byte-identical |
| Rule N (spread-into-undisturbed) + RERUN4 | **CONFIRMED FIXED — full gate outstanding** | `S3B_FINAL_VERDICT.md`, `S3B_RERUN4/S3B_RERUN4_REPORT.md` |
| Full-gate validation (fresh cut + independent control) | **PENDING — this task** | `S3B_FINAL_GATE_CLEARANCE/` |

## 2. RERUN4 evidence

| Item | Value |
|---|---|
| Corrected JAR SHA-256 | `d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f` |
| Build id / timestamp | `20261126_201540` / `2026-11-26T20:15:40Z` |
| Git HEAD / branch | `6a997755b235f5bd84590bc8d583b8cd8560973e` / `main` (dirty, pre-existing work preserved) |
| Deployed JARs | `build/libs/` and `runtime/server/mods/` identical (`d952a9c5…`) |
| World identity | `runtime/server/world_s3b_r4` — untouched copy of the preserved degraded S3-B baseline; seed `awe_live_stage3_20261122` |
| Baseline region state | `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` |
| Post-run region state | `020ded07db3e2e042c7045cc411738ab644347c2ba7ba18f80dac508c6bec4f6` |
| Experiment session | `2026-11-27T10-26-55` |
| Semantic session | `2026-11-27T10-27-12` |
| Causal session | `cmt-1795764415136` |
| Boot / final game tick | `982,919` / `1,021,949` (39,030 ticks) |
| Evidence locations | `S3B_RERUN4/` (report, census, logs, baseline, tally), `runtime/server/utd_logs/semantic_telemetry/2026-11-27T10-27-12/`, `runtime/server/utd_logs/causal_mutations/cmt-1795764415136/` |

## 3. RERUN4 result summary

- 2,162 accepted `coarse_dirt → grass_block` mutations; 2,138 distinct columns;
  54 chunks (deep interior).
- `visual_restored=1,978`, `visual_regrown=2,036`, `visual_exposed=0`,
  `visual_dead_bush=0`, `visual_scars=0`.
- Target `(-20,-13)`: coarse **64 → 39**, covers **0 → 16**.
- First ground restoration at tick 2,168; first cover at 3,255.
- `REGION_RECOVERING=2,274`; `REGION_COOLING=0`; stress 20 → 0.

## 4. What RERUN4 does **not** establish

1. It is a **preserved-state** rerun, not a fresh forestry cut with an
   independent control.
2. Acceptance item 5 (recovery within 2,000 ticks of disturbance stopping):
   first ground at 2,168 ticks under the boot-onset proxy — 168 ticks outside.
3. Acceptance item 7 (control unchanged): `(-24,-12)` is a region-1 member, not
   an independent control.
4. Ancient treatment: **NOT OBSERVED** (region maturity 1.06 < 2.25).

These are the outstanding items for the full-gate validation. No acceptance
criterion is weakened by this entry.
