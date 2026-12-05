# Actuator Verification Closure

**Date**: 2026-12-05

---

## Corrected scenario seed verification

**Seed**: A=0.005, M=0.15, transport=0.0, D=0.12, B=0.15

After 60 integration steps the interpreted activation semantics at chunk 100,100:

```
activation = 0.005 / (1 + 0.005) ≈ 0.004975
CALM_ACTIVATION_MAX = 0.03
gate: 0.004975 <= 0.03 → TRUE (authorized)
```

deepHistory computed from D=0.12:

```
deepHistory ≈ 0.1201 (measured, see numerical.csv)
MIN_DEEP_HISTORY = 0.10
gate: 0.1201 >= 0.10 → TRUE
```

stress:

```
ecologicalStress ≈ 0.473
MAX_STRESS = 0.65
gate: 0.473 <= 0.65 → TRUE
```

All three gates of `VegetationEstablishment.isSubstrateAuthorised` pass.

## Dispatch pathway

Production classes used (not mocked or duplicated):

- `FieldActuatorRegistry` — initialised with `initialize()`, iterates production registry
- `EcologicalVegetationActuator` — dispatched per chunk via `actuateAll`
- `VegetationEstablishment.isSubstrateAuthorised` — production gate, unmodified
- `SubstrateInterpretationEngine.computeSemantics` — production semantics computation

## Measured counts (run1 and run2, both identical)

```
ecological_vegetation_evaluations = 9   (9 chunks × 2 passes → gate passes on pass 2)
ecological_vegetation_plans        = 9
ecological_vegetation_placements   = 0  (NOT EXERCISED — requires real Blocks registry)
ecological_vegetation_missing_local_state = 0
```

The two-pass structure (pass 0 arms per-chunk jitter, pass 1 is the actual decision) is per-production-design. 9 plans from 9 chunks × 1 decision pass.

## Registry verification

```
registry_contains_ecological_actuator: PASS
registered=8  ids=[settlement_structure, ecological_vegetation, weather, particle_visual,
                   village, grass_wear, resource_regeneration, mob_behavior]
```

All 8 production actuators confirmed registered.

## Counts are real, not hardcoded

`EcologicalVegetationActuator.runtimeSnapshot()` reads live AtomicLong counters incremented inside `actuate()`. The delta between pre- and post-dispatch snapshots is the measurement. If the gate rejected all chunks, the delta would be 0 (as demonstrated in the attribution rows A and B).

## World mutation boundary

Block placement is **NOT EXERCISED**. `ResourceRegenerationActuator`, `EcologicalVegetationActuator.place()`, and `GrassWearActuator.wear()` require a bootstrapped Minecraft block registry (`net.minecraft.block.Blocks`). This is not available in a headless JVM without the Fabric runtime. The production decision pathway (evaluate → plan) is verified headlessly; the placement pathway (plan → place) is a live-only boundary.

This boundary is documented and unchanged from the historical baseline. It does not affect numerical digest validity.
