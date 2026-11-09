# Independent Verification — UTD Actuator Corrective Patch

**Date:** 2026-10-23  
**Scope:** Verification of Devin's latest corrective patch for frontier torch cooldown, village restock removal, and telemetry accuracy.  
**Method:** Source inspection of current working tree, git diff analysis, test execution with `./gradlew cleanTest test`. No files modified.

---

## 1. Frontier Torch Cooldown — PASS WITH CAVEATS

### 1.1 What changed

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`

The previous patch's unreachable `Blocks.TORCH` guard has been replaced with a per-chunk cooldown mechanism:

- `frontierCooldowns` — `static Map<ChunkPos, Long>` (line 42)
- `FRONTIER_COOLDOWN_TICKS = 6000L` — 5 minutes (line 43)
- `canPlaceFrontierMarker(ChunkPos, long)` — checks if cooldown has elapsed (lines 52–57)
- `recordFrontierPlacement(ChunkPos, long)` — records placement timestamp (lines 63–65)

### 1.2 Does every frontier placement path check the cooldown before attempting placement?

**Yes.** `placeFrontierMarker` (lines 170–172) checks the cooldown as its first action:

```java
long currentTick = world.getTime();
if (!canPlaceFrontierMarker(chunkPos, currentTick)) {
  return PlacementResult.NO_CHANGE;
}
```

This fires before `findSurface`, before `resolveCorridorDirection`, and before any block query. There is no code path in `placeFrontierMarker` that can place a torch without passing through this check.

### 1.3 Is the cooldown timestamp recorded only after a successful placement?

**Yes.** `recordFrontierPlacement` is called only at line 196, inside the `if (changed)` block after `setBlockState` is verified:

```java
if (changed) {
  recordFrontierPlacement(chunkPos, currentTick);
}
return changed ? PlacementResult.CHANGED : PlacementResult.NO_CHANGE;
```

A failed `setBlockState` (where `newState.equals(oldState)`) does not consume the cooldown. A `NO_TARGET` result (no surface found, surface occupied) also does not consume the cooldown — the method returns before reaching the recording call.

### 1.4 Is the tick source correct and does it behave properly across world reloads and server restarts?

**Source:** `world.getTime()` (line 171) — the per-world server tick counter.

- **Server restart:** `frontierCooldowns` is a `static HashMap` in memory, not persisted. After restart, the map is empty. All chunks are immediately eligible. This is a cold-start reset — acceptable.
- **World reload (chunk unload/reload):** The map entry persists in the static map with the `ChunkPos` key. `world.getTime()` continues incrementing across chunk loads (it is the world's total tick counter, not per-chunk). When the chunk reloads, `currentTick - lastPlacement >= 6000` correctly reflects elapsed time. **Correct.**
- **`/time set` command:** If time jumps forward, the cooldown expires early (acceptable). If time jumps backward, `currentTick - lastPlacement` becomes negative, which is `< 6000`, so placement is blocked until time catches up. Minor edge case, not a defect.

### 1.5 Can ChunkPos keys incorrectly suppress placement between different dimensions?

**Yes — this is a confirmed defect.** `ChunkPos` in Minecraft 1.20.4 contains only `x` and `z` — it does not encode the dimension. `TensionServerTick.tickSubstrate` (lines 194–196) iterates `for (ServerWorld sw : server.getWorlds())` and calls `FieldActuatorRegistry.actuateAll(sw, interpretation)` for each world separately.

The `frontierCooldowns` map is keyed by `ChunkPos` alone. If chunk (10, 5) in the Overworld places a frontier torch and records the cooldown, chunk (10, 5) in the Nether will see the same `ChunkPos` key and be blocked for 6000 ticks, even though it is a completely different world with independent world time.

**Impact:** In practice, the Nether typically has very different substrate state and may not reach `expansionTendency > 0.55` simultaneously with the Overworld. However, if both dimensions have active frontier expansion at the same chunk coordinates, the Nether placement would be incorrectly suppressed. The `world.getTime()` values also differ between dimensions, so even the cooldown comparison would be wrong (comparing Overworld ticks against Nether ticks).

**Severity:** Low — requires simultaneous expansion in the same chunk coordinates across dimensions, which is uncommon but possible on a server with players in both dimensions.

**Fix:** Key the map by a dimension-aware composite key (e.g., `String key = world.getRegistryKey().getValue() + ":" + chunkPos.x + "," + chunkPos.z`) or use a `Map<ServerWorld, Map<ChunkPos, Long>>`.

### 1.6 Is static map growth and lifecycle cleanup acceptable for a long-running server?

**No eviction mechanism exists.** `frontierCooldowns` is a `static HashMap` with no cleanup. Every chunk that ever places a frontier torch gets a permanent entry. Over a long-running server where players explore widely, this map grows with every frontier chunk encountered.

**Impact:** Each entry is a `ChunkPos` (8 bytes for two ints) + `Long` (8 bytes) + HashMap node overhead (~32 bytes) = ~48 bytes per entry. For 100,000 chunks explored, this is ~4.8MB. Not critical, but unbounded with no cleanup.

**Severity:** Low — memory is modest per entry but grows without bound. A simple periodic cleanup (remove entries older than 12000 ticks) or switching to a size-bounded cache would resolve this.

### 1.7 Do failed placements and NO_TARGET outcomes consume the cooldown?

**No.** `recordFrontierPlacement` is only called inside the `if (changed)` block (line 195–196). `NO_TARGET` (no surface found, surface occupied) returns before reaching that block. `NO_CHANGE` from `setBlockState` being a no-op also does not record. Only a verified `CHANGED` result consumes the cooldown.

### 1.8 Does the cooldown genuinely prevent the original stacking/scattering defect?

**Yes.** The original defect was:
- **Vertical stacking:** `findSurface` returns the air above a placed torch, another torch placed. The cooldown prevents any second placement in the same chunk for 6000 ticks. **Fixed.**
- **Horizontal scatter:** corridor direction changes shift the target (x,z), torches scattered across the chunk. The cooldown prevents any second placement in the same chunk for 6000 ticks regardless of position. **Fixed.**

After the cooldown expires (5 minutes), one new torch can be placed. This is at most 1 torch per chunk per 5 minutes, which is reasonable and not spam.

### 1.9 Does the cooldown introduce any obvious placement failure?

No. When the cooldown is active, `placeFrontierMarker` returns `NO_CHANGE`, which propagates through `aggregateOutcome` correctly. If no other branch fires, the actuator returns `NO_CHANGE` (not `SUCCESS`), which is accurate. Legitimate placement is preserved — after the cooldown expires, torches can be placed again.

### 1.10 Verdict

**PASS WITH CAVEATS.** The cooldown genuinely prevents the original stacking and scattering defect. The implementation is correct for the single-dimension case. Two issues remain:

1. **Confirmed defect (LOW):** Cross-dimension `ChunkPos` collision — the map is keyed by `ChunkPos` without dimension, so the same chunk coordinates in different dimensions share a cooldown entry with mismatched tick references.
2. **Design risk (LOW):** Unbounded map growth with no eviction.

Neither issue would be visible in normal single-dimension play. Both are fixable with small changes.

---

## 2. Village Actuator — PASS

### 2.1 What changed

**File:** `src/main/java/com/utdmod/field/VillageActuator.java`

The previous patch's `restock()` cooldown approach has been replaced with a cleaner solution: **all `restock()` calls have been removed entirely.**

The changes:
- `RESTOCK_COOLDOWN_TICKS` constant: **removed**
- `lastRestockTick` HashMap: **removed**
- `villager.restock()` in settlement branch: **removed**
- `villager.restock()` in trade branch: **removed**
- All imports for `HashMap` and `UUID`: **removed** (confirmed by grep — no `restock` or `lastRestock` references remain except in the class Javadoc)

### 2.2 Does removing restock() preserve vanilla restocking behavior?

**Yes.** Vanilla Minecraft 1.20.4 villager restock is governed by:
- Villager has a workstation (job site block)
- Villager visits the workstation during work hours
- `restock()` is called internally by vanilla villager AI when conditions are met
- Daily limit: 2 restocks per Minecraft day (24000 ticks)
- Cooldown: 1200 ticks between restocks

By removing the UTD actuator's direct `restock()` calls, vanilla mechanics are fully preserved. The actuator no longer interferes with trade offer availability. Villagers restock according to their own AI schedule.

### 2.3 Is SUCCESS reported only when a meaningful actuator-driven change actually occurs?

**Mostly yes.** The `changed` flag is set `true` only when:

| Branch | Condition | `changed` set? | Verified? |
|--------|-----------|----------------|-----------|
| Collapse | `collapseTendency > 0.7` | Yes — `setBreedingAge(6000)` + `navigation.stop()` | `setBreedingAge` always writes; `stop()` always runs. **Verified.** |
| Recovery | `recoveryState > 0.6` AND `breedingAge > 0` | Only if `breedingAge > 0` | **Verified** — `setBreedingAge(Math.max(0, age - 200))` changes state. |
| Settlement | `settlementTendency > 0.55` AND `breedingAge > 0` | Only if `breedingAge > 0` | **Verified.** If `breedingAge` is already 0, `changed` is not set. |
| Trade | `tradeTendency > 0.5` | Yes — `navigation.startMovingTo()` | **Not fully verified.** `startMovingTo` is called unconditionally, and `changed = true` is set. But `startMovingTo` may be a no-op if the target is unreachable or the pathfinder fails. The actuator cannot detect this. |
| Migration | `migrationPressure > 0.6` AND `prosperityPotential < 0.35` | Yes — `setBreedingAge(6000)` + `startMovingTo` | **Same as trade.** `setBreedingAge` is verified; navigation is not. |
| Ecological stress | `ecologicalStress > 0.65` | Yes — `navigation.stop()` | **Verified.** `stop()` is a direct command. |
| Prosperity | `prosperityPotential > 0.45` AND `stability > 0.4` AND `breedingAge > 0` | Only if `breedingAge > 0` | **Verified.** |

**Remaining inaccuracy:** The trade and migration branches set `changed = true` when calling `navigation.startMovingTo()`, but this method can silently fail (path not found, already at target, navigation busy). The actuator has no way to verify the navigation actually changed. This is a minor inaccuracy inherited from the original design, not introduced by the patch.

### 2.4 Are breeding-age and navigation outcomes checked separately?

**Breeding age:** Yes — `changed` is only set when `villager.getBreedingAge() > 0` is true before `setBreedingAge(0)`. If the breeding age is already 0, the condition is false and `changed` remains false. This is correct.

**Navigation:** No — `startMovingTo()` is void and returns no success/failure indicator. The actuator assumes the call changed state. This is an inherent limitation of the Minecraft API, not a defect in the patch. The previous `restock()` had the same problem, and removing it eliminates one instance of this pattern.

### 2.5 Verdict

**PASS.** Removing `restock()` entirely is the smallest correct fix. It eliminates the false-positive `SUCCESS` from `restock()` while preserving vanilla trade mechanics. The remaining `changed` flag inaccuracy in navigation branches is an inherent Minecraft API limitation, not a patch defect. The unbounded `lastRestockTick` map from the previous patch has been eliminated.

---

## 3. Telemetry and Tests

### 3.1 Telemetry — PASS

**File:** `src/main/java/com/utdmod/experiment/ExperimentLogger.java`, line 151

The fix changes `logActuatorInvocation` from:
```java
if (outcome == ActuatorOutcome.SUCCESS || outcome == ActuatorOutcome.NO_CHANGE) {
```
to:
```java
if (outcome == ActuatorOutcome.SUCCESS) {
```

**Is excluding NO_CHANGE semantically correct?** Yes. `NO_CHANGE` means the actuator ran but did not change anything. Counting it as "success" conflates "ran" with "changed." The `field_summary` event already has `actuator_counts` for total invocations. With the fix, `actuator_success_counts` = actual changes only, and the implicit "ran but no change" = count - success - failure.

**Do existing scripts depend on the old semantics?** No. I searched all Python analysis scripts for `actuator_success`, `actuatorSuccess`, and `success_count`. Zero matches in any `.py` file under `analysis/` or `demo/`. No analysis script reads this field. The only references are in `ExperimentLogger.java` itself and the audit report documents.

**Are event-level outcomes consistent with aggregate reporting?** Yes. Each `actuator_invocation` event has an `observed_outcome` field. With the fix, `actuator_success_counts` only increments for `observed_outcome == "SUCCESS"`, matching the event-level data. Before the fix, the aggregate counted `NO_CHANGE` as success while the event showed `NO_CHANGE` — an inconsistency. The fix resolves this.

**Other two logging methods** (`logGlobalDecision` at line 194, `logActuatorDecision` at line 241): Both already only counted `SUCCESS`. No change needed or made. Consistent.

### 3.2 Tests — PASS WITH CAVEATS

**Test execution:** `./gradlew cleanTest test` — BUILD SUCCESSFUL. 143 tests across 19 test classes, 0 failures, 0 errors.

**`SettlementStructureActuatorTest` — 20 tests, all pass:**

| Category | Tests | What they genuinely test |
|----------|-------|------------------------|
| `aggregateOutcome` pure logic | 10 | All PlacementResult combinations to correct ActuatorOutcome mapping. **Real behavioral tests of the aggregation logic.** |
| Cooldown logic | 5 | `canPlaceFrontierMarker` and `recordFrontierPlacement` static helpers tested directly with `ChunkPos` and tick values. **Real behavioral tests of the cooldown policy.** |
| Enum contract | 2 | PlacementResult has 3 distinct values |
| Null guards | 2 | `actuate(null, null)` returns `THRESHOLD_NOT_MET` |
| Actuator ID | 1 | `getId()` returns `"settlement_structure"` |

The 5 cooldown tests are genuinely behavioral:
- `canPlaceFrontierMarker_noPriorPlacement_returnsTrue` — first call allowed
- `canPlaceFrontierMarker_withinCooldown_returnsFalse` — blocked within 6000 ticks
- `canPlaceFrontierMarker_afterCooldown_returnsTrue` — allowed after 6000 ticks
- `canPlaceFrontierMarker_differentChunk_returnsTrue` — different chunks independent
- `recordFrontierPlacement_updatesCooldown` — recording blocks subsequent placement

These tests exercise the actual cooldown methods and verify the policy. However, they do **not** test `placeFrontierMarker` through `actuate()` with a live world — they test the helper methods in isolation. They would not catch a regression where `placeFrontierMarker` fails to call `canPlaceFrontierMarker` or `recordFrontierPlacement`.

**`VillageActuatorTest` — 4 tests, all pass:**

| Category | Tests | What they genuinely test |
|----------|-------|------------------------|
| Null guards | 2 | `actuate(null, null)` returns `THRESHOLD_NOT_MET` |
| Actuator ID | 1 | `getId()` returns `"village"` |
| `d2_correction_vanillaRestockPreserved` | 1 | **Documentation-only.** Empty body, no assertions. Javadoc states "This test documents the D2 correction rather than exercising it." |

The `d2_correction_vanillaRestockPreserved` test is **documentation-only** — it has an empty body and no assertions. It does not verify that `restock()` is not called, does not test any actuator behavior, and would not catch a regression.

**What remains untested:**
- `placeFrontierMarker` through the full `actuate()` path (requires live `ServerWorld`)
- Whether `recordFrontierPlacement` is actually called by `placeFrontierMarker` (requires live world or mock)
- Any `VillageActuator` behavior with live villagers
- Any `actuate()` outcome with a live `ServerWorld`
- Whether `restock()` is actually absent from the call graph (a source inspection can confirm this, but no test verifies it at runtime)

### 3.3 Verdict

**Telemetry: PASS.** The fix is correct, semantically sound, and breaks no existing scripts.

**Tests: PASS WITH CAVEATS.** The cooldown helper tests are genuinely behavioral and verify the cooldown policy. The VillageActuator test is documentation-only. No test exercises any actuator with a live `ServerWorld`. The cooldown tests would not catch a regression in `placeFrontierMarker` if the method stopped calling the helpers.

---

## 4. Regression and Scope

### 4.1 Test execution

**Command:** `./gradlew cleanTest test`  
**Result:** BUILD SUCCESSFUL in 4s  
**Tests:** 143 tests, 0 failures, 0 errors  
**Test classes:** 19

Full test suite breakdown:

| Test Class | Tests | Status |
|------------|-------|--------|
| `com.utdmod.ecology.RegionEcologyManagerTest` | 2 | Pass |
| `com.utdmod.experiment.ExperimentLoggerTest` | 11 | Pass |
| `com.utdmod.field.ResourceRegenerationActuatorTest` | 5 | Pass |
| `com.utdmod.field.SettlementStructureActuatorTest` | 20 | Pass |
| `com.utdmod.field.VillageActuatorTest` | 4 | Pass |
| `com.utdmod.interpretation.InterpretationEngineTest` | 4 | Pass |
| `com.utdmod.interpretation.SpatialBehaviorHelperTest` | 3 | Pass |
| `com.utdmod.research.NegativeSleepReliefTest` | 9 | Pass |
| `com.utdmod.research.player.ResearchPlayerDeterminismTest` | 5 | Pass |
| `com.utdmod.research.SleepReliefPerturbationTest` | 7 | Pass |
| `com.utdmod.tension.ChunkTensionPersistenceTest` | 24 | Pass |
| `com.utdmod.tension.FieldDepthDynamicsTest` | 5 | Pass |
| `com.utdmod.tension.FieldDerivativeParityTest` | 6 | Pass |
| `com.utdmod.tension.MemoryThresholdScanTest` | 14 | Pass |
| `com.utdmod.tension.RuntimeFidelityTest` | 2 | Pass |
| `com.utdmod.tension.SubstrateFieldPortTest` | 1 | Pass |
| `com.utdmod.tension.SubstrateStateTest` | 3 | Pass |
| `com.utdmod.tension.TensionThresholdsTest` | 13 | Pass |
| `com.utdmod.tension.ZeroInputBaselineTest` | 5 | Pass |

### 4.2 Diff scope analysis

The full working tree diff touches 19 source files + 1 test file. The files fall into two groups:

#### Devin's corrective patch (the actuator fix):

| File | Lines changed | What changed |
|------|---------------|-------------|
| `src/main/java/com/utdmod/field/SettlementStructureActuator.java` | +165/-30 | Cooldown map, helper methods, tri-state PlacementResult, aggregateOutcome, state verification |
| `src/main/java/com/utdmod/field/VillageActuator.java` | +43/-30 | Removed all restock() calls, changed tracking, NO_CHANGE return |
| `src/main/java/com/utdmod/field/GrassWearActuator.java` | +7/-2 | Returns NO_CHANGE when no blocks worn |
| `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | +28/-4 | Excludes NO_CHANGE from success counts, adds chunk_state and depth params |
| `src/test/java/com/utdmod/field/ResourceRegenerationActuatorTest.java` | +33/-3 | Added RegenResult enum tests |

New (untracked) test files:
- `src/test/java/com/utdmod/field/SettlementStructureActuatorTest.java` (20 tests)
- `src/test/java/com/utdmod/field/VillageActuatorTest.java` (4 tests)

#### Pre-existing uncommitted work (not part of this patch):

| File | What it does |
|------|-------------|
| `src/main/java/com/utdmod/tension/TensionThresholds.java` | New centralized threshold definitions |
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | NBT validation, negative impulse support, touch on restore |
| `src/main/java/com/utdmod/tension/ParameterSet.java` | Comment only |
| `src/main/java/com/utdmod/core/Region.java` | Threshold references to TensionThresholds |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | Storm threshold reference |
| `src/main/java/com/utdmod/core/RegionManager.java` | Active tension threshold |
| `src/main/java/com/utdmod/core/RegionDiagnosticsManager.java` | Threshold references |
| `src/main/java/com/utdmod/diag/DiagnosticLogs.java` | Threshold references |
| `src/main/java/com/utdmod/entity/TensionSerpentEntity.java` | Threshold change |
| `src/main/java/com/utdmod/entity/TensionWraithEntity.java` | Threshold reference |
| `src/main/java/com/utdmod/event/TensionEvents.java` | Sleep failure threshold |
| `src/main/java/com/utdmod/research/ResearchObserver.java` | Narration threshold |
| `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` | Negative impulse support |
| `src/main/java/com/utdmod/storm/StormManager.java` | Threshold reference |

### 4.3 Has the patch altered substrate equations, integration parameters, transport behavior, persistence formats, or the experiment?

**No.** I verified that the following files have **zero changes** in the diff:

- `SubstrateState.java` — substrate field integration (no diff)
- `FieldDerivative.java` — derivative computation (no diff)
- `SubstrateTransport.java` — transport calculation (no diff)
- `CouplingMatrix.java` — coupling parameters (no diff)
- `SpatialStencil.java` — neighbor stencil (no diff)
- `SubstrateObservationModel.java` — tension observation (no diff)
- `FieldActuatorRegistry.java` — registry loop (no diff)
- `FieldActuator.java` — interface (no diff)
- `MobBehaviorActuator.java` — mob behavior (no diff)
- `WeatherActuator.java` — weather stub (no diff)
- `ParticleVisualActuator.java` — particles (no diff)
- `ExperimentTelemetry.java` — experiment infrastructure (no diff)
- `ActuatorOutcome.java` — outcome enum (no diff)

The `ChunkTensionData.java` changes (NBT validation, negative impulse support) are pre-existing work, not part of this corrective patch. They were present in the working tree before Devin's actuator fix and are related to save/load hardening and sleep relief, not to the actuator fix.

The `ExperimentLogger.java` changes include both the telemetry fix (excluding `NO_CHANGE` from success counts — part of this patch) and pre-existing additions (chunk_state in substrate snapshots, depth parameters in configuration — pre-existing).

**Substrate equations, integration parameters, transport behavior, and persistence formats are untouched by this corrective patch.** The single-perturbation experiment across 11 chunks is not affected.

### 4.4 Verdict

**PASS.** The corrective patch is scoped to the actuator subsystem (SettlementStructureActuator, VillageActuator, GrassWearActuator, ExperimentLogger telemetry counting, and test files). No substrate equations, integration parameters, transport behavior, persistence formats, or experiment code has been altered.

---

## 5. Summary of Verdicts

| Section | Verdict | Key Finding |
|---------|---------|-------------|
| 1. Frontier torch cooldown | **PASS WITH CAVEATS** | Cooldown genuinely prevents stacking and scatter. Cross-dimension `ChunkPos` collision is a confirmed low-severity defect. Unbounded map growth is a design risk. |
| 2. Village actuator | **PASS** | `restock()` removed entirely. Vanilla mechanics preserved. `SUCCESS` reported only on breeding-age/navigation changes. Minor inaccuracy in navigation branch (inherent API limitation). |
| 3. Telemetry | **PASS** | `NO_CHANGE` excluded from success counts. Semantically correct. No scripts depend on old definition. |
| 3. Tests | **PASS WITH CAVEATS** | 143 tests pass. Cooldown helper tests are genuinely behavioral. VillageActuator `d2_correction_vanillaRestockPreserved` is documentation-only. No live-world integration tests. |
| 4. Regression and scope | **PASS** | No substrate equations, integration parameters, transport behavior, persistence formats, or experiment code altered. |

---

## 6. Confirmed Defects

### CONFIRMED-1: Cross-dimension ChunkPos collision in frontierCooldowns (LOW)

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, line 42

`frontierCooldowns` is keyed by `ChunkPos`, which contains only x and z — no dimension. `TensionServerTick.tickSubstrate` iterates all `ServerWorld` instances and calls `actuateAll` per world. A placement in chunk (x, z) in the Overworld records a cooldown that blocks placement at the same (x, z) in the Nether. Additionally, `world.getTime()` differs per dimension, so the tick comparison would use mismatched time references.

**Severity:** Low — requires simultaneous expansion at the same chunk coordinates in multiple dimensions.

**Fix:** Key by `world.getRegistryKey().getValue().toString() + ":" + chunkPos.x + "," + chunkPos.z`, or use `Map<ServerWorld, Map<ChunkPos, Long>>`.

### CONFIRMED-2: Unbounded frontierCooldowns map growth (LOW)

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, line 42

`frontierCooldowns` has no eviction. Entries accumulate for every chunk that ever places a frontier torch. Over a long-running server, this grows without bound.

**Severity:** Low — ~48 bytes per entry, modest impact even at 100K entries.

**Fix:** Add periodic cleanup (remove entries where `currentTick - lastPlacement > 12000`) every 6000 ticks, or use a size-bounded cache.

---

## 7. Unverified Risks (Require Live Testing)

| Risk | What needs live testing | Source inspection says |
|------|------------------------|----------------------|
| Cooldown prevents torch stacking in live world | Place torches in an expanding territory over 30+ minutes | Cooldown logic is correct; `findSurface` behavior confirmed by code reading |
| Navigation `changed=true` accuracy | Observe whether villagers actually move when `startMovingTo` is called | `startMovingTo` is void; may silently fail if pathfinding fails |
| Cross-dimension collision in practice | Play in Overworld and Nether simultaneously with active frontier expansion | Code analysis confirms the collision is possible |
| Cooldown map growth in long-running server | Monitor memory over hours of play | Static analysis confirms no eviction |

---

## 8. Minimum Changes Needed

### Priority 1: Fix cross-dimension ChunkPos collision (LOW)

Change the `frontierCooldowns` key to include dimension:

```java
private static final Map<String, Long> frontierCooldowns = new HashMap<>();

static boolean canPlaceFrontierMarker(ServerWorld world, ChunkPos chunkPos, long currentTick) {
    String key = world.getRegistryKey().getValue().toString() + ":" + chunkPos.x + "," + chunkPos.z;
    Long lastPlacement = frontierCooldowns.get(key);
    if (lastPlacement == null) return true;
    return currentTick - lastPlacement >= FRONTIER_COOLDOWN_TICKS;
}

static void recordFrontierPlacement(ServerWorld world, ChunkPos chunkPos, long currentTick) {
    String key = world.getRegistryKey().getValue().toString() + ":" + chunkPos.x + "," + chunkPos.z;
    frontierCooldowns.put(key, currentTick);
}
```

Update `placeFrontierMarker` to pass `world` to the helper methods. Update the 5 cooldown tests to pass a world or dimension identifier.

### Priority 2: Add map eviction (LOW)

Add a cleanup method called periodically from `TensionServerTick`:

```java
static void evictStaleFrontierCooldowns(long currentTick) {
    frontierCooldowns.entrySet().removeIf(e -> currentTick - e.getValue() > 12000L);
}
```

Call every 6000 ticks from `TensionServerTick.onEndServerTick`.

### Priority 3: Replace documentation-only VillageActuator test (LOW)

Replace `d2_correction_vanillaRestockPreserved` with a test that verifies `VillageActuator.java` source does not contain `restock()` calls. This can be done as a source-file string check without a live world, providing genuine regression protection:

```java
@Test
void villageActuatorDoesNotCallRestock() throws Exception {
    String source = Files.readString(Path.of("src/main/java/com/utdmod/field/VillageActuator.java"));
    assertFalse(source.contains(".restock()"),
        "VillageActuator must not call restock() directly");
}
```

---

## 9. Acceptance Criteria

| Criterion | Status | Evidence |
|-----------|--------|---------|
| Frontier torch stacking prevented | **Met** | Cooldown blocks second placement in same chunk for 6000 ticks (lines 171-173, 195-196) |
| Frontier torch scatter prevented | **Met** | Cooldown is per-chunk regardless of horizontal position |
| Cooldown recorded only on successful placement | **Met** | `recordFrontierPlacement` called only inside `if (changed)` (line 195) |
| Failed placements do not consume cooldown | **Met** | `NO_TARGET` and failed `setBlockState` return before recording |
| `restock()` not called by VillageActuator | **Met** | Grep confirms zero `restock` references in source except Javadoc |
| `SUCCESS` only on actual changes | **Met** (with navigation caveat) | `changed` tracked per branch; breeding-age verified; navigation assumed |
| `NO_CHANGE` excluded from telemetry success counts | **Met** | Line 151 changed to `SUCCESS` only |
| No analysis scripts broken by telemetry change | **Met** | Grep finds no script references to `actuator_success_counts` |
| No substrate equations altered | **Met** | Zero diff on SubstrateState, FieldDerivative, SubstrateTransport, etc. |
| No persistence formats altered | **Met** | ChunkTensionData changes are pre-existing, not part of this patch |
| All tests pass | **Met** | 143 tests, 0 failures, 0 errors |
| Cross-dimension cooldown correctness | **Not met** | Confirmed defect — `ChunkPos` has no dimension |
| Map eviction | **Not met** | No cleanup mechanism |
| Live-world behavioral tests | **Not met** | No test exercises actuators with `ServerWorld` |

---

*End of verification report. No production code or tests were modified.*
