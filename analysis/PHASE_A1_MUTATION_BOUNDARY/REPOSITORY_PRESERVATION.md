# Repository Preservation — Phase A1

**Date:** 2026-11-20
**Branch:** `main`
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged)
**Stash count:** 2 (unchanged)

## Prohibited operations

None of the following were used at any point in Phase A1:

- `git reset`, `git clean`, `git stash`, `git checkout`
- branch creation or switching
- commit, amend, rebase, merge, push
- Minecraft client/server launch, world creation/modification, instance modification

## Historical evidence

| Evidence set | Verification | Result |
|---|---|---|
| `analysis/AWE9_VALIDATION/` | `sha256sum -c AWE9_MANIFEST.sha256` | all entries OK |
| `analysis/AWE8_VALIDATION/` | `sha256sum -c AWE8_MANIFEST.sha256` | all entries OK |
| `analysis/AWE7_VALIDATION/` | every per-file `*.sha256` checked in place | all OK |

No file under `analysis/AWE7_VALIDATION/`, `analysis/AWE8_VALIDATION/` or
`analysis/AWE9_VALIDATION/` was written by A1.

AWE-7 was re-run only in the isolated workspace `/tmp/opencode/awe7-verify`, whose `src`
and `simulation_lab` are symlinks to the main repository and whose `analysis/` output is
local to `/tmp`. The historical AWE-7 directory was not the harness output root.

## Paths added by A1

Production/test:

- `src/main/java/com/utdmod/tension/SubstrateMutationBoundary.java`
- `src/test/java/com/utdmod/tension/SubstrateMutationBoundaryTest.java`

Evidence (this directory):

- `PHASE_A1_REPORT.md`
- `SUBSTRATE_MUTATION_INVENTORY.md`
- `BOUNDARY_CONTRACT.md`
- `PHASE_A1_ACCEPTANCE.csv`
- `DELTA_ACCOUNTING.md`
- `REPOSITORY_PRESERVATION.md`
- `AWE7_DIGEST_VERIFICATION.txt`
- `AWE7_ISOLATED_SUMMARY.txt`
- `AWE7_ISOLATED_NUMERICAL.csv`
- `PRE_A1_SOURCE_HASHES.sha256`
- `POST_A1_SOURCE_HASHES.sha256`
- `FULL_TEST_RUN.log`
- `PHASE_A1_MANIFEST.sha256` (manifest, not self-covered)

Modified source files (all pre-existing dirty files; only the A1 edits described in
`DELTA_ACCOUNTING.md` were added):

- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
- `src/main/java/com/utdmod/tension/SubstrateState.java`
- `src/main/java/com/utdmod/interpretation/InterpretationService.java`
- `src/main/java/com/utdmod/research/ResearchObserver.java`

## Working-tree baseline

The approved reconciliation recorded 547 porcelain entries at the start of this phase. The
working tree is independently dirty with pre-existing asset, `bin/`, demo, documentation,
analysis-data and build-output changes. A1 does not attribute those to itself.

A1 adds three previously untracked status entries: the new evidence directory, the new
boundary source and the new test. The modified source files were already modified before A1,
so their status does not change from clean.

`git status --porcelain` for the five tracked A1 files shows `M` for the four edited files
and `??` for the two new files; no AWE evidence path appears.

## Test side effects

The existing `BehavioralPerturbationPipelineTest` and `CoefficientSensitivityTest` rewrite
tracked files under `analysis/behavioral_perturbation/` as part of the normal test suite.
After the A1 full-suite run, `git status --porcelain -- analysis/behavioral_perturbation`
is empty: the content was regenerated identically, so no historical content changed.

The `bin/` tree and `assets/` extracts are pre-existing untracked/dirty material. Their
mtimes predate the A1 session. Gradle's build outputs go to the ignored `build/` directory.

## Live systems

- No Minecraft process was started.
- No world, save, server properties or mod instance was created or modified.
- AWE-7 is a headless harness and reports `live_minecraft=NOT EXERCISED`.
- All A1 conclusions are headless/source evidence only.
