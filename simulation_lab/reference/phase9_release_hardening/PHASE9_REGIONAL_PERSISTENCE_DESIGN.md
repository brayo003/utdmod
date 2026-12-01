# Phase 9 — Regional Persistence Design

**Status:** Design implemented and tested
**Goal:** Make stable regional identity, membership, age, state and history survive unload,
save, shutdown and restart without duplicating chunk substrate persistence.

This report describes the design. Implementation details are in
`PHASE9_REGIONAL_PERSISTENCE_IMPLEMENTATION.md`; live results are in
`PHASE9_REGIONAL_RUNTIME_VALIDATION.md`.

---

## 1. Problem statement [measured Phase 8]

Phase 8 restart test observed region age `955 → 5` and one region disappeared. `RegionManager`
reconstructed regions from currently loaded substrate, while identity, age, maturity and
`RegionHistory` were in-memory maps. There was no world-level persistent state for regions.

The chunk substrate already persisted correctly. The defect was confined to derived regional
metadata.

## 2. Storage choice [interpretation]

Minecraft 1.20.4 `PersistentState`, attached to the overworld's
`PersistentStateManager` under the id `utd_region_state`. One file covers regions in every
dimension because each record includes its world key.

Reasons:

- world-level lifecycle and save hooks are already handled by the platform;
- no new dependency;
- no duplication of per-chunk substrate NBT;
- a single schema/version boundary is easy to audit;
- the file is human-inspectable via NBT tooling.

The file is `world/data/utd_region_state.dat` on the disposable server.

## 3. Persisted record

Minimum complete state for one stable identity:

| Field | Purpose |
|---|---|
| `identityId` | stable region identity; primary key |
| `world` | dimension registry key |
| `chunks` | member chunk positions |
| `age` | region age (does not reset on reload) |
| `maturity` | environmental summary |
| `state` | region state name |
| `history` | trees/mined/fires/structures/animals/crops counters |
| `stress` | ecology stress |
| `lowTensionTicks` | hysteresis progress |
| `previousState` | hysteresis context |
| `lastSeenTick`, `lastSeenEpochMs` | retention/grace decisions |
| `live` | whether the identity matched a live region during the last capture |
| schema/version | migration and quarantine |

Transient caches (interpretation scratch, per-tick accumulators, transport work buffers) are not
persisted.

## 4. Identity lifecycle

**[interpretation, implemented deterministically]**

- **Formation:** a newly formed region receives the next identity from a persisted allocator.
- **Continuation:** a live region with the same identity keeps its record and increments age.
- **Split:** the child that contains the predecessor's anchor/largest surviving area inherits
  the identity; other children receive new identities. The rule is deterministic and unit-tested.
- **Merge:** the lower stable identity survives; the absorbed identity is recorded as merged and
  retired after the grace window. Counters that can be safely combined are combined; no
  duplicate identity remains live.
- **Disappearance:** a record that no longer matches a live region is retained for a grace
  window (7 days) and is then eligible for pruning, bounded by `MAX_RECORDS = 4096`.
- **Unload/reload:** unloading a chunk does not delete a region record. Re-loading the same
  identity restores it.
- **Allocator continuity:** the next identity value is persisted so restart cannot reuse an
  identity that is still retained.

## 5. Migration, corruption and safety

- `SCHEMA_VERSION = 1`; `MIN_SUPPORTED_SCHEMA_VERSION = 1`.
- Unknown future schema or malformed records are quarantined and re-emitted verbatim on the
  next save, so a downgrade or hand edit cannot silently destroy data.
- Missing world/identity/membership fields are rejected without corrupting the rest of the file.
- Duplicate identities are resolved deterministically; a duplicate is not allowed to overwrite a
  live record.
- Missing or malformed regional data falls back to safe construction from loaded substrate; the
  world is not corrupted.
- Chunk substrate read/write remains independent and unchanged.

## 6. Save and capture points

- Capture on region refresh after identity/membership/age/history changes.
- Explicit `RegionManager.persistNow(server)` on `SERVER_STOPPING`, before vanilla saves worlds.
- Hydration on world load / first region access.
- Region-change listener notifications for companion mods (`CREATED`, `STATE_CHANGED`,
  `DESTROYED`, `MERGED`).

## 7. Test matrix

| Case | Covered by |
|---|---|
| Save/reload round-trip | `RegionPersistentStateTest` |
| Age/state/identity/membership/history preservation | `RegionPersistentStateTest` |
| Split/merge across refreshes | `RegionPersistentStateTest`, `RegionIdentityTest` |
| Unload/reload, disappearance/reappearance | `RegionPersistentStateTest` |
| Multiple regions, duplicate identity | `RegionPersistentStateTest` |
| Legacy/malformed/unsupported data | `RegionPersistentStateTest` |
| Allocator continuity and repeated cycles | `RegionPersistentStateTest` |
| Chunk persistence independent | existing chunk persistence tests + live restart |

## 8. Known limitations

- Live validation exercised persistence across restart and a contraction from 5 chunks to 1.
  A true live split into two surviving child regions and a true live merge were not staged.
  Their deterministic rules are unit-tested, not live-proven.
- Retention uses wall-clock `lastSeenEpochMs` in addition to world ticks; a system clock jump can
  affect pruning timing, not identity restoration.
- The cap is a safety bound, not a scale test.

## 9. Measured evidence vs interpretation

**Measured:** file location, persisted values, restart age/history restoration, test coverage.

**Interpretation:** the choice of `PersistentState`, the split/merge inheritance rules and the
grace-window policy. Those are design decisions, explicitly not presented as measured runtime
facts beyond the tested cases.
