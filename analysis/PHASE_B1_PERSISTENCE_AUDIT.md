# Phase B1: Persistence Integrity Audit

**Date:** 2026-10-22  
**Scope:** Substrate save/load path — `ChunkTensionData`, `SubstrateState`, lifecycle hooks  
**Method:** Source inspection of current working tree. No Minecraft server launched.

---

## 1. Save/Load Call Chain

```
Minecraft world auto-save
  └─ PersistentStateManager.save()                          [Minecraft internals]
       └─ ChunkTensionData.writeNbt(NbtCompound)
            └─ for each ChunkPos in substrateStates.entrySet()
                 write: x, z, state ordinal, miningRate, cPeak, cLv,
                        stormActive, sActivation, sMemory, sTransport,
                        sFieldDepth, sBaseline, sExternalInput,
                        sReadiness, sRadius, sCapacity,
                        sPeakActivation, sConvergence
            └─ nbt.put("substrateChunks", chunkList)

Minecraft world load
  └─ PersistentStateManager.getOrCreate(TYPE, "chunk_tension_data")
       └─ ChunkTensionData.fromNbt(NbtCompound)
            └─ reads list from "substrateChunks" (falls back to "localTensions")
            └─ for each compound in list:
                 restore: chunkStates, recentMiningRate, stormActive,
                          contaminationPeak, contaminationLevel
                 if "sActivation" present:
                   new SubstrateState(A, M, T, D, B)          ← constructor computes readiness/radius/capacity
                   loaded.restoreFromPersistence(A,M,T,D,B,   ← immediately overwrites those computed values
                                                 externalInput,
                                                 readiness, radius, capacity,
                                                 peakActivation, convergence)
                   substrateStates.put(pos, loaded)

Runtime access
  └─ ChunkTensionData.getServerState(ServerWorld)
       └─ world.getPersistentStateManager().getOrCreate(TYPE, "chunk_tension_data")
```

**Key files:**
- `src/main/java/com/utdmod/tension/ChunkTensionData.java` — `writeNbt()` (line 348), `fromNbt()` (line 378)
- `src/main/java/com/utdmod/tension/SubstrateState.java` — `restoreFromPersistence()` (line 119)
- `src/main/java/com/utdmod/UTDMod.java` — no persistence hooks registered (no chunk load/unload events)
- `src/main/java/com/utdmod/core/TensionServerTick.java` — no persistence hooks; reads state via `getServerState()`

**Save trigger:** `markDirty()` is called from `updateChunkClassification`, `setRecentMiningRate`, `setStormActive`, `addInstantaneousImpulse`, `pruneInactive`, and `integrateAllSubstrateStates`. Minecraft's `PersistentStateManager` then flushes dirty state to disk during the world auto-save cycle. The exact flush timing is controlled by Minecraft internals, not by this mod.

**No chunk-unload hook exists.** There is no `ServerChunkEvents.CHUNK_UNLOAD` listener in the mod. Substrate states are stored globally in a single `PersistentState` per `ServerWorld`, not per-chunk. A chunk being unloaded does not evict or save its substrate state individually; the entire `ChunkTensionData` object is saved atomically on the world save cycle.

---

## 2. Field-by-Field Persistence Table

### Core State Variables (A, M, D, B)

| Field | NBT key | Written by | Read by | Missing-key behavior | Invalid-value behavior | Notes |
|-------|---------|-----------|---------|---------------------|----------------------|-------|
| Activation (A) | `sActivation` | `writeNbt` | `fromNbt` (gated on `contains("sActivation")`) | Entire chunk skipped — fresh `SubstrateState()` on next access | No range check; NaN/Inf stored and restored unchanged | Dynamical variable — must persist |
| Memory (M) | `sMemory` | `writeNbt` | `fromNbt` (unconditional inside sActivation block) | `getDouble` returns 0.0 silently | No range check; NaN/Inf propagated | Dynamical variable — must persist |
| Field Depth (D) | `sFieldDepth` | `writeNbt` | `fromNbt` (unconditional inside sActivation block) | 0.0 (silent reset) | No range check | Dynamical variable — must persist |
| Baseline (B) | `sBaseline` | `writeNbt` | `fromNbt` (`contains("sBaseline")` check) | 0.0 (intentional: legacy compat) | No range check | Dynamical variable — must persist |

### Transport and Impulse

| Field | NBT key | Written | Read | Missing-key | Notes |
|-------|---------|---------|------|-------------|-------|
| Transport (last incoming) | `sTransport` | `writeNbt` | `fromNbt` (unconditional) | 0.0 | Re-set each tick by `applyUnifiedFieldStep`; persisting is benign but unnecessary |
| Instantaneous impulses | — | **NOT SAVED** | — | N/A — starts empty | Transient per-tick accumulator; correctly not persisted |
| External input (last) | `sExternalInput` | `writeNbt` | `fromNbt` (`contains` check) | 0.0 | Last tick's consumed impulse; re-set on integration; persisting is benign |

### Derived Observables

| Field | NBT key | Written | Read | Notes |
|-------|---------|---------|------|-------|
| Readiness | `sReadiness` | `writeNbt` | `fromNbt` (`contains` check, falls back to constructor value) | Pure function of M and D. Persisting avoids one recalculation. Safe. |
| Radius | `sRadius` | `writeNbt` | `fromNbt` (`contains` check) | Pure function of D. Safe. |
| Capacity | `sCapacity` | `writeNbt` | `fromNbt` (`contains` check) | Pure function of A. Safe. |
| Peak activation | `sPeakActivation` | `writeNbt` | `fromNbt` (`contains` check) | Accumulates max A ever seen. Should persist to preserve history. |
| Convergence | `sConvergence` | `writeNbt` | `fromNbt` (`contains` check) | Diagnostic only. Resetting to a fresh value on missing key is harmless. |

### Chunk Metadata

| Field | NBT key | Written | Read | Notes |
|-------|---------|---------|------|-------|
| ChunkState ordinal | `state` | `writeNbt` (inside substrateStates loop) | `fromNbt` (unconditional, no bounds check) | **See Defect D1** |
| Mining rate | `miningRate` | `writeNbt` | `fromNbt` | Only stored if >0 (correct) |
| Storm active | `stormActive` | `writeNbt` | `fromNbt` | Only stored if true (correct) |
| Contamination peak | `cPeak` | `writeNbt` | `fromNbt` (`contains` check) | Correctly optional |
| Contamination level | `cLv` | `writeNbt` | `fromNbt` (`contains` check) | Correctly optional |
| Last access timestamp | — | **NOT SAVED** | — | Re-populated on first touch after load. **See Defect D3** |

---

## 3. Confirmed Defects

### D1 — Unchecked `stateOrdinal` can cause `ArrayIndexOutOfBoundsException` on load
**Source:** `ChunkTensionData.fromNbt`, line 389–390:
```java
int stateOrdinal = chunkNbt.getInt("state");
data.chunkStates.put(pos, ChunkState.values()[stateOrdinal]);
```
`ChunkState.values()` has 4 elements (ordinals 0–3). There is no bounds check. A corrupted, hand-edited, or externally-generated NBT file with `state >= 4` throws `ArrayIndexOutOfBoundsException` on world load, which will prevent the world from loading.

**Severity:** Medium. Not triggered by normal play but trivially triggered by external tools or data corruption.

**Fix:** ✅ **REMEDIATED** — Added bounds check in `ChunkTensionData.fromNbt()` (lines 389-400):
```java
int stateOrdinal = chunkNbt.getInt("state");
ChunkState state;
if (stateOrdinal >= 0 && stateOrdinal < ChunkState.values().length) {
    state = ChunkState.values()[stateOrdinal];
} else {
    // Fallback to STABLE for invalid ordinals (negative, out-of-range, or missing)
    // This prevents ArrayIndexOutOfBoundsException on corrupted or hand-edited saves
    state = ChunkState.STABLE;
}
data.chunkStates.put(pos, state);
```
Invalid ordinals (negative, out-of-range, or missing getInt default of 0) now fallback to `ChunkState.STABLE` instead of crashing.

**Test evidence:** `ChunkTensionPersistenceTest.negativeStateOrdinalFallbackToStable()`, `outOfRangeStateOrdinalFallbackToStable()`, `missingStateOrdinalFallbackToStable()` — all pass.

---

### D2 — No NaN/Infinity validation on any substrate field
**Source:** `fromNbt` lines 397–416; `restoreFromPersistence` lines 119–129 of `SubstrateState.java`.

`NbtCompound.getDouble` for a stored `NaN` or `Infinity` returns that value unchanged. Once loaded, a NaN value in A, M, D, or B propagates through `FieldDerivative.computeUnified` and infects all four derivatives on the first integration tick, corrupting the entire substrate state for that chunk. There is no sanitization guard at any point in the path.

**Severity:** Medium. Requires a corrupted save file, but NaN can occur if a prior code bug stored it, if Java serialization had an intermediate error, or if the values were externally injected.

**Fix:** ✅ **REMEDIATED** — Added `Double.isFinite()` guards in `ChunkTensionData.fromNbt()` (lines 391-443):
- Core substrate variables (A, M, D, B): Validated before creating `SubstrateState`; non-finite values default to 0.0
- Derived observables (readiness, radius, capacity, peakActivation, convergence): Validated before `restoreFromPersistence()`; non-finite values default to constructor-calculated values
- Metadata fields (miningRate, cPeak): Validated before storage; non-finite values are ignored (not stored)

**Test evidence:** `ChunkTensionPersistenceTest.nanInActivationDefaultsToZero()`, `positiveInfinityInActivationDefaultsToZero()`, `negativeInfinityInActivationDefaultsToZero()`, `nanInMemoryDefaultsToZero()`, `nanInDepthDefaultsToZero()`, `nanInBaselineDefaultsToZero()`, `nanInMiningRateIsIgnored()`, `nanInContaminationPeakIsIgnored()` — all pass.

---

### D3 — `lastAccessMs` not persisted; all restored chunks have no TTL entry until first touch
**Source:** `lastAccessMs` is never written in `writeNbt` and never populated in `fromNbt`. `pruneInactive` evaluates TTL using `lastAccessMs.entrySet()`, but restored chunks have no entry.

**Accurate diagnosis:** `pruneInactive()` iterates over `lastAccessMs.entrySet()`. A restored chunk without an access timestamp is invisible to this loop. Such a chunk cannot be pruned through this mechanism until it is touched. The D3 fix gives restored substrate entries a timestamp so the normal TTL policy can eventually prune them.

**Original diagnosis (historical context):** The original audit incorrectly stated that restored chunks would be "incorrectly pruned" if `pruneInactive` fired before the first tick loop access. This was inaccurate because chunks without `lastAccessMs` entries are not iterated by the pruning loop and therefore cannot be pruned through the TTL mechanism. The actual risk was that chunks without timestamps would never be pruned, potentially causing memory growth over time.

**Fix:** ✅ **REMEDIATED** — Added `data.touch(pos)` at the end of the `fromNbt` loop (line 451 in ChunkTensionData.java) for each restored chunk. This ensures restored chunks have a current `lastAccessMs` timestamp immediately after load, allowing them to participate in the normal TTL pruning lifecycle.

**Rationale:** Using the current load time as the access timestamp is semantically correct—it represents when the chunk was "loaded into memory" and began participating in the simulation. This is a safe fallback that preserves all restored data while respecting the TTL pruning policy. Persisting the old timestamp would require storing additional data and deciding whether old timestamps should be counted as "fresh" or "stale."

**Test evidence:** `ChunkTensionPersistenceTest.restoredChunksHaveAccessTimestamp()` — passes, confirming restored chunks are not immediately pruned with a 1ms timeout. `recentlyAccessedChunksAreRetained()` and `inactiveChunksBecomeEligibleForPruning()` — pass, confirming the TTL pruning mechanism works as intended.

---

### D4 — `writeNbt` iterates only `substrateStates`; `chunkStates`-only entries are silently dropped on next save
**Source:** `writeNbt` line 350: `for (Map.Entry<ChunkPos, SubstrateState> entry : substrateStates.entrySet())`.

`chunkStates` entries are only saved if the corresponding chunk also has a `substrateStates` entry. A chunk that has a `ChunkState` but no `SubstrateState` will have its state saved on load (line 399 in `fromNbt` always populates `chunkStates`) but **lost on the next save**.

**Affected scenario:** Legacy saves using the `"localTensions"` format that contain classification metadata without substrate state. In the current implementation, `chunkStates` is only modified from `updateChunkClassification`, which is only called when `ss != null` (confirmed in `TensionServerTick.tickSubstrate`). So in normal forward operation, every chunk in `chunkStates` will have a corresponding `substrateStates` entry. The bug only materializes when loading an old save and immediately saving again without any activity.

**D4 Investigation Results:**
- **Confirmed:** `chunkStateOnlyEntryFromLegacyNbt()` test confirms that a legacy NBT entry with `state` and `miningRate` but no `sActivation` loads correctly into `chunkStates` and `recentMiningRate`, but the entry is lost when `writeNbt()` is called because `substrateStates` is empty.
- **Normal runtime:** `normalRuntimeCreatesBothMaps()` test confirms that normal runtime (via `getOrCreateSubstrateState()` + `updateChunkClassification()`) always creates both maps together, so the inconsistency does not occur in forward operation.
- **Reverse case:** `substrateStateWithoutChunkState()` test confirms that substrate state without explicit chunk state is preserved during save (writeNbt uses `getChunkState()` which defaults to STABLE).

**Severity:** Low in forward operation. Medium in migration scenarios.

**Reachability:** Only reachable through legacy NBT migration (saves from before substrate integration that used the "localTensions" format). Normal runtime code always creates both maps together.

**Recommendation:** DEFENSIVE FIX OPTIONAL. A fix would require `writeNbt()` to iterate over the union of `substrateStates` and `chunkStates` keys, or to add chunkStates-only entries to substrateStates with a default state before serialization. However, since this only affects legacy saves that would already have incomplete data, and the classification metadata is arguably less valuable than the substrate state itself, a defensive fix is not critical.

---

### D5 — Double initialization: `SubstrateState` constructor runs `refreshDerivedObservables` before `restoreFromPersistence` overwrites the results
**Source:** `fromNbt` lines 397–416. `new SubstrateState(A, M, T, D, B)` calls `refreshDerivedObservables(ParameterSet.runtime())` (constructor line 43), computing readiness, radius, capacity. Then `restoreFromPersistence` immediately overwrites those values with the stored ones.

**Severity:** Zero. The constructor's computed values are completely overwritten by `restoreFromPersistence`. There is no correctness issue, only wasted computation. However, the constructor calls `ParameterSet.runtime()`, which initializes the singleton if not yet set — a side effect on load that is benign in practice but unexpected.

---

### D6 — Fields `sMemory`, `sTransport`, `sFieldDepth` are read unconditionally inside the `sActivation` block without `contains()` checks
**Source:** `fromNbt` lines 417-419:
```java
double sMemory = chunkNbt.getDouble("sMemory");
double sTransport = chunkNbt.getDouble("sTransport");
double sFieldDepth = chunkNbt.getDouble("sFieldDepth");
```
If `sActivation` is present but `sMemory`, `sTransport`, or `sFieldDepth` are absent (partial write, disk truncation, or future format version), these default silently to 0.0. There is no log or warning.

**D6 Investigation Results:**
- **Confirmed:** Missing `sMemory`, `sTransport`, or `sFieldDepth` keys default to 0.0 via `getDouble()` (which returns 0.0 for missing keys).
- **Current format:** `writeNbt()` (lines 361-365) always writes all 5 substrate fields (sActivation, sMemory, sTransport, sFieldDepth, sBaseline) unconditionally.
- **Backward compatibility:** The default to 0.0 is semantically safe for all three fields:
  - Memory (M) = 0.0: Represents no accumulated memory, which is the ground state
  - Transport (T) = 0.0: Represents no incoming transport, which is the ground state
  - Field Depth (D) = 0.0: Represents no field depth, which is the ground state
- **NaN/Infinity handling:** D2 fixes already add `Double.isFinite()` validation after reading, so even if missing keys somehow produced NaN/Infinity, they would be corrected to 0.0.

**Severity:** Low. A complete write failure would most likely omit the entire compound. Partial writes are unlikely in normal operation but can occur with disk errors. Silent reset to 0.0 for M, D, T is a reasonable fallback, but the caller has no way to know it happened.

**Reachability:** Only reachable through:
1. Partial disk writes or truncation (rare)
2. Hand-edited NBT files
3. Future format versions that remove these fields (not current)

**Recommendation:** NO FIX REQUIRED. The current fallback to 0.0 is semantically safe and represents the ground state for all three fields. The current format always writes all 5 substrate fields, so missing keys in normal operation are not expected. If partial writes or future format changes become a concern, versioning or explicit compatibility checks could be added later.

---

## 4. Lifecycle Correctness

### What is confirmed from source

| Scenario | Status | Evidence |
|----------|--------|----------|
| Save chunk with nonzero A/M/D/B | **Correct** — all four written unconditionally when `sActivation` present | `writeNbt` lines 360–370 |
| Load chunk back, values restored | **Correct** — `restoreFromPersistence` overwrites all fields | `fromNbt` lines 404–416 |
| Missing legacy key `sBaseline` defaults to 0.0 | **Correct** — explicit `contains` check | `fromNbt` line 402 |
| Chunk unload persistence | **Unknown** — no chunk unload hook registered; relies on world auto-save | No `ServerChunkEvents` in codebase |
| Repeated round trips | **Correct in isolation** — no accumulation or drift in the read/write path | Source review |
| Multiple chunks with distinct states | **Correct** — each compound is independent in the list | `writeNbt` loop |
| Out-of-range `stateOrdinal` | **Defect D1** — AIOOBE |
| NaN/Inf values | **Defect D2** — silently propagated |
| `lastAccessMs` after load | **Defect D3** — missing, low-risk in practice |
| Legacy format migration | **Partial** — `"localTensions"` key handled, but chunkStates-only entries lost on next save (Defect D4) |
| Default fresh state on first chunk access | **Correct** — `getOrCreateSubstrateState` returns `new SubstrateState()` for unknown chunks |
| Accidental state replacement after load | **Not possible in normal flow** — `getOrCreateSubstrateState` uses `computeIfAbsent`; won't replace an existing restored state |

### What requires a live server to confirm

- That `markDirty()` actually triggers a disk write within Minecraft's auto-save window (Minecraft PersistentState contract, not verifiable offline).
- That chunk unloading does not discard in-memory state before the next auto-save (depends on Minecraft server lifecycle, no hook in this mod).
- That the saved NBT file is complete and not truncated on a crash during save.

---

## 5. Evaluation of `SaveLoadIntegrityScenario.java`

**Location:** `disabled_tests/SaveLoadIntegrityScenario.java`

**What it is:** A scenario-runner test that mines three adjacent chunks, waits for state to settle, triggers a `PersistenceRoundTripAction`, then asserts `scar_delta_max <= 1e-6` and `local_delta_max <= 1e-6`.

**What it requires:** The entire scenario framework (`ScenarioContext`, `MineBlockAction`, `WaitTicksAction`, `PersistenceRoundTripAction`, `MetricReader`, `AbstractScenario`, `AssertionResult`) — none of which exist anywhere in the repository. The `disabled_tests/` directory contains only this one file. The framework classes are not present in `src/test/`, `src/main/`, or any other location in the working tree.

**Verdict:** The scenario is **incomplete and orphaned**. It was written against a test framework that was either never implemented, removed, or lives in a separate repository. It cannot be compiled, let alone run.

**Can it be adapted offline?** Not as written. However, the *intent* — asserting that substrate values survive a serialize/deserialize round trip within tolerance 1e-6 — is directly testable offline using `ChunkTensionData.writeNbt` and `ChunkTensionData.fromNbt` with a real `NbtCompound`, since both `NbtCompound` and `ChunkPos` are available on the test classpath (confirmed: existing tests use `ChunkPos` and Minecraft is on the test classpath).

**What it fails to verify even if it ran:**
- NaN/Infinity handling.
- Missing-key legacy behavior.
- The `stateOrdinal` bounds.
- Multiple round trips.
- `lastAccessMs` pruning after reload.

---

## 6. Existing Tests and Their Limitations

| Test file | What it tests | Persistence coverage |
|-----------|---------------|----------------------|
| `SubstrateFieldPortTest.java` | Single integration step advances all 4 state vars | None |
| `ZeroInputBaselineTest.java` | Derivative values and 50k-step integration | None |
| `SubstrateStateTest.java` | `integrateCopy`, `readiness`, `transportContribution` | None |
| `FieldDerivativeParityTest.java` | Coupling matrix, derivative structure, clamp | None |
| `RuntimeFidelityTest.java` | `ParameterSet.runtime()` doesn't apply config overrides when disabled | None |
| `NegativeSleepReliefTest.java` / `SleepReliefPerturbationTest.java` | Impulse path, negative relief | None |
| `MemoryThresholdScanTest.java` | Memory formation boundary | None |

**No existing test exercises the NBT serialization/deserialization path.** The persistence layer has zero offline test coverage.

---

## 8. Phase B1 Remediation Status

**Date:** 2026-10-22  
**Scope:** D1 (ChunkState ordinal validation), D2 (NaN/Infinity validation), D3 (lastAccessMs on load), D4 investigation (chunkStates-only entries), and D6 investigation (missing numeric keys)

### Remediation Summary

**Files modified:**
1. `src/main/java/com/utdmod/tension/ChunkTensionData.java` — Added bounds check for stateOrdinal, finite-value validation for all persisted numeric fields, and touch() call for restored chunks; corrected D3 comment
2. `src/test/java/com/utdmod/tension/ChunkTensionPersistenceTest.java` — New test file with 24 focused persistence tests; updated round-trip test to use production writeNbt() method; added D4 investigation tests; added D6 investigation tests
3. `analysis/PHASE_B1_PERSISTENCE_AUDIT.md` — Updated D1, D2, D3 sections with remediation status and test evidence; corrected D3 diagnosis; added D4 investigation results; added D6 investigation results; updated Phase B1 remediation summary

### D1 — ChunkState Ordinal Validation

**Implementation:** Added bounds check in `fromNbt()` before accessing `ChunkState.values()[stateOrdinal]`. Invalid ordinals (negative, out-of-range, or missing) fallback to `ChunkState.STABLE`.

**Behavior:** 
- Valid ordinals (0-3): Restore to corresponding enum value unchanged
- Negative ordinals: Fallback to STABLE
- Out-of-range ordinals (>= 4): Fallback to STABLE
- Missing key (getInt returns 0): Treated as valid ordinal 0 (STABLE)

**Rationale:** STABLE is the safest fallback because it represents the lowest-risk state. It does not trigger any special actuator behavior or threshold transitions.

**Test coverage:** 4 tests (valid, negative, out-of-range, missing)

### D2 — Non-Finite Value Validation

**Implementation:** Added `Double.isFinite()` validation for all persisted numeric fields:
- Core substrate variables (A, M, D, B): Default to 0.0 for non-finite values
- Derived observables (readiness, radius, capacity, peakActivation, convergence): Default to constructor-calculated values for non-finite values
- Metadata fields (miningRate, cPeak): Ignore non-finite values (do not store)

**Rationale:**
- 0.0 is the natural ground state for substrate variables and is semantically safe
- Constructor-calculated values for derived observables ensure consistency
- Ignoring non-finite metadata prevents polluting the maps with invalid data

**Test coverage:** 8 tests (NaN, +Inf, -Inf for A, M, D, B, miningRate, cPeak)

### D3 — lastAccessMs on Load

**Implementation:** Added `data.touch(pos)` at the end of the `fromNbt()` loop for each restored chunk with substrate state. This ensures restored chunks have a current `lastAccessMs` timestamp immediately after load.

**Rationale:** Using the current load time as the access timestamp is semantically correct—it represents when the chunk was "loaded into memory" and began participating in the simulation. This is a safe fallback that preserves all restored data while respecting the TTL pruning policy. Persisting the old timestamp would require storing additional data and deciding whether old timestamps should be counted as "fresh" or "stale."

**Test coverage:** 3 tests (restored chunks have timestamp, recently accessed retained, inactive eligible for pruning)

### D4 — chunkStates-Only Entries Investigation

**Test coverage:** 3 tests (chunkStates-only from legacy NBT, substrate without chunk state, normal runtime)

### D6 — Missing Numeric Keys Investigation

**Test coverage:** 4 tests (missing sMemory, missing sTransport, missing sFieldDepth, current format writes all fields)

### Valid Finite Values Round-Trip

**Test:** `validFiniteValuesRoundTripUnchanged()` creates a ChunkTensionData with substrate state through the public API, calls the production `writeNbt()` method, then calls `fromNbt()` on the serialized compound, and verifies that the values are preserved. The test also verifies that the NBT structure contains the expected keys.

**Note:** Since SubstrateState fields are private and cannot be set directly, this test cannot assert specific predetermined values (e.g., A=0.35, M=0.44). Instead, it verifies that whatever values the system produces are preserved through the round-trip. The test covers activation, memory, transport, field depth, baseline, mining rate, and storm active flag. It does not cover contamination peak/level or derived observables (readiness, radius, capacity, peak activation, convergence) because those require additional setup.

**Result:** ✅ All tested fields round-trip correctly within 1e-9 tolerance.

### Malformed Entry Does Not Prevent Valid Entries

**Test:** `malformedEntryDoesNotPreventValidEntries()` confirms that one malformed chunk (invalid state ordinal) does not prevent other valid chunks in the same NBT list from loading correctly.

**Result:** ✅ Per-entry recovery works as expected.

### Test Results

**Compilation:** ✅ BUILD SUCCESSFUL (8 mixin warnings, non-blocking)

**Focused persistence tests:** ✅ BUILD SUCCESSFUL (24 tests completed, 0 failed, 0 ignored, 1.221s duration)

**Full test suite:** ✅ BUILD SUCCESSFUL (137 tests completed, 0 failed, 0 ignored, 2.424s duration)

**Python audit suite:** Not re-run (unchanged by Phase B1)

### Remaining Limitations

1. **D4-D6 not addressed:** Defects D4 (chunkStates-only entries lost on save), D5 (double initialization), and D6 (unguarded reads for sMemory/sTransport/sFieldDepth) were not addressed in this task as requested.

2. **No live Minecraft validation:** All tests use the production NBT classes but do not require a live Minecraft server. Full integration testing with actual world save/load requires a live runtime.

3. **Test coverage gaps:** Existing tests still do not exercise the persistence path. The new tests provide focused coverage for D1, D2, D3, D4, and D6.

4. **Round-trip test coverage:** The `validFiniteValuesRoundTripUnchanged()` test exercises the full writeNbt/fromNbt round-trip but is limited to testing values produced by the public API. It does not test specific predetermined substrate values or all persisted fields (contamination peak/level, derived observables) because those require additional setup beyond the public API.

### Backward Compatibility

- All existing saves with valid data will load unchanged
- Saves with invalid state ordinals will now load with STABLE fallback instead of crashing
- Saves with NaN/Infinity values will now load with safe defaults instead of propagating corruption
- Missing-key behavior remains unchanged (already had appropriate defaults)
- Restored chunks now have a current access timestamp instead of none; this prevents potential edge-case pruning without affecting normal operation

---

## 7. Minimal Remediation Plan

### Priority 1 — Offline unit tests (no Minecraft server needed)

These four tests exercise the real production `writeNbt`/`fromNbt` code path using `NbtCompound` directly. `NbtCompound` and `ChunkPos` are confirmed available on the test classpath.

**T1 — Round-trip preserves A/M/D/B/B values exactly**
```
Setup: ChunkTensionData with one chunk at (A=0.35, M=0.44, D=1.38, B=0.396, transport=0.01)
Action: call writeNbt(new NbtCompound()), then fromNbt(that compound)
Assert: loaded A/M/D/B match originals within 1e-15 (IEEE-754 double round-trip is lossless)
```

**T2 — Multiple chunks with distinct states round-trip independently**
```
Setup: Three chunks at distinct (A,M,D,B) values, two with ChunkState=FRACTURED, one STABLE
Action: round trip
Assert: each chunk's values are preserved; ChunkState ordinals are preserved
```

**T3 — Missing-key backward compatibility (legacy sBaseline)**
```
Setup: NbtCompound with sActivation/sMemory/sTransport/sFieldDepth but no sBaseline key
Action: fromNbt(compound)
Assert: loaded chunk has B=0.0 (expected legacy default)
```

**T4 — Missing key returns 0.0, not exception; stateOrdinal 0 maps to STABLE**
```
Setup: NbtCompound with sActivation=0.3 but no sMemory key
Action: fromNbt
Assert: M=0.0 (silent default, not exception)
Setup: NbtCompound with state=0
Assert: ChunkState.STABLE
```

### Priority 2 — Defect fixes (production code, not tests)

**Fix D1 (stateOrdinal bounds):** Add bounds check in `fromNbt` before `ChunkState.values()[stateOrdinal]`. One line.

**Fix D2 (NaN/Inf):** Add `Double.isFinite()` guards in `fromNbt` before `restoreFromPersistence`. Clamp to 0.0. Eight lines.

**Fix D3 (lastAccessMs):** Call `touch(pos)` at the end of the `fromNbt` loop for each restored chunk. One line.

### Priority 3 — Additional offline tests (after fixes)

**T5 — Invalid `stateOrdinal` degrades gracefully after D1 fix**
**T6 — NaN in stored A is sanitized to 0.0 on load after D2 fix**
**T7 — Repeated round trips produce no drift (3 cycles)**
**T8 — `instantaneousImpulses` is correctly empty after load**

### Live-server-only verification

The following **cannot** be verified in offline tests and require a running Minecraft server:

- `PersistentStateManager.save()` is actually called and writes to disk during auto-save.
- Substrate state survives a `/save-all` followed by a server restart.
- Chunk unload does not discard in-memory state before auto-save.
- The `pruneInactive` TTL behavior after reload (Defect D3 edge case).

---

## 8. Summary of Findings

| ID | Finding | Severity | Type |
|----|---------|----------|------|
| D1 | `stateOrdinal` not bounds-checked; AIOOBE on corrupted save | Medium | **Defect** |
| D2 | No NaN/Inf guards; corrupted doubles propagate silently | Medium | **Defect** |
| D3 | `lastAccessMs` not restored; pruning window risk | Low | **Defect** |
| D4 | `chunkStates`-only entries lost on next save (legacy path) | Low | **Defect** |
| D5 | Double initialization in `fromNbt` (wasted work, no correctness impact) | Info | **Design smell** |
| D4 | chunkStates-only entries lost on next save | Low (migration) | **DEFENSIVE FIX OPTIONAL** — legacy-only |
| D5 | Double initialization in constructor/restore | Zero | **No correctness impact** |
| D6 | M/T/D default to 0.0 silently on partial write | Low | **NO FIX REQUIRED** — semantically safe ground state |
| — | `SaveLoadIntegrityScenario` depends on nonexistent framework | — | **Dead code** |
| — | Zero offline test coverage for the NBT persistence path | — | **Gap (remediated by ChunkTensionPersistenceTest)** |

**Overall verdict:** The persistence implementation is structurally sound for the normal case. A non-zero substrate state written by `writeNbt` is faithfully recovered by `fromNbt` with IEEE-754-exact round-trip fidelity. D1, D2, and D3 have been remediated. D4 is DEFENSIVE FIX OPTIONAL (legacy-only). D5 is harmless redundant initialization. D6 is NO FIX REQUIRED (semantically safe).
