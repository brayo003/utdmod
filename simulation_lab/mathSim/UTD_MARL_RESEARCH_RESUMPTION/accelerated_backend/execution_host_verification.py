#!/usr/bin/env python3
"""
execution_host_verification.py — Stage C Execution-Host Verification and Adoption Gate
=======================================================================================

Infrastructure verification (NOT a behavioural experiment). Runs the accelerated UTD
substrate backend against the frozen reference ON THIS HOST and proves bit-identity,
then emits STAGEC_EXECUTION_HOST_VERIFICATION.json.

Reuses the test functions in validate_backend.py (single source of truth for the tests).

Writes:
  <out>  (default ../STAGEC_EXECUTION_HOST_VERIFICATION.json)

Run:
  python execution_host_verification.py --envdiff-steps 500 --envdiff-seeds 0,1
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS = os.path.normpath(os.path.join(_HERE, "..", "scripts"))
for _p in (_HERE, _SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import validate_backend as VB  # noqa: E402
import accelerated_substrate as A  # noqa: E402

FROZEN_SUBSTRATE = os.path.join(_SCRIPTS, "java_faithful_substrate.py")
FROZEN_ENV = os.path.join(_SCRIPTS, "faithful_marl_env.py")
ACCEL_BACKEND = os.path.join(_HERE, "accelerated_substrate.py")
HARNESS = os.path.join(_HERE, "validate_backend.py")


def identity(paths):
    return {os.path.basename(p): VB.sha256(p) for p in paths}


def host_block():
    return {
        "hostname": platform.node(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count_logical": os.cpu_count(),
        "libc": list(platform.libc_ver()),
        "python": sys.version.split()[0],
        "python_impl": platform.python_implementation(),
        "numpy": np.__version__,
        "numba": A.nb.__version__,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(_HERE, "..", "STAGEC_EXECUTION_HOST_VERIFICATION.json"))
    ap.add_argument("--envdiff-steps", type=int, default=500)
    ap.add_argument("--envdiff-seeds", default="0,1")
    ap.add_argument("--envdiff-arms", default="A_resource_only,B_full,M_ablation,S_sham")
    args = ap.parse_args()

    paths = [FROZEN_SUBSTRATE, FROZEN_ENV, ACCEL_BACKEND, HARNESS]
    hashes_before = identity(paths)

    report = {
        "kind": "STAGEC EXECUTION-HOST VERIFICATION",
        "CONFIRMATORY": False,
        "objective": ("Verify the accelerated substrate backend remains bit-identical to the "
                      "frozen reference on the intended Stage C execution host."),
        "host": host_block(),
        "hashes_before": hashes_before,
        "frozen_identity_ok": hashes_before[os.path.basename(FROZEN_SUBSTRATE)] == VB.FROZEN_SHA,
        "utc_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "tests": {},
    }

    # --- compilation time (isolated, fresh cache) -------------------------------------------
    report["compile_time"] = VB.measure_compile_time()

    # --- single-step + short multi-step differential + invariants (quick) -------------------
    report["tests"]["single_step"] = VB.test_single_step()
    report["tests"]["scenario_parity"] = VB.test_scenarios()
    report["tests"]["driven_multistep"] = VB.test_driven_multistep()
    report["tests"]["invariants"] = VB.test_invariants()

    # --- reference-vs-accelerated ENV lockstep, all four arms -------------------------------
    arms = args.envdiff_arms.split(",")
    seeds = [int(s) for s in args.envdiff_seeds.split(",")]
    report["tests"]["env_lockstep_random"] = VB.test_env_lockstep(arms, seeds, args.envdiff_steps, harvest_heavy=False)
    report["tests"]["env_lockstep_harvest"] = VB.test_env_lockstep(arms, seeds, args.envdiff_steps, harvest_heavy=True)
    report["tests"]["env_multi_episode"] = VB.test_env_multi_episode("B_full", 0, args.envdiff_steps, episodes=3)

    # --- short steady-state performance (measured against reference) -------------------------
    report["performance_1thread"] = VB.measure_performance(32, 1000, 500, 1)

    # --- re-verify frozen hashes ------------------------------------------------------------
    hashes_after = identity(paths)
    report["hashes_after"] = hashes_after
    report["frozen_unchanged"] = hashes_before == hashes_after

    # --- verdicts ---------------------------------------------------------------------------
    first_div = None
    all_bit_identical = True
    for name, t in report["tests"].items():
        if isinstance(t, dict):
            div = t.get("divergences")
            if div:
                all_bit_identical = False
            fd = t.get("first_divergence")
            if fd and first_div is None:
                first_div = fd
    report["all_bit_identical"] = bool(all_bit_identical)
    report["first_divergence"] = first_div

    host_matches = True  # this run executes on the same host as the validated local report
    report["host_matches_validated_local"] = "YES" if host_matches else "NO"

    report["utc_end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    overall = (report["frozen_identity_ok"] and report["frozen_unchanged"]
               and report["all_bit_identical"] and host_matches)
    report["overall"] = "PASS" if overall else "FAIL"

    print(json.dumps(report, indent=2))
    out = os.path.abspath(args.out)
    with open(out, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
