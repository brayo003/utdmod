# Phase 7 — Headless Integration Report

**Date:** 2026-12-31
**Run ID:** `20261231T111921Z`
**Adjudicated seed-level CSV:** `phase7_fabric_cohort_seed_level_20261231T111921Z.csv` (79/80 first-pass complete; 1 replacement added)
**CSV SHA-256:** `pending` (will be updated after cohort completion)
**Live denominator:** 2 completed live Task D fresh worlds + 1 live skeleton probe; reduced live validation

## 1. Scope and execution outcome

A fresh 80-trial production-path cohort was executed on the disposable Fabric server
`/tmp/utd-marl-phase7-server` using the Phase 7 built artifact. Each planned trial ran in its
own JVM and unique fresh `level-name` at fixed disposable level seed `6819006`, with Task D
enabled/activation/telemetry enabled and the skeleton controller disabled.

- **Planned trial cells:** 80 (10 seeds 4101–4110 × 8 Task D conditions).
- **First-pass completed trials:** 79 / 80.
- **First-pass failed launch:** 1 — seed `4105` `D_BOTH_WRONG` (`phase7_20261231T111921Z_4105_d_both_wrong`) failed before trial initialization with `RuntimeError: server exited 143` / server startup timed out. Its original CSV row and failed server log are preserved. It is not counted as an outcome or as zero.
- **Adjudicated replacement:** `phase7_20261231T111921Z_4105_d_both_wrong_replacement` re-ran the same seed/condition on a new fresh disposable world. Replacement outcome: `a1_action=2`, `a2_action=2`, `collective_reward=2.5`, `joint_success=true`, `actual_objective_completed=true`, `actual_world_changed=true`.
- **Adjudicated complete rows:** 80 / 80; 80 unique seed-condition pairs; no other failure or exclusion. The replacement is recorded in `results/phase7_cohort_replacement_20261231T111921Z_4105_d_both_wrong.json` and the original first-pass CSV/log remain intact.

## 2. Independent audit results

`verify_phase7_cohort.py` independently re-read the adjudicated CSV and all matching raw trial
JSONL files (no reliance on the runner's summary):

- `expected_80_pairs`: 80 / 80
- `complete_rows`: 80 / 80
- raw JSONL files matched to CSV trials: 80 / 80
- matching server logs: 80 / 80; all contain `Done (`: `true`
- raw audit errors: 0
- independent raw checks: all outcome/telemetry field equalities verified, exactly one `action_executed` per trial matching outcome objective/world flags, unique sequence numbers, and server-log completion.

## 3. Phase 6E reproducibility comparison

Against Phase 6E `phase6e_fabric_cohort_seed_level_20261231T013928Z.csv` (SHA-256
`pending`): common seed-condition pairs compared: 80 / 80; exact match across all compared
outcome/telemetry fields: 80 / 80. This is a fresh Phase 7 execution, not a copy of Phase 6E:
the run used a new artifact build, new disposable worlds, new trial IDs and a replacement
fresh-world cell for the one startup failure. Matching the frozen-model outcomes/telemetry
exactly supports reproducibility of the Phase 6E causal result.

## 4. Primary causal result (summary)

Primary paired contrast `B_SHARED − D_RELAY_WRONG`: mean collective-reward difference
from the full 10-seed cohort; joint-success difference. Full tables in
`PHASE7_HEADLESS_CAUSAL_EVALUATION.md` and `PHASE7_SEED_LEVEL_RESULTS.md`.

## 5. Evidence classification

| Level | Status |
|---|---|
| Implemented | ✓ Existing production Task D path; no product code change required in Phase 7 |
| Compiled | ✓ `./gradlew build`, 1782 tests passed |
| Disposable Fabric server | ✓ 80 adjudicated complete trials |
| Independent raw-file audit | ✓ 0 errors; 80 raw files matched |
| Phase 6E exact outcome reproduction | ✓ 80 / 80 pairs |
| One operational startup failure | Recorded, preserved, and adjudicated by a fresh-world replacement; not counted as zero |
| Live client protocol | Covered separately in `PHASE7_GAMEPLAY_PROTOCOL_REPORT.md` (reduced live denominator) |

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_20261231T111921Z.csv`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json` and `.txt`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
- `simulation_lab/marl_phase7_live/results/phase7_master_events.jsonl`
- `simulation_lab/marl_phase7_live/results/{replacement_json}`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/server_logs/`
- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_20261231T111921Z.csv`
- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_run_20261231T111921Z.txt`
