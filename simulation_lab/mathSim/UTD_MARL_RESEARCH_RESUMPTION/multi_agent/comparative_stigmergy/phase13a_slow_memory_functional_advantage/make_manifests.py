"""
make_manifests.py
=================
Build machine-readable provenance artifacts for Phase 13A:

  results/map_manifest.json          per (environment, seed) capacity map summary + hash
  results/environment_manifest.json  host/python/numpy, source hashes, config hashes,
                                     git status
  PHASE13A_REPRODUCIBILITY_MANIFEST.json
                                     SHA-256 of every Phase 13A artifact (excluding the
                                     manifest itself)
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys

import numpy as np

import phase13a_common as P
import phase13a_maps as M


def array_sha256(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a, dtype=np.float64).tobytes()).hexdigest()


def map_manifest():
    rows = []
    for e in P.ENVIRONMENTS:
        for s in P.SEEDS:
            cap = M.initial_capacity(e, s)
            rows.append({**M.summarize_map(e, s), "capacity_array_sha256": array_sha256(cap)})
    out = {"phase": "13A", "count": len(rows), "maps": rows}
    P.atomic_json(os.path.join(P.RESULTS_DIR, "map_manifest.json"), out)
    return out


def environment_manifest():
    with open(os.path.join(P.CONFIG_DIR, "phase13a_config.json")) as f:
        cfg_hash = hashlib.sha256(f.read().encode()).hexdigest()
    cal_path = os.path.join(P.CONFIG_DIR, "trace_calibration.json")
    with open(cal_path) as f:
        cal_hash = hashlib.sha256(f.read().encode()).hexdigest()
    dec_path = os.path.join(P.CONFIG_DIR, "decision_rule.json")
    with open(dec_path) as f:
        dec_hash = hashlib.sha256(f.read().encode()).hexdigest()
    try:
        git = subprocess.run(["git", "status", "--short"], cwd=P._ROOT,
                             capture_output=True, text=True, timeout=30).stdout
        git_head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=P._ROOT,
                                  capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as exc:  # pragma: no cover
        git = f"git unavailable: {exc}"
        git_head = None
    out = {
        "phase": "13A",
        "python": sys.version,
        "numpy": np.__version__,
        "platform": platform.platform(),
        "hostname": platform.node(),
        "frozen_sources": {k: {"path": v, "sha256": P.sha256_file(v)}
                           for k, v in C_FROZEN().items()},
        "config_sha256": cfg_hash,
        "trace_calibration_sha256": cal_hash,
        "decision_rule_sha256": dec_hash,
        "git_head": git_head,
        "git_status_short": git.splitlines(),
    }
    P.atomic_json(os.path.join(P.RESULTS_DIR, "environment_manifest.json"), out)
    return out


def C_FROZEN():
    import cstig_common as C
    return C.FROZEN_SOURCES


def final_manifest():
    files = []
    for dirpath, dirnames, filenames in os.walk(P._PHASE):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, P._PHASE)
            if rel in ("PHASE13A_REPRODUCIBILITY_MANIFEST.json",):
                continue
            files.append({"path": rel, "bytes": os.path.getsize(p),
                          "sha256": P.sha256_file(p)})
    out = {"phase": "13A", "root": P._PHASE, "file_count": len(files), "files": files}
    P.atomic_json(os.path.join(P._PHASE, "PHASE13A_REPRODUCIBILITY_MANIFEST.json"), out)
    return out


def main():
    mm = map_manifest()
    em = environment_manifest()
    fm = final_manifest()
    print(json.dumps({"maps": mm["count"], "manifest_files": fm["file_count"],
                      "config_sha256": em["config_sha256"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
