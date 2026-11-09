#!/usr/bin/env python3
"""MineRL Treechop → UTD semantic JSONL (uncertainty-tagged).

Maps only interpretable signals:
  - reward > 0  → FORESTRY_LOG_ACQUIRED candidate (certainty=reward_confirmed)
  - attack held without reward → NOT emitted as field events by default
    (certainty would be attack_hold_unconfirmed); recorded only in summary stats

Does NOT infer A/M/D/S/B coefficient values from keypress counts.
Default forestry magnitude matches ChunkTensionManager.addForestryTension matureTree=0.0085.

Usage:
  python3 tools/minerl_treechop_to_semantic.py \\
    --zip data/minerl_minimal/MineRLTreechop-v0.zip \\
    --out-dir data/minerl_minimal/derived \\
    --max-demos 5
"""

from __future__ import annotations

import argparse
import io
import json
import zipfile
from pathlib import Path

import numpy as np

# Production forestry mature-tree impulse (Java ChunkTensionManager).
FORESTRY_MAGNITUDE = 0.0085
ASPECT_EXTRACTIVE = 0.04  # conservative aspect input; not a calibrated constant
SCHEMA_VERSION = 1


def demo_names(zf: zipfile.ZipFile) -> list[str]:
    names = sorted(
        n[: -len("/metadata.json")]
        for n in zf.namelist()
        if n.endswith("/metadata.json")
    )
    return names


def load_npz(zf: zipfile.ZipFile, demo: str) -> dict[str, np.ndarray]:
    with zf.open(f"{demo}/rendered.npz") as fh:
        data = np.load(io.BytesIO(fh.read()))
        return {k: data[k] for k in data.files}


def load_meta(zf: zipfile.ZipFile, demo: str) -> dict:
    with zf.open(f"{demo}/metadata.json") as fh:
        return json.loads(fh.read().decode("utf-8"))


def convert_demo(
    demo: str,
    arrays: dict[str, np.ndarray],
    meta: dict,
    *,
    include_unconfirmed_attack: bool = False,
) -> tuple[list[dict], dict]:
    reward = np.asarray(arrays["reward"], dtype=np.float64)
    attack = np.asarray(arrays["action$attack"], dtype=np.int64).astype(bool)
    n = len(reward)
    stream = meta.get("stream_name", Path(demo).name)
    source = f"minerl_treechop:{stream}"

    events: list[dict] = []
    # One semantic event per reward unit (Treechop: log acquisition proxy).
    for step, r in enumerate(reward):
        if r <= 0:
            continue
        units = int(min(max(round(float(r)), 1), 5))
        for u in range(units):
            events.append(
                {
                    "schema_version": SCHEMA_VERSION,
                    "event": "semantic_perturbation",
                    "tick": int(step),
                    "chunk_x": 0,
                    "chunk_z": 0,
                    "event_type": "FORESTRY_LOG_ACQUIRED",
                    "source_id": source,
                    "disturbance_magnitude": FORESTRY_MAGNITUDE,
                    "aspect_inputs": {"industrial": ASPECT_EXTRACTIVE},
                    "certainty": "reward_confirmed",
                    "calibrate_coefficients": False,
                    "mapping_note": (
                        "MineRL Treechop reward>0 proxies log acquisition; "
                        "not a confirmed block-break or world-state transition"
                    ),
                    "dataset": "MineRLTreechop-v0",
                    "demo": stream,
                    "reward_units": units,
                    "unit_index": u,
                }
            )

    if include_unconfirmed_attack:
        for step, held in enumerate(attack):
            if not held or reward[step] > 0:
                continue
            events.append(
                {
                    "schema_version": SCHEMA_VERSION,
                    "event": "semantic_perturbation",
                    "tick": int(step),
                    "chunk_x": 0,
                    "chunk_z": 0,
                    "event_type": "ATTACK_HOLD_UNCONFIRMED",
                    "source_id": source,
                    "disturbance_magnitude": 0.0,
                    "aspect_inputs": {},
                    "certainty": "attack_hold_unconfirmed",
                    "calibrate_coefficients": False,
                    "mapping_note": (
                        "Attack key held without reward; may be air, unfinished "
                        "break, or non-log target — do not map to Depth"
                    ),
                    "dataset": "MineRLTreechop-v0",
                    "demo": stream,
                }
            )

    summary = {
        "demo": stream,
        "steps": n,
        "reward_sum": float(reward.sum()),
        "reward_positive_steps": int((reward > 0).sum()),
        "attack_rate": float(attack.mean()) if n else 0.0,
        "attack_without_reward_steps": int((attack & (reward == 0)).sum()),
        "confirmed_semantic_events": len(
            [e for e in events if e.get("certainty") == "reward_confirmed"]
        ),
        "duration_ms": meta.get("duration_ms"),
        "success": meta.get("success"),
        "calibrate_coefficients": False,
        "invalid_inference_forbidden": (
            "Do not set Depth from attack keypress counts"
        ),
    }
    return events, summary


def write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, separators=(",", ":")) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--zip", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--max-demos", type=int, default=5)
    ap.add_argument(
        "--include-unconfirmed-attack",
        action="store_true",
        help="Emit attack-hold rows with magnitude 0 (stats only; not for calibration)",
    )
    ap.add_argument(
        "--fixture-name",
        default="minerl_treechop_reward_confirmed.jsonl",
        help="Classpath-oriented fixture basename under out-dir",
    )
    args = ap.parse_args()

    if not args.zip.is_file():
        raise SystemExit(f"Missing zip: {args.zip}")

    all_events: list[dict] = []
    summaries: list[dict] = []

    with zipfile.ZipFile(args.zip) as zf:
        demos = demo_names(zf)[: max(0, args.max_demos)]
        for demo in demos:
            meta = load_meta(zf, demo)
            arrays = load_npz(zf, demo)
            events, summary = convert_demo(
                demo,
                arrays,
                meta,
                include_unconfirmed_attack=args.include_unconfirmed_attack,
            )
            summaries.append(summary)
            # Meta line per demo, then its confirmed (and optional) events.
            all_events.append(
                {
                    "schema_version": SCHEMA_VERSION,
                    "event": "semantic_run_meta",
                    "scenario_id": "MINERL_TREECHOP",
                    "synthetic": False,
                    "source_id": f"minerl_treechop:{summary['demo']}",
                    "calibrate_coefficients": False,
                    "note": (
                        "Public MineRL Treechop demo; reward-confirmed forestry "
                        "proxies only. Not a UTD live session."
                    ),
                    "contains_player_identity": False,
                    "contains_chat": False,
                    "contains_raw_input": False,
                }
            )
            all_events.extend(events)

    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    fixture_path = out_dir / args.fixture_name
    summary_path = out_dir / "minerl_treechop_summary.json"

    write_jsonl(fixture_path, all_events)
    summary_path.write_text(
        json.dumps(
            {
                "dataset": "MineRLTreechop-v0",
                "demos_converted": len(summaries),
                "forestry_magnitude": FORESTRY_MAGNITUDE,
                "calibrate_coefficients": False,
                "demos": summaries,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    confirmed = sum(1 for e in all_events if e.get("certainty") == "reward_confirmed")
    print(f"Wrote {fixture_path} ({confirmed} reward-confirmed events)")
    print(f"Wrote {summary_path} ({len(summaries)} demos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
