"""Independent reconstruction of all 1,024 raw Stage 5 evaluation episodes."""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
from preflight.common import RESULTS_DIR, write_json  # noqa: E402
from stage5.env_wrapper import load_configs  # noqa: E402

OUT = RESULTS_DIR / "stage5_diag"
OUT.mkdir(parents=True, exist_ok=True)
CFG = load_configs()


def reconstruct():
    all_rows = []
    for distance in (6, 3):
        for p in sorted(glob.glob(str(RESULTS_DIR / f"stage5_eval_raw/*/seed*/d{distance}_*.npz"))):
            parts = p.split(os.sep)
            cond = parts[-3]; seed = parts[-2]
            cid = parts[-1].split("_")[1].split(".")[0]
            c = CFG[cid]
            target = np.array(c["target"], dtype=int)
            start = np.array(c[f"start_distance_{distance}"], dtype=int)
            d = np.load(p)
            pos = d["receiver_positions"].astype(int)
            acts = d["actions"].astype(int)
            prev = np.vstack([start[None, :], pos[:-1]])
            dprev = np.abs(prev - target).sum(1)
            dpost = np.abs(pos - target).sum(1)
            moved = (pos != prev).any(1)
            at_target = (pos == target).all(1)
            usable = d["target_usable"]
            h_act = acts == 0
            h_pos = pos[h_act]
            if len(h_pos):
                hdist = np.abs(h_pos - target).sum(1)
                h_min = int(hdist.min())
                h_at_target_steps = int((hdist == 0).sum())
            else:
                h_min = None; h_at_target_steps = 0
            row = {
                "distance": int(distance), "condition": cond, "seed": seed, "config": cid,
                "total": float(d["reward_total"].sum()),
                "harvest": float(d["reward_harvest"].sum()),
                "recovery": float(d["reward_recovery"].sum()),
                "survival": float(d["reward_survival"].sum()),
                "degradation": float(d["reward_degradation"].sum()),
                "harvest_steps": int(h_act.sum()),
                "harvest_at_target_steps": h_at_target_steps,
                "harvest_at_target_reward": float(d["reward_harvest"][h_act & at_target].sum()),
                "harvest_away_reward": float(d["reward_harvest"][h_act & ~at_target].sum()),
                "at_target_steps": int(at_target.sum()),
                "usable_at_target_steps": int((at_target & usable).sum()),
                "discovered": bool(np.any(at_target & usable)),
                "moves_attempted": int((acts >= 2).sum()),
                "moves_effective": int(moved.sum()),
                "moves_toward": int((moved & (dpost < dprev)).sum()),
                "moves_away": int((moved & (dpost > dprev)).sum()),
                "moves_lateral": int((moved & (dpost == dprev)).sum()),
                "harvest_min_distance_to_target": h_min,
                "action_counts": np.bincount(acts, minlength=6).tolist(),
            }
            all_rows.append(row)
    agg = {}
    for distance in (6, 3):
        by_cond = {}
        for cond in sorted({r["condition"] for r in all_rows if r["distance"] == distance}):
            rs = [r for r in all_rows if r["distance"] == distance and r["condition"] == cond]
            seeds = sorted({r["seed"] for r in rs})
            seed_means = {}
            for s in seeds:
                sr = [r for r in rs if r["seed"] == s]
                seed_means[s] = {
                    k: float(np.mean([r[k] for r in sr])) for k in
                    ("total", "harvest", "recovery", "survival", "degradation",
                     "harvest_steps", "harvest_at_target_steps", "harvest_at_target_reward",
                     "harvest_away_reward", "at_target_steps", "usable_at_target_steps",
                     "moves_attempted", "moves_effective", "moves_toward", "moves_away",
                     "moves_lateral")
                }
                seed_means[s]["discovery_rate"] = float(np.mean([r["discovered"] for r in sr]))
            by_cond[cond] = {
                "n_episodes": len(rs),
                "n_seeds": len(seeds),
                "discoveries": int(sum(r["discovered"] for r in rs)),
                "seed_means": seed_means,
                "mean_of_seed_means": {
                    k: float(np.mean([v[k] for v in seed_means.values()])) for k in
                    ("total", "harvest", "recovery", "survival", "degradation",
                     "harvest_steps", "harvest_at_target_steps", "harvest_at_target_reward",
                     "harvest_away_reward", "at_target_steps", "usable_at_target_steps",
                     "moves_attempted", "moves_effective", "moves_toward", "moves_away",
                     "moves_lateral", "discovery_rate")
                },
                "total_action_counts": np.sum([r["action_counts"] for r in rs], axis=0).tolist(),
                "harvest_min_distance_histogram": {
                    str(k): int(sum(1 for r in rs if r["harvest_min_distance_to_target"] == k))
                    for k in sorted({r["harvest_min_distance_to_target"] for r in rs if r["harvest_min_distance_to_target"] is not None})
                },
            }
        agg[f"d{distance}"] = by_cond
    return {"n_episodes": len(all_rows), "aggregate": agg, "episodes": all_rows}


if __name__ == "__main__":
    res = reconstruct()
    write_json(OUT / "raw_reconstruction.json", res)
    print("episodes", res["n_episodes"])
    for dist in ("d6", "d3"):
        print("---", dist)
        for cond, v in res["aggregate"][dist].items():
            m = v["mean_of_seed_means"]
            print(f"{cond}: total={m['total']:.3f} harvest={m['harvest']:.3f} rec={m['recovery']:.3f} "
                  f"disc={v['discoveries']}/{v['n_episodes']} at_t={m['at_target_steps']:.2f} "
                  f"moves_toward={m['moves_toward']:.1f} moves_away={m['moves_away']:.1f} "
                  f"hat_reward={m['harvest_at_target_reward']:.3f}")
