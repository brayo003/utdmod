#!/usr/bin/env python3
"""Capture protected evidence snapshot after investigation and compare with before (read-only)."""
from __future__ import annotations
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[4]
REPO = RESEARCH.parents[2]

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    before = json.load(open(HERE / "protected_before_snapshot.json"))
    excluded = before["excluded_paths"]
    out_dir_rel = str(HERE.relative_to(RESEARCH))
    hashes = {}
    for root, dirs, files in os.walk(RESEARCH):
        rel_root = Path(root).relative_to(RESEARCH)
        # prune excluded dirs (new investigation dir, any __pycache__)
        keep_dirs = []
        for d in sorted(dirs):
            rel = str(rel_root / d) if str(rel_root) != "." else d
            if d == "__pycache__":
                continue
            if rel == out_dir_rel or rel.startswith(out_dir_rel + os.sep):
                continue
            if any(rel == e or rel.startswith(e + "/") for e in excluded if "/" in e or e.startswith("multi_agent")):
                continue
            keep_dirs.append(d)
        dirs[:] = keep_dirs
        for fn in sorted(files):
            rel = str(rel_root / fn) if str(rel_root) != "." else fn
            if rel.startswith(out_dir_rel + os.sep) or rel == out_dir_rel:
                continue
            if rel.endswith(".pyc") or fn.endswith(".pyc"):
                continue
            hashes[rel] = sha256(Path(root) / fn)
    branch = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
    head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    status = subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain=v1"], text=True)
    lines = status.splitlines()
    snap = {
        "captured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "excluded_paths": excluded,
        "git_branch": branch,
        "git_head": head,
        "git_status_line_count": len(lines),
        "git_status_porcelain_v1": status,
        "protected_file_count": len(hashes),
        "protected_hashes": dict(sorted(hashes.items())),
        "repo_root": str(REPO),
        "working_subtree": str(RESEARCH),
    }
    with open(HERE / "protected_after_snapshot.json", "w") as f:
        json.dump(snap, f, indent=1, sort_keys=True)
    bh = before["protected_hashes"]
    ch = snap["protected_hashes"]
    changed = sorted(k for k in bh if k in ch and bh[k] != ch[k])
    missing = sorted(k for k in bh if k not in ch)
    added = sorted(k for k in ch if k not in bh)
    comp = {
        "n_files_before": len(bh), "n_files_after": len(ch),
        "changed_files": changed, "missing_files": missing, "added_files": added,
        "all_protected_hashes_unchanged": (not changed and not missing and not added),
        "git_branch_before": before["git_branch"], "git_branch_after": branch,
        "git_head_before": before["git_head"], "git_head_after": head,
        "git_branch_match": before["git_branch"] == branch,
        "git_head_match": before["git_head"] == head,
        "git_status_line_count_before": before["git_status_line_count"],
        "git_status_line_count_after": len(lines),
        "git_status_porcelain_v1_match": before["git_status_porcelain_v1"] == status,
        "git_status_after_porcelain_v1": status,
    }
    with open(HERE / "protected_after_comparison.json", "w") as f:
        json.dump(comp, f, indent=1)
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in comp.items() if k != "git_status_after_porcelain_v1"}, indent=1))

if __name__ == "__main__":
    main()
