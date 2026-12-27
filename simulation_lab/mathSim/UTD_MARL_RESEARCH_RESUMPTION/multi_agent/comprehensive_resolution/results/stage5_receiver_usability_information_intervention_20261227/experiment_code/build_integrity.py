"""Build implementation_manifest.json and integrity_manifest.json."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[1]
for _p in (str(WORK), str(OUT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from experiment_code.common import (  # noqa: E402
    CONDITION_ORDER, CONDITIONS, EXPERIMENT_ID, EXPERIMENT_SEEDS, HORIZON,
    PPO_CONFIG, PRIMARY_OUTCOME, REWARD_MODE, TRAIN_EPISODES_PER_SEED,
    VALIDATION_CONFIG_IDS, sha256_file, write_json,
)


def _run_git(args: List[str]) -> str:
    return subprocess.run(["git", "-C", str(WORK)] + args, check=True,
                          capture_output=True, text=True).stdout.strip()


def _experiment_files() -> List[Path]:
    files = []
    for p in sorted(OUT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(OUT)
        if rel.as_posix() == "integrity_manifest.json":
            continue
        if "__pycache__" in rel.parts:
            continue
        files.append(p)
    return files


def _tree_hash(root: Path) -> Dict[str, Any]:
    files = []
    h = __import__("hashlib").sha256()
    total = 0
    for p in sorted(root.rglob("*")):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            digest = sha256_file(p)
            size = p.stat().st_size
            total += size
            h.update(rel.encode("utf-8"))
            h.update(b"\0")
            h.update(digest.encode("ascii"))
            h.update(b"\n")
            files.append({"path": rel, "size": size, "sha256": digest})
    return {
        "file_count": len(files),
        "total_bytes": int(total),
        "tree_sha256": h.hexdigest(),
        "files": files,
    }


def main() -> None:
    repo_root = Path(_run_git(["rev-parse", "--show-toplevel"]))
    status_porcelain = _run_git(["status", "--porcelain=v1"])
    branch = _run_git(["branch", "--show-current"])
    head = _run_git(["rev-parse", "HEAD"])
    tracked_diff_files = [x for x in _run_git(["diff", "--name-only"]).splitlines() if x]
    staged_diff_files = [x for x in _run_git(["diff", "--cached", "--name-only"]).splitlines() if x]

    # Existing read-only source modules imported by this experiment.
    imported_sources = [
        "stage5/config.py" if False else "stage5_pilot_v2/config.py",
        "stage5_pilot_v2/env_v2.py",
        "stage5_pilot_v2/receiver_v2.py",
        "stage5_pilot_v2/train_v2.py",
        "stage5_pilot_v2/eval_v2.py",
        "stage5/env_wrapper.py",
        "preflight/scalar_observation_wrapper.py",
        "preflight/common.py",
        "preflight/scalar_field.py",
    ]
    # Resolve ma_env path (one level above comprehensive_resolution)
    ma_env = WORK.parent / "ma_env.py"
    imported_hashes = {}
    for rel in imported_sources:
        p = WORK / rel
        imported_hashes[rel] = {
            "path": str(p),
            "sha256": sha256_file(p) if p.exists() else None,
            "exists": p.exists(),
        }
    imported_hashes["../ma_env.py"] = {
        "path": str(ma_env),
        "sha256": sha256_file(ma_env) if ma_env.exists() else None,
        "exists": ma_env.exists(),
    }

    code_files = []
    for p in sorted(OUT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(OUT).as_posix()
        if rel.startswith("raw_results/") or rel.startswith("checkpoints/") or rel.startswith("logs/"):
            continue
        if rel in ("implementation_manifest.json", "integrity_manifest.json"):
            continue
        if "__pycache__" in p.parts:
            continue
        if p.suffix in (".py", ".sh", ".json", ".md"):
            code_files.append({
                "path": rel, "size": p.stat().st_size, "sha256": sha256_file(p),
            })

    training_summary = json.loads((OUT / "raw_results/training_summary.json").read_text()) \
        if (OUT / "raw_results/training_summary.json").exists() else {}
    eval_summary = json.loads((OUT / "raw_results/evaluation_summary.json").read_text()) \
        if (OUT / "raw_results/evaluation_summary.json").exists() else {}
    comparison = json.loads((OUT / "condition_comparison.json").read_text()) \
        if (OUT / "condition_comparison.json").exists() else {}

    implementation_manifest = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_IMPLEMENTATION_MANIFEST",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "experiment_directory": str(OUT),
        "relative_to_work": str(OUT.relative_to(WORK)),
        "git_state_at_manifest_build": {
            "repo_root": str(repo_root),
            "branch": branch,
            "head": head,
            "status_porcelain": status_porcelain.splitlines(),
            "tracked_modified_files": tracked_diff_files,
            "staged_modified_files": staged_diff_files,
            "preexisting_tracked_modification_not_made_by_experiment": [
                "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5_receiver_action_selection_audit_20261226/FEASIBILITY_REPORT.md"
            ],
            "commits_made_by_experiment": False,
            "branch_changes_made_by_experiment": False,
            "reset_or_checkout_made_by_experiment": False,
        },
        "isolation": {
            "new_code_directory": str(OUT.relative_to(WORK) / "experiment_code"),
            "new_outputs_directory": str(OUT.relative_to(WORK)),
            "existing_source_files_modified": [],
            "existing_historical_evidence_modified": [],
            "protected_prior_artifacts_preserved": [
                "results/stage5_receiver_action_selection_audit_20261226",
                "results/stage5_pilot_v2/final_pilot3",
                "results/stage5_pilot_v2/recovery_incentive_isolation",
                "results/stage5_pilot_v2/target_state_action_investigation",
                "results/stage5_pilot_v2/offline_policy_sensitivity_audit",
                "results/stage5_pilot_v2/spatial_observation_intervention",
                "results/stage5_eval_raw",
            ],
        },
        "code_and_configuration_files": code_files,
        "imported_read_only_sources": imported_hashes,
        "intervention_implementation": {
            "B_extra_feature": {
                "class": "experiment_code.usability_env.UsabilityInformationEpisode",
                "feature_index": 32,
                "definition": "1.0 iff pre-step target cell A < 0.01 and M > 0.1 else 0.0; computed before action selection from current env.grid.states[target].",
                "timing": "Initial observation and observation appended after step t-1 both use the pre-step state of the corresponding decision t.",
            },
            "C_control": {
                "stream_generator": "experiment_code.common.make_c_stream",
                "seed_derivation": "first 4 bytes SHA-256 of experiment_id|C_SHUFFLED_USABILITY|split|training_seed|config_id|distance",
                "marginal": "p_train_environment_only from c_marginal_preflight.json (environment-only fixed REST); exactly round(p*800) ones shuffled.",
                "independence": "Depends only on precomputed rate and key; no env/action/reward input.",
            },
            "receiver_changes": {
                "class": "experiment_code.usability_receiver.UsabilityReceiverPolicy",
                "change": "Input dimension 33 for B/C; original 32 dims use unchanged frozen log transform; 33rd bit passes through unchanged. PPO actor/critic hidden layers and all PPO hyperparameters unchanged.",
                "first_layer_input_width_delta": "32 -> 33 only for B/C (adds 64 actor and 64 critic first-layer weights)",
            },
            "reward_and_dynamics": "Inherited unchanged from PilotEpisode; reward mode target_harvest_shaped; no substrate/reward/action changes.",
        },
        "runtime": {
            "python": sys.version,
            "dependencies": {"numpy": "1.26.4", "torch": "2.9.1+cu128", "scipy": "1.15.3"},
            "thread_env": "OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1; torch.set_num_threads(1)",
            "worker_limit": "2 training/evaluation workers (memory-constrained 4-core host)",
        },
        "design": {
            "conditions": CONDITIONS,
            "seeds": EXPERIMENT_SEEDS,
            "training_episodes_per_seed": TRAIN_EPISODES_PER_SEED,
            "horizon": HORIZON,
            "reward_mode": REWARD_MODE,
            "validation_configs": VALIDATION_CONFIG_IDS,
            "ppo_config": PPO_CONFIG,
            "primary_outcome": PRIMARY_OUTCOME,
        },
        "commands_executed": [
            "python3 results/stage5_receiver_usability_information_intervention_20261227/experiment_code/preflight_checks.py",
            "python3 results/stage5_receiver_usability_information_intervention_20261227/experiment_code/run_training.py --workers 2",
            "python3 results/stage5_receiver_usability_information_intervention_20261227/experiment_code/run_eval.py --workers 2",
            "python3 results/stage5_receiver_usability_information_intervention_20261227/experiment_code/aggregate.py",
            "python3 results/stage5_receiver_usability_information_intervention_20261227/experiment_code/build_integrity.py",
        ],
        "completion_status": {
            "training_complete_runs": training_summary.get("complete_runs"),
            "training_total_runs": training_summary.get("total_runs"),
            "evaluation_complete_runs": eval_summary.get("complete_runs"),
            "evaluation_total_runs": eval_summary.get("total_runs"),
            "verdict": comparison.get("verdict"),
            "final_report_present": (OUT / "FINAL_REPORT.md").exists(),
        },
    }
    write_json(OUT / "implementation_manifest.json", implementation_manifest)

    # Build full file hash list excluding integrity_manifest itself.
    file_list = []
    for p in _experiment_files():
        file_list.append({
            "path": p.relative_to(OUT).as_posix(),
            "size": p.stat().st_size,
            "sha256": sha256_file(p),
        })
    protected_roots = [
        WORK / "results/stage5_receiver_action_selection_audit_20261226",
        WORK / "results/stage5_pilot_v2/final_pilot3",
        WORK / "results/stage5_pilot_v2/recovery_incentive_isolation",
        WORK / "results/stage5_pilot_v2/target_state_action_investigation",
        WORK / "results/stage5_pilot_v2/offline_policy_sensitivity_audit",
        WORK / "results/stage5_pilot_v2/spatial_observation_intervention",
        WORK / "results/stage5_eval_raw",
    ]
    protected_tree = {}
    for root in protected_roots:
        if root.exists():
            th = _tree_hash(root)
            protected_tree[str(root.relative_to(WORK))] = {
                "file_count": th["file_count"],
                "total_bytes": th["total_bytes"],
                "tree_sha256": th["tree_sha256"],
            }
        else:
            protected_tree[str(root.relative_to(WORK))] = {"exists": False}
    # Include preexisting unrelated tracked/untracked state (not modified)
    integrity = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_INTEGRITY_MANIFEST",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "hash_algorithm": "sha256",
        "file_count": len(file_list),
        "total_bytes": int(sum(x["size"] for x in file_list)),
        "files": file_list,
        "protected_evidence_trees": protected_tree,
        "protected_evidence_note": "No file under these protected roots was written or deleted by this experiment; existing source modules are imported read-only. Tree hashes are recorded for independent post-hoc verification. Existing tracked modification and unrelated untracked directories listed in implementation_manifest.json pre-existed this experiment.",
        "git_state": implementation_manifest["git_state_at_manifest_build"],
        "verification_command": "python3 - <<'PY'\nimport json,hashlib,pathlib\nr=pathlib.Path('results/stage5_receiver_usability_information_intervention_20261227')\nm=json.load(open(r/'integrity_manifest.json'))\nbad=[]\nfor x in m['files']:\n p=r/x['path']; h=hashlib.sha256(p.read_bytes()).hexdigest()\n if h!=x['sha256'] or p.stat().st_size!=x['size']: bad.append(x['path'])\nprint('files_checked',len(m['files']),'mismatches',bad)\nPY",
    }
    write_json(OUT / "integrity_manifest.json", integrity)
    print(f"Wrote implementation_manifest.json and integrity_manifest.json ({len(file_list)} files hashed)", flush=True)


if __name__ == "__main__":
    main()
