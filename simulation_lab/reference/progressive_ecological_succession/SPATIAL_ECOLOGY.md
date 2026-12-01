# Spatial Ecology

**Classes:** `com.utdmod.ecology.LocalEcologyState`, `com.utdmod.ecology.SpatialEcology`
**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. Local ecological units

`LocalEcologyState` is a chunk-keyed unit that wraps a `SuccessionState` plus:

- `localDisturbance` — a bounded accumulator (clamped to ≤ `MAX_PER_STEP`),
- `dominantType` — the highest-weight disturbance type seen,
- `lastUpdateTick`.

The six regional counters are **not** duplicated into every local unit (avoids state explosion).
`addDisturbance(energy, type)` and `decayDisturbance(factor)` (decay `0.5` in the manager) bound the
accumulator. NBT keys: `s`/`dist`/`type`/`tick`.

## 2. Region aggregation

`SpatialEcology.summarize(units)` produces a `Summary(units, meanSeverity, meanVegetation,
meanRegeneration, dominant)` with deterministic ties; `EMPTY_SUMMARY` for no units.
`severity(state)` = clamped `degradationProgress − recoveryProgress`.

## 3. Ecological mosaics and transition zones (emergent)

`effectiveStage(own, neighbourSeverities, weight)` blends a unit's severity with the **bounded mean**
of its neighbours' severities. Transitions therefore **emerge** rather than being painted:

- a large clearing keeps a severely degraded centre (all four neighbours disturbed → the blend does
  not move), a milder/recovering perimeter (neighbours mixed), and undisturbed vegetation beyond;
- a lone disturbed chunk surrounded by untouched ground relaxes toward recovery;
- uniform neighbourhoods change nothing (`TRANSITION_DELTA = 1e-6` guard).

## 4. Bounded neighbour influence

| Constant | Value |
|---|---|
| `NEIGHBOUR_INFLUENCE_MAX` | 0.5 |
| `DEFAULT_NEIGHBOUR_WEIGHT` | 0.35 |
| `MAX_NEIGHBOURS` | 4 |
| `TRANSITION_DELTA` | 1e-6 |

Both `neighbourRecoverySupport` and `neighbourDisturbance` terms are capped, so influence attenuates
instead of cascading or forming feedback loops. Influence is a function of neighbours' **current
ecological state** (never substrate tension).

## 5. What is validated vs deferred

| Aspect | Status |
|---|---|
| Local units, aggregation, blending, bounded influence | AUTOMATED-TEST VALIDATED |
| Visible mosaic/transition appearance in gameplay | NOT TESTED — FINAL GAMEPLAY DEFERRED |
| Neighbouring-region influence experiments in a live world | NOT TESTED — FINAL GAMEPLAY DEFERRED |

## 6. Tests

`com.utdmod.ecology.SpatialEcologyTest` (17), `com.utdmod.ecology.LocalEcologyStateTest` (13),
`com.utdmod.ecology.RegionEcologyLocalLifecycleTest` (10).
