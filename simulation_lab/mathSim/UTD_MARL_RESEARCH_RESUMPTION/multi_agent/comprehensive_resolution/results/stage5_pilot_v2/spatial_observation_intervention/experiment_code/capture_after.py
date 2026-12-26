"""Capture protected state after the spatial observation intervention completes.

Mirrors capture_before.py exactly: same scope root, same exclusion of only this
new experiment directory (plus __pycache__ and *.pyc), same Git state fields.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
RESEARCH_ROOT = OUT.parents[4]
REPO = RESEARCH_ROOT.parents[2]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot() -> dict:
    files = {}
    for root, dirs, names in os.walk(RESEARCH_ROOT):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        root_p = Path(root)
        if root_p == OUT or OUT in root_p.parents:
            continue
        for n in sorted(names):
            if n.endswith(".pyc"):
                continue
            p = root_p / n
            if p == OUT or OUT in p.parents:
                continue
            files[str(p.relative_to(RESEARCH_ROOT))] = {
                "sha256": sha256_file(p),
                "size": p.stat().st_size,
            }
    return {
        "scope_root": str(RESEARCH_ROOT),
        "excluded": [str(OUT.relative_to(RESEARCH_ROOT)), "__pycache__", "*.pyc"],
        "file_count": len(files),
        "files": files,
    }


def git_state() -> dict:
    def run(args):
        return subprocess.check_output(args, cwd=str(REPO), text=True).strip("\n")

    return {
        "branch": run(["git", "branch", "--show-current"]),
        "head": run(["git", "rev-parse", "HEAD"]),
        "porcelain": run(["git", "status", "--porcelain=v1"]).splitlines(),
    }


if __name__ == "__main__":
    snap = snapshot()
    git = git_state()
    raw = OUT / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    dst = raw / "protected_after_snapshot.json"
    dst.write_text(json.dumps({"git_after": git, **snap}, indent=2) + "\n")
    print(json.dumps({
        "file_count": snap["file_count"],
        "git_branch": git["branch"],
        "git_head": git["head"],
        "porcelain_lines": len(git["porcelain"]),
    }))
