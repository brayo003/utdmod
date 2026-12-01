# Repository Preservation — Phase G

## Constraints honoured

- No `git reset`, `git clean`, `git stash`, `git checkout`, `git restore`, branch change, commit or
  push.
- No historical evidence directory was written.
- No Minecraft client, server, world or instance was launched or modified.
- No AWE-7, AWE-8 or AWE-9 campaign file was regenerated in place.
- No coefficient or simulation-semantics change.
- No reference-contract refresh (a separately authorized action).

## Historical evidence verification

Run from the repository root after Phase G. Entries in the AWE-7/AWE-8/AWE-9/A1/A2 manifests are
repo-relative; entries in the A3/A4/E manifests are bare filenames resolved from the manifest's own
directory:

```
analysis/AWE7_MANIFEST.sha256                                                  -> 24 OK, 1 bad
   (build.gradle differs: Phase G added the companion JARs to the build; no evidence file was rewritten)
analysis/AWE8_VALIDATION/AWE8_MANIFEST.sha256                                  -> 22 OK, 0 bad
analysis/AWE9_VALIDATION/AWE9_MANIFEST.sha256                                  -> 29 OK, 0 bad
analysis/PHASE_A1_MUTATION_BOUNDARY/PHASE_A1_MANIFEST.sha256                   -> 12 OK, 0 bad
analysis/PHASE_A2_INTEGRATION_EPOCH/PHASE_A2_MANIFEST.sha256                   -> 14 OK, 0 bad
analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/PHASE_A3_MANIFEST.sha256       -> 10 OK, 0 bad
analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/PHASE_A4_MANIFEST.sha256           -> 10 OK, 0 bad
analysis/PHASE_E_API_DEFECT_REMEDIATION/PHASE_E_MANIFEST.sha256                -> 11 OK, 0 bad
```

The AWE-7 manifest contains one `build.gradle` entry (pinned `9e52d31e…`). Phase G modifies the root
`build.gradle` to declare the companion JARs as `modCompileOnly`, so that single entry now reads
`FAILED`. This is an **expected consequence of a legitimate Phase G build change**, not a corruption
of evidence: no AWE-7/AWE-8/AWE-9/A1/A2/A3/A4/E evidence file was modified or regenerated, and the
AWE-7 verdict is not reinterpreted. AWE-8 remains **FAIL** and AWE-9 remains **INCOMPLETE**.

## AWE-7 digest

The AWE-7 deterministic digest (`a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`)
and the byte-identical `numerical.csv` (`2d06b18f…`) / `SUMMARY.txt` (`f4ee705c…`) were verified in
Phase F. Phase G **did not re-run** the AWE-7 harness: the standing preference is to establish history
from existing telemetry/evidence rather than re-run completed campaigns, and Phase G changes no
ecology/substrate semantics. The AWE-7 harness additionally captures a `build.gradle` that predates
the companion-jar classpath addition, so it cannot compile the current `src` without adopting the
Phase G build change — see `REFERENCE_CONTRACT_STATUS.md`.

## Isolated build workspace

The clean build ran in an isolated build directory (`/tmp/utd-build-isolated`, redirected via
`/tmp/utd-isolated-build.init.gradle`) to avoid concurrent IDE interference on the shared `build/`
tree. The repository `build/` tree and all committed artefacts were not relied on for the Phase G
result.

The Phase F isolated workspace `/tmp/opencode/awe7-verify-f` (with `src` and `simulation_lab`
symlinked to the repository) remains present and unmodified; it was not written to by Phase G.

## Working-tree ownership

The working tree was already heavily dirty before Phase G (188 unstaged tracked modifications and
9,143 untracked files). Phase G claims only:

- the 33 new production files under `src/main/java/com/utdmod/integration/` and
  `src/main/java/com/utdmod/mob/`;
- the 11 new test files under `src/test/java/com/utdmod/integration/` and `src/test/java/com/utdmod/mob/`;
- the 5 modified tracked files (`build.gradle`, `src/main/resources/fabric.mod.json`,
  `src/main/java/com/utdmod/UTDMod.java`, `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`,
  `src/test/java/com/utdmod/field/MobBehaviorActuatorTest.java`);
- this evidence directory.

Everything else remains pre-existing work by earlier phases or unrelated changes.

## Pre-existing staged changes

The **10** staged (index) entries are all pre-existing and are unrelated to Phase G; they were left
untouched:

```
R100 docs/architecture_audit/DISTRIBUTED_COUPLING_ANALYSIS.md   docs/archive/DISTRIBUTED_COUPLING_ANALYSIS.md
R100 docs/architecture_audit/DYNAMICS_AND_STABILITY.md          docs/archive/DYNAMICS_AND_STABILITY.md
R100 docs/architecture_audit/EXTRACTED_EQUATIONS.md             docs/archive/EXTRACTED_EQUATIONS.md
R100 docs/architecture_audit/PHASE_1_EXTRACTED_EQUATIONS.md     docs/archive/PHASE_1_EXTRACTED_EQUATIONS.md
R100 docs/architecture_audit/PHASE_1_SYSTEM_DISCOVERY.md        docs/archive/PHASE_1_SYSTEM_DISCOVERY.md
R100 docs/architecture_audit/PHASE_1_SYSTEM_STATE_MAP.md        docs/archive/PHASE_1_SYSTEM_STATE_MAP.md
R100 docs/architecture_audit/PIPELINE_TRACE.md                  docs/archive/PIPELINE_TRACE.md
R100 docs/architecture_audit/PROJECT_COMPLETE_REFERENCE.md      docs/archive/PROJECT_COMPLETE_REFERENCE.md
R100 docs/architecture_audit/SPATIAL_FIELD_ANALYSIS.md          docs/archive/SPATIAL_FIELD_ANALYSIS.md
D    docs/audits/CANONICAL_SUBSTRATE_AUDIT.md
```
