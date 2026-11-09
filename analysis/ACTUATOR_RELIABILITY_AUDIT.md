# UTD Mod — Actuator Reliability Audit

**Repository:** `brayo003/utdmod`  
**Date:** 2026-10-23  
**Scope:** All 7 registered field actuators, execution path, telemetry, visual effects  
**Phase:** Read-only audit — no production code modified  
**Auditor:** Kiro CLI agent, systematic code trace and test execution

---

## 1. Executive Summary

The UTD mod's actuator subsystem runs every 5 server ticks via `TensionServerTick.tickSubstrate()` → `FieldActuatorRegistry.actuateAll()`, iterating all loaded substrate chunks and invoking each actuator with a pre-computed `ChunkInterpretation`. The architecture is clean: actuators consume only interpreted substrate state and never duplicate field mathematics.

**Key findings:**

- **1 confirmed defect (high):** `SettlementStructureActuator.placeFrontierMarker()` can place repeated torches at the same or adjacent positions every 5 ticks with no cooldown or per-chunk limit, producing visible torch clusters/stacks that players would attribute to the substrate "spamming torches."
- **1 confirmed defect (medium):** `VillageActuator` calls `VillagerEntity.restock()` unconditionally and reports `SUCCESS` regardless of whether the restock actually changed any trade offer. Telemetry counts this as a success, inflating apparent actuator effectiveness.
- **1 design risk (medium):** `ResourceRegenerationActuator` can rapidly grow crops (up to 5 age-steps per 5-tick call), making player farms appear to grow at supernatural speed. The outcome reporting itself is correct (tri-state `RegenResult`), but the growth rate is uncalibrated.
- **1 design risk (low):** `GrassWearActuator` permanently converts grass to dirt paths and dirt to coarse dirt with no reversal or decay mechanism. Over time, active corridors become permanently scarred even after substrate tension subsides.
- **The yellow/space-like visual effect** is traced to two primary sources: the **STRAINED** region profile tint `0xD8A860` (golden yellow) applied as a full-screen fog overlay, and the **ANCIENT** region profile tint `0x8E82E6` (purple/violet) with a pulsing `0x7048E8` overlay. `END_ROD` particles spawned by `ClientRegionalAtmosphere` at high regional tension contribute a star-like appearance.
- **Telemetry** can distinguish actuator invocation from reported outcome, but **cannot** distinguish a reported `SUCCESS` from an actual world change, nor verify that a change persisted or was later reversed. Additionally, `NO_CHANGE` is counted as a "success" in aggregate counters.
- **Test coverage** is limited to null-guard paths and pure aggregation logic. No test exercises any actuator with a live `ServerWorld`. All effect, repeat-safety, and outcome-accuracy paths are untested.

---

## 2. Actuator Summary Table

| # | Actuator | ID | Trigger | Effect | Repeat Safety | Outcome Accuracy | Field Dependency | Severity |
|---|----------|----|---------|--------|---------------|------------------|------------------|----------|
| 1 | `MobBehaviorActuator` | `mob_behavior` | semantics ≠ null, chunk loaded | Mob speed/follow modifiers, navigation targets, breeding age | Moderate — modifiers guarded against re-add; navigation overwritten each tick | Good — SUCCESS if mob processed, NO_TARGET if none | Correct — uses semantics + intent | Low |
| 2 | `VillageActuator` | `village` | semantics ≠ null, chunk loaded | Breeding age, navigation, `restock()` | **Poor** — `restock()` called every 5 ticks unconditionally | **Defect** — `restock()` sets `changed=true` unconditionally | Correct — uses semantics + intent | Medium |
| 3 | `WeatherActuator` | `weather` | Always skipped in loop | None (stub) | N/A | Correct — always `NO_CHANGE` | N/A — weather handled by `RegionalWeatherCoordinator` | Informational |
| 4 | `ResourceRegenerationActuator` | `resource_regeneration` | semantics ≠ null, substrate ≠ null, mining/recovery thresholds | Ore placement, crop growth, surface recovery | Moderate — ore target consumed; crop growth rapid (5 steps/call) | Correct — tri-state `RegenResult` properly aggregated | Correct — uses substrate + semantics | Low (design risk: growth rate) |
| 5 | `ParticleVisualActuator` | `particle_visual` | semantics ≠ null, chunk loaded | Spawns ambient particles | Good — particles are transient | Correct — SUCCESS if spawned, THRESHOLD_NOT_MET if not | Correct — uses semantics | Low |
| 6 | `GrassWearActuator` | `grass_wear` | Road/corridor thresholds met | Grass→dirt_path, dirt→coarse_dirt | **Poor** — permanent, no reversal | Correct — SUCCESS if worn, NO_CHANGE if not | Correct — uses semantics + intent | Low (design risk: permanence) |
| 7 | `SettlementStructureActuator` | `settlement_structure` | Settlement/expansion/collapse thresholds | Campfire/hay/torch/dead_bush placement | **Poor** — no cooldown, torch stacking | Mostly correct — tri-state aggregation; torch placement has no dedup | Correct — uses semantics + intent | High (torch repetition) |

---

## 3. Execution Path Trace

### 3.1 Tick Pipeline

```
TensionServerTick.onEndServerTick(MinecraftServer)         [every tick]
  ├── tickCounter++
  ├── trackPlayerMovement(players + research players)      [perturbation injection]
  ├── tickSubstrate(server)                                [every 5 ticks]
  │     └── for each ServerWorld:
  │           ├── collect loadedSubstrateChunks
  │           ├── ChunkTensionData.integrateAllSubstrateStates()  [PDE integration]
  │           ├── InterpretationService.interpretWorld()         [semantics + intents]
  │           ├── RegionalWeatherCoordinator.applyWorldWeather() [global weather]
  │           ├── WorldPresentationState.update()                [presentation sync]
  │           └── for each loaded chunk:
  │                 ├── FieldActuatorRegistry.actuateAll(world, interpretation)
  │                 ├── updateChunkStateFromMetric()
  │                 └── tickContaminationMemory()
  ├── RegionManager.refresh()                              [every 20 ticks]
  ├── TensionManager.recompute()                            [every tick]
  ├── StormManager.tick()                                  [every tick]
  └── Research/experiment infrastructure
```

**File:** `src/main/java/com/utdmod/core/TensionServerTick.java`, lines 83–173 (tickSubstrate at lines 153–180).

### 3.2 Registry Loop

`FieldActuatorRegistry.actuateAll()` (lines 20–39):

1. Null-guards: `world`, `interpretation`, `chunkPos`, `semantics`, `substrate` must all be non-null.
2. Chunk-loaded check via `SpatialBehaviorHelper.isChunkLoaded`.
3. Iterates all registered actuators in `HashMap` order (non-deterministic iteration order).
4. **Skips** the actuator with ID `"weather"` — weather is applied once per world by `RegionalWeatherCoordinator.applyWorldWeather()` at line 164, before the per-chunk actuator loop.
5. Each actuator is wrapped in try/catch; exceptions produce `ActuatorOutcome.FAILED`.
6. Every invocation is logged via `ExperimentLogger.logActuatorInvocation()` with timing.

**File:** `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`, lines 20–39.

### 3.3 Weather Coordination Arrangement

The `WeatherActuator` is registered (line 68 of `FieldActuatorRegistry.initialize()`) but skipped in the per-chunk loop (line 28: `if ("weather".equals(actuator.getId())) continue;`). Weather is instead applied once per world tick through `RegionalWeatherCoordinator.applyWorldWeather()` at line 164 of `TensionServerTick.tickSubstrate()`, which aggregates all chunk interpretations into a single world-level weather decision. This is correct — per-chunk weather would cause fighting between adjacent chunks.

The `WeatherActuator` stub returns `NO_CHANGE` and exists only for telemetry compatibility (its class javadoc confirms this).

---

## 4. Per-Actuator Audit

### 4.1 MobBehaviorActuator

**File:** `src/main/java/com/utdmod/field/MobBehaviorActuator.java` (128 lines)

**Trigger correctness:**
- Guards: `world == null || interpretation == null || interpretation.semantics == null` → `THRESHOLD_NOT_MET` (line 30).
- Chunk-loaded check (line 34).
- No threshold gate on the overall actuator — it always processes mobs if any are present. Individual behavior branches have their own thresholds (e.g., `ecologicalStress > 0.65`, `migrationPressure > 0.55`).

**Effect correctness:**
- Scans `MobEntity` in chunk area (line 42–50). Skips `VillagerEntity` (handled by `VillageActuator`).
- Passive mobs: flee from corridor under stress, migrate under pressure, explore, breed under prosperity, wander.
- Hostile mobs: speed/follow modifiers applied, combat movement, flee under stability.
- `applyStressModifiers` checks `getModifier(UTD_SPEED) == null` before adding — prevents duplicate modifiers (lines 106–114).

**Repeat safety:**
- Attribute modifiers are guarded against re-add. Navigation targets are overwritten each call (idempotent). `setBreedingAge(0)` is idempotent.
- **Low risk:** No repeat safety issue identified.

**Outcome accuracy:**
- Returns `SUCCESS` if any mob was iterated (`acted = true`), `NO_TARGET` if no mobs found.
- `acted` is set true when a mob is an `AnimalEntity` or `HostileEntity` — even if the specific behavior branch does nothing (e.g., no threshold met). This is slightly optimistic: the actuator "processed" a mob but may not have changed its behavior. However, this is a reasonable definition of "success" for a behavior actuator.

**Field dependency:**
- Uses `SubstrateSemantics` (ecologicalStress, migrationPressure, prosperityPotential, etc.) and `IntentType`. Does not bypass substrate. Correct.

**Lifecycle:**
- Only loaded chunks. Modifiers are temporary (vanilla Minecraft cleans up on entity despawn). No persistence issue.

**Performance:**
- `world.getEntitiesByClass(MobEntity.class, chunkArea, ...)` per chunk per 5 ticks. Moderate cost, acceptable for loaded chunks only.

**Player-visible failure modes:**
- Mobs may move erratically or speed up. Passive mobs fleeing could appear as if "the world is pushing animals away." This is intended behavior, not a failure.

---

### 4.2 VillageActuator

**File:** `src/main/java/com/utdmod/field/VillageActuator.java` (123 lines)

**Trigger correctness:**
- Same null/loaded guards as other actuators (lines 20–26).
- Scans for `VillagerEntity` in chunk area (lines 30–32). Returns `NO_TARGET` if none found.

**Effect correctness:**
- Multiple behavior branches: collapse, recovery, settlement growth, trade, migration, stress, prosperity.
- **`restock()` is called unconditionally** when `settlementTendency > 0.55` or `tradeTendency > 0.5` (lines 76, 88). The method is `void` — no return value confirms whether trade offers actually changed.
- The code comments (lines 73–75, 86–88) explicitly acknowledge this uncertainty: "restock() is void and its exact effect cannot be verified without a live server."

**Repeat safety:**
- `restock()` is called every 5 ticks when conditions hold. In vanilla Minecraft 1.20.4, `restock()` refreshes trade offers and resets the restock cooldown. Calling it every 5 ticks effectively eliminates the cooldown, making villager trades always available.
- `setBreedingAge()` changes are idempotent (setting to 0 when already 0).
- Navigation calls are overwritten each tick.

**Outcome accuracy:**
- `actuateVillager` returns `true` (and sets `changed = true`) whenever `restock()` is called, regardless of whether restock actually changed anything (lines 77, 89).
- The actuator then returns `SUCCESS` if any villager had `changed = true`.
- **This is a confirmed defect:** `SUCCESS` is reported even when `restock()` may have had no effect (e.g., villager has no offers, or offers were already restocked).

**Field dependency:**
- Uses `SubstrateSemantics` and `IntentType`. Correct.

**Lifecycle:**
- Only loaded chunks. Restock effects persist in villager NBT. No issue.

**Performance:**
- Entity scan per chunk per 5 ticks. Acceptable.

**Player-visible failure modes:**
- Villager trades always available (no cooldown). Players may notice trades never lock out, which could be attributed to "the substrate is making villagers too generous."

---

### 4.3 WeatherActuator

**File:** `src/main/java/com/utdmod/field/WeatherActuator.java` (22 lines)

**Trigger correctness:**
- Always skipped in registry loop. Always returns `NO_CHANGE`.

**Effect correctness:**
- No per-chunk effect. Weather is handled by `RegionalWeatherCoordinator`.

**Repeat safety:**
- N/A.

**Outcome accuracy:**
- `NO_CHANGE` is correct — the actuator does nothing.

**Field dependency:**
- N/A.

**Player-visible failure modes:**
- None directly. Weather changes come from `RegionalWeatherCoordinator`, which aggregates stress/transport/activation across all loaded chunks and sets world-level rain/thundering. This can cause sudden weather transitions that players might attribute to substrate instability, but this is intended behavior.

---

### 4.4 ResourceRegenerationActuator

**File:** `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java` (205 lines)

**Trigger correctness:**
- Null/loaded guards (lines 30–36).
- Mining branch: fires on `CONTINUE_MINING` intent or `miningPotential > 0.45` (line 44).
- Recovery branch: fires on `RECOVER` intent or `successionPotential > 0.42` (line 55).
- `miningPotential = depth * 0.35 + memory * 0.40 + activation * 0.25`
- `successionPotential = recoveryState * 0.45 + capacity * 0.35 + prosperityPotential * 0.20`

**Effect correctness:**
- **Ore regeneration** (`regenerateOres`, lines 66–90): Targets a single block at a transport-bias-influenced position at Y level -32 to -1. If the block is stone or deepslate, replaces with ore (iron → lapis → gold → emerald → diamond based on potential). Verifies the change by comparing `oldState` and `newState` after `setBlockState`.
- **Crop growth** (`regenerateCrops`, lines 97–126): Scans a 4×4 sub-area of the chunk, finds wheat/carrots/potatoes, advances their age property by up to `growthSteps` (min 1, max 5) per call. Verifies each step's change.
- **Surface recovery** (`regenerateSurfaceRecovery`, lines 128–142): Checks one block at (chunkX+4, chunkZ+4), Y 60–100. If coarse dirt, converts to grass block. Requires `recoveryState > 0.5`.

**Repeat safety:**
- Ore: After replacing stone/deepslate with ore, the target is no longer stone/deepslate, so next call returns `NO_TARGET`. The position can shift if corridor direction changes, potentially placing ore at a new location.
- Crops: Crops at max age (7) won't grow further. But each call can advance by up to 5 steps, meaning a freshly planted crop (age 0) reaches age 5 in one call, and age 7 in the next. **This is very rapid growth** — a player's farm could fully mature in 2 actuator calls (10 ticks ≈ 0.5 seconds).
- Surface recovery: One-shot conversion; after coarse dirt → grass, returns `NO_TARGET`.

**Outcome accuracy:**
- The tri-state `RegenResult` (CHANGED, NO_CHANGE, NO_TARGET) is properly aggregated:
  - `SUCCESS` if any sub-operation returned `CHANGED`.
  - `NO_CHANGE` if any sub-operation found a target but didn't change it.
  - `NO_TARGET` if no targets found.
- **This is correct.** The previously identified concern about false `SUCCESS` reporting appears to have been addressed by the tri-state pattern.

**Field dependency:**
- Uses `SubstrateState` (depth, memory, activation, capacity) and `SubstrateSemantics` (recoveryState, prosperityPotential, transportBiasX/Z). Also calls `SpatialBehaviorHelper.resolveCorridorDirection()` for ore placement. Correct.

**Lifecycle:**
- Only loaded chunks. Block changes persist (saved with chunk). No reversal mechanism — ore placed by the actuator stays permanently.

**Performance:**
- Ore: single block check. Crop: 4×4 × height scan (up to ~250 blocks). Surface: single column scan Y 60–100. Moderate, acceptable per chunk per 5 ticks.

**Player-visible failure modes:**
- Rapid crop growth on player farms when substrate recovery conditions hold. Players could see crops growing instantly and attribute it to a bug rather than intended substrate-driven recovery.
- Ore appearing underground in loaded chunks could be confusing if players find unexpected ore deposits.

---

### 4.5 ParticleVisualActuator

**File:** `src/main/java/com/utdmod/field/ParticleVisualActuator.java` (79 lines)

**Trigger correctness:**
- Null/loaded guards (lines 16–22).
- Individual particle branches have their own thresholds: ecologicalStress > 0.55, prosperityPotential > 0.5, corridorStrength > 0.03, recoveryState > 0.55, collapseTendency > 0.6.

**Effect correctness:**
- Spawns vanilla particles (SMOKE, HAPPY_VILLAGER, CLOUD, COMPOSTER, ASH) at chunk center, sea level.
- Particles are transient; no world state change.

**Repeat safety:**
- Particles are transient. Spawning every 5 ticks is fine — particles despawn naturally.

**Outcome accuracy:**
- Returns `SUCCESS` if any particles spawned, `THRESHOLD_NOT_MET` if no thresholds met. Correct.

**Field dependency:**
- Uses `SubstrateSemantics`. Correct.

**Lifecycle:**
- Only loaded chunks. No persistence needed.

**Performance:**
- `spawnParticles` with count 1–3 per type. Cheap.

**Player-visible failure modes:**
- Ambient particles appearing near chunk centers. Could be mistaken for environmental effects, but they are subtle by design.

---

### 4.6 GrassWearActuator

**File:** `src/main/java/com/utdmod/field/GrassWearActuator.java` (46 lines)

**Trigger correctness:**
- Null/loaded guards (lines 12–17).
- Fires when `intent == CREATE_ROAD` OR `roadFormationTendency > 0.45` OR `corridorStrength > 0.02` (lines 19–22).

**Effect correctness:**
- Calls `SpatialBehaviorHelper.wearCorridorSegment()` which walks up to `maxSteps` (1–8) positions along the corridor direction, converting grass blocks to dirt paths and dirt to coarse dirt.

**Repeat safety:**
- `wearPathAt` converts grass→dirt_path and dirt→coarse_dirt. After conversion, the block is no longer grass/dirt, so subsequent calls skip it. **However, the conversion is permanent** — there is no mechanism to revert dirt paths back to grass or coarse dirt back to dirt when substrate tension subsides.
- The corridor direction can shift, causing new positions to be worn each call. Over time, a wide area can become permanently scarred.

**Outcome accuracy:**
- Returns `SUCCESS` if any blocks were worn, `NO_CHANGE` if none. Correct.

**Field dependency:**
- Uses `SubstrateSemantics` (roadFormationTendency, corridorStrength) and `IntentType`. Correct.

**Lifecycle:**
- Only loaded chunks. Changes persist. **No reversal or decay.** This is a design risk — substrate recovery does not reverse the physical terrain changes.

**Performance:**
- Up to 8 positions per call, each scanning Y 62–120. Moderate.

**Player-visible failure modes:**
- Grass turning to dirt paths and dirt turning to coarse dirt along corridors. Over time, heavily traveled areas become permanently worn. Players may see this as the world "dying" even after tension subsides, since the paths don't recover.

---

### 4.7 SettlementStructureActuator

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java` (185 lines)

**Trigger correctness:**
- Null/loaded guards (lines 30–35).
- Three independent branches:
  - Settlement: `CREATE_SETTLEMENT` intent or `settlementTendency > 0.58` (line 41)
  - Frontier: `EXPAND_TERRITORY` intent or `expansionTendency > 0.55` (line 44)
  - Collapse: `COLLAPSE` intent or `collapseTendency > 0.72` (line 47)

**Effect correctness:**
- **Settlement marker** (`placeSettlementMarker`, lines 70–104): Finds surface at (chunkX+6+densityOffset, chunkZ+6+prosperityOffset). If block below is grass/dirt: places hay_block (prosperity > 0.6) or campfire. Verifies change via state comparison.
- **Frontier marker** (`placeFrontierMarker`, lines 106–121): Finds surface at (chunkX+8+corridorBiasX, chunkZ+8+corridorBiasZ). **If the surface position is air, places a torch.** No check for existing torches, no cooldown, no per-chunk limit.
- **Abandonment** (`markAbandonment`, lines 123–137): If surface block is campfire or hay_block, replaces with dead_bush.

**Repeat safety:**
- **Settlement marker:** After placing campfire/hay at the surface, `findSurface` returns the air block above the placed block. The block below is now campfire/hay (not grass/dirt), so the eligibility check fails and no more markers are placed at that location. **Safe.**
- **Frontier marker (CONFIRMED DEFECT):** `findSurface` returns an air block. After placing a torch at that position, the next call:
  1. `findSurface` scans from `world.getTopY()` downward for the first air block with non-air below.
  2. The torch is now non-air, so the air block above the torch becomes the new "surface."
  3. `world.getBlockState(surface).isAir()` is true (line 116).
  4. Another torch is placed at the position above the previous torch.
  5. This repeats every 5 ticks, producing a vertical stack of torches.

  Additionally, if the corridor direction changes between calls (which it can, since `resolveCorridorDirection` depends on neighbor transport), the horizontal offset changes, placing torches at different (x,z) positions within the chunk. Over time, this produces a cluster of torches.

  **No cooldown, no per-chunk placement limit, no check for existing torches.**

- **Abandonment:** Replaces campfire/hay with dead_bush. After replacement, the block is no longer campfire/hay, so subsequent calls return `NO_TARGET`. Safe.

**Outcome accuracy:**
- The `aggregateOutcome` method correctly maps tri-state results to `ActuatorOutcome`:
  - Any `CHANGED` → `SUCCESS`
  - Any `NO_CHANGE` (no `CHANGED`) → `NO_CHANGE`
  - All `NO_TARGET` → `NO_TARGET`
  - All null (no branch fired) → `THRESHOLD_NOT_MET`
- This logic is tested by `SettlementStructureActuatorTest` (15 tests, all passing).
- The outcome reporting itself is correct. The defect is in the placement logic, not the outcome classification.

**Field dependency:**
- Uses `SubstrateSemantics` and `IntentType`. Also calls `InterpretationService.get()` and `SpatialBehaviorHelper.resolveCorridorDirection()` for frontier placement. Correct.

**Lifecycle:**
- Only loaded chunks. Block changes persist. No reversal for torches (they stay until removed by player or other mechanics). Campfire/hay can be replaced by dead_bush during collapse.

**Performance:**
- `findSurface` scans from `world.getTopY()` to Y 48 per placement. Three branches maximum. Acceptable.

**Player-visible failure modes:**
- **Torch clusters/stacks** appearing in expanding frontier chunks. Players would see torches appearing every few seconds in the same area, stacking vertically or clustering horizontally. This would be attributed to "the substrate is spamming torches" — a visible, confusing, and potentially performance-affecting artifact.

---

## 5. Confirmed Defects (Ranked by Severity)

### 5.1 DEFECT-1: SettlementStructureActuator — Frontier Torch Repetition (HIGH)

**Severity:** High  
**Classification:** Confirmed defect  
**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, lines 106–121 (`placeFrontierMarker`)

**Reproduction conditions:**
1. A loaded chunk has `expansionTendency > 0.55` or `IntentType.EXPAND_TERRITORY`.
2. `findSurface` returns an air block at the computed position.
3. A torch is placed.
4. Next 5-tick cycle: `findSurface` returns the air block above the torch.
5. Another torch is placed above the previous one.
6. If corridor direction shifts, torches also appear at new horizontal positions.

**Failure mechanism:**
- `placeFrontierMarker` checks `world.getBlockState(surface).isAir()` (line 116) but has no:
  - Per-chunk placement cooldown
  - Maximum torch count per chunk
  - Check for existing torches within the chunk
  - Minimum distance between placements
- `findSurface` (in `SpatialBehaviorHelper`, line 138–146) always returns the topmost air block with non-air below. After placing a torch, the air above it qualifies as a new surface.

**Player-visible symptom:** Vertical torch stacks and horizontal torch clusters appearing in frontier chunks every 5 ticks. Players would see torches rapidly appearing and attribute it to a substrate bug.

**Existing test coverage:** None. `SettlementStructureActuatorTest` tests only `aggregateOutcome()` (pure logic) and null guards. No test exercises `placeFrontierMarker` with a live world.

**Minimal proposed fix:**
- Add a per-chunk placement cooldown (e.g., `Map<ChunkPos, Long>` tracking last placement tick, with a minimum interval of 6000 ticks / 5 minutes).
- OR: Check if a torch already exists within a radius of the target position before placing.
- OR: Use a fixed per-chunk placement counter with a maximum (e.g., 1 torch per chunk per 6000 ticks).

**Regression test needed:**
- Unit test: verify that two consecutive calls to `placeFrontierMarker` on the same chunk within the cooldown period do not place a second torch.
- This requires either a test double for the world or a live server test.

**Live Minecraft validation required:** Yes — to confirm the visual appearance of torch clusters and verify the fix prevents them.

---

### 5.2 DEFECT-2: VillageActuator — Unconditional restock() Reporting SUCCESS (MEDIUM)

**Severity:** Medium  
**Classification:** Confirmed defect  
**File:** `src/main/java/com/utdmod/field/VillageActuator.java`, lines 76–77 and 88–89

**Reproduction conditions:**
1. A loaded chunk has villagers and `settlementTendency > 0.55` or `tradeTendency > 0.5`.
2. `villager.restock()` is called.
3. `changed = true` is set unconditionally.
4. Actuator returns `SUCCESS` even if `restock()` had no effect (e.g., no offers to restock, or already at max restocks).

**Failure mechanism:**
- `VillagerEntity.restock()` is `void` — no return value confirms whether state changed.
- The actuator assumes `restock()` always changes state, setting `changed = true` (lines 77, 89).
- Telemetry logs this as `SUCCESS` and increments `actuatorSuccessCounts`, inflating the apparent effectiveness of the village actuator.

**Player-visible symptom:** Villager trades are always available (no restock cooldown). Players may notice trades never lock out. This is a gameplay balance issue, not a crash or visual artifact.

**Existing test coverage:** `VillageActuatorTest` tests only null guards and actuator ID. No test covers `restock()` behavior. The test javadoc explicitly states: "Live server validation is required to confirm this behavior."

**Minimal proposed fix:**
- Check whether the villager's `restockCooldown` or trade offer state actually changed before setting `changed = true`. In Minecraft 1.20.4, this would require reflecting on villager internals or comparing offer state before/after.
- Alternatively, only call `restock()` at most once per Minecraft day (24000 ticks) per villager, tracked by a cooldown map.

**Regression test needed:**
- Test that `actuate()` returns `NO_CHANGE` (not `SUCCESS`) when `restock()` is called but no trade offer state changed. This requires a mock villager or live server.

**Live Minecraft validation required:** Yes — to verify `restock()` behavior and whether trades are actually affected.

---

## 6. Likely Defects and Design Risks

### 6.1 DESIGN-RISK-1: ResourceRegenerationActuator — Rapid Crop Growth (MEDIUM)

**Severity:** Medium  
**Classification:** Design risk  
**File:** `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`, lines 97–126 (`regenerateCrops`)

**Description:**
- `growthSteps = Math.min(5, Math.max(1, (int) Math.floor(potential * 10)))` (line 101). With `potential` near 1.0, this advances crop age by 5 steps per call.
- Crops are called every 5 ticks when `successionPotential > 0.42`. A freshly planted crop (age 0) could reach age 5 in one call and age 7 (mature) in the next — maturing in 10 ticks (0.5 seconds).
- This is far faster than vanilla Minecraft bone meal (which advances 2–3 stages per use).

**Player-visible symptom:** Crops in loaded chunks with high recovery/prosperity substrate state grow to maturity almost instantly. Players could see this as a bug or exploit.

**Existing test coverage:** None. `ResourceRegenerationActuatorTest` tests only null guards, enum values, and actuator ID.

**Minimal proposed fix:** Cap `growthSteps` to 1 per call, or add a per-chunk cooldown (e.g., grow crops at most once per 600 ticks / 30 seconds).

**Live Minecraft validation required:** Yes — to verify the actual growth rate players observe.

---

### 6.2 DESIGN-RISK-2: GrassWearActuator — Permanent Terrain Modification (LOW)

**Severity:** Low  
**Classification:** Design risk  
**File:** `src/main/java/com/utdmod/field/GrassWearActuator.java` (via `SpatialBehaviorHelper.wearCorridorSegment`, lines 107–136 of `SpatialBehaviorHelper.java`)

**Description:**
- Grass blocks are converted to dirt paths; dirt to coarse dirt. These changes are permanent.
- There is no reversal mechanism — when substrate tension subsides and the corridor intent fades, the worn paths remain.
- Over extended play, active corridors become permanently scarred terrain, even in regions that have fully recovered in the substrate field.

**Player-visible symptom:** Persistent dirt paths and coarse dirt in areas that were once active but have since calmed. Players may see this as the world "dying" and not recovering.

**Existing test coverage:** None for `GrassWearActuator`. No test exists for this actuator at all.

**Minimal proposed fix:** Add a reversal path: when `recoveryState` is high and `roadFormationTendency` and `corridorStrength` are both below threshold, gradually convert dirt paths back to grass blocks (using grass spread mechanics or direct conversion).

**Live Minecraft validation required:** Yes — to verify the long-term visual effect.

---

### 6.3 DESIGN-RISK-3: MobBehaviorActuator — Optimistic SUCCESS Without Verified Change (LOW)

**Severity:** Low  
**Classification:** Design risk  
**File:** `src/main/java/com/utdmod/field/MobBehaviorActuator.java`, lines 48–53

**Description:**
- `acted = true` is set whenever a mob is an `AnimalEntity` or `HostileEntity` and is processed — even if no behavior branch fires (all thresholds below their gates).
- The actuator returns `SUCCESS` in this case, which is logged as a success in telemetry.
- While not a functional bug (the actuator did "run" and evaluate the mob), it inflates success counts.

**Player-visible symptom:** None directly. Telemetry shows higher success rates than actual behavioral changes.

**Minimal proposed fix:** Only set `acted = true` when a behavior branch actually fires (navigation started, modifier added, breeding age changed).

---

### 6.4 DESIGN-RISK-4: Ore Placement at Fixed Y Range (LOW)

**Severity:** Low  
**Classification:** Design risk  
**File:** `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`, lines 72–74

**Description:**
- Ore placement targets Y = -32 to -1 (deep underground). The Y level is computed as `-32 + Math.min(31, Math.max(0, (int) Math.floor(potential * 32)))`.
- In Minecraft 1.20.4, diamond ore generates at Y -64 to -16. The actuator's range (-32 to -1) misses the optimal diamond range and overlaps with gold/redstone range.
- This is a calibration issue, not a correctness bug. The actuator places ores at depths that may not match vanilla ore distribution, which could look unusual to players who mine in the affected area.

**Player-visible symptom:** Unusual ore deposits at Y -32 to -1 in chunks with high mining memory/depth.

**Minimal proposed fix:** Adjust the Y range to match vanilla ore distribution (e.g., diamond at Y -64 to -16, iron at Y -24 to 56).

---

## 7. Yellow/Space-Like Visual Effect Trace

### 7.1 Primary Sources

The "yellowish, space-like" visual effect observed in Minecraft is produced by multiple overlapping client-side rendering layers:

#### 7.1.1 Region Presentation Fog Tint (Primary "Yellow" Source)

**File:** `src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java`, lines 75–100 (`renderOverlay`)

`ClientRegionPresentation.renderOverlay()` fills the entire screen with a semi-transparent color from the active `RegionPresentationProfile`:

```java
int tint = blendColor(sourceProfile.tintColor, targetProfile.tintColor, transition);
// ...
if (fogStrength > 0.001f) {
    int alpha = Math.min(180, (int) (fogStrength * 220));
    context.fill(0, 0, width, height, (alpha << 24) | (tint & 0xFFFFFF));
}
```

**STRAINED** profile (activated when region state = STRAINED):
- `tintColor = 0xD8A860` — a golden/yellow-brown color (R=216, G=168, B=96)
- `fogStrength = 0.24` → alpha ≈ 53
- `vignetteStrength = 0.18`

**This is the primary source of the yellow tint.** When a player is in or near a STRAINED region, the screen takes on a golden-yellow fog overlay that transitions over ~6 seconds (120 ticks at `TRANSITION_STEP = 1/120`).

**File:** `src/main/java/com/utdmod/client/visual/RegionPresentationProfile.java`, lines 148–161 (STRAINED definition)

#### 7.1.2 ANCIENT Profile Purple Tint + Pulse (Primary "Space-Like" Source)

**ANCIENT** profile (activated when region state = ANCIENT):
- `tintColor = 0x8E82E6` — a purple/violet color (R=142, G=130, B=230)
- `fogStrength = 0.28` → alpha ≈ 62
- `vignetteStrength = 0.30`
- `pulseEffect = true` → triggers `context.fill(0, 0, width, height, (pulseAlpha << 24) | 0x7048E8)` every 120 ticks (line 97), adding a purple pulse
- `particleType = ParticleTypes.WHITE_ASH` — white ash particles drifting around the player

**File:** `src/main/java/com/utdmod/client/visual/RegionPresentationProfile.java`, lines 179–195 (ANCIENT definition)

The purple/violet fog combined with the pulse effect and white ash particles creates the "space-like" atmosphere.

#### 7.1.3 TensionScreenOverlay — Dark Fog + Chromatic Aberration

**File:** `src/main/java/com/utdmod/client/visual/TensionScreenOverlay.java`, lines 40–70 (`render`)

When perceived tension (`eff = max(perceivedTension, perceivedRegionalFeel * 0.78)`) exceeds thresholds:

| Threshold | Effect | Color |
|-----------|--------|-------|
| `eff > 0.38` | Dark fog overlay | `0x151a28` (dark blue/space-like) |
| `eff > 0.95` | Desaturation layer | `0x808080` (grey) |
| `eff > 1.08` | Chromatic aberration lines | `0x660000` (red) and `0x000066` (blue) |
| `reg > 1.32` | White flash (every 140 ticks) | `0x0CFFFFFF` |

The dark blue fog (`0x151a28`) at `eff > 0.38` contributes to the "space-like" darkening, while the chromatic aberration at `eff > 1.08` adds a subtle RGB-split effect.

#### 7.1.4 END_ROD Particles (Star-Like Effect)

**File:** `src/main/java/com/utdmod/client/visual/ClientRegionalAtmosphere.java`, lines 30–44

When `blend = max(regionMax, perceivedTension) > 1.25`:
```java
client.world.addParticle(ParticleTypes.END_ROD, ...);
```

`END_ROD` particles are small, bright, white/yellow particles that float upward — visually similar to stars or fireflies. This contributes to the "space-like" appearance at high tension levels.

#### 7.1.5 ParticleVisualActuator — Server-Side Particles

**File:** `src/main/java/com/utdmod/field/ParticleVisualActuator.java`

This actuator spawns vanilla particles (SMOKE, HAPPY_VILLAGER, CLOUD, COMPOSTER, ASH) at chunk centers. These are subtle environmental particles, not the primary source of the yellow/space-like effect, but ASH particles in stressed regions add to the atmosphere.

### 7.2 Activation Conditions Summary

| Effect | Source | Activation Condition | Frequency |
|--------|--------|----------------------|-----------|
| Yellow fog tint | `ClientRegionPresentation` / STRAINED profile | Region state = STRAINED | Continuous while in/near STRAINED region |
| Purple fog + pulse | `ClientRegionPresentation` / ANCIENT profile | Region state = ANCIENT | Continuous + pulse every 120 ticks |
| Dark blue fog | `TensionScreenOverlay` | Perceived tension > 0.38 | Continuous |
| Chromatic aberration | `TensionScreenOverlay` | Perceived tension > 1.08 | Continuous (lines drawn each frame) |
| White flash | `TensionScreenOverlay` | Regional feel > 1.32 | Every 140 ticks |
| END_ROD particles | `ClientRegionalAtmosphere` | Regional blend > 1.25 | Every client tick |
| ASH particles | `ParticleVisualActuator` | ecologicalStress > 0.55 or collapseTendency > 0.6 | Every 5 server ticks |

### 7.3 Configuration / Suppression Options

The visual intensity can be partially controlled via `ResearchConfig.getVisualMode()`:
- `"calm"`: fogStrength × 0.55, vignette × 0.7, particle density × 0.65
- `"pulse"`: fogStrength × 1.15, vignette × 1.1, particle density × 1.15
- `"heatmap"`: fogStrength × 1.35, vignette × 1.2, particle density × 1.4

**File:** `src/main/java/com/utdmod/client/visual/ClientRegionPresentation.java`, lines 84–92

There is no option to completely disable the fog tint or the `TensionScreenOverlay` effects. The `TensionOverlayConfig` class exists but only controls HUD overlay settings (pulse, distortion, vignette enable/disable), not the region presentation fog.

**No change or disable was performed during this audit**, as instructed.

---

## 8. Telemetry Capability Analysis

### 8.1 What Telemetry Records

**File:** `src/main/java/com/utdmod/experiment/ExperimentLogger.java`

**`logActuatorInvocation`** (lines 78–112): Called for every actuator invocation in `FieldActuatorRegistry.actuateAll()`.

Fields logged per invocation:
- `event`: "actuator_invocation"
- `tick`, `chain_id`, `run_id`, `chunk`
- `actuator`: actuator ID
- `activation`, `memory`, `capacity`, `readiness`, `depth`: substrate state at invocation
- `intent`: primary intent type (or "ambient")
- `observed_outcome`: `ActuatorOutcome.name()` — the actuator's self-reported outcome
- `execution_time_ns`

**`logActuatorDecision`** (lines 174–215): Called by specific actuators (VillageActuator, ResourceRegenerationActuator, SettlementStructureActuator) on specific branches. Adds `decision`, `reason`, `effect`, `block`, `position` fields.

**`logGlobalDecision`** (lines 139–172): Called by `RegionalWeatherCoordinator` for weather changes.

**Aggregate counters** (lines 35–37):
- `actuatorCounts`: total invocations per actuator
- `actuatorSuccessCounts`: incremented for `SUCCESS` **and** `NO_CHANGE` (line 90)
- `actuatorFailureCounts`: incremented for `FAILED` only

### 8.2 Telemetry Capability Matrix

| Question | Can Telemetry Answer? | How | Limitation |
|----------|----------------------|-----|------------|
| Was an actuator invoked? | **Yes** | `actuator_invocation` event, `actuatorCounts` | — |
| What outcome did the actuator report? | **Yes** | `observed_outcome` field | Self-reported, not independently verified |
| Did an actual world change occur? | **No** | — | Telemetry records the actuator's reported outcome, not whether `setBlockState` or `restock()` actually changed state. The `observed_outcome` is the actuator's claim, not a verified fact. |
| Did the world change persist? | **No** | — | No follow-up check. Telemetry records the outcome at invocation time but never re-visits the chunk to verify the change persisted. |
| Was the change later reversed? | **No** | — | No mechanism to detect reversal (e.g., a torch placed by the actuator later removed by decay or another actuator). |
| How long did the change last? | **No** | — | No before/after snapshot comparison for actuator effects. |

### 8.3 Telemetry Issues

1. **`NO_CHANGE` counted as success** (line 90): `incrementActuatorSuccess` is called for both `SUCCESS` and `NO_CHANGE`, conflating "changed something" with "ran but nothing changed." This inflates apparent success rates in aggregate summaries.

2. **No independent verification**: The `observed_outcome` is whatever the actuator returns. If the actuator incorrectly reports `SUCCESS` (as in DEFECT-2), telemetry has no way to detect this.

3. **No world-state diff**: Telemetry does not capture block state before/after actuator calls. It cannot distinguish "placed a block" from "claimed to place a block."

4. **No persistence tracking**: Even when `logActuatorDecision` records a `position` and `block`, there is no mechanism to re-check that position later to verify the block is still there.

5. **Chain tracking incomplete**: Causality chains (`chain_id`) link perturbations to actuator invocations via `registerChainForChunk`, but chains are not followed through to verify actual world effects.

### 8.4 What Would Be Needed

To fully distinguish invocation → reported success → actual world change → persistence/reversal:

1. **Before/after block snapshots**: Capture `BlockState` before and after `setBlockState` calls, log the diff.
2. **Post-verification ticks**: On a delayed schedule (e.g., 100 ticks later), re-check positions where changes were claimed and log whether the change persisted.
3. **Separate `NO_CHANGE` from `SUCCESS` in counters**: Use `actuatorChangedCounts` for actual changes only.
4. **Block-level telemetry events**: Log `block_changed` events with position, old state, new state, and source actuator, independent of the actuator's self-reported outcome.

---

## 9. Existing Test Coverage

### 9.1 Tests Run

**Command:**
```bash
./gradlew test --tests "com.utdmod.field.*" --tests "com.utdmod.interpretation.*"
```

**Result:** BUILD SUCCESSFUL — 30 tests across 5 test classes, all passing, 0 failures, 0 errors.

### 9.2 Test Scope Analysis

| Test Class | Tests | What It Covers | What It Does NOT Cover |
|------------|-------|----------------|----------------------|
| `SettlementStructureActuatorTest` | 15 | `aggregateOutcome()` pure logic (all PlacementResult combinations), null guards, enum contract, actuator ID | `placeFrontierMarker`, `placeSettlementMarker`, `markAbandonment` with live world; torch repetition; actual block placement |
| `VillageActuatorTest` | 3 | Null guards, actuator ID | `actuateVillager` with live villagers; `restock()` behavior; breeding age changes; outcome accuracy |
| `ResourceRegenerationActuatorTest` | 5 | Null guards, `RegenResult` enum values, actuator ID | `regenerateOres`, `regenerateCrops`, `regenerateSurfaceRecovery` with live world; crop growth rate; ore placement |
| `InterpretationEngineTest` | 4 | Intent inference doesn't mutate substrate, corridor strength calculation, behavior selector persistence, semantics computation | Actuator behavior, world interaction |
| `SpatialBehaviorHelperTest` | 3 | Chunk loaded null check, corridor direction without neighbors, no substrate mutation | `wearPathAt`, `wearCorridorSegment`, `findSurface` with live world |

### 9.3 Coverage Gaps

**No test exists for:**
- `MobBehaviorActuator` — no test file at all
- `WeatherActuator` — no test file at all
- `ParticleVisualActuator` — no test file at all
- `GrassWearActuator` — no test file at all
- `RegionalWeatherCoordinator` — no test file at all
- `FieldActuatorRegistry` — no test for the weather-skip logic or the iteration order
- Any actuator with a live `ServerWorld` — all effect, repeat-safety, and outcome-accuracy paths are untested
- The torch repetition defect — no test exercises repeated calls to `placeFrontierMarker`
- The `restock()` false SUCCESS — no test verifies whether `restock()` actually changes state
- The rapid crop growth rate — no test measures how fast crops grow under actuator influence
- The `GrassWearActuator` permanence — no test verifies that worn paths don't recover
- Telemetry accuracy — no test verifies that `logActuatorInvocation` correctly records outcomes or that `NO_CHANGE` is counted as success

---

## 10. Prioritized Remediation Plan

Ordered by player impact and correctness risk:

### Priority 1: Fix Frontier Torch Repetition (DEFECT-1)

**Impact:** High — visible torch clusters/stacks in-game, players will notice and attribute to substrate bug.  
**Risk:** Correctness — the actuator is producing unintended world changes.  
**Effort:** Small — add a per-chunk cooldown map.  
**Fix:**
1. Add `private static final Map<ChunkPos, Long> frontierCooldowns = new HashMap<>()` to `SettlementStructureActuator`.
2. In `placeFrontierMarker`, check `frontierCooldowns.get(chunkPos)` against current world time. If within cooldown (e.g., 6000 ticks), return `NO_TARGET`.
3. After placing a torch, record `frontierCooldowns.put(chunkPos, world.getTime())`.
4. Clean up entries for unloaded chunks periodically.
**Test:** Unit test with mock world verifying no second placement within cooldown.  
**Live validation:** Yes — confirm no torch clusters appear over 30 minutes of play.

### Priority 2: Fix VillageActuator restock() Outcome Reporting (DEFECT-2)

**Impact:** Medium — villager trades always available, telemetry inflated.  
**Risk:** Correctness — false SUCCESS reporting.  
**Effort:** Medium — requires understanding villager internals or adding a cooldown.  
**Fix:**
1. Add a per-villager restock cooldown (e.g., `Map<UUID, Long>` with 12000-tick interval).
2. Only call `restock()` if cooldown has elapsed.
3. Only set `changed = true` if `restock()` was actually called.
4. Alternatively, compare trade offer state before/after `restock()` to detect actual changes.
**Test:** Unit test verifying `NO_CHANGE` when `restock()` is on cooldown.  
**Live validation:** Yes — verify villager trades have a cooldown.

### Priority 3: Calibrate Crop Growth Rate (DESIGN-RISK-1)

**Impact:** Medium — crops growing instantly is noticeable and could be seen as a bug or exploit.  
**Risk:** Balance — not a correctness issue but a player experience issue.  
**Effort:** Small — cap `growthSteps` or add a per-chunk growth cooldown.  
**Fix:**
1. Cap `growthSteps` to `Math.min(1, ...)` (advance at most 1 age step per call).
2. OR add a per-chunk crop-growth cooldown (e.g., 600 ticks between growth calls).
**Test:** Unit test verifying growth rate is capped.  
**Live validation:** Yes — verify crops grow at a reasonable rate.

### Priority 4: Separate NO_CHANGE from SUCCESS in Telemetry

**Impact:** Medium — telemetry data is misleading.  
**Risk:** Analysis — incorrect conclusions about actuator effectiveness.  
**Effort:** Small — add a separate counter.  
**Fix:**
1. Add `actuatorNoChangeCounts` map.
2. Increment it for `NO_CHANGE` instead of `incrementActuatorSuccess`.
3. Include in `field_summary` output.
**Test:** Unit test verifying counter behavior.  
**Live validation:** No — telemetry-only change.

### Priority 5: Add Grass Wear Reversal (DESIGN-RISK-2)

**Impact:** Low — long-term terrain scarring, but gradual and not immediately broken.  
**Risk:** Design — intended behavior may need adjustment.  
**Effort:** Medium — requires a new reversal code path.  
**Fix:**
1. When `recoveryState > 0.6` and `corridorStrength < 0.01` and `roadFormationTendency < 0.2`, gradually convert dirt paths back to grass blocks and coarse dirt back to dirt.
2. Rate-limit to 1 block per chunk per 600 ticks.
**Test:** Unit test verifying reversal.  
**Live validation:** Yes — verify terrain recovers over time.

### Priority 6: Fix MobBehaviorActuator Optimistic SUCCESS (DESIGN-RISK-3)

**Impact:** Low — telemetry inflation only.  
**Risk:** Low — no player-visible effect.  
**Effort:** Small — track whether any branch actually fired.  
**Fix:** Only set `acted = true` when a behavior branch actually executes (navigation, modifier, breeding age change).  
**Test:** Unit test.  
**Live validation:** No.

### Priority 7: Calibrate Ore Placement Y-Range (DESIGN-RISK-4)

**Impact:** Low — unusual ore distribution at specific depths.  
**Risk:** Low — balance/calibration only.  
**Effort:** Small — adjust Y range formula.  
**Fix:** Adjust Y range to match vanilla ore distribution for the selected ore type.  
**Test:** Unit test verifying Y range.  
**Live validation:** Yes — verify ore appears at expected depths.

---

## 11. Live-Minecraft Validation Plan

Tests that cannot be established via unit tests and require a live Minecraft server:

| # | What to Validate | How | Duration | Pass Criteria |
|---|------------------|-----|----------|---------------|
| 1 | Frontier torch repetition | Enter a chunk with high expansion tendency. Observe torch placement over 5 minutes. | 5 min | No more than 1 torch per chunk per 5-minute period after fix. |
| 2 | Village restock behavior | Enter a village with high settlement tendency. Trade with villagers, observe cooldown. | 10 min | Trades have a restock cooldown (not instantly available). |
| 3 | Crop growth rate | Plant crops in a high-recovery chunk. Time growth to maturity. | 5 min | Crops take at least 60 seconds to mature from planting. |
| 4 | Yellow fog tint | Enter a STRAINED region. Observe screen color. | 1 min | Golden-yellow fog overlay visible, transitions over ~6 seconds. |
| 5 | Space-like effect | Enter an ANCIENT region or high-tension area (> 1.25). Observe screen and particles. | 2 min | Purple fog, pulse effect, END_ROD particles visible. |
| 6 | Grass wear permanence | Create a corridor with high road formation. Let it wear, then reduce tension. Observe over 30 minutes. | 30 min | Paths persist (before fix) or gradually recover (after fix). |
| 7 | Weather transitions | Observe weather changes as substrate stress rises/falls across loaded chunks. | 15 min | Rain/thunder starts and stops smoothly, no rapid oscillation. |
| 8 | Telemetry accuracy | Run with experiment logging enabled. Compare `observed_outcome` in JSONL with actual world state. | 30 min | SUCCESS events correspond to actual block changes; NO_CHANGE events do not. |

---

## 12. Summary of Findings by Category

### Confirmed Defects (2)
1. **HIGH** — `SettlementStructureActuator.placeFrontierMarker()`: torch repetition/stacking, no cooldown (lines 106–121).
2. **MEDIUM** — `VillageActuator`: `restock()` called unconditionally, `SUCCESS` reported without verified change (lines 76–77, 88–89).

### Likely Defects (0)
None identified beyond the confirmed defects.

### Design Risks (4)
1. **MEDIUM** — `ResourceRegenerationActuator`: rapid crop growth (up to 5 age-steps per 5-tick call).
2. **LOW** — `GrassWearActuator`: permanent terrain modification with no reversal.
3. **LOW** — `MobBehaviorActuator`: optimistic `SUCCESS` without verified behavioral change.
4. **LOW** — `ResourceRegenerationActuator`: ore placement Y-range doesn't match vanilla distribution.

### Missing Tests (Complete List)
- `MobBehaviorActuator`: no test file exists.
- `WeatherActuator`: no test file exists.
- `ParticleVisualActuator`: no test file exists.
- `GrassWearActuator`: no test file exists.
- `RegionalWeatherCoordinator`: no test file exists.
- `FieldActuatorRegistry`: no test for weather-skip logic.
- All actuators: no test exercises effect, repeat-safety, or outcome-accuracy with a live `ServerWorld`.
- Telemetry: no test verifies `logActuatorInvocation` outcome accuracy or counter behavior.

### Telemetry Gaps
- Cannot distinguish reported `SUCCESS` from actual world change.
- Cannot verify change persistence or detect reversal.
- `NO_CHANGE` counted as "success" in aggregate counters.
- No before/after block-state diff logging.

---

*End of audit report. No production code, tests, or configuration were modified during this audit.*
