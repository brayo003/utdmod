"""Deterministic held-out evaluation with complete raw per-step logging.

Follows stage5_pilot_v2.eval_v2.evaluate_checkpoint protocol exactly for the
six trained checkpoints, but records all reward components, action probabilities,
pre/post target state A/M/D/B/S, usability pre/post, positions, distances, and
target resource, and writes richer raw NPZ arrays.
"""
from __future__ import annotations
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import torch

HERE = Path(__file__).resolve()
WORK = next(p for p in HERE.parents if (p / 'stage5_pilot_v2').is_dir() and (p / 'preflight').is_dir())
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
OUT = HERE.parents[1]

from preflight.common import sha256_file, write_json
from stage5_pilot_v2.config import CONDITIONS
from stage5_pilot_v2.env_v2 import PilotEpisode, load_validation_snapshots
from stage5_pilot_v2.receiver_v2 import PilotReceiverPolicy
from stage5_pilot_v2.train_v2 import get_configs

MOVE_ACTIONS = (2, 3, 4, 5)
ARMS = {
    'PRIVILEGED_BASELINE': [953001, 953002, 953003],
    'PRIVILEGED_NO_RECOVERY': [954001, 954002, 954003],
}


class NoRecoveryPilotEpisode(PilotEpisode):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.env.reward_recovery = 0.0


def eval_one(arm: str, training_seed: int, config_kind: str = 'validation',
             distance: int = 6, reward_mode: str = 'target_harvest_shaped'):
    t_start = time.time()
    torch.set_num_threads(1)
    condition = 'PRIVILEGED'
    spec = CONDITIONS[condition]
    out_root = OUT / 'runs' / arm
    ckpt_path = out_root / 'checkpoints' / condition / f'seed{training_seed}.pt'
    ckpt_sha = sha256_file(ckpt_path)
    policy, meta = PilotReceiverPolicy.load_checkpoint(ckpt_path, seed=int(training_seed))
    configs = get_configs(config_kind)
    config_ids = sorted(configs)
    snaps = load_validation_snapshots(int(distance))
    episodes = []
    errors = []
    EpClass = NoRecoveryPilotEpisode if arm == 'PRIVILEGED_NO_RECOVERY' else PilotEpisode
    for cid in config_ids:
        try:
            c = configs[cid]
            target = np.array(c['target'], dtype=int)
            start = np.array(c[f'start_distance_{distance}'], dtype=int)
            ep = EpClass(c, int(distance), condition, snaps[cid],
                         np.random.RandomState(0), reward_mode=reward_mode)
            init_usable = bool(ep.target_state()[0] < 0.01 and ep.target_state()[1] > 0.1)
            initial_target_state = ep.target_state()
            initial_target_resource = ep.target_resource()
            H = 800
            obs_hist = np.zeros((H, ep.obs_dim), dtype=np.float32)
            obs_proc_hist = np.zeros((H, ep.obs_dim), dtype=np.float32)
            probs_hist = np.zeros((H, 6), dtype=np.float32)
            logits_hist = np.zeros((H, 6), dtype=np.float32)
            act_hist = np.zeros(H, dtype=np.int8)
            sender_act_hist = np.zeros(H, dtype=np.int8)
            pre_pos_r_hist = np.zeros((H, 2), dtype=np.int16)
            post_pos_r_hist = np.zeros((H, 2), dtype=np.int16)
            pre_pos_s_hist = np.zeros((H, 2), dtype=np.int16)
            post_pos_s_hist = np.zeros((H, 2), dtype=np.int16)
            rew_obj_hist = np.zeros(H, dtype=np.float32)
            rew_orig_hist = np.zeros(H, dtype=np.float32)
            harvest_cred_hist = np.zeros(H, dtype=np.float32)
            harvest_orig_hist = np.zeros(H, dtype=np.float32)
            recovery_hist = np.zeros(H, dtype=np.float32)
            survival_hist = np.zeros(H, dtype=np.float32)
            degradation_hist = np.zeros(H, dtype=np.float32)
            shaping_hist = np.zeros(H, dtype=np.float32)
            target_usable_post_hist = np.zeros(H, dtype=bool)
            target_usable_pre_hist = np.zeros(H, dtype=bool)
            at_target_post_hist = np.zeros(H, dtype=bool)
            at_target_pre_hist = np.zeros(H, dtype=bool)
            harvest_at_target_hist = np.zeros(H, dtype=bool)
            target_discovered_post_hist = np.zeros(H, dtype=bool)
            receiver_recovery_eligible_hist = np.zeros(H, dtype=bool)
            receiver_M_post_hist = np.zeros(H, dtype=np.float64)
            receiver_A_post_hist = np.zeros(H, dtype=np.float64)
            target_A_pre_hist = np.zeros(H, dtype=np.float64)
            target_M_pre_hist = np.zeros(H, dtype=np.float64)
            target_D_pre_hist = np.zeros(H, dtype=np.float64)
            target_B_pre_hist = np.zeros(H, dtype=np.float64)
            target_S_pre_hist = np.zeros(H, dtype=np.float64)
            target_A_post_hist = np.zeros(H, dtype=np.float64)
            target_M_post_hist = np.zeros(H, dtype=np.float64)
            target_D_post_hist = np.zeros(H, dtype=np.float64)
            target_B_post_hist = np.zeros(H, dtype=np.float64)
            target_S_post_hist = np.zeros(H, dtype=np.float64)
            target_resource_hist = np.zeros(H, dtype=np.float32)
            target_dist_pre_hist = np.zeros(H, dtype=np.int16)
            target_dist_post_hist = np.zeros(H, dtype=np.int16)
            action_mismatch_count = 0
            total_obj = total_orig = harvest_cred = harvest_orig = 0.0
            recovery = survival = degradation = shaping_reward = 0.0
            harvest_at_target_reward = harvest_at_target_original = 0.0
            harvest_away_original = 0.0
            harvest_steps = harvest_at_target_steps = at_target_steps = 0
            at_target_pre_steps = 0
            eligible_steps = 0
            target_usable_pre_steps = 0
            usable_target_occupancy_steps = 0
            usable_target_occupancy_pre_steps = 0
            discovered = False
            first_discovery = None
            first_target_occupancy = None
            first_eligible = None
            first_usable_pre = None
            first_target_entry_pre = None
            moves_attempted = moves_effective = moves_toward = moves_away = moves_lateral = 0
            action_counts = {int(a): 0 for a in range(6)}
            at_target_pre_action_counts = {int(a): 0 for a in range(6)}
            at_target_pre_usable_action_counts = {int(a): 0 for a in range(6)}
            at_target_pre_unusable_action_counts = {int(a): 0 for a in range(6)}
            harvest_positions = []
            at_target_harvest_probs = []
            at_target_harvest_probs_usable_pre = []
            at_target_harvest_probs_unusable_pre = []
            at_target_harvest_probs_usable_post = []
            at_target_harvest_probs_unusable_post = []
            at_target_rest_probs = []
            prev = start.copy()
            initial_distance = int(abs(start[0] - target[0]) + abs(start[1] - target[1]))
            min_distance = initial_distance
            min_distance_post = initial_distance
            for h in range(H):
                obs_raw = ep.observe()
                obs_proc = policy.preprocess(obs_raw)
                logits, probs = policy.action_probs(obs_raw)
                # Exact original evaluation call: deterministic argmax action.
                action, _, _ = policy.act(obs_raw, deterministic=True)
                if int(action) != int(np.argmax(probs)):
                    action_mismatch_count += 1
                reward, info = ep.step(int(action))
                rec = info['record']
                pre_r = np.array(info['pre_pos_r'], dtype=int)
                post_r = np.array(info['post_pos_r'], dtype=int)
                pre_s = np.array(info['pre_pos_s'], dtype=int)
                post_s = np.array(info['post_pos_s'], dtype=int)
                dprev = int(abs(prev[0] - target[0]) + abs(prev[1] - target[1]))
                dpre_now = int(abs(pre_r[0] - target[0]) + abs(pre_r[1] - target[1]))
                dpost = int(abs(post_r[0] - target[0]) + abs(post_r[1] - target[1]))
                min_distance = min(min_distance, dpost)
                min_distance_post = min(min_distance_post, dpost)
                pre_at = bool(tuple(pre_r) == tuple(target))
                post_at = bool(tuple(post_r) == tuple(target))
                tpre = info['target_pre']; tpost = info['target_post']
                usable_pre = bool(tpre[0] < 0.01 and tpre[1] > 0.1)
                usable_post = bool(info['target_usable'])
                # Store arrays
                obs_hist[h] = obs_raw.astype(np.float32)
                obs_proc_hist[h] = np.asarray(obs_proc, dtype=np.float32)
                probs_hist[h] = probs.astype(np.float32)
                logits_hist[h] = logits.astype(np.float32)
                act_hist[h] = int(action)
                sender_act_hist[h] = int(info['sender_action'])
                pre_pos_r_hist[h] = pre_r
                post_pos_r_hist[h] = post_r
                pre_pos_s_hist[h] = pre_s
                post_pos_s_hist[h] = post_s
                rew_obj_hist[h] = float(reward)
                rew_orig_hist[h] = float(info['reward_original'])
                harvest_cred_hist[h] = float(info['harvest_credited'])
                harvest_orig_hist[h] = float(info['harvest_original'])
                recovery_hist[h] = float(rec['recovery'])
                survival_hist[h] = float(rec['survival'])
                degradation_hist[h] = float(rec['degradation'])
                shaping_hist[h] = float(info.get('shaping_reward', 0.0))
                target_usable_post_hist[h] = usable_post
                target_usable_pre_hist[h] = usable_pre
                at_target_post_hist[h] = post_at
                at_target_pre_hist[h] = pre_at
                harvest_at_target_hist[h] = bool(int(action) == 0 and pre_at)
                target_discovered_post_hist[h] = bool(post_at and usable_post)
                receiver_recovery_eligible_hist[h] = bool(rec['recovery_eligible'])
                receiver_M_post_hist[h] = float(rec['M_here'])
                receiver_A_post_hist[h] = float(rec['A_here'])
                target_A_pre_hist[h] = float(tpre[0]); target_M_pre_hist[h] = float(tpre[1])
                target_D_pre_hist[h] = float(tpre[2]); target_B_pre_hist[h] = float(tpre[3]); target_S_pre_hist[h] = float(tpre[4])
                target_A_post_hist[h] = float(tpost[0]); target_M_post_hist[h] = float(tpost[1])
                target_D_post_hist[h] = float(tpost[2]); target_B_post_hist[h] = float(tpost[3]); target_S_post_hist[h] = float(tpost[4])
                target_resource_hist[h] = float(ep.target_resource())
                target_dist_pre_hist[h] = dpre_now
                target_dist_post_hist[h] = dpost
                # Totals and event accounting (original eval_v2 fields plus richer breakdowns)
                total_obj += float(reward); total_orig += float(info['reward_original'])
                harvest_cred += float(info['harvest_credited']); harvest_orig += float(info['harvest_original'])
                recovery += float(rec['recovery']); survival += float(rec['survival'])
                degradation += float(rec['degradation']); shaping_reward += float(info.get('shaping_reward', 0.0))
                action_counts[int(action)] += 1
                if pre_at:
                    at_target_pre_steps += 1
                    at_target_pre_action_counts[int(action)] += 1
                    if usable_pre:
                        at_target_pre_usable_action_counts[int(action)] += 1
                        at_target_harvest_probs_usable_pre.append(float(probs[0]))
                    else:
                        at_target_pre_unusable_action_counts[int(action)] += 1
                        at_target_harvest_probs_unusable_pre.append(float(probs[0]))
                    at_target_harvest_probs.append(float(probs[0]))
                    if int(action) == 0:
                        at_target_rest_probs.append(float(probs[1]))
                    elif int(action) == 1:
                        at_target_rest_probs.append(float(probs[1]))
                if post_at:
                    at_target_steps += 1
                    if usable_post:
                        at_target_harvest_probs_usable_post.append(float(probs[0]))
                    else:
                        at_target_harvest_probs_unusable_post.append(float(probs[0]))
                if int(action) == 0:
                    harvest_steps += 1
                    harvest_positions.append([int(post_r[0]), int(post_r[1])])
                    if post_at:
                        harvest_at_target_steps += 1
                        harvest_at_target_reward += float(info['harvest_credited'])
                        harvest_at_target_original += float(info['harvest_original'])
                    else:
                        harvest_away_original += float(info['harvest_original'])
                if int(action) in MOVE_ACTIONS:
                    moves_attempted += 1
                if not np.array_equal(post_r, prev):
                    moves_effective += 1
                    if dpost < dprev: moves_toward += 1
                    elif dpost > dprev: moves_away += 1
                    else: moves_lateral += 1
                prev = post_r
                if pre_at and first_target_entry_pre is None:
                    first_target_entry_pre = h + 1
                if post_at:
                    if first_target_occupancy is None: first_target_occupancy = h + 1
                    if usable_post and not discovered:
                        discovered = True; first_discovery = h + 1
                if usable_post:
                    eligible_steps += 1
                    if first_eligible is None: first_eligible = h + 1
                if usable_pre:
                    target_usable_pre_steps += 1
                    if first_usable_pre is None: first_usable_pre = h + 1
                if post_at and usable_post:
                    usable_target_occupancy_steps += 1
                if pre_at and usable_pre:
                    usable_target_occupancy_pre_steps += 1
            final_target_state = ep.target_state()
            final_target_resource = ep.target_resource()
            raw_dir = OUT / 'eval_raw' / arm / f'seed{training_seed}'
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_path = raw_dir / f'{config_kind}_d{int(distance)}_{cid}.npz'
            np.savez_compressed(
                raw_path,
                obs_input=obs_hist, obs_processed=obs_proc_hist,
                action_probs=probs_hist, action_logits=logits_hist,
                actions=act_hist, sender_actions=sender_act_hist,
                pre_pos_receiver=pre_pos_r_hist, post_pos_receiver=post_pos_r_hist,
                pre_pos_sender=pre_pos_s_hist, post_pos_sender=post_pos_s_hist,
                reward_objective=rew_obj_hist, reward_original=rew_orig_hist,
                harvest_credited=harvest_cred_hist, harvest_original=harvest_orig_hist,
                reward_recovery=recovery_hist, reward_survival=survival_hist,
                reward_degradation=degradation_hist, shaping_reward=shaping_hist,
                target_usable_pre=target_usable_pre_hist, target_usable=target_usable_post_hist,
                at_target_pre=at_target_pre_hist, at_target_post=at_target_post_hist,
                harvest_at_target=harvest_at_target_hist,
                target_discovered_post=target_discovered_post_hist,
                receiver_recovery_eligible=receiver_recovery_eligible_hist,
                receiver_M_post=receiver_M_post_hist, receiver_A_post=receiver_A_post_hist,
                target_A_pre=target_A_pre_hist, target_M_pre=target_M_pre_hist,
                target_D_pre=target_D_pre_hist, target_B_pre=target_B_pre_hist, target_S_pre=target_S_pre_hist,
                target_A_post=target_A_post_hist, target_M_post=target_M_post_hist,
                target_D_post=target_D_post_hist, target_B_post=target_B_post_hist, target_S_post=target_S_post_hist,
                target_resource=target_resource_hist,
                target_distance_pre=target_dist_pre_hist, target_distance_post=target_dist_post_hist,
                initial_target_usable=np.array([init_usable], dtype=bool),
            )
            raw_sha = sha256_file(raw_path)
            episodes.append({
                'arm': arm, 'condition': condition, 'training_seed': int(training_seed),
                'config_kind': config_kind, 'distance': int(distance), 'config_id': cid,
                'checkpoint': str(ckpt_path), 'checkpoint_sha256': ckpt_sha,
                'raw_file': str(raw_path), 'raw_file_sha256': raw_sha,
                'reward_mode': reward_mode,
                'reward_objective': total_obj, 'reward_original': total_orig,
                'harvest_credited': harvest_cred, 'harvest_original': harvest_orig,
                'recovery_reward': recovery, 'survival_reward': survival,
                'degradation_reward': degradation, 'shaping_reward': shaping_reward,
                'harvest_steps': harvest_steps, 'harvest_frequency': harvest_steps / 800.0,
                'harvest_at_target_steps': harvest_at_target_steps,
                'harvest_at_target_reward': harvest_at_target_reward,
                'harvest_at_target_original_reward': harvest_at_target_original,
                'harvest_away_original_reward': harvest_away_original,
                'at_target_steps': at_target_steps, 'at_target_pre_steps': at_target_pre_steps,
                'eligible_steps': eligible_steps,
                'target_usable_pre_steps': target_usable_pre_steps,
                'usable_target_occupancy_steps': usable_target_occupancy_steps,
                'usable_target_occupancy_pre_steps': usable_target_occupancy_pre_steps,
                'discovered': discovered, 'first_discovery_step': first_discovery,
                'first_target_occupancy_step': first_target_occupancy,
                'first_target_entry_pre_step': first_target_entry_pre,
                'first_eligible_step': first_eligible,
                'first_usable_pre_step': first_usable_pre,
                'moves_attempted': moves_attempted, 'moves_effective': moves_effective,
                'moves_toward': moves_toward, 'moves_away': moves_away,
                'moves_lateral': moves_lateral,
                'action_counts': action_counts,
                'at_target_pre_action_counts': at_target_pre_action_counts,
                'at_target_pre_usable_action_counts': at_target_pre_usable_action_counts,
                'at_target_pre_unusable_action_counts': at_target_pre_unusable_action_counts,
                'harvest_positions': harvest_positions,
                'initial_target_state': {'A': initial_target_state[0], 'M': initial_target_state[1],
                                         'D': initial_target_state[2], 'B': initial_target_state[3],
                                         'S': initial_target_state[4]},
                'final_target_state': {'A': final_target_state[0], 'M': final_target_state[1],
                                       'D': final_target_state[2], 'B': final_target_state[3],
                                       'S': final_target_state[4]},
                'initial_target_resource': initial_target_resource,
                'final_target_resource': final_target_resource,
                'target_usable_steps': int(target_usable_post_hist.sum()),
                'initial_target_usable': init_usable,
                'initial_target_distance': initial_distance,
                'min_target_distance': int(min_distance),
                'min_target_distance_post_steps': int(min_distance_post),
                'final_target_distance': int(target_dist_post_hist[-1]),
                'action_prob_argmax_mismatch_count': int(action_mismatch_count),
                'mean_harvest_action_prob_at_target': float(np.mean(at_target_harvest_probs)) if at_target_harvest_probs else None,
                'mean_harvest_action_prob_at_target_usable_pre': float(np.mean(at_target_harvest_probs_usable_pre)) if at_target_harvest_probs_usable_pre else None,
                'mean_harvest_action_prob_at_target_unusable_pre': float(np.mean(at_target_harvest_probs_unusable_pre)) if at_target_harvest_probs_unusable_pre else None,
                'mean_harvest_action_prob_at_target_usable_post': float(np.mean(at_target_harvest_probs_usable_post)) if at_target_harvest_probs_usable_post else None,
                'mean_harvest_action_prob_at_target_unusable_post': float(np.mean(at_target_harvest_probs_unusable_post)) if at_target_harvest_probs_unusable_post else None,
                'target_harvest_steps_pre_usable': int(sum(1 for h in range(H) if harvest_at_target_hist[h] and target_usable_pre_hist[h])),
                'target_harvest_steps_post_usable': int(sum(1 for h in range(H) if harvest_at_target_hist[h] and target_usable_post_hist[h])),
                'target_harvest_steps_pre_unusable': int(sum(1 for h in range(H) if harvest_at_target_hist[h] and not target_usable_pre_hist[h])),
                'target_harvest_steps_post_unusable': int(sum(1 for h in range(H) if harvest_at_target_hist[h] and not target_usable_post_hist[h])),
            })
        except Exception as exc:
            errors.append({'config_id': cid, 'error': f'{type(exc).__name__}: {exc}'})
    record = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_DETAILED_EVALUATION_RECORD',
        'arm': arm, 'condition': condition, 'training_seed': int(training_seed),
        'config_kind': config_kind, 'distance': int(distance), 'reward_mode': reward_mode,
        'channel': spec['channel'], 'preprocessing': spec['preprocessing'],
        'checkpoint': str(ckpt_path), 'checkpoint_sha256': ckpt_sha,
        'checkpoint_metadata': meta,
        'episodes': episodes, 'errors': errors,
        'complete': bool(len(episodes) == len(config_ids) and not errors),
        'wall_seconds': float(time.time() - t_start),
    }
    out_path = OUT / 'eval_records' / arm / f'seed{training_seed}_{config_kind}_d{int(distance)}.json'
    write_json(out_path, record)
    return record


def _job(args):
    return eval_one(*args)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--arms', default='PRIVILEGED_BASELINE,PRIVILEGED_NO_RECOVERY')
    args = ap.parse_args()
    arms = [a.strip() for a in args.arms.split(',') if a.strip()]
    jobs = [(arm, seed) for arm in arms for seed in ARMS[arm]]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        records = list(ex.map(_job, jobs))
    records.sort(key=lambda r: (r['arm'], r['training_seed']))
    summary = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_EVALUATION_SUMMARY',
        'records': [{
            'arm': r['arm'], 'training_seed': r['training_seed'], 'complete': r['complete'],
            'errors': r['errors'], 'episodes': len(r['episodes']),
            'checkpoint_sha256': r['checkpoint_sha256'], 'wall_seconds': r['wall_seconds'],
            'mean_reward_objective': float(np.mean([e['reward_objective'] for e in r['episodes']])) if r['episodes'] else None,
            'mean_recovery_reward': float(np.mean([e['recovery_reward'] for e in r['episodes']])) if r['episodes'] else None,
            'target_harvest_actions': int(sum(e['harvest_at_target_steps'] for e in r['episodes'])),
        } for r in records],
        'wall_seconds_total': float(time.time() - t0),
        'all_complete': all(r['complete'] for r in records),
    }
    write_json(OUT / 'eval_summaries.json', summary)
    print(json.dumps(summary, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
