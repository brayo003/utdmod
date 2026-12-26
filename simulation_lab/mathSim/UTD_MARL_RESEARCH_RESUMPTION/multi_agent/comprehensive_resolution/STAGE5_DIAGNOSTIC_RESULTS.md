# Stage 5 Diagnostic Results

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
**Version:** diagnostic evidence for `stage5_pilot_v2.1`; original Stage 5 evidence preserved unchanged.
**Machine-readable evidence:** `results/stage5_diag/*.json` and `STAGE5_PILOT_STATISTICS.json`.

## 1. Raw reconstruction of all 1,024 original Stage 5 episodes

`scripts/stage5_diag_raw_reconstruct.py` independently recomputed every aggregate from raw `.npz` episodes (no original summary values used). Results match the original report exactly for primary endpoints.

### Distance 6 (mean of 8 seed means; 64 episodes per condition)

| Condition | Total | Harvest | Recovery | Survival | Discovery | Harvest-at-target reward | Moves toward | Moves away | Moves effective |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A_H1 | 65.953 | 53.841 | 4.128 | 7.999 | 0/64 | 0.000 | 16.3 | 25.8 | 158.4 |
| A_H3 | 42.210 | 33.623 | 0.600 | 7.999 | 2/64 | 0.352 | 77.4 | 89.4 | 325.0 |
| A_H5 | 42.285 | 34.128 | 0.168 | 7.999 | 2/64 | 0.162 | 35.6 | 47.4 | 341.4 |
| B_H1 | 81.703 | 73.578 | 0.138 | 7.999 | 3/64 | 0.000 | 1.1 | 4.2 | 42.5 |
| C_H1 | 87.329 | 79.336 | 0.001 | 7.999 | 0/64 | 0.000 | 0.2 | 1.2 | 1.4 |
| C_H5 | 85.427 | 75.214 | 2.223 | 7.999 | 3/64 | 0.009 | 2.2 | 4.2 | 7.3 |
| E_H1 | 66.250 | 58.263 | 0.006 | 7.999 | 1/64 | 0.058 | 24.7 | 33.5 | — |
| F_H5 | 37.565 | 28.759 | 0.818 | 7.999 | 3/64 | 0.003 | 22.6 | 38.8 | — |

### Distance 3 (secondary)

| Condition | Total | Harvest | Recovery | Discovery | Harvest-at-target reward | Moves toward | Moves away |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_H1 | 66.597 | 56.128 | 2.485 | 0/64 | 0.000 | 5.7 | 17.2 |
| A_H3 | 39.693 | 28.922 | 2.783 | 8/64 | 1.245 | 95.3 | 108.0 |
| A_H5 | 44.043 | 35.959 | 0.095 | 1/64 | 0.347 | 37.5 | 52.5 |
| B_H1 | 83.734 | 71.914 | 3.831 | 2/64 | 0.000 | 0.6 | 4.1 |
| C_H1 | 87.442 | 79.448 | 0.000 | 0/64 | 0.000 | 0.2 | 1.3 |
| C_H5 | 84.350 | 73.181 | 3.176 | 3/64 | 0.009 | 2.9 | 5.2 |
| E_H1 | 63.725 | 55.738 | 0.005 | 1/64 | 0.034 | 26.4 | 37.7 |
| F_H5 | 36.656 | 28.581 | 0.088 | 0/64 | 0.002 | 28.5 | 46.8 |

Key fact: **all** original conditions earned nearly all harvest away from the target; A_H1 has zero discoveries at both distances and zero harvest-at-target reward.

## 2. Investigation A - observation and information availability

Source: `results/stage5_diag/investigation_A_observation.json`.

### Direct local-gradient sign rule (8,184 non-target cells per distance; d6 and d3 identical)

| Channel | Raw accuracy | Normalized accuracy (checkpoint normalizer) | Field-pooled candidate |
|---|---:|---:|---:|
| UTD RAW field A | **1.0000** | **0.3288** (A_H1 seeds 0.3249, 0.3034, 0.3580) | 0.7934 |
| Scalar P | **0.9746** | **0.3131** (B_H1 seeds 0.3005, 0.3228, 0.3160) | 0.1760 |
| BLIND | 0.0000 | — | — |
| SCRAMBLED fixed naive | 0.2397 | — | — |

The rule: block order is self, N, S, W, E; use `sign(E - W)` for x and `sign(S - N)` for y, compare to target delta. Raw UTD A is exact on all cells. A monotonic log transform preserves this sign exactly. The original per-block running normalizer collapses accuracy to chance because it subtracts different block means and divides by block-specific stds; float32 cancellation also erases tiny scalar P differences.

### Start-state gradient alignment (C1-C8, d6)

- C1 target `[16,16]`, start `[16,22]`: raw UTD A/M/D/B/S all have best neighbour N (target direction); after original A_H1 normalization A/M/B/S select W (wrong), only D selects N.
- C2 target `[12,13]`, start `[6,13]`: raw A/M/D/B select E; normalized A/M/B select W (wrong).
- C3-C8 show the same pattern: raw best neighbour aligns with target direction; normalized best neighbour frequently reverses or becomes lateral.
- Scalar P raw best neighbour aligns with target in all 8 configs; normalized P best neighbour is often wrong (e.g. C1 W instead of N).

### Predictive probes and position confound

Leave-one-config-out ridge probes were run excluding position; raw UTD/scalar linear probes do not capture the nonlinear local gradient well (e.g. UTD d6 move accuracy ~0.64, scalar ~0.61, BLIND ~0.61), and a position-only probe reaches ~0.87-0.90 sign accuracy because targets cluster near the grid centre. These probes are therefore not the primary information-availability test; the direct local-gradient sign test is exact and deployable. The position-only result also shows why held-out validation configs in the pilot use central reflection `(x,y)->(31-x,31-y)` so position memorization cannot masquerade as target knowledge.

## 3. Investigation B - policy utilization

Source: `results/stage5_diag/investigation_B_policy.json`.

### All 64 checkpoints: initial action distribution (C1-C8 starts, d6)

| Condition | Mean initial probs (H, R, N, S, E, W) | Initial action counts (H/R/N/S/E/W) | Mean entropy | Mean L1 change N/S swap | Mean L1 change blind substrate | Action flip rate blind |
|---|---|---|---:|---:|---:|---:|
| A_H1 | 0.804, 0.035, 0.034, 0.035, 0.010, 0.083 | 58/0/0/0/0/6 | 0.593 | 0.003 | 0.384 | 0.109 |
| A_H3 | 0.589, 0.067, 0.038, 0.082, 0.108, 0.117 | 45/6/0/0/3/10 | 1.002 | 0.028 | 1.189 | 0.672 |
| A_H5 | 0.634, 0.039, 0.044, 0.055, 0.043, 0.184 | 53/0/0/0/0/11 | 0.786 | 0.020 | 0.981 | 0.484 |
| B_H1 | 0.738, 0.043, 0.057, 0.044, 0.060, 0.058 | 64/0/0/0/0/0 | 0.902 | 0.771 | 0.651 | 0.125 |
| C_H1 | 0.737, 0.043, 0.046, 0.064, 0.051, 0.060 | 64/0/0/0/0/0 | 0.886 | 0.000 | 0.000 | 0.000 |
| C_H5 | 0.765, 0.042, 0.038, 0.053, 0.041, 0.060 | 64/0/0/0/0/0 | 0.808 | 0.000 | 0.000 | 0.000 |
| E_H1 | 0.657, 0.046, 0.122, 0.044, 0.027, 0.103 | 52/0/4/0/0/8 | 0.860 | 0.003 | 0.613 | 0.234 |
| F_H5 | 0.660, 0.036, 0.055, 0.054, 0.049, 0.147 | 51/0/0/0/1/12 | 0.769 | 0.019 | 1.227 | 0.625 |

Interpretation: A_H1 starts HARVEST 58/64 times; scalar/blind conditions start HARVEST 64/64 times. Policy output is largely insensitive to swapping local N/S blocks, especially A_H1 (L1 0.003) and blind conditions (0.0), indicating the policy does not use local spatial structure to choose target-directed actions. The substrate perturbation changes some actions in higher-entropy conditions, but not in a target-directed way; raw trajectories remain net away from target.

### Raw trajectory evidence

- A_H1 d6: 158.4 effective moves/episode, 16.3 toward vs 25.8 away; harvest-at-target reward 0.000.
- B_H1 d6: 42.5 moves/episode, 1.1 toward vs 4.2 away; harvest 73.578 all off-target.
- C_H1 d6: 1.4 moves/episode, 0.2 toward vs 1.2 away; harvest 79.336 all off-target.
- A_H3/A_H5 move much more but still net away; their small harvest-at-target rewards (0.352/0.162) come from rare incidental target crossings (2/64 discoveries), not reproducible navigation.

## 4. Investigation C - reward and credit assignment

Source: `results/stage5_diag/investigation_C_reward.json`.

### Immediate reward at C1 start (target is south)

| Action | Harvest | Recovery | Survival | Degradation | Total |
|---|---:|---:|---:|---:|---:|
| HARVEST at start | 0.100000 | 0.000000 | 0.010000 | -0.0000002 | **0.1099998** |
| MOVE_N toward target | 0.000000 | 0.000000 | 0.010000 | -0.0000006 | **0.0099994** |

Immediate HARVEST is ~11x better than a target-ward move and does not depend on location.

### Scripted strategies over C1-C8, d6 (original dynamics)

| Strategy | Total | Harvest | Recovery | Survival | Harvest at target | Harvest away | Discovery step |
|---|---:|---:|---:|---:|---:|---:|---:|
| Harvest in place | 87.995 | 80.000 | 0.000 | 8.000 | 0.000 | 80.000 | never |
| Rest in place | 8.000 | 0.000 | 0.000 | 8.000 | 0.000 | 0.000 | never |
| Oracle rest at target | 156.223 | 0.000 | 148.223 | 8.000 | 0.000 | 0.000 | 85 |
| Oracle harvest k=250 then rest | **196.470** | 25.000 | 163.470 | 8.000 | 25.000 | 0.000 | 338 (rest phase) |
| Oracle harvest always at target | 85.431 | 77.432 | 0.000 | 8.000 | 77.432 | 0.000 | never (A never drops) |

Snapshot eligibility confirms target A=0.384, M=0.914 initially; recovery requires `A<0.01 and M>0.1`, first achieved at step 85 for rest-at-target. All other cells are mostly ineligible. Thus the intended recovery reward is delayed until substrate decay and requires being at the target; the original reward instead pays 0.1/step for harvesting anywhere.

## 5. Investigation D - learning and architecture

Source: `results/stage5_diag/investigation_D_learning.json`.

### Training curves (8 seeds per condition, 24 episodes per seed)

| Condition | First-episode total | Last-episode total | First harvest reward | Last harvest reward | First entropy | Last entropy | Last HARVEST steps |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_H1 | 19.35 | 68.42 | 11.35 | 60.45 | 1.604 | 0.661 | 604.5 |
| A_H3 | 22.63 | 48.30 | 14.64 | 40.30 | 1.638 | 0.942 | 403.0 |
| A_H5 | 25.06 | 45.45 | 17.06 | 37.46 | 1.562 | 0.743 | 374.6 |
| B_H1 | 23.90 | 64.67 | 15.90 | 56.66 | 1.624 | 0.909 | 566.6 |
| C_H1 | 19.71 | 70.90 | 11.71 | 62.93 | 1.638 | 0.722 | 629.2 |
| C_H5 | 25.72 | 72.08 | 17.60 | 64.10 | 1.568 | 0.690 | 641.0 |
| E_H1 | 19.51 | 62.65 | 11.51 | 54.68 | 1.604 | 0.757 | 546.8 |
| F_H5 | 24.81 | 43.72 | 16.80 | 34.98 | 1.571 | 0.969 | 349.8 |

Interpretation: all conditions rapidly increase total reward by increasing HARVEST frequency; entropy collapses. The learning curves are consistent with learning the off-target harvesting local optimum, not target navigation. Training at-target steps remain near zero (e.g. A_H1 last-episode mean 0.12; B_H1 0.12; C_H1 0.00).

### Normalization diagnostics

Checkpoint normalizers have high clipping fractions and near-zero-variance features. Applying the saved A_H1 normalizer to C1 raw observations clips extreme values and, critically, the per-block mean subtraction changes the sign of local neighbour differences as documented in Investigation A. This is a confirmed observation-preprocessing defect, not a mere training-budget issue.

## 6. Diagnostic conclusion

The four investigations converge on the same causal chain:

1. Raw UTD local observations carry exact target-direction information (gradient sign 100% for field A).
2. Original per-block running normalization destroys that information (direction accuracy falls to ~33%).
3. Original reward pays 0.1 per HARVEST anywhere, making in-place harvesting an immediate, strong local optimum (88.0 total for 800 harvests vs 8.0 for moving/resting).
4. PPO reliably learns that local optimum: entropy collapses, HARVEST dominates, policies barely move or wander away, and discovery/harvest-at-target remain near zero.
5. Fixed SCRAMBLED is a relabeling control, so it cannot establish absence of spatial information; a per-decision random permutation is required as a stronger null.

The corrective pilot therefore targets (i) target-only harvest reward, (ii) frozen log preprocessing without per-block normalization, and after Pilot 2 showed sparse-reward failure, (iii) potential-based target-distance shaping for credit assignment. Full pilot outcomes are in `STAGE5_PILOT_EXECUTION_REPORT.md`.
