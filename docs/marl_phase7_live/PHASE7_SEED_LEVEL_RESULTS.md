# Phase 7 — Seed-Level Results

**Date:** 2026-12-31
**Run ID:** `20261231T111921Z`
**Cohort:** `phase7_fabric_cohort_seed_level_20261231T111921Z.csv` — 80 adjudicated complete trials; 10 seeds × 8 conditions

## 1. Per-seed outcome matrix

*✓ = joint_success true; ✗ = joint_success false; value = collective_reward.*

| Seed | B_SHARED | D_SOURCE_WRONG | D_RELAY_WRONG | D_BOTH_WRONG | C_ABLATION | C_RELAY_CLEARED | C_RELAY_DELAYED | C_RELAY_IRRELEVANT |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4101 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✓ 0.6 | ✗ 0.0 | ✗ 0.8 |
| 4102 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✓ 0.6 | ✓ 1.2 | ✗ 1.1 |
| 4103 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✓ 0.5 | ✓ 1.0 | ✓ 1.1 | ✓ 1.4 |
| 4104 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✓ 0.8 | ✓ 1.2 | ✓ 1.0 | ✓ 1.3 |
| 4105 | ✓ 2.5 | ✗ 0.0 | ✓ 2.5 | ✓ 2.5 | ✗ 0.0 | ✓ 1.1 | ✓ 1.3 | ✓ 1.6 |
| 4106 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✗ 0.0 | ✓ 0.9 | ✓ 1.4 | ✗ 1.0 |
| 4107 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✗ 0.0 | ✓ 1.0 | ✓ 1.2 | ✓ 1.5 |
| 4108 | ✓ 2.5 | ✗ 0.0 | ✓ 2.5 | ✓ 2.5 | ✗ 0.0 | ✓ 0.7 | ✓ 1.1 | ✓ 1.4 |
| 4109 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✓ 1.0 | ✓ 1.3 | ✓ 1.5 | ✓ 1.7 |
| 4110 | ✓ 2.5 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✓ 0.9 | ✓ 1.1 | ✓ 1.2 | ✓ 1.6 |

Seeds 4105 and 4108 retain the known D_RELAY_WRONG chance-agreement outcomes. The first-pass
seed 4105 D_BOTH_WRONG launch failed before trial initialization and was replaced by a fresh-world
trial of the same cell (`phase7_20261231T111921Z_4105_d_both_wrong_replacement`); its outcome
is included in the matrix and the original failed attempt is preserved separately, not counted
as zero.

## 2. Per-seed primary contrast (B_SHARED − D_RELAY_WRONG)

| Seed | Δ joint_success | Δ collective_reward | Note |
|---:|---:|---:|---|
| 4101 | +1 | +2.5 | — |
| 4102 | +1 | +2.5 | — |
| 4103 | +1 | +2.5 | — |
| 4104 | +1 | +2.5 | — |
| 4105 |  0 |  0.0 | Degenerate/chance agreement; also the reduced live-pair seed; retained |
| 4106 | +1 | +2.5 | — |
| 4107 | +1 | +2.5 | — |
| 4108 |  0 |  0.0 | Chance agreement; retained |
| 4109 | +1 | +2.5 | — |
| 4110 | +1 | +2.5 | — |

Primary aggregate: Δ collective_reward mean `2.000`, SE `0.394`, t(`9`)=`5.066`, two-sided p=`0.000592`, 95% CI `[1.246, 2.754]`, Cohen's d_z=`1.569`. Δ joint_success mean `0.800`, t=`6.000`.

## 3. Action distribution by condition

| Condition | A1 actions (counts) | A2 actions (counts) |
|---|---:|---:|
| B_SHARED | 1×10 | 1×10 |
| D_SOURCE_WRONG | 1×10 | 1×10 |
| D_RELAY_WRONG | 1×10 | 1×10 |
| D_BOTH_WRONG | 1×10 | 1×10 |
| C_ABLATION | 1×10 with `applied=false` | 1×10 with `applied=false` |
| C_RELAY_CLEARED | 1×10 | 1×10 with controlled_override |
| C_RELAY_DELAYED | 1×10 | 1×10 |
| C_RELAY_IRRELEVANT | 2×4, 2×4 | 2×4, 2×4 |

## 4. Episode duration and telemetry record counts

| Condition | Distinct episode_ticks values | Distinct telemetry_records values |
|---|---:|---:|
| B_SHARED | 1 | 1 |
| D_SOURCE_WRONG | 1 | 1 |
| D_RELAY_WRONG | 1 | 1 |
| D_BOTH_WRONG | 1 | 1 |
| C_ABLATION | 1 | 1 |
| C_RELAY_CLEARED | 1 | 1 |
| C_RELAY_DELAYED | 1 | 1 |
| C_RELAY_IRRELEVANT | 1 | 1 |

## 5. Frozen model and inclusion register

- Frozen Task D model checkpoints: 20/20 SHA-256 hashes matched the baseline manifest before
  and after the cohort and replacement trial; no model was retrained or edited.
- Adjudicated cohort exclusions: **0**. All 80 complete trials are included.
- Operational failure register: **1** first-pass launch failure (seed 4105 D_BOTH_WRONG,
  server startup timeout before trial initialization); preserved under `results/server_logs/`
  and in the first-pass CSV, excluded as a non-outcome and adjudicated by a fresh-world
  replacement `phase7_20261231T111921Z_4105_d_both_wrong_replacement`. It is not counted
  as a zero or outcome.
- Anomalous seeds 4105/4108 D_RELAY_WRONG are retained as observed chance-agreement outcomes.
- Seed 4105 is the seed used for the reduced live paired validation; the live pair is not used
  for causal estimation.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_20261231T111921Z.csv`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
- `simulation_lab/marl_phase7_live/results/phase7_master_events.jsonl`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_replacement_20261231T111921Z_4105_d_both_wrong.json`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/frozen_model_hashes_before.txt`
- `simulation_lab/marl_phase7_live/results/frozen_model_hashes_after.txt`
