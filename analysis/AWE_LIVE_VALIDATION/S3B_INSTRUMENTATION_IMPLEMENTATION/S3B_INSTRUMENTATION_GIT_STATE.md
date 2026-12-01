# S3-B Observational Instrumentation — Git State Record

Captured at the start and end of this instrumentation task (§3, §9.11). No Git state was mutated:
no reset, clean, stash, checkout, rebase, commit or push was performed.

---

## 1. Repository identity

| Item | Value |
|---|---|
| Repository root | `/home/lenovo/Git/new_world` |
| HEAD commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Branch | `main` |
| Baseline HEAD (§2) | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Match? | **YES** |

---

## 2. Working-tree inventory

| Metric | Value |
|---|---|
| `git status --porcelain` entries | 627 |
| Untracked (`??`) entries | 427 |
| Tracked modifications (`M`/`D`/`R`) | 200 |
| Stash entries | 2 |

Stash inventory (unchanged; not applied, not dropped):

```
stash@{0}: WIP on main: b18541e Add demo files and research artifacts
stash@{1}: WIP on main: b18541e Add demo files and research artifacts
```

The tree was **already dirty** before this task (the owner-approved Rules N/M/R correction and
prior Stage-5.1 instrumentation are uncommitted, as previously authorized). This task added only
**new untracked files** and made **additive** edits to `build.gradle`; it did not revert, delete or
rename any existing file.

---

## 3. Files added by this instrumentation task (all additive, untracked)

New source/test/fixture files (production + verification):

| File | Role |
|---|---|
| `src/main/java/com/utdmod/ecology/SuccessionTelemetry.java` | Observation-only telemetry host (7 builders + carriers) |
| `src/test/java/com/utdmod/ecology/S3BInstrumentationTelemetryTest.java` | §8 verification suite (16 tests) |
| `src/test/java/com/utdmod/replay/S3BInstrumentationQueueOverflowTest.java` | §8 test 13 (2 tests) |
| `simulation_lab/reference/java/com/utdmod/ecology/S3BTelemetrySmokeFixture.java` | §9.7 isolated smoke fixture |

Additive edits to existing tracked files (no semantic change; see
`S3B_INSTRUMENTATION_IMPLEMENTATION_REPORT.md` §4):

- `build.gradle` — registered the `runS3BTelemetrySmoke` task.
- `src/main/java/com/utdmod/replay/SemanticTelemetrySchema.java` — added seven event-name constants.
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` — added observation call sites.
- `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` — added one observation call site.
- `src/main/java/com/utdmod/replay/SemanticTelemetry.java` — reuse of pre-existing public read-only
  seams only (`openSessionIfPersisting`, `currentSessionId`); no behavioural change.

---

## 4. Prohibited operations — confirmation

| Prohibited (§3, §12) | Performed? |
|---|---|
| Reset / clean / stash / checkout / rebase | NO |
| Commit or push | NO |
| Delete / rename / overwrite existing evidence | NO |
| Modify existing worlds or `world_b` | NO |
| Launch Minecraft | NO |
| Start Run 2 / Run 3 / any campaign stage | NO |
| Deploy or release a JAR | NO |
| Modify acceptance criteria | NO |

---

## 5. Deployed-JAR integrity (unchanged, not rebuilt)

The deployed artifact is **identical** to the §2 baseline; it was **not** rebuilt by this task (a
rebuild is not authorized and the instrumentation is intentionally *not* baked into the deployed
JAR):

| Artifact | SHA-256 | Baseline | Match |
|---|---|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` | `61a47d98…` | **YES** |
| `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` | `61a47d98…` | **YES** |

Consequence: the deployed JAR predates the instrumentation source and therefore does **not** yet
contain the S3-B telemetry. This is expected and is why live-server telemetry remains *unverified*
(see `S3B_INSTRUMENTATION_COVERAGE_MATRIX.md`, "Fixture vs live").

---

## 6. Verdict

Git state is **preserved and consistent** with §3. HEAD equals the baseline; the working tree is
untouched except for additive instrumentation files; no destructive or prohibited Git operation was
performed.
