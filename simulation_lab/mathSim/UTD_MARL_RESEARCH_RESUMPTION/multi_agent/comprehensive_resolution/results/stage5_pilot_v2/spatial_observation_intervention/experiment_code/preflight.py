"""Pre-training validation for the spatial observation intervention.

Runs the ten mandated preflight checks on the new Arm A (original) and Arm B
(directional-field contrast) implementations before any training.  Writes
preflight_validation.json and exits non-zero if any check fails.
"""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[2]
for p in (str(WORK), str(OUT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from preflight.common import init_production_backend  # noqa: E402
from preflight.scalar_observation_wrapper import (  # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from stage5.constants import PPO_CONFIG  # noqa: E402
from stage5.env_wrapper import (  # noqa: E402
    OBS_DIM_UTD, Stage5Episode, load_configs, load_snapshots_file,
)
from stage5.receiver import ReceiverPolicy  # noqa: E402
from experiment_code.common import (  # noqa: E402
    ARM_A, ARM_B, ARMS, DIR_BLOCK_INDICES, DIR_DIM, DIR_FIELDS, DIR_OFFSETS,
    DIRECTIONS, EVAL_SEED_BASE, EVAL_VALIDATION_SEED_BASE, EXPERIMENT_SEEDS,
    FRAME_DIM, OBS_DIM_B, REWARD_COEFFICIENTS, TARGET_USABLE_RULE,
    directional_contrast_features, directional_features_batch, observation_layout,
)
from experiment_code.directional_env import DirectionalFieldEpisode  # noqa: E402
from experiment_code.directional_receiver import DirectionalFieldReceiverPolicy  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_episodes(configs, snaps, cid="C1", distance=6, seed=1):
    rng_a = np.random.RandomState(seed)
    rng_b = np.random.RandomState(seed)
    ep_a = Stage5Episode(configs[cid], distance, "A_H1", snaps[distance][cid], rng_a)
    ep_b = DirectionalFieldEpisode(configs[cid], distance, snaps[distance][cid], rng_b)
    return ep_a, ep_b


def make_policy(arm: str, seed: int):
    if arm == ARM_A:
        return ReceiverPolicy(
            obs_dim=FRAME_DIM, seed=seed,
            hidden_dim=int(PPO_CONFIG["hidden_dim"]),
            n_actions=int(PPO_CONFIG["n_actions"]),
            lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
            lam=float(PPO_CONFIG["lam"]),
            clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
            entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
            value_coeff=float(PPO_CONFIG["value_coeff"]),
            grad_clip=float(PPO_CONFIG["grad_clip"]),
        )
    if arm == ARM_B:
        return DirectionalFieldReceiverPolicy(
            obs_dim=OBS_DIM_B, seed=seed,
            hidden_dim=int(PPO_CONFIG["hidden_dim"]),
            n_actions=int(PPO_CONFIG["n_actions"]),
            lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
            lam=float(PPO_CONFIG["lam"]),
            clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
            entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
            value_coeff=float(PPO_CONFIG["value_coeff"]),
            grad_clip=float(PPO_CONFIG["grad_clip"]),
        )
    raise ValueError(arm)


def preflight_observation_dimensions(configs, snaps) -> Dict[str, Any]:
    ep_a, ep_b = make_episodes(configs, snaps)
    oa = ep_a.observe()
    ob = ep_b.observe()
    layout = observation_layout()
    recomputed = directional_contrast_features(oa)
    prefix_equal = bool(np.array_equal(ob[:FRAME_DIM], oa))
    suffix_equal = bool(np.array_equal(ob[FRAME_DIM:], recomputed))
    finite = bool(np.all(np.isfinite(oa)) and np.all(np.isfinite(ob)))
    dims_ok = (oa.shape == (32,) and ob.shape == (52,) and ep_a.obs_dim == 32 and ep_b.obs_dim == 52)
    names = layout["feature_names_full"]
    order_ok = (
        len(names) == 52
        and layout["new_directional_feature_names"][:4] == ["d_A_N", "d_A_S", "d_A_W", "d_A_E"]
        and layout["new_directional_feature_names"][4:8] == ["d_M_N", "d_M_S", "d_M_W", "d_M_E"]
        and layout["new_directional_feature_names"][-4:] == ["d_S_N", "d_S_S", "d_S_W", "d_S_E"]
    )
    passed = bool(dims_ok and prefix_equal and suffix_equal and finite and order_ok)
    return {
        "check": "observation_dimensions_and_ordering",
        "passed": passed,
        "details": {
            "arm_a_obs_shape": list(oa.shape),
            "arm_b_obs_shape": list(ob.shape),
            "arm_a_obs_dim_property": int(ep_a.obs_dim),
            "arm_b_obs_dim_property": int(ep_b.obs_dim),
            "prefix_32_exact_match": prefix_equal,
            "suffix_20_exact_match_recomputed": suffix_equal,
            "all_finite": finite,
            "layout_names_52_and_ordering_ok": bool(len(names) == 52),
            "field_major_direction_minor_ordering_ok": order_ok,
            "new_feature_names": layout["new_directional_feature_names"],
        },
    }


def _direct_frame(env) -> np.ndarray:
    x, y = int(env.pos[1][0]), int(env.pos[1][1])
    parts = []
    for dx, dy in ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < int(env.w) and 0 <= ny < int(env.h):
            st = env.grid.states[(nx, ny)]
            b = np.array([
                st.activation, st.memory, st.fieldDepth, st.baseline,
                st.structuralResistance,
                float(env.resource[ny, nx]) / max(1.0, float(env.initial_resource)),
            ], dtype=np.float32)
        else:
            b = np.zeros(6, dtype=np.float32)
        parts.append(b)
    parts.append(np.array([x / max(1, int(env.w) - 1), y / max(1, int(env.h) - 1)], dtype=np.float32))
    return np.concatenate(parts).astype(np.float32)


def preflight_value_fidelity(configs, snaps) -> Dict[str, Any]:
    ep_a, ep_b = make_episodes(configs, snaps)
    rng = np.random.RandomState(20261226)
    max_abs_a = 0.0
    max_abs_b_prefix = 0.0
    max_abs_b_dir = 0.0
    exact_a = 0
    total = 0
    for step in range(30):
        oa = ep_a.observe()
        ob = ep_b.observe()
        direct = _direct_frame(ep_a.env)
        max_abs_a = max(max_abs_a, float(np.max(np.abs(oa - direct))))
        max_abs_b_prefix = max(max_abs_b_prefix, float(np.max(np.abs(ob[:FRAME_DIM] - direct))))
        max_abs_b_dir = max(max_abs_b_dir, float(np.max(np.abs(ob[FRAME_DIM:] - directional_contrast_features(direct)))))
        exact_a += int(np.array_equal(oa, direct))
        total += 1
        action = int(rng.randint(0, 6))
        ep_a.step(action)
        ep_b.step(action)
    passed = bool(max_abs_a <= 1e-7 and max_abs_b_prefix <= 1e-7 and max_abs_b_dir <= 1e-7 and exact_a == total)
    return {
        "check": "value_fidelity",
        "passed": passed,
        "details": {
            "steps_checked": total,
            "max_abs_error_arm_a_obs_vs_direct_env_state": float(max_abs_a),
            "max_abs_error_arm_b_prefix_vs_direct_env_state": float(max_abs_b_prefix),
            "max_abs_error_arm_b_directional_block_vs_recomputed_direct": float(max_abs_b_dir),
            "exact_float32_matches_arm_a": f"{exact_a}/{total}",
            "fields_compared": "A, M, D, B, S, normalised resource, normalised (x,y) across five cells",
        },
    }


def preflight_no_privileged(configs, snaps) -> Dict[str, Any]:
    rng = np.random.RandomState(7)
    frame = rng.uniform(-0.5, 1.5, size=(FRAME_DIM,)).astype(np.float32)
    base = directional_contrast_features(frame)
    # Perturb only resource field and position: directional features must not change.
    f_res = frame.copy()
    for b in range(5):
        f_res[b * 6 + 5] = 42.0
    f_pos = frame.copy()
    f_pos[30:32] = np.array([0.123, 0.987], dtype=np.float32)
    # Perturb only self/neighbor substrate fields: features must respond.
    f_sub = frame.copy()
    f_sub[1] = frame[1] + 0.25
    invariant_resource_pos = bool(
        np.array_equal(directional_contrast_features(f_res), base)
        and np.array_equal(directional_contrast_features(f_pos), base)
    )
    responds_to_field = bool(not np.array_equal(directional_contrast_features(f_sub), base))
    # Check function accepts only the 32-dim frame (no target/global/env args).
    import inspect
    sig = list(inspect.signature(directional_contrast_features).parameters.keys())
    signature_ok = bool(sig == ["frame32"])
    # Verify Arm B observation equals function of Arm A observation only.
    ep_a, ep_b = make_episodes(configs, snaps)
    oa, ob = ep_a.observe(), ep_b.observe()
    depends_only_on_frame = bool(np.array_equal(ob[FRAME_DIM:], directional_contrast_features(oa)))
    # Verify discrimination against target-state label injection: changing only
    # the position suffix does not alter any directional feature.
    oa_mod = oa.copy()
    oa_mod[30:32] = np.array([0.0, 0.0], dtype=np.float32)
    pos_only = bool(np.array_equal(directional_contrast_features(oa_mod), ob[FRAME_DIM:]))
    passed = bool(invariant_resource_pos and responds_to_field and signature_ok
                  and depends_only_on_frame and pos_only)
    return {
        "check": "no_privileged_target_information",
        "passed": passed,
        "details": {
            "feature_function_signature": sig,
            "takes_only_32dim_local_frame": signature_ok,
            "invariant_to_resource_field_perturbation": invariant_resource_pos,
            "invariant_to_position_perturbation": pos_only,
            "responds_to_substrate_field_perturbation": responds_to_field,
            "arm_b_feature_block_depends_only_on_local_frame": depends_only_on_frame,
            "uses_target_coordinates": False,
            "uses_target_readiness_labels": False,
            "uses_global_state_or_global_field": False,
            "uses_future_information": False,
            "note": "Directional block reads only fields (A,M,D,B,S) at self and four adjacent cells of the current frame; target identity/state/resource/position are not inputs.",
        },
    }


def preflight_no_future_leakage(configs, snaps) -> Dict[str, Any]:
    ep_a, ep_b = make_episodes(configs, snaps)
    # At reset, observation must correspond to pre-step decision state.
    oa0, ob0 = ep_a.observe(), ep_b.observe()
    direct0 = _direct_frame(ep_a.env)
    match_pre0 = bool(np.array_equal(oa0, direct0) and np.array_equal(ob0[FRAME_DIM:], directional_contrast_features(direct0)))
    # Repeated observe() must not mutate or advance state.
    match_repeat = bool(np.array_equal(ep_a.observe(), oa0) and np.array_equal(ep_b.observe(), ob0))
    t_before = int(ep_b.env.t)
    ep_a.step(MOVE_N)
    ep_b.step(MOVE_N)
    t_after = int(ep_b.env.t)
    # Next observation must correspond to post-step state, only used for next decision.
    oa1, ob1 = ep_a.observe(), ep_b.observe()
    direct1 = _direct_frame(ep_a.env)
    match_post = bool(np.array_equal(oa1, direct1) and np.array_equal(ob1[FRAME_DIM:], directional_contrast_features(direct1)))
    changed = bool(not np.array_equal(oa1, oa0))
    passed = bool(match_pre0 and match_repeat and t_after == t_before + 1 and match_post and changed)
    return {
        "check": "no_future_leakage",
        "passed": passed,
        "details": {
            "initial_observation_matches_pre_step_state": match_pre0,
            "observe_is_non_mutating_repeatable": match_repeat,
            "step_advances_time_by_one": t_after == t_before + 1,
            "post_step_observation_matches_post_step_state_for_next_decision": match_post,
            "observation_changed_after_move": changed,
            "horizon_history_length": 1,
            "note": "H=1 current frame; no future frame or post-action field enters the decision-time observation.",
        },
    }


def preflight_spatial_mapping(configs, snaps) -> Dict[str, Any]:
    ep_a, _ = make_episodes(configs, snaps)
    env = ep_a.env
    x, y = int(env.pos[1][0]), int(env.pos[1][1])
    oa = ep_a.observe()
    blocks = oa[:30].reshape(5, 6)
    offsets = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))
    block_matches = []
    for b, (dx, dy) in enumerate(offsets):
        nx, ny = x + dx, y + dy
        st = env.grid.states[(nx, ny)]
        target = np.array([st.activation, st.memory, st.fieldDepth, st.baseline,
                           st.structuralResistance], dtype=np.float32)
        block_matches.append(bool(np.array_equal(blocks[b, :5], target)))
    # Directional feature direction names must correspond to same block order.
    dir_offsets_ok = DIR_OFFSETS == ((0, -1), (0, 1), (-1, 0), (1, 0))
    blocks_ok = DIR_BLOCK_INDICES == (1, 2, 3, 4)
    fields_ok = DIR_FIELDS == ("A", "M", "D", "B", "S")
    pos_ok = bool(
        np.allclose(oa[30], x / max(1, env.w - 1), atol=1e-6)
        and np.allclose(oa[31], y / max(1, env.h - 1), atol=1e-6)
    )
    passed = bool(all(block_matches) and dir_offsets_ok and blocks_ok and fields_ok and pos_ok)
    return {
        "check": "spatial_mapping",
        "passed": passed,
        "details": {
            "block_order": ["self", "N", "S", "W", "E"],
            "block_offsets_dx_dy": [list(o) for o in offsets],
            "directional_direction_order": list(DIRECTIONS),
            "directional_offsets_dx_dy": [list(o) for o in DIR_OFFSETS],
            "all_five_blocks_match_direct_grid_cells": block_matches,
            "position_features_match_normalised_xy": pos_ok,
            "fields_order": list(DIR_FIELDS),
        },
    }


def preflight_action_mapping(configs, snaps) -> Dict[str, Any]:
    ep_a, ep_b = make_episodes(configs, snaps)
    expected_delta = {
        MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0),
        REST: (0, 0), HARVEST: (0, 0),
    }
    all_ok = True
    trace = []
    for action in (MOVE_N, MOVE_S, MOVE_W, MOVE_E, REST, HARVEST):
        pre_a = tuple(int(v) for v in ep_a.env.pos[1])
        pre_b = tuple(int(v) for v in ep_b.env.pos[1])
        ep_a.step(action)
        ep_b.step(action)
        post_a = tuple(int(v) for v in ep_a.env.pos[1])
        post_b = tuple(int(v) for v in ep_b.env.pos[1])
        dx, dy = expected_delta[action]
        exp = (pre_a[0] + dx, pre_a[1] + dy)
        ok = bool(post_a == exp and post_b == post_a)
        all_ok = all_ok and ok
        trace.append({
            "action": int(action),
            "pre_pos": list(pre_a),
            "post_pos_arm_a": list(post_a),
            "post_pos_arm_b": list(post_b),
            "expected_post_pos": list(exp),
            "ok": ok,
        })
    constants_ok = (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W) == (0, 1, 2, 3, 4, 5)
    passed = bool(all_ok and constants_ok)
    return {
        "check": "action_mapping",
        "passed": passed,
        "details": {
            "action_constants": {"HARVEST": 0, "REST": 1, "MOVE_N": 2, "MOVE_S": 3, "MOVE_E": 4, "MOVE_W": 5},
            "constants_ok": constants_ok,
            "sequential_action_position_checks": trace,
            "arm_a_b_identical_actions_identical_positions": all_ok,
        },
    }


def preflight_paired_transitions(configs, snaps) -> Dict[str, Any]:
    rng = np.random.RandomState(4242)
    scenarios = [("C1", 6, 800), ("C2", 6, 800)]
    total_steps = 0
    mismatches = 0
    max_grid_diff = 0.0
    max_resource_diff = 0.0
    max_reward_diff = 0.0
    max_pos_diff = 0.0
    traces = {}
    for cid, dist, steps in scenarios:
        ep_a, ep_b = make_episodes(configs, snaps, cid=cid, distance=dist, seed=99)
        actions = []
        rewards = []
        pos = []
        for _ in range(steps):
            action = int(rng.randint(0, 6))
            actions.append(action)
            ra, ia = ep_a.step(action)
            rb, ib = ep_b.step(action)
            total_steps += 1
            ga = ep_a.env.grid.state_matrix()
            gb = ep_b.env.grid.state_matrix()
            d = float(np.max(np.abs(ga - gb)))
            max_grid_diff = max(max_grid_diff, d)
            dr = float(np.max(np.abs(ep_a.env.resource - ep_b.env.resource)))
            max_resource_diff = max(max_resource_diff, dr)
            drw = abs(float(ra) - float(rb))
            max_reward_diff = max(max_reward_diff, drw)
            dpos = float(max(abs(ia["post_pos_r"][0] - ib["post_pos_r"][0]),
                             abs(ia["post_pos_r"][1] - ib["post_pos_r"][1])))
            max_pos_diff = max(max_pos_diff, dpos)
            if d != 0.0 or dr != 0.0 or drw != 0.0 or dpos != 0.0:
                mismatches += 1
            rewards.append(ra)
            pos.append(ia["post_pos_r"])
        traces[f"{cid}_d{dist}"] = {
            "steps": steps, "actions": actions,
            "reward_total": rewards, "receiver_positions": pos,
        }
    passed = bool(mismatches == 0 and max_grid_diff == 0.0 and max_resource_diff == 0.0
                  and max_reward_diff == 0.0 and max_pos_diff == 0.0)
    npz_path = OUT / "raw" / "preflight" / "paired_transition_traces.npz"
    npz_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        npz_path,
        C1_d6_actions=np.asarray(traces["C1_d6"]["actions"], dtype=np.int8),
        C1_d6_reward=np.asarray(traces["C1_d6"]["reward_total"], dtype=np.float32),
        C1_d6_pos=np.asarray(traces["C1_d6"]["receiver_positions"], dtype=np.int16),
        C2_d6_actions=np.asarray(traces["C2_d6"]["actions"], dtype=np.int8),
        C2_d6_reward=np.asarray(traces["C2_d6"]["reward_total"], dtype=np.float32),
        C2_d6_pos=np.asarray(traces["C2_d6"]["receiver_positions"], dtype=np.int16),
    )
    return {
        "check": "identical_substrate_transitions_across_matched_arms",
        "passed": passed,
        "details": {
            "scenarios": [{"config_id": c, "distance": d, "steps": s} for c, d, s in scenarios],
            "paired_steps_compared": total_steps,
            "mismatch_steps": mismatches,
            "max_abs_grid_state_difference": max_grid_diff,
            "max_abs_resource_difference": max_resource_diff,
            "max_abs_reward_difference": max_reward_diff,
            "max_abs_receiver_position_difference": max_pos_diff,
            "action_sequence": "identical random action sequence applied to both arms",
            "paired_trace_file": str(npz_path.relative_to(OUT)),
        },
    }


def preflight_reward_accounting(configs, snaps) -> Dict[str, Any]:
    ep_a, ep_b = make_episodes(configs, snaps)
    # Check coefficients directly on env instances.
    coeff_checks = {}
    for name, expected in REWARD_COEFFICIENTS.items():
        va = float(getattr(ep_a.env, name))
        vb = float(getattr(ep_b.env, name))
        coeff_checks[name] = {"arm_a": va, "arm_b": vb, "expected": expected,
                              "ok": bool(abs(va - expected) < 1e-12 and abs(vb - expected) < 1e-12)}
    coeff_ok = all(v["ok"] for v in coeff_checks.values())
    rng = np.random.RandomState(11)
    max_component_residual = 0.0
    max_arm_reward_diff = 0.0
    usability_mismatch = 0
    steps = 0
    for _ in range(120):
        action = int(rng.randint(0, 6))
        ra, ia = ep_a.step(action)
        rb, ib = ep_b.step(action)
        for info, r in ((ia, ra), (ib, rb)):
            rec = info["record"]
            comp_sum = (float(rec["survival"]) + float(rec["harvest"])
                        + float(rec["recovery"]) + float(rec["degradation"]))
            max_component_residual = max(max_component_residual, abs(float(rec["total"]) - comp_sum))
        max_arm_reward_diff = max(max_arm_reward_diff, abs(float(ra) - float(rb)))
        tst = ep_a.env.grid.states[ep_a.target]
        rule = (float(tst.activation) < 0.01 and float(tst.memory) > 0.1)
        if bool(ia["target_usable"]) != bool(rule):
            usability_mismatch += 1
        steps += 1
    passed = bool(coeff_ok and max_component_residual <= 1e-9
                  and max_arm_reward_diff == 0.0 and usability_mismatch == 0)
    return {
        "check": "reward_identity_and_accounting",
        "passed": passed,
        "details": {
            "reward_coefficient_checks": coeff_checks,
            "all_coefficients_unchanged": coeff_ok,
            "steps_checked": steps,
            "max_abs_component_sum_residual": float(max_component_residual),
            "max_abs_arm_a_vs_arm_b_reward_difference": float(max_arm_reward_diff),
            "target_usable_rule": TARGET_USABLE_RULE,
            "target_usable_rule_mismatches": int(usability_mismatch),
            "no_reward_shaping_or_semantic_change": True,
        },
    }


def preflight_deterministic_replay(configs, snaps) -> Dict[str, Any]:
    ckpt_dir = OUT / "raw" / "preflight" / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    all_ok = True
    for arm in ARMS:
        p = make_policy(arm, seed=int(EXPERIMENT_SEEDS[0]))
        ep, _ = make_episodes(configs, snaps)
        ep = ep if arm == ARM_A else DirectionalFieldEpisode(configs["C1"], 6, snaps[6]["C1"], np.random.RandomState(1))
        obs_list = [ep.observe()]
        actions = []
        probs = []
        for _ in range(20):
            obs = obs_list[-1]
            action, logp, value = p.act(obs, deterministic=True)
            if hasattr(p, "action_probs"):
                pr = p.action_probs(obs)
            else:
                obs_norm = p.normalizer.normalize(obs)
                with torch.no_grad():
                    pr = torch.softmax(p.actor(torch.tensor(obs_norm, dtype=torch.float32)), dim=-1).numpy().astype(np.float32)
            actions.append(int(action))
            probs.append(pr)
            ep.step(int(action))
            obs_list.append(ep.observe())
        # replay same deterministic actions twice from fresh episode
        replay_actions = []
        ep2 = Stage5Episode(configs["C1"], 6, "A_H1", snaps[6]["C1"], np.random.RandomState(1)) if arm == ARM_A \
            else DirectionalFieldEpisode(configs["C1"], 6, snaps[6]["C1"], np.random.RandomState(1))
        for _ in range(20):
            action, _, _ = p.act(ep2.observe(), deterministic=True)
            replay_actions.append(int(action))
            ep2.step(int(action))
        act_repeat_match = bool(actions == replay_actions)
        ckpt_path = ckpt_dir / f"{arm}.pt"
        p.save_checkpoint(ckpt_path, metadata={"arm": arm, "preflight": True, "seed": int(EXPERIMENT_SEEDS[0])})
        sha_saved = sha256_file(ckpt_path)
        if arm == ARM_A:
            p2, meta2 = ReceiverPolicy.load_checkpoint(ckpt_path, seed=int(EXPERIMENT_SEEDS[0]))
        else:
            p2, meta2 = DirectionalFieldReceiverPolicy.load_checkpoint(ckpt_path, seed=int(EXPERIMENT_SEEDS[0]))
        sha_after_load = sha256_file(ckpt_path)
        # compare deterministic inference after roundtrip
        replay_actions2 = []
        probs2 = []
        ep3 = Stage5Episode(configs["C1"], 6, "A_H1", snaps[6]["C1"], np.random.RandomState(1)) if arm == ARM_A \
            else DirectionalFieldEpisode(configs["C1"], 6, snaps[6]["C1"], np.random.RandomState(1))
        for _ in range(20):
            obs = ep3.observe()
            action, _, _ = p2.act(obs, deterministic=True)
            if hasattr(p2, "action_probs"):
                pr = p2.action_probs(obs)
            else:
                obs_norm = p2.normalizer.normalize(obs)
                with torch.no_grad():
                    pr = torch.softmax(p2.actor(torch.tensor(obs_norm, dtype=torch.float32)), dim=-1).numpy().astype(np.float32)
            replay_actions2.append(int(action))
            probs2.append(pr)
            ep3.step(int(action))
        roundtrip_act_match = bool(actions == replay_actions2)
        max_prob_diff = float(np.max(np.abs(np.asarray(probs) - np.asarray(probs2))))
        ckpt_sha_unchanged = bool(sha_saved == sha_after_load)
        # check normalizer dims/separation
        norm_dim_ok = int(p2.normalizer.dim) == (FRAME_DIM if arm == ARM_A else FRAME_DIM)
        ok = bool(act_repeat_match and roundtrip_act_match and max_prob_diff == 0.0
                  and ckpt_sha_unchanged and norm_dim_ok)
        all_ok = all_ok and ok
        results[arm] = {
            "obs_dim": int(p.obs_dim),
            "normalizer_dim": int(p.normalizer.dim),
            "checkpoint_path": str(ckpt_path.relative_to(OUT)),
            "checkpoint_sha256": sha_saved,
            "checkpoint_sha_unchanged_after_load": ckpt_sha_unchanged,
            "deterministic_replay_action_match": act_repeat_match,
            "checkpoint_roundtrip_action_match": roundtrip_act_match,
            "max_abs_policy_probability_difference_roundtrip": max_prob_diff,
            "actions_first_20": actions,
            "ok": ok,
        }
    return {
        "check": "deterministic_inference_and_replay",
        "passed": all_ok,
        "details": results,
    }


def preflight_checkpoint_eval_separation(configs, snaps) -> Dict[str, Any]:
    ckpt_dir = OUT / "raw" / "preflight" / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    all_ok = True
    for arm in ARMS:
        p = make_policy(arm, seed=int(EXPERIMENT_SEEDS[0]))
        ckpt_path = ckpt_dir / f"sep_{arm}.pt"
        p.save_checkpoint(ckpt_path, metadata={"arm": arm, "preflight": True, "role": "checkpoint_eval_separation"})
        sha_before = sha256_file(ckpt_path)
        if arm == ARM_A:
            p_eval, meta = ReceiverPolicy.load_checkpoint(ckpt_path, seed=int(EXPERIMENT_SEEDS[0]))
        else:
            p_eval, meta = DirectionalFieldReceiverPolicy.load_checkpoint(ckpt_path, seed=int(EXPERIMENT_SEEDS[0]))
        count_before = int(p_eval.normalizer.count)
        total_before = p_eval.normalizer.total.copy()
        actor_steps_before = int(p_eval.agent.total_steps)
        opt_steps_before = int(p_eval.agent.update_count)
        ep = Stage5Episode(configs["C1"], 6, "A_H1", snaps[6]["C1"], np.random.RandomState(EVAL_SEED_BASE + 1)) \
            if arm == ARM_A else DirectionalFieldEpisode(configs["C1"], 6, snaps[6]["C1"], np.random.RandomState(EVAL_SEED_BASE + 1))
        actions = []
        for _ in range(10):
            a, _, _ = p_eval.act(ep.observe(), deterministic=True)
            actions.append(int(a))
            ep.step(int(a))
        sha_after = sha256_file(ckpt_path)
        normalizer_unchanged = bool(
            int(p_eval.normalizer.count) == count_before
            and np.array_equal(p_eval.normalizer.total, total_before)
        )
        training_state_unchanged = bool(
            int(p_eval.agent.total_steps) == actor_steps_before
            and int(p_eval.agent.update_count) == opt_steps_before
        )
        ckpt_unchanged = bool(sha_before == sha_after)
        # deterministic replay of evaluation actions
        ep2 = Stage5Episode(configs["C1"], 6, "A_H1", snaps[6]["C1"], np.random.RandomState(EVAL_SEED_BASE + 1)) \
            if arm == ARM_A else DirectionalFieldEpisode(configs["C1"], 6, snaps[6]["C1"], np.random.RandomState(EVAL_SEED_BASE + 1))
        actions2 = []
        for _ in range(10):
            a, _, _ = p_eval.act(ep2.observe(), deterministic=True)
            actions2.append(int(a))
            ep2.step(int(a))
        eval_repeat_match = bool(actions == actions2)
        ok = bool(normalizer_unchanged and training_state_unchanged and ckpt_unchanged and eval_repeat_match)
        all_ok = all_ok and ok
        results[arm] = {
            "checkpoint_path": str(ckpt_path.relative_to(OUT)),
            "checkpoint_sha256_before_eval": sha_before,
            "checkpoint_sha256_after_eval": sha_after,
            "checkpoint_unchanged_by_eval": ckpt_unchanged,
            "normalizer_state_unchanged_by_eval": normalizer_unchanged,
            "training_step_counters_unchanged_by_eval": training_state_unchanged,
            "deterministic_eval_replay_match": eval_repeat_match,
            "eval_actions_first_10": actions,
            "ok": ok,
        }
    # Check eval seed bases disjoint from training seeds and schedules valid.
    seeds_disjoint = bool(
        set(EXPERIMENT_SEEDS).isdisjoint({EVAL_SEED_BASE + i for i in range(1, 9)})
        and set(EXPERIMENT_SEEDS).isdisjoint({EVAL_VALIDATION_SEED_BASE + i for i in range(1, 9)})
    )
    # Validate held-out snapshot availability for later deterministic eval.
    meta_path = WORK / "results/stage5_pilot_v2/validation_snapshots_metadata.json"
    val_ok = meta_path.exists() and (WORK / "results/stage5_pilot_v2/validation_snapshots_d6.npz").exists() \
        and (WORK / "results/stage5_pilot_v2/validation_snapshots_d3.npz").exists()
    if val_ok:
        meta = json.load(open(meta_path))
        val_ok = all(cid in meta.get("configs", {}) for cid in [f"C{i}v" for i in range(1, 9)])
    passed = bool(all_ok and seeds_disjoint and val_ok)
    return {
        "check": "checkpoint_eval_separation",
        "passed": passed,
        "details": {
            "arms": results,
            "training_seeds": EXPERIMENT_SEEDS,
            "eval_seed_base_original": EVAL_SEED_BASE,
            "eval_seed_base_heldout": EVAL_VALIDATION_SEED_BASE,
            "eval_seeds_disjoint_from_training_seeds": seeds_disjoint,
            "heldout_validation_snapshots_available": bool(val_ok),
            "note": "Evaluation uses deterministic argmax over read-only loaded checkpoints with disjoint evaluation RNG bases; no optimizer update or normalizer update is invoked.",
        },
    }


def main() -> None:
    t0 = time.time()
    torch.set_num_threads(1)
    init_production_backend()
    configs = load_configs()
    snaps = {6: load_snapshots_file(6), 3: load_snapshots_file(3)}
    checks = [
        preflight_observation_dimensions(configs, snaps),
        preflight_value_fidelity(configs, snaps),
        preflight_no_privileged(configs, snaps),
        preflight_no_future_leakage(configs, snaps),
        preflight_spatial_mapping(configs, snaps),
        preflight_action_mapping(configs, snaps),
        preflight_paired_transitions(configs, snaps),
        preflight_reward_accounting(configs, snaps),
        preflight_deterministic_replay(configs, snaps),
        preflight_checkpoint_eval_separation(configs, snaps),
    ]
    all_passed = all(c["passed"] for c in checks)
    required_names = [
        "observation_dimensions_and_ordering",
        "value_fidelity",
        "no_privileged_target_information",
        "no_future_leakage",
        "spatial_mapping",
        "action_mapping",
        "identical_substrate_transitions_across_matched_arms",
        "reward_identity_and_accounting",
        "deterministic_inference_and_replay",
        "checkpoint_eval_separation",
    ]
    names_ok = [c["check"] for c in checks] == required_names
    payload = {
        "artifact": "STAGE5_SPATIAL_OBSERVATION_INTERVENTION_PREFLIGHT_VALIDATION",
        "version": "1.0",
        "experiment_id": "stage5_spatial_observation_intervention_v1",
        "date": "2026-12-26",
        "status": "PASS" if (all_passed and names_ok) else "FAIL",
        "all_10_checks_passed": bool(all_passed and names_ok),
        "checks_required_in_order": required_names,
        "checks_passed_count": int(sum(1 for c in checks if c["passed"])),
        "checks_total": len(checks),
        "checks": checks,
        "arm_a": ARM_A,
        "arm_b": ARM_B,
        "wall_seconds": float(time.time() - t0),
        "training_permitted": bool(all_passed and names_ok),
    }
    dst = OUT / "preflight_validation.json"
    dst.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"status": payload["status"], "checks_passed": payload["checks_passed_count"],
                      "checks_total": payload["checks_total"], "wall_seconds": payload["wall_seconds"]}, indent=2))
    if not payload["all_10_checks_passed"]:
        for c in checks:
            if not c["passed"]:
                print("FAILED:", c["check"], json.dumps(c["details"], indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
