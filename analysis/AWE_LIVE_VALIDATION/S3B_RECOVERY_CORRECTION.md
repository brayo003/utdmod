# S3-B Recovery Correction Design

**Authorization:** uniformly degraded areas must have a viable endogenous recovery
route; recovery must not depend exclusively on spatial contrast with neighbouring
terrain. No arbitrary coefficient, threshold, succession-rate, or acceptance
weakening.

---

## 1. Precise defect

`SuccessionModel.transitionZoneNeighbourPressure` in the RERUN3 JAR admits
neighbour disturbance whenever `ownSeverity < neighbourMeanSeverity − Δ`,
including when the unit is still heavily degraded. Partial recovery therefore
re-opens the DEGRADE branch and `degrade()` zeros `recoveryProgress`.

## 2. Failed expression

```
if (own < mean - TRANSITION_DELTA) return neighbourPressure; else return 0;
```

## 3. Replacement logic (minimal)

Neighbour pressure is an infection of **undisturbed** ground only:

```
if (own > TRANSITION_DELTA) return 0;                 // already degraded/recovering
if (own < mean - TRANSITION_DELTA) return pressure;   // healthier undisturbed perimeter
return 0;
```

Reuses existing `SpatialEcology.TRANSITION_DELTA`. No new coefficient.

## 4. Why it works in a uniform degraded field

Every interior unit has `own ≫ Δ`, so gated pressure is identically 0 regardless
of neighbour equality or tiny severity differences. Endogenous
`recoverySupport` (substrate low-tension) drives `SuccessionModel.recover`
without a healthy/degraded contrast seed.

## 5. Why it is not unconditional regeneration

- Fresh own disturbance still degrades (Rule M unchanged).
- Recovery still requires `recoverySupport > 0` and `degradationProgress > 0`.
- VisualPattern probabilistic ground/cover gates unchanged.
- Cover actuator `MIN_VEGETATION_CONDITION` and cooldowns unchanged.
- Healthy undisturbed perimeter next to a clearing still receives spread.

## 6. Staged ground-before-cover preserved

`applyRecoveryStage` still restores ground via `VisualPattern.recoveryPlan`
before cover; vegetation actuator still requires its substrate preconditions.
No bypass of the succession state machine.

## 7. Unchanged equations / parameters

`RECOVERY_RATE`, `GROUND_RESTORE_RATE`, `VEGETATION_RESTORE_RATE`, all
degradation rates, `RECOVERY_GROUND_COVERAGE`, actuator thresholds, cooldowns,
`REGION_STEP` / `CHUNKS_PER_REGION` / `BLOCKS_PER_CHUNK`, forestry→coarse-dirt
mapping, ancient treatment path.

## 8. Side-effect tests

- Uniform degraded interior recovers with gated pressure 0.
- Partially-recovered unit vs still-degraded neighbours: pressure stays 0
  (RERUN3 ping-pong regression).
- Healthy unit at clearing edge still receives spread.
- Own fresh disturbance still interrupts recovery.
- Healthy regions with no disturbance do not spontaneously degrade.
- Cover eligibility still gated by vegetation condition.
