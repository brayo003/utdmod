# VEGETATION RUNTIME ATTRIBUTION AUDIT — `UTD_CONTROLLED_MINING_001`

Read-only forensics. Evidence: `Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java`, `com/utdmod/field/SettlementStructureActuator.java`, `Git/new_world/logs/latest.log`, `Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl`, world saves + backup. Nothing modified.

Verdict vocabulary: `SOURCE_VERIFIED`, `RUNTIME_VERIFIED`, `WORLD_STATE_VERIFIED`, `TELEMETRY_VERIFIED`, `SUPPORTED_INFERENCE`, `USER_OBSERVATION`, `NOT_OBSERVED`, `UNVERIFIED`.

---

## 1. RegionEcologyManager — runtime execution reconstruction

Called by: `TensionServerTick` (invoked server-side each tick), via `RegionEcologyManager` public methods; also referenced by `SpatialExchangeScheduler`-type systems? No evidence found — callers of `placeCover` are L2239 (`applyRestore`), L2262 (`applyGrowing`), L2363 (`applyAncient`), L2406 (recovery-patch path). Scheduled from `RegionEcologyManager` itself via region discovery loop (`RegionDiscoveryJob` at L1460 `VisualPattern.stepSeed(...)`; `LocalEcologyState` handling).

**Method schedules:**
- `placeCover` — invoked as part of region recovery/regrowth passes (`applyRestore` L2194-2242, `applyGrowing` L2248+, `applyAncient` L2363, recovery patch L2390-2410).
- Dead-bush writes: L2158 (burn treatment, `visualDeadBushPlaced++`), L2192, L2308, L2332.

**Preconditions found in source:** chunk-loaded target (`placeCover` L2053: `world.getBlockState(above).isAir()`), `VisualPattern`-derived plan (`RecoveryPlan`/`healthyCover`/`ancientCover`/`recoveryCover`), `colonisationGate` (L2258, L2404).

**Schedule independence from EcologicalVegetationActuator:** source-verified — `RegionEcologyManager` runs its own region passes; the two are independent.

**Can it run while region is DORMANT?** Source does not forbid it; recovery logic keys on `RegionHistory`/succession state. Unverifiable at runtime.

## 2. Persistent counters — forensics

| Counter | Type | Reset? | Persisted? | Where exposed |
|---|---|---|---|---|
| `visualRegrown` (L243, `placeCover` L2061) | static | L385 | No (no write found) | `runtimeSnapshot()` L557 → `ServerConsoleTestCommands` L268 |
| `visualDeadBushPlaced` (L237) | static | L382 | No | `runtimeSnapshot()` L554 |
| `visualRestored`, `visualScars`, `visualTransitional`, etc. | static | L379-390 | No | same |

So: static in-memory, reset in a `clear()`-style method (L370-390), exposed via server console command (`ServerConsoleTestCommands.java:268`). **NOT persisted to disk** (no NBT/save writes found; the save/backup scans contain none of these counters).

Also relevant: `RegionHistory` (per-region, persisted via `RegionPersistentState.dat` — present in save), `lastDisturbanceByRegion`, `selectionCursorByRegion` — but no success/vegetation outcome counts.

## 3. Existing runtime logs — search results

Searched (grep): `visualRegrown`, `visualDeadBushPlaced`, `placeCover`, `applyRestore`, `applyGrowing`, `applyAncient`, `recovery`, `colonisation`, `degradation`, `DEAD_BUSH`, `MOSS_CARPET`, `RegionEcologyManager`, `SettlementStructureActuator`, region IDs/chunk coords.

- `Git/new_world/logs/latest.log`: **0 matches** for all of the above.
- `~/.minecraft/instances/utd/logs/latest.log`: **0 matches**.
- `Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl`: **0 matches** (only ores).

Conclusion: **no log evidence of `RegionEcologyManager` writes or dead-bush placements exists in any scanned log.**

## 4. Six moss-carpet coordinates — geometric analysis

Final/backup blocks (WORLD_STATE_VERIFIED):
`(320,123,467)`, `(325,124,470)`, `(327,125,468)`, `(328,126,464)`, `(331,126,467)`, `(335,121,474)` — all chunk (20,29); backup = air (except (335,121,474) = grass_block).

Surface below: grep of region file shows grass/dirt/stone at nearby tops; the position (335,121,474) has backup grass_block, so both `placeCover` (which requires `above.isAir()`, L2053) and `EcologicalVegetationActuator` (requires target air, L309/L316) would need a mutation before reaching it.

`placeCover` writes to `surfacePos.up()` (L2239, L2262, L2363) and L2406 — **compatibly**: it can land on (335,121,474) only if the block above air changed to air first.

**Verdict:** Placement is geometrically consistent with `RegionEcologyManager`; the grass_block replacement requires an intermediate mutation — consistent with thinning/dirt exposure during recovery, but **no evidence of it exists**.

## 5. VisualPattern selection — computational audit

- `recoveryCover` (L409-423): roll < 0.60 → SHORT_GRASS, 0.68 → FERN, 0.80 → FLOWER, **0.86 → MOSS_CARPET** (index ≥3).
- `healthyCover` (L433-450): roll > density(`0.35+0.65·veg`) → NONE; else pick < 0.94 → MOSS_CARPET (vegetation ≥ 0.55).
- `ancientCover` (L452-457): roll < 0.82 → MOSS_CARPET.
- Seed inputs: `valueNoise(seed, x, z, PRIMARY_CELL, SALT_RECOVERY_GROUND/COVER)`, plus region identity/index — deterministic; same position → same cover given same inputs.
- Required inputs (region history, `succession.vegetationCondition()`) are persisted (`RegionHistory` is saved) but **the required values for the six coordinates cannot be reconstructed from the surviving evidence** (no runtime telemetry, no snapshot values).

## 6. Dead-bush evidence

- Writers: `RegionEcologyManager` L2158 (burn), L2192/L2308/L2332, plus `SettlementStructureActuator.markAbandonment()` L263.
- Counters: `visualDeadBushPlaced` static, reset L382, exposed via console snapshot — NOT persisted.
- Logs: 0 matches.
- World scan: 0 dead bushes in Area A (8,30) and Area B (20,29), current + backup.
- Could placement+removal have occurred between saves? Possible (counters gone, worlds only as of save time) — **UNVERIFIED**.

## 7. Mechanism × runtime matrix

| Mechanism | Source cap | Scheduled | Runtime invoked | Placement decided | Successful placement | Attribution |
|---|---|---|---|---|---|---|
| EcologicalVegetationActuator | Yes (L335) | Yes (eval ticks) | No telemetry of success in Area B (3517 threshold-not-met) | THRESHOLD_NOT_MET only | NO (WORLD_STATE not connected) | Excluded/unsupported |
| RegionEcologyManager.placeCover | Yes (L2051) | Yes (region passes) | No log evidence, no counter persistence | Plan-driven | Possible; can't be linked to the 6 blocks | UNVERIFIED |
| SettlementStructureActuator | Yes (L263) | n/a | No logs for abandonment | Abandonment condition | Possible | UNVERIFIED |

## 8. Final conclusions

**Moss carpets:** 6 new blocks confirmed (§4). `EcologicalVegetationActuator` is effectively excluded (telemetry shows only threshold-not-met). `RegionEcologyManager` remains the plausible writer (source-verified possible, runtime-unattributed). Placement ticks not recoverable.

**Dead bushes:** 0 confirmed, 0 in scans. Plausible writers exist (RegionEcologyManager, SettlementStructureActuator); absence in areas could be due to placement+removal before save or that they never executed.

**Mining→ecology:** Source shows mining raises substrate memory/depth → plans; `RegionHistory` is persisted → recovery could be mining-driven. **No runtime evidence** that it operated during the experiment.
