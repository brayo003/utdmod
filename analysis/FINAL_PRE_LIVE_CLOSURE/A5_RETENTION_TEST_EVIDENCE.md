# A5 — Retention Test Evidence

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## Suite

| Suite | Tests | Result | File |
|-------|-------|--------|------|
| `SubstrateRetentionManagerTest` | 13 | 0 failures / 0 errors / 0 skipped | `src/test/java/com/utdmod/tension/SubstrateRetentionManagerTest.java` |

Command: `./gradlew test --tests com.utdmod.tension.SubstrateRetentionManagerTest`
(raw JUnit XML: `build/test-results/test/...SubstrateRetentionManagerTest.xml`).

## Covered cases `[TEST]`

| Test method | Requirement covered |
|-------------|---------------------|
| `activeWhenLoadedOrTransient` | ACTIVE classification (loaded / TRANSIENT / LIVE) |
| `dormantWithinWindowAndExpiredBeyondIt` | DORMANT→EXPIRED eligibility boundary |
| `dormantToActiveRestoration` | dormant-to-active restoration |
| `stepIsBoundedByBudget` | bounded retention work per tick (budget 64 over 1,000 positions) |
| `expiredStateIsArchivedLosslesslyThenEvicted` | archival integrity; evict only after accepted archive |
| `noAccidentalLossWhenArchivalRefused` | no loss of region history when archival refused |
| `onePassArchivesDeterministicallyAndCoversEveryExpiredPosition` | full coverage + determinism (500 positions) |
| `archivedPositionsAreDeterministicallyOrdered` | deterministic ordering `(lastActiveTick, x, z)` |
| `duplicateArchivalIsSuppressed` | duplicate archival prevention |
| `rejectNewPolicyPreservesExistingHistory` | capacity enforcement — REJECT_NEW |
| `evictOldestPolicyAdmitsNewestWithinCapacity` | capacity enforcement — EVICT_OLDEST |
| `unboundedArchiveNeverEvicts` | unbounded default never evicts (10,000 entries) |
| `archivedSnapshotPreservesAllPersistedFields` | reference integrity — every persisted field preserved |

## Requirement → test mapping (A5 "Required tests")

Active-to-dormant: `dormantWithinWindowAndExpiredBeyondIt`.
Dormant-to-active: `dormantToActiveRestoration`.
Expiration eligibility: `dormantWithinWindowAndExpiredBeyondIt`.
Archival integrity: `expiredStateIsArchivedLosslesslyThenEvicted`, `archivedSnapshotPreservesAllPersistedFields`.
Restart persistence: covered by the unchanged resident-map persistence path (see `ChunkTensionPersistenceTest`); the archive itself is not persisted (documented limitation).
Capacity enforcement: `rejectNewPolicyPreservesExistingHistory`, `evictOldestPolicyAdmitsNewestWithinCapacity`, `unboundedArchiveNeverEvicts`.
Deterministic ordering: `archivedPositionsAreDeterministicallyOrdered`, `onePassArchivesDeterministicallyAndCoversEveryExpiredPosition`.
Duplicate archival prevention: `duplicateArchivalIsSuppressed`.
Reference integrity: `archivedSnapshotPreservesAllPersistedFields`.
No accidental loss of region history: `noAccidentalLossWhenArchivalRefused`.
Bounded retention work per tick: `stepIsBoundedByBudget`.

## Result

`[TEST]` All 13 assertions pass; full repository suite = 173 suites / 1,375 tests / 0 failures /
0 errors / 0 skipped at baseline HEAD `6a99775`.
