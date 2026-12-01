# PROVENANCE — UTD live Minecraft validation, Run 1

**Campaign:** autonomous live Minecraft 1.20.4 validation, Run 1
**Authorization:** `OWNER_AUTHORIZATION.md` (and the authorization block at the
top of `demo/slim/live_campaign`); v2 + amendments A–L
**Date of this record:** 2026-11-24 (UTC)
**Operator:** autonomous agent (no owner interaction during Run 1 except the
owner-approved S3-B correction decision recorded below)

## Source and build

| Field | Value |
|---|---|
| Repository HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Branch | `main` |
| Working tree | dirty (`git.dirty=true`, `git.dirty.tree=true`) — owner-approved S3-B corrections (two), uncommitted |
| UTD version | `1.4.0-road-ecology` |
| Build id (rerun 1) | `20261124_012929` |
| Build timestamp (rerun 1) | `2026-11-24T01:29:29Z` |
| Source fingerprint (rerun 1) | `5859f3f75c51db12638f8d36b1d334584f3b94e2ea1be1448e3862cf5a09d055` |
| Build id (rerun 2) | `20261124_101400` |
| Build timestamp (rerun 2) | `2026-11-24T10:14:00Z` |
| Source fingerprint (rerun 2) | `4e7f33ff1ff9869d1058b95379a64fb4035a90108eddbbb7852b707bce45cb4f` |
| Source file count | 403 |
| Production JAR | `build/libs/utdmod-1.4.0-road-ecology.jar` |
| JAR SHA-256 (rerun 1) | `ac118d7eb45415dd0fcc56c8dd773d38ecbe232e5db6bacf76e03ee0ca489cf5` |
| JAR SHA-256 (rerun 2) | `545616ba86edb85f5fdb05a4e6ff60a28ded871e10009e89b253a0d1ef5791bd` |
| Minecraft | 1.20.4 |
| Fabric loader | 0.18.1 |
| Fabric API | 0.97.3+1.20.4 |
| Java | 17 |

The build provenance file inside each JAR
(`utd_build_provenance.properties`) matches the values above.

## Source changes in the working tree (owner-approved corrections)

Two owner-approved corrections, both uncommitted in the same working tree.

**Correction 1 (Addendum A) — broad `STRAINED` latch:**

| File | Nature |
|---|---|
| `src/main/java/com/utdmod/core/Region.java` | removed `|| age > 900` from `getState()` |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | substrate-gated `selectPolicy`; `nextStress` once per `REGION_STEP`; `treesCut` escalation gated on substrate stress |
| `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | new focused tests (9) |

**Correction 2 (Addendum C) — R2 transition-zone (edge-inward) recovery rule:**

| File | Nature |
|---|---|
| `src/main/java/com/utdmod/ecology/SuccessionModel.java` | new pure helper `transitionZoneNeighbourPressure(ownSeverity, neighbourMeanSeverity, neighbourPressure)` (returns `0.0` when `ownSeverity > neighbourMeanSeverity + SpatialEcology.TRANSITION_DELTA`) |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | the single local-unit production call site gates `SpatialEcology.neighbourDisturbance(...)` through the helper |
| `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java` | 7 further tests (16 total) |

`TRANSITION_DELTA = 1.0e-6` was reused as-is; no new ecological parameter was
introduced. No other production equation, coefficient, threshold, rate or visual
constant was changed. The working tree contains many pre-existing modifications
and deletions unrelated to this campaign; they were left untouched.

## Engineering verification

| Check | Result |
|---|---|
| `./gradlew test --offline` (rerun 1 build) | BUILD SUCCESSFUL |
| `./gradlew test --offline` (rerun 2 build) | BUILD SUCCESSFUL |
| `S3BRecoveryCorrectionTest` (9 tests, rerun 1) | PASS (re-run 2026-11-24 after the live run: BUILD SUCCESSFUL) |
| `S3BRecoveryCorrectionTest` (16 tests, rerun 2) | PASS |
| AWE-7 deterministic digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` (unchanged for both builds) |
| AWE-7 `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` (identical before/after) |
| AWE-7 re-run summary | 38 checks, 37 PASS, 0 FAIL, 1 NOT EXERCISED; integrated chain PASS; live Minecraft NOT EXERCISED |
| Original AWE-7 evidence backup | `provenance/AWE7_ORIGINAL_20261124/` |

Only wall-clock `chain.csv`/`performance.csv` rows differ between the pre- and
post-correction AWE-7 runs; the deterministic numerical digest and
`numerical.csv` are unchanged.

## Worlds and seeds

| World | Purpose | Seed / identity | Status |
|---|---|---|---|
| `world_s2` / `world_s2a_1/2` | Stage 2 | campaign fixtures | preserved |
| `world_a` | Stage 2 fixture | campaign fixture | preserved |
| `world_b` | Original S3-B | seed `awe_live_stage3_20261122` (430983785); region 1, 90 chunks | preserved, untouched |
| `world_s3b_fix` | Fresh-world preconditioning attempt | same seed | preserved (no region formed) |
| `world_s3b_fixcopy` | Corrected-build decisive rerun (rerun 1) | copy of `world_b`; region-state SHA-256 `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` at copy time | disposable; final state `f6563047…` |
| `world_s3b_r2` | Second corrected rerun (rerun 2, R2 rule) | copy of `world_b`; same region-state SHA-256 at copy time | disposable; preserved in place and cold-copied to `runtime/preserved/world_s3b_r2_final/`; final state `747d8f74…` |

`world_b` region-state file still hashes
`b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` after both
corrected runs, confirming the preserved original was not modified.

## Scope and constraints observed

- Loaded regions: 2 at each decisive S3-B run (cap 64). 81 force-loaded chunks
  were used; the cap is on loaded *regions*, not chunks.
- No shared or production deployment; disposable local worlds only.
- No commits, no pushes, no destructive Git operations.
- No simulation-semantics tuning; the only source changes are the two
  owner-approved corrections described above.
- Each corrected run is a recorded deviation (defect-state copy) because
  forestry alone cannot reach `STRAINED` on the corrected builds. See
  `STAGE3/S3-B_corrected.md` §2 and §11.

## Campaign outcome

- S1, S2, S3-A: PASS.
- S3-B original: FAIL — SOURCE-BUG (original build), preserved.
- S3-B corrected (rerun 1): FAIL — SOURCE-BUG (residual R2, spatial degradation lock).
- S3-B corrected (rerun 2, R2 rule): FAIL — RESIDUAL SOURCE-BUG (uniform lock; contrast rule cannot fire).
- Run 1: STOPPED. S3-C…S6-C: NOT EXERCISED — SUSPENDED.
