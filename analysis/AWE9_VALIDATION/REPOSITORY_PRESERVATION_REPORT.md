# AWE-9 Repository Preservation Record

## AWE-9 starting state

- Root: `/home/lenovo/Git/new_world`
- Branch: `main`
- HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`
- Stashes: 2
- Initial `git status --short --untracked-files=all`: 8,657 paths, saved as `INITIAL_GIT_STATUS.txt` before source inspection.
- AWE-8 evidence inventory: `AWE8_EVIDENCE_INVENTORY.txt`; its existing manifest verified before audit and remains unchanged.
- Relevant production source hashes: `INITIAL_SOURCE_HASHES.sha256`.

## Historical AWE-8 discrepancy reconstruction

The available AWE-8 initial snapshot is `/tmp/awe8-initial-status.txt` and its final snapshot is `/tmp/awe8-final-status-all.txt`. Path comparison confirms:

- 171 initial-only paths: 169 files below `assets/mob-ai-tweaks-1.6.4-1.20.4/`, plus `assets/mob-ai-tweaks-1.6.4-1.20.4.jar` and `assets/the-spell-library-1.0.8.jar`.
- 50 final-only paths: 23 below `analysis/AWE8_VALIDATION/` (the AWE-8 evidence), and 27 extracted files below `assets/mobawareness-1.20.4-fabric-1.0.0/`.

The status records establish which paths were present in each snapshot, not who or what changed them. They do not establish whether these were generated build artifacts, external extraction, concurrent user work, or another process. The asset changes are therefore **unexplained and protected**. No restoration, deletion, overwrite, or inspection that modifies these paths was attempted.

## AWE-9 audit-state comparison at initial audit completion

At the initial audit checkpoint, the status differed from the starting baseline by four new audit paths. This was a checkpoint, not the final task state.

## Final AWE-9 state delta

This task intentionally modified the following production files: `src/main/java/com/utdmod/core/RegionManager.java`, `src/main/java/com/utdmod/core/TensionManager.java`, `src/main/java/com/utdmod/tension/ChunkTensionData.java`, `src/main/java/com/utdmod/tension/SubstrateState.java`, and `src/main/java/com/utdmod/UTDMod.java`. It added `src/test/java/com/utdmod/core/IncrementalGlobalMetricsTest.java`; the earlier indexed-lookup test is also part of the AWE-9 validation. New benchmark source and all new AWE-9 evidence are contained under this directory. Gradle also refreshed ignored/generated compilation outputs already present as dirty at task start.

The initial working tree had 8,657 status entries and extensive existing modifications/deletions/untracked artifacts. Those were not cleaned, restored, moved or deleted. The AWE-8 manifest hash remains `086fbf89f9c172c559f8fb5abf1315f359e04d434eb106397856e9ae0df59141`; all AWE-8 entries were verified after testing. The AWE-7 manifest also verified. The AWE-7 replay wrote only to `/tmp/awe8-awe7-replay`; the AWE-9 performance run wrote only under `analysis/AWE9_VALIDATION/performance`. No Minecraft instance/world or asset/mod file was touched.

The final porcelain inventory has 8,693 entries: 36 new paths relative to the initial snapshot and no initially-listed path missing. These consist of AWE-9 reports/raw CSVs, two AWE-9 tests, and six timestamped logger outputs created as side effects by the AWE-7/AWE-9 harness execution. The latter are outside the AWE-9 evidence directory under the repository's existing `logs/utd_experiments/` and `utd_logs/semantic_telemetry/` conventions; two experiment JSONL files are approximately 183 MB each. They are disclosed here and were left in place. Status comparison cannot identify content edits to already-dirty paths by status code alone, so `FINAL_SOURCE_HASHES.sha256` records final hashes and the initial hash file permits direct comparison. Production changes were limited to the five files listed above; no asset, mod or world files were changed.
