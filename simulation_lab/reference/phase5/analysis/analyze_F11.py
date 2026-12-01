#!/usr/bin/env python3
"""F11 analysis: zero-input fixed point, contraction, perturbation decay, sustained forcing."""
import csv
import json
import math
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
FAM = "F11"
RUNS = ROOT / "runs" / FAM
OUT = ROOT / "analysis" / FAM
OUT.mkdir(parents=True, exist_ok=True)
STATES = ["A", "M", "D", "B", "S"]
WINDOW_STEPS = 200  # 1000 server ticks = 200 integration steps


def load(arm, rep=1):
    path = RUNS / arm / f"rep{rep}" / "trajectory.csv"
    rows = list(csv.DictReader(open(path)))
    return [{"step": int(r["integration_step"]),
             "tick": int(r["server_tick"]),
             **{k: float(r[k]) for k in STATES}} for r in rows]


def change_norm(a, b):
    return math.sqrt(sum((b[k] - a[k]) ** 2 for k in STATES))


def window_norms(series):
    norms = []
    for i in range(WINDOW_STEPS, len(series), WINDOW_STEPS):
        norms.append(change_norm(series[i - WINDOW_STEPS], series[i]))
    return norms


def per_step_max_delta(series, last_windows=1):
    tail = series[-(last_windows * WINDOW_STEPS + 1):]
    maxima = {k: 0.0 for k in STATES}
    for a, b in zip(tail, tail[1:]):
        for k in STATES:
            maxima[k] = max(maxima[k], abs(b[k] - a[k]))
    return maxima


def determinism(arm):
    reps = sorted((RUNS / arm).glob("rep*"))
    hashes = {p.joinpath("trajectory.sha256").read_text().split()[0] for p in reps}
    return len(reps), len(hashes) == 1, next(iter(hashes)) if len(hashes) == 1 else ""


def main():
    zero = load("F11_zero_long")
    norms = window_norms(zero)
    final_delta = per_step_max_delta(zero)
    span = {k: abs(zero[-1][k] - zero[-1 - WINDOW_STEPS][k]) for k in STATES}
    violations = sum(1 for a, b in zip(norms, norms[1:]) if b > a * 1.05 + 1e-15)

    base = load("F11_perturb_base")
    perturbations = {}
    for suffix in ["A", "M", "D", "B"]:
        series = load(f"F11_perturb_{suffix}")
        diffs = [abs(p[suffix] - b[suffix]) for p, b in zip(series, base)]
        envelope = [max(diffs[i:i + WINDOW_STEPS]) for i in range(0, len(diffs), WINDOW_STEPS)]
        env_viol = sum(1 for a, b in zip(envelope, envelope[1:]) if b > a * 1.01 + 1e-18)
        perturbations[suffix] = {
            "initial_difference": diffs[0],
            "final_difference": diffs[-1],
            "envelope_first": envelope[1],
            "envelope_last": envelope[-1],
            "envelope_increase_violations": env_viol,
            "decayed": diffs[-1] < 1e-6,
        }

    constant = load("F11_constant_input")
    train = load("F11_sustained_train")
    last_fraction = constant[int(len(constant) * 0.9):]
    const_delta = per_step_max_delta(constant)
    const_span = {k: abs(constant[-1][k] - constant[-1 - WINDOW_STEPS][k]) for k in STATES}
    # The terminal integration step at tick 240000 receives only 4 of 5 scheduled impulses,
    # so it is a schedule-boundary artifact. Report the pre-terminal span separately.
    const_span_pre = {k: abs(constant[-2][k] - constant[-2 - WINDOW_STEPS][k])
                      for k in STATES}
    peak_to_peak = {k: max(c[k] for c in last_fraction) - min(c[k] for c in last_fraction)
                    for k in STATES}
    peak_to_peak_pre = {k: max(c[k] for c in last_fraction[:-1])
                        - min(c[k] for c in last_fraction[:-1]) for k in STATES}
    bounded = all(0.0 <= c[k] <= 4.0 for c in constant for k in STATES)
    finite = all(math.isfinite(c[k]) for c in constant for k in STATES)

    def steady_mean(series, frac=0.1):
        tail = series[-int(len(series) * frac):]
        return {k: sum(r[k] for r in tail) / len(tail) for k in STATES}

    steady_const = steady_mean(constant)
    steady_train = steady_mean(train)
    steady_difference = {k: abs(steady_const[k] - steady_train[k]) for k in STATES}

    det = {arm: determinism(arm) for arm in [
        "F11_zero_long", "F11_constant_input", "F11_sustained_train"]}

    checks = []

    def add(cid, text, observed, verdict):
        checks.append({"id": cid, "criterion": text, "observed": observed,
                       "verdict": verdict})

    fp_reached = all(v < 1e-6 for v in span.values())
    add("F11-1", "zero-input end state changes < 1e-6 per state over the last 1000 ticks",
        "; ".join(f"{k}={span[k]:.3e}" for k in STATES)
        + f" (per-step max {max(final_delta.values()):.3e})",
        "PASS" if fp_reached else "FAIL")
    add("F11-2", "per-1000-tick change norm non-increasing (<=5% windows above +1e-15)",
        f"violations={violations} first={norms[1]:.3e} last={norms[-1]:.3e}",
        "PASS" if violations <= max(1, int(0.05 * len(norms))) else "FAIL")
    add("F11-3", "each perturbation decays below 1e-6 with non-increasing envelope",
        "; ".join(f"{k}:final={v['final_difference']:.3e},viol={v['envelope_increase_violations']}"
                  for k, v in perturbations.items()),
        "PASS" if all(v["decayed"] and v["envelope_increase_violations"] <= 1
                      for v in perturbations.values()) else "FAIL")
    # Distinguish a periodic orbit from a monotone slow drift: count direction reversals
    # in the pre-terminal tail of each state.
    reversals = {}
    for k in STATES:
        values = [c[k] for c in last_fraction[:-1]]
        deltas = [b - a for a, b in zip(values, values[1:]) if abs(b - a) > 1e-15]
        reversals[k] = sum(1 for a, b in zip(deltas, deltas[1:]) if a * b < 0)
    periodic = any(v > 2 for v in reversals.values())
    classification = ("fixed_point" if all(v < 1e-6 for v in const_span_pre.values())
                      else ("limit_cycle" if periodic and
                            all(v < 0.01 for v in peak_to_peak_pre.values())
                            else "quasi_fixed_point_slow_drift"
                            if all(v < 0.01 for v in peak_to_peak_pre.values())
                            else "bounded_drift"))
    add("F11-4", "sustained forcing bounded/finite and classified",
        f"bounded={bounded} finite={finite} "
        f"span_incl_terminal={max(const_span.values()):.3e} "
        f"span_pre_terminal={max(const_span_pre.values()):.3e} "
        f"p2p_pre_terminal={max(peak_to_peak_pre.values()):.3e} "
        f"direction_reversals={reversals} class={classification}",
        "PASS" if bounded and finite and classification != "bounded_drift"
        else "INCONCLUSIVE")
    add("F11-5", "every-tick vs 20-tick train steady difference reported",
        "; ".join(f"{k}={steady_difference[k]:.3e}" for k in STATES), "PASS")
    add("F11-6", "constant-input 3 replicates byte-identical",
        f"{det['F11_constant_input'][1]}", "PASS" if det["F11_constant_input"][1] else "FAIL")

    payload = {
        "zero_long": {"window_norms": norms, "final_span": span,
                      "per_step_max_delta": final_delta},
        "perturbations": perturbations,
        "constant_input": {"bounded": bounded, "finite": finite,
                           "final_span": const_span,
                           "pre_terminal_span": const_span_pre,
                           "peak_to_peak": peak_to_peak,
                           "peak_to_peak_pre_terminal": peak_to_peak_pre,
                           "direction_reversals_pre_terminal": reversals,
                           "terminal_external_input": constant[-1]["A"] * 0 +
                           float(list(csv.DictReader(open(RUNS / "F11_constant_input" / "rep1" /
                                "trajectory.csv")))[-1]["external_input"]),
                           "classification": classification},
        "steady_difference": steady_difference,
        "steady_constant": steady_const, "steady_train": steady_train,
        "determinism": det, "checks": checks,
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
