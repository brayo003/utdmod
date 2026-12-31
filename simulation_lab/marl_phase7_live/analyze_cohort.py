#!/usr/bin/env python3
"""Analyze a completed 10-seed Phase 7 cohort CSV; refuses partial cohorts."""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "simulation_lab/marl_phase7_live/results"
SEEDS = set(range(4101, 4111))
CONDITIONS = {"B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
              "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT"}


def betacf(a, b, x):
    max_iter, eps, tiny = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny: d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny: c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny: d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny: c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            return h
    raise ArithmeticError("incomplete beta continued fraction did not converge")


def ibeta(x, a, b):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    factor = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                      + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1) / (a + b + 2):
        return factor * betacf(a, b, x) / a
    return 1.0 - factor * betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t, df):
    if not math.isfinite(t):
        return 0.0
    x = df / (df + t * t)
    return ibeta(x, df / 2.0, 0.5)


def summarize(values):
    n = len(values)
    mean = sum(values) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in values) / (n - 1)) if n > 1 else float("nan")
    se = sd / math.sqrt(n)
    t = mean / se if se else (math.copysign(float("inf"), mean) if mean else 0.0)
    return {"n": n, "mean": mean, "sd": sd, "ci95_low": mean - 2.262157 * se,
            "ci95_high": mean + 2.262157 * se, "paired_t": t,
            "two_sided_p": t_two_sided_p(t, n - 1),
            "paired_dz": mean / sd if sd else float("nan")}


def main():
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS / "phase7_fabric_cohort_seed_level.csv"
    if not input_path.is_file():
        raise SystemExit(f"cohort output missing: {input_path}; no results calculated")
    with input_path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 80:
        raise SystemExit(f"expected 80 records, found {len(rows)}; refusing partial analysis")
    failed = [row for row in rows if row.get("status", "complete") != "complete"]
    if failed:
        raise SystemExit(f"found {len(failed)} failed/non-complete trials; refusing causal analysis")
    seen = {(int(r["seed"]), r["condition"]) for r in rows}
    expected = {(seed, condition) for seed in SEEDS for condition in CONDITIONS}
    if seen != expected or len(seen) != 80:
        raise SystemExit("seed/condition coverage is incomplete or duplicated")
    by_seed = defaultdict(dict)
    for row in rows:
        by_seed[int(row["seed"])][row["condition"]] = row
    pairs = []
    joint = []
    for seed in sorted(SEEDS):
        b = by_seed[seed]["B_SHARED"]
        d = by_seed[seed]["D_RELAY_WRONG"]
        treatment, control = float(b["collective_reward"]), float(d["collective_reward"])
        success_diff = int(b["joint_success"].lower() == "true") - int(d["joint_success"].lower() == "true")
        pairs.append((seed, treatment, control, treatment - control, success_diff))
        joint.append(success_diff)
    stats = summarize([record[3] for record in pairs])
    stats["joint_success_difference"] = summarize(joint)
    out = input_path.with_name(input_path.stem.replace("seed_level", "causal_statistics") + ".txt")
    with out.open("w") as stream:
        stream.write("PRIMARY CONTRAST: B_SHARED - D_RELAY_WRONG\n")
        stream.write("Outcome: collective_reward; paired by frozen model seed.\n")
        for key, value in stats.items():
            stream.write(f"{key}: {value}\n")
        stream.write("\nseed,treatment,control,difference,joint_success_difference\n")
        for record in pairs:
            stream.write(",".join(map(str, record)) + "\n")
        stream.write("\n95% CI uses t(9)=2.262157. Two-sided p uses Student t CDF.\n")
    print(out)


if __name__ == "__main__":
    main()
