# A5 — Retention and Cardinality Policy

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`
Evidence dir: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`
Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## 1. Objective

The retained substrate-state map (`ChunkTensionData`, backed by `SubstrateMutationBoundary`)
must not grow indefinitely without an explicit retention policy. A5 designs and implements a
bounded, lossless lifecycle for retained states.

## 2. Pre-existing state (audited)

`[SRC]` Before A5 the only retention behaviour was a TTL prune:
`ChunkTensionData.pruneInactive(long timeoutMs)` (default ~45 min, extended for high-tension /
contaminated chunks) invoked from `TensionServerTick` roughly every 300 s. There was **no**
active/dormant/expired/archived classification, **no** archival store, **no** formal cardinality
cap and **no** per-tick bounded retention pass. `SubstrateMutationBoundary.RetentionClass`
(`TRANSIENT`, `LIVE`, `DORMANT`) existed but is *descriptive only*.

## 3. Implementation

### 3.1 `RetentionLifecycle` — `src/main/java/com/utdmod/tension/RetentionLifecycle.java` `[SRC]`

Four-state lifecycle with explicit semantics:

| State | Semantics |
|-------|-----------|
| `ACTIVE` | Loaded and participating in normal simulation this tick. |
| `DORMANT` | Retained for continuity/memory/recovery, not requiring active processing; age below the expiration window. |
| `EXPIRED` | No longer eligible for active processing; awaiting a defined retention action (archive). |
| `ARCHIVED` | Historical information preserved through `SubstrateArchive`; no longer resident. |

This is strictly finer-grained than the pre-existing boundary `RetentionClass`.

### 3.2 `SubstrateArchive` — `src/main/java/com/utdmod/tension/SubstrateArchive.java` `[SRC]`

Lossless archive for `EXPIRED` states.

- `OverflowPolicy { UNBOUNDED, REJECT_NEW, EVICT_OLDEST }`; **production default = `UNBOUNDED`**.
- `record Entry(SubstrateState state, long archivedAtTick, long lastActiveTick)` — the resident
  `SubstrateState` is stored as a `snapshotCopy()` so a later mutation of a restored state cannot
  alias the archive.
- Deterministic ordering: `ORDER = (lastActiveTick, x, z)`; `archivedPositions()` returns a stable
  order.
- `archive(...)` is duplicate-suppressed; `restore(pos)` returns the archived state; counters
  `totalArchived / totalEvicted / totalRejected / totalRestored / totalDuplicateSuppressed`.

### 3.3 `SubstrateRetentionManager` — `src/main/java/com/utdmod/tension/SubstrateRetentionManager.java` `[SRC]`

The bounded retention engine.

- `interface RetentionContext` decouples the manager from `ChunkTensionData`:
  `residentPositions()`, `boundaryClass(pos)`, `isLoaded(pos)`, `lastActiveTick(pos)`,
  `snapshot(pos)`, `evict(pos)`.
- `productionDefault()` = `null`-arg engine with an `UNBOUNDED` archive and `maxResident = 0`
  (no enforcement).
- `classify(boundary, loaded, lastActiveTick, nowTick, expirationTicks)`:
  loaded / `TRANSIENT` / `LIVE` → `ACTIVE`; otherwise age ≥ expiration → `EXPIRED` else `DORMANT`.
  `DEFAULT_DORMANT_EXPIRATION_TICKS = 4 h`, `DEFAULT_PASS_INTERVAL_TICKS = 200`.
- `int step(RetentionContext ctx, int budget, long nowTick)`: one bounded pass over a **frozen**
  position list with a persisted cursor. An `EXPIRED` state is archived first and evicted **only if
  archival was accepted** — so a full `REJECT_NEW` archive never silently loses history.
  `passInProgress()`, `counts()`, `restore(pos)`, `archive()` expose state; counters track
  classified / expired / archived / evicted / deferred work.

## 4. Required-investigation answers

- **States necessary for active simulation:** loaded positions (`ACTIVE`). `[SRC]`
- **Necessary for region continuity:** any state referenced by region membership; retained until
  the region graph no longer references it. `[INFER]`
- **Necessary for ecological memory/recovery:** dormant `localUnits` payload (not substrate fields);
  substrate states carry `memory`, `fieldDepth`, `baseline`, exposure fields which are the recovery
  signal. `[SRC]`
- **Necessary for restart persistence:** all persisted `SubstrateState` fields — preserved by
  `snapshotCopy()`/`restoreFromPersistence(...)` and by the archive. `[SRC]`
- **Fields safe to archive:** the entire persisted `SubstrateState` record (archived losslessly; no
  field is dropped). `[SRC]`
- **Incremental archival:** yes — `step(...)` archives at most `budget` positions per call. `[TEST]`
- **Restorable:** yes — `SubstrateArchive.restore(pos)`. `[TEST]`
- **Reference maintenance:** the archive keeps position → state; callers resolve via
  `archivedPositions()` / `restore(pos)`. `[SRC]`
- **Can expiry alter future results?** Enabling eviction *would*: it removes resident states that
  integration/interpretation/diagnostics would otherwise read. This is why the production default is
  **UNBOUNDED / non-enforcing** and eviction is not wired until the owner approves a cardinality
  policy (below). `[INFER]`

## 5. Cardinality basis and owner decision

No arbitrary cap was chosen. `productionDefault()` does not enforce a limit; capacity is
configurable via `new SubstrateRetentionManager(capacity, policy)`. The proposal for a production
cardinality policy (measured basis) is recorded in `A6_OD01_THRESHOLD_PROPOSAL.md` §"Cardinality"
and must be owner-approved before enforcement is enabled.

**`[BLOCKED]`**: production eviction/cap enforcement is intentionally **not enabled** pending the
owner decision. See `A6_OD01_THRESHOLD_PROPOSAL.md`.

## 6. Production wiring status (limitation)

`[SRC]` `SubstrateRetentionManager` is **not yet invoked from the production tick loop**; there is no
`SubstrateRetentionManager`/`RetentionContext` call site in `TensionServerTick` and no
`TickBudget.Subsystem.RETENTION_ARCHIVAL` record call yet. The lifecycle, archive and bounded engine
exist and are tested, and expose `productionDefault()`, but the A5 policy is **infrastructure only**
until the owner approves a cardinality policy (the spec forbids enabling eviction that could delete
meaningful history without approval). This is recorded as an explicit limitation, not a PASS of a
production behaviour change.

## 7. Acceptance

| Criterion | Status | Basis |
|-----------|--------|-------|
| PRE-02 retention lifecycle implemented and bounded | **PASS** | `RetentionLifecycle` + `SubstrateRetentionManager` (`[SRC]`), bounded `step` (`[TEST]`) |
| PRE-03 capacity and archival semantics documented and tested | **PASS** | this report + `A5_RETENTION_TEST_EVIDENCE.md` |
| Production eviction/cardinality enforcement | **BLOCKED** (OD) | §5 |
| Production wiring of the retention pass | **NOT WIRED** | §6 |

## 8. Limitations

- No production call site yet (deliberate; see §5/§6).
- Archive is in-memory only; not persisted across restart (persistence of archived entries is
  future work, not required by A5's restart clause because the *resident* map persistence is
  unchanged and lossless).
- `[RUNTIME-UNVERIFIED]` — no live behaviour was exercised (no Minecraft launched).
