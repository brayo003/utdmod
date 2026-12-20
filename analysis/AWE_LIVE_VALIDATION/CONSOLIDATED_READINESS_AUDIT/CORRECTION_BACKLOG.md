# CORRECTION_BACKLOG.md
## UTD Consolidated Readiness Audit — Correction Backlog

**Audit date:** 2026-12-17  
**Branch:** `defect-correction-baseline` @ `316fbff`, working tree  
**JAR (current working tree):** `d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`

This document groups all required work identified in `OUTSTANDING_ISSUES_REGISTER.md` by work type. It lists only items that require human action — findings classified NO DEFECT FOUND are not repeated.

---

## A. Confirmed Production Corrections

There are **zero open confirmed production defects** in the current working tree. All four decisions (A, B, C, D1) are implemented and confirmed by the 1,672-test suite. The historical defects that were confirmed production-code issues have been resolved:

| Historical defect | Decision | Status in working tree |
|---|---|---|
| Timestep 4× overcounting in SuccessionModel | A | RESOLVED — `dt = dtTicks / 20.0` |
| Inert recovery-latency dead code | B | RESOLVED — predicate removed |
| Low-rate disturbance blind spot | C | RESOLVED — criteria established; no model change needed |
| DIRT/COARSE_DIRT road-ecology arbitration | D1 | RESOLVED (uncommitted) — `isRestorationAllowed()` guard implemented |

**Action required:** None for production code. The working tree must be committed and the D1 JAR deployed for live validation.

---

## B. Configuration Corrections

### B-01: `mob_conditioning_enabled` — enable for mob-conditioning live validation
- **File:** `src/main/resources/utd-mod-config.properties`, line 109
- **Current value:** `mob_conditioning_enabled=false`
- **Required value:** `mob_conditioning_enabled=true`
- **Scope:** This change must only be applied to the live-validation server configuration, not committed to the default config. The default ships `false` (conservative).
- **Rationale:** Blocks S5-E (attribute conditioning) and S5-F (navigation conditioning) in live campaigns. `MobConditioningService` and all 766 mob-conditioning tests pass; the implementation is complete.
- **Prerequisite:** None. Can be changed independently of any source correction.
- **Risk:** Negligible. The existing implementation is fully tested; enabling in a controlled validation world has no production impact.

### B-02: Scheduler telemetry hook — add lifecycle counter logging (optional)
- **File:** `src/main/java/com/utdmod/scheduler/ProductionEpochScheduler.java` (additive only)
- **Required change:** Emit a `scheduler_lifecycle` JSONL record on epoch commit including `committedSteps`, `backlogDepth`, `maxBacklogDepth`, `abortedEpochs`. Gated by `semanticTelemetryEnabled`.
- **Scope:** Additive telemetry hook; zero behavioral change.
- **Rationale:** Addresses observability gap I-33. Currently no live evidence of epoch commit rates.
- **Prerequisite:** None. Independent of D1 or mob conditioning.
- **Risk:** None. Telemetry hooks are orthogonal to substrate evolution per the architecture.

---

## C. Experimental Protocol Corrections

### C-01: S3-B — mine to SEVERELY_DEGRADED
- **Problem:** Previous runs (utd-2: 5 blocks, utd-3: 0 blocks) did not drive the region past DEGRADED (severity=1). `EXPOSURE_TARGET[1] = 0.06` means ground-exposure fires rarely at severity=1.
- **Required change:** Use `utdserver mineat <cx> <cz> minecraft:oak_log <count>` commands directly (not Baritone) and maintain disturbance until `degradationProgress ≥ 3.0` (SEVERELY_DEGRADED, severity=3) before measuring surface treatment.
- **Acceptance target:** `COARSE_DIRT` appears in census of the disturbed chunk; `visual_exposed > 0` or `visual_thinned > 0` confirmed.

### C-02: S3-C — use accessible stone for mining arm
- **Problem:** The S3-C mining arm targeted `oak_leaves` (no exposed stone at the forest site). This produced MINING disturbance but not `EXPOSE_GRAVEL` treatment because no stone surface exists.
- **Required change:** Pre-select a chunk with accessible stone surface OR clear stone exposure in the target chunk before the run. Mine stone until SEVERELY_DEGRADED. Confirm `GRAVEL` appears in census.
- **Required change (forestry arm):** Use `utdserver mineat` for log removal; do not rely on Baritone in a dense forest. Drive forestry to SEVERELY_DEGRADED and confirm `COARSE_DIRT` (not `GRAVEL`) in census.

### C-03: S3-G — deploy D1 JAR before re-run
- **Problem:** S3-G live validation used the pre-D1 JAR (`f2ac66c2…`). The 8 toggling positions observed across the full session window invalidate the no-toggling criterion.
- **Required change:** Deploy the D1 JAR (`d6050b85…`) or the final release candidate JAR. Run the 5,000-tick S3-G protocol against that artifact. Confirm zero `GROUND_RESTORATION ↔ ROAD_WEAR` position pairs in the full telemetry window.

### C-04: S3-B/S3-C/S3-G — fresh world isolation
- **Problem:** Cross-contamination risk from shared substrate state between scenarios in the Dec 17 run.
- **Required change:** Each corrected scenario re-run must use a separate fresh world. Do not reuse `world_owner_decision_live_20261217` for any corrected run.

---

## D. Missing Integration and Acceptance Tests

### D-01: Multi-region persistence matrix test
- **Coverage gap:** Only single-region persistence tested live. No headless test covers simultaneous persistence of 3+ regions, or a region merge/split across save/reload.
- **Proposed test:** `RegionPersistentStateMultiRegionTest` — create 3 regions, serialize/deserialize all simultaneously, verify all state fields survive round-trip.
- **Files:** `src/test/java/com/utdmod/region/RegionPersistentStateMultiRegionTest.java` (new).
- **Prerequisite:** None.

### D-02: Region split/merge bus delivery test
- **Coverage gap:** `RegionManager` split/merge logic tested in isolation but per-identity cache migration (`historyByRegion`, `successionByRegion`) path is not exercised.
- **Proposed test:** `RegionSplitMergeBusDeliveryTest` — create a region, split it, verify pending bus packets are still delivered to the correct chunks.
- **Files:** `src/test/java/com/utdmod/region/RegionSplitMergeBusDeliveryTest.java` (new).
- **Prerequisite:** None.

### D-03: Second-dimension region isolation test
- **Coverage gap:** UTD code uses `world.getRegistryKey()` for dimension isolation but no test exercises a Nether or End region.
- **Proposed test:** `DimensionIsolationTest` — create two fake worlds with different registry keys; confirm bus packets and region state do not cross dimensions.
- **Files:** `src/test/java/com/utdmod/region/DimensionIsolationTest.java` (new).
- **Prerequisite:** None.

### D-04: Bus pending-delivery restart integration test
- **Coverage gap:** No live or headless test exercises the `DisturbanceBus.replayPending()` path after a simulated server restart mid-epoch.
- **Proposed test:** `DisturbanceBusPendingRestartTest` — serialize bus with pending packets, deserialize, call `replayPending()`, confirm packets are delivered.
- **Files:** `src/test/java/com/utdmod/disturbance/DisturbanceBusPendingRestartTest.java` (new).
- **Prerequisite:** None.

### D-05: Scheduler lifecycle telemetry integration test
- **Coverage gap:** Scheduler lifecycle counters (`committedSteps`, `backlogDepth`, etc.) emit no telemetry and are not asserted after multi-epoch runs.
- **Proposed test:** `SchedulerLifecycleMetricsTest` — run 100 epochs with known work units; assert committed steps, zero aborted epochs, backlog depth consistent.
- **Files:** `src/test/java/com/utdmod/scheduler/SchedulerLifecycleMetricsTest.java` (new).
- **Prerequisite:** B-02 (telemetry hook) if log output is to be asserted; otherwise can test counters directly.

---

## E. Performance and Long-Duration Validation

### E-01: Endurance acceptance criteria definition
- **Gap:** No endurance test has been run. No acceptance criteria are defined (minimum duration, memory growth bound, GC pause budget, region count ceiling).
- **Required work:**
  1. Define acceptance criteria (e.g. 20,000 ticks continuous disturbance, ≤ 5% heap growth per 10,000 ticks, no GC pause > 100 ms, region count stays below configured maximum).
  2. Implement an automated endurance scenario in the existing experiment harness.
  3. Run against the release candidate JAR and record results.
- **Priority:** Medium — required before production deployment, but not a blocker for the correction-batch live validation.

### E-02: O(N) aspect-capture profiling at scale
- **Gap:** `captureAspect()` runs O(9N) per scheduler iteration. At current campaign scale (small N) this is negligible. At large scale it may dominate.
- **Required work:** Profile under 50+ concurrent regions with continuous disturbance; measure wall-clock time per scheduler tick. If > 1 ms per iteration, add a region-budget mechanism.
- **Priority:** Low — no evidence it is a problem at current scale.

---

## Conflict and sequencing summary

| Work item | Depends on | Conflicts with |
|---|---|---|
| B-01 (mob conditioning config) | None | None |
| B-02 (scheduler telemetry hook) | None | None |
| C-01 (S3-B re-run) | C-04 (fresh world), D1 JAR committed | None |
| C-02 (S3-C re-run) | C-04 (fresh world), D1 JAR committed | None |
| C-03 (S3-G re-run) | D1 JAR deployed, C-04 (fresh world) | Must use D1 JAR specifically |
| C-04 (fresh world isolation) | None | Do not reuse Dec 17 worlds |
| D-01 through D-05 (new tests) | None | None — purely additive |
| E-01 (endurance criteria) | None | None |
| E-02 (profiling) | None | None |

**Sequencing constraint:** C-01, C-02, C-03 must all use the same candidate JAR (the D1-corrected artifact). C-03 is the highest priority live test because it gates the S3-G scenario that was previously the last remaining campaign blocker.

**No production source changes remain.** The working tree is the correction-complete state.
