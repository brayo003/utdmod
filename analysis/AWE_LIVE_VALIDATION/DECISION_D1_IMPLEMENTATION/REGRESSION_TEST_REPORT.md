# REGRESSION_TEST_REPORT.md
## Decision D1 — Focused Regression Tests

**Test class:** `src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java`  
**Framework:** JUnit 5, headless (no Minecraft client/server or `Blocks` registry initialization)  
**Focused command:**

```bash
./gradlew test --tests com.utdmod.tension.TerrainWearArbitrationTest --rerun-tasks
```

**Focused result:** `BUILD SUCCESSFUL` — **8 tests, 8 passed, 0 failed, 0 errors, 0 skipped**.

---

## 1. Required coverage mapping

| # | Required test | Test method | Result |
|---|---|---|---|
| 1 | Active claim rejects restoration | `activeDurableWearClaimRejectsEcologicalRestoration` — claims the cell at `(10, -6)` and asserts `DIRT` and `COARSE_DIRT` restoration are rejected | PASS |
| 2 | No claim permits restoration (subject to safety) | `noDurableWearClaimPermitsEcologicalRestoration` — no ledger and zero-wear ledger allow `DIRT`/`COARSE_DIRT`; `DIRT_PATH`, `GRASS_BLOCK`, `OTHER` and null inputs remain rejected | PASS |
| 3 | Expired claim permits restoration | `expiredDurableWearClaimRestoresEligibility` — runs production `ChunkTensionData.decayTraversalExposure()` until wear reaches zero, confirming rejection before expiry and eligibility after | PASS |
| 4 | Persisted claim blocks | `persistedDurableWearClaimSurvivesRoundTripAndStillBlocksRestoration` — NBT `writeNbt`/`fromNbt` round trip preserves the claim and rejection; normal decay then restores eligibility | PASS |
| 5 | Different position does not block | `claimAtAnotherPositionDoesNotBlockUnclaimedTarget` — blocks same-cell position `(11,-7)`, leaves same-chunk cell 7 `(13,-12)` and same local cell in another chunk `(26,-6)` restorable | PASS |
| 6 | Exact expiry boundary semantics | `durableWearExpiryBoundaryFollowsLedgerPruneAndIntegrationStepSemantics` — verifies `durableWear == 0.5` is retained by `decay` (strict `< 0.5` prune), still active at `> 0.0`, then pruned to zero next step; also verifies a `0.5` claim is active immediately before and expires on the first production integration decay step | PASS |
| 7 | Repeated road-wear/restoration attempts do not oscillate | `repeatedRoadWearAndRestorationAttemptsDoNotOscillateWhileClaimed` — 100 alternating road-wear/restoration attempts while claimed settle at `DIRT` with 0 accepted restorations and 1 transition total | PASS |
| + | Ecology-before-road order remains valid | `ecologyRestoreBeforeRoadClaimIsAllowedThenClaimStabilizesColumn` — unclaimed `DIRT` restores first; a later road claim re-wears grass once and subsequent restoration attempts are rejected | PASS |

---

## 2. Test seam note

As documented in `TerrainSystemIntegrationTest`, the unit-test source set cannot initialize
`net.minecraft.block.Blocks`, so the live `ServerWorld.setBlockState` write is exercised only at
runtime. The tests call the production `TerrainMutationSafety` claim and restoration-eligibility
predicates with real `ChunkTensionData`, `SpatialTrafficLedger`, `NbtCompound` and choreography
matching the production chunk/cell mapping. All other terrain safety rules are checked through
the same production predicates. No test asserts arbitrary world generation or timing.

The focused class was also included in the full forced suite (see
`AUTOMATED_VALIDATION_REPORT.md`): 8/8 passed there as well.
