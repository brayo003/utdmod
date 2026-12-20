# REGRESSION_VALIDATION_REPORT

**Validation date:** 2026-12-17  
**Production change under test:** Decision A timestep correction + Decision B dead-predicate retirement  
**Tests forced fresh:** yes (`./gradlew ... --rerun-tasks`; no UP-TO-DATE reuse)

## 1. Full project test suite

Command:

```
./gradlew test --rerun-tasks --console=plain
```

- Start (UTC): `2026-12-17T01:53:27Z`
- End (UTC): `2026-12-17T01:54:14Z`
- Result: **BUILD SUCCESSFUL**
- Test XML files: **201**
- Total tests: **1,664**
- Failures: **0**
- Errors: **0**
- Skipped: **0**

Key classes in the final run:

| Test class | Tests | Failures | Errors | Skipped |
|---|---:|---:|---:|---:|
| `SuccessionModelTest` | 23 | 0 | 0 | 0 |
| `DecisionClosureSuccessionTest` (new) | 5 | 0 | 0 | 0 |
| `SuccessionStateTest` | 13 | 0 | 0 | 0 |
| `LocalEcologyStateDisturbanceTickTest` | 3 | 0 | 0 | 0 |

The suite includes existing succession, structured/hysteresis, clamping/non-finite, NBT
persistence, timestep edge, fuzz/backward-tick, recovery and low-rate-related tests, plus terrain /
road-protection tests (`TerrainSystemIntegrationTest`, `RoadWearCompositionLatticeTest`,
`SpatialRoadWearTest`, `EcologicalVegetationActuatorTest`, `SpatialSamplerCoverageTest`) — all pass.

## 2. Independent recurrence comparison (34,792 calls)

Command:

```
bash analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/simulation/run.sh
```

Output:

```
Validation: 34792 update calls, 0 failures
```

- Oracle: exact transcription of modified `SuccessionModel.update`, including corrected
  `dt = dtTicks / 20` and `NOMINAL_DT` fallback; latency not active.
- Bit-exact comparison of all doubles (`Double.doubleToLongBits`) and returned transitions.
- Branch coverage: `RECOVER=2144`, `DEGRADE=16738`, `HOLD=15906`, `MATURE=3`, `NULL_STATE=1`.
- Covered: structured transition cases, hysteresis probes (171), clamp checks (5), NBT round-trip,
  dt edge cases (zero/negative/non-4-tick/first-update/cadence changes), non-finite/out-of-range
  inputs, deterministic randomized fuzz, backward-tick fuzz, and diagnostic variant self-checks.
- Variant self-checks: corrected production dt equals physical dt at 1/4/16/64 ticks (all PASS);
  retired-latency diagnostic counterfactual still reproduced locally (PASS).
- Reports: `simulation/validation/VALIDATION_REPORT.md`; CSVs under `simulation/validation/`.

## 3. Deterministic low-rate / regime reproduction

Regenerated in `simulation/results/` against corrected production (now identical to former `PHY`):

- Core 0.14 trees/s, 600 s on / 1800 s quiet: tEarly `71.6 s`, tDegraded `121.6 s`, tSevere
  `171.6 s`, tFractured `214.4 s`; H@stop `0.7871`; recovery onset `87.0 s`; tHealthy `92.0 s`.
- Onset thresholds: D1 `0.026834`, D2 `0.031667`, D3 `0.041667`, D4 `0.051667` trees/s.
- Sustained 3600 s: 0.05/0.10/0.14/0.50 trees/s all end FRACTURED.
- Cadence sweep 4/8/16/64 ticks: physical step and computed production dt match exactly
  (0.2/0.4/0.8/3.2 s); no 4× discrepancy.
- Automated regime tests in `DecisionClosureSuccessionTest` (isolated / repeated-recoverable /
  sustained) pass.

## 4. Terrain actuator arbitration / road protection

- Decision D was not implemented (owner approval required), so no new arbitration code or tests
  were added.
- Existing road-protection and road-wear tests passed in the full suite (see §1).
- S3-G live campaign status remains FAIL; not re-run (see §6).

## 5. Build validation

Command:

```
./gradlew build -x test --rerun-tasks --console=plain
```

- Result: **BUILD SUCCESSFUL** (2026-12-17T01:52:33Z artifact timestamp)
- Artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`
- SHA-256: `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`
- Sources JAR SHA-256: `b1d6ceaabd9dc925ebc5803e021ffc2586d1cdf04b9f031a5e90d461ea5f4f26`
- Deployed runtime JAR copies were not replaced.

## 6. Live validation status

**NOT PERFORMED.** See `FINAL_OWNER_DECISION_AND_IMPLEMENTATION_VERDICT.md` §Live validation.
No `LIVE_VALIDATION_REPORT.md` is produced.
