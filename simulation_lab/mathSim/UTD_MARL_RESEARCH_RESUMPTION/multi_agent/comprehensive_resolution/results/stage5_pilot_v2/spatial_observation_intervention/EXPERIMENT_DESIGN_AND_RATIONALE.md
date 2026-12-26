# Stage 5 Spatial Observation Intervention — Experiment Design and Rationale

**Experiment ID:** `stage5_spatial_observation_intervention_v1`  
**Version:** `1.0`  
**Date:** 2026-12-26  
**Directory:** `results/stage5_pilot_v2/spatial_observation_intervention/`  
**Status at writing:** pre-training design (written after offline architecture assessment and passing preflight validation; before any Arm A/B receiver training)

---

## 1. Purpose and question

This experiment asks whether a minimal, defensible change to the receiver's **observation**
can enable the learned PPO receiver to discover, approach, time, and exploit usable target
states under the original Stage 5 reward objective, or whether **policy utilization** remains
the limiting factor even when useful local directional information is present.

The governing prior audit (`stage5_spatial_observability_temporal_inference_audit`) classified
the Stage 5 `A_H1` failure as `MIXED_OBSERVABILITY_AND_POLICY_FAILURE`:

- Usable-target spatial coverage by the five-cell local window was only
  **208 / 90,100 = 0.2309%** in-window, leaving **99.7691%** of usable decisions outside the
  window.
- When the target was in the window, raw local `A`/`M` fields discriminated readiness
  **exactly** (895/895: TP 208, TN 687, FP 0, FN 0).
- Target-specific temporal inference was not established; history added negligible
  discrimination (H5−H1 AUROC +0.00684; H10−H1 +0.00218).
- Policy utilization failed: 0/208 approach actions for usable in-window target states,
  178 away, 30 stationary; actions did not react to readiness.
- The earlier memory-observation correction proved numerical representation correction alone
  was insufficient (`CORRECTION_NUMERICALLY_VALID_BUT_NO_LEARNING_GAIN`), with 0/8 seeds
  reaching 98.24 in either arm and usable-target harvest reward 0.0.

A new offline finding on original deterministic evaluation states (`derived_steps.npz`) showed
that the local raw fields carry strong target-direction information: the `M` neighbour argmax
selects a target-reducing move on ~91.5% of 102,400 steps (`diff`-based ordering: 91.4%; the
frozen sign-log contrast block evaluated in this experiment: 90.8%), and the five-field
contrast sum points toward the target on 79.8% of steps. Per-block `RunningNormalizer`
degraded that directional ordering to ~57–70% for `M`. This identifies a **concrete local
directional/ordering deficit** that can be addressed without increasing sensor footprint.

---

## 2. Candidate architectures assessed (offline, before training)

The complete offline comparison is recorded in `observation_architecture_comparison.json`.

| Candidate | Description | Assessment | Decision |
|---|---|---|---|
| **A. Larger local footprint** | 3×3 square (9 cells), extended cardinal cross r2 (9 cells), diamond L1 r2 (13), L1 r3 (25), 5×5 square (25), diamond L1 r4 (41) | Usable coverage: 3×3 0.333%, extended cross 1.427%, L1r2 1.529%, 5×5 1.983%, L1r3 13.426%; 41-cell L1r4 only **15.479%**. All reasonable small footprints leave >98% of usable decisions uncovered; the 41-cell candidate is explicitly forbidden merely for offline coverage and changes sensor scope/meaning. | **Rejected** |
| **B. Directional / field-based contrast block** | Preserve the original five-cell frame and append 20 generic local contrasts: for fields (A,M,D,B,S) × cardinal directions (N,S,W,E), `frozen_sign_log(neighbor − self)` | Preserves sensor footprint (still reads only the same 5 cells), no target coordinates, readiness labels, global state, resource, or future information. Directly addresses measured normaliser/directional deficit. Offline direction fidelity: M-only 90.8% toward, five-field sum 79.8% toward. Smallest change: input dim 32→52 only. | **Selected** |
| **C. Spatially selective observation** | Global saliency selector / top-k memory-cell window | Scripted target is the global maximum-M cell in the initial snapshot for **8/8** measured configs; any global saliency selector acts as a target-identity proxy and changes sensor scope, injecting privileged target information. No defensible local-only variant resolves the deficit. | **Rejected** |
| **D. Temporal history only** | Append H−1 history frames (H=5/10) | Prior audit: negligible added discrimination (H5−H1 +0.00684 AUROC, H10−H1 +0.00218); prior learned history conditions failed. Adds dimension/compute without new information or mechanism. | **Rejected** |

**Selected intervention:** Arm B = original 32-dim frame + 20 directional contrast features.

---

## 3. Arms and pre-registered observation definition

### Arm A — `ARM_A_ORIGINAL_FIVE_CELL`
Unmodified original Stage 5 `Stage5Episode` with condition `A_H1` and original
`ReceiverPolicy` (`obs_dim = 32`). First 32 dims: five blocks `(self, N, S, W, E)`, each
`(A, M, D, B, S, resource_norm)` in that order, followed by normalised `(x, y)`. Original
per-feature `RunningNormalizer` (Welford) applied to all 32 dims. Dynamics, rewards, actions,
target-usability rule, PPO model/hyperparameters, training schedule, evaluation protocol and
harvest-capable oracle are unchanged.

### Arm B — `ARM_B_DIRECTIONAL_FIELD`
`DirectionalFieldEpisode` adds 20 features after the original 32 dims; `obs_dim = 52`.

- For each field `f ∈ (A, M, D, B, S)` and each direction `d ∈ (N, S, W, E)` associated with
  neighbour blocks `(1, 2, 3, 4)` (offsets `(0,-1), (0,1), (-1,0), (1,0)`):
  `T(f_d − f_self)` where `T(x) = sign(x) · log10(1 + |x| / 1e-8) / 8` evaluated in float64
  and stored float32. Ordering is field-major, direction-minor:
  `[A_N,A_S,A_W,A_E, M_N,..., S_E]`.
- The first 32 dims retain the original values/order and are normalised by the **original**
  `RunningNormalizer`, but the normalizer dimension is 32 (only original dims). The 20
  contrast features bypass the normaliser and enter unchanged.
- The contrast block is computed from the current raw 32-dim frame only (current 5-cell
  local fields). It uses no target coordinates, readiness labels, global state/field map,
  resource value, position, reward, or future observation.
- **Unavoidable architecture difference:** the first linear layer of the PPO actor and critic
  accepts 52 inputs instead of 32. Hidden width 64, second layer, action head, PPO
  hyperparameters, optimisers and training budget are identical. This is the only
  architecture difference and is documented explicitly; no alternative hidden-size change
  was made.

### Controlled invariants across matched arms
Identical: snapshot generation/restoration, substrate equations/coefficients/initialisation
and update order, sender schedule, target usability definition (`A < 0.01 and M > 0.1`,
pre-step), action definitions (0 HARVEST, 1 REST, 2 MOVE_N, 3 MOVE_S, 4 MOVE_E, 5 MOVE_W),
reward formula/coefficients (`reward_resource=1.0`, `reward_degradation=-0.5`,
`reward_recovery=0.3`, `reward_survival=0.01`, `harvest_yield=0.1`), PPO hyperparameters
(`hidden_dim=64`, lr `3e-4`, γ `0.99`, λ `0.95`, clip `0.2`, entropy `0.01`, value `0.5`,
grad clip `0.5`, epochs `4`, minibatch `128`, GAE), training episodes `24` per seed across
`[6,3,6]` distance cycle with original `C1..C8` shuffled by `np.random.RandomState(seed+17)`,
episode RNG `seed*100 + ep_index + 1000`, horizon 800, deterministic argmax evaluation over
`C1..C8`, termination/snapshot protocol, and training/evaluation seeds matched across arms.
No reward shaping, no PPO tuning, no training-duration increase, no early stopping based on
one seed.

---

## 4. Pre-registered preflight validation

Ten mandated checks were executed on the new implementations before any training; full
results are in `preflight_validation.json`.

1. Observation dimensions and ordering (32 vs 52; prefix exact; suffix ordering field-major)
2. Value fidelity against direct environment state (exact float32 match from env fields)
3. No privileged target information (function takes only local 32-dim frame; invariant to
   resource/position; responds to substrate fields; no target coords/readiness labels/global)
4. No future leakage (decision-time observation matches pre-step state; H=1; non-mutating)
5. Spatial mapping (self, N, S, W, E offsets and normalised position)
6. Action mapping (six constants and resulting receiver positions)
7. Identical substrate transitions across paired Arm A/B rollouts under identical action
   sequences (grid, resource, positions, rewards: zero difference)
8. Reward identity/accounting (coefficients unchanged; components sum to total; usability rule)
9. Deterministic inference/replay (deterministic action repeats; checkpoint roundtrip exact)
10. Checkpoint/eval separation (eval reads checkpoints read-only, no normalizer/optimizer
    updates, disjoint eval seed bases, held-out snapshots present)

Preflight status recorded: **PASS (10/10)**. Training is permitted only after this pass.

---

## 5. Seeds, training budget and evaluation protocol

- **Independent matched training seeds:** `954001, 954002, 954003, 954004, 954005, 954006,
  954007, 954008` (disjoint from original Stage 5 `951001..951008`, pilot `952001..`, memory
  correction `953001..`).
- **Training:** both arms × 8 seeds × 24 episodes = 16 runs; CPU workers ≤4. Each episode 800
  steps; PPO update per episode; original schedule/seed handling; per-episode raw traces and
  checkpoints preserved.
- **Deterministic evaluation:** for every arm × seed:
  1. `original_C1_C8_d6` — frozen original `C1..C8` distance 6 (Gate C comparability),
     eval RNG seed base `973000` (configs use base + config index 1..8).
  2. `original_C1_C8_d3` — frozen original `C1..C8` distance 3 (secondary robustness).
  3. `heldout_C1v_C8v_d6` — held-out centrally reflected `C1v..C8v` distance 6
     (`(x,y) -> (31-x, 31-y)`), eval RNG base `974000`, never seen in training.
  Deterministic argmax actions; frozen checkpoints loaded read-only; raw per-step traces and
  policy probabilities preserved.
- **Gate C primary criterion (unchanged):** original Stage 5 harvest-capable oracle total
  reward `196.47`; Gate C total-return threshold `98.24` (≈50%); at least **4 independent
  training seeds** must reach per-seed mean episode total reward ≥ `98.24` on the held-out
  deterministic evaluation. No threshold replacement after architecture change; higher mean
  alone does not pass; alternative metrics (discovery, occupancy, HARVEST timing, reward
  components) are reported separately and never substituted for Gate C.

---

## 6. Planned metrics and causal interpretation

For both arms and all seeds/datasets we will report pooled and per-seed:

- Target discovery/entry (first occupancy/discovery step, episode fractions)
- Usable-target occupancy and exposure duration (steps and long-run episodes)
- Correctly timed HARVEST at usable target vs HARVEST at unusable target vs HARVEST away
- REST/movement selection at usable states; action distribution and movement toward/away
- Recovery, harvest, degradation, survival and total reward; harvest at usable target
- Distance to target trajectories and effective moves
- Policy sensitivity to the new information: for Arm B, deterministic action/probability
  changes when the 20 contrast features are zeroed (and sign-negated diagnostic); compare
  action distributions and reward between arms on identical configs/seeds
- Seed-level variance, per-seed threshold counts, held-out config generalization

Interpretation will separate: (i) whether the intervention increases available useful
directional/target-state information; (ii) whether the receiver learns navigation; (iii)
whether it learns readiness/timing and correctly timed HARVEST; (iv) whether differences are
attributable to the observation intervention rather than other changes (matched invariants,
paired preflight). Explicitly distinguish observation gain without learning gain, and do not
recommend sensor expansion if the policy ignores available information. If both arms fail,
do not automatically extend training duration.

---

## 7. Integrity and outputs

All new files are confined to
`results/stage5_pilot_v2/spatial_observation_intervention/`. Before snapshot
(`raw/protected_before_snapshot.json`) captured Git branch/HEAD/porcelain and 6,761 protected
file hashes excluding this new directory. No Git commit/push/reset/branch change; protected
historical evidence, original code, manifests and substrate coefficients remain untouched.

Required deliverables: `SPATIAL_OBSERVATION_INTERVENTION_REPORT.md`,
`EXPERIMENT_DESIGN_AND_RATIONALE.md`, `observation_architecture_comparison.json`,
`preflight_validation.json`, `training_results.json`, `evaluation_results.json`,
`policy_utilization_comparison.json`, `seed_level_statistics.json`, `integrity_manifest.json`.
Final report ends with exactly one final decision token among the permitted set.
