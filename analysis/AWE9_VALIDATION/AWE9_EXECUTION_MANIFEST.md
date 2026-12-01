# AWE-9 Execution Manifest

## Repository baseline

- Root: `/home/lenovo/Git/new_world`.
- Branch: `main`; HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`.
- Stash count: 2.
- Project wrapper declares Gradle 8.6 in `gradle/wrapper/gradle-wrapper.properties`; validation used the already-present Gradle 8.6 distribution from the approved local cache, offline. No Gradle distribution or Minecraft files were downloaded.
- Initial status inventory: 8,657 entries in `INITIAL_GIT_STATUS.txt`.
- Final status inventory: 8,693 entries in `FINAL_GIT_STATUS.txt`; 36 new paths, no initial paths missing. Six incidental harness logger files outside this directory are disclosed in `REPOSITORY_PRESERVATION_REPORT.md`.
- AWE-8 manifest hash recorded at baseline: `086fbf89f9c172c559f8fb5abf1315f359e04d434eb106397856e9ae0df59141`; its entries reverified after work.
- AWE-7 historical manifest reverified; its evidence files were not overwritten.

## Method

- Read the authoritative AWE-9 requirements and inspected the production call paths before editing.
- Kept AWE-8 evidence intact and used its same scale workload definitions and samples/warmups. AWE-9 harness differs only in publication of the region ownership index.
- Ran Gradle 8.6 offline, Java 17.0.17, Fabric Loom 1.4.6. Full `test` task completed with 1,137 tests, zero failures/errors/skips.
- Reran AWE-7 in the existing isolated `/tmp/awe8-awe7-replay` workspace; 37 PASS, 0 FAIL, 1 NOT EXERCISED and unchanged deterministic digest.
- No Minecraft, Fabric client/server, or Minecraft world was launched or modified.

## Files changed by this execution

Production: `TensionManager.java`, `RegionManager.java`, `ChunkTensionData.java`, `SubstrateState.java`, `UTDMod.java`. New tests: `IncrementalGlobalMetricsTest.java`, `RegionMembershipIndexTest.java`. New comparison workload source: `harness/Awe9PerformanceEvidence.java`. Exact final source hashes are in `FINAL_SOURCE_HASHES.sha256`; initial hashes are in `INITIAL_SOURCE_HASHES.sha256`.

## Evidence file inventory

The AWE-9 evidence includes baseline state/status/hash records; production source audit; incremental metrics, integration scheduler, region management, spatial scaling, retention and scheduler budget reports; raw and summarized performance CSVs; exact workload and environment notes; regression report; live validation plan; acceptance matrix; final verdict; and this manifest. The checksum manifest `AWE9_MANIFEST.sha256` covers every file under this AWE-9 directory except the manifest itself.

## Limits

Some mandatory remediation domains remain incomplete. This package does not claim a successful AWE-9 gate, no-live-test performance, a hard retention bound, or complete per-tick work bounds. The final verdict is **INCOMPLETE**.
