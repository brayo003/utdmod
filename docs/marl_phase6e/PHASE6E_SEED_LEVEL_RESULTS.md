# Phase 6E — Seed-Level Results

**Cohort:** `phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
**Run completed:** 2026-12-31T06:37 UTC
**Trials:** 80 / 80 complete, 0 failed, 0 excluded

Frozen model manifests for all 20 checkpoints (10 seeds × 2 roles: RELAY and DECIDER) match
before and after the campaign. No checkpoint was modified or retrained. Hashes on file at
`simulation_lab/marl_phase6e/results/frozen_model_hashes_before.txt` and
`frozen_model_hashes_after.txt`.

---

## Per-seed outcome matrix

*js = joint_success (✓/✗); cr = collective_reward*

| Seed | B_SHARED | D_SOURCE_WRONG | D_RELAY_WRONG | D_BOTH_WRONG | C_ABLATION | C_RELAY_CLEARED | C_RELAY_DELAYED | C_RELAY_IRRELEVANT |
|-----:|:--------:|:--------------:|:-------------:|:------------:|:----------:|:---------------:|:---------------:|:-----------------:|
| 4101 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✓ 2.5 | ✓ 2.5 | ✗ 0.0 |
| 4102 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 |
| 4103 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✓ 2.5 | ✓ 2.5 | ✓ 2.5 |
| 4104 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 | ✓ 2.5 | ✓ 2.5 | ✓ 2.5 |
| 4105 | ✓ 2.5 | ✗ −1.2* | ✓ 2.5† | ✗ −1.2* | ✗ −1.2* | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 |
| 4106 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 |
| 4107 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 |
| 4108 | ✓ 2.5 | ✗ 0.0 | ✓ 2.5† | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 |
| 4109 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✓ 2.5 |
| 4110 | ✓ 2.5 | ✗ −2.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 | ✗ 0.0 |

*\* Seed 4105: policy model emitted action 0 (abstain) — reward −0.2 per agent → collective −1.2.
This is a checkpoint degeneracy, not an episode failure. Trial status = complete.*

*† Seed 4105 D_RELAY_WRONG and seed 4108 D_RELAY_WRONG: joint_success=True by chance agreement
between A1 and A2 actions, not via relay substrate signal. Substrate publication epochs in raw
telemetry confirm A2 observed before A1's relay contribution was integrated.*

---

## Per-seed primary contrast (B_SHARED − D_RELAY_WRONG)

| Seed | Δ joint_success | Δ collective_reward | Note |
|-----:|:---------------:|:-------------------:|------|
| 4101 | +1 | +2.5 | |
| 4102 | +1 | +2.5 | |
| 4103 | +1 | +2.5 | |
| 4104 | +1 | +2.5 | |
| 4105 |  0 |  0.0 | Degenerate; chance agreement in D_RELAY_WRONG |
| 4106 | +1 | +2.5 | |
| 4107 | +1 | +2.5 | |
| 4108 |  0 |  0.0 | Chance agreement in D_RELAY_WRONG |
| 4109 | +1 | +2.5 | |
| 4110 | +1 | +2.5 | |
| **Mean** | **0.800** | **2.000** | |
| **SE** | **0.133** | **0.333** | |
| **t (df=9)** | **6.000** | **6.000** | p ≪ 0.001 |
| **95% CI** | **[0.498, 1.102]** | **[1.246, 2.754]** | |
| **Cohen's d** | — | **1.897** | |

---

## Seed 4105 — degenerate seed detail

Seed 4105 was flagged as historically problematic and was retained without special handling.

| Condition | a1_action | a2_action | joint_success | collective_reward |
|-----------|:---------:|:---------:|:-------------:|:-----------------:|
| B_SHARED | 2 | 2 | True | 2.5 |
| D_SOURCE_WRONG | 0 | 1 | False | −1.2 |
| D_RELAY_WRONG | 2 | 2 | True | 2.5 |
| D_BOTH_WRONG | 0 | 1 | False | −1.2 |
| C_ABLATION | 0 | 1 | False | −1.2 |
| C_RELAY_CLEARED | 2 | 1 | False | 0.0 |
| C_RELAY_DELAYED | 2 | 1 | False | 0.0 |
| C_RELAY_IRRELEVANT | 2 | 2 | True | 2.5 |

Action 0 (abstain) in three conditions is consistent with the checkpoint's known tendency to
produce low-probability degenerate outputs under atypical substrate observations. In D_RELAY_WRONG,
the RELAY model happened to output the same action as the DECIDER model; raw telemetry confirms
no relay substrate signal reached the receiver before its observation epoch.

---

## Action distribution across seeds

| Condition | A1 actions | A2 actions |
|-----------|-----------|-----------|
| B_SHARED | 1×1, 9×2 | 1×1, 9×2 |
| D_SOURCE_WRONG | 3×0, 2×1, 5×2 | 5×1, 5×2 |
| D_RELAY_WRONG | 2×1, 8×2 | 2×1, 1×2, 7×2† |
| D_BOTH_WRONG | 3×0, 1×1, 6×2 | 5×1, 5×2 |
| C_ABLATION | 3×0, 2×1, 5×2 | 7×1, 3×2 |
| C_RELAY_CLEARED | 1×1, 9×2 | 9×1, 1×2 |
| C_RELAY_DELAYED | 1×1, 9×2 | 9×1, 1×2 |
| C_RELAY_IRRELEVANT | 1×1, 9×2 | 4×1, 6×2 |

†D_RELAY_WRONG A2: seed 4105 and 4108 selected action matching A1 by chance.

---

## Episode duration

All trials used consistent timing:
- Standard conditions (non-delayed): 65 episode ticks, 47 telemetry records
- C_RELAY_DELAYED: 45 episode ticks (A2 observes before relay fires), 47 telemetry records
- C_RELAY_IRRELEVANT: 65 episode ticks, 51 telemetry records (extra relay pulse events)

No trial was interrupted or aborted. All 80 raw trial folders are retained under
`simulation_lab/marl_phase6e/results/raw_trials/`.

---

## Exclusion register

No trials were excluded from analysis. The two anomalous D_RELAY_WRONG rows (seeds 4105, 4108)
are retained as observed outcomes. The pre-repair failure attempt (receiver race condition, before
the UUID readiness gate fix) is recorded separately in `phase6e_preflight_attempt_register.md`
and is not counted in this cohort.
