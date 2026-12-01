# Regression Test Results (full suite)

**Status:** AUTOMATED-TEST VALIDATED

---

## 1. Exact commands and results

| Command | Observed |
|---|---|
| `./gradlew test` | `BUILD SUCCESSFUL` |
| `./gradlew verifyReference verifyPhase2Arithmetic verifyProductionParity verifyPhase3` | `BUILD SUCCESSFUL` |

The candidate JAR was produced by the candidate build (present on disk at
`build/libs/utdmod-1.4.0-road-ecology.jar`, mtime `2026-11-17 03:52`).

Aggregate derived directly from `build/test-results/test/*.xml` (newest file mtime
`2026-11-17 03:53:09 +0300`, matching the candidate build):

```
suites=114  tests=860  failures=0  errors=0  skipped=0
```

## 2. Baseline comparison (PART VIII)

| Metric | Phase 9.1 baseline | This candidate | Δ |
|---|---|---|---|
| Test classes (suites) | 104 | 114 | +10 |
| Tests | 725 | 860 | +135 |
| Failures | 0 | 0 | 0 |
| Errors | 0 | 0 | 0 |
| Skipped | 0 | 0 | 0 |

No existing test was removed or weakened. The full suite (not only new tests) was run.

## 3. Static / parity gates

| Gate | Observed |
|---|---|
| `verifyReference` | `SELF-TEST SUMMARY: passed=16 failed=0` |
| `verifyPhase2Arithmetic` | `PHASE 2 ARITHMETIC SUMMARY: passed=14 failed=0` |
| `verifyProductionParity` | `CONTRACT OK entries=30 manifestSha256=390fdd18…` · `PARITY SUMMARY: fixtures=28 status=PASS` |
| `verifyPhase3` | `PHASE 3 SUMMARY: failures=0` |

## 4. Road-relevant suites

| Suite | Tests |
|---|---|
| `com.utdmod.tension.SpatialRoadWearTest` | 22 |
| `com.utdmod.tension.TraversalLedgerTest` | 16 |
| `com.utdmod.core.MovementDiscontinuityTest` | 5 |
| `com.utdmod.core.TerrainSystemIntegrationTest` | 9 |

All pass.

## 5. Interpretation caveat

A passing unit test is **not** proof of Minecraft gameplay behaviour. Gameplay road formation remains
**NOT TESTED — FINAL GAMEPLAY DEFERRED**.

## 6. Candidate artifact hash

`build/libs/utdmod-1.4.0-road-ecology.jar` —
`1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`.
