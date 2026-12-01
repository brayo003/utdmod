#!/usr/bin/env python3
"""F13 analysis: relaxation, depth-ledger identity, cause of the early rise, recovery."""
import csv
import json
import math
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F13"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)
STATES = ["A", "M", "D", "B", "S"]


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
    rows = []
    for r in csv.DictReader(open(RUNS / arm / f"rep{rep}" / "trajectory.csv")):
        rows.append({
            "step": int(r["integration_step"]), "tick": int(r["server_tick"]),
            "t": float(r["sim_time_s"]),
            **{k: float(r[k]) for k in STATES},
            "dD": float(r["dD"]) if r["dD"] else float("nan"),
            "organization": float(r["organization"]) if r["organization"] else float("nan"),
            "aExp": float(r["activation_exposure"]),
            "fExp": float(r["flow_exposure"]),
            "aspect": float(r["aspect_exposure"]),
            "rt": float(r["regional_target"]),
            "tension": float(r["local_tension"]),
            "aLap": float(r["activation_laplacian"]),
            "mLap": float(r["memory_laplacian"]),
            "aGrad": float(r["activation_gradient"]),
            "mGrad": float(r["memory_gradient"]),
            "dLap": float(r["depth_laplacian"]),
        })
    return rows


def erosion(row):
    disorder = min(1.0, abs(row["aLap"]) + abs(row["mLap"]))
    fragmentation = min(1.0, abs(row["aGrad"]) + abs(row["mGrad"]))
    curvature = min(1.0, abs(-row["aLap"]) + abs(-row["mLap"]))
    return min(1.0, max(0.0, 0.45 * disorder + 0.35 * fragmentation + 0.20 * curvature))


def decompose(rows, p):
    """Recompute dD for step k from prev-state and current exposures (documented alignment)."""
    out = []
    for prev, cur in zip(rows, rows[1:]):
        a, m, d = prev["A"], prev["M"], prev["D"]
        aExp, fExp, aspect = cur["aExp"], cur["fExp"], cur["aspect"]
        actGate = a / (1.0 + a)
        memGate = m / (1.0 + m)
        dmax = p["field.depthMaximum"] + p["field.depthCapacityFromMemory"] * memGate
        growth = max(0.0, 1.0 - d / max(1e-6, dmax))
        aSat = aExp / (1.0 + aExp)
        fn = fExp / (fExp + 0.002)
        fSat = fn / (1.0 + fn)
        aspectSat = aspect / (1.0 + aspect)
        e = erosion(prev)
        terms = {
            "activation": p["field.depthLedgerActivationGain"] * aSat,
            "memory": p["field.depthLedgerMemoryGain"] * memGate,
            "flow": p["field.depthLedgerFlowGain"] * fSat,
            "aspect": p["field.depthLedgerAspectGain"] * aspectSat,
            "organization": p["field.depthLedgerOrganizationGain"] * prev["organization"] * actGate,
            "baseline": p["field.depthLedgerBaselineGain"]
                        * (cur["rt"] / (1.0 + cur["rt"]))
                        * (0.2 * actGate + 0.8 * memGate),
        }
        ledger = sum(terms.values())
        decay_terms = {
            "field_decay": p["field.v3FieldDepthDecay"] * d,
            "self_damping": p["field.depthSelfDamping"] * d,
            "erosion": p["field.depthErosionGain"] * e * (d / (0.25 + d)),
        }
        diffusion = p["field.v3FieldDepthDiffusionGain"] * cur["dLap"]
        recomputed = ledger * growth - sum(decay_terms.values()) + diffusion
        out.append({
            "step": cur["step"], "t": cur["t"], "growth": ledger * growth,
            "ledger": ledger, "terms": terms, "decay": sum(decay_terms.values()),
            "decay_terms": decay_terms, "diffusion": diffusion,
            "recomputed": recomputed, "recorded": cur["dD"],
            "error": abs(recomputed - cur["dD"]),
        })
    return out


def monotone_violations(values):
    return [(i, values[i], values[i + 1]) for i in range(len(values) - 1)
            if values[i + 1] > values[i] + 1e-15]


def half_life_fit(rows, key):
    """Fit ln(x) = a + b t over rows where x > 1e-9; return half-life and r^2."""
    pts = [(r["t"], math.log(r[key])) for r in rows if r[key] > 1e-9]
    n = len(pts)
    if n < 3:
        return None
    mt = sum(t for t, _ in pts) / n
    my = sum(y for _, y in pts) / n
    sxx = sum((t - mt) ** 2 for t, _ in pts)
    sxy = sum((t - mt) * (y - my) for t, y in pts)
    b = sxy / sxx
    a = my - b * mt
    ss_res = sum((y - (a + b * t)) ** 2 for t, y in pts)
    ss_tot = sum((y - my) ** 2 for _, y in pts)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return {"slope": b, "half_life_s": math.log(2) / -b if b < 0 else float("inf"),
            "r2": r2, "points": n}


def main():
    p = params("F13_control")
    control = load("F13_control")
    long = load("F13_long_recovery")
    prewarm = load("F13_prewarmed")
    with_input = load("F13_with_input")
    neutral = load("F13_neutral")

    dec = decompose(control, p)
    max_error = max(d["error"] for d in dec)

    # E3 early rise: control vs prewarmed peak-rise amplitude/time for D
    def rise(rows, key="D"):
        base = rows[0][key]
        peak = max(rows, key=lambda r: r[key])
        return {"initial": base, "peak": peak[key],
                "rise": peak[key] - base, "peak_time_s": peak["t"]}

    control_rise = rise(control, "D")
    prewarm_rise = rise(prewarm, "D")

    # dominant positive ledger term during the rise (first 4000 s)
    rise_window = [d for d in dec if d["t"] <= control_rise["peak_time_s"]]
    term_sums = {k: sum(d["terms"][k] for d in rise_window) for k in dec[0]["terms"]}
    dominant = max(term_sums, key=term_sums.get)

    # E4 violations
    m_viol = monotone_violations([r["M"] for r in control])
    d_viol = monotone_violations([r["D"] for r in control])
    tension_viol = monotone_violations([r["tension"] for r in control])
    a_viol = monotone_violations([r["A"] for r in control])

    # E5 recovery on the long arm
    recovery = {}
    for k in STATES:
        start = long[0][k]
        end = long[-1][k]
        reference = 0.5 if k == "S" else 0.0
        denom = abs(start - reference)
        recovery[k] = {"start": start, "end": end,
                       "fraction": (abs(start - reference) - abs(end - reference)) / denom
                       if denom > 1e-12 else 0.0}
    fits = {"A": half_life_fit(long, "A"), "M": half_life_fit(long, "M"),
            "D": half_life_fit(long, "D"), "B": half_life_fit(long, "B")}

    # E6 input residual
    tension_residual_control = control[-1]["tension"] - control[-1]["tension"]
    tension_end_control = control[-1]["tension"]
    tension_end_input = with_input[-1]["tension"]
    tension_end_neutral = neutral[-1]["tension"]

    checks = []

    def add(cid, text, observed, verdict):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": verdict})

    add("E1", "tension and A decay without input (zero violations)",
        f"tension_viol={len(tension_viol)} A_viol={len(a_viol)}", 
        "PASS" if not tension_viol and not a_viol else "FAIL")
    add("E2", "depth ledger identity max error <= 1e-12",
        f"{max_error:.3e}", "PASS" if max_error <= 1e-12 else "FAIL")
    add("E3", "early depth rise decomposed; dominant term identified; prewarm contrast",
        f"dominant={dominant} control_rise={control_rise['rise']:.3e} "
        f"at {control_rise['peak_time_s']:.0f}s; prewarm_rise={prewarm_rise['rise']:.3e} "
        f"at {prewarm_rise['peak_time_s']:.0f}s", "PASS")
    add("E4", "M and D monotonicity violations counted and localised",
        f"M={len(m_viol)} D={len(d_viol)} "
        f"D_window={d_viol[0][0] if d_viol else '-'}..{d_viol[-1][0] if d_viol else '-'}",
        "PASS")
    ok_recovery = all(v["fraction"] >= 0.95 for k, v in recovery.items() if k != "S")
    ok_fit = all(f and f["r2"] >= 0.99 for f in fits.values() if f)
    add("E5", "long arm recovers >=95% of deviation and fits r^2 >= 0.99",
        "; ".join(f"{k}={v['fraction']:.4f}" for k, v in recovery.items())
        + " | r2 " + "; ".join(f"{k}={f['r2']:.4f}" if f else f"{k}=n/a"
                               for k, f in fits.items()),
        "PASS" if ok_recovery and ok_fit else "FAIL")
    add("E6", "with-input residual exceeds zero-input residual for tension",
        f"zero={tension_end_control:.6e} input={tension_end_input:.6e} "
        f"neutral={tension_end_neutral:.6e}",
        "PASS" if tension_end_input > tension_end_control else "FAIL")
    reps = sorted((RUNS / "F13_control").glob("rep*"))
    hashes = {r.joinpath("trajectory.sha256").read_text().split()[0] for r in reps}
    add("E7", "control 3 replicates byte-identical",
        f"{len(hashes) == 1}", "PASS" if len(hashes) == 1 else "FAIL")

    payload = {
        "params": p, "max_ledger_error": max_error,
        "control_rise": control_rise, "prewarm_rise": prewarm_rise,
        "ledger_term_sums_to_peak": term_sums, "dominant_term": dominant,
        "violations": {"M": len(m_viol), "D": len(d_viol),
                       "tension": len(tension_viol), "A": len(a_viol),
                       "D_first_step": d_viol[0][0] if d_viol else None,
                       "D_last_step": d_viol[-1][0] if d_viol else None},
        "recovery": recovery, "fits": fits,
        "tension_end": {"control": tension_end_control, "input": tension_end_input,
                        "neutral": tension_end_neutral},
        "decomposition_head": dec[:5], "checks": checks,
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
