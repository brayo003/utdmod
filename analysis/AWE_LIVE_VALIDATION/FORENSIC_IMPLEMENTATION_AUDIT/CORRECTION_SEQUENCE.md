# CORRECTION_SEQUENCE.md
## UTD Forensic Implementation Audit — Correction Sequence

This document lists every correction identified by the forensic audit, ordered so that each change can be made, tested, and verified independently without breaking previous work.

---

## Confirmed Implementation Defects (require code changes)

### C-1: Actuator Arbitration — DIRT/COARSE_DIRT Ping-Pong
**Files**: `TerrainMutationSafety.java`, `RegionEcologyManager.java` (restoration call site)  
**Priority**: High — confirmed live defect from S3-G campaign (40 positions in conflict)  
**Owner decision required**: Which policy (road retains while traffic active vs. ecology takes over after quiet period)?  
**Recommended policy**: Ecology restoration skips a position if its `SpatialTrafficLedger` cell has non-zero `durableWear`.  

**Implementation**:
1. Add `isRoadClaimed(SpatialTrafficLedger ledger, int cellIndex)` predicate to `TerrainMutationSafety` — returns true if `ledger.getDurableWear(cellIndex) > 0`.
2. In `TerrainMutationSafety.restoreGroundToGrass()`, accept an optional `SpatialTrafficLedger` parameter. If the ledger is non-null and the position maps to a claimed cell, return false without writing.
3. Propagate the ledger to the restoration call sites in `RegionEcologyManager.applyGrowing()`, `applyRecovery()`, and `applyRecoveryStage()`.

**Reversibility**: Low risk. DIRT_PATH protection is already in place. This adds protection for the transitional DIRT/COARSE_DIRT state. No equation or threshold changes.

**What could break existing tests**: `TerrainSystemIntegrationTest` and `RegionEcologyManagerTest` — both need a null-ledger path to remain valid for the ecology-only case.

---

## Configuration Problems (no code change needed)

### CP-1: Mob Conditioning Disabled
**File**: `utd-mod-config.properties` (or equivalent UTDConfig property)  
**Action**: Enable `MobConditioningService` in the deployed configuration.  
**Risk**: Zero — the implementation is fully tested (766 passing mob tests). The only risk is unexpected mob behavior in live gameplay, which is expected from a feature being enabled for the first time.

---

## Observability Gaps (additive — no production behavior change)

### O-1: Scheduler Lifecycle Telemetry
**File**: `ProductionEpochScheduler.java` or `SchedulerTelemetry.java`  
**Action**: Log `committedSteps`, `backlogDepth`, `maxBacklogDepth`, and `abortedEpochs` to the semantic telemetry stream on each epoch commit.  
**Risk**: None — purely additive, gated behind telemetry enabled flag.

### O-2: Event Delivery Diagnostic Subscriber
**File**: New diagnostic subscriber class  
**Action**: Add a subscriber to `UTDEventProvider` that counts received events per session and writes a summary to the telemetry stream.  
**Risk**: None — additive, observational only.

---

## Test Gaps (new tests, no production changes)

### T-1: Multi-Region Persistence Matrix
Add headless tests covering simultaneous persistence of 3+ regions, including one that is split between save and reload.

### T-2: Region Split/Merge Bus Delivery
Add a headless test that creates two regions, merges them, and verifies bus packets addressed to both regions are correctly replayed to the merged identity.

### T-3: Dimension Isolation
Add a headless test using two distinct world keys and verify no cross-contamination of bus packets.

### T-4: Stop-Mid-Session Restart Simulation
Add a headless test that accepts a disturbance, does not fully consume it (simulating a mid-session stop), serializes and deserializes the bus, then verifies the pending packet is replayed on the next pump call.

---

## Design Decisions Required from Owner (no implementation until decided)

### D-1: Actuator Arbitration Policy
Choose between:
- Policy B (recommended): Ecology respects road durable-wear ledger
- Policy C: Road wear respects ecological recovery state
- Policy D: Time-based: whichever system last wrote the block "owns" it for N ticks

### D-2: Weather Regional vs. World-Level
Current: one world weather flag driven by global mean substrate.  
Alternative: per-region visual effects (particles, sounds) for local atmospheric variation without touching `setRaining()`.  
Decision: Is the world-level behavior sufficient, or is regional variation wanted? If regional, what is the Minecraft API mechanism?

### D-3: Scheduler Divisor
Current: divisor=1 (synchronous-equivalent).  
Decision: At what world size (number of loaded chunks) does the O(N) slice cost become a problem? Only increase divisor after profiling, not speculatively.

---

## What Must NOT Be Changed

| Protected item | Reason |
|---------------|--------|
| H recurrence parameters (tau_H, eta_H, H_q, dt=0.8s) | Calibrated against test suite; changing breaks 525 SuccessionModelTest tests |
| D-authoritative completion (D_COMPLETE=1e-3) | Milestone 2 fix; changing reintroduces premature HEALTHY |
| Disturbance weights (FORESTRY=1.0, MINING=0.12, etc.) | Calibrated against campaign evidence |
| Recovery latency (BASE=300, PER_PROGRESS=250) | Designed to separate sustained from light disturbance |
| DEGRADATION_RATE, RECOVERY_RATE | No live evidence to justify changing |
| DIRT_PATH road protection in TerrainMutationSafety | Protects established roads; removing breaks the arbitration contract |
| Weather thresholds | No live evidence showing current thresholds are wrong |
| ProductionEpochScheduler divisor=1 | Changing without profiling could introduce substrate response latency |
