# Phase 4 Training Report

**Status:** Training completed for all pre-registered conditions/seeds/tasks; checkpoints frozen
before held-out evaluation. No held-out data was used for training, normalization, or model
selection. All models are new Phase 4 policies; no Stage 5E/Phase 2 parameters were used or
modified.

## 1. Frozen training configuration

Config: `simulation_lab/marl_phase4/configs/phase4_protocol_frozen.json` (SHA-256 `38a1a827…`).
All 10 independent seeds `4101..4110` were trained for every task × condition:
`A_BASELINE`, `B_SHARED`, `C_ABLATION`, `D_INTERVENTION`.

| Item | Value |
|---|---|
| Policy architecture | tanh MLP, hidden 32; separate actor head (3 actions) + value head; float64 |
| Optimization | PPO clipped surrogate, Adam lr 0.0015, 4 epochs, minibatch 64, clip 0.2 |
| Regularization / value | entropy 0.01, value coef 0.5, grad clip norm 5.0, gamma 1.0 (immediate rewards) |
| Batch / episodes | batch 16 scenarios; fixed episodes per task/condition/seed: A 400, B 400, C 200 (7 checkpoints each), D 400, E 400 |
| Task D | separate A1 (relay) and A2 (decider) policies per seed, trained on the same episodes with separate optimizers/parameters |
| Normalization | offset 0; ordinary scale 1; substrate scale `1/max(train_std, 1e-4)` from `B_SHARED` 32 training-calibration scenarios/task only; no upper clamp |
| Selection | final checkpoint at fixed budget; primary pre-registered seed `4101`; all seeds reported; no held-out peeking |
| Total checkpoints | **240** (A/B/C/E: 4 conditions×10 seeds×4 tasks = 160; D: 4×10×2 = 80) |

Train scenario base `700000` (task offsets), dev base `800000` (reserved, primary-seed
diagnostic only, never selection), held-out base `900000` (200 scenarios/task, disjoint).

## 2. Frozen model manifest and feasibility

- `results/frozen_models.json`: lists every checkpoint path, SHA-256, task/condition/seed/role,
  observation dimension, transitions, and config hash; SHA-256 `dfc535c6…`.
- Evaluation verifies every checkpoint hash against this manifest before use and aborts on
  mismatch.
- Training wall-clock ~2–3 minutes total (A/B/D/E ~0.2–0.7 s/model; C 200 episodes × 7
  checkpoints ~2.5–4.5 s/model due to 240 real Java integration steps/episode).
- Calibration sampled 32 scenarios/task (A/B/D/E: 32–64 decision rows; C: 224 rows across 7
  deltas). Feature distributions/scales are in `results/normalization.json`, including
  documented structural zeros (Task B W/E, memory at short horizons, Task A/D `public_cue_a`).
  No upper clamp was applied; deterministic calibration is frozen.

## 3. Training outcome summary (stochastic, last 64 training episodes; mean ± SD across 10 seeds)

These are **training diagnostics only**, not held-out evidence.

| Task | Condition | Last-64 stochastic mean reward | Last-64 stochastic success |
|---|---|---|---|
| A | A_BASELINE | -0.003 ± 0.143 | 0.448 ± 0.067 |
| A | B_SHARED | +0.721 ± 0.123 | 0.845 ± 0.067 |
| A | C_ABLATION | -0.061 ± 0.129 | 0.408 ± 0.064 |
| A | D_INTERVENTION | +0.818 ± 0.078 | 0.895 ± 0.044 |
| B | A_BASELINE | -0.051 ± 0.101 | 0.409 ± 0.071 |
| B | B_SHARED | +0.556 ± 0.191 | 0.745 ± 0.107 |
| B | C_ABLATION | -0.045 ± 0.086 | 0.419 ± 0.056 |
| B | D_INTERVENTION | +0.836 ± 0.091 | 0.898 ± 0.063 |
| C | A_BASELINE | -0.016 ± 0.040 | 0.442 ± 0.021 |
| C | B_SHARED | +0.807 ± 0.073 | 0.889 ± 0.050 |
| C | C_ABLATION | -0.041 ± 0.054 | 0.441 ± 0.039 |
| C | D_INTERVENTION | +0.902 ± 0.068 | 0.942 ± 0.045 |
| D | A_BASELINE | -0.018 ± 0.084 | 0.438 ± 0.055 |
| D | B_SHARED | +0.633 ± 0.155 | 0.793 ± 0.101 |
| D | C_ABLATION | -0.027 ± 0.071 | 0.438 ± 0.047 |
| D | D_INTERVENTION | +0.741 ± 0.160 | 0.841 ± 0.111 |
| E | A_BASELINE | -0.019 ± 0.103 | 0.434 ± 0.065 |
| E | B_SHARED | +0.337 ± 0.140 | 0.630 ± 0.090 |
| E | C_ABLATION | -0.072 ± 0.113 | 0.402 ± 0.054 |
| E | D_INTERVENTION | +0.324 ± 0.145 | 0.613 ± 0.094 |

Training summaries are per checkpoint in `results/train/*.training.json` (config hash,
transitions, final stochastic reward/success, model hashes, elapsed time).

## 4. Training pathologies / audit

- **No invalid actions** in final frozen held-out greedy policies; **no NOOP collapse** in
  `B_SHARED` (NOOP rate 0 in A/B/C/E and in Task D A1/A2; `D_INTERVENTION` Task E had 0.021
  NOOP rate). No catastrophic/reward-hacking behavior observed; rewards bounded and task
  success aligned.
- **Task avoidance / retrieval failure:** baselines `A_BASELINE`/`C_ABLATION` remain near
  chance (~0.5 success, ~0 reward), as expected with no information. `B_SHARED` learns to use
  substrate in A/B/C/D and only at accessible distances in E.
- **Seed outlier:** Task D seed `4105` A1 relay success 0.54 (others ~1.0), lowering joint
  success for that seed; kept and reported (no seed dropped). A2 success is 1.0 for all seeds.
- **Ceiling effects:** A/B/C `B_SHARED` and `D_INTERVENTION` reach perfect greedy training/
  held-out performance; this limits ability to resolve magnitude differences above ceiling
  and means some contrasts have zero seed variance (reported as degenerate, no t-test claimed).
- **Stochastic vs greedy:** stochastic held-out diagnostic (primary seed 4101) is lower than
  greedy but still clearly above baselines/ablations (e.g., Task A B_SHARED greedy 1.000 /
  stochastic 0.788 reward; Task C B_SHARED greedy 1.000 / stochastic 0.873; Task D B_SHARED
  collective greedy 2.500 / stochastic 0.751 seed-level mean reward metric); no greedy collapse
  in this bounded task family.

**Implemented / Tested / Headless-validated:** training pipeline, frozen checkpoints,
normalization, deterministic seed handling, checkpoint hash verification.
**Not established:** training-dynamics generality beyond these synthetic tasks; live
Minecraft policy transfer.
