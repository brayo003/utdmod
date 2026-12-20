# AUTOMATED_VALIDATION_REPORT.md
## Decision D1 — Automated Validation

**Date:** 2026-12-17  
**Branch / HEAD:** `defect-correction-baseline` @ `316fbffda474d90546cb9016e69de7b84278f557`  
**No live validation was performed.** Automated results below are not claimed as live validation.

---

## 1. Forced focused test run

Command:

```bash
./gradlew test --tests com.utdmod.tension.TerrainWearArbitrationTest --rerun-tasks
```

Result: **BUILD SUCCESSFUL**  
Focused suite: **8 tests, 8 passed, 0 failures, 0 errors, 0 skipped**.

---

## 2. Forced full test suite

Command:

```bash
./gradlew test --rerun-tasks
```

Result: **BUILD SUCCESSFUL in 46s** (all 6 actionable tasks executed; no cached/UP-TO-DATE test task).

| Metric | Count |
|---|---|
| Test classes | 202 |
| Total tests | 1672 |
| Passed | 1672 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |

Counts were aggregated from all `build/test-results/test/TEST-*.xml` files after the forced run.
The focused `TerrainWearArbitrationTest` class contributed 8 tests, all passed.

---

## 3. Production build

Command:

```bash
./gradlew build --rerun-tasks
```

Result: **BUILD SUCCESSFUL in 58s**; 10 actionable tasks: 10 executed.  
Executed tasks included `compileJava`, `generateBuildProvenance`, `processResources`, `classes`,
`jar`, `sourcesJar`, `compileTestJava`, `processTestResources`, `testClasses`, `remapSourcesJar`,
`remapJar`, `test`, `assemble`, `validateAccessWidener NO-SOURCE`, `check`, `build`.

Build provenance line:

```text
[provenance] commit=316fbffda474d90546cb9016e69de7b84278f557 dirty=true source=1a386221e87c files=414
```

Full-suite counts from the final forced build run: **202 classes, 1672 tests, 1672 passed,
0 failures, 0 errors, 0 skipped**.

### Built artifact

| Artifact | Path | SHA-256 |
|---|---|---|
| Production JAR | `build/libs/utdmod-1.4.0-road-ecology.jar` | `d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b` |
| Sources JAR | `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `36a79cf41c0c40177ea8cad006349af7ac55cd013792fc58014e90397933abbe` |

- Production JAR size: `3,043,543` bytes.
- Previous live-validated artifact hash remains recorded in the preserved prior evidence:
  `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`. The new JAR was **not**
  deployed or copied into any server/client directory.
- No Minecraft server or client was launched; no world was modified; no live revalidation was run.

---

## 4. Diff inspection summary

`git diff --stat` and file inspection confirm:

- D1 production diff is limited to `src/main/java/com/utdmod/core/TerrainMutationSafety.java`
  (+ comment update, predicate helpers, claim guard in `restoreGroundToGrass`).
- New D1 test file: `src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java`.
- Pre-existing uncommitted Decision A/B changes in `SuccessionModel.java`,
  `LocalEcologyStateDisturbanceTickTest.java`, `SuccessionModelTest.java` and pre-existing
  untracked audit/decision directories were present before D1 and were not altered by D1.
- No changes to road-wear generation/decay, succession coefficients/thresholds,
  `VisualPattern.EXPOSURE_TARGET`, disturbance interpretation, resource/vegetation/weather/mob/
  village actuators, or configuration.
