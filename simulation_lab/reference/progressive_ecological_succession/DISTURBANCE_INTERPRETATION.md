# Disturbance Interpretation

**Class:** `com.utdmod.ecology.DisturbanceInterpreter`
**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. Counters and weights

Six weighted counters, derived from `RegionHistory` increments:

| Event type | Counter index | Weight | Label |
|---|---|---|---|
| FORESTRY | — | 1.0 | forestry |
| FIRE | — | 2.0 | fire |
| MINING | — | 0.12 | mining |
| CONSTRUCTION | — | 0.08 | construction |
| HUNTING | — | 0.25 | hunting |
| FARMING | — | 0.08 | farming |

Constants: `REFERENCE = 6.0`, `MAX_PER_STEP = 2.0`, `COUNTER_COUNT = 6`.

## 2. Normalization and deduplication

- `interpret(previous, current)` uses **positive deltas only** — re-observing the same counters adds
  zero energy, so no double-counting.
- The first observation of a region yields **no** disturbance (it is not the lifetime total).
- Missing or over-short arrays and negative deltas are treated as zero.
- `energy(previous, current)` clamps the normalized energy to `[0, MAX_PER_STEP]`.
- `Breakdown` exposes `total()`, `of(type)` and `dominant()`; `dominant()` uses a deterministic
  enum-ordinal tie-break.

## 3. Disturbance-specific consequences

Types are **not** equivalent. The dominant type of a step selects the local surface treatment, so
fire / forestry / hunting / construction / farming leave distinguishable marks:

- FIRE (2.0) and FORESTRY (1.0) dominate; HUNTING (0.25) is moderate; MINING (0.12),
  CONSTRUCTION (0.08) and FARMING (0.08) are light-but-nonzero.
- The `dominantType` is stored on the local unit (`LocalEcologyState.addDisturbance` keeps the
  higher-weight type).

## 4. Provenance guarantees

- Counters come from `RegionHistory`; neither the road nor the ecology subsystem writes through an
  event hook, so no system-generated block change can be re-ingested as a player action.
- Road wear emits **no** disturbance events; ecological mutation stamps no player-traffic events.

## 5. Tests

`com.utdmod.ecology.RegionEcologyDisturbanceTest` (15), `com.utdmod.ecology.RegionHistoryCounterTest`
(7), `com.utdmod.core.TerrainSystemIntegrationTest` (9, dedup + tie-break).
