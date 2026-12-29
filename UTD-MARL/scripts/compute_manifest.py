#!/usr/bin/env python3
"""Generate/verify the package integrity manifest and release artifact manifest."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "INTEGRITY_MANIFEST.json"
EXCLUDE_DIRS = {".git", "__pycache__", ".pytest_cache", "build", "dist", "clean_env_venv"}
EXCLUDE_NAMES = {"INTEGRITY_MANIFEST.json", ".DS_Store"}
EXCLUDE_SUFFIXES = (".pyc", ".pyo")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS and not d.endswith(".egg-info"))
        for name in sorted(filenames):
            if name in EXCLUDE_NAMES or name.endswith(EXCLUDE_SUFFIXES):
                continue
            p = Path(dirpath) / name
            if p.is_file():
                yield p


def build_manifest() -> dict:
    files = []
    for p in iter_files():
        rel = str(p.relative_to(ROOT))
        files.append({"path": rel, "size_bytes": p.stat().st_size, "sha256": sha256(p)})
    return {
        "schema": "utd_marl.integrity_manifest/1",
        "package": "utd-marl",
        "version": "0.1.0",
        "generated_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "Covers source, docs, examples, tests, scripts, evidence, and root validation record; excludes build/dist artifacts and caches.",
        "file_count": len(files),
        "files": files,
    }


def verify_manifest() -> int:
    if not MANIFEST.exists():
        print("INTEGRITY_MANIFEST.json missing")
        return 2
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    bad = []
    for entry in data.get("files", []):
        p = ROOT / entry["path"]
        if not p.exists():
            bad.append((entry["path"], "missing"))
            continue
        if p.stat().st_size != entry["size_bytes"] or sha256(p) != entry["sha256"]:
            bad.append((entry["path"], "hash/size mismatch"))
    expected = {e["path"] for e in data.get("files", [])}
    actual = {str(p.relative_to(ROOT)) for p in iter_files()}
    extra = sorted(actual - expected)
    if bad or extra:
        print(json.dumps({"ok": False, "problems": bad, "extra_unlisted_files": extra}, indent=2))
        return 1
    print(f"INTEGRITY_MANIFEST verified: {len(expected)} files")
    return 0


def artifact_manifest() -> int:
    dist = ROOT / "dist"
    items = []
    skip = {"ARTIFACT_MANIFEST.json"}
    for p in sorted(dist.iterdir()):
        if p.is_file() and p.name not in skip:
            items.append({"path": f"dist/{p.name}", "filename": p.name,
                          "size_bytes": p.stat().st_size, "sha256": sha256(p)})
    out = {
        "schema": "utd_marl.artifact_manifest/1",
        "package": "utd-marl",
        "version": "0.1.0",
        "generated_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "artifacts": items,
    }
    (dist / "ARTIFACT_MANIFEST.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"artifact_manifest": str(dist / "ARTIFACT_MANIFEST.json"), "count": len(items)}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--verify", action="store_true")
    group.add_argument("--artifacts", action="store_true")
    args = parser.parse_args()
    if args.write:
        data = build_manifest()
        MANIFEST.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Wrote {MANIFEST} ({data['file_count']} files)")
        return 0
    if args.verify:
        return verify_manifest()
    return artifact_manifest()


if __name__ == "__main__":
    raise SystemExit(main())
