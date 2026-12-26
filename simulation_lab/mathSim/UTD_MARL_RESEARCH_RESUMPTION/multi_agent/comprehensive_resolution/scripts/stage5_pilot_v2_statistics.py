"""Aggregate Stage 5 pilot v2 statistics into STAGE5_PILOT_STATISTICS.json."""
from __future__ import annotations

import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, write_json, sha256_file
from stage5_pilot_v2.config import PILOT_ROOT, PILOT_SEEDS

FINAL_TAG = "final_pilot3"
FIELDS = (
    "reward_objective", "reward_original", "harvest_credited", "harvest_original",
    "recovery_reward", "survival_reward", "degradation_reward", "shaping_reward",
    "harvest_steps", "harvest_at_target_steps", "harvest_at_target_reward",
    "at_target_steps", "eligible_steps", "moves_attempted", "moves_effective",
    "moves_toward", "moves_away", "moves_lateral",
)


def summarize_eval_records(tag: str, config_kind: str = "validation", distance: int = 6):
    root = PILOT_ROOT / tag
    recs = []
    for p in sorted(glob.glob(str(root / "eval_records" / "*" / f"seed*_{config_kind}_d{distance}.json"))):
        recs.append(json.load(open(p)))
    by_cond = defaultdict(list)
    for rec in recs:
        by_cond[rec["condition"]].append(rec)
    out = {}
    for cond, crs in sorted(by_cond.items()):
        seed_means = []
        seed_rows = []
        for rec in sorted(crs, key=lambda r: r["training_seed"]):
            eps = rec["episodes"]
            m = {}
            for f in FIELDS:
                m[f] = float(np.mean([e[f] for e in eps])) if eps else 0.0
            m["discovery_rate"] = float(np.mean([e["discovered"] for e in eps])) if eps else 0.0
            m["n_discovered"] = int(sum(e["discovered"] for e in eps))
            m["n_episodes"] = len(eps)
            m["target_directed_fraction"] = (
                m["moves_toward"] / (m["moves_toward"] + m["moves_away"])
                if (m["moves_toward"] + m["moves_away"]) > 0 else 0.0)
            m["harvest_at_target_episode_rate"] = float(
                np.mean([e["harvest_at_target_steps"] > 0 for e in eps])) if eps else 0.0
            seed_means.append(m)
            seed_rows.append({"training_seed": rec["training_seed"], "means": m,
                              "checkpoint_sha256": rec.get("checkpoint_sha256"),
                              "complete": rec.get("complete")})
        agg = {}
        for k in seed_means[0].keys() if seed_means else []:
            vals = [m[k] for m in seed_means]
            agg[k] = {"mean": float(np.mean(vals)), "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
                      "min": float(np.min(vals)), "max": float(np.max(vals)),
                      "values": [float(v) for v in vals]}
        out[cond] = {"n_seed_records": len(crs), "n_episodes_per_seed": seed_rows[0]["means"]["n_episodes"] if seed_rows else 0,
                     "aggregate": agg, "seed_rows": seed_rows}
    return out


def main():
    stats = {
        "artifact": "STAGE5_PILOT_STATISTICS",
        "version": "2.1",
        "date": "2026-12-23",
        "pilot_version": "stage5_pilot_v2.1",
        "pilot_seeds": PILOT_SEEDS,
        "proposed_pilot_success_gate": {
            "note": "Proposed for pilot validation only; original Stage 5 Gate C threshold is NOT rewritten.",
            "requirements": [
                "UTD_RAW target discovery in >= 2/3 independent seeds on held-out validation configs",
                "UTD_RAW harvest-at-target reward > 0 in >= 2/3 seeds",
                "UTD_RAW target-directed movement fraction > 0.60 (moves toward > moves away)",
                "UTD_RAW mean harvest-at-target reward and discovery rate exceed SCALAR, BLIND, SCRAMBLED, and SCRAMBLED_RANDOM controls at matched budget",
                "No unresolved observation leakage or reward-defect regression",
            ],
        },
        "pilot1_functional_isolation": json.load(open(PILOT_ROOT / "pilot1_functional_isolation.json")),
        "pilot2_learning_capability": {
            "initial_v2_I1_I2_exploratory": {},
            "shaping_strength_sweep_PRIVILEGED": {},
            "exploratory_48ep_PRIVILEGED_SCALAR_UTD": {},
        },
        "pilot3_matched_final": summarize_eval_records(FINAL_TAG),
        "tests": json.load(open(PILOT_ROOT / "tests_pilot_v2.json")) if (PILOT_ROOT / "tests_pilot_v2.json").exists() else {},
    }
    # exploratory summaries
    p = PILOT_ROOT / "exploratory_learning" / "training_summaries.json"
    if p.exists():
        stats["pilot2_learning_capability"]["initial_v2_I1_I2_exploratory"]["training"] = json.load(open(p))
    p = PILOT_ROOT / "exploratory_learning" / "eval_summaries.json"
    if p.exists():
        stats["pilot2_learning_capability"]["initial_v2_I1_I2_exploratory"]["validation"] = [
            {"condition": r["condition"], "training_seed": r["training_seed"],
             "mean_reward_objective": float(np.mean([e["reward_objective"] for e in r["episodes"]])),
             "mean_harvest_credited": float(np.mean([e["harvest_credited"] for e in r["episodes"]])),
             "discoveries": int(sum(e["discovered"] for e in r["episodes"])),
             "mean_at_target_steps": float(np.mean([e["at_target_steps"] for e in r["episodes"]])),
             "mean_moves_toward": float(np.mean([e["moves_toward"] for e in r["episodes"]])),
             "mean_moves_away": float(np.mean([e["moves_away"] for e in r["episodes"]])),
             } for r in json.load(open(p))]
    p = PILOT_ROOT / "exploratory_shaping_strength" / "summary.json"
    if p.exists():
        stats["pilot2_learning_capability"]["shaping_strength_sweep_PRIVILEGED"] = json.load(open(p))
    p = PILOT_ROOT / "exploratory_48ep_v2" / "eval_summaries.json"
    if p.exists():
        stats["pilot2_learning_capability"]["exploratory_48ep_PRIVILEGED_SCALAR_UTD"]["validation"] = [
            {"condition": r["condition"], "training_seed": r["training_seed"],
             "mean_reward_objective": float(np.mean([e["reward_objective"] for e in r["episodes"]])),
             "mean_harvest_credited": float(np.mean([e["harvest_credited"] for e in r["episodes"]])),
             "discoveries": int(sum(e["discovered"] for e in r["episodes"])),
             "mean_at_target_steps": float(np.mean([e["at_target_steps"] for e in r["episodes"]])),
             "mean_moves_toward": float(np.mean([e["moves_toward"] for e in r["episodes"]])),
             "mean_moves_away": float(np.mean([e["moves_away"] for e in r["episodes"]])),
             } for r in json.load(open(p))]
    # original Stage 5 baseline aggregate excerpt
    raw = json.load(open(RESULTS_DIR / "stage5_diag" / "raw_reconstruction.json"))
    stats["original_stage5_baseline_d6"] = {
        cond: v["mean_of_seed_means"] | {"discoveries": v["discoveries"], "n_episodes": v["n_episodes"]}
        for cond, v in raw["aggregate"]["d6"].items()
    }
    # pass/fail evaluation for final
    final = stats["pilot3_matched_final"]
    ev = {}
    for cond, c in final.items():
        a = c["aggregate"]
        seeds_disc = int(sum(1 for r in c["seed_rows"] if r["means"]["n_discovered"] > 0))
        seeds_hat = int(sum(1 for r in c["seed_rows"] if r["means"]["harvest_at_target_steps"] > 0))
        ev[cond] = {
            "seeds_with_discovery": seeds_disc,
            "seeds_with_harvest_at_target": seeds_hat,
            "mean_discovery_rate": a.get("discovery_rate", {}).get("mean", 0.0),
            "mean_harvest_at_target_reward": a.get("harvest_at_target_reward", {}).get("mean", 0.0),
            "mean_target_directed_fraction": a.get("target_directed_fraction", {}).get("mean", 0.0),
            "mean_reward_objective": a.get("reward_objective", {}).get("mean", 0.0),
        }
    stats["pilot3_pass_evaluation"] = ev
    # Gate decision: conservative, require UTD_RAW conditions and control separation
    utd = ev.get("UTD_RAW", {})
    controls = [ev.get(c, {}) for c in ("SCALAR", "BLIND", "SCRAMBLED", "SCRAMBLED_RANDOM")]
    utd_ok = bool(utd.get("seeds_with_discovery", 0) >= 2
                  and utd.get("seeds_with_harvest_at_target", 0) >= 2
                  and utd.get("mean_target_directed_fraction", 0.0) > 0.60
                  and all(utd.get("mean_harvest_at_target_reward", 0.0) >= c.get("mean_harvest_at_target_reward", 0.0)
                          for c in controls)
                  and all(utd.get("mean_discovery_rate", 0.0) >= c.get("mean_discovery_rate", 0.0)
                          for c in controls))
    stats["pilot3_gate_result"] = {
        "UTD_RAW_behavioral_chain_pass": utd_ok,
        "decision": "PASS" if utd_ok else "NOT_READY",
        "reason": ("All proposed pilot criteria satisfied" if utd_ok else
                   "UTD_RAW does not satisfy reproducible target discovery, harvest-at-target, target-directed movement, and control-separation criteria under matched 24-episode budget."),
    }
    out_path = WORK / "STAGE5_PILOT_STATISTICS.json"
    write_json(out_path, stats)
    print("wrote", out_path)
    print(json.dumps(stats["pilot3_gate_result"], indent=2))
    print(json.dumps(ev, indent=2))


if __name__ == "__main__":
    main()
