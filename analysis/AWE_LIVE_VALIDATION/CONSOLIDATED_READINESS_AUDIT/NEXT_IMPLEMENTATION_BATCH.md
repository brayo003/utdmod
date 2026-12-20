# NEXT_IMPLEMENTATION_BATCH.md
## UTD Consolidated Readiness Audit — Next Implementation Batch

**Audit date:** 2026-12-17  
**Branch:** `defect-correction-baseline` @ `316fbff`, working tree  
**D1 implementation:** present in working tree; uncommitted

This document defines the smallest coherent batch that closes the highest-priority confirmed issues. It addresses the work needed to reach a live-validated release candidate.

---

## Guiding constraint

Decision D1 (`TerrainMutationSafety` durable-wear arbitration) is **already implemented and must be preserved exactly as-is**. The batch below starts from that baseline.

---

## Batch NBX-1 — Commit, build, and deploy the correction set

### NBX-1.1 — Git commit of the working tree

**Purpose:** Freeze the A+B+D1 correction set so that the release candidate JAR has a known, reproducible commit basis.

**Files to commit (already modified in working tree):**

| File | Change |
|------|--------|
| `src/main/java/com/utdmod/ecology/SuccessionModel.java` | Decision A: physical `dt`; Decision B: latency predicate removed |
| `src/test/java/com/utdmod/ecology/SuccessionModelTest.java` | Updated to physical-time semantics |
| `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java` | Decision B: latency stale reference removed |

**Files to stage (currently untracked):**

| File | Contents |
|------|----------|
| `src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java` | 5 regression tests pinning A/B/C |
| `src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java` | 8 D1 arbitration tests |
| `src/main/java/com/utdmod/core/TerrainMutationSafety.java` | Decision D1: `isRoadClaimedAt`, `isRestorationAllowed`, guard in `restoreGroundToGrass` |

**Suggested commit message:**
```
fix(ecology): Decision A/B/C/D1 — physical timestep, latency retirement, durable-wear arbitration

Decision A: SuccessionModel.update uses dt = dtTicks / TICKS_PER_SECOND (physical seconds).
Decision B: Removes inert recoveryLatencyTicks/recoveryQualified/disturbanceFreeTicks dead code.
Decision C: No model change — acceptance criteria established; physical dt resolves blind spot.
Decision D1: TerrainMutationSafety.restoreGroundToGrass yields to SpatialTrafficLedger.durableWear.
  Adds isRoadClaimedAt / isRestorationAllowed predicates; claim self-expires as wear decays.
  8 new TerrainWearArbitrationTest unit tests; 5 new DecisionClosureSuccessionTest regression tests.
  1,672 tests / 0 failures.
```

**Regression tests:** Full suite (`./gradlew test`) must pass: 1,672 tests, 0 failures, 0 errors.

**Expected effect on existing behavior:** Decision A shifts `dt` from 4× physical elapsed time to 1×. This reduces the effective step size from ~0.316 s (old 4× at 20TPS, 16-tick cadence) to ~0.8 s physical — which is the design calibration. All existing tests are updated to this semantics. Decision B removes dead code with zero runtime impact. Decision D1 makes ecological restoration yield to active durable-wear claims, eliminating terrain toggling. No other behavior changes.

**Live acceptance criteria for this step:** `git log --oneline -1` shows the new commit; `./gradlew build` succeeds; `sha256sum build/libs/utdmod-*.jar` produces a fresh, documented hash.

**Dependencies:** None. This is the first step in the batch.

---

### NBX-1.2 — Build release candidate JAR

**Files:** `build/libs/utdmod-*.jar` (output of `./gradlew build`)

**Required implementation:**
- Run `./gradlew build` from the repository root.
- Verify: test report shows 1,672/0, `BUILD SUCCESSFUL`.
- Record `sha256sum build/libs/utdmod-*.jar` (the RC hash).
- Save a copy under `analysis/AWE_LIVE_VALIDATION/CONSOLIDATED_READINESS_AUDIT/RC_JAR_SHA256.txt`.

**Regression tests:** Test suite already run as part of build. No additional tests.

**Dependencies:** NBX-1.1 (commit required so provenance manifest embeds the right commit hash).

**Expected effect:** Produces the artifact used for all subsequent live scenarios.

---

## Batch NBX-2 — New regression tests for identified coverage gaps

This batch is independent of NBX-1 and can run in parallel. All items are new test files; no production source is modified.

### NBX-2.1 — `RegionPersistentStateMultiRegionTest` (D-01)

**File:** `src/test/java/com/utdmod/region/RegionPersistentStateMultiRegionTest.java`

**Required implementation:**
1. Construct 3 `RegionPersistentState` instances with distinct identities, each holding a non-trivial `SuccessionState`, `RegionHistory`, and `LocalEcologyState` for 2 chunks.
2. Serialize all 3 to separate `CompoundTag` instances and deserialize back.
3. Assert all field values survive the round-trip for all 3 regions simultaneously.
4. Assert no cross-region contamination (region A's succession state is not visible in region B).

**Regression tests:** The new test class itself; run `./gradlew test --tests "*RegionPersistentStateMultiRegionTest"`.

**Dependencies:** None.

**Expected effect:** Adds test coverage only. No production code change. Existing passing tests unchanged.

**Live acceptance criteria:** N/A (headless test only). All new assertions pass.

---

### NBX-2.2 — `DisturbanceBusPendingRestartTest` (D-04)

**File:** `src/test/java/com/utdmod/disturbance/DisturbanceBusPendingRestartTest.java`

**Required implementation:**
1. Create a `DisturbanceBus` with 3 pending packets queued but not consumed.
2. Serialize the bus to NBT via `RegionPersistentState`, deserialize into a fresh state.
3. Call `replayPending()` on the deserialized bus with a fake consumer.
4. Assert all 3 packets are delivered to the consumer in insertion order.
5. Assert the bus is empty after replay.

**Regression tests:** `./gradlew test --tests "*DisturbanceBusPendingRestartTest"`.

**Dependencies:** None.

**Expected effect:** Adds test coverage only. Verifies the NBT round-trip + replay path works correctly.

---

### NBX-2.3 — `RegionSplitMergeBusDeliveryTest` (D-02)

**File:** `src/test/java/com/utdmod/region/RegionSplitMergeBusDeliveryTest.java`

**Required implementation:**
1. Create a region with identity `I1` spanning chunks `(0,0)` and `(1,0)`.
2. Enqueue a pending packet addressed to chunk `(0,0)`.
3. Simulate a split: region `I1` splits into `I2` (chunk `(0,0)`) and `I3` (chunk `(1,0)`).
4. Confirm that the pending packet addressed to `(0,0)` is delivered to the new region `I2`, not lost or delivered to `I3`.
5. Assert no cross-region packet contamination.

**Regression tests:** `./gradlew test --tests "*RegionSplitMergeBusDeliveryTest"`.

**Dependencies:** None.

**Expected effect:** Adds test coverage. If a defect is found in split/merge bus delivery, it must be fixed before this test can pass — escalate immediately.

---

## Batch summary

| Item | Type | Files | Required for release | Pre-live or post-live |
|------|------|-------|---------------------|-----------------------|
| NBX-1.1 | Commit | 6 source/test files | YES — blocker | Before live run |
| NBX-1.2 | Build | JAR artifact | YES — blocker | Before live run |
| NBX-2.1 | Test (additive) | 1 new test class | MEDIUM (coverage gap) | Can be before or after |
| NBX-2.2 | Test (additive) | 1 new test class | MEDIUM (coverage gap) | Can be before or after |
| NBX-2.3 | Test (additive) | 1 new test class | MEDIUM (possible defect) | Recommend before freeze |

**Items not in this batch (deferred):**
- B-01 mob conditioning config: operational change, not a code change — handled during live run setup.
- B-02 scheduler telemetry: observability improvement, not a correctness fix.
- D-03 dimension isolation test, D-05 scheduler metrics test: low-priority coverage gaps.
- E-01/E-02 endurance: requires separate criteria-definition step first.
