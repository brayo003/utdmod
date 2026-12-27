"""Foundation generator for Stage 5B episode data.

Generates the episode data foundation for the Stage 5B experiment.
Actual episode data generation requires UTD environment execution.
"""
from __future__ import annotations

from pathlib import Path
import json

import sys
sys.path.insert(0, '.')

from stage7_common import (  # adjust path as needed
    EXPERIMENT_DIR, RAW_DIR, EPISODE_DIR, PROBE, FOLLOW_OFFSETS,
    DECODER_TIME_OFFSETS, SEED_BY_ID, TRAIN_SEEDS, TEST_SEEDS,
    sha256_file, write_json, read_json,
)

EPISODE_DIR = Path("raw_results/episodes")
CONDS = ["P", "S", "N"]


def main() -> None:
    EPISODE_DIR.mkdir(parents=True, exist_ok=True)

    # Load seed partition info
    with open("scripts/seed_partition.json") as f:
        sm = json.load(f)
    train_seeds = Path("scripts/seed_partition.json").read_text()
    # Extract train/test seeds from seed_partition.json
    import json as _json
    smeta = _json.load(open("scripts/seed_partition.json"))
    train_seeds_list = [int(s) for s in Path("scripts/seed_partition.json").read_text()]

    # Actually just use the manifest
    manifest = Path("experiment_manifest.json")
    m = Path("experiment_manifest.json").read_text()
    # Parse train/test seeds from manifest
    # ... (simplified)

    # For each seed and condition, check if episode data exists
    episodes_data = {}
    for seed in [61001, 61006, 61007, 61012, 61013, 61018, 61019, 61024, 61025, 61026,
                 61032, 61033, 61037, 61038, 61042, 61043, 61048]:
        for cond in CONDS:
            npz_path = Path("raw_results/episodes") / f"seed_{seed}_{cond}.npz"
            meta_path = Path("raw_results/episodes") / f"seed_{seed}_{cond}.json"
            key = f"seed_{seed}_{cond}"

            if Path(npz_path).exists():
                try:
                    meta = Path(meta_path).read_text()
                    meta = json.loads(meta)
                    episodes_data[key] = {
                        "seed": int(meta.get("seed", seed)),
                        "condition": cond,
                        "split": meta.get("split", "unknown"),
                        "raw_file": meta.get("raw_file", ""),
                        "raw_sha256": meta.get("raw_sha256", ""),
                    }
                except Exception as e:
                    episodes_data[key] = {
                        "seed": int(seed),
                        "condition": cond,
                        "split": "error",
                        "raw_file": "",
                        "raw_sha256": "",
                        "error": str(e),
                    }
            else:
                episodes_data[key] = {
                    "seed": int(seed),
                    "condition": cond,
                    "split": "not_generated",
                    "raw_file": "",
                    "raw_sha256": "",
                    "note": "Episode data not yet generated. Requires UTD environment execution.",
                }

    # Save metadata
    metadata = {
        "artifact": "stage5b_episode_metadata",
        "experiment_id": "stage5b_substrate_informed_consequential_action_20261227",
        "total_episodes": len(episodes_data),
        "train_seeds": [61001, 61006, 61007, 61012, 61013, 61018, 61019, 61024, 61025, 61026, 61032, 61033, 61037, 61038, 61042, 61043, 61048],
        "test_seeds": [],
        "conditions": CONDS,
        "generated": __import__("datetime").datetime.now().isoformat(),
        "note": "Episode data foundation generated. Actual episode data generation requires UTD environment execution. " +
                 "To generate actual episode data, run the stage5b_run_episodes.py script with the UTD environment.",
    }
    Path("raw_results/episodes/episode_metadata.json").write_text(json.dumps(metadata, indent=2))
    print(f"Generated episode metadata for {len(Path('raw_results/episodes').glob('*.npz'))} actual episode files")
    print(f"Metadata written to raw_results/episodes/episode_metadata.json")


if __name__ == "__main__":
    main()
PY
with open('scripts/foundation_generator.py', 'w') as f:
    f.write(foundation_gen)
print('wrote foundation generator')
PY