#!/usr/bin/env python3
"""Compute seed-level statistics, effect sizes and behavior summaries for Phase 2."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

PHASE_ROOT = Path(__file__).resolve().parent.parent
RESULTS = PHASE_ROOT / "results"


def mean_sd_ci(values: List[float], t_crit: float = 2.7764451051977987) -> Dict[str, Any]:
    arr = np.asarray(values, dtype=np.float64)
    n = int(arr.size)
    mean = float(arr.mean()) if n else float("nan")
    sd = float(arr.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 0 else float("nan")
    half = t_crit * se if n > 1 else 0.0
    return {
        "n": n, "mean": mean, "sd": sd, "se": se,
        "ci95_low": mean - half, "ci95_high": mean + half,
        "values": [float(v) for v in arr],
    }


def paired_diff(a: List[float], b: List[float]) -> Dict[str, Any]:
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    diff = arr_a - arr_b
    n = int(diff.size)
    mean = float(diff.mean()) if n else float("nan")
    sd = float(diff.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 0 else float("nan")
    t = 2.7764451051977987
    half = t * se if n > 1 else 0.0
    # Cohen's d for paired differences (mean/sd); reported with n caveat.
    d = float(mean / sd) if sd > 1e-12 else None
    return {
        "n": n, "mean_diff": mean, "sd_diff": sd, "se": se,
        "ci95_low": mean - half, "ci95_high": mean + half,
        "cohens_dz": d, "values": [float(v) for v in diff],
    }


def main() -> int:
    train = json.loads((RESULTS / "training_summary.json").read_text(encoding="utf-8"))
    ev = json.loads((RESULTS / "eval_summary.json").read_text(encoding="utf-8"))
    config = json.loads((PHASE_ROOT / "configs/training_config.json").read_text(encoding="utf-8"))

    seed_rows: List[Dict[str, Any]] = []
    by_cond_seed: Dict[str, Dict[int, Dict[str, Any]]] = {}
    for run in ev["runs"]:
        agg = run["aggregate"]
        label = run["label"]
        detail = json.loads((RESULTS / f"eval/{label}.json").read_text(encoding="utf-8"))
        episodes = detail["episodes"]
        rewards = [e["total_reward"] for e in episodes]
        row = {
            "label": label,
            "condition": run["condition"],
            "seed": run["seed"],
            "mean_reward": agg["mean_reward"],
            "std_reward": agg["std_reward"],
            "reward_ci95_low": mean_sd_ci(rewards)["ci95_low"],
            "reward_ci95_high": mean_sd_ci(rewards)["ci95_high"],
            "kill_rate": agg["kill_rate"],
            "death_rate": agg["death_rate"],
            "timeout_rate": agg["timeout_rate"],
            "mean_steps": agg["mean_steps"],
            "mean_self_health": agg["mean_self_health"],
            "mean_target_health": agg["mean_target_health"],
            "mean_damage_dealt": agg["mean_damage_dealt"],
            "mean_damage_taken": agg["mean_damage_taken"],
            "total_shots": agg["total_shots"],
            "total_hits": agg["total_hits"],
            "hit_rate_given_shot": (agg["total_hits"] / agg["total_shots"]
                                    if agg["total_shots"] else 0.0),
            "action_counts": agg["action_counts"],
            "requested_counts": agg["requested_counts"],
            "blocked_counts": agg["blocked_counts"],
            "mean_exposure": float(np.mean([e["mean_exposure"] for e in episodes])),
            "episode_rewards": rewards,
        }
        seed_rows.append(row)
        by_cond_seed.setdefault(run["condition"], {})[run["seed"]] = row

    training_by_cond: Dict[str, List[Dict[str, Any]]] = {}
    for run in train["runs"]:
        training_by_cond.setdefault(run["condition"], []).append(run)

    conditions: Dict[str, Any] = {}
    for cond in config["conditions"]:
        rows = sorted(by_cond_seed[cond].values(), key=lambda r: r["seed"])
        cond_summary: Dict[str, Any] = {
            "seeds": [r["seed"] for r in rows],
            "train_last100_reward": mean_sd_ci(
                [r["mean_return_last100"] for r in training_by_cond[cond]]),
            "train_kill_rate_last100": mean_sd_ci(
                [r["kill_rate_last100"] for r in training_by_cond[cond]]),
            "heldout_mean_reward": mean_sd_ci([r["mean_reward"] for r in rows]),
            "heldout_kill_rate": mean_sd_ci([r["kill_rate"] for r in rows]),
            "heldout_death_rate": mean_sd_ci([r["death_rate"] for r in rows]),
            "heldout_timeout_rate": mean_sd_ci([r["timeout_rate"] for r in rows]),
            "heldout_mean_steps": mean_sd_ci([r["mean_steps"] for r in rows]),
            "heldout_hit_rate_given_shot": mean_sd_ci([r["hit_rate_given_shot"] for r in rows]),
            "heldout_mean_damage_dealt": mean_sd_ci([r["mean_damage_dealt"] for r in rows]),
            "heldout_mean_damage_taken": mean_sd_ci([r["mean_damage_taken"] for r in rows]),
            "action_totals": np.sum([r["action_counts"] for r in rows], axis=0).astype(int).tolist(),
            "requested_totals": np.sum([r["requested_counts"] for r in rows], axis=0).astype(int).tolist(),
        }
        blocked: Dict[str, int] = {}
        for r in rows:
            for k, v in r["blocked_counts"].items():
                blocked[k] = blocked.get(k, 0) + int(v)
        cond_summary["blocked_totals"] = blocked
        conditions[cond] = cond_summary

    comparisons: Dict[str, Any] = {}
    for other in ("A", "C"):
        cond = "B"
        comparisons[f"B_minus_{other}_seed_reward"] = paired_diff(
            [by_cond_seed[cond][s]["mean_reward"] for s in config["train_seeds"]],
            [by_cond_seed[other][s]["mean_reward"] for s in config["train_seeds"]])
        comparisons[f"B_minus_{other}_seed_kill"] = paired_diff(
            [by_cond_seed[cond][s]["kill_rate"] for s in config["train_seeds"]],
            [by_cond_seed[other][s]["kill_rate"] for s in config["train_seeds"]])
        # Paired at the held-out scenario level, within matching training seed.
        scen_b = np.mean([by_cond_seed[cond][s]["episode_rewards"] for s in config["train_seeds"]], axis=0)
        scen_o = np.mean([by_cond_seed[other][s]["episode_rewards"] for s in config["train_seeds"]], axis=0)
        comparisons[f"B_minus_{other}_scenario_reward"] = paired_diff(scen_b.tolist(), scen_o.tolist())

    # Selected seed B2001 detailed comparisons.
    selected = "B_seed2001"
    sel_detail = json.loads((RESULTS / f"eval/{selected}.json").read_text(encoding="utf-8"))
    sel_rewards = [e["total_reward"] for e in sel_detail["episodes"]]
    sel_summary = {
        "label": selected,
        "mean_reward": float(np.mean(sel_rewards)),
        "reward_ci95": mean_sd_ci(sel_rewards),
        "kill_rate": float(np.mean([e["target_killed"] for e in sel_detail["episodes"]])),
        "death_rate": float(np.mean([e["skeleton_dead"] for e in sel_detail["episodes"]])),
        "episodes": len(sel_detail["episodes"]),
    }

    # Substrate intervention (D) and C control.
    d_summary: Dict[str, Any] = {}
    for seed in config["train_seeds"]:
        run_d = ev["interventions"][str(seed)]
        base = run_d["baseline"]
        entry = {"baseline": base, "fixed_state_sensitivity": run_d["fixed_state_sensitivity"]}
        for name in ("D_remove_obs", "D_shuffle_obs", "D_env_decoupled_remove_obs"):
            agg = run_d[name]
            entry[name] = agg
        base_rewards = [e["total_reward"] for e in json.loads(
            (RESULTS / f"eval/B_seed{seed}.json").read_text(encoding="utf-8"))["episodes"]]
        for name in ("D_remove_obs", "D_shuffle_obs", "D_env_decoupled_remove_obs"):
            detail = json.loads((RESULTS / f"eval/B_seed{seed}_{name}.json").read_text(encoding="utf-8"))
            other_rewards = [e["total_reward"] for e in detail["episodes"]]
            entry[name + "_paired_vs_baseline"] = paired_diff(other_rewards, base_rewards)
        d_summary[str(seed)] = entry

    d_aggregate: Dict[str, Any] = {}
    for metric in ("mean_reward", "kill_rate", "death_rate", "timeout_rate"):
        for name in ("D_remove_obs", "D_shuffle_obs", "D_env_decoupled_remove_obs"):
            vals = [ev["interventions"][str(s)][name][metric] for s in config["train_seeds"]]
            base_vals = [ev["interventions"][str(s)]["baseline"][metric] for s in config["train_seeds"]]
            d_aggregate[f"{name}_{metric}"] = {
                "values": mean_sd_ci(vals),
                "paired_vs_baseline": paired_diff(vals, base_vals),
            }
    for key in ("action_change_rate_zero", "action_change_rate_shuffle",
                "total_variation_zero", "total_variation_shuffle",
                "fire_rate_base", "fire_rate_zero_obs"):
        vals = [ev["interventions"][str(s)]["fixed_state_sensitivity"][key]
                for s in config["train_seeds"]]
        d_aggregate[f"sensitivity_{key}"] = mean_sd_ci(vals)

    c_control = {}
    for seed in config["train_seeds"]:
        base = by_cond_seed["C"][seed]
        ctrl = ev["c_remove_obs_control"][str(seed)]
        c_control[str(seed)] = {
            "baseline": base["mean_reward"],
            "remove_obs_control": ctrl["mean_reward"],
            "delta": ctrl["mean_reward"] - base["mean_reward"],
            "kill_delta": ctrl["kill_rate"] - base["kill_rate"],
        }

    # Behavior distinctions for selected seed and all B seeds, driven by actions.
    behavior = {}
    for label in [selected] + [f"B_seed{s}" for s in config["train_seeds"]]:
        if label in behavior:
            continue
        detail = json.loads((RESULTS / f"eval/{label}.json").read_text(encoding="utf-8"))
        eps = detail["episodes"]
        counts = np.sum([e["action_counts"] for e in eps], axis=0)
        behavior[label] = {
            "episodes": len(eps),
            "action_shares": (counts / max(1, counts.sum())).round(6).tolist(),
            "mean_steps": float(np.mean([e["steps"] for e in eps])),
            "mean_exposure": float(np.mean([e["mean_exposure"] for e in eps])),
            "mean_shots": float(np.mean([e["shots"] for e in eps])),
            "mean_hits": float(np.mean([e["hits"] for e in eps])),
            "mean_damage_dealt": float(np.mean([e["damage_dealt"] for e in eps])),
            "mean_damage_taken": float(np.mean([e["damage_taken"] for e in eps])),
            "mean_self_health": float(np.mean([e["self_health"] for e in eps])),
            "mean_target_health": float(np.mean([e["target_health"] for e in eps])),
        }

    output = {
        "schema": "utd-phase2-analysis-v1",
        "config_ref": "simulation_lab/marl_phase2/configs/training_config.json",
        "heldout_trace_file": ev["eval_trace_file"],
        "heldout_scenarios": ev["scenarios"],
        "selected_model": selected,
        "selection_rule": config["evaluation"]["selection_rule"],
        "seed_level_results": seed_rows,
        "conditions": conditions,
        "comparisons": comparisons,
        "selected_summary": sel_summary,
        "substrate_interventions_D": d_summary,
        "substrate_interventions_D_aggregate": d_aggregate,
        "condition_C_remove_obs_control": c_control,
        "behavior": behavior,
    }
    out_path = RESULTS / "phase2_results_summary.json"
    out_path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out_path}")
    for cond in config["conditions"]:
        c = conditions[cond]
        print(f"{cond}: heldout reward {c['heldout_mean_reward']['mean']:.3f} "
              f"CI[{c['heldout_mean_reward']['ci95_low']:.3f},{c['heldout_mean_reward']['ci95_high']:.3f}] "
              f"kill {c['heldout_kill_rate']['mean']:.3f}")
    for k, v in comparisons.items():
        print(f"{k}: diff {v['mean_diff']:.3f} CI[{v['ci95_low']:.3f},{v['ci95_high']:.3f}]")
    for k, v in d_aggregate.items():
        if k.endswith("mean_reward") or k.startswith("sensitivity_"):
            print(k, round((v.get("mean") if "mean" in v else v["values"]["mean"]), 4))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
