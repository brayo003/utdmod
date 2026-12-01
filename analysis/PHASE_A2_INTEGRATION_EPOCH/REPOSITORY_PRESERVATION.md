# Repository Preservation — Phase A2

**Date:** 2026-11-20
**Branch:** `main`
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged)
**Stash count:** 2 (unchanged)

## Prohibited operations

None of the following were used during Phase A2:

- `git reset`, `git clean`, `git stash`, `git checkout`
- branch creation or switching
- commit, amend, rebase, merge, push
- Minecraft client/server launch, world creation/modification, instance modification

## Historical evidence

| Evidence set | Verification | Result |
|---|---|---|
| `analysis/AWE7_VALIDATION/` | every per-file `*.sha256` checked in place | all OK |
| `analysis/AWE8_VALIDATION/` | `sha256sum -c AWE8_MANIFEST.sha256` | all OK |
| `analysis/AWE9_VALIDATION/` | `sha256sum -c AWE9_MANIFEST.sha256` | all OK |
| `analysis/PHASE_A1_MUTATION_BOUNDARY/` | `sha256sum -c PHASE_A1_MANIFEST.sha256` | all OK |

AWE-7 was re-run only in the isolated workspace `/tmp/opencode/awe7-verify-a2`. Its `src` and
`simulation_lab` are symlinks to the main repository; its `analysis/` output is local to `/tmp`.
The historical AWE-7 directory was not an output root.

## Paths added by A2

Production/test:

- `src/main/java/com/utdmod/tension/IntegrationEpoch.java`
- `src/main/java/com/utdmod/tension/DirtyIntegrationQueue.java`
- `src/test/java/com/utdmod/tension/IntegrationEpochTest.java`
- `src/test/java/com/utdmod/tension/DirtyIntegrationQueueTest.java`

Evidence (this directory):

- `PHASE_A2_REPORT.md`
- `INTEGRATION_EPOCH_CONTRACT.md`
- `DIRTY_CANDIDATE_DESIGN.md`
- `PHASE_A2_ACCEPTANCE.csv`
- `DELTA_ACCOUNTING.md`
- `REPOSITORY_PRESERVATION.md`
- `AWE7_DIGEST_VERIFICATION.txt`
- `AWE7_ISOLATED_SUMMARY.txt`
- `AWE7_ISOLATED_NUMERICAL.csv`
- `REVERSE_EDIT_PROOF.txt`
- `reverse_a2.py`
- `PRE_A2_SOURCE_HASHES.sha256`
- `POST_A2_SOURCE_HASHES.sha256`
- `FULL_TEST_RUN.log`
- `PHASE_A2_MANIFEST.sha256` (manifest, not self-covered)

Modified source file (already dirty from AWE-9/A1; only the A2 edits listed in
`DELTA_ACCOUNTING.md` were added):

- `src/main/java/com/utdmod/tension/ChunkTensionData.java`

## Working-tree accounting

| Checkpoint | Porcelain entries |
|---|---|
| Start of A1 | 547 |
| End of A1 | 551 |
| End of A2 | 556 |

A2 adds five status entries: the new evidence directory and four new source/test files. The
modified `ChunkTensionData.java` was already `M`, so its status did not change from clean.
Pre-existing dirty material under `assets/`, `bin/`, `demo/`, `docs/`, `logs/` and
`analysis/data/` is not attributed to A2; its mtimes predate this session.

`git status --porcelain -- analysis/behavioral_perturbation` is empty after the full suite: the
tests regenerate those tracked files identically.

## Live systems

- No Minecraft process was started.
- No world, save, server properties or mod instance was created or modified.
- AWE-7 reports `live_minecraft=NOT EXERCISED`.
- All A2 conclusions are headless/source evidence only.
