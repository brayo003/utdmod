# Stage 5 Failure Diagnosis

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`
**Status:** diagnostic completion; original Stage 5 implementation/results preserved untouched.
**Pilot version:** `stage5_pilot_v2.1` (new additive files under `stage5_diag/`, `stage5_pilot_v2/`, `scripts/stage5_*`, `results/stage5_diag/`, `results/stage5_pilot_v2/`).

## 1. Scope and evidence

This diagnosis independently reconstructed all **1,024 raw Stage 5 evaluation episodes** (8 conditions x 8 seeds x 8 configurations x 2 distances), all **64 training records**, all **64 checkpoints**, the original statistics and report, training/evaluation source, observation/normalization, reward, navigation/harvest/recovery mechanics, oracles, and Stage 4 OD-LGS evidence.

**No original Stage 5 artifact was modified.** The original report (`STAGE5_EXECUTION_REPORT.md`, SHA-256 `70f499d063b244f4586a4dd0fbd08d8edf0be3d54d41eb9c819564a4b750a67b`) and reproducibility manifest (`results/stage5_reproducibility_integrity_manifest.json`, SHA-256 `7dabd7b8ffe6388c02c0f99fbf42e34144e6f06a92bf07f7882862add1f3f616`) remain unchanged.

Evidence labels used below:
- **CONFIRMED DEFECT** - demonstrated directly from raw data/source or controlled scripted intervention.
- **CONFIRMED BEHAVIOURAL FAILURE** - observed in original checkpoints/episodes.
- **PLAUSIBLE** - supported by evidence but not isolated to one cause.
- **UNRESOLVED** - requires further controlled work.

## 2. Independent reconstruction of original Stage 5

Raw reconstruction (`results/stage5_diag/raw_reconstruction.json`) exactly matches the original report's primary numbers. At distance 6 (mean of 8 seed means, 64 episodes per condition):

| Condition | Total | Harvest | Recovery | Discovery | Harvest-at-target reward | Moves toward | Moves away |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_H1 (primary, UTD RAW) | 65.953 | 53.841 | 4.128 | 0/64 | 0.000 | 16.3 | 25.8 |
| A_H3 | 42.210 | 33.623 | 0.600 | 2/64 | 0.352 | 77.4 | 89.4 |
| A_H5 | 42.285 | 34.128 | 0.168 | 2/64 | 0.162 | 35.6 | 47.4 |
| B_H1 (scalar) | 81.703 | 73.578 | 0.138 | 3/64 | 0.000 | 1.1 | 4.2 |
| C_H1 (blind) | 87.329 | 79.336 | 0.001 | 0/64 | 0.000 | 0.2 | 1.2 |
| C_H5 | 85.427 | 75.214 | 2.223 | 3/64 | 0.009 | 2.2 | 4.2 |
| E_H1 | 66.250 | 58.263 | 0.006 | 1/64 | 0.058 | 24.7 | 33.5 |
| F_H5 | 37.565 | 28.759 | 0.818 | 3/64 | 0.003 | 22.6 | 38.8 |

At distance 3, A_H1 also has **0/64 discoveries** and 0.000 harvest-at-target reward. Thus the original Stage 5 "success" is entirely explained by harvesting away from the target, not by target navigation or exploitation.

## 3. Ten starting-point questions

### Q1. How did A_H1 earn 53.841 harvest reward with zero target discovery?
**CONFIRMED DEFECT.** The original reward credited `reward_resource * yield = 1.0 * 0.1 = 0.1` for **every HARVEST action at any cell**, plus 0.01 survival. A receiver that never moves and harvests 800 times earns `800 * 0.1 + 800 * 0.01 - small degradation = 88.0`. Every original condition's harvest reward was earned away from the target: A_H1 harvest-at-target reward = 0.000; all 53.841 was off-target. The target was not needed.

### Q2. Exactly which cells/conditions generated harvest?
Raw `actions == 0` and `receiver_positions` show:
- A_H1 (d6): 34,458 HARVEST actions across 64 episodes; every credited harvest step is at a non-target cell. Harvest minimum distance to target is nonzero in the reconstructed histogram.
- B_H1/C_H1: approximately 47,000-50,800 HARVEST actions out of 51,200 total steps; policies barely move (B_H1 42.5 effective moves/episode; C_H1 1.4) and harvest in place.
- A_H1 moves more (158.4 effective moves/episode) but still harvests at arbitrary cells; its 16.3 toward vs 25.8 away moves are net away from the target.

### Q3. What proportion of movement decisions was closer to the target?
Original A_H1 (d6): 16.3 toward vs 25.8 away moves per episode (about 39% toward among directed moves); B_H1 1.1 toward vs 4.2 away; C_H1 0.2 vs 1.2; E_H1 24.7 vs 33.5; F_H5 22.6 vs 38.8. All conditions are net away from target. No condition shows target-directed movement.

### Q4. Do observations predict target direction/proximity?
**CONFIRMED AVAILABLE INFORMATION.** On all 8,184 non-target cells per distance, the raw local UTD field A gradient sign rule predicts the target direction with **100.0% accuracy** (8,184/8,184); raw scalar field P gradient sign rule predicts with **97.46% accuracy**. BLIND gives 0%. The registered fixed SCRAMBLED control gives 23.97% for a naive sign rule, but a fixed permutation is a relabeling: unpermuting it recovers UTD field A exactly. Therefore the raw local UTD observation contains sufficient target-direction information.

### Q5. Does normalization preserve that information?
**CONFIRMED DEFECT.** The original receiver's per-feature/per-block running mean/std normalizer destroys the local gradient:
- UTD A_H1 normalized gradient sign accuracy: **0.329** (seeds 0.325, 0.303, 0.358), down from 1.000 raw.
- Scalar B_H1 normalized gradient sign accuracy: **0.313** (0.300, 0.323, 0.316), down from 0.975 raw.
- A field-pooled normalizer candidate still gives 0.793 for UTD A and 0.176 for scalar P; float32 subtraction of per-block means cancels tiny fields (e.g. scalar P ~1e-8 against mean ~1.7e-3).
- The normalizer also injects block-specific offsets because each of the five local blocks has separate running statistics; this converts a spatial gradient into arbitrary feature offsets and clips extreme values.

### Q6. Does the original policy respond to target-relevant information?
**CONFIRMED BEHAVIOURAL FAILURE.** All 64 checkpoints are dominated by HARVEST at the initial state:
- A_H1 mean initial probabilities `[0.804 HARVEST, 0.035 REST, 0.034 N, 0.035 S, 0.010 E, 0.083 W]`; 58/64 starts choose HARVEST, 6/64 choose MOVE_W.
- B_H1/C_H1/C_H5: 64/64 starts choose HARVEST; mean initial HARVEST probability 0.737-0.765.
- Perturbation tests show the policy is largely insensitive to swapping N/S blocks or blinding substrate fields at the initial state (A_H1 mean L1 change from N/S swap 0.003; C_H1/C_H5 0.0), consistent with action collapse rather than target use.
- Raw trajectories confirm the consequence: A_H1 moves slightly more but away from target; B_H1/C_H1 collapse to in-place harvesting.

### Q7. Does the original reward favour local harvest over navigation?
**CONFIRMED DEFECT.** At the start of C1, immediate HARVEST gives total 0.1099998 (0.1 harvest + 0.01 survival - tiny degradation), while moving toward the target gives 0.0099994. Harvesting in place for 800 steps yields 88.0; the oracle rest-at-target policy yields 156.22, but only becomes recovery-eligible at step 85 because target A=0.384 initially and M=0.914; an oracle harvest-then-rest policy reaches 196.47. Under the original reward, the greedy local optimum (harvest anywhere) is strongly attractive and delays/inhibits target exploitation. Harvest-always at target yields only 85.43 because it keeps target A elevated and prevents recovery.

### Q8. Are action and credit-assignment opportunities sufficient?
**PLAUSIBLE / PARTIALLY UNRESOLVED.** The action interface (6 discrete actions), horizon (800), and observation timing are implemented consistently: actions are applied after the pre-step observation; the next observation is appended post-step; initial frames repeat the initial observation. The environment transitions and reward components match production source. However, under the original reward the action/credit problem is dominated by the immediate off-target HARVEST reward; under a corrected target-only reward the problem becomes sparse, and Pilot 2 shows that 24-episode PPO receives almost no target-arrival signal unless dense target-approach shaping is added. So the original failure is not merely "not enough training"; it is a reward/credit-assignment and observation-preprocessing failure. Policy capacity/optimization remains a plausible additional bottleneck for UTD-specific learning (see Pilot 3).

### Q9. Are there implementation defects in actions, transitions, observation timing, or reward?
- **Confirmed reward defect:** off-target HARVEST reward (Q1/Q7).
- **Confirmed observation preprocessing defect:** per-block running normalizer destroys local spatial gradient (Q5).
- **Control-validity defect:** fixed SCRAMBLED permutation is invertible/relabeling; a naive sign rule is 0.24 but unpermuting recovers UTD A. The original SCRAMBLED control therefore does not establish absence of spatial information. A per-decision random spatial permutation (`SCRAMBLED_RANDOM`) is needed for a stronger null.
- **No confirmed action/transition/timing defect:** the source and raw data are consistent with post-step observations, collision-resolved movement, harvest depletion, substrate integration, resource regeneration, and reward decomposition.
- **No leakage found:** deployable UTD/scalar/blind observations do not include target coordinates or sender position.

### Q10. Why did UTD RAW perform worse than BLIND and SCALAR?
**CONFIRMED BEHAVIOURAL EXPLANATION.** All three conditions collapsed toward harvesting in place, but the normalized UTD signal was noisier and induced more ineffective movement/wandering (A_H1 158.4 effective moves/episode; BLIND C_H1 1.4; scalar B_H1 42.5). BLIND/scalar policies sat at the start and harvested ~80 reward; A_H1 moved away from the target more often than toward and harvested less consistently, yielding 53.841 harvest vs 79.336 for BLIND and 73.578 for scalar. The UTD fields were present but the normalizer destroyed their useful local geometry; the policy did not use them for navigation. This is not evidence that UTD is intrinsically worse than scalar/blind; it is evidence that the original reward/preprocessing pipeline selected a local harvesting policy.

## 4. Four independent investigations

### A. Observation / information availability
- Raw local gradient sign rule: UTD 1.000, scalar 0.9746, BLIND 0.0, SCRAMBLED naive 0.2397.
- Normalized sign rule: UTD A_H1 ~0.329, scalar B_H1 ~0.313; field-pooled UTD 0.793, scalar 0.176.
- Ridge probes excluding position were confounded by geometry and nonlinear local patterns; a position-only probe itself reaches ~0.87-0.90 sign accuracy on leave-one-config-out because targets cluster near the centre. This is why the direct local-gradient sign test, not a raw ridge R^2, is the primary information-availability evidence.
- Start gradients at C1-C8: raw UTD A/M/D/B/S best neighbour is the target direction for all fields (S is flat/constant and ties; naive best is not meaningful for S). After original normalization, best-neighbour direction is often wrong (e.g. C1 A/M/B/S all select W instead of N), directly explaining the loss of direction.

### B. Policy utilization
- All 64 checkpoints initial action probabilities and perturbation sensitivity recorded in `investigation_B_policy.json`.
- A_H1 initial HARVEST probability 0.804; 58/64 initial HARVEST, 6/64 MOVE_W. B_H1/C_H1/C_H5 64/64 HARVEST.
- Checkpoint initial responses are largely insensitive to substrate perturbations; policies are not using the substrate for target direction.
- Raw trajectories: A_H1 moves toward 16.3 vs away 25.8 per episode; B_H1/C_H1 barely move and harvest in place. Every condition's harvest-at-target reward is ~0.

### C. Reward / credit assignment
- Immediate reward at C1 start: HARVEST 0.1099998 vs target-ward move 0.0099994.
- Scripted controls (mean over C1-C8, d6): harvest-in-place total 87.995 (harvest 80.0, recovery 0); rest-in-place 8.0; oracle rest-at-target 156.223 (recovery 148.223, discovery step 85); oracle harvest-then-rest k=250 total 196.47 (harvest 25.0, recovery 163.47); oracle harvest-always 85.431 (harvest 77.432, recovery 0).
- Snapshot eligibility: target A=0.384/M=0.914 initially, so recovery only becomes eligible after substrate decay; all other cells with A<0.01 and M>0.1 are sparse. The intended target exploitation reward is delayed and weak relative to immediate off-target harvest.
- Therefore the original reward strongly favours local harvesting; target-only harvest reward removes the off-target local optimum (Pilot 1: harvest-in-place objective 88.0 -> 8.0).

### D. Learning / architecture
- Original training curves: entropy collapses from ~1.6 to ~0.7-0.9; HARVEST action dominance by episode 24 in every condition (e.g. A_H1 last episode harvest 60.45 reward / 604.5 harvest steps; B_H1 56.66 / 566.6; C_H1 62.93 / 629.3).
- No original condition learned target navigation; discovery rates remain near zero in training and evaluation.
- Normalizer diagnostics: high clipping fraction and many near-zero-std features; per-block statistics are not preserving local spatial differences.
- PPO architecture itself is usable: in Pilot 2 with explicit privileged target delta + target-distance shaping, PPO learns target-directed movement (see Pilot Execution Report). This isolates the original failure to reward/preprocessing/credit assignment, not a dead PPO implementation.

## 5. Confirmed defects vs plausible/unresolved hypotheses

**Confirmed defects**
1. Off-target HARVEST reward creates a dominant local optimum and invalidates the harvest endpoint as evidence of target exploitation.
2. Per-feature/per-block running normalization destroys the local spatial gradient and injects block-specific offsets; float32 cancellation affects tiny UTD/scalar fields.
3. Fixed SCRAMBLED permutation is a relabeling, not a valid spatial-information null; unpermuting recovers UTD information.

**Plausible explanations**
- Entropy collapse and early HARVEST dominance are consequences of the reward/preprocessing defects, not an independent root cause.
- UTD RAW's worse original performance than BLIND/SCALAR is explained by noisier normalized UTD signals inducing extra wandering while all policies harvest in place.

**Unresolved hypotheses / remaining work**
- Whether the frozen PPO architecture/budget can learn UTD-specific target navigation once reward/preprocessing are corrected. Pilot 2 shows learning capability with privileged target delta, but Pilot 3 shows UTD_RAW does not yet reproducibly learn target-directed harvesting at the matched 24-episode budget.
- Whether stronger or differently structured credit assignment/feature representation is needed for UTD fields; this must be tested without privileged leakage and with held-out validation.
- Whether a confirmatory target-specific success threshold can be pre-registered and met by UTD RAW with meaningful advantage over scalar/blind/scrambled controls.

## 6. Conclusion

The original Stage 5 result is **not** evidence of a learned receiver that uses UTD information to locate and exploit the target. It is explained by two confirmed defects: a reward that pays for harvesting anywhere (making in-place harvesting optimal) and a normalizer that destroys the local spatial gradient in the observation. The raw UTD observation does contain the target direction, but the original policy never used it. Corrective pilots remove the reward local optimum and restore observation information; Pilot 2 confirms learning capability with privileged target information, while Pilot 3 (see `STAGE5_PILOT_EXECUTION_REPORT.md`) determines readiness for any mega-run.
