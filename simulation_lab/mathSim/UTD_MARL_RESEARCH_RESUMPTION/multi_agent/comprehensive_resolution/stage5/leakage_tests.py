"""Automated leakage and observation-validation tests for Stage 5.

Training is forbidden unless every test passes.  Tests are run independently for
each registered condition and cover:
  * observation source isolation (no target/sender/privileged/eval metadata)
  * no future observation in the history window
  * BLIND removes substrate channels
  * spatial scramble preserves field marginals and resource/position
  * scalar and UTD per-frame observation dimensions match (32)
  * temporal shuffle preserves the history multiset and uses only past frames
  * independent actor/critic parameters and no cross-condition parameter sharing
  * static separation of oracle privileges from the receiver policy
"""
from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch

from .env_wrapper import (
    CONDITION_SPECS,
    OBS_DIM_UTD,
    SCRAMBLE_PERM,
    Stage5Episode,
    load_configs,
    load_snapshots_file,
    transform_utd_scrambled_full,
)
from .receiver import ReceiverPolicy
from preflight.scalar_observation_wrapper import (
    transform_scalar_observation,
    transform_utd_observation,
    scalar_observation_from_env,
)


def _check(name: str, passed: bool, detail: Any = None) -> Dict[str, Any]:
    return {"test": name, "passed": bool(passed), "detail": detail}


def _make_episode(condition: str, seed: int = 12345, config_id: str = "C1"):
    configs = load_configs()
    snaps = load_snapshots_file(6)
    rng = np.random.RandomState(seed)
    ep = Stage5Episode(configs[config_id], 6, condition, snaps[config_id], rng)
    return ep


def test_condition(condition: str) -> List[Dict[str, Any]]:
    spec = CONDITION_SPECS[condition]
    results: List[Dict[str, Any]] = []
    ep = _make_episode(condition, seed=101)
    frame = ep._obs_frame()
    results.append(_check(
        f"{condition}:frame_shape_dim",
        frame.shape == (OBS_DIM_UTD,) and ep.obs_dim == OBS_DIM_UTD * spec["H"]
        and ep.observe().shape == (ep.obs_dim,),
        {"frame_shape": list(frame.shape), "obs_dim": ep.obs_dim,
         "expected": OBS_DIM_UTD * spec["H"]},
    ))
    results.append(_check(
        f"{condition}:observation_finite",
        bool(np.all(np.isfinite(ep.observe()))),
        {"finite": bool(np.all(np.isfinite(ep.observe())))},
    ))

    # BLIND / scalar structural checks
    if condition in ("C_H1", "C_H5"):
        blocks = frame[:30].reshape(5, 6)
        results.append(_check(
            f"{condition}:substrate_channels_zero",
            bool(np.all(blocks[:, :5] == 0.0)),
            {"max_substrate": float(np.max(np.abs(blocks[:, :5])))},
        ))
        results.append(_check(
            f"{condition}:resource_and_position_preserved",
            bool(np.any(blocks[:, 5] != 0.0) and np.any(frame[30:32] != 0.0)),
            {"resource_max": float(np.max(blocks[:, 5])),
             "position": frame[30:32].tolist()},
        ))
    if condition == "B_H1":
        results.append(_check(
            "B_H1:scalar_padding_zero",
            bool(np.all(frame[12:] == 0.0)),
            {"max_pad": float(np.max(np.abs(frame[12:])))},
        ))
        o12 = transform_scalar_observation(
            scalar_observation_from_env(ep.env, 1, ep.sf), "RAW")
        results.append(_check(
            "B_H1:scalar_source_matches",
            bool(np.allclose(frame[:12], o12)),
            {"max_diff": float(np.max(np.abs(frame[:12] - o12)))},
        ))
    if condition == "E_H1":
        raw = np.asarray(ep.env._obs_single(1), dtype=np.float32)
        scr = transform_utd_scrambled_full(raw)
        raw_blocks = raw[:30].reshape(5, 6)
        scr_blocks = scr[:30].reshape(5, 6)
        marginals_ok = True
        for f in range(5):
            if not np.allclose(np.sort(raw_blocks[:, f]), np.sort(scr_blocks[:, f])):
                marginals_ok = False
        results.append(_check(
            "E_H1:marginals_preserved",
            marginals_ok,
            {"field_sorted_match": marginals_ok},
        ))
        results.append(_check(
            "E_H1:resource_position_unchanged",
            bool(np.allclose(raw_blocks[:, 5], scr_blocks[:, 5])
                 and np.allclose(raw[30:], scr[30:])),
            {},
        ))
        results.append(_check(
            "E_H1:spatial_correspondence_destroyed",
            bool(not np.allclose(raw_blocks[:, 1], scr_blocks[:, 1])),
            {"M_changed": bool(not np.allclose(raw_blocks[:, 1], scr_blocks[:, 1]))},
        ))
        # permutation applied per field with frozen permutation
        results.append(_check(
            "E_H1:frozen_permutation",
            tuple(SCRAMBLE_PERM) == (2, 0, 4, 1, 3),
            {"perm": list(SCRAMBLE_PERM)},
        ))
    if condition == "F_H5":
        results.append(_check(
            "F_H5:shuffle_enabled_H5",
            bool(spec["shuffle_history"] and spec["H"] == 5),
            {"spec": spec},
        ))

    # Source isolation: mutation of target/sender metadata and eval labels must not
    # change the observation frame.
    ep2 = _make_episode(condition, seed=101)
    f_before = ep2._obs_frame().copy()
    ep2.target = (99, 99)
    ep2.config = {"target": [99, 99], "park": [98, 98]}
    ep2.last_info = {"discovery": True, "reward": 1234.0, "eval_label": "success"}
    f_after = ep2._obs_frame().copy()
    results.append(_check(
        f"{condition}:no_target_or_eval_label_in_obs",
        bool(np.allclose(f_before, f_after)),
        {"max_diff": float(np.max(np.abs(f_before - f_after)))},
    ))
    # Sender position mutation without changing substrate/resource must not change obs.
    ep3 = _make_episode(condition, seed=101)
    f3a = ep3._obs_frame().copy()
    ep3.env.pos[0] = (0, 0)
    f3b = ep3._obs_frame().copy()
    results.append(_check(
        f"{condition}:no_sender_coordinate_in_obs",
        bool(np.allclose(f3a, f3b)),
        {"max_diff": float(np.max(np.abs(f3a - f3b)))},
    ))

    # Causal history: only frames already observed appear; shuffle preserves multiset.
    ep4 = _make_episode(condition, seed=101)
    seen_frames = [ep4._obs_frame().copy()]
    for _ in range(3):
        ep4.step(1)  # REST
        seen_frames.append(ep4._obs_frame().copy())
    observed_frames = list(ep4._frames)
    allowed = all(any(np.allclose(fr, sf) for sf in seen_frames) for fr in observed_frames)
    results.append(_check(
        f"{condition}:history_contains_only_past_frames",
        allowed and len(observed_frames) == spec["H"],
        {"history_len": len(observed_frames), "H": spec["H"]},
    ))
    inp = ep4.observe()
    chunks = [inp[i * OBS_DIM_UTD:(i + 1) * OBS_DIM_UTD] for i in range(spec["H"])]
    multiset_ok = True
    for c in chunks:
        matches = sum(1 for fr in observed_frames if np.allclose(c, fr))
        if matches == 0:
            multiset_ok = False
    results.append(_check(
        f"{condition}:observe_preserves_history_multiset",
        multiset_ok,
        {"H": spec["H"]},
    ))
    if spec["shuffle_history"]:
        # Repeated calls should not always produce identical order, while preserving multiset.
        orders = set()
        for _ in range(12):
            inp2 = ep4.observe()
            chunks2 = [inp2[i * OBS_DIM_UTD:(i + 1) * OBS_DIM_UTD]
                       for i in range(spec["H"])]
            order = tuple(int(np.argmin([np.sum((c - fr) ** 2) for fr in observed_frames]))
                          for c in chunks2)
            orders.add(order)
        results.append(_check(
            "F_H5:temporal_order_shuffled",
            len(orders) > 1,
            {"distinct_orders_seen": len(orders)},
        ))
    return results


def test_global() -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    # Comparable per-frame dimensions across UTD/scalar/blind/scrambled conditions
    dims = {}
    for cond in ("A_H1", "B_H1", "C_H1", "E_H1", "F_H5"):
        ep = _make_episode(cond, seed=7)
        dims[cond] = int(ep.obs_dim)
    results.append(_check(
        "global:per_frame_dimension_32_and_H_scaling",
        dims["A_H1"] == dims["B_H1"] == dims["C_H1"] == dims["E_H1"] == 32
        and dims["F_H5"] == 160,
        dims,
    ))
    # Independent actor/critic and cross-condition parameter independence
    pa = ReceiverPolicy(obs_dim=32, seed=11)
    pb = ReceiverPolicy(obs_dim=32, seed=11)
    actor_params = {p.data_ptr() for p in pa.actor.parameters()}
    critic_params = {p.data_ptr() for p in pa.critic.parameters()}
    other_params = {p.data_ptr() for p in pb.actor.parameters()} | {
        p.data_ptr() for p in pb.critic.parameters()}
    results.append(_check(
        "global:actor_critic_parameters_independent",
        len(actor_params & critic_params) == 0 and len(actor_params) > 0
        and len(critic_params) > 0,
        {"n_actor": len(actor_params), "n_critic": len(critic_params)},
    ))
    results.append(_check(
        "global:no_cross_condition_parameter_sharing",
        len((actor_params | critic_params) & other_params) == 0,
        {},
    ))
    # Mutating one policy does not mutate another
    with torch.no_grad():
        first_param = next(pa.actor.parameters())
        first_param.add_(1.0)
    pb_unchanged = all(
        torch.equal(x, y) for x, y in zip(pa.actor.state_dict().values(),
                                          pb.actor.state_dict().values())) is False
    results.append(_check(
        "global:policy_state_dicts_separate_objects",
        pa.actor.state_dict()["action_head.weight"].data_ptr()
        != pb.actor.state_dict()["action_head.weight"].data_ptr() and pb_unchanged,
        {},
    ))
    # Static signature checks: policy act takes only observation/deterministic
    sig = inspect.signature(ReceiverPolicy.act)
    results.append(_check(
        "global:receiver_act_signature_no_privileged_args",
        list(sig.parameters.keys()) == ["self", "obs_raw", "deterministic"],
        {"params": list(sig.parameters.keys())},
    ))
    # Static source separation: receiver.py must not import oracle or reference target
    recv_src = (Path(__file__).parent / "receiver.py").read_text(encoding="utf-8")
    forbidden = ["oracle", "target", "config[", "privileged"]
    found = [w for w in forbidden if w in recv_src.lower()]
    results.append(_check(
        "global:receiver_source_no_oracle_target_privileged",
        len(found) == 0,
        {"found": found},
    ))
    # Transform signatures accept only obs/arm or obs
    sig_utd = inspect.signature(transform_utd_observation)
    sig_scalar = inspect.signature(transform_scalar_observation)
    results.append(_check(
        "global:transform_signatures_restricted",
        list(sig_utd.parameters.keys()) == ["obs", "arm"]
        and list(sig_scalar.parameters.keys()) == ["obs", "arm"],
        {},
    ))
    # Oracle module is separate from env observation module
    env_src = (Path(__file__).parent / "env_wrapper.py").read_text(encoding="utf-8")
    results.append(_check(
        "global:env_wrapper_no_oracle_import",
        "oracle" not in env_src.lower(),
        {},
    ))
    return results


def run_all_tests() -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    for cond in CONDITION_SPECS:
        results.extend(test_condition(cond))
    results.extend(test_global())
    failed = [r for r in results if not r["passed"]]
    return {
        "artifact": "STAGE5_LEAKAGE_AND_OBSERVATION_VALIDATION",
        "version": "1.0",
        "conditions_tested": list(CONDITION_SPECS),
        "n_tests": len(results),
        "n_passed": len(results) - len(failed),
        "n_failed": len(failed),
        "all_passed": len(failed) == 0,
        "failed_tests": failed,
        "tests": results,
    }
