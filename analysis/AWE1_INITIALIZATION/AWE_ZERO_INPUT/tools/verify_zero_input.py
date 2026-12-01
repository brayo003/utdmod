#!/usr/bin/env python3
"""AWE-0 zero-input evidence verifier.

Consumes the reference-run trajectories under analysis/AWE_ZERO_INPUT/runs and checks only
properties that the production equations imply. Dependency-free (stdlib only).

Exit code 0 if every check passes, 1 otherwise.
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "runs")

RESULTS = []


def check(name, ok, detail):
    RESULTS.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("PASS" if ok else "FAIL"), name, "-", detail)


def load(run):
    path = os.path.join(RUNS, run, "trajectory.csv")
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def num(row, key):
    value = row[key]
    return None if value in ("", "NaN") else float(value)


def steps(rows, x, z):
    return [r for r in rows if int(r["chunk_x"]) == x and int(r["chunk_z"]) == z]


def main():
    # ---- Z1: exact stationary fixed point -------------------------------------------------
    z1 = load("Z1_stationary_zero")
    state_ok = all(
        num(r, "A") == 0.0 and num(r, "M") == 0.0 and num(r, "D") == 0.0 and num(r, "B") == 0.0
        and num(r, "S") == 0.5
        for r in z1
    )
    check("Z1 state stays A=M=D=B=0, S=0.5", state_ok, f"{len(z1)} records")

    deriv_ok = all(
        num(r, "dA") == 0.0 and num(r, "dM") == 0.0 and num(r, "dD") == 0.0
        and num(r, "dB") == 0.0 and num(r, "dS") == 0.0
        for r in z1 if r["dA"] != ""
    )
    check("Z1 all derivatives exactly zero", deriv_ok, "every sampled step")

    zero_derivs = sum(1 for r in z1 if r["dA"] != "" and float(r["dA"]) == 0.0)
    check("Z1 derivative rows inspected", zero_derivs > 0, f"{zero_derivs} non-initial rows")

    # ---- Z2: analytic first step and monotone relaxation ----------------------------------
    z2 = load("Z2_uniform_relaxation")
    center = steps(z2, 2, 2)
    first = next(r for r in center if r["dA"] != "")

    checks = {
        "dA": (-0.02333333333333333, 1e-15),
        "dM": (-1.154094827586207e-4, 1e-15),
        "dD": (4.51353777926392e-4, 1e-15),
        "dB": (4.756666666666667e-3, 1e-15),
    }
    for key, (expected, tol) in checks.items():
        actual = num(first, key)
        check(f"Z2 first-step {key} matches source equations",
              actual is not None and math.isclose(actual, expected, rel_tol=0, abs_tol=tol),
              f"actual={actual!r} expected={expected!r}")

    check("Z2 first-step dS is zero", num(first, "dS") == 0.0, f"dS={first['dS']}")
    check("Z2 regional target is aspect-blended 0.17",
          math.isclose(num(first, "regional_target"), 0.17, rel_tol=0, abs_tol=1e-12),
          f"target={first['regional_target']}")
    check("Z2 organisation is flat-field 0.75", num(first, "organization") == 0.75,
          f"organization={first['organization']}")

    activation = [num(r, "A") for r in center]
    monotone = all(b <= a + 1e-15 for a, b in zip(activation, activation[1:]))
    check("Z2 activation decays monotonically", monotone,
          f"A0={activation[0]:.6g} A400={activation[-1]:.6g}")
    check("Z2 activation ends below 1e-5", activation[-1] < 1e-5, f"A400={activation[-1]:.6g}")

    s_values = {num(r, "S") for r in z2}
    check("Z2 resistance stays neutral", s_values == {0.5}, f"S set={sorted(s_values)}")

    final_global = num(z2[-1], "global_tension")
    check("Z2 final global tension is residual only", final_global < 0.2,
          f"global_tension={final_global:.6f}")

    # ---- Z3: spatial perturbation dissipates ----------------------------------------------
    z3 = load("Z3_spatial_perturbation")
    z3_center = steps(z3, 2, 2)
    a_center = [num(r, "A") for r in z3_center]
    check("Z3 centre activation dissipates", a_center[-1] < 1e-3,
          f"A0={a_center[0]:.6g} A400={a_center[-1]:.6g}")
    check("Z3 centre activation never exceeds initial", max(a_center) <= a_center[0] + 1e-15,
          f"max={max(a_center):.6g}")

    last_step = max(int(r["integration_step"]) for r in z3)
    final_rows = [r for r in z3 if int(r["integration_step"]) == last_step]
    worst = max(num(r, "A") for r in final_rows)
    check("Z3 no cell retains activation", worst < 1e-3, f"max final A={worst:.6g}")

    # ---- Determinism digests ---------------------------------------------------------------
    for run, expected in (
        ("Z1_stationary_zero", "31aa07bb8ce118ef6f71158771405fee7f16299c94a7af568d433ee6375d1ef3"),
        ("Z2_uniform_relaxation", "e9f826b68ffc5209c17716f31340600a4bdb45176b6004131a655599a421d465"),
        ("Z3_spatial_perturbation", "4c07081c29abdab4d56a2f2bfcf7f6106ac8405ddbc14f89f1da17cdfa394a57"),
    ):
        digest_path = os.path.join(RUNS, run, "trajectory.sha256")
        with open(digest_path, encoding="utf-8") as handle:
            digest = handle.read().split()[0]
        check(f"{run} trajectory digest pinned", digest == expected, digest)

    passed = sum(1 for r in RESULTS if r["ok"])
    failed = len(RESULTS) - passed
    summary = {"passed": passed, "failed": failed, "checks": RESULTS}
    out = os.path.join(ROOT, "zero_input_verification.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    print(f"\nSUMMARY passed={passed} failed={failed} -> {out}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
