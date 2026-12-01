# Remaining Gaps (road system)

Ordered by significance. None of these is hidden elsewhere in the package.

---

## 1. Deferred gameplay validation (largest gap)

`NOT TESTED — FINAL GAMEPLAY DEFERRED`:
- live human-controlled walking and full `INITIAL_WEAR → ESTABLISHED_TRAIL → ESTABLISHED_ROAD`
  progression;
- visible curved routes, branching and obstacle avoidance;
- variable width under repeated positional variation;
- terrain-diversity composition across real biomes;
- long-duration abandonment/recovery;
- before/after screenshots.

Cause: spec PART VII defers the comprehensive gameplay campaign; fabrication is prohibited.

## 2. Provisional calibration

All thresholds (`20 / 40 / 72`, hysteresis `4.0`) and smoothing (`0.35`, floor `0.5`) are
**provisional**. They were derived analytically (≈4 wear units per cell per 16-block crossing), not
from measured gameplay. Requires the deferred campaign.

## 3. Instrumentation surface

`RoadWearMetrics` are cumulative and readable programmatically but are **not** yet exposed through a
dedicated diagnostic command, so a live operator cannot trivially read them.

## 4. Pinned-contract coverage

`interpretation/SpatialBehaviorHelper` and `ecology/RegionEcologyManager` are not part of the pinned
`simulation_lab/reference/contract/source_hashes.txt`. The four pinned files that did drift
(`RegionManager`, `TensionServerTick`, `GrassWearActuator`, `ChunkTensionData`) were reconciled by an
authorised contract refresh (pre-refresh manifest preserved under
`terrain_system_integration/PROVENANCE/`).

## 5. Resolution not validated in gameplay

`GRID=4` / `CELL_SIZE=4` were chosen by design. Whether this matches observed road widths in
gameplay is unverified.

## 6. Evidence deviation

Two Phase 9.1 raw-log files were overwritten during the bounded smoke run; originals unrecoverable.
See `terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`.
