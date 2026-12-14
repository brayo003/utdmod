"""
PHASE 12C — Stage 1 natural co-location scan over EXISTING trajectory artifacts.

Read-only w.r.t. every frozen source and every historical result directory. This script only
READS the Phase-12A Stage-2 episode records (full per-step action logs) and the Phase-13A
mechanistic trajectory npz, reconstructs positions/deposition patterns exactly from the
recorded action streams using the frozen collision semantics, and writes aggregate metrics
under multi_agent/phase12c_feasibility_audit/results/.

What it measures per episode/record:
  * simultaneous same-cell occupancy (structurally impossible under the frozen collision rule;
    the reconstruction must reproduce exactly zero, which also VALIDATES the reconstruction
    against each record's stored `co_location_fraction` proxy),
  * minimum / distribution of inter-agent Chebyshev distance, steps within distance 1 and 2,
  * per-cell HARVEST deposition accounting per agent (deposition = HARVEST at the occupied cell,
    impulse 0.12 + one extent block, production semantics),
  * JOINT deposition cells (a cell harvested by BOTH agents at any times),
  * interleaving of the two agents' deposition at joint cells (min |t_a - t_b|),
  * longest consecutive single-cell HARVEST dwell per agent (Phase-12 break-even needs ~200),
  * per-cell total deposit counts vs the ~200-deposit break-even scale,
  * same-agent revisitation counts.

No environment is instantiated; no production file is touched.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # phase12c_feasibility_audit
_MA_ROOT = os.path.abspath(os.path.join(_HERE, os.pardir, os.pardir))  # .../UTD_MARL_RESEARCH_RESUMPTION
RESUMPTION = _MA_ROOT                                              # .../UTD_MARL_RESEARCH_RESUMPTION
STAGE2_RUNS = os.path.join(RESUMPTION, "multi_agent", "comparative_stigmergy",
                           "phase12a_execution", "results", "stage2", "runs")
PH13A_NPZ = os.path.join(RESUMPTION, "multi_agent", "comparative_stigmergy",
                         "phase13a_slow_memory_functional_advantage", "trajectories",
                         "mechanistic.npz")
PH12_MANIFEST = os.path.join(RESUMPTION, "multi_agent", "phase12_substrate_economics",
                             "evidence_manifest.json")
RESULTS_DIR = os.path.join(_HERE, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# Frozen action encoding (faithful_marl_env.py / comparative_environment.py).
HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W = 0, 1, 2, 3, 4, 5
MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}
GRID_W, GRID_H = 32, 32

# Phase-12A Stage-2 starts (p12a_common.STAGE2_SCENARIOS) — (x, y) pairs.
STAGE2_STARTS = {
    "open_uniform": ((8, 16), (24, 16)),
    "center_patch": ((8, 16), (24, 16)),
    "adjacent_start": ((15, 16), (17, 16)),
}


# --------------------------------------------------------------------------- core replay
def replay_positions(starts, actions):
    """Exact frozen collision replay. actions: list of [a0, a1] per step. Returns pos list."""
    pos = [tuple(starts[0]), tuple(starts[1])]
    out = []
    for acts in actions:
        proposed = {}
        for i, a in enumerate(acts):
            x, y = pos[i]
            if int(a) in MOVE_DELTA:
                dx, dy = MOVE_DELTA[int(a)]
                proposed[i] = (max(0, min(GRID_W - 1, x + dx)),
                               max(0, min(GRID_H - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(2):
            if counts[proposed[i]] == 1:
                pos[i] = proposed[i]
        out.append((tuple(pos[0]), tuple(pos[1])))
    return out


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


# --------------------------------------------------------------------------- metrics
def episode_metrics(label, starts, actions, *, harvest_action=HARVEST):
    pos_seq = replay_positions(starts, actions) if starts else None
    if pos_seq is None:
        # Phase-13A rows already carry positions; caller passes them via `starts=None` and
        # precomputed pos list is unavailable — handled by caller with pos supplied directly.
        raise RuntimeError("positions must be replayed or supplied")

    T = len(pos_seq)
    same_cell_steps = 0
    dist_min = float("inf")
    within1 = within2 = 0
    first_within1 = None
    for t, (p0, p1) in enumerate(pos_seq):
        d = cheb(p0, p1)
        if d == 0:
            same_cell_steps += 1
        dist_min = min(dist_min, d)
        if d <= 1:
            within1 += 1
            if first_within1 is None:
                first_within1 = t
        if d <= 2:
            within2 += 1

    # deposition accounting: HARVEST at the occupied cell deposits impulse + extent block.
    dep_cells = {0: {}, 1: {}}          # agent -> cell -> list of step indices
    dwell_run = {0: {}, 1: {}}           # agent -> (cell, run length) best per cell
    run_cell = {0: None, 1: None}
    run_len = {0: 0, 1: 0}
    best_run = {0: 0, 1: 0}
    for t, acts in enumerate(actions):
        for i in (0, 1):
            a = int(acts[i])
            cell = pos_seq[t][i]
            if a == harvest_action:
                dep_cells[i].setdefault(cell, []).append(t)
                if run_cell[i] == cell:
                    run_len[i] += 1
                else:
                    run_cell[i], run_len[i] = cell, 1
                best_run[i] = max(best_run[i], run_len[i])
            else:
                run_cell[i], run_len[i] = None, 0

    joint_cells = []
    cells0 = set(dep_cells[0])
    cells1 = set(dep_cells[1])
    shared = sorted(cells0 & cells1)
    for c in shared:
        ts0, ts1 = dep_cells[0][c], dep_cells[1][c]
        gap = min(abs(a - b) for a in ts0 for b in ts1)
        joint_cells.append({
            "cell": [c[0], c[1]],
            "dep_steps_agent0": len(ts0), "dep_steps_agent1": len(ts1),
            "total_dep_steps": len(ts0) + len(ts1),
            "min_interleave_gap": gap,
            "first_dep_step": min(min(ts0), min(ts1)),
            "last_dep_step": max(max(ts0), max(ts1)),
        })

    per_cell_total = {}
    for i in (0, 1):
        for c, ts in dep_cells[i].items():
            per_cell_total[c] = per_cell_total.get(c, 0) + len(ts)
    max_cell_total_dep = max(per_cell_total.values()) if per_cell_total else 0
    max_cell_single_agent_dep = 0
    for i in (0, 1):
        for c, ts in dep_cells[i].items():
            max_cell_single_agent_dep = max(max_cell_single_agent_dep, len(ts))
    revisit_counts = {}
    for i in (0, 1):
        rv = 0
        seen = set()
        # count harvest events at cells this agent had already harvested before
        for c, ts in sorted(dep_cells[i].items()):
            pass
        # simpler: revisit events = dep events at (agent,cell) with prior dep at same (agent,cell)
        for c, ts in dep_cells[i].items():
            rv += max(0, len(ts) - 1)     # every repeat event at same cell is a revisit event
        revisit_counts[i] = rv

    return {
        "label": label,
        "steps": T,
        "same_cell_steps": same_cell_steps,
        "min_inter_agent_chebyshev": None if dist_min == float("inf") else int(dist_min),
        "steps_within_dist1": within1,
        "steps_within_dist2": within2,
        "first_step_within_dist1": first_within1,
        "fraction_within_dist1": within1 / max(1, T),
        "harvest_cells_agent0": len(dep_cells[0]),
        "harvest_cells_agent1": len(dep_cells[1]),
        "joint_deposition_cells": len(shared),
        "joint_deposition_cells_detail": joint_cells[:20],
        "max_total_dep_steps_single_cell": int(max_cell_total_dep),
        "max_single_agent_dep_steps_single_cell": int(max_cell_single_agent_dep),
        "best_consecutive_harvest_dwell_agent0": int(best_run[0]),
        "best_consecutive_harvest_dwell_agent1": int(best_run[1]),
        "revisit_events_agent0": int(revisit_counts[0]),
        "revisit_events_agent1": int(revisit_counts[1]),
        "max_dep_steps_on_joint_cell": int(max((j["total_dep_steps"] for j in joint_cells),
                                                default=0)),
    }


# --------------------------------------------------------------------------- stage-2 scan
def scan_stage2():
    records = []
    validation = {"records": 0, "co_location_crosschecks": 0, "co_location_max_abs_diff": 0.0,
                  "deposit_count_crosschecks": 0, "deposit_count_max_abs_diff": 0}
    for path in sorted(glob.glob(os.path.join(STAGE2_RUNS, "*.json"))):
        try:
            with open(path) as f:
                rec = json.load(f)
        except Exception:
            continue
        acts = rec.get("actions")
        if not acts or rec.get("steps_run") != len(acts):
            continue
        scen = rec["scenario"]
        starts = STAGE2_STARTS.get(scen)
        if starts is None:
            continue
        m = episode_metrics(f"{rec['tier']}|{rec['model']}|{scen}|{rec['seed']}|{rec['policy']}|{rec['mode']}",
                            starts, acts)
        m.update({"tier": rec["tier"], "model": rec["model"], "scenario": scen,
                  "seed": rec["seed"], "policy": rec["policy"], "mode": rec["mode"]})
        # ---- cross-validation against stored record fields
        # co_location_fraction stored = fraction of steps with Chebyshev <= 1 (12A definition)
        frac = m["fraction_within_dist1"]
        stored = float(rec.get("co_location_fraction", float("nan")))
        if stored == stored:
            validation["co_location_crosschecks"] += 1
            validation["co_location_max_abs_diff"] = max(
                validation["co_location_max_abs_diff"], abs(frac - stored))
        # deposit_events_by_agent stored must equal HARVEST action counts in the log
        # deposit_events_by_agent stored must equal HARVEST action counts in the log.
        # (Model B additionally logs per-step "occupy" deposition events, so it is excluded.)
        dep_by_agent = [sum(1 for a in acts if int(a[i]) == HARVEST) for i in (0, 1)]
        stored_dep = rec.get("deposit_events_by_agent")
        if stored_dep and rec.get("model") != "B":
            validation["deposit_count_crosschecks"] += 1
            validation["deposit_count_max_abs_diff"] = max(
                validation["deposit_count_max_abs_diff"],
                max(abs(dep_by_agent[i] - stored_dep[i]) for i in (0, 1)))
        records.append(m)
    return records, validation


# --------------------------------------------------------------------------- phase13a scan
def scan_phase13a():
    out = []
    z = np.load(PH13A_NPZ, allow_pickle=True)
    metas = [json.loads(m) if isinstance(m, str) else m for m in z["meta"]]
    rows = z["rows"]
    for meta, row in zip(metas, rows):
        steps = json.loads(row) if isinstance(row, str) else row
        acts = [[int(s["actions"][0]), int(s["actions"][1])] for s in steps]
        # positions are recorded directly; replay is unnecessary — rebuild pos list
        pos = [(tuple(s["pos"][0]), tuple(s["pos"][1])) for s in steps]
        label = (f"13A|{meta['backend']}|{meta['environment']}|{meta['regen']}|"
                 f"{meta['policy']}|seed{meta['seed']}")
        m = episode_metrics_from_positions(label, pos, acts)
        m.update({"backend": meta["backend"], "environment": meta["environment"],
                  "regen": meta["regen"], "policy": meta["policy"], "seed": int(meta["seed"]),
                  "ablation": meta.get("ablation", "intact")})
        out.append(m)
    return out


def episode_metrics_from_positions(label, pos_seq, actions):
    """Same metric block as episode_metrics but with positions supplied directly (Phase-13A)."""
    T = len(pos_seq)
    same_cell_steps = 0
    dist_min = float("inf")
    within1 = within2 = 0
    first_within1 = None
    for t, (p0, p1) in enumerate(pos_seq):
        d = cheb(tuple(p0), tuple(p1))
        if d == 0:
            same_cell_steps += 1
        dist_min = min(dist_min, d)
        if d <= 1:
            within1 += 1
            if first_within1 is None:
                first_within1 = t
        if d <= 2:
            within2 += 1

    dep_cells = {0: {}, 1: {}}
    best_run = {0: 0, 1: 0}
    run_cell = {0: None, 1: None}
    run_len = {0: 0, 1: 0}
    for t, acts in enumerate(actions):
        for i in (0, 1):
            a = int(acts[i])
            cell = tuple(pos_seq[t][i])
            if a == HARVEST:
                dep_cells[i].setdefault(cell, []).append(t)
                if run_cell[i] == cell:
                    run_len[i] += 1
                else:
                    run_cell[i], run_len[i] = cell, 1
                best_run[i] = max(best_run[i], run_len[i])
            else:
                run_cell[i], run_len[i] = None, 0

    shared = sorted(set(dep_cells[0]) & set(dep_cells[1]))
    joint_detail = []
    for c in shared:
        ts0, ts1 = dep_cells[0][c], dep_cells[1][c]
        gap = min(abs(a - b) for a in ts0 for b in ts1)
        joint_detail.append({"cell": [c[0], c[1]], "dep_steps_agent0": len(ts0),
                             "dep_steps_agent1": len(ts1), "total_dep_steps": len(ts0) + len(ts1),
                             "min_interleave_gap": gap})
    per_cell_total = {}
    for i in (0, 1):
        for c, ts in dep_cells[i].items():
            per_cell_total[c] = per_cell_total.get(c, 0) + len(ts)
    max_total = max(per_cell_total.values()) if per_cell_total else 0
    max_single = 0
    for i in (0, 1):
        for c, ts in dep_cells[i].items():
            max_single = max(max_single, len(ts))
    rv = {i: sum(len(ts) - 1 for ts in dep_cells[i].values()) for i in (0, 1)}

    return {
        "label": label, "steps": T,
        "same_cell_steps": same_cell_steps,
        "min_inter_agent_chebyshev": None if dist_min == float("inf") else int(dist_min),
        "steps_within_dist1": within1, "steps_within_dist2": within2,
        "first_step_within_dist1": first_within1,
        "fraction_within_dist1": within1 / max(1, T),
        "harvest_cells_agent0": len(dep_cells[0]), "harvest_cells_agent1": len(dep_cells[1]),
        "joint_deposition_cells": len(shared),
        "joint_deposition_cells_detail": joint_detail[:20],
        "max_total_dep_steps_single_cell": int(max_total),
        "max_single_agent_dep_steps_single_cell": int(max_single),
        "best_consecutive_harvest_dwell_agent0": int(best_run[0]),
        "best_consecutive_harvest_dwell_agent1": int(best_run[1]),
        "revisit_events_agent0": int(rv[0]), "revisit_events_agent1": int(rv[1]),
        "max_dep_steps_on_joint_cell": int(max((j["total_dep_steps"] for j in joint_detail),
                                                default=0)),
    }


# --------------------------------------------------------------------------- aggregation
def summarize(records, group_keys):
    groups = {}
    for r in records:
        k = "|".join(str(r[g]) for g in group_keys)
        groups.setdefault(k, []).append(r)
    out = {}
    for k, rs in groups.items():
        def agg(field):
            vals = [r[field] for r in rs if r.get(field) is not None]
            if not vals:
                return None
            return {"n": len(vals), "mean": float(np.mean(vals)),
                    "min": float(np.min(vals)), "max": float(np.max(vals))}
        joint_cells_total = int(sum(r["joint_deposition_cells"] for r in rs))
        out[k] = {
            "n_episodes": len(rs),
            "same_cell_steps_total": int(sum(r["same_cell_steps"] for r in rs)),
            "min_chebyshev_over_group": (min((r["min_inter_agent_chebyshev"] for r in rs
                                              if r["min_inter_agent_chebyshev"] is not None),
                                             default=None)),
            "fraction_within_dist1_mean": float(np.mean([r["fraction_within_dist1"] for r in rs])),
            "joint_deposition_cells_total": joint_cells_total,
            "episodes_with_any_joint_cell": int(sum(1 for r in rs if r["joint_deposition_cells"] > 0)),
            "max_total_dep_steps_single_cell_max": int(max(r["max_total_dep_steps_single_cell"]
                                                           for r in rs)),
            "max_dep_steps_on_joint_cell_max": int(max(r.get("max_dep_steps_on_joint_cell", 0)
                                                      for r in rs)),
            "max_single_agent_dep_steps_single_cell_max": int(max(
                r["max_single_agent_dep_steps_single_cell"] for r in rs)),
            "best_consecutive_harvest_dwell_max": int(max(
                max(r["best_consecutive_harvest_dwell_agent0"],
                    r["best_consecutive_harvest_dwell_agent1"]) for r in rs)),
            "revisit_events_total": int(sum(r["revisit_events_agent0"] +
                                            r["revisit_events_agent1"] for r in rs)),
            "per_episode_within_dist1": agg("steps_within_dist1"),
        }
    return out


# --------------------------------------------------------------------------- source integrity
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_integrity():
    candidates = {
        "scripts/faithful_marl_env.py": os.path.join(RESUMPTION, "scripts", "faithful_marl_env.py"),
        "scripts/java_faithful_substrate.py": os.path.join(RESUMPTION, "scripts",
                                                           "java_faithful_substrate.py"),
        "scripts/phase8_stage3_env.py": os.path.join(RESUMPTION, "scripts", "phase8_stage3_env.py"),
        "multi_agent/ma_env.py": os.path.join(RESUMPTION, "multi_agent", "ma_env.py"),
        "multi_agent/self_conditioning_experiment/sce_env.py": os.path.join(
            RESUMPTION, "multi_agent", "self_conditioning_experiment", "sce_env.py"),
        "comparative_stigmergy/environment/comparative_environment.py": os.path.join(
            RESUMPTION, "multi_agent", "comparative_stigmergy", "environment",
            "comparative_environment.py"),
        "comparative_stigmergy/environment/observation_adapter.py": os.path.join(
            RESUMPTION, "multi_agent", "comparative_stigmergy", "environment",
            "observation_adapter.py"),
        "comparative_stigmergy/models/utd_adapter.py": os.path.join(
            RESUMPTION, "multi_agent", "comparative_stigmergy", "models", "utd_adapter.py"),
        "phase12_substrate_economics/p12_joint_deposition.py": os.path.join(
            RESUMPTION, "multi_agent", "phase12_substrate_economics", "p12_joint_deposition.py"),
    }
    out = {}
    for name, path in candidates.items():
        if os.path.exists(path):
            out[name] = {"sha256": sha256_file(path), "exists": True}
        else:
            out[name] = {"sha256": None, "exists": False}
    # cross-check the subset recorded (16-hex prefixes) in the Phase-12 evidence manifest
    try:
        with open(PH12_MANIFEST) as f:
            man = json.load(f)
        recorded = man.get("frozen_sources", {}).get("files", {})
        checks = {}
        mapping = {
            "multi_agent/ma_env.py": "multi_agent/ma_env.py",
            "scripts/faithful_marl_env.py": "scripts/faithful_marl_env.py",
            "scripts/phase8_stage3_env.py": "scripts/phase8_stage3_env.py",
            "scripts/java_faithful_substrate.py": "scripts/java_faithful_substrate.py",
        }
        for key, local in mapping.items():
            pref = recorded.get(key)
            local_sha = out.get(local, {}).get("sha256")
            checks[key] = {"manifest_prefix16": pref,
                           "current_prefix16": local_sha[:16] if local_sha else None,
                           "match": bool(pref and local_sha and local_sha.startswith(pref))}
        out["_phase12_manifest_crosscheck"] = checks
    except Exception as e:  # pragma: no cover
        out["_phase12_manifest_crosscheck"] = {"error": repr(e)}
    return out


# --------------------------------------------------------------------------- main
def main():
    stage2_records, validation = scan_stage2()
    ph13a_records = scan_phase13a()

    result = {
        "phase": "12C-stage1",
        "purpose": "natural co-location / joint-deposition scan over existing trajectories",
        "inputs": {
            "stage2_runs_dir": os.path.relpath(STAGE2_RUNS, _HERE),
            "stage2_records_scanned": len(stage2_records),
            "phase13a_npz": os.path.relpath(PH13A_NPZ, _HERE),
            "phase13a_episodes_scanned": len(ph13a_records),
        },
        "reconstruction_validation": validation,
        "stage2_per_episode": stage2_records,
        "stage2_summary_by_policy": summarize(stage2_records, ["policy"]),
        "stage2_summary_by_scenario": summarize(stage2_records, ["scenario"]),
        "stage2_summary_by_policy_scenario": summarize(stage2_records, ["policy", "scenario"]),
        "phase13a_per_episode": ph13a_records,
        "phase13a_summary_by_backend_policy": summarize(
            ph13a_records, ["backend", "policy"]),
        "phase13a_summary_by_environment": summarize(ph13a_records, ["environment"]),
        "phase13a_summary_by_policy": summarize(ph13a_records, ["policy"]),
        "source_integrity": source_integrity(),
    }
    outp = os.path.join(RESULTS_DIR, "phase12c_natural_colocation_scan.json")
    with open(outp, "w") as f:
        json.dump(result, f, indent=1, sort_keys=True)
    print("wrote", outp)

    # headline printout
    print("\n== reconstruction validation ==")
    print(json.dumps(validation, indent=1))
    print("\n== stage2 headline ==")
    for k, v in sorted(result["stage2_summary_by_policy"].items()):
        print(f"{k}: joint_cells_total={v['joint_deposition_cells_total']} "
              f"episodes_with_joint={v['episodes_with_any_joint_cell']}/{v['n_episodes']} "
              f"same_cell_total={v['same_cell_steps_total']} "
              f"maxdep={v['max_total_dep_steps_single_cell_max']} "
              f"jointcelldep={v['max_dep_steps_on_joint_cell_max']} "
              f"bestdwell={v['best_consecutive_harvest_dwell_max']} "
              f"within1_mean={v['fraction_within_dist1_mean']:.4f} "
              f"mincheb={v['min_chebyshev_over_group']}")
    print("\n== phase13a headline ==")
    for k, v in sorted(result["phase13a_summary_by_backend_policy"].items()):
        print(f"{k}: joint_cells_total={v['joint_deposition_cells_total']} "
              f"episodes_with_joint={v['episodes_with_any_joint_cell']}/{v['n_episodes']} "
              f"same_cell_total={v['same_cell_steps_total']} "
              f"maxdep={v['max_total_dep_steps_single_cell_max']} "
              f"jointcelldep={v['max_dep_steps_on_joint_cell_max']} "
              f"bestdwell={v['best_consecutive_harvest_dwell_max']} "
              f"within1_mean={v['fraction_within_dist1_mean']:.4f} "
              f"mincheb={v['min_chebyshev_over_group']}")


if __name__ == "__main__":
    main()
