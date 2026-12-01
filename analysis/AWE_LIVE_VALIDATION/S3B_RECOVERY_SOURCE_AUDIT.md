# S3-B Recovery Source Audit

**Date:** 2026-11-26  
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (dirty tree)  
**Evidence primary:** `S3B_RERUN3/` semantic telemetry session `2026-11-26T04-48-28`  
**Installed JAR audited:** `utdmod-1.4.0-road-ecology.jar` SHA-256 `9677fb9d…` build `20261126_014234`

---

## 1. Recovery chain (production call order)

| Step | Mechanism | Class / method |
|---|---|---|
| 1 | Forestry disturbance event | Harness / `DisturbanceInterpreter` → `LocalEcologyState.addDisturbance` |
| 2 | Disturbance classification | `DisturbanceInterpreter` → forestry → `SurfaceTreatment` default bare = `COARSE_DIRT` (`RegionEcologyManager.bareGroundFor`) |
| 3 | Regional policy selection | `RegionEcologyManager.selectPolicy` → `EcologyPolicy.RECOVERY` when low-tension gate met |
| 4 | Regional stress / tension | `RegionEcologyManager.onEndServerTick` stress drain under RECOVERY; substrate via `RegionalSubstrateState` |
| 5 | Local succession transition | `SuccessionModel.update(state, activeDisturbance, localRecovery, tick)` |
| 6 | Surface degradation state | `LocalEcologyState.succession()` + world blocks via prior degradation plans |
| 7 | Recovery eligibility (ladder) | `energy == 0 && support > 0 && degradationProgress > 0` → `recover()` |
| 8 | Ground restoration decision | `applySuccessionAction` → Rule R → `applyRecoveryStage` → `VisualPattern.recoveryPlan` |
| 9 | Ground restoration mutation | `TerrainMutationSafety.restoreGroundToGrass` → `world.setBlockState` |
| 10 | Cover establishment decision | Ecology `placeCover` (staged) **and** `EcologicalVegetationActuator` |
| 11 | Cover actuator eligibility | `VegetationEstablishment.MIN_VEGETATION_CONDITION = 0.35`; cooldown |
| 12 | Final block placement | `world.setBlockState` via ecology or actuator |

Cadence: `REGION_STEP=4`, `CHUNKS_PER_REGION=2`, `BLOCKS_PER_CHUNK=2`.

---

## 2. Independent state checklist (do not conflate)

| State | RERUN3 target `(-20,-13)` |
|---|---|
| Regional policy = RECOVERY | YES — 304 `[REGION_RECOVERING]` events |
| Local succession = EARLY_RECOVERY or later | PARTIAL — enters EARLY_RECOVERY then is reset |
| Ground restoration eligibility | RARE — 106× `recovery_plan_restore_ground_false`, 51× already grass, **1×** coarse→grass |
| Ground restoration execution | 1 verified target mutation; 58 process-wide coarse→grass persistence events |
| Cover placement eligibility | NO — vegetation condition ≈0.04–0.09 ≪ 0.35; cooldown / substrate_not_authorised dominate |
| Cover placement execution | NO on target (dead_bush persists; no new short_grass/fern)

---

## 3. Exact failed gate

### Expression (JAR bytecode `SuccessionModel.transitionZoneNeighbourPressure`)

```
sanitize(own); sanitize(mean);
if (own < mean - 1.0e-6) return sanitize(neighbourPressure);
else return 0.0;
```

### Inputs (RERUN3 target, representative DEGRADE at tick 1032)

| Variable | Value |
|---|---|
| `own_severity` | 3.87697 (EARLY_RECOVERY, still heavily degraded) |
| `neighbour_mean_severity` | 3.87721 |
| `neighbour_pressure_before_gate` | ≈0.34 |
| `neighbour_pressure_after_gate` | **0.339** (PASSED) |
| `fresh_disturbance_consumed` | 0.0 |
| `recovery_support` | ≈0.62 |

### Required for endogenous recovery

`activeDisturbance == 0` so `SuccessionModel.update` takes the RECOVER branch.

### Actual rejection / interruption

Gate admitted neighbour pressure because `own < mean` by ~2e-4 after a partial recovery step.
`degrade()` then ran and **reset `recoveryProgress` to 0** (`recovery_progress_reset: true`).

Target chunk succession over the run: **RECOVER 46 / DEGRADE 34**. Every DEGRADE observed on the target had `fresh=0` and `gated>0` with `own` still ≫ 0.

### Working-tree source already contains the intended replacement

```java
if (own > SpatialEcology.TRANSITION_DELTA) {
    return 0.0; // already-degraded / recovering: never held by neighbours
}
if (own < mean - SpatialEcology.TRANSITION_DELTA) {
    return sanitize(neighbourPressure); // undisturbed healthier perimeter only
}
return 0.0;
```

This was **not** in the RERUN3 JAR. Applying the working-tree rule to the tick-1032 inputs yields `0.0` (own ≫ Δ).

---

## 4. Root-cause classification

**Primary: A + B (combination), with D as a rate multiplier — not the lock itself.**

| Code | Finding |
|---|---|
| **A** | Recovery is interrupted by a spatial contrast rule that fires precisely when a unit becomes *slightly* healthier than its still-degraded neighbours. Uniform interiors begin recovering, then the contrast their own progress creates re-admits pressure. |
| **B** | Circular: meaningful recovery requires sustained RECOVER steps; those steps lower `own` relative to `mean`, which re-enables DEGRADE, which zeros `recoveryProgress`. |
| C | Succession *can* enter EARLY_RECOVERY; it does not lack a transition rule. |
| D | Scheduler cadence (~6 target selections / 2000 ticks) multiplies the ping-pong damage but is not the absorbing lock. |
| E | Surface mapping (forestry→coarse dirt) is correct; not the stall cause. |
| F | Cover actuator eligibility fails downstream (`veg ≪ 0.35`) because succession never accumulates enough vegetation condition under the ping-pong. |
| G | **A+B primary; D+F secondary consequences.** |

Proof artifacts:

- JAR javap of `transitionZoneNeighbourPressure` (Phase 0).
- `semantic_disturbance_decomposition` + `semantic_succession_transition` for chunk `(-20,-13)`.
- Census: target coarse 64→63; `(-22,-13)` 152→133 (partial process-wide restoration where ping-pong was less severe).
- Cover: 412 612× `THRESHOLD_NOT_MET`.

---

## 5. Where the chain stops

```
disturbance stopped
  → RECOVERY policy selected                    ✓
  → recoverySupport ≈ 0.62                      ✓
  → neighbour gate (JAR Rule N)                 ✗ intermittent FAIL (ping-pong)
  → SuccessionModel.RECOVER sustained           ✗ reset by DEGRADE
  → EARLY_RECOVERY held                         ✗ oscillates with FRACTURED
  → VisualPattern.restoreGround                 ✗ mostly false / wrong column
  → setBlockState coarse→grass                  ✗ 1 on target
  → vegetationCondition ≥ 0.35                  ✗ never
  → cover actuator / cover place                ✗ THRESHOLD_NOT_MET
```

The first failed link that prevents a viable endogenous route is the **neighbour-pressure gate that re-admits disturbance into already-degraded recovering units**.
