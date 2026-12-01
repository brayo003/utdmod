# Movement Spatial Ledger Report — `SpatialTrafficLedger`

**Class:** `com.utdmod.tension.SpatialTrafficLedger`
**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. Purpose

Convert per-chunk traversal exposure into a **within-chunk spatial distribution**, so that two
players crossing different parts of the same chunk are distinguishable and route shape can emerge
from actual movement.

## 2. Data layout

| Constant | Value | Meaning |
|---|---|---|
| `GRID` | 4 | cells per axis per chunk |
| `CELLS` | 16 | total cells per chunk |
| `CELL_SIZE` | 4 | blocks per cell |
| `SAMPLE_SPACING` | 0.25 | interpolation step (blocks) |
| `MAX_SAMPLES` | 128 | hard cap on interpolated samples per segment |
| `EXPOSURE_PRUNE_EPSILON` | 1e-3 | decay pruning threshold for exposure |
| `WEAR_PRUNE_EPSILON` | 0.5 | decay pruning threshold for durable wear |

Per-cell arrays: `exposure`, `axisX`, `axisZ`, `durableWear`.

## 3. Behaviour

- `addSegment(x0, z0, x1, z1, weight)` interpolates the movement segment at `SAMPLE_SPACING`
  (bounded to `MAX_SAMPLES`) and deposits the interpolated step length into each crossed cell.
  Fast movement therefore cannot skip cells; a zero-length segment still deposits at the origin cell.
- `axisX` / `axisZ` accumulate per-axis absolute movement, so a cell's dominant local direction
  survives two-way usage (an axis-signed sum would cancel).
- `raiseDurableWear` ratchets the durable (physical) wear high-water mark.
- `decay(exposureFactor, wearFactor)` decays exposure (and axes) and durable wear independently.
- `maxExposure()`, `hasWearableCells()`, `isEmpty()` expose bounded predicates for scheduling.
- `nextSampleCursor` is a rotating persisted cursor guaranteeing bounded-but-eventually-exhaustive
  column coverage across passes.

## 4. Integration points

- Producer: `TensionServerTick` (movement path) →
  `chunkData.addSpatialTrafficSegment(last[0], last[2], cx, cz)`.
- Owner: `ChunkTensionData.getOrCreateSpatialTraffic(ChunkPos)` (one ledger per chunk), which clips
  the segment to the owning chunk before forwarding.
- Consumer: `GrassWearActuator.wearSpatialTraffic(...)` applies stages to real blocks.

## 5. Persistence

Serialised **sparsely** (only non-zero cells plus the cursor) via `toNbt`/`fromNbt`. Out-of-range
cell indices are ignored on load rather than corrupting another cell. Stored per chunk under the
`spatialTraffic` key.

## 6. Tests

`com.utdmod.tension.TraversalLedgerTest` (16 tests) and `com.utdmod.tension.SpatialRoadWearTest`
(22 tests) cover interpolation, clipping, axis accumulation, decay separation, pruning, sparse
round-trip and cursor advancement.

## 7. Limitations

- Raw per-step movement telemetry for a live session is **NOT TESTED — FINAL GAMEPLAY DEFERRED**
  (no live walking campaign was run).
- `GRID=4`/`CELL_SIZE=4` resolution is a design choice, not yet validated against observed road
  widths in gameplay.
