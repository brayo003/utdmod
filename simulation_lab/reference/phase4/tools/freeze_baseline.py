#!/usr/bin/env python3
"""Create the immutable Phase 4 baseline record.

This script only reads repository state and writes under
simulation_lab/reference/phase4/baseline/. It never modifies production source,
Phase 1-3 artifacts, or build.gradle.
"""
from __future__ import annotations

import hashlib
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = ROOT / "simulation_lab/reference/phase4/baseline"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str]) -> str:
    return subprocess.run(
        cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ).stdout.strip()


def files_under(path: Path) -> list[Path]:
    if not path.exists():
        return []
    return sorted(p for p in path.rglob("*") if p.is_file())


def hash_lines(paths: list[Path], base: Path = ROOT) -> list[str]:
    lines = []
    for p in paths:
        lines.append(f"{sha256(p)}  {p.relative_to(base).as_posix()}")
    return sorted(lines, key=lambda s: s.split("  ", 1)[1])


def tree_hash(path: Path) -> str:
    """Match Phase4Run.hashTree: sorted 'relative  contenthash' lines."""
    lines = []
    for p in files_under(path):
        rel = p.relative_to(path).as_posix()
        lines.append(f"{rel}  {sha256(p)}")
    lines.sort()
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def write(name: str, text: str) -> None:
    (BASE / name).write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def main() -> int:
    BASE.mkdir(parents=True, exist_ok=True)

    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    head = run(["git", "rev-parse", "HEAD"])
    porcelain = run(["git", "status", "--porcelain=v1"])
    entries = len([line for line in porcelain.splitlines() if line.strip()])
    write(
        "git_revision.txt",
        "\n".join(
            [
                f"branch = {branch}",
                f"head = {head}",
                f"porcelain.entry.count = {entries}",
                f"git.version = {run(['git', '--version'])}",
            ]
        ),
    )
    write("git_status_porcelain.txt", porcelain)
    write("git_diff_stat.txt", run(["git", "diff", "--stat"]))
    write("git_tracked_changes.txt", run(["git", "diff", "--name-status"]))

    contract_manifest = ROOT / "simulation_lab/reference/contract/source_hashes.txt"
    write(
        "hashes_build_and_contract.txt",
        "\n".join(
            [
                f"{sha256(ROOT / 'build.gradle')}  build.gradle",
                f"{sha256(contract_manifest)}  simulation_lab/reference/contract/source_hashes.txt",
            ]
        ),
    )

    contract_lines = [
        line
        for line in contract_manifest.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    write("production_source_hashes.txt", "\n".join(contract_lines))
    # Verify every pinned production source without writing anything.
    mismatches = []
    for line in contract_lines:
        expected, rel = line.split("  ", 1)
        target = ROOT / rel
        actual = sha256(target) if target.is_file() else "MISSING"
        if actual != expected:
            mismatches.append(f"MISMATCH {rel} expected={expected} actual={actual}")
    write(
        "production_source_verification.txt",
        "\n".join(
            [
                f"entries = {len(contract_lines)}",
                f"mismatches = {len(mismatches)}",
                *mismatches,
            ]
        ),
    )

    reference_paths = files_under(ROOT / "simulation_lab/reference/java") + files_under(
        ROOT / "simulation_lab/reference/resources"
    )
    write("reference_source_hashes.txt", "\n".join(hash_lines(reference_paths)))
    write(
        "reference_tree_hashes.txt",
        "\n".join(
            [
                "algorithm = sha256 of sorted 'relative-path  sha256' lines",
                f"simulation_lab/reference/java = {tree_hash(ROOT / 'simulation_lab/reference/java')}",
                f"simulation_lab/reference/resources = {tree_hash(ROOT / 'simulation_lab/reference/resources')}",
            ]
        ),
    )

    write(
        "framework_versions.txt",
        "\n".join(
            [
                "experiment.framework.version = phase3-framework-v1",
                "phase4.runner.version = phase4-runner-v1",
                "phase4.fixtures.version = phase4-fixtures-v1",
                "gradle.wrapper.version = 8.6",
                f"phase4.init.script.sha256 = {sha256(ROOT / 'simulation_lab/reference/phase4/tools/phase4.init.gradle')}",
            ]
        ),
    )

    spec_paths = []
    for fam in sorted((ROOT / "simulation_lab/reference/experiments").iterdir()):
        if fam.is_dir() and fam.name.startswith("F"):
            spec_paths.extend(files_under(fam))
    write("experiment_spec_hashes.txt", "\n".join(hash_lines(spec_paths)))

    p1p2 = []
    for rel in [
        "simulation_lab/reference/reports/phase1_smoke",
        "simulation_lab/reference/reports/phase1_selftest",
        "simulation_lab/reference/reports/phase2/golden",
        "simulation_lab/reference/fixtures/phase2",
    ]:
        p1p2.extend(files_under(ROOT / rel))
    p1p2.extend(files_under(ROOT / "simulation_lab/reference/fixtures"))
    # Remove duplicate entries (fixtures root overlaps phase2).
    p1p2 = sorted(set(p1p2))
    write("phase1_phase2_golden_hashes.txt", "\n".join(hash_lines(p1p2)))

    p3 = []
    for rel in [
        "simulation_lab/reference/fixtures/phase3",
        "simulation_lab/reference/reports/phase3",
    ]:
        p3.extend(files_under(ROOT / rel))
    for rel in [
        "simulation_lab/reference/reports/PHASE_1_IMPLEMENTATION_REPORT.md",
        "simulation_lab/reference/reports/PHASE_2_FIDELITY_REPORT.md",
        "simulation_lab/reference/reports/PHASE_3_READINESS_REPORT.md",
        "simulation_lab/reference/VERIFICATION_REPORT.md",
        "simulation_lab/reference/EQUATION_FIDELITY_MATRIX.md",
        "simulation_lab/reference/IMPLEMENTATION_STATUS.md",
        "simulation_lab/reference/PRODUCTION_CONTRACT.md",
        "simulation_lab/reference/HEADLESS_RUNNER_DESIGN.md",
    ]:
        p3.append(ROOT / rel)
    write("phase3_fixture_and_report_hashes.txt", "\n".join(hash_lines(p3)))

    env = []
    for label, cmd in [
        ("java.version", ["java", "-version"]),
        ("javac.version", ["javac", "-version"]),
        ("gradle.version", [str(ROOT / "gradlew"), "--version"]),
        ("uname", ["uname", "-a"]),
        ("nproc", ["nproc"]),
        ("memory", ["free", "-h"]),
        ("locale", ["locale"]),
        ("python.version", [sys.executable, "--version"]),
    ]:
        # java -version writes to stderr; capture both streams for the record.
        proc = subprocess.run(
            cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        env.append(f"## {label}\n{proc.stdout.strip()}")
    env.append(f"## pwd\n{ROOT}")
    env.append(f"## user\n{run(['id', '-un'])}")
    env.append(f"## hostname\n{platform.node()}")
    write("environment.txt", "\n\n".join(env))

    write(
        "runner_environment.txt",
        "\n".join(
            [
                "runner = com.utdmod.reference.ReferenceMain (Phase 1-3) and Phase 4 wrappers",
                "reference.config.runner = com.utdmod.reference.phase4.Phase4Run",
                "reference.fixture.runner = com.utdmod.reference.phase4.Phase4Fixtures",
                "phase3.recheck.runner = com.utdmod.reference.phase4.Phase3Recheck",
                "invocation = ./gradlew -I simulation_lab/reference/phase4/tools/phase4.init.gradle phase4Exec -Pphase4Main=<class> -Pphase4Args=\"<args>\"",
                "config.run.example = --config simulation_lab/reference/phase4/configs/F01/<arm>.properties --out simulation_lab/reference/phase4/runs/F01/<arm>/rep1",
                "fixture.run.example = --family F09 --out simulation_lab/reference/phase4/runs/F09/fixture_suite/rep1",
                "classpath.source = Gradle sourceSets.reference.runtimeClasspath",
                "integration.cadence = every 5 server ticks; dt = 0.25 s",
                "region.refresh.cadence = every 20 ticks (hook counted)",
                "diagnostics.cadence = every 200 ticks (hook counted)",
                "trajectory.deterministic = yes; generated.at.utc is isolated in run_info.properties",
                "working.directory = repository root",
                "java.required = 17",
                "gradle.required = 8.6 (wrapper)",
            ]
        ),
    )

    write(
        "README.md",
        """# Phase 4 frozen baseline

This directory is the immutable Phase 4 baseline required by the authorization.
It was created before any F01-F14 scientific experiment was executed.

## Captured items

1. Git branch and HEAD: `git_revision.txt`.
2. Full porcelain status and entry count: `git_status_porcelain.txt`, `git_revision.txt`.
3. Root `build.gradle` SHA-256: `hashes_build_and_contract.txt`.
4. Production contract manifest SHA-256: `hashes_build_and_contract.txt`.
5. All 30 production source hashes and verification: `production_source_hashes.txt`,
   `production_source_verification.txt`.
6. Reference implementation source hashes and tree hashes: `reference_source_hashes.txt`,
   `reference_tree_hashes.txt`.
7. Parameter snapshot and production-default parameter hash: `parameters.txt`,
   `parameter.sha256`, `baseline_info.properties`.
8. Framework versions: `framework_versions.txt`.
9. F01-F14 specification hashes: `experiment_spec_hashes.txt`.
10. Phase 1 and Phase 2 golden output hashes: `phase1_phase2_golden_hashes.txt`.
11. Phase 3 fixture and report hashes: `phase3_fixture_and_report_hashes.txt`.
12. Java runtime and Gradle version: `environment.txt`.
13. Reference runner execution environment: `runner_environment.txt`.

## Integrity

`BASELINE_MANIFEST.sha256` lists every baseline file except itself. Verify with
`sha256sum -c BASELINE_MANIFEST.sha256` from this directory.

The baseline is read-only after freezing. Phase 4 run provenance is written under
`phase4/manifests/` and `phase4/runs/`; the baseline is never refreshed implicitly.
If any recorded production or reference hash changes during Phase 4, the affected
experiments must stop and the discrepancy must be reported.
""",
    )

    # Manifest over every baseline file except itself, written last.
    manifest_path = BASE / "BASELINE_MANIFEST.sha256"
    baseline_files = [p for p in files_under(BASE) if p != manifest_path]
    manifest_path.write_text(
        "\n".join(hash_lines(baseline_files, BASE)) + "\n", encoding="utf-8"
    )
    print(f"baseline files: {len(baseline_files) + 1}")
    print(f"porcelain entries: {entries}")
    print(f"parameter hash: {(BASE / 'parameter.sha256').read_text().split()[0]}")
    print(f"baseline manifest: {sha256(manifest_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
