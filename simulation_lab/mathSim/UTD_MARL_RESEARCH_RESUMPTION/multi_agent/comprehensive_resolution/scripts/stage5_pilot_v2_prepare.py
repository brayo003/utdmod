"""Prepare held-out validation snapshots for Stage 5 pilot v2 (central reflection)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, load_manifest, write_json, sha256_file
from stage5.env_wrapper import build_snapshot, load_configs
from stage5_pilot_v2.config import PILOT_ROOT, validation_configs_from_train


def main():
    PILOT_ROOT.mkdir(parents=True, exist_ok=True)
    base = load_configs()
    val = validation_configs_from_train(base)
    meta = {
        "artifact": "STAGE5_PILOT_V2_VALIDATION_SNAPSHOTS",
        "version": "2.0",
        "transform": "central reflection (x,y)->(31-x,31-y) of frozen C1..C8",
        "note": "Held-out validation geometry; never used for training or configuration selection.",
        "configs": val,
        "files": {},
    }
    for distance in (6, 3):
        arrays = {}
        for cid in sorted(val):
            snap = build_snapshot(val[cid], distance)
            arrays[f"{cid}_grid"] = snap["grid_state"]
            arrays[f"{cid}_resource"] = snap["resource"]
            arrays[f"{cid}_P"] = snap["P"]
        out = PILOT_ROOT / f"validation_snapshots_d{distance}.npz"
        np.savez_compressed(out, **arrays)
        meta["files"][f"d{distance}"] = {
            "path": str(out),
            "sha256": sha256_file(out),
        }
        print("wrote", out, sha256_file(out))
    write_json(PILOT_ROOT / "validation_snapshots_metadata.json", meta)


if __name__ == "__main__":
    main()
