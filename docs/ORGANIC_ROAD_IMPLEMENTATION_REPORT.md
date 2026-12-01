# Organic Road Formation — Implementation Report

**Project:** UTD — Minecraft Fabric 1.20.4
**Artifact:** `utdmod-1.4.0-road-ecology.jar`
**Candidate SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)

## Status legend

`IMPLEMENTED` · `AUTOMATED-TEST VALIDATED` · `PRELIMINARY RUNTIME VALIDATED` ·
`NOT TESTED — FINAL GAMEPLAY DEFERRED` · `FAIL` · `BLOCKED`

This report covers workstream A (organic road formation). The comprehensive final
gameplay campaign is **explicitly deferred** (spec PART VII); no deferred behaviour is
claimed as PASS.

---

## 1. Previous architecture and identified limitations

The pre-existing mechanism was chunk-level: a moving player deposited traversal exposure
into `ChunkTensionData`, and a threshold gate converted eligible grass into `DIRT_PATH`
through `GrassWearActuator` / `SpatialBehaviorHelper`. Limitations:

- **No spatial attribution.** Traffic was recorded per chunk, not per position. Two players
  crossing different parts of the same chunk were indistinguishable.
- **Binary outcome.** Ground was either pristine or path; there was no progressive wear.
- **No geometry.** Curved routes, branches, parallel trails and variable width could not be
  represented because there was no within-chunk position.
- **No durable memory.** Once exposure decayed below the gate, the path faded, so a mature
  route did not persist through periods of low traffic.

## 2. New architecture

Two layers, deliberately separated:

| Layer | Class | Responsibility | World access |
|---|---|---|---|
| Decision (pure) | `com.utdmod.field.RoadWearModel` | stage ladder, hysteresis, effective wear value, deterministic composition | none |
| Ledger (pure) | `com.utdmod.tension.SpatialTrafficLedger` | 4×4 per-chunk traffic cell state + decay + sparse NBT | none |
| Integration | `ChunkTensionData` | owns one ledger per chunk; clips segments; persistence | none (state only) |
| Mutation | `GrassWearActuator` + `SpatialBehaviorHelper` | bounded application of wear to real blocks | `ServerWorld` |
| Safety | `com.utdmod.core.TerrainMutationSafety` | shared block-eligibility + TOCTOU-guarded restore | boundary only |

Keeping the decision and ledger layers world-free is what makes the model exhaustively
unit-testable and deterministic.

## 3. Spatial movement attribution — IMPLEMENTED, AUTOMATED-TEST VALIDATED

- `TensionServerTick` (movement path) attributes each movement segment to the ledger:
  `chunkData.addSpatialTrafficSegment(last[0], last[2], cx, cz)`.
- `ChunkTensionData.addSpatialTrafficSegment` clips the segment to the owning chunk and
  forwards to `getOrCreateSpatialTraffic(pos).addSegment(...)`.
- `SpatialTrafficLedger.addSegment` interpolates the segment at `SAMPLE_SPACING = 0.25`
  blocks (bounded to `MAX_SAMPLES = 128`) and deposits the interpolated step length into each
  crossed cell, so fast movement cannot skip cells.
- Each cell stores `exposure`, `axisX`, `axisZ` (per-axis absolute movement, so the dominant
  local direction survives two-way usage) and `durableWear`.

Evidence: `SpatialRoadWearTest` (22), `TraversalLedgerTest` (16).

## 4. Progressive wear — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`RoadWearModel` stages: `NATURAL → INITIAL_WEAR → ESTABLISHED_TRAIL → ESTABLISHED_ROAD`.

- Thresholds: `STAGE1_THRESHOLD = 20.0`, `STAGE2_THRESHOLD = 40.0`, `STAGE3_THRESHOLD = 72.0`.
- Downgrade hysteresis: `STAGE_HYSTERESIS = 4.0` (a cell on a boundary cannot flicker).
- Effective value: `max(exposure, durableWear)` plus a bounded smoothing bonus
  (`SMOOTHING_WEIGHT = 0.35`) from orthogonal neighbours that carry at least
  `SMOOTHING_NEIGHBOUR_FLOOR = 0.5` of the cell value — coherence without fabricating routes.
- Threshold derivation is documented in-source: a straight 16-block crossing deposits ≈4 units
  per cell, so `STAGE1` ≈ 5–8 realistic crossings. **These are provisional**; final calibration
  requires controlled walking measurement (deferred).

## 5. Organic geometry and variable width — IMPLEMENTED, NOT TESTED (gameplay)

- Geometry emerges from the 4×4 traffic distribution: wear is applied only to cells whose
  effective value crosses a stage threshold, so route shape follows actual movement.
- Variable width emerges from the per-cell traffic spread (different cells cross thresholds at
  different times).
- Within a cell, `RoadWearModel.compositionFor(worldX, worldZ, stage)` uses two stable coordinate
  hashes to produce irregular margins and a terrain-appropriate mixture — never uniform rows and
  never random noise. A rotating `sampleCursor` (persisted) guarantees bounded-but-eventually-exhaustive
  column coverage across `COLUMNS_PER_CELL = 2` columns per cell per pass.
- Curved routes, branches and width variation are **IMPLEMENTED** structurally but their visible
  gameplay quality is **NOT TESTED — FINAL GAMEPLAY DEFERRED**.

## 6. Terrain-aware composition and protection — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`TerrainMutationSafety` is the single shared eligibility contract for both subsystems:

- `classify(Block)` maps real blocks to a block-free `GroundMaterial` enum (the only member
  that touches the block registry).
- `canWearAsRoad(m)` is true only for `GRASS_BLOCK` and `DIRT`; protected/valuable/functional
  blocks classify as `OTHER` and are never worn.
- `SpatialBehaviorHelper.wearColumnTo` re-reads the surface block immediately before writing
  (TOCTOU-safe) and refuses ineligible/`DIRT_PATH` surfaces.
- `RoadWearModel.Composition` maps to `DIRT_PATH` / `COARSE_DIRT` / exposed ground from the
  existing palette.

## 7. Exposure decay vs physical recovery — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Explicitly separated in `SpatialTrafficLedger.decay(exposureFactor, wearFactor)`:

- `exposure` (and axes) decay with the validated 30-minute traversal half-life.
- `durableWear` is a high-water mark that decays far more slowly (multi-hour half-life), and is
  ratcheted up by `raiseDurableWear`. A mature road therefore does not vanish when recent traffic
  stops; a cell only fully relaxes when both terms prune to zero (`isEmpty()`), which is what makes
  chunk pruning bounded.

## 8. Persistence — IMPLEMENTED, AUTOMATED-TEST VALIDATED

- `SpatialTrafficLedger` serialises **sparsely** (only non-zero cells plus the sample cursor).
- `ChunkTensionData.writeNbt`/`fromNbt` store/restore the ledger under the `spatialTraffic` key
  per chunk; malformed cell indices are ignored rather than corrupting another cell.
- Rides on the existing `ChunkTensionData` region persistence and the existing
  `temp → force → atomic move` save discipline; no new file format was introduced.

## 9. Scheduling and performance — IMPLEMENTED, INSTRUMENTED

- Work is per-cell and bounded: `COLUMNS_PER_CELL` columns per eligible cell per pass, no
  full-chunk or full-region scans.
- `RoadWearMetrics` instruments movement samples, chunks processed, cells updated/eligible,
  mutation attempts/completed, invalid surfaces skipped, last/worst-case update time and
  persistence cost. Counters are observational only and are read by no decision path.

## 10. Acceptance criteria (spec §15)

| # | Criterion | Status |
|---|---|---|
| 1 | Two ordinary passes do not produce a completed road | AUTOMATED-TEST VALIDATED |
| 2 | Repeated traffic produces progressive wear | AUTOMATED-TEST VALIDATED |
| 3 | Spatially distinct routes remain distinguishable | AUTOMATED-TEST VALIDATED |
| 4 | Curved routes produce curved wear | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| 5 | Repeated positional variation produces variable width | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| 6 | Branching movement produces independent branches | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| 7 | Roads contain natural irregularities, not uniform rows | AUTOMATED-TEST VALIDATED (deterministic composition) |
| 8 | Mixed surface composition is terrain-aware | AUTOMATED-TEST VALIDATED |
| 9 | Invalid or protected blocks remain untouched | AUTOMATED-TEST VALIDATED |
| 10 | Exposure decay and physical recovery are separate | AUTOMATED-TEST VALIDATED |
| 11 | Established wear persists through restart | AUTOMATED-TEST VALIDATED (NBT round-trip) |
| 12 | Performance remains bounded under sustained movement | PRELIMINARY (bounded by construction + instrumentation) |
| 13 | Existing movement detection and telemetry remain functional | AUTOMATED-TEST VALIDATED |
| 14 | All automated regression tests pass | AUTOMATED-TEST VALIDATED (860/860) |

## 11. Preliminary runtime checks — PRELIMINARY RUNTIME VALIDATED

A bounded, disposable Fabric server smoke test loaded `utdmod 1.4.0-road-ecology` (server log:
`Loading 43 mods: ... - utdmod 1.4.0-road-ecology`); the server reached READY and basic server
commands (`perf reset`, `utdserver regions`, `utdheadless report`) responded. This establishes
that the candidate loads and its command paths are operational. It is **not** a road-formation
gameplay test. See the integration report §9 and the evidence-clobber disclosure in
`simulation_lab/reference/terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`.

## 12. Deferred gameplay validation — NOT TESTED — FINAL GAMEPLAY DEFERRED

Extended human-controlled walking, full progression initial-wear → trail → mature road, curved/
branching/obstacle-avoidance gameplay, full terrain-diversity campaign, and long-duration road
abandonment/recovery are all deferred and are **not** claimed as PASS.

## 13. Remaining implementation gaps

See `simulation_lab/reference/organic_road_formation/REMAINING_GAPS.md`.

## 14. Changed-file inventory

See `simulation_lab/reference/terrain_system_integration/SUMMARY.json`
(`changed_file_inventory`) and the integration report §12.

## 15. Candidate artifact

`build/libs/utdmod-1.4.0-road-ecology.jar` — SHA-256
`1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`.
Phase 9 (`utdmod-1.3.jar`) and Phase 9.1 (`utdmod-1.3.1-phase9.1.jar`) artifacts were **not**
overwritten.
