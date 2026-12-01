# Repository Preservation — Phase A3

## Constraints honoured

- No `git reset`, `git clean`, `git stash`, `git checkout`, branch change, commit or push.
- No historical evidence directory was written.
- No Minecraft client, server, world or instance was launched or modified.
- No AWE-7, AWE-8 or AWE-9 campaign file was regenerated in place.

## Historical evidence verification

Run from the repository root after A3:

```
sha256sum -c analysis/AWE7_MANIFEST.sha256                       # exit 0
sha256sum -c analysis/AWE8_VALIDATION/AWE8_MANIFEST.sha256       # exit 0
sha256sum -c analysis/AWE9_VALIDATION/AWE9_MANIFEST.sha256       # exit 0
sha256sum -c analysis/PHASE_A1_MUTATION_BOUNDARY/PHASE_A1_MANIFEST.sha256  # exit 0
sha256sum -c analysis/PHASE_A2_INTEGRATION_EPOCH/PHASE_A2_MANIFEST.sha256  # exit 0
```

AWE-7's deterministic digest and `numerical.csv` remain byte-identical. AWE-8 remains **FAIL** and
AWE-9 remains **INCOMPLETE**; A3 does not reinterpret either verdict.

## Isolated AWE-7 workspace

The rerun used `/tmp/opencode/awe7-verify-a3` with:

- copied build files and Gradle wrapper;
- `src` symlinked to `/home/lenovo/Git/new_world/src`;
- `simulation_lab` symlinked to `/home/lenovo/Git/new_world/simulation_lab`.

All output was confined to `/tmp/opencode/awe7-verify-a3/analysis/AWE7_VALIDATION`. Copies of the
summary and numerical CSV are retained in this directory.

## Working-tree ownership

The working tree was already heavily dirty before A3. A3 claims only:

- `RegionManager.java` (modified);
- `RegionDiscoverySnapshot.java` (added);
- `RegionDiscoveryJob.java` (added);
- `RegionDiscoveryJobTest.java` (added);
- this evidence directory.

Everything else remains pre-existing work by earlier phases or unrelated changes.
