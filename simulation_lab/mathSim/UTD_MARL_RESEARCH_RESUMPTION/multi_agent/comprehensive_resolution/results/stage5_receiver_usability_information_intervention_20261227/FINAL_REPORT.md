# Stage 5 — Receiver Usability-Information Intervention Experiment Report

**Experiment ID:** `stage5_receiver_usability_information_intervention_20261227`  
**Date:** 2026-12-27  
**Verdict:** `USABILITY_INFORMATION_UTILITY_NOT_SUPPORTED`  
**Scope:** Narrow controlled receiver observation intervention on the frozen pilot-v2 platform. No substrate/reward/action/training redesign; **Stage 5 Gate C remains NOT PASSED**.

## Executive summary

B primary seed mean (0.000000) did not exceed both A (0.000000) and C (0.000000); pre-registered support rule fails.

- Preflight: all 5 intervention checks passed; event-accounting synthetic + historical raw checks passed before main run (True).
- Execution: 20/20 training runs and 20/20 evaluation runs completed; 160 evaluation episodes / 128000 steps.
- New raw evaluation trace recomputation check: 160/160 episodes matched stored event accounting exactly.
- No existing source file, substrate parameter, reward coefficient, historical checkpoint, historical raw record, or prior audit directory was modified.

## 1. Question and pre-registered design

Primary hypothesis: giving the receiver an explicit decision-time target-usability bit (B) improves usable-target harvesting over the unmodified observation (A) and a matched shuffled-usability control (C) consistently across matched seeds.

| Condition | Role | Extra feature | Obs dim | Preprocessing |
|---|---|---|---:|---|
| `A_CURRENT` | CURRENT unmodified observation control | none | 32 | log |
| `B_USABILITY_INFORMATION` | USABILITY-INFORMATION intervention | pre-step target usable bit (A<0.01 & M>0.1) | 33 | log |
| `C_SHUFFLED_USABILITY_CONTROL` | SHUFFLED-USABILITY-CONTROL | fixed-marginal shuffled Bernoulli bit, p=0.89375, k=715/800 | 33 | log |
| `D_PRIVILEGED_REFERENCE` | PRIVILEGED-REFERENCE reproducing existing privileged implementation/access | existing target delta/distance/position privileged observation | 32 | identity |

Matched across A/B/C/D: frozen environment/substrate dynamics and snapshots; sender schedule; target generation; reward mode `target_harvest_shaped`; action space; PPO architecture/hyperparameters; 24 training episodes x 800 steps per seed; 5 matched training seeds `[955001..955005]`; deterministic evaluation on held-out `C1v..C8v` at distance 6 for 800 steps (8 episodes/seed). The only architecture adjustment for B/C is the first linear-layer input width 32 -> 33. C is generated reproducibly from a key (split, seed, config, distance) with exact marginal count and no access to actions/state/reward.

Pre-registered primary outcome: **harvest-at-usable-target reward per episode** = episode sum of `harvest_credited` on steps with `action==HARVEST`, pre-decision receiver at target, and pre-step target state `A<0.01 and M>0.1`; averaged over the 8 validation episodes within a training seed. Decision rule is recorded in `experiment_config.json`.

## 2. Pre-run validation and prior-discrepancy resolution

- Event accounting validates distinct predicates from raw events and synthetic fixtures: target discovery, occupancy, usable-target occupancy, unusable-target occupancy, HARVEST selection, HARVEST at usable/unusable target, harvest-at-target reward, and harvest-elsewhere reward.
- Prior C7v discrepancy `RESOLVED_VALID`: in the protected raw record, first eligible step (85) is post-step target usability while first target occupancy (121) is a separate position event; the target was unusable at step 121, so discovery remained 0. The cross-check reproduced both numbers from raw arrays.
- Prior PRIVILEGED baseline pattern confirmed from raw record: target occupancy occurred while HARVEST selection and harvest-at-target reward were zero.
- Prior NO_RECOVERY seed 954002 raw record confirmed: positive target HARVEST reward occurred at an unusable target (pre/post usable steps = 0), while discovery remained 0. This explains why discovery and harvest-at-target reward are not interchangeable.
- Preflight intervention checks: observation dimensions/prefix/base reproduction, timing/no-leakage, C reproducibility/marginal/independence, dynamics/reward invariance, and receiver architecture/preprocessing all passed (`preflight_validation.json`).

## 3. Primary results

| Condition | Seed | Primary: usable-target harvest reward/episode | Usable-target HARVEST actions | Usable-target occupancy denominator | Usable-target HARVEST rate | Target occupancy post steps | Discovery post episodes (/8) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_CURRENT | 955001 | 0.0000 | 0 | 1090 | 0.0000 | 1290 | 5/8 |
| A_CURRENT | 955002 | 0.0000 | 0 | 0 | null | 1 | 0/8 |
| A_CURRENT | 955003 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| A_CURRENT | 955004 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| A_CURRENT | 955005 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| B_USABILITY_INFORMATION | 955001 | 0.0000 | 0 | 2 | 0.0000 | 2 | 2/8 |
| B_USABILITY_INFORMATION | 955002 | 0.0000 | 0 | 247 | 0.0000 | 327 | 3/8 |
| B_USABILITY_INFORMATION | 955003 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| B_USABILITY_INFORMATION | 955004 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| B_USABILITY_INFORMATION | 955005 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| C_SHUFFLED_USABILITY_CONTROL | 955001 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| C_SHUFFLED_USABILITY_CONTROL | 955002 | 0.0000 | 0 | 1006 | 0.0000 | 1084 | 3/8 |
| C_SHUFFLED_USABILITY_CONTROL | 955003 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| C_SHUFFLED_USABILITY_CONTROL | 955004 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| C_SHUFFLED_USABILITY_CONTROL | 955005 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| D_PRIVILEGED_REFERENCE | 955001 | 0.0000 | 0 | 0 | null | 5 | 0/8 |
| D_PRIVILEGED_REFERENCE | 955002 | 0.0000 | 0 | 357 | 0.0000 | 402 | 1/8 |
| D_PRIVILEGED_REFERENCE | 955003 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| D_PRIVILEGED_REFERENCE | 955004 | 0.0000 | 0 | 0 | null | 0 | 0/8 |
| D_PRIVILEGED_REFERENCE | 955005 | 0.0000 | 0 | 0 | null | 0 | 0/8 |

Condition-level seed summaries (mean ± SD across 5 seeds):

| Metric | A mean ± SD | B mean ± SD | C mean ± SD | D mean ± SD |
|---|---:|---:|---:|---:|
| Primary usable-target harvest reward/episode | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| Usable-target HARVEST actions (total/seed) | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| Usable-target HARVEST rate (numerator/denominator) | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| Post-step usable-target harvest reward/episode | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| Harvest-at-target reward/episode (any usability) | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| HARVEST at unusable target actions (total/seed) | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| Harvest-elsewhere original reward/episode | 48.0000 ± 43.8178 | 19.3825 ± 32.4740 | 22.2450 ± 34.9751 | 47.9725 ± 43.7927 |
| Target occupancy post steps (total/seed) | 258.2000 ± 576.7939 | 65.8000 ± 146.0178 | 216.8000 ± 484.7795 | 81.4000 ± 179.2339 |
| Usable-target occupancy pre steps (total/seed) | 218.0000 ± 487.4628 | 49.8000 ± 110.2416 | 201.2000 ± 449.8969 | 71.4000 ± 159.6553 |
| Discovery post episode proportion | 0.1250 ± 0.2795 | 0.1250 ± 0.1768 | 0.0750 ± 0.1677 | 0.0250 ± 0.0559 |
| HARVEST selection rate all steps | 0.6000 ± 0.5477 | 0.2423 ± 0.4059 | 0.2781 ± 0.4372 | 0.5997 ± 0.5474 |
| Objective reward/episode | 14.9761 ± 16.6891 | 9.5371 ± 3.7400 | 14.0550 ± 13.9923 | 10.6880 ± 5.8927 |

Paired seed-level comparisons of the primary outcome (comparison minus reference; n=5 paired seeds):

| Contrast | Mean diff | 95% paired-t CI | Cohen's dz | Positive seeds | Exact two-sided sign-flip p |
|---|---:|---:|---:|---:|---:|
| B-A | 0.0000 | [0.0000, 0.0000] | 0.0000 | 0/5 | 1.0000 |
| B-C | 0.0000 | [0.0000, 0.0000] | 0.0000 | 0/5 | 1.0000 |
| B-D | 0.0000 | [0.0000, 0.0000] | 0.0000 | 0/5 | 1.0000 |
| A-C | 0.0000 | [0.0000, 0.0000] | 0.0000 | 0/5 | 1.0000 |

## 4. Action probabilities at target states

All values below are policy softmax probabilities before action selection, with explicit state counts. Per-seed and pooled full vectors for all six actions are in `action_probability_analysis.json`.

| Condition | State set | Denominator steps pooled | Mean p(HARVEST) pooled | HARVEST selected count (share) | REST selected count (share) |
|---|---|---:|---:|---:|---:|
| A_CURRENT | at_target_pre_usable | 1090 | 0.0429 | 0 (0.0000) | 0 (0.0000) |
| A_CURRENT | at_target_pre_unusable | 201 | 0.0549 | 0 (0.0000) | 0 (0.0000) |
| B_USABILITY_INFORMATION | at_target_pre_usable | 249 | 0.1685 | 0 (0.0000) | 0 (0.0000) |
| B_USABILITY_INFORMATION | at_target_pre_unusable | 80 | 0.1580 | 0 (0.0000) | 0 (0.0000) |
| C_SHUFFLED_USABILITY_CONTROL | at_target_pre_usable | 1006 | 0.0678 | 0 (0.0000) | 0 (0.0000) |
| C_SHUFFLED_USABILITY_CONTROL | at_target_pre_unusable | 75 | 0.0539 | 0 (0.0000) | 0 (0.0000) |
| D_PRIVILEGED_REFERENCE | at_target_pre_usable | 357 | 0.0907 | 0 (0.0000) | 0 (0.0000) |
| D_PRIVILEGED_REFERENCE | at_target_pre_unusable | 49 | 0.0905 | 0 (0.0000) | 0 (0.0000) |

## 5. Answers to the nine required questions

1. **Did usability information improve behaviour?** Verdict `USABILITY_INFORMATION_UTILITY_NOT_SUPPORTED`. B usable-target harvest reward/episode mean=0.0000 vs A=0.0000 and C=0.0000; B usable-target HARVEST rate=0.0000 (numerator=0.0000 / denominator=49.80 steps) vs A=0.0000 and C=0.0000. See paired table above for seed consistency and uncertainty.
2. **Did B outperform current observation A?** Primary paired mean difference B-A=0.0000 (positive seeds 0/5; exact two-sided p=1.0000).
3. **Did B outperform shuffled control C?** Primary paired mean difference B-C=0.0000 (positive seeds 0/5; exact two-sided p=1.0000).
4. **Actual usable-target harvest?** Mean usable-target HARVEST actions per seed over 8 episodes: A=0.0000, B=0.0000, C=0.0000, D=0.0000; corresponding reward/episode A=0.0000, B=0.0000, C=0.0000, D=0.0000. Denominators and per-episode values are in `seed_summary.json`.
5. **Navigation vs occupancy only?** Target occupancy post steps per seed: A=258.20, B=65.80, C=216.80; discovery post episode proportion: A=0.1250, B=0.1250, C=0.0750. These occupancy/discovery metrics are kept separate from HARVEST selection and usable-target harvest; any occupancy without usable-target HARVEST is not exploitation.
6. **What does the PRIVILEGED comparison establish?** D reproduces the existing privileged observation/access (target relative displacement, distance and position, no usability bit). It is a reference/ceiling-style diagnostic, not a deployable receiver observation; D usable-target harvest reward/episode=0.0000, usable-target occupancy pre steps=71.40, and usable-target HARVEST rate=0.0000. It establishes how the same training/evaluation pipeline behaves with target-location access but without explicit usability information, not evidence about usability-bit utility.
7. **Were prior metric discrepancies resolved?** Yes, from actual raw event records and unit tests before the main run (`event_accounting_validation.json`): C7v discrepancy `RESOLVED_VALID`; PRIVILEGED occupancy with zero HARVEST; NO_RECOVERY positive harvest reward at an unusable target with zero discovery. Post-run raw recomputation matched 160/160 new evaluation episodes.
8. **Is the hypothesis supported?** `USABILITY_INFORMATION_UTILITY_NOT_SUPPORTED` under the pre-registered rule. B primary seed mean (0.000000) did not exceed both A (0.000000) and C (0.000000); pre-registered support rule fails.
9. **Remaining failure mechanism:** Observed bottleneck from this run: usable-target occupancy pre steps per seed (A=218.00, B=49.80, C=201.20) versus usable-target HARVEST actions per seed (A=0.0000, B=0.0000, C=0.0000); even where B occupied usable target states, it selected no HARVEST there (action-selection/exploitation bottleneck rather than a usability-state detection bottleneck). No claim of substrate or broad UTD limitation is made.

## 6. Limitations and scope

- Fixed pilot-scale budget: 5 matched seeds, 24 training episodes/seed, 8 held-out validation episodes/seed; exact sign-flip p-values have coarse resolution (two-sided minimum 0.0625). This is the planned matched budget; worker count was limited to 2 for memory safety, not the training/evaluation budgets.
- Evaluation uses one held-out reflection set at distance 6; findings are narrow to this setup.
- C control uses a fixed preflight marginal rate (p=0.89375) generated independently of actions/rewards; actual per-episode B usability can differ slightly if policy actions alter target state; all actual feature marginals are preserved in raw records.
- No reward-function manipulation, substrate re-design, post-hoc endpoint selection, Git commits/branch changes, or Gate C confirmation was performed.

## 7. Deliverables and reproducibility

- `README.md`, `experiment_config.json`, `implementation_manifest.json`, `event_accounting_validation.json`, `raw_results/`, `seed_summary.json`, `condition_comparison.json`, `action_probability_analysis.json`, `integrity_manifest.json`, `FINAL_REPORT.md`.
- Reproduce from repository root `multi_agent/comprehensive_resolution` using the commands in `README.md` / `reproduce_experiment.sh`; all scripts and outputs are inside this isolated directory.
- Integrity: see `integrity_manifest.json` for hashes of code, raw records, deliverables, and protected-evidence status.

