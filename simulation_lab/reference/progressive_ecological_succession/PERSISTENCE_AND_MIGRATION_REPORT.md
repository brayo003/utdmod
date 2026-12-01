# Persistence and Migration Report (ecology side)

**Class:** `com.utdmod.core.RegionPersistentState` (+ `core.RegionManager` hydrate path)
**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. What is persisted

- **Region records:** durable region identity, age, maturity and the region `SuccessionState`.
- **Local units:** chunk-keyed `LocalEcologyState` (world + `ChunkPos`), so a chunk's local ecological
  condition survives region split and merge.

The state is attached to the overworld `PersistentStateManager`, so one file covers regions in every
dimension.

## 2. Schema

| Constant | Value |
|---|---|
| `SCHEMA_VERSION` | 2 |
| `MIN_SUPPORTED_SCHEMA_VERSION` | 1 |
| `FILE_ID` | `utd_region_state` |
| `RETENTION_GRACE_MS` | 7 days |
| `MAX_RECORDS` | 4096 |
| `MAX_LOCAL_UNITS` | 32768 |

Records are matched to live regions by stable `Region.getIdentityId()`. A record whose identity is no
longer live is retained for the grace window, then pruned — keeping an unloaded region's history while
bounding the file.

## 3. Migration

- `SuccessionState` / `LocalEcologyState` treat every field as **optional** and clamp on load.
- A pre-succession/pre-local save migrates to **healthy defaults**.
- Unknown stage names derive a stage from the progress variables (`deriveStage`).
- Out-of-range / non-finite values are clamped (`SuccessionModel.clamp`).
- **Uninterpretable records** (future schema, corrupt identity/world/chunk data) are **quarantined and
  re-emitted verbatim** on the next save, so a downgrade or hand-edited file cannot silently destroy
  data.
- `RegionManager.hydrate` restores both region and local units once per process.

## 4. Atomicity

Save atomicity (`temp → force → atomic move`) is preserved from Phase 9.1.

## 5. Tests

`com.utdmod.core.RegionPersistentStateTest` (16),
`com.utdmod.core.RegionPersistentStateSuccessionTest` (5),
`com.utdmod.core.RegionPersistentStateLocalEcologyTest` (8),
`com.utdmod.core.RegionIdentityTest` (10),
`com.utdmod.ecology.RegionEcologyCacheLifecycleTest` (5).

## 6. Residual

Multi-region, Nether/End persistence and schema migration were validated at the Phase 9.1 level and
re-exercised by the current passing suite. No **new live** restart campaign was run for the ecology
layer specifically (**NOT TESTED — FINAL GAMEPLAY DEFERRED**).
