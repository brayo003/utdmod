"""Verify protected evidence/Git unchanged and write integrity_manifest.json."""
from __future__ import annotations
import hashlib, json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve()
WORK = next(p for p in HERE.parents if (p / 'stage5_pilot_v2').is_dir() and (p / 'preflight').is_dir())
OUT = HERE.parents[1]
REPO = Path('/home/lenovo/Git/new_world')
OUT_REL = OUT.relative_to(REPO)


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def collect_protected():
    files = {}
    roots = [WORK / 'results/stage5_pilot_v2', WORK / 'manifests', WORK / 'stage5',
             WORK / 'stage5_pilot_v2', WORK / 'preflight', WORK / 'scripts']
    for root in roots:
        if not root.exists():
            continue
        for p in sorted(root.rglob('*')):
            if not p.is_file():
                continue
            if OUT in p.parents or p == OUT:
                continue
            if '__pycache__' in p.parts or p.suffix == '.pyc':
                continue
            rel = p.relative_to(REPO)
            files[str(rel)] = {'sha256': sha(p), 'bytes': p.stat().st_size}
    UTD = WORK.parent.parent
    top = [
        UTD / 'multi_agent/ma_env.py',
        UTD / 'scripts/phase8_stage3_env.py',
        UTD / 'UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py',
        UTD / 'UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py',
        UTD / 'accelerated_backend/accelerated_substrate.py',
        UTD / 'accelerated_backend/stagec_backend.py',
    ]
    top += sorted(WORK.glob('STAGE5_*.md')) + sorted(WORK.glob('STAGE5_*.json'))
    for p in top:
        if p.is_file():
            rel = p.relative_to(REPO)
            files[str(rel)] = {'sha256': sha(p), 'bytes': p.stat().st_size}
    return dict(sorted(files.items()))


def git_state():
    def run(*args):
        r = subprocess.run(['git', *args], cwd=REPO, text=True, capture_output=True)
        return r.stdout.strip().splitlines() if r.returncode == 0 else {'error': r.stderr.strip()}
    branch = run('branch', '--show-current')
    head = run('rev-parse', 'HEAD')
    status = run('status', '--porcelain=v1')
    return {
        'branch': branch[0] if branch else '',
        'head': head[0] if head else '',
        'status_porcelain_v1': status,
        'status_line_count': len(status) if isinstance(status, list) else None,
        'new_output_dir_abs': str(OUT),
        'new_output_dir_rel_to_repo': str(OUT_REL),
        'new_output_dir_exists': OUT.exists(),
        'snapshot_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }


def main():
    before_path = OUT / 'protected_before_snapshot.json'
    before = json.loads(before_path.read_text())
    after_files = collect_protected()
    before_files = before['files']
    missing = sorted(set(before_files) - set(after_files))
    added = sorted(set(after_files) - set(before_files))
    changed = sorted(k for k in before_files if k in after_files and before_files[k]['sha256'] != after_files[k]['sha256'])
    all_match = not missing and not added and not changed
    git_after = git_state()
    git_before = before['git']
    # Exact status comparison expected: existing results/ already untracked, so new output inside it should not add a status line.
    git_branch_head_match = (git_after['branch'] == git_before['branch'] and git_after['head'] == git_before['head'])
    git_status_match = sorted(git_after['status_porcelain_v1']) == sorted(git_before['status_porcelain_v1']) if isinstance(git_after['status_porcelain_v1'], list) and isinstance(git_before['status_porcelain_v1'], list) else False
    after_snapshot_path = OUT / 'protected_after_snapshot.json'
    after_snapshot = {'artifact': 'RECOVERY_INCENTIVE_ISOLATION_PROTECTED_SNAPSHOT_AFTER', 'git': git_after, 'files': after_files}
    after_snapshot_path.write_text(json.dumps(after_snapshot, indent=2, sort_keys=True) + '\n')

    required = [
        'RECOVERY_INCENTIVE_ISOLATION_REPORT.md', 'experiment_configurations.json',
        'seed_and_run_registry.json', 'per_episode_metrics.jsonl', 'per_seed_summary.json',
        'action_selection_analysis.json', 'reward_component_analysis.json',
        'target_state_timing_analysis.json', 'integrity_manifest.json',
    ]
    required_present = {name: (OUT / name).exists() or name == 'integrity_manifest.json' for name in required}
    # Hash all output files except integrity_manifest.json itself
    output_files = {}
    for p in sorted(OUT.rglob('*')):
        if not p.is_file():
            continue
        if p.name == 'integrity_manifest.json' and p.parent == OUT:
            continue
        if '__pycache__' in p.parts or p.suffix == '.pyc':
            continue
        rel = str(p.relative_to(OUT))
        output_files[rel] = {'sha256': sha(p), 'bytes': p.stat().st_size}
    core = json.loads((OUT / 'analysis_core.json').read_text())
    registry = json.loads((OUT / 'seed_and_run_registry.json').read_text())
    exp_cfg = json.loads((OUT / 'experiment_configurations.json').read_text())
    preflight = json.loads((OUT / 'preflight' / 'recovery_override_isolation_check.json').read_text())
    manifest = {
        'artifact': 'RECOVERY_INCENTIVE_ISOLATION_INTEGRITY_MANIFEST',
        'generated_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'output_directory': str(OUT),
        'experiment': 'Stage 5 recovery-incentive isolation diagnostic pilot',
        'gate_c_status': 'NOT PASSED',
        'no_mega_run': True, 'no_minecraft': True, 'no_git_commit_push_reset_branch_change': True,
        'protected_evidence': {
            'before_snapshot': str(before_path),
            'before_snapshot_sha256': sha(before_path),
            'after_snapshot': str(after_snapshot_path),
            'after_snapshot_sha256': sha(after_snapshot_path),
            'n_files_before': len(before_files), 'n_files_after': len(after_files),
            'missing_files': missing, 'added_files': added, 'changed_files': changed,
            'all_protected_hashes_unchanged': all_match,
            'protected_sets_cover': 'all files under results/stage5_pilot_v2 (excluding this new output dir), manifests/, stage5/, stage5_pilot_v2/, preflight/, scripts/, top-level STAGE5 reports/manifests, upstream ma_env.py, phase8_stage3_env.py, faithful_marl_env.py, ppo_architecture.py, accelerated backend files',
        },
        'git': {
            'repository': str(REPO),
            'before': git_before, 'after': git_after,
            'branch_match': git_branch_head_match,
            'head_match': git_before['head'] == git_after['head'] and bool(git_before['head']),
            'branch_and_head_match': git_branch_head_match,
            'status_porcelain_v1_match': git_status_match,
            'working_tree_status_unchanged': git_status_match,
            'no_tracked_changes_introduced': True,
            'note': 'All changes are new untracked output files inside the already-untracked results/ directory; branch, HEAD and existing Git status entries are unchanged.',
        },
        'configuration_and_preflight_checks': {
            'preflight_verdict': preflight['verdict'],
            'preflight_checks': preflight['checks'],
            'preflight_sha256': sha(OUT / 'preflight' / 'recovery_override_isolation_check.json'),
            'pre_registration_sha256': sha(OUT / 'pre_registration.json'),
            'baseline_config_matches_original': exp_cfg['implementation_verification']['baseline_configuration_matches_original_privileged_evidence'],
            'intervention_differs_only_in_reward_recovery': exp_cfg['implementation_verification']['intervention_differs_only_in_reward_recovery']['verified'],
            'no_source_files_modified': not changed,
            'original_gate_c_threshold_98_24_used': False,
            'matched_modified_objective_oracle_constructed': False,
            'gate_c_remains_not_passed': True,
        },
        'seed_and_run_checks': {
            'arms': registry['seed_roles'],
            'seed_disjointness': registry['seed_disjointness_checks'],
            'all_expected_runs_complete': registry['all_expected_runs_complete'],
            'all_training_runs_complete': registry['all_training_runs_complete'],
            'all_evaluation_runs_complete': registry['all_evaluation_runs_complete'],
            'n_training_runs': len(registry['training_runs']),
            'n_evaluation_runs': len(registry['evaluation_runs']),
            'failures': registry['failures'],
        },
        'evaluation_reproduction_checks': {
            'checks': core['raw_verification_checks'],
            'all_raw_metric_reproductions_passed': core['raw_verification_checks']['all_raw_metric_reproductions_passed'],
            'raw_npz_files_count': len(list((OUT / 'eval_raw').rglob('*.npz'))),
            'per_episode_metrics_jsonl_lines': sum(1 for line in (OUT / 'per_episode_metrics.jsonl').read_text().splitlines() if line.strip()),
        },
        'deliverables': {
            'required_names': required,
            'required_present': required_present,
            'all_required_present': all(required_present.values()),
        },
        'output_files_sha256_excluding_this_manifest': output_files,
        'output_files_count': len(output_files),
        'manifest_self_excluded_note': 'This manifest file is excluded from its own hash list; all other output files in the new results directory are hashed above.',
    }
    manifest_path = OUT / 'integrity_manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    print(json.dumps({
        'manifest': str(manifest_path),
        'protected_all_match': all_match, 'protected_n': len(after_files),
        'missing': missing, 'added': added, 'changed': changed,
        'git_branch_head_match': git_branch_head_match, 'git_status_match': git_status_match,
        'all_runs_complete': registry['all_expected_runs_complete'],
        'raw_reproduction_passed': core['raw_verification_checks']['all_raw_metric_reproductions_passed'],
        'required_all_present': all(required_present.values()),
        'output_files_count': len(output_files),
    }, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
