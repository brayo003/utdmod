# IMPLEMENTATION_CHANGELOG

All changes are uncommitted (no commit/push). Original forensic reports, cross-audit reports,
historical campaign evidence, deployed runtime JAR copies and campaign worlds were not modified.

## 1. Authorized decisions

| Decision | Resolution | Implementation |
|---|---|---|
| A — Timestep semantics | Physical elapsed seconds established by design archive | Implemented |
| B — Recovery-latency predicate | Retire inert predicate per CP-8 | Implemented (cleanup only) |
| C — Low-rate acceptance | Acceptance criteria established under corrected A; no model change | Documentation/tests only |
| D — Terrain actuator arbitration | Recommended durable-wear policy; ownership ambiguous | **Not implemented** — owner approval required |

## 2. Changed files

### 2.1 `src/main/java/com/utdmod/ecology/SuccessionModel.java` (tracked, modified)

Authorized by **Decision A**:
- Added `public static final double TICKS_PER_SECOND = 20.0;`.
- Changed timestep from `NOMINAL_DT * (dtTicks / 4.0)` to `dtTicks / TICKS_PER_SECOND` for
  `dtTicks > 0`; retained `NOMINAL_DT = 0.8` as the first-update/non-positive-gap fallback.
- Updated class and method comments to document physical seconds and the ~16-tick design step.

Authorized by **Decision B**:
- Removed dead constants `RECOVERY_LATENCY_BASE_TICKS`,
  `RECOVERY_LATENCY_TICKS_PER_PROGRESS` and dead methods `recoveryLatencyTicks`,
  `disturbanceFreeTicks`, `recoveryQualified` (zero production call sites).
- Replaced the latency rationale comment with a short q(H)-only recovery statement.
- Kept `lastDisturbanceTick` state and persistence unchanged.

No coefficient, threshold, weight, cap, scheduler, substrate, weather or `DisturbanceBus` code was
changed.

### 2.2 `src/test/java/com/utdmod/ecology/SuccessionModelTest.java` (tracked, modified)

- Updated timestep comments/expected gaps to physical-time semantics (4 ticks = 0.2 s,
  16 ticks = 0.8 s; long quiet gaps increased so H decays below `H_Q`).
- Removed stale references to the retired latency gate.
- No test was deleted; no assertion was weakened.

### 2.3 `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java` (tracked, modified)

- Javadoc-only update: removed dead `SuccessionModel#recoveryQualified` link; `lastDisturbanceTick`
  remains tested for copy/NBT preservation.

### 2.4 `src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java` (new)

Five regression tests covering:
- physical timestep (4 ticks = 0.2 s, 16 ticks = 0.8 s, old 4× mapping rejected);
- non-positive/backward tick fallback to `NOMINAL_DT`;
- isolated disturbance below EARLY threshold and recovery;
- repeated recoverable disturbance reaching degradation then full recovery;
- sustained 0.14 trees/s reaching severe/fractured degradation then recovery.

### 2.5 `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/simulation/` (new)

Copied and updated from the cross-audit simulation package for post-change validation:
- `CrossAuditSuccessionSim.java`: production oracle now uses `dtTicks / 20`; retired latency
  predicate reimplemented locally only for diagnostic counterfactual; self-checks updated.
- `run.sh`: points at this directory; results regenerated against the modified production classes.
- `results/` and `validation/`: regenerated deterministic outputs.

## 3. Build artifact

- `build/libs/utdmod-1.4.0-road-ecology.jar`
  - built by `./gradlew build -x test --rerun-tasks` at 2026-12-17T01:52:33Z
  - SHA-256 `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`
  - Provenance manifest: commit `316fbff...`, dirty=true (uncommitted changes), files=414.
- Preserved deployed copies under `analysis/AWE_LIVE_VALIDATION/runtime/{server,client_utd}/mods/`
  remain SHA-256 `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` (not replaced).

## 4. Deliberately not implemented

- Decision D durable-wear arbitration (policy documented; awaits owner approval).
- Any coefficient/threshold recalibration.
- Any live deployment, JAR replacement in runtime directories, or campaign-world mutation.
- The minor unreachable branch cleanup in `SuccessionModel.update` (out of scope).
