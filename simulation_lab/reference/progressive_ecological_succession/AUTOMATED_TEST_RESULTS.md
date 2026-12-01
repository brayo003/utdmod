# Automated Test Results (ecology)

**Status:** AUTOMATED-TEST VALIDATED

---

## 1. Full suite

| Command | Observed |
|---|---|
| `./gradlew test` | `BUILD SUCCESSFUL` |

Aggregate from `build/test-results/test/*.xml`:

```
suites=114  tests=860  failures=0  errors=0  skipped=0
```

Baseline comparison (PART VIII): Phase 9.1 = 104 suites / 725 tests → 114 suites / 860 tests
(+10 suites, +135 tests), 0 failures / 0 errors / 0 skipped.

## 2. Ecology-relevant suites

| Suite | Tests |
|---|---|
| `com.utdmod.ecology.SuccessionModelTest` | 23 |
| `com.utdmod.ecology.SpatialEcologyTest` | 17 |
| `com.utdmod.ecology.RegionEcologyDisturbanceTest` | 15 |
| `com.utdmod.ecology.EcologySuccessionTest` | 13 |
| `com.utdmod.ecology.LocalEcologyStateTest` | 13 |
| `com.utdmod.ecology.SuccessionStateTest` | 13 |
| `com.utdmod.ecology.RegionEcologyLocalLifecycleTest` | 10 |
| `com.utdmod.ecology.RegionEcologyCacheLifecycleTest` | 5 |
| `com.utdmod.ecology.RegionHistoryCounterTest` | 7 |
| `com.utdmod.core.RegionPersistentStateTest` | 16 |
| `com.utdmod.core.RegionPersistentStateLocalEcologyTest` | 8 |
| `com.utdmod.core.RegionPersistentStateSuccessionTest` | 5 |
| `com.utdmod.core.RegionIdentityTest` | 10 |
| `com.utdmod.core.TerrainSystemIntegrationTest` | 9 |

All pass.

## 3. Gates

| Gate | Observed |
|---|---|
| `verifyReference` | `passed=16 failed=0` |
| `verifyPhase2Arithmetic` | `passed=14 failed=0` |
| `verifyProductionParity` | `fixtures=28 status=PASS; entries=30` |
| `verifyPhase3` | `failures=0` |

## 4. Caveat

A passing unit test is **not** proof of Minecraft gameplay behaviour. Live ecological succession
remains **NOT TESTED — FINAL GAMEPLAY DEFERRED**.
