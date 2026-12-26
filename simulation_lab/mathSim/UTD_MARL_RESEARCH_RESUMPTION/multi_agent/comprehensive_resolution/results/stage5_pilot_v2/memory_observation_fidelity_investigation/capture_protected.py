#!/usr/bin/env python3
"""Capture read-only protected evidence snapshots before/after the investigation."""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[4]
REPO = RESEARCH.parents[2]
OUT_REL = str(HERE.relative_to(RESEARCH))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect():
    hashes = {}
    for root, dirs, files in os.walk(RESEARCH):
        rel_root = Path(root).relative_to(RESEARCH)
        keep = []
        for d in sorted(dirs):
            rel = str(rel_root / d) if str(rel_root) != "." else d
            if d == "__pycache__":
                continue
            if rel == OUT_REL or rel.startswith(OUT_REL + os.sep):
                continue
            keep.append(d)
        dirs[:] = keep
        for fn in sorted(files):
            rel = str(rel_root / fn) if str(rel_root) != "." else fn
            if rel == OUT_REL or rel.startswith(OUT_REL + os.sep):
                continue
            if fn.endswith(".pyc"):
                continue
            hashes[rel] = sha256(Path(root) / fn)
    branch = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
    head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    status = subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain=v1"], text=True)
    return {
        "captured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "excluded_paths": [OUT_REL + "/**", "**/__pycache__/**", "**/*.pyc"],
        "git_branch": branch,
        "git_head": head,
        "git_status_line_count": len(status.splitlines()),
        "git_status_porcelain_v1": status,
        "protected_file_count": len(hashes),
        "protected_hashes": dict(sorted(hashes.items())),
        "repo_root": str(REPO),
        "working_subtree": str(RESEARCH),
        "new_output_directory": str(HERE),
    }


def main():
    mode = sys.argv[1]
    if mode == "before":
        snap = collect()
        with open(HERE / "protected_before_snapshot.json", "w") as f:
            json.dump(snap, f, indent=1, sort_keys=True)
        print(json.dumps({k: snap[k] for k in ["captured_utc", "git_branch", "git_head",
                                               "git_status_line_count", "protected_file_count"]}, indent=1))
    elif mode == "after":
        before = json.load(open(HERE / "protected_before_snapshot.json"))
        snap = collect()
        with open(HERE / "protected_after_snapshot.json", "w") as f:
            json.dump(snap, f, indent=1, sort_keys=True)
        bh, ch = before["protected_hashes"], snap["protected_hashes"]
        changed = sorted(k for k in bh if k in ch and bh[k] != ch[k])
        missing = sorted(k for k in bh if k not in ch)
        added = sorted(k for k in ch if k not in bh)
        comp = {
            "n_files_before": len(bh),
            "n_files_after": len(ch),
            "changed_files": changed,
            "missing_files": missing,
            "added_files": added,
            "all_protected_hashes_unchanged": not (changed or missing or added),
            "git_branch_before": before["git_branch"],
            "git_branch_after": snap["git_branch"],
            "git_head_before": before["git_head"],
            "git_head_after": snap["git_head"],
            "git_branch_match": before["git_branch"] == snap["git_branch"],
            "git_head_match": before["git_head"] == snap["git_head"],
            "git_status_line_count_before": before["git_status_line_count"],
            "git_status_line_count_after": snap["git_status_line_count"],
            "git_status_porcelain_v1_match": before["git_status_porcelain_v1"] == snap["git_status_porcelain_v1"],
            "git_status_after_porcelain_v1": snap["git_status_porcelain_v1"],
        }
        with open(HERE / "protected_after_comparison.json", "w") as f:
            json.dump(comp, f, indent=1)
        print(json.dumps({k: v for k, v in comp.items() if k != "git_status_after_porcelain_v1"}, indent=1))
    else:
        raise SystemExit("usage: capture_protected.py before|after")


if __name__ == "__main__":
    main()
