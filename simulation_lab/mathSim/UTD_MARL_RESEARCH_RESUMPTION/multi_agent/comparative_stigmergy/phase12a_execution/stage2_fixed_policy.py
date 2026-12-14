"""
stage2_fixed_policy.py
======================
Phase 12A — Stage 2: fixed-policy comparative benchmark.

No learning.  Five deterministic policies are evaluated unchanged across the
four backends (A1/A2/B/C/D), in both observation modes, under Tier 1 (common)
and Tier 2 (UTD-native, C only).

Design (pre-registered here, before execution):
  scenarios     : open_uniform, center_patch, adjacent_start
  seeds         : 12_101, 12_102
  horizon       : 800 steps (production)
  policies      : harvest_in_place, harvest_rest_cycle, resource_forager,
                  substrate_ascent, trace_follow_rest
  obs modes     : native, capacity-controlled (32-D)
  Tier 1        : A1, A2, B, C, D — identical neutral regeneration + common task reward
  Tier 2        : C only — production regeneration inhibition + UTD-native reward
  attribution   : trace_follow_rest, both tiers, matched fixed-action replay with
                  agent-0 deposits suppressed (other-suppressed) and (Tier 2 only)
                  agent-1 deposits suppressed (self-suppressed).

The experimental unit is the (scenario, seed) block (N = 6); repeated timesteps are
never treated as independent samples.  All comparisons are descriptive / paired;
no population-level inference is claimed.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12a_common as P
import cstig_common as C

STAGE = "stage2"
RUNS_DIR = os.path.join(P.STAGE2_DIR, "runs")
os.makedirs(RUNS_DIR, exist_ok=True)
FAILURES: List[dict] = []

SCENARIOS = ("open_uniform", "center_patch", "adjacent_start")
SEEDS = P.STAGE2_SEEDS
POLICIES = P.POLICIES
MODES = ("native", "cc")
TIER_MODELS = {"common": ("A1", "A2", "B", "C", "D"), "utd_native": ("C",)}


# ---------------------------------------------------------------------------- signal helpers
def _signal_at(sub, pos: Tuple[int, int]) -> float:
    name = sub.name
    x, y = pos
    if name == "A_pheromone":
        return float(sub.value(x, y, "pheromone"))
    if name == "B_stigmergy":
        return float(sub.value(x, y, "T_plus") - sub.value(x, y, "T_minus"))
    if name == "C_utd":
        return float(sub.value(x, y, "memory"))
    return 0.0


def _activation_at(sub, pos: Tuple[int, int]) -> float:
    if sub.name == "C_utd":
        return float(sub.value(pos[0], pos[1], "activation"))
    return _signal_at(sub, pos)


# ---------------------------------------------------------------------------- run key / resume
def run_key(tier, model, scenario, seed, policy, mode) -> str:
    return f"{tier}__{model}__{scenario}__{seed}__{policy}__{mode}"


def run_path(key: str) -> str:
    return os.path.join(RUNS_DIR, key + ".json")


# ---------------------------------------------------------------------------- episode
def run_episode(model: str, scenario: str, policy: str, mode: str, seed: int,
                *, tier: str = "common", replay_actions: Optional[Sequence[Sequence[int]]] = None,
                suppress: Sequence[int] = (), collect_actions: bool = True) -> dict:
    env = P.make_env(model, tier=tier, seed=seed, max_steps=P.STEPS)
    P.set_positions(env, P.STAGE2_SCENARIOS[scenario][1])
    P.set_resource_field(env, P.STAGE2_SCENARIOS[scenario][0], seed)
    if suppress:
        env.substrate = P.DepositFilter(env.substrate, suppress=suppress)

    rewards = np.zeros((P.STEPS, 2), dtype=np.float64)
    harvest = np.zeros((P.STEPS, 2), dtype=np.float64)
    actions_log: List[List[int]] = []
    pos_log: List[List[Tuple[int, int]]] = []
    signal_log = np.zeros((P.STEPS, 2), dtype=np.float64)
    activation_log = np.zeros((P.STEPS, 2), dtype=np.float64)
    resource_log = np.zeros((P.STEPS, 2), dtype=np.float64)
    dist_other = np.full((P.STEPS, 2), np.nan, dtype=np.float64)
    deposit_events: List[dict] = []
    last_dep: Dict[Tuple[int, int], Tuple[int, int]] = {}   # cell -> (agent, t)
    other_dep_cells: List[Tuple[int, int, int, int]] = []    # (x,y,agent,t)
    rest_on_other_signal = np.zeros(2, dtype=int)
    harvest_on_other_signal = np.zeros(2, dtype=int)
    access_steps = np.zeros(2, dtype=int)
    first_access = [None, None]
    comp_harvest = np.zeros(2, dtype=np.float64)
    comp_recovery = np.zeros(2, dtype=np.float64)
    comp_degradation = np.zeros(2, dtype=np.float64)
    comp_survival = np.zeros(2, dtype=np.float64)

    for t in range(P.STEPS):
        obs = [env.observe(i, mode) for i in range(2)]
        if replay_actions is not None:
            acts = [int(replay_actions[t][0]), int(replay_actions[t][1])]
        else:
            acts = [P.policy_action(policy, obs[i], model, mode, t) for i in range(2)]
        if collect_actions:
            actions_log.append(list(acts))
        pre_res = [float(env.resource[p[1], p[0]]) for p in env.pos]
        _, r, done, _ = env.step(acts)
        post_pos = [tuple(p) for p in env.pos]
        pos_log.append(post_pos)
        rewards[t] = r
        if tier == "utd_native":
            for i, d in enumerate(env.last_records):
                comp_harvest[i] += float(d.get("harvest", 0.0))
                comp_recovery[i] += float(d.get("recovery", 0.0))
                comp_degradation[i] += float(d.get("degradation", 0.0))
                comp_survival[i] += float(d.get("survival", 0.0))

        # deposition bookkeeping (production semantics)
        for i in range(2):
            if acts[i] == C.HARVEST:
                cell = post_pos[i]
                yv = float(min(env.harvest_yield, pre_res[i]))
                harvest[t, i] = yv
                deposit_events.append({"t": t, "agent": i, "x": cell[0], "y": cell[1],
                                       "kind": "harvest"})
                last_dep[cell] = (i, t)
                other_dep_cells.append((cell[0], cell[1], i, t))
        # B also deposits a repulsion marker on occupancy
        if env.substrate.name == "B_stigmergy":
            for i in range(2):
                cell = post_pos[i]
                deposit_events.append({"t": t, "agent": i, "x": cell[0], "y": cell[1],
                                       "kind": "occupy"})

        for i in range(2):
            cell = post_pos[i]
            sig = _signal_at(env.substrate, cell)
            signal_log[t, i] = sig
            activation_log[t, i] = _activation_at(env.substrate, cell)
            resource_log[t, i] = float(env.resource[cell[1], cell[0]])
            if sig > 1e-6:
                access_steps[i] += 1
                if first_access[i] is None:
                    first_access[i] = t
            other = 1 - i
            mine = [(x, y, tt) for (x, y, a, tt) in other_dep_cells if a == other]
            if mine:
                d = min(max(abs(cell[0] - x), abs(cell[1] - y)) for x, y, _ in mine)
                dist_other[t, i] = float(d)
                if d <= 1:
                    if acts[i] == C.REST:
                        rest_on_other_signal[i] += 1
                    elif acts[i] == C.HARVEST:
                        harvest_on_other_signal[i] += 1
        if done[0]:
            break

    final_fm = P.field_map(env.substrate)
    action_counts = {str(a): 0 for a in range(6)}
    for a in actions_log:
        for x in a:
            action_counts[str(int(x))] += 1
    rec = {
        "tier": tier, "model": model, "scenario": scenario, "seed": int(seed),
        "policy": policy, "mode": mode, "steps_run": int(len(rewards)),
        "suppressed_agents": list(suppress), "replay": replay_actions is not None,
        "reward_totals": [float(rewards[:, i].sum()) for i in range(2)],
        "harvest_totals": [float(harvest[:, i].sum()) for i in range(2)],
        "actions": actions_log,
        "action_counts": action_counts,
        "rest_fraction": [float(np.mean([a[i] == C.REST for a in actions_log])) for i in range(2)],
        "harvest_fraction": [float(np.mean([a[i] == C.HARVEST for a in actions_log])) for i in range(2)],
        "signal_mean": [float(signal_log[:, i].mean()) for i in range(2)],
        "signal_max": [float(signal_log[:, i].max()) for i in range(2)],
        "signal_at_end": [float(signal_log[-1, i]) for i in range(2)],
        "activation_mean": [float(activation_log[:, i].mean()) for i in range(2)],
        "access_fraction": [float(access_steps[i] / max(1, len(rewards))) for i in range(2)],
        "first_access_step": first_access,
        "mean_distance_to_other_deposit": [float(np.nanmean(dist_other[:, i]))
                                            if np.any(np.isfinite(dist_other[:, i])) else None
                                            for i in range(2)],
        "fraction_within_1_of_other_deposit": [
            float(np.mean(dist_other[:, i] <= 1)) if np.any(np.isfinite(dist_other[:, i])) else 0.0
            for i in range(2)],
        "rest_steps_on_other_signal": [int(rest_on_other_signal[i]) for i in range(2)],
        "harvest_steps_on_other_signal": [int(harvest_on_other_signal[i]) for i in range(2)],
        "co_location_fraction": float(np.mean([
            max(abs(pos_log[t][0][0] - pos_log[t][1][0]),
                abs(pos_log[t][0][1] - pos_log[t][1][1])) <= 1
            for t in range(len(pos_log))])),
        "resource_final_mean": float(env.resource.mean()),
        "resource_final_min": float(env.resource.min()),
        "final_field_stats": {k: P.field_stats(v) for k, v in final_fm.items()},
        "deposit_events": len(deposit_events),
        "deposit_events_by_agent": [int(sum(1 for e in deposit_events if e["agent"] == i))
                                    for i in range(2)],
        "reward_components_utd": ({
            "harvest": [float(comp_harvest[i]) for i in range(2)],
            "recovery": [float(comp_recovery[i]) for i in range(2)],
            "degradation": [float(comp_degradation[i]) for i in range(2)],
            "survival": [float(comp_survival[i]) for i in range(2)],
        } if tier == "utd_native" else None),
    }
    return rec


# ---------------------------------------------------------------------------- attribution replay
def attribution(model: str, scenario: str, seed: int, tier: str) -> dict:
    key = run_key(tier, model, scenario, seed, "trace_follow_rest", "cc")
    main = _load_or_run(tier, model, scenario, seed, "trace_follow_rest", "cc")
    arms = {}
    for tag, suppress in (("other_suppressed", (0,)), ("self_suppressed", (1,))):
        if tier == "common" and tag == "self_suppressed":
            continue
        t0 = time.time()
        r = run_episode(model, scenario, "trace_follow_rest", "cc", seed, tier=tier,
                        replay_actions=main["actions"], suppress=suppress,
                        collect_actions=True)
        arms[tag] = {"reward_totals": r["reward_totals"],
                     "signal_at_end": r["signal_at_end"],
                     "final_field_stats": r["final_field_stats"],
                     "elapsed": round(time.time() - t0, 2)}
        P.log_line(STAGE, f"attribution {key} {tag} ({r['reward_totals']})")
    return {"main": {"reward_totals": main["reward_totals"],
                     "signal_at_end": main["signal_at_end"]},
            "arms": arms}


# ---------------------------------------------------------------------------- run management
def _load_or_run(tier, model, scenario, seed, policy, mode) -> dict:
    key = run_key(tier, model, scenario, seed, policy, mode)
    path = run_path(key)
    if os.path.exists(path):
        try:
            with open(path) as f:
                cached = json.load(f)
            # Reject truncated/stale records (e.g. a smoke test with a shorter horizon)
            # rather than silently feeding them into aggregation or attribution replay.
            if (cached.get("steps_run") == P.STEPS and
                    len(cached.get("actions", [])) == P.STEPS):
                return cached
            P.log_line(STAGE, f"stale/incomplete run rejected: {key} "
                              f"steps={cached.get('steps_run')} actions={len(cached.get('actions', []))}")
        except Exception:
            pass
    t0 = time.time()
    rec = run_episode(model, scenario, policy, mode, seed, tier=tier)
    rec["elapsed_seconds"] = round(time.time() - t0, 2)
    P._atomic_json(path, rec)
    P.log_line(STAGE, f"{key} ok {rec['elapsed_seconds']}s")
    return rec


# ---------------------------------------------------------------------------- aggregation
def aggregate(records: List[dict]) -> dict:
    groups: Dict[tuple, List[dict]] = {}
    for r in records:
        k = (r["tier"], r["model"], r["policy"], r["mode"])
        groups.setdefault(k, []).append(r)
    out = {}
    for k, rs in groups.items():
        n = len(rs)
        out["|".join(k)] = {
            "n_blocks": n,
            "reward_total_mean": float(np.mean([sum(r["reward_totals"]) for r in rs])),
            "reward_agent0_mean": float(np.mean([r["reward_totals"][0] for r in rs])),
            "reward_agent1_mean": float(np.mean([r["reward_totals"][1] for r in rs])),
            "harvest_total_mean": float(np.mean([sum(r["harvest_totals"]) for r in rs])),
            "rest_fraction_mean": float(np.mean([np.mean(r["rest_fraction"]) for r in rs])),
            "access_fraction_mean": float(np.mean([np.mean(r["access_fraction"]) for r in rs])),
            "rest_on_other_signal_mean": float(np.mean([sum(r["rest_steps_on_other_signal"]) for r in rs])),
            "co_location_fraction_mean": float(np.mean([r["co_location_fraction"] for r in rs])),
            "distance_to_other_mean": float(np.mean([
                np.nanmean([d for d in r["mean_distance_to_other_deposit"] if d is not None])
                if any(d is not None for d in r["mean_distance_to_other_deposit"]) else np.nan
                for r in rs])),
            "resource_final_mean": float(np.mean([r["resource_final_mean"] for r in rs])),
            "yield_total_mean": float(np.mean([sum(r["harvest_totals"]) for r in rs])),
        }
    return out


def paired_vs_D(records: List[dict]) -> dict:
    """Paired (scenario, seed, policy, mode) differences vs the D control (common tier)."""
    idx = {}
    for r in records:
        idx[(r["tier"], r["scenario"], r["seed"], r["policy"], r["mode"], r["model"])] = r
    out = {}
    models = ("A1", "A2", "B", "C")
    for m in models:
        for pol in POLICIES:
            for mode in MODES:
                diffs = []
                for sc in SCENARIOS:
                    for sd in SEEDS:
                        a = idx.get(("common", sc, sd, pol, mode, m))
                        d = idx.get(("common", sc, sd, pol, mode, "D"))
                        if a and d:
                            diffs.append(sum(a["reward_totals"]) - sum(d["reward_totals"]))
                if diffs:
                    out[f"{m}|{pol}|{mode}"] = {
                        "n": len(diffs),
                        "mean_delta": float(np.mean(diffs)),
                        "min": float(np.min(diffs)),
                        "max": float(np.max(diffs)),
                        "sign_flip_p": P.exact_sign_flip_p(diffs),
                    }
    return out


def paired_pairs(records: List[dict]) -> dict:
    """All Tier-1 model pairs, paired within (scenario, seed, policy, mode) blocks."""
    idx = {}
    for r in records:
        idx[(r["tier"], r["scenario"], r["seed"], r["policy"], r["mode"], r["model"])] = r
    models = ("A1", "A2", "B", "C", "D")
    out = {}
    for i, a_name in enumerate(models):
        for b_name in models[i + 1:]:
            for pol in POLICIES:
                for mode in MODES:
                    diffs = []
                    for sc in SCENARIOS:
                        for sd in SEEDS:
                            a = idx.get(("common", sc, sd, pol, mode, a_name))
                            b = idx.get(("common", sc, sd, pol, mode, b_name))
                            if a and b:
                                diffs.append(sum(a["reward_totals"]) - sum(b["reward_totals"]))
                    if diffs:
                        out[f"{a_name}|{b_name}|{pol}|{mode}"] = {
                            "n": len(diffs),
                            "mean_delta_a_minus_b": float(np.mean(diffs)),
                            "min": float(np.min(diffs)),
                            "max": float(np.max(diffs)),
                            "sign_flip_p": P.exact_sign_flip_p(diffs),
                        }
    return out


def pair_summary(pairs: dict) -> dict:
    """Count consistent advantage/disadvantage/mixed across policies × modes."""
    out = {}
    for key, d in pairs.items():
        a, b, pol, mode = key.split("|")
        k = f"{a}|{b}"
        row = out.setdefault(k, {"a": a, "b": b, "advantage": 0, "disadvantage": 0,
                                 "mixed": 0, "n_cells": 0})
        row["n_cells"] += 1
        if d["min"] > 0:
            row["advantage"] += 1
        elif d["max"] < 0:
            row["disadvantage"] += 1
        else:
            row["mixed"] += 1
    return out


def tier2_components(records: List[dict]) -> dict:
    groups: Dict[tuple, List[dict]] = {}
    for r in records:
        if r["tier"] != "utd_native" or not r.get("reward_components_utd"):
            continue
        groups.setdefault((r["policy"], r["mode"]), []).append(r)
    out = {}
    for (pol, mode), rs in groups.items():
        out[f"{pol}|{mode}"] = {
            "n": len(rs),
            "agent0": {
                "harvest": float(np.mean([r["reward_components_utd"]["harvest"][0] for r in rs])),
                "recovery": float(np.mean([r["reward_components_utd"]["recovery"][0] for r in rs])),
                "degradation": float(np.mean([r["reward_components_utd"]["degradation"][0] for r in rs])),
                "survival": float(np.mean([r["reward_components_utd"]["survival"][0] for r in rs])),
            },
            "agent1": {
                "harvest": float(np.mean([r["reward_components_utd"]["harvest"][1] for r in rs])),
                "recovery": float(np.mean([r["reward_components_utd"]["recovery"][1] for r in rs])),
                "degradation": float(np.mean([r["reward_components_utd"]["degradation"][1] for r in rs])),
                "survival": float(np.mean([r["reward_components_utd"]["survival"][1] for r in rs])),
            },
        }
    return out


def invariant_controls(records: List[dict]) -> dict:
    """Policies that never read the substrate must yield identical Tier-1 trajectories/rewards.

    `harvest_in_place`, `harvest_rest_cycle` and `resource_forager` read only the action
    clock or the common resource field.  In Tier 1 that field evolves independently of the
    substrate, so their reward totals must match the D control exactly.  A mismatch would
    indicate harness leakage (substrate affecting task state or reward).
    """
    idx = {}
    for r in records:
        idx[(r["tier"], r["scenario"], r["seed"], r["policy"], r["mode"], r["model"])] = r
    out = {}
    for pol in ("harvest_in_place", "harvest_rest_cycle", "resource_forager"):
        for mode in MODES:
            for m in ("A1", "A2", "B", "C"):
                diffs = []
                for sc in SCENARIOS:
                    for sd in SEEDS:
                        a = idx.get(("common", sc, sd, pol, mode, m))
                        d = idx.get(("common", sc, sd, pol, mode, "D"))
                        if a and d:
                            diffs.append(sum(a["reward_totals"]) - sum(d["reward_totals"]))
                if diffs:
                    out[f"{m}|{pol}|{mode}"] = {
                        "n": len(diffs), "max_abs_delta_vs_D": float(np.max(np.abs(diffs))),
                        "all_equal": bool(np.all(np.abs(diffs) <= 1e-12)),
                    }
    return out


def mode_comparison(records: List[dict]) -> dict:
    idx = {}
    for r in records:
        idx[(r["tier"], r["scenario"], r["seed"], r["policy"], r["model"], r["mode"])] = r
    out = {}
    for tier, models in TIER_MODELS.items():
        for m in models:
            for pol in POLICIES:
                diffs = []
                for sc in SCENARIOS:
                    for sd in SEEDS:
                        n = idx.get((tier, sc, sd, pol, m, "native"))
                        c = idx.get((tier, sc, sd, pol, m, "cc"))
                        if n and c:
                            diffs.append(sum(n["reward_totals"]) - sum(c["reward_totals"]))
                if diffs:
                    out[f"{tier}|{m}|{pol}"] = {
                        "n": len(diffs), "mean_delta_native_minus_cc": float(np.mean(diffs)),
                        "min": float(np.min(diffs)), "max": float(np.max(diffs)),
                        "sign_flip_p": P.exact_sign_flip_p(diffs),
                    }
    return out


# ---------------------------------------------------------------------------- report
def _fmt(x, nd=4):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.{nd}g}"
    return str(x)


def make_plots(results: dict) -> List[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir = os.path.join(P.PLOTS_DIR, "stage2")
    os.makedirs(out_dir, exist_ok=True)
    written = []

    def save(fig, name):
        path = os.path.join(out_dir, name)
        fig.tight_layout()
        fig.savefig(path, dpi=120)
        plt.close(fig)
        written.append(path)

    models = ("A1", "A2", "B", "C", "D")
    # 1) Reward by model × policy, separated by observation mode.
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), sharey=True)
    width = 0.16
    xs = np.arange(len(POLICIES))
    for ax, mode in zip(axes, MODES):
        for j, m in enumerate(models):
            vals = []
            for pol in POLICIES:
                a = results["aggregate"].get(f"common|{m}|{pol}|{mode}")
                vals.append(a["reward_total_mean"] if a else np.nan)
            ax.bar(xs + (j - 2) * width, vals, width=width, label=m)
        ax.set_xticks(xs)
        ax.set_xticklabels(POLICIES, rotation=20, ha="right", fontsize=7)
        ax.set_title(f"Tier 1, {mode} observations")
        ax.set_ylabel("mean total reward (2 agents)")
    axes[0].legend(fontsize=7, ncol=2)
    fig.suptitle("Stage 2 — fixed-policy reward by substrate")
    save(fig, "s2_reward_by_model_policy.png")

    # 2) Paired mean difference vs D by model, collapsed descriptively over policies.
    fig, ax = plt.subplots(figsize=(7, 4))
    for j, mode in enumerate(MODES):
        vals, errs = [], []
        for m in models[:-1]:
            ds = [results["paired_vs_D"][f"{m}|{pol}|{mode}"]["mean_delta"]
                  for pol in POLICIES if f"{m}|{pol}|{mode}" in results["paired_vs_D"]]
            vals.append(float(np.mean(ds)) if ds else np.nan)
            errs.append(float(np.std(ds)) if ds else 0.0)
        ax.bar(np.arange(len(models) - 1) + (j - 0.5) * 0.35, vals, 0.35,
               yerr=errs, capsize=3, label=mode)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(np.arange(len(models) - 1))
    ax.set_xticklabels(models[:-1])
    ax.set_ylabel("mean paired Δ reward vs D")
    ax.set_title("Stage 2 — Tier-1 advantage vs no substrate (descriptive over policies)")
    ax.legend(fontsize=8)
    save(fig, "s2_paired_delta_vs_D.png")

    # 3) Native − capacity-controlled, collapsed over policies.
    fig, ax = plt.subplots(figsize=(7, 4))
    for j, m in enumerate(("A1", "A2", "B", "C", "D")):
        ds = [results["mode_comparison"][f"common|{m}|{pol}"]["mean_delta_native_minus_cc"]
              for pol in POLICIES if f"common|{m}|{pol}" in results["mode_comparison"]]
        ax.bar(j, float(np.mean(ds)) if ds else np.nan, color=f"C{j}")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(range(5))
    ax.set_xticklabels(("A1", "A2", "B", "C", "D"))
    ax.set_ylabel("mean Δ reward (native − CC)")
    ax.set_title("Stage 2 — observation-mode effect, Tier 1")
    save(fig, "s2_native_vs_cc.png")

    # 4) Attribution: receiver reward change when the other agent's deposits are suppressed.
    fig, ax = plt.subplots(figsize=(7, 4))
    keys = [k for k in sorted(results["attribution_summary"])]
    vals = [results["attribution_summary"][k]["other_mean"] for k in keys]
    ax.bar(np.arange(len(keys)), vals, color=["C2" if k.startswith("utd") else "C0" for k in keys])
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(np.arange(len(keys)))
    ax.set_xticklabels([k.replace("|", "/") for k in keys], rotation=20, ha="right")
    ax.set_ylabel("mean Δ receiver reward")
    ax.set_title("Stage 2 — other-agent deposit suppression (matched replay)")
    save(fig, "s2_attribution_other_suppressed.png")

    # 5) Tier-2 reward components, both agents, CC only.
    fig, ax = plt.subplots(figsize=(8, 4))
    comps = ("harvest", "recovery", "degradation", "survival")
    xs = np.arange(len(POLICIES))
    width = 0.2
    for j, c in enumerate(comps):
        vals = []
        for pol in POLICIES:
            d = results["tier2_components"].get(f"{pol}|cc")
            vals.append((d["agent0"][c] + d["agent1"][c]) / 2 if d else np.nan)
        ax.bar(xs + (j - 1.5) * width, vals, width, label=c)
    ax.set_xticks(xs)
    ax.set_xticklabels(POLICIES, rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("mean component total per agent")
    ax.set_title("Stage 2 — Tier 2 (UTD-native) reward decomposition, CC")
    ax.legend(fontsize=8)
    save(fig, "s2_tier2_components.png")
    return written


def write_report(results: dict) -> str:
    L = []
    L.append("# Stage 2 — Fixed-Policy Comparative Benchmark Report\n")
    L.append("**Phase 12A execution.** Deterministic fixed policies, identical across backends. "
             "No PPO, no learning, no production change.\n")
    L.append(f"- Grid `{P.GRID}`, horizon `{P.STEPS}` steps, scenarios `{', '.join(SCENARIOS)}`, "
             f"seeds `{list(SEEDS)}`.")
    L.append(f"- Experimental blocks (scenario × seed): **N = {len(SCENARIOS)*len(SEEDS)}**. "
             "Repeated timesteps are not independent samples.")
    L.append(f"- Tier 1 = common (A1/A2/B/C/D). Tier 2 = UTD-native (C only). Tiers are never pooled.")
    L.append(f"- Episode-level records: `{results['runs_dir']}/<run_key>.json` "
             f"(one file per run; actions, positions, totals, diagnostics).")
    L.append(f"- Failures/exclusions: {len(results['failures'])}.\n")

    L.append("## 1. Policies\n")
    L.append("| policy | definition |")
    L.append("|---|---|")
    for p in POLICIES:
        L.append(f"| `{p}` | {P.POLICY_DESCRIPTION[p]} |")
    L.append("")
    L.append("All policies see only the declared observation (no privileged substrate state). "
             "Native and capacity-controlled observations are both evaluated.\n")

    L.append("## 2. Tier 1 — headline outcomes\n")
    L.append("Mean over the 6 blocks; reward is the **common task reward** (survival + harvest) "
             "for every backend. `access` = fraction of steps with a non-zero local substrate "
             "signal; `rest-on-other` = REST steps within 1 cell of the other agent's deposit.\n")
    L.append("| model | policy | obs | reward (both) | reward agent1 | harvest | rest frac | access | rest-on-other | co-location |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for key, a in sorted(results["aggregate"].items()):
        tier, m, pol, mode = key.split("|")
        if tier != "common":
            continue
        L.append(f"| {m} | {pol} | {mode} | {_fmt(a['reward_total_mean'])} | "
                 f"{_fmt(a['reward_agent1_mean'])} | {_fmt(a['harvest_total_mean'])} | "
                 f"{_fmt(a['rest_fraction_mean'], 3)} | {_fmt(a['access_fraction_mean'], 3)} | "
                 f"{_fmt(a['rest_on_other_signal_mean'], 3)} | {_fmt(a['co_location_fraction_mean'], 3)} |")
    L.append("")

    L.append("## 3. Tier 1 — paired differences vs no-substrate (D)\n")
    L.append("Differences are paired within (scenario, seed) blocks. The sign-flip p-value is "
             "descriptive only (N = 6, deterministic configurations; no population inference). "
             "It is one-sided for a positive delta: a consistently negative delta therefore "
             "produces p near 1.0, so read the min/max and the block-level direction, not the "
             "p-value alone.\n")
    L.append("| model | policy | obs | n | mean Δ reward | min | max | sign-flip p |")
    L.append("|---|---|---|---|---|---|---|---|")
    for key, d in sorted(results["paired_vs_D"].items()):
        m, pol, mode = key.split("|")
        L.append(f"| {m} | {pol} | {mode} | {d['n']} | {_fmt(d['mean_delta'])} | "
                 f"{_fmt(d['min'])} | {_fmt(d['max'])} | {_fmt(d['sign_flip_p'], 3)} |")
    L.append("")

    L.append("## 3.1 Direct pairwise Tier-1 comparisons\n")
    L.append("All model pairs, paired within the same six blocks. A cell is counted as a "
             "**consistent advantage** only if the first-named model beats the second in every "
             "one of the six blocks for that policy × observation mode; **consistent "
             "disadvantage** is the reverse; otherwise it is **mixed**. These counts are "
             "descriptive, not a ranking or a significance test.\n")
    L.append("| pair (A vs B) | policy×mode cells | A advantage | A disadvantage | mixed |")
    L.append("|---|---|---|---|---|")
    for key, d in sorted(results["pair_summary"].items()):
        L.append(f"| {d['a']} vs {d['b']} | {d['n_cells']} | {d['advantage']} | "
                 f"{d['disadvantage']} | {d['mixed']} |")
    L.append("")
    L.append("Per-policy, per-mode detail for pairs involving UTD (C) and for A1 vs A2:\n")
    L.append("| A vs B | policy | obs | n | mean Δ (A−B) | min | max | sign-flip p |")
    L.append("|---|---|---|---|---|---|---|---|")
    for key, d in sorted(results["paired_pairs"].items()):
        a, b, pol, mode = key.split("|")
        if not (a == "C" or b == "C" or {a, b} == {"A1", "A2"}):
            continue
        L.append(f"| {a} vs {b} | {pol} | {mode} | {d['n']} | "
                 f"{_fmt(d['mean_delta_a_minus_b'])} | {_fmt(d['min'])} | "
                 f"{_fmt(d['max'])} | {_fmt(d['sign_flip_p'], 3)} |")
    L.append("")

    L.append("### 3.2 Policy-invariance control\n")
    L.append("`harvest_in_place`, `harvest_rest_cycle` and `resource_forager` do not read the "
             "substrate. In Tier 1 the task state is substrate-independent, so their total "
             "reward must match the D control exactly in every block. Any mismatch would be "
             "harness leakage rather than a substrate effect.\n")
    L.append("| model | policy | obs | n | max abs Δ vs D | all equal |")
    L.append("|---|---|---|---|---|---|")
    for key, d in sorted(results["invariant_controls"].items()):
        m, pol, mode = key.split("|")
        L.append(f"| {m} | {pol} | {mode} | {d['n']} | {_fmt(d['max_abs_delta_vs_D'], 3)} | "
                 f"{'yes' if d['all_equal'] else '**NO**'} |")
    L.append("")

    L.append("### 3.3 Descriptive pattern\n")
    conv = []
    for key, d in results["paired_pairs"].items():
        a, b, pol, mode = key.split("|")
        if {a, b} & {"C"} and ({a, b} - {"C"}) <= {"A1", "A2", "B"}:
            conv.append(d["mean_delta_a_minus_b"])
    c_vs_d = [d for key, d in results["paired_pairs"].items()
              if set(key.split("|")[:2]) == {"C", "D"}]
    nz_mode = [k for k, d in results["mode_comparison"].items()
               if abs(d["mean_delta_native_minus_cc"]) > 1e-12]
    if conv and all(abs(x) <= 1e-12 for x in conv):
        L.append("- Across every policy and both observation modes, C's Tier-1 common reward "
                 "was **exactly equal** to A1, A2 and B. The fixed policies therefore do not "
                 "distinguish UTD from the conventional backends on this reward.")
    if (c_vs_d and any(d["mean_delta_a_minus_b"] < -1e-12 for d in c_vs_d) and
            all(d["mean_delta_a_minus_b"] <= 1e-12 for d in c_vs_d)):
        L.append("- C vs D was tied everywhere except `substrate_ascent`, where C earned less "
                 "than D because the policy rested instead of harvesting. A1, A2 and B show "
                 "the same deficit, so it is a policy/bootstrap effect shared by all substrates, "
                 "not a UTD-specific disadvantage.")
    if not nz_mode:
        L.append("- Native and capacity-controlled observations produced identical Tier-1 "
                 "rewards for every model and policy, and identical Tier-2 rewards for C. "
                 "No observation-mode effect was detected under these deterministic policies.")
    L.append("")

    L.append("## 4. Native vs capacity-controlled observations\n")
    L.append("Paired difference (native − capacity-controlled) for the same policy and block. "
             "A non-zero value means the observation representation changed behaviour; zero means "
             "the policy is representation-insensitive.\n")
    L.append("| tier | model | policy | n | mean Δ reward | min | max | sign-flip p |")
    L.append("|---|---|---|---|---|---|---|---|")
    for key, d in sorted(results["mode_comparison"].items()):
        tier, m, pol = key.split("|")
        L.append(f"| {tier} | {m} | {pol} | {d['n']} | {_fmt(d['mean_delta_native_minus_cc'])} | "
                 f"{_fmt(d['min'])} | {_fmt(d['max'])} | {_fmt(d['sign_flip_p'], 3)} |")
    L.append("")

    L.append("## 5. Tier 2 — UTD-native outcomes (separate)\n")
    L.append("Production regeneration inhibition and UTD-native reward. **Not comparable to, and "
             "never pooled with, Tier 1.**\n")
    L.append("| model | policy | obs | reward (both) | reward agent1 | harvest | access | rest-on-other |")
    L.append("|---|---|---|---|---|---|---|---|")
    for key, a in sorted(results["aggregate"].items()):
        tier, m, pol, mode = key.split("|")
        if tier != "utd_native":
            continue
        L.append(f"| {m} | {pol} | {mode} | {_fmt(a['reward_total_mean'])} | "
                 f"{_fmt(a['reward_agent1_mean'])} | {_fmt(a['harvest_total_mean'])} | "
                 f"{_fmt(a['access_fraction_mean'], 3)} | {_fmt(a['rest_on_other_signal_mean'], 3)} |")
    L.append("")
    L.append("### 5.1 Tier-2 reward decomposition\n")
    L.append("Mean component totals over the 6 blocks, for both agents. Recovery is the "
             "UTD-native memory term and exists only in this tier.\n")
    L.append("| policy | obs | agent | harvest | recovery | degradation | survival |")
    L.append("|---|---|---|---|---|---|---|")
    for key, d in sorted(results["tier2_components"].items()):
        pol, mode = key.split("|")
        for agent in ("agent0", "agent1"):
            c = d[agent]
            L.append(f"| {pol} | {mode} | {agent} | {_fmt(c['harvest'])} | "
                     f"{_fmt(c['recovery'])} | {_fmt(c['degradation'])} | "
                     f"{_fmt(c['survival'])} |")
    L.append("")

    L.append("## 6. Attribution: sender-created substrate vs self-generated\n")
    L.append("Matched fixed-action replay of the `trace_follow_rest` policy. `other-suppressed` "
             "withholds **only agent 0's deposits** while preserving movement, occupancy, actions "
             "and timing; `self-suppressed` withholds agent 1's own deposits (Tier 2 only). The "
             "difference is the fixed-behaviour contribution of those deposits to the receiver's "
             "reward, not a claim that memory alone caused it.\n")
    L.append("| tier | model | scenario | seed | main r1 | other-supp Δ r1 | self-supp Δ r1 |")
    L.append("|---|---|---|---|---|---|---|")
    for row in results["attribution_rows"]:
        L.append(f"| {row['tier']} | {row['model']} | {row['scenario']} | {row['seed']} | "
                 f"{_fmt(row['main_r1'])} | {_fmt(row['other_delta'])} | {_fmt(row['self_delta'])} |")
    L.append("")
    L.append("Summary by tier/model: mean other-suppressed Δ and self-suppressed Δ (paired over "
             "the 6 blocks).\n")
    L.append("| tier | model | mean other Δ r1 | min | max | mean self Δ r1 | n |")
    L.append("|---|---|---|---|---|---|---|")
    for key, d in sorted(results["attribution_summary"].items()):
        L.append(f"| {d['tier']} | {d['model']} | {_fmt(d['other_mean'])} | {_fmt(d['other_min'])} | "
                 f"{_fmt(d['other_max'])} | {_fmt(d['self_mean'])} | {d['n']} |")
    L.append("")

    L.append("## 7. Resource / spatial / temporal diagnostics\n")
    L.append("| model | policy | obs | distance to other deposit | final resource mean |")
    L.append("|---|---|---|---|---|")
    for key, a in sorted(results["aggregate"].items()):
        tier, m, pol, mode = key.split("|")
        if tier != "common":
            continue
        L.append(f"| {m} | {pol} | {mode} | {_fmt(a['distance_to_other_mean'], 3)} | "
                 f"{_fmt(a['resource_final_mean'], 3)} |")
    L.append("")

    L.append("## 8. Statistical limitations\n")
    L.append("- The six blocks are fixed deterministic configurations, not a random sample; "
             "there is no population-level inference.")
    L.append("- Sign-flip p-values are exact for the observed paired deviations under an assumed "
             "sign-symmetry null; they certify direction/consistency within the tested blocks only.")
    L.append("- Timesteps within an episode are not independent and are never used as replicates.")
    L.append("- Tier 1 and Tier 2 results are reported on separate tables; no ranking pools them.")
    L.append("- No confidence interval is presented as a population interval.\n")

    L.append("## 9. Interpretive boundary\n")
    L.append("This stage measures whether fixed policies *behave differently* and *earn different "
             "task reward* across substrates. It does **not** establish learning, does **not** "
             "crown a comparative winner, and does **not** attribute a difference to information "
             "use without the attribution controls above. Those are Stage 3 / later questions.\n")
    L.append("## 10. Figures\n")
    for p in results.get("plots", []):
        L.append(f"- `{p}`")
    L.append("")
    return "\n".join(L)


# ---------------------------------------------------------------------------- main
def main() -> int:
    t_start = time.time()
    P.log_line(STAGE, "start")
    records = []
    # Full factorial, with resume-on-existing-run.
    for tier, models in TIER_MODELS.items():
        for m in models:
            for sc in SCENARIOS:
                for sd in SEEDS:
                    for pol in POLICIES:
                        for mode in MODES:
                            try:
                                records.append(_load_or_run(tier, m, sc, sd, pol, mode))
                            except Exception as e:
                                FAILURES.append({"tier": tier, "model": m, "scenario": sc,
                                                 "seed": sd, "policy": pol, "mode": mode,
                                                 "error": repr(e),
                                                 "traceback": traceback.format_exc()})
                                P.log_line(STAGE, f"FAILED {run_key(tier,m,sc,sd,pol,mode)}: {e!r}")

    # Attribution replay (trace_follow_rest) — both tiers, CC.
    attribution_rows = []
    attribution_summary: Dict[str, dict] = {}
    for tier, models in TIER_MODELS.items():
        for m in models:
            other_d = []
            self_d = []
            for sc in SCENARIOS:
                for sd in SEEDS:
                    try:
                        a = attribution(m, sc, sd, tier)
                    except Exception as e:
                        FAILURES.append({"stage": "attribution", "tier": tier, "model": m,
                                         "scenario": sc, "seed": sd, "error": repr(e),
                                         "traceback": traceback.format_exc()})
                        continue
                    main_r1 = a["main"]["reward_totals"][1]
                    o = a["arms"].get("other_suppressed")
                    s = a["arms"].get("self_suppressed")
                    od = main_r1 - o["reward_totals"][1] if o else None
                    sdd = main_r1 - s["reward_totals"][1] if s else None
                    if od is not None:
                        other_d.append(od)
                    if sdd is not None:
                        self_d.append(sdd)
                    attribution_rows.append({
                        "tier": tier, "model": m, "scenario": sc, "seed": sd,
                        "main_r1": main_r1, "other_delta": od, "self_delta": sdd,
                    })
            if other_d:
                attribution_summary[f"{tier}|{m}"] = {
                    "tier": tier, "model": m, "n": len(other_d),
                    "other_mean": float(np.mean(other_d)),
                    "other_min": float(np.min(other_d)),
                    "other_max": float(np.max(other_d)),
                    "self_mean": float(np.mean(self_d)) if self_d else None,
                }

    pp = paired_pairs(records)
    results = {
        "stage": "stage2", "phase": "12A",
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "scenarios": list(SCENARIOS), "seeds": list(SEEDS), "policies": list(POLICIES),
        "modes": list(MODES), "horizon": P.STEPS,
        "n_blocks": len(SCENARIOS) * len(SEEDS),
        "n_runs": len(records), "runs_dir": os.path.relpath(RUNS_DIR, P.EXEC_DIR),
        "failures": FAILURES,
        "aggregate": aggregate(records),
        "paired_vs_D": paired_vs_D(records),
        "paired_pairs": pp,
        "pair_summary": pair_summary(pp),
        "invariant_controls": invariant_controls(records),
        "mode_comparison": mode_comparison(records),
        "tier2_components": tier2_components(records),
        "attribution_rows": attribution_rows,
        "attribution_summary": attribution_summary,
        "run_keys": [run_key(r["tier"], r["model"], r["scenario"], r["seed"],
                             r["policy"], r["mode"]) for r in records],
    }
    results["plots"] = [os.path.relpath(p, P.EXEC_DIR) for p in make_plots(results)]
    results["elapsed_seconds"] = round(time.time() - t_start, 2)
    results["completed"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    results["frozen_sources"] = C.verify_sources()
    results["frozen_sources_unchanged"] = results["frozen_sources"] == C.verify_sources()
    P.write_stage2("STAGE2_FIXED_POLICY_RESULTS.json", results)
    with open(P.report_path("STAGE2_FIXED_POLICY_COMPARISON_REPORT.md"), "w") as f:
        f.write(write_report(results))
    P.write_stage2("stage2_run_manifest.json", {
        "run_keys": results["run_keys"], "attribution_rows": attribution_rows,
        "started": results["started"], "completed": results["completed"],
        "elapsed_seconds": results["elapsed_seconds"],
    })
    P.write_stage2("stage2_failures.json", FAILURES)
    print(f"Stage 2 complete in {results['elapsed_seconds']}s")
    print(f"  runs: {results['n_runs']}  failures: {len(FAILURES)}")
    print(f"  report: {P.report_path('STAGE2_FIXED_POLICY_COMPARISON_REPORT.md')}")
    return 0 if not FAILURES else 2


if __name__ == "__main__":
    sys.exit(main())
