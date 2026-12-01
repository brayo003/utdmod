# Phase 9 — Movement Model Implementation

**Status:** Implemented, headlessly tested, live-validated
**JAR:** `build/libs/utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`

---

## 1. What changed [measured from source diff]

### 1.1 Persisted traversal ledger — `ChunkTensionData`

New per-chunk maps, separate from the A/M/D/B/S field:

- `traversalExposure: Map<ChunkPos, Double>` — block-distance units.
- `traversalAxisX: Map<ChunkPos, Double>` — accumulated absolute X movement.
- `traversalAxisZ: Map<ChunkPos, Double>` — accumulated absolute Z movement.

Constants:

| Constant | Value | Meaning |
|---|---:|---|
| `TRAVERSAL_HALF_LIFE_SECONDS` | 1800.0 | 30-minute half-life |
| `TRAVERSAL_DECAY_PER_STEP` | `0.5^(DT/1800)` | applied per integration step |
| `TRAVERSAL_PRUNE_EPSILON` | `1e-3` | removes negligible entries |
| `FIELD_CONTRACT_VERSION` | 3 | chunk NBT schema bump for the new maps |

API:

- `addTraversalExposure(ChunkPos, dx, dz)` — chunk-local accumulation.
- `addTraversalExposureSegment(fromX, fromZ, toX, toZ)` — exact cross-chunk segment split.
- `getTraversalExposure`, `getTraversalAxisX`, `getTraversalAxisZ`.

Persistence: new NBT keys `tExposure`, `tAxisX`, `tAxisZ`; read/write is skipped when zero, so
the existing chunk format remains compact. Backward compatibility with v1/v2 chunk data is
covered by tests.

### 1.2 Movement wiring — `TensionServerTick`

- Accepted locomotion (non-creative, non-spectator) records the exact previous→current X/Z
  segment.
- Teleports/respawns are detected by the production discontinuity predicate and deposit no
  exposure.
- Teleport destination is marked observed so the next stationary tick cannot become a false
  first-entry exploration event.
- Creative/spectator movement resets the position cache and deposits nothing.

### 1.3 Path gate — `GrassWearActuator`

- `TRAVERSAL_WEAR_THRESHOLD = 31.0`.
- Eligibility: `corridorPass || roadPass || traversalPass || intentPass`.
- Existing corridor/road/intent gates are unchanged.
- `PathWearResult` and semantic telemetry expose `traversal_exposure`, `traversal_pass`, and the
  existing corridor/road/intent decisions, so a denial reason is observable.
- Minimum wear segment length: 9 steps, preserving the existing surface filter.

### 1.4 Direction and mutation — `SpatialBehaviorHelper`

- `resolvePathDirection` chooses the dominant ledger axis (X vs Z) and returns a cardinal step.
- The worn segment is clamped inside the chunk; diagonal steps cannot leak into a neighbour.
- Existing exclusion rules (already worn, functional/valuable blocks) are preserved.

### 1.5 Interpretation plumbing

`ChunkInterpretation` and `InterpretationService` carry the new exposure and axis values so the
actuator and telemetry see the same numbers. No A/M/D/B/S equation, coefficient or default was
changed.

## 2. Threshold calibration [measured, not guessed]

The original design target was "two full ordinary traversals of a 16-block chunk". Live
measurement showed an exact edge-aligned pass deposits **15.918** in the fully crossed chunk,
and two passes deposit **31.765**. The nominal 32.0 threshold is therefore above the measured
two-pass result by 0.235 and would reject the calibrated target.

Calibration applied: **32.0 → 31.0**.

Justification:

- One pass: 15.918 < 31.0 → no path (negative control).
- Two passes: 31.765 ≥ 31.0 → eligible (positive control).
- The threshold remains close to two passes, not one, and far above incidental movement
  (a few blocks) or a single chunk crossing from unrelated activity.
- The change was made only after the segment-splitting defect was fixed; it is not a substitute
  for accumulation.

The measured values and path blocks are in `PHASE9_MOVEMENT_LIVE_VALIDATION.md`.

## 3. Regression tests [measured]

| Test class | Coverage |
|---|---|
| `TraversalLedgerTest` | accumulation, exact distance, decay, prune, persistence round-trip, schema compatibility |
| `TraversalWearDirectionTest` | dominant axis, cardinal direction, in-chunk clamping |
| `PathGateTelemetryTest` | gate truth table, denial reasons, telemetry fields |
| `MovementDiscontinuityTest` | teleport/respawn predicate and no exposure on discontinuity |
| `MovementPathFormationTest` (pre-existing) | sustained movement path formation still passes |
| `PathFormationReachabilityTest` (pre-existing) | legacy sustained-walk reachability still passes |

Full suite after the final calibration: **723 tests, 104 classes, 0 failures, 0 errors,
0 skipped** (`evidence/reports_meta/test_summary.json`).

## 4. What was deliberately not changed

- No substrate equation or coefficient.
- No per-tick movement magnitude.
- No corridor/road/intent threshold.
- No unrelated mining, weather, forestry or counter behaviour.
- No CLASS D ecology.
- No new dependency.

## 5. Measured evidence vs interpretation

**Measured:** constants, code paths, test counts, live exposure values, block mutations.

**Interpretation:** the claim that a separate block-distance ledger is the smallest correction
that preserves field semantics. The claim is supported by the positive/negative live controls,
not by the mere existence of new code.
