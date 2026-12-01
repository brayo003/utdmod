# Performance Report (road system)

**Status:** INSTRUMENTED · PRELIMINARY (no calibrated gameplay measurement performed)

---

## 1. Bounded scheduling by construction

| Mechanism | Bound |
|---|---|
| Spatial resolution | 4×4 cells per chunk (`GRID=4`, `CELL_SIZE=4`) |
| Segment interpolation | `SAMPLE_SPACING=0.25`, capped at `MAX_SAMPLES=128` per segment |
| Block application | `COLUMNS_PER_CELL=2` columns per eligible cell per pass (rotating persisted cursor) |
| Scans | none — work is per-cell; no full-chunk or full-region scans |
| State growth | decay + pruning (`isEmpty()`) removes idle cells; no unbounded queues |

## 2. Instrumentation — `field.RoadWearMetrics`

Observational (read by **no** decision path):

- `movement_samples`, `chunks_wear_processed`, `cells_updated`, `cells_eligible_for_wear`,
- `mutations_attempted`, `mutations_completed`, `invalid_surfaces_skipped`,
- `last_update_nanos`, `max_update_nanos` (worst case retained), `persistence_cost_nanos`.

`snapshot()` returns a stable `Map<String,Object>` for diagnostics; `reset()` isolates tests.

## 3. Observed

- During the bounded preliminary smoke run, road-wear mutation counters were observed to increment
  (candidate loads and its wear path is reachable). **No gameplay-scale throughput measurement**
  (MSPT under sustained walking) was taken.

## 4. Residual / gaps

- No distribution of update durations under sustained multi-player movement
  (**NOT TESTED — FINAL GAMEPLAY DEFERRED**).
- `RoadWearMetrics` are cumulative-only and are not yet surfaced through a dedicated command
  (see `REMAINING_GAPS.md`).
