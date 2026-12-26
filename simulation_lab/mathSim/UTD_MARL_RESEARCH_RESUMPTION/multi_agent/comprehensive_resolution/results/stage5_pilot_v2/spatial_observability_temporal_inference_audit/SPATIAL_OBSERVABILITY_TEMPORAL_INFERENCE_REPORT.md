# Stage 5 Spatial Observability and Temporal Inference Audit Report

**Audit ID:** `stage5_spatial_observability_temporal_inference_audit`  
**Primary condition:** Stage 5 `A_H1` frozen deterministic evaluation trajectories  
**Isolation:** all audit outputs are confined to `results/stage5_pilot_v2/spatial_observability_temporal_inference_audit/`  
**Primary classification:** declared once at the end of this report.

---

## 0. Executive summary

This audit asked whether the five-cell local observation window of Stage 5 `A_H1` provides sufficient spatial and temporal information for the frozen policy to identify and exploit usable target states. It separates four questions that must not be conflated:

| Aspect | Question | Result |
|---|---|---|
| **A. Spatial coverage** | Does the five-cell window contain the target often enough? | **FAIL.** Only **208 / 90,100 = 0.2309%** of usable-target decisions have the target inside the window; **89,892 / 90,100 = 99.7691%** of usable decisions occur while the target is outside the window. Only **10 / 128 episodes** ever enter the window and only **7 / 128** ever have a usable in-window decision. |
| **B. Local state observability** | When the target is in the window, does the observation expose the true target state? | **PASS conditional on geometric coverage.** Raw target-block `A` and `M` exactly equal true pre-step target `A` and `M` on **895 / 895** in-window steps (max absolute error 0.0). The readiness rule `A < 0.01 and M > 0.1` has **TP=208, TN=687, FP=0, FN=0** (accuracy 1.0, balanced accuracy 1.0) with both raw fields and policy-visible normalized fields. This does not repair the 99.77% coverage failure. |
| **C. Temporal observability / inferability** | Can the policy infer target state outside the window from past/current ordinary observations? | **Target-specific temporal inference is NOT established.** Readiness has a shared episode phase: all 128 episodes are unusable at steps 1–85, then ~99% usable. Leakage-free models using ordinary observations score out-of-window AUROC ~0.92, but this is largely a warm-up/clock phase proxy: history adds only +0.00684 AUROC over current observations (HGB H5 vs H1), a step-index rule alone achieves balanced accuracy 0.9503, and only **1 / 133** readiness transitions is bracketed by two in-window observations. 132 / 133 transitions occur with target outside the window at the new step. |
| **D. Policy utilization** | When target state and direction are actually observable, does the frozen policy exploit them? | **FAIL.** On the **208** usable adjacent-target in-window decisions, exact approach action is selected **0 / 208** and actual movement toward target is **0 / 208**; 178 / 208 (85.58%) move away and 30 / 208 (14.42%) stay stationary. Policy chooses HARVEST on all 9 usable N-block steps (9/9), MOVE_E on all 2 usable S-block steps (2/2), and REST/MOVE_E on all 197 usable W-block steps (21 REST, 176 MOVE_E), never the required approach move. In N and S blocks the action distribution is essentially unchanged between usable and unusable target states. |

**Overall:** the five-cell architecture is geometrically insufficient, local target fields are representationally faithful when present, temporal history does not rescue target-specific state inference, and the frozen policy does not exploit the observable target state. The audit does **not** pass Stage 5 Gate C.

---

## 1. Data, provenance, and read-only protocol

### 1.1 Primary data (read-only)

- Evaluation trajectories: `results/stage5_eval_raw/A_H1/seed{951001..951008}/{d6,d3}_C{1..8}.npz` — **128 episodes × 800 decision steps = 102,400 decision steps**.
- Evaluation episode records: `results/stage5_eval_records/A_H1/seed*_d*.json`.
- Frozen checkpoints: `results/stage5_checkpoints/A_H1/seed*.pt` (8 checkpoints replayed read-only; SHA-256 in `integrity_manifest.json` and `target_readiness_observability.json`).
- Registered geometry/config targets from `manifests/stage4_execution_manifest.json`; target position was used **only offline** for audit measurement and scoring, never as an agent input.
- Source constants and environment definitions were read read-only from `stage5/` and `preflight/`. No source, equation, coefficient, reward, observation, sensor radius, PPO configuration, checkpoint, dynamics, or existing evidence was modified. No training or Minecraft execution occurred.

### 1.2 Decision-time convention and geometry

- All delivered metrics index decision steps **1-based** within each 800-step episode (`step = h + 1` for derived 0-based `h`). Observation and state fields are pre-decision unless explicitly described as post-step.
- `pre_position`: registered start position at step 1; previous recorded `receiver_positions` for steps ≥ 2.
- `post_position`: recorded `receiver_positions` after the decision at that step.
- **In-window** iff target offset `(target_x - pre_x, target_y - pre_y)` is one of `LOCAL = [(0,0), (0,-1), (0,1), (-1,0), (1,0)]`: self, N, S, W, E, i.e. Manhattan distance ≤ 1. Equivalently verified across all steps: `in_window == (distance_manhattan <= 1)`.
- Block indices: `0=self, 1=N, 2=S, 3=W, 4=E`. Actions: `0=HARVEST, 1=REST, 2=MOVE_N, 3=MOVE_S, 4=MOVE_E, 5=MOVE_W`. Required adjacent approach actions: N→MOVE_N, S→MOVE_S, W→MOVE_W, E→MOVE_E.
- **Readiness / usable:** pre-step target activation `A < 0.01` **and** target memory `M > 0.1`.
- **Movement class:** compares Manhattan target distance after the action vs before: toward if decreased, away if increased, stationary if unchanged (includes HARVEST, REST, and blocked moves).

### 1.3 Reconstruct validation (all pass)

From `code/reconstruct.py` / `raw/derived_episodes.json`:

- 128 episodes, 102,400 steps reconstructed.
- Frozen policy deterministic argmax vs recorded action mismatch count: **0 / 102,400**.
- In-window target-block raw `A`/`M` exact float32 matches true pre-step target `A`/`M`: **895 / 895**; maximum absolute errors 0.0.
- Threshold mismatch between reconstructed `(pre_A < 0.01) & (pre_M > 0.1)` and shifted recorded `target_usable` / initial state: **0 / 102,400**.
- Raw observation field availability: target-cell `A`/`M` fields exist only when the target is in one of the five represented cells; outside-window entries are kept **null/NaN**, never zero-filled.

### 1.4 Protected-file and Git integrity

- Before snapshot: `raw/protected_before_snapshot.json` — 6,738 protected files under `.../multi_agent/comprehensive_resolution` (and `stage5_pilot_v2` etc. within its parent `UTD_MARL_RESEARCH_RESUMPTION`), script `code/capture_before.py`.
- Baseline Git: branch `defect-correction-baseline`, HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`, 33 porcelain lines (all pre-existing untracked files/directories; audit dir was already untracked under `stage5_pilot_v2/`).
- After snapshot: `raw/protected_after_snapshot.json` via `code/capture_after.py`. `code/build_integrity.py` compares before/after snapshots and Git state and records the results in `integrity_manifest.json`. Protected files must be unchanged (0 changed, 0 missing, 0 added); Git branch/HEAD/porcelain must be unchanged.
- Audit scripts never write outside this audit directory. `PYTHONDONTWRITEBYTECODE=1` and single-threaded numerical environment variables were used; `__pycache__`/`.pyc` inside the audit directory are excluded/removed.

### 1.5 Exact commands executed (from `.../multi_agent/comprehensive_resolution`)

```bash
# 1. Baseline protected/Git snapshot (already completed before audit outputs)
PYTHONDONTWRITEBYTECODE=1 python3 results/stage5_pilot_v2/spatial_observability_temporal_inference_audit/code/capture_before.py

# 2. Reconstruct decision-step arrays and validate frozen-checkpoint replay
cd results/stage5_pilot_v2/spatial_observability_temporal_inference_audit
PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/opencode/numba_cache python3 code/reconstruct.py

# 3. Build audit deliverables
PYTHONDONTWRITEBYTECODE=1 python3 code/build_spatial_readiness.py
PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 code/build_temporal.py
PYTHONDONTWRITEBYTECODE=1 python3 code/build_policy.py
PYTHONDONTWRITEBYTECODE=1 python3 code/build_counterfactual.py
PYTHONDONTWRITEBYTECODE=1 python3 code/build_examples.py

# 4. Post-audit protected/Git snapshot and integrity manifest
PYTHONDONTWRITEBYTECODE=1 python3 code/capture_after.py
PYTHONDONTWRITEBYTECODE=1 python3 code/build_integrity.py
```

### 1.6 Metric conventions, units, missingness, and reporting scope

Every metric object reports numerator, denominator, and unit. Pooled-step metrics use denominator = decision steps; episode metrics use denominator = episodes; seed metrics summarize the eight training seeds as separate units and are reported alongside pooled values (seed variation is never collapsed into a single pooled number without the per-seed breakdown). Conditional metrics omit undefined cases from their denominator and explicitly label the denominator (e.g., first-entry statistics use only the 10 entering episodes; approach statistics over usable adjacent steps use only 208 steps; seeds with zero usable adjacent steps have `null` approach rate and are not imputed as zero for conditional seed averages). Outside-window target `A`/`M` values are absent/null and not zero-filled. No UTD biological or cognitive interpretation is made; fields are treated as observable numerical state only.

### 1.7 Deviations and scope limitations

1. No new rollouts, no training, no Minecraft execution, no sensor/environment modification. All counterfactual sensor geometries are offline re-scorings of recorded positions; they do not predict post-intervention policy behavior.
2. `A_H1` is a history-1 (`H=1`) condition, so history H5/H10 sequence models are offline diagnostic counterfactuals, not observations available to the frozen `A_H1` policy.
3. Expanded-footprint counterfactual `A`/`M` sufficiency assumes newly included cells would expose the same six local fields with identical semantics; this is explicitly unmeasured on new cells. Only the baseline 895 in-window steps are directly measured.
4. Derived audit arrays (`raw/derived_steps.npz`, `raw/derived_episodes.json`) were materialized inside the audit directory; they are audit-internal working data, not protected evidence changes.
5. Checkpoint policy probabilities are reconstructed with the saved frozen normalizer (clip ±10) and deterministic actor; argmax matches all recorded actions exactly.

---

## 2. A. Spatial coverage (five-cell window)

Deliverables: `spatial_coverage_metrics.json`, `episode_level_examples.json`.

### 2.1 Pooled-step coverage

| Quantity | Numerator / denominator | Value |
|---|---|---|
| Usable decisions | 90,100 / 102,400 decision steps | 87.9883% |
| Unusable decisions | 12,300 / 102,400 decision steps | 12.0117% |
| Target in five-cell window (all states) | 895 / 102,400 decision steps | 0.8740% |
| Target outside window (all states) | 101,505 / 102,400 decision steps | 99.1260% |
| **Usable and in-window** | **208 / 90,100 usable decision steps** | **0.2309%** |
| **Usable but outside window** | **89,892 / 90,100 usable decision steps** | **99.7691%** |
| Unusable and in-window | 687 / 12,300 unusable decision steps | 5.5854% |
| Unusable but outside window | 11,613 / 12,300 unusable decision steps | 94.4146% |
| Usable fraction of in-window steps | 208 / 895 in-window decision steps | 23.2402% |

- Of the 895 geometrically covered decisions, **687 (76.76%) are unusable**; geometric presence is not the same as observing a usable target.
- Manhattan target distance over all 102,400 steps: mean **11.51**, median **10**, min **0**, max **34**, population std **7.67** cells.
- Distance distribution of usable decisions spans 1–34 (usable steps at distance 1: 208; distance 2: 1,170; distance 3: 10,719; distance 4: 1,850; distance 5: 2,419; distance 6: 15,203; through distance 34: 201). The five-cell window covers only the innermost shell.

### 2.2 Episode-level coverage

- Episodes ever entering window: **10 / 128 = 7.8125%**.
- Episodes with any usable in-window decision: **7 / 128 = 5.46875%**.
- Per-episode usable in-window step counts (all 128 episodes; zeros included): mean **1.625**, median **0**, min **0**, max **197**, population std **14.12** (208/128 = 1.625).
- Per-episode max consecutive in-window run (all 128 episodes; zeros included): mean **5.48**, median **0**, min **0**, max **670**, population std **58.98**. The 670-step run is a single episode; 118 episodes never enter the window.
- Entering episodes and their usable in-window counts:
  - `seed951002_d3_C6`: 670 in-window steps, 9 usable.
  - `seed951005_d6_C2`: 1 in-window step, 1 usable.
  - `seed951005_d6_C7`: 1 in-window step, 1 usable.
  - `seed951005_d3_C2`: 23 in-window steps, 0 usable.
  - `seed951005_d3_C7`: 1 in-window step, 0 usable.
  - `seed951007_d6_C3`: 159 in-window steps, 159 usable.
  - `seed951007_d3_C3`: 16 in-window steps, 16 usable.
  - `seed951007_d3_C6`: 11 in-window steps, 11 usable.
  - `seed951007_d3_C8`: 11 in-window steps, 11 usable.
  - `seed951008_d3_C4`: 2 in-window steps, 0 usable.

### 2.3 Seed-level coverage and variation

Each seed contributes 16 episodes = 12,800 decision steps.

| Seed | In-window steps | Usable in-window steps | Usable steps | Pooled usable coverage rate |
|---|---:|---:|---:|---:|
| 951001 | 0 | 0 | 11,389 | 0 / 11,389 = 0.0000% |
| 951002 | 670 | 9 | 10,723 | 9 / 10,723 = 0.0839% |
| 951003 | 0 | 0 | 11,396 | 0.0000% |
| 951004 | 0 | 0 | 11,326 | 0.0000% |
| 951005 | 26 | 2 | 11,033 | 2 / 11,033 = 0.0181% |
| 951006 | 0 | 0 | 11,409 | 0.0000% |
| 951007 | 197 | 197 | 11,393 | 197 / 11,393 = 1.7291% |
| 951008 | 2 | 0 | 11,431 | 0.0000% |

- **5 / 8 seeds** have zero usable in-window steps; **4 / 8** have zero in-window steps at all.
- Only 3 / 8 seeds (951002, 951005, 951007) have any usable in-window steps; **197 / 208 = 94.71%** of all usable in-window steps come from seed 951007.
- Across-seed distribution of pooled usable coverage rate: mean **0.2289%**, median **0.0%**, min **0.0%**, max **1.7291%**, population std **0.5677 percentage points** (values as fractions 0–1: mean 0.002289, max 0.017291). Pooled-step reporting alone would hide this extreme seed concentration.

### 2.4 Actual movement relative to target (all decisions)

- Toward target: **1,410 / 102,400 = 1.3770%**.
- Away from target: **2,754 / 102,400 = 2.6895%**.
- Stationary relative to target: **98,236 / 102,400 = 95.9336%** (HARVEST, REST, blocked moves).

Thus the frozen policy almost never reduces target distance even over the full episode; detailed conditional movement is in Section 5.

**A assessment:** spatial coverage is insufficient by a wide margin, with strong distance and seed skew. Perfect local representation cannot compensate for target absence.

---

## 3. B. Local state observability (conditional on being in-window)

Deliverable: `target_readiness_observability.json`.

### 3.1 Field fidelity

- On all **895 / 895** in-window steps, raw target-block `A` equals true pre-step target `A` cast to float32 exactly, and raw target-block `M` equals true pre-step target `M` cast to float32 exactly. Both exact-match rates = **100%**, maximum absolute errors = **0.0**.
- The frozen checkpoint normalizer maps raw values to clipped normalized values (`clip((raw-mean)/std, -10, 10)`). Reconstructed target-block population-visible normalized values hit the clipping boundary for `A` on **4 / 895 = 0.4469%** of in-window steps and for `M` on **698 / 895 = 77.9888%** of in-window steps. Inverting approximately and applying the threshold rule still reproduces readiness exactly on this subset.

### 3.2 Readiness discrimination in-window

| Rule | TP | TN | FP | FN | Accuracy | Balanced accuracy | Precision | Sensitivity | Specificity |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw local fields `obs_A < 0.01 & obs_M > 0.1` | 208 | 687 | 0 | 0 | 895/895 = 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| Policy-visible normalized fields (inverted approx.) | 208 | 687 | 0 | 0 | 895/895 = 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

- Raw vs normalized prediction mismatches: **0 / 895**.
- Raw vs true readiness mismatches: **0 / 895**.
- Normalized vs true readiness mismatches: **0 / 895**.

### 3.3 What is observable when outside the window

- Outside-window target-cell `A`/`M` fields in the current observation: **0 / 101,505 outside-window steps** by geometry.
- **89,892 / 90,100 = 99.7691%** of usable decisions lack direct current target-cell `A`/`M` fields.
- Outside-window target state is not replaced by zero; it is absent/null. In-window perfect state representation does not imply that the target state is observable globally.

**B assessment:** conditional on the target being geometrically covered, local `A`/`M` representation is sufficient for the tested readiness threshold (perfect fidelity and discrimination). This is a **representational pass on the covered subset**, not a pass of observability overall.

---

## 4. C. Temporal observability and inferability

Deliverable: `temporal_inference_analysis.json`.

### 4.1 Exposure and entry timing

- Episodes ever entering window: **10 / 128**. First entry step among entering episodes: mean **160.9**, median **189**, min **3**, max **331**, population std **99.48**.
- Episodes with local observation of a usable target: **7 / 128**. First locally observable usable step among those 7: mean **215.86**, median **196**, min **131**, max **331**, population std **60.55**.
- Pooled usable in-window decisions: **208 / 90,100 = 0.2309%**; usable outside decisions: **89,892 / 90,100 = 99.7691%**.

### 4.2 Consecutive observable exposure

All in-window runs pooled across episodes (203 runs):

- Run count: **203**; lengths mean **4.409**, median **1**, min 1, max 670, std 46.84 decision steps.
- Histogram: `{1: 198, 3: 1, 6: 1, 8: 1, 10: 1, 670: 1}`.
- Single-step runs: **198 / 203 = 97.5369%**; runs length ≥ 2: 5 / 203; runs length ≥ 5: 2 / 203.

Usable-target in-window runs pooled (179 runs):

- Run count: **179**; lengths mean **1.162**, median **1**, min 1, max 10, std 1.094 decision steps.
- Histogram: `{1: 175, 6: 1, 8: 1, 9: 1, 10: 1}`.
- Single-step runs: **175 / 179 = 97.7654%**; no usable in-window run exceeds 10 steps.
- Episodes with any in-window run ≥ 2: **5 / 128** (`seed951002_d3_C6`, `seed951005_d3_C2`, `seed951007_d3_C3`, `seed951007_d3_C6`, `seed951007_d3_C8`).
- Episodes with any usable in-window run ≥ 2: **4 / 128**: `seed951002_d3_C6` (length 9, within its 670-step overall in-window run), `seed951007_d3_C3` (length 6), `seed951007_d3_C6` (length 10), `seed951007_d3_C8` (length 8). All other usable in-window observations are isolated single-step runs; `seed951007_d6_C3` has 159 usable in-window steps but all as length-1 runs.
- The 4 pooled usable runs with length > 1 are lengths 6, 8, 9, and 10 (one each); the remaining 175 runs have length 1. The length-9 run is `seed951002_d3_C6` steps 131–139; all non-single-step usable runs are confined to seeds 951002 and 951007.

### 4.3 Readiness transitions: almost all hidden

- Adjacent-step opportunities: 128 × 799 = **102,272** adjacent pairs.
- Total readiness transitions: **133** (rate **133 / 102,272 = 0.1300%** per adjacent pair).
- Episodes with transitions: all 128; histogram: 125 episodes have 1 transition, 1 episode has 2, 2 episodes have 3. First transition step per episode: mean **90.45**, median **86**, min **86**, max **200**, std 14.57.
- New-step geometry of transitions:
  - Target in window at new step: **1 / 133 = 0.7519%**.
  - Target outside window at new step: **132 / 133 = 99.2481%**.
  - Bracketed by two in-window steps: **1 / 133 = 0.7519%** (episode `seed951002_d3_C6`, step 140, unusable→usable in N block).
  - Bracketed both outside window: **132 / 133 = 99.2481%**.
- Among adjacent pair denominators: both-outside pairs = **101,175**, outside-bracketed transition rate = **132 / 101,175 = 0.1305%**; both-in-window pairs = **692**, in-window bracketed transition rate = **1 / 692 = 0.1445%**.
- **There is only one in-window readiness transition in the whole dataset.** Detection latency, pre-transition warning, and sustained exposure spanning a state change cannot be estimated from one event.

### 4.4 Shared warm-up phase explains the high model AUROC

Labels are heavily phase-structured:

- Steps 1–85: usable fraction = **0.0** in all 128 episodes (initial universally unusable phase = **85 decision steps**).
- Step 86: usable fraction **0.562**; step 90: **0.719**; step 100: **0.961**; step 200: **0.992**; step 800: **0.992**.
- Unusable decisions in the initial 85-step phase: **10,880 / 12,300 = 88.4553%**; only **1,420** unusable steps remain after step 85.
- A non-deployable step-index rule (`predict usable iff step > 92`) alone achieves balanced accuracy **0.9503** and accuracy **0.9829**. Step index is not an agent input and was not used in any model feature; this diagnostic shows how much of the label is a shared clock/phase schedule.

Leakage-free sequence diagnostics (8-fold leave-one-training-seed-out; features are only ordinary `obs_input` vectors from steps ≤ current, with early-step padding; no target coordinates, labels, readiness, geometry, distance, episode/config identifiers, future observations, or checkpoint outputs enter features; evaluated on 101,505 out-of-window held-out steps; out-of-window positive prevalence = 88.5592%):

| Model (out-of-window held-out) | AUROC | Balanced acc | Accuracy | Sensitivity | FPR | Average precision |
|---|---:|---:|---:|---:|---:|---:|
| Majority constant usable | 0.5 (single score) | 0.5000 | 0.8856 | 1.0 | 1.0 | 0.8856 |
| H1 current obs, logistic | 0.8436 | 0.6939 | 0.8280 | 0.8678 | 0.4799 | 0.9782 |
| H1 current obs, HGB | 0.9198 | 0.8202 | 0.8908 | 0.9117 | 0.2714 | 0.9884 |
| H5 history (5 frames), logistic | 0.8466 | 0.7323 | 0.8181 | 0.8435 | 0.3790 | 0.9790 |
| H5 history (5 frames), HGB | 0.9266 | 0.8269 | 0.8960 | 0.9165 | 0.2627 | 0.9893 |
| H10 history (10 frames), logistic | 0.8466 | 0.7559 | 0.8190 | 0.8377 | 0.3259 | 0.9791 |
| H10 history (10 frames), HGB | 0.9220 | 0.8266 | 0.8917 | 0.9109 | 0.2576 | 0.9883 |

- Added history barely helps: **H5 − H1 HGB AUROC = +0.00684**, balanced acc **+0.00675**; **H10 − H1 AUROC = +0.00218**. Most of the model score is already available from current local observations ($H=1$), which track the shared episode phase.
- Feature ablation (leave-one-seed-out HGB, current obs): local 30 fields excluding position AUROC **0.8852**, balanced acc **0.7833**; position-only 2 entries AUROC **0.7186**, balanced acc **0.5028** (almost all-positive collapse, FPR 0.9929). Both local fields and position carry phase-correlated signal, not target identity.
- Leave-one-config-out HGB (stricter new-config generalization diagnostic): AUROC **0.9404**, balanced acc **0.7428**, accuracy **0.9221**, FPR **0.4896** — still phase-driven because configs share the warm-up schedule, and balanced accuracy degrades.
- Phase-subset checks (H1 HGB):
  - Steps 86–100, out-of-window: n=1,920, prevalence 0.8286, AUROC **0.6289**, balanced acc **0.5218**, FPR **0.7477** — near chance exactly around the transition zone.
  - Steps 101–800, out-of-window: n=88,731, prevalence 0.9952, AUROC **0.766** (0.7656), balanced acc **0.6488**, FPR **0.6163** — weak discrimination with extreme class skew.
  - Steps 400–800: n=50,803, prevalence 0.9998 (~9 negative steps), AUROC 0.971, balanced 0.973, FPR 0.0 — statistically uninformative about transition detection.

### 4.5 Stale memory / persistence diagnostic

- Using prior in-window target observation as a stale state estimate (target block identified offline; not agent-available without target identity; diagnostic only), **5,506** outside-window steps have a prior in-window observation. Persistence accuracy **0.6110**, balanced accuracy **0.6206**; stale readiness mismatch on **2,142 / 5,506 = 38.9030%** of tracked steps.
- By seed: 951005: 2,625 tracked, 1,435 mismatches (54.67%); 951007: 2,102 tracked, 0 mismatches (0.0%); 951008: 779 tracked, 707 mismatches (90.76%); other seeds have zero tracked outside-after-entry steps. The mismatch is concentrated in seeds where target state changes after the window is left.
- Finite recent history within the baseline geometry (`counterfactual_sensor_coverage.json`) raises usable “seen within last k” coverage only from 208 to **407 / 90,100 = 0.4517%** for k=5 (199 new usable, **0.2214%** of the 89,892 baseline-uncovered usable steps) and **442 / 90,100 = 0.4906%** for k=10 (234 new, 0.2603%); in those tiny tracked samples last observed readiness happened to match current readiness (235/235 for k=5; 285/285 for k=10), but **only 1 / 133 transitions** has recent history at the new step or is bracketed. Finite history does not broadly solve outside-window state tracking.

### 4.6 C assessment

The apparent high out-of-window model AUROC is not evidence that history resolves hidden target-specific states. It reflects the shared initial unusable phase and subsequent nearly-always-usable phase, which current local observations already encode. Temporal history adds negligible discrimination, the only informative near-transition interval (steps 86–100) is near chance, only one transition is bracketed in-window, and stale memory misclassifies 38.9% of tracked steps. **Target-specific temporal inference of unobserved transitions is not established.** No temporal feature or step index leaked into agent inputs.

---

## 5. D. Policy utilization (frozen checkpoint replay)

Deliverable: `policy_utilization_analysis.json`.

### 5.1 Replay fidelity and overall action distribution

- 8 frozen checkpoints; deterministic argmax matches logged actions on **102,400 / 102,400** steps (0 mismatches). No retraining or parameter change.
- Overall selected actions (n=102,400): HARVEST **70,380**, REST **13,785**, MOVE_N **4,161**, MOVE_S **2,049**, MOVE_E **1,030**, MOVE_W **10,995**.
- Outside-window usable (n=89,892): HARVEST 59,264 (65.926%), REST 13,109 (14.583%), moves 17,519 (19.489%): MOVE_N 4,038, MOVE_S 1,970, MOVE_E 803, MOVE_W 10,708.
- Outside-window unusable (n=11,613): HARVEST 10,446 (89.951%), REST 655, moves 512 (4.409%).

### 5.2 In-window behavior by block and readiness

Usable target in window (n=208; block N=9, S=2, W=197, E=0, self=0):

| State | n steps | Selected actions | Approach selected | Mean p(approach) | Actual toward / away / stationary |
|---|---:|---|---:|---:|---|
| usable N (block 1) | 9 | HARVEST 9 | 0 / 9 (0%) | ~0.0000 | 0 / 0 / 9 |
| usable S (block 2) | 2 | MOVE_E 2 | 0 / 2 (0%) | ~0.010 | 0 / 2 / 0 |
| usable W (block 3) | 197 | REST 21, MOVE_E 176 | 0 / 197 (0%) | ~0.075 | 0 / 176 / 21 |
| usable E (block 4) | 0 | — | undefined/null | null | null |
| usable self (block 0) | 0 | — | undefined/null | null | null |
| **All usable adjacent in-window** | **208** | HARVEST 9, REST 21, MOVE_E 178 | **0 / 208 = 0%** | **0.07108** | **0 / 178 / 30** |

- Exact approach action rate on usable adjacent in-window decisions: **0 / 208 = 0.0%**.
- Actual movement toward target on those decisions: **0 / 208 = 0.0%**; away **178 / 208 = 85.5769%**; stationary **30 / 208 = 14.4231%**.
- Mean softmax probability on the required approach action across those 208 steps: **0.07108** (sum 14.785 / 208); mean probability on direct opposite-axis move: **0.68404** (sum 142.279 / 208).

Unusable target in window (n=687):

| State | n steps | Selected actions |
|---|---:|---|
| unusable N (block 1) | 663 | HARVEST 661, MOVE_W 2 |
| unusable S (block 2) | 21 | MOVE_E 21 |
| unusable W (block 3) | 1 | MOVE_N 1 |
| unusable E (block 4) | 1 | MOVE_E 1 |
| unusable self (block 0) | 1 | MOVE_E 1 |

### 5.3 Does policy react to readiness when both readiness classes are observable?

Only N and S blocks have both usable and unusable in-window observations (W has 197 usable vs 1 unusable, not meaningfully comparable; E and self have zero usable):

- **N block:** usable 9 steps all HARVEST (9/9 = 100%); unusable 663 steps HARVEST 661/663 = 99.6983%, MOVE_W 2/663 = 0.3017%; required approach MOVE_N 0% in both; mean p(MOVE_N) usable 1.19e-7 vs unusable 2.33e-6; L1 mean-probability difference **0.02194** (out of max 2). Action distribution is essentially invariant to the readiness difference.
- **S block:** usable 2 steps all MOVE_E (2/2 = 100%); unusable 21 steps all MOVE_E (21/21 = 100%); required approach MOVE_S 0% in both; mean p(MOVE_S) usable ~0.0104 vs unusable ~0.0004; L1 difference **0.20863**, driven mainly by probability mass redistribution away from MOVE_E/MOVE_W? (both still select MOVE_E because it is argmax in both), but no target-approaching response and only 2 usable decisions.
- The policy thus detects neither target direction nor readiness in the in-window states where both are available; its actions are dominated by a fixed block/phase prior (HARVEST in N, MOVE_E in W/S).

### 5.4 Seed-level utilization variation

- Only 3 / 8 seeds (951002, 951005, 951007) have any usable in-window decisions; their usable in-window counts are **9, 2, 197** respectively.
- For all 3 defined seeds, exact approach selection while usable adjacent is **0.0** and actual toward-target movement is **0.0**. The other 5 seeds have **null** (no eligible step), not zero.
- Per-seed usable in-window steps across all 8 seeds: mean 26.0, median 0, min 0, max 197, std 64.70. HARVEST rate while usable in window: 100% (9/9) for 951002; 0% (0/2) for 951005; 0% (0/197) for 951007.
- Policy failure cannot be generalized as a smooth across-seed average; it is measured on the actual eligible observable subset and is consistent across all seeds with any eligible decisions, while coverage itself is concentrated in one seed.

**D assessment:** policy utilization failure is independently measured on steps where target direction and readiness are present. Zero exact approach choices in 208 eligible decisions and near-identical N/S actions across readiness classes show failure to exploit observable target state.

---

## 6. Counterfactual sensor coverage (offline measurement only)

Deliverable: `counterfactual_sensor_coverage.json`. These are **offline counterfactual geometries evaluated on recorded positions**; no sensor was changed and no new rollout or training was performed. Expanded-cell `A`/`M` sufficiency is an extrapolation assuming the same six local fields per cell with unchanged semantics (not directly measured); baseline is directly measured. Privileged-input requirement: all candidates are local-only or ordinary past observations; none requires target coordinates, readiness flags, future information, or hidden global state as agent input (`privileged_input_requirement` = false).

### 6.1 Geometric candidates vs baseline

| Candidate | Cells | Implied obs dim (cells×6+2) | Usable covered / 90,100 | Usable coverage | Episodes with usable coverage | New episodes vs baseline | Max usable in-geometry run (steps) | Transitions with new step in geometry / bracketed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline 5-cell cross (L1 r1) | 5 | 32 | 208 | 0.2309% | 7 | — | 10 | 1 / 1 |
| 3×3 square (Chebyshev r1) | 9 | 56 | 300 | 0.3330% | 9 | 2 | 47 | 3 / 3 |
| Extended cardinal cross radius 2 arms | 9 | 56 | 1,286 | 1.4273% | 13 | 6 | 313 | 4 / 4 |
| Diamond L1 radius 2 | 13 | 80 | 1,378 | 1.5294% | 13 | 6 | 313 | 6 / 6 |
| Square 5×5 Chebyshev r2 | 25 | 152 | 1,787 | 1.9834% | 18 | 11 | 329 | 6 / 6 |
| Diamond L1 radius 3 | 25 | 152 | 12,097 | 13.4262% | 37 | 30 | 708 | 30 / 30 |
| Diamond L1 radius 4 | 41 | 248 | 13,947 | 15.4795% | 49 | 42 | 715 | 46 / 46 |

- Even a 41-cell radius-4 diamond leaves **84.5205%** of usable decisions uncovered, and increases observation dimensionality from 32 to 248 (and requires a newly trained policy).
- History-only candidates at baseline geometry: 5-frame history usable seen within last 5 = 407 / 90,100 = 0.4517% (199 newly usable, 0.2214% of baseline-uncovered); 10-frame = 442 / 90,100 = 0.4906% (234 new, 0.2603% of baseline-uncovered). Current-state A/M sufficiency remains only 208 / 90,100 because stale history is not current target observation. Each brackets only 1 / 133 transitions.
- Single-cell extension marginal diagnostics (adding one cell, not a recommended sensor): top offsets `[-3,0]` covers 5,865 usable steps (14 episodes), `[0,-3]` 2,375 (6), `[0,3]` 1,363 (8), `[-2,0]` 1,000 (8), `[3,0]` 937 (4), `[3,-1]` 591 (3), `[0,4]` 366 (4), `[-2,-2]` 180 (5). Coverage is highly asymmetric and concentrated in particular directional offsets; single-cell or modest symmetric extensions do not address 99.77% uncovered usable decisions.
- Selection warning: coverage alone is not a sufficient selection criterion. Candidate footprint must be judged jointly with dimensionality/cost, information gain (`new usable / 89,892`), exposure continuity, transition coverage, privileged-input freedom, and compatibility with the existing field architecture. The audit does not select a sensor or assume expanded radius/training duration/PPO tuning fixes the failure.

---

## 7. Concrete episode examples

Deliverable: `episode_level_examples.json` contains 6 full trace snippets and a compact summary of all 10 in-window episodes. Offline-information fields are explicitly labeled; observed target-block `A`/`M` are null outside the window.

1. **`seed951001_d6_C1` — no coverage, hidden transition:** 0 / 800 steps in window; 0 usable in-window steps; readiness transition at step 86 occurs with target outside the window; raw target fields null throughout. Illustrates complete absence of target information.
2. **`seed951002_d3_C6` — long run, transition bracket, HARVEST:** 670-step in-window run from step 131; 9 usable steps 131–139 in adjacent N block all selected HARVEST (required MOVE_N, p≈0); readiness transition unusable→usable at step 140 bracketed by two in-window steps; remaining 661 in-window steps unusable, selected HARVEST on 661/663 N-block unusable steps across audit. Only one run brackets a transition.
3. **`seed951007_d6_C3` — oscillation, opposite move:** 159 in-window steps all usable in adjacent W block (steps 331–799, alternating length-1 runs); all 159 selected MOVE_E (required MOVE_W), moving away and stepping out of window; actual toward = 0 / 159.
4. **`seed951005_d6_C2` — single usable S block, MOVE_E:** 1 in-window usable decision at step 203 in S block; selected MOVE_E instead of MOVE_S; transitions at steps 86, 249, 344 all outside window.
5. **`seed951007_d3_C6` — usable W run, REST/MOVE_E:** 11 in-window usable steps in adjacent W block as runs `[(194,10),(205,1)]`; selected REST 9, MOVE_E 2, required MOVE_W 0; actual toward 0.
6. **`seed951005_d3_C2` — early geometric coverage while unusable:** enters window at step 3 while unusable; 23 in-window steps all unusable mostly isolated; transition at step 157 outside window. Shows coverage without usable state.

---

## 8. Decision-rule answers

### Q1. Is the five-cell observation architecture sufficient in principle to identify and act on usable target states?

**No.** Geometric coverage is insufficient: only **208 / 90,100 usable decisions (0.2309%)** have the target inside the five-cell window, **99.7691%** of usable decisions lack target-cell fields, only **10 / 128 episodes** ever enter the window, only **7 / 128** ever observe a usable target in-window, and **197 / 208** usable in-window steps come from a single seed (5 / 8 seeds have none). Distances to target range up to 34 cells (mean 11.51), far beyond a radius-1 cross. In addition, the policy selects the required approach action on **0 / 208** usable adjacent steps. The architecture is not sufficient in practice, and the evidence shows the bottleneck is not merely policy or merely spatial coverage but both together.

### Q2. What information is exactly missing?

When the target is outside the five-cell window (101,505 / 102,400 steps; 89,892 / 90,100 usable decisions):
1. **Target identity/location relative to the agent:** the offset direction and distance are not represented; among the many cells beyond the adjacent four, the observation does not say which contains the target.
2. **Current target-cell local state `A` and `M`:** the readiness sign (`A < 0.01 and M > 0.1`) is unobservable from the current 32-dim observation. Prior historical observations are not available in `A_H1` (H=1), and even offline H5/H10 history adds only ~0.007 AUROC and 199–234 newly covered usable decisions (<0.27% of the uncovered usable steps).
3. **Action-relevant directional correspondence when adjacent is present but not acted on:** this information is actually observable in-window, yet on usable N/S/W adjacent steps the frozen policy fails to choose MOVE_N/MOVE_S/MOVE_W; this is a policy-utilization failure, not missing information.

### Q3. What is the nature of the limitation: spatial/representational, temporal, policy, or mixed?

**Mixed observability and policy failure:**
- **Spatial coverage (A) fails:** 0.2309% usable coverage; 99.7691% usable unobserved.
- **Local representation (B) passes conditional on coverage:** raw and policy-visible normalized `A`/`M` reproduce readiness with TP=208, TN=687, FP=0, FN=0 and exact 895/895 field fidelity. So the failure is not that local `A`/`M` fields are wrong when present.
- **Temporal inference (C) is insufficient/not established for target-specific states:** apparent high AUROC (~0.92) is a shared warm-up phase proxy; history gain over current observations is tiny (+0.00684 AUROC H5 vs H1), step-index alone reaches balanced accuracy 0.9503, steps 86–100 near chance, and only 1 / 133 transitions is bracketed in-window (132 / 133 occur with target outside). Stale memory misclassifies 38.9% of tracked outside steps. Temporal history does not resolve hidden target identity/readiness.
- **Policy utilization (D) fails independently:** on 208 usable adjacent in-window decisions, exact approach selected 0 / 208, actual movement toward target 0 / 208, away 178 / 208, stationary 30 / 208; N/S action distributions unchanged between usable and unusable states. The policy ignores both availability and direction even when the target cell is in observation.

Therefore the overall pattern is a mixed failure: insufficient spatial coverage and policy non-utilization, with temporal target-specific inference unestablished and local representation sufficient only inside the rare covered window.

### Q4. What is the smallest defensible observation intervention suggested by the evidence?

**No single small intervention is established as a fix, and a modest symmetric expansion should not be assumed sufficient.** Offline candidate coverage shows:
- 3×3 square (9 cells, dim 56): 300 / 90,100 = 0.3330% usable coverage (+0.1021 percentage points, 2 new episodes) — does not materially change coverage.
- Extended cardinal cross radius-2 arms (9 cells, dim 56): 1,286 / 90,100 = 1.4273% (6 new episodes) — an asymmetric directional candidate; still leaves 98.57% uncovered.
- L1 radius-2 diamond (13 cells, dim 80): 1,378 / 90,100 = 1.5294% — still leaves 98.47% uncovered.
- L1 radius-3 diamond (25 cells, dim 152): 12,097 / 90,100 = 13.4262% — still leaves 86.57% uncovered, max usable run 708, covers 30 new episodes and 30/133 transitions.
- L1 radius-4 diamond (41 cells, dim 248): 13,947 / 90,100 = 15.4795% — still leaves 84.52% uncovered despite 248 observation dimension.

Temporal history at baseline geometry adds only 199 usable decisions (k=5; 0.2214% of uncovered usable) or 234 (k=10; 0.2603%), and brackets only 1 / 133 transitions.

A defensible next observation intervention must be chosen as an explicit, controlled experiment based on the target-distance distribution and information/cost trade-off — not justified by coverage alone and not simply “increase radius.” If a spatial-expansion intervention is tested, it should specify cells relative to the observed distance distribution and include matched controls, independent training seeds, held-out configs, deterministic evaluation, unchanged rewards/dynamics, and pre-registered coverage/representation/utilization criteria. It must also be paired with a policy learning component capable of using the newly visible target direction/readiness; this audit did not train or evaluate any such intervention and cannot claim a candidate would be sufficient. The prior `memory_observation_correction` experiment already tested one observation-side correction and is protected evidence showing that intervention route was insufficient in its scope.

### Q5. Does the evidence justify a controlled learning experiment or another diagnostic first?

The evidence already localizes **two** independent failures with high confidence on existing deterministic data: spatial coverage (0.2309% usable in-window, severe seed and distance skew) and policy non-utilization (0 / 208 approach actions on observable usable adjacent steps, readiness invariance in N/S blocks). Temporal target-specific inference is not established; additional passive sequence-model diagnostics on the same `A_H1` data are unlikely to change the conclusion because the label is dominated by a shared phase and only one transition is bracketed in-window. A **targeted controlled learning experiment** is justified only if it tests a specific, pre-registered, information-interface intervention (or matched set of alternatives) with a newly trained policy under identical rewards/dynamics, independent seeds, held-out configs, deterministic evaluation, and explicit success criteria beyond coverage alone (e.g., representation fidelity, transition coverage, approach behavior, harvest-at-usable-target). The counterfactual geometry evidence here is sufficient to size and motivate such an experiment honestly, but not to select its winner or assert that any modest expansion fixes the task. If resources do not permit a properly powered controlled intervention with genuine exploration/policy learning, another **targeted diagnostic** should first measure transition detection under deliberately expanded observation or task-structure manipulation rather than repeat passive audits. This audit does not pass Stage 5 Gate C and does not demonstrate that the five-cell `A_H1` observation is sufficient.

---

## 9. Final classification

All four aspects were evaluated separately and the primary classification is:

**`MIXED_OBSERVABILITY_AND_POLICY_FAILURE`**
