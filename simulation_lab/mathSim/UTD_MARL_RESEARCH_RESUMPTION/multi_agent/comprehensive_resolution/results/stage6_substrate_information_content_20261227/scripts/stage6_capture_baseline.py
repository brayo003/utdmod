"""Capture pre-execution baseline hashes/state without modifying any existing file.

Hashes every existing regular file under comprehensive_resolution/results except
the new Stage 6 experiment directory, plus key frozen source trees and git state.
Run once before Stage 6 execution; verify_stage6 checks against this baseline.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from stage6_common import COMP_DIR, EXPERIMENT_DIR, RAW_DIR, RES_ROOT, sha256_file, write_json

EXCLUDE_DIR = EXPERIMENT_DIR.resolve()


def git_state() -> dict:
    def run(*args):
        p = subprocess.run(["git", *args], cwd=str(RES_ROOT), capture_output=True, text=True)
        return p.stdout.rstrip("\n")
    status = run("status", "--short")
    return {
        "branch": run("branch", "--show-current"),
        "head": run("rev-parse", "HEAD"),
        "status_porcelain": status,
        "file_count": len([ln for ln in status.splitlines() if ln.strip()]),
    }


def hash_tree(root: Path, exclude_names: set[str] | None = None) -> dict:
    out = {}
    if not root.exists():
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dp = Path(dirpath)
        if exclude_names:
            dirnames[:] = [d for d in dirnames if d not in exclude_names]
        # skip python bytecode caches; they are not scientific artifacts
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in sorted(filenames):
            p = dp / fn
            if not p.is_file():
                continue
            rel = str(p.relative_to(COMP_DIR))
            out[rel] = sha256_file(p)
    return out


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results_root = COMP_DIR / "results"
    # Exclude the new experiment directory from the historical results snapshot.
    files = {}
    for dirpath, dirnames, filenames in os.walk(results_root):
        dp = Path(dirpath).resolve()
        if dp == EXCLUDE_DIR or EXCLUDE_DIR in dp.parents:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if (dp / d).resolve() != EXCLUDE_DIR]
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in sorted(filenames):
            p = dp / fn
            if p.is_file():
                files[str(p.relative_to(COMP_DIR))] = sha256_file(p)

    frozen_roots = [RES_ROOT / "scripts", RES_ROOT / "accelerated_backend",
                    RES_ROOT / "multi_agent"]
    frozen = {}
    for root in frozen_roots:
        if root.exists():
            for dirpath, dirnames, filenames in os.walk(root):
                dp = Path(dirpath).resolve()
                if dp == EXCLUDE_DIR or EXCLUDE_DIR in dp.parents:
                    dirnames[:] = []
                    continue
                dirnames[:] = [d for d in dirnames if d != "__pycache__"]
                dirnames[:] = [d for d in dirnames if (dp / d).resolve() != EXCLUDE_DIR]
                for fn in sorted(filenames):
                    p = dp / fn
                    if p.is_file():
                        frozen[str(p.relative_to(RES_ROOT))] = sha256_file(p)

    baseline = {
        "git": git_state(),
        "historical_results_file_hashes": files,
        "historical_results_file_count": len(files),
        "frozen_source_file_hashes": frozen,
        "frozen_source_file_count": len(frozen),
        "note": "Stage 6 directory itself excluded; baseline captured before Stage 6 episode execution.",
    }
    write_json(RAW_DIR / "baseline_repo_state.json", baseline)
    print("baseline git:", baseline["git"]["branch"], baseline["git"]["head"])
    print("historical results files:", len(files), "frozen source files:", len(frozen))


if __name__ == "__main__":
    main()
