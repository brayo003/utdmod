# CHANGE_CONTROL.md
## Decision D1 — Change Control Record

**Date:** 2026-12-17  
**Branch:** `defect-correction-baseline`  
**HEAD commit:** `316fbffda474d90546cb9016e69de7b84278f557`  
**Commit made by this task:** none  
**Push performed:** none  
**Deployment performed:** none  
**Live campaign / Minecraft process launched:** none

---

## 1. Git state after implementation

`git status --short`:

```text
 M src/main/java/com/utdmod/core/TerrainMutationSafety.java
 M src/main/java/com/utdmod/ecology/SuccessionModel.java
 M src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java
 M src/test/java/com/utdmod/ecology/SuccessionModelTest.java
?? analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/
?? analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/
?? analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/
?? analysis/AWE_LIVE_VALIDATION/POST_LIVE_FORENSIC_AUDIT/
?? analysis/AWE_LIVE_VALIDATION/DECISION_D1_IMPLEMENTATION/
?? src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java
?? src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java
```

### Attribution

| Path | Status / owner |
|---|---|
| `src/main/java/com/utdmod/core/TerrainMutationSafety.java` | Decision D1 production change (this task) |
| `src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java` | Decision D1 new focused tests (this task) |
| `analysis/AWE_LIVE_VALIDATION/DECISION_D1_IMPLEMENTATION/` | Decision D1 reports (this task) |
| `src/main/java/com/utdmod/ecology/SuccessionModel.java` | Pre-existing uncommitted Decision A/B change; untouched by D1 |
| `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java` | Pre-existing uncommitted Decision A/B test change; untouched by D1 |
| `src/test/java/com/utdmod/ecology/SuccessionModelTest.java` | Pre-existing uncommitted Decision A/B test change; untouched by D1 |
| `src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java` | Pre-existing untracked Decision A/B test; untouched by D1 |
| `analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/` | Pre-existing forensic evidence; preserved untouched |
| `analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/` | Pre-existing forensic evidence; preserved untouched |
| `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/` | Pre-existing decision/live evidence; preserved untouched |
| `analysis/AWE_LIVE_VALIDATION/POST_LIVE_FORENSIC_AUDIT/` | Pre-existing forensic reports; preserved untouched |
| `analysis/AWE_LIVE_VALIDATION/DECISION_D1_IMPLEMENTATION/` | New reports directory (this task) |

`git diff --stat` for tracked files shows D1's `TerrainMutationSafety.java` change alongside the
pre-existing Decision A/B modifications. No historical forensic report or campaign world was
deleted or overwritten. The built JAR exists only at
`build/libs/utdmod-1.4.0-road-ecology.jar` (SHA-256
`d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`); it was not copied or
deployed to server/client runtime directories.

---

## 2. Scope compliance

Confirmed unchanged by D1:

- Road-wear generation, sampling, attribution and expiry rules (`GrassWearActuator`,
  `SpatialBehaviorHelper`, `RoadWearModel`, `SpatialTrafficLedger`).
- Succession coefficients, thresholds, probabilities, recovery behavior (including pre-existing
  Decision A/B edits left as-is).
- `VisualPattern.EXPOSURE_TARGET`.
- Forestry/mining disturbance interpretation and harness/protocol setup.
- Resource regeneration, vegetation placement, weather, mobs, villages, structure markers and
  other actuators.
- Configuration files and persistent schema (`durableWear` reused as-is).
- Existing `DIRT_PATH` protection and all other `TerrainMutationSafety` eligibility rules.

No unrelated fixes were attempted. No additional defect was identified that required changes
outside D1.

---

## 3. Deviations and blockers

**Deviations:** none.

**Blockers:** none.

**Not performed by design:** commit, push, production deployment, live Minecraft validation, and
campaign status changes. Separate owner approval is required for deployment and execution of
`LIVE_REVALIDATION_PROTOCOL.md`.
