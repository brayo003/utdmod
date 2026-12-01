#!/usr/bin/env python3
"""Execute the Phase 4 run plan with unique directories and full provenance.

Every run directory is created once and never overwritten. The production contract is
verified by the Java runner before each run. F09/F10 use the existing fixture harnesses;
F10 runs in a temporary symlinked root so its hard-coded Phase 3 threshold-matrix path
cannot touch the real Phase 3 artifact.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
P4 = ROOT / "simulation_lab/reference/phase4"
RUNS = P4 / "runs"
LOGS = P4 / "logs"
MANIFESTS = P4 / "manifests"
CP_FILE = Path("/tmp/opencode/ref_cp.txt")

# reps, override list, class label
PLAN = {
    "F01": {
        "F01_canonical": (3, [], "CLASS_A"),
        "F01_zero_input": (3, [], "CLASS_A"),
        "F01_spread_impulses": (3, [], "CLASS_A"),
        "F01_stable_long": (1, [], "CLASS_A"),
        "F01_long_walk": (1, [], "CLASS_A"),
        "F01_recenter_only": (2, [], "CLASS_A"),
        "F01_stable_gate": (2, [], "CLASS_A"),
    },
    "F02": {
        "F02_canonical": (3, [], "CLASS_A"),
        "F02_zero_input": (3, [], "CLASS_A"),
        "F02_single_impulse_decay": (3, [], "CLASS_A"),
        "F02_clamp": (3, [], "CLASS_A"),
        "F02_clamp_strong": (2, [], "CLASS_A"),
        "F02_unloaded_boundary": (3, [], "CLASS_A"),
    },
    "F03": {
        "F03_canonical": (3, [], "CLASS_A"),
        "F03_zero_input": (3, [], "CLASS_A"),
        "F03_initial_memory": (3, [], "CLASS_A"),
        "F03_short_pulse": (3, [], "CLASS_A"),
        "F03_long_decay": (1, [], "CLASS_A"),
    },
    "F04": {
        "F04_canonical": (3, [], "CLASS_A"),
        "F04_zero_input": (3, [], "CLASS_A"),
        "F04_growth": (3, [], "CLASS_A"),
        "F04_erosion_long": (1, [], "CLASS_A"),
        "F04_saturation": (1, [], "CLASS_A"),
    },
    "F05": {
        "F05_canonical": (3, [], "CLASS_A"),
        "F05_zero_input": (3, [], "CLASS_A"),
        "F05_center_only": (3, [], "CLASS_A"),
        "F05_initial_center": (3, [], "CLASS_A"),
        "F05_persistent_center": (2, [], "CLASS_A"),
    },
    "F06": {
        "F06_canonical": (3, [], "CLASS_A"),
        "F06_zero_gradient": (3, [], "CLASS_A"),
        "F06_asymmetric": (3, [], "CLASS_A"),
        "F06_unloaded_boundary": (3, [], "CLASS_A"),
        "F06_absent_boundary": (2, [], "CLASS_A"),
        "F06_zero_neighbor": (2, [], "CLASS_A"),
    },
    "F07": {
        "F07_canonical": (3, [], "CLASS_A"),
        "F07_modal_disabled": (3, [], "CLASS_A"),
        "F07_no_aspect_inputs": (3, [], "CLASS_A"),
        "F07_single_aspect": (3, [], "CLASS_A"),
    },
    "F08": {
        "F08_canonical": (3, [], "CLASS_A"),
        "F08_zero_activity": (3, [], "CLASS_A"),
        "F08_single_hotspot": (3, [], "CLASS_A"),
        "F08_uniform": (3, [], "CLASS_A"),
    },
    "F11": {
        "F11_canonical": (3, [], "CLASS_A"),
        "F11_sustained": (3, [], "CLASS_A"),
        "F11_perturbation": (3, [], "CLASS_A"),
        "F11_long_relax": (1, [], "CLASS_A"),
        "F11_long_sustained": (1, [], "CLASS_A"),
    },
    "F12": {
        "F12_canonical": (3, [], "CLASS_A"),
        "F12_ascending_relax": (3, [], "CLASS_A"),
        "F12_descending_relax": (3, [], "CLASS_A"),
        "F12_ascending_altinit": (1, [], "CLASS_A"),
        "F12_descending_altinit": (1, [], "CLASS_A"),
    },
    "F13": {
        "F13_canonical": (3, [], "CLASS_A"),
        "F13_neutral_baseline": (3, [], "CLASS_A"),
        "F13_with_input": (3, [], "CLASS_A"),
        "F13_long_relax": (1, [], "CLASS_A"),
        "F13_long_with_input": (1, [], "CLASS_A"),
    },
    "F14": {
        "F14_baseline_classA": (3, [], "CLASS_A_BASELINE"),
        "F14_v2ActivationDecay_0.018": (3, ["v2ActivationDecay=0.018"], "CLASS_B"),
    },
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hash(path: Path, exclude=()) -> str:
    lines = []
    for p in sorted(x for x in path.rglob("*") if x.is_file()):
        if p.relative_to(path).as_posix() in exclude:
            continue
        lines.append(f"{p.relative_to(path).as_posix()}  {sha256(p)}")
    lines.sort()
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def read_props(path: Path) -> dict[str, str]:
    out = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def run(cmd: list[str], log: Path, cwd: Path = ROOT, env=None) -> int:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as f:
        f.write("COMMAND: " + " ".join(cmd) + "\n")
        f.write("CWD: " + str(cwd) + "\n\n")
        f.flush()
        proc = subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, env=env)
        f.write(f"\nEXIT: {proc.returncode}\n")
    return proc.returncode


def existing_run(dest: Path) -> bool:
    return dest.exists() and any(dest.iterdir())


def execute_config_run(family: str, arm: str, rep: int, overrides: list[str], cls: str) -> dict:
    config = P4 / "configs" / family / f"{arm}.properties"
    dest = RUNS / family / arm / f"rep{rep}"
    run_id = f"{arm}_rep{rep}"
    log = LOGS / f"{family}_{run_id}.log"
    if existing_run(dest):
        print(f"SKIP existing {dest}")
    else:
        cmd = [
            "java", "-cp", CP_FILE.read_text(encoding="utf-8").strip(),
            "com.utdmod.reference.phase4.Phase4Run",
            "--config", str(config.relative_to(ROOT)),
            "--out", str(dest.relative_to(ROOT)),
            "--run-id", run_id,
        ]
        for override in overrides:
            cmd += ["--override", override]
        code = run(cmd, log)
        if code != 0:
            raise RuntimeError(f"run failed: {run_id}; see {log}")
    info = read_props(dest / "run_info.properties")
    return {
        "run_id": run_id,
        "family": family,
        "arm": arm,
        "rep": rep,
        "class": cls,
        "config": str(config.relative_to(ROOT)),
        "config_sha256": sha256(config),
        "run_dir": str(dest.relative_to(ROOT)),
        "contract": info.get("contract.sha256", ""),
        "parameter": info.get("parameter.sha256", ""),
        "parameter_default": info.get("parameter.default.sha256", ""),
        "initial_hash": info.get("initial.hash", ""),
        "schedule_hash": info.get("schedule.hash", ""),
        "overrides": ";".join(overrides),
        "trajectory_sha256": info.get("trajectory.sha256", ""),
        "records": info.get("records", ""),
        "status": "OK" if (dest / "trajectory.csv").is_file() else "MISSING",
    }


def execute_f09(rep: int) -> dict:
    dest = RUNS / "F09" / "fixture_suite" / f"rep{rep}"
    log = LOGS / f"F09_fixture_suite_rep{rep}.log"
    if not existing_run(dest):
        cmd = [
            "java", "-cp", CP_FILE.read_text(encoding="utf-8").strip(),
            "com.utdmod.reference.phase4.Phase4Fixtures",
            "--family", "F09",
            "--out", str(dest.relative_to(ROOT)),
        ]
        code = run(cmd, log)
        if code != 0:
            raise RuntimeError(f"F09 fixture run failed; see {log}")
    info = read_props(dest / "run_info.properties")
    return {
        "run_id": f"F09_fixture_suite_rep{rep}",
        "family": "F09",
        "arm": "fixture_suite",
        "rep": rep,
        "class": "CLASS_A",
        "config": "simulation_lab/reference/fixtures/phase3/regions",
        "config_sha256": info.get("fixture.sha256", ""),
        "run_dir": str(dest.relative_to(ROOT)),
        "contract": info.get("contract.sha256", ""),
        "parameter": "",
        "parameter_default": "",
        "initial_hash": "",
        "schedule_hash": "",
        "overrides": "",
        "trajectory_sha256": tree_hash(dest, exclude=("run_info.properties",)),
        "records": info.get("comparisons", ""),
        "status": "OK" if int(info.get("failures", "1")) == 0 else "FAILED",
    }


def execute_f10(rep: int) -> dict:
    dest = RUNS / "F10" / "fixture_suite" / f"rep{rep}"
    log = LOGS / f"F10_fixture_suite_rep{rep}.log"
    if existing_run(dest):
        print(f"SKIP existing {dest}")
    else:
        temp = Path("/tmp/opencode") / f"phase4_f10_rep{rep}"
        if temp.exists():
            shutil.rmtree(temp)
        ref = temp / "simulation_lab/reference"
        ref.mkdir(parents=True)
        (temp / "src").symlink_to(ROOT / "src")
        for name in ("contract", "fixtures", "experiments", "java", "resources"):
            (ref / name).symlink_to(ROOT / "simulation_lab/reference" / name)
        outdir = ref / "reports/phase3/paths"
        outdir.mkdir(parents=True)
        cmd = [
            "java", "-Duser.dir=" + str(temp),
            "-cp", CP_FILE.read_text(encoding="utf-8").strip(),
            "com.utdmod.reference.path.PathParityHarness",
        ]
        code = run(cmd, log, cwd=temp)
        if code != 0:
            raise RuntimeError(f"F10 fixture run failed; see {log}")
        dest.mkdir(parents=True, exist_ok=True)
        for p in sorted(outdir.rglob("*")):
            if p.is_file():
                target = dest / p.relative_to(outdir)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, target)
        # Write Phase 4 provenance for the temp-root execution.
        fixtures = 0
        comparisons = 0
        failures = 0
        if (dest / "path_summary.csv").is_file():
            for line in (dest / "path_summary.csv").read_text(encoding="utf-8").splitlines()[1:]:
                parts = line.split(",")
                if len(parts) >= 3 and parts[0].strip():
                    fixtures += 1
                    comparisons += int(parts[1])
                    failures += int(parts[2])
        if (dest / "threshold_matrix.csv").is_file():
            for line in (dest / "threshold_matrix.csv").read_text(encoding="utf-8").splitlines()[1:]:
                parts = line.split(",")
                if len(parts) >= 7 and parts[0].strip():
                    comparisons += 1
                    if parts[6].strip().lower() != "true":
                        failures += 1
        contract = "2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725"
        info = [
            "runner = phase4-fixtures",
            "runner.version = phase4-fixtures-v1",
            "experiment.family = F10",
            "experiment.class = CLASS_A",
            "execution.note = temporary symlinked repo root used to keep the hard-coded Phase 3 threshold matrix out of reports/phase3",
            "contract.sha256 = " + contract,
            "stack.entries = 30",
            "reference.source.sha256 = " + tree_hash(ROOT / "simulation_lab/reference/java"),
            "fixture.dir = simulation_lab/reference/fixtures/phase3/paths",
            "fixture.sha256 = " + tree_hash(ROOT / "simulation_lab/reference/fixtures/phase3/paths"),
            f"fixtures = {fixtures}",
            f"failures = {failures}",
            f"comparisons = {comparisons}",
        ]
        (dest / "run_info.properties").write_text("\n".join(info) + "\n", encoding="utf-8")
        shutil.rmtree(temp, ignore_errors=True)
    info = read_props(dest / "run_info.properties")
    return {
        "run_id": f"F10_fixture_suite_rep{rep}",
        "family": "F10",
        "arm": "fixture_suite",
        "rep": rep,
        "class": "CLASS_A",
        "config": "simulation_lab/reference/fixtures/phase3/paths",
        "config_sha256": info.get("fixture.sha256", ""),
        "run_dir": str(dest.relative_to(ROOT)),
        "contract": info.get("contract.sha256", ""),
        "parameter": "",
        "parameter_default": "",
        "initial_hash": "",
        "schedule_hash": "",
        "overrides": "",
        "trajectory_sha256": tree_hash(dest, exclude=("run_info.properties",)),
        "records": info.get("fixtures", ""),
        "status": "OK" if int(info.get("failures", "1")) == 0 else "FAILED",
    }


def main(argv: list[str]) -> int:
    only = set(argv[1:]) if len(argv) > 1 else None
    if not CP_FILE.is_file():
        print("missing reference classpath; generate it with the printReferenceClasspath init task")
        return 2
    RUNS.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    MANIFESTS.mkdir(parents=True, exist_ok=True)

    rows = []
    for family, arms in PLAN.items():
        if only and family not in only:
            continue
        for arm, (reps, overrides, cls) in arms.items():
            for rep in range(1, reps + 1):
                print(f"RUN {family} {arm} rep{rep}")
                rows.append(execute_config_run(family, arm, rep, overrides, cls))
    if (not only or "F09" in only):
        for rep in (1, 2):
            print(f"RUN F09 fixture_suite rep{rep}")
            rows.append(execute_f09(rep))
    if (not only or "F10" in only):
        for rep in (1, 2):
            print(f"RUN F10 fixture_suite rep{rep}")
            rows.append(execute_f10(rep))

    # Append or replace the run index.
    index = MANIFESTS / "run_index.csv"
    header = [
        "run_id", "family", "arm", "rep", "class", "config", "config_sha256",
        "run_dir", "contract", "parameter", "parameter_default", "initial_hash",
        "schedule_hash", "overrides", "trajectory_sha256", "records", "status",
    ]
    existing = {}
    if index.is_file():
        for line in index.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split(",")
            if len(parts) == len(header):
                existing[parts[0]] = dict(zip(header, parts))
    for row in rows:
        existing[row["run_id"]] = row
    lines = [",".join(header)]
    for run_id in sorted(existing):
        lines.append(",".join(str(existing[run_id][h]) for h in header))
    index.write_text("\n".join(lines) + "\n", encoding="utf-8")

    bad = [r for r in rows if r["status"] != "OK"]
    print(f"runs this invocation: {len(rows)}; failures: {len(bad)}")
    for r in bad:
        print("  FAILED", r["run_id"])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
