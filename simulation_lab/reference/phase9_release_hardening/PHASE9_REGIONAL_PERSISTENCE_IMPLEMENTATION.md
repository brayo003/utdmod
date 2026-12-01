# Phase 9 — Regional Persistence Implementation

**Status:** Implemented, headlessly tested, live-restart verified
**Core files:** `RegionPersistentState.java`, `RegionManager.java`, `RegionEcologyManager.java`, `Region.java`, `UTDMod.java`

---

## 1. Implementation summary [measured from source diff]

### 1.1 `RegionPersistentState`

New `PersistentState` subclass, file id `utd_region_state`, attached to the overworld state
manager.

- `SCHEMA_VERSION = 1`, minimum supported version `1`.
- `RETENTION_GRACE_MS = 7 days`, `MAX_RECORDS = 4096`.
- `RegionRecord` stores identity, world, membership, age, maturity, state, `RegionHistory`,
  stress, low-tension ticks, previous state, last-seen tick/epoch, and live flag.
- `TYPE` uses `fromNbt`/`writeNbt`; no DataFixer, because migration is explicit.
- Malformed/unsupported records are quarantined and re-emitted verbatim rather than discarded.

### 1.2 `RegionManager`

- Hydrates live regions and the identity allocator from the persisted records before refresh
  reconstructs views.
- Captures identity/membership/age/maturity/state/history into the persistent state on refresh.
- `persistNow(MinecraftServer)` captures immediately and marks the state dirty, used at shutdown.
- Emits region-change notifications through the public API.
- Does not own or duplicate chunk substrate data; region membership remains a view over loaded
  substrate.

### 1.3 `RegionEcologyManager`

- Added snapshot/restore APIs for ecology history, stress and low-tension/hysteresis progress.
- Pruning keeps durable records according to the persistent-state policy, so an unloaded region
  does not lose history merely because its chunks are not loaded.
- Existing `RegionHistory` counters are restored, not recomputed from current chunks.

### 1.4 `UTDMod`

- `SERVER_STOPPING` calls `ExperimentLogger.logRunEnd(...)`, then
  `RegionManager.persistNow(server)`, then flushes semantic telemetry.
- World-load reinitialization is scoped to the overworld and also clears per-player caches
  (`ActionBarQueue`, movement position cache) to avoid stale state across worlds/reconnects.

### 1.5 NBT shape

Top-level: schema version, allocator, record list, quarantined raw records.
Each record: identity/world/age/maturity/state/previous/stress/lowTension/lastSeen/live plus an
ordered chunk list. Chunk substrate remains in `ChunkTensionData` (`FIELD_CONTRACT_VERSION = 3`).

## 2. Regression tests [measured]

`RegionPersistentStateTest` covers:

- save/reload round-trip;
- identity, membership, age, maturity, state and history preservation;
- allocator continuity across repeated cycles;
- multiple regions and duplicate identity handling;
- split/merge across refresh;
- disappearance/reappearance and grace retention;
- legacy/malformed/unsupported data quarantine;
- repeated save/load without drift.

`RegionIdentityTest`, `RegionEcologyManagerTest` and the existing chunk persistence tests also
pass. Full suite: **723 tests, 104 classes, 0 failures/errors/skips**.

## 3. Live restart evidence

See `PHASE9_REGIONAL_RUNTIME_VALIDATION.md`. Key measured sequence on the disposable server:

| Point | Identity | Chunks | Age | Maturity | Mined |
|---|---:|---:|---:|---:|---:|
| Before restart | 2 | 5 | 30 | 0.0136 | 87 |
| After clean stop/restart | 2 | 5 | **46** | **0.0202** | **87** |
| Later contraction | 2 | 1 | 91 | 0.0283 | 90 |

The persisted file existed at `world/data/utd_region_state.dat`. Age did not reset to 1/5 and
history did not disappear.

## 4. Deliberate scope boundaries

- No duplicate chunk persistence layer.
- No region reconstruction from arbitrary current substrate when an identity record exists.
- No new dependency.
- No CLASS D ecology activation.
- No unrelated mechanic changed.

## 5. Known limitations

- Live split into two surviving regions and live merge were not staged; deterministic unit tests
  cover those rules.
- Retention uses a wall-clock grace window; clock changes affect pruning timing only.
- The 4096-record cap is a safety bound, not a tested scale target.

## 6. Measured evidence vs interpretation

**Measured:** NBT fields, restart values, file presence, test counts.

**Interpretation:** the inheritance/merge/retention policy and the claim that this is the
minimum complete durable state. The live restart proves the core identity/age/history case; the
broader lifecycle rules are validated by tests, not by every live shape.
