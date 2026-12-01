# Independent Verification Report — Phase 5

> **Final deliverable.** Authoritative top-level copy; working copy at
> `architecture_audit/INDEPENDENT_VERIFICATION_REPORT.md`. The final re-execution and independent
> provenance checks are recorded in §12 below.

## 1. Objective

Independently verify production/reference equivalence for boundary conditions, initialization,
execution order, state isolation, measurements and determinism, without modifying production
code, equations, defaults or reference base sources.

## 2. Scope

Eleven fixtures (V01–V10, with V06 in two orders) plus four auxiliary suites:

- boundary and initialization (V01–V05, V07, V08)
- execution order and insertion order (V06a/V06b, V10)
- modal/aspect execution (V09)
- state isolation and parameter overrides
- measurement serialization
- determinism

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Harness | `phase5/java/com/utdmod/reference/phase5/Phase5Verification.java` |
| Runner version | `phase5-verify-v1` |
| Contract | `2f1ce0ed…e58725`, 30 entries |
| Parameter hash | `19c3e762…ec97`, 110 parameters |
| Fixture configs | `phase5/fixtures/configs/` (11 files) |
| Results | `phase5/fixtures/results/` |
| Final log | `phase5/logs/phase5_verification.log` |
| Pre-correction failure record | `phase5/logs/phase5_verification_initial_harness_failure.md` |
| Artifact hashes | `phase5/manifests/verification_artifacts.sha256` |

Reference base sources were not modified. All Phase 5 Java lives outside
`simulation_lab/reference/java`, whose 49-file hash manifest is unchanged.

## 4. Method

Each fixture is loaded once and executed twice in the same process:

1. `ReferenceRunner.run(config, …)` records every integration step.
2. `ProductionOracle.run(config)` executes the real production `integrateAllSubstrateStates`.

Comparison:

- integration-step count and candidate count must match exactly;
- per-step values are compared for every position emitted by both paths;
- production positions that are not integration candidates (unloaded persisted, forestry halo)
  are counted as `unloaded_only` and compared through the final-state union;
- every state variable, timer, exposure, burst EWMA, transport, local tension, aspect channel
  and global metric is compared;
- tolerance is absolute `1e-12` or relative `1e-12`.

Auxiliary suites run separately:

- override session open/close, CLASS A rejection, unknown-field rejection;
- CSV write/read round-trip and empty-cell preservation;
- two independent runs hashed;
- V06a vs V06b state comparison.

## 5. Actual Execution Evidence

Command:

```
java -cp "simulation_lab/reference/phase5/build/classes:$(cat /tmp/opencode/ref_cp.txt)" \
  com.utdmod.reference.phase5.Phase5Verification \
  --out simulation_lab/reference/phase5/fixtures
```

Final result: `PHASE5 VERIFY SUMMARY: fixtures=11 status=PASS`, exit 0.

The pre-correction run failed V01/V04/V10 because the harness compared production's full capture
domain (all persisted states) with the reference's per-step output domain (integration candidates
only). No production or reference source was changed; the harness was corrected to compare the
shared per-step domain and the final-state union. The pre-correction output is preserved in
`logs/phase5_verification_initial_harness_failure.md`.

## 6. Quantitative Results

### 6.1 Fixtures

| Fixture | Purpose | Steps | Cell values | Metric values | Unloaded-only | Max abs | Result |
|---|---|---|---:|---:|---:|---:|---|
| V01 | empty initial state | 4 | 0 | 0 | 0 | 0 | PASS |
| V02 | single active chunk | 24 | 26 | 200 | 0 | 0 | PASS |
| V03 | multi-active, mixed inputs | 40 | 378 | 328 | 0 | 1.388e-17 | PASS |
| V04 | persisted but unloaded neighbour | 24 | 80 | 200 | 24 | 2.776e-17 | PASS |
| V05 | missing neighbour / sparse 2×2 | 24 | 78 | 200 | 0 | 0 | PASS |
| V06a | insertion order A | 24 | 104 | 200 | 0 | 2.776e-17 | PASS |
| V06b | insertion order B (reverse) | 24 | 104 | 200 | 0 | 2.776e-17 | PASS |
| V07 | repeated initialization | 20 | 22 | 168 | 0 | 0 | PASS |
| V08 | timer/exposure restoration | 40 | 42 | 328 | 0 | 0 | PASS |
| V09 | modal/aspect schedule | 40 | 378 | 328 | 0 | 8.674e-19 | PASS |
| V10 | forestry halo | 20 | 26 | 168 | 76 | 0 | PASS |

Totals: 11/11 fixtures, 1,042 cell values, 2,288 metric values, 52 final-state values, 100
unloaded-only observations, maximum absolute difference `2.776e-17`.

### 6.2 State isolation

```
override_session_restores_runtime,PASS,19c3e762…ec97
class_a_override_rejected,PASS
unknown_override_rejected,PASS
```

### 6.3 Measurement

```
csv_contains_empty_for_unavailable,PASS
record_count_matches,PASS,25/25
```

75 header columns, 75 cells per row, 184 empty cells all attributable to unavailable fields.

### 6.4 Determinism and order

```
trajectory_byte_identical,PASS,37a5ca81…12d9/37a5ca81…12d9
insertion_order_state_invariant,PASS,maxDiff=0.0 records=100/100
```

### 6.5 Boundary behavior

- **V01:** empty world is a valid zero-cell state; both paths report zero records and zero metrics.
- **V04:** the persisted-unloaded chunk stays visible to neighbor lookups but is not integrated;
  final state matches production.
- **V05:** an absent neighbor is omitted, not treated as a loaded zero state.
- **V10:** forestry materializes four out-of-grid halo states; they receive `0.42×` impulse,
  remain unloaded, are never integrated, and match production final state.

## 7. Acceptance Criteria

- 11/11 fixtures PASS.
- Step and candidate counts equal.
- Absolute/relative tolerance `1e-12` on every compared value.
- Final-state union matches for unloaded and halo states.
- Override session restores the runtime hash; illegal overrides are refused.
- Missing measurements serialize as empty; record count preserved.
- Two runs byte-identical.
- Opposite insertion order produces identical state.
- Contract check OK before execution.

All criteria passed.

## 8. Findings

1. **Boundary conditions are matched.** Empty world, single active, multi-active, persisted
   unloaded, missing neighbor and forestry halo all match production.
2. **Initialization and restoration are matched.** Repeated initialization uses the last
   declaration; restored timers/exposures are consumed identically.
3. **Execution order is matched.** Opposite insertion orders produce zero state difference, and
   the reference iterates candidates in sorted chunk order like production.
4. **State isolation is effective.** The override session restores the exact parameter hash;
   CLASS A and unknown-field overrides are refused.
5. **Measurement round-trip is lossless.** Unavailable values remain empty; record count is
   preserved; precision is round-trip exact.
6. **Determinism holds for trajectories.** Repeated runs are byte-identical.
7. **The initial harness failure was a comparison-domain defect, not a production discrepancy.**
   Correcting the harness did not require touching production or reference source.
8. **Unloaded/halo observability is limited.** Per-step records exist only for integration
   candidates; final-state comparison covers the rest. Analyses must not assume per-step halo
   trajectories.

## 9. Limitations

- The fixtures are deterministic synthetic configurations; they do not cover all input regimes,
  extreme values or long horizons.
- Unloaded and halo states are compared only at final state.
- No live Minecraft, save-file I/O or Fabric event dispatch is exercised.
- The production oracle and reference run in the same JVM sequentially; cross-process static
  isolation is verified by the Phase 4/5 process-per-run design, not by this harness.
- Determinism is established for trajectories, not for metadata timestamps.

## 10. Verdict

**PASS — independent verification of the field-dynamics architecture and the experiment
orchestration subset.**

Production and reference agree within `2.776e-17` across 11 fixtures and 3,382 compared values,
with correct boundary, initialization, isolation, measurement and determinism behavior. The
verdict does not extend to region/path/actuator composition or live-server mechanisms.

## 11. Outstanding Dependencies

- Region/path/actuator composition with the field runner is still unverified.
- Live event registration and real save-file I/O remain MISSING.
- Targeted family experiments may proceed only for field-dynamics dependencies.

## 12. Final independent re-execution and provenance checks

### 12.1 Re-execution

After all Phase 5 artefacts were frozen, `Phase5Verification` was run again from a freshly
reconstructed classpath:

```
java -cp "simulation_lab/reference/phase5/build/classes:\
build/classes/java/main:build/classes/java/reference:\
<loom minecraft-merged named jar>:<loom remapClasspath>" \
  com.utdmod.reference.phase5.Phase5Verification \
  --out /tmp/opencode/p5verify_rerun
```

Result (saved to `verification/phase5_verification_rerun.log`):

```
CONTRACT OK entries=30 manifestSha256=2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725
PASS V01_empty_initial cells=0 metrics=0 maxAbs=0.000e+00 maxRel=0.000e+00
PASS V02_single_active cells=26 metrics=200 maxAbs=0.000e+00 maxRel=0.000e+00
PASS V03_multi_active cells=378 metrics=328 maxAbs=1.388e-17 maxRel=1.012e-11
PASS V04_persisted_unloaded cells=80 metrics=200 maxAbs=2.776e-17 maxRel=2.456e-13
PASS V05_missing_neighbor cells=78 metrics=200 maxAbs=0.000e+00 maxRel=0.000e+00
PASS V06a_insertion_order cells=104 metrics=200 maxAbs=2.776e-17 maxRel=9.817e-15
PASS V06b_insertion_order cells=104 metrics=200 maxAbs=2.776e-17 maxRel=9.817e-15
PASS V07_repeat_init cells=22 metrics=168 maxAbs=0.000e+00 maxRel=0.000e+00
PASS V08_restoration cells=42 metrics=328 maxAbs=0.000e+00 maxRel=0.000e+00
PASS V09_modal cells=378 metrics=328 maxAbs=8.674e-19 maxRel=5.262e-16
PASS V10_forestry_halo cells=26 metrics=168 maxAbs=0.000e+00 maxRel=0.000e+00
PHASE5 VERIFY SUMMARY: fixtures=11 status=PASS
```

Every per-fixture value is identical to the frozen `logs/phase5_verification.log`. The re-run was
written to a separate directory; the frozen fixture results were not overwritten.

### 12.2 Independent artefact checks

`verification/independent_checks.py` re-derived the following directly from disk (output in
`verification/independent_checks.csv` and `.json`):

| Check | Result |
|---|---|
| Trajectory SHA-256 recomputed for all 84 Phase 5 runs | 0 missing, 0 mismatched |
| Record count equals trajectory row count | 0 mismatched |
| Every CSV row has the header column count | 0 malformed |
| Missing region/path cells remain empty and marked | 0 non-marker rows |
| Pre-step derivative cells empty at tick 0 | 316 empty per derivative column, never `0` |
| Determinism groups (family × arm) | 49 arms, 0 with multiple trajectory hashes |
| Contract hash uniform | one value, `2f1ce0ed…e58725` |
| Non-CLASS_B parameter hash uniform | one value, `19c3e762…ec97` |
| CLASS separation | 16 CLASS_B all have overrides; 68 non-CLASS_B have none |
| Execution exit codes | 84/84 zero |

### 12.3 Measurement nuance found during final verification

The `dS` column is the production **derivative**, evaluated before the state clamp, not the
realised step change. For unclamped steps they agree to `5.6e-17`. In `F01_gate_burst_blocked`,
`S` is held at the lower clamp `0.0` while `dS = −0.0071942`; the realised `ΔS` is `0.0`. The
ledger identity `dS = s_build + s_recenter − s_impulse_loss − s_burst_loss` therefore closes by
construction on the derivative, and it must not be read as a check that the clamped state change
equals the derivative. This does not affect F01's monotonicity claim (which is computed from
realised `S` values) but it is recorded so downstream users do not misinterpret the ledger.

### 12.4 Closure

The final repository state was re-checked at the close of Phase 5: branch `main`, HEAD
`6a997755b235f5bd84590bc8d583b8cd8560973e`, 251 porcelain entries, root `build.gradle`
`f7529a01…b9e50`, contract manifest `2f1ce0ed…e58725` with 30/30 files verifying. No production,
reference or Phase 4 artifact was modified by Phase 5.
