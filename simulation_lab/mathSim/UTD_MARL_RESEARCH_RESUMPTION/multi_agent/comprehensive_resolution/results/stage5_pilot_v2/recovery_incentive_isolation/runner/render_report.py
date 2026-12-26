"""Render the human-readable recovery-incentive isolation report from generated JSON results."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve()
OUT = HERE.parents[1]
core = json.loads((OUT / 'analysis_core.json').read_text())
per_seed = json.loads((OUT / 'per_seed_summary.json').read_text())
action_a = json.loads((OUT / 'action_selection_analysis.json').read_text())
reward_a = json.loads((OUT / 'reward_component_analysis.json').read_text())
timing_a = json.loads((OUT / 'target_state_timing_analysis.json').read_text())
exp_cfg = json.loads((OUT / 'experiment_configurations.json').read_text())
registry = json.loads((OUT / 'seed_and_run_registry.json').read_text())
pre_reg = json.loads((OUT / 'pre_registration.json').read_text())
preflight = json.loads((OUT / 'preflight' / 'recovery_override_isolation_check.json').read_text())
episode_rows = [json.loads(line) for line in (OUT / 'per_episode_metrics.jsonl').read_text().splitlines() if line.strip()]

ARMS = ['PRIVILEGED_BASELINE', 'PRIVILEGED_NO_RECOVERY']
ARM_SHORT = {'PRIVILEGED_BASELINE': 'A: PRIVILEGED_BASELINE', 'PRIVILEGED_NO_RECOVERY': 'B: PRIVILEGED_NO_RECOVERY'}
ACTION_NAMES = ['HARVEST', 'REST', 'MOVE_N', 'MOVE_S', 'MOVE_E', 'MOVE_W']

def f(x, d=4):
    if x is None:
        return 'null'
    if isinstance(x, bool):
        return 'true' if x else 'false'
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float):
        if abs(x) >= 1e4 or (abs(x) < 1e-4 and x != 0):
            return f'{x:.3e}'
        return f'{x:.{d}f}'
    return str(x)

def fv_list(vals, d=4):
    return '[' + ', '.join(f(v, d) for v in vals) + ']'

def mean_sd(mean, sd, d=4):
    return f'{f(mean, d)} ± {f(sd, d)}'

def ci_str(ci, d=4):
    if not ci:
        return 'null'
    return f'[{f(ci[0], d)}, {f(ci[1], d)}]'

def comp_table(metrics, digit_map=None):
    lines = ['| Metric | Baseline seeds | Baseline mean ± SD | Intervention seeds | Intervention mean ± SD | Diff (B−A) | Welch 95% CI | Hedges g | Exact perm p | A-priori rule |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|---|']
    for m in metrics:
        c = core['comparisons'][m]
        newline = f"| `{m}` | {fv_list(c['baseline_seed_values'], 4)} | {mean_sd(c['baseline_mean'], c['baseline_sd'])} | {fv_list(c['intervention_seed_values'], 4)} | {mean_sd(c['intervention_mean'], c['intervention_sd'])} | {f(c['difference_intervention_minus_baseline'])} | {ci_str(c['welch_95ci'])} | {f(c['hedges_g'])} | {f(c['exact_permutation_p_two_sided'], 3)} | {c['rule_increase']} |"
        lines.append(newline)
    return '\n'.join(lines)

def arm_metric(arm, m):
    return core['arm_summaries'][arm]['metrics'][m]

D = core['decisions']

report = []
A = report.append

A('# Stage 5 Recovery-Incentive Isolation Experiment Report')
A('')
A('**Status:** Small controlled diagnostic pilot completed. **Stage 5 Gate C remains NOT PASSED.**')
A('')
A('**Output directory:** `results/stage5_pilot_v2/recovery_incentive_isolation/`  ')
A(f"**Report generated:** {core['generated_utc']}  ")
A('**Conditions:** `PRIVILEGED_BASELINE` (original `reward_recovery=0.3`) vs `PRIVILEGED_NO_RECOVERY` (`reward_recovery=0.0`, sole change)  ')
A('**Scope:** Incentive isolation only; no mega-run, no Minecraft, no Git state change, no modification of historical evidence.')
A('')
A('## Executive summary')
A('')
A('- **Research question / hypothesis:** In the existing `PRIVILEGED` observation condition, does the unrestricted recovery reward suppress learned target `HARVEST` selection? Hypothesis `H_recovery_incentive`: removing recovery reward while holding everything else fixed will increase target `HARVEST` selection and/or target-state `HARVEST` action probability; harvesting only during unusable-target periods would be an incentive effect, not successful exploitation.')
A(f"- **Pre-training isolation check:** PASS. Setting `env.reward_recovery=0.0` on the freshly constructed episode env removed exactly the recovery reward component over a {preflight['steps_checked']}-step matched-action trace: observations, positions, grid state, resource, shaping, harvest credit and all non-recovery record fields were bit-identical (max differences `0.0`); baseline recovery total `{f(preflight['baseline_recovery_total'])}` vs intervention `0.0`; objective difference equaled removed recovery (`{f(preflight['objective_difference_baseline_minus_intervention'])}`).")
A(f"- **Primary result (A-priori rule on P2 target HARVEST actions/episode):** `{D['A_increase_rule']}`. Baseline target HARVEST actions total across 3 seeds: `{f(sum(x['metrics']['target_harvest_actions_total'] for x in per_seed['per_seed'] if x['arm']=='PRIVILEGED_BASELINE'), 0)}`; intervention: `{f(sum(x['metrics']['target_harvest_actions_total'] for x in per_seed['per_seed'] if x['arm']=='PRIVILEGED_NO_RECOVERY'), 0)}`. Pooled descriptive counts only; independent training-seed comparisons are in §4.")
A("- **Seed divergence:** the intervention result is driven entirely by one seed: `954002` selected `794` target `HARVEST` actions (all in its `C6v` episode), while intervention seeds `954001` and `954003` selected `0`, matching all three baseline seeds (`0` each). Under the pre-registered ≥2/3-seed separation rule the increase is **inconclusive**, not supported.")
A(f"- **Usable-interval result:** `{D['B_usable_interval_classification']}`. Intervention target HARVEST steps: pre-decision usable `{core['usable_interval_intervention_counts']['pre_usable']}` / pre-decision unusable `{core['usable_interval_intervention_counts']['pre_unusable']}`; post-step usable `{core['usable_interval_intervention_counts']['post_usable']}` / post-step unusable `{core['usable_interval_intervention_counts']['post_unusable']}`.")
A(f"- **REST vs HARVEST at target changed (pre-registered rule):** `{D['C_rest_vs_harvest_changed']}` — the numerical shift (at-target HARVEST share `0.0000` → `0.4987`, REST share `0.4994` → `0.0000`) is confined to seed `954002`; the rule is not met and the between-seed comparison is inconclusive (baseline seed `953002` had no at-target states, so usable-seed p/HARVEST comparison has insufficient data).")
A(f"- **Discovery/usable-occupancy trade-off:** `{D['tradeoff']}`")
A(f"- **Reward-only classification (F):** `{D['F_reward_only_classification']}`")
A(f"- **Overall hypothesis assessment:** **{D['overall_hypothesis_verdict']}**")
A('- **Structural limitation (must govern interpretation):** `PRIVILEGED` receives only target-relative displacement, Manhattan distance, absolute receiver position, a constant `1.0`, and zeros. It cannot distinguish usable vs unusable target states at the same receiver position. Any positive result cannot establish that the policy learned when to harvest. A separate observability/timing experiment is still required.')
A('- **Gate C accounting:** This experiment changes the objective and is diagnostic only. It does **not** compare raw total reward to the original threshold `98.24`, constructs no matched modified-objective oracle, and is **not** a Gate C confirmation. **Stage 5 Gate C remains NOT PASSED.**')
A('')

A('## 1. Research question, hypothesis, and scope')
A('')
A('The preceding forensic investigation (`results/stage5_pilot_v2/target_state_action_investigation/`) found that the historical `PRIVILEGED` deterministic evaluation selected zero `HARVEST` actions across 24 held-out episodes / 19,200 steps, received 617.117 of 816.514 objective reward from recovery (75.58%), and could not observe target usability. This experiment isolates only the recovery-reward incentive: Condition A reproduces the original `PRIVILEGED` baseline, while Condition B is identical except `reward_recovery=0.0`. It does not modify the observation, architecture, preprocessing, training schedule, hyperparameters, or evaluation rule.')
A('')
A('Pre-registered hypothesis: removing recovery reward will increase target `HARVEST` selection / target-state `HARVEST` action probability; if harvesting increases only in unusable-target intervals, that is an incentive effect rather than successful exploitation. Pre-registration was written before training and evaluation: `pre_registration.json` (SHA-256 `' + exp_cfg['preregistration_sha256'] + '`).')
A('')
A('Explicitly out of scope: Stage 5 mega-run, Minecraft, source edits, observation changes to expose usability/A/M/time/history, Git commits/pushes/resets, historical evidence regeneration.')
A('')

A('## 2. Exact intervention, implementation inspection, and configuration diff')
A('')
A('The production reward path in `multi_agent/ma_env.py` (`MATwoAgentEnv.step`, lines 277–281) and `scripts/phase8_stage3_env.py` (lines 178–182) computes:')
A('')
A('```text')
A('r_survival = self.reward_survival                                    # 0.01')
A('r_harvest = self.reward_resource * yield if action == HARVEST else 0 # 1.0 * yield')
A('r_degradation = self.reward_degradation * max(0, post_D - pre_D)    # -0.5 * ...')
A('eligible = (post_A < 0.01 and post_M > 0.1)')
A('r_recovery = self.reward_recovery * post_M if eligible else 0.0     # default 0.3')
A('r_total = r_survival + r_harvest + r_degradation + r_recovery')
A('```')
A('')
A('`FaithfulMARLEnv.__init__` stores `self.reward_recovery = reward_recovery` (default `0.3`); the v2 wrapper (`stage5_pilot_v2/env_v2.py`) does not alter or restrict recovery, and adds target-only harvest credit plus potential shaping `0.10*(pre_dist - post_dist)` under `reward_mode="target_harvest_shaped"`. `make_ma_env` does not expose a `reward_recovery` keyword, so the intervention sets the per-episode env instance attribute `env.reward_recovery = 0.0` immediately after `PilotEpisode` construction/`restore_env` and before step 1 through a subclass (`NoRecoveryPilotEpisode`). No source file was modified.')
A('')
A('Preflight evidence (`preflight/recovery_override_isolation_check.json`):')
A('')
A(f"- Episode/protocol: `validation C1v`, distance 6, `reward_mode=target_harvest_shaped`, `PRIVILEGED`; {preflight['steps_checked']} steps with identical fixed move-to-target-then-REST actions fed to both envs.")
A(f"- Initial `env.reward_recovery`: baseline `{preflight['reward_recovery_initial_attributes']['baseline']}`, intervention `{preflight['reward_recovery_initial_attributes']['intervention']}`.")
A(f"- Eligible recovery steps in trace: `{preflight['eligible_recovery_steps_baseline']}`; baseline recovery sum `{f(preflight['baseline_recovery_total'])}`, intervention recovery sum `{f(preflight['intervention_recovery_total'])}`.")
A(f"- Identical observations `{preflight['checks']['observations_bit_identical']}`; max state diff `{preflight['checks']['max_grid_state_abs_diff']}`; max resource diff `{preflight['checks']['max_resource_abs_diff']}`; max non-recovery record diff `{preflight['checks']['max_nonrecovery_record_abs_diff']}`; max shaping diff `{preflight['checks']['max_shaping_abs_diff']}`; max harvest-credit diff `{preflight['checks']['max_harvest_credit_abs_diff']}`; baseline recovery identity max error `{preflight['checks']['baseline_recovery_identity_max_abs_err']}`.")
A('')
A('**Exact configuration diff between arms (only this field differs):**')
A('')
A('| Setting | PRIVILEGED_BASELINE (A) | PRIVILEGED_NO_RECOVERY (B) |')
A('|---|---|---|')
A('| `env.reward_recovery` | `0.3` (stock default) | `0.0` (instance override after restore) |')
A('| Condition/channel | `PRIVILEGED` / `privileged` | identical |')
A('| Observation dim / H / preprocessing | 32 / 1 / `identity` | identical |')
A('| Reward mode / shaping coeff | `target_harvest_shaped` / 0.10 | identical |')
A('| Other reward terms | survival 0.01; resource 1.0; degradation -0.5; harvest_yield 0.1 | identical |')
A('| Substrate equations/parameters | production accelerated backend defaults | identical |')
A('| Action mapping | `[HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]` = 0..5 | identical |')
A('| PPO architecture/config | hidden 64, lr 3e-4, gamma 0.99, lam 0.95, clip 0.2, entropy 0.01, value 0.5, grad_clip 0.5, 4 epochs, mini-batch 128, GAE | identical |')
A('| Training budget | 24 episodes × 800 steps per seed, 3 seeds | identical |')
A('| Evaluation | 8 held-out validation configs C1v..C8v, d=6, 800 steps, deterministic argmax | identical |')
A('')
A('The source inspection also confirmed no other use of `reward_recovery` in the inspected production/wrapper files; the source locations found are listed in `experiment_configurations.json` and `preflight/recovery_override_isolation_check.json`. Baseline configuration matches the original Stage 5 PRIVILEGED configuration (`channel=privileged`, `preprocessing=identity`, H=1, reward_mode `target_harvest_shaped`, PPO config unchanged); the intervention differs only in `reward_recovery`.')
A('')

A('## 3. Experimental design, seeds, budgets, architecture, evaluation protocol, and decision rules')
A('')
A('### 3.1 Arms and independent training seeds')
A('')
A('| Arm | Role | Training seeds (independent replicates) | `env.reward_recovery` |')
A('|---|---|---|---:|')
A('| `PRIVILEGED_BASELINE` | Condition A, original recovery reward | `953001, 953002, 953003` | 0.3 |')
A('| `PRIVILEGED_NO_RECOVERY` | Condition B, recovery reward removed | `954001, 954002, 954003` | 0.0 |')
A('')
A('Seed roles: fresh independent training seeds; no seed is reused from historical `final_pilot3` PRIVILEGED seeds `952001–952003`; arms share no training seeds; evaluation uses held-out reflection configs `C1v..C8v` at distance 6, 800 steps, deterministic argmax (`np.random.RandomState(0)` per episode, `PilotReceiverPolicy.load_checkpoint(..., seed=training_seed)` then checkpoint weights; no stochastic action sampling). Training and evaluation seeds/configs are disjoint; no stochastic evaluation was run. Details and disjointness checks are in `seed_and_run_registry.json`.')
A('')
A('### 3.2 Budgets and architecture/preprocessing')
A('')
A('- **Training:** 24 episodes per training seed, 800 receiver steps per episode, 3 independent seeds per arm = 6 training runs, 19,200 env steps per seed. Same `train_v2.schedule_for_seed` config schedule over `C1..C8` with registered distance cycle `[6, 3, 6]`. No warm start.')
A('- **Evaluation:** all 6 checkpoints evaluated on 8 validation configs `C1v..C8v` at distance 6 for 800 deterministic steps = 48 evaluation episodes (24 per arm), 38,400 evaluated steps total.')
A('- **Architecture:** `PilotReceiverPolicy`: `PPODiscreteActor` (Linear 32→64, ReLU, Linear 64→64, ReLU, Linear 64→6 logits; Xavier-uniform init) and `PPOCritic` (Linear 32→64, ReLU, Linear 64→64, ReLU, Linear 64→1; `normalize=False`), separate Adam optimizers lr `3e-4`. Preprocessing for PRIVILEGED is identity; observation dim 32, H=1. Training runner is unchanged `stage5_pilot_v2.train_v2.train_run`; intervention swaps only `PilotEpisode` for the subclass setting `env.reward_recovery=0.0`.')
A('- **Evaluation protocol:** `PilotReceiverPolicy.load_checkpoint` for each trained checkpoint; `PilotEpisode`/`NoRecoveryPilotEpisode` on saved validation snapshots, `reward_mode=target_harvest_shaped`; deterministic `policy.act(obs_raw, deterministic=True)` argmax; comprehensive raw per-step arrays saved. No stochastic evaluation is included.')
A('')
A('### 3.3 Primary and secondary endpoints and pre-registered rules')
A('')
A('- **Primary endpoints (measured independently, never substituted by total reward):** P1 episodes/proportion with at least one `HARVEST` action at target; P2 number of target `HARVEST` actions (per seed total and per episode); P3 total target `HARVEST` reward credited; P4 target-state `HARVEST` action probability (softmax probability at pre-decision receiver-at-target states, split by pre-decision and post-step target usability); P5 whether target `HARVEST` occurs during usable-target intervals (pre-decision usable primary; post-step usable also reported).')
A('- **Secondary endpoints:** target occupancy frequency/duration; target discovery frequency/timing; target usability duration and usable-target occupancy duration; target activation `A` and memory `M` before/after target actions and initial/final/extremes; action distribution (REST, HARVEST, movement) at target and action probabilities; reward components recovery, survival, shaping, degradation, harvest credit, objective; minimum and final target distance; per-seed and per-episode results.')
A('- **Distinct predicates:** target occupancy (`post_pos_r == target`), target usability (`post_A < 0.01 and post_M > 0.1` at target cell), target discovery (`post_pos_r == target` and target usable), target `HARVEST` action (`action == HARVEST` with receiver at target), and credited `HARVEST` reward are kept distinct; none is inferred from another.')
A('- **Inference and decision rules (pre-registered):** unit of inference is the independent training seed (n=3 per arm); seed-level summaries are compared by arm mean difference, Welch 95% CI, Hedges g/standardized effects (where pooled SD > 0), exact two-sided permutation p over all 20 assignments (minimum p=0.10 for n=3 vs 3), and an a-priori small-pilot directional rule: **increase supported directionally** iff intervention seed mean > baseline seed mean AND at least 2 of 3 intervention seeds exceed the maximum of the 3 baseline seeds; **unsupported** if intervention mean ≤ baseline mean; otherwise **inconclusive**. Analogous decrease rule used for discovery/occupancy trade-off. Pooled episode counts are descriptive only, never independent replication. Complete decision rules and exact endpoint definitions are in `pre_registration.json`.')
A('')

A('## 4. Results: primary endpoints')
A('')
A('### 4.1 Per-seed primary endpoint results')
A('')
A('| Arm | Seed | Episodes with target HARVEST (/8) | Target HARVEST actions (total; per episode mean) | Target HARVEST reward credited | Mean p(HARVEST) at target (all pre) | Mean p(HARVEST) usable pre / unusable pre | Target HARVEST steps pre-usable / post-usable / pre-unusable / post-unusable |')
A('|---|---:|---:|---:|---:|---:|---:|---:|')
for row in per_seed['per_seed']:
    m = row['metrics']; arm = row['arm']; seed = row['training_seed']
    A(f"| {ARM_SHORT[arm]} | {seed} | {f(m['target_harvest_episodes_count'],0)}/8 | {f(m['target_harvest_actions_total'],0)}; {f(m['target_harvest_actions_per_episode_mean'])} | {f(m['target_harvest_reward_credited_total'])} | {f(m['mean_harvest_prob_at_target_all_pre'])} | {f(m['mean_harvest_prob_at_target_usable_pre'])} / {f(m['mean_harvest_prob_at_target_unusable_pre'])} | {f(m['target_harvest_steps_pre_usable_total'],0)} / {f(m['target_harvest_steps_post_usable_total'],0)} / {f(m['target_harvest_steps_pre_unusable_total'],0)} / {f(m['target_harvest_steps_post_unusable_total'],0)} |")
A('')
A('### 4.2 Independent-seed comparisons for primary endpoints')
A('')
primary_metrics = [
    'target_harvest_episode_proportion', 'target_harvest_episodes_count',
    'target_harvest_actions_per_episode_mean', 'target_harvest_actions_total',
    'target_harvest_reward_credited_per_episode_mean', 'target_harvest_reward_credited_total',
    'mean_harvest_prob_at_target_all_pre', 'mean_harvest_prob_at_target_usable_pre',
    'mean_harvest_prob_at_target_unusable_pre', 'mean_harvest_prob_at_target_usable_post',
    'mean_harvest_prob_at_target_unusable_post',
    'has_target_harvest_pre_usable_episodes', 'has_target_harvest_post_usable_episodes',
    'target_harvest_steps_pre_usable_total', 'target_harvest_steps_post_usable_total',
    'target_harvest_steps_pre_unusable_total', 'target_harvest_steps_post_unusable_total',
    'at_target_harvest_share_pre_states', 'at_target_rest_share_pre_states',
]
A(comp_table(primary_metrics))
A('')
A('Notes: seed-level values are totals over 8 evaluation episodes per seed for count/total metrics and per-episode means or proportions as named; negative/positive differences are intervention minus baseline. `null` probability means no target-state observations existed in that group. Exact permutation p has minimum attainable value 0.10 for 3 vs 3 independent seeds and is reported only as a small-pilot uncertainty check, not as confirmatory evidence.')
A('')

A('## 5. Results: secondary endpoints')
A('')
A('### 5.1 Target occupancy, discovery, usability, usable-target occupancy, distance, and moves')
A('')
secondary_metrics = [
    'target_occupancy_post_duration_mean', 'target_occupancy_post_frequency_mean',
    'target_occupancy_post_steps_total', 'target_occupancy_episode_proportion',
    'first_target_occupancy_step_mean_over_occupying_episodes',
    'discovery_rate', 'discovered_episodes_count',
    'first_discovery_step_mean_over_discovered_episodes', 'first_discovery_step_median_over_discovered_episodes',
    'target_usable_post_duration_mean', 'target_usable_post_steps_total',
    'usable_target_occupancy_post_duration_mean', 'usable_target_occupancy_post_frequency_mean',
    'usable_target_occupancy_post_steps_total', 'usable_target_occupancy_episode_proportion',
    'usable_target_occupancy_pre_steps_total', 'usable_target_occupancy_pre_duration_mean',
    'first_usable_post_step_mean',
    'min_target_distance_mean', 'final_target_distance_mean',
    'moves_attempted_total', 'moves_effective_total', 'moves_toward_total', 'moves_away_total', 'moves_lateral_total',
]
A(comp_table(secondary_metrics))
A('')
A('### 5.2 Per-seed secondary outcomes')
A('')
A('| Arm | Seed | Target occupancy mean steps/freq | Discovery rate | Target usable mean steps | Usable-target occupancy mean steps/freq | Final target A / M | Min / final target distance |')
A('|---|---:|---:|---:|---:|---:|---:|---:|')
for row in per_seed['per_seed']:
    m = row['metrics']; arm = row['arm']; seed = row['training_seed']
    A(f"| {ARM_SHORT[arm]} | {seed} | {f(m['target_occupancy_post_duration_mean'],1)} / {f(m['target_occupancy_post_frequency_mean'])} | {f(m['discovery_rate'])} ({f(m['discovered_episodes_count'],0)}/8) | {f(m['target_usable_post_duration_mean'],1)} | {f(m['usable_target_occupancy_post_duration_mean'],1)} / {f(m['usable_target_occupancy_post_frequency_mean'])} | {f(m['target_A_final_mean'])} / {f(m['target_M_final_mean'])} | {f(m['min_target_distance_mean'])} / {f(m['final_target_distance_mean'])} |")
A('')
A('### 5.3 Target A/M dynamics and target action distributions')
A('')
A('Target A/M initial/final and pre/post trajectory summaries (seed-level comparisons):')
A('')
am_metrics = [
    'target_A_final_mean', 'target_M_final_mean',
    'target_A_pre_mean_all_steps', 'target_A_post_mean_all_steps',
    'target_M_pre_mean_all_steps', 'target_M_post_mean_all_steps',
    'target_A_post_min_over_episodes', 'target_A_post_max_over_episodes',
    'target_M_post_min_over_episodes', 'target_M_post_max_over_episodes',
    'target_resource_final_mean',
]
A(comp_table(am_metrics))
A('')
# Aggregate at-target action distribution per arm
def aggregate_action_counts(arm, subset='at_target_pre_action_counts'):
    counts = {str(a): 0 for a in range(6)}
    for row in per_seed['per_seed']:
        if row['arm'] != arm:
            continue
        for a in range(6):
            counts[str(a)] += int(row[subset][str(a)])
    return counts
def aggregate_weighted_am(arm):
    out = {}
    for row in per_seed['per_seed']:
        if row['arm'] != arm:
            continue
        for act, sm in row['target_AM_at_target_actions'].items():
            if act not in out:
                out[act] = {k: 0.0 for k in ['n_steps','mean_target_A_pre','mean_target_A_post','mean_target_M_pre','mean_target_M_post','mean_delta_A','mean_delta_M']}
            n = sm['n_steps']
            out[act]['n_steps'] += n
            for k in ['mean_target_A_pre','mean_target_A_post','mean_target_M_pre','mean_target_M_post','mean_delta_A','mean_delta_M']:
                out[act][k] += sm[k] * n
    for act, vals in out.items():
        n = vals['n_steps']
        for k in list(vals):
            if k != 'n_steps':
                vals[k] /= n if n else 1.0
    return out
A('**At-target decision action distribution (pre-decision receiver at target; sum over 8 episodes × 3 seeds):**')
A('')
A('| Arm | At-target decisions | HARVEST count (share) | REST count (share) | MOVE_N | MOVE_S | MOVE_E | MOVE_W | Mean p(HARVEST) all / usable / unusable pre |')
A('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for arm in ARMS:
    counts = aggregate_action_counts(arm)
    n = sum(counts.values())
    probs = core['arm_summaries'][arm]['metrics']
    A(f"| {ARM_SHORT[arm]} | {n} | {counts['0']} ({f(counts['0']/n if n else None)}) | {counts['1']} ({f(counts['1']/n if n else None)}) | {counts['2']} | {counts['3']} | {counts['4']} | {counts['5']} | {f(probs['mean_harvest_prob_at_target_all_pre']['mean'])} / {f(probs['mean_harvest_prob_at_target_usable_pre']['mean'])} / {f(probs['mean_harvest_prob_at_target_unusable_pre']['mean'])} |")
A('')
A('**At-target action split by pre-decision target usability:**')
A('')
A('| Arm | Usable pre target decisions | HARVEST count (share) | REST count (share) | Moves count (share) | Unusable pre target decisions | HARVEST count (share) | REST count (share) | Moves count (share) |')
A('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for arm in ARMS:
    cu = aggregate_action_counts(arm, 'at_target_pre_usable_action_counts')
    cn = aggregate_action_counts(arm, 'at_target_pre_unusable_action_counts')
    nu = sum(cu.values()); nn = sum(cn.values())
    mu = cu['2']+cu['3']+cu['4']+cu['5']; mn = cn['2']+cn['3']+cn['4']+cn['5']
    A(f"| {ARM_SHORT[arm]} | {nu} | {cu['0']} ({f(cu['0']/nu if nu else None)}) | {cu['1']} ({f(cu['1']/nu if nu else None)}) | {mu} ({f(mu/nu if nu else None)}) | {nn} | {cn['0']} ({f(cn['0']/nn if nn else None)}) | {cn['1']} ({f(cn['1']/nn if nn else None)}) | {mn} ({f(mn/nn if nn else None)}) |")
A('')
A('**Target A/M before and after target actions (aggregated over seeds):**')
A('')
A('| Arm | Action at target | n decisions | Mean A pre → post | Mean M pre → post | Mean ΔA / ΔM |')
A('|---|---|---:|---:|---:|---:|')
for arm in ARMS:
    am = aggregate_weighted_am(arm)
    if not am:
        A(f'| {ARM_SHORT[arm]} | — | 0 | — | — | — |')
    for act in ACTION_NAMES:
        if act in am:
            v = am[act]
            A(f"| {ARM_SHORT[arm]} | {act} | {int(v['n_steps'])} | {f(v['mean_target_A_pre'])} → {f(v['mean_target_A_post'])} | {f(v['mean_target_M_pre'])} → {f(v['mean_target_M_post'])} | {f(v['mean_delta_A'])} / {f(v['mean_delta_M'])} |")
A('')
A('Action probabilities at target for all six actions are in `action_selection_analysis.json` (`per_seed_probabilities` and `comparisons`); per-step A/M/action/probability records are in the raw NPZ files and per-episode JSONL.')
A('')

A('### 5.4 Reward components and per-seed reward totals')
A('')
A('Reward components are reported separately. The intervention changes the objective by removing recovery reward; raw total reward is not compared against the original oracle threshold or treated as a performance pass criterion.')
A('')
A('| Arm | Objective | Original (pre-wrapper) | Recovery | Survival | Degradation | Shaping | Harvest credited | Target harvest credited |')
A('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for arm in ARMS:
    t = core['reward_component_arm_totals'][arm]['totals_over_3_seeds_24_eval_episodes']
    A(f"| {ARM_SHORT[arm]} | {f(t['reward_objective'])} | {f(t['reward_original'])} | {f(t['recovery_reward'])} | {f(t['survival_reward'])} | {f(t['degradation_reward'])} | {f(t['shaping_reward'])} | {f(t['harvest_credited'])} | {f(t['harvest_at_target_reward'])} |")
A('')
A('Component shares of arm objective totals are in `reward_component_analysis.json` (baseline recovery share %.2f%%); these are descriptive and the objectives differ by construction.' % (100.0 * core['reward_component_arm_totals']['PRIVILEGED_BASELINE']['share_of_reward_objective_total']['recovery_reward'] if core['reward_component_arm_totals']['PRIVILEGED_BASELINE']['share_of_reward_objective_total']['recovery_reward'] is not None else float('nan')))
A('')
A('| Arm | Seed | Objective | Original | Recovery | Survival | Shaping | Degradation | Harvest credited |')
A('|---|---:|---:|---:|---:|---:|---:|---:|---:|')
for arm in ARMS:
    for seed in [row['training_seed'] for row in per_seed['per_seed'] if row['arm'] == arm]:
        rc = [r['reward_components_totals'] for r in per_seed['per_seed'] if r['arm'] == arm and r['training_seed'] == seed][0]
        A(f"| {ARM_SHORT[arm]} | {seed} | {f(rc['reward_objective'])} | {f(rc['reward_original'])} | {f(rc['recovery_reward'])} | {f(rc['survival_reward'])} | {f(rc['shaping_reward'])} | {f(rc['degradation_reward'])} | {f(rc['harvest_credited'])} |")
A('')
A('At-target immediate reward breakdown by action and pre-usability is in `reward_component_analysis.json` → `at_target_action_reward_breakdown`. Raw identity checks: max per-step objective identity error `' + f(core['raw_verification_checks']['max_abs_err_objective_identity_per_step']) + '`; original identity error `' + f(core['raw_verification_checks']['max_abs_err_original_identity_per_step']) + '`; recovery identity error `' + f(core['raw_verification_checks']['max_abs_err_recovery_identity_per_step']) + '`; intervention nonzero recovery steps `' + str(core['raw_verification_checks']['n_recovery_intervention_nonzero_steps']) + '`; baseline nonzero recovery steps `' + str(core['raw_verification_checks']['n_recovery_baseline_nonzero_steps']) + '`.')
A('')
A('### 5.5 Training summaries (context; not evaluation endpoints)')
A('')
A('| Arm | Seed | Training episodes | Mean episode training objective | Mean episode recovery | Mean episode harvest credited | Episodes recovery min / max |')
A('|---|---:|---:|---:|---:|---:|---:|')
for key, t in core['training_summaries'].items():
    arm, seed = key.rsplit('_seed', 1)
    A(f"| {ARM_SHORT[arm]} | {seed} | {t['episodes_completed']}/{t['episodes_planned']} | {f(t['mean_episode_reward_objective'])} | {f(t['mean_episode_recovery_reward'])} | {f(t['mean_episode_harvest_credited'])} | {f(t['episode_recovery_min'])} / {f(t['episode_recovery_max'])} |")
A('')

A('## 6. Hypothesis evaluation and A–F determinations')
A('')
A(f"**A. Increases target HARVEST selection:** Rule `{D['A_increase_rule']}` on P2 target HARVEST actions per episode (P1 episode proportion rule `{D['A_P1_rule']}`; P4 target-state `p(HARVEST)` rule `{D['A_P4_rule']}`). Baseline target HARVEST actions/episode mean `{f(core['comparisons']['target_harvest_actions_per_episode_mean']['baseline_mean'])}` (SD `{f(core['comparisons']['target_harvest_actions_per_episode_mean']['baseline_sd'])}`), intervention `{f(core['comparisons']['target_harvest_actions_per_episode_mean']['intervention_mean'])}` (SD `{f(core['comparisons']['target_harvest_actions_per_episode_mean']['intervention_sd'])}`), difference `{f(core['comparisons']['target_harvest_actions_per_episode_mean']['difference_intervention_minus_baseline'])}`, Welch 95% CI `{ci_str(core['comparisons']['target_harvest_actions_per_episode_mean']['welch_95ci'])}`.")
A('')
A(f"**B. Increases HARVEST specifically during usable-target intervals:** `{D['B_usable_interval_classification']}`. Intervention target HARVEST steps: pre-decision usable `{core['usable_interval_intervention_counts']['pre_usable']}`, pre-decision unusable `{core['usable_interval_intervention_counts']['pre_unusable']}`, post-step usable `{core['usable_interval_intervention_counts']['post_usable']}`, post-step unusable `{core['usable_interval_intervention_counts']['post_unusable']}`. If target HARVEST increases only in unusable periods it is classified as an incentive effect, not successful exploitation; if it occurs in usable intervals it is reported as directional incentive evidence but still cannot establish timing learning because the observation hides usability.")

A('Descriptive observation on timing: every one of the `794` intervention target `HARVEST` actions occurred while the target was unusable both before and after the step (pre-usable `0`, post-usable `0`), in seed `954002` episode `C6v` where the target was unusable for all `800` steps. No target `HARVEST` occurred during any usable-target interval in either arm. Notably, baseline seed `953003` episode `C1v` spent `795` post-steps at the target (`716` usable post-steps) and selected `REST` on `794` at-target decisions with `0` `HARVEST`, despite mean `p(HARVEST)` near `0.102`; this is a descriptive between-seed/configuration contrast, not a controlled timing estimate. Under the pre-registered rule, harvest occurring only during unusable intervals is an incentive effect rather than successful exploitation, and the overall A increase is in any case inconclusive under the independent-seed rule.')
A('')
A(f"**C. Changes REST-versus-HARVEST selection at target:** `C_changed={D['C_rest_vs_harvest_changed']}` under the pre-registered rule (which requires the A increase rule or a supported seed-level share/probability rule). Numerically: at-target HARVEST share baseline/intervention `{f(core['comparisons']['at_target_harvest_share_pre_states']['baseline_mean'])}` / `{f(core['comparisons']['at_target_harvest_share_pre_states']['intervention_mean'])}`; REST share `{f(core['comparisons']['at_target_rest_share_pre_states']['baseline_mean'])}` / `{f(core['comparisons']['at_target_rest_share_pre_states']['intervention_mean'])}`; mean p(HARVEST) baseline/intervention `{f(core['comparisons']['mean_harvest_prob_at_target_all_pre']['baseline_mean'])}` / `{f(core['comparisons']['mean_harvest_prob_at_target_all_pre']['intervention_mean'])}`; mean p(REST) at target baseline/intervention `{f(core['comparisons']['mean_prob_at_target_all_pre_REST']['baseline_mean'])}` / `{f(core['comparisons']['mean_prob_at_target_all_pre_REST']['intervention_mean'])}`. The pooled at-target action shift is real but arises solely in seed `954002`: baseline seed `953003` occupied a usable target for 795 steps and chose REST on 794 steps with 0 HARVEST; seed `954002` occupied an unusable target for 795 steps and chose HARVEST on 794 steps. Under the independent-seed rule this is not a supported change; it is a single-seed/configuration contrast, not evidence of usability-conditioned selection.")
A('')
A(f"**D. Changes discovery or usable-target occupancy:** discovery rate difference `{f(core['comparisons']['discovery_rate']['difference_intervention_minus_baseline'])}` (rule `{core['comparisons']['discovery_rate']['rule_decrease']}`); usable-target occupancy mean steps difference `{f(core['comparisons']['usable_target_occupancy_post_duration_mean']['difference_intervention_minus_baseline'])}`; target occupancy mean duration difference `{f(core['comparisons']['target_occupancy_post_duration_mean']['difference_intervention_minus_baseline'])}`. `D_any_supported_decrease={D['D_any_supported_decrease']}`. **Trade-off flagged:** `{D['tradeoff']}`. See `target_state_timing_analysis.json` for all timing/discovery/occupancy comparisons.")
A('')
A(f"**E. Changes target A/M dynamics:** target final A difference `{f(core['comparisons']['target_A_final_mean']['difference_intervention_minus_baseline'])}`, final M difference `{f(core['comparisons']['target_M_final_mean']['difference_intervention_minus_baseline'])}`; post-step mean A difference `{f(core['comparisons']['target_A_post_mean_all_steps']['difference_intervention_minus_baseline'])}`, post-step mean M difference `{f(core['comparisons']['target_M_post_mean_all_steps']['difference_intervention_minus_baseline'])}`. At-target action-specific pre/post A/M are tabulated in §5.3 and in `target_state_timing_analysis.json`. These are descriptive dynamics only and do not isolate timing learning.")
A('')
A(f"**F. Merely reduces total reward without changing target action selection:** `{D['F_reward_only_classification']}`. Intervention recovery reward is exactly zero every evaluation step and every training episode (`{core['raw_verification_checks']['n_recovery_intervention_nonzero_steps']}` nonzero eval steps), while other components have identical formula/parameters. Thus the intended reward-component manipulation was exact, but target action selection changed in one intervention seed only; because the pre-registered seed-separation rule was not met, this is classified as an inconclusive target-action-selection change rather than a clean reward-only reduction. Because the objective itself was changed, objective totals are not a comparable performance metric and no oracle comparison is made.")
A('')
A(f"**Overall:** **{D['overall_hypothesis_verdict']}**")
A('')

A('## 7. Structural limitation (prominent)')
A('')
A('The `PRIVILEGED` observation is exactly a deterministic function of receiver position relative to target: dims 0–2 are `(target_x - x)/31`, `(target_y - y)/31`, and Manhattan distance/62; dims 3–4 are `x/31`, `y/31`; dim 5 is constant `1.0`; dims 6–31 are zero. `H=1`, preprocessing is identity. It contains **no** target usability, activation A, memory M, depth D, baseline B, structural resistance S, resource, elapsed time, history, recurrence, or past-action information. Therefore usable and unusable target states at the same receiver position produce identical observations to a feedforward policy; a deterministic policy cannot select different actions based on hidden target usability.')
A('')
A(f"Empirical verification across all 48 evaluation episodes: episodes with at-target pre-decision states `{core['structural_limitation']['episodes_with_at_target_pre_states']}`/48; episodes containing both usable and unusable at-target pre states `{core['structural_limitation']['episodes_with_both_usable_and_unusable_at_target_pre']}`; maximum absolute difference in at-target pre observations within any episode `{f(core['structural_limitation']['max_abs_diff_at_target_pre_obs_within_any_episode'])}`; maximum usable-vs-unusable at-target observation difference `{f(core['structural_limitation']['max_abs_diff_target_pre_obs_usable_minus_unusable_any_episode'])}`; maximum unique at-target observation vectors within an episode `{core['structural_limitation']['max_unique_obs_at_target_pre_within_episode']}`; maximum unique selected actions at target within an episode `{core['structural_limitation']['max_unique_actions_at_target_pre_within_episode']}`; episodes with >1 unique selected action at target `{core['structural_limitation']['episodes_with_multiple_unique_actions_at_target']}`.")
A('')
A('Consequences: (i) any positive result in this experiment cannot establish that the policy learned **when** to harvest or learned usable-target timing; (ii) if the policy selects HARVEST at the target, identical at-target observations imply the same deterministic action regardless of hidden usability at that observed position; therefore any harvesting observed in usable or unusable intervals cannot be attributed to usability-conditioned timing; (iii) a separate observability/timing experiment that supplies or tests usability/timing information remains required, regardless of this experiment’s result. The observation was intentionally **not** modified here to preserve the existing information structure.')
A('')

A('## 8. Objective, oracle, and Gate C accounting')
A('')
A('- This experiment changes the reward objective by removing the recovery term (`reward_recovery=0.0` vs `0.3`). Baseline and intervention objective totals are therefore not directly comparable as the same objective, and raw total reward is never used as a substitute for the primary behavioral endpoints.')
A('- **No comparison to original Stage 5 Gate C threshold 98.24 was made**, and the original threshold was not reused as a pass criterion for the modified objective.')
A('- No matched modified-objective oracle was constructed because this is a small diagnostic incentive-isolation experiment rather than an oracle-threshold confirmation; no oracle pass/fail claim is made. All reward components are reported separately (`reward_component_analysis.json`), with per-step raw identity verification.')
A('- **Stage 5 Gate C remains NOT PASSED.** This diagnostic experiment is not a Gate C confirmation and does not change Gate C status.')
A('')

A('## 9. Uncertainty, limitations, and what this experiment does/does not establish')
A('')
A('**Limitations and uncertainty:**')
A('- Small pilot: 3 independent training seeds per arm and 8 held-out episodes per seed; exact permutation p over 3 vs 3 has minimum attainable two-sided p=0.10; Welch CIs and effect sizes are wide/uncertain. Pooled episode counts are descriptive only.')
A('- Deterministic evaluation only; no stochastic evaluation was included, so stochastic action-policy differences are not assessed.')
A('- Only the `PRIVILEGED` condition was tested; the intervention does not test other observation conditions, and it changes the objective (so objective totals are not a common-scale performance metric).')
A('- One recovery coefficient contrast (`0.3` vs `0.0`) and one fixed small training budget (24 episodes × 800 steps); no intermediate training checkpoints or per-step training traces were collected, so within-training learning dynamics are not resolved.')
A('- Structural observation limitation: target usability/A/M/time/history are hidden; a feedforward deterministic policy cannot learn timing from this observation. Any observed increase may reflect reward-gradient changes in target action preference without usability/timing knowledge; positive results cannot establish successful timing-conditioned exploitation.')
A('- Target-state observations are deterministic functions of position; harvesting during usable intervals is necessary but not sufficient to establish timing learning; if harvesting occurs during unusable intervals it is only an incentive effect.')
A('- In this experiment the numerical target-HARVEST increase was driven by a single intervention seed and occurred only during unusable-target intervals. Under the pre-registered small-pilot rule the recovery-incentive hypothesis is not supported directionally (inconclusive), and no explanation beyond the observed reward change/seed divergence is claimed. If a future experiment observes no meaningful change, the recovery-reward hypothesis would be unsupported there as well; no speculative cause should be invented.')
A('')
A('**What this experiment establishes:** whether, in this small controlled matched-budget pilot under the existing `PRIVILEGED` observation, removing only the recovery reward component changes learned deterministic target `HARVEST` action selection, target-state `HARVEST` probability, target action distributions, discovery/usable-target occupancy, target A/M trajectories, or merely removes recovery reward from the objective.')
A('')
A('**What it does not establish:** that the policy learned when to harvest or acquired usability-conditioned timing (impossible from the unchanged observation); general performance of other Stage 5 conditions; Gate C passage or oracle-threshold satisfaction under the modified objective; long-horizon/mega-run behavior; or causality beyond the tested seed budget and diagnostic setup.')
A('')
A(f"**Separate observability/timing experiment still required:** `{D['separate_observability_timing_experiment_required']}`. The recovery-incentive isolation and the observability/timing question are distinct; even if recovery removal changes target HARVEST, the current observation cannot establish when to harvest, and if it does not change behavior, an observability/timing intervention is still needed to test the remaining structural bottleneck.")
A('')

A('## 10. Integrity and reproducibility summary')
A('')
_before = json.loads((OUT / 'protected_before_snapshot.json').read_text())
A(f"- **Git before/after:** branch `{_before['git']['branch']}`, HEAD `{_before['git']['head']}`, porcelain status line count `{_before['git']['status_line_count']}`; unchanged after execution (verified in `integrity_manifest.json`); no commit/push/reset/branch change was made.")
A(f"- **Protected historical evidence:** {len(_before['files'])} protected file hashes recorded before execution and verified unchanged in `integrity_manifest.json` (all historical Stage 5 reports/manifests/config/raw evidence and source files untouched; no source changes).")
A('- **Configuration integrity:** baseline uses original `PRIVILEGED` config and stock `reward_recovery=0.3`; intervention differs only in `env.reward_recovery=0.0` via no-source-edit subclass; preflight and training/eval records confirm all other settings identical. Baseline config matches original evidence and intervention recovery is exactly zero in every training episode and evaluation step.')
A('- **Seed separation:** training seeds baseline `953001–953003`, intervention `954001–954003`; disjoint from historical `952001–952003` and from held-out evaluation configs/seed roles; all checks in `seed_and_run_registry.json`.')
A(f"- **Post-training housekeeping (no retraining):** all six training checkpoints and raw training records were produced by the stock `train_run` path. The parallel training wrapper initially exited on an over-strict post-run assertion that every baseline episode must earn positive recovery; several baseline episodes never entered eligible cells (baseline per-seed positive-recovery episodes were 16–18 of 24), so after all jobs had completed and written checkpoints/records, the wrapper raised while writing arm links. No training was re-run; `runner/finalize_training_links.py` regenerated arm links and `runs/training_runner_summary.json` from the completed raw records, enforcing run-level positive baseline recovery and exact-zero intervention recovery. This housekeeping event does not alter any raw record or checkpoint.")
A(f"- **Run completion and failures:** all 6 training runs complete (`{registry['all_training_runs_complete']}`), all 6 evaluation runs complete (`{registry['all_evaluation_runs_complete']}`), expected 48 evaluation episodes; `failures: {registry['failures']}` (none).")
A('- **Raw metric reproduction:** all endpoint metrics reproduced from saved raw NPZ arrays where possible and cross-checked against evaluation records. Verification checks: all passed `' + str(core['raw_verification_checks']['all_raw_metric_reproductions_passed']) + '`; action argmax mismatches `' + str(core['raw_verification_checks']['action_argmax_mismatches']) + '`; recomputed checkpoint action-probability max abs difference `' + f(core['raw_verification_checks']['max_abs_err_action_probs_recomputed_from_checkpoint']) + '`; objective/original/recovery per-step identity max errors `' + f(core['raw_verification_checks']['max_abs_err_objective_identity_per_step']) + '` / `' + f(core['raw_verification_checks']['max_abs_err_original_identity_per_step']) + '` / `' + f(core['raw_verification_checks']['max_abs_err_recovery_identity_per_step']) + '`; intervention nonzero recovery steps `' + str(core['raw_verification_checks']['n_recovery_intervention_nonzero_steps']) + '`.')
A('- **Exclusions honored:** no Mega-run, no Minecraft, no Git commit/push/reset/branch change, no overwriting historical results/reports/manifests/raw records, no observation/architecture/preprocessing/PPO changes.')
A('')

A('## 11. Required deliverables and supporting evidence')
A('')
A('Required deliverables in this directory:')
A('')
A('1. `RECOVERY_INCENTIVE_ISOLATION_REPORT.md` — this report')
A('2. `experiment_configurations.json` — pre-registered config/diff/design + implementation verification')
A('3. `seed_and_run_registry.json` — seeds, roles, disjointness, run registry, completion/failures')
A('4. `per_episode_metrics.jsonl` — 48 per-episode endpoint records (from raw evaluation arrays)')
A('5. `per_seed_summary.json` — seed-level metrics, arm summaries, independent-seed comparisons')
A('6. `action_selection_analysis.json` — primary action endpoints, distributions, probabilities, structural observation invariance')
A('7. `reward_component_analysis.json` — component totals, shares, raw identity checks, at-target reward breakdown')
A('8. `target_state_timing_analysis.json` — occupancy/discovery/usability timing, A/M dynamics, predicates')
A('9. `integrity_manifest.json` — Git/protected hashes/output hashes/config/seed/run/reproduction checks')
A('')
A('Supporting evidence kept inside this new directory: `pre_registration.json`, `preflight/recovery_override_isolation_check.json`, `analysis_core.json`, `runner/` scripts, `runs/` training checkpoints/records/logs, `eval_records/` detailed evaluation records, `eval_raw/` raw per-step NPZ files, `eval_summaries.json`. Historical Stage 5 evidence remains untouched under `results/stage5_pilot_v2/final_pilot3/` and `target_state_action_investigation/`.')
A('')

(OUT / 'RECOVERY_INCENTIVE_ISOLATION_REPORT.md').write_text('\n'.join(report) + '\n')
print('wrote', OUT / 'RECOVERY_INCENTIVE_ISOLATION_REPORT.md', 'lines', len(report))
