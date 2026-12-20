# DECISION_D_ACTUATOR_ARBITRATION_POLICY

**Status:** **OWNER DECISION REQUIRED — recommended policy specified; NOT implemented.**  
**Reason not implemented:** the only documented ownership contract
(`TerrainMutationSafety` class comment) currently states that both road wear and ecology *may*
reclaim transitional `DIRT`/`COARSE_DIRT` columns. No design-archive document defines a durable-wear
priority, expiry interval or owner for a shared claim. Implementing durable-wear suppression would
change that documented behaviour and is a gameplay/ownership policy decision.

## 1. Verified current behaviour

- `TerrainMutationSafety.isRoadSurface()` protects `DIRT_PATH`; ecology never restores it.
- `TerrainMutationSafety.isRecoverableGround()` permits `DIRT` and `COARSE_DIRT` → `GRASS_BLOCK`
  via `restoreGroundToGrass(...)` at three call sites in `RegionEcologyManager`
  (`applyRecoveryStage`, `applyGrowing`, `applyRecovery`).
- Road wear (`GrassWearActuator.wearSpatialTraffic` → `SpatialBehaviorHelper.wearColumnTo`) writes
  `GRASS_BLOCK → DIRT/DIRT_PATH` and `DIRT → DIRT_PATH`/`COARSE_DIRT` based on
  `RoadWearModel.compositionFor` and the chunk's `SpatialTrafficLedger`.
- `SpatialTrafficLedger` already stores per-cell `durableWear` (slow-decaying high-water mark,
  persisted in `ChunkTensionData` NBT) and exposes `cellIndexAt(x,z)`, `getDurableWear(index)`.
- Restorations do **not** consult durable wear.
- Live S3-G evidence: 40 positions modified by both systems, max 9 flips at one position; campaign
  status FAIL on no-toggling.
- Existing contract comment: "`DIRT` and `COARSE_DIRT` are transitional materials produced by both
  systems ... Either may reclaim them without erasing the other's persisted state." This permits
  the observed ping-pong.

## 2. Recommended policy — D1: durable-wear claim suppresses ecological restoration

**Ownership rule.** For a column `(x, z)` in a chunk:

- Road wear owns surface formation/repair on `DIRT_PATH` unconditionally (already enforced).
- Road also holds a **durable-wear claim** on the column when the `SpatialTrafficLedger` cell
  containing `(x, z)` has `durableWear > 0.0` (recommended threshold; owner may specify a
  higher configurable threshold, e.g. matching a `RoadWearModel` stage).
- While a durable-wear claim is active, ecological restoration must **skip** the ground block
  write (`restoreGroundToGrass` returns `false` / reports the rejection reason). Ecology's own
  succession state (`D`, `R`, `H`, stage, vegetation) continues to simulate normally; only the
  grass restoration of the claimed surface is deferred.
- Road wear remains allowed to write the claimed column (`GRASS_BLOCK → DIRT/DIRT_PATH`,
  `DIRT → DIRT_PATH`, etc.). Repeated road passes are idempotent.

**Deterministic priority.** For incompatible block writes on a claimed column:
**road wear > ecological ground restoration.** No last-writer-wins race. Both systems run on the
server thread; the check is read immediately before the write.

**Eligibility / both request orders.**

- Road write then ecology restore: ecology sees `durableWear > 0` and skips; the road surface
  persists.
- Ecology restore then road claim: if the cell's `durableWear == 0`, ecology may restore to grass;
  a later road pass that raises durable wear may re-wear and claim the column. Once claimed, ecology
  no longer toggles it back while the claim holds.
- `DIRT_PATH`: always protected (existing behaviour).
- `GRASS_BLOCK`, `DIRT`, `COARSE_DIRT`: claim lookup is purely by position→cell, independent of
  current block, so it also prevents restoration immediately after road converts grass to dirt.

**Expiry / persistence.** The claim is not a new block or separate flag; it uses the already
persisted `SpatialTrafficLedger.durableWear`, which survives chunk unload/reload and server
restart through `ChunkTensionData` NBT. It is not a permanent lock: durable wear decays by the
ledger's long spatial-wear half-life down to the `WEAR_PRUNE_EPSILON` / zero. When it reaches the
configured threshold (recommended `0.0`), ecology becomes eligible again. If the owner wants a
bounded lock, expose an explicit decay half-life/threshold rather than adding hidden state.

**Position→cell mapping contract.** `chunkPos = new ChunkPos(floorDiv(x,16), floorDiv(z,16))`;
`index = SpatialTrafficLedger.cellIndexAt(x, z)`; lookup
`ChunkTensionData.getServerState(world).getSpatialTraffic(chunkPos)`; if no ledger exists, treat
durable wear as 0 (no claim). `cellIndexAt` already encodes the 16-block chunk-relative grid.

**Scope of change if approved (not performed):**

- Add a pure/helper claim predicate in `TerrainMutationSafety` or a small helper,
  e.g. `isRoadClaimed(world, pos)` using the ledger, testable headlessly via ledger injection.
- Gate `restoreGroundToGrass` (or its three callers) on the claim and populate the existing
  rejection trace reason (e.g. `road_durable_wear_claim`).
- Threading the ledger/claim predicate through call sites; no changes to road wear, weights,
  thresholds, substrate or `DisturbanceBus`.
- No new persistent schema fields (reuse `durableWear`).

## 3. Why not other options

- **Time-based handoff (D2):** useful only if a bounded claim is wanted; requires an owner-chosen
  interval and is a refinement of D1.
- **Suppress road wear during ecology recovery (D3):** gives ecology priority over road traffic and
  couples road wear to succession internals; contradicts road durable-wear design and risks roads
  vanishing under active traffic.
- **Arbitrary/last-writer priority:** rejected; reproduces toggling.

## 4. Testable acceptance criteria (required before implementation)

1. Pure/headless tests for the claim predicate:
   - `durableWear == 0` → not claimed; ecology may restore `DIRT`/`COARSE_DIRT`.
   - `durableWear > threshold` → claimed; restoration rejected for `DIRT`, `COARSE_DIRT`,
     `GRASS_BLOCK`-adjacent cases.
   - `DIRT_PATH` remains protected regardless of claim.
2. Both call orders in a deterministic headless replay: no sequence produces more than one
   transition between road and ecology states on a claimed column (zero dual-modification toggles
   after claim).
3. Persistence: claim survives chunk NBT save/load and unload/reload via
   `ChunkTensionData`/`SpatialTrafficLedger`.
4. Expiry/non-permanence: after durable wear decays below threshold, ecology can reclaim.
5. Structure safety and no-exception regressions for the existing road restoration paths.
6. Full suite (including existing road-protection tests: `TerrainSystemIntegrationTest`,
   `RoadWearCompositionLatticeTest`, `SpatialRoadWearTest`, `EcologicalVegetationActuatorTest`).
7. Live S3-G 5000-tick replay with the exact built/deployed artifact, no-toggling acceptance, and
   corrected campaign status only after that live rerun.
8. Performance check on the per-restoration claim lookup (must not scan chunks).

## 5. Owner decision requested

Approve D1 (recommended) or specify:
- claim threshold (recommended `durableWear > 0.0`);
- whether a bounded expiry/decay override is desired;
- whether the documented `TerrainMutationSafety` contract should be amended accordingly.

Until approval, no arbitration code is added and existing road-protection behaviour is unchanged.
