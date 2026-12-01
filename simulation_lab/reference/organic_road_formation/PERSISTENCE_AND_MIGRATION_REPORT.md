# Persistence and Migration Report (road side)

**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. Road state persistence

- `SpatialTrafficLedger` serialises **sparsely**: only non-zero cells plus the `sampleCursor`.
  `toNbt` / `fromNbt` implement the round-trip.
- Owner: `com.utdmod.tension.ChunkTensionData` stores/restores the ledger per chunk under the
  `spatialTraffic` key (`chunkNbt.put("spatialTraffic", …)` on write; restore on load).
- The ledger therefore rides the **existing** `ChunkTensionData` region persistence and the existing
  `temp → force → atomic move` save discipline. **No new file format** was introduced.

## 2. Robustness

- `fromNbt` ignores out-of-range cell indices rather than corrupting a neighbouring cell.
- Empty ledgers are not emitted (bounded file size).

## 3. Migration

- The road ledger is additive. Chunks saved before this workstream simply have no `spatialTraffic`
  entry and load with an empty ledger — a clean, lossless default. No schema bump was required for
  the road layer itself.
- The **ecology/region** layer did bump its schema to `SCHEMA_VERSION = 2` with
  `MIN_SUPPORTED_SCHEMA_VERSION = 1` (see the ecology and integration reports); the road ledger is
  unaffected by that migration.

## 4. Atomicity

Save atomicity (`temp → force → atomic move`) is preserved from Phase 9.1; the road ledger inherits
it because it is written through the same path.

## 5. Evidence

- `com.utdmod.tension.TraversalLedgerTest` — sparse NBT round-trip, cursor persistence,
  out-of-range index rejection.
- `com.utdmod.core.TerrainSystemIntegrationTest` — road + ecology coexistence for the same chunk over
  a persistence cycle.

## 6. Residual

- Crash-during-save with a populated spatial ledger was exercised at the Phase 9.1 level, not
  re-run for the road layer specifically (**NOT TESTED — FINAL GAMEPLAY DEFERRED**).
