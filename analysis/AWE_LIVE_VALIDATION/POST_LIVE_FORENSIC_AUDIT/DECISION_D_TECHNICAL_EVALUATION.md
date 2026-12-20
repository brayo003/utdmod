# DECISION_D_TECHNICAL_EVALUATION.md
## Post-Live Forensic Audit — Decision D Technical Evaluation

---

## 1. The Conflict: Source-Verified

**`TerrainMutationSafety.isRecoverableGround()`** permits ecology to write `DIRT/COARSE_DIRT → GRASS_BLOCK`.  
**`GrassWearActuator`** via `SpatialBehaviorHelper.wearColumnTo()` writes `GRASS_BLOCK → DIRT`.  
Neither consults the other's state. `DIRT_PATH` is already protected and unaffected by this conflict.

**Live evidence**: 8 positions toggled in the full run; maximum 5 mutations at one position within 760 ticks (ticks 46,290–51,050 at position (13,68,-12)).

---

## 2. D1 Policy Evaluation (Recommended)

**Policy**: Ecology restoration skips the ground write when `SpatialTrafficLedger.getDurableWear(cellIndex) > threshold`.

| Criterion | Evaluation |
|-----------|-----------|
| Existing ledger sufficient | ✅ — `durableWear` is per-cell, persisted in `ChunkTensionData` NBT |
| Decay behavior sufficient | ✅ — durable wear decays by spatial half-life; abandoned roads reclaimed |
| Deterministic across reload | ✅ — `durableWear` survives chunk unload/reload and server restart |
| Race condition possible | ❌ No — both actuators on server thread; check is synchronous |
| Risk of permanent suppression | ❌ No — decay to zero removes claim |
| New persisted state required | ❌ No — reuses existing `durableWear` |
| Scope of code change | Minimal: 1 new predicate in `TerrainMutationSafety`, 1 guard in `restoreGroundToGrass()` |
| Affect on road wear | None — road wear path unchanged |
| Affect on `DIRT_PATH` protection | None — existing protection untouched |

---

## 3. D1 is Technically Justified

The existing `durableWear` already represents exactly the concept needed: "this surface has been claimed as a road by repeated traversal and must be maintained as such." The cell index maps deterministically from block position. The decay mechanism handles expiry without additional state.

The only open question for the owner is the threshold value: `durableWear > 0.0` (any claim suppresses restoration) vs. `durableWear > STAGE1_THRESHOLD` (only established roads suppress restoration). The former prevents premature restoration of newly worn paths; the latter allows ecology to restore light wear before it becomes an established trail.

---

## 4. Required Steps Before Implementation

1. Owner decision on threshold value  
2. Headless tests for claim predicate (see `S3G_ACTUATOR_ARBITRATION_ROOT_CAUSE.md` §4)  
3. Deterministic S3-G replay with no-toggling acceptance  
4. Full suite including `TerrainSystemIntegrationTest`, `SpatialRoadWearTest`, `RoadWearCompositionLatticeTest`  
5. Live 5000-tick S3-G rerun with new JAR before updating campaign status
