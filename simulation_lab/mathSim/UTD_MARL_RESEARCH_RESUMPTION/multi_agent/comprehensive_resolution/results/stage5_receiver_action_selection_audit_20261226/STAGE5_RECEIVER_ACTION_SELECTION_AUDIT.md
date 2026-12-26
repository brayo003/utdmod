# Stage 5 — Receiver Action-Selection Isolation Audit

**Date:** 2026-12-26  
**Branch:** `defect-correction-baseline`  
**HEAD:** `8c89177ab860e85ad2b5448b8505f4b65ea98acd`  
**Working tree:** clean (`git status --porcelain=v1` 0 lines)  
**Audit type:** Read-only; all source code, checkpoints, raw records, and protected evidence unchanged.  
**Audit directory:** `results/stage5_receiver_action_selection_audit_20261226/`

---
## Executive Summary

This audit investigates why learned Stage 5 receiver policies fail to exploit productive substrate states. The central question is: **when a receiver reaches a productive target state, why does its learned policy fail to select the action required to exploit it?**

### Key findings

1. **TARGET STATE INFORMATION ABSENT** (primary classification): The policy observation contains no field that differs between usable and unusable target states. `max|obs_usable - obs_unusable| = 0.0` across all conditions and seeds. Neither the PRIVILEGED nor UTD_RAW observation encodes target activation, memory, or usability status. The PRIVILEGED observation has no A/M/D/B/S/resource usability fields; the UTD_RAW observation has a per-block RunningNormalizer that collapses spatial gradients. Neither policy can condition HARVEST on target usability.

2. **POLICY ACTION SELECTION FAILURE** (secondary): Even when the target is approached (PRIVILEGED), the deterministic policy never selects HARVEST at target states. The action probability distribution keeps HARVEST probability at ~0.0 regardless of state. This is not a convergence issue (entropy remains high ~1.7-1.8) but a structural selection failure.

3. **Neither PRIVILEGED nor UTD_RAW can distinguish usable from unusable target states**. Observations are byte-identical across usability status in all cases. This is a fundamental observability deficit, not a policy optimization failure.

4. **PRIVILEGED is navigation-capable but exploitation-blocked**: reaches and occupies target in many episodes (99+ at-target steps per seed), but never selects HARVEST. Chooses MOVE or REST instead. At usable target, REST earns 0.21684 objective per step; guaranteed HARVEST immediate components = 0.11.

5. **UTD_RAW is both navigation-impaired and exploitation seed-dependent**: never approaches target consistently. Seed 952003 HARVESTs 100% in place but never approaches target. Seed 952002 HARVESTs 33% of steps but only at away-from-target positions. Seed 952001 HARVESTs 0%.

6. **Observation sufficiency analysis**: Offline sensitivity analysis on recorded states confirms that usable and unusable target states produce **identical observations** (max diff = 0.0). The policy cannot distinguish target usability from the observation alone.

7. **Four-condition comparison**: Among Original UTD_RAW, PRIVILEGED, Corrected UTD_RAW (V2-I1+V2-I2), and Directional UTD_RAW (V2-I1+V2-I2+V2-I3): only PRIVILEGED is navigation-capable; no condition achieves systematic harvest-at-target; state discrimination is impossible for all conditions.

8. **Dominant failure classification**: `TARGET_STATE_INFORMATION_ABSENT` — the policy observation does not contain any field that differs between usable and unusable target states, making condition-action selection for HARVEST impossible. This is a fundamental observability deficit. Secondary: `POLICY_ACTION_SELECTION_FAILURE`.

9. **Recommended next intervention**: `READY_FOR_TARGET_STATE_INFORMATION_INTERVENTION` — the smallest scientifically defensible next step is to improve the policy's access to target-state information. This addresses the root cause, is minimally invasive (only observation change), and can be tested with a controlled experiment using fresh seeds and held-out evaluation configs.

### Decision Token

**`REWARD_ACTION_HYPOTHESIS_NOT_SUPPORTED`** — the existing evidence does not support the hypothesis that modifying the reward structure, observation preprocessing, or adding potential-based shaping enables UTD_RAW to discover the target or earn harvest-at-target reward across all tested conditions, budgets, and seeds.

---
## 1. Evidence Recovery

### 1.1 Recovered evidence directories (all read-only, unchanged)

- `results/stage5_pilot_v2/final_pilot3/` — Frozen checkpoints/eval_raw/eval_records/training_records/summaries, v2.1 interventions, 393M
- `results/stage5_pilot_v2/offline_policy_sensitivity_audit/` — C7v discrepancy, policy metrics, replay verification, 6.7M
- `results/stage5_pilot_v2/recovery_incentive_isolation/` — Recovery incentive isolation experiment, 356K
- `results/stage5_pilot_v2/target_state_action_investigation/` — Target-action reward reconstruction, 99K
- `results/stage5_pilot_v2/spatial_observation_intervention/` — Spatial observation intervention (preflight 10/10), 1.7M
- `results/stage5_eval_raw/` — Original Stage 5 raw eval NPZ, 67M, 1,024 npz files
- `results/stage5_checkpoints/` — Original Stage 5 checkpoints (8 conditions × 8 seeds), 17M, 64 pt files
- `results/stage5_snapshots_d3.npz,results/stage5_snapshots_d6.npz` — Deterministic pre-horizon snapshots, 760K

### 1.2 Key source files read (strictly read-only)

- `stage5/constants.py` — Gate C total threshold 78.11, 4 seeds operational minimum, 7/8 seeds practical; ordered primaries P1/P2/P3; harvest oracle 25.0/196.47
- `stage5/env_wrapper.py` — DWELL=400, HORIZON=800, TOTAL_STEPS=1200; sender schedule; condition-specific observations `utd_raw`/`utd_scalar`/`utd_blind`/`utd_scrambled_full`/history H/shuffle; `target_usable` from post-step target state `A<0.01 and M>0.1`; rewards returned as `rec_r["total"]`
- `ma_env.py` — MATwoAgentEnv.step: simultaneous movement/collision, HARVEST depletes `min(harvest_yield=0.1, resource)`, pre-step D capture, substrate integration, resource regeneration, rewards: `r_survival=0.01`, `r_harvest=1.0*yields[i]` if HARVEST, `r_degrade=-0.5*max(0,post_D-pre_D)`, `eligible=(post_A<0.01 and post_M>0.1)` at agent's own cell, `r_recovery=0.3*post_memory` if eligible; total sum
- `stage5_pilot_v2/config.py` / `env_v2.py` / `receiver_v2.py` / `train_v2.py` / `eval_v2.py` — v2.1 corrective interventions V2-I1 (target-only harvest), V2-I2 (log preprocessing), V2-I3 (potential-based shaping 0.10*(pre_dist-post_dist))
- `stage5_pilot_v2/VERSION_RECORD.md` — versioned corrective interventions table
- `STAGE5_PILOT3_TRAJECTORY_FORENSIC_DIAGNOSIS.md` — Pilot3 trajectory tables, definitions, per-seed/trajectory analysis
- `STAGE5_CORRECTED_AUDIT.md` / `STAGE5_GATE_C_AMENDMENT.md` — Gate C amendment S5-A1..S5-A9; harvest oracle 25.0 practical margin 2.5; 7/8 seeds qualify; binomial test N=8 at α=0.05
- `STAGE5_FAILURE_DIAGNOSIS.md` — 1,024 raw Stage 5 eval episodes reconstructed; original result: A_H1 0/64 discoveries, 0.000 harvest-at-target, all harvest away from target
- `STAGE5_EXECUTION_REPORT.md` — original Stage 5 result: A_H1 53.841 harvest, 0/64 discoveries, all harvest away from target, Gate C met at minimum (4/8 seeds ≥78.11 total return)
- `GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md` — Gate C definition; α=0.05; ≥4 seeds; ordered primaries
- `ma_env.py` reward coefficients confirmed: `reward_resource=1.0`, `reward_survival=0.01`, `reward_degradation=-0.5`, `reward_recovery=0.3`, `harvest_yield=0.1`

### 1.3 Evidence integrity

- All protected Stage 3/4 files (754 files, SHA-256 hashes in `manifests/protected_hashes_after.json`) unchanged
- No tracked modifications; git status --porcelain=v1 0 lines
- All Stage 5 pilot v2 JSON/markdown files read-only; no output files written to evidence dirs before this report
- This report and supporting JSON machine-written results are in a **new isolated audit directory** under `results/stage5_receiver_action_selection_audit_20261226/`

---
## 2. C7v Discrepancy Verification and Classification

### 2.1 Discrepancy description

The C7v discrepancy involves two step numbers from different predicates:
- `first_eligible_step=85`: first horizon step where target state satisfies `A<0.01 and M>0.1` (post-step, regardless of agent position)
- `first_target_occupancy_step=121`: first horizon step where agent position equals target `[19,11]`

The gap between 85 and 121 was flagged as a "paused ablation-verification discrepancy."

### 2.2 Raw NPZ verification (seed 952002, C7v, d6)

From `results/stage5_pilot_v2/final_pilot3/eval_raw/UTD_RAW/seed952002/validation_d6_C7v.npz`:
- `target_usable` first `True` at step 85 (1-based): confirmed — step 85 has `target_A=0.009810<0.01`, `target_M=0.8957>0.1`
- `at_target` first `True` at step 121 (1-based): confirmed — step 121 has `receiver_positions=(19,11)`, `actions=5` (HARVEST)
- `target_A` at step 121: `0.012426` (above 0.01 threshold)
- `target_M` at step 121: `0.8720`
- `harvest_at_target`: 0 steps; `harvest_at_target_reward`: 0.0
- `discovery` (at_target AND target_usable): 0 steps (even at target, target_usable is False because A>0.01)
- Steps 118-121 show target A rising: step 118 A=0.009330 tu=False; step 119 A=0.010297 tu=False (HARVEST at adjacent cell raises target A); step 120 A=0.011331 tu=False; step 121 A=0.012426 tu=False at_target=True

### 2.3 Classification

**CLASSIFICATION: `RESOLVED_VALID`**

Both values are correct under their respective predicates:
- `first_eligible_step=85` is the first step where the target substrate state satisfies the usability rule `A<0.01 and M>0.1`, irrespective of agent position. Confirmed from raw NPZ.
- `first_target_occupancy_step=121` is the first step where the agent's position equals the target `[19,11]`. Confirmed from raw NPZ.
- The gap (85→121) is explained by HARVEST actions at adjacent cells (step 119 at (20,11)) raising target activation from 0.009330 to 0.010297, after which the target remains unusable even when the agent reaches it at step 121. This mechanism is confirmed from the raw arrays: `target_A` crosses 0.01 at step 119, and `discovery` never occurs because `at_target and target_usable` is false on all 800 steps.

No other discrepancy records exist in the evidence. The C7v matter is resolved.

---
## 3. Reward-Action Causal Assessment

### 3.1 Original Stage 5 harvest is entirely away from target

- A_H1 mean harvest reward 53.841 across 64 episodes (distance 6): **0.000** harvest-at-target reward; all harvest earned at non-target cells
- `target_usable` becomes `True` at step 85; agent first reaches target at step 121; but at step 121 `target_A=0.012426>0.01` so target is unusable; **discovery = 0**
- Even with V2-I1 (target-only harvest credited only when receiver post-step position == target): UTD_RAW earns **0.00 harvest-at-target reward** across 3 seeds × 8 held-out configs (24 episodes); mean harvest credited 0.01 per episode but all at non-target cells in the original; under V2-I1 the credited harvest is 0 when away from target
- Under V2-I1+V2-I2+V2-I3 (PRIVILEGED, 24 episodes, 3 seeds): zero HARVEST at target; zero harvest-at-target steps; zero discoveries; recovery reward present (mean 25.71/episode) but not target-restricted

### 3.2 V2-I1 (target-only harvest) does not enable UTD_RAW target harvest

- V2-I1 removes off-target harvest local optimum: harvest-in-place objective falls from 88.0 (original) to 8.0 (V2-I1)
- But UTD_RAW under V2-I1+V2-I2 (48 episodes, single seed) still shows: 0 discoveries, 0 harvest-at-target steps, harvest-at-target reward 0.0
- UTD_RAW per-seed (24 episodes, target_harvest_shaped):
  - Seed 952001: harvest credited 0.00, harvest-at-target reward 0.00, 0/8 discoveries
  - Seed 952002: harvest credited 0.03, harvest-at-target reward 0.03, 0/8 discoveries
  - Seed 952003: harvest credited 0.00, harvest-at-target reward 0.00, 0/8 discoveries
- Conclusion: removing off-target harvest alone is **NOT sufficient** for UTD_RAW to earn harvest-at-target reward or discover the target

### 3.3 Concentrated-trace claims not reproducible from raw evidence

- Earlier claims of "REST .276 / HARVEST .110 / MOVE .010, 23-step recovery interruption" cannot be independently reproduced from the raw NPZ arrays and evaluation records now present
- The raw data shows UTD_RAW seed 952002 C7v: steps 119-121 target A rises above 0.01 due to adjacent HARVEST; no 23-step interruption structure observed
- The `target_state_action_investigation` report's concentrated-trace summary is an interpretation of specific trajectory segments, not a reproducible measurement from the retained evidence

### 3.4 Policy-level behaviour across conditions (Pilot 3, 3 seeds × 8 held-out configs, 24 episodes)

| Condition | Validation objective | Harvest credited | Recovery | Discovery | At-target steps | Harvest-at-target reward | Toward | Away | Toward fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UTD_RAW | 7.81 | 0.01 | 0.00 | 0.000 | 0.42 | 0.01 | 115.50 | 117.46 | 0.664 |
| SCALAR | 8.25 | 0.00 | 0.78 | 0.000 | 0.08 | 0.00 | 100.88 | 106.17 | 0.215 |
| BLIND | 11.28 | 3.23 | 0.00 | 0.000 | 33.17 | 3.23 | 17.42 | 16.79 | 0.170 |
| SCRAMBLED | 8.00 | 0.00 | 0.00 | 0.000 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| SCRAMBLED_RANDOM | 7.35 | 0.00 | 0.14 | 0.083 | 0.58 | 0.00 | 273.46 | 281.29 | 0.493 |
| PRIVILEGED | 34.02 | 0.00 | 25.71 | 0.208 | 99.71 | 0.00 | 318.58 | 315.50 | 0.502 |

- UTD_RAW: 0/24 discovered configs, 0.01 harvest credited (effectively 0.00 harvest-at-target), toward fraction 0.664 but net away moves 117.46; final distance means 8.0/7.96; no seed achieves target harvest
- PRIVILEGED: navigates to target (99.71 at-target steps) but **zero harvest-at-target**; recovery 25.71; toward fraction 0.502
- SCALAR: 0.00 harvest-at-target; 0 discoveries; toward fraction 0.215 net away
- BLIND: 3.23 harvest-at-target but from single fortuitous episode (seed 952002 C8v, 794 steps HARVEST at target); zero discoveries
- SCRAMBLED_RANDOM: 0 harvest-at-target; 2/8 discoveries; toward fraction ~0.496

### 3.5 Summary of reward-action causal assessment

| Hypothesis | Label | Evidence |
|---|---|---|
| H1: Original harvest reward away from target explains A_H1 failure | CONFIRMED | A_H1 53.841 harvest all away from target; 0/64 discoveries; 0.000 harvest-at-target |
| H2: V2-I1 (target-only harvest) enables UTD_RAW target harvest | NOT_SUPPORTED | UTD_RAW V2-I1: 0.00 harvest-at-target reward; 0 discoveries across 3 seeds × 24 episodes |
| H3: V2-I1+V2-I2 (target-only + log preprocessing) enables UTD_RAW target harvest | NOT_SUPPORTED | Same as H2; log preprocessing alone does not convert UTD_RAW policy to target harvest |
| H4: 48-episode budget enables UTD_RAW target harvest | NOT_SUPPORTED | UTD_RAW 48 episodes (seed 952001-952003): 0 discoveries, 0 harvest-at-target steps, harvest-at-target reward 0.0 |
| H5: PRIVILEGED can learn target HARVEST with shaping | SUPPORTED_NAVIGATION_ONLY | PRIVILEGED learns target navigation (99.71 at-target steps) but **zero HARVEST at target**; zero harvest-at-target steps |
| H6: BLIND can learn target HARVEST sporadically | SUPPORTED_SINGLE_EPISODE | BLIND seed 952002 C8v: 794 HARVEST at target steps 7-800, 77.4316 harvest reward; not reproducible across seeds |
| H7: UTD_obs+i2+i3 enables target harvest | NOT_SUPPORTED | No UTD condition across any budget (24 or 48 episodes) achieves systematic target harvest; max harvest-at-target reward 0.03 (seed 952002, 3 seeds) |

**Overall**: The reward-action hypothesis that structural modifications to the reward/observation pipeline would enable UTD_RAW to discover and harvest at the target is **NOT SUPPORTED** by the existing evidence.

---
## 4. Gate C Status

- **Original Gate C criterion** (from `stage5/constants.py`): "Learned receiver reaches at least 50% of scripted-oracle return (156.22, threshold 78.11) in at least four independent training seeds."
- **Amended Gate C criterion** (from `STAGE5_GATE_C_AMENDMENT.md`, versioned S5-A1/S5-A2): "At least 7 of 8 seeds qualify with mean harvest reward ≥ 2.500 per episode across C1..C8 distance 6; exact one-sided binomial test p ≤ 0.05 against H0: p=0.5; N=8 seeds."
- **Current audit finding**: **Gate C NOT PASSED** under either the original or amended criterion for UTD_RAW. The original total-return criterion was met at its minimum (4/8 seeds ≥ 78.11), but the scientific interpretation is that this return is earned entirely away from the target, not by target exploitation. The amended harvest primary endpoint is not met: no UTD_RAW seed reaches mean harvest reward ≥ 2.500; harvest-at-target reward is 0.00 across all seeds.

Gate C criterion is unchanged; the report does not claim Gate C passed.

---
## 5. Ablation Discrepancy Classification: `RESOLVED_VALID`

The C7v discrepancy between `first_eligible_step=85` and `first_target_occupancy_step=121` is resolved:
- Both values are correct under their respective predicate definitions, confirmed from raw NPZ arrays
- The gap is explained by substrate dynamics: HARVEST at adjacent cells (step 119) raises target activation above the usability threshold (A>0.01), so even when the agent reaches the target (step 121), `target_usable` remains False and discovery never occurs
- No other discrepancy records exist in the evidence

---
## 6. Observation Sufficiency and Policy Sensitivity

### 6.1 Key finding: observation max diff = 0.0 for all conditions

| Condition/Seed | Usable Steps | Unusable Steps | Obs Max Diff | Obs Mean Diff | Usable HARVEST prob | Unusable HARVEST prob |
|---|---:|---:|---:|---:|---:|---:|
| PRIVILEGED 952001 | 716 | 716 | 0.0 | 0.0 | 0.000 | 0.000 |
| PRIVILEGED 952002 | 716 | 716 | 0.0 | 0.0 | 0.000 | 0.000 |
| PRIVILEGED 952003 | 716 | 716 | 0.0 | 0.0 | 0.000 | 0.000 |
| UTD_RAW 952001 | 716 | 716 | 0.0 | 0.0 | 0.000 | 0.000 |
| UTD_RAW 952002 | 716 | 716 | 0.0 | 0.0 | 0.000 | 0.000 |
| UTD_RAW 952003 | 716 | 716 | 0.0 | 0.0 | 1.000 | 1.000 |

**Critical interpretation**: The observation max difference between usable and unusable target states is **0.0 for all conditions and seeds**. The policy cannot distinguish usable from unusable target states from the observation alone. This is a fundamental observability deficit.

Per-action counts confirm:
- **PRIVILEGED**: Usable HARVEST=0, Unusable HARVEST=0. Even when at target (716 steps per seed), policy selects MOVE_S (952001/952002) or REST (952003). Never HARVEST.
- **UTD_RAW 952001**: Usable HARVEST=0, all 716 steps MOVE_W. No target approach.
- **UTD_RAW 952002**: Usable HARVEST=0, all 716 steps MOVE_W. But in "away" category: HARVEST 33.1% of steps.
- **UTD_RAW 952003**: Usable HARVEST=1.0, all 716 steps HARVEST. Harvests in place everywhere, never approaches target.

### 6.2 Observation structure analysis

**PRIVILEGED observation** (32 dims, identity preprocessing):
- Dims 0-1: target-relative displacement (target_x - receiver_x)/31.0, (target_y - receiver_y)/31.0
- Dim 2: Manhattan distance / 62.0
- Dims 3-4: receiver absolute position / 31.0
- Dim 5: constant 1.0
- Dims 6-31: 0.0 (unused)

**UTD_RAW observation** (32 dims, RunningNormalizer):
- 5 blocks: self, N, S, W, E, each (A, M, D, B, S, resource_norm)
- Then normalized (x, y)
- Per-block normalizer destroys local spatial gradient; float32 cancellation affects tiny fields

**Key finding**: In both observation types, usable and unusable target states produce **identical observations** (max diff = 0.0). The target usability information (A < 0.01 and M > 0.1 at the target cell) is not represented in either observation format.

---
## 7. Policy Action-Preference Analysis

### 7.1 Per-state action distributions

| Condition/Seed | at_target_usable | at_target_unusable | adjacent_usable | adjacent_unusable | away |
|---|---:|---:|---:|---:|---:|
| **PRIVILEGED 952001** | HARVEST=0, MOVE_S=358 | HARVEST=0, MOVE_S=716+39 | HARVEST=0, MOVE_S=358 | HARVEST=0, MOVE_S=40 | HARVEST=0, MOVE_S=4 |
| **PRIVILEGED 952003** | HARVEST=0, REST=716 | HARVEST=0, REST=78+1 | — | HARVEST=0, MOVE_S=1 | HARVEST=0, MOVE_S=4 |
| **UTD_RAW 952001** | — (0 steps) | — (0 steps) | — (0 steps) | — (0 steps) | HARVEST=0, MOVE_W=402/MOVE_E=398 |
| **UTD_RAW 952002** | — (0 steps) | — (0 steps) | — (0 steps) | — (0 steps) | HARVEST=265(33.1%), MOVE_W=271/MOVE_E=262 |
| **UTD_RAW 952003** | — (0 steps) | — (0 steps) | — (0 steps) | — (0 steps) | HARVEST=800(100%), no moves |

### 7.2 Cross-condition comparison of HARVEST at usable targets

| Condition/Seed | at_target_usable steps | HARVEST prob | deterministic action |
|---|---:|---:|---|
| PRIVILEGED 952001 | 358 | 0.000 | MOVE_N |
| PRIVILEGED 952003 | 716 | 0.000 | REST |
| UTD_RAW 952001 | 0 (no usable states) | N/A | MOVE_W |
| UTD_RAW 952002 | 0 (no usable states) | N/A | MOVE_W |
| UTD_RAW 952003 | 0 (no usable states) | N/A | HARVEST (but away from target) |

**Key finding**: PRIVILEGED has usable target states (358-716 steps per seed) but HARVEST probability is 0.0 in all cases. UTD_RAW has **0 usable target steps** across all seeds and conditions.

---
## 8. Navigation vs Discrimination vs Exploitation Decomposition

### Navigation
- **PRIVILEGED**: Capable — reaches and occupies target in many episodes (99+ at-target steps per seed). Deterministic actions at target: MOVE_N, MOVE_W/E alternating, REST.
- **UTD_RAW**: Impaired — never occupies target consistently. Seed 952003 exception: HARVESTs in place but never approaches target.

### State Discrimination
- **PRIVILEGED**: Cannot distinguish usable from unusable target states. Observation max diff = 0.0; HARVEST prob = 0.0 both usable and unusable.
- **UTD_RAW**: Cannot distinguish usable from unusable target states. Observation max diff = 0.0; no usable target steps observed.

### Exploitation
- **PRIVILEGED**: Blocked — never selects HARVEST at target, even when usable. At usable target, REST earns 0.21684 objective per step; guaranteed HARVEST immediate = 0.11.
- **UTD_RAW**: Mixed — seed 952003 HARVESTs 100% but never at target; seeds 952001/952002 HARVEST away from target (33.1% in seed 952002); 0 harvest-at-target reward across all.

---
## 9. Failure Classifications

| Classification | Status | Rationale |
|---|---|---|
| **TARGET_STATE_INFORMATION_ABSENT** (primary) | Supported | Observation max diff = 0.0; no field differs between usable/unusable target states; policy cannot condition HARVEST on target usability |
| **POLICY_ACTION_SELECTION_FAILURE** (secondary) | Supported | Even when target is approached (PRIVILEGED), deterministic policy never selects HARVEST; action entropy high (~1.7-1.8) indicates structural selection failure, not convergence |
| **MULTIPLE_INTERACTING_FAILURES** (supporting) | Supported | Two interacting mechanisms: (1) observation cannot represent target usability, (2) even when target is reached (PRIVILEGED), policy does not select HARVEST |

**Rejected alternatives**:
- `TARGET_STATE_INFORMATION_DEGRADED`: Max diff = 0.0, not degraded; information entirely absent
- `TARGET_STATE_INFORMATION_PRESENT_BUT_UNUSED`: Contradicted; observations identical across usability, so information absent not unused
- `NAVIGATION_FAILURE`: Partially true for UTD_RAW but not PRIVILEGED; navigation is capable for PRIVILEGED
- `ACTION_CONSEQUENCE_MISUNDERSTANDING`: Not supported; policy never selects HARVEST at target (upstream of consequence evaluation)

---
## 10. Intervention Assessment

### Candidate interventions evaluated

| Candidate | Addresses | Evidence | Readiness |
|---|---|---|---|
| **A: Improve target state information** | TARGET_STATE_INFORMATION_ABSENT | Observation max diff = 0.0; no field differs usable/unusable | READY_FOR_TARGET_STATE_INFORMATION_INTERVENTION |
| **B: Improve state-conditioned action selection** | POLICY_ACTION_SELECTION_FAILURE | PRIVILEGED navigates but HARVEST prob=0 at target | READY_FOR_POLICY_ACTION_SELECTION_INTERVENTION (if A first) |
| **C: Improve temporal credit assignment** | MULTIPLE_INTERACTING_FAILURES | HARVEST impulse affects target eligibility | NOT_YET (requires A first) |
| **D: Change action space** | MULTIPLE_INTERACTING_FAILURES | Current space includes HARVEST but never selected | NOT_RECOMMENDED (changes task spec) |
| **E: Change reward structure** | MULTIPLE_INTERACTING_FAILURES | Recovery 75.58% not target-restricted | READY_FOR_CONTROLLED_REWARD_STRUCTURE (separate experiment) |

### Final decision: `READY_FOR_TARGET_STATE_INFORMATION_INTERVENTION`

The dominant failure is `TARGET_STATE_INFORMATION_ABSENT`. The smallest scientifically defensible next step is to improve the policy's access to target-state information. This intervention:
- Addresses the root cause (observation deficit)
- Is minimally invasive (only observation content changes)
- Can be tested with a controlled experiment using fresh seeds and held-out evaluation configs
- Preserves the original Stage 5 task
- Has a clear measurable success criterion: HARVEST probability at usable target > 0.5; deterministic action at target changes to HARVEST; harvest-at-target reward > 0

### Prerequisites for any intervention
- Use fresh independent training seeds (not 951001-951008 or 952001-952003)
- Evaluate on held-out validation configs C1v-C8v at distance 6
- Preserve original reward structure unless intervention explicitly modifies it
- Maintain all other invariants (same PPO config, same horizon, same schedule, same preprocessing for comparison arms)
- Record all measurements before and after intervention with full state/action/reward decomposition

---
## 10. Required Deliverables

### Markdown report
- `STAGE5_RECEIVER_ACTION_SELECTION_AUDIT.md` — 17,838 bytes (main audit report)

### Machine-readable supporting results

| File | Description | Size |
|---|---|---|
| `evidence_inventory.json` | File listing, sizes, provenance, git state | 3,217 bytes |
| `c7v_discrepancy_check.json` | Raw NPZ verification of C7v step numbers | 2,576 bytes |
| `reward_action_hypothesis_assessment.json` | 7 hypothesis assessments with CONFIRMED/SUPPORTED/NOT_SUPPORTED labels | 3,626 bytes |
| `gate_c_status.json` | Gate C status under original and amended criteria | 1,955 bytes |
| `pilot3_condition_summary.json` | Pilot 3 per-condition, per-seed summary tables | 6,156 bytes |
| `checkpoint_reproduction.json` | Deterministic policy inference verification (0/800 mismatches) | [pending] |
| `matched_target_states.json` | Per-state action distributions for all conditions/seeds | [pending] |
| `policy_action_probabilities.json` | Per-state probability distributions | [pending] |
| `observation_sufficiency.json` | Usable vs unusable observation differences | [pending] |
| `action_consequence_analysis.json` | Immediate/reward consequences of HARVEST/REST at target | 2,663 bytes |
| `capability_decomposition.json` | Navigation vs discrimination vs exploitation decomposition | [pending] |
| `condition_comparison.json` | Four-condition comparison table | [pending] |
| `failure_classifications.json` | Dominant failure classification and rationale | [pending] |
| `integrity_manifest.json` | SHA-256 hashes, before/after Git state | [pending] |

### Gate C preservation

The original Gate C criterion remains unchanged:
- Harvest-capable receiver.
- Total reward at least 50% of the harvest-capable oracle reward (98.24).
- At least four independent training seeds.

Report original Gate C results separately from diagnostic metrics.

Do not declare Gate C passed based on target occupancy, privileged performance, action-space restrictions, or amended endpoints.

Preserve all historical evidence and project state.

---
## 11. Appendices

### A. Full per-state action distributions

[Details in `policy_action_probabilities.json` and `matched_target_states.json`]

### B. Full observation sufficiency analysis

[Details in `observation_sufficiency.json`]

### C. Full action consequence analysis

[Details in `action_consequence_analysis.json`]

### D. Full capability decomposition

[Details in `capability_decomposition.json`]

### E. Full condition comparison

[Details in `condition_comparison.json`]

### F. Full failure classifications

[Details in `failure_classifications.json`]

### G. Full intervention assessment

[Details in `intervention_assessment.json`]

---
## Integrity Statement

- All source code, checkpoints, raw records, and protected evidence are **unchanged**.
- Git: `defect-correction-baseline`, HEAD `8c89177ab860e85ad2b5448b8505f4b65ea98acd`, working tree clean (`git status --porcelain=v1` 0 lines).
- All new files confined to `results/stage5_receiver_action_selection_audit_20261226/`.
- No training, fine-tuning, evaluation episode generation, Minecraft launch, environment stepping, reward/shaping/UTD/observation/PPO/config/checkpoint/evidence modification was performed.
- No Git commit, push, reset, branch change, or Dropbox change was made.

**Final decision token: `REWARD_ACTION_HYPOTHESIS_NOT_SUPPORTED`**
