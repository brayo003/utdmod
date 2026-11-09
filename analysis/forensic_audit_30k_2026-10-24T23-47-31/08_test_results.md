# Phase 8 — Test Results
## Run 2026-10-24T23-47-31 / Current HEAD 71cdc88

---

## Command Executed

```
cd /home/lenovo/Git/new_world
./gradlew test --rerun-tasks
```

Exit code: 0 (BUILD SUCCESSFUL, 16 seconds)

---

## Results

| Metric | Value |
|---|---:|
| Total test classes | 25 |
| Total tests | 197 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |

All 197 tests pass.

---

## Test Classes

| Class | Tests | Category |
|---|---:|---|
| `ChunkStateTransitionTest` | — | Unit — chunk state machine transitions |
| `ChunkTensionPersistenceTest` | — | Unit — NBT serialization/deserialization, pruning |
| `CrossLanguageParityTest` | — | Unit — equation parity check (Java vs reference) |
| `FieldDepthDynamicsTest` | — | Unit — field depth accumulation and decay |
| `FieldDerivativeParityTest` | — | Unit — derivative computation consistency |
| `MemoryThresholdScanTest` | — | Unit — memory formation threshold scan |
| `MiningRateDecayTest` | — | Unit — mining rate exponential decay |
| `RuntimeFidelityTest` | — | Unit — runtime parameter matching |
| `StructuralResistanceTest` | — | Unit — structural resistance attenuation |
| `SubstrateFieldPortTest` | — | Unit — field port compatibility |
| `SubstrateStateTest` | — | Unit — substrate state initialization |
| `TensionThresholdsTest` | — | Unit — threshold ordering and validity |
| `ZeroInputBaselineTest` | — | Unit — zero-input stability |
| `SpawnProbabilityTest` | 10 | Unit — wraith/serpent spawn probability math |
| `TensionManagerTest` | 7 | Unit — tension manager and event triggers |
| `RegionEcologyManagerTest` | 2 | Unit — ecology policy under sustained activity |
| `ExperimentLoggerTest` | 11 | Unit — telemetry logger output format |
| `ResourceRegenerationActuatorTest` | 5 | Unit — actuator null/edge cases |
| `SettlementStructureActuatorTest` | 23 | Unit — frontier marker cooldown logic |
| `VillageActuatorTest` | 4 | Unit — village actuator null/edge cases |
| `InterpretationEngineTest` | 4 | Unit — interpretation engine immutability |
| `SpatialBehaviorHelperTest` | — | Unit — spatial behavior helper |
| `NegativeSleepReliefTest` | — | Unit — negative impulse (sleep relief) |
| `SleepReliefPerturbationTest` | — | Unit — sleep relief perturbation |
| `ResearchPlayerDeterminismTest` | — | Unit — research bot determinism |

---

## Nature of Tests

All tests are **unit tests** running without a live Minecraft server. They test:
- Pure equation implementations (FieldDerivative, SubstrateState)
- Data structures (ChunkTensionData, NBT serialization)
- Threshold constants and their ordering
- Actuator logic with mock/null inputs
- Logger format contracts

**These tests do NOT verify:**
- Live Minecraft event dispatch
- Client rendering or visual effects
- Actual world-state changes in a running game
- Cross-session save/reload behavior in a live server
- Integration between the substrate and the Minecraft world state

Unit test passage confirms the isolated logic components are internally consistent. It does not establish that the system works as intended in a live Minecraft session.

---

## Source Revision Note

Tests were run against the **current working tree** (HEAD 71cdc88, dirty). The run being analyzed was produced by an **unknown git commit**. The test suite passes against the current code, but the current code may differ from the code that produced the run. This caveat applies to all test results reported here.

---

## Python Independent Verification

```
python3 analysis/forensic_audit_30k_2026-10-24T23-47-31/audit_phase1_to_10.py
```

Exit code: 0. Independent equation fixture pass: **8/8**. These tests are separate from the Gradle suite and verify the Python reimplementation of `FieldDerivative.computeUnified()` against hand-derived expected values.
