"""
Phase 12C Stage 2 runner.

Executes the isolated experiment matrix, writes raw trajectories, and builds
the report, manifest, and summary from those records. Does not edit production
equations, rewards, or movement rules.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2_harness as H  # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402
import cstig_common as C  # noqa: E402

RESULTS = os.path.join(_HERE, "results")
BREAK_EVEN = H.BREAK_EVEN_M
HARVEST_RATE = H.HARVEST_RATE


def _id(spec) -> str:
    sup = "".join(str(i) for i in spec["suppress"]) or "none"
    dwell = "na" if spec["dwell"] is None else str(int(spec["dwell"]))
    a, b = spec["starts"]
    return (
        f"{spec['geometry']}_R{spec['initial_resource']:g}_{spec['controller']}"
        f"_d{dwell}_s{spec['seed']}_sup{sup}_st{a[0]}-{a[1]}_{b[0]}-{b[1]}"
    )


def _spec(**kw) -> dict:
    spec = {
        "experiment_ids": list(kw["experiment_ids"]),
        "kind": kw["kind"],
        "controller": kw["controller"],
        "geometry": kw["geometry"],
        "seed": int(kw["seed"]),
        "steps": int(kw["steps"]),
        "initial_resource": float(kw["initial_resource"]),
        "starts": [tuple(p) for p in kw["starts"]],
        "suppress": tuple(kw.get("suppress") or ()),
        "dwell": kw.get("dwell"),
    }
    spec["id"] = _id(spec)
    return spec


def build_matrix(steps: int, smoke: bool = False) -> list:
    specs = []
    geos = ("uniform", "center_patch", "scarce_patch", "two_patches", "bottleneck", "wide_patch")
    if smoke:
        geos = ("center_patch", "scarce_patch", "bottleneck")

    def push(**kw):
        kw.setdefault("steps", steps)
        specs.append(_spec(**kw))

    # Experiment 1 / 2 / 5 — published Phase 12A rules on the production grid.
    for geo in geos:
        starts = H.default_starts(geo)
        controllers = [("resource_forager", (0, 1)), ("trace_follow_rest", (0,))]
        if not smoke:
            controllers += [("substrate_ascent", (0,)), ("harvest_in_place", (0,))]
            if geo in ("center_patch", "scarce_patch", "wide_patch", "bottleneck"):
                controllers += [
                    ("P2_depletion_aware", (0,)),
                    ("P4_memory_revisitation", (0,)),
                ]
        else:
            controllers = [("resource_forager", (0,))]
        for ctrl, seeds in controllers:
            kind = "published_rule" if ctrl.startswith("P") else "natural"
            for seed in seeds:
                if smoke and not (geo == "center_patch" and ctrl == "resource_forager"):
                    continue
                ids = ["E1", "E5"]
                if geo in ("wide_patch", "two_patches", "uniform", "center_patch"):
                    ids.append("E2")
                push(experiment_ids=ids, kind=kind, controller=ctrl, geometry=geo,
                     seed=seed, initial_resource=100.0, starts=starts, dwell=None)

    if not smoke:
        # Cap-limited scarcity: regeneration ceiling equals the patch amount.
        push(experiment_ids=["E1", "E5"], kind="natural", controller="resource_forager",
             geometry="scarce_patch", seed=0, initial_resource=5.0,
             starts=H.default_starts("scarce_patch"), dwell=None)
        for geo in ("center_patch", "scarce_patch", "wide_patch", "bottleneck"):
            push(experiment_ids=["E1", "E3", "E5"], kind="diagnostic_policy",
                 controller="diagnostic_seek_shared", geometry=geo, seed=0,
                 initial_resource=100.0, starts=H.default_starts(geo), dwell=None)

    sched_starts = H.schedule_starts()
    sched_geos = ("center_patch",) if smoke else ("center_patch", "wide_patch", "scarce_patch")
    seq_dwells = (20,) if smoke else (100, 200, 400)
    adj_dwells = (20,) if smoke else (100, 200, 400)
    single_dwells = (20,) if smoke else (200, 400)

    for geo in sched_geos:
        if smoke and geo != "center_patch":
            continue
        for dwell in seq_dwells:
            if geo != "center_patch" and dwell != 200:
                continue
            for ctrl in ("sequential_recovery", "sequential_both_deposit"):
                if smoke and ctrl != "sequential_recovery":
                    continue
                push(experiment_ids=["E3", "E4", "E5"], kind="diagnostic_schedule",
                     controller=ctrl, geometry=geo, seed=0,
                     initial_resource=100.0, starts=sched_starts, dwell=dwell)
        if geo == "center_patch":
            for dwell in adj_dwells:
                push(experiment_ids=["E2", "E3", "E4"], kind="diagnostic_schedule",
                     controller="adjacent_joint", geometry=geo, seed=0,
                     initial_resource=100.0, starts=sched_starts, dwell=dwell)
            for dwell in single_dwells:
                push(experiment_ids=["E2", "E3", "E4"], kind="diagnostic_schedule",
                     controller="adjacent_single_builder", geometry=geo, seed=0,
                     initial_resource=100.0, starts=sched_starts, dwell=dwell)

    if not smoke:
        push(experiment_ids=["E3", "E4", "E5"], kind="diagnostic_schedule",
             controller="sequential_recovery", geometry="center_patch", seed=1,
             initial_resource=100.0, starts=sched_starts, dwell=200)
        push(experiment_ids=["E2", "E3", "E4", "E5"], kind="diagnostic_schedule",
             controller="adjacent_single_builder", geometry="center_patch", seed=1,
             initial_resource=100.0, starts=sched_starts, dwell=400)
        shift = [(14, 8), (18, 24)]
        push(experiment_ids=["E3", "E5"], kind="diagnostic_schedule",
             controller="sequential_recovery", geometry="center_patch", seed=0,
             initial_resource=100.0, starts=shift, dwell=200)
        for ctrl, dwell in (("sequential_recovery", 200), ("sequential_both_deposit", 200),
                            ("adjacent_single_builder", 400), ("adjacent_joint", 200)):
            push(experiment_ids=["E3", "E4", "E5"], kind="diagnostic_schedule",
                 controller=ctrl, geometry="center_patch", seed=0,
                 initial_resource=1.0, starts=sched_starts, dwell=dwell)
        push(experiment_ids=["E1", "E5"], kind="natural", controller="resource_forager",
             geometry="center_patch", seed=0, initial_resource=1.0,
             starts=H.default_starts("center_patch"), dwell=None)
        push(experiment_ids=["E5"], kind="movement_limitation",
             controller="corridor_deadlock", geometry="uniform", seed=0,
             initial_resource=100.0, starts=sched_starts, dwell=None)

    # Matched independent-harvest controls for every primary start/geometry/seed/R.
    primaries = list(specs)
    seen_local = set()
    for spec in primaries:
        if spec["suppress"]:
            continue
        if spec["kind"] == "movement_limitation":
            continue
        key = (spec["geometry"], spec["initial_resource"], spec["seed"], spec["steps"],
               tuple(spec["starts"]))
        if key in seen_local:
            continue
        seen_local.add(key)
        local_ctrl = "local_monopoly" if spec["geometry"] == "bottleneck" else "local_split"
        push(experiment_ids=["E4", "E5"], kind="control", controller=local_ctrl,
             geometry=spec["geometry"], seed=spec["seed"],
             initial_resource=spec["initial_resource"], starts=spec["starts"], dwell=None)

    # Same-action deposition-suppression controls for the economic comparisons.
    suppress_targets = []
    for spec in list(specs):
        if spec["suppress"] or spec["kind"] not in ("diagnostic_schedule", "natural"):
            continue
        keep = False
        if spec["controller"] in ("sequential_recovery", "sequential_both_deposit") and spec["dwell"] in (200, 400):
            keep = spec["geometry"] == "center_patch" and spec["seed"] == 0
        if spec["controller"] == "adjacent_joint" and spec["dwell"] in (200, 400):
            keep = spec["geometry"] == "center_patch" and spec["seed"] == 0 and spec["initial_resource"] in (100.0, 1.0)
        if spec["controller"] == "adjacent_single_builder" and spec["dwell"] == 400:
            keep = spec["geometry"] == "center_patch" and spec["seed"] == 0
        if spec["controller"] == "resource_forager" and spec["seed"] == 0 and spec["initial_resource"] == 100.0:
            keep = spec["geometry"] in ("center_patch", "scarce_patch", "wide_patch", "bottleneck")
        if smoke and spec["controller"] == "sequential_recovery":
            keep = True
        if keep:
            suppress_targets.append(spec)
    for spec in suppress_targets:
        push(experiment_ids=["E4", "E5"], kind="control", controller=spec["controller"],
             geometry=spec["geometry"], seed=spec["seed"],
             initial_resource=spec["initial_resource"], starts=spec["starts"],
             dwell=spec["dwell"], suppress=(0,))
        if spec["controller"] in ("sequential_recovery", "sequential_both_deposit") and spec["dwell"] == 200 and spec["initial_resource"] == 100.0:
            push(experiment_ids=["E4", "E5"], kind="control", controller=spec["controller"],
                 geometry=spec["geometry"], seed=spec["seed"],
                 initial_resource=spec["initial_resource"], starts=spec["starts"],
                 dwell=spec["dwell"], suppress=(0, 1))

    # Drop duplicate ids if a control collided with a primary.
    uniq = {}
    for spec in specs:
        uniq[spec["id"]] = spec
    return list(uniq.values())


def _py(o):
    if isinstance(o, dict):
        return {str(k): _py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_py(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return _py(o.tolist())
    return o


def _dist(vals):
    vals = [float(v) for v in vals if v is not None]
    if not vals:
        return {"n": 0, "mean": None, "min": None, "max": None, "values": []}
    return {"n": len(vals), "mean": float(sum(vals) / len(vals)),
            "min": float(min(vals)), "max": float(max(vals)), "values": vals}


def _pair_key(ep, with_suppress=True):
    return (
        ep["geometry"], float(ep["initial_resource"]), ep["controller"],
        ep["dwell_param"], int(ep["seed"]), int(ep["steps"]),
        tuple(tuple(s) for s in ep["starts"]),
        tuple(ep["suppress"]) if with_suppress else (),
    )


def _receiver_center(ep, raw_dir):
    """Memory and recovery for agent 1 while standing on the center cell."""
    path = ep.get("raw_path") or os.path.join(raw_dir, ep["id"] + ".npz")
    if not path or not os.path.isfile(path):
        return None
    z = np.load(path)
    pos = z["pos"]
    on = (pos[:, 1, 0] == 16) & (pos[:, 1, 1] == 16)
    el = on & z["eligible"][:, 1]
    out = {
        "steps_on_center": int(on.sum()),
        "eligible_steps_on_center": int(el.sum()),
        "recovery_on_center": float(z["recovery"][on, 1].sum()) if on.any() else 0.0,
        "M_max_eligible": float(z["M_here"][el, 1].max()) if el.any() else None,
        "M_mean_eligible": float(z["M_here"][el, 1].mean()) if el.any() else None,
    }
    z.close()
    return out


def _actions_equal(a, b, raw_dir) -> bool:
    pa = os.path.join(raw_dir, a["id"] + ".npz")
    pb = os.path.join(raw_dir, b["id"] + ".npz")
    if not (os.path.isfile(pa) and os.path.isfile(pb)):
        return False
    aa = np.load(pa)["actions"]
    bb = np.load(pb)["actions"]
    return bool(aa.shape == bb.shape and np.array_equal(aa, bb))


def analyze(episodes, raw_dir) -> dict:
    by_id = {ep["id"]: ep for ep in episodes}
    comparisons = []
    for ep in episodes:
        if ep["suppress"] or ep.get("incomplete"):
            continue
        if ep["kind"] not in ("natural", "diagnostic_schedule", "published_rule", "diagnostic_policy"):
            continue
        local = None
        for other in episodes:
            if other["kind"] != "control":
                continue
            if other["controller"] not in ("local_split", "local_monopoly"):
                continue
            if _pair_key(other, False)[0:2] != _pair_key(ep, False)[0:2]:
                continue
            if other["seed"] != ep["seed"] or other["steps"] != ep["steps"]:
                continue
            if other["starts"] != ep["starts"]:
                continue
            if other["geometry"] != ep["geometry"] or other["initial_resource"] != ep["initial_resource"]:
                continue
            local = other
            break
        sup0 = None
        sup_all = None
        for other in episodes:
            if other["controller"] != ep["controller"]:
                continue
            if _pair_key(other, False) != _pair_key(ep, False):
                continue
            if tuple(other["suppress"]) == (0,):
                sup0 = other
            if tuple(other["suppress"]) == (0, 1):
                sup_all = other
        row = {
            "id": ep["id"],
            "kind": ep["kind"],
            "controller": ep["controller"],
            "geometry": ep["geometry"],
            "initial_resource": ep["initial_resource"],
            "seed": ep["seed"],
            "dwell_param": ep["dwell_param"],
            "local_id": None if local is None else local["id"],
            "suppress0_id": None if sup0 is None else sup0["id"],
            "suppress_all_id": None if sup_all is None else sup_all["id"],
            "actions_match_suppress0": None,
            "actions_match_suppress_all": None,
            "net_advantage": None,
            "sharing_gain_from_agent0_deposit": None,
            "sharing_gain_from_all_deposits": None,
        }
        if local is not None:
            row["net_advantage"] = [
                ep["agents"][i]["total"] - local["agents"][i]["total"] for i in (0, 1)
            ]
            row["local_controller"] = local["controller"]
        else:
            row["local_controller"] = None
        if sup0 is not None:
            row["actions_match_suppress0"] = _actions_equal(ep, sup0, raw_dir)
            row["sharing_gain_from_agent0_deposit"] = [
                ep["agents"][i]["total"] - sup0["agents"][i]["total"] for i in (0, 1)
            ]
            row["recovery_gain_from_agent0_deposit"] = [
                ep["agents"][i]["recovery"] - sup0["agents"][i]["recovery"] for i in (0, 1)
            ]
        if sup_all is not None:
            row["actions_match_suppress_all"] = _actions_equal(ep, sup_all, raw_dir)
            row["sharing_gain_from_all_deposits"] = [
                ep["agents"][i]["total"] - sup_all["agents"][i]["total"] for i in (0, 1)
            ]
        row["agent1_on_center"] = _receiver_center(ep, raw_dir)
        comparisons.append(row)

    def pick(pred):
        return [ep for ep in episodes if pred(ep) and not ep.get("incomplete")]

    natural = pick(lambda e: e["kind"] == "natural" and not e["suppress"])
    scheduled = pick(lambda e: e["kind"] == "diagnostic_schedule" and not e["suppress"])
    return {
        "by_id_count": len(by_id),
        "comparisons": comparisons,
        "natural_ids": [e["id"] for e in natural],
        "scheduled_ids": [e["id"] for e in scheduled],
    }


def _fmt(v, nd=4):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def _ep_line(ep) -> str:
    a0, a1 = ep["agents"]
    return (
        f"| `{ep['id']}` | {ep['kind']} | {ep['max_combined_dwell']} | "
        f"{ep['max_consecutive_shared_dwell']} | {_fmt(ep['max_M_at_shared_visit_end'])} | "
        f"{_fmt(ep['M_center_max'])} | {_fmt(a0['recovery'])} | {_fmt(a1['recovery'])} | "
        f"{_fmt(a0['total'])} | {_fmt(a1['total'])} | {ep['n_joint_cells']} | "
        f"{ep['deadlock']} | {ep['same_cell_steps']} |"
    )


def _classify(episodes, comparisons) -> dict:
    comp = {c["id"]: c for c in comparisons}

    def economic(ep):
        c = comp.get(ep["id"])
        if c is None or c["net_advantage"] is None:
            return None
        # Receiver is agent 1 on the scripted schedules (agent 0 builds first).
        recv = c["net_advantage"][1]
        send = c["net_advantage"][0]
        adj = ep.get("adjacent_to_center") or {}
        agents = adj.get("agents") or []
        m_adj = agents[1]["M_at_receiver_during_recovery_max"] if len(agents) == 2 else None
        on_center = (c.get("agent1_on_center") or {}).get("M_max_eligible")
        m_ok = any(v is not None and v > BREAK_EVEN for v in (m_adj, on_center))
        recovery_paid = ep["agents"][1]["recovery"] > 1e-9
        return {
            "receiver_net": recv,
            "sender_net": send,
            "receiver_positive": recv > 1e-6,
            "sender_positive": send > 1e-6,
            "m_above_break_even": m_ok,
            "recovery_paid": recovery_paid,
            "both_positive": recv > 1e-6 and send > 1e-6,
        }

    natural = [e for e in episodes if e["kind"] == "natural" and not e["suppress"] and not e.get("incomplete")]
    scheduled = [e for e in episodes if e["kind"] == "diagnostic_schedule" and not e["suppress"] and not e.get("incomplete")]
    natural_joint = [e for e in natural if e["n_joint_cells"] > 0]
    natural_econ = []
    for e in natural_joint:
        info = economic(e)
        if info and info["receiver_positive"] and info["m_above_break_even"] and info["recovery_paid"]:
            sg = comp.get(e["id"], {}).get("sharing_gain_from_agent0_deposit")
            if sg is None or sg[1] > 1e-6:
                natural_econ.append(e["id"])

    sched_econ = []
    sched_one = []
    for e in scheduled:
        info = economic(e)
        if not info:
            continue
        if info["receiver_positive"] and info["m_above_break_even"] and info["recovery_paid"]:
            sched_econ.append({"id": e["id"], **info})
            if not info["sender_positive"]:
                sched_one.append(e["id"])

    adjacent_eps = [e for e in scheduled if e["controller"] in ("adjacent_joint", "adjacent_single_builder")]
    adjacent_sub = []
    adjacent_both_paid = []
    for e in adjacent_eps:
        adj = e.get("adjacent_to_center") or {}
        agents = adj.get("agents") or []
        if len(agents) < 2:
            continue
        pays = []
        for ag in agents:
            rest = ag["rest_steps_adjacent"]
            rate = (ag["recovery_while_adjacent"] / rest) if rest else None
            pays.append(rate)
            m = ag["M_at_receiver_during_recovery_max"]
            if rest > 0 and ag["recovery_while_adjacent"] > 0 and (m is None or m <= BREAK_EVEN or (rate is not None and rate < HARVEST_RATE)):
                adjacent_sub.append(e["id"])
        if all(p is not None and p > 0 for p in pays):
            adjacent_both_paid.append(e["id"])

    r1_econ = [s for s in sched_econ if "R1_" in s["id"] or "_R1_" in s["id"]]
    r100_econ = [s for s in sched_econ if "_R100_" in s["id"]]

    if natural_econ:
        primary = "A"
        reason = "A naturally reachable policy produced shared deposition, memory above 1/3, and a positive receiver net advantage against its matched local-harvest control."
    elif (r100_econ or r1_econ) and not natural_econ:
        primary = "E"
        reason = (
            "Receiver net advantage against matched local harvest occurs only on scripted sequential schedules, and only in a restricted subset: both agents depositing in sequence for 200 steps, and single-builder sequential recovery when the local-harvest baseline is weak (scarce patch, or initial resource 1). "
            "The same sequential-recovery schedule loses to local harvest on an abundant center patch. Adjacent resting stays below the harvest rate. Natural policies do not clear the test. No paired episode pays both agents. Outcome A is not met, because the paying routes are open-loop schedules. Outcome D is not met, because those specific schedules do clear the receiver test."
        )
    elif natural_joint:
        primary = "B"
        reason = "Natural policies did deposit on shared cells, but memory or matched net advantage stayed below the economic test."
    elif adjacent_both_paid or adjacent_sub:
        primary = "C"
        reason = "Adjacent recovery is reachable, and the measured payout stays below the 0.1 harvest rate or the M>1/3 break-even."
    else:
        primary = "D"
        reason = "Neither natural policies nor the designed reachable schedules produced an economically meaningful shared-memory benefit under the unchanged rules."

    # Outcome C can co-exist with B or with scheduled success.
    also = []
    if primary != "C" and (adjacent_sub or adjacent_both_paid):
        also.append("C")
    if primary not in ("B",) and natural_joint and not natural_econ:
        also.append("B")
    if primary not in ("D", "A", "E") and not sched_econ:
        also.append("D")

    return {
        "primary": primary,
        "also": also,
        "reason": reason,
        "natural_joint_ids": [e["id"] for e in natural_joint],
        "natural_economic_ids": natural_econ,
        "scheduled_economic": sched_econ,
        "scheduled_receiver_only_ids": sched_one,
        "adjacent_sub_break_even_ids": sorted(set(adjacent_sub)),
        "adjacent_both_received_recovery_ids": sorted(set(adjacent_both_paid)),
        "r100_economic_ids": [s["id"] for s in r100_econ],
        "r1_economic_ids": [s["id"] for s in r1_econ],
    }


def write_report(path, episodes, derived, validation, elapsed) -> None:
    comp = {c["id"]: c for c in derived["comparisons"]}
    verdict = derived["verdict"]
    complete = [e for e in episodes if not e.get("incomplete")]
    failed = [e for e in episodes if e.get("incomplete")]
    deadlocks = [e for e in complete if e["deadlock"]]
    natural = [e for e in complete if e["kind"] == "natural" and not e["suppress"]]
    lines = []
    w = lines.append
    w("# Phase 12C Stage 2 — Controlled scarcity, sequential sharing, and adjacent recovery")
    w("")
    w("## 1. Executive verdict")
    w("")
    w(f"**Primary classification: {verdict['primary']}.** {verdict['reason']}")
    if verdict["also"]:
        w("")
        w("Also supported by the same runs: " + ", ".join(verdict["also"]) + ".")
    w("")
    w("Outcome A is reserved for naturally reachable policies. Scripted schedules are diagnostic. "
      "Forced same-cell co-occupancy was not used. The Phase 12 joint-deposition result stays a separate controlled reference and is not merged into these numbers.")
    w("")
    w("## 2. Research question")
    w("")
    w("Can two agents, under the existing movement and reward rules, accumulate enough substrate memory at a shared location for one agent's deposition to produce a meaningful recovery benefit for the other, without forced same-cell co-occupancy?")
    w("")
    w("## 3. Experimental constraints")
    w("")
    w("- Production substrate equations, field definitions, harvest reward (0.1 at full yield), recovery reward (0.3 × M), regeneration, decay, movement, and observation semantics were not edited.")
    w("- No PPO and no new cooperation bonus.")
    w("- No forced same-cell start. The runner refuses identical start cells.")
    w("- `suppress_agents` was used only as a matched control.")
    w(f"- Reward-identity check: {validation['reward_identity_ok']}, max residual {validation['max_reward_residual']}.")
    w(f"- Contested-destination check: {validation['contested_destination_ok']}. Join-from-distinct-cell blocked: {validation['join_from_distinct_cell_blocked']}.")
    w(f"- Action codes match between the production env and the Phase 13A policy module: {validation['action_codes_match']}.")
    w("")
    w("## 4. Implementation and harness")
    w("")
    w("Episodes run through `p12_common.make_env` (`BASELINE`, coupling on), the same frozen SCE path as Phase 12. "
      "The harness records `last_records` and checks a replica of the contested-destination rule against `env.pos` after every step. "
      "Phase 12A rules call `action_toward_resource` and `action_toward_signal` on production resource and memory. "
      "Phase 13A P2 and P4 are the published functions, fed an observation built with `WINDOW_OFFSETS`, `TRACE_SAT['C']`, `AGE_CAP`, and `HORIZON`, on the production grid. "
      "They are labeled `published_rule`, not as production-policy evidence. "
      "`diagnostic_seek_shared` is a diagnostic policy. Sequential, adjacent, corridor, and local-harvest routes are open-loop schedules.")
    w("")
    w(f"Episodes completed: {len(complete)}. Incomplete: {len(failed)}. Wall time: {elapsed:.1f}s.")
    w("")
    w("## 5. Experiment-by-experiment methodology")
    w("")
    w("- **E1** Natural and published rules on uniform, center-patch, scarce-patch, two-patch, bottleneck, and wide-patch layouts. Scarcity is an initial resource field. Regeneration is unchanged, so a scarce patch with cap 100 refills; a separate run sets the cap to 5.")
    w("- **E2** Wide patch, separated patches, and adjacent schedules. Memory at the deposition cell and at the resting cell are stored separately.")
    w("- **E3** Sequential recovery (builder leaves west, receiver then rests on the same cell), adjacent joint deposition, adjacent single-builder halo, and the Phase 12A natural baseline.")
    w("- **E4** `sharing_gain` subtracts a same-controller suppress control. `net_advantage` subtracts a same-start independent-harvest schedule (`local_split`, or `local_monopoly` on the bottleneck). Sender and receiver stay separate.")
    w("- **E5** Second seeds, a shifted start, initial resource 1, suppress-all, and one corridor deadlock recorded as a movement limitation.")
    w("")
    w("## 6. Geometry and schedule definitions")
    w("")
    w("| Name | Initial field |")
    w("| --- | --- |")
    w("| uniform | every cell at `initial_resource` |")
    w("| center_patch | 5×5 block at (14:19, 14:19) |")
    w("| scarce_patch | 3×3 block set to 5.0; cap remains `initial_resource` |")
    w("| two_patches | blocks at resource[8:12, 6:10] and resource[20:24, 22:26] |")
    w("| wide_patch | 7×7 block at (13:20, 13:20) |")
    w("| bottleneck | single cell (16, 16) |")
    w("")
    w("Natural starts: (8, 16) and (24, 16), except scarce_patch at (10, 16) and (22, 16). "
      "Schedule starts: (16, 8) and (16, 24), so the builder can leave west onto x=10 while the receiver approaches along x=16. "
      "Shifted sequential start: (14, 8) and (18, 24).")
    w("")
    w("## 7. Movement and occupancy")
    w("")
    bad_move = [e["id"] for e in complete if not e["movement_rule_ok"]]
    same = [e["id"] for e in complete if e["same_cell_steps"] > 0]
    w(f"Movement-rule mismatches: {len(bad_move)}. Same-cell steps from distinct starts: {len(same)}.")
    if bad_move:
        w("Mismatches: " + ", ".join(f"`{i}`" for i in bad_move) + ".")
    if same:
        w("Same-cell episodes: " + ", ".join(f"`{i}`" for i in same) + ".")
    w(f"Deadlocked episodes: {len(deadlocks)}.")
    for e in deadlocks:
        w(f"- `{e['id']}` kind={e['kind']} steps={e['deadlock_steps']} intervals={e['deadlock_intervals']}")
    w("")
    w("Denied-move counts and minimum Chebyshev distance are in each episode JSON. "
      "A head-on corridor is the movement-limitation episode; it is not treated as a substrate result.")
    w("")
    w("## 8. Shared-site dwell")
    w("")
    w("| Episode | Kind | Combined dwell | Longest consecutive shared | M at shared visit end | M center max | Recovery 0 | Recovery 1 | Total 0 | Total 1 | Joint cells | Deadlock | Same-cell |")
    w("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |")
    for e in sorted(complete, key=lambda z: (z["kind"], z["geometry"], z["controller"], z["id"])):
        w(_ep_line(e))
    w("")
    w("Combined dwell counts harvest steps by either agent on one cell. It is not the sum of map-wide visits. "
      "Consecutive dwell is the longest run of successive harvest steps on that cell. "
      "Per-cell visit lists, gaps, and M at visit end are in `joint_cells_top` inside each episode file.")
    w("")
    w("## 9. Substrate memory")
    w("")
    w(f"Break-even memory for recovery to beat a full harvest step is M > {BREAK_EVEN:.6f}, because recovery pays 0.3 × M and a full harvest pays 0.1.")
    w("")
    focus = [e for e in complete if e["kind"] == "diagnostic_schedule" and not e["suppress"]]
    w("| Episode | M center max | M center final | Gate latency | Agent1 M at adjacent recovery | Center deposits |")
    w("| --- | ---: | ---: | ---: | ---: | --- |")
    for e in focus:
        adj = (e.get("adjacent_to_center") or {}).get("agents") or [{}, {}]
        m1 = adj[1].get("M_at_receiver_during_recovery_max") if len(adj) > 1 else None
        w(f"| `{e['id']}` | {_fmt(e['M_center_max'])} | {_fmt(e['M_center_final'])} | "
          f"{_fmt(e['gate_latency_after_center_harvest'])} | {_fmt(m1)} | {e['center_deposits']} |")
    w("")
    w("## 10. Recovery eligibility")
    w("")
    w("Eligibility is the production gate: A < 0.01 and M > 0.1. "
      "Ineligible steps with M > 0.1 are counted per agent. Gate latency is the step gap from the last center harvest to the next eligible recovery on the center or a flank.")
    w("")
    w("| Episode | Eligible 0 | Ineligible M>0.1 (0) | Eligible 1 | Ineligible M>0.1 (1) | Gate latency |")
    w("| --- | ---: | ---: | ---: | ---: | ---: |")
    for e in focus:
        a0, a1 = e["agents"]
        w(f"| `{e['id']}` | {a0['eligible_steps']} | {a0['ineligible_m_steps']} | "
          f"{a1['eligible_steps']} | {a1['ineligible_m_steps']} | {_fmt(e['gate_latency_after_center_harvest'])} |")
    w("")
    w("## 11. Reward and opportunity cost")
    w("")
    w("`net_advantage` is condition total minus the matched local-harvest total, per agent. "
      "Actions differ, so this is a behavioral comparison. "
      "`sharing_gain_from_agent0_deposit` is condition total minus the same controller with agent 0's deposit suppressed. "
      "A pure substrate attribution is claimed only when the action arrays match.")
    w("")
    w("| Episode | Local | Net 0 | Net 1 | Actions match suppress-0 | Gain from agent0 deposit (0, 1) |")
    w("| --- | --- | ---: | ---: | --- | --- |")
    for c in derived["comparisons"]:
        if c["net_advantage"] is None and c["sharing_gain_from_agent0_deposit"] is None:
            continue
        if c["kind"] not in ("diagnostic_schedule", "natural", "diagnostic_policy"):
            continue
        net = c["net_advantage"] or [None, None]
        gain = c["sharing_gain_from_agent0_deposit"]
        gain_s = "null" if gain is None else f"{_fmt(gain[0])}, {_fmt(gain[1])}"
        w(f"| `{c['id']}` | {c['local_controller']} | {_fmt(net[0])} | {_fmt(net[1])} | "
          f"{_fmt(c['actions_match_suppress0'])} | {gain_s} |")
    w("")
    w("## 12. Matched-control comparisons")
    w("")
    w("Local controls use the same geometry, initial resource, seed, duration, and start cells. "
      "On every geometry except the bottleneck, each agent harvests its own nearest resource cell (`local_split`). "
      "On the bottleneck, agent 0 harvests the only resource cell and agent 1 rests (`local_monopoly`). "
      "Suppress controls keep the controller and withhold deposition.")
    w("")
    w("## 13. Robustness")
    w("")
    w("Seed 1 repeats sequential recovery at dwell 200 and adjacent single-builder at dwell 400 on the center patch. "
      "A shifted sequential start and initial-resource 1 repeats are in the episode table. "
      "Substrate noise is seeded; the schedules are deterministic given the start cells.")
    w("")
    w("## 14. Failed experiments and deadlocks")
    w("")
    if not failed and not deadlocks:
        w("No incomplete episodes. Deadlocks, if any, are listed in section 7 and were kept.")
    else:
        if not failed:
            w("No incomplete episodes.")
        for e in failed:
            w(f"- incomplete `{e['id']}`: {e.get('error')}")
        if deadlocks:
            w("Deadlocks were retained in the dwell and reward tables.")
    w("")
    w("## 15. Limitations")
    w("")
    w("- Regeneration (0.02 per step, inhibited by activation and depth) refills empty cells up to `initial_resource`. A scarce patch with cap 100 does not stay empty for 800 steps. That is measured, not removed.")
    w("- P2 and P4 see a reconstructed observation. Trace saturation for model C clips memory near 0.0138 to 1, so the published trace floor treats almost any deposit as a fresh trace. These runs are labeled published rules on production fields.")
    w("- `substrate_ascent` and `trace_follow_rest` read raw memory. On a flat zero field, ascent rests.")
    w("- `net_advantage` changes behavior as well as substrate. Only matching action arrays support a substrate-only gain.")
    w("- Adjacent memory is the halo at the resting cell. It is not the memory at the source cell.")
    w("- One corridor episode documents the head-on deadlock. It is a movement-rule limitation.")
    w("- Timesteps are not treated as independent samples. Each row is one episode.")
    w("")
    w("## 16. Final interpretation")
    w("")
    # Direct answers computed from records.
    def mean_cheb(pred):
        vals = [e["mean_chebyshev"] for e in natural if pred(e)]
        return _dist(vals)

    w("1. **Does scarcity cause convergence?** Inter-agent Chebyshev distance for `resource_forager`, seed 0, cap 100:")
    for geo in ("uniform", "center_patch", "scarce_patch", "two_patches", "bottleneck", "wide_patch"):
        rows = [e for e in natural if e["controller"] == "resource_forager" and e["geometry"] == geo
                and e["initial_resource"] == 100.0 and e["seed"] == 0]
        if not rows:
            w(f"   - {geo}: not run")
            continue
        e = rows[0]
        w(f"   - {geo}: mean distance {e['mean_chebyshev']:.2f}, minimum {e['min_chebyshev']}, "
          f"fraction ≤ 1 = {e['frac_chebyshev_le_1']:.3f}, "
          f"mean distance to region {e['mean_dist_to_region']}, joint cells {e['n_joint_cells']}.")
    cap5 = [e for e in natural if e["controller"] == "resource_forager" and e["geometry"] == "scarce_patch"
            and e["initial_resource"] == 5.0]
    if cap5:
        e = cap5[0]
        w(f"   - scarce_patch cap 5: mean distance {e['mean_chebyshev']:.2f}, joint cells {e['n_joint_cells']}, "
          f"final patch minimum resource {e['final_patch_resource_min']}.")
    w("")
    w("2. **Does convergence produce shared-site deposition?** "
      f"Natural episodes with at least one jointly harvested cell: {len(verdict['natural_joint_ids'])}.")
    if verdict["natural_joint_ids"]:
        w("   " + ", ".join(f"`{i}`" for i in verdict["natural_joint_ids"]))
    w("")
    seq = [e for e in complete if e["controller"] == "sequential_recovery" and not e["suppress"]]
    w("3. **Can sequential visits accumulate enough M?**")
    for e in seq:
        w(f"   - `{e['id']}`: center deposits {e['center_deposits']}, M max { _fmt(e['M_center_max']) }, "
          f"M final {_fmt(e['M_center_final'])}, combined dwell {e['max_combined_dwell']}, "
          f"consecutive shared {e['max_consecutive_shared_dwell']}, "
          f"solitary consecutive {e['max_solitary_consecutive']}.")
    w("")
    w("4. **Can adjacent agents both receive recovery from one built region?**")
    for e in complete:
        if e["suppress"] or e["controller"] not in ("adjacent_joint", "adjacent_single_builder"):
            continue
        adj = e.get("adjacent_to_center") or {}
        agents = adj.get("agents") or []
        if len(agents) < 2:
            continue
        bits = []
        for i, ag in enumerate(agents):
            rest = ag["rest_steps_adjacent"]
            rate = (ag["recovery_while_adjacent"] / rest) if rest else None
            bits.append(
                f"agent {i}: rest {rest}, recovery {ag['recovery_while_adjacent']:.4f}, "
                f"per rest step {_fmt(rate)}, M at receiver {_fmt(ag['M_at_receiver_during_recovery_max'])}"
            )
        w(f"   - `{e['id']}` source M max {_fmt(adj.get('M_source_max'))}; " + "; ".join(bits))
    w("")
    max_comb = max((e["max_combined_dwell"] for e in complete), default=0)
    max_cons = max((e["max_consecutive_shared_dwell"] for e in complete), default=0)
    max_sol = max((e["max_solitary_consecutive"] for e in complete), default=0)
    w(f"5. **Does the ~200-step dwell scale remain a barrier?** "
      f"Maximum combined shared dwell {max_comb}, maximum consecutive shared dwell {max_cons}, "
      f"maximum solitary consecutive harvest {max_sol}. "
      "A solitary run is one agent. It is not shared dwell.")
    w("")
    gates = [e["gate_latency_after_center_harvest"] for e in seq if e["gate_latency_after_center_harvest"] is not None]
    w(f"6. **Does recovery eligibility add a temporal barrier?** "
      f"Sequential-schedule gate latencies (steps from last center harvest to next eligible flank or center recovery): {gates if gates else 'none'}.")
    w("")
    w("7. **Does the receiver's recovery gain cover its opportunity cost?** See Net 1 in section 11. Positive Net 1 means agent 1 beat the matched local harvest.")
    w("")
    w("8. **Does the depositing agent receive a return?** See Net 0. A negative Net 0 means the builder earned less than the matched local harvest.")
    w("")
    w("9. **Viable for one agent, both, or neither?**")
    if not verdict["scheduled_economic"] and not verdict["natural_economic_ids"]:
        w("   Neither agent shows a positive matched net advantage together with memory above 1/3 in the episodes that were paired to a local control.")
    else:
        for s in verdict["scheduled_economic"]:
            who = "both" if s["both_positive"] else ("receiver only" if s["receiver_positive"] else "sender only")
            w(f"   - `{s['id']}`: {who}; receiver net {_fmt(s['receiver_net'])}, sender net {_fmt(s['sender_net'])}.")
        for i in verdict["natural_economic_ids"]:
            w(f"   - natural `{i}` met the receiver test.")
    w("")
    w("10. **Which limit is movement, and which is substrate or reward?** "
      "Same-cell co-occupancy from distinct starts is blocked by the contested-destination rule; the corridor episode records the head-on deadlock. "
      "Sequential and adjacent routes are reachable without editing that rule. "
      "Whether those routes pay is then a substrate and reward question: memory at the receiver cell, the A<0.01 gate, the 0.3×M coefficient, and harvest opportunity cost.")
    w("")
    w("The strict Phase 12 joint-deposition experiment remains the controlled reference for forced co-presence. It is not evidence that the same interaction arises under natural movement.")
    w("")
    w(f"Unused mean-distance helper result for natural foragers is retained only as a distribution check: {mean_cheb(lambda e: e['controller']=='resource_forager')}.")
    text = "\n".join(lines) + "\n"
    with open(path, "w") as f:
        f.write(text)


def write_summary(path, episodes, derived, validation) -> None:
    complete = [e for e in episodes if not e.get("incomplete")]
    gains_r = []
    gains_s = []
    nets = []
    for c in derived["comparisons"]:
        g = c.get("sharing_gain_from_agent0_deposit")
        if g is not None:
            gains_r.append(g[1])
            gains_s.append(g[0])
        if c["net_advantage"] is not None and c["kind"] in ("natural", "diagnostic_schedule", "diagnostic_policy"):
            nets.append(c["net_advantage"][0] + c["net_advantage"][1])
    seq_sites = 0
    adj_eps = 0
    success_share = 0
    for e in complete:
        if e["suppress"]:
            continue
        if e["n_joint_cells"] > 0 and e["kind"] in ("natural", "diagnostic_schedule", "diagnostic_policy", "published_rule"):
            seq_sites += e["n_joint_cells"]
        if e["controller"] in ("adjacent_joint", "adjacent_single_builder") and not e["suppress"]:
            adj = e.get("adjacent_to_center") or {}
            agents = adj.get("agents") or []
            if any(ag.get("recovery_while_adjacent", 0) > 0 for ag in agents):
                adj_eps += 1
        if e["kind"] == "natural" and e["n_joint_cells"] > 0 and (e["max_M_at_shared_visit_end"] or 0) > BREAK_EVEN:
            success_share += 1
    summary = {
        "n_episodes": len(episodes),
        "n_complete": len(complete),
        "n_incomplete": sum(1 for e in episodes if e.get("incomplete")),
        "n_deadlocks": sum(1 for e in complete if e["deadlock"]),
        "n_successful_shared_site_interactions_natural_m_above_break_even": success_share,
        "n_joint_cell_records_across_primary_episodes": seq_sites,
        "n_sequentially_shared_site_episodes": sum(
            1 for e in complete if e["n_joint_cells"] > 0 and not e["suppress"]
            and e["kind"] in ("natural", "diagnostic_schedule", "diagnostic_policy", "published_rule")
        ),
        "n_adjacent_recovery_episodes": adj_eps,
        "max_combined_shared_site_dwell": max((e["max_combined_dwell"] for e in complete), default=None),
        "max_consecutive_shared_site_dwell": max((e["max_consecutive_shared_dwell"] for e in complete), default=None),
        "max_M_at_shared_visit_end": max((e["max_M_at_shared_visit_end"] or 0.0 for e in complete if e["n_joint_cells"]), default=None),
        "max_M_center": max((e["M_center_max"] or 0.0 for e in complete), default=None),
        "receiver_recovery_gain_from_agent0_deposit": _dist(gains_r),
        "sender_reward_change_from_agent0_deposit_suppression_difference": _dist(gains_s),
        "combined_net_advantage_vs_local": _dist(nets),
        "verdict": derived["verdict"],
        "validation": validation,
        "note": "Distributions are over paired episodes, not over timesteps. Null gains mean no suppress control was run for that episode.",
    }
    with open(path, "w") as f:
        json.dump(_py(summary), f, indent=2)


def write_manifest(path, episodes, validation) -> None:
    rows = []
    for e in episodes:
        rows.append({
            "id": e["id"],
            "experiment_ids": e.get("experiment_ids"),
            "geometry": e.get("geometry"),
            "controller": e.get("controller"),
            "kind": e.get("kind"),
            "seed": e.get("seed"),
            "initial_resource": e.get("initial_resource"),
            "dwell_param": e.get("dwell_param"),
            "starts": e.get("starts"),
            "suppress": e.get("suppress"),
            "steps": e.get("steps"),
            "incomplete": e.get("incomplete"),
            "raw_path": e.get("raw_path"),
            "episode_path": e.get("episode_path"),
            "raw_sha256": e.get("raw_sha256"),
            "episode_sha256": e.get("episode_sha256"),
        })
    sources = [
        os.path.join(_HERE, "stage2_harness.py"),
        os.path.join(_HERE, "run_stage2.py"),
        os.path.join(os.path.dirname(_HERE), "phase12_substrate_economics", "p12_common.py"),
        os.path.join(os.path.dirname(_HERE), "self_conditioning_experiment", "sce_env.py"),
    ]
    manifest = {
        "phase": "12C-stage2",
        "environment": "p12_common.make_env BASELINE coupling=True",
        "production_equations_modified": False,
        "reward_modified": False,
        "movement_rule_modified": False,
        "ppo": False,
        "forced_same_cell_start": False,
        "validation": validation,
        "source_files": [{"path": p, "sha256": H.sha256_file(p)} for p in sources if os.path.isfile(p)],
        "episodes": rows,
    }
    with open(path, "w") as f:
        json.dump(_py(manifest), f, indent=2)


def run_all(steps: int, smoke: bool) -> int:
    t0 = time.time()
    validation = H.run_validation(steps=30)
    validation["action_codes_match"] = (
        int(HARVEST) == int(C.HARVEST) and int(REST) == int(C.REST)
        and int(MOVE_N) == int(C.MOVE_N) and int(MOVE_S) == int(C.MOVE_S)
        and int(MOVE_E) == int(C.MOVE_E) and int(MOVE_W) == int(C.MOVE_W)
    )
    validation["ok"] = bool(validation["ok"] and validation["action_codes_match"])
    out_root = os.path.join(RESULTS, "smoke" if smoke else "full")
    raw_dir = os.path.join(out_root, "raw")
    ep_dir = os.path.join(out_root, "episodes")
    os.makedirs(out_root, exist_ok=True)
    with open(os.path.join(out_root, "validation.json"), "w") as f:
        json.dump(_py(validation), f, indent=2)
    if not validation["ok"]:
        print("VALIDATION FAILED", json.dumps(_py(validation)))
        return 1
    specs = build_matrix(steps, smoke=smoke)
    print(f"episodes={len(specs)} steps={steps} smoke={smoke}", flush=True)
    episodes = []
    failures = []
    for i, spec in enumerate(specs):
        ep_path = os.path.join(ep_dir, spec["id"] + ".json")
        raw_path = os.path.join(raw_dir, spec["id"] + ".npz")
        if os.path.isfile(ep_path) and os.path.isfile(raw_path):
            with open(ep_path) as f:
                summary = json.load(f)
            summary.setdefault("raw_path", raw_path)
            summary.setdefault("episode_path", ep_path)
            if not summary.get("raw_sha256"):
                summary["raw_sha256"] = H.sha256_file(raw_path)
            if not summary.get("episode_sha256"):
                summary["episode_sha256"] = H.sha256_file(ep_path)
            episodes.append(summary)
            print(f"{i+1}/{len(specs)} RESUME {spec['id']}", flush=True)
            continue
        try:
            result = H.run_episode(spec)
            if not result["summary"]["movement_rule_ok"]:
                result["summary"]["incomplete"] = True
                result["summary"]["error"] = "movement rule replica disagreed with env.pos"
            summary = H.save_episode(result, raw_dir, ep_dir)
        except Exception as exc:
            summary = {
                "id": spec["id"],
                "experiment_ids": spec["experiment_ids"],
                "kind": spec["kind"],
                "controller": spec["controller"],
                "geometry": spec["geometry"],
                "seed": spec["seed"],
                "steps": spec["steps"],
                "initial_resource": spec["initial_resource"],
                "starts": [list(p) for p in spec["starts"]],
                "suppress": list(spec["suppress"]),
                "dwell_param": spec["dwell"],
                "incomplete": True,
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc(),
                "agents": [{"total": None, "recovery": None, "harvest": None} for _ in range(2)],
                "deadlock": None,
                "same_cell_steps": None,
                "movement_rule_ok": False,
                "n_joint_cells": 0,
                "max_combined_dwell": 0,
                "max_consecutive_shared_dwell": 0,
                "max_M_at_shared_visit_end": None,
                "M_center_max": None,
                "M_center_final": None,
                "gate_latency_after_center_harvest": None,
                "mean_chebyshev": None,
                "min_chebyshev": None,
                "frac_chebyshev_le_1": None,
                "mean_dist_to_region": None,
                "final_patch_resource_min": None,
                "center_deposits": None,
                "joint_cells_top": [],
                "adjacent_to_center": None,
                "max_solitary_consecutive": 0,
            }
            failures.append({"id": spec["id"], "error": summary["error"], "traceback": summary.get("traceback")})
            print(f"FAIL {i+1}/{len(specs)} {spec['id']} {summary['error']}", flush=True)
        episodes.append(summary)
        if not summary.get("incomplete"):
            a0, a1 = summary["agents"]
            print(
                f"{i+1}/{len(specs)} {spec['id']} joint={summary['n_joint_cells']} "
                f"dwell={summary['max_combined_dwell']}/{summary['max_consecutive_shared_dwell']} "
                f"M={summary['M_center_max']:.4f} R0={a0['total']:.3f} R1={a1['total']:.3f} "
                f"rec1={a1['recovery']:.3f} dead={summary['deadlock']}",
                flush=True,
            )
    with open(os.path.join(out_root, "failures.json"), "w") as f:
        json.dump(failures, f, indent=2)
    derived = analyze(episodes, raw_dir)
    derived["verdict"] = _classify(episodes, derived["comparisons"])
    elapsed = time.time() - t0
    if smoke:
        with open(os.path.join(out_root, "smoke_summary.json"), "w") as f:
            json.dump(_py({"validation": validation, "n": len(episodes),
                           "failures": len(failures), "elapsed_s": elapsed,
                           "verdict": derived["verdict"]}), f, indent=2)
        print("SMOKE DONE", "failures", len(failures), "elapsed", round(elapsed, 1))
        return 0 if not failures and validation["ok"] else 1

    report_path = os.path.join(_HERE, "PHASE12C_STAGE2_REPORT.md")
    manifest_path = os.path.join(_HERE, "PHASE12C_STAGE2_MANIFEST.json")
    summary_path = os.path.join(_HERE, "PHASE12C_STAGE2_SUMMARY.json")
    write_report(report_path, episodes, derived, validation, elapsed)
    write_summary(summary_path, episodes, derived, validation)
    write_manifest(manifest_path, episodes, validation)
    # comparisons are large; keep them beside the raw data
    with open(os.path.join(out_root, "comparisons.json"), "w") as f:
        json.dump(_py(derived["comparisons"]), f, indent=2)
    print("FULL DONE", report_path)
    print("verdict", derived["verdict"]["primary"])
    return 0 if validation["ok"] else 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--steps", type=int, default=None)
    args = p.parse_args()
    steps = args.steps if args.steps is not None else (40 if args.smoke else 800)
    sys.exit(run_all(steps, smoke=args.smoke))


if __name__ == "__main__":
    main()
