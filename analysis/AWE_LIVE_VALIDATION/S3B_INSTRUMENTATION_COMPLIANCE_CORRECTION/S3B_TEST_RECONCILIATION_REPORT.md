# S3-B Instrumentation Compliance Correction — Corrective Requirement E

## Test-count reconciliation

Scope: `check.txt` §8. Package: `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTATION_COMPLIANCE_CORRECTION/`.

All numbers below are taken from **actual test discovery and execution output**, not from the earlier
reports. Raw logs: `logs/FULL_SUITE_RUN.log`, `logs/FOCUSED_SUITE_RUN.log`. Per-class counts were parsed
from `build/test-results/test/TEST-*.xml` (Gradle JUnit XML).

---

## 1. The reported discrepancy

| Source | Focused classes | Focused tests |
|---|---|---|
| Earlier **implementation report** | 4 | 47 |
| Earlier **test report** / supplied summary | 6 | 50 (16 + 2 + 20 + 5 + 4 + 3) |

Both figures are now superseded: the correction added two instrumentation tests and one new test class,
so the counts must be reconciled from current execution.

## 2. Current authoritative counts (this correction task)

### 2.1 Full offline suite — `./gradlew cleanTest test --offline`

| Metric | Value |
|---|---|
| Test classes | **179** |
| Tests | **1462** |
| Failures | **0** |
| Errors | **0** |
| Skipped | **0** |

Command exit: `BUILD SUCCESSFUL` (`logs/FULL_SUITE_RUN.log`, `EXIT=0`).

### 2.2 Focused instrumentation / ecology suite (§10 step 2)

`./gradlew cleanTest test --offline --tests <7 classes>` — exit `BUILD SUCCESSFUL`
(`logs/FOCUSED_SUITE_RUN.log`).

| Class | Tests | Failures | Errors | Skipped |
|---|---|---|---|---|
| `com.utdmod.ecology.S3BInstrumentationTelemetryTest` | 18 | 0 | 0 | 0 |
| `com.utdmod.replay.S3BInstrumentationQueueOverflowTest` | 2 | 0 | 0 | 0 |
| `com.utdmod.ecology.S3BRecoveryCorrectionTest` | 20 | 0 | 0 | 0 |
| `com.utdmod.ecology.RegionEcologyVisualWiringTest` | 5 | 0 | 0 | 0 |
| `com.utdmod.field.PathGateTelemetryTest` | 4 | 0 | 0 | 0 |
| `com.utdmod.experiment.ExperimentLoggerAccountingTest` | 3 | 0 | 0 | 0 |
| `com.utdmod.replay.S3BNonBlockingPersistTest` (new, Req A) | 5 | 0 | 0 | 0 |
| **Focused total** | **57** | **0** | **0** | **0** |

### 2.3 Reconciliation of the three figures

| Figure | Classes | Tests | Explanation |
|---|---|---|---|
| Earlier implementation report | 4 | 47 | Under-counted and omitted two classes; superseded |
| Earlier test report / summary | 6 | 50 | Correct at that time |
| **This correction (focused, 6 review classes)** | 6 | **52** | 18 + 2 + 20 + 5 + 4 + 3 — grew by 2 |
| **This correction (focused, incl. new Req-A class)** | **7** | **57** | +5 for `S3BNonBlockingPersistTest` |

The two added tests are within `S3BInstrumentationTelemetryTest`:
`schedulerNegativeOutcomesAreDistinguishable` (Req D) and
`terrainMutationAndSubsequentObservationEstablishSameSessionPersistence` (Req C), which took it from 16
to 18. The new class `S3BNonBlockingPersistTest` (Req A) adds 5.

### 2.4 Full-suite delta vs the prior baseline

Prior reported baseline: 178 classes, 1455 tests. Current: 179 classes, 1462 tests.
Delta: **+1 class, +7 tests** = the new `S3BNonBlockingPersistTest` (+5) plus the two new
`S3BInstrumentationTelemetryTest` cases (+2). No pre-existing test was removed, renamed or skipped.

## 3. Parameterized / generated cases (§8)

A repository-wide search for `@ParameterizedTest`, `@RepeatedTest`, `@TestFactory`, `@ValueSource`,
`@MethodSource` found **no matches** anywhere under `src/test/java/com/utdmod`. Every count above is a
plain `@Test` method; **no reported count includes a parameterized or generated case**. The
`skipped` column is 0 for every class, so no test was silently disabled.

## 4. Correction of the documentation

The erroneous "47 focused tests across four classes" figure is not edited in place (the earlier package
is preserved unmodified). This additive report supersedes it, and the authoritative figure is
**57 focused tests across 7 classes (52 across the 6 original classes), full suite 1462 tests across 179
classes, 0 failures / 0 errors / 0 skipped**.

## 5. Verdict

Requirement E is **satisfied**: the 47/4 vs 50/6 discrepancy is explained (an under-counted earlier
report), the current counts are stated exactly per class, focused and full-suite totals are reconciled,
failures/errors/skipped are all zero, and the parameterized-case question is answered (none exist).
