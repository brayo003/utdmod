"""
tests/run_tests.py
==================
Runs the Phase-12A comparative-stigmergy test suite and writes a JSON result manifest.

Usage:
    python tests/run_tests.py [--quick]
`--quick` shrinks the UTD parity gate to a short smoke run (NOT the 300-step gate).
"""
from __future__ import annotations

import json
import os
import sys
import time

import _path  # noqa: F401
import cstig_common as C

import test_interfaces
import test_numerical_dynamics
import test_utd_parity
import test_environment_equivalence
import test_common_reward


def main(argv):
    quick = "--quick" in argv
    steps = 40 if quick else 300
    results = []
    t0 = time.time()
    results.append(test_interfaces.run())
    results.append(test_numerical_dynamics.run())
    results.append(test_utd_parity.run(steps=steps))
    results.append(test_environment_equivalence.run())
    results.append(test_common_reward.run())
    elapsed = time.time() - t0

    summary = {
        "phase": "12A",
        "mode": "quick" if quick else "full",
        "parity_steps": steps,
        "elapsed_seconds": round(elapsed, 3),
        "frozen_sources": C.verify_sources(),
        "tests": results,
        "all_passed": all(r["passed"] for r in results),
    }
    path = C.write_json_atomic("cstig_test_results.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "tests"}, indent=2))
    for r in results:
        n_fail = sum(1 for c in r["checks"] if not c["pass"])
        print(f"  [{'PASS' if r['passed'] else 'FAIL'}] {r['name']}: "
              f"{len(r['checks']) - n_fail}/{len(r['checks'])}")
        for c in r["checks"]:
            if not c["pass"]:
                print(f"      FAILED: {c['check']} -- {c['detail']}")
    print(f"wrote {path}")
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
