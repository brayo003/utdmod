# VEGETATION PLACEMENT ORIGIN AUDIT — Moss Carpet & Dead Bush

Read-only forensic investigation of `UTD_CONTROLLED_MINING_001`. Reports read, nothing modified.

Verdict vocabulary: `SOURCE_VERIFIED`, `RUNTIME_VERIFIED`, `WORLD_STATE_VERIFIED`, `TELEMETRY_VERIFIED`, `SUPPORTED_INFERENCE`, `USER_OBSERVATION`, `NOT_OBSERVED`, `UNVERIFIED`.

---

## 1. Evidence inventory (verified paths)

| Item | Path |
|---|---|
| Experiment world | `~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001/` |
| Pre-Area-B backup | `/home/lenovo/utd_backups/UTD_CONTROLLED_MINING_001_pre_areaB_20261125-162448/` |
| Area A telemetry | `~/.minecraft/instances/utd/logs/utd_experiments/2026-11-25T04-19-06/experiment.jsonl` |
| Area B telemetry | `/home/lenovo/Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl` |
| Client log | `/home/lenovo/Git/new_world/logs/latest.log` (~589,160 B) |
| Source tree | `Git/new_world/src/main/java/` |
| Loaded mod JAR | `~/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar`, SHA-256 `a26f7966f706f722f1de6e2f38e8c58c16f85d9e403387e9a81e49e1a91146ac` |

Environment: World seed `1461221231938574629`, Minecraft 1.20.4, Fabric 0.18.1, Java 25.0.1, Git HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`.

---

## 2. Six moss-carpet coordinates (verified)

Chunk (20,29), Area B. Final save vs. backup (read-only NBT scans):

| Position | Backup | Final save | Changed? |
|---|---|---|---|
| (320,123,467) | `air` | `minecraft:moss_carpet` | YES |
| (325,124,470) | `air` | `minecraft:moss_carpet` | YES |
| (327,125,468) | `air` | `minecraft:moss_carpet` | YES |
| (328,126,464) | `air` | `minecraft:moss_carpet` | YES |
| (331,126,467) | `air` | `minecraft:moss_carpet` | YES |
| (335,121,474) | `minecraft:grass_block` | `minecraft:moss_carpet` | YES |

WORLD_STATE_VERIFIED: 6 new moss-carpet blocks, 5 in air and 1 replacing grass_block.

---

## 3. Full moss-carpet placement source inventory

### A. `com/utdmod/field/EcologicalVegetationActuator.java` (ID `ecological_vegetation`)
- L335: `world.setBlockState(target, cover.getDefaultState())` — placement write.
- L342–345: `ExperimentLogger.logActuatorDecision(..., "VEGETATION_ESTABLISHMENT", "setBlockState(...)", cover.getTranslationKey(), target, SUCCESS)` — telemetry on success.
- L445–456: eligibility (chunk-loaded, target air, `isDecorativeCover`).
- L458–466: `canPlaceAt` check (last read before the single write).
- Selects covers via `VegetationEstablishment` decision objects; L469 maps `MOSS_CARPET -> Blocks.MOSS_CARPET`.
- Scheduled by evaluation ticks (`shouldEvaluate`, cadence keys).

### B. `com/utdmod/field/VegetationEstablishment.java`
- L47: `Cover` enum (includes `MOSS_CARPET`).
- L189: `new Decision(Cover.MOSS_CARPET, score, …)` — cover selection with score.
- Decision-only: does not write blocks; writers are the two actuators above.

### C. `com/utdmod/ecology/RegionEcologyManager.java`
- L2051–2058: `placeCover` → `world.setBlockState(above, block.getDefaultState())` — **write path with no ExperimentLogger calls** (`grep -c ExperimentLogger` = 0 in this file).
- Callers: L2239 (`applyRestore`), L2262 (`applyGrowing`/recovery), L2363 (`applyAncient`), L2406 (recovery patch).
- Trigger conditions: `VisualPattern`-derived `RecoveryPlan`/`healthyCover`/`ancientCover`/`recoveryCover`; `colonisationGate`; surface states air / dirt / coarse dirt / grass_block.
- Runtime schedule: TensionServerTick-based (`TensionServerTick.getTickCounter()`), region discovery/lastSeen ticks.
- `visualRegrown` counter (L243) incremented by `placeCover`.

### D. `com/utdmod/ecology/VisualPattern.java`
- L309 enum; L418/423 (`roll < 0.86/0.84 ? Cover.MOSS_CARPET` in `recoveryCover`); L443/453 (`roll < 0.94` in `healthyCover`).
- Deterministic seeded hash selection; probabilities as listed.

### E. Other discovered writers (search for `Blocks.MOSS_CARPET`)
- `SettlementStructureActuator` — does it write moss carpet? No, only dead bush (see §6).
- All moss-carpet `setBlockState` calls live in `EcologicalVegetationActuator` and `RegionEcologyManager`.

---

## 4. Dead-bush placement inventory

| File | Lines | Mechanism | Writes? | Telemetry? |
|---|---|---|---|---|
| `com/utdmod/ecology/RegionEcologyManager.java` | 2158, 2192, 2308, 2332 | `visualDeadBushPlaced++` then `setBlockState(surface, Blocks.DEAD_BUSH)` in degradation/recovery plans (`plan.deadBush()`) | YES | Counter `visualDeadBushPlaced` (L237/554, reset L382); no ExperimentLogger |
| `com/utdmod/field/SettlementStructureActuator.java` | 263 | `markAbandonment` — replaces CAMPFIRE/HAY_BLOCK at surface with DEAD_BUSH | YES | Not verified in this audit |

Dead-bush clearing (non-writes) at L2236, L2399.

Dead-bush paths require: non-CULTIVATE treatment, air target (except BURN path), plan.deadBush() flag from region degradation/recovery semantics.

---

## 5. World-state scan: dead bushes in Area A and Area B

Scanned both the current world save and the pre-Area-B backup for `minecraft:dead_bush`:

- Area A chunk (8,30): 0 dead bushes in telemetry (`grep -c dead_bush` = 0) and 0 blocks found (scanned).
- Area B chunk (20,29): 0 dead bushes in telemetry and 0 blocks found in save and backup.

NOT_OBSERVED — but absence in a local scan is not a world-wide conclusion (unscanned chunks: e.g. the region (1,3) around Area A was mined, many other chunks exist).

---

## 6. Runtime execution reconstruction (what can be proven)

| Mechanism | Evidence of runtime execution | Result |
|---|---|---|
| `EcologicalVegetationActuator` | 3,517 THRESHOLD_NOT_MET + 21 NO_TARGET (chunk 20,29, Area B) in `experiment.jsonl` | Invoked; **no successful placement** |
| `RegionEcologyManager.placeCover` | No runtime telemetry for any of its writes | Cannot prove execution from logs |
| `SettlementStructureActuator` | No telemetry found | Cannot prove execution |

Nothing proves a specific moss-carpet write executed at the six coordinates from telemetry.

---

## 7. Telemetry blind-spot verification

- EcologicalVegetationActuator logs only on `world.getBlockState(target).isAir()` success (L335–345); skips (`skippedUnsafe`/`skippedOccupied`/`skippedUnsupported`) not logged as placement records.
- RegionEcologyManager: 0 ExperimentLogger calls → its writes are invisible to experiment telemetry.
- Dead-bush counter exists but is not in experiment telemetry.
- Other generic logs: `DiagnosticLogs.causalInfo` (L346) — console-level, not ExperimentLogger.

---

## 8. Mining/ecological causality assessment

Existing evidence supports only: mining perturbations and substrate variables exist (Area A/B telemetry), and crystallisation occurs (Area B).
Source shows: `RegionEcologyManager` paths are region/succession-driven (RegionHistory, colonisationGate, plan scores) — not mining-driven, although mining increases substrate memory/depth which affects plans.

---

## 9. Final conclusions

**Moss carpet:** 6 new blocks WORLD_STATE_VERIFIED. Possible writers: `EcologicalVegetationActuator` (logged) and `RegionEcologyManager.placeCover` (unlogged). The six positions could match recovery/regrowth placements; exact mechanism UNVERIFIED.

**Dead bush:** Plausible paths exist (RegionEcologyManager L2158/2192/2308/2332, SettlementStructureActuator L263). In scanned areas A (8,30) and B (20,29): 0 dead bushes in telemetry and in saves → NOT_OBSERVED. An absence explanation cannot be proven (local scan only).

**Overall:** Attributing the six moss carpets to any specific mechanism is UNVERIFIED from existing records. Source shows the paths; runtime telemetry covers only the actuator, and the actuator recorded no successful placements in Area B.
