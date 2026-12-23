"""Independent reproduction of the supplied UTD-MARL economic reference cases.

This script is NOT the missing original econ1.py-econ4.py/gen_vt.py. Those files were
not present in the repository or Git history at the time of this reproduction. This is
an independent reproduction on the production 32x32 environment (`ma_env.make_ma_env`),
using the production reward implementation and the frozen accelerated substrate backend.

All outputs are written under comprehensive_resolution/results/.
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Dict, List, Tuple

import torch

torch.set_num_threads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
RES = os.path.join(WORK, "results")
os.makedirs(RES, exist_ok=True)
ROOT = "/home/lenovo/Git/new_world"
MA_DIR = os.path.join(
    ROOT, "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent"
)
sys.path.insert(0, MA_DIR)

import ma_env  # noqa: E402
from stagec_backend import activate, limit_threads  # noqa: E402

activate("accelerated")
limit_threads(1)

from faithful_marl_env import (  # noqa: E402
    HARVEST,
    REST,
    MOVE_E,
    MOVE_W,
    MOVE_N,
    MOVE_S,
)

TARGET = (16, 16)
PARK_FAR = (31, 31)
PARK_8E = (24, 16)


def _record(env, agent):
    return [r for r in env.last_records if r["agent"] == agent][0]


def _empty_acc():
    return {
        "total": 0.0,
        "recovery": 0.0,
        "harvest": 0.0,
        "degradation": 0.0,
        "survival": 0.0,
        "eligible_steps": 0,
    }


def _acc(acc, rec):
    acc["total"] += float(rec["total"])
    acc["recovery"] += float(rec["recovery"])
    acc["harvest"] += float(rec["harvest"])
    acc["degradation"] += float(rec["degradation"])
    acc["survival"] += float(rec["survival"])
    acc["eligible_steps"] += int(rec["recovery_eligible"])


def _new_env(max_steps=2000):
    env = ma_env.make_ma_env("A", seed=0, max_steps=max_steps)
    env.reset()
    return env


# ---------------------------------------------------------------- lone frontier
def lone_case(T_h: int, L: int = 800) -> Dict:
    env = _new_env(max_steps=L)
    env.pos = [TARGET, PARK_FAR]
    acc = _empty_acc()
    for t in range(L):
        a = HARVEST if t < T_h else REST
        env.step([a, REST])
        _acc(acc, _record(env, 0))
    st = env.grid.states[TARGET]
    return {
        "T_h": T_h,
        "L": L,
        **acc,
        "sum_M_eligible": acc["recovery"] / 0.3,
        "final_M": float(st.memory),
        "final_A": float(st.activation),
    }


# ---------------------------------------------------------------- vacated trace
def vacated_case(D: int, L: int = 800, horizons=(100, 200, 300, 400, 600)) -> Dict:
    env = _new_env(max_steps=D + 2000)
    env.pos = [TARGET, PARK_FAR]
    sender = _empty_acc()
    t_ready = None
    M_ready = A_ready = None
    # build, leave 8 moves east, wait for recovery gate at target
    for t in range(D + 1500):
        if t < D:
            a_s = HARVEST
        elif t < D + 8:
            a_s = MOVE_E
        else:
            a_s = REST
        env.step([a_s, REST])
        _acc(sender, _record(env, 0))
        st = env.grid.states[TARGET]
        if t >= D and st.activation < 0.01 and st.memory > 0.1:
            t_ready = t + 1
            M_ready = float(st.memory)
            A_ready = float(st.activation)
            break
    if t_ready is None:
        raise RuntimeError(f"vacated D={D} never became eligible")
    env.pos[1] = TARGET
    acc = _empty_acc()
    checkpoint = {}
    for k in range(L):
        env.step([REST, REST])
        _acc(acc, _record(env, 1))
        if (k + 1) in horizons:
            checkpoint[int(k + 1)] = {
                "total": acc["total"],
                "recovery": acc["recovery"],
                "harvest": acc["harvest"],
                "survival": acc["survival"],
                "degradation": acc["degradation"],
                "eligible_steps": acc["eligible_steps"],
            }
    st = env.grid.states[TARGET]
    return {
        "D": D,
        "t_ready": t_ready,
        "M_at_ready": M_ready,
        "A_at_ready": A_ready,
        "receiver": acc,
        "sum_M_eligible": acc["recovery"] / 0.3,
        "sender_build": sender,
        "horizon_checkpoints": checkpoint,
        "final_M": float(st.memory),
        "final_A": float(st.activation),
    }


# ---------------------------------------------------------------- spread trace
def _move_action(cur, tgt):
    dx = tgt[0] - cur[0]
    dy = tgt[1] - cur[1]
    if dx > 0:
        return MOVE_E
    if dx < 0:
        return MOVE_W
    if dy > 0:
        return MOVE_S
    if dy < 0:
        return MOVE_N
    return REST


def spread_case(name: str, cells: List[Tuple[int, int]], leave: int = 8, L: int = 800) -> Dict:
    env = _new_env(max_steps=5000)
    env.pos = [cells[0], PARK_FAR]
    steps = 0
    for c in cells:
        while env.pos[0] != c:
            env.step([_move_action(env.pos[0], c), REST])
            steps += 1
        for _ in range(100):
            env.step([HARVEST, REST])
            steps += 1
    for _ in range(leave):
        env.step([MOVE_E if env.pos[0][0] < 30 else REST, REST])
        steps += 1
    t_ready = None
    best = None
    for _ in range(1500):
        env.step([REST, REST])
        steps += 1
        elig = []
        for c in cells:
            st = env.grid.states[c]
            if st.activation < 0.01 and st.memory > 0.1:
                elig.append((c, float(st.memory), float(st.activation)))
        if elig:
            best = max(elig, key=lambda x: x[1])
            t_ready = steps
            break
    if best is None:
        return {"geometry": name, "cells": cells, "t_ready": None}
    env.pos[1] = best[0]
    acc = _empty_acc()
    for _ in range(L):
        env.step([REST, REST])
        _acc(acc, _record(env, 1))
    return {
        "geometry": name,
        "cells": cells,
        "t_ready": t_ready,
        "best_cell": list(best[0]),
        "M_at_ready": best[1],
        "A_at_ready": best[2],
        "receiver": acc,
        "sum_M_eligible": acc["recovery"] / 0.3,
    }


# ---------------------------------------------------------------- two-agent independent self-conditioning
def two_agent_self_condition() -> Dict:
    env = _new_env(max_steps=800)
    env.pos = [(8, 16), (24, 16)]
    acc = [_empty_acc(), _empty_acc()]
    for t in range(800):
        a = HARVEST if t < 500 else REST
        env.step([a, a])
        _acc(acc[0], _record(env, 0))
        _acc(acc[1], _record(env, 1))
    return {
        "agent_0": acc[0],
        "agent_1": acc[1],
        "joint_total": acc[0]["total"] + acc[1]["total"],
        "joint_recovery": acc[0]["recovery"] + acc[1]["recovery"],
    }


# ---------------------------------------------------------------- one-way transfer
def transfer_case(D: int, total_steps: int = 800) -> Dict:
    env = _new_env(max_steps=total_steps)
    env.pos = [TARGET, PARK_FAR]
    acc = [_empty_acc(), _empty_acc()]
    t_ready = None
    M_ready = None
    for t in range(total_steps):
        if t < D:
            a_s = HARVEST
        elif t < D + 8:
            a_s = MOVE_E
        else:
            a_s = HARVEST  # sender harvests elsewhere after departure
        a_r = HARVEST if t_ready is None else REST
        if t_ready is not None and env.pos[1] != TARGET:
            env.pos[1] = TARGET  # pre-positioned / teleport-on-ready assumption
        env.step([a_s, a_r])
        _acc(acc[0], _record(env, 0))
        _acc(acc[1], _record(env, 1))
        if t_ready is None:
            st = env.grid.states[TARGET]
            if t >= D and st.activation < 0.01 and st.memory > 0.1:
                t_ready = t + 1
                M_ready = float(st.memory)
    return {
        "D": D,
        "t_ready": t_ready,
        "M_at_ready": M_ready,
        "sender": acc[0],
        "receiver": acc[1],
        "joint_total": acc[0]["total"] + acc[1]["total"],
        "assumption": "receiver harvests at far cell until ready, then teleports to target and rests; no travel/collision",
    }


# ---------------------------------------------------------------- turnover
def turnover_case(reset_substrate: bool, gens: int = 4, gen_steps: int = 400,
                  reset_resource: bool = True) -> Dict:
    env = _new_env(max_steps=gen_steps)
    env.pos = [TARGET, PARK_FAR]
    gen_returns = []
    handover_M = []
    handover_resource_sum = []
    for g in range(gens):
        env.t = 0
        acc = _empty_acc()
        if g == 0:
            env.pos = [TARGET, PARK_FAR]
            for _ in range(gen_steps):
                env.step([HARVEST, REST])
                _acc(acc, _record(env, 0))
        else:
            # State-dependent scripted rule (same rule in both arms):
            # eligible trace -> rest at target; M present but A too high -> harvest far
            # until eligible, then move to target and rest; no usable M -> harvest at target.
            st = env.grid.states[TARGET]
            if st.activation < 0.01 and st.memory > 0.1:
                env.pos = [TARGET, PARK_FAR]
                for _ in range(gen_steps):
                    env.step([REST, REST])
                    _acc(acc, _record(env, 0))
            elif st.memory > 0.1:
                env.pos = [PARK_FAR, (2, 2)]
                ready = False
                for _ in range(gen_steps):
                    st = env.grid.states[TARGET]
                    if (not ready) and st.activation < 0.01 and st.memory > 0.1:
                        ready = True
                        env.pos[0] = TARGET
                    a = REST if ready else HARVEST
                    env.step([a, REST])
                    _acc(acc, _record(env, 0))
            else:
                env.pos = [TARGET, PARK_FAR]
                for _ in range(gen_steps):
                    env.step([HARVEST, REST])
                    _acc(acc, _record(env, 0))
        gen_returns.append(acc)
        handover_M.append(float(env.grid.states[TARGET].memory))
        handover_resource_sum.append(float(env.resource.sum()))
        if g < gens - 1:
            if reset_substrate:
                # Reset all substrate fields to the blank production state.
                from accelerated_substrate import AccelGrid
                env.grid = AccelGrid(list(env.grid.coords), env.grid.p)
            if reset_resource:
                # Matched handover treatment: resource reset identically in BOTH arms.
                env.resource = __import__("numpy").full(
                    (env.h, env.w), float(env.initial_resource), dtype=float
                )
    return {
        "reset_substrate": reset_substrate,
        "reset_resource": reset_resource,
        "generations": gen_returns,
        "per_generation_total": [x["total"] for x in gen_returns],
        "total": sum(x["total"] for x in gen_returns),
        "handover_M_at_target": handover_M,
        "handover_resource_sum": handover_resource_sum,
    }


# ---------------------------------------------------------------- horizon sweep helpers
def harvest_only_case(L: int) -> Dict:
    env = _new_env(max_steps=L)
    env.pos = [TARGET, PARK_FAR]
    acc = _empty_acc()
    for _ in range(L):
        env.step([HARVEST, REST])
        _acc(acc, _record(env, 0))
    return {"L": L, **acc}


def main():
    t0 = time.time()
    results = {
        "artifact": "STAGE2_INDEPENDENT_REPRODUCTION",
        "classification": "INDEPENDENT_REPRODUCTION",
        "original_scripts_found": False,
        "backend": "accelerated (AccelGrid, SHA256 pinned by stagec_backend)",
        "production_env": "multi_agent/ma_env.py make_ma_env('A')",
        "parameters": {
            "grid": [32, 32],
            "n_agents": 2,
            "harvest_yield": 0.1,
            "impulse_magnitude": 0.12,
            "resource_regen_rate": 0.02,
            "reward_survival": 0.01,
            "reward_resource": 1.0,
            "reward_degradation": -0.5,
            "reward_recovery": 0.3,
            "initial_resource": 100.0,
        },
        "determinism": "deterministic substrate and scripted actions; env seed inert for IC-0",
    }

    # 1. lone frontier
    results["lone_frontier"] = [lone_case(th) for th in (0, 100, 200, 300, 400, 500, 600, 700, 800)]

    # 2. vacated concentrated
    vac = [vacated_case(D) for D in (200, 300, 400, 500, 600, 800)]
    results["vacated_concentrated"] = vac
    d400 = next(x for x in vac if x["D"] == 400)

    # 3. spread geometries
    C = TARGET
    geometries = {
        "line_5": [(14, 16), (15, 16), (16, 16), (17, 16), (18, 16)],
        "plus_center_last": [(16, 15), (16, 17), (15, 16), (17, 16), (16, 16)],
        "plus_center_second": [(16, 15), (16, 16), (16, 17), (15, 16), (17, 16)],
        "block_2x2_plus1": [(15, 15), (16, 15), (15, 16), (16, 16), (17, 16)],
        "checker": [(15, 15), (17, 15), (16, 16), (15, 17), (17, 17)],
    }
    results["spread_geometries"] = [spread_case(k, v) for k, v in geometries.items()]
    spread_primary = next(x for x in results["spread_geometries"] if x["geometry"] == "plus_center_second")

    # 4. joint welfare
    results["joint_independent_two_agent"] = two_agent_self_condition()
    results["joint_transfer"] = [transfer_case(D) for D in (300, 400, 500)]
    results["joint_analytical_two_lone_best"] = {
        "two_times_lone_best_800": 2 * max(x["total"] for x in results["lone_frontier"]),
        "note": "analytical sum; not a two-agent simulation",
    }

    # 5. horizon sweep
    results["harvest_only_by_horizon"] = [harvest_only_case(L) for L in (100, 200, 300, 400, 600)]
    # best lone at L=600: coarse sweep around reported 375
    L600 = {}
    for th in (0, 100, 200, 300, 350, 375, 400, 450, 500, 600):
        L600[th] = lone_case(th, L=600)
    results["lone_L600_sweep"] = L600
    results["horizon_partner_D400"] = d400["horizon_checkpoints"]
    # verify L<=400 never-build by sweep at L=400 (coarse)
    results["lone_L400_sweep"] = {str(th): lone_case(th, L=400) for th in (0, 100, 200, 300, 400)}

    # 6. k sensitivity (analytic scaling of recovery term from production-k runs)
    ks = (0.3, 0.5, 1.0, 2.0)
    def scale(case, k):
        nonrec = case["total"] - case["recovery"]
        return nonrec + (k / 0.3) * case["recovery"]
    k_table = {}
    for k in ks:
        lone_best = max((scale(x, k), x["T_h"]) for x in results["lone_frontier"])
        p400 = next(x for x in vac if x["D"] == 400)
        p300 = next(x for x in vac if x["D"] == 300)
        k_table[str(k)] = {
            "harvest_only_800": results["lone_frontier"][-1]["total"],
            "lone_best": lone_best[0],
            "lone_best_T_h": lone_best[1],
            "partner_D400": scale(p400["receiver"], k),
            "partner_D300": scale(p300["receiver"], k),
            "spread_primary": scale(spread_primary["receiver"], k),
        }
    results["k_sensitivity"] = k_table

    # 7. turnover
    results["turnover"] = {
        "primary_reset_resource_both_arms": {
            "inheritance": turnover_case(False, reset_resource=True),
            "reset": turnover_case(True, reset_resource=True),
        },
        "variant_preserve_resource_both_arms": {
            "inheritance": turnover_case(False, reset_resource=False),
            "reset": turnover_case(True, reset_resource=False),
        },
    }

    results["runtime_seconds"] = time.time() - t0
    out_path = os.path.join(RES, "stage2_reproduction_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2, sort_keys=True)
    print("wrote", out_path, "in", round(results["runtime_seconds"], 1), "s")


if __name__ == "__main__":
    main()
