# Stage 5 Execution Report — Gate C Learned Receiver Retention

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
**Execution manifest:** `manifests/stage5_execution_manifest.json` (version 1.0, status `FROZEN_BEFORE_LEARNED_RECEIVER_TRAINING`, frozen `2026-12-23T02:48:43Z`)
**Governing amendment:** `STAGE5_GATE_C_AMENDMENT.md` (version 1.0, amendments S5-A1..S5-A9)
**Corrected audit:** `STAGE5_CORRECTED_AUDIT.md`
**Date:** 2026-12-23

**Evidence labels**
- `VERIFIED FROM SOURCE` — checked directly against production source/artifacts.
- `ACTUAL EXPERIMENTAL RESULT` — observed outcome from executed production training/evaluation.
- `PRE-TRAINING REGISTRATION` — frozen before learned-receiver training.
- `HISTORICAL` — preserved Stage 3/Stage 4 result, not rerun in Stage 5.
- `LIMITATION` — disclosed scope or interpretation constraint.

---

## 1. Executive determination

`ACTUAL EXPERIMENTAL RESULT` — The pre-registered Stage 5 primary harvest endpoint passed operationally:
the independently trained PPO receiver in condition `A_H1` (UTD RAW, H=1) earned mean harvest reward
`53.841` per episode across C1–C8 at distance 6, and all 8 independent training seeds met the
pre-registered practical threshold (`>= 2.500` harvest reward; exact one-sided binomial vs p=0.5:
`p = 0.00390625`). The historical total-return Gate C operational criterion was also met at its
minimum (`4/8` seeds with mean total return `>= 78.11`).

However, the scientific interpretation is **not** that the learned receiver discovered the target or
performed target-specific harvest/retention:

- `A_H1` achieved **0/64** target discoveries at distance 6, **0.000** harvest reward at the target,
  and **0.000** harvest at a usable target; all `53.841` mean harvest reward was earned **away from
  the target**.
- `A_H1` mean recovery reward was only `4.128`, far below historical scripted OD-LGS (`148.22`) and
  the calibrated harvest oracle (`163.470`).
- The fixed-sequence ordered primary `P2` (history retention: `A_H5` harvest > `F_H5` shuffled
  history) **failed** (`p = 0.40234375`), so the sequence stopped before `P3` (UTD vs scalar).
  Descriptively, `A_H1` harvest was lower than scalar `B_H1` (`53.841` vs `73.578`; one-sided
  greater p = `0.9765625`; reverse direction p = `0.03125`).
- BLIND and spatially scrambled controls also earned substantial harvest reward (`C_H1` `79.336`,
  `C_H5` `75.214`, `E_H1` `58.263`), all away from the target. Substrate dependence and
  temporal-history benefit are not demonstrated; the data contradict claims that UTD substrate
  structure or temporal ordering is necessary for the observed harvest reward.

All training/evaluation records, checkpoints, raw `.npz` trajectories, statistics, and integrity
hashes are complete: 64/64 training runs (8 conditions × 8 seeds), 64 checkpoints, 128/128
condition-seed evaluation records, and 1,024 raw episode files (512 at distance 6 and 512 at
distance 3), with zero recorded training or evaluation errors.

---

## 2. Integrity and preservation of historical evidence

`VERIFIED FROM SOURCE` — Stage 3 and Stage 4 artifacts were not modified or rerun. The final
integrity manifest is `results/stage5_reproducibility_integrity_manifest.json`. It verifies:

- Branch `defect-correction-baseline`, HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`; no commits,
  pushes, resets, rebases, or branch changes were performed by Stage 5 execution.
- All 754 protected Stage 3/Stage 4 files recorded in `manifests/protected_hashes_after.json` remain
  present and SHA-256 unchanged.
- All Stage 4 artifact hashes (excluding the Stage 4 manifest's pre-existing self-entry) and
  all 768 Stage 4 raw `.npz` hashes recorded in
  `results/stage4_reproducibility_integrity_manifest.json` remain unchanged. The Stage 4 manifest
  recorded a self-hash before its final write (`recorded 2feaa93a...`, final file `7ea9aa14...`);
  that self-entry mismatch is pre-existing and the Stage 4 manifest file was not modified by
  Stage 5. This is recorded explicitly in the Stage 5 integrity manifest.
- Stage 3 files remain unchanged; all 16 Protocol A/B files parse with zero invalid runs and the
  Stage 3 terminal status remains present.
- Stage 5 artifacts are confined to the new `stage5/`, `scripts/stage5_*.py`, `manifests/stage5_*`,
  `results/stage5_*`, and Stage 5 report/audit/amendment files.

The pre-training manifest hashes 20 frozen source/config/evidence files. All 20 still match after
execution. One non-frozen analysis implementation file (`stage5/analysis.py`) was created for
post-training analysis and was not included in the pre-training manifest hash list; it received a
post-training bug fix for NumPy boolean-mask indexing before analysis was run. No training source,
condition definition, threshold, seed, reward, environment, or pre-registered protocol file was
modified after the manifest freeze. The integrity manifest records the current hash of the analysis
code.

---

## 3. What was executed

`ACTUAL EXPERIMENTAL RESULT`

### 3.1 Pre-training closure

- Corrected audit and Gate C amendment written before training: `STAGE5_CORRECTED_AUDIT.md`,
  `STAGE5_GATE_C_AMENDMENT.md`.
- Frozen pre-horizon snapshots prepared for C1–C8 at distances 6 and 3 after the deterministic
  400-step sender dwell; receiver forced REST during dwell. Snapshot metadata and SHA-256 are in
  `results/stage5_snapshots_metadata.json`.
- Automated leakage/observation validation executed before training:
  `results/stage5_leakage_tests.json`, **68/68 tests passed, 0 failed** (observation source
  isolation, no target/sender/eval-label inputs, causal history, BLIND channel removal, spatial
  marginal preservation, temporal-shuffle multiset/no-future-frame checks, independent actor/critic
  parameters, no cross-condition parameter sharing, restricted signatures, oracle/receiver source
  separation).
- Original Stage 4 `PRIVILEGED_TARGET_ORACLE` preserved in `preflight/stage4_runner.py`; its
  historical mean total return remains `156.22` and harvest return `0.0`.
- New versioned harvest-capable oracle `STAGE5_HARVEST_ORACLE_V1` calibrated before training on
  C1–C8 distance 6. Selected policy: navigate to target using privileged target coordinates,
  HARVEST at the target for `k = 250` receiver actions, then REST. Calibration reference:
  mean total `196.470075`, mean harvest `25.000000`, mean recovery `163.470389`, mean harvest steps
  `250`; rest-only check mean total `156.222848`; continuous harvest mean total `85.431214`, mean
  harvest `77.431640`. Privileges: target coordinates, target cell state, target cell resource,
  horizon step. Full grid and traces are in `results/stage5_oracle/`.
- Practical margin resolved by pre-training amendment S5-A1: `10% × 25.000 = 2.500` harvest reward
  per episode. The original historical total-return criterion (`>= 78.11` in `>= 4` seeds) is
  preserved and reported separately.

### 3.2 Conditions trained

All conditions used independently initialized PPO actors/critics from the existing
`PPODiscreteActor`, `PPOCritic`, `PPOAgent`, and `RolloutBuffer` infrastructure read-only, six
actions, per-feature running observation normalization saved in checkpoints, and no parameter
sharing across conditions.

| Condition | Receiver | Observation / substrate | H | Shuffle history |
|---|---|---|---|---:|---|
| `A_H1` | Learned PPO | UTD RAW | 1 | No |
| `A_H3` | Learned PPO | UTD RAW | 3 | No |
| `A_H5` | Learned PPO | UTD RAW | 5 | No |
| `B_H1` | Learned PPO | Scalar RAW (frozen scalar parameters, 12-dim zero-padded to 32) | 1 | No |
| `C_H1` | Learned PPO | UTD BLIND (substrate fields zero; resource/position retained) | 1 | No |
| `C_H5` | Learned PPO | UTD BLIND | 5 | No |
| `E_H1` | Learned PPO | UTD spatially scrambled RAW (frozen permutation `(2,0,4,1,3)` across five local blocks) | 1 | No |
| `F_H5` | Learned PPO | UTD RAW with authorized H=5 history order permuted each decision | 5 | Yes |

Condition D (frozen OD-LGS UTD RAW) is the preserved Stage 4 baseline and was not rerun.

Training protocol: 8 independent training seeds `951001..951008` per condition; 24 episodes per
seed (three cycles over C1–C8 with distance cycle `[6,3,6]`, seed-permuted config order); 800-step
receiver horizon; snapshot at global step 400; PPO hidden 64, lr 3e-4, gamma 0.99, lambda 0.95,
clip 0.2, entropy 0.01, value coefficient 0.5, grad clip 0.5, 4 epochs, minibatch 128, GAE; receiver
total production reward as training objective. Evaluation: deterministic argmax on frozen C1–C8
configs, primary distance 6, secondary distance 3, F_H5 shuffle eval RNG seed `970000 + config_index`.
No evaluation data were used for training or tuning.

### 3.3 Execution completeness

- Training: 64/64 condition-seed runs complete; 64 checkpoints under
  `results/stage5_checkpoints/{condition}/seed{seed}.pt`; training records under
  `results/stage5_training/records/`; summary
  `results/stage5_training/stage5_training_run_summary.json`.
- Evaluation: distance 6 and distance 3 each 64/64 condition-seed records complete, 8 episodes per
  record (512 episodes per distance, 1,024 total); raw `.npz` files under
  `results/stage5_eval_raw/{condition}/seed{seed}/d{distance}_{config}.npz`; summaries under
  `results/stage5_eval_records/`.
- Statistics: `results/stage5_stats/stage5_statistics.json`.
- Exploratory pilot under `results/stage5_pilot/` was excluded from confirmatory evidence and is
  identified as excluded in the integrity manifest.

---

## 4. Distance-6 primary results

`ACTUAL EXPERIMENTAL RESULT` — 8 independent seeds per condition, each seed summarized as the mean
over the 8 frozen C1–C8 deterministic episodes (64 episodes per condition). No missing/failed runs.

| Condition | Mean total | Mean harvest | Mean recovery | Harvest at target | Harvest away | Harvest steps | Harvest freq. | Discovery episodes | Mean degradation | Mean survival |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A_H1` | 65.953 | 53.841 | 4.128 | 0.000 | 53.841 | 538.406 | 0.673 | 0/64 | -0.0157 | 8.000 |
| `A_H3` | 42.210 | 33.623 | 0.600 | 0.352 | 33.272 | 336.234 | 0.420 | 2/64 | -0.0131 | 8.000 |
| `A_H5` | 42.285 | 34.128 | 0.168 | 0.162 | 33.966 | 341.281 | 0.427 | 2/64 | -0.0110 | 8.000 |
| `B_H1` | 81.703 | 73.578 | 0.138 | 0.000 | 73.578 | 735.781 | 0.920 | 3/64 | -0.0129 | 8.000 |
| `C_H1` | 87.329 | 79.336 | 0.001 | 0.000 | 79.336 | 793.359 | 0.992 | 0/64 | -0.0073 | 8.000 |
| `C_H5` | 85.427 | 75.214 | 2.223 | 0.009 | 75.205 | 752.141 | 0.940 | 3/64 | -0.0097 | 8.000 |
| `E_H1` | 66.250 | 58.263 | 0.006 | 0.058 | 58.205 | 582.625 | 0.728 | 1/64 | -0.0187 | 8.000 |
| `F_H5` | 37.565 | 28.759 | 0.818 | 0.003 | 28.756 | 287.594 | 0.359 | 3/64 | -0.0125 | 8.000 |

Additional facts:
- Mean harvest at a **usable** target (`A < 0.01 AND M > 0.1`) was **0.000 for every condition**.
- Mean harvest-at-target steps were `0.000` for `A_H1`; all `A_H1` harvest reward came from
  harvesting away from the target.
- Mean target occupancy (`at_target_steps`) for `A_H1` was `0.000`; all conditions had mean
  `at_target_steps <= 12.562` (max `C_H5`), with most conditions near zero.
- Mean survival was `8.000` in every condition; degradation penalties were small
  (`-0.0187` to `-0.0073`) and not a source of the harvest result.
- Target resource depletion was not positive in the recorded sense for most conditions (mean
  `target_resource_depletion` negative, reflecting resource regeneration at the unoccupied target);
  no condition harvested at the usable target.

### 4.1 Primary Gate C harvest endpoint (`A_H1`)

`PRE-TRAINING REGISTRATION` + `ACTUAL EXPERIMENTAL RESULT`

- Practical threshold per seed: `>= 2.500` harvest reward per episode (10% of oracle reference
  `25.000`).
- Per-seed mean harvest rewards: `[25.988, 79.225, 80.000, 54.138, 73.375, 61.525, 40.000, 16.475]`.
- Qualifying seeds: **8/8** (minimum `16.475`, well above `2.500`).
- Wilson 95% CI for qualifying proportion: `[0.6756, 1.0000]`.
- One-sided exact binomial vs `H0: p = 0.5`: `p = 0.00390625`; `P1` **passes**.
- Mean harvest reward `53.841` exceeds the harvest oracle reference `25.000` in raw harvest reward,
  but the oracle earns its harvest at the target while `A_H1` earns all of it away from the target;
  this is not evidence of target exploitation or overall superiority.

### 4.2 Historical total-return Gate C criterion (`A_H1`)

`HISTORICAL` + `ACTUAL EXPERIMENTAL RESULT`

- Original criterion preserved: per-seed mean total return `>= 78.11` (50% of `156.22`) in `>= 4`
  independent training seeds.
- Per-seed mean total returns: `[34.684, 87.216, 87.995, 62.109, 82.712, 69.506, 78.935, 24.465]`.
- Qualifying seeds: **4/8** (seeds `951002`, `951003`, `951005`, `951007`); operational criterion
  met at its minimum. This is reported separately and is **not** proof of novel learned behavior.

### 4.3 Distance-3 secondary results

`ACTUAL EXPERIMENTAL RESULT` — same protocol, 8 seeds × 8 configs = 64 episodes per condition:

| Condition | Mean total | Mean harvest | Mean recovery | Harvest at target | Harvest away | Discovery episodes |
|---|---:|---:|---:|---:|---:|---:|
| `A_H1` | 66.597 | 56.128 | 2.485 | 0.000 | 56.128 | 0/64 |
| `A_H3` | 39.693 | 28.922 | 2.783 | 1.245 | 27.677 | 8/64 |
| `A_H5` | 44.043 | 35.959 | 0.095 | 0.347 | 35.613 | 1/64 |
| `B_H1` | 83.734 | 71.914 | 3.831 | 0.000 | 71.914 | 2/64 |
| `C_H1` | 87.442 | 79.448 | 0.000 | 0.000 | 79.448 | 0/64 |
| `C_H5` | 84.350 | 73.181 | 3.176 | 0.009 | 73.172 | 3/64 |
| `E_H1` | 63.725 | 55.738 | 0.005 | 0.034 | 55.703 | 1/64 |
| `F_H5` | 36.656 | 28.581 | 0.088 | 0.002 | 28.580 | 0/64 |

Distance-3 results reproduce the same qualitative pattern: `A_H1` qualifies on harvest reward in
all 8 seeds (`[23.850, 79.425, 78.025, 52.013, 76.525, 69.588, 53.213, 16.388]`; P1 `p =
0.00390625`), with zero harvest at target and zero discovery; `P2` again fails
(`p = 0.33984375`), and scalar/BLIND controls again show equal or higher harvest reward.

---

## 5. Fixed-sequence ordered primary tests

`ACTUAL EXPERIMENTAL RESULT` — pre-registered one-sided `alpha = 0.05`, fixed-sequence gatekeeping,
stop at first failure:

| Order | Comparison | Test | Result | Decision |
|---|---|---|---:|---|
| P1 | `A_H1` harvest reward `>= 2.500` in `>= 7/8` seeds | Exact binomial vs p=0.5 | 8/8, `p = 0.00390625` | **Pass** |
| P2 | `A_H5` harvest > `F_H5` shuffled history | Paired exact sign-flip, 8 seeds | mean diff `+5.369`, 95% bootstrap CI `[-10.517, 27.183]`, 3 positive/5 negative, `p = 0.40234375` | **Fail** |
| P3 | `A_H1` harvest > `B_H1` scalar | Paired exact sign-flip, 8 seeds | Not reached in fixed sequence; descriptive mean diff `-19.737`, 95% CI `[-35.370, -3.745]`, one-sided greater `p = 0.9765625` (reverse `p = 0.03125`) | **Not reached; direction contradicts UTD superiority** |

Because `P2` failed, `P3` was not evaluated as a confirmatory fixed-sequence primary. Its
descriptive result is reported for transparency and favors scalar `B_H1`, not UTD `A_H1`.

Secondary comparisons (Holm-corrected within family, 13 tests): none reached Holm significance at
`alpha = 0.05`. Notable unadjusted patterns:
- `A_H5` harvest lower than `A_H1` (mean diff `-19.712`, raw paired `p = 0.0469`, Holm `p = 0.6094`).
- `A_H1` harvest lower than `C_H1` (mean diff `-25.495`, raw `p = 0.9922` for greater direction).
- `A_H1` vs `E_H1` harvest not significant (mean diff `-4.422`, raw `p = 0.7344`).
- `A_H1` recovery vs `B_H1` not Holm-significant (`+3.990`, raw `p = 0.1875`).
- `A_H5` vs `F_H5` recovery not Holm-significant (`-0.651`, raw `p = 1.0`).

---

## 6. Answers to the 12 required questions

### Q1. Did the learned receiver discover the target?

**Classification: Not demonstrated (primary `A_H1`: 0/64; no learned condition shows robust discovery).**

`A_H1` had 0/64 discoveries at distance 6 and 0/64 at distance 3. Across learned conditions at
distance 6, discovery counts were at most 3/64 (`B_H1`, `C_H5`, `F_H5`), `E_H1` 1/64, `A_H3`/`A_H5`
2/64, and `C_H1` 0/64. Historical scripted OD-LGS had 32/32 discovery at distance 6, but it is a
scripted baseline, not a learned receiver. The learned policies did not demonstrate autonomous
target discovery.

### Q2. Did the learned receiver recover the target resource?

**Classification: Not demonstrated.**

`A_H1` mean recovery reward was `4.128` at distance 6 and `2.485` at distance 3, compared with
historical scripted OD-LGS `148.22` and harvest oracle `163.470`. Other learned conditions ranged
from `0.001` to `4.128` mean recovery at distance 6. Recovery can be earned without target
discovery or target occupancy under the existing reward condition, and no condition approached the
historical scripted recovery baseline.

### Q3. Did the learned receiver harvest / retain resource?

**Classification: Partially demonstrated.**

The pre-registered primary **harvest reward** endpoint is demonstrated: `A_H1` mean harvest reward
`53.841`, 8/8 seeds above the `2.500` practical threshold, exact binomial `p = 0.00390625`; distance
3 reproduces 8/8 qualification. However, target-specific harvest/retention is **not demonstrated**:
`A_H1` earned `0.000` harvest reward at the target, `0.000` at a usable target, and all harvest
reward was earned away from the target. This is a positive harvest-reward result under the
registered endpoint, not evidence of target exploitation or trace-specific retention.

### Q4. Did the learned receiver exceed the OD-LGS baseline?

**Classification: Not demonstrated overall (Partially demonstrated on harvest reward only).**

Historical frozen OD-LGS UTD RAW (`D`, not rerun) achieved mean total return `156.22`, recovery
`148.22`, harvest `0.00`, and 32/32 discovery at distance 6. `A_H1` achieved total `65.953` and
recovery `4.128`, far below OD-LGS on those endpoints, while earning harvest reward `53.841` where
OD-LGS earned `0.000`. Thus `A_H1` does not exceed OD-LGS overall; it differs on the harvest
endpoint only, with all harvest away from the target.

### Q5. Was the Gate C operational criterion met?

**Classification: Demonstrated (operational criteria met; scope limited to the registered endpoints).**

- Historical total-return operational criterion: `A_H1` met `>= 78.11` in `4/8` independent seeds
  (minimum required `4`), so the preserved historical criterion is met at its threshold.
- Amended Stage 5 primary harvest criterion: `8/8` seeds met `>= 2.500` harvest reward, exact
  one-sided binomial `p = 0.00390625`, so P1 passes.

These operational criteria are met, but they do not establish target discovery, target-specific
harvest, recovery, temporal-history benefit, or UTD superiority; those claims are addressed
separately below and are not demonstrated.

### Q6. Was the pre-registered statistical procedure followed?

**Classification: Demonstrated (procedure executed as registered; sequence stopped after P2 failure).**

The pre-registered N=8 seeds, unit of analysis (seed mean over C1–C8 distance 6), threshold
`2.500`, exact binomial P1, fixed-sequence P2/P3 paired exact sign-flip tests, Holm correction for
secondary comparisons, bootstrap 95% CIs (10,000 resamples, seed 20261223), Wilson intervals, and
reporting of missing/failed runs were executed. P1 passed; P2 failed (`p = 0.40234375`); P3 was
not reached in the fixed sequence and is reported descriptively only. No post-outcome threshold,
endpoint, or seed changes were made.

### Q7. What was the practical threshold and was it exceeded?

**Classification: Demonstrated (threshold calibration and seed-level exceedance).**

`STAGE5_HARVEST_ORACLE_V1` earned mean harvest reward `25.000` across C1–C8 distance 6. The
pre-registered practical margin was `10% × 25.000 = 2.500` harvest reward per episode. All 8
`A_H1` seeds exceeded it (`min 16.475`, `max 80.000`); all 8 `A_H1` distance-3 seeds also exceeded
it. This establishes practical harvest-reward magnitude, not target-specific harvest.

### Q8. Was there a temporal-history benefit?

**Classification: Not demonstrated.**

Genuine history `A_H3` and `A_H5` did not improve over `A_H1` on harvest reward: mean `33.623`
and `34.128` vs `53.841` for `A_H1`. The pre-registered retention comparison `P2` (`A_H5` > `F_H5`
temporal-shuffled history) failed (`mean diff +5.369`, 95% CI `[-10.517, 27.183]`, 3 positive/5
negative, `p = 0.40234375`). No temporal-history benefit is demonstrated.

### Q9. Did temporal shuffling remove the harvest capability?

**Classification: Contradicted (temporal order was not necessary for harvest reward in this experiment).**

`F_H5` (H=5 authorized history randomly permuted each decision) still earned mean harvest reward
`28.759` at distance 6 and `28.581` at distance 3, above the `2.500` practical threshold, with all
harvest away from the target. `A_H5` vs `F_H5` harvest difference was not significant
(`p = 0.40234375`). Temporal shuffling did not remove the observed harvest reward; the claim that
temporal ordering is necessary for it is contradicted.

### Q10. Did UTD outperform the scalar comparator?

**Classification: Contradicted (for primary harvest reward; UTD superiority not supported).**

`B_H1` (scalar RAW, frozen scalar parameters) earned mean harvest reward `73.578` vs `A_H1`
`53.841` (`A_H1 - B_H1 = -19.737`, 95% CI `[-35.370, -3.745]`, one-sided greater `p = 0.9765625`;
reverse direction `p = 0.03125`). `B_H1` also had higher mean total return (`81.703` vs `65.953`).
`A_H1` had numerically higher recovery (`4.128` vs `0.138`), but this secondary comparison was not
Holm-significant (`Holm p = 1.0`). The data do not support UTD superiority; on the primary harvest
endpoint the scalar comparator performed better.

### Q11. Did blind and spatially scrambled controls remove the effect?

**Classification: Contradicted (substrate dependence of harvest reward is not supported).**

Controls without UTD substrate fields or with destroyed spatial correspondence still earned
substantial harvest reward, all away from the target:
- `C_H1` (BLIND, H=1): mean harvest `79.336`, 8/8 seeds above practical threshold, 0/64 discovery.
- `C_H5` (BLIND, H=5): mean harvest `75.214`.
- `E_H1` (spatially scrambled full UTD RAW): mean harvest `58.263`, 1/64 discovery.

`A_H1` vs `E_H1` harvest difference was not significant (mean diff `-4.422`, raw `p = 0.7344`);
`A_H1` vs `C_H1` was descriptively lower for `A_H1` (`-25.495`). The BLIND and scrambled controls do
not remove the harvest reward, so spatial/temporal UTD substrate dependence is contradicted for this
endpoint.

### Q12. Are the results reproducible across independent training seeds?

**Classification: Demonstrated (positive harvest reward reproducible across all 8 seeds; target discovery is not).**

All 8 independent training seeds in `A_H1` completed 24 training episodes and all 8 met the
practical harvest threshold (`[25.988, 79.225, 80.000, 54.138, 73.375, 61.525, 40.000, 16.475]`),
reproducing at distance 3 (`[23.850, 79.425, 78.025, 52.013, 76.525, 69.588, 53.213, 16.388]`).
All 64 condition-seed training runs and 128 condition-seed evaluation records were complete with
zero errors; checkpoints are saved and hashed. Seed-to-seed variance is substantial (harvest range
`16.475`–`80.000`), and target discovery/recovery were not reproduced by `A_H1` (0/64 discovery).

---

## 7. Claim classification summary

| Question / claim | Classification | Key evidence |
|---|---|---|
| Q1 Target discovery by learned receiver | Not demonstrated | `A_H1` 0/64 discovery; no learned condition robust |
| Q2 Recovery of target resource | Not demonstrated | `A_H1` recovery `4.128` vs OD-LGS `148.22` |
| Q3 Harvest / retention | Partially demonstrated | Harvest reward 8/8 seeds, mean `53.841`; target harvest `0.000` |
| Q4 Exceed OD-LGS | Not demonstrated overall | Total `65.953` vs `156.22`; recovery `4.128` vs `148.22`; harvest `53.841` vs `0.000` |
| Q5 Gate C operational criterion | Demonstrated (operational) | Historical total 4/8 `>=78.11`; P1 harvest 8/8, `p=0.00390625` |
| Q6 Statistical procedure followed | Demonstrated | P1 pass, P2 fail, P3 not reached; Holm secondary |
| Q7 Practical threshold | Demonstrated | Margin `2.500`; all 8 seeds `>=16.475` |
| Q8 Temporal-history benefit | Not demonstrated | `A_H5` `34.128` < `A_H1` `53.841`; P2 `p=0.4023` |
| Q9 Temporal shuffle removes harvest | Contradicted | `F_H5` harvest `28.759`, above threshold |
| Q10 UTD > scalar | Contradicted | `A_H1` `53.841` vs `B_H1` `73.578`; reverse `p=0.03125` |
| Q11 Blind/scrambled controls remove effect | Contradicted | `C_H1` `79.336`, `C_H5` `75.214`, `E_H1` `58.263` |
| Q12 Seed reproducibility | Demonstrated (harvest); not discovery | 8/8 seeds qualify; 64/64 train and 128/128 eval complete |

---

## 8. Limitations and interpretation constraints

`LIMITATION`

1. **Primary harvest reward is not target-specific exploitation.** `A_H1` harvests away from the
   target (`harvest_at_target_reward = 0.000`, `discovery = 0/64`). Harvest reward can be earned by
   selecting HARVEST on resource-bearing cells away from the target. Therefore the positive primary
   endpoint does not establish target discovery, target retention, or trace-specific exploitation.
2. **Harvest-at-target and recovery remain low.** Even when target occupancy occurred briefly in
   some controls, no condition harvested at a usable target; mean recovery stayed far below
   historical scripted OD-LGS and the harvest oracle.
3. **The fixed-sequence primary sequence stopped at P2.** `P3` is descriptive only and its direction
   favors the scalar comparator. No claim of UTD superiority is supported.
4. **Controls and scalar comparator perform at least as well on harvest reward.** BLIND, spatially
   scrambled, and scalar conditions all exceed the practical threshold; substrate and
   temporal-history dependence are not demonstrated.
5. **Small training budget.** Each independent seed was trained for 24 episodes under fixed CPU
   constraints; no tuning on evaluation data was performed. Results are conditional on this
   pre-registered budget and architecture.
6. **Oracle privileges and interpretation.** `STAGE5_HARVEST_ORACLE_V1` uses privileged target
   coordinates/state/resource and is not deployable; it is a reference for calibration and practical
   margin only. The original Stage 4 oracle (`156.22`) is preserved unchanged as a separate
   historical reference.
7. **Distance-3 results are secondary.** They reproduce the distance-6 qualitative pattern and do
   not alter the primary distance-6 Gate C evaluation.
8. **Historical Stage 4 units are not independent trained policy seeds.** OD-LGS comparisons are
   descriptive/historical; no Stage 4 result was rerun or overwritten.

---

## 9. Artifact locations

- Execution manifest: `manifests/stage5_execution_manifest.json`
- Corrected audit and amendment: `STAGE5_CORRECTED_AUDIT.md`, `STAGE5_GATE_C_AMENDMENT.md`
- Snapshots: `results/stage5_snapshots_d6.npz`, `results/stage5_snapshots_d3.npz`,
  `results/stage5_snapshots_metadata.json`
- Leakage tests: `results/stage5_leakage_tests.json` (68/68 passed)
- Oracle calibration and reference: `results/stage5_oracle/stage5_oracle_calibration.json`,
  `results/stage5_oracle/stage5_harvest_oracle_reference.json`
- Training records: `results/stage5_training/records/{condition}/seed{seed}.json`,
  summary `results/stage5_training/stage5_training_run_summary.json`
- Checkpoints: `results/stage5_checkpoints/{condition}/seed{seed}.pt` (64)
- Evaluation records: `results/stage5_eval_records/{condition}/seed{seed}_d{distance}.json` (128),
  summaries `stage5_eval_run_summary_d6.json`, `stage5_eval_run_summary_d3.json`
- Raw evaluation trajectories: `results/stage5_eval_raw/{condition}/seed{seed}/d{distance}_{config}.npz`
  (1,024 files)
- Statistical analysis: `results/stage5_stats/stage5_statistics.json`
- Final integrity manifest: `results/stage5_reproducibility_integrity_manifest.json`
- Exploratory pilot (excluded): `results/stage5_pilot/`

**End of Stage 5 execution report.**
