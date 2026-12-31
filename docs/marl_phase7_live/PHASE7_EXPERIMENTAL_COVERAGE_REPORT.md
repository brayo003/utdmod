# Phase 7 — Experimental Coverage Report

**Date:** 2026-12-31
**Run ID:** `20261231T111921Z`
**Cohort:** `phase7_fabric_cohort_seed_level_20261231T111921Z.csv` — 80 adjudicated complete trials (10 seeds × 8 conditions)

## 1. Condition coverage matrix

All eight corrected Task D conditions were executed on fresh disposable Fabric worlds through
the production coordinator and independently audited.

| Condition | Source geometry | Relay geometry | Verification | Coverage | Cohort result |
|---|---:|---:|---|---:|---:|
| B_SHARED | Correct source | Correct relay selected site | A2 sees relay publication | 10/10 | joint_success 10/10 |
| D_SOURCE_WRONG | Wrong source (opposite site) | Correct relay selected site | Matched counts/timing/magnitude | 10/10 | joint_success 0/10 |
| D_RELAY_WRONG | Correct source | Wrong relay (opposite site) | Matched counts/timing/magnitude | 10/10 | joint_success 2/10* |
| D_BOTH_WRONG | Wrong source | Wrong relay | Matched counts/timing/magnitude | 10/10 | joint_success 0/10 |
| C_ABLATION | Correct source | Relay contribution disabled (applied=false) | Explicit control | 10/10 | joint_success 3/10 |
| C_RELAY_CLEARED | Correct source | Relay acts; A2 controlled zero override | Explicit controlled_override | 10/10 | joint_success 3/10 |
| C_RELAY_DELAYED | Correct source | Relay publication after A2 observation | Ordering verified | 10/10 | joint_success 3/10 |
| C_RELAY_IRRELEVANT | Correct source | Symmetric 2+2 across both relay sites | Balanced 4/4 counts verified | 10/10 | joint_success 6/10 |

*Seeds 4105 and 4108 achieved joint_success in D_RELAY_WRONG by chance agreement.

## 2. Seed coverage

| Seed | Conditions run | Status |
|---:|---:|---|
| 4101 | 8 / 8 | ✓ Complete |
| 4102 | 8 / 8 | ✓ Complete |
| 4103 | 8 / 8 | ✓ Complete |
| 4104 | 8 / 8 | ✓ Complete |
| 4105 | 8 / 8 | ✓ Complete (D_BOTH_WRONG replaced) |
| 4106 | 8 / 8 | ✓ Complete |
| 4107 | 8 / 8 | ✓ Complete |
| 4108 | 8 / 8 | ✓ Complete |
| 4109 | 8 / 8 | ✓ Complete |
| 4110 | 8 / 8 | ✓ Complete |

Seed 4105 is included without exclusion. Its D_BOTH_WRONG cell was completed by the preserved
fresh-world replacement `phase7_20261231T111921Z_4105_d_both_wrong_replacement` after a
first-pass startup timeout; all other cells completed in the main run.

## 3. Primary and secondary contrasts

Primary contrast `B_SHARED − D_RELAY_WRONG` collective reward:
mean diff `2.000`, t(`9`)=`5.066`, two-sided p=`0.000592`, 95% CI `[1.246, 2.754]`, Cohen's d_z=`1.569`.
Joint-success mean difference `0.800`, t=`6.000`.

| Contrast | Mean reward diff | t (df=9) | Two-sided p | Holm-adjusted p |
|---|---:|---:|---:|---:|
| B_SHARED − D_SOURCE_WRONG | 2.500 | — | 1.000 | 1.000 |
| B_SHARED − D_RELAY_WRONG | 2.000 | 5.066 | 0.000592 | 0.001184 |
| B_SHARED − D_BOTH_WRONG | 2.500 | — | 1.000 | 1.000 |
| B_SHARED − C_ABLATION | 1.900 | 3.321 | 0.008829 | 0.026457 |
| B_SHARED − C_RELAY_CLEARED | 1.600 | 3.770 | 0.003518 | 0.010554 |
| B_SHARED − C_RELAY_DELAYED | 1.600 | 3.770 | 0.003518 | 0.010554 |
| B_SHARED − C_RELAY_IRRELEVANT | 1.000 | 3.687 | 0.004157 | 0.012470 |

## 4. Additional Phase 7 runtime coverage

- 2×2 Task D × skeleton configuration isolation matrix (`phase7_config_isolation_matrix.json`):
  no cross-enablement, disabled skeleton inert, Task D `start` dual-gated, ordinary chunkinfo
  available in all profiles.
- Restart/telemetry recovery (`phase7_restart_telemetry.json`): graceful outcome persistence,
  trial-ID reuse refusal, hard-kill mid-episode → exactly one `trial_interrupted`
  (`abort_not_resume`) with zero fabricated outcome, subsequent new trial completion.
- Skeleton smoke (`phase7_skeleton_smoke.json`): phase2 inference/validation, recovered schema
  fail-closed HOLD, disabled inert.
- Reduced live validation (`results/live/`): 2 completed live Task D fresh worlds (one with
  client-close/resume) plus 1 live skeleton phase2 probe; no full live 10×8 campaign was run.

## 5. Missing conditions and limitations

- Missing Task D conditions: **none** (all 8 × 10 cells covered).
- One operational first-pass launch failure (seed 4105 D_BOTH_WRONG) and its fresh-world
  replacement are registered; failed launch is not counted as an outcome or zero.
- Live coverage is intentionally reduced and uses seed 4105 (known chance-agreement pair), so it
  validates deployment/protocol rather than live causal contrast.
- Skeleton Arm B is an operational integration check, not a learned-combat performance campaign.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_20261231T111921Z.csv`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`
- `simulation_lab/marl_phase7_live/results/phase7_skeleton_smoke.json`
- `simulation_lab/marl_phase7_live/results/live/`
