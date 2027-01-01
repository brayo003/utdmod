#!/usr/bin/env python3
"""Validate a trained Phase 9 checkpoint, copy it to the export directory and bundle it."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from phase9_core import PHASE_ROOT, REPO_ROOT, load_model_doc, sha256_file


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", type=Path,
                        default=PHASE_ROOT / "checkpoints" / "phase9_shared_latest.model.json")
    parser.add_argument("--export-dir", type=Path, default=PHASE_ROOT / "checkpoints")
    parser.add_argument("--bundle", type=Path, default=REPO_ROOT / "src" / "main" / "resources" /
                        "com" / "utdmod" / "marl" / "phase9" / "phase9_primary.model.json")
    args = parser.parse_args()
    doc = load_model_doc(args.checkpoint)
    args.export_dir.mkdir(parents=True, exist_ok=True)
    exported = args.export_dir / "phase9_primary.model.json"
    exported.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    args.bundle.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(exported, args.bundle)
    manifest = {
        "source_checkpoint": str(args.checkpoint),
        "source_checkpoint_sha256": sha256_file(args.checkpoint),
        "exported_model": str(exported),
        "exported_sha256": sha256_file(exported),
        "bundled_resource": str(args.bundle),
        "bundled_sha256": sha256_file(args.bundle),
        "model_id": doc["model_id"],
        "model_version": doc["model_version"],
        "parameters_sha256": doc["parameters_sha256"],
        "observation_schema_id": doc["observation_schema_id"],
        "observation_dimension": doc["observation_dimension"],
        "hidden_size": doc["hidden_size"],
        "metadata": doc.get("metadata", {}),
    }
    (args.export_dir / "export_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
