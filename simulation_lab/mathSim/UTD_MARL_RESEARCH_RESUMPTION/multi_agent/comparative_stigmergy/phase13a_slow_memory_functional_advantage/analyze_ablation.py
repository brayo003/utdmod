"""
analyze_ablation.py
===================
Compare intact substrate observations with zero/permuted/uniform substitutions on the
pre-registered ablation subset.  The substrate still evolves in every arm; only the
policy-visible trace is altered.

Outputs: results/ablation_analysis.json, results/ablation_analysis.csv
"""
from __future__ import annotations

import csv
import json
import os
from collections import defaultdict

import numpy as np

import phase13a_common as P


def load(tag):
    path = os.path.join(P.RESULTS_DIR, f"episodes_{tag}.jsonl")
    out = []
    with open(path) as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def paired(rows, tag, filters):
    vals = defaultdict(list)
    for r in rows:
        if r["ablation"] != tag:
            continue
        if all(r[k] == v for k, v in filters.items()):
            vals[r["seed"]].append(float(r[P.PRIMARY_OUTCOME]))
    return {s: float(np.mean(v)) for s, v in vals.items()}


def sign_flip_one_sided(d):
    d = np.asarray(d, float)
    if d.size == 0:
        return 1.0
    obs = float(d.mean())
    count = 0
    for mask in range(1 << d.size):
        signs = np.array([1.0 if (mask >> i) & 1 else -1.0 for i in range(d.size)])
        if float((d * signs).mean()) >= obs - 1e-15:
            count += 1
    return count / float(1 << d.size)


def boot(d, n=10000, seed=13):
    rng = np.random.RandomState(seed)
    if d.size == 0:
        return (float("nan"), float("nan"))
    means = np.array([d[rng.randint(0, d.size, d.size)].mean() for _ in range(n)])
    return tuple(float(x) for x in np.quantile(means, [0.025, 0.975]))


def main():
    rows = []
    for tag in ("intact", "zero", "permute", "uniform"):
        rows.extend(load(f"ablation_{tag}"))
    out = {"comparisons": []}
    for backend in ("A1", "A2", "B", "C"):
        for env in ("E2_patchy", "E3_dynamic"):
            for regen in ("R2_slow", "R4_rapid"):
                for policy in ("P2_depletion_aware", "P4_memory_revisitation"):
                    base = paired(rows, "intact", {"backend": backend, "environment": env,
                                                   "regen": regen, "policy": policy})
                    for ab in ("zero", "permute", "uniform"):
                        other = paired(rows, ab, {"backend": backend, "environment": env,
                                                  "regen": regen, "policy": policy})
                        seeds = sorted(set(base) & set(other))
                        d = np.array([base[s] - other[s] for s in seeds])
                        lo, hi = boot(d)
                        out["comparisons"].append({
                            "backend": backend, "environment": env, "regen": regen,
                            "policy": policy, "ablation": ab, "n_seeds": int(d.size),
                            "intact_mean": float(np.mean([base[s] for s in seeds])),
                            "ablated_mean": float(np.mean([other[s] for s in seeds])),
                            "paired_mean_diff": float(d.mean()) if d.size else None,
                            "ci95_low": lo, "ci95_high": hi,
                            "p_one_sided": sign_flip_one_sided(d),
                            "per_seed_diff": d.tolist(),
                        })
    P.write_result("ablation_analysis.json", out)
    path = os.path.join(P.RESULTS_DIR, "ablation_analysis.csv")
    keys = ["backend", "environment", "regen", "policy", "ablation", "n_seeds",
            "intact_mean", "ablated_mean", "paired_mean_diff", "ci95_low", "ci95_high",
            "p_one_sided"]
    with open(path, "w") as f:
        f.write(",".join(keys) + "\n")
        for c in out["comparisons"]:
            f.write(",".join("" if c.get(k) is None else str(c.get(k)) for k in keys) + "\n")
    print(json.dumps(out, indent=2)[:6000])
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
