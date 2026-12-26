# Stage 5 Spatial Observation Intervention — Report

**Experiment ID:** `stage5_spatial_observation_intervention_v1`  
**Version:** `1.0`  
**Date:** 2026-12-26  
**Directory:** `results/stage5_pilot_v2/spatial_observation_intervention/`  
**Arms:** `ARM_A_ORIGINAL_FIVE_CELL` (control) vs `ARM_B_DIRECTIONAL_FIELD` (intervention)  
**Training seeds:** `954001..954008` (8 matched independent seeds per arm)  
**Evaluation:** deterministic argmax on 3 datasets × 8 configs × 8 seeds per arm = 384 episode traces  

---

## 1. Preliminary review and prior evidence

The mandatory preliminary review was reconstructed from the frozen Stage 5 audit and
correction artifacts without modifying any of them:

- **Prior spatial/temporal audit** (`stage5_spatial_observability_temporal_inference_audit`):
  - Classification: `MIXED_OBSERVABILITY_AND_POLICY_FAILURE`.
  - Five-cell local window covered only **208 / 90,100 = 0.2309%** of in-window usable
    decisions, leaving **99.7691%** of usable decisions spatially unobserved.
  - When the target was in the window, raw local `A`/`M` discriminated readiness
    **exactly (895/895: TP 208, TN 687, FP 0, FN 0)**.
  - Target-specific temporal inference was not established (H5−H1 AUROC **+0.00684**,
    H10−H1 **+0.00218**).
  - Policy utilization failed: **0/208** approach actions at usable in-window target
    states, **178** away, **30** stationary; action selection was readiness-invariant.
- **Memory-observation correction** (`stage5_memory_observation_correction`):
  - Numerical memory representation fix verified but no learning gain
    (`CORRECTION_NUMERICALLY_VALID_BUT_NO_LEARNING_GAIN`); 0/8 seeds reached Gate C
    threshold 98.24 in either arm; usable-target harvest reward **0.0**.
- **Original environment/train/eval/oracle reconstruction**: `stage5/env_wrapper.py`,
  `stage5/receiver.py`, `stage5/train.py`, `stage5/evaluate.py`,
  `stage5/constants.py`, `stage5/oracle.py`, `preflight/scalar_observation_wrapper.py`,
  and `ma_env.py`; reward coefficients on the actual environment are
  `reward_resource=1.0`, `reward_degradation=-0.5`, `reward_recovery=0.3`,
  `reward_survival=0.01`, `harvest_yield=0.1`; usability rule is
  `activation < 0.01 and memory > 0.1` (post-step in env reward; pre-step reported
  separately for decision-state diagnostics).
- **Offline local directional information analysis** on the 102,400 frozen original
  evaluation-derived decision states (`raw/derived_steps.npz`):
  raw local `M` neighbour argmax selected a target-distance-reducing direction on
  **91.46%** of steps; difference/contrast ordering on **91.37%**; frozen sign-log
  contrast block on **90.81%**; five-field contrast sum on **79.76%**. Per-block
  `RunningNormalizer` had degraded the raw `M` directional ordering, identifying a
  concrete local directional/ordering deficit addressable without expanding the
  sensor footprint.

---

## 2. Architecture comparison and selected intervention

Full offline comparison is in `observation_architecture_comparison.json`. No training
was performed during candidate selection.

| Candidate | Smallest variants / coverage evidence | Decision |
|---|---|---|
| **A. Larger local footprint** | Usable coverage: 3×3 (9 cells) **0.333%**; extended cross r2 (9) **1.427%**; L1 r2 (13) **1.529%**; 5×5 r2 (25) **1.983%**; L1 r3 (25) **13.426%**; L1 r4 (41) **15.479%**. All reasonable small footprints leave >98% of usable decisions uncovered; the 41-cell option is forbidden as a coverage-only choice and changes sensor scope/meaning. | **Rejected** |
| **B. Directional / field-based contrast features** | Preserves original five-cell footprint/frame/order and appends 20 deterministic local field contrasts. Offline M contrast direction reduces target distance on **90.81%** of steps; five-field sum **79.76%**; input dim 32→52 only. No target/readiness/global/resource/position/future inputs. | **Selected** |
| **C. Spatially selective observation** | Global exposure of target position is a waypoint oracle; the scripted target is the global maximum-`M` cell in the initial snapshot for **8/8** configs, so global saliency/top-k selection acts as a target-identity proxy and changes sensor scope. No defensible local-only selector resolved the deficit. | **Rejected** |
| **D. Temporal history only** | Prior audit shows negligible added discrimination (H5−H1 **+0.00684**, H10−H1 **+0.00218** AUROC) and prior history conditions failed; adds input dimension/compute without new mechanism. | **Rejected** |

**Selected:** Candidate **B**, `ARM_B_DIRECTIONAL_FIELD`.

Arm B appends to the original 32-d frame (five blocks `self,N,S,W,E` ×
`A,M,D,B,S,resource_norm`, then normalized `x,y`) 20 features ordered field-major,
direction-minor `(A,M,D,B,S) × (N,S,W,E)`:

`frozen_sign_log(neighbor_f − self_f) = sign(d)·log10(1 + |d|/1e-8)/8`

evaluated in float64 and stored float32. Direction order corresponds to block offsets
`N=(0,-1), S=(0,1), W=(-1,0), E=(1,0)`. The first 32 dims retain the original
`RunningNormalizer` (dimension 32); the appended 20 dims bypass normalization unchanged.
The only PPO architecture change is the unavoidable first-layer input width 32→52;
hidden width 64, action head, optimizers, and all PPO hyperparameters are identical.

---

## 3. Matched protocol and preflight validation

All 10 mandated preflight checks **PASSED** before any training
(`preflight_validation.json`, status `PASS`, 10/10):

1. Observation dimensions/ordering: A 32, B 52; prefix exact; suffix recomputed and
   field-major ordering verified.
2. Value fidelity: observations exact float32 match to direct environment state.
3. No privileged target information: feature function takes only the current local
   32-d frame; invariant to resource/position perturbations; responds to substrate
   fields; no target coordinates/readiness labels/global state.
4. No future leakage: observation matches pre-step state at decision time; repeated
   `observe()` non-mutating; H=1; no post-action state in decision observation.
5. Spatial mapping: block offsets and spatial direction labels verified against grid.
6. Action mapping: action constants 0 HARVEST, 1 REST, 2 N, 3 S, 4 E, 5 W verified;
   identical positions across arms under identical actions.
7. Identical substrate transitions: paired random action sequences over 1,600 steps
   across two configurations produced **zero** difference in grid state, resource,
   rewards, or receiver positions.
8. Reward identity/accounting: all coefficients unchanged; components sum to total;
   target usability rule unchanged; zero Arm A/B reward differences.
9. Deterministic inference/replay: deterministic actions and checkpoint round-trip
   probabilities matched exactly.
10. Checkpoint/evaluation separation: evaluation read-only; normalizer and training
    counters unchanged; disjoint evaluation RNG bases; held-out snapshots present.

Matched invariants: identical snapshots, substrate equations/coefficients, sender and
target schedules, reward formula and coefficients, action set, target-usability rule,
termination, PPO hyperparameters (`hidden_dim=64`, lr 3e-4, γ 0.99, λ 0.95, clip 0.2,
entropy 0.01, value 0.5, grad clip 0.5, epochs 4, minibatch 128, GAE), training budget
(24 episodes/seed on `[6,3,6]` distance cycle), schedules per seed (verified identical
across arms), independent training seeds `954001..954008`, deterministic argmax
evaluation, and unchanged Gate C threshold.

Seeds registered/used: training `954001..954008`; evaluation RNG base `973000` for
original `C1..C8` d6/d3 and `974000` for held-out reflected `C1v..C8v` d6.

---

## 4. Training results (raw: `raw/training_summary.json`, `training_results.json`)

Training completed **16/16 runs** (8 seeds × 2 arms), 24 episodes each, no errors or
exclusions; total wall time 1,145.6 s. All checkpoints preserved.

Pooled per-arm training metrics (mean over 192 episodes per arm):

| Metric (per-episode mean) | Arm A | Arm B | B − A |
|---|---:|---:|---:|
| Total reward | **42.681** | **39.017** | −3.664 |
| Harvest reward | 34.204 | 31.005 | −3.199 |
| Recovery reward | 0.489 | 0.022 | −0.467 |
| Survival reward | 8.000 | 8.000 | 0.000 |
| Degradation reward | −0.012 | −0.010 | +0.001 |
| Harvest steps | 342.04 | 310.05 | −31.98 |
| At-target steps | 2.604 | 0.281 | −2.323 |
| Discovery rate (episode fraction) | 3.65% | 2.60% | −1.04 pp |
| Harvest-at-target reward | 0.017 | 0.004 | −0.013 |
| Harvest-at-usable-target reward | **0.000** | **0.000** | 0.000 |

Across-seed training mean total reward: Arm A mean 42.68 (sd 11.72, range 27.85–59.10);
Arm B mean 39.02 (sd 15.41, range 14.68–58.60). Per-seed paired delta B−A:
`954001 −42.27`, `954002 +12.74`, `954003 −8.07`, `954004 −0.50`, `954005 +22.29`,
`954006 +0.96`, `954007 −1.14`, `954008 −13.32` (mean −3.66, high variance). Both arms
learned predominantly to harvest local resources away from the target; no seed achieved
usable-target harvesting during training.

---

## 5. Deterministic evaluation results (raw: `raw/eval_summary.json`, `evaluation_results.json`)

Evaluation completed **48/48 runs** (2 arms × 3 datasets × 8 seeds), 384 episode traces,
all checkpoints verified unchanged before/after evaluation. PPO policies were frozen;
actions are deterministic argmax.

### 5.1 Gate C primary assessment (unchanged threshold)

Gate C definition preserved: harvest-capable oracle total reward **196.47**, Gate C
threshold **98.24**, requiring **≥ 4 of 8 independent seeds** with per-seed mean episode
total reward ≥ 98.24.

| Dataset | Arm | Per-seed mean total reward (seeds 954001..954008) | Seeds ≥ 98.24 | Gate C |
|---|---|---|---:|---|
| original `C1..C8` d6 | A | 74.45, 81.36, 84.59, 33.69, 87.88, 33.11, 52.03, 46.97 | **0/8** | **FAIL** |
| original `C1..C8` d6 | B | 33.86, 87.14, 28.90, 73.61, 86.99, 77.90, 45.38, 42.21 | **0/8** | **FAIL** |
| held-out `C1v..C8v` d6 | A | 80.00, 77.96, 75.60, 34.26, 87.85, 34.90, 60.69, 41.51 | **0/8** | **FAIL** |
| held-out `C1v..C8v` d6 | B | 44.08, 85.56, 31.54, 71.98, 81.73, 87.93, 46.62, 38.45 | **0/8** | **FAIL** |
| original `C1..C8` d3 (secondary) | A | 82.00, 81.27, 65.54, 33.97, 85.27, 22.74, 46.48, 22.58 | **0/8** | **FAIL** |
| original `C1..C8` d3 (secondary) | B | 41.95, 86.63, 32.04, 77.17, 86.82, 71.02, 53.25, 29.78 | **0/8** | **FAIL** |

For reference only (not substituted for Gate C), historical total-return threshold
78.11 was reached by 3/8 (A) and 2/8 (B) on original d6, 3/8 and 2/8 on d3, and 2/8 and
3/8 on held-out d6. The user-specified primary threshold 98.24 was never modified.

Across-seed mean total reward summary:

| Dataset | Arm | Mean | SD | Median | Min | Max |
|---|---|---:|---:|---:|---:|---:|
| original d6 | A | 61.760 | 22.900 | — | 33.11 | 87.88 |
| original d6 | B | 59.498 | 24.346 | — | 28.90 | 87.14 |
| held-out d6 | A | 61.596 | 21.899 | — | 34.26 | 87.85 |
| held-out d6 | B | 60.986 | 23.141 | — | 31.54 | 87.93 |
| original d3 | A | 54.981 | 26.868 | — | 22.58 | 85.27 |
| original d3 | B | 59.832 | 23.638 | — | 29.78 | 86.82 |

Paired seed-level delta (B − A) in episode mean total reward: original d6
**−2.262** (sd 34.66; B better in 3/8 seeds), held-out d6 **−0.609** (sd 33.31; B better
in 3/8), original d3 **+4.852** (sd 31.31; B better in 6/8). No consistent or
generalizing improvement; variance dominates differences. Both arms fail Gate C in
every dataset.

### 5.2 Reward components and exploitation

Pooled over 64 episodes per arm/dataset (post-step outcome definitions):

| Dataset | Arm | Survival | Harvest | Recovery | Degradation | Harvest-at-usable-target reward | Harvest-at-target reward | Harvest-away reward |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| orig d6 | A | 8.000 | 47.211 | 6.562 | −0.014 | **0.000** | 0.900 | 46.311 |
| orig d6 | B | 8.000 | 51.481 | 0.030 | −0.013 | **0.000** | 0.000 | 51.481 |
| held-out d6 | A | 8.000 | 47.692 | 5.917 | −0.013 | **0.000** | 1.406 | 46.286 |
| held-out d6 | B | 8.000 | 52.989 | 0.010 | −0.013 | **0.000** | 0.000 | 52.989 |
| orig d3 | A | 8.000 | 41.153 | 5.840 | −0.013 | **0.000** | 1.334 | 39.819 |
| orig d3 | B | 8.000 | 51.815 | 0.030 | −0.013 | **0.000** | 2.419 | 49.395 |

Arm B earned slightly more harvest reward but essentially all of it **away from the
target**; recovery reward collapsed to near zero (0.01–0.03). Neither arm earned any
usable-target harvest reward. Total reward remains far below the 98.24 threshold and is
sustained by away-from-target resource harvesting plus 8.0 survival reward.

### 5.3 Discovery, target entry, usable-target occupancy and exposure

- **Discovery** (post-step at target with target usable, episode fraction):
  orig d6 A 3.125% (2/64), B 4.688% (3/64); held-out d6 A 4.688% (3/64), B 3.125%
  (2/64); orig d3 A 3.125% (2/64), B 4.688% (3/64). Mean first-discovery step (among
  discovering episodes): orig d6 A 342.0, B 370.3; held-out d6 A 335.7, B 198.0;
  orig d3 A 154.5, B 369.0. These are tiny counts (2–3 episodes per arm/dataset) with no
  consistent B advantage.
- **Target occupancy** (any target state): orig d6 A 7.8125% of episodes, B 4.6875%;
  orig d3 A 7.8125%, B 12.5%; held-out d6 A 9.375%, B 3.125%.
- **Usable-target occupancy / exposure** (pre-step decisions): mean
  `0.03125` steps/episode for A (2/64 episodes, max run 1) and `0.046875` steps/episode
  for B (3/64 episodes, max run 1) on orig d6; held-out d6 A `0.046875` (3/64) vs B
  `0.03125` (2/64); orig d3 A `0.03125` vs B `0.046875`. Post-step usable occupancy
  rates are `3.9e-5`–`5.9e-5`. This is even lower occupancy than the prior frozen audit;
  exposure remains negligible in both arms.
- **False discovery** (reached target while unusable before any usable discovery):
  rare, and no evidence of improved readiness discrimination from B.

### 5.4 HARVEST timing, HARVEST outside usable states, REST/movement selection

- **Harvest frequency**: Arm A harvests 59.0% (d6 orig), 59.6% (held-out), 51.4% (d3)
  of all steps; Arm B harvests 64.4%, 66.2%, 64.9%. Both arms are dominated by HARVEST
  away from the target.
- **Correctly timed HARVEST (pre-step usable-target decision state)**: A selected
  HARVEST at **2/2** pre-step usable-target decisions (d6 orig), **2/2** (d3),
  **3/3** (held-out); B selected HARVEST at **0/3** (d6 orig), **0/3** (d3), **0/2**
  (held-out). Counts are extremely small (2–3 decisions per 64 episodes = 51,200
  steps), so this is not statistically meaningful evidence of learned timing.
- **Post-step usable-target HARVEST**: **0 steps and 0.0 reward in both arms on all
  datasets**. HARVEST at target while unusable occurred (e.g., orig d6 mean 9.0 steps/
  episode A, 0.0 B; held-out 14.06 A, 0.0 B; orig d3 13.34 A, 24.91 B), with no
  usable-target reward. HARVEST away from target accounts for essentially all harvest
  actions (orig d6: 472.1 steps/episode A, 514.8 B; held-out: 476.9 A, 529.9 B).
- **REST/movement at usable states**: REST rate at pre-step usable target/adjacent
  usable states is **0.0 for both arms** across datasets (the pre-step usable target
  sample is tiny). At pre-step usable adjacent states, A chose HARVEST 81.0–81.8% on
  original d6/d3 (held-out 38.5%), B chose HARVEST 61.9–68.4% (held-out 0.0%);
  approach-action rates at adjacent usable states are noisy (A 0.17–0.31, B 0.25–0.38
  on d6/d3; held-out A 0.31, B 0.33). Overall action distribution is dominated by
  HARVEST (59–66%), REST low/uneven (A 26–34%, B 1–3%), movement ~10–16%.
- **Movement toward/away target**: movement-toward fraction per step is only
  A 4.9% / B 3.1% (orig d6), A 4.6% / B 5.8% (orig d3), A 4.5% / B 2.9% (held-out).
  Time-averaged distance to target: orig d6 A 9.27, B 15.40; held-out A 9.66, B 15.44;
  final distance A 11.86 / B 18.80 (orig d6), A 12.02 / B 18.64 (held-out). Both arms
  end farther from the target than the fixed start distance 6, i.e., they did not learn
  sustained target approach; B is farther on average.
- **Stimulus–action following**: raw local `M` cue (when cue reduces distance) was
  followed on only 5.5% (A orig d6), 5.1% (A d3), 4.9% (A held-out); Arm B followed raw
  `M` cue 2.4%, 8.9%, 2.2% and its new contrast-`M` cue 2.4%, 8.9%, 2.2%. Policies rarely
  act on available target-direction information.

### 5.5 Policy sensitivity to new Arm B information

Arm B raw traces include re-evaluation with the 20 new directional features zeroed or
sign-negated. Across all steps and datasets:
- zeroing the new feature block changed the deterministic action on **28.5–32.5%** of
  steps (mean total-variation distance **0.194–0.201**);
- sign-negating it changed the action more and produced TV distance **0.324–0.329**.
- Action distributions shifted substantially under ablation (e.g., orig d6 B actual
  HARVEST 64.4%, W 11.4%; zeroed HARVEST 66.9%, W 19.9%; negated HARVEST 55.8%, W 18.7%).
So Arm B's policy is **not insensitive** to the new information; it demonstrably uses it
to alter action probabilities. However, this utilization does not translate into
target-aligned navigation, readiness timing, usable-target occupancy, or harvesting:
the feature-driven action changes mostly alter which direction/action is chosen in the
persistent away-from-target harvesting regime.

---

## 6. Causal interpretation

1. **Observation information gain:** Yes. The preflight-validated Arm B adds explicit,
   normalizer-invariant local directional contrasts computable from the same five-cell
   frame. Offline these features carry strong target-direction information (M contrast
   toward 90.8%; five-field sum 79.8%), and frozen Arm B policies show non-trivial
   deterministic action sensitivity to the new block (≈30% action changes, TV ≈0.20).
   No privileged target/readiness/global/future information is injected; paired substrate
   transitions/rewards are bit-identical.
2. **Navigation gain:** No. Arm B does not reduce time-averaged or final distance to
   target relative to Arm A, has lower raw cue-following on original d6/held-out, and
   discovery remains 2–3 episodes per 64 with inconsistent direction across datasets.
3. **Readiness identification gain:** Not established as a behavioral gain. Offline
   readiness discrimination was already exact in-window for raw fields; no increase in
   usable-target exposure (0.031–0.047 steps/episode vs ~0.031 for A) or successful
   usable-target harvest appeared.
4. **Correctly timed HARVEST gain:** No. Usable-target harvest reward is exactly **0.0**
   for both arms on all datasets; pre-step correctly timed HARVEST counts are 2–3 for A
   and 0 for B, based on 2–3 decision events total, and post-step usable-target harvest
   is zero. Both arms harvest overwhelmingly outside usable target states.
5. **Attribution:** Differences are attributable to the observation change because all
   other components (substrate, rewards, actions, schedule, seeds, PPO hyperparameters,
   evaluation protocol, Gate C threshold) were matched and verified in preflight. There
   is no silent reward/PPO/duration/exploration/substrate change. Arm B's modest reward
   shifts (+4.85 mean on d3, −2.26/−0.61 on d6) are inconsistent across datasets, dwarfed
   by seed variance (sd ≈31–35), and driven by away-from-target harvest rate rather than
   target exploitation. Observation information gain occurred **without learning gain**.

Because both arms fail Gate C and the learned policy still predominantly harvests local
resources away from the target, the limiting factor is not simply missing local
directional observation. Additional sensor expansion is **not** recommended on the basis
of these results; the dominant limitation remains policy learning/utilization of
target-directed exploration and correctly timed exploitation. Per protocol, no training
duration extension or early stopping was applied.

---

## 7. Failures, deviations, and integrity

- **Failures/exclusions:** None in execution: training 16/16 complete, evaluation 48/48
  complete, all checkpoints verified unchanged by evaluation. All raw traces and
  checkpoints preserved. Both arms failed the scientific Gate C criterion (0/8 seeds
  ≥98.24), which is the substantive negative result.
- **Candidate exclusion:** 41-cell L1 r4 footprint was not selected (rejected on
  coverage-only mandate and sensor-scope grounds); no sensor radius increase was made.
- **Deviations recorded:** (i) The local package directory was named `experiment_code`
  instead of `code` to avoid collision with the Python standard-library `code` module
  when importing torch via `stage5.receiver`; this is an implementation isolation detail
  and does not affect observations/models. (ii) During preflight implementation,
  `common.py` documented `harvest_yield` was corrected from an initial 10.0 expectation
  to the actual environment value 0.1 before any training; no trained model or data
  preceded this correction. No reward, PPO, protocol, threshold, or seed changes were
  made.
- **Integrity:** Before snapshot (`raw/protected_before_snapshot.json`) captured Git
  branch `defect-correction-baseline`, HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`,
  33 porcelain lines, and 6,761 protected file hashes excluding only this new directory.
  All writes occurred inside this isolated directory; after snapshot and manifest
  (`integrity_manifest.json`) verify protected files/historical evidence unchanged, Git
  branch/HEAD/status unchanged, all 9 deliverables present, all JSON valid, and no
  `__pycache__`/`.pyc` inside the new directory. No commit, push, reset, or branch change
  was performed.
- **Deliverables present:** `SPATIAL_OBSERVATION_INTERVENTION_REPORT.md`,
  `EXPERIMENT_DESIGN_AND_RATIONALE.md`, `observation_architecture_comparison.json`,
  `preflight_validation.json`, `training_results.json`, `evaluation_results.json`,
  `policy_utilization_comparison.json`, `seed_level_statistics.json`,
  `integrity_manifest.json`. Raw training/evaluation traces, records, summaries,
  preflight traces, and checkpoints are under `raw/` and `checkpoints/`.

Final decision:

OBSERVATION_INFORMATION_GAIN_WITHOUT_LEARNING_GAIN
