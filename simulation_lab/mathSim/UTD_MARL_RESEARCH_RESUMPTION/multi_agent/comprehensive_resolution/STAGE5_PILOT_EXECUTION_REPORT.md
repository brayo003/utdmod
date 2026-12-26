# Stage 5 Pilot Execution Report

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
**Pilot version:** `stage5_pilot_v2.1` (versioned, additive; original Stage 5 code/results untouched)
**Pilot seeds:** `[952001, 952002, 952003]` (independent of original Stage 5 seeds 951001-951008)
**Training configurations:** original C1-C8; **held-out validation configurations:** C1v-C8v by central reflection `(x,y)->(31-x,31-y)` (snapshots under `results/stage5_pilot_v2/validation_snapshots_d{6,3}.npz`, SHA-256 `915408a2ef111578bca8c4a28c7ce07f1f4d52a8d08330f80769dd50adc88b80`).

## 1. Versioned corrective interventions

| ID | Factor | Original | Corrected | Reason / expected effect |
|---|---|---|---|---|
| V2-I1 | Reward | HARVEST pays 0.1 at any cell | Harvest reward credited only when receiver post-step position == target; survival/degradation/recovery and all dynamics unchanged | Removes off-target harvest local optimum; preserves intended target exploitation objective |
| V2-I2 | Observation preprocessing | Per-feature/per-block running mean/std normalization (float32) | Frozen monotonic sign-log transform `T(x)=sign(x)*log10(1+|x|/1e-8)/8` per substrate field; resource/position retained; no per-block mean subtraction; identity scaler | Restores local spatial gradient direction; avoids float32 mean cancellation; no privileged information |
| V2-I3 | Reward credit assignment | No dense target-approach signal; target-only reward is sparse | Potential-based shaping `r_shape = 0.10*(d_pre - d_post)` where `d` is Manhattan receiver-target distance (target coordinate is environment reward state only, never observation input) | Pilot 2 showed sparse target-only reward gave no learning signal within 24-episode PPO budget; shaping provides dense approach credit while preserving target-only harvest reward |

Interventions were applied sequentially and recorded before/with execution. V2-I3 was added only after Pilot 2 failure under V2-I1+V2-I2; it was not used to rewrite the original experiment or Gate C. `TARGET_SHAPING_COEFF=0.10` was selected as the smallest tested coefficient in an exploratory PRIVILEGED sweep (`0.1, 0.25, 0.5, 1.0` at 24 episodes); all coefficients are potential-based, so the optimal policy is unchanged in the infinite-horizon potential-shaping sense.

## 2. Pilot 1 - functional isolation (scripted policies, no learning)

Script: `scripts/stage5_pilot_v2_pilot1.py`; results: `results/stage5_pilot_v2/pilot1_functional_isolation.json`.
Mean over C1-C8, d6, 800 steps; both reward modes are shown where relevant.

| Condition / policy | Reward mode | Objective | Original reward | Harvest credited | Recovery | Discovery | At-target steps | Toward | Away |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SCALAR / gradient_rest | both | 156.22 | 156.22 | 0.00 | 148.22 | 1.00 | 795.0 | 6.0 | 0.0 |
| PRIVILEGED / oracle_rest | both | 156.22 | 156.22 | 0.00 | 148.22 | 1.00 | 795.0 | 6.0 | 0.0 |
| PRIVILEGED / oracle_harvest_k250 | both | 196.47 | 196.47 | 25.00 | 163.47 | 1.00 | 795.0 | 6.0 | 0.0 |
| UTD_RAW / harvest_in_place | original | 88.00 | 88.00 | 80.00 | 0.00 | 0.00 | 0.0 | 0.0 | 0.0 |
| UTD_RAW / harvest_in_place | target-only | 8.00 | 88.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 0.0 |
| UTD_RAW / rest_in_place | both | 8.00 | 8.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 0.0 |
| UTD_RAW / random_walk | target-only | 8.00 | 22.40 | 0.00 | 0.00 | 0.00 | 0.2 | 241.2 | 254.9 |
| UTD_RAW / gradient_rest (field A) | both | 11.39 | 11.39 | 0.00 | 3.39 | 0.00 | 71.0 | 7.0 | 4.0 |
| BLIND / gradient_rest | both | 8.00 | 8.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 0.0 |
| SCRAMBLED / gradient_rest (naive) | both | 8.00 | 8.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 11.1 |
| SCRAMBLED / gradient_rest_unpermute | both | 11.39 | 11.39 | 0.00 | 3.39 | 0.00 | 71.0 | 7.0 | 4.0 |
| SCRAMBLED_RANDOM / gradient_rest | both | 8.00 | 8.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 0.0 |

Findings:
- V2-I1 removes the off-target harvest local optimum: harvest-in-place objective falls from 88.0 to 8.0 (harvest credited 0).
- Corrected log preprocessing exposes the local gradient: scripted SCALAR gradient policy reaches the target and earns 156.22; UTD field A reaches the target at step 6 and stays until target A decays and the local field-A gradient changes (leaves around step 76); UTD field M/B also reach target but field A controller is not a robust stay-at-target policy. This is a scripted-policy limitation, not a PPO result.
- BLIND and per-decision random scramble lack target direction (0 discoveries). Fixed SCRAMBLED naive policy fails, but unpermuting the fixed permutation recovers the UTD field-A result exactly, confirming the original fixed-scramble control is a relabeling rather than an information-null.
- Privileged oracle reference reproduces Stage 4/Stage 5 calibration values: rest 156.22; harvest-then-rest k=250 196.47 (25 harvest + 163.47 recovery).

## 3. Pilot 2 - learning capability

### 3.1 Initial test under V2-I1 + V2-I2 (sparse target-only reward)

Command: `scripts/stage5_pilot_v2_run.py --tag exploratory_learning --conditions PRIVILEGED,UTD_RAW,SCALAR,BLIND --seeds 952001 --episodes 24 --reward-mode target_harvest_only --eval`.
Results: `results/stage5_pilot_v2/exploratory_learning/`.

| Condition | Validation objective | Harvest credited | Discoveries | At-target steps | Toward | Away |
|---|---:|---:|---:|---:|---:|---:|
| PRIVILEGED | 8.00 | 0.00 | 0/8 | 0.4 | 2.2 | 11.6 |
| UTD_RAW | 8.00 | 0.00 | 0/8 | 0.2 | 1.5 | 10.8 |
| SCALAR | 8.00 | 0.00 | 0/8 | 0.0 | 117.6 | 141.5 |
| BLIND | 8.00 | 0.00 | 0/8 | 0.4 | 2.2 | 11.6 |

Finding: even PRIVILEGED (explicit target delta in observation) did not learn under target-only sparse reward at 24 episodes. This confirms a credit-assignment/exploration blocker when the dense local harvest signal is removed. It is not evidence that the observation lacks information (Investigation A) or that PPO cannot learn (see 3.2).

### 3.2 Shaping strength exploratory sweep (PRIVILEGED, 24 episodes, single seed)

Results: `results/stage5_pilot_v2/exploratory_shaping_strength/summary.json`.

| Shaping coeff c | Train objective | Train shaping | Train at-target | Val objective | Val discoveries | Val at-target | Val toward | Val away |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.10 | 8.82 | -0.45 | 5.04 | 35.93 | 2/8 | 99.75 | 402.1 | 397.9 |
| 0.25 | 7.99 | -1.10 | 4.08 | 23.46 | 1/8 | 50.13 | 401.6 | 398.4 |
| 0.50 | 7.32 | -2.27 | 6.33 | 31.99 | 2/8 | 99.75 | 401.9 | 398.1 |
| 1.00 | 5.18 | -4.33 | 6.17 | 33.86 | 2/8 | 99.75 | 401.9 | 398.1 |

Finding: with dense target-distance shaping, PRIVILEGED learns target-directed movement. For several validation configs it reaches the target at step 6 and remains on/near target, earning recovery; it then exhibits a 2-cell oscillation around target rather than staying to harvest. This demonstrates PPO can use explicit target-direction information and that the learning/optimization path is functional. c=0.10 was retained for the matched pilot as the smallest tested coefficient with target-directed behavior.

### 3.3 Exploratory 48-episode capability test (single seed, c=0.10)

Results: `results/stage5_pilot_v2/exploratory_48ep_v2/`.

| Condition | Val objective | Harvest credited | Discoveries | At-target steps | Toward | Away |
|---|---:|---:|---:|---:|---:|---:|
| PRIVILEGED | 45.19 | 0.00 | 3/8 | 149.6 | 402.1 | 397.9 |
| SCALAR | 26.09 | 9.68 | 1/8 | 134.6 | 351.1 | 349.6 |
| UTD_RAW | 8.10 | 0.00 | 0/8 | 0.0 | 100.4 | 99.4 |

Finding: doubling the budget to 48 episodes lets PRIVILEGED improve further and lets SCALAR begin target-directed harvesting (one validation config C3v: six moves to target then 794 HARVEST actions, harvest credited 77.43). UTD_RAW still fails at 48 episodes (0 discoveries, no harvest-at-target). This is a warning that UTD-specific policy utilization is not solved by simply increasing the original budget, and it is one reason Pilot 3 uses the original matched 24-episode budget for all conditions.

## 4. Pilot 3 - matched-budget substrate specificity (final pilot)

Script: `scripts/stage5_pilot_v2_run.py --tag final_pilot3 --conditions UTD_RAW,SCALAR,BLIND,SCRAMBLED,SCRAMBLED_RANDOM,PRIVILEGED --seeds 952001,952002,952003 --episodes 24 --workers 4 --reward-mode target_harvest_shaped --eval`.
All conditions used identical 24-episode budgets, 3 independent seeds, identical training configs C1-C8 and held-out validation C1v-C8v at distance 6; checkpoints and raw episodes are under `results/stage5_pilot_v2/final_pilot3/`.

### Final validation results (mean over 3 seeds x 8 held-out configs = 24 episodes per condition)

| Condition | Seeds | Validation objective | Harvest credited | Recovery | Discovery rate | Discovered configs (of 8) | At-target steps | Harvest-at-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 3 | 7.81 | 0.01 | 0.00 | 0.000 | 0.00 | 0.42 | 0.08 | 0.01 | 115.50 | 117.46 | 0.664 |
| SCALAR | 3 | 8.25 | 0.00 | 0.78 | 0.000 | 0.00 | 0.08 | 0.00 | 0.00 | 100.88 | 106.17 | 0.215 |
| BLIND | 3 | 11.28 | 3.23 | 0.00 | 0.000 | 0.00 | 33.17 | 33.08 | 3.23 | 17.42 | 16.79 | 0.170 |
| SCRAMBLED | 3 | 8.00 | 0.00 | 0.00 | 0.000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED_RANDOM | 3 | 7.35 | 0.00 | 0.14 | 0.083 | 0.67 | 0.58 | 0.00 | 0.00 | 273.46 | 281.29 | 0.493 |
| PRIVILEGED | 3 | 34.02 | 0.00 | 25.71 | 0.208 | 1.67 | 99.71 | 0.00 | 0.00 | 318.58 | 315.50 | 0.502 |

### Per-seed breakdown

| Condition | Seed | Obj | Harvest credited | Discoveries | At-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 952001 | 7.79 | 0.00 | 0/8 | 0.50 | 0.00 | 162.25 | 164.25 | 0.497 |
| UTD_RAW | 952002 | 7.62 | 0.03 | 0/8 | 0.75 | 0.03 | 184.12 | 188.12 | 0.495 |
| UTD_RAW | 952003 | 8.01 | 0.00 | 0/8 | 0.00 | 0.00 | 0.12 | 0.00 | 1.000 |
| SCALAR | 952001 | 7.69 | 0.00 | 0/8 | 0.25 | 0.00 | 300.12 | 304.12 | 0.497 |
| SCALAR | 952002 | 10.25 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCALAR | 952003 | 6.81 | 0.00 | 0/8 | 0.00 | 0.00 | 2.50 | 14.38 | 0.148 |
| BLIND | 952001 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| BLIND | 952002 | 17.86 | 9.68 | 0/8 | 99.50 | 9.68 | 52.25 | 50.38 | 0.509 |
| BLIND | 952003 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED | 952001 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED | 952002 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED | 952003 | 8.00 | 0.00 | 0/8 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED_RANDOM | 952001 | 7.10 | 0.00 | 0/8 | 0.25 | 0.00 | 241.75 | 250.75 | 0.491 |
| SCRAMBLED_RANDOM | 952002 | 6.86 | 0.00 | 0/8 | 0.12 | 0.00 | 370.38 | 381.75 | 0.492 |
| SCRAMBLED_RANDOM | 952003 | 8.09 | 0.00 | 2/8 | 1.38 | 0.00 | 208.25 | 211.38 | 0.496 |
| PRIVILEGED | 952001 | 35.93 | 0.00 | 2/8 | 99.75 | 0.00 | 402.12 | 397.88 | 0.503 |
| PRIVILEGED | 952002 | 32.26 | 0.00 | 2/8 | 99.88 | 0.00 | 401.75 | 398.25 | 0.502 |
| PRIVILEGED | 952003 | 33.87 | 0.00 | 1/8 | 99.50 | 0.00 | 151.88 | 150.38 | 0.502 |

### Proposed pilot success threshold (not a rewrite of Gate C)

Before confirmatory evaluation, the following target-specific pilot gate is proposed:
1. UTD_RAW target discovery in >= 2/3 independent seeds on held-out validation configs.
2. UTD_RAW harvest-at-target reward > 0 in >= 2/3 seeds.
3. UTD_RAW target-directed movement fraction `moves_toward/(moves_toward+moves_away) > 0.60`.
4. UTD_RAW mean harvest-at-target reward and discovery rate exceed SCALAR, BLIND, SCRAMBLED, and SCRAMBLED_RANDOM controls at matched budget.
5. No unresolved observation leakage or reward-defect regression.

This is a pilot criterion only; the original Stage 5 Gate C threshold is preserved unchanged and the original Stage 5 experiment is not declared successful.

### Pilot 3 decision

**NOT_READY.** UTD_RAW does not satisfy reproducible target discovery, harvest-at-target, target-directed movement, and control-separation criteria under matched 24-episode budget.

| Condition | Seeds with discovery | Seeds with harvest at target | Mean discovery rate | Mean harvest-at-target reward | Mean target-directed fraction |
|---|---:|---:|---:|---:|---:|
| UTD_RAW | 0/3 | 1/3 | 0.000 | 0.01 | 0.664 |
| SCALAR | 0/3 | 0/3 | 0.000 | 0.00 | 0.215 |
| BLIND | 0/3 | 1/3 | 0.000 | 3.23 | 0.170 |
| SCRAMBLED | 0/3 | 0/3 | 0.000 | 0.00 | 0.000 |
| SCRAMBLED_RANDOM | 1/3 | 0/3 | 0.083 | 0.00 | 0.493 |
| PRIVILEGED | 3/3 | 0/3 | 0.208 | 0.00 | 0.502 |

UTD_RAW did not satisfy the proposed behavioral-chain/control-separation criteria on held-out validation; no mega-run is authorized. See `STAGE5_MEGA_RUN_READINESS.md` for remaining blockers.

## 5. Implementation tests

`scripts/stage5_pilot_v2_tests.py` checks:
- T1 target-only harvest reward removes off-target harvest optimum;
- T2 potential shaping telescopes to `c*(d_start - d_final)` and is zero outside shaped mode;
- T3 log preprocessing preserves local gradient sign and target direction;
- T4 UTD/scalar/blind observation channels have no target-coordinate leak and BLIND substrate entries are zero;
- T5 validation configs are disjoint from training configs and are central reflections;
- T6 original Stage 5 protected report and manifest hashes are unchanged.

Results: `results/stage5_pilot_v2/tests_pilot_v2.json` (summarized in `STAGE5_PILOT_STATISTICS.json` and `STAGE5_PILOT_INTEGRITY_MANIFEST.json`).

## 6. Scope and limitations

- The pilot is small (3 seeds, 24 episodes per seed, distance 6 validation) and CPU-only; it is sufficient to test the causal defects and reject readiness, not to establish a new full Stage 5 result.
- V2-I3 shaping uses target distance in the environment reward; it is not an observation input and is identical across conditions, but it is a pilot intervention and must be pre-registered/frozen if carried forward.
- Fixed SCRAMBLED is documented as a relabeling control; SCRAMBLED_RANDOM is the stronger spatial-information null.
- No full Stage 5 mega-run was executed; see `STAGE5_MEGA_RUN_READINESS.md`.
