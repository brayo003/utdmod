"""Run the 6 training jobs (2 arms x 3 fresh seeds) using the original train_v2 path.

Baseline calls stage5_pilot_v2.train_v2.train_run directly with no overrides.
Intervention swaps only train_v2's module-level PilotEpisode symbol for a subclass
that sets self.env.reward_recovery = 0.0 after restore_env and before any step.
No source files are modified.
"""
from __future__ import annotations
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve()
WORK = next(p for p in HERE.parents if (p / 'stage5_pilot_v2').is_dir() and (p / 'preflight').is_dir())
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
OUT = HERE.parents[1]

ARMS = {
    'PRIVILEGED_BASELINE': [953001, 953002, 953003],
    'PRIVILEGED_NO_RECOVERY': [954001, 954002, 954003],
}


def _job(args):
    arm, seed, episodes, reward_mode = args
    import torch
    import stage5_pilot_v2.train_v2 as tv
    from stage5_pilot_v2.env_v2 import PilotEpisode
    from preflight.common import sha256_file

    class NoRecoveryPilotEpisode(PilotEpisode):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.env.reward_recovery = 0.0

    if arm == 'PRIVILEGED_NO_RECOVERY':
        tv.PilotEpisode = NoRecoveryPilotEpisode
    elif arm != 'PRIVILEGED_BASELINE':
        raise ValueError(arm)

    out_root = OUT / 'runs' / arm
    out_root.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    summary = tv.train_run('PRIVILEGED', int(seed), episodes=int(episodes),
                           reward_mode=reward_mode, out_root=out_root)
    # Validate run completion and recovery behavior from the actual written record.
    rec_path = out_root / 'training_records' / 'PRIVILEGED' / f'seed{seed}.json'
    rec = json.loads(rec_path.read_text())
    rec_recoveries = [float(ep['metrics']['recovery_reward']) for ep in rec['episodes']]
    if arm == 'PRIVILEGED_NO_RECOVERY':
        assert all(v == 0.0 for v in rec_recoveries), 'intervention episode earned nonzero recovery reward'
    else:
        # A baseline training episode can have zero recovery if it never enters an eligible cell;
        # require that the baseline run as a whole exercises the positive recovery term.
        assert any(v > 0.0 for v in rec_recoveries), 'baseline run earned no recovery reward in any episode'
    ckpt = out_root / 'checkpoints' / 'PRIVILEGED' / f'seed{seed}.pt'
    arm_record = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_TRAINING_RUN_LINK',
        'arm': arm, 'training_seed': int(seed), 'episodes_planned': int(episodes),
        'episodes_completed': int(len(rec['episodes'])), 'errors': rec['errors'],
        'complete': bool(rec['summary']['complete']),
        'condition_key': 'PRIVILEGED', 'reward_mode': reward_mode,
        'env_reward_recovery': 0.3 if arm == 'PRIVILEGED_BASELINE' else 0.0,
        'episode_recovery_reward_min': min(rec_recoveries) if rec_recoveries else None,
        'episode_recovery_reward_max': max(rec_recoveries) if rec_recoveries else None,
        'checkpoint': str(ckpt), 'checkpoint_sha256': sha256_file(ckpt),
        'raw_training_record': str(rec_path), 'raw_training_record_sha256': sha256_file(rec_path),
        'wall_seconds_runner_outer': float(time.time() - t0),
        'training_summary': summary,
        'passed_recovery_behavior_assertion': True,
    }
    (out_root / 'training_records' / 'PRIVILEGED' / f'seed{seed}_arm_link.json').write_text(
        json.dumps(arm_record, indent=2, sort_keys=True) + '\n')
    return arm_record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--episodes', type=int, default=24)
    ap.add_argument('--reward-mode', default='target_harvest_shaped')
    args = ap.parse_args()
    jobs = [(arm, seed, args.episodes, args.reward_mode) for arm, seeds in ARMS.items() for seed in seeds]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(_job, jobs))
    results.sort(key=lambda r: (r['arm'], r['training_seed']))
    out = {'artifact': 'RECOVERY_INCENTIVE_ISOLATION_TRAINING_RUN_SUMMARY',
           'jobs': results, 'wall_seconds': float(time.time() - t0),
           'all_complete': all(r['complete'] and not r['errors'] for r in results)}
    (OUT / 'runs' / 'training_runner_summary.json').write_text(json.dumps(out, indent=2, sort_keys=True) + '\n')
    print(json.dumps(out, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
