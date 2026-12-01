# AWE-6 — Persistence Report

**Stage:** AWE-6 — Persistence and Dormant Evolution
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19
**Evidence:** `analysis/AWE6_VALIDATION/persistence.csv`, `configuration.csv`, `experiments.csv` (E5, E8, E9, E11)

---

## 1. What must survive, and where it lives

AWE-6 persists the minimum state required to reconstruct autonomous evolution, without duplicating
authoritative data.

| Requirement (`uul` §9.2) | Durable owner | AWE-6 action |
|---|---|---|
| Environmental process state | `LocalEcologyState.environment` → `RegionPersistentState.localUnits[].eco.env` | none (already durable) |
| Relevant substrate state | `ChunkTensionData` (v4) | none |
| Regional history | `RegionPersistentState.RegionRecord.history` (six counters) | none |
| Last simulation time | `LocalEcologyState.environmentLastStepTick` → `eco.envtick` | **now world time** |
| Required model version | `LocalEcologyState` `tbase` marker + `RegionPersistentState.schemaVersion` | **additive marker** |
| Deterministic recovery state | succession compound + timestamp + per-unit clock base | preserved |

No per-tick history is stored. No second copy of region history is written into each chunk unit.

---

## 2. Durable layout

```
utd_region_state.dat  (gzip NBT, attached to the overworld, atomic write)
├── schemaVersion = 2
├── nextIdentityId
├── totalRegionsCreated
├── regions[]                     schema-2 region records (unchanged)
└── localUnits[]                  additive, capped at 32768
    ├── world = "minecraft:overworld"
    ├── x, z
    └── eco                       LocalEcologyState
        ├── s      succession compound
        ├── env    seven environmental quantities
        ├── dist   chunk-local disturbance accumulator
        ├── type   dominant recent event (string)
        ├── tick   last local update (world time)
        ├── envtick last environmental step (world time)
        └── tbase  clock-base marker (1 = world time)   ← AWE-6
```

`localUnits` is a top-level sibling of `regions`. A reader that predates local ecology ignores the
unknown key; a save that predates local ecology simply has no units and is migrated by absence. This
is why `SCHEMA_VERSION` does not change.

---

## 3. New and changed fields

| Field | Type | Purpose | Bounds | Default | Migration | Copy | Reset | Serialization | Continuation |
|---|---|---|---|---|---|---|---|---|---|
| `envtick` | long | persisted world-time baseline for dormant Δt | `>= 0`; clamped on set | `0` (never stepped) | legacy value cleared when `tbase` absent | copied | `0` | NBT long | Δt from this value; advances to `plan.nextTick()` |
| `tbase` | int | distinguishes world time from the pre-AWE-6 session counter | `>= 1` after load; writers emit `1` | `1` for new units | missing → treat as legacy, clear `envtick`, mark world time | copied | `1` | NBT int | makes `envtick` comparable across restart |
| `tick` | long | last local ecological update | `>= 0` | `0` | unchanged (not clock-critical) | copied | `0` | NBT long | informational; not used for Δt |

Everything else in `eco` is written by the pre-existing AWE-1..AWE-5 contract and is unchanged.

`tbase` is the only new persisted field. Cost: 4 bytes plus key overhead, measured at **12 bytes**
per unit (332 → 344 uncompressed).

---

## 4. Size and bounds

| Quantity | Value | Source |
|---|---:|---|
| `LocalEcologyState` uncompressed NBT | 344 bytes (no disturbance) / 352 (with) | E15 / E8 |
| `RegionPersistentState.MAX_LOCAL_UNITS` | 32,768 | existing cap, unchanged |
| `RegionPersistentState.MAX_RECORDS` | 4,096 | existing cap, unchanged |
| Writes per unit per save | 1 | list, no duplication |
| Predictable worst-case unit payload | ≈ 32,768 × ~352 B ≈ 11 MB uncompressed before gzip | derived |

The list is capped on **write** and on **read**, so a hand-edited or future file cannot expand it.
Each unit is one bounded compound; there is no unbounded per-unit sublist.

---

## 5. Migration matrix

| Loaded state | `tbase` | `envtick` | Behaviour | Verdict |
|---|---|---|---|---|
| Fresh unit | written `1` | `0` | first live step sets baseline | OK |
| AWE-6 unit | `1` | world tick | dormant Δt computed normally | OK |
| Pre-AWE-6 unit | absent | session counter | timestamp cleared to `0`; all ecology preserved; new baseline on next step | **migrated** |
| Pre-spatial save | — | — | no `localUnits`; healthy default per chunk | **migrated by absence** |
| Corrupt unit (bad world id / missing world) | — | — | entry skipped, rest of the list loads | OK |
| Unknown extra keys | — | — | ignored | OK |
| Future schema region record | — | — | quarantined and re-emitted, not interpreted | OK (pre-existing) |
| `tbase` present, `envtick` absent | `1` | — | timestamp stays `0` | OK |
| `envtick` negative | any | negative | `setEnvironmentLastStepTick` clamps to `0` | OK |

No schema bump is required. No old file is rewritten in place merely because it is old: migration
happens in memory on load and is persisted by the next normal save.

---

## 6. Write path and atomicity

AWE-6 does not change the persistence write path:

- `RegionPersistentState.save(File)` writes a sibling `.tmp`, forces it, then atomically moves it over
  the target (AWE-5 `G-16` contract).
- `RegionManager.persistNow` captures on server stop; a periodic capture runs on the existing
  cadence.
- `snapshotLocalForPersistence()` produces copies in deterministic `(world, x, z)` order and caps the
  list at 32768.
- `restoreLocalFromPersistence` re-inserts copies on hydration.

A crash therefore leaves either the previous complete file or the new complete file, never a
truncated unit list.

---

## 7. Continuation contract

The only continuation input is `envtick`. The invariant is:

```
newEnvtick = oldEnvtick + processedTicks
```

- `processedTicks <= 2400` per invocation;
- the remainder is `nowTick - newEnvtick`, never stored separately;
- a deferred (null-context) call leaves `envtick` untouched;
- a same-tick repeat is rejected by the cadence check and the per-unit guard.

E5 advances 10 × 10 simulated minutes with an NBT round trip each cycle and ends bit-identical to an
uninterrupted reference (`maxDelta = 0.0`, `envtick = 120500`). E8 saves, restores, then advances both
copies 10 simulated minutes (`maxDelta = 0.0`). E6 drains a 200 s interval in two bounded
invocations with exact total time.

---

## 8. Retention and durability

| Class | In-memory rule | Durable rule |
|---|---|---|
| Initialized unit | survives the 6000-tick grace; evicted only under the 32768 cap | written by the normal capture/save path |
| Uninitialized unit | evicted after 6000 ticks | may be captured if present at save time; its absence is equivalent to a fresh unit |
| Live unit | never evicted | same |

Eviction removes the **cache entry**, not the file record. A later hydrate restores a saved unit.
Beyond the hard cap, an evicted persistent unit can lose at most one persistence interval of
unsaved in-memory evolution; this is the documented, bounded cost of the 32768-unit memory cap.

---

## 9. What is deliberately not persisted

| Item | Why not |
|---|---|
| Dormant remainder counter | redundant; it is `nowTick - envtick` |
| `lastCatchUpTickByChunk` | transient duplicate-call guard; a restart cannot resurrect the same tick |
| Transient cache age (`localLastSeenTick`) | session-scoped in-memory bookkeeping |
| Performance/diagnostic counters | not required to reconstruct evolution |
| Per-tick history | explicitly discouraged by `uul` §9.2 |
| Blocks placed by AWE-5 | vanilla chunk persistence; AWE-6 adds no ledger |
| A second copy of region history | forbidden duplication |

---

## 10. Evidence

| Check | Result |
|---|---|
| NBT byte round trip (all fields) | PASS, `maxDelta = 0.0` |
| Save/restore continuation | PASS, `maxDelta = 0.0` |
| Legacy `tbase` migration | PASS, timestamp cleared, ecology preserved |
| `copy()` preserves timestamp | PASS |
| `reset()` clears baseline | PASS |
| `RegionPersistentState` unit round trip | PASS, 1 unit, timestamp 12345 preserved |
| Schema version | 2, unchanged |
| Serialized size | 352 bytes with disturbance; 344 without |
| 10 unload/reload cycles | PASS, exact |
| Persistent vs transient retention | PASS |

Unit coverage: `LocalEcologyStateTimeBaseTest` (5), `RegionEcologyPersistentRetentionTest` (4),
`RegionEcologyDormantStepTest` (3), plus the existing `RegionPersistentStateLocalEcologyTest` and
`LocalEcologyStateEnvironmentTest`, all green.

---

## 11. Non-claims

1. A real `.dat` file was not written by a running server; byte-level NBT round trips and the
   `RegionPersistentState` write path are exercised headlessly, but world-save durability and crash
   atomicity in a live process are `NOT EXERCISED`.
2. A real chunk unload/reload and a real server restart are `NOT EXERCISED`.
3. Migration is verified for the documented shapes (missing `tbase`, missing `localUnits`, corrupt
   entries); an exhaustive DataFixer-style matrix across every historical schema is not claimed.
4. The 32768-unit cap is a memory bound, not a guarantee that every explored chunk is retained
   indefinitely.
