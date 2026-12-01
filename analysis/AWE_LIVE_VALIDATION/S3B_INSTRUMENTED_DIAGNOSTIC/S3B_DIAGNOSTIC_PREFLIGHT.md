# S3-B Diagnostic — Preflight, Identity & Intervention Log

**Authorization:** §3 (mandatory preflight), §4 (preservation), §6 (procedure), §9 (identity records, Git snapshot, config, intervention log)
**Experiment ID:** `S3B-DIAG-1` — **ALLOCATED / NOT STARTED (BLOCKED)**
**Date:** 2026-11-24 (EAT)

---

## 1. Git-state snapshot (§3.1–§3.2)

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD (full) | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Tracked modifications / untracked (combined `--porcelain` entries) | **623** (unchanged before and after this diagnostic; `git status --porcelain` "Empty last update token" warning is non-fatal) |
| Stash inventory | `stash@{0}: WIP on main: b18541e Add demo files and research artifacts`; `stash@{1}: WIP on main: b18541e Add demo files and research artifacts` — **both intact, untouched** |
| Noteworthy tracked modifications (S3-B relevant) | `M src/main/java/com/utdmod/ecology/RegionEcologyManager.java`; `M src/test/java/com/utdmod/ecology/RegionEcologyManagerTest.java`; `M bin/main/com/utdmod/ecology/RegionEcologyManager.class`; `M bin/test/com/utdmod/ecology/RegionEcologyManagerTest.class` |
| Noteworthy untracked (S3-B relevant) | `S3B_FINAL_REVIEW.zip`; `analysis/AWE_LIVE_VALIDATION/S3B_POST_IMPL_LIVE/*`; `analysis/AWE_LIVE_VALIDATION/STAGE3/S3B_POST_IMPLEMENTATION_LIVE_VALIDATION.md` |
| Git mutation performed by this diagnostic | **NONE** (no commit/push/reset/clean/stash/branch switch) |

The owner-approved Rules N/M/R corrections remain uncommitted on a dirty tree, exactly as authorized previously. This diagnostic neither committed nor reverted them.

---

## 2. Build / JAR identity (§3.3–§3.4)

| Item | Value |
|---|---|
| Deployed runtime JAR | `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` |
| Deployed JAR SHA-256 | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` |
| Build-output JAR | `build/libs/utdmod-1.4.0-road-ecology.jar` |
| Build-output JAR SHA-256 | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` |
| Deployed vs build-output | **byte-identical** (`cmp` → IDENTICAL) |
| JAR size | 2,938,312 bytes |

**Embedded provenance** (`utd_build_provenance.properties` inside the JAR, read read-only):

```
provenance.version=1
utd.version=1.4.0-road-ecology
build.id=20261124_124410
build.timestamp=2026-11-24T12:44:10Z
git.commit=6a997755b235f5bd84590bc8d583b8cd8560973e
git.branch=main
git.dirty=true
git.dirty.tree=true
source.fingerprint=7f86e81b1d87bcf102a6557a3924c7a4955304da0374b488e1fef26d5173dfea
source.file.count=403
class.hash.stage=runtime_loaded
```

**Correspondence assessment (§3.4).** The deployed JAR is byte-identical to the current build output, and its embedded provenance pins the same commit (`6a997755…`) as the working tree, on branch `main`, marked dirty (consistent with the authorized uncommitted N/M/R corrections). **The deployed JAR matches the source state under investigation. No mismatch → no §3 stop on provenance grounds.**

**Caveat (recorded, not a blocker).** `source.fingerprint = 7f86e81b…` is produced by the build tooling over a *dirty* tree (403 source files); it cannot be independently recomputed here without rerunning the build. Correspondence therefore rests on (a) byte-identical artifact equality and (b) the embedded provenance's self-consistency with the inspected working tree. This is stated rather than asserted as independent cryptographic proof.

---

## 3. World identity & preservation (§4, §6.12)

| Item | Value | Status |
|---|---|---|
| Preserved original `world_b` region state | `analysis/AWE_LIVE_VALIDATION/runtime/server/world_b/data/utd_region_state.dat` = `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` | **UNCHANGED** (matches pinned invariant) |
| Preserved original `world_b` `level.dat` | `89843c4121a23ed9c7c555cd79306b63b6dd49fe58a08ab54b290b3241ee497a` | Present, not opened |
| Preserved snapshot `runtime/preserved/world_s3b_r2_final` (+ `…_utd_region_state.dat`, `S3B_r2_*.log`) | present | Not opened |
| Disposable world for this diagnostic | `world_s3b_diag1` (would be created from `world_b`) | **NOT CREATED** (diagnostic not executed) |
| AWE-7 `numerical.csv` | `analysis/AWE_LIVE_VALIDATION/provenance/AWE7_ORIGINAL_20261124/numerical.csv` = `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | **UNCHANGED** (matches pinned invariant) |
| AWE-7 digest baseline | `AWE7_BEFORE.sha256` / `AWE7_AFTER.sha256` present under `runtime/` | Not modified |

**No world was opened, copied, modified or reloaded during this diagnostic.** The preserved `world_b` and its `utd_region_state.dat` are byte-identical to the pinned values.

---

## 4. Runtime environment (for reference; no server started)

| Item | Value |
|---|---|
| Minecraft | 1.20.4 (Fabric) |
| Fabric loader | 0.18.1 |
| Fabric API | 0.97.3+1.20.4 |
| Java | OpenJDK 17 (`-Xmx3G -Xms1G` per prior run) |
| Server root | `analysis/AWE_LIVE_VALIDATION/runtime/server/` |
| Host disk (this session) | `/home` = 460 G total, 348 G used, **89 G free (80%)** |
| Host memory (this session, no server running) | 7,821 MB total, ~1,281 MB available |
| Max loaded regions permitted | 64 |
| Loaded regions during this work | 0 (no server started) |

---

## 5. Source surface verified read-only (§3.5–§3.6)

Production paths traced (no edits):

- `src/main/java/com/utdmod/ecology/SuccessionModel.java` — `update(...)`, `recover()`, `degrade()`, `transitionZoneNeighbourPressure(...)`.
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` — `stepLocalEcology(...)`, `selectChunks(...)`, ground-restoration call sites (`applyRecoveryStage`/`applyGrowing`/`applyRecovery`), `localEcologySnapshot(...)`, counter map (`regional_succession_updates`, `local_succession_updates`).
- `src/main/java/com/utdmod/ecology/SuccessionProcess.java`, `DormantEvolution.java`, `LocalEcologyState.java`.
- `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java`, `FieldActuatorRegistry.java`.
- `src/main/java/com/utdmod/experiment/ExperimentLogger.java`, `ActuatorOutcome.java`, `ExperimentTelemetry.java`.
- `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java`, `ExperimentCommands.java`.
- `src/main/java/com/utdmod/core/TensionServerTick.java`, `RegionPersistentState.java`.

**Rules N/M/R specification:** **NOT LOCATED.** No `S3B_RECOVERY_SEMANTICS_CORRECTION_SPEC.md` (or equivalent) exists in the repository; the rules are referenced only by code comments and by `src/test/java/com/utdmod/ecology/S3BRecoveryCorrectionTest.java`. Per §3, this is documented as an evidence gap and **not** reconstructed from memory.

---

## 6. Experiment configuration (`S3B-DIAG-1`)

| Parameter | Value |
|---|---|
| Experiment ID | `S3B-DIAG-1` (new; no reuse of `utd-1..4`, `postlive1`, `r2`, etc.) |
| Source world | disposable copy of preserved `world_b` |
| Prepared disposable world name | `world_s3b_diag1` (**not created**) |
| Target chunk | `(-20, -13)` |
| Control chunk | `(-12, -11)` (undisturbed) |
| New disturbance applied to target | **none** (recovery observation of the preserved defective state) |
| Primary diagnostic window | S3-B acceptance window (2,000-tick onset; 5,000-tick prescribed) |
| Maximum observation horizon | prior run duration ≈16,717 ticks |
| Acceptance criteria | **unchanged** |
| Source/config/coefficient/equation/threshold/rate changes | **none** |
| AWE coupling/actuator changes | **none** |
| Deployed JAR | `61a47d98…` (unchanged) |

---

## 7. Intervention log (§4: record every intervention and its exact tick)

| # | Tick | Intervention | Outcome |
|---|---|---|---|
| — | — | (none) | **No in-game intervention was performed. No server was launched. The diagnostic was stopped at preflight (verdict BLOCKED).** |

No harness command, no `/utdserver` invocation, no world copy, no census, and no RCON connection was made. There is therefore no tick-indexed intervention record to report; this is stated explicitly rather than left blank.

---

## 8. Deliverable status of §6 procedure steps

| §6 step | Status |
|---|---|
| 1. Create & verify disposable world copy | **NOT DONE** (not reached) |
| 2. Record initial world/target-region hashes | **NOT DONE** (no copy) — pinned originals recorded in §3 |
| 3. Record initial target/control censuses | **NOT DONE** — see `S3B_DIAGNOSTIC_CENSUS.csv` (NOT APPLICABLE) |
| 4. Verify loaded-region count ≤ 64 | **N/A** (0 loaded) |
| 5–11. Run diagnostic, capture telemetry/censuses, save/reload, final censuses | **NOT DONE** (BLOCKED at preflight per §5) |
| 12. Verify preserved `world_b` unchanged | **DONE** — §3 confirms `b817a477…` unchanged |

---

## 9. Preservation statement

- No existing file was modified, renamed, deleted or overwritten.
- The prior review package `S3B_FINAL_REVIEW/` and its ZIP are untouched.
- All prior S3-B experiment outputs and harness records are untouched.
- This package is additive and self-contained: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_DIAGNOSTIC/`.
- No commit, push, reset, clean, stash or branch operation was performed.
