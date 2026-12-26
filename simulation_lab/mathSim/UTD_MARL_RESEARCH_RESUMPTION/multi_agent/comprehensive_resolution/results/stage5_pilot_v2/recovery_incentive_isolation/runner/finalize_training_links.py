"""Create arm-link records and training runner summary from completed raw training records (no retraining)."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve()
WORK = next(p for p in HERE.parents if (p / 'stage5_pilot_v2').is_dir() and (p / 'preflight').is_dir())
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
from preflight.common import sha256_file
OUT = HERE.parents[1]
ARMS = {'PRIVILEGED_BASELINE': [953001, 953002, 953003], 'PRIVILEGED_NO_RECOVERY': [954001, 954002, 954003]}
results = []
for arm, seeds in ARMS.items():
    for seed in seeds:
        out_root = OUT / 'runs' / arm
        rec_path = out_root / 'training_records' / 'PRIVILEGED' / f'seed{seed}.json'
        rec = json.loads(rec_path.read_text())
        recs = [float(ep['metrics']['recovery_reward']) for ep in rec['episodes']]
        if arm == 'PRIVILEGED_NO_RECOVERY':
            assert all(v == 0.0 for v in recs), (arm, seed, 'nonzero recovery')
        else:
            assert any(v > 0.0 for v in recs), (arm, seed, 'no positive recovery')
        ckpt = out_root / 'checkpoints' / 'PRIVILEGED' / f'seed{seed}.pt'
        arm_record = {
            'artifact': 'RECOVERY_INCENTIVE_ISOLATION_TRAINING_RUN_LINK',
            'arm': arm, 'training_seed': int(seed), 'episodes_planned': 24,
            'episodes_completed': int(len(rec['episodes'])), 'errors': rec['errors'],
            'complete': bool(rec['summary']['complete']), 'condition_key': 'PRIVILEGED',
            'reward_mode': 'target_harvest_shaped',
            'env_reward_recovery': 0.3 if arm == 'PRIVILEGED_BASELINE' else 0.0,
            'episode_recovery_reward_min': min(recs), 'episode_recovery_reward_max': max(recs),
            'episode_recovery_reward_positive_episode_count': int(sum(1 for v in recs if v > 0)),
            'checkpoint': str(ckpt), 'checkpoint_sha256': sha256_file(ckpt),
            'raw_training_record': str(rec_path), 'raw_training_record_sha256': sha256_file(rec_path),
            'training_summary': rec['summary'],
            'passed_recovery_behavior_assertion': True,
            'link_generation_note': 'Arm link generated after training from completed raw record and checkpoint; baseline assertion corrected to require positive recovery at run level because some baseline episodes never entered eligible cells.',
        }
        link_path = out_root / 'training_records' / 'PRIVILEGED' / f'seed{seed}_arm_link.json'
        link_path.write_text(json.dumps(arm_record, indent=2, sort_keys=True) + '\n')
        results.append(arm_record)
results.sort(key=lambda r: (r['arm'], r['training_seed']))
summary = {'artifact': 'RECOVERY_INCENTIVE_ISOLATION_TRAINING_RUN_SUMMARY', 'jobs': results, 'all_complete': all(r['complete'] and not r['errors'] for r in results), 'all_six_training_runs_complete': len(results) == 6 and all(r['complete'] for r in results), 'generated_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
(OUT / 'runs' / 'training_runner_summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
print(json.dumps({'all_complete': summary['all_complete'], 'runs': [{'arm': r['arm'], 'seed': r['training_seed'], 'complete': r['complete'], 'rec_min': r['episode_recovery_reward_min'], 'rec_max': r['episode_recovery_reward_max'], 'pos_eps': r['episode_recovery_reward_positive_episode_count']} for r in results]}, indent=2))
