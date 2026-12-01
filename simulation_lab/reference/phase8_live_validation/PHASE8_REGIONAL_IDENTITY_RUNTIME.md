# PHASE 8 REGIONAL IDENTITY AT RUNTIME

**Status:** Partially verified / **Blocked on durability**
**Verdict:** in-process identity assignment works; identity and history **do not survive restart or
unload**

This report separates three claims that are easy to conflate:

1. identity is assigned and inherited correctly within a process — **verified**;
2. identity is observable to players/diagnostics — **verified**;
3. identity and regional history are durable — **NOT verified; known unimplemented**.

---

## 1. Two numbering schemes

| Scheme | Where | Lifetime |
|---|---|---|
| `Region.id` (1..N refresh index) | `[REGIONS] Region N …`, `[REGION] region=x,x` grid | reassigned every refresh |
| `Region.identityId` | `[PLAYER_ENTER_REGION] region=N`, ecology history key | monotonic allocator `nextIdentityId`, never reused **within a process** |

`RegionManager.nextIdentityId` starts at `1` on every JVM start (`RegionManager.java:44`), so it is
monotonic per process, not per world.

Runtime evidence for the distinction:

- `[REGIONS]` printed only `Region 1` and `Region 2` across the session (refresh indices).
- `[PLAYER_ENTER_REGION]` printed `region=1`, `region=2`, **and `region=3`** — three identity ids
  were allocated even though only two regions were ever concurrently summarised.

Identity 3 is the runtime fingerprint of an in-memory allocator that keeps climbing when a region
is dissolved and a new one formed. This is exactly what a non-durable identity allocator looks
like, and it is why identity 3 has no matching `[REGIONS] Region 3` block: no refresh ever saw
three live regions.

---

## 2. In-process identity behaviour (verified)

### 2.1 Formation and growth

```
17:08:36  Region 1 state=DORMANT size=1 centroid=(11.5,12.0)      ← first chunk
          Region 1 state=DORMANT size=2 centroid=(11.5,12.0)      ← growth to 2 chunks
```

`size=1` appeared once and then `size=2` for the rest of the run. This is region **growth**
(second mined chunk joined), not a split. The identity stayed `1` throughout, so growth preserves
identity as intended.

### 2.2 Second, independent region

```
17:27:49  Region 2 state=DORMANT size=1 age=5   centroid=(32.0,32.0) meanT=0.0451
17:27:54  Region 2 state=DORMANT size=1 age=10  meanT=0.0327
17:27:59  Region 2 state=DORMANT size=1 age=15  meanT=0.0247  meanMem=0.0016 maturity=0.0028
```

A distant region received a distinct identity (2) and a distinct centroid. No aliasing with
Region 1 occurred: the player-entry log shows `region=1` and `region=2` as separate values, and
history counters are keyed per identity.

### 2.3 Split / merge

| Event | Observed |
|---|---|
| Split (one region → two components) | **not exercised** in this runtime session |
| Merge (two regions → one) | **not exercised** |
| Growth (1 chunk → 2 chunks) | observed once, identity preserved |

The Phase 7 split/merge identity logic is covered by the 664-test suite; Phase 8 did **not** create
a live split, so it does not claim runtime validation of split identity.

---

## 3. Identity across restart (failed)

```
pre-stop  : [REGIONS] Region 1 state=STRAINED size=2 age=955 meanMem=0.1996
post-start: [REGIONS] Region 1 state=DORMANT  size=2 age=5   meanMem=0.1279
```

- The region was recreated with **age 5**, not 955. Age is not restored.
- The state reset from STRAINED to DORMANT even though the restored chunk memory (0.1279) was
  carried over.
- The distant Region 2, unloaded at save time, did not reappear at all (`Regions=1`).

Root cause is structural and visible in source:

| Class | Persists to disk? |
|---|---|
| `ChunkTensionData` | **Yes** — `extends PersistentState`, key `chunk_tension_data` |
| `ResearchPlayerPersistence` | **Yes** — `extends PersistentState` |
| `RegionManager` | **No** — static in-memory maps only |
| `RegionEcologyManager` | **No** — static maps, documented as transient |
| `RegionHistory` | **No** — no `NbtCompound` writer/reader at all |

`RegionEcologyManager.IDENTITY_CACHE_RETENTION_TICKS = 6000` is explicitly documented in source as
a cache-retention grace period, **not** durable storage. There is no `PersistentState` in the
region path, therefore no possible runtime result other than a reset could occur.

---

## 4. Regional history counters

`RegionHistory` declares seven fields: `treesCut`, `blocksMined`, `firesStarted`,
`structuresBuilt`, `animalsKilled`, `cropsHarvested`, `age`.

| Field | Has a producer in the live path? | Phase 8 observation |
|---|---|---|
| `blocksMined` | yes | incremented by mining and by deduped logs |
| `treesCut` | yes | 2 cuts from 5 logs (SCENARIO_C §3) |
| `animalsKilled` | yes (`AFTER_DEATH`) | not exercised (peaceful) |
| `cropsHarvested` | yes (mature crop break) | not exercised |
| `firesStarted` | **no producer** | unsupported |
| `structuresBuilt` | **no producer** | unsupported |
| `age` | derived from region lifetime | resets on restart |

So even the *counters that exist* are in-memory only and lose their values at restart. They were
observed to increment correctly within a run (see forestry), and that is the limit of the claim.

---

## 5. What is safely claimable

| Claim | Verdict |
|---|---|
| Identity ids are allocated monotonically within a process | **Verified** |
| Growth preserves identity | **Verified** |
| Independent regions get distinct identities | **Verified** |
| Identity is visible to player-entry diagnostics | **Verified** |
| Identity/history survive unload | **Failed** (Region 2 vanished) |
| Identity/history survive restart | **Failed** (age 955 → 5) |
| Split/merge identity at runtime | **Not attempted** |
| Durable `RegionHistory` | **Blocked** — unimplemented |

---

## 6. Verdict

**Blocked on durability.** In-process regional identity works and is observable, but the Phase 7
remediation did not add persistence to `RegionManager`/`RegionEcologyManager`/`RegionHistory`, and
Phase 8 runtime behaviour confirms it: ages reset, a region disappears on unload, and history is
lost. This must not be reported as working regional history. It is the principal remaining
capability gap alongside the unimplemented fire/structure counters.
