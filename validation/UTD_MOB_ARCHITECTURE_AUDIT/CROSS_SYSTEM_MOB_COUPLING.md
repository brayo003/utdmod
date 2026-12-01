# Cross-System Mob Coupling (Beyond Ecology and Roads)

**Audit:** Section F — investigate all relevant UTD systems and determine, for each, whether it has an actual mob-facing API, an indirect interpretation pathway, or no usable connection.
**Type:** read-only, source-grounded.
**Evidence tags:** `VERIFIED IN SOURCE`, `REGISTERED`, `RUNTIME VALIDATED`, `UNTESTED`, `INACTIVE`, `PROPOSED`.

**Scope note.** Section F explicitly requires going beyond ecological succession and road formation. This document inventories **every** UTD system that could reach a mob, classifies the coupling as **DIRECT** (a mob reads or is written by it on the mob-facing path), **INDIRECT** (it changes the world/habitat a mob reacts to, with no mob-specific code), or **NONE / HYPOTHETICAL** (no usable connection today). "Hypothetical" coupling is flagged as `PROPOSED` and never presented as present behaviour.

---

## 1. System-by-system coupling map

| UTD system | Source anchor | Mob-facing API? | Coupling to mobs | Tag |
|---|---|---|---|---|
| **Substrate interpretation** | `interpretation/SubstrateInterpretationEngine`, `SubstrateSemantics`, `ChunkInterpretation` | Yes — `InterpretationService.get(world,pos)`, `ChunkInterpretation.semantics` | **DIRECT** | VERIFIED IN SOURCE |
| **Spatial gradients / neighbourhood** | `tension/SpatialStencil`, `SubstrateTransport`, `RegionalBaseline`, stencil fields in `ChunkInterpretation` | Indirect access via `ChunkInterpretation.stencil` | **INDIRECT** (only `SpatialBehaviorHelper` reads neighbour interpretations; consumed by the mob actuator) | VERIFIED IN SOURCE |
| **Regional interpretation** | `core/RegionManager.getRegionForChunk`, `core/Region`, `RegionState`, `api/UTDEnvironmentApi` region fields | Yes — `RegionManager.getRegionForChunk`, `UTDEnvironmentApi.snapshot(...).regionState()` | **INDIRECT** — no mob consumes region data today; the crop-adapter example shows the intended external-consumer pattern | VERIFIED IN SOURCE / `PROPOSED` for mobs |
| **Field actuator framework** | `field/FieldActuator`, `field/FieldActuatorRegistry` | Yes — the framework *is* the mob write path | **DIRECT** (host of `MobBehaviorActuator`, `VillageActuator`) | REGISTERED |
| **Storm / weather** | `interpretation/RegionalWeatherCoordinator.applyWorldWeather` (world-level, **not** an actuator) | No mob API; sets `world.raining`/`thundering` from aggregated interpretation | **INDIRECT** (vanilla mobs react to weather: endermen, spawning, etc.) | REGISTERED |
| **Resource / regeneration** | `field/ResourceRegenerationActuator` (ore/crop/surface) | No mob API | **INDIRECT** (changes habitat/resources) | REGISTERED |
| **Settlement / construction** | `field/SettlementStructureActuator` (torch/hay/campfire/dead bush) | No mob API | **INDIRECT** (changes habitat; dark/light, structures) | REGISTERED |
| **Road / transport** | `field/GrassWearActuator` + `tension/SpatialTrafficLedger` + `field/RoadWearModel`; `interpretation/SpatialBehaviorHelper` corridor helpers | Yes — corridor helpers are consumed by `MobBehaviorActuator` | **DIRECT** (corridor-following movement) + **INDIRECT** (worn terrain) | REGISTERED |
| **Ecological succession** | `ecology/RegionEcologyManager`, `SuccessionModel`, `SuccessionState`, `LocalEcologyState`, `SpatialEcology`, `DisturbanceInterpreter`, `EcologyPolicy`, `VisualPattern` | No mob API | **INDIRECT** (terrain/vegetation succession is the habitat) | REGISTERED |
| **Spawn systems** | `ecology/TensionSpawnEcology` (+ `mixin/SpawnHelperMixin`) | Yes — spawn-rate, cull, load-time speed coupling | **DIRECT** | REGISTERED |
| **Modal / aspect-specific interpretation** | `interpretation/ModalInterpretationEngine`, `ModalSemantics`, `tension/ModalState` | Yes — `ChunkInterpretation.modalSemantics` read by the hostile boost path | **DIRECT but INACTIVE** (`UTDConfig.modalEnabled = false`) | VERIFIED IN SOURCE / INACTIVE |
| **Contamination** | `ChunkTensionData` contamination peak/level; `tickContaminationMemory` | No mob API | **NONE** | VERIFIED IN SOURCE |
| **Ritual / permutation** | `ritual/RitualHandler`, `block/RitualBlock`, `item/RitualStabilizerItem` | No mob API | **NONE** | VERIFIED IN SOURCE |
| **Biome tension / HUD signals** | `signals/BiomeTensionEffects`, `signals/TensionHUD`, `network/*Packet` | No mob API | **NONE** (player-facing presentation) | VERIFIED IN SOURCE |
| **Global tension** | `tension/ChunkTensionManager` / `core/TensionManager.getTension()` | Read by the **dead** `com.utdmod.ai` goals | **NONE today** (only dead code) | INACTIVE |
| **Player-state tension** | `player/PlayerStateTension`, `signals/PlayerStateIntegrator` | No mob API | **NONE** | VERIFIED IN SOURCE |

---

## 2. Direct coupling — detail

### 2.1 Substrate interpretation (the primary direct channel)
- **Path:** `SubstrateSemantics` → `ChunkInterpretation` → `InterpretationService.LATEST` → `MobBehaviorActuator` / `VillageActuator`.
- **What mobs actually receive:** the 20 semantic channels + `IntentType` (deliverables 01 §4.4, 02 §3.3).
- **Assessment:** genuine, source-verifiable, read-only. This is the only rich per-chunk mob-facing semantic surface.

### 2.2 Road / transport corridor helpers
- `SpatialBehaviorHelper.resolveCorridorDirection` / `corridorTarget` / `fleeFromCorridor` read **neighbour** `InterpretationService.get(...)` results and produce motion targets, which `MobBehaviorActuator` applies via navigation. This is a **direct** mob behaviour coupling, not merely habitat.
- The persisted `SpatialTrafficLedger` (4×4 per chunk) is read by `GrassWearActuator` (world mutation) — indirect for mobs.

### 2.3 Spawn systems (direct, population-level)
- `TensionSpawnEcology` (registered) couples mob **population** to chunk `ChunkState`:
  - `STRAINED` → passive ×0.65, hostile ×1.40 (×1.55 at night).
  - `FRACTURED` → passive ×0.30, hostile ×2.20 (×2.45 at night).
  - `ENTITY_LOAD`: culls `PassiveEntity` (`discard()`); applies ×1.15 speed to FRACTURED `MONSTER` `ENDERMAN`/`WITCH`.
  - `END_WORLD_TICK` (every 220 t): extra `WITCH`/`ENDERMAN`/`ZOMBIE` packs (budget ≤6, p 0.18).
- **Assessment:** direct coupling that is population- and load-time, **not** per-tick AI. `SpawnHelperMixin` injects at HEAD/TAIL of `spawnEntitiesInChunk` for context only (no vanilla rate rewrite) — `VERIFIED IN SOURCE`.

### 2.4 Modal interpretation (direct, but dormant)
- `ChunkInterpretation.modalSemantics` drives the hostile combative boost + target injection in `MobBehaviorActuator`. With `UTDConfig.modalEnabled = false`, `modalSemantics` is `null`, so this path is `INACTIVE`.

---

## 3. Indirect coupling — detail (habitat channels)

These systems change the world a mob reacts to via *vanilla* mob logic; UTD contains **no** mob-specific code for them:

| System | World change | How a mob would notice | Tag |
|---|---|---|---|
| Weather | `raining` / `thundering` set by `RegionalWeatherCoordinator` using hysteresis (THUNDER 0.62/0.55; RAIN 0.38/0.30; stability 0.72/0.80; `MIN_WEATHER_EVIDENCE=0.05`) | Vanilla weather reactions are unmodified by UTD | REGISTERED |
| Resource regeneration | Ore deposits, crop growth, surface recovery (`ORE_DEPOSIT_THRESHOLD=0.05`, cooldown 600 t) | Via vanilla block/resource interaction only | REGISTERED |
| Settlement structure | Torch / hay / campfire / dead bush (frontier cooldown 6000 t) | Via vanilla block/light interaction only | REGISTERED |
| Ecological succession | Succession/vegetation/visual patterns (`RegionEcologyManager`, `SuccessionModel`) | Via vanilla block/terrain interaction only | REGISTERED |
| Road wear | Worn grass/path blocks (`GrassWearActuator`, `RoadWearModel`) | Via vanilla movement/pathfinding over surface | REGISTERED |

**Critical distinction (per Section F):** weather, regeneration, settlement and succession have **no mob-facing API**. Their effect on mobs is *hypothetical* (a mob *may* react to rain or to changed terrain through vanilla logic), and is therefore tagged `PROPOSED`/`INDIRECT`, **never** "direct coupling". The audit does **not** claim these systems currently condition mob behaviour.

---

## 4. Systems with no usable connection

- **Contamination**, **ritual/permutation**, **biome-tension signals / HUD**, **player-state tension**, **presentation packets** — no reader or writer on any mob path. `NONE`.
- **Global tension** (`TensionManager.getTension()`) — only referenced by the three `com.utdmod.ai` goals, which are **never attached** (`INACTIVE`). There is currently **no live** path from global tension to a mob.

---

## 5. The one precedent for a legitimate external adapter

`api/example/CompanionCropGrowthAdapter` (`VERIFIED IN SOURCE`) is the **only** in-repo example of an external system consuming UTD through the public API. It demonstrates the intended contract a future **mob adapter** should copy:

1. Read **only** `UTDEnvironmentApi.snapshot(...)` (public, versioned, no core imports).
2. Return a **bounded** multiplier.
3. Fail safe to `NEUTRAL` when `availability != AVAILABLE` or there is no region.
4. Be a pure function of the snapshot (no per-tick world state).

It is explicitly "example only — not registered". Its existence establishes the *pattern*, not a mob implementation. A mob equivalent is `PROPOSED`.

---

## 6. Findings (Section F)

1. **One rich direct channel exists** (interpretation bundle → mob actuators); **one population-level direct channel** exists (spawn ecology); **one dormant direct channel** exists (modal).
2. **No UTD system exposes a region-scoped mob API.** `RegionManager.getRegionForChunk` and `UTDEnvironmentApi` region fields exist but **no mob reads them** — the coupling is `PROPOSED`.
3. **Weather, resource, settlement and succession coupling to mobs is indirect/hypothetical.** They alter habitat; UTD writes no mob behaviour for them. Reporting otherwise would conflate world state with mob conditioning.
4. **Direct coupling today is limited to three write paths**: navigation/targeting/attributes (`MobBehaviorActuator`), villager breeding/navigation (`VillageActuator`), and spawn/cull/speed (`TensionSpawnEcology`).
5. **Global-tension coupling is dead code.** The only consumers are unattached goals.
