"""Pre-training calibration, intervention validation and event-accounting tests.

Must be run and pass before main training/evaluation.  Writes
c_marginal_preflight.json, preflight_validation.json and
event_accounting_validation.json inside the isolated experiment directory.
"""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[1]
for _p in (str(WORK), str(OUT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from preflight.common import init_production_backend  # noqa: E402
from stage5.env_wrapper import load_configs, load_snapshots_file  # noqa: E402
from stage5_pilot_v2.config import validation_configs_from_train  # noqa: E402
from stage5_pilot_v2.env_v2 import PilotEpisode, load_validation_snapshots  # noqa: E402
from experiment_code.common import (  # noqa: E402
    CONDITIONS, EXPERIMENT_ID, EXPERIMENT_SEEDS, HORIZON, PPO_CONFIG,
    REWARD_MODE, TRAIN_EPISODES_PER_SEED, TRAIN_CONFIG_IDS, VALIDATION_CONFIG_IDS,
    C_MARGINAL_FILE, is_target_usable, make_c_stream, sha256_file,
    c_stream_seed, write_json,
)
from experiment_code.usability_env import UsabilityInformationEpisode  # noqa: E402
from experiment_code.usability_receiver import UsabilityReceiverPolicy  # noqa: E402
from experiment_code.run_training import get_configs, get_snapshots, make_policy  # noqa: E402
from experiment_code.accounting import account_event_records, account_trace  # noqa: E402

HARVEST, REST = 0, 1


def _calibrate_environment_only() -> Dict[str, Any]:
    t0 = time.time()
    configs = load_configs()
    val_configs = validation_configs_from_train(configs)
    snaps_train = {d: load_snapshots_file(d) for d in (3, 6)}
    snaps_val = load_validation_snapshots(6)

    # Mirror the training episode mixture: each C1..C8 at distances 6, 6, 3
    # (two d6 to one d3, matching the registered [6,3,6] cycle), fixed REST.
    rows: List[Dict[str, Any]] = []
    total_steps = 0
    total_usable = 0
    for cid in TRAIN_CONFIG_IDS:
        for dist in (6, 6, 3):
            ep = UsabilityInformationEpisode(
                "A_CURRENT", configs[cid], int(dist), snaps_train[int(dist)][cid],
                np.random.RandomState(0), reward_mode=REWARD_MODE, split="train",
                training_seed=0, c_marginal_rate=None)
            cnt = 0
            for _ in range(HORIZON):
                _, info = ep.step(REST)
                if info["pre_target_usable"]:
                    cnt += 1
            rows.append({"split": "train", "config_id": cid, "distance": int(dist),
                         "fixed_action": "REST", "pre_target_usable_steps": int(cnt),
                         "steps": HORIZON})
            total_steps += HORIZON
            total_usable += cnt
    p_train = float(total_usable / total_steps)
    val_rows = []
    val_steps = 0
    val_usable = 0
    for cid in VALIDATION_CONFIG_IDS:
        ep = UsabilityInformationEpisode(
            "A_CURRENT", val_configs[cid], 6, snaps_val[cid],
            np.random.RandomState(0), reward_mode=REWARD_MODE, split="validation",
            training_seed=0, c_marginal_rate=None)
        cnt = 0
        for _ in range(HORIZON):
            _, info = ep.step(REST)
            if info["pre_target_usable"]:
                cnt += 1
        val_rows.append({"split": "validation", "config_id": cid, "distance": 6,
                         "fixed_action": "REST", "pre_target_usable_steps": int(cnt),
                         "steps": HORIZON})
        val_steps += HORIZON
        val_usable += cnt
    p_val = float(val_usable / val_steps)
    out = {
        "artifact": "STAGE5_USABILITY_C_MARGINAL_PREFLIGHT",
        "version": "1.0",
        "method": "Environment-only fixed-action (receiver REST) target pre-step usability rate",
        "predicate": "target A < 0.01 and target M > 0.1 at pre-step decision state",
        "p_train_environment_only": p_train,
        "p_validation_environment_only": p_val,
        "train_k_ones_per_800": int(round(p_train * HORIZON)),
        "train_steps_total": int(total_steps),
        "train_usable_steps_total": int(total_usable),
        "validation_steps_total": int(val_steps),
        "validation_usable_steps_total": int(val_usable),
        "train_episode_rows": rows,
        "validation_episode_rows": val_rows,
        "wall_seconds": float(time.time() - t0),
    }
    write_json(C_MARGINAL_FILE, out)
    return out


def _episode(condition: str, cid: str = "C1", distance: int = 6,
             split: str = "train", seed: int = 955001,
             c_rate: float | None = None, rng_seed: int = 0) -> UsabilityInformationEpisode:
    configs = get_configs(split)
    snaps = get_snapshots(split, distance)
    return UsabilityInformationEpisode(
        condition, configs[cid], int(distance), snaps[cid],
        np.random.RandomState(rng_seed), reward_mode=REWARD_MODE,
        split=split, training_seed=seed, c_marginal_rate=c_rate)


def _test_observation_structure(c_rate: float) -> Dict[str, Any]:
    eps = {c: _episode(c, "C1", 6, "train", 955001, c_rate) for c in CONDITIONS}
    obs = {c: e.observe() for c, e in eps.items()}
    b_feat = float(obs["B_USABILITY_INFORMATION"][-1])
    # Direct pre-step state check before any step.
    st = eps["B_USABILITY_INFORMATION"].env.grid.states[eps["B_USABILITY_INFORMATION"].target]
    direct_pre = is_target_usable(st.activation, st.memory)
    prefix_b = bool(np.array_equal(obs["B_USABILITY_INFORMATION"][:32], obs["A_CURRENT"]))
    prefix_c = bool(np.array_equal(obs["C_SHUFFLED_USABILITY_CONTROL"][:32], obs["A_CURRENT"]))
    # D must match base PRIVILEGED episode exactly.
    configs = get_configs("train")
    snaps = get_snapshots("train", 6)
    base_d = PilotEpisode(configs["C1"], 6, "PRIVILEGED", snaps["C1"],
                          np.random.RandomState(0), reward_mode=REWARD_MODE)
    d_base_obs = bool(np.array_equal(obs["D_PRIVILEGED_REFERENCE"], base_d.observe()))
    shape_ok = (
        obs["A_CURRENT"].shape == (32,)
        and obs["B_USABILITY_INFORMATION"].shape == (33,)
        and obs["C_SHUFFLED_USABILITY_CONTROL"].shape == (33,)
        and obs["D_PRIVILEGED_REFERENCE"].shape == (32,)
        and eps["A_CURRENT"].obs_dim == 32
        and eps["B_USABILITY_INFORMATION"].obs_dim == 33
        and eps["C_SHUFFLED_USABILITY_CONTROL"].obs_dim == 33
        and eps["D_PRIVILEGED_REFERENCE"].obs_dim == 32
    )
    feature_values = [float(obs["B_USABILITY_INFORMATION"][32]), float(obs["C_SHUFFLED_USABILITY_CONTROL"][32])]
    passed = bool(shape_ok and prefix_b and prefix_c and b_feat == float(direct_pre)
                  and all(v in (0.0, 1.0) for v in feature_values)
                  and d_base_obs and np.all(np.isfinite(obs["B_USABILITY_INFORMATION"])))
    return {
        "check": "observation_dimensions_prefix_and_base_reproduction",
        "passed": passed,
        "details": {
            "shapes": {c: list(o.shape) for c, o in obs.items()},
            "obs_dim_properties": {c: int(e.obs_dim) for c, e in eps.items()},
            "B_C_prefix_exact_match_A": {"B": prefix_b, "C": prefix_c},
            "B_feature_equals_direct_prestep_usability": bool(b_feat == float(direct_pre)),
            "B_initial_feature": b_feat,
            "direct_initial_prestep_usable": bool(direct_pre),
            "C_initial_feature": feature_values[1],
            "D_obs_exact_match_base_PilotEpisode_PRIVILEGED": d_base_obs,
        },
    }


def _test_timing_and_no_leakage(c_rate: float) -> Dict[str, Any]:
    # Fixed action trace over 800 steps; check B feature exactly equals the
    # pre-step target predicate on every decision and is not the post-step flag.
    rng = np.random.RandomState(20261227)
    actions = [int(a) for a in rng.randint(0, 6, size=HORIZON)]
    # include an initial approach/rest pattern to exercise target usability transition
    for i in range(120):
        actions[i] = 2 if i % 2 == 0 else 1
    ep_b = _episode("B_USABILITY_INFORMATION", "C7", 6, "train", 955002, c_rate)
    mismatches = 0
    pre_vs_post_different = 0
    feature_values = []
    for t, a in enumerate(actions):
        obs = ep_b.observe()
        target_pre_AB = ep_b.target_state()
        direct_pre = is_target_usable(target_pre_AB[0], target_pre_AB[1])
        feature = float(obs[32])
        feature_values.append(feature)
        if feature != float(direct_pre):
            mismatches += 1
        _, info = ep_b.step(a)
        if bool(info["pre_target_usable"]) != bool(info["post_target_usable"]):
            pre_vs_post_different += 1
    # Branch test: same current state, different current action; observation at
    # decision t is identical and feature equals pre-state predicate.
    ep1 = _episode("B_USABILITY_INFORMATION", "C1", 6, "train", 955003, c_rate)
    ep2 = _episode("B_USABILITY_INFORMATION", "C1", 6, "train", 955003, c_rate)
    same_obs = bool(np.array_equal(ep1.observe(), ep2.observe()))
    f1 = float(ep1.observe()[32])
    ep1.step(REST); ep2.step(HARVEST)
    # At next decision, feature must depend only on new pre-step target state.
    next_f1, next_f2 = float(ep1.observe()[32]), float(ep2.observe()[32])
    st1 = ep1.target_state(); st2 = ep2.target_state()
    next_ok = (next_f1 == float(is_target_usable(st1[0], st1[1]))
               and next_f2 == float(is_target_usable(st2[0], st2[1])))
    passed = bool(mismatches == 0 and pre_vs_post_different > 0 and same_obs
                  and next_ok and set(feature_values).issubset({0.0, 1.0}))
    return {
        "check": "feature_timing_matches_prestep_state_and_no_future_leakage",
        "passed": passed,
        "details": {
            "steps_checked": HORIZON,
            "config": "C7 train d6 seed955002", 
            "B_feature_vs_direct_prestep_usability_mismatches": int(mismatches),
            "steps_where_prestep_and_poststep_usability_differ": int(pre_vs_post_different),
            "same_state_initial_observation_identical_before_action": same_obs,
            "branch_step0_actions": {"env1": "REST", "env2": "HARVEST"},
            "branch_next_feature_matches_each_prestep_state": bool(next_ok),
            "initial_feature_before_action": f1,
            "observed_feature_values_set": sorted(set(feature_values)),
        },
    }


def _test_c_control(c_rate: float) -> Dict[str, Any]:
    s1 = make_c_stream(c_rate, "train", 955001, "C1", 6)
    s2 = make_c_stream(c_rate, "train", 955001, "C1", 6)
    s3 = make_c_stream(c_rate, "train", 955002, "C1", 6)
    s4 = make_c_stream(c_rate, "train", 955001, "C2", 6)
    s5 = make_c_stream(c_rate, "validation", 955001, "C1v", 6)
    expected_k = int(round(c_rate * HORIZON))
    reproducible = bool(np.array_equal(s1, s2))
    differs_seed = bool(not np.array_equal(s1, s3))
    differs_config = bool(not np.array_equal(s1, s4))
    differs_split = bool(not np.array_equal(s1, s5))
    exact_marginal = bool(int(s1.sum()) == expected_k)
    # Run two C episodes with same key but different action traces; feature must
    # be identical (independent of actions / environment transitions).
    ep1 = _episode("C_SHUFFLED_USABILITY_CONTROL", "C1", 6, "train", 955001, c_rate)
    ep2 = _episode("C_SHUFFLED_USABILITY_CONTROL", "C1", 6, "train", 955001, c_rate)
    rng = np.random.RandomState(11)
    f1, f2 = [], []
    gt = []
    for t in range(300):
        a1 = int(rng.randint(0, 6)); a2 = int(rng.randint(0, 6))
        f1.append(float(ep1.observe()[32])); f2.append(float(ep2.observe()[32]))
        _, i1 = ep1.step(a1); _, i2 = ep2.step(a2)
        gt.append(bool(i1["pre_target_usable"]))
    action_independent = bool(np.array_equal(np.asarray(f1), np.asarray(f2)))
    corr_action = float(np.corrcoef(np.asarray(f1), np.asarray(f2))[0, 1]) if len(f1) > 1 else 0.0
    # Actual independence from contemporaneous pre-step usability on a B trace.
    ep_b = _episode("B_USABILITY_INFORMATION", "C1", 6, "train", 955001, c_rate)
    ep_c = _episode("C_SHUFFLED_USABILITY_CONTROL", "C1", 6, "train", 955001, c_rate)
    actual_b, actual_c = [], []
    for t in range(300):
        actual_b.append(float(ep_b.observe()[32]))
        actual_c.append(float(ep_c.observe()[32]))
        ep_b.step(1); ep_c.step(1)
    corr_bc = float(np.corrcoef(actual_b, actual_c)[0, 1]) if np.std(actual_c) > 0 and np.std(actual_b) > 0 else None
    passed = bool(reproducible and differs_seed and differs_config and differs_split
                  and exact_marginal and action_independent and abs(corr_action) > 0.999
                  and (corr_bc is None or abs(corr_bc) < 0.5))
    return {
        "check": "c_stream_reproducibility_exact_marginal_and_independence",
        "passed": passed,
        "details": {
            "marginal_rate_p_train": c_rate,
            "expected_ones_per_800": expected_k,
            "observed_ones_first_stream": int(s1.sum()),
            "same_key_reproducible_exact": reproducible,
            "different_training_seed_changes_stream": differs_seed,
            "different_config_changes_stream": differs_config,
            "different_split_changes_stream": differs_split,
            "exact_marginal_count": exact_marginal,
            "two_action_traces_same_C_feature_stream": action_independent,
            "correlation_between_two_C_stream_runs": corr_action,
            "correlation_C_feature_vs_B_actual_usability_300steps": corr_bc,
            "stream_seed_example": int(c_stream_seed("train", 955001, "C1", 6)),
            "action_independence_note": "C stream is generated from deterministic key only, before env interaction; verified identical under different action traces",
        },
    }


def _test_dynamics_invariance(c_rate: float) -> Dict[str, Any]:
    rng = np.random.RandomState(31415)
    actions = [int(a) for a in rng.randint(0, 6, size=240)]
    eps = {c: _episode(c, "C3", 6, "train", 955004, c_rate) for c in CONDITIONS}
    trace = {c: {k: [] for k in (
        "pre_pos", "post_pos", "reward_objective", "reward_original",
        "harvest_credited", "harvest_original", "target_pre", "target_post",
        "pre_target_usable", "post_target_usable", "recovery", "survival", "degradation",
    )} for c in CONDITIONS}
    for a in actions:
        obs_before = {c: ep.observe() for c, ep in eps.items()}
        for c, ep in eps.items():
            # verify base observation prefix at every decision
            obs = obs_before[c]
            if c in ("B_USABILITY_INFORMATION", "C_SHUFFLED_USABILITY_CONTROL"):
                ref_obs = obs_before["A_CURRENT"]
                if not np.array_equal(obs[:32], ref_obs):
                    raise RuntimeError(f"prefix mismatch condition {c}")
            reward, info = ep.step(a)
            rec = info["record"]
            t = trace[c]
            t["pre_pos"].append(info["pre_pos_r"])
            t["post_pos"].append(info["post_pos_r"])
            t["reward_objective"].append(float(reward))
            t["reward_original"].append(float(info["reward_original"]))
            t["harvest_credited"].append(float(info["harvest_credited"]))
            t["harvest_original"].append(float(info["harvest_original"]))
            t["target_pre"].append(info["target_pre"])
            t["target_post"].append(info["target_post"])
            t["pre_target_usable"].append(bool(info["pre_target_usable"]))
            t["post_target_usable"].append(bool(info["post_target_usable"]))
            t["recovery"].append(float(rec["recovery"]))
            t["survival"].append(float(rec["survival"]))
            t["degradation"].append(float(rec["degradation"]))
    diffs = {}
    all_equal = True
    for key in trace["A_CURRENT"]:
        arr_a = np.asarray(trace["A_CURRENT"][key])
        per = {}
        for c in CONDITIONS:
            arr = np.asarray(trace[c][key])
            if arr.dtype.kind in "fc":
                d = float(np.max(np.abs(arr.astype(float) - arr_a.astype(float)))) if arr.size else 0.0
            else:
                d = 0.0 if np.array_equal(arr, arr_a) else 1.0
            per[c] = d
            if d != 0.0:
                all_equal = False
        diffs[key] = per
    # Compare D to base PRIVILEGED with same actions too.
    configs = get_configs("train")
    snap = get_snapshots("train", 6)["C3"]
    base_d = PilotEpisode(configs["C3"], 6, "PRIVILEGED", snap,
                          np.random.RandomState(0), reward_mode=REWARD_MODE)
    ep_d = _episode("D_PRIVILEGED_REFERENCE", "C3", 6, "train", 955004, c_rate)
    d_base_exact = True
    for a in actions:
        od1, od2 = ep_d.observe(), base_d.observe()
        if not np.array_equal(od1, od2):
            d_base_exact = False
            break
        r1, i1 = ep_d.step(a); r2, i2 = base_d.step(a)
        if float(r1) != float(r2) or i1["post_pos_r"] != i2["post_pos_r"]:
            d_base_exact = False
            break
        if i1["reward_original"] != i2["reward_original"] or i1["harvest_credited"] != i2["harvest_credited"]:
            d_base_exact = False
            break
    passed = bool(all_equal and d_base_exact)
    return {
        "check": "dynamics_reward_termination_invariance_across_conditions",
        "passed": passed,
        "details": {
            "steps_checked": len(actions),
            "config": "C3 train d6; identical fixed action sequence across A/B/C/D",
            "max_differences_vs_A": diffs,
            "D_exact_match_base_PilotEpisode_PRIVILEGED_trace": d_base_exact,
            "note": "B/C add only the appended feature; D uses existing PRIVILEGED channel. No dynamics/reward changed.",
        },
    }


def _test_receiver_structure(c_rate: float) -> Dict[str, Any]:
    pols = {c: make_policy(c, 955001) for c in CONDITIONS}
    shapes = {}
    for c, p in pols.items():
        shapes[c] = {
            "obs_dim": int(p.obs_dim),
            "actor_first_weight": list(p.actor.fc1.weight.shape) if hasattr(p.actor, "fc1") else None,
            "actor_layers": [list(x.weight.shape) for x in p.actor.modules() if isinstance(x, torch.nn.Linear)],
            "critic_layers": [list(x.weight.shape) for x in p.critic.modules() if isinstance(x, torch.nn.Linear)],
            "param_count": int(sum(x.numel() for x in p.actor.parameters()) + sum(x.numel() for x in p.critic.parameters())),
        }
    # Locate linear layers robustly (attribute names may differ).
    a_layers = [list(x.weight.shape) for x in pols["A_CURRENT"].actor.modules() if isinstance(x, torch.nn.Linear)]
    b_layers = [list(x.weight.shape) for x in pols["B_USABILITY_INFORMATION"].actor.modules() if isinstance(x, torch.nn.Linear)]
    diff_only_first_actor = (
        len(a_layers) == len(b_layers)
        and a_layers[0][1] == 32 and b_layers[0][1] == 33
        and a_layers[0][0] == b_layers[0][0]
        and a_layers[1:] == b_layers[1:]
    )
    ca_layers = [list(x.weight.shape) for x in pols["A_CURRENT"].critic.modules() if isinstance(x, torch.nn.Linear)]
    cb_layers = [list(x.weight.shape) for x in pols["B_USABILITY_INFORMATION"].critic.modules() if isinstance(x, torch.nn.Linear)]
    diff_only_first_critic = (
        len(ca_layers) == len(cb_layers)
        and ca_layers[0][1] == 32 and cb_layers[0][1] == 33
        and ca_layers[0][0] == cb_layers[0][0]
        and ca_layers[1:] == cb_layers[1:]
    )
    # Preprocessing checks
    ep_a = _episode("A_CURRENT", "C1", 6, "train", 955001, c_rate)
    ep_b = _episode("B_USABILITY_INFORMATION", "C1", 6, "train", 955001, c_rate)
    oa, ob = ep_a.observe(), ep_b.observe()
    pa = pols["A_CURRENT"].preprocess(oa)
    pb = pols["B_USABILITY_INFORMATION"].preprocess(ob)
    pc = pols["C_SHUFFLED_USABILITY_CONTROL"].preprocess(
        _episode("C_SHUFFLED_USABILITY_CONTROL", "C1", 6, "train", 955001, c_rate).observe())
    prefix_match = bool(np.array_equal(pb[:32], pa))
    feature_passthrough = bool(pb[32] == ob[32] and pc[32] in (0.0, 1.0))
    # Action probability API returns normalized 6-vector
    _, probs = pols["B_USABILITY_INFORMATION"].action_probs(ob)
    probs_ok = bool(probs.shape == (6,) and np.all(probs >= 0) and abs(float(probs.sum()) - 1.0) < 1e-5)
    passed = bool(diff_only_first_actor and diff_only_first_critic and prefix_match
                  and feature_passthrough and probs_ok and
                  pols["A_CURRENT"].obs_dim == 32 and pols["B_USABILITY_INFORMATION"].obs_dim == 33)
    return {
        "check": "receiver_architecture_only_input_dim_changes_and_preprocessing",
        "passed": passed,
        "details": {
            "policy_structures": shapes,
            "actor_only_first_linear_input_width_changes": diff_only_first_actor,
            "critic_only_first_linear_input_width_changes": diff_only_first_critic,
            "A_actor_linear_layers": a_layers,
            "B_actor_linear_layers": b_layers,
            "A_critic_linear_layers": ca_layers,
            "B_critic_linear_layers": cb_layers,
            "B_preprocessed_prefix_32_exact_match_A": prefix_match,
            "B_C_feature_passthrough_unchanged_by_preprocessing": feature_passthrough,
            "B_action_probabilities_normalized": probs_ok,
            "PPO_hparams": PPO_CONFIG,
        },
    }


def _synthetic_records(target=(5, 5)):
    usable = (0.002, 0.5)
    unusable = (0.05, 0.5)
    def rec(pre, post, action, pre_us, post_us, h_orig=0.0, h_cred=0.0):
        return {
            "pre_pos_r": pre, "post_pos_r": post, "receiver_action": action,
            "target_pre": pre_us, "target_post": post_us,
            "pre_target_usable": bool(pre_us[0] < 0.01 and pre_us[1] > 0.1),
            "target_usable_post": bool(post_us[0] < 0.01 and post_us[1] > 0.1),
            "harvest_original": h_orig, "harvest_credited": h_cred,
        }
    rows = [
        rec((5, 5), (5, 5), 1, usable, usable),                 # usable occupancy, no harvest
        rec((5, 5), (5, 5), 0, usable, usable, 0.5, 0.5),       # usable-target HARVEST reward
        rec((5, 5), (5, 5), 0, unusable, unusable, 0.4, 0.4),   # unusable-target HARVEST reward
        rec((4, 5), (5, 5), 4, usable, usable),                 # post-step occupancy/discovery
        rec((5, 5), (4, 5), 5, usable, unusable),               # pre-step occupancy only
        rec((2, 2), (2, 2), 0, usable, usable, 0.3, 0.0),       # HARVEST elsewhere (original reward only)
        rec((5, 5), (5, 5), 0, unusable, unusable, 0.2, 0.2),   # unusable harvest reward again
        rec((2, 2), (2, 2), 2, unusable, unusable),             # move elsewhere
        rec((5, 5), (5, 5), 0, usable, usable, 0.6, 0.6),       # usable-target HARVEST reward
        rec((5, 5), (5, 5), 1, usable, usable),                 # usable occupancy, no harvest
    ]
    return rows, target


def _validate_synthetic_events() -> Dict[str, Any]:
    rows, target = _synthetic_records()
    acc = account_event_records(rows, target)
    c = acc["counts"]; r = acc["rewards"]; rates = acc["harvest_action_rates"]
    expected = {
        "steps": 10,
        "harvest_selected_steps": 5,
        "occupancy_pre_steps": 7,
        "occupancy_post_steps": 7,
        "usable_target_occupancy_pre_steps": 5,
        "unusable_target_occupancy_pre_steps": 2,
        "usable_target_occupancy_post_steps": 5,
        "unusable_target_occupancy_post_steps": 2,
        "discovery_post_steps": 5,
        "discovery_pre_steps": 5,
        "harvest_at_target_pre_steps": 4,
        "harvest_at_usable_target_pre_steps": 2,
        "harvest_at_unusable_target_pre_steps": 2,
        "harvest_at_target_post_steps": 4,
        "harvest_at_usable_target_post_steps": 2,
        "harvest_at_unusable_target_post_steps": 2,
        "harvest_away_pre_steps": 1,
        "harvest_away_post_steps": 1,
        "harvest_at_usable_target_pre_reward": 1.1,
        "harvest_at_unusable_target_pre_reward": 0.6,
        "harvest_at_target_credited_reward": 1.7,
        "harvest_at_target_original_reward": 1.7,
        "reward_from_harvesting_elsewhere_original": 0.3,
        "reward_from_harvesting_elsewhere_credited": 0.0,
        "at_usable_target_pre_harvest_rate": 2 / 5,
        "at_unusable_target_pre_harvest_rate": 2 / 2,
        "at_usable_target_pre_harvest_denominator_steps": 5,
        "at_unusable_target_pre_harvest_denominator_steps": 2,
    }
    actual = {
        "steps": acc["steps"],
        "harvest_selected_steps": c["harvest_selected_steps"],
        "occupancy_pre_steps": c["occupancy_pre_steps"],
        "occupancy_post_steps": c["occupancy_post_steps"],
        "usable_target_occupancy_pre_steps": c["usable_target_occupancy_pre_steps"],
        "unusable_target_occupancy_pre_steps": c["unusable_target_occupancy_pre_steps"],
        "usable_target_occupancy_post_steps": c["usable_target_occupancy_post_steps"],
        "unusable_target_occupancy_post_steps": c["unusable_target_occupancy_post_steps"],
        "discovery_post_steps": c["discovery_post_steps"],
        "discovery_pre_steps": c["discovery_pre_steps"],
        "harvest_at_target_pre_steps": c["harvest_at_target_pre_steps"],
        "harvest_at_usable_target_pre_steps": c["harvest_at_usable_target_pre_steps"],
        "harvest_at_unusable_target_pre_steps": c["harvest_at_unusable_target_pre_steps"],
        "harvest_at_target_post_steps": c["harvest_at_target_post_steps"],
        "harvest_at_usable_target_post_steps": c["harvest_at_usable_target_post_steps"],
        "harvest_at_unusable_target_post_steps": c["harvest_at_unusable_target_post_steps"],
        "harvest_away_pre_steps": c["harvest_away_pre_steps"],
        "harvest_away_post_steps": c["harvest_away_post_steps"],
        "harvest_at_usable_target_pre_reward": r["harvest_at_usable_target_pre_credited_reward"],
        "harvest_at_unusable_target_pre_reward": r["harvest_at_unusable_target_pre_credited_reward"],
        "harvest_at_target_credited_reward": r["harvest_at_target_credited_reward"],
        "harvest_at_target_original_reward": r["harvest_at_target_original_reward"],
        "reward_from_harvesting_elsewhere_original": r["reward_from_harvesting_elsewhere_original"],
        "reward_from_harvesting_elsewhere_credited": r["reward_from_harvesting_elsewhere_credited"],
        "at_usable_target_pre_harvest_rate": rates["at_usable_target_pre_harvest_rate"],
        "at_unusable_target_pre_harvest_rate": rates["at_unusable_target_pre_harvest_rate"],
        "at_usable_target_pre_harvest_denominator_steps": rates["at_usable_target_pre_harvest_denominator_steps"],
        "at_unusable_target_pre_harvest_denominator_steps": rates["at_unusable_target_pre_harvest_denominator_steps"],
    }
    mismatches = {}
    for k, v in expected.items():
        if isinstance(v, float):
            if not (actual[k] is not None and abs(actual[k] - v) < 1e-9):
                mismatches[k] = {"expected": v, "actual": actual[k]}
        else:
            if actual[k] != v:
                mismatches[k] = {"expected": v, "actual": actual[k]}
    passed = bool(not mismatches and acc["predicate_consistency"]["pre_usable_flag_matches_A_M"]
                  and acc["predicate_consistency"]["post_usable_flag_matches_A_M"])
    return {
        "test": "synthetic_event_accounting_all_predicates_distinct",
        "passed": passed,
        "expected": expected,
        "actual": actual,
        "mismatches": mismatches,
        "full_accounting_output": acc,
    }


def _validate_historical_crosschecks() -> List[Dict[str, Any]]:
    results = []
    # 1) Prior C7v discrepancy (post-step metrics from protected raw NPZ)
    p = WORK / "results/stage5_pilot_v2/final_pilot3/eval_raw/UTD_RAW/seed952002/validation_d6_C7v.npz"
    z = np.load(p)
    target = np.array([19, 11])
    pos = z["receiver_positions"]
    tu = z["target_usable"].astype(bool)
    at = (pos[:, 0] == target[0]) & (pos[:, 1] == target[1])
    disc = at & tu
    hat = (z["actions"] == 0) & at
    first_elig = int(np.argmax(tu)) + 1 if tu.any() else None
    first_occ = int(np.argmax(at)) + 1 if at.any() else None
    checks = {
        "first_eligible_step": first_elig == 85,
        "first_target_occupancy_step": first_occ == 121,
        "discovery_post_steps": int(disc.sum()) == 0,
        "harvest_at_target_steps": int(hat.sum()) == 0,
        "harvest_at_target_credited_reward": float(z["harvest_credited"][hat].sum()) == 0.0,
        "step85_target_usable": bool(tu[84]) is True,
        "step121_at_target_not_usable": bool(at[120]) and not bool(tu[120]),
        "target_A_step119_above_threshold": bool(float(z["target_A"][118]) > 0.01),
    }
    results.append({
        "test": "historical_c7v_discrepancy_reconstruction_from_raw",
        "raw_file": str(p.relative_to(WORK)),
        "raw_sha256": sha256_file(p),
        "passed": bool(all(checks.values())),
        "checks": checks,
        "reconstructed": {
            "first_eligible_step_1based": first_elig,
            "first_target_occupancy_step_1based": first_occ,
            "discovery_post_steps": int(disc.sum()),
            "harvest_at_target_steps": int(hat.sum()),
            "harvest_at_target_credited_reward": float(z["harvest_credited"][hat].sum()),
            "definition_note": "raw NPZ target_usable is post-step; occupancy is post-step position; discovery = at_target_post AND target_usable_post; harvest_at_target = HARVEST action AND post at_target",
        },
        "conclusion": "RESOLVED_VALID: first eligible step (85) and first occupancy step (121) use different predicates; occupancy occurred while target was unusable, so discovery remained 0.",
    })
    # 2) PRIVILEGED occupancy without HARVEST selection or credited reward
    p2 = WORK / "results/stage5_pilot_v2/final_pilot3/eval_raw/PRIVILEGED/seed952001/validation_d6_C1v.npz"
    z2 = np.load(p2)
    t2 = np.array(validation_configs_from_train(load_configs())["C1v"]["target"])
    pos2 = z2["receiver_positions"]
    at2 = (pos2[:, 0] == t2[0]) & (pos2[:, 1] == t2[1])
    hat2 = (z2["actions"] == 0) & at2
    checks2 = {
        "occupancy_steps_positive": int(at2.sum()) > 0,
        "harvest_at_target_steps_zero": int(hat2.sum()) == 0,
        "harvest_at_target_credited_reward_zero": float(z2["harvest_credited"][hat2].sum()) == 0.0,
        "target_usable_post_steps_positive": int(z2["target_usable"].sum()) > 0,
    }
    results.append({
        "test": "historical_privileged_occupancy_without_harvest_reward",
        "raw_file": str(p2.relative_to(WORK)),
        "raw_sha256": sha256_file(p2),
        "passed": bool(all(checks2.values())),
        "checks": checks2,
        "reconstructed": {
            "occupancy_post_steps": int(at2.sum()),
            "usable_target_occupancy_post_steps": int((at2 & z2["target_usable"].astype(bool)).sum()),
            "harvest_at_target_steps": int(hat2.sum()),
            "harvest_at_target_credited_reward": float(z2["harvest_credited"][hat2].sum()),
        },
        "conclusion": "PRIVILEGED occupies usable target states yet selects no HARVEST; occupancy/discovery does not imply harvest or harvest reward.",
    })
    # 3) NO_RECOVERY seed954002 C6v: target HARVEST reward while target unusable
    p3 = WORK / "results/stage5_pilot_v2/recovery_incentive_isolation/eval_raw/PRIVILEGED_NO_RECOVERY/seed954002/validation_d6_C6v.npz"
    z3 = np.load(p3)
    target3 = validation_configs_from_train(load_configs())["C6v"]["target"]
    acc3 = account_trace(
        target=target3,
        pre_positions=z3["pre_pos_receiver"], post_positions=z3["post_pos_receiver"],
        actions=z3["actions"].astype(int),
        pre_target_usable=z3["target_usable_pre"].astype(bool),
        post_target_usable=z3["target_usable"].astype(bool),
        pre_target_A=z3["target_A_pre"], pre_target_M=z3["target_M_pre"],
        post_target_A=z3["target_A_post"], post_target_M=z3["target_M_post"],
        harvest_original=z3["harvest_original"], harvest_credited=z3["harvest_credited"],
        reward_objective=z3["reward_objective"], reward_original=z3["reward_original"],
        recovery_reward=z3["reward_recovery"], survival_reward=z3["reward_survival"],
        degradation_reward=z3["reward_degradation"], shaping_reward=z3["shaping_reward"],
    )
    # The recovery raw file already includes at_target_pre/post and target-discovered.
    c3 = acc3["counts"]; r3 = acc3["rewards"]
    checks3 = {
        "at_target_pre_steps_positive": c3["occupancy_pre_steps"] > 0,
        "target_usable_pre_zero": c3["target_usable_pre_steps"] == 0,
        "target_usable_post_zero": c3["target_usable_post_steps"] == 0,
        "usable_target_occupancy_post_zero": c3["usable_target_occupancy_post_steps"] == 0,
        "discovery_post_steps_zero": c3["discovery_post_steps"] == 0,
        "harvest_at_target_pre_steps_positive": c3["harvest_at_target_pre_steps"] > 0,
        "harvest_at_unusable_target_pre_steps_equals_hat": c3["harvest_at_unusable_target_pre_steps"] == c3["harvest_at_target_pre_steps"],
        "harvest_at_target_credited_reward_positive": r3["harvest_at_target_credited_reward"] > 0.0,
        "harvest_at_unusable_target_pre_credited_reward_positive": r3["harvest_at_unusable_target_pre_credited_reward"] > 0.0,
    }
    # Verify against precomputed raw flags
    checks3["matches_raw_target_usable_pre"] = bool(int(z3["target_usable_pre"].sum()) == 0)
    checks3["matches_raw_harvest_at_target"] = bool(np.array_equal(
        z3["harvest_at_target"].astype(bool),
        (z3["actions"] == 0) & z3["at_target_post"].astype(bool)))
    results.append({
        "test": "historical_harvest_at_unusable_target_with_reward_and_zero_discovery",
        "raw_file": str(p3.relative_to(WORK)),
        "raw_sha256": sha256_file(p3),
        "passed": bool(all(checks3.values())),
        "checks": checks3,
        "reconstructed": {
            "at_target_pre_steps": c3["occupancy_pre_steps"],
            "at_target_post_steps": c3["occupancy_post_steps"],
            "target_usable_pre_steps": c3["target_usable_pre_steps"],
            "target_usable_post_steps": c3["target_usable_post_steps"],
            "usable_target_occupancy_post_steps": c3["usable_target_occupancy_post_steps"],
            "discovery_post_steps": c3["discovery_post_steps"],
            "harvest_at_target_pre_steps": c3["harvest_at_target_pre_steps"],
            "harvest_at_unusable_target_pre_steps": c3["harvest_at_unusable_target_pre_steps"],
            "harvest_at_target_credited_reward": r3["harvest_at_target_credited_reward"],
            "harvest_at_usable_target_pre_credited_reward": r3["harvest_at_usable_target_pre_credited_reward"],
            "harvest_at_unusable_target_pre_credited_reward": r3["harvest_at_unusable_target_pre_credited_reward"],
        },
        "conclusion": "Harvest-at-target reward is credited at an unusable target while discovery stays 0; harvest reward and discovery are distinct events and pre-step vs post-step target usability are distinct.",
    })
    return results


def main() -> None:
    init_production_backend()
    torch.set_num_threads(1)
    print("Calibrating C marginal from environment-only fixed-REST preflight...", flush=True)
    calib = _calibrate_environment_only()
    c_rate = float(calib["p_train_environment_only"])
    print(f"p_train={c_rate:.6f} p_val={calib['p_validation_environment_only']:.6f} "
          f"k={calib['train_k_ones_per_800']}", flush=True)
    checks = [
        _test_observation_structure(c_rate),
        _test_timing_and_no_leakage(c_rate),
        _test_c_control(c_rate),
        _test_dynamics_invariance(c_rate),
        _test_receiver_structure(c_rate),
    ]
    preflight = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_PREFLIGHT_VALIDATION",
        "version": "1.0", "experiment_id": EXPERIMENT_ID,
        "all_passed": bool(all(c["passed"] for c in checks)),
        "checks": checks,
        "c_marginal_calibration_summary": {
            "p_train_environment_only": c_rate,
            "p_validation_environment_only": calib["p_validation_environment_only"],
            "train_k_ones_per_800": calib["train_k_ones_per_800"],
            "calibration_file": "c_marginal_preflight.json",
        },
    }
    write_json(OUT / "preflight_validation.json", preflight)

    synth = _validate_synthetic_events()
    hist = _validate_historical_crosschecks()
    event_val = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_EVENT_ACCOUNTING_VALIDATION",
        "version": "1.0", "experiment_id": EXPERIMENT_ID,
        "executed_before_main_run": True,
        "all_passed": bool(synth["passed"] and all(h["passed"] for h in hist)),
        "metric_definitions": {
            "target_occupancy_pre": "pre-decision receiver position equals target",
            "target_occupancy_post": "post-step receiver position equals target",
            "target_usable": "target cell A < 0.01 and M > 0.1; pre and post recorded separately",
            "discovery_post": "post-step at target AND post-step target usable (existing pilot-v2 definition)",
            "discovery_pre": "pre-decision at target AND pre-step target usable",
            "harvest_selection": "action == HARVEST (action index 0), anywhere",
            "harvest_at_target": "action == HARVEST and receiver at target (no movement on HARVEST; pre/post same)",
            "harvest_at_usable_target_pre": "action == HARVEST and pre-decision at target and pre-step target usable",
            "harvest_at_unusable_target_pre": "action == HARVEST and pre-decision at target and pre-step target unusable",
            "harvest_at_usable_target_reward": "sum of wrapper harvest_credited on harvest_at_usable_target_pre steps",
            "harvest_at_target_reward": "sum of wrapper harvest_credited on harvest_at_target steps (existing V2-I1 rule)",
            "reward_from_harvesting_elsewhere": "sum harvest_original and harvest_credited on HARVEST steps away from target (credited is 0 under target_harvest_shaped)",
        },
        "primary_outcome_definition": "harvest_at_usable_target_reward_per_episode = episode sum of harvest_credited on steps with action==HARVEST, pre_pos==target, and pre-step target usable; averaged over the 8 held-out validation episodes per seed.",
        "synthetic_test": synth,
        "historical_raw_crosschecks": hist,
    }
    write_json(OUT / "event_accounting_validation.json", event_val)
    print(f"Preflight all_passed={preflight['all_passed']} event_accounting all_passed={event_val['all_passed']}", flush=True)
    if not preflight["all_passed"] or not event_val["all_passed"]:
        for c in checks:
            if not c["passed"]:
                print("FAILED preflight check:", c["check"], json.dumps(c["details"], indent=1)[:2000], flush=True)
        if not synth["passed"]:
            print("FAILED synthetic event test:", json.dumps(synth["mismatches"], indent=1), flush=True)
        for h in hist:
            if not h["passed"]:
                print("FAILED historical check:", h["test"], json.dumps(h["checks"], indent=1), flush=True)
        raise SystemExit(1)
    print("PREFLIGHT PASSED", flush=True)


if __name__ == "__main__":
    main()
