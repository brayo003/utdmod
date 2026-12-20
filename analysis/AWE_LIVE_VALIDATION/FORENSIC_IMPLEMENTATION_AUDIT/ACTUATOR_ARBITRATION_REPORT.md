# ACTUATOR_ARBITRATION_REPORT.md
## UTD Forensic Implementation Audit — Actuator Arbitration

---

## 1. The Conflict: S3-G Evidence

The S3-G campaign observed 367 causal mutation records, 162 distinct positions, 40 positions modified by both restoration and road wear, with one position changing 9 times. The conflict is:

```
GROUND_RESTORATION: DIRT/COARSE_DIRT → GRASS_BLOCK
ROAD_WEAR:          GRASS_BLOCK/DIRT → DIRT or DIRT_PATH
```

---

## 2. What the Source Actually Does (source-verified)

### GrassWearActuator (road wear)
File: `src/main/java/com/utdmod/field/GrassWearActuator.java`

Road wear targets identified by `RoadWearModel.Composition`:
- `EXPOSED_DIRT` → `Blocks.DIRT`
- `DIRT_PATH` → `Blocks.DIRT_PATH`
- `COARSE_DIRT` → `Blocks.COARSE_DIRT`

The write path goes through `SpatialBehaviorHelper.wearColumnTo()`. The eligible input blocks (what can be worn) are governed by `TerrainMutationSafety.canWearAsRoad(block)`:
```java
public static boolean canWearAsRoad(GroundMaterial material) {
    return material == GroundMaterial.GRASS_BLOCK || material == GroundMaterial.DIRT;
}
```

Road wear can convert: `GRASS_BLOCK → DIRT`, `GRASS_BLOCK → DIRT_PATH`, `DIRT → DIRT_PATH`.

### RegionEcologyManager (ecological ground restoration)
File: `src/main/java/com/utdmod/core/TerrainMutationSafety.java`, method `restoreGroundToGrass()`

```java
public static boolean isRecoverableGround(GroundMaterial material) {
    return material == GroundMaterial.DIRT || material == GroundMaterial.COARSE_DIRT;
}
```

Ecology can restore: `DIRT → GRASS_BLOCK`, `COARSE_DIRT → GRASS_BLOCK`.

### EcologicalVegetationActuator
Only writes **air positions** (places vegetation above soil). Never writes ground blocks. **No conflict with road wear**.

---

## 3. The Conflict Zone — Exact Blocks

| Block | Road wear can read it? | Ecology can write it? | Ecology can read it? |
|-------|----------------------|----------------------|---------------------|
| `GRASS_BLOCK` | ✅ (can wear to DIRT or DIRT_PATH) | ✅ (restoration output) | ✅ (ecology degrades it to COARSE_DIRT/DIRT) |
| `DIRT` | ✅ (can wear to DIRT_PATH) | ✅ (restoration output: DIRT→GRASS) | ✅ (ecology writes it as degradation) |
| `COARSE_DIRT` | ❌ (canWearAsRoad returns false) | ✅ (restoration output: COARSE→GRASS) | ✅ (ecology writes it as degradation) |
| `DIRT_PATH` | ❌ (idempotent) | ❌ **PROTECTED** via isRoadSurface() | ❌ |

**Key finding**: `DIRT_PATH` is explicitly protected — `TerrainMutationSafety.isRoadSurface(block)` returns true for `DIRT_PATH`, and `isRecoverableGround()` excludes it. Ecological restoration **cannot** overwrite `DIRT_PATH`. An established road is safe.

The **actual conflict zone** is `DIRT` and `COARSE_DIRT`:
- Road wear can produce DIRT (from GRASS) and COARSE_DIRT (later stages)
- Ecology recovery can restore DIRT and COARSE_DIRT back to GRASS_BLOCK
- Road wear can then re-wear GRASS_BLOCK back to DIRT

This is the confirmed ping-pong pattern observed in S3-G.

---

## 4. Why the Current Implementation Has No Arbitration

`TerrainMutationSafety` establishes ownership for `DIRT_PATH` (road-owned), but not for `DIRT` or `COARSE_DIRT`. Both systems treat these as free-to-modify transitional materials:

```java
// TerrainMutationSafety comment:
// DIRT and COARSE_DIRT are transitional materials produced by BOTH systems
// (road wear and ecological bare ground). Either may reclaim them without erasing
// the other's persisted state: the road's durable-wear ledger and the ecological
// unit state are independent
```

The comment explicitly acknowledges this — it describes the design intent as "compose without interference" because the persistent ledgers are separate. But the **visible block** oscillates between DIRT and GRASS, which is what the campaign observed.

---

## 5. The Competing Actuators in Detail

There are exactly two actuators writing ground blocks:
1. `GrassWearActuator` via `SpatialBehaviorHelper.wearColumnTo()` — writes DIRT, DIRT_PATH, COARSE_DIRT
2. `RegionEcologyManager` via `TerrainMutationSafety.restoreGroundToGrass()` — writes GRASS_BLOCK

They both re-read the current block immediately before writing (TOCTOU guards). Since they run in the same server tick on the same thread, whichever runs last wins.

`FieldActuatorRegistry.actuateAll()` runs `GrassWearActuator` before `EcologicalVegetationActuator`, but `RegionEcologyManager` runs on its own `ServerTickEvents.END_SERVER_TICK` handler with a 4-tick cadence. The two are not ordered relative to each other within a single tick.

---

## 6. Proposed Arbitration Contract

The external analysis is correct that an explicit policy is needed. Three candidate policies from the analysis:

**Policy A — Road retains ownership while traffic is active**
- Mechanism: If `ledger.durableWear(index) > STAGE1_THRESHOLD` for a cell, skip ecological restoration for that position.
- Requires: Ecology reads the `SpatialTrafficLedger` for a position before deciding to restore.
- Risk: If traffic ledger isn't accessible to ecology, adds coupling.

**Policy B — Recovery takes precedence after traffic-free interval**
- Mechanism: Ecology may restore if the cell's last-seen traffic exposure has decayed below a threshold.
- Requires: Ecology reads the per-cell `durableWear` from the `SpatialTrafficLedger`.
- Cleaner: leverages the already-persisted durable wear state.

**Policy C — Road wear is suppressed at actively recovering positions**
- Mechanism: `GrassWearActuator.wearColumnTo()` checks if the position's `LocalEcologyState.succession()` is in a recovery family before writing.
- Requires: Road wear reads ecological state.
- Concern: adds ecological dependency to the road system.

**Recommended policy (owner must decide): Policy B**

The durable wear ledger already encodes road persistence. If `durableWear > 0` for a cell that maps to a surface position, that position is "road-claimed" regardless of its current block. Ecology should check `durableWear` before restoring. When `durableWear` decays below a threshold (the existing half-life mechanism), ecology is free to restore. This uses existing data structures without adding new dependencies.

**Single concrete addition required**:
In `TerrainMutationSafety.restoreGroundToGrass()`, add a predicate check: if the position maps to a spatial traffic cell with non-zero durable wear, return false without writing.

This requires passing the `SpatialTrafficLedger` to the restoration call, which currently doesn't have it.

---

## 7. Classification

| Issue | Classification |
|-------|---------------|
| DIRT_PATH protection | ✅ Already implemented correctly |
| DIRT/COARSE_DIRT ping-pong | **Confirmed implementation gap** — no arbitration rule |
| EcologicalVegetationActuator vs road wear | ✅ Not in conflict — vegetation writes air only |

---

## Confidence: HIGH — conflict zone precisely identified from source; policy options clear but owner decision required on which to implement
