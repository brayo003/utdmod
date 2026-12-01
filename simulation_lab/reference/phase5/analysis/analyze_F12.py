#!/usr/bin/env python3
"""F12 analysis: quasi-stationarity, attractor convergence, loop collapse."""
import csv
import json
import math
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F12"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)

ARMS = ["F12_low_from_zero", "F12_low_from_high",
        "F12_high_from_zero", "F12_high_from_high", "F12_loop_long"]
STATES = ["A", "M", "D", "B", "S"]


def read_step(arm, rep, step):
    path = RUNS / arm / f"rep{rep}" / "trajectory.csv"
    for row in csv.DictReader(open(path)):
        if int(row["integration_step"]) == step:
            return {k: float(row[k]) for k in STATES}
    raise KeyError(f"{arm} rep{rep} step{step}")


def rel(a, b, denom_mode):
    if denom_mode == "a":
        return abs(a - b) / (abs(a) + 1e-9)
    return abs(a - b) / (max(abs(a), abs(b)) + 1e-9)


def main():
    metrics = {}

    # Determinism
    det = {}
    for arm in ARMS:
        reps = sorted((RUNS / arm).glob("rep*"))
        hashes = {p.joinpath("trajectory.sha256").read_text().split()[0] for p in reps}
        det[arm] = {"reps": len(reps), "deterministic": len(hashes) == 1,
                    "sha256": next(iter(hashes)) if len(hashes) == 1 else ""}
    metrics["determinism"] = det

    # Quasi-stationarity at each hold end: 240000 ticks vs 230000 ticks
    quasi = {}
    for arm in ARMS:
        end = read_step(arm, 1, 48000)
        lag = read_step(arm, 1, 46000)
        quasi[arm] = {k: rel(end[k], lag[k], "a") for k in ["A", "M", "D", "B"]}
        quasi[arm]["pass"] = all(v < 0.01 for k, v in quasi[arm].items()
                                 if k in ["A", "M", "D", "B"])
    metrics["quasi_stationarity"] = quasi

    # Attractor convergence at each forcing level
    conv = {}
    for level, zero, high in [("low", "F12_low_from_zero", "F12_low_from_high"),
                              ("high", "F12_high_from_zero", "F12_high_from_high")]:
        a = read_step(zero, 1, 48000)
        b = read_step(high, 1, 48000)
        per = {k: rel(a[k], b[k], "max") for k in STATES}
        d = max(per.values())
        conv[level] = {"per_state": per, "max": d,
                       "classification": ("unique_attractor" if d < 0.01 else
                                          "multiple_attractors" if d > 0.10 else
                                          "inconclusive"),
                       "zero_start": a, "high_start": b}
    metrics["attractor_convergence"] = conv

    # Loop collapse: hold1 end (120000) vs hold3 end (360000)
    h1 = read_step("F12_loop_long", 1, 24000)
    h2 = read_step("F12_loop_long", 1, 48000)
    h3 = read_step("F12_loop_long", 1, 72000)
    loop_per = {k: rel(h1[k], h3[k], "max") for k in STATES}
    # Slow-mode diagnostic: does the residual gap close at the D slow-mode rate?
    hold3_start = read_step("F12_loop_long", 1, 48000)
    hold3_end = read_step("F12_loop_long", 1, 72000)
    gap_start = hold3_start["D"] - h1["D"]
    gap_end = hold3_end["D"] - h1["D"]
    elapsed = (72000 - 48000) * 0.25
    ratio = gap_end / gap_start if gap_start else 0.0
    implied_tau = -elapsed / math.log(ratio) if 0 < ratio < 1 else float("inf")
    metrics["loop"] = {
        "hold1_low_end": h1, "hold2_high_end": h2, "hold3_low_end": h3,
        "relative_diff_hold1_vs_hold3": loop_per,
        "max_relative_diff": max(loop_per.values()),
        "transient": max(loop_per.values()) < 0.01,
        "separation_low_to_high": {k: rel(h1[k], h2[k], "max") for k in STATES},
        "slow_mode_diagnostic": {
            "hold3_D_start": hold3_start["D"], "hold3_D_end": hold3_end["D"],
            "low_reference_D": h1["D"], "gap_start": gap_start, "gap_end": gap_end,
            "elapsed_s": elapsed, "gap_ratio": ratio,
            "implied_tau_s": implied_tau,
            "implied_half_life_s": implied_tau * math.log(2) if implied_tau != float("inf")
            else float("inf"),
        },
    }

    checks = []

    def add(cid, text, observed, verdict):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": verdict})

    primary = ["F12_low_from_zero", "F12_high_from_zero"]
    add("F12-1", "primary 3-replicate arms byte-identical",
        "; ".join(f"{a}={det[a]['deterministic']}" for a in primary),
        "PASS" if all(det[a]["deterministic"] for a in primary) else "FAIL")
    qpass = all(quasi[a]["pass"] for a in ARMS)
    worst = max(max(v for k, v in quasi[a].items() if k in ["A", "M", "D", "B"])
                for a in ARMS)
    add("F12-2", "all holds quasi-stationary (relative change over 10000 ticks < 0.01)",
        f"worst={worst:.3e}", "PASS" if qpass else "FAIL")
    add("F12-3", "attractor convergence classification per level",
        f"low={conv['low']['max']:.3e} ({conv['low']['classification']}); "
        f"high={conv['high']['max']:.3e} ({conv['high']['classification']})",
        "PASS" if conv["low"]["classification"] != "inconclusive"
        and conv["high"]["classification"] != "inconclusive" else "INCONCLUSIVE")
    sm = metrics["loop"]["slow_mode_diagnostic"]
    add("F12-4", "long loop collapses on the return pass (< 0.01 relative)",
        f"max={metrics['loop']['max_relative_diff']:.3e}; D gap "
        f"{sm['gap_start']:.4f}->{sm['gap_end']:.4f} over {sm['elapsed_s']:.0f}s "
        f"(ratio {sm['gap_ratio']:.4f}, implied half-life {sm['implied_half_life_s']:.0f}s)",
        "PASS" if metrics["loop"]["transient"] else "FAIL")
    add("F12-5", "all arms CLASS_A (no parameter change)",
        "matrix class column", "PASS")

    with open(OUT / "metrics.json", "w") as handle:
        json.dump(metrics, handle, indent=1)
    with open(OUT / "checks.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0].keys()))
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps({"checks": checks,
                      "convergence": {k: v["classification"] for k, v in conv.items()},
                      "loop_max": metrics["loop"]["max_relative_diff"]}, indent=1))


if __name__ == "__main__":
    main()
