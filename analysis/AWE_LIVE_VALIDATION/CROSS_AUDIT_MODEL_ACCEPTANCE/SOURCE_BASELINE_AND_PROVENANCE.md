# SOURCE_BASELINE_AND_PROVENANCE

**Audit date:** 2026-12-16  
**Scope:** independent cross-audit of `SuccessionModel` acceptance against
`analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT` and the live campaign evidence.  
**Mutation status:** no production source, equation, coefficient, threshold, config default,
deployed JAR, campaign world, or original audit report was modified. All new material is under
`analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/`. No Git commit or push was made.

Evidence classes used below: **SOURCE FACT** (directly read from committed source or files),
**TEST RESULT** (recorded or re-run test/build evidence), **LIVE EVIDENCE** (campaign raw/log
material), **DESIGN STATEMENT** (design archive documents), and **INFERENCE** (reasoning from the
above, not directly observed).

---

## 1. Re-established repository baseline

| Item | Verified value | Class |
|---|---|---|
| Repository | `/home/lenovo/Git/new_world` | SOURCE FACT |
| Audited branch | `defect-correction-baseline` | SOURCE FACT |
| Audited HEAD | `316fbffda474d90546cb9016e69de7b84278f557` | SOURCE FACT |
| `main` HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | SOURCE FACT |
| Branch relation | `defect-correction-baseline` is ahead of `main`; `git diff --shortstat main...HEAD -- src` = `314 files changed, 51939 insertions(+), 1642 deletions(-)` | SOURCE FACT |
| Tracked source state | No tracked production or test modification by this audit; `git status --short` shows only untracked analysis directories (`FORENSIC_IMPLEMENTATION_AUDIT/` and the new `CROSS_AUDIT_MODEL_ACCEPTANCE/`) | SOURCE FACT |
| Source inventory | 362 Java files under `src/main/java`; 193 files matching `*Test.java` under `src/test/java` (the recorded suite run reports 200 suites / 1,659 tests; the filename glob is not the suite count) | SOURCE FACT |
| Production JAR | `build/libs/utdmod-1.4.0-road-ecology.jar`, SHA-256 `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` | SOURCE FACT |
| Runtime server copy | `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar`, same SHA-256 `c62004a8…7605` | SOURCE FACT |
| Runtime client copy | `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar`, same SHA-256 `c62004a8…7605` | SOURCE FACT |
| Recorded test run | 200 suites, 1,659 tests, 0 failures, 0 errors | TEST RESULT (prior recorded run; not rerun by this audit beyond classpath resolution and simulator validation) |

**Baseline verdict:** the audit is anchored to the committed `defect-correction-baseline` tree at
`316fbff`, not to a working-tree snapshot. The production JAR and both preserved runtime copies
are byte-identical to each other.

---

## 2. Provenance nuance that must be preserved

The original `FORENSIC_IMPLEMENTATION_AUDIT/SOURCE_PROVENANCE.md` correctly reports the branch
baseline, 314-file diff, JAR hash, and 1,659-test state, but its campaign-JAR narrative needs two
qualifications when reconciled against the actual campaign records.

| Record | Source state recorded | JAR identity recorded | Class |
|---|---|---|---|
| `analysis/AWE_LIVE_VALIDATION/PROVENANCE.md` (initial Run 1, 2026-11-24) | `main` @ `6a997755b235f5bd84590bc8d583b8cd8560973e`, dirty working tree with owner-approved S3-B corrections | rerun 1 `ac118d7eb45415dd0fcc56c8dd773d38ecbe232e5db6bacf76e03ee0ca489cf5`; rerun 2 `545616ba86edb85f5fdb05a4e6ff60a28ded871e10009e89b253a0d1ef5791bd` | SOURCE FACT |
| `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/SOURCE_AND_ENVIRONMENT.md` (2026-12-05 continuation checkpoint) | `defect-correction-baseline` @ `a63713efcdd286e643ed9a331043da7b9556f75f`, dirty working tree with owner WIP | `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` for build JAR and both deployed copies | SOURCE FACT |
| Current repository / preserved runtime | `defect-correction-baseline` @ `316fbff` | `c62004a8…7605` for build JAR and both preserved runtime copies | SOURCE FACT |
| Raw S3-H/S3-K campaign evidence | referenced in the continuation batch | consistent with the `c62004a8…7605` runtime build | LIVE EVIDENCE |

**Reconciliation:**

- **SUPPORTED — initial Run 1 used older builds.** The initial Run 1 provenance records two JAR
  hashes that differ from the current `c62004a8…7605` build. That part of the forensic audit's
  provenance warning is correct for Run 1.
- **CONTRADICTED as a blanket claim — all campaign evidence is not from pre-HEAD builds.** The
  December 5 continuation checkpoint records `c62004a8…7605` for the build and both deployed
  copies, and the raw S3-H/S3-K evidence agrees. The correct statement is mixed: initial Run 1
  used older builds; the December 5 continuation batch used the current `c62004a8…7605` build.
- **REPRODUCED — branch diff direction.** `defect-correction-baseline` is ahead of `main` by 314
  source files; the external analysis's "0 changed source files" reading was backwards.
- **SUPPORTED with path correction — deployed copies exist.** The forensic report's statement
  that `run/mods/` contains only `baritone.jar` is not the whole deployment picture. The preserved
  campaign runtime directories under `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/` and
  `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/` contain the UTD JAR and hash to
  `c62004a8…7605`. The point that any *other* runtime must explicitly deploy the current JAR
  remains true.
- **UNRESOLVED — working-tree state of earlier campaign checkpoints.** Earlier provenance files
  describe dirty trees (`main` dirty for Run 1; `a63713e` dirty for the December 5 checkpoint).
  The current audited tree at `316fbff` has no tracked modifications, only untracked analysis
  directories. This audit did not attempt to reconstruct or mutate those historical trees.

**Why this matters:** campaign evidence from the continuation batch can be tied to the audited
JAR hash `c62004a8…7605`; Run 1 evidence cannot be assumed to come from the same binary. The
original audit report itself is preserved unchanged; this document supplies the qualification.

---

## 3. Preserved input artifacts (read-only)

| Artifact family | Location | Treatment |
|---|---|---|
| Original forensic audit reports, addenda, CSV, prior simulation | `analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/` | Read and reconciled; untouched |
| Campaign matrix, blocker register, experiment reports, raw evidence | `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/` | Read and reconciled; untouched |
| Initial and continuation provenance | `analysis/AWE_LIVE_VALIDATION/PROVENANCE.md`, `COMPREHENSIVE_CAMPAIGN_CONTINUATION/SOURCE_AND_ENVIRONMENT.md` | Read and qualified; untouched |
| Design archive | `analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/` | Read as design statements; untouched |
| Production source | `src/main/java/com/utdmod/ecology/SuccessionModel.java`, `SuccessionState.java`, `RegionEcologyManager.java`, `DisturbanceInterpreter.java`, `DisturbanceBus.java`, `src/main/java/com/utdmod/core/TerrainMutationSafety.java`, scheduler/weather/mob paths | Read only; untouched |

---

## 4. New audit artifacts

| Artifact | Purpose |
|---|---|
| `SOURCE_BASELINE_AND_PROVENANCE.md` | This baseline and provenance reconciliation |
| `FORENSIC_AUDIT_RECONCILIATION.md` | Finding-by-finding reconciliation of prior audit statements |
| `SUCCESSION_MODEL_ACCEPTANCE_REVIEW.md` | Model recurrence, validation, acceptance findings |
| `TIMESTEP_DIMENSIONAL_ANALYSIS.md` | `dt` formula, cadence, competing interpretations |
| `LOW_RATE_DISTURBANCE_REPRODUCTION.md` | Independent reproduction of low-rate behavior and thresholds |
| `LATENCY_PREDICATE_DESIGN_VERDICT.md` | Dead predicate provenance, design intent, diagnostic wiring result |
| `ACTUATOR_ARBITRATION_REVIEW.md` | DIRT/COARSE_DIRT conflict and policy review |
| `OWNER_DECISION_REGISTER.md` | Decisions A–D requiring owner approval |
| `FINAL_CROSS_AUDIT_VERDICT.md` | Consolidated final answers |
| `simulation/` | Independent simulator source, configs, `run.sh`, `REPRODUCE.md`, deterministic results, validation outputs |

No production file, equation, coefficient, threshold, config default, deployed JAR, campaign
world, or prior audit report was edited.
