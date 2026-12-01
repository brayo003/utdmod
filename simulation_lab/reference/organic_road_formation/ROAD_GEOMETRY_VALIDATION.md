# Road Geometry Validation

**Status:** structural/unit evidence `AUTOMATED-TEST VALIDATED`; visible gameplay geometry
`NOT TESTED — FINAL GAMEPLAY DEFERRED`.

---

## 1. How geometry emerges (mechanism)

Road geometry is **not** painted. It falls out of three interacting rules:

1. **Spatial attribution** — traffic lands in a 4×4 cell grid (`SpatialTrafficLedger`), so route
   position is preserved.
2. **Threshold crossing** — only cells whose effective value crosses a stage threshold are worn, so
   route shape follows where traffic actually accumulated.
3. **Per-cell composition** — `RoadWearModel.compositionFor(x, z, stage)` gives each column inside a
   cell a deterministic, coordinate-hashed surface, so margins are irregular.

## 2. Properties claimed and their evidence

| Property | Mechanism | Evidence / status |
|---|---|---|
| Route shape follows movement | per-cell thresholds | AUTOMATED-TEST VALIDATED |
| Two distinct routes stay distinct | independent cell values | AUTOMATED-TEST VALIDATED (criterion 3) |
| Irregular margins, not uniform rows | `unitHash` composition | AUTOMATED-TEST VALIDATED (criterion 7) |
| Variable width | cells cross thresholds at different times | IMPLEMENTED; visible width NOT TESTED — DEFERRED |
| Curved routes | curved movement deposits into curved cells | IMPLEMENTED; visible curvature NOT TESTED — DEFERRED |
| Branching | branch deposits into its own cell chain | IMPLEMENTED; visible branches NOT TESTED — DEFERRED |
| Boundary smoothing | bounded orthogonal neighbour bonus | AUTOMATED-TEST VALIDATED |

## 3. Why visible geometry is deferred

Confirming curved routes, branches and natural width requires **live human walking** and visual
inspection. That is part of the deferred comprehensive gameplay campaign (spec PART VII). It has
**not** been performed and is **not** claimed. No screenshots exist (fabrication prohibited).

## 4. Bounded application per pass

`GrassWearActuator.wearSpatialTraffic` wears at most `COLUMNS_PER_CELL = 2` columns per eligible cell
per pass, using a rotating persisted `sampleCursor`, so coverage is bounded yet eventually exhaustive
across passes rather than unbounded per tick.

## 5. Tests

`com.utdmod.tension.SpatialRoadWearTest` (22) asserts stage application, eligibility, bounded
columns-per-cell and deterministic composition.
