# Phase 9 — Movement Path Diagnosis

**Status:** Complete (Stage 1 diagnosis)
**Question:** Why did 2,109 Phase 8 movement perturbations produce no dirt path, and what is the
smallest causally justified correction?

---

## 1. Production pathway [measured from source]

| Stage | Production location | Observed behaviour |
|---|---|---|
| Movement capture | `TensionServerTick.trackPlayerMovement` | Every server tick with horizontal/vertical displacement > 0.1² |
| Perturbation | `ResearchPerturbationBridge.applyLocalPerturbation(..., MOVEMENT, action, amount)` | walk `0.0015`, sprint `0.0022`, swim `0.002`, elytra `0.0035`; nether ×1.25 |
| Substrate deposition | `ChunkTensionData` / `SubstrateState` | Deposits into the chunk containing the player that tick |
| Integration | 5-tick substrate integration | Activation, memory, depth, baseline, transport |
| Interpretation | `ChunkInterpretation`, `InterpretationService` | Corridor strength and road tendency derived from substrate |
| Eligibility | `GrassWearActuator.evaluatePathGate` | Corridor ≥ `1e-6` OR road ≥ `0.45` OR intent OR (new) traversal ≥ threshold |
| Mutation | `SpatialBehaviorHelper.wearPathSegment` → `GrassWearActuator` | Grass block → dirt path; dirt → coarse dirt, with surface/block filters |

## 2. Numerical diagnosis of the Phase 8 failure [measured from Phase 8 evidence]

| Quantity | Phase 8 value | Gate | Result |
|---|---:|---:|---|
| Movement perturbations | 2,109 | — | captured |
| Maximum activation | 0.01995 | — | per-tick equilibrium |
| Maximum corridor strength | `6.67e-7` | `1e-6` | FAIL |
| Maximum road tendency | 0.002994 | 0.45 | FAIL |
| Movement-generated dirt paths | 0 | — | none |
| Mining-generated path at `(184,91,200)` | verified | mining gate | mining provenance |

### Why repeated movement did not accumulate

`[interpretation, supported by the measured equilibrium]` Each movement tick adds a small
activation impulse (walk 0.0015), while activation decays every integration step. After a few
seconds the chunk reaches an equilibrium near `0.05`; additional ticks at the same rate replace
decay rather than accumulating. Corridor strength is derived from the transport gradient, which
is small when adjacent route chunks are all activated similarly. Therefore a longer walk raises
the equilibrium only marginally and does not integrate route history.

This explains the Phase 8 result without requiring a threshold change. Lowering `1e-6` alone
would also admit spatially diffuse activity and would not distinguish a travelled corridor from
a temporarily active area.

## 3. Phase 8 dirt path provenance [measured]

The verified path at `(184,91,200)` was produced by mining-related influence:

- movement corridor and road gates both failed;
- mining influence reached path eligibility;
- the actuator record and block verification agree on the mutation.

It must not be cited as a movement trail. This corrects the contradictory Phase 8 wording; see
`PHASE9_PHASE8_EVIDENCE_RECONCILIATION.md`.

## 4. Correction options considered

| Option | Assessment |
|---|---|
| Lower corridor threshold | Rejected: would admit diffuse activity, does not add route memory, damages selectivity |
| Raise per-tick impulse | Rejected: changes substrate equations and mining/weather balance; equilibrium still caps accumulation |
| Increase transport coupling | Rejected: globally changes field semantics and performance |
| Persist traversal exposure separately | **Selected:** direct block-distance memory of foot traffic, independent of A/M/D/B/S, decays slowly, can drive only path wear |

## 5. Selected model

`[interpretation, then measured]` A persisted `traversalExposure` ledger in **block-distance
units**, plus per-axis exposure for direction:

- Accumulates the exact travelled distance each accepted movement tick.
- Segments are split at chunk boundaries so a border tick is not lost.
- Half-life: 1,800 s (30 min).
- Pruned below `1e-3`.
- Persisted in chunk NBT alongside substrate state (separate maps).
- Eligibility branch: `traversalExposure >= TRAVERSAL_WEAR_THRESHOLD`.
- Initial threshold: `32.0` block-distance units (about two 16-block passes).
- Dominant axis selects a cardinal wear segment; the segment is clamped inside the chunk.

## 6. Demonstration target set before calibration

**Target:** two full ordinary walking passes along the same 16-block-per-chunk corridor must
produce a visible path in the target chunk; one pass must not. This is modest, ordinary
gameplay, and it has a clear negative control.

Calibration and measured results are in `PHASE9_MOVEMENT_MODEL_IMPLEMENTATION.md` and
`PHASE9_MOVEMENT_LIVE_VALIDATION.md`.

## 7. Measured evidence vs interpretation

**Measured:** the Phase 8 values, the Phase 9 source constants and the final live exposures
(15.918 one pass; 31.765 two passes; 8 dirt-path blocks).

**Interpretation:** the equilibrium explanation and the choice of a separate ledger. The
explanation is consistent with the measured saturation and with the fact that a single pass
produces about half the exposure of two passes.
