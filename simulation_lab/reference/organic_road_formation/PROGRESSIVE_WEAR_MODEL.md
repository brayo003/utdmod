# Progressive Wear Model — `RoadWearModel`

**Class:** `com.utdmod.field.RoadWearModel` (pure decision layer; no world access)
**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. Stage ladder

`NATURAL → INITIAL_WEAR → ESTABLISHED_TRAIL → ESTABLISHED_ROAD`

| Constant | Value |
|---|---|
| `STAGE1_THRESHOLD` | 20.0 |
| `STAGE2_THRESHOLD` | 40.0 |
| `STAGE3_THRESHOLD` | 72.0 |
| `STAGE_HYSTERESIS` | 4.0 (downgrade band; prevents flicker on a boundary) |
| `SMOOTHING_WEIGHT` | 0.35 |
| `SMOOTHING_NEIGHBOUR_FLOOR` | 0.5 |
| `COLUMNS_PER_CELL` | 2 |

`stageFor(double)` and `stageFor(double, RoadStage)` (hysteresis overload) map a wear value to a
stage. `isWearable(RoadStage)` gates whether a stage produces block changes.

## 2. Effective wear value

`effectiveValue(ledger, index)` = `max(exposure, durableWear)` plus a **bounded** smoothing bonus
from orthogonal (octilinear-safe) neighbours that carry at least `SMOOTHING_NEIGHBOUR_FLOOR` of the
cell value. This yields coherence along a route without fabricating routes where there was no
traffic.

## 3. Composition (organic, deterministic)

`compositionFor(worldX, worldZ, stage)` returns a `Composition`
(`NONE / EXPOSED_DIRT / DIRT_PATH / COARSE_DIRT`):

- Per-stage **density** gates: 0.30 / 0.74 / 0.93.
- Per-stage **material** splits: 0.80 / 0.65.
- Two stable coordinate hashes `unitHash(x, z, salt)` (53-bit mix, constants `0x51ED` / `0x9E37`)
  produce irregular margins and a terrain-appropriate mixture — deterministic and reproducible, never
  uniform rows and never per-frame randomness.

## 4. Threshold derivation (provisional)

Documented in-source: a straight 16-block crossing deposits ≈4 wear units per cell, so `STAGE1`
≈ 5–8 realistic crossings. **Provisional** — final calibration requires controlled walking
measurement (deferred).

## 5. What is validated vs deferred

| Aspect | Status |
|---|---|
| Stage thresholds + hysteresis mapping | AUTOMATED-TEST VALIDATED |
| Effective value `max(exposure, durableWear)` + bounded smoothing | AUTOMATED-TEST VALIDATED |
| Deterministic composition/irregularity | AUTOMATED-TEST VALIDATED |
| Number of crossings to reach each stage in real gameplay | NOT TESTED — FINAL GAMEPLAY DEFERRED |

## 6. Tests

`com.utdmod.tension.SpatialRoadWearTest` (22), `com.utdmod.tension.TraversalLedgerTest` (16).
