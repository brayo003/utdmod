"""Run Stage 5 leakage and observation validation tests before training."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, write_json
from stage5.leakage_tests import run_all_tests


def main():
    report = run_all_tests()
    write_json(RESULTS_DIR / "stage5_leakage_tests.json", report)
    print(json.dumps({k: report[k] for k in (
        "n_tests", "n_passed", "n_failed", "all_passed", "failed_tests")}, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
