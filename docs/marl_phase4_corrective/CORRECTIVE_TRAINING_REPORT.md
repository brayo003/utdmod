# Corrective Training Report

**Status:** corrective Task E B_SHARED training completed for all 10 pre-registered seeds and
frozen before held-out evaluation. Task D policies were reused unchanged from frozen Phase 4
(no retraining/fine-tuning). **Headless only; no live Minecraft claims.**

## 1. Policy handling decision

- **Task D reuse assessment:** the observation/action contract and B_SHARED Task D mechanics
  are unchanged from Phase 4, so no contract change or retraining is required. Frozen Phase 4
  Task D B_SHARED A1/A2 checkpoints seeds `4101..4110` were reused read-only; their SHA-256
  hashes were verified against the original frozen Phase 4 manifest
  (`dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186`). All new Task D
  conditions are evaluation-only controls under these frozen policies.
- **Task E retraining decision:** the corrective mirrored geometry changes the candidate window
  and receiver observation distribution; original Phase 4 Task E checkpoints remain preserved
  and untouched. New corrective B_SHARED Task E policies were trained with separate artifacts
  and model schema `utd-marl-phase4-corrective-model-v1`. A labelled separate diagnostic of
  the original Phase 4 Task E policies on the corrective validation geometry is reported below;
  it was not used for selection or confirmatory conclusions.

## 2. Training protocol actually executed

- **Training seeds:** `6101..6110` (10 independent seeds, new corrective namespace, distinct
  from Phase 4 `4101..4110` and Phase 1/2/3).
- **Task/condition:** `E` × `B_SHARED`.
- **Architecture/budget matched to Phase 4:** tanh MLP with hidden 32, 10-D observation, 3
  actions, actor-critic with scalar value head; PPO lr 0.0015, 4 epochs, minibatch 64, clip
  0.2, entropy 0.01, value 0.5, grad clip 5, immediate rewards; 400 episodes per seed, batch
  16 (25 batches/seed); final checkpoint at fixed budget, no early stopping or held-out
  selection. Total 4,000 episodes / 4,000 transitions across 10 seeds.
- **Training scenarios:** base `1,700,000`, per-seed disjoint blocks
  `1,700,000 + seed_index*1000 + episode`; disjoint from dev (`1,800,000`), validation
  (`1,900,000`), probe/calibration offsets (`+100,000`, `+110,000`) and held-out
  (`2,000,000`).
- **Normalization calibration:** fit only on corrective Task E B_SHARED calibration cohort
  (base `1,800,000 + 100,000`, 32 scenarios), disjoint from training/probe/held-out. Offset 0;
  ordinary scale 1; substrate scale `1/max(train_std, 1e-4)`, no upper clamp. Resulting
  substrate raw std `[0.010099, 0.0, 0.007386, 0.0, 0.001056, 0.0]`, scale
  `[99.02, 10000, 135.39, 10000, 946.95, 10000]`. `results/normalization.json` SHA-256:
  see provenance manifest.
- **Frozen model manifest:** `simulation_lab/marl_phase4_corrective/results/frozen_models.json`
  with 10 checkpoints and protocol hash `93b528098505c757afc01b4e5d0b07e9bd808eda57cd75650a66fb94f5094603`.
  Models were frozen before any held-out evaluation; `eval_phase4c.py` verifies every
  checkpoint SHA-256 before evaluation.

## 3. Training outcome (stochastic, last 64 training episodes)

Training ran quickly (~5.36 s total for all 10 seeds) because the corrective environment is
headless JVM. Training logs are in `results/train/E_B_SHARED_seed*.training.json`; stdout is in
`results/train_stdout.log`.

| Seed | Episodes | Last-64 stochastic mean reward | Last-64 stochastic mean success |
|---|---:|---:|---:|
| 6101 | 400 | 0.419 | 0.672 |
| 6102 | 400 | 0.150 | 0.562 |
| 6103 | 400 | 0.075 | 0.438 |
| 6104 | 400 | 0.325 | 0.625 |
| 6105 | 400 | 0.288 | 0.625 |
| 6106 | 400 | 0.306 | 0.578 |
| 6107 | 400 | 0.244 | 0.578 |
| 6108 | 400 | 0.237 | 0.562 |
| 6109 | 400 | 0.362 | 0.625 |
| 6110 | 400 | 0.331 | 0.641 |
| **Mean ± SD** | | **0.274 ± 0.102** | **0.591 ± 0.065** |

Interpretation: training performance is incomplete/plateaued well below ceiling, consistent
with distance-limited learnability across d0–d3 under the fixed shared policy and fixed
budget. This was not hidden or used to select checkpoints; it foreshadowed the held-out
distance-limited outcomes (d0 skill, d1 mostly skill with one seed failure, d2–d3 chance-like
decision behaviour). No checkpoint was dropped or reselected.

## 4. Labelled reuse diagnostic: original Phase 4 Task E policies on corrective geometry

Run with `reuse_diagnostic.py` on the validation cohort (64 scenarios, base 1,900,000), greedy,
original Phase 4 Task E B_SHARED checkpoints seeds `4101..4110`, output
`results/reuse_diagnostic/phase4_task_e_on_corrective_geometry.json`.

| Distance | Mean reward | SD reward | Mean success | SD success |
|---|---:|---:|---:|---:|
| d0 | 1.0000 | 0.0000 | 1.0000 | 0.0000 |
| d1 | 1.0000 | 0.0000 | 1.0000 | 0.0000 |
| d2 | 0.0437 | 0.3360 | 0.5219 | 0.1680 |
| d3 | -0.0500 | 0.0395 | 0.4750 | 0.0198 |

This is a diagnostic only. Original Phase 4 Task E models remain preserved and were not used
for confirmatory held-out evaluation. The diagnostic shows original policies also handle d0/d1
and fail at d2/d3; new corrective training did not improve over them, which is reported
honestly as a negative training outcome rather than concealed.

## 5. Frozen artifact preservation

- Original Phase 4 checkpoints (all 240) and manifest untouched; Task D reused subset hashes
  verified unchanged before evaluation.
- New corrective checkpoints live only under
  `simulation_lab/marl_phase4_corrective/results/checkpoints/` (10 files).
- No model was modified after freeze; held-out evaluation verified hashes before running.
