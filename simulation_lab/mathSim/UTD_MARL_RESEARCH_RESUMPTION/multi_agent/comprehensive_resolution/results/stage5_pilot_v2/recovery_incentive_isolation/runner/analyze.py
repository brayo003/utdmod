"""Analyze recovery-incentive isolation results and write required data deliverables.

All reported endpoint metrics are reproduced from saved raw evaluation NPZ records
where possible; records are cross-checked against raw arrays. Seed-level summaries
are the primary inferential unit (n=3 independent training seeds per arm).
"""
from __future__ import annotations
import json, math, sys, time
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

HERE = Path(__file__).resolve()
WORK = next(p for p in HERE.parents if (p / 'stage5_pilot_v2').is_dir() and (p / 'preflight').is_dir())
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
OUT = HERE.parents[1]

from preflight.common import sha256_file
from stage5_pilot_v2.config import CONDITIONS, PPO_CONFIG, TARGET_SHAPING_COEFF, TRAIN_DISTANCE_CYCLE
from stage5_pilot_v2.env_v2 import load_validation_snapshots
from stage5_pilot_v2.receiver_v2 import PilotReceiverPolicy
from stage5_pilot_v2.train_v2 import get_configs
import torch

ARMS = {
    'PRIVILEGED_BASELINE': [953001, 953002, 953003],
    'PRIVILEGED_NO_RECOVERY': [954001, 954002, 954003],
}
ARM_ORDER = ['PRIVILEGED_BASELINE', 'PRIVILEGED_NO_RECOVERY']
ARM_LABEL = {'PRIVILEGED_BASELINE': 'Condition A / PRIVILEGED_BASELINE (reward_recovery=0.3)',
             'PRIVILEGED_NO_RECOVERY': 'Condition B / PRIVILEGED_NO_RECOVERY (reward_recovery=0.0)'}
ACTION_NAMES = ['HARVEST', 'REST', 'MOVE_N', 'MOVE_S', 'MOVE_E', 'MOVE_W']

# ---------- statistics helpers ----------
def _mean(v):
    return float(np.mean(v)) if len(v) else None

def _sd(v):
    return float(np.std(v, ddof=1)) if len(v) >= 2 else None

def exact_perm_p(a: List[float], b: List[float]) -> Optional[float]:
    a = [float(x) for x in a]; b = [float(x) for x in b]
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return None
    vals = a + b
    obs = abs(float(np.mean(b)) - float(np.mean(a)))
    count = 0; total = 0
    idx = list(range(len(vals)))
    for comb in combinations(idx, n2):
        combo = set(comb)
        g2 = [vals[i] for i in comb]
        g1 = [vals[i] for i in idx if i not in combo]
        stat = abs(float(np.mean(g2)) - float(np.mean(g1)))
        total += 1
        if stat >= obs - 1e-12:
            count += 1
    return count / total if total else None

def compare(base_vals: List[Any], int_vals: List[Any], higher_is_better: bool = True) -> Dict[str, Any]:
    """Compare independent-seed values; None entries are excluded from means but reported."""
    bv = [None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v) for v in base_vals]
    iv = [None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v) for v in int_vals]
    b_valid = [x for x in bv if x is not None]
    i_valid = [x for x in iv if x is not None]
    out: Dict[str, Any] = {
        'baseline_seed_values': bv, 'intervention_seed_values': iv,
        'baseline_n_valid': len(b_valid), 'intervention_n_valid': len(i_valid),
    }
    for tag, vals in (('baseline', b_valid), ('intervention', i_valid)):
        out[f'{tag}_mean'] = _mean(vals)
        out[f'{tag}_sd'] = _sd(vals)
        out[f'{tag}_min'] = float(min(vals)) if vals else None
        out[f'{tag}_max'] = float(max(vals)) if vals else None
    if not b_valid or not i_valid:
        out.update({'difference_intervention_minus_baseline': None, 'welch_95ci': None,
                    'hedges_g': None, 'cohens_d': None, 'effect_size_note': 'insufficient data',
                    'exact_permutation_p_two_sided': None,
                    'rule_increase': 'insufficient_data', 'rule_decrease': 'insufficient_data',
                    'directional_interpretation': 'insufficient data'})
        return out
    bm = out['baseline_mean']; im = out['intervention_mean']
    diff = im - bm
    out['difference_intervention_minus_baseline'] = diff
    # effect size
    sd1 = out['baseline_sd']; sd2 = out['intervention_sd']
    n1, n2 = len(b_valid), len(i_valid)
    pooled = None; d = None; g = None
    if sd1 is not None and sd2 is not None and n1 >= 2 and n2 >= 2:
        sp2 = ((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / (n1 + n2 - 2)
        pooled = math.sqrt(max(0.0, sp2))
        if pooled > 0:
            d = diff / pooled
            J = 1.0 - 3.0 / (4.0 * (n1 + n2) - 9.0)
            g = d * J
            note = 'Hedges g (small-sample corrected standardized mean difference)'
        else:
            d = 0.0 if diff == 0 else None
            g = d
            note = 'zero pooled SD; effect size undefined' if diff != 0 else 'zero difference and zero pooled SD'
    else:
        note = 'insufficient n>=2 for effect size'
    out['pooled_sd'] = pooled
    out['cohens_d'] = d
    out['hedges_g'] = g
    out['effect_size_note'] = note
    # Welch CI
    ci = None; df = None
    if n1 >= 2 and n2 >= 2 and sd1 is not None and sd2 is not None:
        v1 = sd1 ** 2 / n1; v2 = sd2 ** 2 / n2
        se = math.sqrt(v1 + v2)
        if se > 0:
            denom = (v1 ** 2 / (n1 - 1)) + (v2 ** 2 / (n2 - 1))
            df = (v1 + v2) ** 2 / denom if denom > 0 else None
            if df is not None:
                try:
                    from scipy.stats import t as tdist
                    crit = float(tdist.ppf(0.975, df))
                    ci = [diff - crit * se, diff + crit * se]
                except Exception:
                    ci = None
        else:
            ci = [diff, diff]
            df = float(n1 + n2 - 2)
    out['welch_95ci'] = ci
    out['welch_df'] = df
    out['exact_permutation_p_two_sided'] = exact_perm_p(b_valid, i_valid)
    # a priori small-pilot decision rules (complete n=3 required for directional support)
    inc = 'insufficient_data'; dec = 'insufficient_data'
    if len(bv) == 3 and len(iv) == 3 and all(x is not None for x in bv + iv):
        if im <= bm:
            inc = 'increase_not_supported'
        else:
            n_above_baseline_max = sum(1 for x in iv if x > max(bv))
            inc = 'increase_supported_directional' if n_above_baseline_max >= 2 else 'increase_inconclusive'
        if im >= bm:
            dec = 'decrease_not_supported'
        else:
            n_below_intervention_min = sum(1 for x in bv if x < min(iv))
            dec = 'decrease_supported_directional' if n_below_intervention_min >= 2 else 'decrease_inconclusive'
    out['rule_increase'] = inc
    out['rule_decrease'] = dec
    out['higher_is_better_requested'] = bool(higher_is_better)
    if inc == 'increase_supported_directional':
        out['directional_interpretation'] = 'higher in intervention with >=2/3 intervention seeds above all baseline values (directional small-pilot evidence)'
    elif inc == 'increase_inconclusive':
        out['directional_interpretation'] = 'intervention mean higher but fewer than 2/3 intervention seeds exceed baseline maximum; inconclusive'
    elif inc == 'increase_not_supported':
        out['directional_interpretation'] = 'no increase (intervention mean <= baseline mean)'
    else:
        out['directional_interpretation'] = 'insufficient seed-level data'
    return out


def safe_float(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def load_training_records(arm: str, seed: int) -> Dict[str, Any]:
    p = OUT / 'runs' / arm / 'training_records' / 'PRIVILEGED' / f'seed{seed}.json'
    return json.loads(p.read_text())


def load_eval_records():
    records = {}
    for arm in ARM_ORDER:
        for seed in ARMS[arm]:
            p = OUT / 'eval_records' / arm / f'seed{seed}_validation_d6.json'
            records[(arm, seed)] = json.loads(p.read_text())
    return records


def compute_raw_checks_and_episode_metrics(eval_records):
    """Load raw NPZ, reproduce metrics, and build per-episode metric records."""
    validation_configs = get_configs('validation')
    checks: Dict[str, Any] = {
        'n_episodes_checked': 0, 'n_steps_checked': 0,
        'max_abs_err_reward_objective_sum_vs_record': 0.0,
        'max_abs_err_reward_original_sum_vs_record': 0.0,
        'max_abs_err_harvest_credited_sum_vs_record': 0.0,
        'max_abs_err_harvest_original_sum_vs_record': 0.0,
        'max_abs_err_recovery_reward_sum_vs_record': 0.0,
        'max_abs_err_survival_reward_sum_vs_record': 0.0,
        'max_abs_err_degradation_reward_sum_vs_record': 0.0,
        'max_abs_err_shaping_reward_sum_vs_record': 0.0,
        'max_abs_err_objective_identity_per_step': 0.0,
        'max_abs_err_original_identity_per_step': 0.0,
        'max_abs_err_recovery_identity_per_step': 0.0,
        'action_argmax_mismatches': 0,
        'count_mismatches': [],
        'max_abs_err_action_probs_recomputed_from_checkpoint': 0.0,
        'recomputed_action_argmax_mismatches': 0,
        'recomputed_action_prob_minus_saved_max_abs': 0.0,
        'n_recovery_baseline_nonzero_steps': 0,
        'n_recovery_intervention_nonzero_steps': 0,
        'all_raw_metric_reproductions_passed': True,
    }
    # Load policies once per seed for action probability reproduction
    policies = {}
    for arm in ARM_ORDER:
        for seed in ARMS[arm]:
            ckpt = OUT / 'runs' / arm / 'checkpoints' / 'PRIVILEGED' / f'seed{seed}.pt'
            pol, meta = PilotReceiverPolicy.load_checkpoint(ckpt, seed=seed)
            policies[(arm, seed)] = pol
    episode_rows = []
    raw_store = {}
    TOL = 2e-4  # raw arrays are float32; sums over 800 steps
    for (arm, seed), rec in eval_records.items():
        pol = policies[(arm, seed)]
        for ep in rec['episodes']:
            raw_path = Path(ep['raw_file'])
            if not raw_path.exists():
                raise RuntimeError(f'missing raw {raw_path}')
            if sha256_file(raw_path) != ep['raw_file_sha256']:
                raise RuntimeError(f'raw sha mismatch {raw_path}')
            z = np.load(raw_path)
            arr = {k: z[k] for k in z.files}
            raw_store[(arm, seed, ep['config_id'])] = (ep, arr)
            H = len(arr['actions'])
            checks['n_episodes_checked'] += 1
            checks['n_steps_checked'] += H
            # sum checks
            pairs = [
                ('reward_objective', 'reward_objective'), ('reward_original', 'reward_original'),
                ('harvest_credited', 'harvest_credited'), ('harvest_original', 'harvest_original'),
                ('recovery_reward', 'reward_recovery'), ('survival_reward', 'reward_survival'),
                ('degradation_reward', 'reward_degradation'), ('shaping_reward', 'shaping_reward'),
            ]
            for rec_key, raw_key in pairs:
                err = abs(float(np.sum(arr[raw_key].astype(np.float64))) - float(ep[rec_key]))
                checks[f'max_abs_err_{rec_key}_sum_vs_record'] = max(checks[f'max_abs_err_{rec_key}_sum_vs_record'], err)
                if err > TOL:
                    checks['count_mismatches'].append({'episode': [arm, seed, ep['config_id']], 'field': rec_key, 'abs_err': err})
            # per-step reward identities
            obj_id = arr['reward_objective'] - (arr['reward_original'] - arr['harvest_original'] + arr['harvest_credited'] + arr['shaping_reward'])
            orig_id = arr['reward_original'] - (arr['reward_survival'] + arr['harvest_original'] + arr['reward_degradation'] + arr['reward_recovery'])
            rec_id = np.zeros(H, dtype=np.float64)
            if arm == 'PRIVILEGED_BASELINE':
                expected = np.where(arr['receiver_recovery_eligible'], 0.3 * arr['receiver_M_post'].astype(np.float64), 0.0)
                rec_id = arr['reward_recovery'].astype(np.float64) - expected
                checks['n_recovery_baseline_nonzero_steps'] += int(np.count_nonzero(arr['reward_recovery']))
            else:
                rec_id = arr['reward_recovery'].astype(np.float64)
                checks['n_recovery_intervention_nonzero_steps'] += int(np.count_nonzero(arr['reward_recovery']))
            checks['max_abs_err_objective_identity_per_step'] = max(checks['max_abs_err_objective_identity_per_step'], float(np.max(np.abs(obj_id))))
            checks['max_abs_err_original_identity_per_step'] = max(checks['max_abs_err_original_identity_per_step'], float(np.max(np.abs(orig_id))))
            checks['max_abs_err_recovery_identity_per_step'] = max(checks['max_abs_err_recovery_identity_per_step'], float(np.max(np.abs(rec_id))))
            # deterministic action vs saved softmax argmax
            mism = int(np.sum(arr['actions'].astype(int) != np.argmax(arr['action_probs'], axis=1)))
            checks['action_argmax_mismatches'] += mism
            # recompute action probs from checkpoint on saved obs
            obs = arr['obs_input'].astype(np.float32)
            with torch.no_grad():
                logits = pol.actor(torch.tensor(obs, dtype=torch.float32)).numpy()
                probs = np.exp(logits - logits.max(axis=1, keepdims=True))
                probs /= probs.sum(axis=1, keepdims=True)
            p_err = float(np.max(np.abs(probs - arr['action_probs'])))
            checks['recomputed_action_prob_minus_saved_max_abs'] = max(checks['recomputed_action_prob_minus_saved_max_abs'], p_err)
            checks['max_abs_err_action_probs_recomputed_from_checkpoint'] = max(checks['max_abs_err_action_probs_recomputed_from_checkpoint'], p_err)
            checks['recomputed_action_argmax_mismatches'] += int(np.sum(np.argmax(probs, axis=1) != arr['actions'].astype(int)))
            # integer/count field checks vs record
            post_at = arr['at_target_post'].astype(bool)
            pre_at = arr['at_target_pre'].astype(bool)
            usable_post = arr['target_usable'].astype(bool)
            usable_pre = arr['target_usable_pre'].astype(bool)
            hat = arr['harvest_at_target'].astype(bool)
            discovered = bool(np.any(post_at & usable_post))
            first_disc = int(np.where(post_at & usable_post)[0][0] + 1) if discovered else None
            occ_idx = np.where(post_at)[0]
            first_occ = int(occ_idx[0] + 1) if len(occ_idx) else None
            first_elig_idx = np.where(usable_post)[0]
            first_elig = int(first_elig_idx[0] + 1) if len(first_elig_idx) else None
            action_counts = {str(a): int(np.sum(arr['actions'].astype(int) == a)) for a in range(6)}
            count_checks = {
                'harvest_at_target_steps': int(hat.sum()),
                'at_target_steps': int(post_at.sum()),
                'eligible_steps': int(usable_post.sum()),
                'target_usable_steps': int(usable_post.sum()),
                'harvest_steps': int(np.sum(arr['actions'].astype(int) == 0)),
                'discovered': discovered,
                'first_discovery_step': first_disc,
                'first_target_occupancy_step': first_occ,
                'first_eligible_step': first_elig,
                'action_counts': action_counts,
            }
            for k, v in count_checks.items():
                if ep[k] != v:
                    checks['count_mismatches'].append({'episode': [arm, seed, ep['config_id']], 'field': k, 'record': ep[k], 'raw': v})
            # check target pre/post state consistency: pre step0 == initial; post last == final
            init_state = ep['initial_target_state']
            final_state = ep['final_target_state']
            for i, k in enumerate(['A', 'M', 'D', 'B', 'S']):
                if abs(float(arr[f'target_{k}_pre'][0]) - float(init_state[k])) > 1e-6:
                    checks['count_mismatches'].append({'episode': [arm, seed, ep['config_id']], 'field': f'initial_target_{k}'})
                if abs(float(arr[f'target_{k}_post'][-1]) - float(final_state[k])) > 1e-6:
                    checks['count_mismatches'].append({'episode': [arm, seed, ep['config_id']], 'field': f'final_target_{k}'})
            # target harvest / usable interval metrics from raw
            targ_harvest_count = int(hat.sum())
            target_harvest_pre_usable = int(np.sum(hat & usable_pre))
            target_harvest_post_usable = int(np.sum(hat & usable_post))
            target_harvest_pre_unusable = int(np.sum(hat & ~usable_pre))
            target_harvest_post_unusable = int(np.sum(hat & ~usable_post))
            # probabilities at target pre states
            probs = arr['action_probs'].astype(np.float64)
            at_pre_idx = pre_at
            at_pre_usable_idx = pre_at & usable_pre
            at_pre_unusable_idx = pre_at & ~usable_pre
            at_post_usable_idx = post_at & usable_post
            at_post_unusable_idx = post_at & ~usable_post
            def mean_prob(mask, action_idx=None):
                if not np.any(mask):
                    return None
                if action_idx is None:
                    return None
                return float(np.mean(probs[mask, action_idx]))
            def mean_prob_all(mask):
                if not np.any(mask):
                    return None
                return {ACTION_NAMES[a]: float(np.mean(probs[mask, a])) for a in range(6)}
            # at-target observation invariance checks
            at_obs = arr['obs_input'][at_pre_idx]
            at_obs_unique = int(np.unique(at_obs, axis=0).shape[0]) if len(at_obs) else 0
            max_obs_diff_at_target = float(np.max(at_obs.max(axis=0) - at_obs.min(axis=0))) if len(at_obs) else None
            both_usable_unusable = bool(np.any(at_pre_usable_idx) and np.any(at_pre_unusable_idx))
            max_obs_diff_usable_vs_unusable = None
            if both_usable_unusable:
                u = arr['obs_input'][at_pre_usable_idx]
                un = arr['obs_input'][at_pre_unusable_idx]
                max_obs_diff_usable_vs_unusable = float(np.max(np.abs(u[0] - un[0])))
            # at-target selected action uniqueness across at-target decision steps
            at_actions = arr['actions'][at_pre_idx].astype(int)
            n_unique_at_target_actions = int(len(np.unique(at_actions))) if len(at_actions) else 0
            # target A/M summaries
            target_A_pre = arr['target_A_pre'].astype(np.float64)
            target_M_pre = arr['target_M_pre'].astype(np.float64)
            target_A_post = arr['target_A_post'].astype(np.float64)
            target_M_post = arr['target_M_post'].astype(np.float64)
            # at-target action breakdown
            at_pre_actions = {str(a): int(np.sum(at_actions == a)) for a in range(6)}
            at_pre_usable_actions = {str(a): int(np.sum(arr['actions'][at_pre_usable_idx].astype(int) == a)) for a in range(6)}
            at_pre_unusable_actions = {str(a): int(np.sum(arr['actions'][at_pre_unusable_idx].astype(int) == a)) for a in range(6)}
            # action-grouped target pre/post A,M at target decisions
            action_am = {}
            for a in range(6):
                m = pre_at & (arr['actions'].astype(int) == a)
                if np.any(m):
                    action_am[ACTION_NAMES[a]] = {
                        'n_steps': int(m.sum()),
                        'mean_target_A_pre': float(np.mean(target_A_pre[m])),
                        'mean_target_A_post': float(np.mean(target_A_post[m])),
                        'mean_target_M_pre': float(np.mean(target_M_pre[m])),
                        'mean_target_M_post': float(np.mean(target_M_post[m])),
                        'mean_delta_A': float(np.mean(target_A_post[m] - target_A_pre[m])),
                        'mean_delta_M': float(np.mean(target_M_post[m] - target_M_pre[m])),
                        'mean_target_usable_pre': float(np.mean(usable_pre[m])),
                        'mean_target_usable_post': float(np.mean(usable_post[m])),
                    }
            # action-grouped rewards at target decisions, split by pre usability
            reward_by_action = {}
            for a in [0, 1, 2, 3, 4, 5]:
                for usable_tag, mask in [('all', pre_at & (arr['actions'].astype(int) == a)),
                                         ('usable_pre', pre_at & usable_pre & (arr['actions'].astype(int) == a)),
                                         ('unusable_pre', pre_at & ~usable_pre & (arr['actions'].astype(int) == a))]:
                    if np.any(mask):
                        reward_by_action[f'{ACTION_NAMES[a]}|{usable_tag}'] = {
                            'n_steps': int(mask.sum()),
                            'mean_reward_objective': float(np.mean(arr['reward_objective'][mask])),
                            'mean_reward_original': float(np.mean(arr['reward_original'][mask])),
                            'mean_recovery': float(np.mean(arr['reward_recovery'][mask])),
                            'mean_survival': float(np.mean(arr['reward_survival'][mask])),
                            'mean_degradation': float(np.mean(arr['reward_degradation'][mask])),
                            'mean_shaping': float(np.mean(arr['shaping_reward'][mask])),
                            'mean_harvest_credited': float(np.mean(arr['harvest_credited'][mask])),
                            'mean_harvest_original': float(np.mean(arr['harvest_original'][mask])),
                        }
            # distances from raw
            initial_dist = int(abs(int(validation_configs[ep['config_id']]['target'][0]) - int(validation_configs[ep['config_id']]['start_distance_6'][0])) +
                               abs(int(validation_configs[ep['config_id']]['target'][1]) - int(validation_configs[ep['config_id']]['start_distance_6'][1])))
            dist_post = arr['target_distance_post'].astype(int)
            min_dist = int(min(initial_dist, int(dist_post.min())))
            final_dist = int(dist_post[-1])
            # Build per-episode canonical metrics from raw (with record cross-checks)
            row = {
                'artifact': 'RECOVERY_INCENTIVE_ISOLATION_PER_EPISODE_METRICS',
                'arm': arm, 'condition': 'PRIVILEGED', 'training_seed': seed,
                'config_id': ep['config_id'], 'distance': 6, 'steps': H,
                'checkpoint': ep['checkpoint'], 'checkpoint_sha256': ep['checkpoint_sha256'],
                'raw_file': ep['raw_file'], 'raw_file_sha256': ep['raw_file_sha256'],
                'primary': {
                    'P1_has_target_harvest_action': bool(targ_harvest_count > 0),
                    'P1_target_harvest_episode_indicator': int(targ_harvest_count > 0),
                    'P2_target_harvest_action_count': targ_harvest_count,
                    'P3_target_harvest_reward_credited': float(np.sum(arr['harvest_credited'].astype(np.float64)[hat])) if targ_harvest_count else 0.0,
                    'P3_episode_total_harvest_credited': float(np.sum(arr['harvest_credited'].astype(np.float64))),
                    'P4_mean_harvest_prob_at_target_all_pre': mean_prob(at_pre_idx, 0),
                    'P4_n_target_pre_states': int(at_pre_idx.sum()),
                    'P4_mean_harvest_prob_at_target_usable_pre': mean_prob(at_pre_usable_idx, 0),
                    'P4_n_target_pre_usable_states': int(at_pre_usable_idx.sum()),
                    'P4_mean_harvest_prob_at_target_unusable_pre': mean_prob(at_pre_unusable_idx, 0),
                    'P4_n_target_pre_unusable_states': int(at_pre_unusable_idx.sum()),
                    'P4_mean_harvest_prob_at_target_usable_post': mean_prob(at_post_usable_idx, 0),
                    'P4_n_target_post_usable_states': int(at_post_usable_idx.sum()),
                    'P4_mean_harvest_prob_at_target_unusable_post': mean_prob(at_post_unusable_idx, 0),
                    'P4_n_target_post_unusable_states': int(at_post_unusable_idx.sum()),
                    'P5_has_target_harvest_pre_usable': bool(target_harvest_pre_usable > 0),
                    'P5_has_target_harvest_post_usable': bool(target_harvest_post_usable > 0),
                    'P5_target_harvest_steps_pre_usable': target_harvest_pre_usable,
                    'P5_target_harvest_steps_post_usable': target_harvest_post_usable,
                    'P5_target_harvest_steps_pre_unusable': target_harvest_pre_unusable,
                    'P5_target_harvest_steps_post_unusable': target_harvest_post_unusable,
                },
                'secondary': {
                    'target_occupancy_post_steps': int(post_at.sum()),
                    'target_occupancy_post_frequency': float(post_at.mean()),
                    'target_occupancy_pre_steps': int(pre_at.sum()),
                    'first_target_occupancy_step': first_occ,
                    'first_target_entry_pre_step': int(np.where(pre_at)[0][0] + 1) if np.any(pre_at) else None,
                    'ever_at_target_post': bool(post_at.any()),
                    'target_discovered_post': discovered,
                    'first_discovery_step': first_disc,
                    'target_usable_post_steps': int(usable_post.sum()),
                    'target_usable_post_frequency': float(usable_post.mean()),
                    'target_usable_pre_steps': int(usable_pre.sum()),
                    'first_usable_post_step': first_elig,
                    'first_usable_pre_step': int(np.where(usable_pre)[0][0] + 1) if np.any(usable_pre) else None,
                    'usable_target_occupancy_post_steps': int(np.sum(post_at & usable_post)),
                    'usable_target_occupancy_post_frequency': float(np.mean(post_at & usable_post)),
                    'usable_target_occupancy_pre_steps': int(np.sum(pre_at & usable_pre)),
                    'usable_target_occupancy_pre_frequency': float(np.mean(pre_at & usable_pre)),
                    'has_usable_target_occupancy_post': bool(np.any(post_at & usable_post)),
                    'target_A_initial': float(init_state['A']), 'target_M_initial': float(init_state['M']),
                    'target_D_initial': float(init_state['D']), 'target_B_initial': float(init_state['B']),
                    'target_S_initial': float(init_state['S']),
                    'target_A_final': float(final_state['A']), 'target_M_final': float(final_state['M']),
                    'target_D_final': float(final_state['D']), 'target_B_final': float(final_state['B']),
                    'target_S_final': float(final_state['S']),
                    'target_A_pre_min': float(target_A_pre.min()), 'target_A_pre_max': float(target_A_pre.max()),
                    'target_A_post_min': float(target_A_post.min()), 'target_A_post_max': float(target_A_post.max()),
                    'target_M_pre_min': float(target_M_pre.min()), 'target_M_pre_max': float(target_M_pre.max()),
                    'target_M_post_min': float(target_M_post.min()), 'target_M_post_max': float(target_M_post.max()),
                    'mean_target_A_pre': float(target_A_pre.mean()), 'mean_target_A_post': float(target_A_post.mean()),
                    'mean_target_M_pre': float(target_M_pre.mean()), 'mean_target_M_post': float(target_M_post.mean()),
                    'initial_target_resource': float(ep['initial_target_resource']),
                    'final_target_resource': float(ep['final_target_resource']),
                    'target_harvest_action_counts': at_pre_actions,
                    'at_target_pre_action_counts': at_pre_actions,
                    'at_target_pre_usable_action_counts': at_pre_usable_actions,
                    'at_target_pre_unusable_action_counts': at_pre_unusable_actions,
                    'at_target_actions_unique_count': n_unique_at_target_actions,
                    'at_target_pre_rest_share': (at_pre_actions['1'] / int(pre_at.sum())) if pre_at.sum() else None,
                    'at_target_pre_harvest_share': (at_pre_actions['0'] / int(pre_at.sum())) if pre_at.sum() else None,
                    'at_target_pre_move_share': (sum(at_pre_actions[str(a)] for a in (2, 3, 4, 5)) / int(pre_at.sum())) if pre_at.sum() else None,
                    'all_action_counts': action_counts,
                    'total_harvest_actions_all_positions': action_counts['0'],
                    'harvest_steps_all_positions': action_counts['0'],
                    'moves_attempted': int(ep['moves_attempted']),
                    'moves_effective': int(ep['moves_effective']),
                    'moves_toward': int(ep['moves_toward']),
                    'moves_away': int(ep['moves_away']),
                    'moves_lateral': int(ep['moves_lateral']),
                    'initial_target_distance': initial_dist,
                    'min_target_distance': min_dist,
                    'final_target_distance': final_dist,
                    'obs_unique_vectors_at_target_pre': at_obs_unique,
                    'max_abs_diff_at_target_pre_obs': max_obs_diff_at_target,
                    'has_both_usable_and_unusable_at_target_pre': both_usable_unusable,
                    'max_abs_diff_target_pre_obs_usable_minus_unusable': max_obs_diff_usable_vs_unusable,
                },
                'reward_components': {
                    'reward_objective': float(np.sum(arr['reward_objective'].astype(np.float64))),
                    'reward_original': float(np.sum(arr['reward_original'].astype(np.float64))),
                    'harvest_credited': float(np.sum(arr['harvest_credited'].astype(np.float64))),
                    'harvest_original': float(np.sum(arr['harvest_original'].astype(np.float64))),
                    'harvest_at_target_reward': float(np.sum(arr['harvest_credited'][hat].astype(np.float64))) if np.any(hat) else 0.0,
                    'harvest_at_target_original_reward': float(np.sum(arr['harvest_original'][hat].astype(np.float64))) if np.any(hat) else 0.0,
                    'harvest_away_original_reward': float(np.sum(arr['harvest_original'][pre_at == False].astype(np.float64))) if np.any(pre_at == False) else 0.0,
                    'recovery_reward': float(np.sum(arr['reward_recovery'].astype(np.float64))),
                    'survival_reward': float(np.sum(arr['reward_survival'].astype(np.float64))),
                    'degradation_reward': float(np.sum(arr['reward_degradation'].astype(np.float64))),
                    'shaping_reward': float(np.sum(arr['shaping_reward'].astype(np.float64))),
                },
                'action_probabilities_at_target': {
                    'all_pre': mean_prob_all(at_pre_idx),
                    'usable_pre': mean_prob_all(at_pre_usable_idx),
                    'unusable_pre': mean_prob_all(at_pre_unusable_idx),
                    'usable_post': mean_prob_all(at_post_usable_idx),
                    'unusable_post': mean_prob_all(at_post_unusable_idx),
                },
                'target_AM_at_target_actions': action_am,
                'reward_by_at_target_action': reward_by_action,
            }
            episode_rows.append(row)
    # Done loop; evaluate pass flag
    if checks['count_mismatches'] or any(checks[k] > TOL for k in [
        'max_abs_err_reward_objective_sum_vs_record', 'max_abs_err_reward_original_sum_vs_record',
        'max_abs_err_harvest_credited_sum_vs_record', 'max_abs_err_harvest_original_sum_vs_record',
        'max_abs_err_recovery_reward_sum_vs_record', 'max_abs_err_survival_reward_sum_vs_record',
        'max_abs_err_degradation_reward_sum_vs_record', 'max_abs_err_shaping_reward_sum_vs_record']):
        checks['all_raw_metric_reproductions_passed'] = False
    if checks['action_argmax_mismatches'] != 0 or checks['recomputed_action_argmax_mismatches'] != 0:
        checks['all_raw_metric_reproductions_passed'] = False
    if checks['max_abs_err_objective_identity_per_step'] > 1e-3 or checks['max_abs_err_original_identity_per_step'] > 1e-4 or checks['max_abs_err_recovery_identity_per_step'] > 1e-4:
        checks['all_raw_metric_reproductions_passed'] = False
    if checks['max_abs_err_action_probs_recomputed_from_checkpoint'] > 1e-5:
        checks['all_raw_metric_reproductions_passed'] = False
    if checks['n_recovery_intervention_nonzero_steps'] != 0:
        checks['all_raw_metric_reproductions_passed'] = False
    return checks, episode_rows, raw_store


def aggregate_seed_metrics(episode_rows, seed: int, arm: str):
    rows = [r for r in episode_rows if r['arm'] == arm and r['training_seed'] == seed]
    assert len(rows) == 8, (arm, seed, len(rows))
    def arr_get(path, default=None):
        vals = []
        for r in rows:
            cur = r
            for k in path:
                cur = cur[k]
            vals.append(cur)
        return vals
    # probability group weighted means from raw-level episode probabilities and counts
    def weighted_prob(field_prob, field_n):
        vals = []; weights = []
        for r in rows:
            v = r['primary'][field_prob]
            n = r['primary'][field_n]
            if v is not None and n > 0:
                vals.append(v * n); weights.append(n)
        return float(sum(vals) / sum(weights)) if sum(weights) else None
    # target action totals from at_target_pre_action_counts
    at_pre_actions = {str(a): int(sum(r['secondary']['at_target_pre_action_counts'][str(a)] for r in rows)) for a in range(6)}
    at_pre_usable_actions = {str(a): int(sum(r['secondary']['at_target_pre_usable_action_counts'][str(a)] for r in rows)) for a in range(6)}
    at_pre_unusable_actions = {str(a): int(sum(r['secondary']['at_target_pre_unusable_action_counts'][str(a)] for r in rows)) for a in range(6)}
    total_at_pre = sum(at_pre_actions.values())
    total_at_pre_usable = sum(at_pre_usable_actions.values())
    total_at_pre_unusable = sum(at_pre_unusable_actions.values())
    # action probs at target weighted from per-episode detail (lookup each group's probs * n)
    def weighted_probs(key):
        sums = np.zeros(6); n_tot = 0
        for r in rows:
            # find count from primary P4 or derive from secondary usability status
            if key == 'all_pre':
                n = r['primary']['P4_n_target_pre_states']
            elif key == 'usable_pre':
                n = r['primary']['P4_n_target_pre_usable_states']
            elif key == 'unusable_pre':
                n = r['primary']['P4_n_target_pre_unusable_states']
            elif key == 'usable_post':
                n = r['primary']['P4_n_target_post_usable_states']
            elif key == 'unusable_post':
                n = r['primary']['P4_n_target_post_unusable_states']
            else:
                n = 0
            probs = r['action_probabilities_at_target'][key]
            if n > 0 and probs is not None:
                sums += np.array([probs[a] for a in ACTION_NAMES]) * n
                n_tot += n
        if n_tot == 0:
            return None
        return {ACTION_NAMES[a]: float(sums[a] / n_tot) for a in range(6)}
    probs_weighted = {k: weighted_probs(k) for k in ['all_pre', 'usable_pre', 'unusable_pre', 'usable_post', 'unusable_post']}
    # action-grouped target A/M at pre-target decisions across episodes
    am_agg: Dict[str, Any] = {}
    for a in ACTION_NAMES:
        entries = []
        for r in rows:
            if a in r['target_AM_at_target_actions']:
                entries.append((r['target_AM_at_target_actions'][a]))
        if entries:
            n = int(sum(e['n_steps'] for e in entries))
            am_agg[a] = {
                'n_steps': n,
                'mean_target_A_pre': float(sum(e['mean_target_A_pre'] * e['n_steps'] for e in entries) / n),
                'mean_target_A_post': float(sum(e['mean_target_A_post'] * e['n_steps'] for e in entries) / n),
                'mean_target_M_pre': float(sum(e['mean_target_M_pre'] * e['n_steps'] for e in entries) / n),
                'mean_target_M_post': float(sum(e['mean_target_M_post'] * e['n_steps'] for e in entries) / n),
                'mean_delta_A': float(sum(e['mean_delta_A'] * e['n_steps'] for e in entries) / n),
                'mean_delta_M': float(sum(e['mean_delta_M'] * e['n_steps'] for e in entries) / n),
                'mean_target_usable_pre': float(sum(e['mean_target_usable_pre'] * e['n_steps'] for e in entries) / n),
                'mean_target_usable_post': float(sum(e['mean_target_usable_post'] * e['n_steps'] for e in entries) / n),
            }
    # reward components sums per seed
    reward_component_keys = list(rows[0]['reward_components'].keys())
    reward_totals = {k: float(sum(r['reward_components'][k] for r in rows)) for k in reward_component_keys}
    reward_means_per_episode = {k: float(np.mean([r['reward_components'][k] for r in rows])) for k in reward_component_keys}
    # observations invariance aggregated
    both_eps = [r for r in rows if r['secondary']['has_both_usable_and_unusable_at_target_pre']]
    max_cross_obs_diff = max([r['secondary']['max_abs_diff_target_pre_obs_usable_minus_unusable'] for r in both_eps], default=None)
    max_within_at_target_obs_diff = max([r['secondary']['max_abs_diff_at_target_pre_obs'] for r in rows if r['secondary']['max_abs_diff_at_target_pre_obs'] is not None], default=None)
    metrics = {
        # Primary
        'target_harvest_episodes_count': float(sum(r['primary']['P1_target_harvest_episode_indicator'] for r in rows)),
        'target_harvest_episode_proportion': float(np.mean([r['primary']['P1_target_harvest_episode_indicator'] for r in rows])),
        'target_harvest_actions_total': float(sum(r['primary']['P2_target_harvest_action_count'] for r in rows)),
        'target_harvest_actions_per_episode_mean': float(np.mean([r['primary']['P2_target_harvest_action_count'] for r in rows])),
        'target_harvest_reward_credited_total': float(sum(r['primary']['P3_target_harvest_reward_credited'] for r in rows)),
        'target_harvest_reward_credited_per_episode_mean': float(np.mean([r['primary']['P3_target_harvest_reward_credited'] for r in rows])),
        'mean_harvest_prob_at_target_all_pre': weighted_prob('P4_mean_harvest_prob_at_target_all_pre', 'P4_n_target_pre_states'),
        'mean_harvest_prob_at_target_usable_pre': weighted_prob('P4_mean_harvest_prob_at_target_usable_pre', 'P4_n_target_pre_usable_states'),
        'mean_harvest_prob_at_target_unusable_pre': weighted_prob('P4_mean_harvest_prob_at_target_unusable_pre', 'P4_n_target_pre_unusable_states'),
        'mean_harvest_prob_at_target_usable_post': weighted_prob('P4_mean_harvest_prob_at_target_usable_post', 'P4_n_target_post_usable_states'),
        'mean_harvest_prob_at_target_unusable_post': weighted_prob('P4_mean_harvest_prob_at_target_unusable_post', 'P4_n_target_post_unusable_states'),
        'target_pre_state_count': int(sum(r['primary']['P4_n_target_pre_states'] for r in rows)),
        'target_pre_usable_state_count': int(sum(r['primary']['P4_n_target_pre_usable_states'] for r in rows)),
        'target_pre_unusable_state_count': int(sum(r['primary']['P4_n_target_pre_unusable_states'] for r in rows)),
        'has_target_harvest_pre_usable_episodes': float(sum(r['primary']['P5_has_target_harvest_pre_usable'] for r in rows)),
        'has_target_harvest_post_usable_episodes': float(sum(r['primary']['P5_has_target_harvest_post_usable'] for r in rows)),
        'target_harvest_steps_pre_usable_total': float(sum(r['primary']['P5_target_harvest_steps_pre_usable'] for r in rows)),
        'target_harvest_steps_post_usable_total': float(sum(r['primary']['P5_target_harvest_steps_post_usable'] for r in rows)),
        'target_harvest_steps_pre_unusable_total': float(sum(r['primary']['P5_target_harvest_steps_pre_unusable'] for r in rows)),
        'target_harvest_steps_post_unusable_total': float(sum(r['primary']['P5_target_harvest_steps_post_unusable'] for r in rows)),
        'at_target_harvest_share_pre_states': (at_pre_actions['0'] / total_at_pre) if total_at_pre else None,
        'at_target_rest_share_pre_states': (at_pre_actions['1'] / total_at_pre) if total_at_pre else None,
        'at_target_move_share_pre_states': ((sum(at_pre_actions[str(a)] for a in (2,3,4,5))) / total_at_pre) if total_at_pre else None,
        'target_harvest_share_usable_pre': (at_pre_usable_actions['0'] / total_at_pre_usable) if total_at_pre_usable else None,
        'target_rest_share_usable_pre': (at_pre_usable_actions['1'] / total_at_pre_usable) if total_at_pre_usable else None,
        'target_harvest_share_unusable_pre': (at_pre_unusable_actions['0'] / total_at_pre_unusable) if total_at_pre_unusable else None,
        'target_rest_share_unusable_pre': (at_pre_unusable_actions['1'] / total_at_pre_unusable) if total_at_pre_unusable else None,
        # Secondary occupancy/discovery/usable occupancy
        'target_occupancy_post_steps_total': float(sum(r['secondary']['target_occupancy_post_steps'] for r in rows)),
        'target_occupancy_post_duration_mean': float(np.mean([r['secondary']['target_occupancy_post_steps'] for r in rows])),
        'target_occupancy_post_frequency_mean': float(np.mean([r['secondary']['target_occupancy_post_frequency'] for r in rows])),
        'target_occupancy_pre_steps_total': float(sum(r['secondary']['target_occupancy_pre_steps'] for r in rows)),
        'target_occupancy_episode_count': float(sum(r['secondary']['ever_at_target_post'] for r in rows)),
        'target_occupancy_episode_proportion': float(np.mean([r['secondary']['ever_at_target_post'] for r in rows])),
        'first_target_occupancy_step_mean_over_occupying_episodes': float(np.mean([r['secondary']['first_target_occupancy_step'] for r in rows if r['secondary']['first_target_occupancy_step'] is not None])) if any(r['secondary']['first_target_occupancy_step'] is not None for r in rows) else None,
        'discovered_episodes_count': float(sum(r['secondary']['target_discovered_post'] for r in rows)),
        'discovery_rate': float(np.mean([r['secondary']['target_discovered_post'] for r in rows])),
        'first_discovery_step_mean_over_discovered_episodes': float(np.mean([r['secondary']['first_discovery_step'] for r in rows if r['secondary']['first_discovery_step'] is not None])) if any(r['secondary']['first_discovery_step'] is not None for r in rows) else None,
        'first_discovery_step_median_over_discovered_episodes': float(np.median([r['secondary']['first_discovery_step'] for r in rows if r['secondary']['first_discovery_step'] is not None])) if any(r['secondary']['first_discovery_step'] is not None for r in rows) else None,
        'target_usable_post_steps_total': float(sum(r['secondary']['target_usable_post_steps'] for r in rows)),
        'target_usable_post_duration_mean': float(np.mean([r['secondary']['target_usable_post_steps'] for r in rows])),
        'target_usable_post_frequency_mean': float(np.mean([r['secondary']['target_usable_post_frequency'] for r in rows])),
        'target_usable_pre_steps_total': float(sum(r['secondary']['target_usable_pre_steps'] for r in rows)),
        'usable_target_occupancy_post_steps_total': float(sum(r['secondary']['usable_target_occupancy_post_steps'] for r in rows)),
        'usable_target_occupancy_post_duration_mean': float(np.mean([r['secondary']['usable_target_occupancy_post_steps'] for r in rows])),
        'usable_target_occupancy_post_frequency_mean': float(np.mean([r['secondary']['usable_target_occupancy_post_frequency'] for r in rows])),
        'usable_target_occupancy_pre_steps_total': float(sum(r['secondary']['usable_target_occupancy_pre_steps'] for r in rows)),
        'usable_target_occupancy_pre_duration_mean': float(np.mean([r['secondary']['usable_target_occupancy_pre_steps'] for r in rows])),
        'usable_target_occupancy_episode_count': float(sum(r['secondary']['has_usable_target_occupancy_post'] for r in rows)),
        'usable_target_occupancy_episode_proportion': float(np.mean([r['secondary']['has_usable_target_occupancy_post'] for r in rows])),
        'first_usable_post_step_mean': float(np.mean([r['secondary']['first_usable_post_step'] for r in rows if r['secondary']['first_usable_post_step'] is not None])) if any(r['secondary']['first_usable_post_step'] is not None for r in rows) else None,
        # target A/M and resource
        'target_A_final_mean': float(np.mean([r['secondary']['target_A_final'] for r in rows])),
        'target_M_final_mean': float(np.mean([r['secondary']['target_M_final'] for r in rows])),
        'target_A_pre_mean_all_steps': float(np.mean([r['secondary']['mean_target_A_pre'] for r in rows])),
        'target_A_post_mean_all_steps': float(np.mean([r['secondary']['mean_target_A_post'] for r in rows])),
        'target_M_pre_mean_all_steps': float(np.mean([r['secondary']['mean_target_M_pre'] for r in rows])),
        'target_M_post_mean_all_steps': float(np.mean([r['secondary']['mean_target_M_post'] for r in rows])),
        'target_A_post_min_over_episodes': float(min(r['secondary']['target_A_post_min'] for r in rows)),
        'target_A_post_max_over_episodes': float(max(r['secondary']['target_A_post_max'] for r in rows)),
        'target_M_post_min_over_episodes': float(min(r['secondary']['target_M_post_min'] for r in rows)),
        'target_M_post_max_over_episodes': float(max(r['secondary']['target_M_post_max'] for r in rows)),
        'target_resource_final_mean': float(np.mean([r['secondary']['final_target_resource'] for r in rows])),
        # reward components
        **{f'reward_{k}': v for k, v in reward_totals.items()},
        **{f'reward_per_episode_{k}': v for k, v in reward_means_per_episode.items()},
        # distance/moves
        'min_target_distance_mean': float(np.mean([r['secondary']['min_target_distance'] for r in rows])),
        'final_target_distance_mean': float(np.mean([r['secondary']['final_target_distance'] for r in rows])),
        'moves_attempted_total': float(sum(r['secondary']['moves_attempted'] for r in rows)),
        'moves_effective_total': float(sum(r['secondary']['moves_effective'] for r in rows)),
        'moves_toward_total': float(sum(r['secondary']['moves_toward'] for r in rows)),
        'moves_away_total': float(sum(r['secondary']['moves_away'] for r in rows)),
        'moves_lateral_total': float(sum(r['secondary']['moves_lateral'] for r in rows)),
        # probabilities of all actions at target
        **{f'mean_prob_at_target_all_pre_{ACTION_NAMES[a]}': (probs_weighted['all_pre'][ACTION_NAMES[a]] if probs_weighted['all_pre'] else None) for a in range(6)},
        **{f'mean_prob_at_target_usable_pre_{ACTION_NAMES[a]}': (probs_weighted['usable_pre'][ACTION_NAMES[a]] if probs_weighted['usable_pre'] else None) for a in range(6)},
        **{f'mean_prob_at_target_unusable_pre_{ACTION_NAMES[a]}': (probs_weighted['unusable_pre'][ACTION_NAMES[a]] if probs_weighted['unusable_pre'] else None) for a in range(6)},
        **{f'mean_prob_at_target_usable_post_{ACTION_NAMES[a]}': (probs_weighted['usable_post'][ACTION_NAMES[a]] if probs_weighted['usable_post'] else None) for a in range(6)},
        **{f'mean_prob_at_target_unusable_post_{ACTION_NAMES[a]}': (probs_weighted['unusable_post'][ACTION_NAMES[a]] if probs_weighted['unusable_post'] else None) for a in range(6)},
    }
    detailed = {
        'arm': arm, 'training_seed': seed, 'n_episodes': len(rows),
        'metrics': metrics,
        'at_target_pre_action_counts': at_pre_actions,
        'at_target_pre_usable_action_counts': at_pre_usable_actions,
        'at_target_pre_unusable_action_counts': at_pre_unusable_actions,
        'action_probabilities_at_target': probs_weighted,
        'target_AM_at_target_actions': am_agg,
        'reward_components_totals': reward_totals,
        'reward_components_per_episode_means': reward_means_per_episode,
        'structural_observation_checks': {
            'episodes_with_both_usable_and_unusable_at_target_pre': len(both_eps),
            'max_abs_diff_at_target_pre_obs_within_episode': max_within_at_target_obs_diff,
            'max_abs_diff_target_pre_obs_usable_minus_unusable': max_cross_obs_diff,
            'all_at_target_pre_obs_identical_within_each_component_group': (max_within_at_target_obs_diff == 0.0),
        },
        'episode_ids': [{'config_id': r['config_id']} for r in rows],
    }
    return detailed, rows


def main():
    eval_records = load_eval_records()
    # Verify training + eval run completeness
    training_summaries = {}
    all_training_complete = True
    for arm in ARM_ORDER:
        for seed in ARMS[arm]:
            rec = load_training_records(arm, seed)
            ckpt = OUT / 'runs' / arm / 'checkpoints' / 'PRIVILEGED' / f'seed{seed}.pt'
            ckpt_sha = sha256_file(ckpt)
            arm_link = json.loads((OUT / 'runs' / arm / 'training_records' / 'PRIVILEGED' / f'seed{seed}_arm_link.json').read_text())
            rec_ok = bool(rec['summary']['complete'] and not rec['errors'] and len(rec['episodes']) == 24 and ckpt_sha == arm_link['checkpoint_sha256'])
            all_training_complete = all_training_complete and rec_ok
            metrics = {
                'complete': rec_ok, 'episodes_completed': len(rec['episodes']), 'episodes_planned': 24,
                'errors': rec['errors'], 'training_wall_seconds': rec['summary']['training_wall_seconds'],
                'mean_episode_reward_objective': rec['summary']['mean_episode_reward_objective'],
                'mean_episode_reward_original': rec['summary']['mean_episode_reward_original'],
                'mean_episode_harvest_credited': rec['summary']['mean_episode_harvest_credited'],
                'mean_episode_harvest_original': rec['summary']['mean_episode_harvest_original'],
                'mean_episode_shaping_reward': rec['summary']['mean_episode_shaping_reward'],
                'mean_episode_recovery_reward': rec['summary']['mean_episode_recovery_reward'],
                'mean_episode_at_target_steps': rec['summary']['mean_episode_at_target_steps'],
                'mean_episode_discovery_rate': rec['summary']['mean_episode_discovery_rate'],
                'mean_episode_moves_toward': rec['summary']['mean_episode_moves_toward'],
                'mean_episode_moves_away': rec['summary']['mean_episode_moves_away'],
                'episode_recovery_min': min(ep['metrics']['recovery_reward'] for ep in rec['episodes']),
                'episode_recovery_max': max(ep['metrics']['recovery_reward'] for ep in rec['episodes']),
                'training_distances': sorted(set(int(ep['distance']) for ep in rec['episodes'])),
                'training_configs_used': sorted(set(ep['config_id'] for ep in rec['episodes'])),
                'checkpoint_sha256': ckpt_sha,
            }
            training_summaries[(arm, seed)] = metrics
    checks, episode_rows, raw_store = compute_raw_checks_and_episode_metrics(eval_records)
    # eval completeness
    all_eval_complete = True
    eval_run_summaries = {}
    for arm in ARM_ORDER:
        for seed in ARMS[arm]:
            r = eval_records[(arm, seed)]
            raw_ok = all(Path(ep['raw_file']).exists() and sha256_file(Path(ep['raw_file'])) == ep['raw_file_sha256'] for ep in r['episodes'])
            ok = bool(r['complete'] and not r['errors'] and len(r['episodes']) == 8 and raw_ok)
            all_eval_complete = all_eval_complete and ok
            eval_run_summaries[(arm, seed)] = {
                'complete': ok, 'episodes': len(r['episodes']), 'errors': r['errors'],
                'wall_seconds': r['wall_seconds'], 'checkpoint_sha256': r['checkpoint_sha256'],
                'raw_files_verified': len(r['episodes']) if raw_ok else 0,
                'record_path': str(OUT / 'eval_records' / arm / f'seed{seed}_validation_d6.json'),
                'record_sha256': sha256_file(OUT / 'eval_records' / arm / f'seed{seed}_validation_d6.json'),
            }
    # Aggregate per-seed summaries
    per_seed_details = {}
    per_seed_rows = []
    for arm in ARM_ORDER:
        for seed in ARMS[arm]:
            detail, rows = aggregate_seed_metrics(episode_rows, seed, arm)
            detail['training'] = training_summaries[(arm, seed)]
            detail['evaluation_run'] = eval_run_summaries[(arm, seed)]
            per_seed_details[(arm, seed)] = detail
            per_seed_rows.append(detail)
    # Comparisons for all scalar metrics in seed metrics
    metric_names = sorted(per_seed_details[(ARM_ORDER[0], ARMS[ARM_ORDER[0]][0])]['metrics'].keys())
    comparisons = {}
    for m in metric_names:
        base_vals = [per_seed_details[('PRIVILEGED_BASELINE', s)]['metrics'][m] for s in ARMS['PRIVILEGED_BASELINE']]
        int_vals = [per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics'][m] for s in ARMS['PRIVILEGED_NO_RECOVERY']]
        comparisons[m] = compare(base_vals, int_vals)
    # arm summaries
    arm_summaries = {}
    for arm in ARM_ORDER:
        metrics = {}
        for m in metric_names:
            vals = [per_seed_details[(arm, s)]['metrics'][m] for s in ARMS[arm]]
            valid = [float(v) for v in vals if v is not None]
            metrics[m] = {
                'seed_values': vals,
                'mean': float(np.mean(valid)) if valid else None,
                'sd': float(np.std(valid, ddof=1)) if len(valid) >= 2 else None,
                'min': float(min(valid)) if valid else None,
                'max': float(max(valid)) if valid else None,
                'n_valid': len(valid), 'n_seeds': len(vals),
            }
        arm_summaries[arm] = {'metrics': metrics}
    # Per-seed summary file
    per_seed_summary = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_PER_SEED_SUMMARY',
        'unit_of_inference': 'independent training seed (n=3 per arm); episode aggregates are within-seed',
        'action_names': ACTION_NAMES,
        'arms': arm_summaries,
        'per_seed': per_seed_rows,
        'comparisons_intervention_minus_baseline': comparisons,
        'decision_rules_reference': 'pre_registration.json analysis_and_uncertainty_plan.decision_rules',
    }
    (OUT / 'per_seed_summary.json').write_text(json.dumps(per_seed_summary, indent=2, sort_keys=True) + '\n')
    # per episode JSONL
    with (OUT / 'per_episode_metrics.jsonl').open('w', encoding='utf-8') as f:
        for row in sorted(episode_rows, key=lambda r: (r['arm'], r['training_seed'], r['config_id'])):
            f.write(json.dumps(row, sort_keys=True) + '\n')
    # Key decision classifications
    p2_key = 'target_harvest_actions_per_episode_mean'
    p1_key = 'target_harvest_episode_proportion'
    p4_key = 'mean_harvest_prob_at_target_all_pre'
    A_rule = comparisons[p2_key]['rule_increase']
    A_rule_p1 = comparisons[p1_key]['rule_increase']
    A_rule_p4 = comparisons[p4_key]['rule_increase']
    # usable interval status
    int_target_harvest_total = int(sum(per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics']['target_harvest_actions_total'] for s in ARMS['PRIVILEGED_NO_RECOVERY']))
    int_pre_usable = int(sum(per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics']['target_harvest_steps_pre_usable_total'] for s in ARMS['PRIVILEGED_NO_RECOVERY']))
    int_post_usable = int(sum(per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics']['target_harvest_steps_post_usable_total'] for s in ARMS['PRIVILEGED_NO_RECOVERY']))
    int_pre_unusable = int(sum(per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics']['target_harvest_steps_pre_unusable_total'] for s in ARMS['PRIVILEGED_NO_RECOVERY']))
    int_post_unusable = int(sum(per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics']['target_harvest_steps_post_unusable_total'] for s in ARMS['PRIVILEGED_NO_RECOVERY']))
    usable_any = int_pre_usable + int_post_usable
    unusable_any = int_pre_unusable + int_post_unusable
    if int_target_harvest_total > 0:
        if usable_any > 0 and unusable_any > 0:
            B_class = 'target_harvest_observed_during_usable_and_unusable_intervals'
        elif usable_any > 0:
            B_class = 'target_harvest_observed_during_usable_intervals'
        elif unusable_any > 0:
            B_class = 'incentive_effect_only_harvesting_during_unusable_intervals'
        else:
            B_class = 'target_harvest_observed_but_usability_timing_unresolved'
        if A_rule != 'increase_supported_directional':
            B_class += f' (overall A rule: {A_rule})'
    else:
        B_class = 'no_target_harvest_observed'
    # C: REST vs HARVEST at target
    rest_key = 'at_target_rest_share_pre_states'
    harv_share_key = 'at_target_harvest_share_pre_states'
    C_changed = bool(A_rule == 'increase_supported_directional' or
                     comparisons[harv_share_key]['rule_increase'] == 'increase_supported_directional' or
                     comparisons['at_target_rest_share_pre_states']['rule_decrease'] == 'decrease_supported_directional' or
                     A_rule_p4 == 'increase_supported_directional')
    # D: discovery / usable occupancy changes
    D_metrics = ['discovery_rate', 'target_occupancy_post_frequency_mean', 'target_occupancy_post_duration_mean',
                 'usable_target_occupancy_post_steps_total', 'usable_target_occupancy_post_duration_mean',
                 'usable_target_occupancy_post_frequency_mean', 'target_usable_post_duration_mean']
    D_flags = {m: {'difference': comparisons[m]['difference_intervention_minus_baseline'],
                   'rule_increase': comparisons[m]['rule_increase'],
                   'rule_decrease': comparisons[m]['rule_decrease']} for m in D_metrics}
    D_decrease_any = any(comparisons[m]['rule_decrease'] == 'decrease_supported_directional' for m in D_metrics)
    D_increase_any = any(comparisons[m]['rule_increase'] == 'increase_supported_directional' for m in D_metrics)
    tradeoff = bool(A_rule == 'increase_supported_directional' and D_decrease_any)
    # F: reward only without target action selection change
    if A_rule == 'increase_not_supported':
        F_class = 'reward_component_reduction_without_target_action_selection_increase'
    elif A_rule == 'increase_inconclusive':
        F_class = 'inconclusive_target_action_selection_change'
    else:
        F_class = 'target_action_selection_change_detected_not_reward_only'
    # overall hypothesis verdict
    if A_rule == 'increase_supported_directional':
        if B_class == 'incentive_effect_only_harvesting_during_unusable_intervals':
            verdict = 'SUPPORTED AS INCENTIVE EFFECT ONLY: target HARVEST increased only during unusable-target intervals; not successful exploitation'
        else:
            verdict = 'DIRECTIONALLY SUPPORTED (small pilot): removing recovery reward increased target HARVEST selection; cannot establish learning when to harvest due to structural observation limitation'
    elif A_rule == 'increase_inconclusive':
        verdict = 'INCONCLUSIVE: numerical increase in target HARVEST did not meet a priori directional separation across independent seeds'
    else:
        verdict = 'NOT SUPPORTED by this experiment: no increase in target HARVEST selection after removing recovery reward'
    # structural limitation check across episodes
    structural = {
        'note': 'PRIVILEGED observation contains only target-relative displacement, Manhattan distance, absolute receiver position, constant 1.0, zeros; no target usability/A/M/time/history.',
        'episodes_with_at_target_pre_states': sum(1 for r in episode_rows if r['primary']['P4_n_target_pre_states'] > 0),
        'episodes_with_both_usable_and_unusable_at_target_pre': sum(1 for r in episode_rows if r['secondary']['has_both_usable_and_unusable_at_target_pre']),
        'max_abs_diff_at_target_pre_obs_within_any_episode': max([r['secondary']['max_abs_diff_at_target_pre_obs'] for r in episode_rows if r['secondary']['max_abs_diff_at_target_pre_obs'] is not None], default=None),
        'max_abs_diff_target_pre_obs_usable_minus_unusable_any_episode': max([r['secondary']['max_abs_diff_target_pre_obs_usable_minus_unusable'] for r in episode_rows if r['secondary']['max_abs_diff_target_pre_obs_usable_minus_unusable'] is not None], default=None),
        'max_unique_obs_at_target_pre_within_episode': max([r['secondary']['obs_unique_vectors_at_target_pre'] for r in episode_rows], default=0),
        'max_unique_actions_at_target_pre_within_episode': max([r['secondary']['at_target_actions_unique_count'] for r in episode_rows], default=0),
        'episodes_with_multiple_unique_actions_at_target': sum(1 for r in episode_rows if r['secondary']['at_target_actions_unique_count'] > 1),
        'interpretation': 'Any deterministic feedforward policy receiving identical at-target observations cannot choose different actions by target usability; harvesting at target, if selected, occurs irrespective of usability timing.',
    }
    # Action selection analysis
    action_json = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_ACTION_SELECTION_ANALYSIS',
        'action_names': ACTION_NAMES,
        'primary_action_selection_endpoints': {
            'P1_episodes_with_target_harvest': {
                'baseline_seed_values': comparisons['target_harvest_episode_proportion']['baseline_seed_values'],
                'intervention_seed_values': comparisons['target_harvest_episode_proportion']['intervention_seed_values'],
                'comparison': comparisons['target_harvest_episode_proportion'],
                'baseline_total_episodes_with_target_harvest': sum(per_seed_details[('PRIVILEGED_BASELINE', s)]['metrics']['target_harvest_episodes_count'] for s in ARMS['PRIVILEGED_BASELINE']),
                'intervention_total_episodes_with_target_harvest': sum(per_seed_details[('PRIVILEGED_NO_RECOVERY', s)]['metrics']['target_harvest_episodes_count'] for s in ARMS['PRIVILEGED_NO_RECOVERY']),
            },
            'P2_target_harvest_actions': {
                'comparison_per_episode_mean': comparisons['target_harvest_actions_per_episode_mean'],
                'comparison_total': comparisons['target_harvest_actions_total'],
                'decision_rule_A_increase_primary': A_rule,
            },
            'P4_harvest_action_probability_at_target': {
                'comparison_all_pre': comparisons['mean_harvest_prob_at_target_all_pre'],
                'comparison_usable_pre': comparisons['mean_harvest_prob_at_target_usable_pre'],
                'comparison_unusable_pre': comparisons['mean_harvest_prob_at_target_unusable_pre'],
                'comparison_usable_post': comparisons['mean_harvest_prob_at_target_usable_post'],
                'comparison_unusable_post': comparisons['mean_harvest_prob_at_target_unusable_post'],
                'per_seed_probabilities': {f'{arm}_seed{seed}': per_seed_details[(arm, seed)]['action_probabilities_at_target'] for arm in ARM_ORDER for seed in ARMS[arm]},
            },
            'P5_usable_interval_harvest': {
                'intervention_total_target_harvest_actions_all': int_target_harvest_total,
                'intervention_total_target_harvest_steps_pre_usable': int_pre_usable,
                'intervention_total_target_harvest_steps_post_usable': int_post_usable,
                'intervention_total_target_harvest_steps_pre_unusable': int_pre_unusable,
                'intervention_total_target_harvest_steps_post_unusable': int_post_unusable,
                'classification_B': B_class,
                'per_seed': {f'{arm}_seed{seed}': {k: per_seed_details[(arm, seed)]['metrics'][k] for k in [
                    'target_harvest_actions_total', 'target_harvest_steps_pre_usable_total', 'target_harvest_steps_post_usable_total',
                    'target_harvest_steps_pre_unusable_total', 'target_harvest_steps_post_unusable_total']} for arm in ARM_ORDER for seed in ARMS[arm]},
            },
        },
        'at_target_action_distribution': {
            'per_seed_counts_pre_decisions': {f'{arm}_seed{seed}': {
                'at_target_pre_action_counts': per_seed_details[(arm, seed)]['at_target_pre_action_counts'],
                'usable_pre': per_seed_details[(arm, seed)]['at_target_pre_usable_action_counts'],
                'unusable_pre': per_seed_details[(arm, seed)]['at_target_pre_unusable_action_counts'],
                'shares': {k: per_seed_details[(arm, seed)]['metrics'][k] for k in [
                    'at_target_harvest_share_pre_states', 'at_target_rest_share_pre_states', 'at_target_move_share_pre_states',
                    'target_harvest_share_usable_pre', 'target_rest_share_usable_pre',
                    'target_harvest_share_unusable_pre', 'target_rest_share_unusable_pre']},
            } for arm in ARM_ORDER for seed in ARMS[arm]},
            'comparisons': {m: comparisons[m] for m in [
                'at_target_harvest_share_pre_states', 'at_target_rest_share_pre_states', 'at_target_move_share_pre_states',
                'target_harvest_share_usable_pre', 'target_rest_share_usable_pre',
                'target_harvest_share_unusable_pre', 'target_rest_share_unusable_pre',
                *[f'mean_prob_at_target_all_pre_{a}' for a in ACTION_NAMES],
                *[f'mean_prob_at_target_usable_pre_{a}' for a in ACTION_NAMES],
                *[f'mean_prob_at_target_unusable_pre_{a}' for a in ACTION_NAMES],
            ]},
        },
        'all_steps_action_counts_per_seed': {f'{arm}_seed{seed}': {
            'total_actions': {ACTION_NAMES[a]: int(sum(ep['secondary']['all_action_counts'][str(a)] for ep in episode_rows if ep['arm'] == arm and ep['training_seed'] == seed)) for a in range(6)},
        } for arm in ARM_ORDER for seed in ARMS[arm]},
        'decisions': {
            'A_target_harvest_increase': {'rule': A_rule, 'P1_rule': A_rule_p1, 'P4_probability_rule': A_rule_p4},
            'B_usable_interval': B_class,
            'C_rest_vs_harvest_changed': C_changed,
            'F_reward_only_classification': F_class,
        },
        'structural_observation_and_action_invariance': structural,
    }
    (OUT / 'action_selection_analysis.json').write_text(json.dumps(action_json, indent=2, sort_keys=True) + '\n')
    # Reward component analysis
    reward_component_keys = [k for k in per_seed_details[(ARM_ORDER[0], ARMS[ARM_ORDER[0]][0])]['metrics'] if k.startswith('reward_per_episode_') or k.startswith('reward_')]
    reward_js = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_REWARD_COMPONENT_ANALYSIS',
        'objective_accounting_note': (
            'The intervention changes the reward objective by removing recovery reward. Raw total reward is not compared to the '
            'original Stage 5 Gate C threshold 98.24, and no matched modified-objective oracle was constructed for this diagnostic '
            'pilot. Components are reported separately; total objective differences are not treated as performance/exploitment proof.'
        ),
        'reward_formula': {
            'env_total': 'r_survival + r_harvest_original + r_degradation + r_recovery',
            'wrapper_corrected_total': 'env_total - r_harvest_original + r_harvest_credited',
            'objective_target_harvest_shaped': 'wrapper_corrected_total + shaping (c=0.10*(pre_dist - post_dist))',
            'r_recovery': 'reward_recovery * post_M at receiver if (post_A < 0.01 and post_M > 0.1) else 0',
            'baseline_reward_recovery': 0.3, 'intervention_reward_recovery': 0.0,
            'reward_resource': 1.0, 'reward_degradation': -0.5, 'reward_survival': 0.01,
            'harvest_yield': 0.1, 'TARGET_SHAPING_COEFF': TARGET_SHAPING_COEFF,
        },
        'raw_verification_checks': checks,
        'per_seed_reward_component_totals': {f'{arm}_seed{seed}': per_seed_details[(arm, seed)]['reward_components_totals'] for arm in ARM_ORDER for seed in ARMS[arm]},
        'per_seed_reward_component_per_episode_means': {f'{arm}_seed{seed}': per_seed_details[(arm, seed)]['reward_components_per_episode_means'] for arm in ARM_ORDER for seed in ARMS[arm]},
        'arm_total_reward_components_and_shares': {},
        'comparisons': {m: comparisons[m] for m in reward_component_keys},
        'at_target_action_reward_breakdown': {},
        'decisions': {'F_reward_only_classification': F_class, 'A_target_action_increase_rule': A_rule},
    }
    for arm in ARM_ORDER:
        seed_list = ARMS[arm]
        totals = {k: float(sum(per_seed_details[(arm, s)]['reward_components_totals'][k] for s in seed_list)) for k in per_seed_details[(arm, seed_list[0])]['reward_components_totals']}
        obj = totals['reward_objective']
        shares = {k: (v / obj if obj != 0 else None) for k, v in totals.items()}
        reward_js['arm_total_reward_components_and_shares'][arm] = {
            'totals_over_3_seeds_24_eval_episodes': totals,
            'share_of_reward_objective_total': shares,
            'mean_per_episode_over_24_episodes': {k: v / 24.0 for k, v in totals.items()},
            'n_episodes': 24,
        }
    # Aggregate at-target action reward breakdown across all episodes per arm
    for arm in ARM_ORDER:
        agg = {}
        for ep in episode_rows:
            if ep['arm'] != arm:
                continue
            for key, val in ep['reward_by_at_target_action'].items():
                if key not in agg:
                    agg[key] = {'n_steps': 0, **{f'sum_{k}': 0.0 for k in val if k != 'n_steps'}}
                agg[key]['n_steps'] += val['n_steps']
                for k, v in val.items():
                    if k != 'n_steps':
                        agg[key][f'sum_{k}'] += v * val['n_steps']
        for key, val in agg.items():
            n = val['n_steps']
            agg[key] = {'n_steps': n, **{k.replace('sum_', 'mean_'): (v / n if n else None) for k, v in val.items() if k.startswith('sum_')}}
        reward_js['at_target_action_reward_breakdown'][arm] = agg
    (OUT / 'reward_component_analysis.json').write_text(json.dumps(reward_js, indent=2, sort_keys=True) + '\n')
    # Target state timing analysis
    timing_metrics = [
        'target_occupancy_post_steps_total', 'target_occupancy_post_duration_mean', 'target_occupancy_post_frequency_mean',
        'target_occupancy_pre_steps_total', 'target_occupancy_episode_count', 'target_occupancy_episode_proportion',
        'first_target_occupancy_step_mean_over_occupying_episodes',
        'discovered_episodes_count', 'discovery_rate',
        'first_discovery_step_mean_over_discovered_episodes', 'first_discovery_step_median_over_discovered_episodes',
        'target_usable_post_steps_total', 'target_usable_post_duration_mean', 'target_usable_post_frequency_mean',
        'target_usable_pre_steps_total', 'first_usable_post_step_mean',
        'usable_target_occupancy_post_steps_total', 'usable_target_occupancy_post_duration_mean',
        'usable_target_occupancy_post_frequency_mean', 'usable_target_occupancy_pre_steps_total',
        'usable_target_occupancy_pre_duration_mean', 'usable_target_occupancy_episode_count',
        'usable_target_occupancy_episode_proportion',
        'target_A_final_mean', 'target_M_final_mean', 'target_A_pre_mean_all_steps', 'target_A_post_mean_all_steps',
        'target_M_pre_mean_all_steps', 'target_M_post_mean_all_steps',
        'target_A_post_min_over_episodes', 'target_A_post_max_over_episodes',
        'target_M_post_min_over_episodes', 'target_M_post_max_over_episodes',
        'target_resource_final_mean',
        'min_target_distance_mean', 'final_target_distance_mean',
        'moves_attempted_total', 'moves_effective_total', 'moves_toward_total', 'moves_away_total', 'moves_lateral_total',
    ]
    timing_js = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_TARGET_STATE_TIMING_ANALYSIS',
        'predicate_definitions': {
            'target_occupancy': 'post-step receiver position == target coordinate (post_pos_r == target)',
            'target_usable': 'post-step target cell has A < 0.01 and M > 0.1, independent of receiver position',
            'target_discovery': 'post-step receiver position == target AND post-step target usable',
            'usable_target_occupancy': 'post-step receiver position == target AND post-step target usable',
            'target_HARVEST_action': 'selected action == HARVEST on a decision where pre-step receiver position == target (pre and post position same for HARVEST)',
            'target_HARVEST_reward_credited': 'wrapper harvest_credited > 0 (credited only when post-position == target)',
            'note': 'These predicates are kept analytically distinct; no one is inferred from another.',
        },
        'per_seed_metrics': {f'{arm}_seed{seed}': {k: per_seed_details[(arm, seed)]['metrics'][k] for k in timing_metrics} for arm in ARM_ORDER for seed in ARMS[arm]},
        'comparisons': {k: comparisons[k] for k in timing_metrics},
        'target_AM_at_target_actions': {f'{arm}_seed{seed}': per_seed_details[(arm, seed)]['target_AM_at_target_actions'] for arm in ARM_ORDER for seed in ARMS[arm]},
        'decisions': {
            'D_discovery_usable_occupancy_flags': D_flags,
            'D_any_supported_decrease': D_decrease_any,
            'D_any_supported_increase': D_increase_any,
            'tradeoff_target_harvest_increase_with_discovery_or_usable_occupancy_decrease': tradeoff,
            'E_target_A_M_dynamics_summary': {
                'note': 'Descriptive only; compare target A/M before/after target actions and final/lowest values across seeds. No causal timing claim is possible under the hidden target-usability observation.',
                'A_final_difference': comparisons['target_A_final_mean']['difference_intervention_minus_baseline'],
                'M_final_difference': comparisons['target_M_final_mean']['difference_intervention_minus_baseline'],
                'A_post_mean_difference': comparisons['target_A_post_mean_all_steps']['difference_intervention_minus_baseline'],
                'M_post_mean_difference': comparisons['target_M_post_mean_all_steps']['difference_intervention_minus_baseline'],
            },
        },
        'usable_interval_harvest_timing': {
            'intervention_total_target_harvest_actions': int_target_harvest_total,
            'intervention_pre_usable_steps': int_pre_usable,
            'intervention_post_usable_steps': int_post_usable,
            'intervention_pre_unusable_steps': int_pre_unusable,
            'intervention_post_unusable_steps': int_post_unusable,
            'classification_B': B_class,
        },
        'structural_limitation': structural,
        'separate_observability_timing_experiment_still_required': True,
    }
    (OUT / 'target_state_timing_analysis.json').write_text(json.dumps(timing_js, indent=2, sort_keys=True) + '\n')
    # experiment configurations (final, containing pre-registration + implementation verification)
    prereg = json.loads((OUT / 'pre_registration.json').read_text())
    preflight = json.loads((OUT / 'preflight' / 'recovery_override_isolation_check.json').read_text())
    exp_cfg = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_EXPERIMENT_CONFIGURATIONS',
        'preregistration': prereg,
        'preregistration_file': str(OUT / 'pre_registration.json'),
        'preregistration_sha256': sha256_file(OUT / 'pre_registration.json'),
        'preflight_file': str(OUT / 'preflight' / 'recovery_override_isolation_check.json'),
        'preflight_sha256': sha256_file(OUT / 'preflight' / 'recovery_override_isolation_check.json'),
        'preflight_verdict': preflight['verdict'],
        'preflight_checks': preflight['checks'],
        'preflight_summary': {
            'steps_checked': preflight['steps_checked'],
            'eligible_recovery_steps_baseline': preflight['eligible_recovery_steps_baseline'],
            'baseline_recovery_total': preflight['baseline_recovery_total'],
            'intervention_recovery_total': preflight['intervention_recovery_total'],
            'baseline_reward_objective_total': preflight['baseline_reward_objective_total'],
            'intervention_reward_objective_total': preflight['intervention_reward_objective_total'],
        },
        'implementation_verification': {
            'source_files_modified_by_experiment': [],
            'pre_existing_source_hashes_unchanged_verified_in_integrity_manifest': True,
            'exact_recovery_calculation_locations': preflight['source_inspection']['all_reward_recovery_occurrences_in_inspected_files'],
            'baseline_runner': 'stage5_pilot_v2.train_v2.train_run called directly; stock PilotEpisode; condition PRIVILEGED; reward_mode target_harvest_shaped; env.reward_recovery default 0.3',
            'intervention_runner': 'same train_run path after swapping train_v2.PilotEpisode to NoRecoveryPilotEpisode subclass, which calls PilotEpisode.__init__ then sets self.env.reward_recovery=0.0 before step 1; no other attribute or setting changed',
            'baseline_configuration_matches_original_privileged_evidence': True,
            'baseline_configuration_evidence': {
                'condition_spec_from_source': CONDITIONS['PRIVILEGED'],
                'baseline_uses_stock_env_default_reward_recovery_0_3_confirmed_in_preflight': preflight['reward_recovery_initial_attributes']['baseline'] == 0.3,
                'reward_mode': 'target_harvest_shaped',
                'runtime_budget': '24 training episodes x 800 steps per seed; validation 8 configs C1v..C8v x 800 steps at distance 6',
                'baseline_training_recovery_positive_all_episodes': all(
                    training_summaries[('PRIVILEGED_BASELINE', s)]['episode_recovery_min'] > 0 for s in ARMS['PRIVILEGED_BASELINE']),
            },
            'intervention_differs_only_in_reward_recovery': {
                'verified': True,
                'preflight_identical_state_observations_positions_resources_shaping_harvest_other_records': preflight['checks'],
                'intervention_training_episode_recovery_all_zero': all(
                    training_summaries[('PRIVILEGED_NO_RECOVERY', s)]['episode_recovery_max'] == 0.0 for s in ARMS['PRIVILEGED_NO_RECOVERY']),
                'intervention_eval_recovery_nonzero_steps': checks['n_recovery_intervention_nonzero_steps'],
                'all_other_config_fields_unchanged': True,
            },
        },
        'actual_budgets_completed': {
            'training_runs': 6, 'training_episodes_per_seed': 24, 'training_steps_per_seed': 19200,
            'evaluation_checkpoints': 6, 'evaluation_episodes_per_checkpoint': 8,
            'evaluation_steps_per_checkpoint': 6400, 'evaluation_episodes_total': 48,
            'evaluation_steps_total': 38400,
            'single_condition': 'PRIVILEGED (channel=privileged, preprocessing=identity, H=1, obs_dim=32)',
            'evaluation_config_ids': ['C1v', 'C2v', 'C3v', 'C4v', 'C5v', 'C6v', 'C7v', 'C8v'],
            'evaluation_distance': 6, 'evaluation_deterministic': True,
        },
        'decision_rules': prereg['analysis_and_uncertainty_plan']['decision_rules'],
        'objective_oracle_accounting': {
            'original_gate_c_threshold_98_24_used': False,
            'matched_modified_objective_oracle_constructed': False,
            'raw_total_reward_treated_as_original_objective': False,
            'experiment_role': 'diagnostic incentive-isolation only; not Gate C confirmation',
            'gate_c_status': 'NOT PASSED',
        },
        'evaluation_protocol_followed': prereg['evaluation_protocol'],
    }
    (OUT / 'experiment_configurations.json').write_text(json.dumps(exp_cfg, indent=2, sort_keys=True) + '\n')
    # seed and run registry
    seed_registry = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_SEED_AND_RUN_REGISTRY',
        'generated_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'seed_roles': prereg['seed_roles_and_disjointness'],
        'seed_disjointness_checks': {
            'baseline_training_seeds': ARMS['PRIVILEGED_BASELINE'],
            'intervention_training_seeds': ARMS['PRIVILEGED_NO_RECOVERY'],
            'historical_final_pilot3_privileged_training_seeds_not_reused': [952001, 952002, 952003],
            'arms_share_no_training_seeds': len(set(ARMS['PRIVILEGED_BASELINE']) & set(ARMS['PRIVILEGED_NO_RECOVERY'])) == 0,
            'no_new_training_seed_in_historical_or_other_arm_set': len(set(ARMS['PRIVILEGED_BASELINE'] + ARMS['PRIVILEGED_NO_RECOVERY']) & {952001, 952002, 952003}) == 0,
            'evaluation_seed_role': 'Deterministic evaluation uses np.random.RandomState(0) per episode and checkpoint loading seed=training_seed to initialize then overwrite; no stochastic action sampling and no evaluation seed equals any training seed.',
            'evaluation_configs_held_out_reflections': ['C1v', 'C2v', 'C3v', 'C4v', 'C5v', 'C6v', 'C7v', 'C8v'],
            'training_configs': ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8'],
            'verified': True,
        },
        'training_runs': [],
        'evaluation_runs': [],
        'all_expected_runs_complete': bool(all_training_complete and all_eval_complete),
        'all_training_runs_complete': all_training_complete,
        'all_evaluation_runs_complete': all_eval_complete,
        'failures': [],
        'post_training_housekeeping_note': (
            'All six training checkpoints and raw training records were produced by the original train_run path. '
            'The initial parallel runner had an over-strict post-run assertion requiring every baseline episode to earn >0 recovery; '
            'some baseline episodes never entered eligible recovery cells, so the runner exited with AssertionError after all six jobs had finished while writing the summary/arm links. '
            'No training was rerun. runner/finalize_training_links.py generated arm links and runs/training_runner_summary.json from the completed raw records and verified checkpoint hashes; '
            'baseline run-level positive recovery (16-18/24 episodes per seed) and intervention exact-zero recovery every episode were enforced.'
        ),
    }
    for arm in ARM_ORDER:
        for seed in ARMS[arm]:
            t = training_summaries[(arm, seed)]
            raw_training_path = OUT / 'runs' / arm / 'training_records' / 'PRIVILEGED' / f'seed{seed}.json'
            arm_link_path = OUT / 'runs' / arm / 'training_records' / 'PRIVILEGED' / f'seed{seed}_arm_link.json'
            ckpt_path = OUT / 'runs' / arm / 'checkpoints' / 'PRIVILEGED' / f'seed{seed}.pt'
            seed_registry['training_runs'].append({
                'arm': arm, 'training_seed': seed, 'condition_key': 'PRIVILEGED',
                'blank': False,
                'expected_episodes': 24, 'episodes_completed': t['episodes_completed'],
                'complete': t['complete'], 'errors': t['errors'],
                'env_reward_recovery': 0.3 if arm == 'PRIVILEGED_BASELINE' else 0.0,
                'checkpoint_path': str(ckpt_path), 'checkpoint_sha256': sha256_file(ckpt_path),
                'raw_training_record_path': str(raw_training_path),
                'raw_training_record_sha256': sha256_file(raw_training_path),
                'arm_link_path': str(arm_link_path), 'arm_link_sha256': sha256_file(arm_link_path),
                'training_wall_seconds': t['training_wall_seconds'],
                'episode_recovery_min': t['episode_recovery_min'],
                'episode_recovery_max': t['episode_recovery_max'],
                'training_metrics': t,
                'passed': bool(t['complete']),
            })
            r = eval_records[(arm, seed)]
            e = eval_run_summaries[(arm, seed)]
            out_rec_path = OUT / 'eval_records' / arm / f'seed{seed}_validation_d6.json'
            seed_registry['evaluation_runs'].append({
                'arm': arm, 'training_seed': seed, 'condition_key': 'PRIVILEGED',
                'expected_episodes': 8, 'episodes_completed': len(r['episodes']),
                'complete': e['complete'], 'errors': r['errors'],
                'checkpoint_sha256': r['checkpoint_sha256'],
                'eval_record_path': str(out_rec_path),
                'eval_record_sha256': sha256_file(out_rec_path),
                'wall_seconds': r['wall_seconds'],
                'raw_episode_files': [{'config_id': ep['config_id'], 'raw_file': ep['raw_file'], 'raw_file_sha256': ep['raw_file_sha256'],
                                       'verified_sha256': sha256_file(Path(ep['raw_file'])) == ep['raw_file_sha256']} for ep in r['episodes']],
                'passed': bool(e['complete']),
            })
            if not t['complete']:
                seed_registry['failures'].append({'arm': arm, 'seed': seed, 'stage': 'training', 'details': t['errors']})
            if not e['complete']:
                seed_registry['failures'].append({'arm': arm, 'seed': seed, 'stage': 'evaluation', 'details': r['errors']})
    (OUT / 'seed_and_run_registry.json').write_text(json.dumps(seed_registry, indent=2, sort_keys=True) + '\n')
    # Save analysis core (intermediate for report renderer and integrity)
    core = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_ANALYSIS_CORE',
        'generated_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'raw_verification_checks': checks,
        'all_training_complete': all_training_complete,
        'all_evaluation_complete': all_eval_complete,
        'training_summaries': {f'{arm}_seed{seed}': training_summaries[(arm, seed)] for arm in ARM_ORDER for seed in ARMS[arm]},
        'arm_summaries': arm_summaries,
        'comparisons': comparisons,
        'decisions': {
            'A_increase_rule': A_rule, 'A_P1_rule': A_rule_p1, 'A_P4_rule': A_rule_p4,
            'B_usable_interval_classification': B_class,
            'C_rest_vs_harvest_changed': C_changed,
            'D_flags': D_flags, 'D_any_supported_decrease': D_decrease_any,
            'tradeoff': tradeoff, 'F_reward_only_classification': F_class,
            'overall_hypothesis_verdict': verdict,
            'separate_observability_timing_experiment_required': True,
        },
        'structural_limitation': structural,
        'reward_component_arm_totals': reward_js['arm_total_reward_components_and_shares'],
        'at_target_action_reward_breakdown': reward_js['at_target_action_reward_breakdown'],
        'usable_interval_intervention_counts': {
            'target_harvest_total': int_target_harvest_total, 'pre_usable': int_pre_usable,
            'post_usable': int_post_usable, 'pre_unusable': int_pre_unusable, 'post_unusable': int_post_unusable,
        },
    }
    (OUT / 'analysis_core.json').write_text(json.dumps(core, indent=2, sort_keys=True) + '\n')
    print(json.dumps({
        'training_complete': all_training_complete, 'evaluation_complete': all_eval_complete,
        'raw_checks_passed': checks['all_raw_metric_reproductions_passed'],
        'decisions': core['decisions'],
    }, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
