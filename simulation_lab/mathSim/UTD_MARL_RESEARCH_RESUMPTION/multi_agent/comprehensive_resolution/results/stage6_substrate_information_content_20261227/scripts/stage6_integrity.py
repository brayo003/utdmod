"""Stage 6 integrity verification and final integrity manifest.

Verifies:
  * git branch/HEAD unchanged since pre-execution baseline;
  * pre-existing modified/untracked repo state preserved; only the new Stage 6
    directory added;
  * every pre-existing file under comprehensive_resolution/results and every
    frozen source file (scripts/, accelerated_backend/, multi_agent/) matches
    its baseline SHA-256;
  * all required Stage 6 deliverables exist (and are non-empty JSON/valid files);
  * writes integrity_manifest.json with SHA-256 of every file in the Stage 6
    directory excluding integrity_manifest.json itself, then immediately
    re-hashes and verifies the manifest.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from stage6_common import (
    COMP_DIR, EXPERIMENT_DIR, RAW_DIR, RES_ROOT, sha256_file, read_json, write_json,
)

REQUIRED_FILES = [
    "README.md",
    "source_inventory.json",
    "experiment_manifest.json",
    "production_results.json",
    "persistence_results.json",
    "dataset_manifest.json",
    "decoder_results.json",
    "ablation_results.json",
    "scrambling_results.json",
    "permutation_results.json",
    "statistical_analysis.json",
    "integrity_manifest.json",
    "FINAL_REPORT.md",
]
REQUIRED_DIRS = ["raw_results", "scripts", "tests"]


def _git(*args: str) -> str:
    p = subprocess.run(["git", *args], cwd=str(RES_ROOT), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr}")
    return p.stdout.rstrip("\n")


def _tree_hashes(root: Path, exclude_dir: Path | None = None) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dp = Path(dirpath).resolve()
        if exclude_dir is not None and (dp == exclude_dir or exclude_dir in dp.parents):
            dirnames[:] = []
            continue
        if exclude_dir is not None:
            dirnames[:] = [d for d in dirnames if (dp / d).resolve() != exclude_dir]
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in sorted(filenames):
            p = dp / fn
            if p.is_file():
                out[str(p.relative_to(COMP_DIR if root.is_relative_to(COMP_DIR) else RES_ROOT))] = sha256_file(p)
    return out


def main() -> None:
    baseline = read_json(RAW_DIR / "baseline_repo_state.json")
    checks: List[Dict[str, Any]] = []
    failures: List[str] = []

    def check(name: str, ok: bool, detail: Any = None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(name)

    # ---- git state ----
    branch = _git("branch", "--show-current")
    head = _git("rev-parse", "HEAD")
    status = _git("status", "--short")
    base_git = baseline["git"]
    check("git_branch_unchanged", branch == base_git["branch"], {"now": branch, "baseline": base_git["branch"]})
    check("git_head_unchanged", head == base_git["head"], {"now": head, "baseline": base_git["head"]})

    # Compare porcelain entries: baseline lines preserved, plus exactly the new stage6 dir line.
    base_lines = set(ln for ln in base_git["status_porcelain"].splitlines() if ln.strip())
    now_lines = set(ln for ln in status.splitlines() if ln.strip())
    stage6_rel = str(EXPERIMENT_DIR.resolve().relative_to(Path(_git("rev-parse", "--show-toplevel"))))
    expected_new = "?? " + stage6_rel + "/"
    # git may list the new dir without trailing slash
    extra = {ln for ln in (now_lines - base_lines)}
    extra_ok = all(ln.rstrip("/") == expected_new.rstrip("/") or ln == expected_new for ln in extra)
    check("git_no_preexisting_status_changed", base_lines.issubset(now_lines),
          {"removed_or_changed": sorted(base_lines - now_lines)})
    check("git_only_new_stage6_dir_added", extra_ok and len(extra) <= 1,
          {"extra": sorted(extra), "expected": expected_new})

    # ---- historical results + frozen source hashes ----
    base_hist = baseline["historical_results_file_hashes"]
    now_hist = _tree_hashes(COMP_DIR / "results", exclude_dir=EXPERIMENT_DIR.resolve())
    changed_hist = [k for k, v in base_hist.items() if now_hist.get(k) != v]
    added_hist = [k for k in now_hist if k not in base_hist]
    check("historical_results_files_unchanged", not changed_hist and not added_hist,
          {"changed": changed_hist[:20], "added": added_hist[:20],
           "baseline_count": len(base_hist), "now_count": len(now_hist)})

    base_frozen = baseline["frozen_source_file_hashes"]
    now_frozen: Dict[str, str] = {}
    for root_name in ("scripts", "accelerated_backend", "multi_agent"):
        root = RES_ROOT / root_name
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dp = Path(dirpath).resolve()
            if dp == EXPERIMENT_DIR.resolve() or EXPERIMENT_DIR.resolve() in dp.parents:
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames if d != "__pycache__" and (dp / d).resolve() != EXPERIMENT_DIR.resolve()]
            for fn in sorted(filenames):
                p = dp / fn
                if p.is_file():
                    now_frozen[str(p.relative_to(RES_ROOT))] = sha256_file(p)
    changed_frozen = [k for k, v in base_frozen.items() if now_frozen.get(k) != v]
    added_frozen = [k for k in now_frozen if k not in base_frozen]
    check("frozen_sources_unchanged", not changed_frozen and not added_frozen,
          {"changed": changed_frozen[:20], "added": added_frozen[:20],
           "baseline_count": len(base_frozen), "now_count": len(now_frozen)})

    # ---- required deliverables (integrity_manifest.json is written below) ----
    pre_manifest_required = [f for f in REQUIRED_FILES if f != "integrity_manifest.json"]
    missing_files = [f for f in pre_manifest_required if not (EXPERIMENT_DIR / f).exists()]
    missing_dirs = [d for d in REQUIRED_DIRS if not (EXPERIMENT_DIR / d).is_dir()]
    check("required_deliverables_present", not missing_files and not missing_dirs,
          {"missing_files": missing_files, "missing_dirs": missing_dirs})
    empty_files = [f for f in pre_manifest_required
                   if (EXPERIMENT_DIR / f).exists() and (EXPERIMENT_DIR / f).stat().st_size == 0]
    check("required_deliverables_nonempty", not empty_files, empty_files)
    json_files = [f for f in REQUIRED_FILES if f.endswith(".json")]
    bad_json = []
    for f in json_files:
        p = EXPERIMENT_DIR / f
        if p.exists():
            try:
                read_json(p)
            except Exception as exc:
                bad_json.append({"file": f, "error": repr(exc)})
    check("required_json_parseable", not bad_json, bad_json)

    # Raw episode files: 144 npz + 144 json
    raw_npz = list((RAW_DIR / "episodes").glob("*.npz"))
    raw_json = list((RAW_DIR / "episodes").glob("*.json"))
    check("raw_episode_files_complete", len(raw_npz) == 144 and len(raw_json) == 144,
          {"npz": len(raw_npz), "json": len(raw_json)})

    # ---- write integrity manifest over every Stage 6 file (excluding manifest itself) ----
    manifest_path = EXPERIMENT_DIR / "integrity_manifest.json"
    files = {}
    for dirpath, dirnames, filenames in os.walk(EXPERIMENT_DIR):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            if p.resolve() == manifest_path.resolve():
                continue
            if p.is_file():
                files[str(p.relative_to(EXPERIMENT_DIR))] = {
                    "sha256": sha256_file(p),
                    "bytes": p.stat().st_size,
                }
    manifest = {
        "artifact": "stage6_integrity_manifest",
        "experiment_id": EXPERIMENT_DIR.name,
        "algo": "sha256",
        "excluded": ["integrity_manifest.json"],
        "file_count": len(files),
        "files": files,
        "pre_execution_baseline": {
            "git_branch": base_git["branch"],
            "git_head": base_git["head"],
            "historical_results_file_count": baseline["historical_results_file_count"],
            "frozen_source_file_count": baseline["frozen_source_file_count"],
        },
        "integrity_checks_before_manifest": {
            "checks_total": len(checks),
            "checks_passed": sum(1 for c in checks if c["ok"]),
            "checks_failed": sum(1 for c in checks if not c["ok"]),
            "failures": failures,
        },
    }
    write_json(manifest_path, manifest)

    # immediately re-verify manifest hashes
    reread = read_json(manifest_path)
    mismatches = []
    for rel, meta in reread["files"].items():
        p = EXPERIMENT_DIR / rel
        if not p.exists() or sha256_file(p) != meta["sha256"]:
            mismatches.append(rel)
    check("integrity_manifest_written_nonempty",
          manifest_path.is_file() and manifest_path.stat().st_size > 0,
          {"exists": manifest_path.is_file(),
           "bytes": manifest_path.stat().st_size if manifest_path.is_file() else 0})
    check("integrity_manifest_self_verifies", not mismatches, mismatches[:20])
    check("integrity_pre_checks_all_passed", not failures, failures)

    print("integrity checks:", sum(1 for c in checks if c["ok"]), "/", len(checks),
          "failures:", failures, "manifest files:", manifest["file_count"],
          "self_verify_mismatches:", mismatches)
    if failures or mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
