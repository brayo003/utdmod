"""
summarize_secondary.py
======================
Descriptive and paired summaries for the pre-registered secondary outcomes.

Outputs:
  results/secondary_summary.json
  results/secondary_summary.csv
"""
from __future__ import annotations

import csv
import json
import os
from collections import defaultdict

import numpy as np

import phase13a_common as P

METRICS = [
    "total_harvest", "total_reward", "premature_revisits_025",
    "premature_revisits_050", "premature_revisits_075",
    "premature_fraction_050", "revisitation_count",
    "revisitation_mean_interval", "time_at_depleted_fraction",
    "time_exploring_fraction", "yield_per_move", "yield_per_time",
    "coverage", "unique_harvested_cells", "discovery_rate_per_step",
    "resource_at_revisit_mean", "final_resource_total",
]


def load():
    rows = []
    path = os.path.join(P.RESULTS_DIR, "episodes_main.jsonl")
    with open(path) as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def group_summary(rows, group_keys):
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in group_keys)].append(r)
    out = []
    for k, rs in sorted(g.items()):
        rec = {key: val for key, val in zip(group_keys, k)}
        rec["n_episodes"] = len(rs)
        for m in METRICS:
            rec[m] = mean([r[m] for r in rs])
        out.append(rec)
    return out


def paired(rows, a, b, filters, metric):
    def subset(backend):
        vals = defaultdict(list)
        for r in rows:
            if r["backend"] == backend and all(r[k] == v for k, v in filters.items()):
                vals[r["seed"]].append(float(r[metric]))
        return vals
    sa, sb = subset(a), subset(b)
    seeds = sorted(set(sa) & set(sb))
    d = np.array([np.mean(sa[s]) - np.mean(sb[s]) for s in seeds])
    if not d.size:
        return None
    rng = np.random.RandomState(13013)
    boot = np.array([d[rng.randint(0, d.size, d.size)].mean() for _ in range(10000)])
    return {
        "n_seeds": int(d.size),
        "a_mean": float(np.mean([np.mean(sa[s]) for s in seeds])),
        "b_mean": float(np.mean([np.mean(sb[s]) for s in seeds])),
        "paired_mean_diff": float(d.mean()),
        "ci95_low": float(np.quantile(boot, 0.025)),
        "ci95_high": float(np.quantile(boot, 0.975)),
        "per_seed_diff": d.tolist(),
    }


def main():
    rows = load()
    out = {
        "by_backend_policy": group_summary(rows, ["backend", "policy"]),
        "p4_by_environment": group_summary(
            [r for r in rows if r["policy"] == "P4_memory_revisitation"],
            ["backend", "environment"]),
        "p4_by_regen": group_summary(
            [r for r in rows if r["policy"] == "P4_memory_revisitation"],
            ["backend", "regen"]),
        "paired_secondary": [],
    }
    for b in ("A1", "A2", "B", "D"):
        for m in METRICS:
            s = paired(rows, "C", b, {"policy": "P4_memory_revisitation"}, m)
            if s:
                out["paired_secondary"].append({"a": "C", "b": b,
                                                 "policy": "P4_memory_revisitation",
                                                 "metric": m, **s})
    P.write_result("secondary_summary.json", out)
    path = os.path.join(P.RESULTS_DIR, "secondary_summary.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["a", "b", "metric", "a_mean", "b_mean", "paired_mean_diff",
                    "ci95_low", "ci95_high"])
        for r in out["paired_secondary"]:
            w.writerow([r["a"], r["b"], r["metric"], r["a_mean"], r["b_mean"],
                        r["paired_mean_diff"], r["ci95_low"], r["ci95_high"]])
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
