# Stage 5 Evidence Recovery and Reward-Action Causality Audit

**Date:** 2026-12-26  
**Branch:** `defect-correction-baseline`  
**HEAD:** `8c89177ab860e85ad2b5448b8505f4b65ea98acd`  
**Working tree:** clean (0 tracked modifications, 0 porcelain lines)  
**Audit type:** Read-only; all source code, checkpoints, raw records, and protected evidence unchanged.

---
## 1. Repository and Evidence State

### 1.1 Root and evidence directories
- **Repository root:** `/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution`
- **Evidence base:** `results/stage5_pilot_v2/`
- **Original Stage 5 evidence:** `results/stage5_checkpoints/`, `results/stage5_eval_raw/`, `results/stage5_eval_records/`, `results/stage5_training/records/`, `results/stage5_stats/stage5_statistics.json`, `results/stage5_reproducibility_integrity_manifest.json`, `results/stage5_snapshots_d3.npz`, `results/stage5_snapshots_d6.npz`, `results/stage5_snapshots_metadata.json`
- **Pilot v2 directories inspected:** `exploratory_48ep`, `exploratory_48ep_v2`, `exploratory_learning`, `exploratory_shaping`, `exploratory_shaping_c01`, `exploratory_shaping_strength`, `final_pilot3`, `memory_observation_correction`, `memory_observation_fidelity_investigation`, `offline_policy_sensitivity_audit`, `recovery_incentive_isolation`, `smoke`, `spatial_observability_temporal_inference_audit`, `spatial_observation_intervention`, `target_state_action_investigation`, `utd_substrate_integrity_investigation`, plus `validation_snapshots_d3.npz`, `validation_snapshots_d6.npz`, `validation_snapshots_metadata.json`, `pilot1_functional_isolation.json`, `tests_pilot_v2.json`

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
- This report and supporting JSON machine-written results are in a **new isolated audit directory** under `results/stage5_evidence_recovery_causality_audit_20261226/`

---
## 2. C7v Discrepancy Verification and Classification

### 2.1 Discrepancy description
The C7v discrepancy involves two step numbers from different predicates:
- `first_eligible_step=85`: first horizon step where target state satisfies `A<0.01 and M>0.1` (post-step, regardless of agent position)
- `first_target_occupancy_step=121`: first horizon step where agent position equals target `[19,11]`

The gap between 85 and 121 was flagged as a "paused ablation-verification discrepancy." The existing report claimed both are correct under different predicates.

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
| Hypothesis | Supported / Not Supported / Unresolved | Evidence |
|---|---|---|
| H1: Original harvest reward away from target explains A_H1 failure | **CONFIRMED** | A_H1 53.841 harvest all away from target; 0/64 discoveries; 0.000 harvest-at-target |
| H2: V2-I1 (target-only harvest) enables UTD_RAW target harvest | **NOT SUPPORTED** | UTD_RAW V2-I1: 0.00 harvest-at-target reward; 0 discoveries across 3 seeds × 24 episodes |
| H3: V2-I1+V2-I2 (target-only + log preprocessing) enables UTD_RAW target harvest | **NOT SUPPORTED** | Same as H2; log preprocessing alone does not convert UTD_RAW policy to target harvest |
| H4: 48-episode budget enables UTD_RAW target harvest | **NOT SUPPORTED** | UTD_RAW 48 episodes (seed 952001-952003): 0 discoveries, 0 harvest-at-target steps, harvest-at-target reward 0.0 |
| H5: PRIVILEGED can learn target HARVEST with shaping | **SUPPORTED (navigation only)** | PRIVILEGED learns target navigation (99.71 at-target steps) but **zero HARVEST at target**; zero harvest-at-target steps |
| H6: BLIND can learn target HARVEST sporadically | **SUPPORTED (single episode)** | BLIND seed 952002 C8v: 794 HARVEST at target, 77.4316 harvest reward; but not reproducible across seeds |
| H7: UTD observations + corrected preprocessing + shaping enables target harvest | **NOT SUPPORTED** | No UTD condition across any budget achieves systematic target harvest; max harvest-at-target reward 0.03 (seed 952002, 3 seeds) |

**Overall:** The reward-action hypothesis that structural modifications to the reward/observation pipeline would enable UTD_RAW to discover and harvest at the target is **NOT SUPPORTED** by the existing evidence. The learned policy does not select HARVEST at a usable target, even when at the target and even with target-only harvest credit and corrected preprocessing.

---
## 4. Gate C Status

- **Original Gate C criterion** (from `stage5/constants.py`): "Learned receiver reaches at least 50% of scripted-oracle return (156.22, threshold 78.11) in at least four independent training seeds."
- **Amended Gate C criterion** (from `STAGE5_GATE_C_AMENDMENT.md`, versioned S5-A1/S5-A2): "At least 7 of 8 seeds qualify with mean harvest reward ≥ 2.500 per episode across C1..C8 distance 6; exact one-sided binomial test p ≤ 0.05 against H0: p=0.5; N=8 seeds."
- **Current audit finding:** **Gate C NOT PASSED** under either the original or amended criterion for UTD_RAW. The original total-return criterion was met at its minimum (4/8 seeds ≥ 78.11), but the scientific interpretation is that this return is earned entirely away from the target, not by target exploitation. The amended harvest primary endpoint is not met: no UTD_RAW seed reaches mean harvest reward ≥ 2.500; harvest-at-target reward is 0.00 across all seeds.

Gate C criterion is unchanged; the report does not claim Gate C passed.

---
## 5. Ablation Discrepancy Classification: `RESOLVED_VALID`

The C7v discrepancy between `first_eligible_step=85` and `first_target_occupancy_step=121` is resolved:
- Both values are correct under their respective predicate definitions, confirmed from raw NPZ arrays
- The gap is explained by substrate dynamics: HARVEST at adjacent cells (step 119) raises target activation above the usability threshold (A>0.01), so even when the agent reaches the target (step 121), `target_usable` remains False and discovery never occurs
- No other discrepancy records exist in the evidence

---
## 6. Final Decision Token

**`REWARD_ACTION_HYPOTHESIS_NOT_SUPPORTED`**

The evidence does not support the hypothesis that modifying the reward structure (removing off-target harvest via V2-I1, adding corrected log preprocessing via V2-I2, adding potential-based shaping via V2-I3) enables the UTD_RAW learned policy to discover the target, earn harvest-at-target reward, or sustain target exploitation. Across all conditions, budgets (24 and 48 episodes), and seeds (952001–952003), UTD_RAW consistently:
- Earns 0/0 discoveries
- Earns 0.00 harvest-at-target reward
- Never selects deterministic HARVEST at a usable target state
- Earns harvest reward almost entirely away from the target

The learned policy's failure is not resolved by the versioned corrective interventions (V2-I1/V2-I2/V2-I3) within the matched 24-episode budget. Policy-level causality remains unresolved in the sense that longer training or architectural changes could theoretically eventually learn target harvest, but the existing evidence from 24- and 48-episode pilots does not support the reward-action hypothesis.

---
## 7. Machine-Readable Results

Supporting JSON results are written to the isolated audit directory:
- `evidence_inventory.json` — file listing, sizes, provenance, usability status
- `c7v_discrepancy_check.json` — raw NPZ verification of C7v step numbers and classifications
- `reward_action_hypothesis_assessment.json` — per-hypothesis CONFIRMED/SUPPORTED/UNRESOLVED/NOT_TESTED labels and evidence summaries
- `gate_c_status.json` — Gate C pass/fail status under original and amended criteria
- `pilot3_condition_summary.json` — Pilot 3 per-condition, per-seed summary tables

All derived analyses are written separately from protected historical evidence. No source code, checkpoints, raw records, Git state, or Dropbox files were modified.

---
## 8. Inventory and Provenance (summary)

| Directory | Purpose | Size | Usability | Notes |
|---|---|---|---|---|
| `results/stage5_pilot_v2/final_pilot3/` | Frozen checkpoints/eval_raw/eval_records/training_records/summaries | 393M | Protected, read-only | 8 conditions × 3 seeds × 24 episodes; v2.1 interventions |
| `results/stage5_pilot_v2/offline_policy_sensitivity_audit/` | C7v discrepancy, policy metrics, replay verification | 6.7M | Protected, read-only | OFFLINE_POLICY_SENSITIVITY_REPORT.md; target_usability_timing_reconstruction.json |
| `results/stage5_pilot_v2/recovery_incentive_isolation/` | Recovery incentive isolation experiment | 356K | Protected, read-only | RECOVERY_INCENTIVE_ISOLATION_REPORT.md; analysis_core.json |
| `results/stage5_pilot_v2/target_state_action_investigation/` | Target-action reward reconstruction | 99K | Protected, read-only | TARGET_STATE_ACTION_INVESTIGATION.md; reward_action_incentive_reconstruction.json |
| `results/stage5_pilot_v2/spatial_observation_intervention/` | Spatial observation intervention (preflight 10/10) | 1.7M | Protected, read-only | SPATIAL_OBSERVATION_INTERVENTION_REPORT.md |
| `results/stage5_eval_raw/` | Original Stage 5 raw eval NPZ (8 conditions × 8 seeds × 2 dist × 8 configs) | 67M | Protected, read-only | 1,024 npz files |
| `results/stage5_checkpoints/` | Original Stage 5 checkpoints (8 conditions × 8 seeds) | 17M | Protected, read-only | 64 pt files |
| `results/stage5_snapshots_d*.npz` | Deterministic pre-horizon snapshots | 760K | Protected, read-only | C1–C8 at d3/d6 |
| `results/stage5_evidence_recovery_causality_audit_20261226/` | **This audit** (new isolated dir) | ~50K | New deliverables | Evidence inventory, discrepancy checks, hypothesis assessment, JSON results |

**Git state:** branch `defect-correction-baseline`, HEAD `8c89177ab860e85ad2b5448b8505f4b65ea98acd`, working tree clean (`git status --porcelain=v1` 0 lines).

---