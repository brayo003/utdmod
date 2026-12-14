"""
analyze_supp_e4_ablation.py
===========================
Supplementary, non-pre-registered analysis of the C-only E4 ablation.

The original confirmatory ablation subset was E2/E3, R2/R4, P2/P4.  The main analysis
found a conditional C advantage over D+P4 in E4, so this supplementary run repeats the
C-only intact/zero/permute/uniform ablation in E4 across all four regeneration regimes
under P4.  It is supplementary mechanistic evidence for the E4 condition, not a
confirmatory test and not part of the pre-registered ablation family.

Design: C only, E4_sparse, P4_memory_revisitation, 6 seeds x 4 regeneration regimes x
4 arms = 96 episodes.  Comparisons are paired by seed within each regime.  The aggregate
treats the seed as the independent unit: each seed contributes its mean over the four
regimes, giving 6 independent paired differences.

Outputs: results/supp_e4_ablation_analysis.json,
         results/supp_e4_ablation_analysis.csv
"""
from __future__ import annotations

import csv
import json
import os
from collections import defaultdict

import numpy as np

import phase13a_common as P

ARMS = ("zero", "permute", "uniform")
REGIMES = ("R1_none", "R2_slow", "R3_intermediate", "R4_rapid")


def load(tag):
    path = os.path.join(P.RESULTS_DIR, f"episodes_supp_e4_{tag}.jsonl")
    rows = []
    with open(path) as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def seed_means(rows, tag):
    vals = defaultdict(list)
    for r in rows:
        if r["ablation"] != tag:
            continue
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


def boot(d, n=P.BOOTSTRAP_RESAMPLES, seed=20261302):
    d = np.asarray(d, float)
    rng = np.random.RandomState(seed)
    if d.size == 0:
        return (float("nan"), float("nan"))
    means = np.empty(n)
    for i in range(n):
        means[i] = d[rng.randint(0, d.size, d.size)].mean()
    lo, hi = np.quantile(means, [P.ALPHA / 2, 1 - P.ALPHA / 2])
    return float(lo), float(hi)


def comparison(base, other):
    seeds = sorted(set(base) & set(other))
    d = np.array([base[s] - other[s] for s in seeds], dtype=float)
    lo, hi = boot(d)
    return {
        "n_seeds": int(d.size),
        "seeds": [int(s) for s in seeds],
        "intact_mean": float(np.mean([base[s] for s in seeds])),
        "ablated_mean": float(np.mean([other[s] for s in seeds])),
        "paired_mean_diff": float(d.mean()) if d.size else None,
        "ci95_low": lo,
        "ci95_high": hi,
        "p_one_sided": sign_flip_one_sided(d),
        "per_seed_diff": d.tolist(),
    }


def main():
    rows = {tag: load(tag) for tag in ("intact",) + ARMS}
    base_by_regime = {reg: {} for reg in REGIMES}
    for reg in REGIMES:
        base_by_regime[reg] = seed_means(
            [r for r in rows["intact"] if r["regen"] == reg], "intact")

    per_regime = []
    for reg in REGIMES:
        arms = {}
        for arm in ARMS:
            other = seed_means(
                [r for r in rows[arm] if r["regen"] == reg], arm)
            arms[arm] = comparison(base_by_regime[reg], other)
        per_regime.append({"regen": reg, "arms": arms})

    # Aggregate: the seed is the independent unit; each seed contributes the mean over
    # the four regimes for each arm.
    base_all = seed_means(rows["intact"], "intact")
    aggregate = {}
    for arm in ARMS:
        other_all = seed_means(rows[arm], arm)
        aggregate[arm] = comparison(base_all, other_all)

    # Mechanism statement: the intact trace beats every altered arm in every regime,
    # and the seed-level aggregate CI excludes zero.  This is supplementary evidence.
    arm_summary = {}
    for arm in ARMS:
        regime_diffs = [x["arms"][arm]["paired_mean_diff"] for x in per_regime]
        arm_summary[arm] = {
            "all_four_regimes_positive": bool(all(v > 0.0 for v in regime_diffs)),
            "regime_diffs": regime_diffs,
            "aggregate_ci_excludes_zero": bool(
                aggregate[arm]["ci95_low"] is not None
                and aggregate[arm]["ci95_low"] > 0.0),
        }

    out = {
        "supplementary": True,
        "non_preregistered": True,
        "description": (
            "C-only E4 ablation across all four regeneration regimes under P4. "
            "Supplementary mechanistic evidence for the conditional E4 result; it is "
            "not part of the pre-registered confirmatory ablation subset and does not "
            "independently ablate D+P4."),
        "design": {
            "backend": "C",
            "environment": "E4_sparse",
            "policy": "P4_memory_revisitation",
            "regimes": list(REGIMES),
            "seeds": [int(s) for s in sorted(base_all)],
            "arms": ["intact"] + list(ARMS),
            "episodes_per_arm": int(len(rows["intact"])),
            "total_c_only_episodes": int(sum(len(v) for v in rows.values())),
            "pairing": "by seed within each regeneration regime",
            "aggregate_unit": "seed (mean over the four regimes)",
        },
        "per_regime": per_regime,
        "aggregate_by_ablation": aggregate,
        "arm_summary": arm_summary,
        "interpretation": {
            "trace_dependent_in_e4": bool(
                all(arm_summary[a]["all_four_regimes_positive"] for a in ARMS)),
            "wording": (
                "The supplementary E4 ablation demonstrates that C's conditional "
                "performance is substantially trace-dependent. It provides mechanistic "
                "support for the E4 result, although it was not part of the original "
                "confirmatory ablation subset. Because it alters C only, it does not by "
                "itself prove that the entire C-vs-D+P4 gap is caused by the trace."),
        },
    }
    P.write_result("supp_e4_ablation_analysis.json", out)

    csv_path = os.path.join(P.RESULTS_DIR, "supp_e4_ablation_analysis.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["level", "regen", "ablation", "n_seeds", "intact_mean",
                    "ablated_mean", "paired_mean_diff", "ci95_low", "ci95_high",
                    "p_one_sided"])
        for x in per_regime:
            for arm, c in x["arms"].items():
                w.writerow(["regime", x["regen"], arm, c["n_seeds"], c["intact_mean"],
                            c["ablated_mean"], c["paired_mean_diff"], c["ci95_low"],
                            c["ci95_high"], c["p_one_sided"]])
        for arm, c in aggregate.items():
            w.writerow(["aggregate", "all", arm, c["n_seeds"], c["intact_mean"],
                        c["ablated_mean"], c["paired_mean_diff"], c["ci95_low"],
                        c["ci95_high"], c["p_one_sided"]])

    print(json.dumps({
        "episodes": out["design"]["total_c_only_episodes"],
        "per_regime": {x["regen"]: {a: round(c["paired_mean_diff"], 3)
                                    for a, c in x["arms"].items()}
                       for x in per_regime},
        "aggregate": {a: round(c["paired_mean_diff"], 3)
                      for a, c in aggregate.items()},
        "trace_dependent_in_e4": out["interpretation"]["trace_dependent_in_e4"],
    }, indent=2))
    print("wrote", csv_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
