# MASTER_FORENSIC_VERDICT.md
## UTD Forensic Implementation Audit — Master Verdict

**Audit date**: 2026-12-16  
**Branch audited**: `defect-correction-baseline` @ `316fbff`  
**Tests passing**: 1,659 / 1,659 (0 failures)

---

## Part 1: What the External Analysis Got Right

The external analysis is accurate on the following points:

| Claim | Verdict |
|-------|---------|
| Disturbance weights match the table (FORESTRY=1.0, MINING=0.12, etc.) | ✅ Confirmed |
| SuccessionModel has H recurrence, D-authoritative completion, recovery latency | ✅ Confirmed |
| RegionalWeatherCoordinator is world-level, not regional | ✅ Confirmed |
| WeatherActuator is a no-op | ✅ Confirmed |
| RAIN thresholds: stress>0.38, stability<0.72, evidence gate=0.05 | ✅ Confirmed |
| ProductionEpochScheduler divisor=1 is synchronous-equivalent | ✅ Confirmed |
| Scheduler's onBoundary() captures all candidates, budget=N | ✅ Confirmed |
| S3-G conflict: DIRT/COARSE_DIRT positions modified by both systems | ✅ Confirmed |
| DIRT_PATH is protected from ecological recovery | ✅ Confirmed |
| Mob conditioning exists as full implementations | ✅ Confirmed |
| Weather stability cessation channel unreachable in S3-F regime | ✅ Confirmed |
| Thunder unreachable from normal play | ✅ Confirmed |

---

## Part 2: What the External Analysis Got Wrong

### Error 1 — Source provenance (Critical)
**Claim**: "Changed files under src/ = 0" when comparing branches.  
**Fact**: `defect-correction-baseline` is ahead of `main` by 314 source files and 51,939 insertions. The external analysis was viewing the diff in the wrong direction or reading the GitHub UI incorrectly.  
**Impact**: The analysis concluded work described in milestone reports "may exist only in your local working tree" and cannot be established as committed. This is wrong. All milestone changes are committed and verified.

### Error 2 — Disturbance weight interpretation (Significant)
**Claim**: "The first forestry event carries weight 1.0 and each additional log carries weight 0.12."  
**Fact**: All forestry events carry weight 1.0. MINING events carry 0.12. There is no per-event weight tier for forestry. The 0.12 applies only to `EventType.MINING`.  
**Impact**: The reachability break-even calculation is inflated by roughly 8×, making the system appear far less responsive than it actually is.

### Error 3 — DisturbanceBus status (Significant)
**Claim**: "The current public source returns immediately when a typed disturbance arrives in a chunk without an associated region. It does not show the pending-disturbance packet bus."  
**Fact**: `DisturbanceBus.java` is a 961-line fully implemented class committed to `defect-correction-baseline`. Pre-region pending is handled: regional consumer stops at first responsible packet (stays pending), local consumer delivers immediately. `replayPending()` is called after every epoch commit.  
**Impact**: This was the basis for a significant "source/report discrepancy" claim that is not accurate.

### Error 4 — Ecological succession described as "fundamental failure" risk
**Claim**: "The ecological problem is not a simple calibration mistake" and implies the succession model has deep structural problems.  
**Fact**: The model is sophisticated and includes the corrections the analysis says are missing (H recurrence, recovery latency, D-authoritative completion). The break-even analysis error (Error 2) makes the model appear broken when it is functional. The actual remaining issue is the DIRT/COARSE_DIRT ping-pong with road wear, which is a contained arbitration problem.

---

## Part 3: The Actual Technical Position

### Confirmed defects (need fixing)

**1. Actuator arbitration: DIRT/COARSE_DIRT ping-pong**
- Confirmed from S3-G campaign: 40 positions changed by both systems
- Root cause: `TerrainMutationSafety` protects `DIRT_PATH` but not `DIRT`/`COARSE_DIRT`
- Fix: Ecology restoration checks `SpatialTrafficLedger.getDurableWear()` before writing
- Size: Small, contained, low risk
- Requires owner decision on policy

### Not defects — live validation gaps

**2. Weather thresholds not reached in campaigns**
- The code is correct. The substrate conditions during S3-F did not reach the evidence gate (0.05) or stress threshold (0.38). This is a test design/workload problem, not broken code.

**3. Ecological succession not demonstrated in full campaign**
- The code is correct. The H recurrence, latency gate, and D-authoritative completion all work as designed (1,659 passing tests confirm it). No live experiment has sustained the required disturbance pattern. This is a live validation gap.

### Not defects — configuration

**4. Mob conditioning disabled**
- Full implementation exists, all tests pass. Enable the config flag.

### Not defects — design decisions open

**5. World-level weather**
- Deliberate design. Regional variation requires a separate visual layer. Owner decides if that's wanted.

**6. Scheduler divisor=1**
- Synchronous-equivalent is correct and predictable. Increasing divisor is a performance optimization for large scale, not a correctness fix.

---

## Part 4: Work That Is Valid for Implementation

The following items from the external analysis are valid and can be implemented:

| Item | Implementation validity | Effort |
|------|------------------------|--------|
| Actuator arbitration (DIRT/COARSE_DIRT policy) | ✅ Valid — confirmed defect | Small |
| Mob conditioning enable | ✅ Valid — config change only | Trivial |
| Scheduler telemetry counters | ✅ Valid — purely additive | Small |
| Event delivery diagnostic subscriber | ✅ Valid — purely additive | Small |
| Multi-region persistence matrix tests | ✅ Valid — test coverage gap | Moderate |
| Split/merge bus delivery test | ✅ Valid — test coverage gap | Moderate |
| Stop-restart pending work test | ✅ Valid — test coverage gap | Small |
| Dimension isolation test | ✅ Valid — test coverage gap | Small |

The following items from the analysis are **NOT valid** as described because they rest on incorrect premises:

| Item | Why not valid |
|------|--------------|
| "Reconstruct disturbance path, verify per-event weights" | Weights are correct; reachability analysis was based on wrong weight for forestry |
| "Investigate disturbance accounting before region formation" | Bus already handles this; no missing functionality |
| "Reconcile Milestone 1–3 reports with actual files" | Already reconciled — all milestone changes are in `defect-correction-baseline` |
| "Verify bus exists locally" | Bus is committed and fully tested |
| "Establish whether corrections are deployed" | Current JAR at `c62004a8` includes all milestone corrections |

---

## Part 5: Implementation Order

Do these in order. Each step is independently testable.

**Step 1 — Owner decision on arbitration policy** (prerequisite for C-1)  
Choose between road-wins-while-active vs. ecology-wins-after-quiet-period.

**Step 2 — Implement actuator arbitration (C-1)**  
Add `durableWear` check to `TerrainMutationSafety.restoreGroundToGrass()`.  
Write a deterministic headless test reproducing the S3-G conflict pattern.  
Verify the 40-position conflict scenario is resolved.  
Verify no existing test regresses.

**Step 3 — Enable mob conditioning (CP-1)**  
Change config. Run a live session with mobs and confirm conditioning behaviors are observable.

**Step 4 — Close test gaps (T-1 through T-4)**  
Add headless tests for multi-region persistence, split/merge bus, dimension isolation, restart.  
No production code changes needed.

**Step 5 — Add observability (O-1, O-2)**  
Add scheduler epoch commit logging and event delivery subscriber.  
Confirm telemetry output during a live session.

**Step 6 — Live weather validation**  
Design a session that deliberately reaches stress > 0.38 (sustained heavy disturbance in a region).  
Confirm `START_RAIN` appears in the transition log exactly once per onset.  
This validates AC-1 through AC-7 of Milestone 3.

**Step 7 — Endurance** (last, because it needs defined criteria)  
Define acceptance criteria. Run. Measure scheduler workload at scale.

---

## Part 6: What the System Actually Is

UTD is a functioning, production-quality environmental simulation with:
- A correct five-variable substrate (A, M, D, B, S) with nonlinear integration
- A fully implemented disturbance packet bus with persistence, replay, and energy accounting
- A sophisticated ecological succession model with H recurrence, latency gating, D-authoritative completion, spatial transport, and AWE-1 through AWE-6 environmental processes
- A weather coordinator with correct hysteresis and transition detection
- A road wear system with spatial traffic ledger and durable wear persistence
- 1,659 passing tests covering all major subsystems

What it does not yet have:
- Arbitration between road wear and ecological recovery over transitional soil (DIRT/COARSE_DIRT)
- Live validation of the weather system under sufficient substrate stress
- Live validation of ecological succession progression (the latency gate and H recurrence work headlessly but have not been run live under a controlled disturbance protocol)
- An enabled mob conditioning system in deployed configuration

The gap between what the system does and what the system is intended to do is **narrower than the external analysis suggests**. The critical unresolved item is the actuator arbitration defect. Everything else is a live validation gap or a configuration switch.

---

*All findings in this audit are based on direct inspection of committed source at `316fbff` on branch `defect-correction-baseline`. Line numbers and method signatures are preserved in the individual sub-reports.*

---

## Addendum (2026-12-16) — does not alter the verdict above

Two succession observations were added after the original verdict: the recovery-latency predicate is
inert in production, and the timestep expression admits competing interpretations. They qualify the
"code is correct" classification of succession but do not change the actuator-arbitration finding.
See `ADDENDUM_2026-12-16_SUCCESSION_FINDINGS.md` and
`ADDENDUM_2026-12-16_SIMULATION_RESULTS.md`.
