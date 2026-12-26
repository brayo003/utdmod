# Stage 5 Recovery-Incentive Isolation Experiment Report

**Status:** Small controlled diagnostic pilot completed. **Stage 5 Gate C remains NOT PASSED.**

**Output directory:** `results/stage5_pilot_v2/recovery_incentive_isolation/`  
**Report generated:** 2026-12-24T19:12:44Z  
**Conditions:** `PRIVILEGED_BASELINE` (original `reward_recovery=0.3`) vs `PRIVILEGED_NO_RECOVERY` (`reward_recovery=0.0`, sole change)  
**Scope:** Incentive isolation only; no mega-run, no Minecraft, no Git state change, no modification of historical evidence.

## Executive summary

- **Research question / hypothesis:** In the existing `PRIVILEGED` observation condition, does the unrestricted recovery reward suppress learned target `HARVEST` selection? Hypothesis `H_recovery_incentive`: removing recovery reward while holding everything else fixed will increase target `HARVEST` selection and/or target-state `HARVEST` action probability; harvesting only during unusable-target periods would be an incentive effect, not successful exploitation.
- **Pre-training isolation check:** PASS. Setting `env.reward_recovery=0.0` on the freshly constructed episode env removed exactly the recovery reward component over a 220-step matched-action trace: observations, positions, grid state, resource, shaping, harvest credit and all non-recovery record fields were bit-identical (max differences `0.0`); baseline recovery total `34.7442` vs intervention `0.0`; objective difference equaled removed recovery (`34.7442`).
- **Primary result (A-priori rule on P2 target HARVEST actions/episode):** `increase_inconclusive`. Baseline target HARVEST actions total across 3 seeds: `0`; intervention: `794`. Pooled descriptive counts only; independent training-seed comparisons are in §4.
- **Seed divergence:** the intervention result is driven entirely by one seed: `954002` selected `794` target `HARVEST` actions (all in its `C6v` episode), while intervention seeds `954001` and `954003` selected `0`, matching all three baseline seeds (`0` each). Under the pre-registered ≥2/3-seed separation rule the increase is **inconclusive**, not supported.
- **Usable-interval result:** `incentive_effect_only_harvesting_during_unusable_intervals (overall A rule: increase_inconclusive)`. Intervention target HARVEST steps: pre-decision usable `0` / pre-decision unusable `794`; post-step usable `0` / post-step unusable `794`.
- **REST vs HARVEST at target changed (pre-registered rule):** `False` — the numerical shift (at-target HARVEST share `0.0000` → `0.4987`, REST share `0.4994` → `0.0000`) is confined to seed `954002`; the rule is not met and the between-seed comparison is inconclusive (baseline seed `953002` had no at-target states, so usable-seed p/HARVEST comparison has insufficient data).
- **Discovery/usable-occupancy trade-off:** `False`
- **Reward-only classification (F):** `inconclusive_target_action_selection_change`
- **Overall hypothesis assessment:** **INCONCLUSIVE: numerical increase in target HARVEST did not meet a priori directional separation across independent seeds**
- **Structural limitation (must govern interpretation):** `PRIVILEGED` receives only target-relative displacement, Manhattan distance, absolute receiver position, a constant `1.0`, and zeros. It cannot distinguish usable vs unusable target states at the same receiver position. Any positive result cannot establish that the policy learned when to harvest. A separate observability/timing experiment is still required.
- **Gate C accounting:** This experiment changes the objective and is diagnostic only. It does **not** compare raw total reward to the original threshold `98.24`, constructs no matched modified-objective oracle, and is **not** a Gate C confirmation. **Stage 5 Gate C remains NOT PASSED.**

## 1. Research question, hypothesis, and scope

The preceding forensic investigation (`results/stage5_pilot_v2/target_state_action_investigation/`) found that the historical `PRIVILEGED` deterministic evaluation selected zero `HARVEST` actions across 24 held-out episodes / 19,200 steps, received 617.117 of 816.514 objective reward from recovery (75.58%), and could not observe target usability. This experiment isolates only the recovery-reward incentive: Condition A reproduces the original `PRIVILEGED` baseline, while Condition B is identical except `reward_recovery=0.0`. It does not modify the observation, architecture, preprocessing, training schedule, hyperparameters, or evaluation rule.

Pre-registered hypothesis: removing recovery reward will increase target `HARVEST` selection / target-state `HARVEST` action probability; if harvesting increases only in unusable-target intervals, that is an incentive effect rather than successful exploitation. Pre-registration was written before training and evaluation: `pre_registration.json` (SHA-256 `d46470550f3b12e67b2479a06d699e73c9370840e3398435c2a2480e01fae48f`).

Explicitly out of scope: Stage 5 mega-run, Minecraft, source edits, observation changes to expose usability/A/M/time/history, Git commits/pushes/resets, historical evidence regeneration.

## 2. Exact intervention, implementation inspection, and configuration diff

The production reward path in `multi_agent/ma_env.py` (`MATwoAgentEnv.step`, lines 277–281) and `scripts/phase8_stage3_env.py` (lines 178–182) computes:

```text
r_survival = self.reward_survival                                    # 0.01
r_harvest = self.reward_resource * yield if action == HARVEST else 0 # 1.0 * yield
r_degradation = self.reward_degradation * max(0, post_D - pre_D)    # -0.5 * ...
eligible = (post_A < 0.01 and post_M > 0.1)
r_recovery = self.reward_recovery * post_M if eligible else 0.0     # default 0.3
r_total = r_survival + r_harvest + r_degradation + r_recovery
```

`FaithfulMARLEnv.__init__` stores `self.reward_recovery = reward_recovery` (default `0.3`); the v2 wrapper (`stage5_pilot_v2/env_v2.py`) does not alter or restrict recovery, and adds target-only harvest credit plus potential shaping `0.10*(pre_dist - post_dist)` under `reward_mode="target_harvest_shaped"`. `make_ma_env` does not expose a `reward_recovery` keyword, so the intervention sets the per-episode env instance attribute `env.reward_recovery = 0.0` immediately after `PilotEpisode` construction/`restore_env` and before step 1 through a subclass (`NoRecoveryPilotEpisode`). No source file was modified.

Preflight evidence (`preflight/recovery_override_isolation_check.json`):

- Episode/protocol: `validation C1v`, distance 6, `reward_mode=target_harvest_shaped`, `PRIVILEGED`; 220 steps with identical fixed move-to-target-then-REST actions fed to both envs.
- Initial `env.reward_recovery`: baseline `0.3`, intervention `0.0`.
- Eligible recovery steps in trace: `136`; baseline recovery sum `34.7442`, intervention recovery sum `0.0000`.
- Identical observations `True`; max state diff `0.0`; max resource diff `0.0`; max non-recovery record diff `0.0`; max shaping diff `0.0`; max harvest-credit diff `0.0`; baseline recovery identity max error `0.0`.

**Exact configuration diff between arms (only this field differs):**

| Setting | PRIVILEGED_BASELINE (A) | PRIVILEGED_NO_RECOVERY (B) |
|---|---|---|
| `env.reward_recovery` | `0.3` (stock default) | `0.0` (instance override after restore) |
| Condition/channel | `PRIVILEGED` / `privileged` | identical |
| Observation dim / H / preprocessing | 32 / 1 / `identity` | identical |
| Reward mode / shaping coeff | `target_harvest_shaped` / 0.10 | identical |
| Other reward terms | survival 0.01; resource 1.0; degradation -0.5; harvest_yield 0.1 | identical |
| Substrate equations/parameters | production accelerated backend defaults | identical |
| Action mapping | `[HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]` = 0..5 | identical |
| PPO architecture/config | hidden 64, lr 3e-4, gamma 0.99, lam 0.95, clip 0.2, entropy 0.01, value 0.5, grad_clip 0.5, 4 epochs, mini-batch 128, GAE | identical |
| Training budget | 24 episodes × 800 steps per seed, 3 seeds | identical |
| Evaluation | 8 held-out validation configs C1v..C8v, d=6, 800 steps, deterministic argmax | identical |

The source inspection also confirmed no other use of `reward_recovery` in the inspected production/wrapper files; the source locations found are listed in `experiment_configurations.json` and `preflight/recovery_override_isolation_check.json`. Baseline configuration matches the original Stage 5 PRIVILEGED configuration (`channel=privileged`, `preprocessing=identity`, H=1, reward_mode `target_harvest_shaped`, PPO config unchanged); the intervention differs only in `reward_recovery`.

## 3. Experimental design, seeds, budgets, architecture, evaluation protocol, and decision rules

### 3.1 Arms and independent training seeds

| Arm | Role | Training seeds (independent replicates) | `env.reward_recovery` |
|---|---|---|---:|
| `PRIVILEGED_BASELINE` | Condition A, original recovery reward | `953001, 953002, 953003` | 0.3 |
| `PRIVILEGED_NO_RECOVERY` | Condition B, recovery reward removed | `954001, 954002, 954003` | 0.0 |

Seed roles: fresh independent training seeds; no seed is reused from historical `final_pilot3` PRIVILEGED seeds `952001–952003`; arms share no training seeds; evaluation uses held-out reflection configs `C1v..C8v` at distance 6, 800 steps, deterministic argmax (`np.random.RandomState(0)` per episode, `PilotReceiverPolicy.load_checkpoint(..., seed=training_seed)` then checkpoint weights; no stochastic action sampling). Training and evaluation seeds/configs are disjoint; no stochastic evaluation was run. Details and disjointness checks are in `seed_and_run_registry.json`.

### 3.2 Budgets and architecture/preprocessing

- **Training:** 24 episodes per training seed, 800 receiver steps per episode, 3 independent seeds per arm = 6 training runs, 19,200 env steps per seed. Same `train_v2.schedule_for_seed` config schedule over `C1..C8` with registered distance cycle `[6, 3, 6]`. No warm start.
- **Evaluation:** all 6 checkpoints evaluated on 8 validation configs `C1v..C8v` at distance 6 for 800 deterministic steps = 48 evaluation episodes (24 per arm), 38,400 evaluated steps total.
- **Architecture:** `PilotReceiverPolicy`: `PPODiscreteActor` (Linear 32→64, ReLU, Linear 64→64, ReLU, Linear 64→6 logits; Xavier-uniform init) and `PPOCritic` (Linear 32→64, ReLU, Linear 64→64, ReLU, Linear 64→1; `normalize=False`), separate Adam optimizers lr `3e-4`. Preprocessing for PRIVILEGED is identity; observation dim 32, H=1. Training runner is unchanged `stage5_pilot_v2.train_v2.train_run`; intervention swaps only `PilotEpisode` for the subclass setting `env.reward_recovery=0.0`.
- **Evaluation protocol:** `PilotReceiverPolicy.load_checkpoint` for each trained checkpoint; `PilotEpisode`/`NoRecoveryPilotEpisode` on saved validation snapshots, `reward_mode=target_harvest_shaped`; deterministic `policy.act(obs_raw, deterministic=True)` argmax; comprehensive raw per-step arrays saved. No stochastic evaluation is included.

### 3.3 Primary and secondary endpoints and pre-registered rules

- **Primary endpoints (measured independently, never substituted by total reward):** P1 episodes/proportion with at least one `HARVEST` action at target; P2 number of target `HARVEST` actions (per seed total and per episode); P3 total target `HARVEST` reward credited; P4 target-state `HARVEST` action probability (softmax probability at pre-decision receiver-at-target states, split by pre-decision and post-step target usability); P5 whether target `HARVEST` occurs during usable-target intervals (pre-decision usable primary; post-step usable also reported).
- **Secondary endpoints:** target occupancy frequency/duration; target discovery frequency/timing; target usability duration and usable-target occupancy duration; target activation `A` and memory `M` before/after target actions and initial/final/extremes; action distribution (REST, HARVEST, movement) at target and action probabilities; reward components recovery, survival, shaping, degradation, harvest credit, objective; minimum and final target distance; per-seed and per-episode results.
- **Distinct predicates:** target occupancy (`post_pos_r == target`), target usability (`post_A < 0.01 and post_M > 0.1` at target cell), target discovery (`post_pos_r == target` and target usable), target `HARVEST` action (`action == HARVEST` with receiver at target), and credited `HARVEST` reward are kept distinct; none is inferred from another.
- **Inference and decision rules (pre-registered):** unit of inference is the independent training seed (n=3 per arm); seed-level summaries are compared by arm mean difference, Welch 95% CI, Hedges g/standardized effects (where pooled SD > 0), exact two-sided permutation p over all 20 assignments (minimum p=0.10 for n=3 vs 3), and an a-priori small-pilot directional rule: **increase supported directionally** iff intervention seed mean > baseline seed mean AND at least 2 of 3 intervention seeds exceed the maximum of the 3 baseline seeds; **unsupported** if intervention mean ≤ baseline mean; otherwise **inconclusive**. Analogous decrease rule used for discovery/occupancy trade-off. Pooled episode counts are descriptive only, never independent replication. Complete decision rules and exact endpoint definitions are in `pre_registration.json`.

## 4. Results: primary endpoints

### 4.1 Per-seed primary endpoint results

| Arm | Seed | Episodes with target HARVEST (/8) | Target HARVEST actions (total; per episode mean) | Target HARVEST reward credited | Mean p(HARVEST) at target (all pre) | Mean p(HARVEST) usable pre / unusable pre | Target HARVEST steps pre-usable / post-usable / pre-unusable / post-unusable |
|---|---:|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 953001 | 0/8 | 0; 0.0000 | 0.0000 | 0.1690 | 0.1690 / 0.1688 | 0 / 0 / 0 / 0 |
| A: PRIVILEGED_BASELINE | 953002 | 0/8 | 0; 0.0000 | 0.0000 | null | null / null | 0 / 0 / 0 / 0 |
| A: PRIVILEGED_BASELINE | 953003 | 0/8 | 0; 0.0000 | 0.0000 | 0.1024 | 0.1024 / 0.1026 | 0 / 0 / 0 / 0 |
| B: PRIVILEGED_NO_RECOVERY | 954001 | 0/8 | 0; 0.0000 | 0.0000 | null | null / null | 0 / 0 / 0 / 0 |
| B: PRIVILEGED_NO_RECOVERY | 954002 | 1/8 | 794; 99.2500 | 77.4316 | 0.2201 | null / 0.2201 | 0 / 0 / 794 / 794 |
| B: PRIVILEGED_NO_RECOVERY | 954003 | 0/8 | 0; 0.0000 | 0.0000 | 0.1760 | null / 0.1760 | 0 / 0 / 0 / 0 |

### 4.2 Independent-seed comparisons for primary endpoints

| Metric | Baseline seeds | Baseline mean ± SD | Intervention seeds | Intervention mean ± SD | Diff (B−A) | Welch 95% CI | Hedges g | Exact perm p | A-priori rule |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `target_harvest_episode_proportion` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 0.1250, 0.0000] | 0.0417 ± 0.0722 | 0.0417 | [-0.1376, 0.2209] | 0.6532 | 1.000 | increase_inconclusive |
| `target_harvest_episodes_count` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 1.0000, 0.0000] | 0.3333 ± 0.5774 | 0.3333 | [-1.1009, 1.7676] | 0.6532 | 1.000 | increase_inconclusive |
| `target_harvest_actions_per_episode_mean` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 99.2500, 0.0000] | 33.0833 ± 57.3020 | 33.0833 | [-109.2628, 175.4294] | 0.6532 | 1.000 | increase_inconclusive |
| `target_harvest_actions_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 794.0000, 0.0000] | 264.6667 ± 458.4161 | 264.6667 | [-874.1021, 1403.4354] | 0.6532 | 1.000 | increase_inconclusive |
| `target_harvest_reward_credited_per_episode_mean` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 9.6790, 0.0000] | 3.2263 ± 5.5881 | 3.2263 | [-10.6554, 17.1080] | 0.6532 | 1.000 | increase_inconclusive |
| `target_harvest_reward_credited_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 77.4316, 0.0000] | 25.8105 ± 44.7052 | 25.8105 | [-85.2433, 136.8644] | 0.6532 | 1.000 | increase_inconclusive |
| `mean_harvest_prob_at_target_all_pre` | [0.1690, null, 0.1024] | 0.1357 ± 0.0471 | [null, 0.2201, 0.1760] | 0.1980 ± 0.0312 | 0.0624 | [-0.1370, 0.2618] | 0.8927 | 0.333 | insufficient_data |
| `mean_harvest_prob_at_target_usable_pre` | [0.1690, null, 0.1024] | 0.1357 ± 0.0471 | [null, null, null] | null ± null | null | null | null | null | insufficient_data |
| `mean_harvest_prob_at_target_unusable_pre` | [0.1688, null, 0.1026] | 0.1357 ± 0.0468 | [null, 0.2201, 0.1760] | 0.1980 ± 0.0312 | 0.0624 | [-0.1355, 0.2603] | 0.8960 | 0.333 | insufficient_data |
| `mean_harvest_prob_at_target_usable_post` | [0.1680, null, 0.1024] | 0.1352 ± 0.0464 | [null, null, null] | null ± null | null | null | null | null | insufficient_data |
| `mean_harvest_prob_at_target_unusable_post` | [0.1679, null, 0.1026] | 0.1352 ± 0.0462 | [null, 0.2201, 0.1696] | 0.1949 ± 0.0357 | 0.0596 | [-0.1291, 0.2484] | 0.8255 | 0.333 | insufficient_data |
| `has_target_harvest_pre_usable_episodes` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | 0.0000 | [0.0000, 0.0000] | 0.0000 | 1.000 | increase_not_supported |
| `has_target_harvest_post_usable_episodes` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | 0.0000 | [0.0000, 0.0000] | 0.0000 | 1.000 | increase_not_supported |
| `target_harvest_steps_pre_usable_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | 0.0000 | [0.0000, 0.0000] | 0.0000 | 1.000 | increase_not_supported |
| `target_harvest_steps_post_usable_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | 0.0000 | [0.0000, 0.0000] | 0.0000 | 1.000 | increase_not_supported |
| `target_harvest_steps_pre_unusable_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 794.0000, 0.0000] | 264.6667 ± 458.4161 | 264.6667 | [-874.1021, 1403.4354] | 0.6532 | 1.000 | increase_inconclusive |
| `target_harvest_steps_post_unusable_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 794.0000, 0.0000] | 264.6667 ± 458.4161 | 264.6667 | [-874.1021, 1403.4354] | 0.6532 | 1.000 | increase_inconclusive |
| `at_target_harvest_share_pre_states` | [0.0000, null, 0.0000] | 0.0000 ± 0.0000 | [null, 0.9975, 0.0000] | 0.4987 ± 0.7053 | 0.4987 | [-5.8384, 6.8359] | 0.5714 | 1.000 | insufficient_data |
| `at_target_rest_share_pre_states` | [0.0000, null, 0.9987] | 0.4994 ± 0.7062 | [null, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -0.4994 | [-6.8445, 5.8457] | -0.5714 | 1.000 | insufficient_data |

Notes: seed-level values are totals over 8 evaluation episodes per seed for count/total metrics and per-episode means or proportions as named; negative/positive differences are intervention minus baseline. `null` probability means no target-state observations existed in that group. Exact permutation p has minimum attainable value 0.10 for 3 vs 3 independent seeds and is reported only as a small-pilot uncertainty check, not as confirmatory evidence.

## 5. Results: secondary endpoints

### 5.1 Target occupancy, discovery, usability, usable-target occupancy, distance, and moves

| Metric | Baseline seeds | Baseline mean ± SD | Intervention seeds | Intervention mean ± SD | Diff (B−A) | Welch 95% CI | Hedges g | Exact perm p | A-priori rule |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `target_occupancy_post_duration_mean` | [99.8750, 0.0000, 99.5000] | 66.4583 ± 57.5549 | [0.0000, 99.6250, 0.2500] | 33.2917 ± 57.4465 | -33.1667 | [-163.5186, 97.1852] | -0.4614 | 0.800 | increase_not_supported |
| `target_occupancy_post_frequency_mean` | [0.1248, 0.0000, 0.1244] | 0.0831 ± 0.0719 | [0.0000, 0.1245, 0.0003] | 0.0416 ± 0.0718 | -0.0415 | [-0.2044, 0.1215] | -0.4614 | 0.800 | increase_not_supported |
| `target_occupancy_post_steps_total` | [799.0000, 0.0000, 796.0000] | 531.6667 ± 460.4393 | [0.0000, 797.0000, 2.0000] | 266.3333 ± 459.5719 | -265.3333 | [-1308.1486, 777.4819] | -0.4614 | 0.800 | increase_not_supported |
| `target_occupancy_episode_proportion` | [0.6250, 0.0000, 0.2500] | 0.2917 ± 0.3146 | [0.0000, 0.3750, 0.2500] | 0.2083 ± 0.1909 | -0.0833 | [-0.7262, 0.5596] | -0.2562 | 1.000 | increase_not_supported |
| `first_target_occupancy_step_mean_over_occupying_episodes` | [6.0000, null, 6.0000] | 6.0000 ± 0.0000 | [null, 6.0000, 6.0000] | 6.0000 ± 0.0000 | 0.0000 | [0.0000, 0.0000] | 0.0000 | 1.000 | insufficient_data |
| `discovery_rate` | [0.2500, 0.0000, 0.1250] | 0.1250 ± 0.1250 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -0.1250 | [-0.4355, 0.1855] | -1.1314 | 0.400 | increase_not_supported |
| `discovered_episodes_count` | [2.0000, 0.0000, 1.0000] | 1.0000 ± 1.0000 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -1.0000 | [-3.4841, 1.4841] | -1.1314 | 0.400 | increase_not_supported |
| `first_discovery_step_mean_over_discovered_episodes` | [86.0000, null, 85.0000] | 85.5000 ± 0.7071 | [null, null, null] | null ± null | null | null | null | null | insufficient_data |
| `first_discovery_step_median_over_discovered_episodes` | [86.0000, null, 85.0000] | 85.5000 ± 0.7071 | [null, null, null] | null ± null | null | null | null | null | insufficient_data |
| `target_usable_post_duration_mean` | [716.0000, 715.1250, 716.0000] | 715.7083 ± 0.5052 | [536.7500, 361.5000, 628.5000] | 508.9167 ± 135.6587 | -206.7917 | [-543.7798, 130.1965] | -1.7246 | 0.100 | increase_not_supported |
| `target_usable_post_steps_total` | [5728.0000, 5721.0000, 5728.0000] | 5725.6667 ± 4.0415 | [4294.0000, 2892.0000, 5028.0000] | 4071.3333 ± 1085.2692 | -1654.3333 | [-4350.2386, 1041.5720] | -1.7246 | 0.100 | increase_not_supported |
| `usable_target_occupancy_post_duration_mean` | [89.5000, 0.0000, 89.5000] | 59.6667 ± 51.6728 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -59.6667 | [-188.0291, 68.6958] | -1.3064 | 0.400 | increase_not_supported |
| `usable_target_occupancy_post_frequency_mean` | [0.1119, 0.0000, 0.1119] | 0.0746 ± 0.0646 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -0.0746 | [-0.2350, 0.0859] | -1.3064 | 0.400 | increase_not_supported |
| `usable_target_occupancy_post_steps_total` | [716.0000, 0.0000, 716.0000] | 477.3333 ± 413.3828 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -477.3333 | [-1504.2331, 549.5665] | -1.3064 | 0.400 | increase_not_supported |
| `usable_target_occupancy_episode_proportion` | [0.2500, 0.0000, 0.1250] | 0.1250 ± 0.1250 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -0.1250 | [-0.4355, 0.1855] | -1.1314 | 0.400 | increase_not_supported |
| `usable_target_occupancy_pre_steps_total` | [714.0000, 0.0000, 715.0000] | 476.3333 ± 412.5171 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -476.3333 | [-1501.0825, 548.4159] | -1.3064 | 0.400 | increase_not_supported |
| `usable_target_occupancy_pre_duration_mean` | [89.2500, 0.0000, 89.3750] | 59.5417 ± 51.5646 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | -59.5417 | [-187.6353, 68.5520] | -1.3064 | 0.400 | increase_not_supported |
| `first_usable_post_step_mean` | [85.0000, 85.8750, 85.0000] | 85.2917 ± 0.5052 | [85.3333, 96.0000, 93.3750] | 91.5694 ± 5.5578 | 6.2778 | [-7.3718, 19.9274] | 1.2727 | 0.200 | increase_supported_directional |
| `min_target_distance_mean` | [0.8750, 5.5000, 3.1250] | 3.1667 ± 2.3128 | [3.7500, 1.7500, 2.8750] | 2.7917 ± 1.0026 | -0.3750 | [-5.2813, 4.5313] | -0.1683 | 0.900 | increase_not_supported |
| `final_target_distance_mean` | [2.2500, 5.5000, 3.5000] | 3.7500 ± 1.6394 | [3.7500, 3.0000, 3.6250] | 3.4583 ± 0.4018 | -0.2917 | [-4.0830, 3.4996] | -0.1955 | 0.900 | increase_not_supported |
| `moves_attempted_total` | [6400.0000, 4.0000, 2418.0000] | 2940.6667 ± 3229.8745 | [18.0000, 846.0000, 35.0000] | 299.6667 ± 473.2149 | -2641.0000 | [-1.044e+04, 5156.6134] | -0.9153 | 0.400 | increase_not_supported |
| `moves_effective_total` | [6400.0000, 4.0000, 2418.0000] | 2940.6667 ± 3229.8745 | [18.0000, 846.0000, 35.0000] | 299.6667 ± 473.2149 | -2641.0000 | [-1.044e+04, 5156.6134] | -0.9153 | 0.400 | increase_not_supported |
| `moves_toward_total` | [3215.0000, 4.0000, 1219.0000] | 1479.3333 ± 1621.2527 | [18.0000, 435.0000, 27.0000] | 160.0000 ± 238.1995 | -1319.3333 | [-5232.7982, 2594.1315] | -0.9109 | 0.400 | increase_not_supported |
| `moves_away_total` | [3185.0000, 0.0000, 1199.0000] | 1461.3333 ± 1608.6237 | [0.0000, 411.0000, 8.0000] | 139.6667 ± 235.0156 | -1321.6667 | [-5205.8188, 2562.4855] | -0.9198 | 0.400 | increase_not_supported |
| `moves_lateral_total` | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | [0.0000, 0.0000, 0.0000] | 0.0000 ± 0.0000 | 0.0000 | [0.0000, 0.0000] | 0.0000 | 1.000 | increase_not_supported |

### 5.2 Per-seed secondary outcomes

| Arm | Seed | Target occupancy mean steps/freq | Discovery rate | Target usable mean steps | Usable-target occupancy mean steps/freq | Final target A / M | Min / final target distance |
|---|---:|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 953001 | 99.9 / 0.1248 | 0.2500 (2/8) | 716.0 | 89.5 / 0.1119 | 1.873e-08 / 0.5183 | 0.8750 / 2.2500 |
| A: PRIVILEGED_BASELINE | 953002 | 0.0 / 0.0000 | 0.0000 (0/8) | 715.1 | 0.0 / 0.0000 | 0.0013 / 0.5194 | 5.5000 / 5.5000 |
| A: PRIVILEGED_BASELINE | 953003 | 99.5 / 0.1244 | 0.1250 (1/8) | 716.0 | 89.5 / 0.1119 | 1.873e-08 / 0.5183 | 3.1250 / 3.5000 |
| B: PRIVILEGED_NO_RECOVERY | 954001 | 0.0 / 0.0000 | 0.0000 (0/8) | 536.8 | 0.0 / 0.0000 | 0.0178 / 0.5649 | 3.7500 / 3.7500 |
| B: PRIVILEGED_NO_RECOVERY | 954002 | 99.6 / 0.1245 | 0.0000 (0/8) | 361.5 | 0.0 / 0.0000 | 0.0762 / 0.7485 | 1.7500 / 3.0000 |
| B: PRIVILEGED_NO_RECOVERY | 954003 | 0.2 / 0.0003 | 0.0000 (0/8) | 628.5 | 0.0 / 0.0000 | 0.0053 / 0.5241 | 2.8750 / 3.6250 |

### 5.3 Target A/M dynamics and target action distributions

Target A/M initial/final and pre/post trajectory summaries (seed-level comparisons):

| Metric | Baseline seeds | Baseline mean ± SD | Intervention seeds | Intervention mean ± SD | Diff (B−A) | Welch 95% CI | Hedges g | Exact perm p | A-priori rule |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `target_A_final_mean` | [1.873e-08, 0.0013, 1.873e-08] | 0.0004 ± 0.0007 | [0.0178, 0.0762, 0.0053] | 0.0331 ± 0.0378 | 0.0327 | [-0.0613, 0.1266] | 0.9769 | 0.100 | increase_supported_directional |
| `target_M_final_mean` | [0.5183, 0.5194, 0.5183] | 0.5187 ± 0.0006 | [0.5649, 0.7485, 0.5241] | 0.6125 ± 0.1195 | 0.0938 | [-0.2030, 0.3907] | 0.8881 | 0.100 | increase_supported_directional |
| `target_A_pre_mean_all_steps` | [0.0082, 0.0091, 0.0082] | 0.0085 ± 0.0005 | [0.0224, 0.0764, 0.0119] | 0.0369 ± 0.0346 | 0.0285 | [-0.0575, 0.1144] | 0.9303 | 0.100 | increase_supported_directional |
| `target_A_post_mean_all_steps` | [0.0077, 0.0086, 0.0077] | 0.0080 ± 0.0005 | [0.0220, 0.0760, 0.0115] | 0.0365 ± 0.0347 | 0.0285 | [-0.0576, 0.1146] | 0.9304 | 0.100 | increase_supported_directional |
| `target_M_pre_mean_all_steps` | [0.7145, 0.7150, 0.7145] | 0.7147 ± 0.0003 | [0.7356, 0.8420, 0.7169] | 0.7649 ± 0.0675 | 0.0502 | [-0.1175, 0.2179] | 0.8413 | 0.100 | increase_supported_directional |
| `target_M_post_mean_all_steps` | [0.7140, 0.7145, 0.7140] | 0.7142 ± 0.0003 | [0.7352, 0.8418, 0.7164] | 0.7645 ± 0.0676 | 0.0503 | [-0.1177, 0.2184] | 0.8414 | 0.100 | increase_supported_directional |
| `target_A_post_min_over_episodes` | [1.873e-08, 0.0002, 1.873e-08] | 6.337e-05 ± 0.0001 | [1.873e-08, 1.873e-08, 1.873e-08] | 1.873e-08 ± 7.496e-13 | -6.335e-05 | [-0.0003, 0.0002] | -0.6532 | 1.000 | increase_not_supported |
| `target_A_post_max_over_episodes` | [0.3481, 0.3481, 0.3481] | 0.3481 ± 0.0000 | [0.3481, 0.4447, 0.3481] | 0.3803 ± 0.0558 | 0.0322 | [-0.1064, 0.1708] | 0.6532 | 1.000 | increase_inconclusive |
| `target_M_post_min_over_episodes` | [0.5183, 0.5184, 0.5183] | 0.5183 ± 8.758e-05 | [0.5183, 0.5183, 0.5183] | 0.5183 ± 1.149e-12 | -5.056e-05 | [-0.0003, 0.0002] | -0.6532 | 1.000 | increase_not_supported |
| `target_M_post_max_over_episodes` | [0.9307, 0.9307, 0.9307] | 0.9307 ± 2.610e-11 | [0.9307, 1.9574, 0.9307] | 1.2729 ± 0.5928 | 0.3423 | [-1.1303, 1.8148] | 0.6532 | 0.600 | increase_inconclusive |
| `target_resource_final_mean` | [82.1189, 82.1049, 82.1189] | 82.1142 ± 0.0081 | [81.9037, 71.6079, 82.0580] | 78.5232 ± 5.9893 | -3.5910 | [-18.4693, 11.2872] | -0.6783 | 0.100 | increase_not_supported |

**At-target decision action distribution (pre-decision receiver at target; sum over 8 episodes × 3 seeds):**

| Arm | At-target decisions | HARVEST count (share) | REST count (share) | MOVE_N | MOVE_S | MOVE_E | MOVE_W | Mean p(HARVEST) all / usable / unusable pre |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 1592 | 0 (0.0000) | 794 (0.4987) | 0 | 1 | 797 | 0 | 0.1357 / 0.1357 / 0.1357 |
| B: PRIVILEGED_NO_RECOVERY | 798 | 794 (0.9950) | 0 (0.0000) | 0 | 0 | 2 | 2 | 0.1980 / null / 0.1980 |

**At-target action split by pre-decision target usability:**

| Arm | Usable pre target decisions | HARVEST count (share) | REST count (share) | Moves count (share) | Unusable pre target decisions | HARVEST count (share) | REST count (share) | Moves count (share) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 1429 | 0 (0.0000) | 715 (0.5003) | 714 (0.4997) | 163 | 0 (0.0000) | 79 (0.4847) | 84 (0.5153) |
| B: PRIVILEGED_NO_RECOVERY | 0 | 0 (null) | 0 (null) | 0 (null) | 798 | 794 (0.9950) | 0 (0.0000) | 4 (0.0050) |

**Target A/M before and after target actions (aggregated over seeds):**

| Arm | Action at target | n decisions | Mean A pre → post | Mean M pre → post | Mean ΔA / ΔM |
|---|---|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | REST | 794 | 0.0059 → 0.0056 | 0.7130 → 0.7124 | -0.0003 / -0.0005 |
| A: PRIVILEGED_BASELINE | MOVE_S | 1 | 0.2261 → 0.2094 | 0.9251 → 0.9262 | -0.0167 / 0.0011 |
| A: PRIVILEGED_BASELINE | MOVE_E | 797 | 0.0069 → 0.0065 | 0.7140 → 0.7135 | -0.0004 / -0.0005 |
| B: PRIVILEGED_NO_RECOVERY | HARVEST | 794 | 0.4249 → 0.4252 | 1.5589 → 1.5602 | 0.0003 / 0.0013 |
| B: PRIVILEGED_NO_RECOVERY | MOVE_E | 2 | 0.2261 → 0.2094 | 0.9251 → 0.9262 | -0.0167 / 0.0011 |
| B: PRIVILEGED_NO_RECOVERY | MOVE_W | 2 | 0.2261 → 0.2094 | 0.9251 → 0.9262 | -0.0167 / 0.0011 |

Action probabilities at target for all six actions are in `action_selection_analysis.json` (`per_seed_probabilities` and `comparisons`); per-step A/M/action/probability records are in the raw NPZ files and per-episode JSONL.

### 5.4 Reward components and per-seed reward totals

Reward components are reported separately. The intervention changes the objective by removing recovery reward; raw total reward is not compared against the original oracle threshold or treated as a performance pass criterion.

| Arm | Objective | Original (pre-wrapper) | Recovery | Survival | Degradation | Shaping | Harvest credited | Target harvest credited |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 594.4448 | 1228.6449 | 397.0831 | 192.0000 | -0.0383 | 5.4000 | 0.0000 | 0.0000 |
| B: PRIVILEGED_NO_RECOVERY | 275.4724 | 1621.3724 | 0.0000 | 192.0000 | -0.0593 | 6.1000 | 77.4316 | 77.4316 |

Component shares of arm objective totals are in `reward_component_analysis.json` (baseline recovery share 66.80%); these are descriptive and the objectives differ by construction.

| Arm | Seed | Objective | Original | Recovery | Survival | Shaping | Degradation | Harvest credited |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 953001 | 258.2855 | 255.2855 | 191.2868 | 64.0000 | 3.0000 | -0.0013 | 0.0000 |
| A: PRIVILEGED_BASELINE | 953002 | 64.3639 | 703.5639 | 0.0000 | 64.0000 | 0.4000 | -0.0361 | 0.0000 |
| A: PRIVILEGED_BASELINE | 953003 | 271.7954 | 269.7954 | 205.7963 | 64.0000 | 2.0000 | -0.0009 | 0.0000 |
| B: PRIVILEGED_NO_RECOVERY | 954001 | 65.7827 | 462.6827 | 0.0000 | 64.0000 | 1.8000 | -0.0173 | 0.0000 |
| B: PRIVILEGED_NO_RECOVERY | 954002 | 143.8121 | 617.4121 | 0.0000 | 64.0000 | 2.4000 | -0.0195 | 77.4316 |
| B: PRIVILEGED_NO_RECOVERY | 954003 | 65.8775 | 541.2775 | 0.0000 | 64.0000 | 1.9000 | -0.0225 | 0.0000 |

At-target immediate reward breakdown by action and pre-usability is in `reward_component_analysis.json` → `at_target_action_reward_breakdown`. Raw identity checks: max per-step objective identity error `2.980e-08`; original identity error `2.980e-08`; recovery identity error `1.483e-08`; intervention nonzero recovery steps `0`; baseline nonzero recovery steps `3933`.

### 5.5 Training summaries (context; not evaluation endpoints)

| Arm | Seed | Training episodes | Mean episode training objective | Mean episode recovery | Mean episode harvest credited | Episodes recovery min / max |
|---|---:|---:|---:|---:|---:|---:|
| A: PRIVILEGED_BASELINE | 953001 | 24/24 | 8.9349 | 1.2915 | 0.1833 | 0.0000 / 4.5674 |
| A: PRIVILEGED_BASELINE | 953002 | 24/24 | 8.0411 | 0.5445 | 0.1000 | 0.0000 / 2.8071 |
| A: PRIVILEGED_BASELINE | 953003 | 24/24 | 8.7936 | 1.3406 | 0.0833 | 0.0000 / 6.5032 |
| B: PRIVILEGED_NO_RECOVERY | 954001 | 24/24 | 7.4602 | 0.0000 | 0.0792 | 0.0000 / 0.0000 |
| B: PRIVILEGED_NO_RECOVERY | 954002 | 24/24 | 7.4774 | 0.0000 | 0.1208 | 0.0000 / 0.0000 |
| B: PRIVILEGED_NO_RECOVERY | 954003 | 24/24 | 7.6272 | 0.0000 | 0.0875 | 0.0000 / 0.0000 |

## 6. Hypothesis evaluation and A–F determinations

**A. Increases target HARVEST selection:** Rule `increase_inconclusive` on P2 target HARVEST actions per episode (P1 episode proportion rule `increase_inconclusive`; P4 target-state `p(HARVEST)` rule `insufficient_data`). Baseline target HARVEST actions/episode mean `0.0000` (SD `0.0000`), intervention `33.0833` (SD `57.3020`), difference `33.0833`, Welch 95% CI `[-109.2628, 175.4294]`.

**B. Increases HARVEST specifically during usable-target intervals:** `incentive_effect_only_harvesting_during_unusable_intervals (overall A rule: increase_inconclusive)`. Intervention target HARVEST steps: pre-decision usable `0`, pre-decision unusable `794`, post-step usable `0`, post-step unusable `794`. If target HARVEST increases only in unusable periods it is classified as an incentive effect, not successful exploitation; if it occurs in usable intervals it is reported as directional incentive evidence but still cannot establish timing learning because the observation hides usability.
Descriptive observation on timing: every one of the `794` intervention target `HARVEST` actions occurred while the target was unusable both before and after the step (pre-usable `0`, post-usable `0`), in seed `954002` episode `C6v` where the target was unusable for all `800` steps. No target `HARVEST` occurred during any usable-target interval in either arm. Notably, baseline seed `953003` episode `C1v` spent `795` post-steps at the target (`716` usable post-steps) and selected `REST` on `794` at-target decisions with `0` `HARVEST`, despite mean `p(HARVEST)` near `0.102`; this is a descriptive between-seed/configuration contrast, not a controlled timing estimate. Under the pre-registered rule, harvest occurring only during unusable intervals is an incentive effect rather than successful exploitation, and the overall A increase is in any case inconclusive under the independent-seed rule.

**C. Changes REST-versus-HARVEST selection at target:** `C_changed=False` under the pre-registered rule (which requires the A increase rule or a supported seed-level share/probability rule). Numerically: at-target HARVEST share baseline/intervention `0.0000` / `0.4987`; REST share `0.4994` / `0.0000`; mean p(HARVEST) baseline/intervention `0.1357` / `0.1980`; mean p(REST) at target baseline/intervention `0.1703` / `0.1362`. The pooled at-target action shift is real but arises solely in seed `954002`: baseline seed `953003` occupied a usable target for 795 steps and chose REST on 794 steps with 0 HARVEST; seed `954002` occupied an unusable target for 795 steps and chose HARVEST on 794 steps. Under the independent-seed rule this is not a supported change; it is a single-seed/configuration contrast, not evidence of usability-conditioned selection.

**D. Changes discovery or usable-target occupancy:** discovery rate difference `-0.1250` (rule `decrease_inconclusive`); usable-target occupancy mean steps difference `-59.6667`; target occupancy mean duration difference `-33.1667`. `D_any_supported_decrease=False`. **Trade-off flagged:** `False`. See `target_state_timing_analysis.json` for all timing/discovery/occupancy comparisons.

**E. Changes target A/M dynamics:** target final A difference `0.0327`, final M difference `0.0938`; post-step mean A difference `0.0285`, post-step mean M difference `0.0503`. At-target action-specific pre/post A/M are tabulated in §5.3 and in `target_state_timing_analysis.json`. These are descriptive dynamics only and do not isolate timing learning.

**F. Merely reduces total reward without changing target action selection:** `inconclusive_target_action_selection_change`. Intervention recovery reward is exactly zero every evaluation step and every training episode (`0` nonzero eval steps), while other components have identical formula/parameters. Thus the intended reward-component manipulation was exact, but target action selection changed in one intervention seed only; because the pre-registered seed-separation rule was not met, this is classified as an inconclusive target-action-selection change rather than a clean reward-only reduction. Because the objective itself was changed, objective totals are not a comparable performance metric and no oracle comparison is made.

**Overall:** **INCONCLUSIVE: numerical increase in target HARVEST did not meet a priori directional separation across independent seeds**

## 7. Structural limitation (prominent)

The `PRIVILEGED` observation is exactly a deterministic function of receiver position relative to target: dims 0–2 are `(target_x - x)/31`, `(target_y - y)/31`, and Manhattan distance/62; dims 3–4 are `x/31`, `y/31`; dim 5 is constant `1.0`; dims 6–31 are zero. `H=1`, preprocessing is identity. It contains **no** target usability, activation A, memory M, depth D, baseline B, structural resistance S, resource, elapsed time, history, recurrence, or past-action information. Therefore usable and unusable target states at the same receiver position produce identical observations to a feedforward policy; a deterministic policy cannot select different actions based on hidden target usability.

Empirical verification across all 48 evaluation episodes: episodes with at-target pre-decision states `12`/48; episodes containing both usable and unusable at-target pre states `3`; maximum absolute difference in at-target pre observations within any episode `0.0000`; maximum usable-vs-unusable at-target observation difference `0.0000`; maximum unique at-target observation vectors within an episode `1`; maximum unique selected actions at target within an episode `1`; episodes with >1 unique selected action at target `0`.

Consequences: (i) any positive result in this experiment cannot establish that the policy learned **when** to harvest or learned usable-target timing; (ii) if the policy selects HARVEST at the target, identical at-target observations imply the same deterministic action regardless of hidden usability at that observed position; therefore any harvesting observed in usable or unusable intervals cannot be attributed to usability-conditioned timing; (iii) a separate observability/timing experiment that supplies or tests usability/timing information remains required, regardless of this experiment’s result. The observation was intentionally **not** modified here to preserve the existing information structure.

## 8. Objective, oracle, and Gate C accounting

- This experiment changes the reward objective by removing the recovery term (`reward_recovery=0.0` vs `0.3`). Baseline and intervention objective totals are therefore not directly comparable as the same objective, and raw total reward is never used as a substitute for the primary behavioral endpoints.
- **No comparison to original Stage 5 Gate C threshold 98.24 was made**, and the original threshold was not reused as a pass criterion for the modified objective.
- No matched modified-objective oracle was constructed because this is a small diagnostic incentive-isolation experiment rather than an oracle-threshold confirmation; no oracle pass/fail claim is made. All reward components are reported separately (`reward_component_analysis.json`), with per-step raw identity verification.
- **Stage 5 Gate C remains NOT PASSED.** This diagnostic experiment is not a Gate C confirmation and does not change Gate C status.

## 9. Uncertainty, limitations, and what this experiment does/does not establish

**Limitations and uncertainty:**
- Small pilot: 3 independent training seeds per arm and 8 held-out episodes per seed; exact permutation p over 3 vs 3 has minimum attainable two-sided p=0.10; Welch CIs and effect sizes are wide/uncertain. Pooled episode counts are descriptive only.
- Deterministic evaluation only; no stochastic evaluation was included, so stochastic action-policy differences are not assessed.
- Only the `PRIVILEGED` condition was tested; the intervention does not test other observation conditions, and it changes the objective (so objective totals are not a common-scale performance metric).
- One recovery coefficient contrast (`0.3` vs `0.0`) and one fixed small training budget (24 episodes × 800 steps); no intermediate training checkpoints or per-step training traces were collected, so within-training learning dynamics are not resolved.
- Structural observation limitation: target usability/A/M/time/history are hidden; a feedforward deterministic policy cannot learn timing from this observation. Any observed increase may reflect reward-gradient changes in target action preference without usability/timing knowledge; positive results cannot establish successful timing-conditioned exploitation.
- Target-state observations are deterministic functions of position; harvesting during usable intervals is necessary but not sufficient to establish timing learning; if harvesting occurs during unusable intervals it is only an incentive effect.
- In this experiment the numerical target-HARVEST increase was driven by a single intervention seed and occurred only during unusable-target intervals. Under the pre-registered small-pilot rule the recovery-incentive hypothesis is not supported directionally (inconclusive), and no explanation beyond the observed reward change/seed divergence is claimed. If a future experiment observes no meaningful change, the recovery-reward hypothesis would be unsupported there as well; no speculative cause should be invented.

**What this experiment establishes:** whether, in this small controlled matched-budget pilot under the existing `PRIVILEGED` observation, removing only the recovery reward component changes learned deterministic target `HARVEST` action selection, target-state `HARVEST` probability, target action distributions, discovery/usable-target occupancy, target A/M trajectories, or merely removes recovery reward from the objective.

**What it does not establish:** that the policy learned when to harvest or acquired usability-conditioned timing (impossible from the unchanged observation); general performance of other Stage 5 conditions; Gate C passage or oracle-threshold satisfaction under the modified objective; long-horizon/mega-run behavior; or causality beyond the tested seed budget and diagnostic setup.

**Separate observability/timing experiment still required:** `True`. The recovery-incentive isolation and the observability/timing question are distinct; even if recovery removal changes target HARVEST, the current observation cannot establish when to harvest, and if it does not change behavior, an observability/timing intervention is still needed to test the remaining structural bottleneck.

## 10. Integrity and reproducibility summary

- **Git before/after:** branch `defect-correction-baseline`, HEAD `7042bcdf4c9e490ac86000a6863cc9737349d78e`, porcelain status line count `33`; unchanged after execution (verified in `integrity_manifest.json`); no commit/push/reset/branch change was made.
- **Protected historical evidence:** 555 protected file hashes recorded before execution and verified unchanged in `integrity_manifest.json` (all historical Stage 5 reports/manifests/config/raw evidence and source files untouched; no source changes).
- **Configuration integrity:** baseline uses original `PRIVILEGED` config and stock `reward_recovery=0.3`; intervention differs only in `env.reward_recovery=0.0` via no-source-edit subclass; preflight and training/eval records confirm all other settings identical. Baseline config matches original evidence and intervention recovery is exactly zero in every training episode and evaluation step.
- **Seed separation:** training seeds baseline `953001–953003`, intervention `954001–954003`; disjoint from historical `952001–952003` and from held-out evaluation configs/seed roles; all checks in `seed_and_run_registry.json`.
- **Post-training housekeeping (no retraining):** all six training checkpoints and raw training records were produced by the stock `train_run` path. The parallel training wrapper initially exited on an over-strict post-run assertion that every baseline episode must earn positive recovery; several baseline episodes never entered eligible cells (baseline per-seed positive-recovery episodes were 16–18 of 24), so after all jobs had completed and written checkpoints/records, the wrapper raised while writing arm links. No training was re-run; `runner/finalize_training_links.py` regenerated arm links and `runs/training_runner_summary.json` from the completed raw records, enforcing run-level positive baseline recovery and exact-zero intervention recovery. This housekeeping event does not alter any raw record or checkpoint.
- **Run completion and failures:** all 6 training runs complete (`True`), all 6 evaluation runs complete (`True`), expected 48 evaluation episodes; `failures: []` (none).
- **Raw metric reproduction:** all endpoint metrics reproduced from saved raw NPZ arrays where possible and cross-checked against evaluation records. Verification checks: all passed `True`; action argmax mismatches `0`; recomputed checkpoint action-probability max abs difference `5.960e-08`; objective/original/recovery per-step identity max errors `2.980e-08` / `2.980e-08` / `1.483e-08`; intervention nonzero recovery steps `0`.
- **Exclusions honored:** no Mega-run, no Minecraft, no Git commit/push/reset/branch change, no overwriting historical results/reports/manifests/raw records, no observation/architecture/preprocessing/PPO changes.

## 11. Required deliverables and supporting evidence

Required deliverables in this directory:

1. `RECOVERY_INCENTIVE_ISOLATION_REPORT.md` — this report
2. `experiment_configurations.json` — pre-registered config/diff/design + implementation verification
3. `seed_and_run_registry.json` — seeds, roles, disjointness, run registry, completion/failures
4. `per_episode_metrics.jsonl` — 48 per-episode endpoint records (from raw evaluation arrays)
5. `per_seed_summary.json` — seed-level metrics, arm summaries, independent-seed comparisons
6. `action_selection_analysis.json` — primary action endpoints, distributions, probabilities, structural observation invariance
7. `reward_component_analysis.json` — component totals, shares, raw identity checks, at-target reward breakdown
8. `target_state_timing_analysis.json` — occupancy/discovery/usability timing, A/M dynamics, predicates
9. `integrity_manifest.json` — Git/protected hashes/output hashes/config/seed/run/reproduction checks

Supporting evidence kept inside this new directory: `pre_registration.json`, `preflight/recovery_override_isolation_check.json`, `analysis_core.json`, `runner/` scripts, `runs/` training checkpoints/records/logs, `eval_records/` detailed evaluation records, `eval_raw/` raw per-step NPZ files, `eval_summaries.json`. Historical Stage 5 evidence remains untouched under `results/stage5_pilot_v2/final_pilot3/` and `target_state_action_investigation/`.

