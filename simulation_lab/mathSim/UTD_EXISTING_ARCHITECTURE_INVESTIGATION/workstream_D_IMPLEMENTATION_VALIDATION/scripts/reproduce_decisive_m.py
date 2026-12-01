#!/usr/bin/env python3
"""
Workstream D Reproduction — Decisive M-Mediated Cross-Agent Causality Experiment
====================================================
Isolated harness. Does not modify production UTD code.

Authority for this experiment (per MARL_SIMULATOR_FREEZE.md):
  simulation_lab/utd_substrate_sim.py  (V0_PRODUCTION step)
  simulation_lab/mathSim/utd_marl_env.py (UTDParallelEnv)

Java Minecraft production is NOT executed here; differences are recorded.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

# ---------------------------------------------------------------------------
# Paths / imports
# ---------------------------------------------------------------------------

# scripts → decisive_m_experiment → MILESTONE_9 → mathSim → simulation_lab → new_world
# Workstream D reproduction — writes ONLY under this workstream (does not touch MILESTONE_9).
ROOT = Path(__file__).resolve().parents[5]  # .../new_world
MATHSIM = Path(__file__).resolve().parents[3]  # .../mathSim
SIM_LAB = MATHSIM.parent  # .../simulation_lab
OUT = Path(__file__).resolve().parents[1]  # workstream_D_IMPLEMENTATION_VALIDATION/
RAW = OUT / "raw_data" / "decisive_m_reproduction"
PROCESSED = OUT / "processed_data" / "decisive_m_reproduction"

sys.path.insert(0, str(SIM_LAB))
sys.path.insert(0, str(MATHSIM))

from utd_substrate_sim import make_params, step, memory_decay_rate  # noqa: E402
from utd_marl_env import (  # noqa: E402
    Action,
    ChunkState,
    UTDEnvConfig,
    UTDParallelEnv,
    _IMPORTED_SIMULATOR_ABS_PATH,
)

IMPULSE = 0.042
THRESH = 0.02
DET_FLOOR_LEGACY = 1e-4  # prior reports; NOT claimed as float32 limit


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fdump(obj: Any, path: Path) -> str:
    text = json.dumps(obj, indent=2, sort_keys=True, default=_json_default)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return sha256_bytes(text.encode())


def _json_default(o: Any):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


# ---------------------------------------------------------------------------
# Formation instrumentation (exact step() path)
# ---------------------------------------------------------------------------

def formation_diagnostics(A: float, M: float, D: float, p) -> Dict[str, Any]:
    """Replicate the M-formation gate used inside step(), without altering it."""
    activation_drive = max(0.0, A - p.memoryFormationThreshold)
    forms = activation_drive > 0.0
    if forms:
        depth_mod = 1.0 + p.memoryDepthRetentionGain * min(1.0, D / (1.0 + D))
        norm_drive = activation_drive / (1.0 + activation_drive)
        formation = p.memoryFormationGain * norm_drive * depth_mod
        saturation = (1.0 - M / max(1e-9, p.memoryMaximum)) * formation
    else:
        depth_mod = None
        norm_drive = 0.0
        formation = 0.0
        saturation = 0.0
    activity_ff = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
    decay_shape = 0.3 + 0.7 * (1.0 - (M / max(1e-9, p.memoryMaximum)) ** 2)
    forgetting = -0.4 * memory_decay_rate(D, p) * M * activity_ff * decay_shape
    return {
        "threshold_input_A_pre": A,
        "memoryFormationThreshold": p.memoryFormationThreshold,
        "activationDrive": activation_drive,
        "formation_condition": forms,
        "depthMod": depth_mod,
        "normDrive": norm_drive,
        "formation": formation,
        "saturation": saturation,
        "forgetting": forgetting,
        "predicted_dM": saturation + forgetting,
    }


def run_harvest_sequence_single_cell(n_harvest: int) -> Dict[str, Any]:
    """Phase 1: consecutive HARVEST impulses through authoritative step()."""
    p = make_params("V0_PRODUCTION")
    assert p.variant == "V0_PRODUCTION"
    A = M = D = B = S = 0.0
    records = []
    for i in range(1, n_harvest + 1):
        pre = {"A": A, "M": M, "D": D, "B": B, "S": S}
        diag = formation_diagnostics(A, M, D, p)
        A2, M2, D2, B2, S2 = step(A, M, D, B, S, IMPULSE, p)
        post = {"A": A2, "M": M2, "D": D2, "B": B2, "S": S2}
        records.append({
            "harvest_index": i,
            "external": IMPULSE,
            "pre": pre,
            "post": post,
            "delta": {k: post[k] - pre[k] for k in pre},
            "formation": diag,
        })
        A, M, D, B, S = A2, M2, D2, B2, S2
    return {
        "n_harvest": n_harvest,
        "final": {"A": A, "M": M, "D": D, "B": B, "S": S},
        "M_ever_nonzero": any(r["post"]["M"] != 0.0 for r in records),
        "first_formation_harvest": next(
            (r["harvest_index"] for r in records if r["formation"]["formation_condition"]),
            None,
        ),
        "records": records,
    }


def run_persistence_after_six(n_rest: int = 50) -> Dict[str, Any]:
    """Phase 2: 6 HARVEST then REST (external=0) transitions."""
    p = make_params("V0_PRODUCTION")
    A = M = D = B = S = 0.0
    for _ in range(6):
        A, M, D, B, S = step(A, M, D, B, S, IMPULSE, p)
    after_prep = {"A": A, "M": M, "D": D, "B": B, "S": S}
    rest_records = []
    for t in range(1, n_rest + 1):
        pre = {"A": A, "M": M, "D": D, "B": B, "S": S}
        A, M, D, B, S = step(A, M, D, B, S, 0.0, p)
        post = {"A": A, "M": M, "D": D, "B": B, "S": S}
        rest_records.append({"rest_index": t, "pre": pre, "post": post})
    # persistence metrics
    M_series = [after_prep["M"]] + [r["post"]["M"] for r in rest_records]
    return {
        "after_six_harvest": after_prep,
        "n_rest": n_rest,
        "final_after_rest": {"A": A, "M": M, "D": D, "B": B, "S": S},
        "M_series": M_series,
        "M_min_during_rest": min(M_series),
        "M_max_during_rest": max(M_series),
        "M_survives_all_rest": all(m > 0.0 for m in M_series),
        "rest_records": rest_records,
    }


# ---------------------------------------------------------------------------
# Numerical sensitivity
# ---------------------------------------------------------------------------

def numerical_sensitivity() -> Dict[str, Any]:
    p = make_params("V0_PRODUCTION")
    # Deterministic repeatability
    runs = []
    for _ in range(5):
        A = M = D = B = S = 0.0
        for _h in range(6):
            A, M, D, B, S = step(A, M, D, B, S, IMPULSE, p)
        runs.append((A, M, D, B, S))
    identical = all(r == runs[0] for r in runs)

    # float32 / float64 eps
    f32_eps = float(np.finfo(np.float32).eps)
    f64_eps = float(np.finfo(np.float64).eps)

    # Quantization of reported M (~2.8e-5) in float32
    M64 = runs[0][1]
    M32 = np.float32(M64)
    quant_err = abs(float(M64) - float(M32))

    # Smallest nonzero TC difference resolvable: two float64 states that differ
    # only by float32 observation cast (env obs dtype)
    obs_cast_noise = abs(float(np.float32(M64)) - float(np.float64(np.float32(M64))))

    # Empirical detection: max |diff| across identical paired runs (should be 0)
    paired_noise = 0.0
    for _ in range(10):
        a = run_harvest_sequence_single_cell(6)["final"]
        b = run_harvest_sequence_single_cell(6)["final"]
        paired_noise = max(paired_noise, max(abs(a[k] - b[k]) for k in a))

    # Recommended detection threshold: max(legacy, 100*float32_eps relative to A~0.02 scale,
    # and above measured paired noise). We report all and use a justified operational floor.
    operational = max(paired_noise, 10 * f32_eps, 1e-12)
    return {
        "float32_eps": f32_eps,
        "float64_eps": f64_eps,
        "legacy_0_0001_is_not_float32_limit": True,
        "legacy_detection_floor": DET_FLOOR_LEGACY,
        "deterministic_repeat_identical": identical,
        "M_after_6_float64": M64,
        "M_after_6_float32_cast": float(M32),
        "float32_quantization_error_on_M": quant_err,
        "obs_float32_cast_noise_on_M": obs_cast_noise,
        "paired_identical_run_max_abs_diff": paired_noise,
        "operational_detection_floor": operational,
        "note": (
            "Prior 0.0001 was an experimental reporting floor, not machine epsilon. "
            "float32 eps ≈ 1.19e-7. Effects between operational_detection_floor and "
            "0.0001 are numerically real but previously labeled 'below detection'."
        ),
    }


# ---------------------------------------------------------------------------
# Cross-agent env experiment
# ---------------------------------------------------------------------------

def make_env(seed: int = 0) -> UTDParallelEnv:
    cfg = UTDEnvConfig(
        grid_size=(4, 4),
        n_agents=2,
        variant="V0_PRODUCTION",
        max_steps=500,
        impulse_magnitude=IMPULSE,
        seed=seed,
        terminate_on_depletion=False,  # avoid early stop; not a dynamics change
    )
    return UTDParallelEnv(cfg)


def chunk_dict(env: UTDParallelEnv, x: int, y: int) -> Dict[str, float]:
    c = env.chunks[y, x]
    return {
        "A": float(c.A),
        "M": float(c.M),
        "D": float(c.D),
        "B": float(c.B),
        "S": float(c.S),
        "resource": float(c.resource),
    }


def reward_components(env: UTDParallelEnv, agent_id: str, action: int,
                      pre_D: float, pre_A: float) -> Dict[str, float]:
    """Mirror _compute_rewards_after_substrate components without mutating rewards."""
    agent = env._agent_states[agent_id]
    x, y = agent.pos
    chunk = env.chunks[y, x]
    cfg = env.config
    resource_reward = cfg.reward_resource * cfg.harvest_yield if action == Action.HARVEST else 0.0
    delta_D = chunk.D - pre_D
    degradation = max(0.0, delta_D)
    degradation_penalty = cfg.reward_degradation * degradation
    survival_bonus = cfg.reward_survival
    recovery_bonus = 0.0
    if chunk.A < 0.01 and chunk.M > 0.1:
        recovery_bonus = cfg.reward_recovery * chunk.M
    total = resource_reward + degradation_penalty + survival_bonus + recovery_bonus
    return {
        "resource_reward": resource_reward,
        "degradation_delta_D": delta_D,
        "degradation": degradation,
        "degradation_penalty": degradation_penalty,
        "survival_bonus": survival_bonus,
        "recovery_bonus": recovery_bonus,
        "total": total,
    }


def step_pair(env: UTDParallelEnv, a0: int, a1: int):
    return env.step({"agent_0": a0, "agent_1": a1})


def run_cross_agent(
    condition: str,
    n_harvest_a: int,
    persistence_rest: int,
    seed: int = 0,
    m_ablation: bool = False,
    equalize_resource_before_b: bool = False,
    target_resource: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Treatment/control/ablation protocol on shared V0_PRODUCTION env.

    agent_0 = Agent A spawn (0, 2); agent_1 = Agent B spawn (2, 2).
    Target chunk = (0, 2).

    Sequence (identical timing across conditions):
      1) A: HARVEST × n_harvest_a (or REST if n_harvest_a==0), B: REST
      2) A: MOVE_N × 2 → (0,0); B: REST × 2
      3) both REST × persistence_rest
      4) B: MOVE_W × 2 → (0,2); A: REST × 2
      5) optional M-ablation / resource equalization (harness-only)
      6) B: HARVEST; A: REST
    """
    assert condition in ("treatment", "control", "m_ablation", "resource_matched")
    env = make_env(seed=seed)
    obs, infos = env.reset(seed=seed)

    target = (0, 2)
    timeline: List[Dict[str, Any]] = []

    def snap(tag: str, extra: Optional[Dict] = None):
        ax, ay = env._agent_states["agent_0"].pos
        bx, by = env._agent_states["agent_1"].pos
        row = {
            "tag": tag,
            "step": env.current_step,
            "A_pos": [ax, ay],
            "B_pos": [bx, by],
            "target_chunk": chunk_dict(env, *target),
            "B_local_chunk": chunk_dict(env, bx, by),
            "obs_B": obs["agent_1"].astype(float).tolist() if "agent_1" in obs else None,
        }
        if extra:
            row.update(extra)
        timeline.append(row)

    snap("init")

    # --- Phase: Agent A preparation ---
    for i in range(n_harvest_a):
        a_act = Action.HARVEST
        obs, rewards, terms, truncs, infos = step_pair(env, a_act, Action.REST)
        snap(f"A_harvest_{i+1}", {"rewards": {k: float(v) for k, v in rewards.items()}})

    # If control with fewer harvests is encoded as n_harvest_a, done.
    # Matched length padding: none — 5 vs 6 differ by one step intentionally;
    # we keep timing of later phases identical by not padding harvest phase.
    # Document length difference as a confound; M-ablation isolates M.

    # --- Departure: A moves north twice to (0,0) ---
    for i in range(2):
        obs, rewards, terms, truncs, infos = step_pair(env, Action.MOVE_N, Action.REST)
        snap(f"A_depart_{i+1}")

    # --- Persistence REST ---
    for i in range(persistence_rest):
        obs, rewards, terms, truncs, infos = step_pair(env, Action.REST, Action.REST)
        snap(f"persist_rest_{i+1}")

    # --- B approaches: MOVE_W twice (2,2) → (1,2) → (0,2) ---
    for i in range(2):
        obs, rewards, terms, truncs, infos = step_pair(env, Action.REST, Action.MOVE_W)
        snap(f"B_approach_{i+1}")

    # Confirm B on target
    assert env._agent_states["agent_1"].pos == target, env._agent_states["agent_1"].pos
    assert env._agent_states["agent_0"].pos == (0, 0), env._agent_states["agent_0"].pos

    exposure = chunk_dict(env, *target)
    obs_B_before = obs["agent_1"].astype(np.float64).copy()

    # --- Harness interventions (not production modifications) ---
    intervention_log = {"m_ablation": False, "resource_equalized": False}
    if m_ablation:
        # Disable M only: zero M on target chunk, preserve A,D,B,S,resource.
        c = env.chunks[target[1], target[0]]
        intervention_log = {
            "m_ablation": True,
            "M_before_ablation": float(c.M),
            "M_after_ablation": 0.0,
            "preserved": {
                "A": float(c.A), "D": float(c.D), "B": float(c.B),
                "S": float(c.S), "resource": float(c.resource),
            },
        }
        env.chunks[target[1], target[0]] = ChunkState(
            A=c.A, M=0.0, D=c.D, B=c.B, S=c.S,
            resource=c.resource, external_input=c.external_input,
        )
        # Refresh observation after intervention
        obs["agent_1"] = env._get_obs(env._agent_states["agent_1"])
        obs_B_before = obs["agent_1"].astype(np.float64).copy()
        exposure = chunk_dict(env, *target)

    if equalize_resource_before_b:
        assert target_resource is not None
        c = env.chunks[target[1], target[0]]
        intervention_log["resource_equalized"] = True
        intervention_log["resource_before"] = float(c.resource)
        intervention_log["resource_after"] = float(target_resource)
        env.chunks[target[1], target[0]] = ChunkState(
            A=c.A, M=c.M, D=c.D, B=c.B, S=c.S,
            resource=float(target_resource), external_input=c.external_input,
        )
        obs["agent_1"] = env._get_obs(env._agent_states["agent_1"])
        obs_B_before = obs["agent_1"].astype(np.float64).copy()
        exposure = chunk_dict(env, *target)

    snap("B_exposure_pre_harvest", {"intervention": intervention_log})

    # --- Agent B HARVEST probe ---
    pre_D = env.chunks[target[1], target[0]].D
    pre_A = env.chunks[target[1], target[0]].A
    pre_state = chunk_dict(env, *target)
    obs, rewards, terms, truncs, infos = step_pair(env, Action.REST, Action.HARVEST)
    post_state = chunk_dict(env, *target)
    comps = reward_components(env, "agent_1", Action.HARVEST, pre_D, pre_A)
    obs_B_after = obs["agent_1"].astype(np.float64).copy()

    snap("B_after_harvest", {
        "reward_B_env": float(rewards["agent_1"]),
        "reward_components": comps,
        "infos_B": {k: float(v) if isinstance(v, (int, float, np.floating)) else v
                    for k, v in infos.get("agent_1", {}).items()},
    })

    delta_state = {k: post_state[k] - pre_state[k] for k in pre_state}

    return {
        "condition": condition,
        "n_harvest_a": n_harvest_a,
        "persistence_rest": persistence_rest,
        "seed": seed,
        "m_ablation": m_ablation,
        "equalize_resource_before_b": equalize_resource_before_b,
        "intervention": intervention_log,
        "exposure_pre_B_harvest": exposure,
        "obs_B_before_harvest": obs_B_before.tolist(),
        "obs_B_after_harvest": obs_B_after.tolist(),
        "pre_B_harvest_state": pre_state,
        "post_B_harvest_state": post_state,
        "delta_B_harvest_state": delta_state,
        "reward_B": float(rewards["agent_1"]),
        "reward_components_B": comps,
        "timeline_len": len(timeline),
        "timeline": timeline,
    }


def diff_dicts(a: Dict[str, float], b: Dict[str, float]) -> Dict[str, float]:
    keys = sorted(set(a) | set(b))
    return {k: float(a.get(k, 0.0) - b.get(k, 0.0)) for k in keys}


def compare_runs(treat: Dict, control: Dict, label: str) -> Dict[str, Any]:
    state_tc = diff_dicts(treat["pre_B_harvest_state"], control["pre_B_harvest_state"])
    delta_tc = diff_dicts(treat["delta_B_harvest_state"], control["delta_B_harvest_state"])
    post_tc = diff_dicts(treat["post_B_harvest_state"], control["post_B_harvest_state"])
    obs_tc = (
        np.asarray(treat["obs_B_before_harvest"], dtype=np.float64)
        - np.asarray(control["obs_B_before_harvest"], dtype=np.float64)
    )
    reward_tc = treat["reward_B"] - control["reward_B"]
    rc_t = treat["reward_components_B"]
    rc_c = control["reward_components_B"]
    reward_comp_tc = {k: rc_t[k] - rc_c[k] for k in rc_t}
    return {
        "label": label,
        "exposure_state_TC": state_tc,
        "B_transition_delta_TC": delta_tc,
        "post_state_TC": post_tc,
        "obs_B_before_harvest_TC": obs_tc.tolist(),
        "obs_B_before_max_abs_TC": float(np.max(np.abs(obs_tc))),
        "reward_TC": reward_tc,
        "reward_components_TC": reward_comp_tc,
        "max_abs_exposure_state_TC": max(abs(v) for v in state_tc.values()),
        "max_abs_transition_delta_TC": max(abs(v) for v in delta_tc.values()),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    git_commit = os.popen(
        f"git -C {ROOT} rev-parse HEAD"
    ).read().strip()
    git_short = git_commit[:7]

    # Source hashes
    sim_path = Path(_IMPORTED_SIMULATOR_ABS_PATH)
    env_path = MATHSIM / "utd_marl_env.py"
    source_map = {
        "authority_for_experiment": "Python V0_PRODUCTION (MARL freeze)",
        "java_production_executed": False,
        "java_limitation": (
            "Java SubstrateState.applyUnifiedFieldStep multiplies formation by "
            "memoryFormationGate requiring ~10s qualification + 5s ramp at A>=0.02. "
            "Python V0_PRODUCTION step() has no timer/gate; formation is immediate when "
            "pre-step A > 0.02. This experiment verifies the frozen MARL pipeline, not "
            "Minecraft/Java runtime."
        ),
        "commit": git_commit,
        "files": {
            "utd_substrate_sim.py": {
                "path": str(sim_path),
                "sha256": sha256_file(sim_path),
                "functions": {
                    "make_params": "variant V0_PRODUCTION",
                    "step": "L208-338 M formation uses pre-step A vs threshold 0.02",
                },
            },
            "utd_marl_env.py": {
                "path": str(env_path),
                "sha256": sha256_file(env_path),
                "functions": {
                    "UTDParallelEnv.step": "actions → external_input → _step_substrate → rewards → obs",
                    "_apply_actions_resources": "HARVEST adds impulse 0.042; REST no-op",
                    "_step_substrate": "transport then step() then clamp/swap",
                    "_compute_rewards_after_substrate": "resource/degradation/survival/recovery",
                    "_get_obs": "local 6 + neighbors 24 + pos 2",
                },
            },
        },
        "M_formation": {
            "threshold": 0.02,
            "uses": "pre-transition A",
            "strictly_greater": True,
            "equation": "activationDrive=max(0,A-0.02); formation if drive>0",
        },
        "shared_substrate": True,
        "agent_timing": "PettingZoo parallel; both agents act same env step; shared chunk state after swap",
    }

    # Phase 1
    five = run_harvest_sequence_single_cell(5)
    six = run_harvest_sequence_single_cell(6)
    phase1 = {
        "five_harvest": five,
        "six_harvest": six,
        "summary": {
            "five_final_A": five["final"]["A"],
            "five_final_M": five["final"]["M"],
            "five_formation_ever": five["M_ever_nonzero"],
            "six_final_A": six["final"]["A"],
            "six_final_M": six["final"]["M"],
            "six_formation_ever": six["M_ever_nonzero"],
            "six_first_formation_harvest": six["first_formation_harvest"],
            "reported_pre_A_after_4_for_harvest5": five["records"][4]["pre"]["A"],
            "reported_pre_A_for_harvest6": six["records"][5]["pre"]["A"],
        },
    }

    # Phase 2
    phase2 = {
        "rest_5": run_persistence_after_six(5),
        "rest_10": run_persistence_after_six(10),
        "rest_50": run_persistence_after_six(50),
    }

    # Numerical sensitivity
    sens = numerical_sensitivity()
    floor = sens["operational_detection_floor"]
    legacy = sens["legacy_detection_floor"]

    # Phase 3/4 — env paired experiments
    # Primary persistence interval: 5 REST (Stage D style), plus τ=0 and τ=10
    paired_results = []
    seeds = [0, 1, 2, 3, 4]

    for tau in (0, 5, 10):
        for seed in seeds:
            treat = run_cross_agent("treatment", n_harvest_a=6, persistence_rest=tau, seed=seed)
            ctrl5 = run_cross_agent("control", n_harvest_a=5, persistence_rest=tau, seed=seed)
            # Matched-length non-M control: 5 harvests only (M=0); also REST-only baseline
            ctrl0 = run_cross_agent("control", n_harvest_a=0, persistence_rest=tau, seed=seed)
            abl = run_cross_agent(
                "m_ablation", n_harvest_a=6, persistence_rest=tau, seed=seed, m_ablation=True
            )
            # Resource-matched treatment vs control5: equalize to control exposure resource
            res_match_level = ctrl5["exposure_pre_B_harvest"]["resource"]
            treat_res = run_cross_agent(
                "resource_matched",
                n_harvest_a=6,
                persistence_rest=tau,
                seed=seed,
                equalize_resource_before_b=True,
                target_resource=res_match_level,
            )
            ctrl5_res = run_cross_agent(
                "resource_matched",
                n_harvest_a=5,
                persistence_rest=tau,
                seed=seed,
                equalize_resource_before_b=True,
                target_resource=res_match_level,
            )

            cmp_t_c5 = compare_runs(treat, ctrl5, "treatment_vs_5harvest")
            cmp_t_c0 = compare_runs(treat, ctrl0, "treatment_vs_0harvest")
            cmp_t_abl = compare_runs(treat, abl, "treatment_vs_m_ablation")
            cmp_abl_c5 = compare_runs(abl, ctrl5, "m_ablation_vs_5harvest")
            cmp_res = compare_runs(treat_res, ctrl5_res, "resource_matched_6_vs_5")

            paired_results.append({
                "tau": tau,
                "seed": seed,
                "treatment": {
                    "exposure": treat["exposure_pre_B_harvest"],
                    "delta": treat["delta_B_harvest_state"],
                    "reward": treat["reward_B"],
                    "reward_components": treat["reward_components_B"],
                    "obs_before": treat["obs_B_before_harvest"],
                },
                "control_5": {
                    "exposure": ctrl5["exposure_pre_B_harvest"],
                    "delta": ctrl5["delta_B_harvest_state"],
                    "reward": ctrl5["reward_B"],
                    "reward_components": ctrl5["reward_components_B"],
                    "obs_before": ctrl5["obs_B_before_harvest"],
                },
                "control_0": {
                    "exposure": ctrl0["exposure_pre_B_harvest"],
                    "delta": ctrl0["delta_B_harvest_state"],
                    "reward": ctrl0["reward_B"],
                    "reward_components": ctrl0["reward_components_B"],
                },
                "m_ablation": {
                    "exposure": abl["exposure_pre_B_harvest"],
                    "delta": abl["delta_B_harvest_state"],
                    "reward": abl["reward_B"],
                    "reward_components": abl["reward_components_B"],
                    "intervention": abl["intervention"],
                },
                "comparisons": {
                    "treatment_vs_5harvest": cmp_t_c5,
                    "treatment_vs_0harvest": cmp_t_c0,
                    "treatment_vs_m_ablation": cmp_t_abl,
                    "m_ablation_vs_5harvest": cmp_abl_c5,
                    "resource_matched_6_vs_5": cmp_res,
                },
                # Full timelines only for seed 0 to limit size
                "full_treatment_timeline": treat["timeline"] if seed == 0 else None,
                "full_control5_timeline": ctrl5["timeline"] if seed == 0 else None,
                "full_ablation_timeline": abl["timeline"] if seed == 0 else None,
            })

    # Aggregate over seeds (deterministic → expect identical)
    def agg_for(tau: int, cmp_key: str) -> Dict[str, Any]:
        rows = [r for r in paired_results if r["tau"] == tau]
        reward_tcs = [r["comparisons"][cmp_key]["reward_TC"] for r in rows]
        max_exp = [r["comparisons"][cmp_key]["max_abs_exposure_state_TC"] for r in rows]
        max_delta = [r["comparisons"][cmp_key]["max_abs_transition_delta_TC"] for r in rows]
        max_obs = [r["comparisons"][cmp_key]["obs_B_before_max_abs_TC"] for r in rows]
        # exposure M specifically
        m_exp = [r["comparisons"][cmp_key]["exposure_state_TC"].get("M", 0.0) for r in rows]
        return {
            "n": len(rows),
            "reward_TC_mean": float(np.mean(reward_tcs)),
            "reward_TC_std": float(np.std(reward_tcs)),
            "reward_TC_all_equal": all(x == reward_tcs[0] for x in reward_tcs),
            "max_abs_exposure_TC_mean": float(np.mean(max_exp)),
            "max_abs_transition_delta_TC_mean": float(np.mean(max_delta)),
            "max_abs_obs_TC_mean": float(np.mean(max_obs)),
            "exposure_M_TC_mean": float(np.mean(m_exp)),
            "exceeds_operational_floor_exposure": float(np.mean(max_exp)) > floor,
            "exceeds_legacy_0_0001_exposure": float(np.mean(max_exp)) > legacy,
            "exceeds_operational_floor_reward": abs(float(np.mean(reward_tcs))) > floor,
            "exceeds_legacy_0_0001_reward": abs(float(np.mean(reward_tcs))) > legacy,
            "example_comparison": rows[0]["comparisons"][cmp_key],
            "example_treatment_exposure": rows[0]["treatment"]["exposure"],
            "example_control_exposure": rows[0]["control_5"]["exposure"] if "5" in cmp_key or cmp_key.endswith("5harvest") else rows[0].get("control_0", {}).get("exposure"),
        }

    aggregates = {}
    for tau in (0, 5, 10):
        aggregates[f"tau_{tau}"] = {
            "treatment_vs_5harvest": agg_for(tau, "treatment_vs_5harvest"),
            "treatment_vs_0harvest": agg_for(tau, "treatment_vs_0harvest"),
            "treatment_vs_m_ablation": agg_for(tau, "treatment_vs_m_ablation"),
            "m_ablation_vs_5harvest": agg_for(tau, "m_ablation_vs_5harvest"),
            "resource_matched_6_vs_5": agg_for(tau, "resource_matched_6_vs_5"),
        }

    # Outcome classification logic
    six_forms = phase1["summary"]["six_formation_ever"] and phase1["summary"]["six_final_M"] > 0
    five_forms = phase1["summary"]["five_formation_ever"]
    persists = phase2["rest_5"]["M_survives_all_rest"] and phase2["rest_5"]["final_after_rest"]["M"] > 0

    # Agent B encounter: M at exposure for tau=5 treatment
    ex_m = aggregates["tau_5"]["treatment_vs_5harvest"]["example_treatment_exposure"]["M"]
    b_encounters_m = ex_m > floor

    # Influence: any meaningful TC in transition/reward/obs beyond non-M confounds
    # Use treatment vs m_ablation for M-specific causality; treatment vs 5harvest for overall
    t_vs_abl = aggregates["tau_5"]["treatment_vs_m_ablation"]
    t_vs_5 = aggregates["tau_5"]["treatment_vs_5harvest"]
    abl_vs_5 = aggregates["tau_5"]["m_ablation_vs_5harvest"]

    # M-ablation comparison: exclude M channel itself (differs by construction).
    exp_tc = t_vs_abl["example_comparison"]["exposure_state_TC"]
    exp_tc_non_m = {k: v for k, v in exp_tc.items() if k != "M"}
    non_m_exposure_effect = (
        max(abs(v) for v in exp_tc_non_m.values()) > legacy if exp_tc_non_m else False
    )
    # Criterion 5: does ablating M remove/reduce the treatment vs control-5 effect?
    r_t5 = t_vs_5["reward_TC_mean"]
    r_a5 = abl_vs_5["reward_TC_mean"]
    r_ta = t_vs_abl["reward_TC_mean"]
    d_t5 = t_vs_5["max_abs_transition_delta_TC_mean"]
    d_a5 = abl_vs_5["max_abs_transition_delta_TC_mean"]
    d_ta = t_vs_abl["max_abs_transition_delta_TC_mean"]
    ablation_reduces_reward = abs(r_t5) > legacy and abs(r_a5) < 0.5 * abs(r_t5)
    ablation_reduces_transition = d_t5 > legacy and d_a5 < 0.5 * d_t5
    m_specific_reward = abs(r_ta) > legacy
    m_specific_transition = d_ta > legacy
    obs_tc = np.asarray(t_vs_abl["example_comparison"]["obs_B_before_harvest_TC"])
    obs_effect_non_m = False
    if len(obs_tc) >= 6:
        mask = np.ones_like(obs_tc, dtype=bool)
        mask[1] = False  # exclude local M
        obs_effect_non_m = float(np.max(np.abs(obs_tc[mask]))) > legacy

    # Actionable M causality requires ablation to cut the TC effect, or
    # M-specific reward/transition/non-M-obs above the experimental floor.
    m_causal_influence = (
        ablation_reduces_reward
        or ablation_reduces_transition
        or m_specific_reward
        or m_specific_transition
        or non_m_exposure_effect
        or obs_effect_non_m
    )

    overall_tc_nonzero = (
        t_vs_5["max_abs_exposure_TC_mean"] > legacy
        or abs(t_vs_5["reward_TC_mean"]) > legacy
        or t_vs_5["max_abs_transition_delta_TC_mean"] > legacy
        or t_vs_5["max_abs_obs_TC_mean"] > legacy
    )

    # Classify (Outcome E requires criterion 5: ablation-sensitive actionable effect)
    if not six_forms:
        outcome = "A"
        outcome_text = "M does not form"
    elif not persists or not b_encounters_m:
        outcome = "B"
        outcome_text = "M forms but does not persist"
    elif not overall_tc_nonzero:
        outcome = "C"
        outcome_text = "M persists but does not influence Agent B"
    elif overall_tc_nonzero and not m_causal_influence:
        outcome = "D"
        outcome_text = "Agent B is influenced, but M is not causal"
    else:
        outcome = "E"
        outcome_text = "M-mediated cross-agent influence is demonstrated"

    transition_effect = m_specific_transition
    reward_effect = m_specific_reward

    research_answers = {
        "1_forms_M_after_six": bool(six_forms),
        "2_M_persists_after_A_stops": bool(persists),
        "3_B_encounters_resulting_state": bool(b_encounters_m),
        "4_B_outcome_measurably_changes": bool(overall_tc_nonzero),
        "5_effect_specifically_depends_on_M": bool(m_causal_influence),
        "6_functional_cross_agent_environmental_memory": bool(outcome == "E"),
        "7_next_research_decision": None,  # filled below
    }

    if outcome == "E":
        next_decision = (
            "Investigate whether agents can learn to exploit the demonstrated "
            "M-mediated pathway (learning experiment now justified)."
        )
    elif outcome == "A":
        next_decision = (
            "Do not treat the six-harvest threshold calculation as evidence of M formation "
            "in this implementation; resolve report vs transition discrepancy before any "
            "M-mediated claims."
        )
    elif outcome == "B":
        next_decision = (
            "Formation exists in the Python V0 pipeline but persistence-to-encounter failed; "
            "do not claim cross-agent M memory. Focus on the failed persistence link only."
        )
    elif outcome == "C":
        next_decision = (
            "M forms and persists to encounter, but produces no actionable influence on Agent B "
            "under tested probes. The failed link is functional coupling / action dominance, "
            "not formation. Do not proceed to learning experiments on this pathway."
        )
    else:  # D
        next_decision = (
            "The failed causal link is M→consequence coupling under Agent B interaction, not "
            "M formation. Treatment–control differences (6 vs 5 harvest) are explained by "
            "non-M confounds (A/D/B/resource); M-ablation leaves those differences intact. "
            "Do not attribute cross-agent effects to M; do not launch a learning experiment "
            "on this pathway."
        )
    research_answers["7_next_research_decision"] = next_decision

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit,
        "git_short": git_short,
        "elapsed_sec": time.time() - t0,
        "outcome": outcome,
        "outcome_text": outcome_text,
        "phase1_summary": phase1["summary"],
        "phase2_M_after_5_rest": phase2["rest_5"]["final_after_rest"],
        "phase2_M_after_50_rest": phase2["rest_50"]["final_after_rest"],
        "sensitivity": sens,
        "aggregates_tau5": aggregates["tau_5"],
        "research_answers": research_answers,
        "m_causal_influence_detail": {
            "non_m_exposure_effect": non_m_exposure_effect,
            "transition_effect": transition_effect,
            "reward_effect": reward_effect,
            "obs_effect_non_m": obs_effect_non_m,
            "exposure_TC_treatment_vs_ablation": exp_tc,
            "exposure_TC_non_M": exp_tc_non_m,
        },
    }

    # Write artifacts
    hashes = {}
    hashes["source_map.json"] = fdump(source_map, RAW / "source_map.json")
    hashes["phase1_threshold.json"] = fdump(phase1, RAW / "phase1_threshold.json")
    hashes["phase2_persistence.json"] = fdump(phase2, RAW / "phase2_persistence.json")
    hashes["phase3_paired_trials.json"] = fdump(paired_results, RAW / "phase3_paired_trials.json")
    hashes["phase4_aggregates.json"] = fdump(aggregates, RAW / "phase4_aggregates.json")
    hashes["numerical_sensitivity.json"] = fdump(sens, RAW / "numerical_sensitivity.json")
    hashes["summary.json"] = fdump(summary, PROCESSED / "summary.json")

    manifest = {
        "experiment": "workstream_D_reproduce_decisive_m",
        "commit": git_commit,
        "simulator_path": str(sim_path),
        "simulator_sha256": source_map["files"]["utd_substrate_sim.py"]["sha256"],
        "env_sha256": source_map["files"]["utd_marl_env.py"]["sha256"],
        "artifact_sha256": hashes,
        "python": sys.version,
        "numpy": np.__version__,
        "outcome": outcome,
    }
    hashes["manifest.json"] = fdump(manifest, OUT / "manifest.json")
    # rewrite manifest with self hash omitted inconsistency — store final
    manifest["artifact_sha256"] = hashes
    fdump(manifest, OUT / "manifest.json")

    print(json.dumps({
        "outcome": outcome,
        "outcome_text": outcome_text,
        "six_M": phase1["summary"]["six_final_M"],
        "five_M": phase1["summary"]["five_final_M"],
        "M_after_5_rest": phase2["rest_5"]["final_after_rest"]["M"],
        "research_answers": research_answers,
        "elapsed_sec": summary["elapsed_sec"],
    }, indent=2))


if __name__ == "__main__":
    main()
