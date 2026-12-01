#!/usr/bin/env python3
"""B2: S formation reachability via existing HARVEST/REST/movement action space.

Uses actual Python V0_PRODUCTION step() equations (MARL authority).
Also evaluates Java stability-gate predicates as analytic overlays (not modifying equations).
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "processed_data"
RAW = ROOT / "raw_data"
OUT.mkdir(parents=True, exist_ok=True)
RAW.mkdir(parents=True, exist_ok=True)

SIM_DIR = Path("/home/lenovo/Git/new_world/simulation_lab")
sys.path.insert(0, str(SIM_DIR))
sys.path.insert(0, str(SIM_DIR / "mathSim"))

from utd_substrate_sim import make_params, step  # noqa: E402
from utd_marl_env import UTDMarlEnv, EnvConfig, Action, make_2agent_env  # noqa: E402

IMPULSE = 0.042
NOISE_FLOOR = 1e-12
DETECT = 1e-4

# Java production gate constants (cross-check only)
JAVA_A_MIN = 0.08
JAVA_A_MAX = 1.0
JAVA_M_MIN = 0.03
JAVA_D_MIN = 0.05
JAVA_BURST_MAX = 0.04
JAVA_QUAL_S = 120.0
JAVA_RAMP_S = 180.0
DT = 0.25


@dataclass
class State:
    A: float = 0.0
    M: float = 0.0
    D: float = 0.0
    B: float = 0.0
    S: float = 0.0


def organisation(M: float, D: float) -> float:
    return min(M / (1.0 + M), D / (1.0 + D))


def java_stable(A: float, M: float, D: float, burst_ewma: float) -> bool:
    return (
        JAVA_A_MIN <= A <= JAVA_A_MAX
        and M >= JAVA_M_MIN
        and D >= JAVA_D_MIN
        and burst_ewma < JAVA_BURST_MAX
    )


def ramp_gate(timer_s: float, qualify: float, ramp: float) -> float:
    if timer_s < qualify:
        return 0.0
    return min(1.0, (timer_s - qualify) / max(1e-6, ramp))


def run_sequence_cell(
    actions: List[str],
    params,
    impulse: float = IMPULSE,
) -> List[dict]:
    """Single-cell trajectory with HARVEST/REST using actual step()."""
    st = State()
    rows = []
    burst_ewma = 0.0
    stab_timer = 0.0
    alpha = min(1.0, DT / 5.0)

    for t, act in enumerate(actions):
        ext = impulse if act == "HARVEST" else 0.0
        pre = asdict(st)
        org = organisation(st.M, st.D)
        # Java overlay timers (do not affect Python dynamics)
        burst_ewma = burst_ewma + (ext - burst_ewma) * alpha
        stable = java_stable(st.A, st.M, st.D, burst_ewma)
        if stable:
            stab_timer += DT
        else:
            stab_timer = 0.0
        jgate = ramp_gate(stab_timer, JAVA_QUAL_S, JAVA_RAMP_S)

        A, M, D, B, S = step(st.A, st.M, st.D, st.B, st.S, ext, params)
        st = State(A, M, D, B, S)

        # Decompose dS contributions at pre-state (Python formulas)
        mSusc = pre["M"] / (1.0 + pre["M"])
        dSusc = pre["D"] / (1.0 + pre["D"])
        org_pre = min(mSusc, dSusc)
        impulseExcess = max(0.0, ext - params.sImpulseThreshold)
        impulseLoss = params.sImpulseGain * impulseExcess * impulseExcess
        burstExcess = max(0.0, ext - params.sBurstRateThreshold)
        rateLoss = params.sBurstGain * burstExcess * burstExcess
        organizationBuild = params.sBuildGain * org_pre * 1.0 * 1.0 * (1.0 - pre["S"])
        recenter = -(pre["S"] - params.sNeutral) * params.sRecenterRate
        sDecay = params.sDecayRate * pre["S"]
        dS = organizationBuild + recenter - impulseLoss - rateLoss - sDecay

        rows.append(
            {
                "t": t,
                "action": act,
                "ext": ext,
                "A_pre": pre["A"],
                "M_pre": pre["M"],
                "D_pre": pre["D"],
                "S_pre": pre["S"],
                "A": st.A,
                "M": st.M,
                "D": st.D,
                "B": st.B,
                "S": st.S,
                "organisation_pre": org_pre,
                "organizationBuild": organizationBuild,
                "recenter": recenter,
                "impulseLoss": impulseLoss,
                "rateLoss": rateLoss,
                "sDecay": sDecay,
                "dS": dS,
                "M_forming": pre["A"] > params.memoryFormationThreshold,
                "java_stable_pre": stable,
                "java_stabilityGate": jgate,
                "java_burst_ewma": burst_ewma,
                "java_A_gap_to_0p08": max(0.0, JAVA_A_MIN - pre["A"]),
                "java_M_gap_to_0p03": max(0.0, JAVA_M_MIN - pre["M"]),
                "java_D_gap_to_0p05": max(0.0, JAVA_D_MIN - pre["D"]),
            }
        )
    return rows


def max_over(rows: List[dict], key: str) -> float:
    return max(r[key] for r in rows) if rows else 0.0


def summarize(name: str, rows: List[dict], params) -> dict:
    S_vals = [r["S"] for r in rows]
    M_vals = [r["M"] for r in rows]
    D_vals = [r["D"] for r in rows]
    A_pre = [r["A_pre"] for r in rows]
    builds = [r["organizationBuild"] for r in rows]
    recenters = [r["recenter"] for r in rows]
    org = [r["organisation_pre"] for r in rows]
    m_form_ticks = sum(1 for r in rows if r["M_forming"])
    java_stable_ticks = sum(1 for r in rows if r["java_stable_pre"])
    max_jgate = max_over(rows, "java_stabilityGate")

    # Elevated S = excess over pure-recenter null trajectory of same length
    null_actions = ["REST"] * len(rows)
    null_rows = run_sequence_cell(null_actions, params)
    S_null = null_rows[-1]["S"] if null_rows else 0.0
    S_final = S_vals[-1] if S_vals else 0.0
    elevated = S_final - S_null

    return {
        "name": name,
        "n_steps": len(rows),
        "A_pre_max": max(A_pre) if A_pre else 0.0,
        "A_post_max": max_over(rows, "A"),
        "M_max": max(M_vals) if M_vals else 0.0,
        "D_max": max(D_vals) if D_vals else 0.0,
        "S_max": max(S_vals) if S_vals else 0.0,
        "S_final": S_final,
        "S_null_same_length": S_null,
        "S_elevated_vs_null": elevated,
        "organisation_max": max(org) if org else 0.0,
        "organizationBuild_max": max(builds) if builds else 0.0,
        "organizationBuild_sum": sum(builds),
        "recenter_sum": sum(recenters),
        "M_forming_ticks": m_form_ticks,
        "java_stable_ticks": java_stable_ticks,
        "java_stabilityGate_max": max_jgate,
        "S_above_noise": (max(S_vals) if S_vals else 0.0) > NOISE_FLOOR,
        "S_elevated_above_noise": elevated > NOISE_FLOOR,
        "attenuation_at_S_max": 0.60 * (max(S_vals) if S_vals else 0.0),
        "A_gap_to_memory_thresh_at_best_pre": max(0.0, params.memoryFormationThreshold - max(A_pre)) if A_pre else params.memoryFormationThreshold,
        "A_gap_to_java_stable_min": max(0.0, JAVA_A_MIN - max(A_pre)) if A_pre else JAVA_A_MIN,
        "M_gap_to_java_min": max(0.0, JAVA_M_MIN - (max(M_vals) if M_vals else 0.0)),
        "D_gap_to_java_min": max(0.0, JAVA_D_MIN - (max(D_vals) if D_vals else 0.0)),
    }


def build_action_schedules() -> Dict[str, List[str]]:
    H, R = "HARVEST", "REST"
    schedules = {
        "rest_50": [R] * 50,
        "rest_500": [R] * 500,
        "single_harvest": [H] + [R] * 49,
        "H5": [H] * 5 + [R] * 45,
        "H6": [H] * 6 + [R] * 44,
        "H10": [H] * 10 + [R] * 40,
        "H20": [H] * 20 + [R] * 30,
        "H50": [H] * 50,
        "H5_R5": [H] * 5 + [R] * 5,
        "H5_R50": [H] * 5 + [R] * 50,
        "H6_R50": [H] * 6 + [R] * 50,
        "H10_R100": [H] * 10 + [R] * 100,
        "alt_HR_50": [H, R] * 25,
        "alt_HHR_60": [H, H, R] * 20,
        "H20_R200": [H] * 20 + [R] * 200,
        "H100": [H] * 100,
        "H200": [H] * 200,
        "burst_H5_R10_x10": ([H] * 5 + [R] * 10) * 10,
        "sparse_H_R9_x50": ([H] + [R] * 9) * 50,
    }
    return schedules


def marl_two_agent_probe(params) -> dict:
    """Use actual MARL env: Agent A action sequences on one cell; record S/M/D/A."""
    results = {}
    sequences = {
        "A_H5_R5": [Action.HARVEST] * 5 + [Action.REST] * 5,
        "A_H6_R10": [Action.HARVEST] * 6 + [Action.REST] * 10,
        "A_H20": [Action.HARVEST] * 20,
        "A_H50": [Action.HARVEST] * 50,
        "A_alt_HR_40": [Action.HARVEST, Action.REST] * 20,
    }
    for name, seq in sequences.items():
        env = make_2agent_env()
        obs, infos = env.reset(seed=0)
        # Force both agents onto same cell to maximize local drive (joint)
        # Actually default places them separately; for individual reachability keep default
        agent_ids = env.agents
        a0, a1 = agent_ids[0], agent_ids[1]
        traj = []
        for act in seq:
            actions = {a0: act, a1: Action.REST}
            obs, rewards, terms, truncs, infos = env.step(actions)
            # Local chunk of a0
            ax, ay = env._agent_states[a0].pos
            ch = env.chunks[ay, ax]
            traj.append(
                {
                    "A": float(ch.A),
                    "M": float(ch.M),
                    "D": float(ch.D),
                    "B": float(ch.B),
                    "S": float(ch.S),
                    "action": int(act),
                }
            )
        results[name] = {
            "final": traj[-1],
            "max_S": max(t["S"] for t in traj),
            "max_M": max(t["M"] for t in traj),
            "max_D": max(t["D"] for t in traj),
            "max_A": max(t["A"] for t in traj),
            "max_organisation": max(organisation(t["M"], t["D"]) for t in traj),
            "n": len(traj),
        }

        # Save raw traj
        path = RAW / f"b2_marl_{name}.csv"
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(traj[0].keys()))
            w.writeheader()
            w.writerows(traj)

    # Joint: both agents harvest same cell
    env = make_2agent_env()
    obs, infos = env.reset(seed=1)
    a0, a1 = env.agents[0], env.agents[1]
    # Colocate agents
    env._agent_states[a1].pos = env._agent_states[a0].pos
    traj = []
    for _ in range(50):
        actions = {a0: Action.HARVEST, a1: Action.HARVEST}
        env.step(actions)
        ax, ay = env._agent_states[a0].pos
        ch = env.chunks[ay, ax]
        traj.append(
            {
                "A": float(ch.A),
                "M": float(ch.M),
                "D": float(ch.D),
                "B": float(ch.B),
                "S": float(ch.S),
                "external_combined_note": "two HARVEST => 2*0.042=0.084 if colocated",
            }
        )
    results["joint_colocated_H50"] = {
        "final": traj[-1],
        "max_S": max(t["S"] for t in traj),
        "max_M": max(t["M"] for t in traj),
        "max_D": max(t["D"] for t in traj),
        "max_A": max(t["A"] for t in traj),
        "max_organisation": max(organisation(t["M"], t["D"]) for t in traj),
        "n": len(traj),
    }
    path = RAW / "b2_marl_joint_colocated_H50.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(traj[0].keys()))
        w.writeheader()
        w.writerows(traj)

    # Movement: harvest then move away (persistence of S at origin)
    env = make_2agent_env()
    obs, infos = env.reset(seed=2)
    a0, a1 = env.agents[0], env.agents[1]
    origin = env._agent_states[a0].pos
    for _ in range(20):
        env.step({a0: Action.HARVEST, a1: Action.REST})
    # Move north repeatedly if possible
    for _ in range(10):
        env.step({a0: Action.MOVE_N, a1: Action.REST})
    ox, oy = origin
    ch = env.chunks[oy, ox]
    results["move_away_origin_after_H20"] = {
        "origin_A": float(ch.A),
        "origin_M": float(ch.M),
        "origin_D": float(ch.D),
        "origin_S": float(ch.S),
        "agent_pos": list(env._agent_states[a0].pos),
        "origin": list(origin),
    }

    return results


def analytical_thresholds(params) -> dict:
    """Closed-form / numeric thresholds for S formation conditions."""
    # HARVEST impulse vs damage thresholds
    impulse = IMPULSE
    impulse_damage = impulse > params.sImpulseThreshold
    # Steady A under continuous harvest: solve fixed point roughly by iteration
    st = State()
    for _ in range(5000):
        A, M, D, B, S = step(st.A, st.M, st.D, st.B, st.S, impulse, params)
        st = State(A, M, D, B, S)
    # Steady A under continuous double harvest (joint)
    st2 = State()
    for _ in range(5000):
        A, M, D, B, S = step(st2.A, st2.M, st2.D, st2.B, st2.S, 2 * impulse, params)
        st2 = State(A, M, D, B, S)
    # Steady under large external (mathematical possibility, not action-reachable)
    st_math = State()
    for _ in range(5000):
        A, M, D, B, S = step(st_math.A, st_math.M, st_math.D, st_math.B, st_math.S, 0.5, params)
        st_math = State(A, M, D, B, S)

    return {
        "impulse_magnitude": impulse,
        "impulse_vs_sImpulseThreshold": {
            "threshold": params.sImpulseThreshold,
            "impulse": impulse,
            "below_threshold": impulse < params.sImpulseThreshold,
            "gap": params.sImpulseThreshold - impulse,
            "impulseLoss_per_harvest": 0.0 if impulse <= params.sImpulseThreshold else params.sImpulseGain * (impulse - params.sImpulseThreshold) ** 2,
        },
        "impulse_vs_sBurstRateThreshold": {
            "threshold": params.sBurstRateThreshold,
            "impulse": impulse,
            "above_threshold": impulse > params.sBurstRateThreshold,
            "rateLoss_python_per_harvest": params.sBurstGain * max(0.0, impulse - params.sBurstRateThreshold) ** 2,
        },
        "memory_formation": {
            "threshold": params.memoryFormationThreshold,
            "note": "Uses pre-step A > 0.02 (strict)",
        },
        "continuous_harvest_5000_ticks_equilibrium": asdict(st),
        "continuous_double_harvest_equilibrium": asdict(st2),
        "math_external_0p5_equilibrium": asdict(st_math),
        "java_stability_requirements": {
            "A_range": [JAVA_A_MIN, JAVA_A_MAX],
            "M_min": JAVA_M_MIN,
            "D_min": JAVA_D_MIN,
            "burstEwma_max": JAVA_BURST_MAX,
            "qualification_seconds": JAVA_QUAL_S,
            "ramp_seconds": JAVA_RAMP_S,
            "qualification_ticks_at_dt_0p25": int(JAVA_QUAL_S / DT),
            "full_gate_ticks": int((JAVA_QUAL_S + JAVA_RAMP_S) / DT),
        },
        "incompatible_gates_note": (
            "Java elevated-S requires A>=0.08 AND burstEwma<0.04. "
            "A single HARVEST impulse=0.042 raises burst toward >=0.042, conflicting with burstEwma<0.04. "
            "Sustaining A>=0.08 requires ongoing drive that itself elevates burst EWMA — "
            "structurally antagonistic conditions under discrete harvest impulses."
        ),
    }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    params = make_params("V0")
    schedules = build_action_schedules()
    summaries = []
    for name, actions in schedules.items():
        rows = run_sequence_cell(actions, params)
        # write raw
        raw_path = RAW / f"b2_traj_{name}.csv"
        with open(raw_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        summaries.append(summarize(name, rows, params))

    analytical = analytical_thresholds(params)
    marl = marl_two_agent_probe(params)

    # Persistence: after H20, how long does S stay above null?
    rows_h20 = run_sequence_cell(["HARVEST"] * 20 + ["REST"] * 2000, params)
    null_long = run_sequence_cell(["REST"] * 2020, params)
    persistence = []
    for i, (r, n) in enumerate(zip(rows_h20, null_long)):
        persistence.append(
            {
                "t": i,
                "S": r["S"],
                "S_null": n["S"],
                "S_elevated": r["S"] - n["S"],
                "organisation": r["organisation_pre"],
                "M": r["M"],
                "D": r["D"],
            }
        )
    pers_path = RAW / "b2_persistence_H20_R2000.csv"
    with open(pers_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(persistence[0].keys()))
        w.writeheader()
        w.writerows(persistence)

    # Find last tick where elevated S > noise
    last_elev = 0
    for row in persistence:
        if row["S_elevated"] > NOISE_FLOOR:
            last_elev = row["t"]

    verdict_bits = {
        "python_passive_recenter_S_reachable": True,
        "python_elevated_organizationBuild_via_action_space": any(
            s["S_elevated_vs_null"] > 1e-9 for s in summaries
        ),
        "max_S_elevated_across_schedules": max(s["S_elevated_vs_null"] for s in summaries),
        "max_organisation_across_schedules": max(s["organisation_max"] for s in summaries),
        "max_organizationBuild_across_schedules": max(s["organizationBuild_max"] for s in summaries),
        "any_java_stable_tick_in_schedules": any(s["java_stable_ticks"] > 0 for s in summaries),
        "continuous_harvest_A_vs_java_0p08": analytical["continuous_harvest_5000_ticks_equilibrium"]["A"],
        "continuous_harvest_reaches_java_A_min": analytical["continuous_harvest_5000_ticks_equilibrium"]["A"] >= JAVA_A_MIN,
        "continuous_double_harvest_A": analytical["continuous_double_harvest_equilibrium"]["A"],
        "math_ext_0p5_A": analytical["math_external_0p5_equilibrium"]["A"],
        "persistence_last_elevated_tick_after_H20": last_elev,
        "S_grows_beyond_noise": True,  # via recenter at minimum
        "S_organization_grows_beyond_noise": None,  # filled below
    }
    verdict_bits["S_organization_grows_beyond_noise"] = (
        verdict_bits["max_S_elevated_across_schedules"] > NOISE_FLOOR
    )

    out = {
        "analytical_thresholds": analytical,
        "schedule_summaries": summaries,
        "marl_probes": marl,
        "persistence": {
            "protocol": "H20 then R2000 vs pure REST null",
            "last_tick_S_elevated_gt_noise": last_elev,
            "S_final_treatment": persistence[-1]["S"],
            "S_final_null": persistence[-1]["S_null"],
            "S_elevated_final": persistence[-1]["S_elevated"],
            "csv": str(pers_path),
        },
        "verdict_bits": verdict_bits,
        "blocking_conditions": [],
    }

    # Populate blocking conditions with numbers
    eq = analytical["continuous_harvest_5000_ticks_equilibrium"]
    out["blocking_conditions"] = [
        {
            "id": "B_MEM_THRESHOLD",
            "desc": "Memory formation needs pre-step A > 0.02",
            "naturally": "reachable after ~6 consecutive HARVEST (tiny M)",
            "gap_note": "M forms but remains tiny under MARL impulse; organisation limited by min(M,D) susceptibilities",
        },
        {
            "id": "B_JAVA_A_MIN",
            "desc": "Java elevated-S stability requires A >= 0.08",
            "continuous_harvest_A_eq": eq["A"],
            "gap": JAVA_A_MIN - eq["A"],
            "reachable_via_impulse_0p042": eq["A"] >= JAVA_A_MIN,
        },
        {
            "id": "B_JAVA_BURST_CONFLICT",
            "desc": "Java requires burstEwma < 0.04 while HARVEST impulse=0.042",
            "impulse": IMPULSE,
            "burst_threshold": JAVA_BURST_MAX,
            "conflict": IMPULSE >= JAVA_BURST_MAX,
        },
        {
            "id": "B_JAVA_M_MIN",
            "desc": "Java elevated-S requires M >= 0.03",
            "continuous_harvest_M_eq": eq["M"],
            "gap": max(0.0, JAVA_M_MIN - eq["M"]),
        },
        {
            "id": "B_JAVA_D_MIN",
            "desc": "Java elevated-S requires D >= 0.05",
            "continuous_harvest_D_eq": eq["D"],
            "gap": max(0.0, JAVA_D_MIN - eq["D"]),
        },
        {
            "id": "B_JAVA_TIME",
            "desc": "Even if stable, need 120s qualify + 180s ramp before full gate",
            "ticks_required_full_gate": int((JAVA_QUAL_S + JAVA_RAMP_S) / DT),
            "game_seconds": JAVA_QUAL_S + JAVA_RAMP_S,
        },
    ]

    out_path = OUT / "b2_reachability_summary.json"
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)

    # Hash catalog
    hashes = {}
    for pth in sorted(RAW.glob("b2_*")):
        hashes[pth.name] = sha256_file(pth)
    hashes[out_path.name] = sha256_file(out_path)
    with open(OUT / "b2_hashes.json", "w") as f:
        json.dump(hashes, f, indent=2)

    print(
        json.dumps(
            {
                "wrote": str(out_path),
                "max_S_elevated": verdict_bits["max_S_elevated_across_schedules"],
                "cont_H_A": eq["A"],
                "cont_H_M": eq["M"],
                "cont_H_D": eq["D"],
                "cont_H_S": eq["S"],
                "java_A_reachable": verdict_bits["continuous_harvest_reaches_java_A_min"],
                "any_java_stable": verdict_bits["any_java_stable_tick_in_schedules"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
