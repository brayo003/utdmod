"""
analyze_results.py
==================
Pre-registered analysis of Phase 13A fixed-policy results.

Unit of analysis: episode.  Backend comparisons are paired within
(environment, regeneration, policy, seed).  For a global comparison, each seed first
contributes the mean difference over the selected environment/regeneration/policy strata;
the 12 seed-level means are then the independent units for bootstrap and sign-flip tests.

Outputs:
  results/analysis_main.json
  results/analysis_main.csv
  results/analysis_primary.json
  results/analysis_by_stratum.json
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

import phase13a_common as P


def load(tag: str) -> List[dict]:
    path = os.path.join(P.RESULTS_DIR, f"episodes_{tag}.jsonl")
    rows = []
    with open(path) as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def index(rows: Sequence[dict]) -> Dict[Tuple, dict]:
    return {(r["backend"], r["environment"], r["regen"], r["policy"], r["seed"]): r
            for r in rows}


def _seed_means(rows_a: Sequence[dict], rows_b: Sequence[dict], metric: str,
                filters: dict) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return paired arrays (A values, B values, differences) at seed level.

    Each seed contributes the mean over all selected strata.
    """
    def subset(rows):
        out = defaultdict(list)
        for r in rows:
            if all(r[k] == v for k, v in filters.items() if v is not None):
                out[r["seed"]].append(float(r[metric]))
        return out
    sa, sb = subset(rows_a), subset(rows_b)
    seeds = sorted(set(sa) & set(sb))
    a = np.array([np.mean(sa[s]) for s in seeds], dtype=float)
    b = np.array([np.mean(sb[s]) for s in seeds], dtype=float)
    return a, b, a - b


def sign_flip_one_sided(d: np.ndarray) -> float:
    d = np.asarray(d, dtype=float)
    n = d.size
    obs = float(d.mean())
    if n == 0:
        return 1.0
    count = 0
    for mask in range(1 << n):
        signs = np.array([1.0 if (mask >> i) & 1 else -1.0 for i in range(n)])
        if float((d * signs).mean()) >= obs - 1e-15:
            count += 1
    return count / float(1 << n)


def sign_flip_two_sided(d: np.ndarray) -> float:
    d = np.asarray(d, dtype=float)
    obs = abs(float(d.mean()))
    n = d.size
    count = 0
    for mask in range(1 << n):
        signs = np.array([1.0 if (mask >> i) & 1 else -1.0 for i in range(n)])
        if abs(float((d * signs).mean())) >= obs - 1e-15:
            count += 1
    return count / float(1 << n)


def bootstrap_ci(d: np.ndarray, n_boot: int = P.BOOTSTRAP_RESAMPLES,
                 alpha: float = P.ALPHA, seed: int = 20261301) -> Tuple[float, float]:
    rng = np.random.RandomState(seed)
    n = d.size
    if n == 0:
        return (float("nan"), float("nan"))
    means = np.empty(n_boot)
    for i in range(n_boot):
        means[i] = d[rng.randint(0, n, n)].mean()
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def compare(rows: Sequence[dict], a_backend: str, b_backend: str,
            filters: dict, metrics: Sequence[str] = (P.PRIMARY_OUTCOME,)) -> dict:
    out = {"comparison": f"{a_backend} - {b_backend}", "filters": filters}
    for metric in metrics:
        a, b, d = _seed_means(rows, rows, metric, {**filters, "backend": None})
        # The helper above takes global rows; rebuild explicitly for the two backends.
        def subset(backend):
            vals = defaultdict(list)
            for r in rows:
                if r["backend"] != backend:
                    continue
                if all(r[k] == v for k, v in filters.items() if v is not None):
                    vals[r["seed"]].append(float(r[metric]))
            return vals
        sa, sb = subset(a_backend), subset(b_backend)
        seeds = sorted(set(sa) & set(sb))
        av = np.array([np.mean(sa[s]) for s in seeds], dtype=float)
        bv = np.array([np.mean(sb[s]) for s in seeds], dtype=float)
        diff = av - bv
        lo, hi = bootstrap_ci(diff)
        d_mean = float(diff.mean())
        sd = float(diff.std(ddof=1)) if diff.size > 1 else 0.0
        threshold = max(P.PRACTICAL_EFFECT_ABS, P.PRACTICAL_EFFECT_REL * abs(float(bv.mean())))
        out[metric] = {
            "n_seeds": int(diff.size),
            "seeds": [int(s) for s in seeds],
            "a_mean": float(av.mean()),
            "b_mean": float(bv.mean()),
            "paired_mean_diff": d_mean,
            "paired_median_diff": float(np.median(diff)),
            "paired_sd": sd,
            "paired_se": float(sd / np.sqrt(max(1, diff.size))),
            "relative_diff_vs_b": float(d_mean / bv.mean()) if bv.mean() != 0 else None,
            "ci95_low": lo,
            "ci95_high": hi,
            "sign_flip_p_one_sided": sign_flip_one_sided(diff),
            "sign_flip_p_two_sided": sign_flip_two_sided(diff),
            "practical_threshold": threshold,
            "practically_meaningful": bool(d_mean >= threshold and lo > 0.0),
            "per_seed_a": av.tolist(),
            "per_seed_b": bv.tolist(),
            "per_seed_diff": diff.tolist(),
        }
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="main")
    args = ap.parse_args(argv)
    rows = load(args.tag)
    result = {
        "tag": args.tag,
        "episode_count": len(rows),
        "primary_outcome": P.PRIMARY_OUTCOME,
        "practical_rule": P.PREREGISTRATION["practical_significance_rule"],
        "global_by_policy": [],
        "by_environment": [],
        "by_regen": [],
        "p2_by_environment": [],
        "p2_by_regen": [],
        "kill_tests": [],
    }

    # Global comparisons: mean over all environments/regenerations for each policy.
    for policy in P.POLICIES:
        for a, b in (("C", "D"), ("C", "A1"), ("C", "A2"), ("C", "B")):
            c = compare(rows, a, b, {"policy": policy})
            c["label"] = f"{a} vs {b} under {policy}, all environments/regenerations"
            c["family"] = f"global_{policy}"
            result["global_by_policy"].append(c)

    # Primary kill-test family: P4, global, plus C vs D/A1 and C vs D+P4.
    for a, b, policy, label in (
        ("C", "D", "P2_depletion_aware", "kill_1_C_vs_D_P2"),
        ("C", "A1", "P2_depletion_aware", "kill_2_C_vs_A1_P2"),
        ("C", "D", "P4_memory_revisitation",
         "kill_3_C_vs_timestamp_baseline_D_P4"),
    ):
        c = compare(rows, a, b, {"policy": policy})
        c["label"] = label
        c["family"] = "primary_kill_tests"
        c["policy"] = policy
        result["kill_tests"].append(c)

    # Environment and regeneration breakdowns for the decisive comparisons.
    for env in P.ENVIRONMENTS:
        for a, b in (("C", "D"), ("C", "A1"), ("C", "A2"), ("C", "B")):
            c = compare(rows, a, b, {"policy": "P4_memory_revisitation",
                                     "environment": env})
            c["label"] = f"{a} vs {b}, P4, {env}"
            result["by_environment"].append(c)
    for regen in P.REGEN_RATES:
        for a, b in (("C", "D"), ("C", "A1"), ("C", "A2"), ("C", "B")):
            c = compare(rows, a, b, {"policy": "P4_memory_revisitation",
                                     "regen": regen})
            c["label"] = f"{a} vs {b}, P4, {regen}"
            result["by_regen"].append(c)

    # P2 breakdowns for the first two kill tests (which use P2).
    for env in P.ENVIRONMENTS:
        for a, b in (("C", "D"), ("C", "A1")):
            c = compare(rows, a, b, {"policy": "P2_depletion_aware",
                                     "environment": env})
            c["label"] = f"{a} vs {b}, P2, {env}"
            result["p2_by_environment"].append(c)
    for regen in P.REGEN_RATES:
        for a, b in (("C", "D"), ("C", "A1")):
            c = compare(rows, a, b, {"policy": "P2_depletion_aware",
                                     "regen": regen})
            c["label"] = f"{a} vs {b}, P2, {regen}"
            result["p2_by_regen"].append(c)

    # Holm correction within the 3-test primary family.
    ps = [c[P.PRIMARY_OUTCOME]["sign_flip_p_one_sided"] for c in result["kill_tests"]]
    order = np.argsort(ps)
    m = len(ps)
    holm = [None] * m
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, float(ps[idx]) * (m - rank)))
        holm[idx] = running
    for c, p in zip(result["kill_tests"], holm):
        c[P.PRIMARY_OUTCOME]["holm_p_one_sided"] = p

    P.write_result(f"analysis_{args.tag}.json", result)

    # Flat CSV of primary outcomes.
    csv_path = os.path.join(P.RESULTS_DIR, f"analysis_{args.tag}.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["family", "label", "n_seeds", "a_mean", "b_mean", "paired_mean_diff",
                    "ci95_low", "ci95_high", "p_one_sided", "practical_threshold",
                    "practically_meaningful"])
        groups = (result["global_by_policy"] + result["kill_tests"]
                  + result["by_environment"] + result["by_regen"]
                  + result["p2_by_environment"] + result["p2_by_regen"])
        for c in groups:
            s = c[P.PRIMARY_OUTCOME]
            w.writerow([c.get("family", ""), c["label"], s["n_seeds"], s["a_mean"], s["b_mean"],
                        s["paired_mean_diff"], s["ci95_low"], s["ci95_high"],
                        s["sign_flip_p_one_sided"], s["practical_threshold"],
                        s["practically_meaningful"]])

    # Compact console summary.
    print("PRIMARY KILL TESTS (P4, paired by seed, mean over env/regen)")
    for c in result["kill_tests"]:
        s = c[P.PRIMARY_OUTCOME]
        print(f"  {c['label']}: diff={s['paired_mean_diff']:.3f} "
              f"CI=({s['ci95_low']:.3f},{s['ci95_high']:.3f}) "
              f"p={s['sign_flip_p_one_sided']:.4f} holm={s['holm_p_one_sided']:.4f} "
              f"thr={s['practical_threshold']:.3f} meaningful={s['practically_meaningful']}")
    print("GLOBAL BY POLICY")
    for c in result["global_by_policy"]:
        s = c[P.PRIMARY_OUTCOME]
        print(f"  {c['label']}: diff={s['paired_mean_diff']:.3f} "
              f"CI=({s['ci95_low']:.3f},{s['ci95_high']:.3f}) "
              f"p={s['sign_flip_p_one_sided']:.4f} meaningful={s['practically_meaningful']}")
    print("wrote", csv_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
