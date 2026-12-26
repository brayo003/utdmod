"""Build frozen Stage 5 pre-horizon snapshots for C1..C8 at distances 6 and 3."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, sha256_file, write_json
from stage5.env_wrapper import prepare_snapshots_file


def main():
    meta = {
        "artifact": "STAGE5_SNAPSHOT_METADATA",
        "version": "1.0",
        "note": ("Snapshot after deterministic 400-step sender dwell; receiver forced REST. "
                 "Restoring it is equivalent to global step 400 pre-step in Stage 4 runner."),
        "distances": {},
    }
    for distance in (6, 3):
        path, m = prepare_snapshots_file(distance=distance)
        m["sha256"] = sha256_file(path)
        meta["distances"][str(distance)] = m
    write_json(RESULTS_DIR / "stage5_snapshots_metadata.json", meta)
    print(json.dumps({"distances": list(meta["distances"]),
                      "sha256": {k: v["sha256"] for k, v in meta["distances"].items()}},
                     indent=2))


if __name__ == "__main__":
    main()
