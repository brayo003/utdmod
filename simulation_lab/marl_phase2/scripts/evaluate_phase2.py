#!/usr/bin/env python3
"""Evaluate trained Phase 2 policies on held-out scenarios and substrate interventions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np

from phase2_core import (
    COMBAT_SCHEMA_ID,
    PHASE_ROOT,
    full_observation_schema_document,
    infer_model_doc,
    load_model_doc,
    load_trace_bank,
    substrate_features_from_trace,
    trace_exposure,
)
from combat_env import CombatEnv, MAX_STEPS


def scenario_list(config: Dict[str, Any], n_traces: int) -> List[Dict[str, int]]:
    ev = config["evaluation"]
    n = int(ev["scenarios"])
    base = int(ev["scenario_seed_base"])
    out = []
    for j in range(n):
        out.append({
            "scenario_index": j,
            "trace_index": j % n_traces,
            "trace_offset": 0,
            "seed": base + j,
        })
    return out


def eval_model(model_doc: Dict[str, Any], traces: List[Dict[str, Any]], condition: str,
               scenarios: List[Dict[str, int]],
               transform_factory: Optional[Callable[[CombatEnv, int], Callable[[np.ndarray], np.ndarray]]] = None,
               dynamics_coupled: bool = True,
               collect_actions: bool = False) -> Dict[str, Any]:
    env = CombatEnv(traces, condition=condition, max_steps=MAX_STEPS,
                    dynamics_coupled=dynamics_coupled)
    episodes = []
    for sc in scenarios:
        if transform_factory is not None:
            env.observation_transform = transform_factory(env, sc["trace_index"])
        else:
            env.observation_transform = None
        obs = env.reset(seed=sc["seed"], trace_index=sc["trace_index"],
                        trace_offset=sc["trace_offset"])
        done = False
        requested_seq = []
        effective_seq = []
        exposures = []
        while not done:
            out = infer_model_doc(model_doc, obs)
            action = out["action"]
            requested_seq.append(action)
            # Exposure from raw full observation if available.
            if len(obs) == 55:
                row = obs[18:48]
                pres = [b for b in range(5) if obs[50 + b] > 0.5]
                acts = [row[b * 6] for b in pres]
                signal = row[0] + 0.5 * float(np.mean(acts)) if acts else 0.0
                exposures.append(float(np.clip((signal - 0.008) / (0.085 - 0.008), 0.0, 1.0)))
            else:
                exposures.append(0.0)
            obs, reward, done, info = env.step(action)
            effective_seq.append(int(info["effective_action"]))
        summary = env.episode_summary()
        summary["scenario_index"] = sc["scenario_index"]
        summary["seed"] = sc["seed"]
        summary["trace_index"] = sc["trace_index"]
        summary["mean_exposure"] = float(np.mean(exposures)) if exposures else 0.0
        if collect_actions:
            summary["requested_sequence"] = requested_seq
            summary["effective_sequence"] = effective_seq
        episodes.append(summary)
    n = len(episodes)
    aggregate = {
        "episodes": n,
        "mean_reward": float(np.mean([e["total_reward"] for e in episodes])),
        "std_reward": float(np.std([e["total_reward"] for e in episodes], ddof=0)),
        "kill_rate": float(np.mean([e["target_killed"] for e in episodes])),
        "death_rate": float(np.mean([e["skeleton_dead"] for e in episodes])),
        "timeout_rate": float(np.mean([e["timed_out"] for e in episodes])),
        "mean_steps": float(np.mean([e["steps"] for e in episodes])),
        "mean_self_health": float(np.mean([e["self_health"] for e in episodes])),
        "mean_target_health": float(np.mean([e["target_health"] for e in episodes])),
        "mean_damage_dealt": float(np.mean([e["damage_dealt"] for e in episodes])),
        "mean_damage_taken": float(np.mean([e["damage_taken"] for e in episodes])),
        "total_shots": int(sum(e["shots"] for e in episodes)),
        "total_hits": int(sum(e["hits"] for e in episodes)),
        "action_counts": np.sum([e["action_counts"] for e in episodes], axis=0).astype(int).tolist(),
        "requested_counts": np.sum([e["requested_counts"] for e in episodes], axis=0).astype(int).tolist(),
    }
    blocked = {}
    for e in episodes:
        for k, v in e["blocked_counts"].items():
            blocked[k] = blocked.get(k, 0) + int(v)
    aggregate["blocked_counts"] = blocked
    return {"aggregate": aggregate, "episodes": episodes}


def remove_obs_transform(env: CombatEnv, trace_index: int):
    def transform(obs: np.ndarray) -> np.ndarray:
        out = np.asarray(obs, dtype=np.float64).copy()
        out[18:] = 0.0
        return out
    return transform


def shuffle_obs_transform(env: CombatEnv, trace_index: int):
    traces = env.traces

    def transform(obs: np.ndarray) -> np.ndarray:
        out = np.asarray(obs, dtype=np.float64).copy()
        alt = traces[(trace_index + 1) % len(traces)]
        step = env.trace_offset + env.step_count
        sub = substrate_features_from_trace(
            alt, step, env.sx, env.sz, chunk_x=0, chunk_z=0)
        out[18:50] = sub["features32"]
        out[50:55] = sub["presence_bits"]
        return out
    return transform


def fixed_state_sensitivity(model_doc: Dict[str, Any], traces: List[Dict[str, Any]],
                            scenarios: List[Dict[str, int]]) -> Dict[str, Any]:
    """Deterministic causal action sensitivity on identical held-out observations."""
    env = CombatEnv(traces, condition="B", max_steps=MAX_STEPS)
    total = 0
    changed_zero = 0
    changed_shuffle = 0
    dist_base = np.zeros(7, dtype=np.int64)
    dist_zero = np.zeros(7, dtype=np.int64)
    dist_shuffle = np.zeros(7, dtype=np.int64)
    fires_base = 0
    fires_zero = 0
    for sc in scenarios:
        env.observation_transform = None
        obs = env.reset(seed=sc["seed"], trace_index=sc["trace_index"],
                        trace_offset=sc["trace_offset"])
        done = False
        while not done:
            a_base = infer_model_doc(model_doc, obs)["action"]
            z = np.asarray(obs, dtype=np.float64).copy()
            z[18:] = 0.0
            a_zero = infer_model_doc(model_doc, z)["action"]
            alt = traces[(sc["trace_index"] + 1) % len(traces)]
            step = env.trace_offset + env.step_count
            sub = substrate_features_from_trace(alt, step, env.sx, env.sz, 0, 0)
            sh = np.asarray(obs, dtype=np.float64).copy()
            sh[18:50] = sub["features32"]
            sh[50:55] = sub["presence_bits"]
            a_shuffle = infer_model_doc(model_doc, sh)["action"]
            total += 1
            changed_zero += int(a_zero != a_base)
            changed_shuffle += int(a_shuffle != a_base)
            for arr, a in ((dist_base, a_base), (dist_zero, a_zero), (dist_shuffle, a_shuffle)):
                arr[a] += 1
            fires_base += int(a_base == 5)
            fires_zero += int(a_zero == 5)
            obs, _, done, _ = env.step(a_base)
    tv_zero = 0.5 * float(np.abs(dist_base / max(1, total) - dist_zero / max(1, total)).sum())
    tv_shuffle = 0.5 * float(np.abs(dist_base / max(1, total) - dist_shuffle / max(1, total)).sum())
    return {
        "decisions": total,
        "actions_changed_zero": changed_zero,
        "action_change_rate_zero": changed_zero / max(1, total),
        "actions_changed_shuffle": changed_shuffle,
        "action_change_rate_shuffle": changed_shuffle / max(1, total),
        "total_variation_zero": tv_zero,
        "total_variation_shuffle": tv_shuffle,
        "action_distribution_base": (dist_base / max(1, total)).tolist(),
        "action_distribution_zero": (dist_zero / max(1, total)).tolist(),
        "action_distribution_shuffle": (dist_shuffle / max(1, total)).tolist(),
        "fire_rate_base": fires_base / max(1, total),
        "fire_rate_zero_obs": fires_zero / max(1, total),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=PHASE_ROOT / "configs/training_config.json")
    args = ap.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    eval_root = PHASE_ROOT.parents[1]
    traces_path = eval_root / config["evaluation"]["eval_trace_file"]
    trace_doc = load_trace_bank(traces_path)
    traces = trace_doc["traces"]
    scenarios = scenario_list(config, len(traces))
    eval_dir = PHASE_ROOT / "results/eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir = PHASE_ROOT / "results/checkpoints"
    all_runs = []
    for condition in config["conditions"]:
        env_condition = condition
        for seed in config["train_seeds"]:
            label = f"{condition}_seed{seed}"
            model_path = ckpt_dir / f"{label}.model.json"
            model_doc = load_model_doc(model_path)
            result = eval_model(model_doc, traces, env_condition, scenarios,
                                collect_actions=False)
            result.update({
                "schema": "utd-phase2-eval-result-v1",
                "label": label,
                "condition": condition,
                "seed": int(seed),
                "model_path": str(model_path),
                "eval_trace_file": config["evaluation"]["eval_trace_file"],
                "scenario_seed_base": config["evaluation"]["scenario_seed_base"],
            })
            (eval_dir / f"{label}.json").write_text(
                json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
            all_runs.append({"label": label, "condition": condition, "seed": int(seed),
                             "aggregate": result["aggregate"]})
            print(f"{label}: reward={result['aggregate']['mean_reward']:.3f} "
                  f"kill={result['aggregate']['kill_rate']:.3f} "
                  f"death={result['aggregate']['death_rate']:.3f}", flush=True)

    # Substrate intervention (D) on every B seed (fixed protocol: evaluate all B seeds).
    intervention_runs = {}
    for seed in config["train_seeds"]:
        label = f"B_seed{seed}"
        model_path = ckpt_dir / f"{label}.model.json"
        model_doc = load_model_doc(model_path)
        baseline_path = eval_dir / f"{label}.json"
        if baseline_path.is_file():
            baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        else:
            baseline = eval_model(model_doc, traces, "B", scenarios)
        run_d = {"baseline": baseline["aggregate"]}
        for name, factory, coupled in [
            ("D_remove_obs", remove_obs_transform, True),
            ("D_shuffle_obs", shuffle_obs_transform, True),
            ("D_env_decoupled_remove_obs", remove_obs_transform, False),
        ]:
            res = eval_model(model_doc, traces, "B", scenarios,
                             transform_factory=factory, dynamics_coupled=coupled,
                             collect_actions=False)
            (eval_dir / f"{label}_{name}.json").write_text(
                json.dumps({"schema": "utd-phase2-eval-result-v1", "label": label,
                            "condition": "B", "seed": int(seed), "intervention": name,
                            "aggregate": res["aggregate"], "episodes": res["episodes"]},
                           separators=(",", ":")) + "\n", encoding="utf-8")
            run_d[name] = res["aggregate"]
        sens = fixed_state_sensitivity(model_doc, traces, scenarios)
        run_d["fixed_state_sensitivity"] = sens
        intervention_runs[str(seed)] = run_d
        print(f"D {label}: remove_reward={run_d['D_remove_obs']['mean_reward']:.3f} "
              f"changed={sens['action_change_rate_zero']:.3f} "
              f"shuffle_changed={sens['action_change_rate_shuffle']:.3f}", flush=True)

    # C control under zero-substrate observation intervention (should be invariant).
    c_control = {}
    for seed in config["train_seeds"]:
        label = f"C_seed{seed}"
        model_doc = load_model_doc(PHASE_ROOT / f"results/checkpoints/{label}.model.json")
        res = eval_model(model_doc, traces, "C", scenarios,
                         transform_factory=remove_obs_transform)
        c_control[str(seed)] = res["aggregate"]

    doc = {
        "schema": "utd-phase2-eval-all-v1",
        "config": config,
        "eval_trace_file": config["evaluation"]["eval_trace_file"],
        "scenarios": len(scenarios),
        "runs": all_runs,
        "interventions": intervention_runs,
        "c_remove_obs_control": c_control,
    }
    (PHASE_ROOT / "results/eval_summary.json").write_text(
        json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {PHASE_ROOT / 'results/eval_summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
