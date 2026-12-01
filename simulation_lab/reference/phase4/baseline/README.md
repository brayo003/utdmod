# Phase 4 frozen baseline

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
