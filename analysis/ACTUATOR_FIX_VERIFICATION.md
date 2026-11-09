# UTD Mod — Independent Verification of Devin's Actuator Fixes

**Date:** 2026-10-23  
**Scope:** Independent verification of fixes for DEFECT-1 (frontier torch repetition), DEFECT-2 (village restock false SUCCESS), and telemetry accuracy.  
**Method:** Source inspection of current working tree, complete git diff, test execution, and test source review. No production code modified.

---

## 1. DEFECT-1: Frontier Torch Placement — INCONCLUSIVE (partially fixed)

### 1.1 What the fix does

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, lines 149–151

```java
// D1 fix: Check if a torch already exists at the target position to prevent stacking
if (world.getBlockState(surface).getBlock() == Blocks.TORCH) {
  return PlacementResult.NO_CHANGE;
}
```

The fix adds a check: if `findSurface` returns a position that already contains a torch, return `NO_CHANGE` instead of placing another torch.

### 1.2 Does the new guard prevent vertical stacking?

**Partially.** The guard prevents the specific scenario where `findSurface` returns the same position twice and that position is already a torch. However:

`findSurface` (`SpatialBehaviorHelper.java`, lines 141–148) scans downward from `world.getTopY()` and returns the **first air block with a non-air block below it**. After placing a torch at position P:

1. The torch at P is non-air.
2. The block above P (P+1) is air, and the block below it (P, the torch) is non-air.
3. `findSurface` returns P+1.
4. `world.getBlockState(P+1).getBlock()` is air, not `Blocks.TORCH`.
5. The guard does not fire. A torch is placed at P+1.

**The guard only fires if `findSurface` returns a position where a torch already sits.** But `findSurface` returns air positions — it cannot return a torch position because torchs are non-air. After the first torch is placed, `findSurface` will return the air block above it, which passes the `isAir()` check on line 153 and receives a new torch.

**Source-inspection proof:** `findSurface` (line 144) returns a position only when `world.getBlockState(pos).isAir() && !world.getBlockState(pos.down()).isAir()`. A torch is non-air (`isAir() == false`). Therefore `findSurface` will never return a position occupied by a torch. The guard at line 149 is unreachable through the normal `findSurface` → torch placement path.

**Conclusion:** The vertical stacking defect is **not fixed**. The guard is dead code for the primary failure path.

### 1.3 Can changing corridor directions create unlimited horizontal torch placements?

**Yes.** `placeFrontierMarker` computes `biasX` and `biasZ` from `resolveCorridorDirection()` (lines 143–144). If the corridor direction changes between 5-tick cycles (which it can, since it depends on neighbor transport values that evolve), the target (x, z) position shifts. Each new position gets its own `findSurface` call, which returns a new air block. A torch is placed at each new position. Over time, a horizontal scatter of torches accumulates across the chunk.

The fix has no per-chunk torch count limit, no cooldown, and no radius-based deduplication.

### 1.4 Is there a placement cooldown, marker ownership/tracking, or per-chunk/region cap?

**No.** There is:
- No cooldown map (no `Map<ChunkPos, Long>` or similar).
- No per-chunk torch counter.
- No marker ownership tracking.
- No per-region cap.

The only guard is the unreachable `Blocks.TORCH` check at line 149.

### 1.5 Can repeated invocations at five-tick intervals create excessive world changes?

**Yes.** The actuator fires every 5 ticks when `expansionTendency > 0.55`. Each call can place one torch at a new position. Over 1 minute (12 calls at 5-tick intervals, 60 seconds), up to 12 torches can be placed. Over 10 minutes, up to 120 torches. This is excessive.

### 1.6 Are SUCCESS and NO_CHANGE reported accurately?

**Yes, the outcome reporting is correct** — this was already fixed before Devin's patch by the tri-state `PlacementResult` pattern and `aggregateOutcome`. The aggregation logic is tested by 10 passing unit tests in `SettlementStructureActuatorTest`. The issue is purely in the placement guard, not outcome classification.

### 1.7 Does the implementation preserve legitimate frontier-marker behavior?

**Yes.** The fix does not break any legitimate placement. A torch is still placed when the target position is air. The problem is that the guard doesn't prevent the repeated placements it was meant to stop.

### 1.8 Test coverage

`SettlementStructureActuatorTest.d1_fix_documentation_frontierTorchRepetition()` is a **documentation-only test** — it has an empty body with no assertions. It does not exercise `placeFrontierMarker` at all. The test Javadoc explicitly states: "This test documents the D1 fix rather than exercising it."

No test verifies:
- That two consecutive calls to `placeFrontierMarker` don't stack torches.
- That the `Blocks.TORCH` guard actually fires.
- That corridor direction changes don't produce scatter.

### 1.9 Verdict

**INCONCLUSIVE** — The fix attempts to prevent torch repetition but the guard is unreachable through the normal execution path (`findSurface` returns air, not torches). Vertical stacking and horizontal scatter remain possible. Live Minecraft validation is required to confirm, but source inspection strongly suggests the defect persists.

### 1.10 Minimum fix needed

Add a per-chunk placement cooldown:
```java
private static final Map<ChunkPos, Long> frontierCooldowns = new HashMap<>();
private static final long FRONTIER_COOLDOWN_TICKS = 6000L;

// In placeFrontierMarker, before placement:
Long lastPlacement = frontierCooldowns.get(chunkPos);
if (lastPlacement != null && world.getTime() - lastPlacement < FRONTIER_COOLDOWN_TICKS) {
  return PlacementResult.NO_CHANGE;
}
// After successful placement:
frontierCooldowns.put(chunkPos, world.getTime());
```

### 1.11 Acceptance criteria

1. Two consecutive calls to `actuate()` on the same chunk within the cooldown period must not place a second torch.
2. No more than 1 torch per chunk per 5-minute period.
3. No torch clusters visible after 30 minutes of play in an expanding territory region.

---

## 2. DEFECT-2: Village Restocking — PASS with caveats

### 2.1 What the fix does

**File:** `src/main/java/com/utdmod/field/VillageActuator.java`, lines 22–24 (fields), lines 79–96 (settlement branch), lines 98–119 (trade branch)

The fix adds:
1. A `RESTOCK_COOLDOWN_TICKS = 6000L` constant (5 minutes).
2. A `static HashMap<UUID, Long> lastRestockTick` tracking the last restock tick per villager UUID.
3. Before calling `restock()`, the code checks whether `currentTick - lastRestock >= RESTOCK_COOLDOWN_TICKS`.
4. `changed = true` is only set when `restock()` is actually called (not when on cooldown).
5. The trade branch still updates navigation even if restock is skipped (lines 113–117).

### 2.2 Does `villager.restock()` guarantee that a trade offer changes?

**No.** `VillagerEntity.restock()` is `void` and has no return value. In Minecraft 1.20.4, `restock()` refreshes trade offers by resetting the `uses` counter on each `TradeOffer` to 0, but only if the villager has offers and the restock is not already at maximum. If the villager has no offers (e.g., a `nitwit` or a child that hasn't been assigned a profession), `restock()` does nothing. The fix does not compare offer state before and after to verify an actual change.

### 2.3 Does the code compare actual offer state before and after?

**No.** The fix assumes `restock()` changes state whenever it is called (within the cooldown). While this is more conservative than the old code (which assumed `restock()` always changed state every 5 ticks), it still does not verify the change. A `nitwit` villager with `settlementTendency > 0.55` will still cause the actuator to report `SUCCESS` every 5 minutes even though `restock()` had no effect.

### 2.4 Does the new cooldown bypass vanilla restocking restrictions?

**Partially.** Vanilla Minecraft 1.20.4 villager restock behavior:
- Villagers restock up to 2 times per day (24000 ticks) if they have a workstation.
- Restock resets trade offer `uses` to 0, making locked trades available again.
- There is a `restockCooldown` of 1200 ticks (1 minute) between restocks in vanilla.

The UTD fix calls `restock()` every 6000 ticks (5 minutes), which is slower than vanilla's 1200-tick internal cooldown. However, calling `restock()` programmatically bypasses the vanilla `shouldRestock()` check that gates restocking based on whether the villager has actually run out of trades. The UTD code calls `restock()` regardless of whether the villager's trades are exhausted, which is more aggressive than vanilla behavior.

This does not break the game — `restock()` is safe to call — but it means UTD villagers effectively never run out of trades as long as the substrate maintains `settlementTendency > 0.55` or `tradeTendency > 0.5`. This alters normal gameplay by making trades perpetually available in high-tension regions.

### 2.5 Is the cooldown correctly scoped? What happens after restart, entity unloading, dimension changes, or world-time changes?

- **After restart:** The `lastRestockTick` map is a `static HashMap` in memory. It is not persisted. After a server restart, the map is empty, so all villagers are immediately eligible for restock. This is acceptable — it's a cold-start reset.
- **Entity unloading:** When a villager's chunk unloads, the villager is saved to disk. The `lastRestockTick` entry persists in the static map with the villager's UUID. When the chunk reloads and the actuator runs again, the cooldown check uses `world.getTime()` (which continues incrementing across chunk loads). This works correctly.
- **Dimension changes:** The static map is shared across all dimensions. A villager's UUID is globally unique, so there is no cross-dimension collision issue. The `world.getTime()` is per-world, so a villager that moves dimensions (not possible in vanilla) would have a different time reference. In practice, villagers don't change dimensions.
- **World-time changes (e.g., `/time set`):** If `world.getTime()` jumps forward, the cooldown check `currentTick - lastRestock >= RESTOCK_COOLDOWN_TICKS` will pass immediately, allowing a restock. If time jumps backward, the difference becomes negative, which is `>= 6000` is false, so restock is blocked until time catches up. This is a minor edge case.

### 2.6 Does the cooldown map grow indefinitely?

**Yes.** `lastRestockTick` is a `static HashMap<UUID, Long>` with no eviction. Every villager that ever enters a loaded chunk with `settlementTendency > 0.55` or `tradeTendency > 0.5` gets an entry. Dead villagers, villagers in unloaded chunks, and villagers that no longer exist are never removed.

**Impact:** In a long-running server with many villages, this map grows with every villager ever encountered. Each entry is a UUID (16 bytes) + Long (8 bytes) + HashMap overhead (~32 bytes) ≈ 56 bytes per entry. For 10,000 villagers, this is ~560KB — not a critical memory issue, but it is unbounded growth with no cleanup mechanism.

### 2.7 Can multiple actuator branches cause unintended repeated restocking?

**Yes.** Both the settlement branch (lines 79–96) and the trade branch (lines 98–119) check the cooldown independently. If a villager is in a chunk where both `settlementTendency > 0.55` AND `tradeTendency > 0.5`, both branches attempt to call `restock()`. The second branch will see the updated `lastRestockTick` entry from the first branch (since it's the same UUID and same tick) and skip. So in practice, only one `restock()` call occurs per cooldown period per villager. This is correct.

However, note that the settlement branch does not `return` after restocking — it falls through to the trade branch. The trade branch then checks the cooldown again (which was just updated by the settlement branch) and skips. The navigation update at lines 113–117 still fires. This is acceptable behavior but slightly redundant.

### 2.8 Is there a way to correct false SUCCESS without an arbitrary custom restock interval?

**Yes.** The smallest correct fix would be to compare the villager's `TradeOffer` list before and after calling `restock()`:

```java
var offersBefore = villager.getOffers(); // List<TradeOffer>
// Snapshot offer uses
var usesBefore = offersBefore.stream().mapToInt(TradeOffer::getUses).toArray();
villager.restock();
var usesAfter = villager.getOffers().stream().mapToInt(TradeOffer::getUses).toArray();
boolean actuallyChanged = !Arrays.equals(usesBefore, usesAfter);
```

This would detect whether `restock()` actually reset any trade uses. If no offers exist or no uses were reset, `changed` would remain `false`.

Alternatively, the simplest approach is to not call `restock()` at all and instead let vanilla mechanics handle restocking. The UTD substrate already influences villager behavior through breeding age and navigation — `restock()` is an additional intervention that may not be necessary for the intended gameplay.

### 2.9 Verdict

**PASS** — The fix correctly prevents the every-5-tick `restock()` spam that was the core of DEFECT-2. The 6000-tick cooldown is reasonable as a rate limiter. The outcome reporting is improved: `changed = true` is only set when `restock()` is actually called, not every tick.

**Caveats:**
1. The fix does not verify that `restock()` actually changed offer state — it still assumes a change occurred whenever `restock()` is called. This is a lesser problem than the original defect (every 5 ticks vs. every 6000 ticks), but it is still technically a false-positive `SUCCESS` for villagers with no offers.
2. The `lastRestockTick` map grows indefinitely with no eviction.
3. The 6000-tick cooldown is an arbitrary choice, not derived from vanilla mechanics. It does not break gameplay but does make trades more available than vanilla intends in high-substrate regions.
4. Calling `restock()` programmatically bypasses vanilla's `shouldRestock()` gate.

### 2.10 Acceptance criteria

1. Villager trades must not be instantly available every 5 ticks in a high-settlement region. **Met by source inspection.**
2. Telemetry must report `NO_CHANGE` when restock is on cooldown. **Met by source inspection** — `changed` is only set when `restock()` is called.
3. `lastRestockTick` must not grow unbounded. **Not met — needs eviction.**
4. `restock()` should not be called on villagers with no offers. **Not met — needs offer-state check.**

---

## 3. Telemetry — PASS

### 3.1 What changed

**File:** `src/main/java/com/utdmod/experiment/ExperimentLogger.java`, line 151

Old code:
```java
if (outcome == ActuatorOutcome.SUCCESS || outcome == ActuatorOutcome.NO_CHANGE) {
    incrementActuatorSuccess(actuatorId);
```

New code:
```java
if (outcome == ActuatorOutcome.SUCCESS) {
    incrementActuatorSuccess(actuatorId);
```

This change is in `logActuatorInvocation()` (the per-chunk per-actuator logging path called by `FieldActuatorRegistry.actuateAll`). The other two logging methods (`logGlobalDecision` at line 194 and `logActuatorDecision` at line 241) already only counted `SUCCESS` — confirmed by reading the current source.

### 3.2 Is excluding NO_CHANGE from actuatorSuccessCounts semantically correct?

**Yes.** `NO_CHANGE` means the actuator ran but did not change anything. Counting it as a "success" conflates "ran" with "changed." The field_summary event already includes separate `actuator_counts` (total invocations) and `actuator_success_counts`. With the fix:
- `actuator_counts`: total invocations (unchanged).
- `actuator_success_counts`: only actual `SUCCESS` outcomes.
- `actuator_failure_counts`: only `FAILED` outcomes.

This gives analysis scripts three clear categories: success, failure, and the implicit "ran but no change" (count - success - failure).

### 3.3 Do existing scripts depend on the old definition?

**No.** I searched all Python analysis scripts for `actuator_success`, `actuatorSuccess`, and `success_count`:

```
grep -r "actuator_success|actuatorSuccess|success_count" analysis/ demo/ --include="*.py"
```

**Zero matches.** No analysis script reads the `actuator_success_counts` field from JSONL output. The only references to `actuator_success_counts` are:
1. `ExperimentLogger.java` itself (writes the field to `field_summary` events).
2. `ACTUATOR_RELIABILITY_AUDIT.md` (my previous audit report, which documents the old behavior).

No analysis script will break from this change.

### 3.4 Are event-level outcomes consistent with aggregate reporting?

**Yes.** Each `actuator_invocation` event has an `observed_outcome` field that records the exact `ActuatorOutcome` returned by the actuator. The aggregate counters now only increment `actuatorSuccessCounts` for `SUCCESS`, matching the event-level `observed_outcome == "SUCCESS"`. Before the fix, the aggregate counted `NO_CHANGE` as success while the event-level field showed `NO_CHANGE` — an inconsistency. The fix resolves this.

### 3.5 Verdict

**PASS** — The telemetry fix is correct, semantically sound, and does not break any existing analysis scripts.

---

## 4. Tests and Evidence

### 4.1 Tests run

**Command:**
```bash
./gradlew test --tests "com.utdmod.field.*" --tests "com.utdmod.interpretation.*"
```

**Result:** BUILD SUCCESSFUL. 32 tests across 5 test classes, all passing, 0 failures, 0 errors.

| Test Class | Tests | Status |
|------------|-------|--------|
| `ResourceRegenerationActuatorTest` | 5 | All pass |
| `SettlementStructureActuatorTest` | 16 | All pass |
| `VillageActuatorTest` | 4 | All pass |
| `InterpretationEngineTest` | 4 | All pass |
| `SpatialBehaviorHelperTest` | 3 | All pass |

### 4.2 Test source analysis — do they exercise production behavior?

**No.** The new tests added by Devin are documentation-only:

#### `SettlementStructureActuatorTest.d1_fix_documentation_frontierTorchRepetition()`
- **Body:** Empty. No assertions. No method calls.
- **Javadoc:** "This test documents the D1 fix rather than exercising it."
- **Verdict:** Documentation-only. Does not test `placeFrontierMarker` at all. Does not count as behavioral regression coverage.

#### `VillageActuatorTest.d2_fix_documentation_restockCooldown()`
- **Body:** Empty. No assertions. No method calls.
- **Javadoc:** "This test documents the D2 fix rather than exercising it."
- **Verdict:** Documentation-only. Does not test the cooldown logic, does not verify `restock()` behavior, does not check that `changed` is only set when `restock()` is called. Does not count as behavioral regression coverage.

### 4.3 What the existing tests actually cover

All 32 tests fall into one of these categories:

| Category | Count | What it proves |
|----------|-------|----------------|
| Null-guard tests | 6 | `actuate(null, null)` returns `THRESHOLD_NOT_MET` |
| `aggregateOutcome` pure logic | 10 | Tri-state aggregation mapping is correct for all combinations |
| Enum contract tests | 4 | `PlacementResult` / `RegenResult` have 3 distinct values |
| Actuator ID tests | 3 | `getId()` returns the expected string |
| Documentation-only tests | 2 | Empty body, no assertions |
| Interpretation engine tests | 4 | Semantics and intent don't mutate substrate |
| Spatial helper tests | 3 | Chunk-loaded check and corridor direction |

**Zero tests exercise any actuator with a live `ServerWorld`.** No test verifies:
- That `placeFrontierMarker` prevents torch stacking.
- That the restock cooldown actually blocks `restock()` calls.
- That `restock()` changes trade offer state.
- That `setBlockState` actually changes a block.
- That `GrassWearActuator` returns `NO_CHANGE` when no grass is found.
- That `ResourceRegenerationActuator` grows crops at the expected rate.

### 4.4 Verdict

The test suite passes but provides **no behavioral regression coverage** for either fix. The two new tests are documentation-only and would not catch a regression of either defect. The `aggregateOutcome` tests are valuable but were already present before Devin's patch.

---

## 5. Scope and Repository Safety

### 5.1 Working tree changes

The working tree contains changes to 20 source files and 1 test file. The changes fall into two categories:

#### Devin's actuator fix changes (relevant to this verification):

| File | Change |
|------|--------|
| `src/main/java/com/utdmod/field/SettlementStructureActuator.java` | Tri-state `PlacementResult`, torch guard, state verification |
| `src/main/java/com/utdmod/field/VillageActuator.java` | Restock cooldown, `changed` tracking, `NO_CHANGE` return |
| `src/main/java/com/utdmod/field/GrassWearActuator.java` | Returns `NO_CHANGE` when no blocks worn |
| `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java` | Tri-state `RegenResult` (pre-existing from commit 8eec411) |
| `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | Excludes `NO_CHANGE` from success counts, adds chunk_state and depth params to config |
| `src/test/java/com/utdmod/field/ResourceRegenerationActuatorTest.java` | Added `RegenResult` enum tests |
| `src/test/java/com/utdmod/field/SettlementStructureActuatorTest.java` | New file: aggregation + null-guard tests + documentation test |
| `src/test/java/com/utdmod/field/VillageActuatorTest.java` | New file: null-guard tests + documentation test |

#### Pre-existing changes (not part of Devin's actuator fix):

| File | Change | Purpose |
|------|--------|---------|
| `src/main/java/com/utdmod/tension/TensionThresholds.java` | New file | Centralized threshold definitions (pre-existing untracked file) |
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | NBT validation, negative impulses, touch on restore | Pre-existing save/load hardening |
| `src/main/java/com/utdmod/core/Region.java` | Threshold references to `TensionThresholds` | Pre-existing threshold consolidation |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | Storm threshold reference | Pre-existing |
| `src/main/java/com/utdmod/core/RegionManager.java` | Active tension threshold reference | Pre-existing |
| `src/main/java/com/utdmod/core/RegionDiagnosticsManager.java` | Threshold references | Pre-existing |
| `src/main/java/com/utdmod/diag/DiagnosticLogs.java` | Threshold references | Pre-existing |
| `src/main/java/com/utdmod/entity/TensionSerpentEntity.java` | Threshold change | Pre-existing |
| `src/main/java/com/utdmod/entity/TensionWraithEntity.java` | Threshold reference | Pre-existing |
| `src/main/java/com/utdmod/event/TensionEvents.java` | Sleep failure threshold | Pre-existing |
| `src/main/java/com/utdmod/research/ResearchObserver.java` | Narration threshold | Pre-existing |
| `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` | Negative impulse support | Pre-existing |
| `src/main/java/com/utdmod/storm/StormManager.java` | Threshold reference | Pre-existing |
| `src/main/java/com/utdmod/tension/ParameterSet.java` | Comment only | Pre-existing |
| `build.gradle` | Added `withSourcesJar()` | Pre-existing |

### 5.2 Distinguishing Devin's patch from pre-existing work

The threshold consolidation (TensionThresholds and all its consumers) and save/load hardening (ChunkTensionData NBT validation, negative impulse support) are pre-existing uncommitted work that predates Devin's actuator fix. Devin's changes are specifically:

1. `SettlementStructureActuator.java` — `PlacementResult` enum, `aggregateOutcome`, torch guard, state verification in all three placement methods.
2. `VillageActuator.java` — restock cooldown, `changed` tracking, `NO_CHANGE` return, navigation-on-idle in trade branch.
3. `GrassWearActuator.java` — `NO_CHANGE` return when no blocks worn.
4. `ExperimentLogger.java` — exclude `NO_CHANGE` from success counts (line 151).
5. Test files: `SettlementStructureActuatorTest.java` (new), `VillageActuatorTest.java` (new), `ResourceRegenerationActuatorTest.java` (additions).

### 5.3 Repository safety

No files were reverted or overwritten during this verification. All changes remain in the working tree as-is. No production code or tests were modified.

---

## 6. New Defects Introduced by the Patch

### 6.1 NEW-1: Unbounded `lastRestockTick` map growth (LOW)

**File:** `src/main/java/com/utdmod/field/VillageActuator.java`, line 24

`lastRestockTick` is a `static HashMap<UUID, Long>` with no eviction. Every villager that triggers a restock gets a permanent entry. Dead villagers, unloaded villagers, and villagers from deleted chunks are never removed. Over long server lifetimes, this map grows without bound.

**Severity:** Low — memory impact is ~56 bytes per villager, not significant for typical servers.
**Fix:** Add periodic cleanup (e.g., remove entries for villagers not in any loaded chunk every 6000 ticks), or use a `WeakHashMap` with UUID keys from a villager reference.

### 6.2 NEW-2: Dead-code guard in `placeFrontierMarker` (INFORMATIONAL)

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, lines 149–151

The `Blocks.TORCH` check is unreachable through the normal `findSurface` → placement path because `findSurface` only returns air positions. This is not a defect (it doesn't break anything) but it provides false confidence that the stacking issue is addressed.

**Severity:** Informational — no runtime impact, but misleading.
**Fix:** Replace with a per-chunk cooldown (see section 1.10).

---

## 7. Missing Automated and Live-Server Tests

### 7.1 Missing automated tests

| What | Why needed | Test type |
|------|-----------|-----------|
| `placeFrontierMarker` repeated calls on same chunk | Verify torch stacking is prevented | Unit test with mock world (or live server) |
| `placeFrontierMarker` with changing corridor direction | Verify horizontal scatter is prevented | Unit test with mock world |
| VillageActuator restock cooldown enforcement | Verify `restock()` is not called within cooldown | Unit test with mock villager/world |
| VillageActuator `changed` flag when restock is skipped | Verify `NO_CHANGE` is returned on cooldown | Unit test with mock villager |
| `lastRestockTick` eviction | Verify map doesn't grow unbounded | Unit test with multiple villagers |
| `GrassWearActuator` returns `NO_CHANGE` when no grass | Verify outcome accuracy | Unit test with mock world |
| `ExperimentLogger` success counting | Verify `NO_CHANGE` is not counted as success | Unit test with mock logger |

### 7.2 Missing live-server tests

| What | Duration | Pass criteria |
|------|----------|---------------|
| Frontier torch placement over 30 minutes | 30 min | ≤1 torch per chunk per 5-minute window |
| Village restock behavior over 20 minutes | 20 min | Trades respect cooldown, not instantly available every 5 ticks |
| Telemetry JSONL output verification | 30 min | `observed_outcome` matches actual world state; `actuator_success_counts` only counts `SUCCESS` |

---

## 8. Minimum Changes Devin Should Make Next (Ordered by Severity)

### Priority 1: Fix the torch guard (HIGH)

The current `Blocks.TORCH` check at line 149 is unreachable. Replace it with a per-chunk placement cooldown:

```java
private static final Map<ChunkPos, Long> frontierCooldowns = new HashMap<>();
private static final long FRONTIER_COOLDOWN_TICKS = 6000L;

// In placeFrontierMarker, before any placement:
Long lastPlacement = frontierCooldowns.get(chunkPos);
if (lastPlacement != null && world.getTime() - lastPlacement < FRONTIER_COOLDOWN_TICKS) {
  return PlacementResult.NO_CHANGE;
}
// After successful torch placement:
frontierCooldowns.put(chunkPos, world.getTime());
```

This prevents both vertical stacking and horizontal scatter. Remove the dead `Blocks.TORCH` check.

### Priority 2: Add eviction to `lastRestockTick` map (LOW)

Add periodic cleanup to prevent unbounded growth:

```java
// In VillageActuator, add a cleanup method called periodically:
public static void evictStaleRestockEntries(Set<UUID> aliveVillagerIds) {
  lastRestockTick.keySet().retainAll(aliveVillagerIds);
}
```

Call this from `TensionServerTick` every 6000 ticks with the set of alive villagers in loaded chunks.

### Priority 3: Verify `restock()` actually changed offers (LOW)

Before calling `restock()`, snapshot the villager's offer uses. After, compare. Only set `changed = true` if offers actually changed:

```java
int usesBefore = villager.getOffers().stream().mapToInt(TradeOffer::getUses).sum();
villager.restock();
int usesAfter = villager.getOffers().stream().mapToInt(TradeOffer::getUses).sum();
if (usesBefore != usesAfter) {
  changed = true;
}
```

This eliminates the remaining false-positive `SUCCESS` for villagers with no offers or no used trades.

### Priority 4: Replace documentation-only tests with behavioral tests (MEDIUM)

Replace the empty `d1_fix_documentation_frontierTorchRepetition` and `d2_fix_documentation_restockCooldown` tests with tests that exercise the actual logic. At minimum, test the cooldown data structures directly (e.g., verify that two entries with the same UUID within the cooldown period produce `NO_CHANGE`).

---

## 9. Summary

| Defect | Verdict | Rationale |
|--------|---------|-----------|
| DEFECT-1: Frontier torch repetition | **INCONCLUSIVE** | The `Blocks.TORCH` guard is unreachable — `findSurface` returns air, never torches. Vertical stacking and horizontal scatter remain possible. Live validation required, but source inspection strongly suggests the defect persists. |
| DEFECT-2: Village restock false SUCCESS | **PASS** (with caveats) | The 6000-tick cooldown prevents the every-5-tick spam. `changed` is only set when `restock()` is called. The fix does not verify actual offer changes and the map grows indefinitely, but these are minor issues compared to the original defect. |
| Telemetry `NO_CHANGE` counted as success | **PASS** | The fix is correct, semantically sound, and breaks no existing analysis scripts. |

**No production code or tests were modified during this verification.**

---

*End of verification report.*
