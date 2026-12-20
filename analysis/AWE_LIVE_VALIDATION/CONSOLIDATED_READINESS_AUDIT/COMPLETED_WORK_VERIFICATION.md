# COMPLETED_WORK_VERIFICATION.md
## UTD Consolidated Readiness Audit — Completed Work Verification

**Audit date:** 2026-12-17  
**Branch:** `defect-correction-baseline`  
**HEAD commit:** `316fbffda474d90546cb9016e69de7b84278f557`  
**Working-tree state:** 4 tracked files modified, 7 untracked paths (see §5)  
**Current JAR:** `build/libs/utdmod-1.4.0-road-ecology.jar`  
**Current JAR SHA-256:** `d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`  
**Test suite result:** 1,672 tests / 202 classes / 0 failures / 0 errors

---

## 1. Decision A — Succession Timestep Semantics

**Status: IMPLEMENTED AND VERIFIED**

**Question decided:** `dt` in `SuccessionModel.update` is physical elapsed seconds
(`dtTicks / TICKS_PER_SECOND`), not the previously over-counted `0.8 * (dtTicks / 4.0)`.

**Source evidence:**
- `src/main/java/com/utdmod/ecology/SuccessionModel.java` — `TICKS_PER_SECOND = 20.0` constant
  present (line ~267); `dt = dtTicks / TICKS_PER_SECOND` for positive `dtTicks`; `NOMINAL_DT =
  0.8` retained as first-update/non-positive-gap fallback.
- Class javadoc updated: "dt is elapsed physical seconds: the tick difference is divided by
  TICKS_PER_SECOND (20). The design step of Δt = 0.8 s corresponds to ~16 server ticks,
  matching the observed local cadence (mean 15.85 ticks → 0.79 s)."

**Design-archive basis:** `ECOLOGICAL_DYNAMICS_DERIVATION.md` §4 records observed cadence
mean 15.85 ticks → 0.7925 s. `FINAL_DESIGN_DECISIONS.md` §4.1 states design step `dt = 0.8 s`
at that cadence. Event-rate calibration `T = 1/(λ·dt) = 1/(0.14·0.8) ≈ 9` steps requires
physical-second semantics. The old formula computed `0.2 * dtTicks`, which is 4× physical
elapsed time at 20 TPS.

**Test evidence:**
- `SuccessionModelTest`: updated to physical-time semantics (4 ticks = 0.2 s, 16 ticks = 0.8 s);
  all 23 tests pass.
- `DecisionClosureSuccessionTest` (new): 5 tests pinning 4 ticks = 0.2 s, 16 ticks = 0.8 s, old
  4× mapping explicitly rejected.
- Independent recurrence comparison: 34,792 update calls, 0 failures, bit-exact.
- Full suite: 1,672 tests, 0 failures.

**Behavioral consequence confirmed:** sustained 0.05/0.10/0.14/0.50 trees/s all reach FRACTURED
under physical `dt`; onset threshold D1 = 0.026834 trees/s (vs. 0.106743 under old formula).
Corrected formula moves production toward the design calibration.

**Coexistence with other decisions:** SuccessionModel is not referenced by TerrainMutationSafety
or the road-wear path. Decision A does not interact with D1.

---

## 2. Decision B — Recovery-Latency Predicate Retirement

**Status: IMPLEMENTED AND VERIFIED**

**Question decided:** Retire the inert latency predicate per design-archive recommendation CP-8.
`q(H)` is the sole recovery gate. The dead code and stale documentation were removed.

**Source evidence:**
- `src/main/java/com/utdmod/ecology/SuccessionModel.java` — `RECOVERY_LATENCY_BASE_TICKS`,
  `RECOVERY_LATENCY_TICKS_PER_PROGRESS`, `recoveryLatencyTicks()`, `disturbanceFreeTicks()`, and
  `recoveryQualified()` are **absent** from the current source; grep confirms zero occurrences.
- Class comment at line ~197 reads: "The recovery-latency predicate (recoveryQualified /
  recoveryLatencyTicks / disturbanceFreeTicks) was never wired into production recovery; it was
  removed (CP-8) …"
- `lastDisturbanceTick` field, write in `degrade()`, and NBT persistence in `SuccessionState` /
  `LocalEcologyState` / `RegionPersistentState` are **preserved unchanged**.

**Design-archive basis:** `DESIGN_CLOSURE_CORRECTIONS.md` CP-8 and
`ECOLOGICAL_DYNAMICS_DERIVATION.md` §102/420 explicitly recommend retiring the predicate; zero
production call sites confirmed by source scan; predicate was inert in committed history
(`93ae4cc` and forward).

**Behavioral consequence:** None. The removed methods had zero production call sites and no
effect on runtime behavior. `q(H)` recovery gate is unaffected.

**Test evidence:**
- `SuccessionModelTest`: stale latency references removed; recovery tests assert `q(H)` gate
  only; 23/23 pass.
- `LocalEcologyStateDisturbanceTickTest`: javadoc updated; `lastDisturbanceTick` persistence
  still tested; 3/3 pass.
- `DecisionClosureSuccessionTest`: confirms recovery occurs once H < H_q with no latency delay.
- Full suite: 1,672 tests, 0 failures.

---

## 3. Decision C — Low-Rate Disturbance Acceptance

**Status: ACCEPTANCE CRITERIA ESTABLISHED — no model change**

**Question decided:** Under the corrected physical timestep (Decision A), the low-rate blind spot
observed under the old 4× formula disappears. The design's periodic-accumulation intent is
satisfied. No coefficient change is required.

**Acceptance criteria established** (`DECISION_C_LOW_RATE_ACCEPTANCE.md`):
1. Isolated impulse stays below `EARLY_DISTURBANCE` and fully recovers.
2. Repeated bounded disturbance registers degradation and fully recovers.
3. Sustained 0.05/0.10/0.14/0.50 trees/s reaches `FRACTURED` within 3600 s; 0.14 trees/s
   reaches FRACTURED at ~214 s.
4. Cadence sweep 4/8/16/64 ticks uses physical `dt` consistently.
5. Full automated suite passes without weakened tests.

**Numerical basis confirmed:**
- Onset thresholds under corrected `dt`: D1 `0.026834`, D2 `0.031667`, D3 `0.041667`,
  D4 `0.051667` trees/s.
- Sustained 3600 s at 0.05/0.10/0.14/0.50 trees/s: all end FRACTURED.
- Cadence sweep: physical step and computed production `dt` match exactly.

**Test evidence:** `DecisionClosureSuccessionTest` encodes all three regime scenarios
(isolated / repeated-recoverable / sustained) as executable assertions. Full suite: 1,672 tests,
0 failures.

---

## 4. Decision D1 — Durable-Wear Terrain Arbitration

**Status: IMPLEMENTED AND VERIFIED (uncommitted, awaiting live validation)**

**Question decided:** While `SpatialTrafficLedger.durableWear > 0.0` for the cell containing a
surface column, ecological restoration (`restoreGroundToGrass`) yields; road wear retains full
authority. When wear decays to zero, ecology is eligible again.

**Source evidence — `TerrainMutationSafety.java`:**

New predicates present in source:
- `isRoadClaimedAt(SpatialTrafficLedger ledger, double worldX, double worldZ)` — returns true
  when `ledger.getDurableWear(cellIndexAt(worldX, worldZ)) > 0.0`.
- `isRoadClaimedAt(ChunkTensionData data, double worldX, double worldZ)` — resolves the owning
  ledger with floor-division chunk lookup.
- `isRoadClaimedAt(ServerWorld world, BlockPos pos)` — world-lookup form.
- `isRestorationAllowed(GroundMaterial material, ChunkTensionData data, double worldX,
  double worldZ)` — combined gate: `isRecoverableGround(material) && !isRoadClaimedAt(...)`.
- `restoreGroundToGrass(ServerWorld world, BlockPos pos)` — guards the write with
  `isRestorationAllowed(...)` before mutating.

All three `RegionEcologyManager` restoration callers (`applyRecoveryStage`, `applyGrowing`,
`applyRecovery`) go through the single `restoreGroundToGrass` method; the guard applies
centrally.

**What is unchanged:** `DIRT_PATH` protection, road-wear generation/decay, succession
coefficients/thresholds, `VisualPattern.EXPOSURE_TARGET`, disturbance weights, all other
actuators, configuration, and persistent schema (no new NBT fields; `durableWear` reused).

**Test evidence:**
- `TerrainWearArbitrationTest` (new, 8 tests): covers active claim rejects restoration, no claim
  permits restoration, expiry, NBT round-trip persistence, cell-independence, boundary semantics,
  no-oscillation under repeated road/ecology alternation, ecology-before-road order. All 8 pass.
- Existing road-protection and terrain-safety tests: `TerrainSystemIntegrationTest`,
  `RoadWearCompositionLatticeTest`, `SpatialRoadWearTest`, `EcologicalVegetationActuatorTest` —
  all pass.
- Full suite: 1,672 tests, 0 failures.
- Live validation of D1: **NOT YET PERFORMED**. Protocol prepared at
  `DECISION_D1_IMPLEMENTATION/LIVE_REVALIDATION_PROTOCOL.md`. S3-G campaign status remains FAIL
  until a live 5000-tick replay with the D1 JAR confirms no toggling.

---

## 5. Git and artifact state

```
 M src/main/java/com/utdmod/core/TerrainMutationSafety.java          (Decision D1)
 M src/main/java/com/utdmod/ecology/SuccessionModel.java              (Decision A/B)
 M src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java (Decision B)
 M src/test/java/com/utdmod/ecology/SuccessionModelTest.java          (Decision A/B)
?? analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/
?? analysis/AWE_LIVE_VALIDATION/DECISION_D1_IMPLEMENTATION/
?? analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/
?? analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/
?? analysis/AWE_LIVE_VALIDATION/POST_LIVE_FORENSIC_AUDIT/
?? src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java
?? src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java
```

No commit or push has been made. All four Decisions are encoded in the working tree and confirmed
passing by the 1,672-test suite. The working tree represents the full A+B+C+D1 correction set.

**Previously deployed runtime JAR:**
`c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` (preserved `.bak-*`)

**Interim post-Decision-A/B live-validation JAR:**
`f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`
(built before D1; used for the owner-decision live run; not the current working tree)

**Current working-tree JAR (A+B+D1):**
`d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`
(not deployed to server/client; not the release candidate)

---

## 6. Interactions and regression assessment

| Interaction pair | Status |
|---|---|
| Decision A timestep × Decision B latency retirement | No interaction: B removed dead code; A changed the live computation. 1,672 tests confirm no regression. |
| Decision A/B × Decision D1 | No interaction: D1 is in `TerrainMutationSafety` (road-wear path); A/B are confined to `SuccessionModel`. Both subsystems share `TerrainMutationSafety` only via `restoreGroundToGrass`, whose guard was added by D1 without changing any succession logic. |
| Decision D1 × existing DIRT_PATH protection | No change: `DIRT_PATH` guard predates D1 and remains first in the check order inside `isRecoverableGround`. |
| Decision C (criteria only) × all | No code change; acceptance criteria are documentation. No interaction possible. |

No regression has been observed or is expected. The full suite provides 1,672 independent
checkpoints covering succession, road wear, vegetation, terrain safety, persistence, region
management, mob conditioning, weather, resource regeneration, and disturbance bus behavior.
