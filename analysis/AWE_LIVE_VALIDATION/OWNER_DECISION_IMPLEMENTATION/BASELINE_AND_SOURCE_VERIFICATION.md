# BASELINE_AND_SOURCE_VERIFICATION

**Task:** UTD owner decision closure and targeted implementation  
**Date:** 2026-12-17  
**Working directory:** `/home/lenovo/Git/new_world`

## 1. Git baseline (before any change)

- Branch: `defect-correction-baseline`
- HEAD: `316fbffda474d90546cb9016e69de7b84278f557`
- `main`: `6a997755b235f5bd84590bc8d583b8cd8560973e` (baseline branch is 17 commits ahead)
- Working tree before changes: no tracked modifications; only two untracked analysis directories:
  - `analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/`
  - `analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/`
- Both untracked directories were left intact and unmodified by this task.

## 2. Prior reports and simulation inspected

All nine cross-audit reports were read under
`analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/`:

1. `SOURCE_BASELINE_AND_PROVENANCE.md`
2. `FORENSIC_AUDIT_RECONCILIATION.md`
3. `SUCCESSION_MODEL_ACCEPTANCE_REVIEW.md`
4. `TIMESTEP_DIMENSIONAL_ANALYSIS.md`
5. `LOW_RATE_DISTURBANCE_REPRODUCTION.md`
6. `LATENCY_PREDICATE_DESIGN_VERDICT.md`
7. `ACTUATOR_ARBITRATION_REVIEW.md`
8. `OWNER_DECISION_REGISTER.md`
9. `FINAL_CROSS_AUDIT_VERDICT.md`

The supporting simulator source, configs, CSV results and validation reports were inspected under
`CROSS_AUDIT_MODEL_ACCEPTANCE/simulation/`. Claims were re-verified against current production
source, tests and the December 2026 design archive
(`analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/`).

## 3. Direct source verification (pre-change)

- `src/main/java/com/utdmod/ecology/SuccessionModel.java`
  - `NOMINAL_DT = 0.8`; `TAU_H = 90.0`; `ETAN_H = 1.5`; `H_Q = 0.30`.
  - Timestep computed as `dt = NOMINAL_DT * (dtTicks / 4.0)` for `dtTicks > 0`, fallback
    `NOMINAL_DT`.
  - Recovery latency predicate existed as `recoveryQualified()`, `recoveryLatencyTicks()`,
    `disturbanceFreeTicks()` and constants `RECOVERY_LATENCY_BASE_TICKS`,
    `RECOVERY_LATENCY_TICKS_PER_PROGRESS` — with **zero production call sites**.
  - Recovery was gated only by `q = clamp(1 - H/H_q, 0, 1)`.
  - `lastDisturbanceTick` is written in `degrade()` and persisted/copied by `SuccessionState` /
    `LocalEcologyState`.
  - Unreachable post-branch block remains at the tail of `update` (minor; not changed).
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`
  - `REGION_STEP = 4`; scheduler runs every 4 server ticks round-robin, passing `tick` (regional)
    or `world.getTime()` (local) into `SuccessionModel.update`.
- `src/main/java/com/utdmod/ecology/SuccessionState.java`
  - `lastDisturbanceTick` field, clamping, NBT persistence.
- `src/main/java/com/utdmod/core/TerrainMutationSafety.java`
  - `DIRT_PATH` = road-owned (`isRoadSurface`), never restored by ecology.
  - `DIRT` / `COARSE_DIRT` = `isRecoverableGround` → restored to `GRASS_BLOCK`.
  - Class contract states both road and ecology may reclaim transitional `DIRT`/`COARSE_DIRT`.
- `src/main/java/com/utdmod/field/GrassWearActuator.java`,
  `RoadWearModel.java`, `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java`
  - Road wear writes `GRASS_BLOCK → DIRT/DIRT_PATH` and `DIRT → DIRT_PATH`; durable wear is stored
    per chunk cell and persisted with `ChunkTensionData` NBT.
- `src/main/java/com/utdmod/field/SpatialBehaviorHelper.java` (call path re-checked via
  `GrassWearActuator`): `wearColumnTo` re-reads surface block before writing.

## 4. Design-archive evidence used

- `ECOLOGICAL_DYNAMICS_DERIVATION.md` §4:
  - observed local cadence mean **15.85 ticks**, median 16 ticks → 1.262 steps/s;
  - `Δt ≈ 0.79 s` per step; design simulations used `Δt = 0.8 s`.
  - At 20 TPS, 15.85 ticks = 0.7925 physical seconds.
  - §8.4: after a 40-tree sequence, first recovery step occurs at step 96 (≈77 s at 0.8 s/step).
- `FINAL_DESIGN_DECISIONS.md` §4.1:
  - `tau_H = 90 s`, `eta_H = 1.5`, `H_q = 0.30`, local step `dt = 0.8 s` (observed mean 0.7925 s);
  - event delivery `λ = 0.14 /s`, `T = 1/(λ·dt) = 8.93 ≈ 9` steps → requires `dt` in physical
    seconds.
- `DESIGN_CLOSURE_CORRECTIONS.md`:
  - CP-8 explicitly recommends retiring the inert recovery-latency patch and using `q(H)`;
  - `IMPLEMENTATION_AND_VALIDATION_PLAN.md` says delete or fully wire the latency patch;
  - `FINAL_DESIGN_DECISIONS.md` says retire it and use `q(H)`.
  - No owner ratification record for CP-8 was located; retirement is nevertheless the only
    documented design recommendation and preserves runtime behavior.
- Design archives contain **no** arbitration policy for `DIRT` / `COARSE_DIRT`; the current
  `TerrainMutationSafety` contract explicitly permits both systems to reclaim transitional ground.

## 5. Existing test baseline (before changes)

- `src/test/java/com/utdmod/ecology/SuccessionModelTest.java` (23 tests) encoded the 4× timestep
  convention in comments and long-gap recovery ticks (e.g. 4 ticks = "one full region step (0.8 s)").
- `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java` (3 tests) had a
  javadoc link claiming `lastDisturbanceTick` drives `recoveryQualified()`.
- Pre-existing full suite baseline: 1,659 tests, 0 failures/errors/skipped.

## 6. JAR provenance

- Preserved pre-change runtime copies (server and client):
  `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` and
  `.../runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar`
  - SHA-256: `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605`
  - These deployed copies were **not** modified.
- `gameplay_protocol.md` §1 records a different earlier verified build hash
  (`9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f`), confirming live-run
  provenance is campaign-specific.
- New build artifact produced after implementation:
  `build/libs/utdmod-1.4.0-road-ecology.jar`
  - SHA-256: `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`

## 7. Post-change working-tree status

Modified tracked files:

- `src/main/java/com/utdmod/ecology/SuccessionModel.java`
- `src/test/java/com/utdmod/ecology/SuccessionModelTest.java`
- `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java`

New tracked-candidate (untracked) files:

- `src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java`
- `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/` (this deliverable)

Untracked prior analysis directories were preserved. No commit or push was made.
