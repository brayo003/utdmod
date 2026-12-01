#!/usr/bin/env python3
"""
Workstream D — SEPARATE diagnostic ablation harness.

Does NOT overwrite MILESTONE_9. Distinguishes two ablation semantics:

  (1) Initial M-state ablation  — zero M once at B exposure (original decisive-M design)
  (2) Continuous M-pathway ablation — keep M=0 and/or block formation every step
      through Agent B approach + harvest, to test whether M reforms while A>0.02

Also probes mid-transition reformation after a one-shot zero.
"""

from __future__ import annotations

import hashlib
import json
import sys
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
MATHSIM = Path(__file__).resolve().parents[3]
SIM_LAB = MATHSIM.parent
OUT = Path(__file__).resolve().parents[1]
RAW = OUT / "raw_data" / "continuous_ablation"
PROCESSED = OUT / "processed_data" / "continuous_ablation"

sys.path.insert(0, str(SIM_LAB))
sys.path.insert(0, str(MATHSIM))

from utd_substrate_sim import make_params, step  # noqa: E402
from utd_marl_env import (  # noqa: E402
    Action,
    ChunkState,
    UTDEnvConfig,
    UTDParallelEnv,
)

IMPULSE = 0.042
THRESH = 0.02
LEGACY = 1e-4


def fdump(obj: Any, path: Path) -> str:
    text = json.dumps(obj, indent=2, sort_keys=True, default=_jd)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return hashlib.sha256(text.encode()).hexdigest()


def _jd(o: Any):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def make_env(seed: int = 0) -> UTDParallelEnv:
    cfg = UTDEnvConfig(
        grid_size=(4, 4),
        n_agents=2,
        variant="V0_PRODUCTION",
        max_steps=500,
        impulse_magnitude=IMPULSE,
        seed=seed,
        terminate_on_depletion=False,
    )
    return UTDParallelEnv(cfg)


def chunk_dict(env: UTDParallelEnv, x: int, y: int) -> Dict[str, float]:
    c = env.chunks[y, x]
    return {
        "A": float(c.A), "M": float(c.M), "D": float(c.D),
        "B": float(c.B), "S": float(c.S), "resource": float(c.resource),
    }


def set_chunk_M(env: UTDParallelEnv, xy: Tuple[int, int], M: float) -> None:
    x, y = xy
    c = env.chunks[y, x]
    env.chunks[y, x] = ChunkState(
        A=c.A, M=float(M), D=c.D, B=c.B, S=c.S,
        resource=c.resource, external_input=c.external_input,
    )


def force_zero_M_everywhere(env: UTDParallelEnv) -> None:
    h, w = env.chunks.shape
    for y in range(h):
        for x in range(w):
            set_chunk_M(env, (x, y), 0.0)


def prepare_to_exposure(
    env: UTDParallelEnv,
    n_harvest_a: int,
    persistence_rest: int,
    continuous_zero_m: bool = False,
) -> Dict[str, Any]:
    """Run protocol through B arrival on target. Optionally zero M every step after prep."""
    target = (0, 2)
    obs, infos = env.reset(seed=env.config.seed)
    m_trace: List[Dict[str, Any]] = []

    def note(tag: str):
        m_trace.append({
            "tag": tag,
            "step": env.current_step,
            "target": chunk_dict(env, *target),
            "A_above_thresh": chunk_dict(env, *target)["A"] > THRESH,
        })

    note("init")
    for i in range(n_harvest_a):
        obs, *_ = env.step({"agent_0": Action.HARVEST, "agent_1": Action.REST})
        if continuous_zero_m:
            force_zero_M_everywhere(env)
        note(f"A_harvest_{i+1}")

    for i in range(2):
        obs, *_ = env.step({"agent_0": Action.MOVE_N, "agent_1": Action.REST})
        if continuous_zero_m:
            force_zero_M_everywhere(env)
        note(f"A_depart_{i+1}")

    for i in range(persistence_rest):
        obs, *_ = env.step({"agent_0": Action.REST, "agent_1": Action.REST})
        if continuous_zero_m:
            force_zero_M_everywhere(env)
        note(f"persist_rest_{i+1}")

    for i in range(2):
        obs, *_ = env.step({"agent_0": Action.REST, "agent_1": Action.MOVE_W})
        if continuous_zero_m:
            force_zero_M_everywhere(env)
        note(f"B_approach_{i+1}")

    assert env._agent_states["agent_1"].pos == target
    return {"obs": obs, "m_trace": m_trace, "target": target}


def single_cell_formation_after_zero() -> Dict[str, Any]:
    """After 6 harvest + 5 rest, zero M, then one step with external=0 and with impulse."""
    p = make_params("V0_PRODUCTION")
    A = M = D = B = S = 0.0
    for _ in range(6):
        A, M, D, B, S = step(A, M, D, B, S, IMPULSE, p)
    for _ in range(5):
        A, M, D, B, S = step(A, M, D, B, S, 0.0, p)
    before = {"A": A, "M": M, "D": D, "B": B, "S": S}
    M_zeroed = 0.0
    A_r, M_r, D_r, B_r, S_r = step(A, M_zeroed, D, B, S, 0.0, p)
    after_rest = {"A": A_r, "M": M_r, "D": D_r, "B": B_r, "S": S_r}
    A_h, M_h, D_h, B_h, S_h = step(A, M_zeroed, D, B, S, IMPULSE, p)
    after_harvest = {"A": A_h, "M": M_h, "D": D_h, "B": B_h, "S": S_h}
    return {
        "state_before_zero": before,
        "A_above_threshold_at_zero": before["A"] > THRESH,
        "after_one_REST_from_M0": after_rest,
        "M_reformed_on_REST": after_rest["M"] > 0.0,
        "after_one_HARVEST_from_M0": after_harvest,
        "M_reformed_on_HARVEST": after_harvest["M"] > 0.0,
        "interpretation": (
            "If A_pre > 0.02, zeroing M does not block formation on the next step; "
            "M reforms via the normal saturation pathway. One-shot M-state ablation "
            "is therefore NOT continuous pathway ablation."
        ),
    }


def run_ablation_variants(tau: int = 5, seed: int = 0) -> Dict[str, Any]:
    target = (0, 2)
    results: Dict[str, Any] = {}

    # --- Treatment (no ablation) ---
    env = make_env(seed)
    prep = prepare_to_exposure(env, 6, tau, continuous_zero_m=False)
    exposure = chunk_dict(env, *target)
    pre = chunk_dict(env, *target)
    obs, rewards, *_ = env.step({"agent_0": Action.REST, "agent_1": Action.HARVEST})
    post = chunk_dict(env, *target)
    results["treatment"] = {
        "exposure": exposure,
        "pre": pre,
        "post": post,
        "delta": {k: post[k] - pre[k] for k in pre},
        "reward_B": float(rewards["agent_1"]),
        "M_at_exposure": exposure["M"],
        "M_after_B_harvest": post["M"],
    }

    # --- (1) Initial M-state ablation (original semantics) ---
    env = make_env(seed)
    prep = prepare_to_exposure(env, 6, tau, continuous_zero_m=False)
    M_before = chunk_dict(env, *target)["M"]
    set_chunk_M(env, target, 0.0)
    exposure = chunk_dict(env, *target)
    pre = chunk_dict(env, *target)
    obs, rewards, *_ = env.step({"agent_0": Action.REST, "agent_1": Action.HARVEST})
    post = chunk_dict(env, *target)
    results["initial_m_state_ablation"] = {
        "semantics": "zero M once immediately before B HARVEST; A/D/B/S/resource preserved",
        "M_before_ablation": M_before,
        "exposure_after_ablation": exposure,
        "pre": pre,
        "post": post,
        "delta": {k: post[k] - pre[k] for k in pre},
        "reward_B": float(rewards["agent_1"]),
        "M_reformed_during_B_harvest_transition": post["M"] > 0.0,
        "M_after_B_harvest": post["M"],
        "matches_original_decisive_m_ablation": True,
    }

    # --- (2a) Continuous M-state zeroing through approach + harvest ---
    env = make_env(seed)
    prep = prepare_to_exposure(env, 6, tau, continuous_zero_m=True)
    # ensure zero at exposure
    force_zero_M_everywhere(env)
    exposure = chunk_dict(env, *target)
    pre = chunk_dict(env, *target)
    obs, rewards, *_ = env.step({"agent_0": Action.REST, "agent_1": Action.HARVEST})
    # continuous: zero again after substrate would have formed M — but reward already computed
    # For pathway continuity we also need pre-step M=0 which we have; post may reform.
    post_before_force = chunk_dict(env, *target)
    force_zero_M_everywhere(env)
    post_forced = chunk_dict(env, *target)
    results["continuous_m_state_zeroing"] = {
        "semantics": (
            "Force M=0 after every env step from harvest prep through B approach; "
            "B HARVEST starts from M=0. Post-harvest M may still reform within the step."
        ),
        "exposure": exposure,
        "max_M_during_prep_trace": max(t["target"]["M"] for t in prep["m_trace"]),
        "pre": pre,
        "post_before_poststep_force": post_before_force,
        "post_after_force": post_forced,
        "delta_within_B_harvest_step": {
            k: post_before_force[k] - pre[k] for k in pre
        },
        "reward_B": float(rewards["agent_1"]),
        "M_reformed_within_B_harvest_step": post_before_force["M"] > 0.0,
        "M_formed_during_prep_despite_zeroing": any(
            t["target"]["M"] > 0.0 for t in prep["m_trace"]
        ),
        # Note: zeroing AFTER step means formation can briefly exist mid-step internals
        # but committed state for next step is 0. Trace records post-force committed M.
        "prep_trace_M_series": [t["target"]["M"] for t in prep["m_trace"]],
    }

    # --- (2b) Continuous formation-pathway block (instrumented single-cell + env hybrid) ---
    # Block by repeatedly zeroing M AND verifying formation would occur from A alone.
    # True pathway block would require editing step(); harness instead compares
    # treatment vs initial ablation vs a synthetic "M clamped to 0 in reward/obs only"
    # and reports reformation magnitude as the residual pathway effect.
    p = make_params("V0_PRODUCTION")
    A = M = D = B = S = 0.0
    for _ in range(6):
        A, M, D, B, S = step(A, M, D, B, S, IMPULSE, p)
    for _ in range(tau):
        A, M, D, B, S = step(A, M, D, B, S, 0.0, p)
    # Simulate continuous pathway ablation: each step start with M=0, allow natural dM
    pathway_series = []
    A2, M2, D2, B2, S2 = A, 0.0, D, B, S
    for i in range(10):
        A2, M_formed, D2, B2, S2 = step(A2, 0.0, D2, B2, S2, 0.0, p)
        pathway_series.append({"i": i + 1, "A": A2, "M_formed_this_step": M_formed, "D": D2})
        # continuous pathway ablation: discard formed M before next step
        M2 = 0.0
        # keep A,D,B,S evolving with the step that used M=0 at start
        # (already have A2..S2 from that step)

    results["continuous_formation_pathway_probe"] = {
        "semantics": (
            "Each REST step begins with M=0; natural formation runs; formed M is discarded "
            "before the next step. Measures per-step M reformation while A stays above threshold."
        ),
        "state_at_start": {"A": A, "M": M, "D": D, "B": B, "S": S},
        "per_step_reformation": pathway_series,
        "any_reformation": any(r["M_formed_this_step"] > 0.0 for r in pathway_series),
        "max_per_step_M": max(r["M_formed_this_step"] for r in pathway_series),
    }

    # Compare rewards: treatment vs initial ablation (should match original)
    results["comparisons"] = {
        "treatment_vs_initial_ablation_reward_TC": (
            results["treatment"]["reward_B"] - results["initial_m_state_ablation"]["reward_B"]
        ),
        "treatment_vs_continuous_zero_reward_TC": (
            results["treatment"]["reward_B"] - results["continuous_m_state_zeroing"]["reward_B"]
        ),
        "initial_ablation_M_reformed": results["initial_m_state_ablation"][
            "M_reformed_during_B_harvest_transition"
        ],
        "continuous_zero_M_reformed_in_harvest_step": results["continuous_m_state_zeroing"][
            "M_reformed_within_B_harvest_step"
        ],
        "legacy_floor": LEGACY,
        "reward_TC_exceeds_legacy_treatment_vs_initial": abs(
            results["treatment"]["reward_B"] - results["initial_m_state_ablation"]["reward_B"]
        ) > LEGACY,
    }
    return results


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    single = single_cell_formation_after_zero()
    variants = {f"tau_{tau}": run_ablation_variants(tau=tau, seed=0) for tau in (0, 5, 10)}

    # Control-5 contamination check: does M form in 5-harvest during delay?
    contamination = {}
    for tau in (0, 5, 10):
        env = make_env(0)
        prepare_to_exposure(env, 5, tau, continuous_zero_m=False)
        contamination[f"tau_{tau}"] = chunk_dict(env, 0, 2)

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "ablation_semantics_finding": {
            "original_decisive_m_ablation": "initial_M_state_ablation_only",
            "M_reforms_after_zero_when_A_above_threshold": single["M_reformed_on_REST"]
            or single["M_reformed_on_HARVEST"],
            "continuous_pathway_ablation_is_distinct": True,
            "implication": (
                "Original M-ablation zeros committed M at exposure but does not disable "
                "the formation pathway. While pre-step A>0.02, the next transition reforms "
                "nonzero M. Continuous M-state zeroing and per-step pathway discard are "
                "stronger isolators; neither was the production harness semantics."
            ),
        },
        "single_cell_reformation": single,
        "env_variants_tau5": variants["tau_5"],
        "control5_M_contamination_at_exposure": contamination,
        "key_numbers_tau5": {
            "treatment_M_exposure": variants["tau_5"]["treatment"]["M_at_exposure"],
            "initial_ablation_M_exposure": variants["tau_5"]["initial_m_state_ablation"][
                "exposure_after_ablation"
            ]["M"],
            "initial_ablation_M_after_B_harvest": variants["tau_5"]["initial_m_state_ablation"][
                "M_after_B_harvest"
            ],
            "treatment_vs_initial_reward_TC": variants["tau_5"]["comparisons"][
                "treatment_vs_initial_ablation_reward_TC"
            ],
            "max_per_step_reformation_under_pathway_discard": variants["tau_5"][
                "continuous_formation_pathway_probe"
            ]["max_per_step_M"],
        },
    }

    hashes = {
        "single_cell_reformation.json": fdump(single, RAW / "single_cell_reformation.json"),
        "ablation_variants.json": fdump(variants, RAW / "ablation_variants.json"),
        "control5_contamination.json": fdump(contamination, RAW / "control5_contamination.json"),
        "summary.json": fdump(summary, PROCESSED / "summary.json"),
    }
    fdump({"artifact_sha256": hashes}, OUT / "processed_data" / "continuous_ablation_manifest.json")
    print(json.dumps(summary["ablation_semantics_finding"], indent=2))
    print(json.dumps(summary["key_numbers_tau5"], indent=2))


if __name__ == "__main__":
    main()
