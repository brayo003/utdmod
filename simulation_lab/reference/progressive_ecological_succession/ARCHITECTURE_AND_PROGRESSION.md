# Architecture and Progression

**Classes:** `com.utdmod.ecology.SuccessionModel`, `com.utdmod.ecology.SuccessionState`
**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

---

## 1. Stage ladders

Two ladders plus one distinct mature condition (`SuccessionModel.Family`):

- **DEGRADATION** (index 0..4): `HEALTHY → EARLY_DISTURBANCE → DEGRADED → SEVERELY_DEGRADED → FRACTURED`
- **RECOVERY** (index 1..4): `EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → MATURE_RECOVERY`
- **MATURE**: `ANCIENT` (index 0) — outside both ladders.

`Stage.index()` gives the band ordinal within a family. `degradationStageFor(progress)` and
`recoveryStageFor(progress)` (each with a hysteresis overload) map a continuous progress value to a
stage.

## 2. Progression variables and thresholds

| Constant | Value | Meaning |
|---|---|---|
| `MAX_PROGRESS` | 4.0 | progress range `[0,4]`; bands `[0,1) … ≥4` |
| `UPDATE_INTERVAL_TICKS` | 4 | succession update cadence |
| `STAGE_HYSTERESIS` | 0.25 | band-edge damping |
| `DEGRADATION_RATE` | 1.0 | base degradation gain |
| `STABILITY_RESISTANCE` | 0.6 | how much stability resists degradation |
| `GROUND_DISTURBANCE_RATE` | 0.35 | ground disturbance gain |
| `VEGETATION_LOSS_RATE` | 0.45 | vegetation loss gain |
| `REGENERATION_LOSS_RATE` | 0.30 | regeneration loss gain |
| `STABILITY_LOSS_RATE` | 0.10 | stability loss gain |
| `RECOVERY_RATE` | 0.25 | base recovery gain |
| `RECOVERY_DEGRADATION_RELIEF` | 0.7 | recovery relief factor |
| `GROUND_RESTORE_RATE` | 0.20 | ground restore gain |
| `VEGETATION_RESTORE_RATE` | 0.30 | vegetation restore gain |
| `REGENERATION_RESTORE_RATE` | 0.25 | regeneration restore gain |
| `STABILITY_RESTORE_RATE` | 0.08 | stability restore gain |
| `DEFAULT_STABILITY` | 0.5 | default stability for fresh state |

All rates are **provisional** pending the deferred gameplay campaign.

## 3. Progression semantics

- **Disturbance is an increment, not a level.** `SuccessionModel.update(state, disturbance,
  recoverySupport, tick)` advances the severity index by an increment; a large increment can jump
  several bands, a small one moves a fraction of a band. Progression speed therefore depends on
  intensity × duration, not forced stepping.
- **Recovery** is modulated by `regenerationPotential`; recovery support can rebuild regeneration
  directly, so `FRACTURED` is not permanent. Renewed disturbance interrupts recovery
  (`recoveryProgress` reset to 0). On completion the unit settles back to `HEALTHY`.
- **ANCIENT** early-returns and never degrades — it is a genuinely distinct mature condition, not the
  top of the recovery ladder.

## 4. State validation

`SuccessionState` fields: `stage`, `degradationProgress`, `recoveryProgress`, `groundDisturbance`,
`vegetationCondition`, `regenerationPotential`, `ecologicalStability`, `lastSuccessionUpdate`. Every
setter is clamped via `SuccessionModel.clamp(...)`, so no caller or corrupt save can place state out
of range.

## 5. Tests

`com.utdmod.ecology.SuccessionModelTest` (23), `com.utdmod.ecology.SuccessionStateTest` (13),
`com.utdmod.ecology.EcologySuccessionTest` (13).
