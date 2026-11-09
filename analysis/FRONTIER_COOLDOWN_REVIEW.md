# Independent Review — Dimension-Aware Frontier Cooldown and Cleanup

**Date:** 2026-10-23  
**Scope:** Review of Devin's latest changes to `SettlementStructureActuator.java` and `SettlementStructureActuatorTest.java`.  
**Method:** Source inspection, test execution with `./gradlew cleanTest test`, XML result parsing. No files modified.

---

## 1. Cleanup Time Correctness — FAIL

### 1.1 The defect

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, lines 97–99 (cleanup call) and lines 101–109 (cleanup method)

The cleanup is triggered from `actuate()` at lines 97–99:

```java
long currentTick = world.getTime();
if (currentTick % FRONTIER_COOLDOWN_TICKS == 0) {
    cleanupExpiredCooldowns(currentTick);
}
```

`cleanupExpiredCooldowns` (lines 101–109) iterates **every** entry in `frontierCooldowns` and compares each entry's stored timestamp against the supplied `currentTick`:

```java
static int cleanupExpiredCooldowns(long currentTick) {
    int removed = 0;
    var iterator = frontierCooldowns.entrySet().iterator();
    while (iterator.hasNext()) {
        var entry = iterator.next();
        if (currentTick - entry.getValue() > CLEANUP_THRESHOLD_TICKS) {
            iterator.remove();
            removed++;
        }
    }
    return removed;
}
```

The map keys are dimension-aware (`"minecraft:overworld:10,5"`, `"minecraft:the_nether:10,5"`, etc.), and cooldown checks and recordings use each dimension's own `world.getTime()`. **But cleanup does not discriminate by dimension.** When the Overworld triggers cleanup at Overworld tick 6000, it iterates all Nether entries too, comparing their Nether-recorded timestamps against the Overworld tick.

### 1.2 Can timestamps from different dimensions be compared safely?

**No.** Each Minecraft dimension has an independent `world.getTime()` counter. They start at 0 and increment independently. There is no guarantee they are synchronized.

- A Nether entry recorded at Nether tick 1000 and an Overworld cleanup at Overworld tick 15000 would compute `15000 - 1000 = 14000 > 12000`, and the Nether entry would be prematurely evicted even though only 1000 Nether ticks have elapsed.

- Conversely, if the Nether is ahead (Nether tick 20000) and the Overworld triggers cleanup at Overworld tick 5000, the computation `5000 - 20000 = -15000`, which is not `> 12000`, so the Nether entry survives — but this is accidental, not by design.

### 1.3 Can cleanup be triggered in one dimension while removing entries belonging to another?

**Yes.** `TensionServerTick.tickSubstrate()` (line 194) iterates `for (ServerWorld sw : server.getWorlds())` and calls `FieldActuatorRegistry.actuateAll(sw, interpretation)` per world. The Overworld is typically iterated first. When Overworld tick 6000 triggers cleanup, all Nether entries are also scanned and potentially removed using the Overworld tick as the reference.

### 1.4 Can `/time set`, world-time reset, or different dimension clocks cause premature eviction or delayed cleanup?

**Yes — all three:**

- **`/time set` in one dimension:** Minecraft 1.20.4's `setTimeOfDay` modifies `world.getTime()`. If Overworld time is set forward, Nether entries could be prematurely evicted. If set backward, cleanup is delayed (negative difference is not `> 12000`).

- **Different dimension clocks:** Overworld and Nether tick independently. Overworld might be at tick 20000 while Nether is at tick 5000 (if fewer players have been in the Nether). An Overworld cleanup at tick 20000 would evict Nether entries recorded at Nether tick 5000 (`20000 - 5000 = 15000 > 12000`), even though only 5000 ticks passed in the Nether.

- **World-time reset (new world creation):** Not relevant — the static map is not persisted, so a new world starts with an empty map.

### 1.5 Does the dimension-aware key get used during cleanup?

**No.** The cleanup method iterates all entries regardless of their dimension prefix. The dimension-aware key prevents cross-dimension collision during placement checks and recordings, but cleanup ignores the dimension entirely and uses a single tick value from the triggering world.

### 1.6 Severity

**Medium.** Premature eviction of entries from dimensions whose tick counter lags behind the triggering dimension. A player in the Nether at an active frontier would lose their cooldown protection if the Overworld cleanup evicts the Nether entry, potentially allowing torch stacking to resume in the Nether.

### 1.7 Recommended fix (smallest safe correction)

**Option A — Scope cleanup to the current dimension only (recommended):**

Change the method signature to accept a dimension key and filter entries by prefix:

```java
static int cleanupExpiredCooldowns(String dimensionKey, long currentTick) {
    String prefix = dimensionKey + ":";
    int removed = 0;
    var iterator = frontierCooldowns.entrySet().iterator();
    while (iterator.hasNext()) {
        var entry = iterator.next();
        if (entry.getKey().startsWith(prefix) && currentTick - entry.getValue() > CLEANUP_THRESHOLD_TICKS) {
            iterator.remove();
            removed++;
        }
    }
    return removed;
}
```

And update the call site at line 97–99:

```java
String dimensionKey = world.getRegistryKey().toString();
if (currentTick % FRONTIER_COOLDOWN_TICKS == 0) {
    cleanupExpiredCooldowns(dimensionKey, currentTick);
}
```

This is a 4-line change. Each dimension only cleans up its own entries using its own tick counter. No cross-dimension timestamp comparison occurs.

**Option B — Use a server-wide tick source:** Pass `TensionServerTick.getTickCounter()` instead of `world.getTime()`. This is a single server-thread counter that increments once per server tick regardless of dimension. Simpler, but changes the semantics of stored timestamps and would require updating `placeFrontierMarker` to use the same counter for consistency.

---

## 2. Cooldown Behavior — PASS WITH CAVEATS

### 2.1 Is the cooldown independent across dimensions?

**Yes.** The cooldown key is `dimensionKey + ":" + chunkPos.x + "," + chunkPos.z` (line 53, `cooldownKey` method). `placeFrontierMarker` (line 184) uses `world.getRegistryKey().toString()` as the dimension key. An Overworld entry at chunk (0, 0) and a Nether entry at chunk (0, 0) have different keys and do not interfere.

Verified by test `canPlaceFrontierMarker_differentDimension_returnsTrue` — records a placement in `"minecraft:overworld"` at chunk (0,0), then confirms `"minecraft:the_nether"` at the same chunk is still eligible.

### 2.2 Do failed placements not consume the cooldown?

**Yes.** `recordFrontierPlacement` is called only at line 199, inside `if (changed)`. If `findSurface` returns null (`NO_TARGET`), if the surface is occupied (`NO_TARGET`), or if `setBlockState` is a no-op (`NO_CHANGE`), the method returns before reaching the recording call.

### 2.3 Do successful placements consume the cooldown?

**Yes.** When `setBlockState` changes the block (`changed == true`), `recordFrontierPlacement` is called at line 199.

### 2.4 Do expired entries become eligible for placement again?

**Yes** — through two paths:
1. If the entry is still in the map, `canPlaceFrontierMarker` checks `currentTick - lastPlacement >= FRONTIER_COOLDOWN_TICKS` (line 61), which returns `true` after 6000 ticks.
2. If cleanup has removed the entry, `get` returns `null`, which also returns `true`.

Both paths correctly allow placement.

### 2.5 Concurrency concerns

**No issue for single-threaded execution.** The Minecraft server tick runs on a single thread. `actuate()` is called from `TensionServerTick.tickSubstrate()` on the server thread. There is no concurrent access to `frontierCooldowns` during normal gameplay.

The cleanup iterator is safe — it uses `entrySet().iterator()` with `iterator.remove()`, the correct pattern for removing entries during iteration. No `ConcurrentModificationException` risk since the map is not accessed from other threads.

**Hypothetical risk:** If a mod or mixin introduces multithreaded actuator calls, the static `HashMap` would be unsafe. Not a current concern.

### 2.6 Can cleanup safely mutate the map during normal actuator execution?

**Yes.** Cleanup runs in `actuate()` at lines 97–99 before any placement logic. `placeFrontierMarker` is called later at line 123. Both are on the same thread, so cleanup completes before any placement check. The iterator-based removal is safe.

### 2.7 Verdict

**PASS WITH CAVEATS.** The cooldown is dimension-independent, correctly consumed only on success, and properly expired. The caveat is the cleanup cross-dimension timestamp comparison defect (Section 1), which can cause premature eviction of entries from slower-ticking dimensions. The cooldown logic itself is correct; the cleanup mechanism is the problem.

---

## 3. Test Results — PASS

### 3.1 Execution

**Command:** `./gradlew cleanTest test`  
**Result:** BUILD SUCCESSFUL in 6s

### 3.2 Exact counts from XML files

Parsed with Python `xml.etree.ElementTree`:

| # | Test Class | Tests | Failures | Errors |
|---|-----------|-------|----------|--------|
| 1 | `RegionEcologyManagerTest` | 2 | 0 | 0 |
| 2 | `ExperimentLoggerTest` | 11 | 0 | 0 |
| 3 | `ResourceRegenerationActuatorTest` | 5 | 0 | 0 |
| 4 | `SettlementStructureActuatorTest` | 23 | 0 | 0 |
| 5 | `VillageActuatorTest` | 4 | 0 | 0 |
| 6 | `InterpretationEngineTest` | 4 | 0 | 0 |
| 7 | `SpatialBehaviorHelperTest` | 3 | 0 | 0 |
| 8 | `NegativeSleepReliefTest` | 9 | 0 | 0 |
| 9 | `SleepReliefPerturbationTest` | 7 | 0 | 0 |
| 10 | `ResearchPlayerDeterminismTest` | 5 | 0 | 0 |
| 11 | `ChunkTensionPersistenceTest` | 24 | 0 | 0 |
| 12 | `FieldDepthDynamicsTest` | 5 | 0 | 0 |
| 13 | `FieldDerivativeParityTest` | 6 | 0 | 0 |
| 14 | `MemoryThresholdScanTest` | 14 | 0 | 0 |
| 15 | `RuntimeFidelityTest` | 2 | 0 | 0 |
| 16 | `SubstrateFieldPortTest` | 1 | 0 | 0 |
| 17 | `SubstrateStateTest` | 3 | 0 | 0 |
| 18 | `TensionThresholdsTest` | 13 | 0 | 0 |
| 19 | `ZeroInputBaselineTest` | 5 | 0 | 0 |

**Total: 146 tests, 0 failures, 0 errors across 19 XML files.**

### 3.3 Reconciliation with previous counts

| Run | Total tests | SettlementStructureActuatorTest | Notes |
|-----|------------|--------------------------------|-------|
| Previous verification | 143 | 20 | 5 cooldown tests, 0 cleanup tests, 0 cross-dimension test |
| This run | 146 | 23 | 5 cooldown + 1 cross-dimension + 2 cleanup = 8 cooldown-related tests |

The increase from 143 to 146 is explained by 3 new tests in `SettlementStructureActuatorTest`:
- `canPlaceFrontierMarker_differentDimension_returnsTrue`
- `cleanupExpiredCooldowns_removesOldEntries`
- `cleanupExpiredCooldowns_preservesRecentEntries`

The question references a report claiming 131 tests with class counts summing to 132. No such report exists in my output. My previous run reported 143 tests (verified at that time), and this run reports 146 tests (verified by XML parsing). The 131-test figure cannot be investigated because it was not produced by me and is not present in any file I created.

### 3.4 Test quality assessment

The 8 cooldown-related tests are genuinely behavioral:

| Test | What it verifies | Verdict |
|------|-----------------|---------|
| `canPlaceFrontierMarker_noPriorPlacement_returnsTrue` | First placement allowed | **Real test** |
| `canPlaceFrontierMarker_withinCooldown_returnsFalse` | Blocked within 6000 ticks | **Real test** |
| `canPlaceFrontierMarker_afterCooldown_returnsTrue` | Allowed after 6000 ticks | **Real test** |
| `canPlaceFrontierMarker_differentChunk_returnsTrue` | Different chunks independent | **Real test** |
| `canPlaceFrontierMarker_differentDimension_returnsTrue` | Different dimensions independent | **Real test** |
| `recordFrontierPlacement_updatesCooldown` | Recording blocks placement | **Real test** |
| `cleanupExpiredCooldowns_removesOldEntries` | Cleanup removes expired | **Real test** |
| `cleanupExpiredCooldowns_preservesRecentEntries` | Cleanup preserves recent | **Real test** |

**Not tested:**
- `placeFrontierMarker` through the full `actuate()` path (requires live `ServerWorld`)
- That `actuate()` actually calls `cleanupExpiredCooldowns` at the right interval
- That cleanup does not prematurely evict cross-dimension entries (the Section 1 defect)
- Any `VillageActuator` behavior with live villagers (`d2_correction_vanillaRestockPreserved` is still documentation-only)

---

## 4. Research Scope Protection — PASS

### 4.1 Files with zero diff

Verified by `git diff --stat` — the following files have **no changes** in the working tree:

| File | Purpose |
|------|---------|
| `SubstrateState.java` | Substrate field integration |
| `FieldDerivative.java` | Derivative computation |
| `SubstrateTransport.java` | Transport calculation |
| `CouplingMatrix.java` | Coupling parameters |
| `SpatialStencil.java` | Neighbor stencil |
| `SubstrateObservationModel.java` | Tension observation |
| `FieldActuatorRegistry.java` | Registry loop |
| `FieldActuator.java` | Actuator interface |
| `MobBehaviorActuator.java` | Mob behavior |
| `WeatherActuator.java` | Weather stub |
| `ParticleVisualActuator.java` | Particles |
| `ExperimentTelemetry.java` | Experiment infrastructure |
| `ActuatorOutcome.java` | Outcome enum |

### 4.2 Pre-existing changes (not part of this patch)

These modified files are pre-existing uncommitted work unrelated to the actuator fix:
`TensionThresholds.java` (new), `ChunkTensionData.java`, `Region.java`, `TensionServerTick.java`, `RegionManager.java`, `RegionDiagnosticsManager.java`, `DiagnosticLogs.java`, `TensionSerpentEntity.java`, `TensionWraithEntity.java`, `TensionEvents.java`, `ResearchObserver.java`, `ResearchPerturbationBridge.java`, `StormManager.java`, `ParameterSet.java`

### 4.3 Files changed by this latest patch

| File | Change |
|------|--------|
| `src/main/java/com/utdmod/field/SettlementStructureActuator.java` | Dimension-aware cooldown key (`String` instead of `ChunkPos`), cleanup method, cleanup call in `actuate()` |
| `src/test/java/com/utdmod/field/SettlementStructureActuatorTest.java` | 3 new tests: cross-dimension independence, cleanup removes expired, cleanup preserves recent |

### 4.4 Verdict

**PASS.** No substrate equations, integration parameters, transport behavior, persistence formats, or single-perturbation 11-chunk experiment code was changed. All uncommitted work is preserved.

---

## 5. Summary of Verdicts

| Section | Verdict | Key Finding |
|---------|---------|-------------|
| 1. Cleanup time correctness | **FAIL** | Cleanup compares all entries (including other dimensions) against one dimension's `world.getTime()`. Premature eviction of slower-ticking dimensions' entries. |
| 2. Cooldown behavior | **PASS WITH CAVEATS** | Cooldown is dimension-independent, correctly consumed on success, properly expired. Caveat: cleanup defect can evict valid entries. |
| 3. Test results | **PASS** | 146 tests, 0 failures, 0 errors. Verified by XML parsing. 3 new tests are genuinely behavioral. |
| 4. Research scope | **PASS** | No substrate, transport, persistence, or experiment code changed. |

---

## 6. Confirmed Defects

### CONFIRMED-1: Cross-dimension timestamp comparison in cleanup (MEDIUM)

**File:** `src/main/java/com/utdmod/field/SettlementStructureActuator.java`, lines 97–99 (call site), lines 101–109 (method)

`cleanupExpiredCooldowns(long currentTick)` iterates all entries in `frontierCooldowns` and compares each entry's timestamp against the supplied `currentTick`. Since entries are recorded using each dimension's own `world.getTime()`, and cleanup is triggered from `actuate()` using the current world's `world.getTime()`, entries from a different dimension are compared against the wrong tick counter.

**Scenario:** Overworld at tick 20000 triggers cleanup. A Nether entry was recorded at Nether tick 5000. Cleanup computes `20000 - 5000 = 15000 > 12000` and evicts the Nether entry. But only 5000 Nether ticks have elapsed — the entry should have survived for another 7000 Nether ticks. This prematurely removes cooldown protection in the Nether, potentially allowing torch stacking to resume.

**Severity:** Medium — can cause the original torch stacking defect to recur in non-Overworld dimensions.

**Fix:** Scope cleanup to only the current dimension's entries (Section 1.7, Option A). This is a 4-line change: add `String dimensionKey` parameter, filter by `entry.getKey().startsWith(dimensionKey + ":")`, update the call site.

---

## 7. Unverified Risks (Require Live Testing)

| Risk | What needs live testing | Source inspection says |
|------|------------------------|----------------------|
| Cooldown prevents torch stacking in live world | Place torches in expanding territory over 30+ minutes | Cooldown logic correct; `findSurface` behavior confirmed by code reading |
| Cross-dimension cleanup eviction in practice | Play in Overworld and Nether simultaneously with active frontier expansion | Code analysis confirms the defect |
| `/time set` interaction | Run `/time set` in one dimension, observe cleanup in another | Code analysis confirms mismatched tick comparison |

---

## 8. Minimum Changes Needed

### Priority 1: Fix cross-dimension cleanup timestamp comparison (MEDIUM)

**In `SettlementStructureActuator.java`:**

Line 97–99, change:
```java
if (currentTick % FRONTIER_COOLDOWN_TICKS == 0) {
    cleanupExpiredCooldowns(currentTick);
}
```
to:
```java
String dimensionKey = world.getRegistryKey().toString();
if (currentTick % FRONTIER_COOLDOWN_TICKS == 0) {
    cleanupExpiredCooldowns(dimensionKey, currentTick);
}
```

Lines 101–109, change method signature and add prefix filter:
```java
static int cleanupExpiredCooldowns(String dimensionKey, long currentTick) {
    String prefix = dimensionKey + ":";
    int removed = 0;
    var iterator = frontierCooldowns.entrySet().iterator();
    while (iterator.hasNext()) {
        var entry = iterator.next();
        if (entry.getKey().startsWith(prefix) && currentTick - entry.getValue() > CLEANUP_THRESHOLD_TICKS) {
            iterator.remove();
            removed++;
        }
    }
    return removed;
}
```

Update the 2 cleanup tests to pass a dimension key argument.

### Priority 2: Add test for cross-dimension cleanup safety (LOW)

```java
@Test
void cleanupExpiredCooldowns_doesNotEvictOtherDimension() {
    ChunkPos chunkPos = new ChunkPos(0, 0);
    SettlementStructureActuator.recordFrontierPlacement("minecraft:the_nether", chunkPos, 1000L);
    int removed = SettlementStructureActuator.cleanupExpiredCooldowns("minecraft:overworld", 15000L);
    assertEquals(0, removed, "Cleanup must not evict entries from another dimension");
}
```

---

## 9. Acceptance Criteria

| Criterion | Status | Evidence |
|-----------|--------|---------|
| Cooldown independent across dimensions | **Met** | Dimension-aware key (line 53), test `canPlaceFrontierMarker_differentDimension_returnsTrue` |
| Failed placements do not consume cooldown | **Met** | `recordFrontierPlacement` only in `if (changed)` (line 199) |
| Successful placements consume cooldown | **Met** | `recordFrontierPlacement` at line 199 |
| Expired entries become eligible | **Met** | `canPlaceFrontierMarker` returns true after 6000 ticks (line 61) |
| Map growth bounded | **Met** | `cleanupExpiredCooldowns` removes entries older than 12000 ticks |
| Cleanup does not prematurely evict cross-dimension entries | **Not met** | Confirmed defect — cleanup compares all entries against one dimension's tick |
| No substrate equations altered | **Met** | Zero diff on all substrate/transport/persistence files |
| All tests pass | **Met** | 146 tests, 0 failures, 0 errors |

---

*End of review. No production code or tests were modified.*
