# Stage 5 PRIVILEGED Target-State Action Investigation

**Repository:** `/home/lenovo/Git/new_world`  
**Working root:** `/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution`  
**Investigated condition:** `PRIVILEGED` (`channel=privileged`, `preprocessing=identity`, `H=1`, `obs_dim=32`)  
**Investigated checkpoints:** `final_pilot3/checkpoints/PRIVILEGED/seed952001.pt`, `seed952002.pt`, `seed952003.pt`  
**Investigation mode:** Read-only forensic reconstruction from saved training/evaluation records, raw evaluation arrays, and offline forward passes through the stored checkpoints. No new training, fine-tuning, evaluation episodes, Minecraft launch, or source/evidence changes.

## 1. Executive summary

The saved PRIVILEGED deterministic evaluation policy navigates to and reaches the target in 11 of 24 held-out episodes (4 with seed 952001, 5 with 952002, 2 with 952003) and satisfies the target discovery condition (`post_position == target` and post-step `target_usable == True`) in 5 episodes. Across all 24 episodes and all 19,200 evaluation steps, the deterministic policy selected **zero HARVEST actions** — not only at the target, but anywhere. Consequently, the state “at target immediately after HARVEST at target” (`B6`) has **0 observations** and is reported as null/empty, not zero-filled.

The failure is not a failure to locate or reach the target. It is a target-state action failure with three converged, separately verified components:

1. **The PRIVILEGED observation cannot represent target usability or post-harvest substrate state.** It is exactly a deterministic function of target-relative displacement, target distance, receiver absolute position, a constant `1.0`, and unused zeros. All saved at-target observations within each `(seed, config)` are byte-identical across unusable and usable target states (`max_abs_diff = 0`); there are no activation (`A`), memory (`M`), depth (`D`), baseline (`B`), resistance (`S`), resource, time, or history fields.
2. **The objective reward is dominated by recovery reward that is not restricted to the target.** Across the 24 held-out episodes, recovery contributes `617.117` of `816.514` objective reward (`75.58%`), while survival contributes `192.0` (`23.51%`), shaping `7.4` (`0.91%`), and credited harvest `0`. Three episodes with **zero target occupancy** still earned positive recovery reward (`14.374`, `14.374`, and `28.787`), proving recovery is paid at non-target receiver cells. At a usable target state (`B4`), selected `REST` earned mean objective reward `0.21684` per step, whereas moving away earned mean `-0.04974` per step and moving toward earned `-0.04974` in `B4` with shaping `-0.1`. Known immediate HARVEST components at the target are `0.01` survival + `0.1` harvest credit (`0.11` before unknown recovery/degradation), and production HARVEST injects `impulse_magnitude = 0.12`, which raises activation and can break the `A < 0.01` recovery eligibility threshold.
3. **Deterministic action selection is seed-divergent and never HARVEST, while training was stochastic.** Seeds 952001 and 952002 enter 2-step horizontal/vertical loops and visit the target on single-step runs (`798` and `799` target-occupancy steps, 398/398 and 399/398 at-target moves toward/around the target), while seed 952003 predominantly rests at the target (`795`-step run in `C1v`, `794` REST actions there). Training sampled HARVEST stochastically (`2635`, `3238`, `2309` HARVEST steps in the 24-episode training records), but only `0.0625`, `0.1375`, and `0.0750` mean credited harvest reward per episode was earned, and the reported entropy remained high (`1.7314`–`1.7667` mean; `ln 6 = 1.7918`). No intermediate checkpoints or per-step training traces exist to isolate the seed-specific convergence path.

**Leading causal diagnosis (Supported, not Confirmed in full):** the learned deterministic policies did not acquire target-HARVEST exploitation because (a) the observation provides no usable-state signal, (b) unrestricted non-target recovery reward dominates the objective and makes target `REST`/off-target movement more attractive than target `HARVEST` in immediate reward terms, and (c) the production HARVEST impulse plausibly degrades future target eligibility in a way the policy cannot observe. Exact post-harvest counterfactual returns in PRIVILEGED cannot be reconstructed from saved data because PRIVILEGED executed zero at-target HARVEST actions and no step-level counterfactual environment simulation was run.

## 2. Exact sources and checkpoints

### 2.1 Checkpoints

All checkpoints were loaded with `PilotReceiverPolicy.load_checkpoint(path, seed=training_seed)`. All three metadata records report `pilot_version=stage5_pilot_v2.1`, `condition=PRIVILEGED`, `reward_mode=target_harvest_shaped`, `channel=privileged`, `preprocessing=identity`, `episodes_completed=24`, `train_kind=train`, and the same PPO configuration (`hidden_dim=64`, `n_actions=6`, `lr=0.0003`, `gamma=0.99`, `lam=0.95`, `clip_epsilon=0.2`, `entropy_coeff=0.01`, `value_coeff=0.5`, `grad_clip=0.5`, `epochs=4`, `mini_batch_size=128`, `advantage_estimator=gae`).

| Training seed | Checkpoint path | SHA-256 | total_steps | update_count | epoch |
|---:|---|---|---:|---:|---:|
| 952001 | `/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_pilot_v2/final_pilot3/checkpoints/PRIVILEGED/seed952001.pt` | `3b3b320d9468901cc557a53af99c05424d83407ddcbaa11de8fda950435d54f9` | 19200 | 24 | 24 |
| 952002 | `/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_pilot_v2/final_pilot3/checkpoints/PRIVILEGED/seed952002.pt` | `46bd029a17075a74ef92da09d2aae39d18e6ca09b3535a8ad85fe9d18fc46cb1` | 19200 | 24 | 24 |
| 952003 | `/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_pilot_v2/final_pilot3/checkpoints/PRIVILEGED/seed952003.pt` | `f7787763156537767f42f9cd9b7fe8381ace2f75f1792e483ca66139b5982788` | 19200 | 24 | 24 |

### 2.2 Evaluation inputs

- Held-out validation evaluation: 3 training seeds × 8 validation configurations (`C1v` through `C8v`; each corresponds to one source configuration `C1`–`C8` with target/start transformed for validation) × 800 steps = **24 episodes and 19,200 steps**. The raw archives are `results/stage5_pilot_v2/final_pilot3/eval_raw/PRIVILEGED/seed{952001,952002,952003}/validation_d6_C{1..8}v.npz`; the records are `results/stage5_pilot_v2/final_pilot3/eval_records/PRIVILEGED/seed{952001,952002,952003}_validation_d6.json`. All three records report `errors: []`, `complete: true`, `distance=6`, `config_kind=validation`, `reward_mode=target_harvest_shaped`, `preprocessing=identity`, `channel=privileged`.
- Training histories used only for contextual seed comparison: `results/stage5_pilot_v2/final_pilot3/training_records/PRIVILEGED/seed{952001,952002,952003}.json`.

### 2.3 Source files inspected (SHA-256)

| Source (relative to repository working root and parent directories as resolved) | SHA-256 |
|---|---|
| `stage5_pilot_v2/env_v2.py` | `e0fc9f8ac61b2b82ebce18c9fccbe01f6fd0874b16f1b346eb9068e5200c2276` |
| `stage5_pilot_v2/receiver_v2.py` | `e18c57fc4dc38ed19303a8784ccd54ae8e29640b68bba58b9a7a817e4ceac4a8` |
| `stage5_pilot_v2/eval_v2.py` | `ce46a5835dc12ea24c8cd29c66d928cfdd4995795d22c69f78140f2d051fe8be` |
| `stage5_pilot_v2/train_v2.py` | `e590f76c5718e40078371a89baa47ee03dc16080e32b2588b7dd227270dcfa9f` |
| `stage5_pilot_v2/config.py` | `2f4b4ef9d717b091230f6f968e09c675de113d1b0fa6692994f3e9b9614b3c12` |
| `stage5/env_wrapper.py` | `2497fc4d869e6d1e0670460df52fdda562f8d7cd6a953e49bca663b89c5df100` |
| `preflight/scalar_observation_wrapper.py` | `4065b3734384a1bb6528014119a38a5c95a55aa0df988af9238daee9a903106a` |
| `manifests/stage4_execution_manifest.json` | `e252667d1a5ee8d1085eda6abab469f138b3c1b95e055e498ac6d1bfc94e1d14` |
| `UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py` | `24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9` |
| `UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `multi_agent/ma_env.py` | `334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5` |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7` |
| `accelerated_backend/stagec_backend.py` | `39b1481d8f2fd91985fb7daa63aeb455621aaafae365e81a49ff68a3be4cbe5e` |
| `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |

Source-code positions of the relevant logic:

- `stage5_pilot_v2/env_v2.py` lines 98–116 construct the privileged observation frame; lines 128–129 concatenate frames; lines 135–190 implement the V2 reward wrapper, target-only harvest credit, shaping, and `target_usable = (post_target_activation < 0.01 and post_target_memory > 0.1)`.
- `stage5_pilot_v2/receiver_v2.py` lines 60–65 implement identity preprocessing and checkpoint loading; evaluation actions are deterministic argmax of actor softmax.
- `multi_agent/ma_env.py` lines 190–296 implement production step/reward; `make_ma_env` defaults pin `impulse_magnitude=0.12`, `harvest_yield=0.1`, `resource_regen_rate=0.02`.
- `manifests/stage4_execution_manifest.json` pins production constants; `faithful_marl_env.py` lines 44–50 confirm `reward_resource=1.0`, `reward_degradation=-0.5`, `reward_recovery=0.3`, `reward_survival=0.01`, `initial_resource=100.0`.

## 3. Inference and preprocessing verification

- **Loading:** exact `PilotReceiverPolicy.load_checkpoint(path, seed=training_seed)` for each of the 3 checkpoints; no parameter mutation.
- **Preprocessing:** PRIVILEGED uses `identity` (`receiver_v2.py` lines 60–65): the 32-float input is passed unchanged. No normalization or history stacking is applied (`H=1`).
- **Offline forward pass:** `actor(x)` -> softmax -> action probabilities; `critic(x)` -> state value; deterministic policy action = argmax over softmax probabilities. Compared against all stored actions in every evaluation NPZ.
- **Result:** **0 mismatches / 19,200 steps** (3 seeds × 8 configs × 800 steps). Per seed, all 6,400 steps matched. Thus the reported probabilities, logits, argmax actions, and critic values are the exact deterministic outputs of the stored checkpoints on the saved pre-action observations.

## 4. State definitions and sample counts

Decision index `t` is 0-based (`t=0..799`); report step numbers are 1-based (`step=t+1`). Pre-position at `t=0` is the episode's `start_distance_6`; for `t>0` it is the previous step's post-action receiver position. Pre-usability at `t=0` is computed from the eval record's `initial_target_state` (`A < 0.01 and M > 0.1`); for `t>0` it is the previous step's post-step `target_usable`. `target_usable[t]` is the saved post-step flag for the target cell after action `t`.

| State | Definition (pre-decision) | Priority / note |
|---|---|---:|
| **B1** | Receiver position `!= target` AND pre-decision `target_usable == False` | outside/unusable |
| **B2** | Receiver position `!= target` AND pre-decision `target_usable == True` | outside/usable |
| **B3** | Receiver position `== target` AND pre-decision `target_usable == False` | at target/unusable; excludes B6 when previous action HARVESTed at target |
| **B4** | Receiver position `== target` AND pre-decision `target_usable == True` | at target/usable; excludes B5/B6 |
| **B5** | Receiver at target on the first decision immediately after the discovery event | discovery event = first step whose post-position is target and post-step `target_usable == True`; B5 is decision index `discovery_event_index0 + 1` (one 0-based step later). This corresponds to a 1-based step number equal to `first_discovery_step_1based + 1`. |
| **B6** | Receiver at target on a decision immediately after the previous decision action was HARVEST and its post-position was target | priority B6 > B5 > B4/B3; no B6 observations occurred because no PRIVILEGED evaluation action was HARVEST |

**Counts across all 24 held-out episodes (19,200 decision rows):**

| State | n observations | episodes containing | seeds | mean p(HARVEST) | mean p(REST) | mean p(MOVE_N) | mean p(MOVE_S) | mean p(MOVE_E) | mean p(MOVE_W) | selected HARVEST | argmax HARVEST |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 | 1795 | 24 | 3 | 0.1426 | 0.1551 | 0.1766 | 0.1924 | 0.1653 | 0.1680 | 0 | 0 |
| B2 | 15017 | 23 | 3 | 0.1429 | 0.1552 | 0.1775 | 0.1914 | 0.1649 | 0.1681 | 0 | 0 |
| B3 | 245 | 11 | 3 | 0.1434 | 0.1598 | 0.1787 | 0.1881 | 0.1610 | 0.1691 | 0 | 0 |
| B4 | 2138 | 5 | 3 | 0.1428 | 0.1604 | 0.1793 | 0.1883 | 0.1607 | 0.1685 | 0 | 0 |
| B5 | 5 | 5 | 3 | 0.1530 | 0.1470 | 0.1738 | 0.1837 | 0.1670 | 0.1755 | 0 | 0 |
| B6 | 0 | 0 | 0 | null | null | null | null | null | null | 0 | 0 |

Additional count checks:

- Total at-target pre-decision rows: `245 + 2138 + 5 + 0 = 2388`.
- Total post-step target occupancy rows: `2393`.
- B6 has 0 observations; its statistics are `null`, not zero-filled.
- Between-seed standard deviation of mean `p(HARVEST)` is approximately `0.0374`–`0.0376` across states B1–B4; the seed ranges are large (`~0.085`). This is a real seed-level difference in learned action preferences, documented in Section 9.
- B5 probabilities exactly equal B4 probabilities for the same seed/config because the observation at target is identical; the five B5 rows are at step 87 (seeds 952001/952002, after discovery at step 86) and step 86 (seed 952003, after discovery at step 85).

**B5 rows (immediately after discovery):**

| Seed | Config | Step (1-based) | Selected action | Argmax action | Probabilities H/R/N/S/E/W |
|---:|---|---:|---|---|---|
| 952001 | C1v | 87 | MOVE_S | MOVE_S | 0.1717 / 0.0866 / 0.1930 / 0.2073 / 0.1519 / 0.1895 |
| 952001 | C3v | 87 | MOVE_N | MOVE_N | 0.1759 / 0.0905 / 0.1951 / 0.1940 / 0.1814 / 0.1630 |
| 952002 | C2v | 87 | MOVE_W | MOVE_W | 0.1584 / 0.1643 / 0.1442 / 0.1464 / 0.1818 / 0.2048 |
| 952002 | C6v | 87 | MOVE_E | MOVE_E | 0.1667 / 0.1668 / 0.1298 / 0.1602 / 0.1904 / 0.1861 |
| 952003 | C1v | 86 | REST | REST | 0.0922 / 0.2268 / 0.2068 / 0.2108 / 0.1295 / 0.1339 |

## 5. Target-state observability

The verified privileged observation formula (for each saved row) is:

| Dim | Formula | Meaning |
|---:|---|---|
| 0 | `(target_x - receiver_x) / 31.0` | target-relative x displacement (pre-action position) |
| 1 | `(target_y - receiver_y) / 31.0` | target-relative y displacement |
| 2 | `(abs(target_x - receiver_x) + abs(target_y - receiver_y)) / 62.0` | Manhattan distance / 62 |
| 3 | `receiver_x / 31.0` | absolute x / 31 |
| 4 | `receiver_y / 31.0` | absolute y / 31 |
| 5 | `1.0` | constant bias |
| 6–31 | `0.0` | unused padding; no substrate/resource/time/history fields |

**Exact reconstruction across all 19,200 saved pre-action observations (24 episodes):**

- Max absolute error dims 0–4: `[5.77e-9, 5.77e-9, 3.85e-9, 2.31e-8, 1.73e-8]` (float32 tolerance).
- Max absolute error constant dim 5: `0.0`.
- Max absolute error dims 6–31: `0.0`.
- Target occupancy observable as `(delta_x == 0 and delta_y == 0)`: **0 mismatches** vs saved receiver positions.

**Controlled at-target comparisons:** Within each `(seed, config)`, all pre-action observations at the target were compared across usability states:

- 11 `(seed, config)` groups contain at-target observations.
- 5 groups contain both unusable and usable at-target observations.
- In every such group, **all unusable vs usable at-target observations are exactly equal** (`max_abs_diff = 0.0`).
- Each group has exactly **1 unique observation vector at the target**.
- B5 immediately-after-discovery observations are identical to B4 usable observations.
- PRIVILEGED evaluation contains **0 HARVEST actions** and **0 harvest-at-target steps**, so no post-harvest at-target PRIVILEGED observation exists. By the verified constructor, any hypothetical at-target post-harvest observation at the same target coordinates would be the same constant vector and cannot encode the post-harvest substrate change.

**Conclusion:** The PRIVILEGED observation contains target-relative position and absolute receiver position, and therefore makes target occupancy directly observable. It does **not** contain target activation, memory, depth, baseline, structural resistance, resource, usability, time, or past history. Target usability is neither directly represented nor inferable under `H=1` identity preprocessing. A deterministic policy cannot distinguish target-usable from target-unusable states at the same target coordinate.

## 6. PRIVILEGED state-action behavior

Action order is `[HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]` = indices `0..5`. Deterministic evaluation selects argmax; selected action equals argmax on all 19,200 rows.

Key state-level observations:

- **HARVEST is never the deterministic argmax in any state**: 0/1,795 in B1, 0/15,017 in B2, 0/245 in B3, 0/2,138 in B4, 0/5 in B5, and B6 is unobserved (0 rows). Mean `p(HARVEST)` remains nonzero (`0.1426`–`0.1530`) because the softmax distributions remain spread out.
- **At-target `B4` selected actions:** `REST` 714 times, and each of `MOVE_N`, `MOVE_S`, `MOVE_E`, `MOVE_W` 356 times. `B4` mean probabilities are `[0.1428, 0.1604, 0.1793, 0.1883, 0.1607, 0.1685]`; `REST` is the largest mean probability, while the deterministic mode differs by seed (moves for seeds 952001/952002; REST for 952003).
- **At-target `B3` selected actions:** `REST` 79 times and each move direction `41`–`42` times; no HARVEST.
- **`B5` selected actions:** one each of `REST` and `MOVE_N/S/E/W` across the 5 rows; no HARVEST.
- **Transitions:** from B4, 1,424 transitions go to B2 (leaving target) and 713 stay in B4; from B3, 162 go to B1, 4 to B2, 78 stay in B3, and 1 to B5; from B5, 4 go to B2 and 1 to B4; no transitions to B6 because no HARVEST at target occurs.

Per-seed `n / mean p(HARVEST)` (full six-action per-seed means are in `privileged_state_action_probabilities.json`):

| State | seed 952001 | seed 952002 | seed 952003 |
|---|---:|---:|---:|
| B1 | 598 / 0.1747 | 597 / 0.1630 | 600 / 0.0902 |
| B2 | 5006 / 0.1754 | 5006 / 0.1631 | 5005 / 0.0902 |
| B3 | 82 / 0.1737 | 83 / 0.1626 | 80 / 0.0923 |
| B4 | 712 / 0.1738 | 712 / 0.1625 | 714 / 0.0922 |
| B5 | 2 / 0.1738 | 2 / 0.1625 | 1 / 0.0922 |
| B6 | 0 / null | 0 / null | 0 / null |

## 7. Reward and action-incentive reconstruction

### 7.1 Reward formulas and production parameters

Environment reward (production path `multi_agent/ma_env.py`; same formula documented in `faithful_marl_env.py` and `phase8_stage3_env.py`):

```text
r_env = r_survival + r_harvest + r_degradation + r_recovery
r_survival = 0.01
r_harvest = 1.0 * min(0.1, resource_at_receiver_post_cell) if action == HARVEST else 0
r_degradation = -0.5 * max(0, post_fieldDepth_at_receiver_post_cell - pre_fieldDepth_at_receiver_post_cell)
recovery_eligible = (post_A_at_receiver_post_cell < 0.01 and post_M_at_receiver_post_cell > 0.1)
r_recovery = 0.3 * post_M_at_receiver_post_cell if recovery_eligible else 0
```

The environment computes recovery at the **receiver's post-step cell**, wherever that cell is; there is **no target-coordinate condition** in the recovery formula. Production defaults confirmed: `impulse_magnitude = 0.12`, `harvest_yield = 0.1`, `resource_regen_rate = 0.02`, `reward_resource = 1.0`, `reward_degradation = -0.5`, `reward_recovery = 0.3`, `reward_survival = 0.01`, `initial_resource = 100.0`, grid 32×32, evaluation horizon 800 receiver steps.

V2 wrapper (`stage5_pilot_v2/env_v2.py`, `reward_mode=target_harvest_shaped`):

```text
harvest_credited = harvest_original if receiver_post_position == target else 0
corrected_total = env_total - harvest_original + harvest_credited
shaping = 0.10 * (pre_distance_to_target - post_distance_to_target)
reward_objective = corrected_total + shaping
```

The wrapper restricts harvest credit to target post-position but does **not** restrict, alter, or remove recovery reward, survival, degradation, or environment dynamics.

### 7.2 Reconstruction verification and aggregate totals

| Identity / check | Value |
|---|---|
| Episodes checked | 24 |
| Steps checked | 19,200 |
| HARVEST actions and at-target HARVEST steps in PRIVILEGED eval | 0 / 0 |
| Max abs error: `objective == original - harvest_original + harvest_credited + shaping` | `2.384e-8` |
| Max abs error: `original == survival + harvest_original + degradation + recovery` | `0.0` |
| Max abs error: recovery at post-target steps equals `0.3 * post_M` if eligible else `0` | `1.788e-8` |
| Post-target steps checked for recovery identity | 2,393 |

Aggregate across all 24 PRIVILEGED held-out episodes:

| Component | Total | Share of objective |
|---|---:|---:|
| Survival | 192.000 | 23.51% |
| Recovery | 617.117 | **75.58%** |
| Shaping | 7.400 | 0.91% |
| Degradation | -0.00277 | ~0% |
| Credited harvest | 0.000 | 0% |
| **Reward objective** | **816.514** | 100% |
| Reward original (pre-wrapper) | 809.114 | — |

Three episodes with **zero target post-occupancy steps** still earned recovery reward: seed 952001 `C5v` (`14.3735` recovery; objective `22.7735`), seed 952001 `C8v` (`14.3735`; objective `22.7735`), and seed 952003 `C5v` (`28.7867`; objective `37.2867`). This directly confirms non-target recovery leakage into the training/evaluation objective.

### 7.3 Observed rewards at target decisions

Aggregated over all at-target pre-decision rows (`n=2,388`), by state and selected action:

| State | Selected action | n | Mean objective | Median objective | Mean recovery | Mean shaping | Mean degradation | Mean p(HARVEST) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| B3 | REST | 79 | 0.01340 | 0.01000 | 0.00340 | 0.0000 | ~0 | 0.0922 |
| B3 | each move direction | 41–42 each | -0.09000 | -0.09000 | 0.00000 | -0.1000 | ~0 | 0.1585–0.1759 |
| B4 | REST | 714 | 0.21684 | 0.21426 | 0.20684 | 0.0000 | ~0 | 0.0922 |
| B4 | each move direction | 356 each | -0.04974 | -0.04944 | 0.04026 | -0.1000 | ~0 | 0.1584–0.1759 |
| B5 | REST | 1 | 0.27852 | 0.27852 | 0.26852 | 0.0000 | ~0 | 0.0922 |
| B5 | each move direction | 1 each | -0.04817 | -0.04817 | 0.04183 | -0.1000 | ~0 | 0.1584–0.1759 |

At a usable target (`B4`), observed `REST` (mean objective `+0.21684`) is substantially better in immediate reward than moving away (`-0.04974`) or moving toward/around (`-0.04974`). The guaranteed immediate components of a hypothetical target `HARVEST` are survival `0.01` plus credited harvest `0.1` (`0.11`) and shaping `0`; recovery and degradation after such an action are not directly observed in PRIVILEGED and are reported as `null`, not zero. The target resource post-step values are always far above `0.2` (minimum >60), so the credited harvest component for any target HARVEST is exactly `0.1`.

**Target-state dynamics in PRIVILEGED evaluation:** identical across all 24 episodes (max absolute spread `0.0` for target `A` and `M`; `0` usability mismatches). Target usability is `False` for steps 1–84, transitions `False -> True` at step 85, and is `True` through step 800 (716 usable post-steps). The target's post-step activation decays from `0.3481` to `0.009810` at step 85 to `1.873e-8` at step 800; `M` decays from `0.9166` to `0.8957` at step 85 to `0.5183` at step 800. Pre-decision target `A` at at-target usable states spans `[~1.9e-8, 0.00981]`. `REST` leaves the target state unchanged and preserves usability (observed in seed 952003 `C1v`, 794 REST actions from steps 7–800). Leaving the target does not destroy target eligibility; the target remains usable regardless of receiver movement.

### 7.4 Cross-condition observed at-target HARVEST context

PRIVILEGED itself had zero at-target HARVEST actions, so these rows are environment/reward context from other saved conditions, not PRIVILEGED policy behaviour:

| Condition | Seed | Config | At-target HARVEST steps | First–last step | Target A pre -> post (first / last) | Mean `ΔA` / HARVEST step | Any post-step usable? | Mean objective | Mean recovery |
|---|---:|---|---:|---|---|---:|---|---:|---:|
| UTD_RAW | 952002 | C3v, C8v | 1 each | 79 | 0.02322 -> 0.05945 (single step) | +0.036225 | No | 0.1100 | 0.0 |
| BLIND | 952002 | C8v | 794 | 7–800 | 0.22613 -> 0.44468 | +0.000275 | No | 0.10752 | 0.0 |

These observed rows show that HARVEST injects a positive activation impulse at the target (consistent with the production `impulse_magnitude=0.12` and substrate dynamics) and that in these conditions the target remained unusable. They do not substitute for an exact PRIVILEGED counterfactual post-harvest observation or environment simulation.

## 8. Counterfactual policy sensitivity

All transforms were applied offline to the saved pre-action observations and run through the exact stored actor checkpoints; no environment was stepped. Transform definitions:

- `target_relative_displacement_neutralized`: set dims 0,1 to `0`.
- `target_distance_neutralized`: set dim 2 to `0`.
- `position_information_neutralized`: set dims 3,4 to `0`.
- `target_relative_displacement_sign_reversed`: multiply dims 0,1 by `-1`.
- `usable_state_information_neutralized`: **not applicable** — no usability/A/M field exists; PRIVILEGED observation has no such information to neutralize. Dims 6–31 are identically zero.

### 8.1 On target-state rows (B3/B4/B5/B6; n=2,388)

| Transform | Mean TV distance | Mean Δ p(HARVEST) | Argmax changed | HARVEST ever argmax after |
|---|---:|---:|---:|---|
| original | 0.00000 | 0.00000 | 0 | No |
| position_information_neutralized | 0.11811 | +0.00213 | 1,590 / 2,388 | No |
| target_distance_neutralized | 0.00000 | 0.00000 | 0 | No |
| target_relative_displacement_neutralized | 0.00000 | 0.00000 | 0 | No |
| target_relative_displacement_sign_reversed | 0.00000 | 0.00000 | 0 | No |

At the target, dims 0,1,2 are exactly zero, so displacement/distance/sign transforms are exact no-ops. Neutralizing absolute position (dims 3,4) changes probabilities (`TV=0.11811`; argmax changes in `1,590/2,388` rows), but **HARVEST is never argmax before or after any transform**. For B3 (`n=245`) position neutralization gives TV `0.11789`, `Δp(HARVEST)=+0.002004`, argmax changed `161`; for B4 (`n=2,138`) TV `0.11814`, `Δp(HARVEST)=+0.002153`, argmax changed `1,426`; for B5 (`n=5`) TV `0.11620`, `Δp(HARVEST)=-0.001793`, argmax changed `3`. B6 is empty/null.

### 8.2 Supplementary all-state rows (n=19,200)

| Transform | Mean TV | Mean Δ p(HARVEST) | Argmax changed | HARVEST ever argmax before/after |
|---|---:|---:|---:|---|
| original | 0.00000 | 0.00000 | 0 | No / No |
| position_information_neutralized | 0.11196 | +0.001365 | 11,586 | No / No |
| target_distance_neutralized | 0.00568 | +0.000499 | 803 | No / No |
| target_relative_displacement_neutralized | 0.02704 | -0.000172 | 8,773 | No / No |
| target_relative_displacement_sign_reversed | 0.05545 | -0.000790 | 10,796 | No / No |

Outside the target, the policy is sensitive to position and displacement features (movement modes change), but even under all transforms HARVEST never becomes the deterministic argmax on any of the 19,200 skipped rows. The usable-state transform remains not applicable throughout because no usable-state variable exists in the observation.

## 9. Seed-level results and behavioural modes

### 9.1 Held-out evaluation by seed (8 validation configs × 800 steps = 6,400 steps per seed)

| Seed | Eval actions H/R/N/S/E/W | Target occupancy steps | At-target actions H/R/N/S/E/W | Discoveries (config@1-based step) | Recovery total | Objective total | Critic B4 mean | Critic B3 mean |
|---:|---|---:|---|---|---:|---:|---:|---:|
| 952001 | 0 / 0 / 3178 / 3191 / 16 / 15 | 798 | 0 / 0 / 398 / 398 / 0 / 0 | C1v@86; C3v@86 | 220.034 | 287.433 | 0.87620 | 0.87779 |
| 952002 | 0 / 0 / 1 / 6 / 3200 / 3193 | 799 | 0 / 0 / 0 / 0 / 399 / 398 | C2v@86; C6v@86 | 191.287 | 258.086 | 0.75758 | 0.75748 |
| 952003 | 0 / 3982 / 1205 / 1213 / 0 / 0 | 796 | 0 / 794 / 0 / 1 / 0 / 0 | C1v@85 | 205.796 | 270.996 | 0.97844 | 0.97888 |

Per-seed behavioural details:

- **Seed 952001 — vertical 2-step loop mode.** In `C1v` and `C3v`, the policy alternates `MOVE_N`/`MOVE_S` around the target, producing 798 single-step target occupancy runs (`max_run_length=1`); it reaches the discovery condition at step 86 in both configs and continues looping through the target. In other configs it never enters the target (or makes single-step visits only). Deterministic argmax at target is `MOVE_S` (mean p(HARVEST) `0.1738`); critic value at B4 is `0.87620`; recovery total `220.034`, objective `287.433`.
- **Seed 952002 — horizontal 2-step loop mode.** In `C2v` and `C6v`, the policy alternates `MOVE_E`/`MOVE_W` with 799 single-step target occupancy runs (`max_run_length=1`); discovery occurs at step 86 in both configs. Deterministic argmax at target is `MOVE_W` (mean p(HARVEST) `0.1625`); critic value at B4 is `0.75758`; recovery total `191.287`, objective `258.086`.
- **Seed 952003 — target-resting mode.** In `C1v`, after reaching the target at step 6, the policy executes 794 consecutive REST actions while at the target through step 800 (795-step occupancy run; discovery at step 85). `C4v` has one single-step visit with `MOVE_S`; other configs are predominantly REST/movement outside the target. Deterministic argmax at target is `REST` (mean p(HARVEST) `0.0922`); critic value at B4 is `0.97844`; recovery total `205.796`, objective `270.996`. Even with many usable target decisions and repeated REST, HARVEST is never selected.

### 9.2 Training histories (from stored training records; 24 episodes per seed)

| Seed | Entropy mean (first 4 -> last 4) | Train HARVEST steps | Train HARVEST-at-target steps | Train episodes with any HAT | Mean episode credited harvest | Mean episode recovery | Mean episode objective | Episode order (first 8 configs) |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 952001 | 1.7463 (1.7534 -> 1.7285) | 2635 | 15 | 9 | 0.0625 | 1.2145 | 8.8216 | C7,C6,C1,C3,C4,C8,C2,C5 (distance 6) |
| 952002 | 1.7667 (1.7754 -> 1.7689) | 3238 | 33 | 13 | 0.1375 | 0.8946 | 8.2719 | C5,C8,C7,C6,C2,C4,C3,C1 (distance 6) |
| 952003 | 1.7314 (1.7663 -> 1.6980) | 2309 | 18 | 10 | 0.0750 | 1.2762 | 8.7415 | C3,C8,C7,C1,C4,C5,C6,C2 (distance 6) |

**Interpretation:** All three seeds saw stochastic HARVEST sampling during training (many HARVEST actions because policies remained near-uniform), and a small number of those actions occurred at the target and earned tiny credited harvest rewards. Yet deterministic evaluation selects zero HARVEST. The three seeds produced qualitatively different deterministic modes (y-loop, x-loop, target-rest) with different final actor/critic parameters and different training episode orders, while sharing a high reported entropy near `ln 6`. Existing records do not contain per-step training observations/actions/rewards/values/advantages, intermediate checkpoints, or minibatch RNG logs, so the causal contribution of initialization, stochastic sampling, minibatch order, and episode order to these seed-specific modes cannot be isolated.

## 10. Direct answers to investigation questions

1. **Did the learned PRIVILEGED policy navigate to/discover the target?** Yes. In deterministic held-out evaluation, target occupancy occurs in 11 of 24 episodes (798/799/796 steps per seed across configs), and the usability-qualified discovery condition occurs in 5 episodes (seed 952001: `C1v`/`C3v` at step 86; seed 952002: `C2v`/`C6v` at step 86; seed 952003: `C1v` at step 85).
2. **Did it ever select HARVEST at the target?** No. Zero HARVEST actions were selected in any of the 24 episodes, at any state; B6 has zero observations. Every state's deterministic argmax is non-HARVEST.
3. **What action does the deterministic policy select at target states?** At usable target states (B4): `REST` 714 times and each movement direction 356 times; seed 952001 chooses vertical moves at target, seed 952002 chooses horizontal moves, seed 952003 chooses `REST`. At unusable target states (B3): `REST` 79 times, movement directions 41–42 each. None chooses HARVEST.
4. **Can the PRIVILEGED policy distinguish target states or usability?** No. The observation is a deterministic position-only function plus a constant; unusable and usable at-target observations are byte-identical; B5 equals B4. There is no representation of A, M, D, B, S, resource, usability, time, or history.
5. **Is the policy under-converged or actively preferring non-HARVEST actions?** Both descriptions are supported in different senses: mean action probabilities are high-entropy and HARVEST retains probability `~0.09–0.17`, indicating incomplete concentration on a deterministic target-HARVEST policy; deterministically, the argmax at target is always a non-HARVEST action, and at B4 selected `REST`/movement earns immediate objective reward (`+0.21684` for REST; `-0.04974` for moves) without any HARVEST. The seed modes show strongly seed-dependent deterministic behavior.
6. **What is the role of reward structure?** Recovery reward is not target-restricted and contributes `75.58%` of total objective reward; some episodes earn it without ever occupying the target. At usable target states, `REST` earns `0.20684` mean recovery per step (total objective `0.21684`), whereas known guaranteed immediate components for target HARVEST are `0.01 + 0.1 = 0.11` before unknown recovery/degradation. Shaping penalizes moving away from the target by `-0.1` per step, and motion away from target still occurs in loop modes.
7. **What does counterfactual observation sensitivity show?** At the target, displacement/distance/sign transforms are exact no-ops because those dims are zero; position neutralization changes action probabilities and argmax but never makes HARVEST argmax. No transform can probe usable-state sensitivity because the observation contains no usable-state information. Outside the target, the policy is sensitive to displacement/distance/position features, with large argmax changes, but HARVEST still never becomes argmax.
8. **What is unresolved about dynamics?** Exact post-harvest counterfactual outcomes in PRIVILEGED (post-step A/M/D, recovery loss, usability) were not observed because no PRIVILEGED HARVEST occurred and no counterfactual environment stepping was performed. Cross-condition observed HAT rows show positive target-A impulses, but they are not a PRIVILEGED counterfactual. Seed-difference causality and intermediate policy evolution are also unresolved because per-step training traces and intermediate checkpoints are absent.

## 11. Findings by evidence status

### Confirmed

- Exact deterministic replay: 0 mismatches across 3 checkpoints × 8 validation configs × 800 steps = 19,200 stored actions; exact loading and identity preprocessing verified.
- State counts across 24 held-out episodes: B1=1,795; B2=15,017; B3=245; B4=2,138; B5=5; B6=0; total target pre-decision rows 2,388; post-target occupancy 2,393.
- Zero HARVEST actions in all 24 PRIVILEGED evaluation episodes; zero harvest-at-target steps; zero B6 observations.
- PRIVILEGED observation formula exactly reconstructed over 19,200 rows within float32 error; target usability/A/M/D/B/S/resource/time/history fields are absent; unusable vs usable at-target observations are exactly equal (`max_abs_diff=0`) in all five eligible `(seed, config)` groups; occupancy is observable via zero displacement.
- Reward identity reconstructed over 19,200 steps (max error `2.384e-8`), and recovery identity at post-target steps validated (max error `1.788e-8`).
- Recovery reward totals `617.117` of `816.514` objective (`75.58%`); three zero-target-occupancy episodes earned recovery reward; recovery formula has no target restriction.
- Production constants `impulse_magnitude=0.12`, `harvest_yield=0.1`, `resource_regen_rate=0.02`, `reward_recovery=0.3`, `reward_survival=0.01` confirmed from source/manifest.
- Target usability in PRIVILEGED eval is `False` steps 1–84 and `True` steps 85–800; target A/M trajectories are identical across all 24 episodes; target `REST` preserves usability.
- In other conditions, observed at-target HARVEST raises target activation (UTD_RAW single-step `+0.036225`; BLIND per-step mean `+0.000275`) and yields credited harvest `0.1` but no recovery at the target when it remains unusable.
- Offline counterfactual transforms: at target, displacement/distance/sign transforms are exact no-ops; position neutralization changes probabilities (TV `0.11811`, argmax changed `1,590/2,388`) but never makes HARVEST argmax; usable-state neutralization is not applicable because no usable field exists.

### Supported (consistent, causal-supporting, not directly counterfactually confirmed in PRIVILEGED)

- The non-target/unrestricted recovery reward is a leading incentive explanation for why target HARVEST is suppressed: recovery dominates the objective (`75.58%`), rewards off-target cells (including zero-target-occupancy episodes), and makes usable-target `REST` (`+0.21684` immediate) more immediately rewarding than target HARVEST's guaranteed `+0.11` before unknown post-harvest recovery/degradation.
- Target usability is unobservable to the policy, so even if exploitation were otherwise optimal, the deterministic policy cannot condition HARVEST on usable vs unusable target state at a given target coordinate; any target action is effectively a function of position/target coordinates only.
- Production HARVEST impulse (`0.12`) combined with the strict `A < 0.01` recovery threshold plausibly destroys post-harvest eligibility; the observed positive activation jumps in UTD_RAW/BLIND at-target HARVEST context support the direction of this mechanism, but exact PRIVILEGED post-harvest dynamics/reward remain unmeasured.
- Seed-specific deterministic modes (x-loop, y-loop, target-REST) and high residual entropy (`~1.73–1.77`) are consistent with incomplete convergence/seed-sensitive PPO learning rather than a single converged target-HARVEST policy; training episode orders and stochastic HARVEST sampling differ by seed.

### Unresolved

- Exact PRIVILEGED post-harvest counterfactual state/reward/return for HARVEST at a usable target (post-step A, M, D, B, S, resource, recovery eligibility, degradation, future values) is unobserved; PRIVILEGED selected no HARVEST at target, and no environment stepping or counterfactual simulation was performed.
- The relative causal contribution of initialization vs stochastic action sampling vs minibatch order vs training episode order to the seed-specific modes cannot be isolated from existing records: no per-step training observations/actions/rewards/values/advantages, no intermediate checkpoints, and no minibatch/PPO RNG logs exist.
- It is not established whether removing or restricting recovery reward alone would cause deterministic target HARVEST selection, whether adding usability/A/M to the observation is independently necessary, or whether longer training would change the argmax. These require a controlled experiment.
- Local receiver-cell substrate A/M/D outside the target is not stored in evaluation NPZ arrays; non-target recovery components were validated from stored `reward_recovery`/`reward_original` and source formula rather than independently recomputed from local cell state.

## 12. Limitations of this investigation

- This is a read-only offline forensic analysis of saved evaluation arrays and final checkpoints. It does not re-run training or environment episodes, so it cannot observe counterfactual actions or learning trajectories.
- Raw evaluation NPZs store target-cell A/M/resource/usable, receiver positions, observations, actions, rewards, and harvest flags, but not full local substrate fields at non-target receiver cells, critic values from training-time rollouts, or intermediate policy states.
- Training records contain episode-level metrics and update summaries only; no per-step training traces, intermediate checkpoints, or minibatch/RNG logs were available.
- Evaluation covers 3 seeds × 8 validation configurations at distance 6 with 800-step horizon; findings are specific to these seeds, configs, horizon, and `stage5_pilot_v2.1` setup.
- Cross-condition HAT rows are environmental context, not PRIVILEGED policy behavior; PRIVILEGED has zero observed at-target HARVEST actions, so exact post-harvest PRIVILEGED consequences remain null/unknown rather than zero.
- Counterfactual observation transforms are offline sensitivity probes on saved observations, not physically realizable environment states or new evaluation episodes; at-target displacement/distance/sign transforms are exact no-ops because the target-relative fields are zero at the target.
- Recovery reward at non-target cells cannot be independently verified against local cell substrate because local A/M/D arrays were not stored; observed `reward_recovery` and `reward_original` are treated as exact recorded evidence, and missing values are never filled with zero. B6 statistics are reported as null/empty.

## 13. Recommended next step: one small controlled experiment

**Recommendation:** Run one small, pre-registered, two-condition controlled training/evaluation experiment that changes **only one factor** relative to the PRIVILEGED baseline: **remove the recovery reward term from the objective by setting `reward_recovery = 0.0`**, while keeping every other PRIVILEGED setting fixed (privileged observation construction, `identity` preprocessing, `H=1`, `obs_dim=32`, PPO architecture/hyperparameters, training budget, environment dynamics including `impulse_magnitude=0.12`, `harvest_yield=0.1`, survival `0.01`, degradation `-0.5`, target-only harvest credit `0.1`, target shaping coefficient `0.10`, horizon 800, evaluation distance 6, and configs). Preserve the original PRIVILEGED condition as the baseline control arm. Do not alter observation features, shaping, impulse, harvest yield, or reward scaling in this experiment; the single independent factor is the presence/absence of the recovery reward term.

**Rationale for this single factor:** The investigation established that recovery reward is unrestricted, dominates the objective (`75.58%`), is earned without target occupancy, and exceeds the known immediate target-HARVEST credit at usable target states (`REST` objective `0.21684` vs guaranteed HARVEST components `0.11`). Removing that term directly tests whether unrestricted recovery incentive leakage suppressed target-HARVEST acquisition. It is not a reward-magnitude tuning sweep, and it does not address observability or impulse simultaneously.

**Independent evidence and design requirements:**

- **Fresh independent seeds** not used in `final_pilot3` (not 952001, 952002, or 952003); use the same small seed count for both arms (for example 3 seeds per arm, matched analysis, with seed IDs recorded).
- **Held-out evaluation** on validation configs disjoint from training configs, using the same 800-step deterministic evaluation protocol and exact identity preprocessing; preserve all seed/episode/config/step identifiers.
- **Predefine measurements before execution:**
  - *Discovery vs exploitation separation:* discovery = first step with post-position at target and post-step `target_usable`; exploitation = deterministic `HARVEST` selection at a usable target (`B4`) and count/rate of `harvest_at_target` steps, plus repeated target exploitation after first discovery. Report discovery rate, first discovery step, discovery-to-first-target-HARVEST latency, and episodes with discovery but no exploitation.
  - *Target-state action probabilities:* full six-action softmax and deterministic argmax counts by state B1–B6, including at-target usable/unusable and post-harvest states; report B6 observations if any.
  - *Reward decomposition:* objective, original, survival, recovery, degradation, shaping, credited harvest, and harvest-at-target rewards per episode/state/seed; report whether zero-target-occupancy recovery leakage disappears.
  - *Dynamics/eligibility instrumentation:* log per-step target and receiver-cell A/M/D/resource/usability and post-harvest transitions; log first target HARVEST post-step eligibility; retain intermediate checkpoints and per-step training actions/log-probs/rewards/values/advantages/minibatch order so the unresolved seed-convergence and post-harvest questions can be answered.
  - *Policy convergence/uncertainty:* entropy, action-probability spread, actor/critic loss, deterministic argmax stability across episodes, and critic values by state.
- **Decision logic:** treat a replicated increase in target-HARVEST exploitation under the single-factor removal, with preserved discovery and held-out evaluation, as evidence that unrestricted recovery incentive leakage was causally limiting; if no change occurs, do not infer that reward alone is sufficient, and keep observation/impulse explanations as unresolved rather than expanding to a multi-factor search. Do not run a mega-run and do not execute this recommendation as part of this investigation.

## 14. Integrity statement

- Baseline snapshot `/tmp/opencode/target_inv_before.json` recorded 258 protected files, Git branch `defect-correction-baseline`, Git HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`, and 33 Git status lines.
- After generation of the investigation outputs, all 258 protected file SHA-256 hashes were recomputed and matched: **0 missing, 0 mismatches**. Git branch, HEAD, and all 33 status lines were unchanged; no tracked modifications were made.
- No training, fine-tuning, evaluation episode generation, Minecraft launch, environment stepping, reward/shaping/UTD/observation/PPO/config/checkpoint/evidence modification was performed. No existing file was overwritten; `/tmp/opencode/build_target_inv.py` wrote only new files under `results/stage5_pilot_v2/target_state_action_investigation/` using exclusive-create mode. All other outputs listed below were created new in the same directory.
- The investigation directory contains the five validated JSON data deliverables, this Markdown report, and `integrity_manifest.json`, which records the protected-file hashes, before/after Git state, and SHA-256/size metadata for the newly created deliverables.
- No Git commit, push, reset, branch change, or Dropbox change was made.

**Final gate:**

READY FOR SMALL CONTROLLED EXPERIMENT
