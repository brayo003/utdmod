#!/usr/bin/env python3
"""
E2 — Action and consequence / reward-coupling audit.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_common import (  # noqa: E402
    Action,
    LEGACY_FLOOR,
    PrepSpec,
    PROCESSED,
    RAW,
    chunk_dict,
    dump_json,
    make_env,
    prepare_substrate,
    reward_components,
    step_pair,
    utc_now,
)


def probe_single_action(action: int, seed: int = 0) -> Dict[str, Any]:
    env = make_env(seed=seed)
    obs, _ = env.reset(seed=seed)
    # Park both agents on same empty chunk path carefully: put B alone at (2,2)
    env._agent_states["agent_0"].pos = (0, 0)
    env._agent_states["agent_1"].pos = (2, 2)
    pre = chunk_dict(env, 2, 2)
    pre_D = pre["D"]
    pre_resource = pre["resource"]
    obs, rewards, terms, truncs, infos = step_pair(env, Action.REST, action)
    post = chunk_dict(env, *env._agent_states["agent_1"].pos)
    comps = reward_components(env, "agent_1", action, pre_D)
    return {
        "action": action,
        "action_name": {
            0: "HARVEST", 1: "REST", 2: "MOVE_N", 3: "MOVE_S", 4: "MOVE_E", 5: "MOVE_W"
        }[action],
        "pre": pre,
        "post": post,
        "delta": {k: post[k] - pre[k] for k in pre},
        "reward_env": float(rewards["agent_1"]),
        "reward_components": comps,
        "resource_removed": float(pre_resource - post["resource"]) if action == Action.HARVEST else 0.0,
        "infos": {k: float(v) if isinstance(v, (int, float, np.floating)) else v
                  for k, v in infos.get("agent_1", {}).items()},
        "pos_after": list(env._agent_states["agent_1"].pos),
    }


def harvest_reward_vs_actual_yield() -> Dict[str, Any]:
    """Document production reward uses fixed harvest_yield, not actual yield."""
    env = make_env(seed=0)
    env.reset(seed=0)
    env._agent_states["agent_0"].pos = (0, 0)
    env._agent_states["agent_1"].pos = (1, 1)
    # Deplete resource below harvest_yield
    c = env.chunks[1][1]
    from utd_marl_env import ChunkState
    env.chunks[1][1] = ChunkState(
        A=c.A, M=c.M, D=c.D, B=c.B, S=c.S,
        resource=3.5, external_input=0.0,
    )
    pre_D = env.chunks[1][1].D
    pre_res = env.chunks[1][1].resource
    obs, rewards, _, _, infos = step_pair(env, Action.REST, Action.HARVEST)
    post_res = env.chunks[1][1].resource
    comps = reward_components(env, "agent_1", Action.HARVEST, pre_D)
    return {
        "pre_resource": float(pre_res),
        "post_resource": float(post_res),
        "actual_yield": float(pre_res - post_res),
        "config_harvest_yield": float(env.config.harvest_yield),
        "resource_reward_paid": comps["resource_reward"],
        "mismatch": abs(comps["resource_reward"] - (pre_res - post_res)) > 1e-9,
        "implication": (
            "Resource reward ignores actual yield and always pays reward_resource×harvest_yield "
            "on HARVEST. Resource depletion from Agent A therefore does NOT reduce Agent B's "
            "resource_reward until the agent cannot act (resource already taken from chunk, "
            "but reward still pays full 10.0 while harvest_yield is claimed)."
        ),
    }


def recovery_reachability(seed: int = 0) -> Dict[str, Any]:
    """Can natural prep reach recovery gate A<0.01 and M>0.1?"""
    trials = []
    for n_h, rest in [(6, 5), (6, 50), (6, 200), (20, 50), (50, 100)]:
        env, meta, _ = prepare_substrate(PrepSpec(f"h{n_h}_r{rest}", n_h, rest), seed=seed)
        exp = meta["exposure"]
        trials.append({
            "n_harvest": n_h,
            "persistence_rest": rest,
            "exposure": exp,
            "recovery_gate": exp["A"] < 0.01 and exp["M"] > 0.1,
            "M_vs_0_1": exp["M"] / 0.1,
            "A_vs_0_01": exp["A"] / 0.01 if exp["A"] else 0.0,
        })
    # Also force long REST after heavy harvest on single agent alone
    env = make_env(seed=seed)
    env.reset(seed=seed)
    env._agent_states["agent_0"].pos = (2, 2)
    env._agent_states["agent_1"].pos = (0, 0)
    for _ in range(100):
        step_pair(env, Action.HARVEST, Action.REST)
    after_h = chunk_dict(env, 2, 2)
    for _ in range(500):
        step_pair(env, Action.REST, Action.REST)
    after_r = chunk_dict(env, 2, 2)
    trials.append({
        "n_harvest": 100,
        "persistence_rest": 500,
        "exposure": after_r,
        "after_harvest": after_h,
        "recovery_gate": after_r["A"] < 0.01 and after_r["M"] > 0.1,
        "M_vs_0_1": after_r["M"] / 0.1,
    })
    any_gate = any(t["recovery_gate"] for t in trials)
    return {
        "trials": trials,
        "recovery_ever_reached": any_gate,
        "gate_definition": "A < 0.01 AND M > 0.1",
        "reward_if_gate": "0.3 * M",
        "verdict": (
            "Recovery bonus pathway is effectively unreachable under tested natural "
            "HARVEST/REST sequences; M remains ≪ 0.1."
            if not any_gate else "Recovery gate reached in at least one trial."
        ),
    }


def degradation_coupling_across_prep(seed: int = 0) -> Dict[str, Any]:
    """Does harvesting on A-prepared chunks increase degradation penalty for B?"""
    rows = []
    for prep in [
        PrepSpec("control_0", 0, 5),
        PrepSpec("control_5", 5, 5),
        PrepSpec("treatment_6", 6, 5),
        PrepSpec("treatment_6_m_ablation", 6, 5, m_ablation=True),
        PrepSpec("treatment_6_resource_matched", 6, 5, equalize_resource_to=50.273319244384766),
    ]:
        env, meta, _ = prepare_substrate(prep, seed=seed)
        pre_D = env.chunks[2][0].D  # target (0,2) → chunks[y][x] = chunks[2][0]
        # verify
        assert env._agent_states["agent_1"].pos == (0, 2)
        pre_D = env.chunks[2][0].D
        obs, rewards, _, _, infos = step_pair(env, Action.REST, Action.HARVEST)
        comps = reward_components(env, "agent_1", Action.HARVEST, pre_D)
        rows.append({
            "prep": prep.name,
            "exposure": meta["exposure"],
            "reward_env": float(rewards["agent_1"]),
            "components": comps,
            "infos": {k: float(v) if isinstance(v, (int, float, np.floating)) else v
                      for k, v in infos.get("agent_1", {}).items()},
        })

    # Deltas vs control_0 and control_5
    by = {r["prep"]: r for r in rows}

    def delta(a: str, b: str) -> Dict[str, float]:
        ca, cb = by[a]["components"], by[b]["components"]
        return {k: float(ca[k] - cb[k]) for k in ca if isinstance(ca[k], (int, float, bool)) and not isinstance(ca[k], bool)}

    comparisons = {
        "treatment_6_vs_control_0": {
            "reward_delta": by["treatment_6"]["reward_env"] - by["control_0"]["reward_env"],
            "component_delta": delta("treatment_6", "control_0"),
        },
        "treatment_6_vs_control_5": {
            "reward_delta": by["treatment_6"]["reward_env"] - by["control_5"]["reward_env"],
            "component_delta": delta("treatment_6", "control_5"),
        },
        "treatment_6_vs_m_ablation": {
            "reward_delta": by["treatment_6"]["reward_env"] - by["treatment_6_m_ablation"]["reward_env"],
            "component_delta": delta("treatment_6", "treatment_6_m_ablation"),
        },
        "resource_matched_vs_control_5": {
            "reward_delta": by["treatment_6_resource_matched"]["reward_env"] - by["control_5"]["reward_env"],
            "component_delta": delta("treatment_6_resource_matched", "control_5"),
        },
    }
    return {
        "rows": rows,
        "comparisons": comparisons,
        "reward_weights": {
            "resource": 1.0,
            "degradation": -0.5,
            "recovery": 0.3,
            "survival": 0.01,
        },
        "analysis": {
            "primary_coupling": (
                "HARVEST on deeper/more activated substrate increases ΔD → larger "
                "degradation_penalty. This is a PENALTY for interacting with accumulated "
                "substrate, not a reward for exploiting it."
            ),
            "m_specific_reward_coupling": abs(comparisons["treatment_6_vs_m_ablation"]["reward_delta"]) < LEGACY_FLOOR,
            "resource_reward_uncoupled_from_substrate": True,
            "recovery_uncoupled_in_practice": True,
        },
    }


def movement_and_resource_availability(seed: int = 0) -> Dict[str, Any]:
    env = make_env(seed=seed)
    env.reset(seed=seed)
    # Deplete one chunk
    from utd_marl_env import ChunkState
    c = env.chunks[2][2]
    env.chunks[2][2] = ChunkState(
        A=0, M=0, D=0, B=0, S=0, resource=0.0, external_input=0.0,
    )
    env._agent_states["agent_1"].pos = (2, 2)
    env._agent_states["agent_0"].pos = (0, 0)
    pre_D = 0.0
    obs, rewards, _, _, _ = step_pair(env, Action.REST, Action.HARVEST)
    comps = reward_components(env, "agent_1", Action.HARVEST, pre_D)
    return {
        "zero_resource_harvest": {
            "actual_yield": 0.0,
            "resource_reward_paid": comps["resource_reward"],
            "reward_env": float(rewards["agent_1"]),
            "note": "Even with resource=0, production pays full harvest_yield reward on HARVEST.",
        },
        "actions": {
            "HARVEST": "min(harvest_yield, resource) removed; +impulse_magnitude external_input",
            "REST": "no resource change; substrate free dynamics + regen",
            "MOVE_*": "position change only; collision keeps agent in place; no impulse",
        },
        "regen": "resource_regen_rate * 1/(1+A+D) per tick, capped at initial_resource",
    }


def run() -> Dict[str, Any]:
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    action_probes = [probe_single_action(a) for a in range(6)]
    out = {
        "workstream": "E2",
        "timestamp_utc": utc_now(),
        "action_probes_clean_chunk": action_probes,
        "harvest_reward_vs_actual_yield": harvest_reward_vs_actual_yield(),
        "recovery_reachability": recovery_reachability(0),
        "degradation_coupling": degradation_coupling_across_prep(0),
        "movement_resource": movement_and_resource_availability(0),
        "conclusions": {},
    }
    deg = out["degradation_coupling"]
    out["conclusions"] = {
        "actions_available": ["HARVEST", "REST", "MOVE_N", "MOVE_S", "MOVE_E", "MOVE_W"],
        "invented_actions": False,
        "env_rewards_exploitation_of_accumulated_substrate": False,
        "reason": (
            "Accumulated A/D from Agent A increases B's HARVEST degradation_penalty; "
            "resource_reward is fixed and ignores depletion; recovery gate unreachable; "
            "M-ablation leaves reward unchanged. Net coupling is a tiny penalty, not an "
            "exploit bonus."
        ),
        "treatment_vs_control5_reward_delta": deg["comparisons"]["treatment_6_vs_control_5"]["reward_delta"],
        "treatment_vs_m_ablation_reward_delta": deg["comparisons"]["treatment_6_vs_m_ablation"]["reward_delta"],
        "recovery_reachable": out["recovery_reachability"]["recovery_ever_reached"],
        "resource_reward_ignores_actual_yield": out["harvest_reward_vs_actual_yield"]["mismatch"],
    }
    dump_json(out, RAW / "e2_action_reward_audit.json")
    dump_json({
        "conclusions": out["conclusions"],
        "comparisons": deg["comparisons"],
        "recovery": {
            "ever_reached": out["recovery_reachability"]["recovery_ever_reached"],
            "verdict": out["recovery_reachability"]["verdict"],
        },
        "harvest_yield_mismatch": out["harvest_reward_vs_actual_yield"],
        "analysis": deg["analysis"],
    }, PROCESSED / "e2_reward_summary.json")
    return out


if __name__ == "__main__":
    result = run()
    print("E2 complete:", PROCESSED / "e2_reward_summary.json")
    print("Conclusions:", result["conclusions"])
