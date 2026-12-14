"""
run_attribution.py
==================
Mechanistic attribution for the Phase 13A fixed-policy stage.

Reads the mechanistic trajectory run and produces:
  results/attribution.json
  results/attribution.csv

Measurements:
  * UTD A/M/D/B/S evolution: mass, peak, mean, nonzero and (for M) spatial centroid,
    second-moment radius, and M at agent positions;
  * memory formation latency and persistence;
  * correlation between the policy-visible trace and the decision to revisit / a
    premature revisit;
  * equivalent trace summaries for A1/A2 (P) and B (T+);
  * ablation effect sizes are read from the separate ablation runs by `analyze_ablation.py`.
"""
from __future__ import annotations

import json
import os
from collections import defaultdict
from typing import Dict, List

import numpy as np

import phase13a_common as P


def load_npz(tag: str) -> List[dict]:
    path = os.path.join(P.TRAJ_DIR, f"{tag}.npz")
    z = np.load(path, allow_pickle=True)
    out = []
    for m, r in zip(z["meta"], z["rows"]):
        out.append({"meta": json.loads(str(m)), "rows": json.loads(str(r))})
    return out


def _first(rows, key, pred):
    for r in rows:
        if pred(r.get(key, 0.0)):
            return int(r["t"])
    return None


def _last(rows, key, pred):
    last = None
    for r in rows:
        if pred(r.get(key, 0.0)):
            last = int(r["t"])
    return last


def trace_key(backend: str) -> str:
    if backend == "C":
        return "utd_M_mass"
    return "trace_mass"


def summarize_episode(backend: str, rows: List[dict]) -> dict:
    key = trace_key(backend)
    mass = np.array([float(r.get(key, 0.0)) for r in rows], dtype=float)
    peak = float(mass.max()) if mass.size else 0.0
    peak_idx = int(np.argmax(mass)) if mass.size else 0
    first = _first(rows, key, lambda v: v > 1e-9)
    last = _last(rows, key, lambda v: v > 0.0)
    half = None
    if peak > 0:
        for r in rows[peak_idx:]:
            if float(r.get(key, 0.0)) <= 0.5 * peak:
                half = int(r["t"])
                break
    decisions = [a for r in rows for a in r.get("agents", [])]
    rev = [a for a in decisions if a["revisit"]]
    prem = [a for a in decisions if a["premature_050"]]
    trace_rev = np.array([a.get("target_trace", a["pre_trace"]) for a in rev], dtype=float)
    trace_non = np.array([a.get("target_trace", a["pre_trace"])
                          for a in decisions if not a["revisit"]], dtype=float)
    out = {
        "trace_mass_peak": peak,
        "trace_formation_latency": first,
        "trace_last_positive": last,
        "trace_half_peak_time": half,
        "trace_mass_t100": float(mass[99]) if mass.size > 99 else None,
        "trace_mass_t300": float(mass[299]) if mass.size > 299 else None,
        "trace_mass_t600": float(mass[-1]) if mass.size else None,
        "revisit_count": len(rev),
        "premature_count_050": len(prem),
        "trace_mean_at_revisit": float(trace_rev.mean()) if trace_rev.size else None,
        "trace_mean_at_nonrevisit": float(trace_non.mean()) if trace_non.size else None,
        "trace_decision_correlation": None,
    }
    if trace_rev.size and trace_non.size:
        # Point-biserial correlation between revisit indicator and trace at decision.
        x = np.array([a.get("target_trace", a["pre_trace"]) for a in decisions], dtype=float)
        y = np.array([1.0 if a["revisit"] else 0.0 for a in decisions], dtype=float)
        if x.std() > 0 and y.std() > 0:
            out["trace_decision_correlation"] = float(np.corrcoef(x, y)[0, 1])
    if backend == "C":
        for name in ("A", "M", "D", "B", "S"):
            out[f"utd_{name}_mass_peak"] = float(max(float(r.get(f"utd_{name}_mass", 0.0))
                                                     for r in rows))
            out[f"utd_{name}_mass_t300"] = float(rows[299].get(f"utd_{name}_mass", 0.0)) \
                if len(rows) > 299 else None
        radii = [float(r["utd_M_second_moment_radius"]) for r in rows
                 if "utd_M_second_moment_radius" in r]
        out["utd_M_radius_mean"] = float(np.mean(radii)) if radii else None
        out["utd_M_at_agents_mean"] = float(np.mean([
            np.mean(r["utd_M_at_agents"]) for r in rows if "utd_M_at_agents" in r]))
    return out


def main():
    traj = load_npz("mechanistic")
    grouped = defaultdict(list)
    for item in traj:
        m = item["meta"]
        grouped[(m["backend"], m["environment"], m["regen"], m["policy"])].append(
            summarize_episode(m["backend"], item["rows"]))
    out = {"episodes": len(traj), "groups": []}
    for k in sorted(grouped):
        vals = grouped[k]
        agg = {}
        for key in vals[0]:
            xs = [v[key] for v in vals if v[key] is not None]
            if not xs:
                agg[key] = None
            elif isinstance(xs[0], (int, float)):
                agg[key] = float(np.mean(xs))
            else:
                agg[key] = xs[0]
        out["groups"].append({"backend": k[0], "environment": k[1], "regen": k[2],
                              "policy": k[3], "n_episodes": len(vals), **agg})

    P.write_result("attribution.json", out)
    csv_path = os.path.join(P.RESULTS_DIR, "attribution.csv")
    keys = ["backend", "environment", "regen", "policy", "n_episodes",
            "trace_mass_peak", "trace_formation_latency", "trace_half_peak_time",
            "trace_mass_t300", "trace_mass_t600", "revisit_count",
            "premature_count_050", "trace_mean_at_revisit",
            "trace_mean_at_nonrevisit", "trace_decision_correlation"]
    with open(csv_path, "w") as f:
        f.write(",".join(keys) + "\n")
        for g in out["groups"]:
            f.write(",".join("" if g.get(k) is None else str(g.get(k)) for k in keys) + "\n")
    print(json.dumps(out, indent=2)[:6000])
    print("wrote", csv_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
