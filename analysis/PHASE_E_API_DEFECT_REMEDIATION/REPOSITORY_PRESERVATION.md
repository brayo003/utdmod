# Repository Preservation — Phase E

## Constraints honoured

- No `git reset`, `git clean`, `git stash`, `git checkout`, `git restore`, branch change, commit or
  push.
- No historical evidence directory was written.
- No Minecraft client, server, world or instance was launched or modified.
- No AWE-7, AWE-8 or AWE-9 campaign file was regenerated in place.
- No coefficient or simulation-semantics change.
- No reference-contract refresh (a separately authorized action).

## Historical evidence verification

Run from the repository root after Phase E (manifest entries resolved relative to the repository
root, the manifest directory, or the manifest directory basename):

```
analysis/AWE7_MANIFEST.sha256                                                  -> 25 OK, 0 bad
analysis/AWE8_VALIDATION/AWE8_MANIFEST.sha256                                  -> 22 OK, 0 bad
analysis/AWE9_VALIDATION/AWE9_MANIFEST.sha256                                  -> 29 OK, 0 bad
analysis/PHASE_A1_MUTATION_BOUNDARY/PHASE_A1_MANIFEST.sha256                   -> 12 OK, 0 bad
analysis/PHASE_A2_INTEGRATION_EPOCH/PHASE_A2_MANIFEST.sha256                   -> 14 OK, 0 bad
analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/PHASE_A3_MANIFEST.sha256       -> 11 OK, 0 bad
analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/PHASE_A4_MANIFEST.sha256           -> 10 OK, 0 bad
```

AWE-7's deterministic digest and `numerical.csv`/`SUMMARY.txt` remain byte-identical. AWE-8 remains
**FAIL** and AWE-9 remains **INCOMPLETE**; Phase E does not reinterpret either verdict.

## Post-source pins

```
analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256               -> 10/10 OK
analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/POST_A4_SOURCE_HASHES.sha256       -> 4/4 OK
analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/POST_A3_SOURCE_HASHES.sha256   -> 3/4 OK
   (RegionManager.java differs: Phase E D2 changed it; the A3 evidence file is unmodified)
```

## Isolated AWE-7 workspace

The rerun used `/tmp/opencode/awe7-verify-e` with:

- copied build files and Gradle wrapper;
- `src` symlinked to `/home/lenovo/Git/new_world/src`;
- `simulation_lab` symlinked to `/home/lenovo/Git/new_world/simulation_lab`.

All output was confined to `/tmp/opencode/awe7-verify-e/analysis/AWE7_VALIDATION`. Copies of the
summary and numerical CSV are retained in this directory.

## Working-tree ownership

The working tree was already heavily dirty before Phase E. Phase E claims only the files listed in
`DELTA_ACCOUNTING.md` plus this evidence directory. Everything else remains pre-existing work by
earlier phases or unrelated changes.
