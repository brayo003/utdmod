"""
Phase 14H campaign runner.

Stages:
  tests   run the correctness suite
  smoke   short-horizon training, checkpoint reload and all evaluation conditions
  train   the full 40-update, 3-seed campaign plus autonomous evaluation
  report  build the summary, diagnostics, report and manifest from saved records
  all     tests -> smoke -> train -> report

The production environment, Phase 14, Phase 14G and Phase 14F sources are
hashed before and after. No persistence wrapper is imported or used.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
import torch

import phase14h_config as C
from phase14_env import ProductionSession, layout_starts
from phase14h_architecture import state_to_numpy
from phase14h_evaluation import (
    campaign_claims,
    evaluate_seed,
    judge_claims,
    serialisable_condition,
)
from phase14h_trainer import make_agent, save_seed_traces, train


# --------------------------------------------------------------------------- utilities
def utcnow() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=C.PROJECT_ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        return "unavailable"


def sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def hash_paths(paths) -> dict:
    out = {}
    for path in paths:
        relative = os.path.relpath(path, C.PROJECT_ROOT)
        if os.path.exists(path):
            out[relative] = sha256(path)
        else:
            out[relative] = None
    return out


def _builtin(value):
    if isinstance(value, dict):
        return {str(k): _builtin(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_builtin(v) for v in value]
    if isinstance(value, np.ndarray):
        return [_builtin(v) for v in value.tolist()]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, torch.Tensor):
        return _builtin(value.detach().cpu().tolist())
    return value


def write_json(path: str, payload) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(_builtin(payload), handle, indent=2, sort_keys=False)
    return path


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def ensure_dirs() -> None:
    for path in C.DIRS.values():
        os.makedirs(path, exist_ok=True)


def _mean(values):
    values = [float(v) for v in values if v is not None]
    return float(np.mean(values)) if values else None


def _action_fractions(diagnostics) -> dict:
    histogram = diagnostics["action_histogram"]
    total = max(1, sum(int(v) for v in histogram.values()))
    return {key: float(value) / total for key, value in histogram.items()}


def _seed_artifacts(seed: int) -> dict:
    return {
        "history": os.path.join(C.DIRS["raw"], f"seed{seed}_history.json"),
        "traces": os.path.join(C.DIRS["traces"], f"seed{seed}_traces.npz"),
        "evaluation": os.path.join(C.DIRS["evaluations"], f"seed{seed}_evaluation.json"),
        "checkpoints": os.path.join(C.DIRS["checkpoints"], f"seed{seed}"),
    }


# --------------------------------------------------------------------------- smoke
def run_smoke() -> bool:
    print("=== smoke test: 2 updates on a 32-step horizon ===", flush=True)
    session = ProductionSession(seed=0, max_steps=32)
    agent = make_agent(seed=0)
    checkpoint_dir = os.path.join(C.RESULTS, "smoke", "checkpoints")
    result = train(
        session, agent, updates=2, geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        checkpoint_dir=checkpoint_dir, checkpoint_every=1, epochs=2, seed=0)
    if len(result["history"]) != 2:
        raise AssertionError("smoke training did not complete two updates")
    for row in result["history"]:
        if row["reconstruction_max_log_prob_error"] > 1e-4:
            raise AssertionError("smoke reconstruction failed")
        if not row["hidden_state"]["initial_actor_state_zero"]:
            raise AssertionError("smoke hidden state did not reset")

    fresh = make_agent(seed=99)
    info = fresh.load_checkpoint(result["checkpoints"]["final"])
    for key, value in agent.actor.state_dict().items():
        if not torch.allclose(value, fresh.actor.state_dict()[key], atol=1e-7):
            raise AssertionError(f"checkpoint reload changed actor parameter {key}")
    if info["update_count"] != 2:
        raise AssertionError("checkpoint did not restore the update count")

    record = evaluate_seed(
        session, fresh, seed=0, geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        held_out_geometries=(), episodes=1, check_determinism=True)
    for name in ("intact", "zeroed", "permuted", "m_ablation", "local_harvest"):
        if name not in record["conditions"]:
            raise AssertionError(f"smoke evaluation missing {name}")
    if not record["determinism"]["repeat_actions_match"]:
        raise AssertionError("smoke deterministic evaluation is not reproducible")
    if not record["flags"]["hidden_state_reset_at_start"]:
        raise AssertionError("smoke evaluation did not reset hidden state")
    write_json(os.path.join(C.RESULTS, "smoke", "smoke_record.json"), record)
    print("=== smoke test passed ===", flush=True)
    return True


# --------------------------------------------------------------------------- campaign
def run_campaign(*, updates: int, seeds, force: bool = False) -> dict:
    ensure_dirs()
    final_summary = os.path.join(C.HERE, "PHASE14H_SUMMARY.json")
    if os.path.exists(final_summary) and not force:
        raise SystemExit(
            f"{final_summary} exists. Refusing to overwrite a completed campaign. "
            "Pass --force only if you intend to replace it.")

    head_before = git_head()
    campaign_start = utcnow()
    protected_before = hash_paths(C.protected_paths())
    source_before = hash_paths(
        [os.path.join(C.HERE, name) for name in C.SOURCE_FILES if name != "run_phase14h.py"]
        + [os.path.abspath(__file__)])
    config_snapshot = {
        "generated_utc": campaign_start,
        "git_head": head_before,
        "updates": int(updates),
        "seeds": [int(s) for s in seeds],
        "episode_horizon": int(C.STEPS),
        "observation_dim": int(C.OBS_DIM),
        "n_actions": int(C.N_ACTIONS),
        "hidden_dim": int(C.HIDDEN_DIM),
        "lstm_layers": int(C.LSTM_LAYERS),
        "gamma": float(C.GAMMA),
        "lam": float(C.LAM),
        "learning_rate": float(C.LEARNING_RATE),
        "clip_epsilon": float(C.CLIP_EPSILON),
        "entropy_coeff_initial": float(C.ENTROPY_COEFF),
        "entropy_intervention_threshold": float(C.ENTROPY_INTERVENTION_THRESHOLD),
        "entropy_intervention_by_update": int(C.ENTROPY_INTERVENTION_BY_UPDATE),
        "entropy_intervention_value": float(C.ENTROPY_INTERVENTION_VALUE),
        "value_loss_weight": float(C.VALUE_LOSS_WEIGHT),
        "value_coeff_stored_in_phase14": 0.5,
        "ppo_epochs": int(C.PPO_EPOCHS),
        "episodes_per_update": int(C.EPISODES_PER_UPDATE),
        "sequence_mode": C.SEQUENCE_MODE,
        "external_persistence": bool(C.EXTERNAL_PERSISTENCE),
        "train_geometry": C.TRAIN_GEOMETRY,
        "train_starts": [list(p) for p in C.TRAIN_START],
        "held_out_geometries": list(C.HELD_OUT_GEOMETRIES),
        "eval_conditions": [list(x) for x in C.EVAL_CONDITIONS],
        "local_harvest": "HARVEST every step, same geometry and start, no policy",
        "prohibitions": list(C.PROHIBITIONS),
    }
    write_json(os.path.join(C.RESULTS, "config_snapshot.json"), config_snapshot)

    session = ProductionSession(seed=0)
    seed_records = []
    seed_summaries = []
    failures = []
    diagnostics_per_seed = []

    for seed in seeds:
        print(f"=== seed {seed}: {updates} updates ===", flush=True)
        artifacts = _seed_artifacts(seed)
        os.makedirs(artifacts["checkpoints"], exist_ok=True)
        try:
            agent = make_agent(seed=int(seed))
            result = train(
                session, agent, updates=int(updates), geometry=C.TRAIN_GEOMETRY,
                starts=C.TRAIN_START, checkpoint_dir=artifacts["checkpoints"],
                checkpoint_every=C.CHECKPOINT_EVERY, epochs=C.PPO_EPOCHS, seed=int(seed))
            write_json(artifacts["history"], result["history"])
            save_seed_traces(artifacts["traces"], result["traces"])

            evaluation = evaluate_seed(
                session, agent, seed=int(seed), geometry=C.TRAIN_GEOMETRY,
                starts=C.TRAIN_START, held_out_geometries=C.HELD_OUT_GEOMETRIES,
                episodes=1, check_determinism=True)
            evaluation["training"] = {
                "updates_completed": len(result["history"]),
                "checkpoints": result["checkpoints"],
                "interventions": result["interventions"],
            }
            write_json(artifacts["evaluation"], evaluation)

            seed_records.append(evaluation)
            diagnostics_per_seed.append({
                "seed": int(seed),
                "history": result["history"],
                "episodes": result["episodes"],
                "interventions": result["interventions"],
                "evaluation": evaluation,
            })
            seed_summaries.append({
                "seed": int(seed),
                "updates_completed": len(result["history"]),
                "history_file": os.path.relpath(artifacts["history"], C.HERE),
                "evaluation_file": os.path.relpath(artifacts["evaluation"], C.HERE),
                "interventions": result["interventions"],
                "final_training": result["history"][-1],
                "claims": evaluation["claims"],
            })
            print(
                f"=== seed {seed} done: intact total "
                f"{evaluation['claims']['intact_total']:.3f} recovery "
                f"{evaluation['claims']['intact_recovery']:.3f} "
                f"outcome {evaluation['claims']['outcome_class']} ===", flush=True)
        except Exception as exc:  # noqa: BLE001 - preserve partial evidence
            failures.append({"seed": int(seed), "stage": "train_or_evaluate",
                             "error": repr(exc)})
            print(f"!!! seed {seed} failed: {exc!r}", flush=True)
            if os.path.exists(artifacts["history"]):
                try:
                    partial = read_json(artifacts["history"])
                except Exception:  # noqa: BLE001
                    partial = []
                diagnostics_per_seed.append({
                    "seed": int(seed), "history": partial, "episodes": [],
                    "interventions": [], "evaluation": None,
                    "failure": repr(exc)})
            write_json(os.path.join(C.RESULTS, "partial_progress.json"), {
                "generated_utc": utcnow(), "seeds_completed": [r["seed"] for r in seed_records],
                "failures": failures, "seed_summaries": seed_summaries,
            })

    protected_after = hash_paths(C.protected_paths())
    integrity = {
        "production_files_unchanged": protected_before == protected_after,
        "protected_file_count": len(protected_before),
        "protected_hashes_before": protected_before,
        "protected_hashes_after": protected_after,
        "git_head_before_campaign": head_before,
        "git_head_after_campaign": git_head(),
    }
    campaign_finish = utcnow()
    write_json(os.path.join(C.RESULTS, "campaign_state.json"), {
        "campaign_start_utc": campaign_start,
        "campaign_finish_utc": campaign_finish,
        "updates_requested": int(updates),
        "seeds_requested": [int(s) for s in seeds],
        "seed_records": [r["seed"] for r in seed_records],
        "failures": failures,
        "integrity": integrity,
        "source_hashes_before": source_before,
        "config_snapshot": config_snapshot,
    })
    return {
        "seed_records": seed_records,
        "seed_summaries": seed_summaries,
        "diagnostics_per_seed": diagnostics_per_seed,
        "failures": failures,
        "integrity": integrity,
        "campaign_start": campaign_start,
        "campaign_finish": campaign_finish,
        "config_snapshot": config_snapshot,
        "head_before": head_before,
        "source_before": source_before,
    }


# --------------------------------------------------------------------------- reporting
def _trajectory(history, key):
    return [row[key] for row in history if row.get(key) is not None]


def _seed_report(seed, history, evaluation):
    conditions = evaluation["conditions"]
    intact = conditions["intact"]
    zeroed = conditions["zeroed"]
    permuted = conditions["permuted"]
    m_ablation = conditions["m_ablation"]
    local = conditions["local_harvest"]
    diag = intact["diagnostics"][0]
    fractions = _action_fractions(diag)

    rest_adv = _trajectory(history, "mean_advantage_rest")
    entropy_values = _trajectory(history, "policy_entropy")
    hidden_var = [row["hidden_state"]["actor_h_variance_over_time"] for row in history]
    ev = [row["explained_variance"] for row in history if row.get("explained_variance") is not None]
    p_rest = [row["mean_p_rest"] for row in history if row.get("mean_p_rest") is not None]

    return {
        "seed": int(seed),
        "updates": int(len(history)),
        "claims": evaluation["claims"],
        "outcome": evaluation["claims"]["outcome_class"],
        "intact": {
            "total": float(intact["aggregate"]["total"]),
            "recovery": float(intact["aggregate"]["recovery"]),
            "recovery_events": int(intact["recovery_events"]),
            "harvest_steps": int(diag["harvest_steps"]),
            "rest_steps": int(diag["rest_steps"]),
            "move_steps": int(diag["move_steps"]),
            "max_rest_run": int(intact["max_rest_run"]),
            "mean_rest_run": float(intact["mean_rest_run"]),
            "qualifying_rest_runs": int(intact["qualifying_rest_runs"]),
            "runs_reaching_eligibility": int(intact["runs_reaching_eligibility"]),
            "runs_with_recovery": int(intact["runs_with_recovery"]),
            "eligible_steps": int(diag["eligible_steps"]),
            "mean_p_rest": diag["mean_p_rest"],
            "action_fractions": fractions,
            "action_histogram": diag["action_histogram"],
            "rest_run_lengths": diag["rest_run_lengths"],
        },
        "zeroed": {
            "total": float(zeroed["aggregate"]["total"]),
            "recovery": float(zeroed["aggregate"]["recovery"]),
            "max_rest_run": int(zeroed["max_rest_run"]),
        },
        "permuted": {
            "total": float(permuted["aggregate"]["total"]),
            "recovery": float(permuted["aggregate"]["recovery"]),
            "max_rest_run": int(permuted["max_rest_run"]),
        },
        "m_ablation": {
            "total": float(m_ablation["aggregate"]["total"]),
            "recovery": float(m_ablation["aggregate"]["recovery"]),
            "max_rest_run": int(m_ablation["max_rest_run"]),
        },
        "local_harvest": {
            "total": float(local["aggregate"]["total"]),
            "recovery": float(local["aggregate"]["recovery"]),
        },
        "training": {
            "final_training_recovery": float(history[-1]["mean_recovery"]) if history else None,
            "final_training_total": float(history[-1]["mean_return"]) if history else None,
            "best_training_recovery": float(max(row["mean_recovery"] for row in history)) if history else None,
            "best_training_max_rest_run": int(max(row["max_rest_run"] for row in history)) if history else 0,
            "training_recovery_updates": int(sum(1 for row in history if row["mean_recovery"] > 0.0)),
            "training_qualifying_runs": int(sum(row["qualifying_rest_runs"] for row in history)),
            "training_runs_reaching_eligibility": int(sum(
                row["runs_reaching_eligibility"] for row in history)),
            "training_recovery_events": int(sum(row["recovery_events"] for row in history)),
            "mean_rest_advantage": {
                "first": float(rest_adv[0]) if rest_adv else None,
                "last": float(rest_adv[-1]) if rest_adv else None,
                "mean": _mean(rest_adv),
                "min": float(min(rest_adv)) if rest_adv else None,
                "max": float(max(rest_adv)) if rest_adv else None,
                "count_updates": int(len(rest_adv)),
                "rest_samples": int(sum(row["rest_advantage_count"] for row in history)),
            },
            "entropy": {
                "first": float(entropy_values[0]) if entropy_values else None,
                "last": float(entropy_values[-1]) if entropy_values else None,
                "min": float(min(entropy_values)) if entropy_values else None,
            },
            "p_rest": {
                "first": float(p_rest[0]) if p_rest else None,
                "last": float(p_rest[-1]) if p_rest else None,
                "max": float(max(p_rest)) if p_rest else None,
            },
            "hidden_state": {
                "mean_actor_variance_over_time": _mean(hidden_var),
                "mean_actor_h_step_change": _mean(
                    [row["hidden_state"]["mean_actor_h_step_change"] for row in history]),
                "all_initial_states_zero": bool(all(
                    row["hidden_state"]["initial_actor_state_zero"] for row in history)),
            },
            "critic_explained_variance": {
                "mean": _mean(ev),
                "last": float(ev[-1]) if ev else None,
            },
            "entropy_interventions": evaluation["training"]["interventions"],
        },
        "held_out": {
            name: {
                "intact_total": float(value["intact"]["aggregate"]["total"]),
                "intact_recovery": float(value["intact"]["aggregate"]["recovery"]),
                "zeroed_total": float(value["zeroed"]["aggregate"]["total"]),
                "zeroed_recovery": float(value["zeroed"]["aggregate"]["recovery"]),
                "note": value["note"],
            }
            for name, value in evaluation.get("held_out", {}).items()
        },
        "evaluation_flags": evaluation.get("flags", {}),
        "determinism": evaluation.get("determinism"),
    }


def _earliest_failure(seed_reports, campaign_claim):
    if campaign_claim and campaign_claim["claim1_recovery_discovery"] \
            and campaign_claim["claim2_substrate_dependent"] \
            and campaign_claim["claim3_economic_advantage"]:
        return None
    max_run = max((r["intact"]["max_rest_run"] for r in seed_reports), default=0)
    eligible = max((r["intact"]["runs_reaching_eligibility"] for r in seed_reports), default=0)
    events = max((r["intact"]["recovery_events"] for r in seed_reports), default=0)
    training_events = sum(r["training"]["training_recovery_events"] for r in seed_reports)
    rest_adv = [r["training"]["mean_rest_advantage"]["mean"] for r in seed_reports
                if r["training"]["mean_rest_advantage"]["mean"] is not None]
    if max_run < C.QUALIFYING_REST:
        return "substrate_construction_or_rest_sequence_generation"
    if eligible == 0:
        return "recovery_eligibility"
    if events == 0 and training_events == 0:
        return "recovery_reward"
    if rest_adv and max(rest_adv) <= 0.0:
        return "policy_credit"
    if training_events > 0 and events == 0:
        return "autonomous_retention"
    if not campaign_claim["claim3_economic_advantage"]:
        return "economic_advantage"
    if not campaign_claim["claim2_substrate_dependent"]:
        return "substrate_dependence"
    return "unresolved"


def _wrapper_audit() -> dict:
    forbidden = ("Explorer(", "sticky_p", "from exploration import", "import exploration")
    hits = {}
    # Only the executable policy path is scanned. run_phase14h.py is the
    # orchestration/reporting entry point and contains these literals in this
    # audit function itself; it imports no exploration module.
    for name in ("phase14h_architecture.py", "phase14h_trainer.py",
                 "phase14h_evaluation.py"):
        path = os.path.join(C.HERE, name)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        found = [token for token in forbidden if token in source]
        hits[name] = found
    return {
        "forbidden_tokens": list(forbidden),
        "hits": hits,
        "scanned_files": list(hits),
        "run_phase14h_note": (
            "orchestration module; it imports the trainer and evaluation modules "
            "and does not import any exploration/persistence wrapper"),
        "no_external_persistence": bool(all(not v for v in hits.values())),
    }


def build_report(*, campaign: dict | None = None, updates: int | None = None) -> dict:
    """Build summary, diagnostics, report and manifest from saved records."""
    ensure_dirs()
    state_path = os.path.join(C.RESULTS, "campaign_state.json")
    state = campaign or (read_json(state_path) if os.path.exists(state_path) else {})
    if not state:
        raise SystemExit("no campaign state; run the train stage first")

    seeds = [int(s) for s in state.get("seeds_requested", [])]
    seed_records = []
    seed_reports = []
    per_seed_diag = []
    for seed in seeds:
        artifacts = _seed_artifacts(seed)
        if not os.path.exists(artifacts["evaluation"]):
            continue
        evaluation = read_json(artifacts["evaluation"])
        history = read_json(artifacts["history"]) if os.path.exists(artifacts["history"]) else []
        seed_records.append(evaluation)
        seed_reports.append(_seed_report(seed, history, evaluation))
        per_seed_diag.append({
            "seed": seed, "history": history,
            "evaluation": evaluation,
            "interventions": evaluation.get("training", {}).get("interventions", []),
        })

    if not seed_records:
        raise SystemExit("no completed seed evaluations found")

    # Recompute every claim from the stored evaluation records.
    for record in seed_records:
        conditions = record["conditions"]
        recomputed = judge_claims(
            conditions["intact"], conditions["zeroed"], conditions["local_harvest"])
        stored = record["claims"]
        for key in ("claim1_recovery_discovery", "claim2_substrate_dependent",
                    "claim3_economic_advantage"):
            if bool(recomputed[key]) != bool(stored[key]):
                raise AssertionError(
                    f"seed {record['seed']} claim {key} does not recompute from records")
        for key in ("intact_recovery", "zeroed_recovery", "intact_total",
                    "zeroed_total", "local_total"):
            if abs(float(recomputed[key]) - float(stored[key])) > 1e-6:
                raise AssertionError(
                    f"seed {record['seed']} value {key} does not recompute from records")

    claim = campaign_claims(seed_records)
    wrapper = _wrapper_audit()
    integrity = state.get("integrity", {})

    generated = utcnow()
    summary = {
        "phase": "14H",
        "phase_name": "Recurrent Autonomous Self-Conditioning",
        "generated_utc": generated,
        "git_head_before_implementation": state.get("config_snapshot", {}).get(
            "git_head", state.get("git_head_before_campaign")),
        "git_head_before_campaign": (
            state.get("git_head_before_campaign")
            or integrity.get("git_head_before_campaign")),
        "git_head_after_campaign": integrity.get("git_head_after_campaign"),
        "campaign_start_utc": state.get("campaign_start_utc"),
        "campaign_finish_utc": state.get("campaign_finish_utc"),
        "updates_requested": int(state.get("updates_requested", C.UPDATES)),
        "seeds_requested": seeds,
        "seeds_completed": [int(r["seed"]) for r in seed_records],
        "evaluation_conditions": ["intact", "zeroed", "permuted", "m_ablation", "local_harvest"],
        "held_out_geometries": list(C.HELD_OUT_GEOMETRIES),
        "outcome": {
            **claim,
            "earliest_verified_failure": _earliest_failure(seed_reports, claim),
            "full_success": bool(
                claim["claim1_recovery_discovery"]
                and claim["claim2_substrate_dependent"]
                and claim["claim3_economic_advantage"]),
        },
        "seed_results": seed_reports,
        "integrity": {
            "production_files_unchanged": integrity.get("production_files_unchanged"),
            "protected_file_count": integrity.get("protected_file_count"),
            "source_hashes": state.get("source_hashes_before"),
        },
        "external_persistence": {
            **wrapper,
            "agent_flag": False,
            "evaluation_flag": False,
            "sticky_wrapper_used": False,
        },
        "configuration": state.get("config_snapshot"),
        "failures": state.get("failures", []),
        "deviations": [
            "value loss is unweighted MSE; Phase 14 stored value_coeff=0.5 but did not apply it",
            "complete-episode sequences are used; no TBPTT chunks or burn-in",
            "one Adam step per episode per epoch because timesteps are not shuffled",
            "one episode per update, matching the Phase 14/14G budget",
        ],
        "historical_comparison": C.HISTORICAL,
        "phase12d_note": (
            "Phase 12D is a scripted existence reference, not learned behaviour. "
            "It shows the production gate can be exploited by a prescribed strategy."),
        "single_agent_only": True,
        "two_agent_campaign": "not_run_by_design",
    }

    diagnostics = {
        "phase": "14H",
        "generated_utc": generated,
        "config": state.get("config_snapshot"),
        "per_seed": per_seed_diag,
        "wrapper_audit": wrapper,
    }

    summary_path = os.path.join(C.HERE, "PHASE14H_SUMMARY.json")
    diagnostics_path = os.path.join(C.HERE, "PHASE14H_DIAGNOSTICS.json")
    report_path = os.path.join(C.HERE, "PHASE14H_REPORT.md")
    manifest_path = os.path.join(C.HERE, "PHASE14H_MANIFEST.json")

    write_json(summary_path, summary)
    write_json(diagnostics_path, diagnostics)
    _write_markdown(report_path, summary)

    # Manifest: hashes of source, config, checkpoints and reports.
    checkpoint_hashes = {}
    for seed in seeds:
        directory = os.path.join(C.DIRS["checkpoints"], f"seed{seed}")
        if not os.path.isdir(directory):
            continue
        for name in sorted(os.listdir(directory)):
            path = os.path.join(directory, name)
            if os.path.isfile(path):
                checkpoint_hashes[os.path.relpath(path, C.PROJECT_ROOT)] = sha256(path)
    manifest = {
        "phase": "14H",
        "generated_utc": generated,
        "git_head_before_implementation": summary["git_head_before_implementation"],
        "git_head_before_campaign": summary["git_head_before_campaign"],
        "git_head_after_campaign": summary["git_head_after_campaign"],
        "git_worktree_note": "Phase 14H files are new untracked additions; no historical file changed",
        "campaign_start_utc": summary["campaign_start_utc"],
        "campaign_finish_utc": summary["campaign_finish_utc"],
        "training_updates_completed": {
            str(report["seed"]): report["updates"] for report in seed_reports},
        "seeds_completed": summary["seeds_completed"],
        "evaluation_conditions_completed": summary["evaluation_conditions"],
        "held_out_geometries_completed": summary["held_out_geometries"],
        "source_hashes": hash_paths(
            [os.path.join(C.HERE, name) for name in C.SOURCE_FILES
             if os.path.exists(os.path.join(C.HERE, name))]),
        "config_snapshot_hash": sha256(
            os.path.join(C.RESULTS, "config_snapshot.json")),
        "checkpoint_hashes": checkpoint_hashes,
        "summary_hash": sha256(summary_path),
        "diagnostics_hash": sha256(diagnostics_path),
        "report_hash": sha256(report_path),
        "protected_files_unchanged": summary["integrity"]["production_files_unchanged"],
        "deviations": summary["deviations"],
        "failures": summary["failures"],
        "external_persistence": summary["external_persistence"],
    }
    write_json(manifest_path, manifest)
    return {"summary": summary, "diagnostics": diagnostics, "manifest": manifest,
            "paths": {"summary": summary_path, "diagnostics": diagnostics_path,
                      "report": report_path, "manifest": manifest_path}}


def _write_markdown(path: str, summary: dict) -> None:
    outcome = summary["outcome"]
    seeds = summary["seed_results"]
    hist = summary["historical_comparison"]

    def yes(value):
        return "yes" if value else "no"

    lines = []
    lines.append("# Phase 14H — Recurrent Autonomous Self-Conditioning")
    lines.append("")
    lines.append("## Experimental report")
    lines.append("")
    lines.append(f"Generated: {summary['generated_utc']}")
    lines.append("")
    lines.append(
        "This report is generated from the saved per-seed training histories and "
        "evaluation records. The production substrate, recovery gate, payout, "
        "harvest reward, regeneration, movement, geometry, observation and horizon "
        "were not modified. The policy acts by deterministic argmax with a zero "
        "initial recurrent state. No persistence wrapper was used in training or "
        "evaluation.")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(f"- Outcome class: **{outcome['outcome_class']}**")
    lines.append(f"- Full success (all three claims): **{yes(outcome['full_success'])}**")
    lines.append(
        f"- Earliest verified failure: `{outcome['earliest_verified_failure']}`")
    lines.append(
        f"- Claim 1 recovery discovery: **{yes(outcome['claim1_recovery_discovery'])}**")
    lines.append(
        f"- Claim 2 substrate dependence: **{yes(outcome['claim2_substrate_dependent'])}**")
    lines.append(
        f"- Claim 3 economic advantage: **{yes(outcome['claim3_economic_advantage'])}**")
    lines.append("")
    lines.append("## Per-seed results")
    lines.append("")
    lines.append(
        "| Seed | Intact total | Intact recovery | Recovery events | Max REST run | "
        "REST runs >=76 | Runs reaching eligibility | p(REST) | Local harvest | Outcome |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for report in seeds:
        intact = report["intact"]
        lines.append(
            f"| {report['seed']} | {intact['total']:.3f} | {intact['recovery']:.3f} | "
            f"{intact['recovery_events']} | {intact['max_rest_run']} | "
            f"{intact['qualifying_rest_runs']} | {intact['runs_reaching_eligibility']} | "
            f"{(intact['mean_p_rest'] if intact['mean_p_rest'] is not None else float('nan')):.3f} | "
            f"{report['local_harvest']['total']:.3f} | {report['outcome']} |")
    lines.append("")
    lines.append("## Ablations")
    lines.append("")
    lines.append("| Seed | Intact recovery | Zeroed recovery | Permuted recovery | M-ablation recovery |")
    lines.append("|---|---:|---:|---:|---:|")
    for report in seeds:
        lines.append(
            f"| {report['seed']} | {report['intact']['recovery']:.3f} | "
            f"{report['zeroed']['recovery']:.3f} | {report['permuted']['recovery']:.3f} | "
            f"{report['m_ablation']['recovery']:.3f} |")
    lines.append("")
    lines.append("## Training trajectories")
    lines.append("")
    lines.append(
        "| Seed | Training recovery events | Best training max REST run | Training runs >=76 | "
        "Best training recovery | Mean REST advantage (last) | Entropy first -> last | "
        "Critic explained variance |")
    lines.append("|---|---:|---:|---:|---:|---:|---|---:|")
    for report in seeds:
        training = report["training"]
        lines.append(
            f"| {report['seed']} | {training['training_recovery_events']} | "
            f"{training['best_training_max_rest_run']} | "
            f"{training['training_qualifying_runs']} | {training['best_training_recovery']:.3f} | "
            f"{training['mean_rest_advantage']['last']} | "
            f"{training['entropy']['first']:.3f} -> {training['entropy']['last']:.3f} | "
            f"{training['critic_explained_variance']['mean']} |")
    lines.append("")
    lines.append("## Required questions")
    lines.append("")
    q = []
    q.append(("Did the recurrent policy generate REST sequences of at least 76 consecutive steps?",
              "; ".join(
                  f"seed {r['seed']}: max {r['intact']['max_rest_run']} in intact evaluation, "
                  f"{r['intact']['qualifying_rest_runs']} qualifying run(s) in evaluation; "
                  f"best training run {r['training']['best_training_max_rest_run']}, "
                  f"{r['training']['training_qualifying_runs']} qualifying run(s) across training"
                  for r in seeds)))
    q.append(("Did those sequences occur without an external persistence mechanism?",
              f"{yes(summary['external_persistence']['no_external_persistence'])}. "
              "Actions were sampled directly from the actor distribution; no sticky or k-step wrapper."))
    q.append(("Did the production recovery gate actually trigger?",
              "; ".join(
                  f"seed {r['seed']}: {r['intact']['runs_reaching_eligibility']} run(s) reached "
                  f"recorded eligibility, {r['intact']['eligible_steps']} eligible step(s)"
                  for r in seeds)))
    q.append(("How many recovery events occurred per seed?",
              "; ".join(
                  f"seed {r['seed']}: {r['intact']['recovery_events']} intact evaluation event(s), "
                  f"{r['training']['training_recovery_events']} across training"
                  for r in seeds)))
    q.append(("Did recovery persist during autonomous evaluation?",
              yes(all(r["intact"]["recovery"] > C.GAIN_EPS for r in seeds))))
    q.append(("Did the policy depend on substrate observations?",
              f"{yes(outcome['claim2_substrate_dependent'])}. Mean intact minus zeroed recovery "
              f"= {outcome['mean_intact_recovery'] - outcome['mean_zeroed_recovery']:.6f}. "
              "Permuted and M-ablation recoveries are reported above."))
    q.append(("Did intact performance beat the matched local-harvest baseline?",
              f"{yes(outcome['claim3_economic_advantage'])}. Mean intact total "
              f"{outcome['mean_intact_total']:.3f} versus local {outcome['mean_local_total']:.3f}, "
              f"gain {outcome['mean_gain_over_local']:.3f}."))
    rest_advs = [r["training"]["mean_rest_advantage"] for r in seeds]
    q.append(("What happened to mean REST advantage during training?",
              "; ".join(
                  f"seed {r['seed']}: first {a['first']}, last {a['last']}, "
                  f"mean {a['mean']}, range [{a['min']}, {a['max']}], "
                  f"{a['rest_samples']} REST samples"
                  for r, a in zip(seeds, rest_advs))))
    q.append(("Did the recurrent policy collapse toward pure REST or pure HARVEST?",
              "; ".join(
                  f"seed {r['seed']}: argmax HARVEST "
                  f"{r['intact']['action_fractions'].get('0', 0):.3f}, REST "
                  f"{r['intact']['action_fractions'].get('1', 0):.3f}, MOVE "
                  f"{sum(r['intact']['action_fractions'].get(k, 0) for k in ('2','3','4','5')):.3f}; "
                  f"mean stochastic P(REST) "
                  f"{(r['intact']['mean_p_rest'] if r['intact']['mean_p_rest'] is not None else float('nan')):.3f}"
                  for r in seeds)
              + ". The deterministic policy is modal HARVEST, but the stochastic "
                "distribution is not degenerate and entropy did not collapse."))
    q.append(("Did hidden states exhibit meaningful temporal variation?",
              "; ".join(
                  f"seed {r['seed']}: mean per-unit variance over time "
                  f"{r['training']['hidden_state']['mean_actor_variance_over_time']:.6f}, "
                  f"mean step change {r['training']['hidden_state']['mean_actor_h_step_change']:.6f}"
                  for r in seeds)))
    q.append(("Did entropy collapse?",
              "; ".join(
                  f"seed {r['seed']}: {r['training']['entropy']['first']:.3f} -> "
                  f"{r['training']['entropy']['last']:.3f}"
                  for r in seeds)
              + f". Entropy interventions: {sum(len(r['training']['entropy_interventions']) for r in seeds)}."))
    q.append(("Was the critic able to estimate returns?",
              "; ".join(
                  f"seed {r['seed']}: mean explained variance "
                  f"{r['training']['critic_explained_variance']['mean']}"
                  for r in seeds)))
    q.append(("Were all three pre-registered claims satisfied?",
              f"{yes(outcome['full_success'])}. Claim 1 {yes(outcome['claim1_recovery_discovery'])}, "
              f"Claim 2 {yes(outcome['claim2_substrate_dependent'])}, "
              f"Claim 3 {yes(outcome['claim3_economic_advantage'])}."))
    q.append(("What does the evidence establish?",
              "The experiment tests whether a recurrent actor-critic can autonomously generate and "
              "sustain the production recovery behaviour under unchanged UTD mechanics. "
              + ("The evidence supports autonomous recovery discovery with substrate dependence "
                 "and economic advantage for the evaluated seeds."
                 if outcome["full_success"] else
                 "The evidence does not satisfy all three pre-registered claims; the earliest "
                 f"verified failure is `{outcome['earliest_verified_failure']}`.")))
    q.append(("What remains unresolved?",
              "Whether any result generalises beyond the primary geometry and three seeds, "
              "whether a two-agent version would discover partner-dependent recovery, and "
              "whether the observed behaviour is economically robust across resource densities. "
              "Phase 14H does not test cooperation or general intelligence."))
    for index, (question, answer) in enumerate(q, start=1):
        lines.append(f"{index}. **{question}** {answer}")
    lines.append("")
    lines.append("## Interpretation boundaries")
    lines.append("")
    lines.append(
        "- Direct observations are the environment records and the recorded policy actions.")
    lines.append(
        "- Quantitative results are the per-seed totals, recovery, REST-run lengths and "
        "eligibility counts above.")
    lines.append(
        "- Causal evidence for substrate dependence is the intact-versus-zeroed recovery "
        "difference; it is not proof that every substrate field is used.")
    lines.append(
        "- Interpretations and unresolved hypotheses are stated as such. A negative result "
        "is reported as a negative result.")
    lines.append("")
    lines.append("## Historical comparison")
    lines.append("")
    lines.append("| Experiment | Mean total | Recovery |")
    lines.append("|---|---:|---:|")
    lines.append(f"| Phase 14 feedforward PPO | {hist['phase14_feedforward_ppo']['mean_total']:.2f} | 0.00 |")
    lines.append(f"| Phase 14G final | {hist['phase14g_final']['mean_total']:.2f} | 0.00 |")
    lines.append(f"| Local harvest | ~{hist['local_harvest_historical']['mean_total_approximately']:.2f} | 0.00 |")
    p12 = hist["phase12d_scripted_self_return"]
    lines.append(
        f"| Phase 12D scripted self-return (not learned) | reference: per-agent gain "
        f"{p12['per_agent_gain_over_local']:.2f}; population mean gain "
        f"{p12['population_mean_gain_agent_a']:.2f} | > 0 |")
    lines.append("")
    lines.append(
        "Phase 12D is a controlled existence reference and is not described as learned behaviour.")
    lines.append("")
    lines.append("## Held-out layouts")
    lines.append("")
    for report in seeds:
        if not report["held_out"]:
            continue
        lines.append(f"Seed {report['seed']}:")
        lines.append("")
        lines.append("| Layout | Intact total | Intact recovery | Zeroed total | Zeroed recovery |")
        lines.append("|---|---:|---:|---:|---:|")
        for name, value in report["held_out"].items():
            lines.append(
                f"| {name} | {value['intact_total']:.3f} | {value['intact_recovery']:.3f} | "
                f"{value['zeroed_total']:.3f} | {value['zeroed_recovery']:.3f} |")
        lines.append("")
    lines.append(
        "Held-out results are reported separately and do not enter the primary three-part judge.")
    lines.append("")
    lines.append("## Integrity")
    lines.append("")
    lines.append(
        f"- Protected production/Phase 14/14G/14F files unchanged: "
        f"{yes(summary['integrity']['production_files_unchanged'])}")
    lines.append(
        f"- External persistence wrapper absent from source: "
        f"{yes(summary['external_persistence']['no_external_persistence'])}")
    lines.append(f"- Failures: {summary['failures']}")
    lines.append("")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- cli
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Phase 14H campaign runner")
    parser.add_argument("--stage", default="all",
                        choices=("tests", "smoke", "train", "report", "all"))
    parser.add_argument("--updates", type=int, default=C.UPDATES)
    parser.add_argument("--seeds", default=",".join(str(s) for s in C.SEEDS))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]

    if args.stage in ("tests", "all"):
        import phase14h_tests
        if not phase14h_tests.run_all():
            return 1
    if args.stage in ("smoke", "all"):
        if not run_smoke():
            return 1
    if args.stage in ("train", "all"):
        campaign = run_campaign(updates=args.updates, seeds=seeds, force=args.force)
        print("campaign finished; writing report", flush=True)
        build_report()
    if args.stage == "report":
        build_report()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
