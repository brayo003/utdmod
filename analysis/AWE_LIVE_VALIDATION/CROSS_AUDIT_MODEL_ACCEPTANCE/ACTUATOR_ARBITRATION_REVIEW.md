# ACTUATOR_ARBITRATION_REVIEW

**Scope:** independent review of the DIRT/COARSE_DIRT surface mutation conflict between
ecological ground restoration and road wear, preserving the prior audit's source findings and
live S3-G evidence. **No production change was made.**  
**Owner decision:** **D** — actuator arbitration policy in `OWNER_DECISION_REGISTER.md`.

---

## 1. Live evidence (preserved, unchanged)

**LIVE EVIDENCE — S3-G** (`COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/S3-G_actuator_interference.md`,
`RAW/s3g_mutation_analysis.txt`, `RAW/s3g_actuator_interference.txt`):

- Test world `world_run1_s3b` (seed 20261205), session `cmt-1796474193216`, build
  `utdmod-1.4.0-road-ecology`.
- 367 `causal_mutation` records over the 5000-tick window across 162 distinct positions.
- By category/subsystem:
  - ROAD_WEAR / road via `SpatialBehaviorHelper.wearColumnTo`: 230
  - GROUND_RESTORATION / recovery via `TerrainMutationSafety.restoreGroundToGrass`: 52
  - ORE_PLACEMENT / research via `ResourceRegenerationActuator.placeOre`: 50
  - COVER_PLACEMENT / ecology via `RegionEcologyManager.placeCover`: 25
  - FRONTIER_MARKER / settlement: 10
- **40 positions were modified by both GROUND_RESTORATION and ROAD_WEAR** — the same opposing
  pair: restoration `dirt → grass_block`, road wear `grass_block → dirt`. One position
  `(3070,66,2994)` toggled **9 times** in 5000 ticks; several others 6–8 times.
- S3-G acceptance criterion "no block toggling detected" therefore **FAIL**; structure safety
  (18/18 red wool intact, 0 mutations at structure positions), ore host restriction, and no
  exceptions all passed. Oscillation was bounded/rate-limited, not runaway.
- S3-G is a campaign **FAIL**; the matrix status is preserved.

**INFERENCE.** This is a real, live-confirmed design/semantic conflict between two individually
correct actuators, not a corruption bug. It was observed at `HEALTHY` stage, so it is independent
of the campaign's stage-advance blocker.

---

## 2. Source-verified conflict zone

**SOURCE FACT** (`TerrainMutationSafety.java`, `GrassWearActuator` /
`SpatialBehaviorHelper`, `RegionEcologyManager` restoration call sites):

| Block / material | Road wear can modify? | Ecology restoration can write? | Conflict? |
|---|---|---|---|
| `GRASS_BLOCK` | Yes (`canWearAsRoad`: GRASS_BLOCK → DIRT or DIRT_PATH) | Restoration output; ecology can degrade/write it | Source state shared, but restoration directly writes grass, road wears it |
| `DIRT` | Yes (`canWearAsRoad`: DIRT → DIRT_PATH; road wear also produces DIRT from grass) | **Yes**: `isRecoverableGround(DIRT)` → `restoreGroundToGrass` writes grass | **Yes — toggling** |
| `COARSE_DIRT` | `canWearAsRoad` returns false for COARSE_DIRT | **Yes**: `isRecoverableGround(COARSE_DIRT)` → grass | **Yes — restoration vs road-derived transitional state** |
| `DIRT_PATH` | Road-owned/idempotent; `canWearAsRoad` excludes it | **No**: `canEcologicallyMutate` / `isRecoverableGround` exclude `ROAD_SURFACE` | **Protected** |

Exact predicates (`TerrainMutationSafety.java`):

- `isRoadSurface(GroundMaterial)` true only for `ROAD_SURFACE` (`DIRT_PATH`) (`:98-100`).
- `canEcologicallyMutate(material)` = `isNaturalSoil(material) && !isRoadSurface(material)`
  (`:111-113`).
- `isRecoverableGround(material)` = `DIRT || COARSE_DIRT` (`:141-143`).
- `canWearAsRoad(material)` = `GRASS_BLOCK || DIRT` (`:133-135`).
- `restoreGroundToGrass(ServerWorld, BlockPos)` re-reads the current block immediately before
  mutation (TOCTOU guard, `:181-190`) and returns false unless the current block is recoverable
  ground.

**SOURCE FACT — no arbitration state consulted.** `TerrainMutationSafety` explicitly documents
`DIRT`/`COARSE_DIRT` as transitional materials produced by both systems and states their
persistent ledgers (road durable-wear ledger and ecological `LocalEcologyState`) are independent;
neither system reads the other's conflict/ownership state before writing. Both run on the server
thread; field actuation and `RegionEcologyManager`'s 4-tick handler are not ordered by a shared
arbitrator. The comment's "compose without interference" intent is contradicted by the observed
visible block toggling.

**SOURCE FACT — `DIRT_PATH` protection works.** `DIRT_PATH` is in `ROAD_SURFACE`; restoration
rejects it via `isRecoverableGround` and `canEcologicallyMutate`. The prior audit's statement
that established roads are protected is confirmed.

**SOURCE FACT — vegetation actuator not in conflict.** `EcologicalVegetationActuator` places
above-ground vegetation in air positions; it does not write ground blocks, so it is not part of
the DIRT/COARSE_DIRT collision.

---

## 3. Candidate arbitration policies (owner decision required)

Naming caution: the prior audit material uses conflicting letter labels in different files
(`ACTUATOR_ARBITRATION_REPORT.md` §6 vs `CORRECTION_SEQUENCE.md` D-1). To avoid ambiguity, this
register names policies descriptively and maps approximate prior labels.

### Policy D1 — Road durable-wear claim suppresses ecology restoration ("road wins while road-claimed")
- Mechanism: before `restoreGroundToGrass` writes, resolve the position to the corresponding
  `SpatialTrafficLedger` cell; if `durableWear > 0` (or a chosen threshold above zero), skip
  ecological restoration. Once ledger wear decays below threshold, ecology may restore.
- Pros: uses existing persisted durable-wear state; matches the prior audit §6 concrete
  recommendation; stops toggling while a road is active/claimed.
- Cons: requires threading `SpatialTrafficLedger` / world cell lookup into restoration call sites
  in `RegionEcologyManager`; requires defining whether "non-zero" or a stage threshold is the
  claim boundary and how the ledger maps chunk positions to cells; any change to road decay
  affects ecology.
- Prior label mapping: corresponds to `ACTUATOR_ARBITRATION_REPORT.md` §6 "Policy B" concrete
  mechanism and `CORRECTION_SEQUENCE.md` D-1 "Policy B (recommended)" ecology respects road
  durable-wear ledger. (Despite the §6 prose calling it recovery precedence, the concrete check
  described is `durableWear > 0` suppression.)

### Policy D2 — Time-since-traffic/quiet-period ownership handoff
- Mechanism: a column is road-owned until no traffic/durable wear has been observed for N ticks
  (or wear below threshold), then ecologically restorable; or ecology restoration wins after a
  quiet period but road wear may re-claim on traffic. Could be expressed via existing ledger
  timestamps/decay or a new per-position claim record.
- Pros: explicitly allows both systems over time; may handle "abandoned road returns to nature"
  and "active path stays path".
- Cons: needs precise time/threshold semantics and persistence; risk of new timing-dependent
  toggles during handoff; must specify priority when a player restores traffic exactly at
  handoff.

### Policy D3 — Road wear suppressed at actively degrading/recovering ecological positions
- Mechanism: `GrassWearActuator`/`SpatialBehaviorHelper.wearColumnTo` checks local ecology
  state (`LocalEcologyState` / succession stage) before wearing; skip road wear while ecology is
  actively degraded or recovering (or in a specified stage family).
- Pros: prioritizes ecological recovery in damaged areas; no road ledger in ecology path.
- Cons: adds an ecological dependency into the road system; road wear could be suppressed
  wherever local succession is degraded, potentially preventing legitimate road formation;
  semantics need owner intent for "which system owns damaged ground".

### Policy D4 — Explicit deterministic last-writer / priority rule (e.g. road always wins over
restoration for transitional blocks while wear ledger exists; or ecology always wins once
recovery applies)
- Mechanism: simplest source-level priority or cooldown arbitration; e.g. restoration and wear
  both check a shared claim per position, or a configured priority. "Last writer wins" without a
  claim record is not a fix because the observed toggling is repeatable.
- Pros: potentially minimal code.
- Cons: must still define an owner policy; last-writer alone reproduces toggling; likely not
  acceptable.

**Prior audit recommendation:** the earlier `ACTUATOR_ARBITRATION_REPORT.md` §6 recommends a
durable-wear check (descriptively Policy D1 above) with `durableWear > 0` suppression. The
`CORRECTION_SEQUENCE.md` also lists a Policy D "time-based whichever wrote last for N ticks".
This cross-audit does not implement or select any policy; **owner decision D is required**.

---

## 4. Why this is a design/owner decision, not an audit-imposed fix

**INFERENCE from source + design documents + live evidence:**

- Both subsystems implement their documented local rules correctly:
  - road wear converts suitable natural ground toward a worn path as traffic accumulates;
  - ecological restoration converts `DIRT`/`COARSE_DIRT` back to `GRASS_BLOCK` as recovery
    support applies.
- Persistence semantics are independent: road durable wear and local ecology state survive
  separately. No test or design statement reviewed fixes a policy priority between them; the
  `TerrainMutationSafety` comment explicitly frames coexistence rather than a winner.
- The S3-G outcome depends on which policy the owner wants: road should retain while active,
  ecology should reclaim abandoned roads after quiet, or recovery should override road wear.
  Different choices produce different gameplay and different mutation patterns. Therefore the
  audit cannot silently choose a winner or "fix" the conflict by tuning thresholds.
- The original audit's recommendation (check durable wear before restoration) is a reasonable
  starting point, but the naming inconsistency and untested edge cases (COARSE_DIRT, non-zero
  wear vs threshold, persistence after restart, chunk/cell mapping) require explicit owner
  ratification and acceptance tests.

---

## 5. Required evidence and test scope before implementation

1. **Owner selection** among policy options (or explicit new policy) and threshold definitions
   (`durableWear > 0` vs stage threshold; any time-based interval).
2. **Exact mapping contract:** position `(x,y,z)` → `SpatialTrafficLedger` cell/chunk index,
   including vertical/column handling, dimension, loaded/unloaded behavior, and persistence.
3. **Deterministic headless conflict test** reproducing the S3-G pairing in a minimal world:
   restore + wear at same position in both orders; assert no toggling under selected policy;
   cover DIRT, COARSE_DIRT, GRASS_BLOCK, DIRT_PATH, and neighboring/worn road path.
4. **Live replay test** using the S3-G protocol (`mineat 189 186 ... 200`, 5000 ticks) to confirm
   the 40-position conflict no longer toggles and S3-G's no-toggling criterion passes, while
   structure safety and no-exceptions criteria remain pass.
5. **Regression coverage:** existing `TerrainMutationSafety`, `TerrainSystemIntegrationTest`,
   `RegionEcologyManagerTest`, road-wear tests, full 1,659-test suite; explicit check that
   `DIRT_PATH` protection is unchanged.
6. **Performance / access check** if threading ledger lookup through restoration call sites
   (server-thread, bounded per-update work).
7. **Campaign status update policy:** after owner decision and implementation, re-run S3-G and
   record new status; the current checkpoint remains **FAIL** until then.

**No production code was changed in this audit; no arbitration rule was implemented; the current
live defect remains open pending Decision D.**
