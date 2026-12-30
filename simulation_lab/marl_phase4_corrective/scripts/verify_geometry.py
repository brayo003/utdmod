#!/usr/bin/env python3
"""Verify corrective Task D control isolation and Task E mirrored geometry against actual
Java production substrate behaviour on development and validation cohorts.

This script does not touch held-out scenarios. Outputs raw verification evidence under
simulation_lab/marl_phase4_corrective/geometry/.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from phase4c_core import PHASE_ROOT, TASK_D_CONDITIONS, JavaBridge, sha256_file


def task_d_verify(bridge: JavaBridge, base: int, n: int) -> Dict[str, Any]:
    seeds = [base + i for i in range(n)]
    out: Dict[str, Any] = {"cohort_base": base, "n_scenarios": n, "rows": [], "checks": {}}
    # Find seeds and compare B_SHARED vs each condition using action=1 (A1 chooses RELAY_0).
    for cond in TASK_D_CONDITIONS:
        resets = bridge.reset_batch("D", cond, seeds)
        # Use action=1 for all A1 steps then action=1 for A2 (not used for isolation checks).
        steps = bridge.step_batch([1] * len(seeds), cond, "D")
        for i, (r, s) in enumerate(zip(resets, steps)):
            ir, ins = r["info"], s["info"]
            out["rows"].append({
                "seed": seeds[i], "condition": cond,
                "hidden_bit": ir["hidden_bit"],
                "a0_source_targets": ir.get("source_targets_used"),
                "a1_observation": ir.get("a1_observation"),
                "a0_source_calls": ir.get("source_contribution_calls"),
                "a0_source_impulse": ir.get("source_total_impulse"),
                "relay_targets": ins.get("relay_targets_used"),
                "relay_calls": ins.get("relay_contribution_calls"),
                "relay_impulse": ins.get("relay_total_impulse"),
                "tick": ins.get("tick"),
                "published_epoch_id": ins.get("published_epoch_id"),
                "a2_observation": ins.get("a2_observation"),
                "a2_raw_receiver_substrate": ins.get("a2_receiver_published_substrate"),
            })
    by_cond: Dict[str, Dict[int, Dict[str, Any]]] = {}
    for row in out["rows"]:
        by_cond.setdefault(row["condition"], {})[row["seed"]] = row

    def count_where(cond: str, pred) -> int:
        return sum(1 for r in by_cond[cond].values() if pred(r))

    # Source/relay independence checks on all seeds.
    out["checks"] = {
        "b_shared_source_matches_expected_site": count_where(
            "B_SHARED",
            lambda r: r["a0_source_targets"] == ([[1, 0]] if r["hidden_bit"] == 1 else [[-1, 0]]),
        ),
        "b_shared_relay_matches_action": count_where("B_SHARED", lambda r: r["relay_targets"] == [[10, 0]]),
        "source_wrong_flips_source_only": count_where(
            "D_SOURCE_WRONG",
            lambda r: r["a0_source_targets"] == ([[-1, 0]] if r["hidden_bit"] == 1 else [[1, 0]])
            and r["relay_targets"] == [[10, 0]],
        ),
        "relay_wrong_flips_relay_only": count_where(
            "D_RELAY_WRONG",
            lambda r: r["a0_source_targets"] == ([[1, 0]] if r["hidden_bit"] == 1 else [[-1, 0]])
            and r["relay_targets"] == [[12, 0]],
        ),
        "both_wrong_flips_both": count_where(
            "D_BOTH_WRONG",
            lambda r: r["a0_source_targets"] == ([[-1, 0]] if r["hidden_bit"] == 1 else [[1, 0]])
            and r["relay_targets"] == [[12, 0]],
        ),
        "relay_wrong_same_a1_obs_as_shared": count_where(
            "D_RELAY_WRONG",
            lambda r: r["a1_observation"] == by_cond["B_SHARED"][r["seed"]]["a1_observation"],
        ),
        "relay_wrong_same_magnitude_as_shared": count_where(
            "D_RELAY_WRONG",
            lambda r: abs(r["relay_impulse"] - by_cond["B_SHARED"][r["seed"]]["relay_impulse"]) < 1e-12
            and r["relay_calls"] == by_cond["B_SHARED"][r["seed"]]["relay_calls"],
        ),
        "relay_wrong_different_a2_observation": count_where(
            "D_RELAY_WRONG",
            lambda r: r["a2_observation"] != by_cond["B_SHARED"][r["seed"]]["a2_observation"],
        ),
        "ablation_zero_substrate": count_where(
            "C_ABLATION", lambda r: all(abs(x) < 1e-15 for x in r["a2_observation"][4:])
            and r["relay_impulse"] == 0.0 and r["a0_source_impulse"] == 0.0
        ),
        "relay_cleared_zero_observed_signal_but_positive_raw": count_where(
            "C_RELAY_CLEARED", lambda r: all(abs(x) < 1e-15 for x in r["a2_observation"][4:])
            and max(r["a2_raw_receiver_substrate"]) > 0.0
        ),
        "relay_delayed_no_timely_relay_impulse": count_where(
            "C_RELAY_DELAYED", lambda r: r["relay_impulse"] == 0.0
            and all(abs(x) < 1e-15 for x in r["a2_observation"][4:])
        ),
        "relay_irrelevant_symmetric_w_e": count_where(
            "C_RELAY_IRRELEVANT",
            lambda r: abs(r["a2_observation"][6] - r["a2_observation"][8]) < 1e-12
            and r["relay_impulse"] > 0.0 and len(r["relay_targets"]) == 2
        ),
    }
    out["check_denominator"] = n
    return out


def task_e_verify(bridge: JavaBridge, base: int, n: int) -> Dict[str, Any]:
    seeds = [base + i for i in range(n)]
    # Use distance 1 reset to identify event-present seeds (distance override does not change hiddenBit).
    r1 = bridge.reset_batch("E", "B_SHARED", seeds, {"distance": 1})
    present = [seeds[i] for i, r in enumerate(r1) if r["info"]["hidden_bit"] == 1]
    absent = [seeds[i] for i, r in enumerate(r1) if r["info"]["hidden_bit"] == 0]
    out: Dict[str, Any] = {
        "cohort_base": base, "n_scenarios": n,
        "n_event_present": len(present), "n_event_absent": len(absent),
        "mirror_checks": [], "distance_signal_summary": {},
    }
    # Mirror geometry check d=1,2,3 on event-present seeds.
    max_self_diff = 0.0
    max_swap_diff = 0.0
    matched = 0
    compared = 0
    for d in (1, 2, 3):
        ov = {"distance": d}
        rs = bridge.reset_batch("E", "B_SHARED", present, ov)
        rw = bridge.reset_batch("E", "E_WRONG_MATCHED", present, ov)
        for s, a, b in zip(present, rs, rw):
            ia, ib = a["info"], b["info"]
            sa = np.asarray(ia["decision_time_receiver_substrate"], dtype=np.float64)
            sb = np.asarray(ib["decision_time_receiver_substrate"], dtype=np.float64)
            self_diff = float(max(abs(sa[0] - sb[0]), abs(sa[1] - sb[1])))
            swap_diff = float(max(abs(sa[2] - sb[4]), abs(sa[4] - sb[2]), abs(sa[3] - sb[5]), abs(sa[5] - sb[3])))
            max_self_diff = max(max_self_diff, self_diff)
            max_swap_diff = max(max_swap_diff, swap_diff)
            ok = (
                self_diff <= 1e-9 and swap_diff <= 1e-7
                and ia["source_targets_used"] == [[0, 0]]
                and ib["source_targets_used"] == [[2 * d, 0]]
                and ia["receiver_chunk"] == ib["receiver_chunk"] == [d, 0]
                and abs(ia["source_total_impulse"] - ib["source_total_impulse"]) <= 1e-15
                and ia["source_contribution_calls"] == ib["source_contribution_calls"]
                and ia["tick"] == ib["tick"]
                and ia["published_epoch_id"] == ib["published_epoch_id"]
            )
            compared += 1
            if ok:
                matched += 1
            out["mirror_checks"].append({
                "seed": s, "distance": d,
                "shared_targets": ia["source_targets_used"], "sham_targets": ib["source_targets_used"],
                "shared_tick": ia["tick"], "sham_tick": ib["tick"],
                "shared_impulse": ia["source_total_impulse"], "sham_impulse": ib["source_total_impulse"],
                "shared_substrate": sa.tolist(), "sham_substrate": sb.tolist(),
                "self_diff": self_diff, "swap_diff": swap_diff, "matched": ok,
            })
    out["mirror_summary"] = {
        "compared": compared, "matched": matched,
        "max_self_abs_diff": max_self_diff, "max_w_e_swap_abs_diff": max_swap_diff,
        "tolerance_self": 1e-9, "tolerance_swap": 1e-7,
    }
    # d0 co-located degenerate check.
    rs0 = bridge.reset_batch("E", "B_SHARED", present, {"distance": 0})
    rw0 = bridge.reset_batch("E", "E_WRONG_MATCHED", present, {"distance": 0})
    d0_equal = sum(1 for a, b in zip(rs0, rw0)
                   if a["obs"] == b["obs"]
                   and a["info"]["source_targets_used"] == b["info"]["source_targets_used"] == [[0, 0]])
    out["d0_degnerate_summary"] = {
        "event_present_seeds": len(present), "co_located_identical": d0_equal,
        "note": "d0 source and receiver both (0,0); distinct zero-distance sham impossible; co-located comparison is degenerate.",
    }
    # Distance signal summary for all event-present seeds and absent controls, B_SHARED.
    for d in range(4):
        ov = {"distance": d}
        rp = bridge.reset_batch("E", "B_SHARED", present, ov)
        ra = bridge.reset_batch("E", "B_SHARED", absent, ov)
        subs_p = np.asarray([r["info"]["decision_time_receiver_substrate"] for r in rp], dtype=np.float64)
        subs_a = np.asarray([r["info"]["decision_time_receiver_substrate"] for r in ra], dtype=np.float64)
        out["distance_signal_summary"][str(d)] = {
            "n_present": len(rp), "n_absent": len(ra),
            "present_self_activation_mean": float(subs_p[:, 0].mean()),
            "present_self_activation_max": float(subs_p[:, 0].max()),
            "present_self_activation_min": float(subs_p[:, 0].min()),
            "present_self_memory_mean": float(subs_p[:, 1].mean()),
            "present_w_activation_mean": float(subs_p[:, 2].mean()),
            "present_e_activation_mean": float(subs_p[:, 4].mean()),
            "absent_self_activation_max": float(subs_a[:, 0].max()) if len(subs_a) else 0.0,
            "mean_source_impulse": float(np.mean([r["info"]["source_total_impulse"] for r in rp])) if rp else 0.0,
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-base", type=int, default=1800000)
    ap.add_argument("--validation-base", type=int, default=1900000)
    ap.add_argument("--scenarios", type=int, default=64)
    args = ap.parse_args()
    out_dir = PHASE_ROOT / "geometry"
    out_dir.mkdir(parents=True, exist_ok=True)
    bridge = JavaBridge()
    started = time.time()
    try:
        results = {}
        for name, base in [("dev", args.dev_base), ("validation", args.validation_base)]:
            d = task_d_verify(bridge, base, args.scenarios)
            e = task_e_verify(bridge, base, args.scenarios)
            results[name] = {"task_d": d, "task_e": e}
            (out_dir / f"geometry_verification_{name}.json").write_text(
                json.dumps(results[name], indent=2) + "\n", encoding="utf-8")
            print(f"[{name}] Task D checks: {d['checks']}", flush=True)
            print(f"[{name}] Task E mirror: {e['mirror_summary']} d0={e['d0_degnerate_summary']}", flush=True)
            for dist, s in e["distance_signal_summary"].items():
                print(f"[{name}] E d{dist}: selfA={s['present_self_activation_mean']:.6g} "
                      f"selfM={s['present_self_memory_mean']:.6g} absentMax={s['absent_self_activation_max']:.6g}", flush=True)
        summary = {
            "generated_epoch": int(time.time()),
            "elapsed_seconds": round(time.time() - started, 3),
            "script_sha256": sha256_file(Path(__file__)),
            "files": {
                "dev": sha256_file(out_dir / "geometry_verification_dev.json"),
                "validation": sha256_file(out_dir / "geometry_verification_validation.json"),
            },
            "dev_mirror_matched": results["dev"]["task_e"]["mirror_summary"],
            "validation_mirror_matched": results["validation"]["task_e"]["mirror_summary"],
        }
        (out_dir / "geometry_verification_summary.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    finally:
        bridge.close()


if __name__ == "__main__":
    main()
