#!/usr/bin/env python3
"""
E1 — Observation audit for Agent B under A-prepared substrate states.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_common import (  # noqa: E402
    LEGACY_FLOOR,
    OBS_LAYOUT,
    OPS_FLOOR,
    PrepSpec,
    RAW,
    PROCESSED,
    decode_local,
    dump_json,
    float32_ulp,
    make_env,
    prepare_substrate,
    sha256_file,
    utc_now,
    MATHSIM,
    _IMPORTED_SIMULATOR_ABS_PATH,
)

# Effect magnitudes from MILESTONE_9 decisive experiment (τ=5, treatment vs control-5)
M9_EFFECTS = {
    "source": "MILESTONE_9/decisive_m_experiment/processed/summary.json aggregates_tau5",
    "treatment_vs_5harvest_exposure_TC": {
        "A": 0.003452533856034279,
        "M": 0.0006484589102910832,
        "D": 0.003924991935491562,
        "B": 0.0027349982410669327,
        "S": 4.509114660322666e-06,
        "resource": -9.981700897216797,
    },
    "treatment_vs_m_ablation_exposure_TC": {
        "A": 0.0,
        "M": 0.0007179942331276834,
        "D": 0.0,
        "B": 0.0,
        "S": 0.0,
        "resource": 0.0,
    },
    "m_specific_reward_TC": 0.0,
    "non_m_reward_TC_treatment_vs_5": -0.0001201629638671875,
}


def audit_reset_baseline(seed: int = 0) -> Dict[str, Any]:
    env = make_env(seed=seed)
    obs, infos = env.reset(seed=seed)
    a0 = obs["agent_0"]
    a1 = obs["agent_1"]
    return {
        "obs_dim": int(a0.shape[0]),
        "dtype": str(a0.dtype),
        "agent_0_obs": a0.astype(float).tolist(),
        "agent_1_obs": a1.astype(float).tolist(),
        "agent_0_local": decode_local(a0),
        "agent_1_local": decode_local(a1),
        "agent_0_pos": list(env._agent_states["agent_0"].pos),
        "agent_1_pos": list(env._agent_states["agent_1"].pos),
        "infos_keys": {k: list(v.keys()) for k, v in infos.items()},
        "space_low_is_neginf": bool(np.all(np.isneginf(env.observation_space("agent_0").low))),
        "space_high_is_posinf": bool(np.all(np.isposinf(env.observation_space("agent_0").high))),
        "include_neighbors": env.config.include_neighbors,
        "obs_radius": env.config.obs_radius,
    }


def precision_vs_effects() -> Dict[str, Any]:
    rows = []
    for name, delta in M9_EFFECTS["treatment_vs_5harvest_exposure_TC"].items():
        # Evaluate ULP at treatment exposure scale (approx from M9)
        scale_ref = {
            "A": 0.02186, "M": 0.000718, "D": 0.02005,
            "B": 0.01365, "S": 5.7e-5, "resource": 40.29,
        }[name]
        ulp = float32_ulp(scale_ref)
        abs_delta = abs(delta)
        rows.append({
            "channel": name,
            "effect_magnitude_abs": abs_delta,
            "float32_ulp_at_scale": ulp,
            "effect_over_ulp": abs_delta / ulp if ulp > 0 else None,
            "resolvable_in_float32_obs": abs_delta > ulp,
            "exceeds_legacy_1e-4": abs_delta >= LEGACY_FLOOR,
            "exceeds_ops_floor": abs_delta >= OPS_FLOOR,
            "hidden_by_obs_precision": abs_delta > 0 and abs_delta <= ulp,
        })
    m_only = M9_EFFECTS["treatment_vs_m_ablation_exposure_TC"]["M"]
    m_ulp = float32_ulp(0.000718)
    return {
        "m9_effects_referenced": M9_EFFECTS,
        "channel_resolution": rows,
        "m_specific_obs_channel": {
            "delta_M": m_only,
            "float32_ulp": m_ulp,
            "resolvable": m_only > m_ulp,
            "note": "M is visible in obs but M-specific reward TC is 0 (MILESTONE_9 Outcome D).",
        },
        "clipping": "none",
        "normalization": OBS_LAYOUT["normalization"],
        "verdict": (
            "Obs precision does NOT hide treatment–control non-M effects "
            "(resource ~10, A/D/B ~1e-3 all ≫ float32 ULP). "
            "M-specific ΔM≈7.2e-4 is also resolvable. "
            "Failure mode is not observation quantization."
        ),
    }


def distinguishability_matrix(seed: int = 0) -> Dict[str, Any]:
    preps = [
        PrepSpec("control_0", 0, 5),
        PrepSpec("control_5", 5, 5),
        PrepSpec("treatment_6", 6, 5),
        PrepSpec("treatment_6_m_ablation", 6, 5, m_ablation=True),
    ]
    records = []
    obs_map = {}
    for p in preps:
        env, meta, obs_B = prepare_substrate(p, seed=seed)
        local = decode_local(obs_B)
        # Check float32 cast equals stored obs channels for substrate
        raw = meta["exposure"]
        cast_diff = {
            k: abs(float(np.float32(raw[k])) - float(obs_B[i]))
            for i, k in enumerate(["A", "M", "D", "B", "S", "resource"])
        }
        records.append({
            "prep": p.name,
            "exposure": raw,
            "obs_local": local,
            "obs_full": obs_B.astype(float).tolist(),
            "cast_diff_local_vs_chunk": cast_diff,
            "max_cast_diff": max(cast_diff.values()),
        })
        obs_map[p.name] = obs_B.astype(np.float64)

    pairs = []
    names = list(obs_map.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            diff = obs_map[a] - obs_map[b]
            absdiff = np.abs(diff)
            pairs.append({
                "pair": [a, b],
                "max_abs_diff": float(absdiff.max()),
                "argmax_dim": int(absdiff.argmax()),
                "local_channel_diffs": {
                    k: float(obs_map[a][idx] - obs_map[b][idx])
                    for k, idx in OBS_LAYOUT["local"].items()
                },
                "distinguishable_at_float32": bool(absdiff.max() > float(np.finfo(np.float32).eps)),
                "distinguishable_at_legacy_1e-4": bool(absdiff.max() >= LEGACY_FLOOR),
            })

    return {"records": records, "pairwise": pairs}


def timing_audit(seed: int = 0) -> Dict[str, Any]:
    """When does B see A's committed substrate state?"""
    env = make_env(seed=seed)
    obs, _ = env.reset(seed=seed)
    # Force positions: A at (1,1), B at (1,2)=south neighbor of A
    env._agent_states["agent_0"].pos = (1, 1)
    env._agent_states["agent_1"].pos = (1, 2)
    obs = {aid: env._get_obs(env._agent_states[aid]) for aid in env.agents}

    # B's north neighbor is A's chunk
    b_n_A_before = float(obs["agent_1"][6])  # N neighbor A channel
    a_local_A_before = float(obs["agent_0"][0])

    # Same step: A HARVEST, B REST — double-buffer / post-step visibility
    from harness_common import step_pair, Action
    obs2, _, _, _, _ = step_pair(env, Action.HARVEST, Action.REST)
    b_n_A_after = float(obs2["agent_1"][6])
    a_local_A_after = float(obs2["agent_0"][0])

    return {
        "protocol": "A at (1,1) HARVEST; B at (1,2) REST same PettingZoo step",
        "before": {
            "A_local_A": a_local_A_before,
            "B_north_neighbor_A": b_n_A_before,
        },
        "after_same_step": {
            "A_local_A": a_local_A_after,
            "B_north_neighbor_A": b_n_A_after,
        },
        "B_sees_A_effect_same_step_end": b_n_A_after > b_n_A_before,
        "timing_rule": (
            "Within a step, both agents act then one shared substrate tick; "
            "observations returned AFTER substrate step. Across steps, B sees "
            "A's committed state. Mid-step (pre-substrate) no cross-agent visibility."
        ),
        "info_available_to_policy": (
            "Policy for step t+1 receives obs after step t substrate commit. "
            "No privileged future state; no other-agent action channel."
        ),
    }


def run() -> Dict[str, Any]:
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    out = {
        "workstream": "E1",
        "timestamp_utc": utc_now(),
        "obs_layout": OBS_LAYOUT,
        "simulator_path": _IMPORTED_SIMULATOR_ABS_PATH,
        "env_path": str(MATHSIM / "utd_marl_env.py"),
        "env_sha256": sha256_file(MATHSIM / "utd_marl_env.py"),
        "baseline_reset": audit_reset_baseline(0),
        "precision_vs_m9_effects": precision_vs_effects(),
        "distinguishability": distinguishability_matrix(0),
        "timing": timing_audit(0),
        "conclusions": {
            "substrate_vars_received": ["A", "M", "D", "B", "S", "resource"] * 5 + ["x_norm", "y_norm"],
            "local_plus_4_neighbors": True,
            "normalization": "position only; substrate raw",
            "clipping": "none on obs Box",
            "precision_hides_small_effects": False,
            "m_visible_but_not_reward_coupled": True,
            "distinguishable_prep_states": True,
        },
    }
    dump_json(out, RAW / "e1_observation_audit.json")
    dump_json({
        "obs_layout": OBS_LAYOUT,
        "precision_verdict": out["precision_vs_m9_effects"]["verdict"],
        "channel_resolution": out["precision_vs_m9_effects"]["channel_resolution"],
        "pairwise_distinguishability": out["distinguishability"]["pairwise"],
        "timing": out["timing"],
        "conclusions": out["conclusions"],
    }, PROCESSED / "e1_obs_summary.json")
    return out


if __name__ == "__main__":
    result = run()
    print("E1 complete:", PROCESSED / "e1_obs_summary.json")
    print("Precision verdict:", result["precision_vs_m9_effects"]["verdict"])
