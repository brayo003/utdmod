"""Freeze the Stage 5 execution manifest before receiver training."""
from __future__ import annotations

import json
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

import numpy
import scipy
import torch
import numba

from preflight.common import MANIFESTS_DIR, RESULTS_DIR, ROOT, sha256_file, write_json
from stage5.constants import (
    ALPHA,
    BOOTSTRAP_N,
    BOOTSTRAP_SEED,
    CONDITIONS,
    EVAL_DISTANCE_PRIMARY,
    EVAL_DISTANCE_SECONDARY,
    EVAL_SEED_BASE,
    GATE_C_TOTAL_THRESHOLD,
    N_SEEDS,
    ORACLE_ID,
    ORACLE_POLICY,
    ORDERED_PRIMARIES,
    PPO_CONFIG,
    PRACTICAL_MARGIN,
    PRACTICAL_MARGIN_FRACTION,
    PRIMARY_CONDITION,
    QUALIFYING_SEEDS_REQUIRED,
    STAGE4_ODLGS_RAW_HARVEST,
    STAGE4_ODLGS_RAW_RECOVERY,
    STAGE4_ODLGS_RAW_TOTAL,
    STAGE4_ORACLE_TOTAL,
    TRAIN_DISTANCE_CYCLE,
    TRAIN_EPISODES_PER_SEED,
    TRAINING_SEEDS,
)


def _git(args):
    return subprocess.check_output(["git", "-C", str(ROOT)] + args, text=True).strip()


def _hash_files(paths):
    out = {}
    for p in paths:
        p = Path(p)
        if p.exists() and p.is_file():
            out[str(p.relative_to(WORK))] = {"sha256": sha256_file(p),
                                              "size": p.stat().st_size}
    return out


def main():
    leakage = json.load(open(RESULTS_DIR / "stage5_leakage_tests.json", encoding="utf-8"))
    if not leakage.get("all_passed", False):
        raise SystemExit("Leakage tests did not pass; manifest cannot be frozen for training.")
    oracle_ref = json.load(open(
        RESULTS_DIR / "stage5_oracle" / "stage5_harvest_oracle_reference.json", encoding="utf-8"))
    oracle_cal = json.load(open(
        RESULTS_DIR / "stage5_oracle" / "stage5_oracle_calibration.json", encoding="utf-8"))
    snap_meta = json.load(open(RESULTS_DIR / "stage5_snapshots_metadata.json", encoding="utf-8"))

    source_paths = [
        WORK / "stage5" / "__init__.py",
        WORK / "stage5" / "constants.py",
        WORK / "stage5" / "env_wrapper.py",
        WORK / "stage5" / "receiver.py",
        WORK / "stage5" / "oracle.py",
        WORK / "stage5" / "leakage_tests.py",
        WORK / "stage5" / "train.py",
        WORK / "stage5" / "evaluate.py",
        WORK / "scripts" / "stage5_prepare_snapshots.py",
        WORK / "scripts" / "stage5_leakage_tests.py",
        WORK / "scripts" / "stage5_oracle_calibration.py",
        WORK / "scripts" / "stage5_train.py",
        WORK / "scripts" / "stage5_evaluate.py",
        WORK / "scripts" / "stage5_freeze_manifest.py",
        WORK / "STAGE5_CORRECTED_AUDIT.md",
        WORK / "STAGE5_GATE_C_AMENDMENT.md",
        WORK / "results" / "stage5_leakage_tests.json",
        WORK / "results" / "stage5_snapshots_metadata.json",
        WORK / "results" / "stage5_oracle" / "stage5_oracle_calibration.json",
        WORK / "results" / "stage5_oracle" / "stage5_harvest_oracle_reference.json",
    ]
    manifest = {
        "artifact": "STAGE5_EXECUTION_MANIFEST",
        "version": "1.0",
        "date": "2026-12-23",
        "status": "FROZEN_BEFORE_LEARNED_RECEIVER_TRAINING",
        "classification": "VERSIONED_PRE_TRAINING_REGISTRATION",
        "stage": "Stage 5 — Gate C learned receiver harvest/recovery/retention",
        "executed_before_freeze": {
            "receiver_training": False,
            "receiver_evaluation": False,
            "oracle_calibration": True,
            "leakage_validation": True,
            "snapshot_preparation": True,
        },
        "repository": {
            "root": str(ROOT),
            "branch": _git(["rev-parse", "--abbrev-ref", "HEAD"]),
            "head": _git(["rev-parse", "HEAD"]),
            "workstream_dir": str(WORK),
        },
        "dependencies": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": numpy.__version__,
            "scipy": scipy.__version__,
            "torch": torch.__version__,
            "numba": numba.__version__,
        },
        "governing_documents": [
            "GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md",
            "STAGE5_CORRECTED_AUDIT.md",
            "STAGE5_GATE_C_AMENDMENT.md",
            "manifests/stage4_execution_manifest.json",
            "STAGE4_EXECUTION_REPORT.md",
        ],
        "historical_stage4_preserved": {
            "raw_episodes": 768,
            "od_lgs_raw_total": STAGE4_ODLGS_RAW_TOTAL,
            "od_lgs_raw_recovery": STAGE4_ODLGS_RAW_RECOVERY,
            "od_lgs_raw_harvest": STAGE4_ODLGS_RAW_HARVEST,
            "original_oracle_total": STAGE4_ORACLE_TOTAL,
            "original_oracle_harvest": 0.0,
            "original_oracle_controller": "navigate via _step_towards then REST; privileged target coordinates only",
            "original_stage4_units": "8 configs x 4 controller seeds = 32 environment replications per distance per arm; not independently trained policy seeds",
            "rerun_od_lgs_in_stage5": False,
        },
        "endpoints": {
            "primary": "learned receiver harvest reward (seed mean across C1..C8 distance 6)",
            "secondary": [
                "total return", "recovery return", "discovery rate",
                "harvest-action frequency", "harvest reward at target",
                "harvest reward away from target", "degradation cost",
                "survival", "temporal-history benefit", "substrate dependence",
            ],
            "historical_total_return_criterion": {
                "criterion": "per-seed mean total return >= 78.11 (50% of 156.22) in >=4 independent training seeds",
                "threshold": GATE_C_TOTAL_THRESHOLD,
                "seeds_required": 4,
                "reported_separately_not_proof_of_novel_behavior": True,
            },
        },
        "oracle": {
            "original_stage4": {
                "id": "PRIVILEGED_TARGET_ORACLE",
                "preserved_in": "preflight/stage4_runner.py",
                "mean_total_return": STAGE4_ORACLE_TOTAL,
                "mean_harvest_return": 0.0,
            },
            "new_harvest_capable": {
                "id": ORACLE_ID,
                "policy": ORACLE_POLICY,
                "definition": "navigate to target using privileged target coordinates; HARVEST at target for k=250 receiver actions; then REST",
                "privileges": ["target coordinates", "target cell state", "target cell resource", "horizon step"],
                "calibration_selection_rule": oracle_cal["selection"]["rule"],
                "calibration_selected": oracle_cal["selection"]["selected_policy"],
                "reference_mean_total_reward_C1_C8_d6": oracle_ref["summary"]["total_reward"]["mean"],
                "reference_mean_harvest_reward_C1_C8_d6": oracle_ref["summary"]["harvest_reward"]["mean"],
                "reference_mean_recovery_reward_C1_C8_d6": oracle_ref["summary"]["recovery_reward"]["mean"],
                "reference_mean_degradation_reward_C1_C8_d6": oracle_ref["summary"]["degradation_reward"]["mean"],
                "reference_mean_survival_reward_C1_C8_d6": oracle_ref["summary"]["survival_reward"]["mean"],
                "reference_mean_harvest_steps": oracle_ref["summary"]["harvest_steps"]["mean"],
                "reference_env_seed_variability": oracle_ref["env_seed_variability"],
                "continuous_harvest_reference": {
                    "mean_total": next(g["mean_total_reward"] for g in oracle_cal["candidate_grid"]
                                       if g["policy"]["name"] == "harvest_always"),
                    "mean_harvest": next(g["mean_harvest_reward"] for g in oracle_cal["candidate_grid"]
                                         if g["policy"]["name"] == "harvest_always"),
                },
                "rest_only_check": {
                    "mean_total": next(g["mean_total_reward"] for g in oracle_cal["candidate_grid"]
                                       if g["policy"]["name"] == "rest_only"),
                    "mean_recovery": next(g["mean_recovery_reward"] for g in oracle_cal["candidate_grid"]
                                          if g["policy"]["name"] == "rest_only"),
                },
            },
        },
        "practical_margin": {
            "amendment_id": "S5-A1",
            "matched_harvest_reference": "STAGE5_HARVEST_ORACLE_V1 mean harvest reward over C1..C8 distance 6",
            "reference_value": oracle_ref["summary"]["harvest_reward"]["mean"],
            "fraction": PRACTICAL_MARGIN_FRACTION,
            "practical_margin_value": PRACTICAL_MARGIN,
            "original_zero_baseline_disclosure": "Stage 4 scripted arms earned 0 harvest reward; 10% of zero is not a meaningful margin; resolved by amendment before training",
        },
        "statistical_procedure": {
            "amendment_id": "S5-A2/S5-A3",
            "n_independent_training_seeds": N_SEEDS,
            "training_seeds": TRAINING_SEEDS,
            "unit_of_analysis": "independent training seed; seed outcome = mean across frozen C1..C8 distance-6 deterministic evaluation episodes",
            "primary_condition": PRIMARY_CONDITION,
            "primary_endpoint": "harvest reward",
            "practical_threshold_per_seed": PRACTICAL_MARGIN,
            "qualifying_seeds_required": QUALIFYING_SEEDS_REQUIRED,
            "primary_test": "one-sided exact binomial test H0: p=0.5 vs p>0.5 on count of qualifying seeds; n=8; p(7/8)=0.03515625; p(8/8)=0.00390625",
            "alpha": ALPHA,
            "ordered_primaries_fixed_sequence": ORDERED_PRIMARIES,
            "secondary_tests": "paired exact sign-flip permutation tests with Holm correction within secondary family",
            "effect_size": "mean/median paired difference; relative difference; standardized paired d_z = mean(diff)/sd(diff) with Hedges correction where defined",
            "confidence_intervals": {"bootstrap_percentile_95": True, "n_bootstrap": BOOTSTRAP_N, "seed": BOOTSTRAP_SEED, "proportion_intervals": "Wilson 95%"},
            "missing_or_failed_runs": "recorded with reasons; never silently excluded",
        },
        "conditions": {
            "A_H1": {"receiver": "learned PPO", "substrate": "UTD RAW", "H": 1, "shuffle_history": False, "obs_dim": 32, "purpose": "primary learned receiver"},
            "A_H3": {"receiver": "learned PPO", "substrate": "UTD RAW", "H": 3, "shuffle_history": False, "obs_dim": 96, "purpose": "short history comparison"},
            "A_H5": {"receiver": "learned PPO", "substrate": "UTD RAW", "H": 5, "shuffle_history": False, "obs_dim": 160, "purpose": "extended history comparison"},
            "B_H1": {"receiver": "learned PPO", "substrate": "Scalar RAW (frozen parameters; 12-dim padded to 32)", "H": 1, "shuffle_history": False, "obs_dim": 32, "purpose": "UTD versus scalar stigmergy"},
            "C_H1": {"receiver": "learned PPO", "substrate": "UTD BLIND (substrate fields zero; resource/position retained)", "H": 1, "shuffle_history": False, "obs_dim": 32, "purpose": "substrate-independent control"},
            "C_H5": {"receiver": "learned PPO", "substrate": "UTD BLIND", "H": 5, "shuffle_history": False, "obs_dim": 160, "purpose": "position/history control"},
            "E_H1": {"receiver": "learned PPO", "substrate": "UTD spatially scrambled RAW (frozen permutation applied to all 5 substrate fields across 5 local blocks)", "H": 1, "shuffle_history": False, "obs_dim": 32, "purpose": "spatial substrate dependence"},
            "F_H5": {"receiver": "learned PPO", "substrate": "UTD RAW with temporal order of authorized H=5 history buffer shuffled each decision", "H": 5, "shuffle_history": True, "obs_dim": 160, "purpose": "temporal-history dependence"},
            "D_frozen": {"receiver": "Frozen OD-LGS", "substrate": "UTD RAW", "H": 0, "shuffle_history": False, "obs_dim": 32, "purpose": "preserved Stage 4 baseline; not rerun", "source": "results/stage4_discovery_records.json"},
        },
        "condition_information_budget": {
            "per_frame_dim": 32,
            "utd_raw": "5 blocks x (A,M,D,B,S,resource) + (x,y)",
            "scalar_raw": "5 blocks x (P,resource) + (x,y) = 12 real values, zero-padded to 32",
            "blind": "5 blocks x (0,0,0,0,0,resource) + (x,y)",
            "scrambled": "permutation (2,0,4,1,3) applied to each of A,M,D,B,S across 5 blocks; resource and position unchanged",
            "temporal_shuffle": "random permutation of the H=5 authorized history frames each decision; marginal multiset preserved; no future frames",
            "no_target_sender_privileged_inputs": True,
            "no_parameter_sharing_across_conditions": True,
        },
        "training_protocol": {
            "architecture": "feedforward PPO with explicit observation history window; independent actor and critic; six discrete actions",
            "existing_infrastructure_reused": [
                "PPODiscreteActor", "PPOCritic", "PPOAgent", "RolloutBuffer"
            ],
            "source": "UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py",
            "training_episodes_per_seed": TRAIN_EPISODES_PER_SEED,
            "distance_cycle": TRAIN_DISTANCE_CYCLE,
            "episode_horizon_steps": 800,
            "snapshot_global_step": 400,
            "sender_schedule": "DwellThenLeave: 400-step HARVEST at target; axis-first move to registered park; REST thereafter",
            "training_objective": "receiver total production reward",
            "ppo_config": PPO_CONFIG,
            "observation_normalization": "per-feature running mean/std saved in checkpoint; normalize clips to [-10,10]",
            "checkpoint_every_seed": True,
            "training_evaluation_separation": "training seeds 951001..951008; evaluation deterministic on frozen C1..C8 with separate eval RNG for F shuffle",
            "no_eval_data_for_training": True,
            "no_tuning_on_evaluation_episodes": True,
            "pilot_runs": "none used for confirmatory evaluation; any exploratory run excluded and documented",
        },
        "evaluation_protocol": {
            "configurations": "C1..C8 frozen from Stage 4 manifest",
            "primary_distance": EVAL_DISTANCE_PRIMARY,
            "secondary_distance": EVAL_DISTANCE_SECONDARY,
            "policy_action": "deterministic argmax",
            "episodes_per_seed_per_distance": 8,
            "eval_seed_base_for_F_shuffle": EVAL_SEED_BASE,
            "raw_data_saved_per_episode": True,
            "metrics_recorded": [
                "total return", "recovery return", "harvest return", "discovery success",
                "discovery time", "harvest frequency", "harvest location",
                "harvest at target", "harvest away from target", "resource depletion",
                "substrate state changes", "degradation penalty", "survival",
                "checkpoint identity", "configuration identity",
            ],
        },
        "leakage_validation": {
            "results_file": "results/stage5_leakage_tests.json",
            "n_tests": leakage["n_tests"],
            "n_passed": leakage["n_passed"],
            "all_passed": leakage["all_passed"],
            "training_blocked_if_any_failure": True,
        },
        "snapshots": snap_meta,
        "source_and_config_hashes": _hash_files(source_paths),
        "outputs": {
            "training_records": "results/stage5_training/records/{condition}/seed{seed}.json",
            "checkpoints": "results/stage5_checkpoints/{condition}/seed{seed}.pt",
            "evaluation_records": "results/stage5_eval_records/{condition}/seed{seed}_d{distance}.json",
            "raw_evaluation_data": "results/stage5_eval_raw/{condition}/seed{seed}/d{distance}_{config}.npz",
            "statistics": "results/stage5_stats/stage5_statistics.json",
            "oracle_calibration": "results/stage5_oracle/stage5_oracle_calibration.json",
            "oracle_reference": "results/stage5_oracle/stage5_harvest_oracle_reference.json",
            "integrity_manifest": "results/stage5_reproducibility_integrity_manifest.json",
            "final_report": "STAGE5_EXECUTION_REPORT.md",
        },
        "frozen_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    write_json(MANIFESTS_DIR / "stage5_execution_manifest.json", manifest)
    print(json.dumps({
        "manifest": "manifests/stage5_execution_manifest.json",
        "status": manifest["status"],
        "n_source_hashes": len(manifest["source_and_config_hashes"]),
        "leakage_all_passed": manifest["leakage_validation"]["all_passed"],
        "practical_margin": manifest["practical_margin"]["practical_margin_value"],
        "oracle_harvest": manifest["practical_margin"]["reference_value"],
        "frozen_at": manifest["frozen_at_utc"],
    }, indent=2))


if __name__ == "__main__":
    main()
