#!/usr/bin/env python3
"""F01 analysis: stability-gate reachability, build branch, ledger identity."""
import csv
import json
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F01"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)

ARMS = {
    "F01_gate_pristine": "reach/build/monotonicity",
    "F01_gate_preelevated": "reach/build internal control",
    "F01_gate_symmetric_grid": "spatial control (all cells driven)",
    "F01_center_only_grid": "spatial negative control (centre only)",
    "F01_gate_burst_blocked": "negative control (burst condition fails)",
    "F01_zero_input": "negative control (no driving input)",
}


def read(run):
    return list(csv.DictReader(open(run / "trajectory.csv")))


def cells(rows):
    by = {}
    for r in rows:
        by.setdefault((int(r["chunk_x"]), int(r["chunk_z"])), []).append(r)
    return by


def timer_series(series):
    return [float(r["stability_timer_s"]) for r in series]


def qualifying_interval(series):
    """Contiguous steps from first accumulating timer to first >= 120 s."""
    start = None
    for i, r in enumerate(series):
        t = float(r["stability_timer_s"])
        if t > 0 and start is None:
            start = i
        if t >= 120.0:
            return (start, i) if start is not None else (None, None)
    return (start, None)


def analyze_arm(arm):
    reps = sorted((RUNS / arm).glob("rep*"))
    row = {"arm": arm, "reps": len(reps), "purpose": ARMS[arm]}
    hashes = {p.joinpath("trajectory.sha256").read_text().split()[0] for p in reps}
    row["deterministic"] = len(hashes) == 1
    row["trajectory_sha256"] = hashes.pop() if len(hashes) == 1 else ""

    primary = read(reps[0])
    per_cell = cells(primary)
    best = None
    for cell, series in sorted(per_cell.items()):
        maxt = max(float(r["stability_timer_s"]) for r in series)
        if best is None or maxt > best[1]:
            best = (cell, maxt, series)
    cell, maxt, series = best
    row["cell"] = f"{cell[0]},{cell[1]}"
    row["max_stability_timer_s"] = maxt
    row["max_stability_gate"] = max(float(r["stability_gate"]) for r in series)
    row["max_burst_ewma"] = max(float(r["burst_ewma"]) for r in series)
    row["final_S"] = float(series[-1]["S"])
    row["final_A"] = float(series[-1]["A"])
    row["final_M"] = float(series[-1]["M"])
    row["final_D"] = float(series[-1]["D"])
    row["min_A"] = min(float(r["A"]) for r in series)
    row["max_A"] = max(float(r["A"]) for r in series)
    row["min_M"] = min(float(r["M"]) for r in series)
    row["min_D"] = min(float(r["D"]) for r in series)

    # ledger identity and losses over all records
    max_ledger = 0.0
    for r in primary:
        if r["dS"] == "":
            continue
        d = abs(float(r["dS"]) - (float(r["s_build"]) + float(r["s_recenter"])
                                  - float(r["s_impulse_loss"]) - float(r["s_burst_loss"])))
        max_ledger = max(max_ledger, d)
    row["max_ledger_error"] = max_ledger
    deriv = [r for r in primary if r["dS"] != ""]
    row["max_impulse_loss"] = max(float(r["s_impulse_loss"]) for r in deriv)
    row["max_burst_loss"] = max(float(r["s_burst_loss"]) for r in deriv)
    row["max_s_build"] = max(float(r["s_build"]) for r in deriv)
    row["sum_s_build"] = sum(float(r["s_build"]) for r in deriv)

    start, hit = qualifying_interval(series)
    row["qualify_start_step"] = "" if start is None else start
    row["qualify_hit_step"] = "" if hit is None else hit
    row["reached_gate"] = hit is not None
    if hit is not None:
        interval = series[start:hit + 1]
        viol = {
            "A": sum(1 for r in interval if not (0.08 <= float(r["A"]) <= 1.0)),
            "M": sum(1 for r in interval if float(r["M"]) < 0.03),
            "D": sum(1 for r in interval if float(r["D"]) < 0.05),
            "burst": sum(1 for r in interval if float(r["burst_ewma"]) >= 0.04),
        }
        row["interval_steps"] = len(interval)
        row.update({f"viol_{k}": v for k, v in viol.items()})
        row["interval_clean"] = all(v == 0 for v in viol.values())
        # monotonicity from first qualifying step to final
        tail = [float(r["S"]) for r in series[start:]]
        row["post_qual_S_decreases"] = sum(1 for a, b in zip(tail, tail[1:]) if b < a - 1e-15)
        row["post_qual_S_first"] = tail[0]
        row["post_qual_S_last"] = tail[-1]
        row["post_qual_s_build_sum"] = sum(float(r["s_build"]) for r in series[start:])
    else:
        row["interval_steps"] = ""
        row["interval_clean"] = ""
        row["post_qual_S_decreases"] = ""
        row["post_qual_S_first"] = ""
        row["post_qual_S_last"] = ""
        row["post_qual_s_build_sum"] = ""
    return row


def main():
    rows = [analyze_arm(arm) for arm in ARMS]
    fields = list(rows[0].keys())
    with open(OUT / "metrics.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    by = {r["arm"]: r for r in rows}
    checks = []

    def add(cid, text, observed, passed):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": "PASS" if passed else "FAIL"})

    p = by["F01_gate_pristine"]
    add("F01-1", "pristine reaches timer>=120 and non-zero gate",
        f"timer={p['max_stability_timer_s']} gate={p['max_stability_gate']}",
        p["reached_gate"] and p["max_stability_gate"] > 0)
    add("F01-2", "qualifying interval satisfies all four gate conditions every step",
        f"steps={p['interval_steps']} violations A/M/D/burst="
        f"{p.get('viol_A')}/{p.get('viol_M')}/{p.get('viol_D')}/{p.get('viol_burst')}",
        bool(p["interval_clean"]))
    add("F01-3", "post-qualification build>0, final S>0.5, no impulse/burst loss",
        f"sum_build={p['post_qual_s_build_sum']} finalS={p['final_S']} "
        f"maxLoss={p['max_impulse_loss']}/{p['max_burst_loss']}",
        (p["post_qual_s_build_sum"] > 0 and p["final_S"] > 0.5
         and p["max_impulse_loss"] == 0 and p["max_burst_loss"] == 0))
    add("F01-4", "S non-decreasing (tolerance 1e-15) after qualification",
        f"decreases={p['post_qual_S_decreases']}", p["post_qual_S_decreases"] == 0)
    add("F01-5", "S ledger identity max error <= 1e-12",
        f"{p['max_ledger_error']:.3e}", p["max_ledger_error"] <= 1e-12)
    b = by["F01_gate_burst_blocked"]
    add("F01-6a", "burst-blocked control never reaches 120 s",
        f"maxTimer={b['max_stability_timer_s']} maxBurst={b['max_burst_ewma']}",
        not b["reached_gate"])
    z = by["F01_zero_input"]
    add("F01-6b", "zero-input control never reaches 120 s",
        f"maxTimer={z['max_stability_timer_s']}", not z["reached_gate"])
    c = by["F01_center_only_grid"]
    add("F01-7", "centre-only 3x3 does not reach the gate (spatial limitation)",
        f"maxTimer={c['max_stability_timer_s']} maxBurst={c['max_burst_ewma']}",
        not c["reached_gate"])
    add("F01-8", "multi-replicate arms byte-identical",
        "; ".join(f"{a}={by[a]['deterministic']}" for a in ARMS if by[a]["reps"] > 1),
        all(by[a]["deterministic"] for a in ARMS if by[a]["reps"] > 1))
    s = by["F01_gate_symmetric_grid"]
    add("F01-S1", "symmetric all-cell 3x3 drive also reaches the gate",
        f"maxTimer={s['max_stability_timer_s']} gate={s['max_stability_gate']}",
        s["reached_gate"])

    with open(OUT / "checks.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0].keys()))
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps({"metrics": rows, "checks": checks}, indent=1))


if __name__ == "__main__":
    main()
