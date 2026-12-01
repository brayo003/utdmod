# Repository Preservation — Phase A4

## Constraints honoured

- No `git reset`, `git clean`, `git stash`, `git checkout`, `git restore`, branch change, commit or
  push.
- No historical evidence directory was written.
- No Minecraft client, server, world or instance was launched or modified.
- No AWE-7, AWE-8 or AWE-9 campaign file was regenerated in place.
- No coefficient or simulation-semantics change beyond the explicitly approved A4 selection
  semantic change.

## Historical evidence verification

Run from the repository root after A4:

```
analysis/AWE7_MANIFEST.sha256                                    -> 25 OK, 0 bad
analysis/AWE8_VALIDATION/AWE8_MANIFEST.sha256                    -> 22 OK, 0 bad
analysis/AWE9_VALIDATION/AWE9_MANIFEST.sha256                    -> 29 OK, 0 bad
analysis/PHASE_A1_MUTATION_BOUNDARY/PHASE_A1_MANIFEST.sha256     -> 12 OK, 0 bad
analysis/PHASE_A2_INTEGRATION_EPOCH/PHASE_A2_MANIFEST.sha256     -> 14 OK, 0 bad
analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/PHASE_A3_MANIFEST.sha256 -> 11 OK, 0 bad
```

AWE-7's deterministic digest and `numerical.csv` remain byte-identical. AWE-8 remains **FAIL** and
AWE-9 remains **INCOMPLETE**; A4 does not reinterpret either verdict.

## Isolated AWE-7 workspace

The rerun used `/tmp/opencode/awe7-verify-a4` with:

- copied build files and Gradle wrapper;
- `src` symlinked to `/home/lenovo/Git/new_world/src`;
- `simulation_lab` symlinked to `/home/lenovo/Git/new_world/simulation_lab`.

All output was confined to `/tmp/opencode/awe7-verify-a4/analysis/AWE7_VALIDATION`. Copies of the
summary and numerical CSV are retained in this directory.

## Working-tree ownership

The working tree was already heavily dirty before A4. A4 claims only:

- `RegionEcologyManager.java` (modified);
- `Region.java` (modified);
- `RegionSelectionCursor.java` (added);
- `RegionSelectionCursorTest.java` (added);
- this evidence directory.

Everything else remains pre-existing work by earlier phases or unrelated changes.
