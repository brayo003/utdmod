#!/usr/bin/env python3
"""F05 analysis: local Moore regional coupling, boundary truncation, persistence."""
import csv
import json
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F05"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)
ARMS = ["F05_full_center", "F05_ring_center", "F05_ring_persisted",
        "F05_b_only", "F05_zero_control", "F05_single_cell"]
CENTER = (2, 2)


def load(arm, rep=1):
    rows = list(csv.DictReader(open(RUNS / arm / f"rep{rep}" / "trajectory.csv")))
    steps = {}
    for r in rows:
        steps.setdefault(int(r["integration_step"]), {})[
            (int(r["chunk_x"]), int(r["chunk_z"]))] = r
    return steps


def series(steps, cell, column):
    return [float(steps[s][cell][column]) for s in sorted(steps) if cell in steps[s]]


def max_target_diff(a, b):
    worst = 0.0
    where = None
    for s in sorted(set(a) & set(b)):
        for cell in set(a[s]) & set(b[s]):
            d = abs(float(a[s][cell]["regional_target"])
                    - float(b[s][cell]["regional_target"]))
            if d > worst:
                worst = d
                where = (s, cell)
    return worst, where


def main():
    data = {arm: load(arm) for arm in ARMS}
    full, ring, persisted = (data["F05_full_center"], data["F05_ring_center"],
                            data["F05_ring_persisted"])

    f1, f1_where = max_target_diff(data["F05_b_only"], data["F05_zero_control"])
    f5, f5_where = max_target_diff(full, persisted)
    f5_step0 = max(abs(float(full[0][c]["regional_target"])
                       - float(persisted[0][c]["regional_target"]))
                   for c in full[0])

    centre_b = series(full, CENTER, "B")
    cardinal = [(1, 2), (3, 2), (2, 1), (2, 3)]
    corner = [(1, 1), (1, 3), (3, 1), (3, 3)]
    card_b = {c: series(full, c, "B") for c in cardinal}
    corner_b = {c: series(full, c, "B") for c in corner}
    card_mean_end = sum(v[-1] for v in card_b.values()) / len(card_b)
    corner_mean_end = sum(v[-1] for v in corner_b.values()) / len(corner_b)

    def delta(arm, cell, column):
        s = series(data[arm], cell, column)
        return s[-1] - s[0]

    contrast = {
        "full_dRT": delta("F05_full_center", (1, 2), "regional_target"),
        "ring_dRT": delta("F05_ring_center", (1, 2), "regional_target"),
        "full_dB": delta("F05_full_center", (1, 2), "B"),
        "ring_dB": delta("F05_ring_center", (1, 2), "B"),
    }
    ratio_rt = abs(contrast["ring_dRT"]) / abs(contrast["full_dRT"])
    ratio_b = abs(contrast["ring_dB"]) / abs(contrast["full_dB"])
    f4_verdict = ("NOT_SUPPORTED" if ratio_rt > 1.01 and ratio_b > 1.01 else
                  "PASS" if ratio_rt < 0.99 and ratio_b < 0.99 else "INCONCLUSIVE")

    single = data["F05_single_cell"][0][CENTER]
    m, d, s = float(single["M"]), float(single["D"]), float(single["S"])
    base = 0.40 * m / (1 + m) + 0.40 * d / (1 + d) + 0.20 * max(0.0, 0.5 - s) * 2.0
    expected_single = 0.85 * base  # baselineAspectHistoryWeight = 0.15, aspect = 0
    f6 = abs(float(single["regional_target"]) - expected_single)

    det = {}
    for arm in ARMS:
        reps = sorted((RUNS / arm).glob("rep*"))
        hashes = {p.joinpath("trajectory.sha256").read_text().split()[0] for p in reps}
        det[arm] = {"reps": len(reps), "deterministic": len(hashes) == 1}

    checks = []

    def add(cid, text, observed, verdict):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": verdict})

    add("F1", "B alone does not move the regional target",
        f"max|d|={f1:.3e} at {f1_where}", "PASS" if f1 < 1e-12 else "FAIL")
    add("F2", "centre and cardinal neighbours rise in B",
        f"centre_end={centre_b[-1]:.6f} cardinal_mean_end={card_mean_end:.6f}",
        "PASS" if centre_b[-1] > 0 and all(v[-1] > 0 for v in card_b.values()) else "FAIL")
    add("F3", "induced response ordered corner < cardinal < centre",
        f"corner={corner_mean_end:.6f} cardinal={card_mean_end:.6f} "
        f"centre={centre_b[-1]:.6f}",
        "PASS" if corner_mean_end < card_mean_end < centre_b[-1] else "FAIL")
    add("F4", "truncated loaded neighbourhood weakens the induced response at (1,2)",
        f"dRT full={contrast['full_dRT']:.6e} ring={contrast['ring_dRT']:.6e} "
        f"ratio={ratio_rt:.4f}; dB full={contrast['full_dB']:.6e} "
        f"ring={contrast['ring_dB']:.6e} ratio={ratio_b:.4f}", f4_verdict)
    add("F5", "persisted-but-unloaded ring equals full grid in regional target (<1e-9)",
        f"max|d|={f5:.3e} at {f5_where}; step0 max|d|={f5_step0:.3e}",
        "PASS" if f5 < 1e-9 else "FAIL")
    add("F6", "single-cell target equals centre's own persistent contribution",
        f"|d|={f6:.3e}", "PASS" if f6 < 1e-12 else "FAIL")
    add("F7", "multi-replicate arms byte-identical",
        "; ".join(f"{a}={v['deterministic']}" for a, v in det.items() if v["reps"] > 1),
        "PASS" if all(v["deterministic"] for v in det.values() if v["reps"] > 1) else "FAIL")

    payload = {"checks": checks, "f1": f1, "f5": f5, "f5_step0": f5_step0,
               "contrast": contrast, "ratios": {"rt": ratio_rt, "b": ratio_b},
               "ordering": {"corner": corner_mean_end, "cardinal": card_mean_end,
                            "centre": centre_b[-1]},
               "single_cell": {"M": m, "D": d, "S": s, "expected": expected_single,
                               "observed": float(single["regional_target"])},
               "determinism": det}
    with open(OUT / "metrics.json", "w") as handle:
        json.dump(payload, handle, indent=1)
    with open(OUT / "checks.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0].keys()))
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps(checks, indent=1))


if __name__ == "__main__":
    main()
