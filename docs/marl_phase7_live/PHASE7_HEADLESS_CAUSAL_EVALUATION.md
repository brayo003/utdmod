# Phase 7 — Headless Causal Evaluation

**Date:** 2026-12-31
**Run ID:** `20261231T111921Z`
**Cohort:** `phase7_fabric_cohort_seed_level_20261231T111921Z.csv` (80 adjudicated complete trials; 10 seeds × 8 conditions)
**Statistical evidence:** `results/phase7_independent_statistics.json` (independent recalculation from the CSV and raw JSONL)

## 1. Primary contrast: B_SHARED − D_RELAY_WRONG

B_SHARED supplies the correct source and correct action-selected relay geometry.
D_RELAY_WRONG matches source, timing, count and magnitude but directs the relay contribution to
the opposite relay site. The primary outcome is collective reward, paired by frozen model seed;
joint success is reported alongside.

| Seed | B_SHARED js | B_SHARED cr | D_RELAY_WRONG js | D_RELAY_WRONG cr | Δ js | Δ cr |
|---:|:-----------:|:-----------:|:----------------:|:----------------:|:----:|:----:|
| 4101 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4102 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4103 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4104 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4105 | 1 | 2.5 | 1 | 2.5 |  0 |  0.0 |
| 4106 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4107 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4108 | 1 | 2.5 | 1 | 2.5 |  0 |  0.0 |
| 4109 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |
| 4110 | 1 | 2.5 | 0 | 0.0 | +1 | +2.5 |

### Primary paired statistics (df = 9)

| Statistic | Collective reward | Joint success |
|---|---:|---:|
| n seeds | 10 | 10 |
| Mean difference | 2.000 | 0.800 |
| SD of paired differences | 1.247 | 0.447 |
| SE | 0.394 | 0.141 |
| 95% CI | [1.246, 2.754] | [0.498, 1.102] |
| Paired t | 5.066 | 6.000 |
| Two-sided p | 0.000592 | 0.000071 |
| Cohen's d_z | 1.569 | 1.897 |

The confidence interval for collective reward excludes zero and the paired t statistic exceeds
the two-sided t(9) critical value ≈ 2.262. This supports a positive causal effect of correct
relay geometry on collective reward in this controlled fresh-world headless cohort.

### Degenerate/chance-agreement seeds

Seeds 4105 and 4108 are retained without exclusion. In these seeds D_RELAY_WRONG selected the
same action as B_SHARED by chance rather than through relay-mediated substrate information;
their zero paired differences reduce, rather than inflate, the primary contrast. Seed 4105 is
also the seed used for the reduced live paired validation; therefore the live pair cannot
establish the causal contrast.

## 2. All-conditions outcomes

| Condition | n | Joint success | Mean collective reward | SD |
|---|---:|:-----------:|:-------------------:|---:|
| B_SHARED | 10 | 10 / 10 | 2.5 | 0.0 |
| D_SOURCE_WRONG | 10 | 0 / 10 | 0.0 | 0.0 |
| D_RELAY_WRONG | 10 | 2 / 10* | 0.5 | 0.5 |
| D_BOTH_WRONG | 10 | 0 / 10 | 0.0 | 0.0 |
| C_ABLATION | 10 | 3 / 10 | 0.6 | 0.9 |
| C_RELAY_CLEARED | 10 | 3 / 10 | 0.9 | 1.1 |
| C_RELAY_DELAYED | 10 | 3 / 10 | 0.9 | 1.1 |
| C_RELAY_IRRELEVANT | 10 | 6 / 10 | 1.5 | 1.3 |

*Seeds 4105 and 4108 achieved joint_success in D_RELAY_WRONG by chance agreement.

## 3. Secondary contrasts (B_SHARED − condition, paired)

| Contrast | Mean reward diff | SE | t | Two-sided p | Holm-adjusted p | 95% CI |
|---|---:|---:|---:|---:|---:|---:|
| B_SHARED − D_SOURCE_WRONG | 2.500 | 0.000 | — | 1.000 | 1.000 | [2.500, 2.500] |
| B_SHARED − D_RELAY_WRONG | 2.000 | 0.394 | 5.066 | 0.000592 | 0.001184 | [1.246, 2.754] |
| B_SHARED − D_BOTH_WRONG | 2.500 | 0.000 | — | 1.000 | 1.000 | [2.500, 2.500] |
| B_SHARED − C_ABLATION | 1.900 | 0.572 | 3.321 | 0.008829 | 0.026457 | [0.673, 3.127] |
| B_SHARED − C_RELAY_CLEARED | 1.600 | 0.424 | 3.770 | 0.003518 | 0.010554 | [0.703, 2.497] |
| B_SHARED − C_RELAY_DELAYED | 1.600 | 0.424 | 3.770 | 0.003518 | 0.010554 | [0.703, 2.497] |
| B_SHARED − C_RELAY_IRRELEVANT | 1.000 | 0.271 | 3.687 | 0.004157 | 0.012470 | [0.418, 1.582] |

Holm–Bonferroni adjustment covers the seven secondary contrasts. Full per-seed paired
differences, objective/world-change contrasts and raw checks are in the independent
statistics JSON.

## 4. Causal pathway verification

- All 80 adjudicated trials executed through the production Fabric server coordinator on fresh
  worlds; the independent audit matched 80 raw JSONL files and 80 server logs, with 0 raw
  errors.
- Every trial had exactly two observations (A1/A2), two decisions (RELAY/DECIDER), one
  `outcome`, and one `action_executed`; all 80 outcomes report `actual_objective_completed=true`
  and `actual_world_changed=true`.
- Decision inputs equal independently logged 10-D observations, observations contain no
  `hidden_bit`, and effective actions equal outcome actions.
- A0 producer contributions satisfy the condition-specific target/count/application contract and
  publication ordering; relay contributions/publications satisfy timing and geometry contracts.
- `C_RELAY_CLEARED` is the only condition with a controlled observation override, and
  `C_ABLATION` contributions are explicitly `applied=false`.
- `C_RELAY_DELAYED` contributions occur after A2's observation epoch; ordering verified.

## 5. Reproducibility and limitations

- Phase 7 compared against Phase 6E: 80 / 80 common seed-condition pairs matched exactly
  across the audited outcome/telemetry fields.
- One first-pass trial cell (seed 4105 D_BOTH_WRONG) failed to start within the server-startup
  timeout and was replaced by a fresh-world same-condition trial. The failure is preserved and
  not counted as an outcome/zero; the adjudicated cohort has 80 complete trials.
- All trials used fresh disposable worlds with no prior substrate history. Results apply to the
  controlled fresh-world protocol; persistent-world live state may differ.
- The skeleton controller was disabled during all Task D cohort trials to avoid ambient
  substrate contamination. Its separate operational validation is reported in
  `PHASE7_SKELETON_INTEGRATION_REPORT.md`.
- No policy was retrained; all 20 frozen model checkpoint hashes matched before/after.
- Live validation was reduced and used seed 4105 (a chance-agreement live pair), so no live
  causal claim is made.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/phase7_fabric_cohort_seed_level_20261231T111921Z.csv`
- `simulation_lab/marl_phase7_live/results/phase7_independent_statistics.json`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json/.txt`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/phase7_master_events.jsonl`
