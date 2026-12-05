# Actuator Evaluation Trace

**Date**: 2026-12-05  
**Check**: `6_actuator_evaluation / actuator_decision_path_executed`

---

## Metric separation

| Metric | Historical | Pre-correction rerun | Corrected run |
|---|---|---|---|
| Registered actuator count | 8 | 8 | 8 |
| Dispatch count (chunks × passes × actuators) | 9×2×8=144 | 9×2×8=144 | 9×2×8=144 |
| `ecological_vegetation_evaluations` | 9 | 0 | 9 |
| `ecological_vegetation_plans` | 9 | 0 | 9 |
| `ecological_vegetation_placements` | 0 (NOT EXERCISED) | 0 (NOT EXERCISED) | 0 (NOT EXERCISED) |
| `ecological_vegetation_missing_local_state` | 0 | 0 | 0 |
| Check verdict | PASS | FAIL | PASS |

The dispatch count was unchanged — all actuators were invoked in all three runs. The zero evaluations were not caused by the registry failing to call the actuator.

---

## Zero evaluations: exact causal path

```
FieldActuatorRegistry.actuateAll(world, interpretation)
  → EcologicalVegetationActuator.actuate(world, interpretation)
      → chunkLoaded gate: PASS (fake world returns true)
      → isSubstrateAuthorised(deepHistory, activation, stress):
            deepHistory = semantics.deepHistory()  — derived from D=0.12 ≈ 0.128
            activation  = semantics.activation()   — derived from A=0.20 (old seed)
                                                      normalized: A/(1+A) ≈ 0.167
            stress      = semantics.ecologicalStress()
            
            Gate: activation <= CALM_ACTIVATION_MAX (0.03)
            0.167 <= 0.03 → FALSE → early return
      → evaluations counter never incremented
```

With the corrected seed A=0.005: `activation = 0.005/(1+0.005) ≈ 0.00498`, which satisfies `≤ 0.03`. The gate passes and evaluations increment.

---

## Village / particle / resource NPEs (pre-correction run only)

In the pre-correction failed rerun, `VillageActuator`, `ParticleVisualActuator`, and `ResourceRegenerationActuator` threw NPEs against the fake world. These occurred because the changed dynamics (higher effective semantics from A=0.20 seed) crossed prosperity/stress thresholds that triggered world-touching code paths the fake world cannot support.

These NPEs did **not** affect the ecology actuator count — the registry catches each actuator's exception independently. The NPEs are not present in the corrected run because:
1. The corrected seed A=0.005 produces lower semantics values, keeping those actuators in threshold-not-met paths
2. Even if they did trigger, they remain correctly contained by the registry's per-actuator exception handler

---

## World mutation count

Block placement remains NOT_EXERCISED in all runs. This is expected: `Blocks` registry is not bootstrapped in a headless JVM. The check is explicitly marked NOT_EXERCISED in the harness and does not contribute to the FAIL/PASS verdict.
