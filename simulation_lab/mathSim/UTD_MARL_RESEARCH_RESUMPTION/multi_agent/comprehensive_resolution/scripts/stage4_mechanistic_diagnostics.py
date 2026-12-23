"""Stage 4 mechanistic diagnostics: observation distributions, substrate
accessibility, and controller response.

All computations read recorded production raw trajectories or run a sender-only
production simulation for true-field accessibility.  Privileged oracle
diagnostics are kept in a separate section and are never used as deployable
Gate B evidence.  Associational, interventional-controller-input, and
closed-loop channel-removal results are labelled separately.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import (
    RESULTS_DIR,
    MANIFESTS_DIR,
    init_production_backend,
    manhattan,
    write_json,
)
from preflight.scalar_observation_wrapper import (
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
    log_transform,
)
from preflight.stage4_runner import ODLGSController, sender_action

UTD_FIELDS = ("A", "M", "D", "B", "S")
BLOCK_OFFSETS = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))
BLOCK_NAMES = ("self", "N", "S", "W", "E")
DIST_BINS = ("0", "1", "2", "3", "4-5", "6-10", "11+")
ARM_UTD_DEPLOYABLE = ("RAW", "LOG", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY")
ARM_SCALAR = ("SCALAR_RAW", "SCALAR_LOG", "SCALAR_BLIND", "SCALAR_SCRAMBLED")


def _dist_bin(d: int) -> str:
    if d <= 3:
        return str(d)
    if d <= 5:
        return "4-5"
    if d <= 10:
        return "6-10"
    return "11+"


def _stats(values: Sequence[float]) -> Optional[Dict[str, Any]]:
    if len(values) == 0:
        return None
    a = np.asarray(values, dtype=np.float64)
    return {
        "n": int(a.size),
        "mean": float(np.mean(a)),
        "std": float(np.std(a)),
        "min": float(np.min(a)),
        "max": float(np.max(a)),
        "median": float(np.median(a)),
        "p05": float(np.percentile(a, 5)),
        "p25": float(np.percentile(a, 25)),
        "p75": float(np.percentile(a, 75)),
        "p95": float(np.percentile(a, 95)),
        "p99": float(np.percentile(a, 99)),
        "zero_fraction": float(np.mean(a == 0.0)),
        "positive_fraction": float(np.mean(a > 0.0)),
    }


def _load_records() -> List[Dict]:
    return json.load(open(RESULTS_DIR / "stage4_discovery_records.json",
                          encoding="utf-8"))["records"]


def _raw_path(r: Dict) -> Optional[Path]:
    p = r.get("raw_file")
    if not p:
        return None
    path = Path(p)
    if not path.is_absolute():
        path = WORK / path
    return path if path.exists() else None


def _valid_records(records: List[Dict], arm: str, distance: Optional[int] = None) -> List[Dict]:
    out = []
    for r in records:
        if r.get("arm") != arm or not r.get("valid", False):
            continue
        if distance is not None and int(r.get("distance", 0)) != int(distance):
            continue
        if _raw_path(r) is not None:
            out.append(r)
    return out


def _record_arrays(r: Dict):
    path = _raw_path(r)
    if path is None:
        return None
    return np.load(path, allow_pickle=False)


def _step_distances(z, meta) -> np.ndarray:
    target = meta["target"]
    pos = np.asarray(z["receiver_positions"], dtype=np.int32)
    return np.abs(pos[:, 0] - int(target[0])) + np.abs(pos[:, 1] - int(target[1]))


def _boundary_flags(z) -> np.ndarray:
    pos = np.asarray(z["receiver_positions"], dtype=np.int32)
    return ((pos[:, 0] == 0) | (pos[:, 0] == 31) |
            (pos[:, 1] == 0) | (pos[:, 1] == 31))


def observation_distributions(records: List[Dict]) -> Dict[str, Any]:
    raw_self_vals = {c: defaultdict(list) for c in ("A", "M", "D", "B", "S", "resource")}
    raw_all_vals = {c: defaultdict(list) for c in ("A", "M", "D", "B", "S", "resource")}
    log_self_vals = {c: defaultdict(list) for c in ("A", "M", "D", "B", "S", "resource")}
    field_only_vals = {arm: defaultdict(list) for arm in ("M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY")}
    scalar_vals = {arm: defaultdict(list) for arm in ("SCALAR_RAW", "SCALAR_LOG")}
    boundary_counts = {"steps_total": 0, "boundary_steps": 0, "edge_steps": 0,
                       "corner_steps": 0, "missing_neighbor_blocks_total": 0}
    for distance in (3, 6):
        for r in _valid_records(records, "RAW", distance):
            z = _record_arrays(r)
            meta = json.loads(str(z["metadata_json"]))
            obs = np.asarray(z["obs_production_raw"], dtype=np.float64)
            dvals = _step_distances(z, meta)
            bflag = _boundary_flags(z)
            pos = np.asarray(z["receiver_positions"], dtype=np.int32)
            blocks = obs[:, :30].reshape(-1, 5, 6)
            for t in range(blocks.shape[0]):
                db = _dist_bin(int(dvals[t]))
                bf = "boundary" if bool(bflag[t]) else "interior"
                x, y = int(pos[t, 0]), int(pos[t, 1])
                boundary_counts["steps_total"] += 1
                if bool(bflag[t]):
                    boundary_counts["boundary_steps"] += 1
                    if x in (0, 31) and y in (0, 31):
                        boundary_counts["corner_steps"] += 1
                    else:
                        boundary_counts["edge_steps"] += 1
                out_of_bounds = (1 if y == 0 else 0) + (1 if y == 31 else 0) + \
                                (1 if x == 0 else 0) + (1 if x == 31 else 0)
                boundary_counts["missing_neighbor_blocks_total"] += int(out_of_bounds)
                for b in range(5):
                    for c, cname in enumerate(("A", "M", "D", "B", "S", "resource")):
                        v = float(blocks[t, b, c])
                        raw_all_vals[cname]["overall"].append(v)
                        raw_all_vals[cname][f"block_{BLOCK_NAMES[b]}"].append(v)
                        if b == 0:
                            raw_self_vals[cname]["overall"].append(v)
                            raw_self_vals[cname][f"distance_{db}"].append(v)
                            raw_self_vals[cname][bf].append(v)
                            if cname != "resource":
                                lv = float(log_transform(np.array([v]))[0])
                            else:
                                lv = v
                            log_self_vals[cname]["overall"].append(lv)
                            log_self_vals[cname][f"distance_{db}"].append(lv)
                            log_self_vals[cname][bf].append(lv)
        for arm in ("M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY"):
            field_idx = {"M_ONLY": 1, "B_ONLY": 3, "A_ONLY": 0, "D_ONLY": 2}[arm]
            for r in _valid_records(records, arm, distance):
                z = _record_arrays(r)
                meta = json.loads(str(z["metadata_json"]))
                obs = np.asarray(z["obs_transformed"], dtype=np.float64)
                dvals = _step_distances(z, meta)
                bflag = _boundary_flags(z)
                blocks = obs[:, :30].reshape(-1, 5, 6)
                for t in range(blocks.shape[0]):
                    db = _dist_bin(int(dvals[t]))
                    bf = "boundary" if bool(bflag[t]) else "interior"
                    for b in range(5):
                        v = float(blocks[t, b, field_idx])
                        field_only_vals[arm]["overall"].append(v)
                        if b == 0:
                            field_only_vals[arm][f"distance_{db}"].append(v)
                            field_only_vals[arm][bf].append(v)
        for arm in ("SCALAR_RAW", "SCALAR_LOG"):
            for r in _valid_records(records, arm, distance):
                z = _record_arrays(r)
                meta = json.loads(str(z["metadata_json"]))
                obs = np.asarray(z["obs_transformed"], dtype=np.float64)
                dvals = _step_distances(z, meta)
                bflag = _boundary_flags(z)
                blocks = obs[:, :10].reshape(-1, 5, 2)
                for t in range(blocks.shape[0]):
                    db = _dist_bin(int(dvals[t]))
                    bf = "boundary" if bool(bflag[t]) else "interior"
                    for b in range(5):
                        pv = float(blocks[t, b, 0])
                        rv = float(blocks[t, b, 1])
                        scalar_vals[arm]["P_overall"].append(pv)
                        scalar_vals[arm]["resource_overall"].append(rv)
                        if b == 0:
                            scalar_vals[arm][f"P_distance_{db}"].append(pv)
                            scalar_vals[arm][f"P_{bf}"].append(pv)
                            scalar_vals[arm][f"resource_distance_{db}"].append(rv)
                            scalar_vals[arm][f"resource_{bf}"].append(rv)
    return {
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT (recorded production trajectories; evaluator-only true distance)",
        "receiver_boundary_counts": boundary_counts,
        "utd_raw_self_by_channel": {
            c: {k: _stats(v) for k, v in d.items() if v} for c, d in raw_self_vals.items()
        },
        "utd_raw_all_blocks_by_channel": {
            c: {k: _stats(v) for k, v in d.items() if v} for c, d in raw_all_vals.items()
        },
        "utd_log_self_by_channel": {
            c: {k: _stats(v) for k, v in d.items() if v} for c, d in log_self_vals.items()
        },
        "field_only_arms_by_channel": {
            arm: {k: _stats(v) for k, v in d.items() if v}
            for arm, d in field_only_vals.items()
        },
        "scalar_raw_log_by_channel": {
            arm: {k: _stats(v) for k, v in d.items() if v}
            for arm, d in scalar_vals.items()
        },
    }


def _sender_only_config(config: Dict) -> Dict[str, Any]:
    ma_env = init_production_backend()
    target = tuple(int(v) for v in config["target"])
    park = tuple(int(v) for v in config["park"])
    env = ma_env.make_ma_env("A", seed=0, max_steps=1200)
    env.reset()
    env.pos[0] = target
    env.pos[1] = tuple(int(v) for v in config["start_distance_6"])
    sf_ready = None
    sf_end = None
    target_profile_ready = None
    target_profile_end = None
    t_ready = None
    for t in range(1200):
        pre = tuple(env.pos[0])
        a_s = sender_action(t, pre, target, park)
        env.step([a_s, REST])
        st = env.grid.states[target]
        if t_ready is None and float(st.activation) < 0.01 and float(st.memory) > 0.1:
            t_ready = t + 1
            sf_ready = _snapshot_grid(env, target, park)
        if t == 1199:
            sf_end = _snapshot_grid(env, target, park)
    return {
        "config_id": config["id"], "target": list(target), "park": list(park),
        "first_recovery_eligible_global_step": t_ready,
        "at_first_recovery_eligible": sf_ready,
        "at_horizon_end": sf_end,
    }


def _snapshot_grid(env, target, park) -> Dict[str, Any]:
    # Evaluate true fields by Manhattan distance to target (diagnostic only).
    fields = ("activation", "memory", "baseline", "fieldDepth")
    radial = {f: defaultdict(list) for f in fields}
    for x in range(env.w):
        for y in range(env.h):
            st = env.grid.states[(x, y)]
            r = abs(x - target[0]) + abs(y - target[1])
            for f in fields:
                radial[f][r].append(float(getattr(st, f)))
    radial_out = {}
    for f in fields:
        radial_out[f] = {
            str(r): {"n": len(vals), "mean": float(np.mean(vals)),
                     "median": float(np.median(vals)),
                     "max": float(np.max(vals)),
                     "fraction_gt_0.1": float(np.mean(np.asarray(vals) > 0.1)),
                     "fraction_gt_0": float(np.mean(np.asarray(vals) > 0.0))}
            for r, vals in sorted(radial[f].items()) if r <= 12
        }
    local = {}
    for b, (dx, dy) in zip(BLOCK_NAMES, BLOCK_OFFSETS):
        nx, ny = target[0] + dx, target[1] + dy
        if 0 <= nx < env.w and 0 <= ny < env.h:
            st = env.grid.states[(nx, ny)]
            local[b] = {
                "position": [nx, ny],
                "A": float(st.activation), "M": float(st.memory),
                "D": float(st.fieldDepth), "B": float(st.baseline),
                "S": float(st.structuralResistance),
            }
        else:
            local[b] = {"position": [nx, ny], "out_of_bounds": True,
                        "A": 0.0, "M": 0.0, "D": 0.0, "B": 0.0, "S": 0.0}
    return {
        "target_state": {
            "A": float(env.grid.states[target].activation),
            "M": float(env.grid.states[target].memory),
            "D": float(env.grid.states[target].fieldDepth),
            "B": float(env.grid.states[target].baseline),
            "S": float(env.grid.states[target].structuralResistance),
        },
        "target_local_five_cell_profile": local,
        "radial_means_by_manhattan_distance": radial_out,
    }


def substrate_accessibility(records: List[Dict], manifest: Dict) -> Dict[str, Any]:
    # Trajectory-derived local five-cell accessibility from RAW arm observations.
    by_distance = {c: defaultdict(list) for c in ("A", "M", "D", "B")}
    by_distance_all_blocks = {c: defaultdict(list) for c in ("A", "M", "D", "B")}
    pretarget_self = {c: defaultdict(list) for c in ("A", "M", "D", "B")}
    pretarget_local_max = defaultdict(list)
    pretarget_any_usable_M = defaultdict(list)
    local_profile_agg = {b: {c: [] for c in ("A", "M", "D", "B")} for b in BLOCK_NAMES}
    pretarget_steps_total = 0
    posttarget_steps_total = 0
    for distance in (3, 6):
        for r in _valid_records(records, "RAW", distance):
            z = _record_arrays(r)
            meta = json.loads(str(z["metadata_json"]))
            target = meta["target"]
            obs = np.asarray(z["obs_production_raw"], dtype=np.float64)
            pos = np.asarray(z["receiver_positions"], dtype=np.int32)
            dvals = _step_distances(z, meta)
            blocks = obs[:, :30].reshape(-1, 5, 6)
            first_occ = r.get("first_target_occupancy_horizon_step")
            for t in range(blocks.shape[0]):
                hstep = t + 1
                is_pre = (first_occ is None) or (hstep < int(first_occ))
                if is_pre:
                    pretarget_steps_total += 1
                else:
                    posttarget_steps_total += 1
                x, y = int(pos[t, 0]), int(pos[t, 1])
                max_m_local = 0.0
                for b, (dx, dy) in enumerate(BLOCK_OFFSETS):
                    cx, cy = x + dx, y + dy
                    if not (0 <= cx < 32 and 0 <= cy < 32):
                        continue
                    cell_dist = abs(cx - int(target[0])) + abs(cy - int(target[1]))
                    for c, cname in enumerate(("A", "M", "D", "B", "S")):
                        if cname not in by_distance_all_blocks:
                            continue
                        v = float(blocks[t, b, c])
                        by_distance_all_blocks[cname][cell_dist].append(v)
                        if b == 0:
                            by_distance[cname][int(dvals[t])].append(v)
                        if is_pre and b == 0:
                            pretarget_self[cname][int(dvals[t])].append(v)
                    max_m_local = max(max_m_local, float(blocks[t, b, 1]))
                if is_pre:
                    pretarget_local_max[int(dvals[t])].append(max_m_local)
                    pretarget_any_usable_M[int(dvals[t])].append(max_m_local > 0.1)
            # Local five-cell profile around target from any step where receiver is at target,
            # plus sender-only snapshots below provide the deterministic target profile.
    # Sender-only true-field profiles for each frozen config.
    sender_only = [_sender_only_config(c) for c in manifest["configurations"]]
    # Aggregate target local five-cell profile at recovery-ready across configs.
    for s in sender_only:
        snap = s.get("at_first_recovery_eligible")
        if not snap:
            continue
        for b in BLOCK_NAMES:
            cell = snap["target_local_five_cell_profile"][b]
            for c in ("A", "M", "D", "B"):
                local_profile_agg[b][c].append(float(cell[c]))
    def radial_summary(d):
        return {
            str(k): {
                "n": len(v),
                "mean": float(np.mean(v)),
                "median": float(np.median(v)),
                "max": float(np.max(v)),
                "fraction_gt_0.1": float(np.mean(np.asarray(v) > 0.1)),
                "fraction_gt_0": float(np.mean(np.asarray(v) > 0.0)),
            }
            for k, v in sorted(d.items()) if len(v)
        }
    return {
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT (trajectory observations; true-field sender-only diagnostic)",
        "trajectory_self_by_receiver_distance": {
            c: radial_summary(by_distance[c]) for c in ("A", "M", "D", "B")
        },
        "trajectory_all_local_cells_by_cell_distance": {
            c: radial_summary(by_distance_all_blocks[c]) for c in ("A", "M", "D", "B")
        },
        "pretarget_self_by_distance": {
            c: radial_summary(pretarget_self[c]) for c in ("A", "M", "D", "B")
        },
        "pretarget_local_M": {
            "steps_total": pretarget_steps_total,
            "post_target_occupancy_steps_total": posttarget_steps_total,
            "max_local_M_by_distance": radial_summary(pretarget_local_max),
            "any_local_M_gt_0.1_fraction_by_distance": {
                str(k): {"n": len(v), "fraction": float(np.mean(v))}
                for k, v in sorted(pretarget_any_usable_M.items())
            },
        },
        "sender_only_config_profiles": sender_only,
        "target_local_five_cell_profile_at_recovery_ready_aggregate": {
            b: {c: _stats(local_profile_agg[b][c]) for c in ("A", "M", "D", "B")}
            for b in BLOCK_NAMES
        },
    }


def _action_dist(actions: np.ndarray) -> Dict[str, float]:
    n = len(actions)
    if n == 0:
        return {}
    names = {0: "HARVEST", 1: "REST", 2: "MOVE_N", 3: "MOVE_S", 4: "MOVE_E", 5: "MOVE_W"}
    counts = {names[k]: int(np.sum(actions == k)) for k in range(6)}
    return {k: v / n for k, v in counts.items()} | {"n_steps": int(n)}


def controller_response(records: List[Dict]) -> Dict[str, Any]:
    action_by_arm_distance = {}
    mode_by_arm_distance = {}
    # Conditional action probabilities on self potential for RAW / M_ONLY.
    cond_action = {"RAW": defaultdict(lambda: defaultdict(int)),
                   "M_ONLY": defaultdict(lambda: defaultdict(int))}
    cond_totals = {"RAW": defaultdict(int), "M_ONLY": defaultdict(int)}
    # Pre/post encounter action and mode distributions.
    encounter_actions = defaultdict(lambda: defaultdict(int))
    encounter_modes = defaultdict(lambda: defaultdict(int))
    encounter_totals = defaultdict(int)
    # M gradient diagnostics from RAW/M_ONLY observations.
    m_grad = defaultdict(list)
    m_grad_cond = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    m_grad_totals = defaultdict(lambda: defaultdict(int))
    m_direction_alignment = defaultdict(lambda: {"aligned": 0, "moves": 0})
    for distance in (3, 6):
        for arm in ARM_UTD_DEPLOYABLE + ("BLIND",):
            recs = _valid_records(records, arm, distance)
            all_actions = []
            modes = defaultdict(int)
            for r in recs:
                z = _record_arrays(r)
                meta = json.loads(str(z["metadata_json"]))
                actions = np.asarray(z["receiver_actions"], dtype=np.int32)
                all_actions.append(actions)
                mode_arr = np.asarray(z["controller_mode"])
                for m in mode_arr:
                    modes[str(m)] += 1
                # Encounter split: target occupancy, else local distance <=1.
                first_occ = r.get("first_target_occupancy_horizon_step")
                split_step = int(first_occ) if first_occ is not None else 801
                obs_raw = np.asarray(z["obs_production_raw"], dtype=np.float64)
                obs_trans = np.asarray(z["obs_transformed"], dtype=np.float64)
                pos = np.asarray(z["receiver_positions"], dtype=np.int32)
                target = meta["target"]
                dvals = _step_distances(z, meta)
                for t in range(len(actions)):
                    hstep = t + 1
                    period = "post_target_occupancy" if hstep >= split_step else "pre_target_occupancy"
                    encounter_actions[period][int(actions[t])] += 1
                    encounter_totals[period] += 1
                    if t < len(mode_arr):
                        encounter_modes[period][str(mode_arr[t])] += 1
                    if arm in ("RAW", "M_ONLY"):
                        if arm == "RAW":
                            obs_self = obs_raw[t, :30].reshape(5, 6)
                            potential = float(obs_self[0, :5].sum())
                            m_vals = obs_self[:, 1]
                        else:
                            obs_self = obs_trans[t, :30].reshape(5, 6)
                            potential = float(obs_self[0, 1])
                            m_vals = obs_self[:, 1]
                        if potential <= 0.0:
                            bin_name = "potential_0"
                        elif potential <= 0.01:
                            bin_name = "potential_0_0.01"
                        elif potential <= 0.1:
                            bin_name = "potential_0.01_0.1"
                        else:
                            bin_name = "potential_gt_0.1"
                        cond_action[arm][bin_name][int(actions[t])] += 1
                        cond_totals[arm][bin_name] += 1
                        m_self = float(m_vals[0])
                        diffs = [float(m_vals[b] - m_self) for b in range(1, 5)]
                        best_idx = int(np.argmax(diffs))
                        best_diff = float(diffs[best_idx])
                        m_grad[arm].append(best_diff)
                        gbin = "M_gradient_positive" if best_diff > 1e-12 else (
                            "M_gradient_zero_or_negative")
                        m_grad_cond[arm][gbin][int(actions[t])] += 1
                        m_grad_totals[arm][gbin] += 1
                        if int(actions[t]) in (MOVE_N, MOVE_S, MOVE_W, MOVE_E):
                            # NEIGHBOUR_ACTIONS order is N,S,W,E in the frozen controller.
                            dir_actions = (MOVE_N, MOVE_S, MOVE_W, MOVE_E)
                            m_direction_alignment[arm]["moves"] += 1
                            if int(actions[t]) == dir_actions[best_idx]:
                                m_direction_alignment[arm]["aligned"] += 1
            if all_actions:
                all_a = np.concatenate(all_actions)
                action_by_arm_distance[f"d{distance}_{arm}"] = _action_dist(all_a)
                total_modes = sum(modes.values())
                mode_by_arm_distance[f"d{distance}_{arm}"] = {
                    k: v / total_modes for k, v in sorted(modes.items())
                } | {"n_steps": total_modes}

    def _cond_out(d):
        return {
            arm: {
                b: {
                    "n": cond_totals[arm][b],
                    "action_probabilities": {
                        str(k): v / max(1, cond_totals[arm][b]) for k, v in sorted(dd.items())
                    },
                } for b, dd in bins.items()
            } for arm, bins in d.items()
        }

    def _encounter_out():
        names = {0: "HARVEST", 1: "REST", 2: "MOVE_N", 3: "MOVE_S", 4: "MOVE_E", 5: "MOVE_W"}
        out = {}
        for period in ("pre_target_occupancy", "post_target_occupancy"):
            n = encounter_totals[period]
            out[period] = {
                "n_steps": n,
                "action_probabilities": {
                    names[k]: encounter_actions[period].get(k, 0) / n for k in range(6)
                } if n else {},
                "mode_probabilities": {
                    k: v / n for k, v in sorted(encounter_modes[period].items())
                } if n else {},
            }
        return out

    # Causal controller-input interventions (open-loop on recorded observations).
    intervention_summary = {}
    for arm in ("RAW", "M_ONLY"):
        recs = _valid_records(records, arm, 3) + _valid_records(records, arm, 6)
        if not recs:
            continue
        reproduction_total = 0
        reproduction_match = 0
        base_actions_all = []
        interventions = {
            "zero_M": [1, 7, 13, 19, 25],
            "zero_A": [0, 6, 12, 18, 24],
            "zero_D": [2, 8, 14, 20, 26],
            "zero_B": [3, 9, 15, 21, 27],
            "zero_S": [4, 10, 16, 22, 28],
            "zero_all_substrate": [0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16,
                                   18, 19, 20, 21, 22, 24, 25, 26, 27, 28],
        }
        counts = {name: {"n": 0, "changed": 0, "mode_changed": 0} for name in interventions}
        for r in recs:
            z = _record_arrays(r)
            obs = np.asarray(z["obs_transformed"], dtype=np.float64)
            recorded_actions = np.asarray(z["receiver_actions"], dtype=np.int32)
            cseed = int(r["controller_seed"])
            # Reproduce baseline from recorded observations.
            ctrl = ODLGSController(arm, cseed)
            rep_actions = []
            rep_modes = []
            for t in range(obs.shape[0]):
                a, info = ctrl.act_from_potential(ctrl.potential_from_obs(obs[t]))
                rep_actions.append(int(a))
                rep_modes.append(info["mode"])
            rep_actions = np.asarray(rep_actions)
            reproduction_total += len(recorded_actions)
            reproduction_match += int(np.sum(rep_actions == recorded_actions))
            base_actions_all.append(recorded_actions)
            for name, idxs in interventions.items():
                ctrl_i = ODLGSController(arm, cseed)
                for t in range(obs.shape[0]):
                    mod = obs[t].copy()
                    mod[idxs] = 0.0
                    a, info = ctrl_i.act_from_potential(ctrl_i.potential_from_obs(mod))
                    counts[name]["n"] += 1
                    if int(a) != int(recorded_actions[t]):
                        counts[name]["changed"] += 1
                    if info["mode"] != rep_modes[t]:
                        counts[name]["mode_changed"] += 1
        intervention_summary[arm] = {
            "baseline_action_reproduction_match_fraction": (
                reproduction_match / reproduction_total if reproduction_total else None),
            "n_episodes": len(recs),
            "n_steps": reproduction_total,
            "open_loop_input_interventions": {
                name: {
                    "n_steps": c["n"],
                    "action_change_fraction": c["changed"] / c["n"] if c["n"] else None,
                    "mode_change_fraction": c["mode_changed"] / c["n"] if c["n"] else None,
                } for name, c in counts.items()
            },
            "causal_scope_label": (
                "INTERVENTIONAL_CONTROLLER_INPUT_MAPPING: observation inputs were "
                "do-modified open-loop on recorded states; this does not by itself "
                "estimate closed-loop discovery effects."
            ),
        }
    # Scalar RAW zero-P intervention for comparison.
    scalar_recs = _valid_records(records, "SCALAR_RAW", 3) + _valid_records(records, "SCALAR_RAW", 6)
    if scalar_recs:
        rep_total = rep_match = changed = mode_changed = 0
        for r in scalar_recs:
            z = _record_arrays(r)
            obs = np.asarray(z["obs_transformed"], dtype=np.float64)
            rec_actions = np.asarray(z["receiver_actions"], dtype=np.int32)
            cseed = int(r["controller_seed"])
            ctrl = ODLGSController("SCALAR_RAW", cseed)
            rep_modes = []
            for t in range(obs.shape[0]):
                a, info = ctrl.act_from_potential(ctrl.potential_from_obs(obs[t]))
                rep_total += 1
                rep_match += int(int(a) == int(rec_actions[t]))
                rep_modes.append(info["mode"])
            ctrl_i = ODLGSController("SCALAR_RAW", cseed)
            for t in range(obs.shape[0]):
                mod = obs[t].copy()
                mod[[0, 2, 4, 6, 8]] = 0.0
                a, info = ctrl_i.act_from_potential(ctrl_i.potential_from_obs(mod))
                changed += int(int(a) != int(rec_actions[t]))
                mode_changed += int(info["mode"] != rep_modes[t])
        intervention_summary["SCALAR_RAW"] = {
            "baseline_action_reproduction_match_fraction": rep_match / rep_total if rep_total else None,
            "n_episodes": len(scalar_recs), "n_steps": rep_total,
            "open_loop_input_interventions": {
                "zero_P": {
                    "n_steps": rep_total,
                    "action_change_fraction": changed / rep_total if rep_total else None,
                    "mode_change_fraction": mode_changed / rep_total if rep_total else None,
                }
            },
            "causal_scope_label": "INTERVENTIONAL_CONTROLLER_INPUT_MAPPING",
        }
    # Closed-loop channel-removal arm summary from records (actual protocol arms).
    channel_removal = {}
    for distance in (3, 6):
        channel_removal[f"d{distance}"] = {}
        for arm in ("RAW", "LOG", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY", "BLIND"):
            recs = [r for r in records if r.get("arm") == arm and int(r.get("distance", 0)) == distance]
            valid = [r for r in recs if r.get("valid", False)]
            disc = sum(1 for r in valid if r.get("discovered_effective"))
            channel_removal[f"d{distance}"][arm] = {
                "n_valid": len(valid),
                "discovery_rate": disc / len(valid) if valid else None,
                "closed_loop_interventional_arm": True,
            }
    return {
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT; associational summaries separated from interventional controller-input diagnostics",
        "action_probabilities_by_arm_distance": action_by_arm_distance,
        "controller_mode_probabilities_by_arm_distance": mode_by_arm_distance,
        "conditional_action_probabilities_on_observation_bin": _cond_out(cond_action),
        "pre_post_target_occupancy": _encounter_out(),
        "M_gradient_diagnostics": {
            arm: {
                "best_neighbor_minus_self_M": _stats(vals),
                "conditional_action_probabilities_by_M_gradient_sign": {
                    b: {
                        "n": m_grad_totals[arm][b],
                        "action_probabilities": {
                            str(k): v / max(1, m_grad_totals[arm][b])
                            for k, v in sorted(dd.items())
                        },
                    } for b, dd in m_grad_cond[arm].items()
                },
                "move_direction_alignment_with_best_M_neighbor": {
                    **m_direction_alignment[arm],
                    "fraction": (m_direction_alignment[arm]["aligned"] /
                                 m_direction_alignment[arm]["moves"]
                                 if m_direction_alignment[arm]["moves"] else None),
                },
            } for arm, vals in m_grad.items()
        },
        "causal_input_interventions": intervention_summary,
        "closed_loop_channel_removal_behavior": channel_removal,
        "causal_interpretation_rule": (
            "Correlations/conditional action frequencies are labelled associational. "
            "Causal claims are restricted to the controller-input do-interventions "
            "and the actual closed-loop channel-removal arms under the frozen protocol."
        ),
    }


def privileged_diagnostics(records: List[Dict]) -> Dict[str, Any]:
    out = {"evidence_label": "DIAGNOSTIC_ONLY_PRIVILEGED_NOT_DEPLOYABLE",
           "excluded_from_gate_b": True, "by_distance": {}}
    for distance in (3, 6):
        recs = [r for r in records if r.get("arm") == "PRIVILEGED_TARGET_ORACLE"
                and int(r.get("distance", 0)) == distance]
        valid = [r for r in recs if r.get("valid", False)]
        disc = [r for r in valid if r.get("discovered_effective")]
        times = [r.get("time_to_first_discovery_horizon_steps") for r in disc
                 if r.get("time_to_first_discovery_horizon_steps") is not None]
        out["by_distance"][str(distance)] = {
            "n_valid": len(valid),
            "n_discovered": len(disc),
            "discovery_rate": len(disc) / len(valid) if valid else None,
            "time_to_first_discovery_mean": float(np.mean(times)) if times else None,
            "moves_effective_mean": (float(np.mean([r.get("moves_effective", 0) for r in valid]))
                                     if valid else None),
            "receiver_total_reward_mean": (float(np.mean([r.get("receiver_total_reward", 0.0)
                                                          for r in valid]))
                                           if valid else None),
            "note": "Privileged target oracle uses target coordinates; diagnostic only, never deployable.",
        }
    return out


def main():
    manifest = json.load(open(MANIFESTS_DIR / "stage4_execution_manifest.json", encoding="utf-8"))
    records = _load_records()
    obs = observation_distributions(records)
    access = substrate_accessibility(records, manifest)
    ctrl = controller_response(records)
    priv = privileged_diagnostics(records)
    artifact = {
        "artifact": "STAGE4_MECHANISTIC_DIAGNOSTICS",
        "version": "1.0",
        "classification": "ACTUAL EXPERIMENTAL RESULT",
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT",
        "manifest": "manifests/stage4_execution_manifest.json",
        "records_file": "results/stage4_discovery_records.json",
        "observation_distributions": obs,
        "substrate_accessibility": access,
        "controller_response": ctrl,
        "privileged_diagnostics_separate": priv,
    }
    write_json(RESULTS_DIR / "stage4_mechanistic_diagnostics.json", artifact)
    print(json.dumps({
        "wrote": "results/stage4_mechanistic_diagnostics.json",
        "n_RAW_valid_d3": len(_valid_records(records, "RAW", 3)),
        "n_RAW_valid_d6": len(_valid_records(records, "RAW", 6)),
        "controller_reproduction_RAW": ctrl["causal_input_interventions"].get("RAW", {}).get(
            "baseline_action_reproduction_match_fraction"),
        "privileged": priv["by_distance"],
    }, indent=2))


if __name__ == "__main__":
    main()
