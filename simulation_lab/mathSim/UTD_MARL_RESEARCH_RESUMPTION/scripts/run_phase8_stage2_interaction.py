"""
run_phase8_stage2_interaction.py
================================

PHASE 8 — Stage 2: TRACE PRODUCTION ACCESSIBILITY under alternative interaction models.

Authorized matrix (memory coupling OFF in every row; NO W2 fertility this stage):

    row      dwell model        impulse model        memory coupling
    -------  ----------------   ------------------   ---------------
    Baseline off                off                  off
    A1       travel cost        off                  off
    B1       off                yield-proportional   off
    A1+B1    travel cost        yield-proportional   off
    A2       renewable site     off                  off

The substrate is FROZEN (all field dynamics go through java_faithful_substrate.Grid.integrate
via Phase8Env -> FaithfulMARLEnv).  This stage changes NOTHING in the substrate's qualification
rules: the memory gate is still `memoryTimerSeconds >= 10.0 s (40 epochs)` of continuous
prevA >= 0.012.  AC-V (all-off == FaithfulMARLEnv, bit-for-bit) is proven first, and the
Baseline row is cross-checked against the frozen Phase-6 Stage-B numbers.

METRIC NOTE (important): the qualification TIMER is NOT a sufficient proxy for a trace.  A cell
can accumulate `memoryTimerSeconds` up to 10 s with `A` only marginally above threshold, yet form
almost no M (weak activation drive).  So we report:
  * `any_cell_timer_seconds_max`   — loose upper bound (timer can accrue at cells the agent left)
  * `agent_cell_timer_seconds_max` — timer at the cell the agent OCCUPIES (its own qualification)
  * `peak_M` / `trace_formed`      — the ACTUAL trace indicator (peak M >= 0.01 = AC-1)

Realistic mobile policies are the SAME set used in Phase 6 Stage B / Phase 7 Q1 (imported, no
drift): resource_greedy, move_harvest_alt, patrol_dwell{d}, random (multi-seed).  camp /
intermittent2 are included ONLY as positive controls proving the measurement reaches the gate.

Output: stage2_interaction_models.json
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402
from phase8_interaction_env import Phase8Env, verify_baseline_equivalence  # noqa: E402
from run_phase6_stageB_production import make_policy, _patrol, W, H  # noqa: E402

MAX_STEPS = 500
DT_SECONDS = 0.25
GATE_EPOCHS = 40                 # 10.0 s / 0.25 s
GATE_SECONDS = GATE_EPOCHS * DT_SECONDS
TRACE_LEVEL = 0.01               # AC-1: a "formed trace" cell (peak M >= 0.01)
RANDOM_SEEDS = list(range(1, 9))

# Phase-6 Stage-B frozen reference (max_cell_M) for the Baseline regression check.
PHASE6_REFERENCE = {
    "camp": 0.182609, "intermittent2": 0.051032, "patrol_dwell10": 0.031024,
    "patrol_dwell3": 0.018701, "move_harvest_alt": 0.002188,
    "resource_greedy": 0.000008, "random": 0.000000,
}

# --------------------------------------------------------------------------------------------
# The authorized interaction matrix (registered parameter values)
# --------------------------------------------------------------------------------------------
MOVE_COST_A1 = 0.5               # travel penalty per MOVE (registered)
A2_FRACTION = 0.25               # fraction of cells designated renewable
A2_RATE = 0.5                    # per-step flow while occupied (registered)
CONFIGS = {
    "Baseline": dict(dwell_mode="baseline"),
    "A1":       dict(dwell_mode="travel_cost", move_cost=MOVE_COST_A1),
    "B1":       dict(impulse_mode="yield_proportional"),
    "A1+B1":    dict(dwell_mode="travel_cost", move_cost=MOVE_COST_A1,
                     impulse_mode="yield_proportional"),
    "A2":       dict(dwell_mode="renewable_site", renewable_fraction=A2_FRACTION,
                     renewable_rate=A2_RATE),
}

MOBILE_POLICIES = ["resource_greedy", "move_harvest_alt", "patrol_dwell10", "patrol_dwell3", "random"]
REALISTIC_FORAGER = "resource_greedy"
CONTROL_POLICIES = ["camp", "intermittent2"]      # positive controls (dwell -> reach gate)
POLICY_SPECS = (
    [("resource_greedy", [0]), ("move_harvest_alt", [0]),
     ("patrol_dwell10", [0]), ("patrol_dwell3", [0]), ("random", RANDOM_SEEDS)]
    + [("camp", [0]), ("intermittent2", [0])]
)


def build_env(config_name: str, max_steps: int = MAX_STEPS) -> Phase8Env:
    return Phase8Env(grid_size=(W, H), n_agents=1, max_steps=max_steps, seed=0,
                     **CONFIGS[config_name])


def _policy(policy_name: str, dwell: int = 10):
    if policy_name == "patrol_dwell10":
        return lambda e, t: _patrol(e, t, 10)
    if policy_name == "patrol_dwell3":
        return lambda e, t: _patrol(e, t, 3)
    if policy_name in ("camp", "intermittent2", "move_harvest_alt", "random", "resource_greedy"):
        return make_policy(policy_name)
    if policy_name == "myopic_dwell":        # diagnostic-only policy (frontier probes)
        return _myopic_dwell
    raise ValueError(policy_name)


def _myopic_dwell(env, t):
    """Diagnostic dwell-seeking forager: harvest while the current cell still holds >= one
    harvest unit, else move to the richest von-Neumann neighbour.  Used ONLY to characterise
    the ENVIRONMENT's trace-formation ceiling (not a matrix row)."""
    i = 0
    x, y = env.pos[i]
    if env.resource[y, x] >= env.harvest_yield:
        return HARVEST
    best, best_a = env.resource[y, x], REST
    for a, (dx, dy) in ((MOVE_N, (0, -1)), (MOVE_S, (0, 1)), (MOVE_E, (1, 0)), (MOVE_W, (-1, 0))):
        nx, ny = max(0, min(W - 1, x + dx)), max(0, min(H - 1, y + dy))
        if env.resource[ny, nx] > best:
            best, best_a = env.resource[ny, nx], a
    return best_a


# --------------------------------------------------------------------------------------------
def run_one(config_name: str, policy_name: str, seed: int = 0, max_steps: int = MAX_STEPS) -> dict:
    np.random.seed(seed)
    env = build_env(config_name, max_steps=max_steps)
    env.reset()
    pol = _policy(policy_name)

    pos_hist, m_agent, m_grid_hist = [], [], []
    agent_timer_max, any_timer_max = 0.0, 0.0
    total_yield = 0.0
    total_move_cost = 0.0
    n_moves = 0
    total_reward = 0.0

    for t in range(max_steps):
        a = pol(env, t)
        _, rew, _, _ = env.step([a])
        rec = env.last_records[0]
        total_reward += rew[0]
        if a == HARVEST:
            total_yield += rec["yield"]
        total_move_cost += -min(0.0, rec["move"])              # >= 0 travel penalty paid
        pos_hist.append(env.pos[0])
        m_agent.append(float(env.grid.states[env.pos[0]].memory))
        mg = np.array([[env.grid.states[(x, y)].memory for x in range(W)] for y in range(H)])
        tg = np.array([[env.grid.states[(x, y)].memoryTimerSeconds for x in range(W)] for y in range(H)])
        m_grid_hist.append(mg)
        agent_timer_max = max(agent_timer_max, float(tg[env.pos[0][1], env.pos[0][0]]))
        any_timer_max = max(any_timer_max, float(tg.max()))

    # actual movements = position changes (robust to move_cost == 0)
    for k in range(1, len(pos_hist)):
        if pos_hist[k] != pos_hist[k - 1]:
            n_moves += 1

    m_hist = np.stack(m_grid_hist)                 # (T,H,W)

    # ---- dwell runs (maximal runs of identical consecutive positions) ----
    dwells, run = [], 1
    for k in range(1, len(pos_hist)):
        if pos_hist[k] == pos_hist[k - 1]:
            run += 1
        else:
            dwells.append(run); run = 1
    dwells.append(run)
    dw = np.array(dwells, dtype=float)

    # ---- per-cell trace statistics ----
    peak_cell = m_hist.max(axis=0)
    final_cell = m_hist[-1]
    trace_mask = peak_cell >= TRACE_LEVEL
    n_traces = int(trace_mask.sum())
    above = (m_hist >= TRACE_LEVEL)
    durations = [int(above[:, y, x].sum()) for y, x in zip(*np.where(trace_mask))] if n_traces else []
    last_occ = {}
    for t, p in enumerate(pos_hist):
        last_occ[(p[1], p[0])] = t
    persist = []
    for y, x in zip(*np.where(trace_mask)):
        lo = last_occ.get((y, x), None)
        if lo is None:
            continue
        post = np.where(m_hist[lo:, y, x] < TRACE_LEVEL)[0]
        persist.append(int(post[0]) if len(post) else int(max_steps - lo))

    return {
        "config": config_name, "policy": policy_name, "seed": seed, "max_steps": max_steps,
        "n_visits": int(len(dwells)),
        "max_dwell_epochs": int(dw.max()) if len(dw) else 0,
        "max_dwell_seconds": float(dw.max() * DT_SECONDS) if len(dw) else 0.0,
        "mean_dwell_epochs": float(dw.mean()) if len(dw) else 0.0,
        "median_dwell_epochs": float(np.median(dw)) if len(dw) else 0.0,
        "dwell_ge_40_count": int(np.sum(dw >= GATE_EPOCHS)),
        "any_cell_timer_seconds_max": float(any_timer_max),
        "agent_cell_timer_seconds_max": float(agent_timer_max),
        "agent_timer_gate_reached": bool(agent_timer_max >= GATE_SECONDS),
        "peak_M": float(m_hist.max()),
        "peak_M_agent_cell": float(np.max(m_agent)),
        "final_M_max": float(final_cell.max()),
        "trace_formed": bool(float(m_hist.max()) >= TRACE_LEVEL),
        "n_traces_ge_0.01": n_traces,
        "trace_durations": durations,
        "trace_persistence_steps": persist,
        "M_integral_all_cells": float(m_hist.sum()),
        "M_integral_agent_cell": float(np.sum(m_agent)),
        "total_yield_extracted": float(total_yield),
        "n_moves": int(n_moves),
        "total_move_cost": float(total_move_cost),
        "total_reward": float(total_reward),
    }


# --------------------------------------------------------------------------------------------
def _aggregate(runs, keys):
    out = {k: {"mean": float(np.mean([r[k] for r in runs])),
               "std": float(np.std([r[k] for r in runs])),
               "min": float(np.min([r[k] for r in runs])),
               "max": float(np.max([r[k] for r in runs]))} for k in keys}
    out["n_runs"] = len(runs)
    out["agent_timer_gate_reach_fraction"] = float(np.mean([1.0 if r["agent_timer_gate_reached"] else 0.0 for r in runs]))
    out["trace_formed_fraction"] = float(np.mean([1.0 if r["trace_formed"] else 0.0 for r in runs]))
    return out


AGG_KEYS = ["max_dwell_epochs", "max_dwell_seconds", "any_cell_timer_seconds_max",
            "agent_cell_timer_seconds_max", "peak_M", "final_M_max", "n_traces_ge_0.01",
            "M_integral_all_cells", "M_integral_agent_cell", "total_yield_extracted",
            "n_moves", "total_move_cost", "total_reward"]


# --------------------------------------------------------------------------------------------
# Diagnostic probes (characterisation, clearly separated from the matrix)
# --------------------------------------------------------------------------------------------
def probe_acv() -> dict:
    return verify_baseline_equivalence(n_steps=300, seed=12345)


def probe_a1_economics() -> dict:
    """Does move_cost make dwelling economically favoured over roaming?  Compare the achieved
    reward of a dwell-seeking forager vs the roaming forager, under move_cost in {0, 0.5}.
    `myopic_dwell` reveals the reward ceiling of a stationary strategy; `resource_greedy` is the
    roaming strategy.  If (dwell reward) still < (roam reward) after the travel cost, dwelling is
    NOT yet reward-optimal -> A1 cannot flip the optimum at the registered travel cost."""
    rows = []
    for mc in (0.0, MOVE_COST_A1):
        for pol in ("myopic_dwell", "camp", "resource_greedy"):
            env = Phase8Env(grid_size=(W, H), n_agents=1, max_steps=MAX_STEPS, seed=0,
                            dwell_mode=("travel_cost" if mc > 0 else "baseline"), move_cost=mc)
            env.reset(); np.random.seed(0)
            p = _policy(pol)
            r_tot, mv, yld = 0.0, 0, 0.0
            prev = env.pos[0]
            for t in range(MAX_STEPS):
                a = p(env, t)
                _, rew, _, _ = env.step([a])
                r_tot += rew[0]
                if env.pos[0] != prev:
                    mv += 1
                prev = env.pos[0]
                if a == HARVEST:
                    yld += env.last_records[0]["yield"]
            rows.append({"move_cost": mc, "policy": pol, "total_reward": r_tot,
                         "n_moves": mv, "total_yield": yld, "move_cost_paid": mc * mv})
    return {"rows": rows}


def probe_accessibility_frontier() -> dict:
    """Sweep the two dynamics-touching knobs with the dwell-seeking forager and report the TRUE
    trace indicator (peak M) plus the resource cost (amplification) of reaching the gate."""
    a2 = []
    for rate in (0.0, 0.5, 2.0, 5.0, 10.0):
        env = Phase8Env(grid_size=(W, H), n_agents=1, max_steps=MAX_STEPS, seed=0,
                        dwell_mode=("renewable_site" if rate > 0 else "baseline"),
                        renewable_fraction=A2_FRACTION, renewable_rate=rate)
        env.reset(); np.random.seed(0)
        p = _policy("myopic_dwell")
        peak_m, yld = 0.0, 0.0
        for t in range(MAX_STEPS):
            a = p(env, t)
            _, _, _, _ = env.step([a])
            if a == HARVEST:
                yld += env.last_records[0]["yield"]
            peak_m = max(peak_m, env.grid.states[env.pos[0]].memory)
        a2.append({"renewable_rate": rate, "peak_M": peak_m, "trace_formed": bool(peak_m >= TRACE_LEVEL),
                   "total_yield_extracted": yld})

    b1 = []
    for mult in (1.0, 2.0, 5.0, 10.0):
        base = 0.037 / 10.0
        env = Phase8Env(grid_size=(W, H), n_agents=1, max_steps=MAX_STEPS, seed=0,
                        impulse_mode="yield_proportional", impulse_per_yield=mult * base)
        env.reset(); np.random.seed(0)
        p = _policy("myopic_dwell")
        peak_m = 0.0
        for t in range(MAX_STEPS):
            a = p(env, t)
            _, _, _, _ = env.step([a])
            peak_m = max(peak_m, env.grid.states[env.pos[0]].memory)
        b1.append({"impulse_mult": mult, "peak_M": peak_m, "trace_formed": bool(peak_m >= TRACE_LEVEL)})
    return {"A2_renewable_rate_sweep": a2, "B1_impulse_multiplier_sweep": b1}


# --------------------------------------------------------------------------------------------
def main():
    out = {
        "config": {
            "grid": [W, H], "max_steps": MAX_STEPS, "dt_seconds": DT_SECONDS,
            "gate_epochs": GATE_EPOCHS, "gate_seconds": GATE_SECONDS,
            "trace_level": TRACE_LEVEL, "random_seeds": RANDOM_SEEDS,
            "matrix": CONFIGS,
            "registered_params": {"move_cost_A1": MOVE_COST_A1, "A2_fraction": A2_FRACTION,
                                  "A2_rate": A2_RATE},
            "memory_coupling": "off (Stage 2 forbids W2)",
            "phase6_reference_max_cell_M": PHASE6_REFERENCE,
        },
        "runs": [], "summary": [], "acceptance": {}, "diagnostics": {},
    }

    out["diagnostics"]["ACV_baseline_equivalence"] = probe_acv()

    for cfg in CONFIGS:
        for pol, seeds in POLICY_SPECS:
            runs = []
            for sd in seeds:
                r = run_one(cfg, pol, seed=sd)
                r["label"] = pol + (f".s{sd}" if pol == "random" else "")
                out["runs"].append(r); runs.append(r)
            agg = _aggregate(runs, AGG_KEYS)
            agg.update({
                "config": cfg, "policy": pol,
                "is_mobile": pol in MOBILE_POLICIES, "is_control": pol in CONTROL_POLICIES,
                "phase6_ref_max_cell_M": PHASE6_REFERENCE.get(pol),
                # Phase-6 Stage-B `max_cell_M` is the FINAL-step max over cells -> compare final_M_max
                "matches_phase6": (None if pol == "random" else
                                   abs(runs[0]["final_M_max"] - PHASE6_REFERENCE.get(pol, -1)) < 1e-6),
            })
            out["summary"].append(agg)

    out["diagnostics"]["A1_economics"] = probe_a1_economics()
    out["diagnostics"]["accessibility_frontier"] = probe_accessibility_frontier()

    # ---- acceptance judgement (comparative: does an alternative ENABLE a trace baseline didn't?) ----
    def cfg_pol_max(cfg, pol):
        return max(r["peak_M"] for r in out["runs"] if r["config"] == cfg and r["policy"] == pol)

    alt = ["A1", "B1", "A1+B1", "A2"]
    per_config = {}
    for cfg in CONFIGS:
        mob = [p for p in MOBILE_POLICIES]
        per_config[cfg] = {
            "max_mobile_peak_M": max(cfg_pol_max(cfg, p) for p in mob),
            "mobile_policies_tracing": [p for p in mob if cfg_pol_max(cfg, p) >= TRACE_LEVEL],
            "forager_peak_M": cfg_pol_max(cfg, REALISTIC_FORAGER),
            "forager_trace_formed": cfg_pol_max(cfg, REALISTIC_FORAGER) >= TRACE_LEVEL,
        }
    baseline_by_policy = {p: cfg_pol_max("Baseline", p) for p in MOBILE_POLICIES}
    enabling = []          # alternatives that ENABLE a trace where baseline did NOT
    for cfg in alt:
        for p in MOBILE_POLICIES:
            if cfg_pol_max(cfg, p) >= TRACE_LEVEL and baseline_by_policy[p] < TRACE_LEVEL:
                enabling.append({"config": cfg, "policy": p,
                                 "peak_M": cfg_pol_max(cfg, p), "baseline_peak_M": baseline_by_policy[p]})
    forager_enabling = [c for c in alt if per_config[c]["forager_trace_formed"] and
                        baseline_by_policy[REALISTIC_FORAGER] < TRACE_LEVEL]

    out["acceptance"] = {
        "per_config": per_config,
        "baseline_mobile_peak_M_by_policy": baseline_by_policy,
        "comparative_read": {
            "enabling_alternative_policy_pairs": enabling,
            "criterion_met": len(enabling) > 0,
        },
        "realistic_forager_read": {
            "forager_enabling_configs": forager_enabling,
            "criterion_met": len(forager_enabling) > 0,
            "explanatory_note": "resource_greedy = the realistic mobile forager (mirrors PPO/HARVESTing "
                                "agents). Criterion is met only if an alternative model makes THIS "
                                "policy form a trace that Baseline does not.",
        },
        "criterion_statement": ">=1 alternative interaction model demonstrates repeatable trace "
                               "formation (peak M >= 0.01) under realistic mobile-agent task "
                               "behaviour, WITHOUT changing the substrate qualification rules.",
    }

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "stage2_interaction_models.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)

    # ---- console ----
    print("=" * 122)
    print("PHASE 8 STAGE 2 — trace production accessibility (frozen substrate; gate UNCHANGED)")
    print("=" * 122)
    acv = out["diagnostics"]["ACV_baseline_equivalence"]
    print(f"AC-V all-off equivalence: bit_identical={acv['bit_identical']} "
          f"(fieldΔ={acv['max_field_diff']:.3e}, rewardΔ={acv['max_reward_diff']:.3e}, "
          f"resΔ={acv['max_resource_diff']:.3e})")
    print(f"gate requires memoryTimerSeconds >= {GATE_SECONDS:.1f} s; trace level M >= {TRACE_LEVEL}\n")
    print(f"{'config':>9} {'policy':>16} {'max_dwell':>9} {'anyT_s':>7} {'agtT_s':>7} {'peak_M':>10} "
          f"{'trace?':>6} {'#trc':>4} {'yield':>8} {'moves':>6} {'reward':>9}")
    for cfg in CONFIGS:
        for s in [x for x in out["summary"] if x["config"] == cfg]:
            print(f"{cfg:>9} {s['policy']:>16} {s['max_dwell_epochs']['max']:>9.0f} "
                  f"{s['any_cell_timer_seconds_max']['max']:>7.2f} {s['agent_cell_timer_seconds_max']['max']:>7.2f} "
                  f"{s['peak_M']['max']:>10.5f} {'YES' if s['trace_formed_fraction'] > 0 else 'no':>6} "
                  f"{s['n_traces_ge_0.01']['max']:>4.0f} {s['total_yield_extracted']['mean']:>8.1f} "
                  f"{s['n_moves']['mean']:>6.0f} {s['total_reward']['mean']:>9.2f}")
        print("-" * 122)
    acc = out["acceptance"]
    print("\nRealistic-forager peak M by config:",
          {c: round(acc['per_config'][c]['forager_peak_M'], 6) for c in CONFIGS})
    print("Comparative read  criterion met:", acc["comparative_read"]["criterion_met"],
          "| enabling pairs:", acc["comparative_read"]["enabling_alternative_policy_pairs"])
    print("Forager-only read criterion met:", acc["realistic_forager_read"]["criterion_met"],
          "| enabling:", acc["realistic_forager_read"]["forager_enabling_configs"])
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
