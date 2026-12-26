# UTD Memory Observation Fidelity Investigation — Stage 5 Forensic Report

**Generated:** 2026-12-25 (UTC)  
**Investigation directory:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_pilot_v2/memory_observation_fidelity_investigation/`  
**Scope:** Read-only reconstruction of the Stage 5 observation pipeline and numerical fidelity of UTD memory information.  
**Gate status (preserved, not re-adjudicated):** **Stage 5 Gate C remains NOT PASSED.** No training, retraining, Minecraft run, dataset regeneration, or modification of substrate equations/coefficients, historical evidence, rewards, observation definitions, PPO architecture, existing reports/datasets, Git state, or Dropbox was performed.

---

## 0. Read-only integrity declaration

All replay and analysis were deterministic and read-only with respect to protected evidence. Scratch/cache lived under `/tmp/opencode`; replay used `PYTHONDONTWRITEBYTECODE=1`, single-thread Numba/BLAS/OpenMP environment variables, and `NUMBA_CACHE_DIR=/tmp/opencode/numba_cache`.

Before-work protected snapshot under the research root (`UTD_MARL_RESEARCH_RESUMPTION`, excluding only this new investigation directory, `__pycache__`, and `*.pyc`): **5,982 files** (this includes the earlier `utd_substrate_integrity_investigation/`, which was already completed and is now protected). Git baseline: branch `defect-correction-baseline`, HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`, porcelain-v1 status 33 lines. The before/after comparison, hashes, and Git status are recorded in `protected_before_snapshot.json`, `protected_after_snapshot.json`, `protected_after_comparison.json`, and `integrity_manifest.json`; the manifest verifies all protected hashes unchanged and Git branch/HEAD/status unchanged. `integrity_manifest.json` hashes every file in this investigation directory except itself (self-exclusion documented in the manifest).

Full fresh replay: **110 tasks, 1,392 episodes, 1,113,600 steps**, completed in 1,119.14 s with 4 workers. Episode records SHA-256 `a602fdccccb52a62a68637f2217dcc484002073cc1f532f04fcda5699b5cb30f`; task aggregates SHA-256 `08e4c3ce791a432f7a866f365eb1f53d4ac1d40e53a0768a0238fa86b4058795`.

---

## 1. Executive answers

**Classifications**

- `MEMORY_INFORMATION_LOSS_REPRODUCED` — exact prior counts reproduced with **0 mismatches across all 1,392 episodes**.
- `NUMERICALLY_FAITHFUL_REPRESENTATION_IDENTIFIED` — **qualified**: stable signed `log1p` in float64 preserves nonzero/sign/distinct separation in memory without substrate changes; compatibility with the existing float32 PPO boundary entails a documented residual output underflow/collision, and changing observation precision/interface would be a code change not made here.
- `TARGET_READINESS_INFORMATION_INSUFFICIENT` — deployable Stage 5/v2 observation channels do not generally expose target readiness; numerical memory fidelity does not fix this.
- **Question A (numerical fidelity)**, **Question B (observability, including target readiness)**, and **Question C (learning)** are kept separate below. No learning claim is made. **Stage 5 Gate C remains NOT PASSED.**

**Direct answers**

1. **Why was 52.98% of nonzero memory values lost?** The prior number is a **full-grid potential-loss calculation** on post-step float64 grid memory under the frozen **float32 cast then frozen sign-log** operator. Of 1,140,326,400 nonzero memory cell-steps, **145,722,867 (12.78%)** round to exact float32 zero at the input cast, and a further **458,400,032 (40.20%)** survive the cast but cancel to exact zero inside the frozen log formula, totaling **604,122,899 / 1,140,326,400 = 52.978%**. This is not a defect in substrate state integration and is not the observed loss for every Stage 5 condition (original Stage 5 applies `RunningNormalizer` with no log; BLIND/SCRAMBLED/PRIVILEGED/SCALAR alter channels by design).
2. **Exact operation:** `T(x) = sign(x) * log10(1 + |x| / 1e-8) / 8`, evaluated after `np.asarray(obs, dtype=np.float32)` and with inner addition evaluated in float64, cast back to float32. Exact-zero loss occurs by float32 input round-to-zero (`|x| <= 2^-150 ≈ 7.0e-46`) and inner cancellation (`1.0 + |x|/1e-8` rounds to `1.0` when `|x|/1e-8 <= 2^-53`, i.e. `|x| <= 1.1102230246251566e-24`).
3. **What spatial/temporal information disappeared?** (i) All memory outside the receiver's local 5-cell cross (self, N, S, W, E) never enters the UTD observation at all; (ii) under frozen log, full-grid pairwise **gradient sign ties** rise to 49.94% of edges (originally nonzero gradients) and full-grid rank correlation drops (mean 0.913 overall; 0.9999 among surviving nonzero values); (iii) under the original `RunningNormalizer`, per-cell/per-feature affine normalization collapses **53,695 / 486,389 (11.0%)** local nonzero memory values to the raw-zero baseline in A_H1 (up to 38.0% in A_H3) and reverses **30.8%–38.5%** of cross-cell pairwise orderings because each cell block has its own mean/std; (iv) temporal change detection among locally ordered original Stage 5 cells loses 13.9%–44.9% of original first differences to ties in A_H1/A_H3/A_H5, while v2 `UTD_RAW` log loses only ~1.3%; (v) BLIND/SCRAMBLED/F_H5 remove or permute memory spatially/temporally by condition design.
4. **Behavioural relevance:** The tail that is numerically destroyed under the frozen log is far below the target-readiness thresholds (`A < 0.01`, `M > 0.1`): among sampled full-grid values `>= 0.03`, **0 / 713,953** active values and **0 / 364,354** values `>= 0.1` were lost to zero. Target distance 0 cells had **0%** loss, while far-field cells reached up to 98–99% loss. Thus the 52.98% loss is mostly tiny far-field memory structure, not the threshold-relevant target state. Behaviourally, however, prior evidence preserved here shows PRIVILEGED selected **zero HARVEST** across 24 deterministic episodes, obtained **617.117 / 816.514 (75.58%)** objective from recovery, and every historical target HARVEST occurred while the post-step target was unusable; **Stage 5 Gate C remains NOT PASSED**. This investigation did not train any policy and does not claim that numerical fidelity changes learning.
5. **Is the original information faithfully representable without substrate changes?** **Yes in memory for numerical fidelity**, via stable signed `log1p(|x|/1e-8)` in float64 (or raw float64 identity), which has no `1 + tiny` cancellation and preserves sign, zero, and nonzero status without touching the substrate. **But compatibility is qualified:** current observations are float32 and PPO casts to float32. Stable `log1p` on float32 input still inherits the 12.78% input-cast loss; keeping float64 through observation construction and casting the stable transform output to float32 eliminates both frozen-log components but still rounds 6.56% of observed nonzero grid values to float32 zero (those with `|x| <= ~1.29e-52`), plus float32 output collisions. A signed log10 compact encoding preserved all observed corpus nonzeros above an arbitrary floor 1e-130 but had 44.9% sampled distinct-value collisions in float32 and is domain-floor-dependent; it was **not** selected by amplification/metric gaming.
6. **Does memory expose target readiness?** **No, not generally.** Deployable UTD observations expose only the local 5-cell cross. Of **965,760** pre-step target-usable steps, **934,519 (96.77%)** occur when the receiver is outside the local window; target A/M are simply absent from the observation there. When the target cell is in the local window of ordered UTD_RAW channels, the combined A/M threshold rule recovered readiness with **99.98% accuracy (8,280 steps; TP 1,797, FP 0, TN 6,481, FN 2)**; memory alone was insufficient (FP 6,462) because A must also be low. Log cancellation did not remove any target-in-window usable M values (`target_in_window_usable_obs_M_zero = 0`), but original normalizer clipped 4,915 target M values and 129 target A values. PRIVILEGED observation is a deterministic function of position only and contains no target A/M/usability: **218 observation keys were empirically mixed-label** (same observation with both usable and unusable target) across 136 PRIVILEGED episodes, covering 104,021 / 108,800 steps.
7. **What must change before controlled learning is justified?** At minimum: (a) decide and document an observation/numerical interface (e.g., float64 observation construction with stable `log1p`, or a justified lossless encoding) that closes the non-injectivity gaps or explicitly bounds residual tail loss; (b) resolve target-readiness observability by a matched experiment that either supplies target A/M/usability/timing information or explicitly tests whether behavior can depend on it — current local/privileged channels are structurally insufficient; (c) separate numerical fidelity from reward/incentive and timing questions, with pre-registered matched-budget controls and no metric gaming/amplification; (d) preserve Gate C status until a proper matched-observation/timing experiment and gate protocol are satisfied. **Stage 5 Gate C remains NOT PASSED.**

---

## 2. Forensics: exact observation pipeline (Question A)

Source reconstruction is in `observation_pipeline_reconstruction.json`. No source files were changed.

### 2.1 Per-step ordering

| Stage | Operation | Memory-relevant effect |
|---|---|---|
| 1 | `AccelGrid` Numba float64 `integrate_step_serial` (`fastmath=False`) | Memory field index 1 updated exactly; state untouched by pipeline |
| 2 | `ma_env._obs_single(1)` at pre-step state | 5 blocks in order **self, N(0,-1), S(0,+1), W(-1,0), E(+1,0)**. `_block_on` creates float32 `[A, M, D, B, S, resource/initial]`; OOB neighbours = zeros(6); appends normalized `(x, y)` → dim 32. Memory is offset `b*6+1` in each block. **Float64→float32 cast happens here.** |
| 3 | Condition channel (`env_wrapper._obs_frame` / `env_v2._obs_frame`) | RAW copy; BLIND zeros offsets `b*6+0..4`; SCRAMBLED fixed/full or random permutes substrate field slots across blocks; SCALAR pads 12-dim P channel with zeros; PRIVILEGED writes `[dx/31, dy/31, dist/62, x/31, y/31, 1]` and zeros. No log here. |
| 4 | History deque (`maxlen=H`, oldest first) and flatten | H=1/3/5 per condition; F_H5 shuffles already-authorized frames; logged eval `obs_input` is this pre-receiver vector. |
| 5 | Original Stage 5 receiver `RunningNormalizer.normalize` | Float32 `(obs - mean)/std`, std<1e-6→1, clip `[-10,10]`. Count=19,200 in all original Stage5 checkpoints. No log. |
| 6 | Corrective v2 `PilotReceiverPolicy.preprocess` | Float32 input; for `preprocessing=="log"` applies frozen `log_transform` to offsets `b*6+0..4` per block per frame, returns float32; `identity` returns float32 unchanged; no normalizer. UTD log arms use H=1 (obs_dim 32). |
| 7 | PPO input | `torch.tensor(obs_norm, dtype=torch.float32)` into `Linear(32*H→64)`. |

### 2.2 Transform properties

- `T(0)=0`, odd `T(-x)=-T(x)`, strictly increasing in exact arithmetic; real inverse `x = sign(T)*1e-8*(10^(8|T|)-1)`.
- Input cast rounds to zero for `|x| <= 2^-150 ≈ 7.006e-46`.
- Inner `1 + |x|/1e-8` in float64 equals `1.0` for `|x| <= 1.1102230246251566e-24`, so `log10(1)=0` exactly. This is a formula-implementation cancellation, not substrate zero.
- For tiny `|x| << 1e-8`, `T(x) ≈ x * 5.4295e6`; moderate small values can be amplified (`T(1e-8) ≈ 0.0376 > 1e-8`). Transform can compress large values and amplify small values; this rescaling is not information creation.
- Observed full-grid corpus range: original nonzero min `4.09e-90`, max `1.957`; surviving transformed min `1.205e-17`, max `1.036`. Sign changed among surviving nonzeros: **0**.

---

## 3. Reproduction of the 52.98% loss

Deliverable: `memory_information_loss_reproduction.json`.

Fresh replay exactly matches the prior audit for every one of 1,392 episodes (mismatches **0**):

| Category | Count | Fraction of original nonzero |
|---|---:|---:|
| Original exact zero (A; excluded from loss denominator) | 0 of 1,140,326,400 total cell-steps | N/A |
| Original nonzero | 1,140,326,400 | 100% |
| B: float32 cast to exact zero | 145,722,867 | 12.779% |
| C: additional frozen-log cancellation to exact zero | 458,400,032 | 40.199% |
| **Lost to exact zero total (B+C)** | **604,122,899** | **52.9781%** |
| Transformed nonzero (surviving) | 536,203,501 | 47.022% |
| D: transformed nonzero but `|T| < 1e-12` resolution floor | 141,386,782 | 12.399% |
| E: transformed nonzero `|T| >= 1e-12` | 394,816,719 | 34.623% |

Important category discipline: **small nonzero values are not equated with zero.** Category D remains nonzero; it is reported separately below a declared resolution floor `1e-12` and was not included in the 52.98% exact-zero loss. `transform_magnitude_larger_than_original` has 536,052,023 surviving values because log amplifies moderate small values, while `transform_magnitude_smaller_than_original` has 151,478; this is separate from loss.

**By run/condition (full-grid potential operator):** lost fractions ranged **50.46%–56.99%** (original Stage 5 A_H1 51.09%, A_H3 50.68%, A_H5 51.18%, B_H1 53.88%, C_H1 54.17%, C_H5 53.94%, E_H1 50.46%, F_H5 51.28%; final-pilot3 validation UTD_RAW 51.72%, BLIND 53.28%, SCALAR 55.76%, PRIVILEGED 56.99%, SCRAMBLED 52.87%, SCRAMBLED_RANDOM 53.37%; recovery PRIVILEGED_BASELINE 55.67%, NO_RECOVERY 55.83%). Across 110 task seeds the episode-group lost fraction ranged 44.15%–56.99%.

**Concentration:** Loss is strongly spatially structured. Over all post-step cell-steps, cell lost fractions ranged 0%–98.24% (median 59.3%, p95 95.0%). Target-distance 0 cells had **0% loss** (1,113,600 nonzero cell-steps), while maximum loss by Manhattan distance reached 99.33%. The 25 highest-loss cells are all far-boundary cells (e.g., `(31,0)` lost 98.24%). The original-value histogram (`hist_original_log10`) and transformed histogram are in the JSON; loss is concentrated in the extreme tiny tail (values around `1e-24` and below).

**Why this is not a memory-dynamics defect:** the previous substrate-integrity investigation independently verified one-step memory dynamics and full state equations at machine precision; this replay uses the same frozen backend and reproduces both the prior dynamics validation and the exact concealment counts.

---

## 4. Spatial information preservation

Deliverable: `spatial_information_preservation.json`.

### 4.1 Full-grid sampled spatial metrics (55,680 sampled steps, stride 20)

These evaluate the **potential frozen float32→log operator on all grid cells**, independent of condition channel:

| Metric | Value |
|---|---:|
| Spearman rank correlation, all cells | 0.9129 mean (episode min 0.895) |
| Spearman rank correlation, surviving nonzero cells | 0.99994 mean (min 0.99983) |
| Sign agreement (positive original → positive observed), including lost zeros | 0.4670 |
| Gradient direction agreement among originally nonzero edges | 0.5006 |
| Gradient opposite fraction | **0.0** |
| Gradient lost to tie fraction | **0.4994** |
| Gradient magnitude correlation | 0.1481 |
| Contrast (max−min) original vs transformed | 0.8264 vs 0.9877 |
| Neighbour absolute-difference original vs transformed | 0.00297 vs 0.01871 |
| Neighbour absolute-difference correlation | 0.1263 |
| Active `>=0.03` originals / lost to zero | 713,953 / **0** |
| Active `>=0.1` originals / lost to zero | 364,354 / **0** |
| Reconstruction relative error median / p95 (mean across episodes) | 0.6721 / 1.0 |
| Reconstruction max absolute error (on surviving finite cells) | 2.08e-6 |

Interpretation: monotonicity preserves rank order and sign among survivors (0 sign flips, 0 opposite gradients), but exact-zero mapping of tiny cells creates massive ties: half of originally nonzero gradients become ties, full-grid rank correlation drops to ~0.913, and spatial magnitude correlation is only ~0.15. For moderate values, contrast can increase from log amplification; for lost tiny cells contrast disappears. Active threshold values are unaffected in the sampled full-grid set.

### 4.2 Local 5-cell channel (what receiver actually sees)

The observation architecture exposes only self + N/S/W/E. Under original Stage 5 `RunningNormalizer`, local metrics show a distinct spatial mechanism:

| Main ordered group | Episodes | Local 5-cell Spearman | Cross-cell pair order agree / **opposite** / tie | Local nonzero collapsed to baseline |
|---|---:|---:|---:|---:|
| Original A_H1 (`orig_norm`) | 128 | 0.394 | 66.3% / **33.6%** / 0.03% | 53,695 / 486,389 (11.0%) |
| Original A_H3 (`orig_norm`) | 128 | 0.306 | 61.9% / **36.0%** / 2.05% | 178,131 / 468,538 (38.0%) |
| Original A_H5 (`orig_norm`) | 128 | 0.271 | 60.9% / **38.5%** / 0.60% | 94,684 / 439,829 (21.5%) |
| v2 final-pilot3 UTD_RAW (`log`) | 24 | 0.981 | 91.7% / **0.0%** / 8.29% | N/A (log cancellation 738 / 95,113 nonzero-before-log = 0.78%) |

Each feature has its own running mean/std. Per-cell affine normalization preserves within-cell ordering over time up to rounding/clipping, but **destroys cross-cell comparability** (opposite cross-cell orderings 34–38%) and maps tiny nonzero values to the same baseline as raw zero (11–38% local collapse). Raw zero maps to a cell-specific baseline, not zero; hence `current_frame_final_zero_values` is 0 even when information has collapsed to baseline. Under v2 log, cross-cell ordering is preserved exactly except ties from cancellation (0% opposite; 8.3% pair ties), and local 5-cell Spearman is ~0.98; local input float32 cast loses only 244 of 95,357 local nonzeros (~0.26%) and log adds 738 (~0.78%).

Across the 448 ordered episodes pooled, cross-cell pair order is 65.5% agree, 30.8% opposite, 3.7% lost tie; self-vs-neighbour agrees 66.2%, opposite 30.8%, tie 3.0%. BLIND/SCALAR/PRIVILEGED have no ordered UTD memory; SCRAMBLED permutes blocks by design; F_H5 shuffles temporal frames by design.

---

## 5. Temporal information preservation

Deliverable: `temporal_information_preservation.json`.

Evaluated on the logged raw `obs_input` latest frame over 800 decisions per episode for ordered local channels (448 episodes; 358,400 episode-steps / 1,792,000 cell-trajectory points). Limitations: only the latest frame is extracted for H>1 conditions, so older frames in H=3/5 are not independently measured; scrambled/permuted channels only have block-mean temporal signal and frame-shuffled F_H5 has no defined temporal correspondence.

**Pooled ordered local trajectories:** Pearson original-vs-observed mean 0.950 (episode min 0.163), Spearman mean 0.891 (min 0.061). Lag-1 autocorrelation original mean 0.7846 vs observed 0.8196. First differences: 1,641,189 original changes; 1,220,911 sign-agree (74.39%), **0 opposite**, **420,278 lost to tie (25.61%)**; observed changes when original unchanged = 0. Active `>0.03` local values: 431,980 / 431,980 observed non-baseline (0 collapsed).

**By main ordered condition:**

| Group | Pearson | Spearman | Original changes | Detected fraction | Lost-to-tie fraction | Active >0.03 collapsed |
|---|---:|---:|---:|---:|---:|---:|
| Original A_H1 (`orig_norm`) | 0.993 | 0.977 | 485,846 | 86.0% | 13.98% | 0 / 167,977 |
| Original A_H3 (`orig_norm`) | 0.975 | 0.824 | 469,701 | 55.1% | 44.94% | 0 / 57,438 |
| Original A_H5 (`orig_norm`) | 0.978 | 0.863 | 440,061 | 74.9% | 25.13% | 0 / 115,827 |
| v2 final UTD_RAW (`log`) | 0.645 | 0.9998 | 95,241 | 98.7% | 1.28% | 0 / 39,200 |

The low Pearson for v2 UTD_RAW despite near-perfect Spearman reflects the nonlinear log rescaling of amplitudes and lost/zero tail; monotone rank persistence is near-perfect and first-difference sign changes are 98.7% detected. Original Stage 5 normalizer retains high linear correlation but loses 14%–45% of temporal changes to ties (normalized values land on same rounded baseline/clipped value) and at high H also alters autocorrelation. Neither pipeline creates sign reversals; 0 opposite first differences in every ordered group.

---

## 6. Numerical representation comparison (in-memory only)

Deliverable: `numerical_representation_comparison.json`. No representation was deployed or trained; this is a diagnostic on exact replayed float64 memory values. Selection is by fidelity semantics, not amplification or metrics.

| Candidate | Full-grid loss to exact zero | Fraction of nonzero | Sampled distinct-value loss | Float32 PPO compatible | Assessment |
|---|---:|---:|---:|---|---|
| `raw_float64_identity` | 0 | 0% | 0 | No (needs float64 interface) | Exact reference equal to substrate state |
| `raw_float32_identity` | 145,722,867 | 12.78% | 25,829,012 / 55,687,442 (46.4%) | Yes | No log; loses tiny tail + float32 precision |
| `frozen_sign_log` f32→f32 (actual v2 log) | 604,122,899 | 52.98% | 41,154,160 (73.9%) | Yes | Both input underflow and inner cancellation |
| `frozen_sign_log` f64→f64 | 604,122,899 | 52.98% | 36,846,955 (66.2%) | No | Removes input cast only; same `1+` cancellation |
| `stable_sign_log1p` f64→f64 | **0** | **0%** | 263,395 (0.47%) | No (needs float64 interface) | Faithful no-cancellation formula; rounding collisions only for extremely close float64 inputs; injective in exact real arithmetic |
| `stable_sign_log1p` f32→f32 | 145,722,867 | 12.78% | 26,064,496 (46.8%) | Yes | Formula fix only; inherits input cast loss and output underflow of 7,219,738 sampled tiny values |
| `stable_sign_log1p` f64→f32 | 74,763,265 | **6.556%** | 23,284,537 (41.8%) | Yes | Removes both frozen-log components; residual zero loss is transformed output `|T| <= 2^-150` i.e. `|x| <= ~1.29e-52`, plus float32 collisions |
| signed log10 compact f64→f32 (floor 1e-130) | 0 | 0% | 24,983,699 (44.9%) | Yes | Arbitrary domain floor/encoding; preserves corpus nonzero/sign above floor but loses distinct resolution and is not a principled general representation |

Per-condition candidate totals are in the JSON; patterns are consistent across original/v2/recovery groups. Example: for final-pilot3 UTD_RAW (64 episodes across groups), frozen log loss = 54.44%, stable f64→f32 residual = 6.68%, stable f64→f64 = 0 exact zero losses.

**Fidelity conclusion:** substrate memory information is faithfully representable in memory without substrate changes using stable signed `log1p` with float64 precision (or raw float64). At the existing float32 PPO boundary, no tested 32-dim float32 representation is exactly lossless over the entire observed float64 range; stable `log1p` with float64 observation construction and float32 output removes both frozen-log loss mechanisms and confines residual zero loss to an extreme sub-1e-52 tail (6.56% of nonzero values, all far below readiness thresholds), while float64-input/float64-output avoids zero loss entirely. A dimension/semantic change would be required for an exactly lossless float32 interface or for adding target/global information; no such change was made.

---

## 7. Target-readiness observability (Question B)

Deliverable: `target_readiness_observability_analysis.json`.

Readiness predicate at decision time: **pre-step target `A < 0.01` and `M > 0.1`**. Replay validates logged post-step `target_usable` with **0 mismatches** across 1,113,600 steps, and logged pre-step usability (where present in recovery detailed logs) with **0 mismatches**. Overall: 965,760 pre-step usable (86.72%), 967,120 post-step usable (86.85%). Note pre/post differ because the step integrates and receiver/sender actions modify the target; prior substrate audit recorded all 3,806 target HARVEST steps occurred while post-step target was unusable, so pre-readiness does not imply post-readiness.

**Spatial coverage:** receiver at target pre-step in 17,438 steps; within Manhattan distance ≤1 in 52,056 steps. Of 965,760 usable-pre steps:
- **934,519 (96.77%)** are outside the local 5-cell window → target A/M absent from all local UTD observations.
- 31,241 (3.23%) usable-pre steps are within local window; only 11,249 are with receiver at target.
- Within ordered UTD_RAW/log-or-normalizer channels, target A/M channel available in 8,280 steps (all ordered UTD_RAW within-window steps). Combined A/M threshold rule: **accuracy 99.98%**, sensitivity 99.89%, precision 100%, specificity 100% (TP 1,797, FP 0, TN 6,481, FN 2). Memory-only (`M>0.1`) fails: TP 1,797, FP 6,462, TN 19, FN 2, accuracy 21.9% — A is essential and often low while M exceeds threshold. The 2 FN are in A_H5 where per-feature running normalization clipped target values (4,915 clipped target M values and 129 clipped target A values across original Stage 5). Log cancellation did not zero any usable target-in-window memory (`target_in_window_usable_obs_M_zero=0`).

**Condition-level availability:**
- `UTD_RAW`: exposes target A/M only when target in local window; when present, thresholds recover readiness nearly perfectly under log, and under normalizer subject to clipping/reconstruction.
- `BLIND`: substrate fields zeroed by design → target A/M never observable, even at target (0 target-A/M steps across 24 final validation episodes).
- `SCRAMBLED` / `SCRAMBLED_RANDOM`: memory values present but cell origin permuted; target identity not reliable.
- `SCALAR`: P scalar observation only; no UTD target readiness.
- `PRIVILEGED`: observation is deterministic position function `[dx/31, dy/31, dist/62, x/31, y/31, 1]`; no A/M/usability. Across 136 PRIVILEGED episodes, 1,026 distinct observation keys; **218 keys were empirically mixed-label** (occurred with both usable and unusable pre-target), covering **104,021 / 108,800 steps (95.6%)**. Identical observations therefore cannot determine readiness. This independently corroborates prior recovery-incentive evidence (3/48 episodes with both usable and unusable at-target pre states; max observation difference 0.0) and the prior finding that PRIVILEGED cannot learn when to harvest.
- BLIND/SCALAR/PRIVILEGED also had `usable_steps_obs_M_zero` only for ordered log arms (5,653 steps) where all five local observed memory cells were zero despite globally usable target; those occurred outside the target window, not at the target (`target_in_window_usable_obs_M_zero=0`).

**Behavioural context (preserved prior evidence, not re-trained here):** PRIVILEGED deterministic evaluation selected zero HARVEST across 24 episodes/19,200 steps, receiving 617.117/816.514 objective (75.58%) from recovery; removal of recovery reward increased target HARVEST only in one seed, always during unusable intervals (pre-usable 0, post-usable 0), and was classified inconclusive. **Stage 5 Gate C remains NOT PASSED.** No observation change was made.

**Conclusion:** `TARGET_READINESS_INFORMATION_INSUFFICIENT`. Even a numerically perfect memory transform cannot make target readiness observable at distance >1 from the receiver, and PRIVILEGED lacks eligibility state altogether. In-window ordered UTD_RAW can identify readiness nearly perfectly, but that covers only 3.2% of usable-pre steps.

---

## 8. Separation of Question A, B, C and limitations

- **Question A (numerical fidelity):** fully reproduced 52.98% exact-zero loss and 12.78%+40.20% decomposition; characterized surviving nonzero/below-floor values, spatial ties/gradients, temporal tie loss, original-normalizer baseline collapse/cross-cell reversal, and candidate representations in memory.
- **Question B (observability):** local 5-cell architecture and channel designs limit target readiness to a small in-window fraction; PRIVILEGED is position-only and empirically mixed-label; BLIND/SCALAR/SCRAMBLED remove ordered target A/M. Log tail loss does not remove threshold-relevant target states, but normalizer clipping can distort boundary cases (2 FN in A_H5).
- **Question C (learning):** not tested. No training, retraining, or policy evaluation was performed. Prior Stage 5 Gate C remains NOT PASSED; prior PRIVILEGED policy behavior is cited only as historical context, not as causal evidence for numerical fidelity.

**Limitations**

1. Full-grid loss is a potential operator calculation on all post-step cells, not observed loss in every channel; BLIND/SCRAMBLED/PRIVILEGED/SCALAR differ by design, and original Stage 5 uses `RunningNormalizer` (no log). Observed local metrics evaluate the actual channel preprocessing.
2. Observed local temporal/spatial features use the latest logged frame only; earlier history frames in H=3/5 were not separately re-evaluated.
3. Replay is deterministic from frozen snapshots + logged actions (same protocol as prior substrate audit), not an assertion that full-grid post-step states were logged; target/logged fields validated with 0 mismatches.
4. `D` category is a declared resolution floor (`1e-12`), not exact-zero loss; histogram and raw counts retain separation of tiny nonzero values.
5. Sampled distinct-value collision counts use stride-20 sampled steps and unique values within each sampled state; they are diagnostics, not exhaustive proofs over all possible real/float combinations.
6. Candidate representations were not deployed/trained; float64 observation construction would require an interface change and stable `log1p` formula change in code, not performed here. Compact log encoding is floor-dependent and not recommended by this report.
7. Target A/M rule metrics apply only where target is in the local 5-cell window of ordered UTD_RAW channels; original normalizer inverse reconstruction with clipping can fail at extreme clipped values (2 FN in A_H5); mixed-label PRIVILEGED test counts distinct logged observation keys and labels, not all possible positions.
8. Seed groups are reported separately (no seed pooling for inferential claims); exploratory groups have small episode counts and are labeled with evidence tier.
9. No causality or learning-success claim, no Stage 5 success claim, and no Gate C change.

---

## 9. What must change before controlled learning is justified

1. **Observation numerical contract:** choose and freeze a numerically faithful representation with explicit precision semantics — e.g. construct local observations in float64, apply stable signed `log1p(|x|/1e-8)` (expm1 inverse), then either keep float64 through the actor or explicitly accept/document the float32 output tail underflow (`<=1.29e-52`) and collisions. Do not select by amplification; validate on held-out corpus checks.
2. **Target-readiness observability:** run a separate matched-observation/timing experiment that either adds target A/M/usability/timing/global context (with dimensional/semantic/architecture justification) or explicitly tests whether current local-only observations suffice. Current PRIVILEGED is structurally position-only; local UTD covers only 3.23% of usable-pre steps.
3. **Timing/reward separation:** keep reward-component changes (e.g., recovery incentive) separate from observation-fidelity and observability interventions; pre-register controls, seed separation, and decision rules; avoid single-seed or unusable-target harvest claims.
4. **Gate discipline:** Stage 5 Gate C remains NOT PASSED until a matched-observation/timing experiment and gate protocol are met; this forensic investigation does not change gate status, rewards, architecture, or historical evidence.

---

## 10. Deliverables and reproducibility

All required deliverables are in this directory:

- `MEMORY_OBSERVATION_FIDELITY_REPORT.md` (this report)
- `observation_pipeline_reconstruction.json`
- `memory_information_loss_reproduction.json`
- `spatial_information_preservation.json`
- `temporal_information_preservation.json`
- `numerical_representation_comparison.json`
- `target_readiness_observability_analysis.json`
- `integrity_manifest.json` (hashes of all files except itself; protected before/after comparison and Git state; required-deliverable validation)

Supporting artifacts in the same directory: `analyze_memory_fidelity.py`, `compile_deliverables.py`, `capture_protected.py`, `finalize_integrity.py`, replay metadata, episode records/task aggregates, and protected snapshots. No files were written outside this directory (scratch under `/tmp/opencode`). Full replay used 110 tasks / 1,392 episodes / 1,113,600 steps; exact prior per-episode concealment counts matched with 0 mismatches.

**Final classifications:** `MEMORY_INFORMATION_LOSS_REPRODUCED`; `NUMERICALLY_FAITHFUL_REPRESENTATION_IDENTIFIED` (stable signed log1p in float64, qualified for float32 PPO interface); `TARGET_READINESS_INFORMATION_INSUFFICIENT`. **Stage 5 Gate C remains NOT PASSED.**
