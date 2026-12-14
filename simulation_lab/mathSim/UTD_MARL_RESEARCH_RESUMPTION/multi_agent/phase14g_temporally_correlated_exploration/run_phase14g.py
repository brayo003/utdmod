"""
Phase 14G orchestration.

Stages
  integrity   hash protected files and record the working-tree state
  a           reproduce the Phase 14 UTD baseline (40 updates)
  b           sticky / k-step temporal exploration screening (16 updates)
  c           entropy-pressure screening (16 updates)
  d           combined exploration selected by the pre-registered rule (40 updates)
  e           frozen-policy scientific evaluation across seeds 0,1,2
  two_agent   independent decentralized pair, only if single-agent recovery is found
  all         integrity -> a -> b -> c -> d -> e -> (two_agent) -> report
  report      rebuild PHASE14G_REPORT.md from existing evidence (no training)

The production substrate, reward, observations and transitions are imported
from the validated Phase 14 adapter and are never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone

import numpy as np

import phase14g_config as C
import phase14g_analysis as A
import phase14g_evaluation as V
import phase14g_trainer as T
import exploration as EXP
import phase14_env as E
import ppo_trainer as P14T


# --------------------------------------------------------------------------- utilities
def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_default(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (set, tuple)):
        return list(value)
    raise TypeError(f"not JSON serialisable: {type(value)!r}")


def _write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=2, default=_json_default, sort_keys=False)
        fh.write("\n")


def _read_json(path: str):
    with open(path) as fh:
        return json.load(fh)


def _slim(obj):
    """Deep copy without the large per-step action/trace arrays (kept as NPZ)."""
    if isinstance(obj, dict):
        return {k: _slim(v) for k, v in obj.items()
                if k not in ("actions", "traces", "trace", "positions")}
    if isinstance(obj, list):
        return [_slim(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.integer, np.floating, np.bool_)):
        return obj.item()
    return obj


def _save_episode_npz(path: str, summaries) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    arrays = {}
    for i, summary in enumerate(summaries):
        trace = summary.get("trace") or {}
        for key, value in trace.items():
            arrays[f"ep{i}_{key}"] = np.asarray(value)
        arrays[f"ep{i}_actions"] = np.asarray(summary.get("actions", []), dtype=np.int16)
        if summary.get("positions"):
            arrays[f"ep{i}_positions"] = np.asarray(summary["positions"], dtype=np.int16)
    np.savez_compressed(path, **arrays)


def _mkdirs() -> None:
    for directory in C.DIRS.values():
        os.makedirs(directory, exist_ok=True)
    os.makedirs(C.RESULTS, exist_ok=True)


def _repo_root() -> str:
    out = subprocess.run(
        ["git", "-C", C.PROJECT_ROOT, "rev-parse", "--show-toplevel"],
        capture_output=True, text=True)
    return out.stdout.strip() or C.PROJECT_ROOT


def _git_head() -> str:
    out = subprocess.run(
        ["git", "-C", C.PROJECT_ROOT, "rev-parse", "HEAD"],
        capture_output=True, text=True)
    return out.stdout.strip()


def _protected_files():
    return list(C.PRODUCTION_FILES) + list(C.PHASE14_FILES) + list(C.PHASE14F_FILES)


def _protected_status() -> list:
    files = [os.path.relpath(p, _repo_root()) for p in _protected_files()]
    out = subprocess.run(
        ["git", "-C", _repo_root(), "status", "--porcelain", "--"] + files,
        capture_output=True, text=True)
    return [line for line in out.stdout.splitlines() if line.strip()]


def _hash_map(paths) -> dict:
    result = {}
    for path in paths:
        key = os.path.relpath(path, C.PROJECT_ROOT)
        result[key] = _sha256(path) if os.path.isfile(path) else None
    return result


def snapshot(label: str) -> dict:
    return {
        "label": label,
        "generated_utc": _utc(),
        "git_head": _git_head(),
        "protected_status": _protected_status(),
        "production_hashes": _hash_map(C.PRODUCTION_FILES),
        "phase14_hashes": _hash_map(C.PHASE14_FILES),
        "phase14f_hashes": _hash_map(C.PHASE14F_FILES),
        "source_hashes": _hash_map([os.path.join(C._HERE, name)
                                    for name in C.SOURCE_FILES
                                    if os.path.isfile(os.path.join(C._HERE, name))]),
    }


def integrity_report(before: dict, after: dict, *, directory_was_new: bool) -> dict:
    def same(a, b):
        return bool(a == b)

    production_unchanged = same(before["production_hashes"], after["production_hashes"])
    phase14_unchanged = same(before["phase14_hashes"], after["phase14_hashes"])
    phase14f_unchanged = same(before["phase14f_hashes"], after["phase14f_hashes"])
    status_unchanged = same(before["protected_status"], after["protected_status"])
    source_unchanged = same(before["source_hashes"], after["source_hashes"])
    return {
        "git_head": before["git_head"],
        "git_head_after": after["git_head"],
        "git_head_unchanged": before["git_head"] == after["git_head"],
        "production_unchanged": production_unchanged,
        "phase14_unchanged": phase14_unchanged,
        "phase14f_unchanged": phase14f_unchanged,
        "protected_status_unchanged": status_unchanged,
        "source_unchanged": source_unchanged,
        "directory_was_new": bool(directory_was_new),
        "protected_status_before": before["protected_status"],
        "protected_status_after": after["protected_status"],
        "hashes_before": before,
        "hashes_after": after,
        "valid": bool(production_unchanged and phase14_unchanged
                      and phase14f_unchanged and status_unchanged),
    }


# --------------------------------------------------------------------------- arms
def _single_session(**kwargs) -> E.ProductionSession:
    return E.ProductionSession(n_agents=1, obs_mode="full", max_steps=C.STEPS, **kwargs)


def _train_arm(name: str, cfg: dict, *, seed: int, updates: int,
               checkpoint_subdir: str, geometry: str = C.TRAIN_GEOMETRY,
               starts=C.TRAIN_START) -> tuple:
    session = _single_session()
    agent = T.make_agent(seed=seed, gamma=C.GAMMA, lam=C.LAM,
                         entropy_coeff=cfg.get("entropy_coeff", C.ENTROPY_BASELINE))
    checkpoint_dir = os.path.join(C.DIRS["checkpoints"], checkpoint_subdir)
    print(f"[14G] training {name} seed {seed} updates {updates}", flush=True)
    out = T.train(
        session, agent, cfg, updates=updates,
        episodes_per_update=C.EPISODES_PER_UPDATE, geometry=geometry,
        starts=starts, checkpoint_dir=checkpoint_dir,
        checkpoint_every=C.CHECKPOINT_EVERY, seed=seed, epochs=4)
    return session, agent, out


def _evaluate_arm(session, agent, cfg: dict, *, seed: int,
                  geometry: str = C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
                  stochastic_episodes: int = 0) -> dict:
    autonomous = V.evaluate_condition(
        session, [agent], geometry=geometry, starts=starts,
        view="full", scramble=False, label="autonomous",
        forced=False, deterministic=True, episodes=1, seed=seed)
    result = {"eval_autonomous": autonomous}
    if stochastic_episodes:
        result["eval_autonomous_stochastic"] = V.evaluate_condition(
            session, [agent], geometry=geometry, starts=starts,
            view="full", scramble=False, label="autonomous_stochastic",
            forced=False, deterministic=False, episodes=stochastic_episodes,
            seed=seed + 101)
    result["eval_forced"] = V.evaluate_condition(
        session, [agent], geometry=geometry, starts=starts,
        view="full", scramble=False, label="forced_exploration",
        forced=True, deterministic=False,
        episodes=max(2, stochastic_episodes), seed=seed + 202,
        explorer_cfg=cfg)
    return result


def _arm_raw(name: str, cfg: dict, seed: int, out: dict, evals: dict) -> dict:
    return {
        "name": name, "cfg": cfg, "seed": int(seed),
        "gamma": C.GAMMA, "lam": C.LAM,
        "history": out["history"], "episodes": out["episodes"],
        "checkpoints": out["checkpoints"],
        **evals,
    }


def _save_training_traces(name: str, traces) -> str:
    path = os.path.join(C.DIRS["traces"], f"train_{name}.npz")
    _save_episode_npz(path, [{"trace": trace} for trace in traces])
    return path


# --------------------------------------------------------------------------- stages
def stage_baseline() -> dict:
    name = "baseline"
    cfg = C.arm_cfg(name)
    session, agent, out = _train_arm(
        name, cfg, seed=C.SCREENING_SEED, updates=C.BASELINE_UPDATES,
        checkpoint_subdir="14g_a_baseline")
    evals = _evaluate_arm(session, agent, cfg, seed=C.SCREENING_SEED,
                          stochastic_episodes=0)
    _save_training_traces(name, out["traces"])

    phase14 = _read_json(os.path.join(C.PHASE14_DIR, "PHASE14_SUMMARY.json"))
    recorded = [float(row["mean_return"]) for row in
                phase14["stages"]["14b"]["utd_policy"]["history"]]
    ours = [float(row["mean_return"]) for row in out["history"]]
    n = min(len(recorded), len(ours))
    diffs = [abs(recorded[i] - ours[i]) for i in range(n)]
    max_diff = max(diffs) if diffs else float("inf")
    reproduction = {
        "phase14_recorded_first_two": recorded[:2],
        "phase14g_first_two": ours[:2],
        "max_abs_difference": float(max_diff),
        "updates_compared": int(n),
        "tolerance": 1e-4,
        "matched": bool(max_diff < 1e-4),
        "note": (
            "With k=1 and sticky_p=0 the trainer samples the actor and then "
            "the critic in the same order as Phase 14, and stores log pi. "
            "History should match the original run numerically."),
    }
    if not reproduction["matched"]:
        raise AssertionError(
            "baseline did not reproduce Phase 14: max |dreturn| = "
            f"{max_diff:.6g}")

    raw = _arm_raw(name, cfg, C.SCREENING_SEED, out, evals)
    raw["reproduction"] = reproduction
    _write_json(os.path.join(C.DIRS["raw"], "a_baseline.json"), _slim(raw))
    print(f"[14G] baseline reproduced, max |dreturn| = {max_diff:.3g}", flush=True)
    return _slim(raw)


def stage_screening(families=("B1", "B2", "C")) -> dict:
    _mkdirs()
    results = {}
    for name, cfg0 in C.ARMS.items():
        if cfg0.get("family") not in families:
            continue
        cfg = C.arm_cfg(name)
        session, agent, out = _train_arm(
            name, cfg, seed=C.SCREENING_SEED,
            updates=int(cfg["updates"]),
            checkpoint_subdir=f"14g_{name}")
        evals = _evaluate_arm(session, agent, cfg, seed=C.SCREENING_SEED,
                              stochastic_episodes=0)
        _save_training_traces(name, out["traces"])
        raw = _arm_raw(name, cfg, C.SCREENING_SEED, out, evals)
        _write_json(os.path.join(C.DIRS["raw"], f"{name}.json"), _slim(raw))
        results[name] = _slim(raw)
    return results


def _load_screening() -> dict:
    screening = {}
    for name, cfg in C.ARMS.items():
        if cfg.get("family") in ("B1", "B2", "C"):
            path = os.path.join(C.DIRS["raw"], f"{name}.json")
            if os.path.isfile(path):
                screening[name] = _read_json(path)
    return screening


def stage_combined() -> dict:
    baseline = _read_json(os.path.join(C.DIRS["raw"], "a_baseline.json"))
    screening = _load_screening()
    if not screening:
        raise RuntimeError("no screening results: run stages b and c first")
    cfg = A.select_combined(screening, baseline)
    print(f"[14G] combined config: sticky={cfg['sticky_p']} k={cfg['k']} "
          f"entropy={cfg['entropy_coeff']} -> {cfg['entropy_final']}", flush=True)
    session, agent, out = _train_arm(
        "d_combined", cfg, seed=C.SCREENING_SEED,
        updates=C.FINAL_UPDATES, checkpoint_subdir="14g_d_combined")
    evals = _evaluate_arm(session, agent, cfg, seed=C.SCREENING_SEED,
                          stochastic_episodes=C.EVAL_STOCHASTIC_EPISODES)
    _save_training_traces("d_combined", out["traces"])
    raw = _arm_raw("d_combined", cfg, C.SCREENING_SEED, out, evals)
    raw["resolved_cfg"] = cfg
    raw["selection"] = cfg.get("selection_rationale")
    _write_json(os.path.join(C.DIRS["raw"], "d_combined.json"), _slim(raw))
    return _slim(raw)


def _local_summary(session, geometry: str, starts) -> dict:
    run = V.run_local_harvest(session, geometry=geometry, starts=starts)
    summary = V.aggregate_episodes([run])
    summary.update({
        "label": "local_harvest", "view": "full", "scramble": False,
        "geometry": geometry, "starts": [tuple(p) for p in starts],
        "forced": False, "deterministic": True, "scripted": "local_harvest",
    })
    return summary


def _checkpoint_first(out: dict, seed: int):
    keys = sorted(k for k in out["checkpoints"] if k.startswith("update_"))
    return out["checkpoints"][keys[0]] if keys else None


def _evaluate_seed(agent, cfg: dict, *, seed: int, checkpoint: str,
                   primary: bool) -> dict:
    session = _single_session()
    intact = V.evaluate_condition(
        session, [agent], geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="full", scramble=False, label="intact",
        forced=False, deterministic=True, episodes=1, seed=seed)
    intact_stochastic = V.evaluate_condition(
        session, [agent], geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="full", scramble=False, label="intact_stochastic",
        forced=False, deterministic=False,
        episodes=C.EVAL_STOCHASTIC_EPISODES, seed=seed + 11)
    zeroed = V.evaluate_condition(
        session, [agent], geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="resource_only", scramble=False, label="zeroed_substrate",
        forced=False, deterministic=True, episodes=1, seed=seed)
    permuted = V.evaluate_condition(
        session, [agent], geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="full", scramble=True, label="permuted_substrate",
        forced=False, deterministic=True, episodes=1, seed=seed)
    m_ablation = V.evaluate_condition(
        session, [agent], geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="m_ablation", scramble=False, label="m_ablation",
        forced=False, deterministic=True, episodes=1, seed=seed)
    forced = V.evaluate_condition(
        session, [agent], geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="full", scramble=False, label="forced_exploration",
        forced=True, deterministic=False,
        episodes=C.EVAL_STOCHASTIC_EPISODES, seed=seed + 22, explorer_cfg=cfg)
    local = _local_summary(session, C.TRAIN_GEOMETRY, C.TRAIN_START)

    _save_episode_npz(
        os.path.join(C.DIRS["evaluations"], f"seed{seed}_intact.npz"),
        [intact])
    _save_episode_npz(
        os.path.join(C.DIRS["evaluations"], f"seed{seed}_zeroed.npz"),
        [zeroed])
    _save_episode_npz(
        os.path.join(C.DIRS["evaluations"], f"seed{seed}_forced.npz"),
        [forced])
    _save_episode_npz(
        os.path.join(C.DIRS["evaluations"], f"seed{seed}_local.npz"),
        [local])

    result = {
        "seed": int(seed), "checkpoint": checkpoint,
        "intact": intact, "intact_stochastic": intact_stochastic,
        "zeroed": zeroed, "permuted": permuted, "m_ablation": m_ablation,
        "forced": forced, "local": local,
        "matched_actions": V.matched_action_comparison(intact, zeroed),
        "claims": V.judge_claims(intact, zeroed, local),
    }

    if primary:
        held_out = {}
        for geometry in C.HELD_OUT_GEOMETRIES:
            _, homes = E.layout_starts(geometry)
            starts = [homes[0]]
            h_session = _single_session()
            held_out[geometry] = {
                "starts": [tuple(p) for p in starts],
                "intact": V.evaluate_condition(
                    h_session, [agent], geometry=geometry, starts=starts,
                    view="full", scramble=False, label=f"{geometry}_intact",
                    forced=False, deterministic=True, episodes=1, seed=seed),
                "zeroed": V.evaluate_condition(
                    h_session, [agent], geometry=geometry, starts=starts,
                    view="resource_only", scramble=False,
                    label=f"{geometry}_zeroed", forced=False,
                    deterministic=True, episodes=1, seed=seed),
            }
        result["held_out"] = held_out

        low_session = _single_session(initial_resource=0.5 * C.INITIAL_RESOURCE)
        result["low_resource"] = V.evaluate_condition(
            low_session, [agent], geometry=C.TRAIN_GEOMETRY,
            starts=C.TRAIN_START, view="full", scramble=False,
            label="low_resource", forced=False, deterministic=True,
            episodes=1, seed=seed)
        result["low_resource"]["initial_resource"] = float(
            0.5 * C.INITIAL_RESOURCE)

        shifted_session = _single_session()
        result["shifted_start"] = V.evaluate_condition(
            shifted_session, [agent], geometry=C.TRAIN_GEOMETRY,
            starts=[(17, 16)], view="full", scramble=False,
            label="shifted_start", forced=False, deterministic=True,
            episodes=1, seed=seed)
        result["shifted_start"]["starts"] = [(17, 16)]

        first = _checkpoint_first({"checkpoints": _seed_checkpoints(seed)}, seed)
        if first and os.path.isfile(first):
            early = T.make_agent(seed=None, gamma=C.GAMMA, lam=C.LAM,
                                 entropy_coeff=cfg.get("entropy_coeff",
                                                       C.ENTROPY_BASELINE))
            P14T.load_agent(early, first)
            early_intact = V.evaluate_condition(
                session, [early], geometry=C.TRAIN_GEOMETRY,
                starts=C.TRAIN_START, view="full", scramble=False,
                label="first_checkpoint", forced=False, deterministic=True,
                episodes=1, seed=seed)
            result["checkpoint_change"] = {
                "first_checkpoint": first,
                "first_total": float(early_intact["aggregate"]["total"]),
                "first_recovery": float(early_intact["aggregate"]["recovery"]),
                "total_delta": float(intact["aggregate"]["total"]
                                     - early_intact["aggregate"]["total"]),
                "recovery_delta": float(intact["aggregate"]["recovery"]
                                        - early_intact["aggregate"]["recovery"]),
            }
    return result


_SEED_CHECKPOINTS = {}


def _seed_checkpoints(seed: int) -> dict:
    return _SEED_CHECKPOINTS.get(int(seed), {})


def stage_final() -> dict:
    combined = _read_json(os.path.join(C.DIRS["raw"], "d_combined.json"))
    cfg = combined["resolved_cfg"]
    seeds = []

    seed0 = _evaluate_seed_from_checkpoint(
        cfg, seed=0, checkpoint=combined["checkpoints"]["final"],
        training_history=combined["history"], primary=True,
        checkpoints=combined["checkpoints"])
    seeds.append(seed0)
    _SEED_CHECKPOINTS[0] = combined["checkpoints"]

    for seed in C.FINAL_SEEDS:
        if seed == 0:
            continue
        session, agent, out = _train_arm(
            f"e_seed{seed}", cfg, seed=seed, updates=C.FINAL_UPDATES,
            checkpoint_subdir=f"14g_e_seed{seed}")
        _SEED_CHECKPOINTS[seed] = out["checkpoints"]
        _save_training_traces(f"e_seed{seed}", out["traces"])
        seeds.append(_evaluate_seed_from_checkpoint(
            cfg, seed=seed, checkpoint=out["checkpoints"]["final"],
            training_history=out["history"], primary=False,
            checkpoints=out["checkpoints"]))

    totals = [float(s["intact"]["aggregate"]["total"]) for s in seeds]
    recoveries = [float(s["intact"]["aggregate"]["recovery"]) for s in seeds]
    locals_ = [float(s["local"]["aggregate"]["total"]) for s in seeds]
    stats = {
        "n_seeds": int(len(seeds)),
        "total_mean": float(np.mean(totals)),
        "total_sd": float(np.std(totals)),
        "total_median": float(np.median(totals)),
        "recovery_mean": float(np.mean(recoveries)),
        "recovery_sd": float(np.std(recoveries)),
        "recovery_median": float(np.median(recoveries)),
        "local_total": float(np.mean(locals_)),
        "seeds_with_recovery": int(sum(1 for x in recoveries if x > 0.0)),
        "seeds_beating_local": int(sum(1 for t, l in zip(totals, locals_)
                                       if t - l > C.GAIN_EPS)),
        "failure_counts": {
            "no_recovery": int(sum(1 for x in recoveries if x <= 0.0)),
            "below_local": int(sum(1 for t, l in zip(totals, locals_)
                                  if t - l <= C.GAIN_EPS)),
            "incomplete_episodes": 0,
        },
    }
    primary = next(s for s in seeds if s["seed"] == 0)
    final = {
        "cfg": cfg,
        "seeds": seeds,
        "seed_statistics": stats,
        "held_out": primary.get("held_out", {}),
        "low_resource": primary.get("low_resource"),
        "shifted_start": primary.get("shifted_start"),
        "checkpoint_change": primary.get("checkpoint_change"),
    }
    _write_json(os.path.join(C.DIRS["raw"], "e_final.json"), _slim(final))
    return _slim(final)


def _evaluate_seed_from_checkpoint(cfg, *, seed, checkpoint,
                                   training_history, primary, checkpoints):
    global _SEED_CHECKPOINTS
    _SEED_CHECKPOINTS[seed] = checkpoints
    agent = T.make_agent(seed=None, gamma=C.GAMMA, lam=C.LAM,
                         entropy_coeff=cfg.get("entropy_coeff",
                                               C.ENTROPY_BASELINE))
    info = P14T.load_agent(agent, checkpoint)
    if not (info["actor_params_match"] and info["critic_params_match"]):
        raise AssertionError(f"checkpoint {checkpoint} did not load exactly")
    result = _evaluate_seed(agent, cfg, seed=seed, checkpoint=checkpoint,
                            primary=primary)
    result["training"] = {
        "updates": int(len(training_history)),
        "mean_return": [float(row["mean_return"]) for row in training_history],
        "mean_recovery": [float(row["mean_recovery"]) for row in training_history],
        "recovery_events": int(sum(int(row.get("recovery_events", 0))
                                   for row in training_history)),
        "qualifying_rest_runs": int(sum(int(row.get("qualifying_rest_runs", 0))
                                        for row in training_history)),
    }
    return result


def stage_two_agent(final: dict) -> dict:
    seeds = final.get("seeds", [])
    primary = next((s for s in seeds if s["seed"] == 0), seeds[0] if seeds else None)
    if primary is None or not primary["claims"]["claim1_recovery_discovery"]:
        return {
            "skipped": (
                "Single-agent recovery discovery was not demonstrated, so the "
                "pre-registered rule forbids starting the two-agent campaign."),
            "single_agent_recovery": (
                None if primary is None else
                primary["claims"]["intact_recovery"]),
        }

    cfg = dict(final["cfg"])
    cfg["updates"] = C.TWO_AGENT_UPDATES
    cfg["family"] = "two_agent"
    cfg["name"] = "two_agent"
    cfg["label"] = "Two independent decentralized policies"
    _, homes = E.layout_starts(C.TWO_AGENT_GEOMETRY)
    starts = [tuple(p) for p in homes]
    session = E.ProductionSession(n_agents=2, obs_mode="full",
                                  max_steps=C.STEPS)
    agents = [T.make_agent(seed=0, gamma=C.GAMMA, lam=C.LAM,
                           entropy_coeff=cfg.get("entropy_coeff",
                                                 C.ENTROPY_BASELINE)),
              T.make_agent(seed=1, gamma=C.GAMMA, lam=C.LAM,
                           entropy_coeff=cfg.get("entropy_coeff",
                                                 C.ENTROPY_BASELINE))]
    print("[14G] training two-agent pair", flush=True)
    out = T.train_pair(
        session, agents, [cfg, cfg], updates=C.TWO_AGENT_UPDATES,
        episodes_per_update=C.EPISODES_PER_UPDATE,
        geometry=C.TWO_AGENT_GEOMETRY, starts=starts,
        checkpoint_dir=os.path.join(C.DIRS["checkpoints"], "14g_two_agent"),
        checkpoint_every=C.CHECKPOINT_EVERY, seed=0, epochs=4)

    # Reload final checkpoints so evaluation is frozen.
    frozen = []
    for i in range(2):
        agent = T.make_agent(seed=None, gamma=C.GAMMA, lam=C.LAM,
                             entropy_coeff=cfg.get("entropy_coeff",
                                                   C.ENTROPY_BASELINE))
        P14T.load_agent(agent, out["checkpoints"][i]["final"])
        frozen.append(agent)
    causal = V.partner_causal_test(
        session, frozen, geometry=C.TWO_AGENT_GEOMETRY, starts=starts,
        seed=0)
    free = V.run_rollout(
        session, frozen, geometry=C.TWO_AGENT_GEOMETRY, starts=starts,
        view="full", scramble=False, seed=0, forced=False,
        deterministic=True)
    records_by_agent = []
    for i in range(2):
        trace = free["agents"][i]["trace"]
        positions = free["agents"][i]["positions"]
        records_by_agent.append([
            {"x": int(positions[t][0]), "y": int(positions[t][1]),
             "yield": float(trace["yield"][t]),
             "recovery": float(trace["recovery"][t])}
            for t in range(len(positions))])
    split = E.partner_recovery_split(records_by_agent)
    local_run = V.run_local_harvest(
        session, geometry=C.TWO_AGENT_GEOMETRY, starts=starts)
    local_metrics = [agent_summary["metrics"]
                     for agent_summary in local_run["agents"]]
    both_beat_local = all(
        float(causal["free_metrics"][i]["total"])
        - float(local_metrics[i]["total"]) > C.GAIN_EPS for i in range(2))
    _save_episode_npz(
        os.path.join(C.DIRS["evaluations"], "two_agent_free.npz"),
        free["agents"])
    result = {
        "cfg": cfg, "starts": starts,
        "training": {
            "histories": out["histories"],
            "episodes": out["episodes"],
            "checkpoints": out["checkpoints"],
        },
        "causal_test": causal,
        "partner_split": split,
        "local_metrics": local_metrics,
        "both_beat_local": bool(both_beat_local),
        "note": (
            "Independent self-exploitation is classified as substrate "
            "exploitation, not cooperation. Outcome F requires partner-dependent "
            "causal evidence, not merely two agents that both recover."),
    }
    _write_json(os.path.join(C.DIRS["raw"], "two_agent.json"), _slim(result))
    return _slim(result)


# --------------------------------------------------------------------------- summary
def build_answers(summary: dict) -> dict:
    stages = summary["stages"]
    baseline = stages.get("baseline") or {}
    screening = stages.get("screening") or {}
    combined = stages.get("combined") or {}
    final = stages.get("final") or {}
    two = stages.get("two_agent") or {}
    selection = stages.get("selection") or {}

    entries = {}
    for name, raw in screening.items():
        entries[name] = A.arm_digest(raw)
    base_digest = A.arm_digest(baseline) if baseline else {}
    best_qual = max((e["training_qualifying_rest_runs"] for e in entries.values()),
                    default=0)
    base_qual = int(base_digest.get("training_qualifying_rest_runs") or 0)
    total_events = sum(e["training_recovery_events"] for e in entries.values())
    total_eligible = sum(e["training_runs_reaching_eligibility"] for e in entries.values())

    seeds = final.get("seeds", [])
    claim_rows = [(s["seed"], s["claims"]) for s in seeds]
    any_claim1 = any(c["claim1_recovery_discovery"] for _, c in claim_rows)
    any_claim2 = any(c["claim2_substrate_dependent"] for _, c in claim_rows)
    any_claim3 = any(c["claim3_economic_advantage"] for _, c in claim_rows)

    answers = {}
    answers["1. Did temporally correlated exploration increase sustained REST sequences?"] = (
        f"Screening arms produced up to {best_qual} REST runs of >=76 steps "
        f"versus {base_qual} in the reproduced baseline; "
        f"{total_events} training recovery events and {total_eligible} "
        "sequences reaching eligibility were recorded across B/C arms. "
        "The full distributions are in the per-arm diagnostics.")
    answers["2. Did PPO reach recovery eligibility?"] = (
        "Yes in at least one arm." if total_eligible > 0 else
        "No screened arm reached the production eligibility condition during training.")
    training_payout_arms = sum(
        1 for e in entries.values() if e["training_recovery_events"] > 0)
    answers["3. Did actual recovery payouts occur?"] = (
        "Yes; production recovery reward was paid during training in "
        f"{training_payout_arms} screened arms and in evaluation for "
        f"{sum(1 for _, c in claim_rows if c['intact_recovery'] > 0)} final seeds."
        if any_claim1 else
        ("Production recovery was paid during screening under the exploration "
         f"process in {training_payout_arms} arms, but no autonomous payout was "
         "observed for the final frozen policies.")
        if training_payout_arms else
        "No recovery payout was observed in screening or for the final frozen policies.")
    answers["4. Did the policy learn profitable self-conditioning?"] = (
        "Yes: Outcome A." if (any_claim1 and any_claim2 and any_claim3) else
        "Recovery was found without an economic advantage (Outcome B)."
        if any_claim1 else
        "No profitable autonomous self-conditioning was demonstrated.")
    answers["5. Did substrate ablations eliminate or materially reduce the behaviour?"] = (
        "Yes; recovery fell when substrate observations were removed or permuted."
        if any_claim2 else
        "No material substrate-dependent recovery loss was detected at the tested budget.")
    screening_forced = sum(
        1 for e in entries.values() if float(e.get("forced_recovery") or 0.0) > 0.0)
    final_forced = sum(
        float(s.get("forced", {}).get("aggregate", {}).get("recovery") or 0.0)
        for s in seeds)
    if any_claim1:
        retained = (
            "Yes; frozen autonomous evaluation (sticky_p=0, k=1) produced recovery.")
    elif screening_forced or final_forced > 0.0:
        retained = (
            "No. Recovery that appeared while the exploration wrapper held "
            "actions was not reproduced by the frozen policy at sticky_p=0 and "
            "k=1. That is forced exploration, not autonomous discovery.")
    else:
        retained = (
            "No. The frozen policy produced no recovery, and forced evaluation "
            "of that same policy also produced no recovery payout.")
    answers["6. Did the learned policy retain the behaviour without external action forcing?"] = retained
    held = final.get("held_out", {})
    generic = bool(held) and any(
        float(block["intact"]["aggregate"]["recovery"]) > 0.0
        for block in held.values())
    answers["7. Did it generalise to held-out conditions?"] = (
        "Recovery was observed on at least one held-out layout."
        if generic else
        "No held-out layout produced recovery at the tested budget; any positive "
        "result is confined to the training layout.")
    answers["8. Did two independent agents discover partner-dependent benefits?"] = (
        ("Yes; action-matched partner suppression reduced partner recovery by "
         f"{two['causal_test']['agent1_partner_gain_action_matched']:.2f}, so "
         "Outcome F applies.")
        if two.get("causal_test", {}).get("partner_dependence_demonstrated") else
        ("Two-agent campaign skipped: " + str(two.get("skipped")))
        if two.get("skipped") else
        "No partner-dependent causal gain was demonstrated.")
    answers["9. Which exploration method performed best, and why?"] = (
        f"The pre-registered rule selected temporal arm "
        f"{selection.get('temporal_from')} and entropy arm "
        f"{selection.get('entropy_from')}; the resolved configuration used "
        f"sticky={selection.get('sticky_p')}, k={selection.get('k')}, "
        f"entropy={selection.get('entropy_coeff')}. Selection followed the "
        "pre-registered diagnostics, not the highest training return.")
    answers["10. What limitations remain?"] = (
        "The screening budget is 16 updates and the final replication uses three "
        "seeds. Sticky updates use the mixture behaviour probability, so wrapper "
        "repeats receive only the importance ratio pi/b. K-step arms optimise a "
        "decision-epoch MDP and autonomy is tested at k=1. The production "
        "observation radius limits leave-and-return strategies.")
    return answers


def reference_comparison(final: dict) -> dict:
    """Recorded Phase 14 and Phase 12D reference numbers for the report."""
    result = {"phase14": {}, "phase12d": {}, "phase14g": {}}
    p14_path = os.path.join(C.PHASE14_DIR, "PHASE14_SUMMARY.json")
    if os.path.isfile(p14_path):
        p14 = _read_json(p14_path)
        judgement = p14["stages"]["14c"]["judgement"]
        result["phase14"] = {
            "learned_total": float(judgement["learned_total"]),
            "learned_recovery": float(judgement["learned_recovery"]),
            "local_total": float(judgement["local_total"]),
            "zeroed_total": float(judgement["zeroed_substrate_total"]),
            "self_conditioning_demonstrated": bool(
                judgement["self_conditioning_demonstrated"]),
            "dependency_loss": float(judgement["loss_when_substrate_zeroed"]),
        }
    p12_path = os.path.join(C.PHASE14_DIR, "..",
                            "phase12d_mutual_viability",
                            "PHASE12D_SUMMARY.json")
    p12_path = os.path.abspath(p12_path)
    if os.path.isfile(p12_path):
        p12 = _read_json(p12_path)
        populations = p12.get("populations", {})
        swap = populations.get("swap", {})
        natural = populations.get("natural", {})
        causal = p12.get("causal_suppression", {})
        self_return_causal = len(causal.get("self_return_partner_causal_geometries", []))
        result["phase12d"] = {
            "swap_n": int(swap.get("n", 0)),
            "swap_both_positive": int(swap.get("both_positive", 0)),
            "swap_mean_combined": float(swap.get("mean_combined", 0.0)),
            "natural_n": int(natural.get("n", 0)),
            "natural_partner_count": int(p12.get("natural_partner_count", 0)),
            "self_return_partner_causal_geometries": int(self_return_causal),
        }
    stats = final.get("seed_statistics", {})
    result["phase14g"] = {
        "total_mean": stats.get("total_mean"),
        "recovery_mean": stats.get("recovery_mean"),
        "local_total": stats.get("local_total"),
    }
    return result


def build_summary(before, after, stages) -> dict:
    final = stages.get("final") or {}
    classification = A.classify(
        {"seeds": final.get("seeds", []),
         "two_agent": stages.get("two_agent") or {}})
    integrity = integrity_report(
        before, after, directory_was_new=stages.get("_directory_was_new", False))
    summary = {
        "phase": 14,
        "phase_name": "14G temporally correlated exploration",
        "generated_utc": _utc(),
        "config": {
            "gamma": C.GAMMA, "lam": C.LAM, "steps": C.STEPS,
            "obs_dim": C.OBS_DIM, "n_actions": C.N_ACTIONS,
            "train_geometry": C.TRAIN_GEOMETRY, "train_start": C.TRAIN_START,
            "held_out_geometries": list(C.HELD_OUT_GEOMETRIES),
            "baseline_updates": C.BASELINE_UPDATES,
            "screening_updates": C.SCREENING_UPDATES,
            "final_updates": C.FINAL_UPDATES,
            "two_agent_updates": C.TWO_AGENT_UPDATES,
            "episodes_per_update": C.EPISODES_PER_UPDATE,
            "screening_seed": C.SCREENING_SEED,
            "final_seeds": list(C.FINAL_SEEDS),
            "selection_rule": C.SELECTION_RULE,
        },
        "stages": {
            "baseline": stages.get("baseline"),
            "screening": stages.get("screening", {}),
            "selection": stages.get("selection", {}),
            "combined": stages.get("combined"),
            "final": final,
            "two_agent": stages.get("two_agent"),
        },
        "classification": classification,
        "integrity": integrity,
        "reference": reference_comparison(final),
        "prohibitions": list(C.PROHIBITIONS),
    }
    summary["answers"] = build_answers(summary)
    return summary


def build_diagnostics(summary: dict) -> dict:
    stages = summary["stages"]
    arms = {}
    for name, raw in (stages.get("screening") or {}).items():
        arms[name] = {
            "digest": A.arm_digest(raw),
            "history": raw.get("history"),
            "eval_autonomous": raw.get("eval_autonomous"),
            "eval_forced": raw.get("eval_forced"),
        }
    if stages.get("baseline"):
        arms["baseline"] = {
            "digest": A.arm_digest(stages["baseline"]),
            "history": stages["baseline"].get("history"),
            "reproduction": stages["baseline"].get("reproduction"),
        }
    if stages.get("combined"):
        arms["d_combined"] = {
            "digest": A.arm_digest(stages["combined"]),
            "history": stages["combined"].get("history"),
        }
    return {
        "phase": 14,
        "phase_name": "14G temporally correlated exploration",
        "generated_utc": summary["generated_utc"],
        "classification": summary["classification"],
        "arms": arms,
        "selection": stages.get("selection"),
        "final_seeds": [
            {
                "seed": s["seed"],
                "claims": s["claims"],
                "intact": s["intact"]["diagnostics"],
                "zeroed": s["zeroed"]["diagnostics"],
                "permuted": s["permuted"]["diagnostics"],
                "m_ablation": s["m_ablation"]["diagnostics"],
                "forced": s["forced"]["diagnostics"],
                "local": s["local"]["diagnostics"],
                "matched_actions": s["matched_actions"],
                "rest_run_histograms": s["intact"]["rest_runs"]["histogram"],
            }
            for s in (stages.get("final") or {}).get("seeds", [])
        ],
        "two_agent": stages.get("two_agent"),
        "integrity": summary["integrity"],
    }


def build_manifest(before, after, summary, *, argv, started, elapsed) -> dict:
    checkpoint_hashes = {}
    for root, _dirs, files in os.walk(C.DIRS["checkpoints"]):
        for name in sorted(files):
            if name.endswith(".pt"):
                path = os.path.join(root, name)
                checkpoint_hashes[os.path.relpath(path, C.RESULTS)] = _sha256(path)
    evaluation_hashes = {}
    for sub in ("raw", "evaluations", "traces"):
        root_dir = C.DIRS[sub]
        for root, _dirs, files in os.walk(root_dir):
            for name in sorted(files):
                path = os.path.join(root, name)
                evaluation_hashes[os.path.relpath(path, C.RESULTS)] = _sha256(path)
    return {
        "phase": 14,
        "phase_name": "14G temporally correlated exploration",
        "generated_utc": _utc(),
        "git_head": before["git_head"],
        "git_head_after": after["git_head"],
        "source_file_hashes": _hash_map(
            [os.path.join(C._HERE, name) for name in C.SOURCE_FILES
             if os.path.isfile(os.path.join(C._HERE, name))]),
        "production_file_hashes": before["production_hashes"],
        "phase14_file_hashes": before["phase14_hashes"],
        "phase14f_file_hashes": before["phase14f_hashes"],
        "configuration": {
            "config_file_hash": _sha256(os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "phase14g_config.py")),
            "resolved_combined_config": summary["stages"].get("selection"),
            "raw_config": summary["config"],
        },
        "random_seeds": {
            "screening_seed": C.SCREENING_SEED,
            "final_seeds": list(C.FINAL_SEEDS),
            "two_agent_seeds": list(C.TWO_AGENT_SEEDS),
        },
        "training_budgets": {
            "baseline_updates": C.BASELINE_UPDATES,
            "screening_updates": C.SCREENING_UPDATES,
            "final_updates": C.FINAL_UPDATES,
            "two_agent_updates": C.TWO_AGENT_UPDATES,
            "episodes_per_update": C.EPISODES_PER_UPDATE,
        },
        "checkpoint_hashes": checkpoint_hashes,
        "evaluation_and_result_hashes": evaluation_hashes,
        "execution": {
            "argv": list(argv),
            "cwd": os.getcwd(),
            "hostname": socket.gethostname(),
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "torch": _torch_version(),
            "started_utc": started,
            "finished_utc": _utc(),
            "elapsed_seconds": float(elapsed),
        },
        "production_invariance": summary["integrity"],
        "directory_was_new": summary["integrity"]["directory_was_new"],
    }


def _torch_version() -> str:
    try:
        import torch
        return torch.__version__
    except Exception:  # pragma: no cover
        return "unknown"


def write_outputs(summary: dict, manifest: dict) -> None:
    _write_json(os.path.join(C._HERE, "PHASE14G_SUMMARY.json"), summary)
    _write_json(os.path.join(C._HERE, "PHASE14G_DIAGNOSTICS.json"),
                build_diagnostics(summary))
    _write_json(os.path.join(C._HERE, "PHASE14G_MANIFEST.json"), manifest)
    A.write_report(summary)


# --------------------------------------------------------------------------- main
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage", default="all",
        choices=["integrity", "a", "b", "c", "d", "e", "two_agent", "all",
                 "report"],
        help="which Phase 14G stage to execute")
    parser.add_argument("--report-only", action="store_true",
                        help="rebuild the report from existing evidence")
    args = parser.parse_args(argv)

    EXP.verify_action_model()

    if args.report_only or args.stage == "report":
        summary_path = os.path.join(C._HERE, "PHASE14G_SUMMARY.json")
        if not os.path.isfile(summary_path):
            raise SystemExit("no PHASE14G_SUMMARY.json to rebuild from")
        summary = _read_json(summary_path)
        A.write_report(summary)
        _write_json(os.path.join(C._HERE, "PHASE14G_DIAGNOSTICS.json"),
                    build_diagnostics(summary))
        print("[14G] report rebuilt from existing evidence", flush=True)
        return 0

    directory_was_new = not os.path.isdir(C.RESULTS)
    _mkdirs()
    started_stamp = _utc()
    started = time.time()
    before = snapshot("before")

    stages = {"_directory_was_new": directory_was_new}

    if args.stage == "integrity":
        after = snapshot("after")
        integrity = integrity_report(before, after,
                                     directory_was_new=directory_was_new)
        _write_json(os.path.join(C.DIRS["raw"], "integrity.json"), integrity)
        print(json.dumps({k: integrity[k] for k in (
            "production_unchanged", "phase14_unchanged", "phase14f_unchanged",
            "protected_status_unchanged", "valid")}, indent=2))
        return 0 if integrity["valid"] else 1

    if args.stage in ("a", "all"):
        stages["baseline"] = stage_baseline()
    else:
        path = os.path.join(C.DIRS["raw"], "a_baseline.json")
        if os.path.isfile(path):
            stages["baseline"] = _read_json(path)

    if args.stage in ("b", "c", "all"):
        families = {"b": ("B1", "B2"), "c": ("C",)}.get(args.stage,
                                                        ("B1", "B2", "C"))
        stages["screening"] = stage_screening(families)
        # Merge with any previously written screening arms.
        merged = _load_screening()
        stages["screening"] = merged
    else:
        stages["screening"] = _load_screening()

    if args.stage in ("d", "all"):
        stages["combined"] = stage_combined()
    else:
        path = os.path.join(C.DIRS["raw"], "d_combined.json")
        if os.path.isfile(path):
            stages["combined"] = _read_json(path)

    if stages.get("combined"):
        stages["selection"] = stages["combined"].get("resolved_cfg", {})

    if args.stage in ("e", "all"):
        stages["final"] = stage_final()
    else:
        path = os.path.join(C.DIRS["raw"], "e_final.json")
        if os.path.isfile(path):
            stages["final"] = _read_json(path)

    if args.stage in ("two_agent", "all"):
        if stages.get("final"):
            stages["two_agent"] = stage_two_agent(stages["final"])
        else:
            stages["two_agent"] = {"skipped": "no final evaluation available"}
    else:
        path = os.path.join(C.DIRS["raw"], "two_agent.json")
        if os.path.isfile(path):
            stages["two_agent"] = _read_json(path)

    after = snapshot("after")
    summary = build_summary(before, after, stages)
    elapsed = time.time() - started
    manifest = build_manifest(before, after, summary, argv=sys.argv,
                              started=started_stamp, elapsed=elapsed)
    write_outputs(summary, manifest)
    print(f"[14G] completed in {elapsed:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
