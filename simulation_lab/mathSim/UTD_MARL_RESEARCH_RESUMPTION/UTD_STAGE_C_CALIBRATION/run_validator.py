"""
run_validator.py
================

Validation of Stage C run artifacts. A record is only allowed to enter the calibration
estimator if it is a COMPLETE, integrity-checked, configuration-consistent run whose
provenance hashes match the frozen package.

Checks
------
* status == "COMPLETE"                                  (partials are rejected)
* arm in the four-arm family; run_seed is an int
* P_sampled / P_policy / P_greedy present, length 6, finite, sum ~ 1
* source_hashes match the frozen substrate / environment / PPO identities exactly
* frozen config matches (grid 32x32, budget 100000, max_steps 500, n_agents 2)
* integrity_sha256 equals the recomputed canonical hash of the record body
"""

from __future__ import annotations

import os

import numpy as np

from checkpoint_manager import integrity_hash, load_json

# ------------------------------------------------------------- frozen identities (gate)
FROZEN_HASHES = {
    "java_faithful_substrate.py": "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "faithful_marl_env.py": "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
    "ppo_architecture.py": "24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9",
}

FROZEN_CONFIG = {
    "grid": [32, 32],
    "budget_steps": 100000,
    "max_steps": 500,
    "n_agents": 2,
    "eval_episodes": 10,
}

ARMS = ("A_resource_only", "B_full", "M_ablation", "S_sham")
FLAVOURS = ("P_sampled", "P_policy", "P_greedy")


def _is_dist(v):
    try:
        a = np.asarray(v, dtype=np.float64)
    except Exception:
        return False
    if a.shape != (6,) or not np.all(np.isfinite(a)):
        return False
    return abs(float(a.sum()) - 1.0) < 1e-6


def validate_record(rec, require_frozen=True, require_config=True, require_calibration=False):
    """Return (ok, reasons). `reasons` lists every failed check.

    require_calibration=True additionally demands study=="calibration" and
    calibration_eligible is True, so benchmark/self-test records can never be merged
    into calibration evidence.
    """
    reasons = []
    if not isinstance(rec, dict):
        return False, ["record is not an object"]
    if rec.get("status") != "COMPLETE":
        reasons.append(f"status is {rec.get('status')!r}, not COMPLETE")
    if require_calibration:
        if rec.get("study") != "calibration":
            reasons.append(f"study is {rec.get('study')!r}, not 'calibration'")
        if rec.get("calibration_eligible") is not True:
            reasons.append("calibration_eligible is not True")
    if rec.get("arm") not in ARMS:
        reasons.append(f"unknown arm {rec.get('arm')!r}")
    try:
        int(rec.get("run_seed"))
    except Exception:
        reasons.append("run_seed missing/not an int")
    for f in FLAVOURS:
        if not _is_dist(rec.get(f)):
            reasons.append(f"{f} is not a valid 6-way distribution")
    if int(rec.get("n_action_samples", 0)) <= 0:
        reasons.append("n_action_samples <= 0")

    if require_frozen:
        sh = rec.get("source_hashes", {})
        for name, want in FROZEN_HASHES.items():
            got = sh.get(name)
            if got != want:
                reasons.append(f"frozen hash mismatch for {name}: {got} != {want}")
    if require_config:
        for k, want in FROZEN_CONFIG.items():
            got = rec.get(k)
            if got != want:
                reasons.append(f"config mismatch {k}: {got} != {want}")
    ih = rec.get("integrity_sha256")
    if ih is None:
        reasons.append("missing integrity_sha256")
    elif ih != integrity_hash(rec):
        reasons.append("integrity_sha256 does not match recomputed body hash")
    return (len(reasons) == 0), reasons


def validate_record_file(path, **kw):
    rec = load_json(path)
    ok, reasons = validate_record(rec, **kw)
    return ok, reasons, rec


def scan_completed(outdir, require_calibration=False):
    """Return ({seed: {arm: record}}, rejects) for validated COMPLETE records."""
    import glob
    accepted, rejected = {}, []
    for p in glob.glob(os.path.join(outdir, "*__seed*.json")):
        try:
            ok, reasons, rec = validate_record_file(p, require_calibration=require_calibration)
        except Exception as e:  # unreadable / truncated
            rejected.append({"path": p, "reasons": [f"unreadable: {e}"]})
            continue
        if ok:
            accepted.setdefault(int(rec["run_seed"]), {})[rec["arm"]] = rec
        else:
            rejected.append({"path": p, "reasons": reasons})
    return accepted, rejected


if __name__ == "__main__":
    import json
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    acc, rej = scan_completed(target)
    print(json.dumps({
        "completed_seeds": sorted(acc),
        "runs_per_seed": {s: sorted(acc[s]) for s in sorted(acc)},
        "n_completed_runs": sum(len(v) for v in acc.values()),
        "rejected": rej,
    }, indent=2))
