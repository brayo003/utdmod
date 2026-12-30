#!/usr/bin/env python3
"""Generate and validate corrective Phase 4 provenance without touching original Phase 4 provenance."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, Any, List

from phase4c_core import PHASE_ROOT, REPO_ROOT, sha256_file

PROVENANCE_PATH = PHASE_ROOT / "results" / "provenance.json"
PROTOCOL_SHA = "93b528098505c757afc01b4e5d0b07e9bd808eda57cd75650a66fb94f5094603"

EXPECTED_FROZEN = {
    "simulation_lab/marl_phase4/configs/phase4_protocol_frozen.json": "38a1a8277b0fa165d0dbb5d96aa380c0b1b37434bbcbf44c4fdb7a635e417d08",
    "simulation_lab/marl_phase4/results/frozen_models.json": "dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186",
    "simulation_lab/marl_phase4/results/analysis_summary.json": "26f0ad8d823f1099f25c37473af06f603b5f97ea930235e3d520b9b36fdb3f01",
    "simulation_lab/marl_phase4/results/provenance.json": "76006e4bbe516326e06d47bd9cfffb6a6622e0a8a848abc9c342c30d3e32e586",
    "simulation_lab/marl_phase4/fixtures/phase4_parity_fixtures.json": "c4b6f009627d44ba0a94014245ebea32fc28271a915340b6015be21b30d7f05c",
    "simulation_lab/marl_phase4/results/normalization.json": "8a184cb294929903a66a71393bcdda7ffa889e85ab2096f2bfcc774d685bbe1b",
    "simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.model.json": "74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a",
    "src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json": "74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a",
    "simulation_lab/marl_phase2/artifacts/phase2_B_seed2001.model.json": "cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e",
    "src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json": "cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e",
    "simulation_lab/marl_phase2/artifacts/provenance.json": "10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90",
    "simulation_lab/marl_phase2/corpus/reference_corpus.json": "f06037b166673322018faa57622f505547f881b584352533593937fc11762673",
    "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5e_prepublication_validation_20261228/checkpoints/A/receiver_seed2000_B.npz": "0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc",
    "docs/marl_phase4/PHASE4_ARCHITECTURE.md": "5b2c29852ac90e0c17bc4b67264489bea474ad8a1bb4fdf72d9b3aeddd3249d0",
    "docs/marl_phase4/PHASE4_CAUSAL_ANALYSIS.md": "e0adb6fcdd04ced34826233c6592d5375b6b4bedd973d5e3ee011a6344b07321",
    "docs/marl_phase4/PHASE4_DECISION_REPORT.md": "bc32faf5151833ee1d3b776de3573b77d746d794d0a8448bee7c8fb27e97646b",
    "docs/marl_phase4/PHASE4_EVALUATION_REPORT.md": "21183a61e67e3b4928d1aa4585db1cabe739c8ec8cf09c3d0d978deb36dc86d4",
    "docs/marl_phase4/PHASE4_EXPERIMENT_PROTOCOL.md": "9f494d6064010d9667fae441324349332aca841f4809952628f5c10c26ec5f35",
    "docs/marl_phase4/PHASE4_IMPLEMENTATION_REPORT.md": "9e5bc4343451ab3604a83e3702d2e1e9f5d58aa8ebfdcdcc1379592d6c5d7ab4",
    "docs/marl_phase4/PHASE4_OBSERVATION_ACTION_CONTRACTS.md": "c517fb84aedc96b5e98c0264b1e705e1e00bf9e86a5da86f34ecfdf0ed29122c",
    "docs/marl_phase4/PHASE4_TASK_SPECIFICATIONS.md": "9dea8cf2040733d392724b75f3e5dcdd7793db65c9abdb638b650749be3ea052",
    "docs/marl_phase4/PHASE4_TRAINING_REPORT.md": "643db7073a0f4c281e453412c9beac5ab555b08d077f2f9fc6a2ceb79d87e02e",
    "docs/marl_phase4/PHASE4_VALIDATION_REPORT.md": "c39a94bff75854d25c843d37a83a700b6590f39499beabba64b12256aa80c7d4",
}

REQUIRED_REPORTS = [
    "CORRECTIVE_BASELINE_AUDIT.md",
    "TASK_D_CONTROL_REDESIGN.md",
    "TASK_E_GEOMETRY_REDESIGN.md",
    "CORRECTIVE_EXPERIMENT_PROTOCOL.md",
    "CORRECTIVE_IMPLEMENTATION_REPORT.md",
    "CORRECTIVE_TRAINING_REPORT.md",
    "CORRECTIVE_EVALUATION_REPORT.md",
    "CORRECTIVE_CAUSAL_ANALYSIS.md",
    "CORRECTIVE_VALIDATION_REPORT.md",
    "CORRECTIVE_DECISION_REPORT.md",
]


def rel(p: Path) -> str:
    return str(p.resolve().relative_to(REPO_ROOT))


def collect_hashes(paths: List[Path]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for p in sorted(paths):
        if p.is_file() and "__pycache__" not in p.parts:
            out[rel(p)] = sha256_file(p)
    return out


def eval_summary() -> Dict[str, Any]:
    eval_root = PHASE_ROOT / "results" / "eval"
    files = collect_hashes([p for p in eval_root.rglob("*") if p.is_file()])
    lines = "\n".join(f"{k}:{v}" for k, v in sorted(files.items())) + "\n"
    aggregate = hashlib.sha256(lines.encode("utf-8")).hexdigest()
    counts: Dict[str, int] = {}
    for k in files:
        parts = Path(k).parts
        key = "/".join(parts[parts.index("eval") + 1:-1])
        counts[key] = counts.get(key, 0) + 1
    return {"file_count": len(files), "counts_by_subdir": counts,
            "aggregate_manifest_sha256": aggregate, "files": files}


def git_info() -> Dict[str, Any]:
    def run(args: List[str]) -> str:
        return subprocess.check_output(["git"] + args, cwd=str(REPO_ROOT), text=True).strip()
    return {
        "branch": run(["rev-parse", "--abbrev-ref", "HEAD"]),
        "head": run(["rev-parse", "HEAD"]),
        "status_short": run(["status", "--short"]).splitlines(),
    }


def validation_records() -> Dict[str, Any]:
    val = Path("/tmp/opencode/p4c_val")
    records: Dict[str, Any] = {}
    log_paths = {
        "original_python_tests": "py_orig.log",
        "corrective_python_tests": "py_corrective.log",
        "targeted_java_tests": "java_targeted.log",
        "full_offline_build": "java_full_build.log",
    }
    for name, fname in log_paths.items():
        p = val / fname
        exit_p = val / fname.replace(".log", ".exit")
        if p.is_file() and exit_p.is_file():
            log = p.read_text(encoding="utf-8", errors="replace")
            records[name] = {
                "log_path": str(p), "log_sha256": sha256_file(p),
                "exit_code": int(exit_p.read_text().strip()),
                "tail": [ln for ln in log.strip().splitlines()[-8:]],
            }
    return records


def build() -> Dict[str, Any]:
    hashes: Dict[str, Dict[str, str]] = {}
    hashes["java_sources"] = collect_hashes(
        [p for p in (REPO_ROOT / "src/test/java/com/utdmod/marl/phase4corrective").rglob("*") if p.is_file()])
    hashes["python_scripts"] = collect_hashes(
        [p for p in (PHASE_ROOT / "scripts").glob("*.py") if p.is_file()])
    hashes["python_tests"] = collect_hashes(
        [p for p in (PHASE_ROOT / "tests").glob("*.py") if p.is_file()])
    hashes["configs"] = collect_hashes(
        [p for p in (PHASE_ROOT / "configs").rglob("*") if p.is_file()])
    hashes["geometry"] = collect_hashes(
        [p for p in (PHASE_ROOT / "geometry").rglob("*") if p.is_file()])
    hashes["fixtures"] = collect_hashes(
        [p for p in (PHASE_ROOT / "fixtures").rglob("*") if p.is_file()])
    hashes["models"] = collect_hashes(
        [p for p in (PHASE_ROOT / "results" / "checkpoints").glob("*.json")])
    hashes["model_manifest_and_logs"] = collect_hashes([
        PHASE_ROOT / "results" / "frozen_models.json",
        PHASE_ROOT / "results" / "normalization.json",
        PHASE_ROOT / "results" / "train_stdout.log",
        PHASE_ROOT / "results" / "eval_stdout.log",
        PHASE_ROOT / "results" / "baseline_working_tree_status.txt",
    ] + [p for p in (PHASE_ROOT / "results" / "train").glob("*") if p.is_file()])
    hashes["reports"] = collect_hashes(
        [Path(REPO_ROOT) / "docs" / "marl_phase4_corrective" / r for r in REQUIRED_REPORTS])
    hashes["evidence"] = collect_hashes([
        PHASE_ROOT / "results" / "analysis_summary.json",
        PHASE_ROOT / "results" / "eval" / "eval_run_manifest.json",
        PHASE_ROOT / "results" / "reuse_diagnostic" / "phase4_task_e_on_corrective_geometry.json",
    ])
    hashes["existing_build_gradle"] = {
        "build.gradle": sha256_file(REPO_ROOT / "build.gradle"),
    }
    eval_info = eval_summary()
    frozen = {}
    for path, expected in EXPECTED_FROZEN.items():
        actual = sha256_file(REPO_ROOT / path)
        frozen[path] = {"expected": expected, "actual": actual, "matches": actual == expected}
    doc = {
        "schema": "utd-phase4-corrective-provenance-v1",
        "phase": "4-corrective",
        "implementation_version": "utd-marl-phase4-corrective-v1",
        "protocol_id": "utd-marl-phase4-corrective-protocol-v1",
        "created_epoch": int(time.time()),
        "git": git_info(),
        "protocol_config": {
            "path": rel(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json"),
            "expected_sha256": PROTOCOL_SHA,
            "actual_sha256": sha256_file(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json"),
            "matches": sha256_file(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json") == PROTOCOL_SHA,
        },
        "hashes": hashes,
        "evaluation": eval_info,
        "frozen_artifact_verification": frozen,
        "frozen_all_match": all(v["matches"] for v in frozen.values()),
        "validation_commands": validation_records(),
        "required_reports": REQUIRED_REPORTS,
    }
    assert doc["protocol_config"]["matches"], "protocol hash mismatch"
    assert doc["frozen_all_match"], "frozen artifact mismatch"
    assert len(hashes["models"]) == 10
    assert len(hashes["reports"]) == 10
    return doc


def validate(path: Path = PROVENANCE_PATH) -> Dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: List[str] = []
    checked = 0
    for group, mapping in data["hashes"].items():
        for rel_path, expected in mapping.items():
            p = REPO_ROOT / rel_path
            if not p.is_file():
                errors.append(f"missing {rel_path}")
                continue
            actual = sha256_file(p)
            checked += 1
            if actual != expected:
                errors.append(f"hash mismatch {rel_path}: {actual} != {expected}")
    for rel_path, v in data["frozen_artifact_verification"].items():
        p = REPO_ROOT / rel_path
        if not p.is_file():
            errors.append(f"missing frozen {rel_path}")
            continue
        actual = sha256_file(p)
        if actual != v["expected"]:
            errors.append(f"frozen changed {rel_path}: {actual} != {v['expected']}")
        checked += 1
    proto = sha256_file(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json")
    if proto != PROTOCOL_SHA:
        errors.append(f"protocol changed: {proto}")
    # Recompute eval aggregate.
    ev = eval_summary()
    if ev["file_count"] != data["evaluation"]["file_count"] or \
            ev["aggregate_manifest_sha256"] != data["evaluation"]["aggregate_manifest_sha256"]:
        errors.append("eval aggregate mismatch")
    checked += ev["file_count"]
    result = {
        "valid": not errors,
        "files_checked": checked,
        "errors": errors,
        "provenance_path": rel(path),
        "provenance_sha256": sha256_file(path),
    }
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    args = ap.parse_args()
    if args.validate:
        res = validate()
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["valid"] else 1)
    doc = build()
    PROVENANCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROVENANCE_PATH.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"[provenance] wrote {PROVENANCE_PATH} sha256={sha256_file(PROVENANCE_PATH)}")
    res = validate()
    print(f"[provenance] validation valid={res['valid']} checked={res['files_checked']} errors={len(res['errors'])}")
    if not res["valid"]:
        print("\n".join(res["errors"]))
        sys.exit(1)


if __name__ == "__main__":
    main()
