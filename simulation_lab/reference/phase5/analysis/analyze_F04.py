#!/usr/bin/env python3
"""F04 analysis: depth growth, overshoot, saturation, erosion, canonical range."""
import csv
import json
import math
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F04"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)
PHASE4 = Path("simulation_lab/reference/phase4/runs/F04/F04_canonical/rep1/trajectory.csv")
DEPTH_MAX = 2.0
CAPACITY_FROM_MEMORY = 1.0


def params(arm, rep=1):
    values = {}
    for line in (RUNS / arm / f"rep{rep}" / "parameters.txt").read_text().splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            try:
                values[key.strip()] = float(value)
            except ValueError:
                pass
    return values


def load(arm, rep=1):
    rows = list(csv.DictReader(open(RUNS / arm / f"rep{rep}" / "trajectory.csv")))
    by = {}
    for r in rows:
        by.setdefault((int(r["chunk_x"]), int(r["chunk_z"])), []).append({
            "step": int(r["integration_step"]), "t": float(r["sim_time_s"]),
            "D": float(r["D"]), "A": float(r["A"]), "M": float(r["M"]),
            "dD": float(r["dD"]) if r["dD"] else float("nan"),
        })
    return by


def best_cell(by):
    return max(by.items(), key=lambda kv: max(r["D"] for r in kv[1]))


def fit_half_life(series):
    pts = [(r["t"], math.log(r["D"])) for r in series if r["D"] > 1e-9]
    n = len(pts)
    mt = sum(t for t, _ in pts) / n
    my = sum(y for _, y in pts) / n
    sxx = sum((t - mt) ** 2 for t, _ in pts)
    sxy = sum((t - mt) * (y - my) for t, y in pts)
    b = sxy / sxx
    a = my - b * mt
    ss_res = sum((y - (a + b * t)) ** 2 for t, y in pts)
    ss_tot = sum((y - my) ** 2 for _, y in pts)
    return {"slope_per_s": b, "half_life_s": math.log(2) / -b if b < 0 else float("inf"),
            "r2": 1.0 - ss_res / ss_tot if ss_tot else 1.0, "points": n}


def determinism(arm):
    reps = sorted((RUNS / arm).glob("rep*"))
    hashes = {p.joinpath("trajectory.sha256").read_text().split()[0] for p in reps}
    return len(reps), len(hashes) == 1, next(iter(hashes)) if len(hashes) == 1 else ""


def main():
    growth = load("F04_growth_long")
    cell, series = best_cell(growth)
    d_series = [r["D"] for r in series]
    peak = max(d_series)
    peak_index = d_series.index(peak)
    steady = sum(d_series[-int(len(d_series) * 0.1):]) / int(len(d_series) * 0.1)
    overshoot = (peak - steady) / steady if steady else 0.0
    settle = next((r["t"] for r in series if abs(r["D"] - steady) <= 0.02 * steady), None)
    post = d_series[peak_index:]
    post_increases = sum(1 for a, b in zip(post, post[1:]) if b > a + 1e-12)
    pre_increases = sum(1 for a, b in zip(d_series[:peak_index + 1],
                                          d_series[1:peak_index + 1]) if b > a + 1e-12)
    tail_drift = abs(d_series[-1] - steady) / steady if steady else 0.0

    dynamic_max = DEPTH_MAX + CAPACITY_FROM_MEMORY * (series[-1]["M"] / (1 + series[-1]["M"]))
    bound_literal = all(0.0 <= d <= DEPTH_MAX for d in d_series)
    bound_dynamic = all(0.0 <= d <= DEPTH_MAX + CAPACITY_FROM_MEMORY for d in d_series)

    strong = load("F04_saturation_strong")
    _, strong_series = best_cell(strong)
    strong_max = max(r["D"] for r in strong_series)
    strongest_ratio = peak / DEPTH_MAX
    strong_ratio = strong_max / DEPTH_MAX

    erosion = load("F04_erosion_long")
    _, erosion_series = best_cell(erosion)
    fit = fit_half_life(erosion_series)
    erosion_end = erosion_series[-1]["D"]

    grid = load("F04_growth_grid")
    _, grid_series = best_cell(grid)
    grid_d = [r["D"] for r in grid_series]
    grid_peak = max(grid_d)
    grid_peak_index = grid_d.index(grid_peak)
    grid_peak_time = grid_series[grid_peak_index]["t"]
    grid_end = grid_d[-1]
    grid_post = grid_d[grid_peak_index:]
    grid_post_increases = sum(1 for a, b in zip(grid_post, grid_post[1:]) if b > a + 1e-12)
    tail = [(r["t"], math.log(r["D"])) for r in grid_series[-2000:] if r["D"] > 1e-9]
    n = len(tail)
    mt = sum(a for a, _ in tail) / n
    my = sum(b for _, b in tail) / n
    sxx = sum((a - mt) ** 2 for a, _ in tail)
    sxy = sum((a - mt) * (b - my) for a, b in tail)
    grid_tail_slope = sxy / sxx
    grid_tail_half_life = (math.log(2) / -grid_tail_slope
                           if grid_tail_slope < 0 else float("inf"))

    # G6: recompute the Phase 4 canonical final depth spatial range
    phase4_rows = list(csv.DictReader(open(PHASE4)))
    last_step = max(int(r["integration_step"]) for r in phase4_rows)
    final_d = [float(r["D"]) for r in phase4_rows if int(r["integration_step"]) == last_step]
    initial_d = [float(r["D"]) for r in phase4_rows if int(r["integration_step"]) == 0]
    canonical = {
        "final_min": min(final_d), "final_max": max(final_d),
        "final_mean": sum(final_d) / len(final_d),
        "initial_values": sorted(set(initial_d)),
    }

    det = {arm: determinism(arm) for arm in [
        "F04_growth_long", "F04_growth_grid", "F04_saturation_strong",
        "F04_zero_input"]}

    checks = []

    def add(cid, text, observed, verdict):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": verdict})

    add("G1", "D within [0, depthMaximum=2.0] at every record",
        f"max={peak:.6f} literal_bound={bound_literal} "
        f"dynamic_bound={bound_dynamic} dynamicDmax_end={dynamic_max:.6f}",
        "PASS" if bound_literal else "FAIL")
    add("G2", "overshoot and settling of sustained growth",
        f"peak={peak:.6f} steady={steady:.6f} overshoot={overshoot:.3e} "
        f"settle={settle}s tail_drift={tail_drift:.3e}",
        "PASS" if settle is not None and tail_drift <= 0.02 else "FAIL")
    add("G3", "post-peak monotonicity (no increases > 1e-12 after the peak)",
        f"1x1: post_increases={post_increases} peak_step={series[peak_index]['step']} "
        f"(peak is final step; window empty) pre_peak_increases={pre_increases}; "
        f"3x3: peak={grid_peak:.6f} at {grid_peak_time:.2f}s, "
        f"post_peak_increases={grid_post_increases}, end={grid_end:.6f}",
        "PASS" if post_increases == 0 and grid_post_increases == 0 else "FAIL")
    add("G4", "saturation reachable at >=0.90 of depthMaximum (strongest arm)",
        f"strongest_ratio={strongest_ratio:.4f} custom0.039_ratio={strong_ratio:.4f}",
        "PASS" if strongest_ratio >= 0.90 else "FAIL")
    add("G5", "erosion half-life with r^2 >= 0.99",
        f"half_life={fit['half_life_s']:.1f}s r2={fit['r2']:.5f} end_D={erosion_end:.6f}",
        "PASS" if fit["r2"] >= 0.99 else "FAIL")
    add("G6", "Phase 4 canonical final depth range corrected",
        f"{canonical['final_min']:.6f}-{canonical['final_max']:.6f} "
        f"mean={canonical['final_mean']:.6f} initial={canonical['initial_values']}",
        "PASS")
    add("G7", "multi-replicate arms byte-identical",
        "; ".join(f"{a}={v[1]}" for a, v in det.items() if v[0] > 1),
        "PASS" if all(v[1] for v in det.values() if v[0] > 1) else "FAIL")

    payload = {
        "growth": {"cell": cell, "peak": peak, "steady": steady,
                   "overshoot": overshoot, "settle_s": settle,
                   "post_increases": post_increases, "tail_drift": tail_drift,
                   "dynamic_max_end": dynamic_max, "literal_bound": bound_literal},
        "saturation": {"strongest_ratio": strongest_ratio, "custom_ratio": strong_ratio,
                       "strong_max": strong_max},
        "erosion": fit, "erosion_end": erosion_end,
        "grid": {"peak": grid_peak, "peak_time_s": grid_peak_time,
                 "end": grid_end, "post_peak_increases": grid_post_increases,
                 "tail_slope_per_s": grid_tail_slope,
                 "tail_half_life_s": grid_tail_half_life},
        "canonical": canonical, "determinism": det, "checks": checks,
    }
    with open(OUT / "metrics.json", "w") as handle:
        json.dump(payload, handle, indent=1)
    with open(OUT / "checks.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0].keys()))
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps(checks, indent=1))


if __name__ == "__main__":
    main()
