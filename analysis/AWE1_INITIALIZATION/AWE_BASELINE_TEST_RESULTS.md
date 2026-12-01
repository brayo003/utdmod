# AWE-0 — Baseline Test Results

**Commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Branch:** `main`
**Date:** 2026-11-18
**Purpose:** record the test state *before* any AWE behaviour was introduced, so later changes can
be attributed correctly.

---

## 1. Repository state at baseline

`git rev-parse HEAD`:

```
6a997755b235f5bd84590bc8d583b8cd8560973e
```

`git status --porcelain` at audit start: **339 entries**. These are pre-existing and unrelated to
AWE. They include:

- deleted historical Markdown reports at the repository root,
- modified `bin/main/...` compiled resources and class files,
- modified `analysis/data/run*.parquet`,
- pre-existing untracked files including `CHANGELOG.md`, `INNA_EVIDENCE_STAGE/`, `assets/`,
  `src/main/java/com/utdmod/ecology/VisualPattern.java`,
  `src/test/java/com/utdmod/ecology/RegionEcologyVisualWiringTest.java`, and
  `simulation_lab/reference/contract/source_hashes.txt`.

No pre-existing change was reverted, stashed, committed or overwritten. The only additions made for
this stage are under `analysis/` (this document and the AWE-0 siblings).

The reference contract manifest is **untracked** at this commit:

```
?? simulation_lab/reference/contract/source_hashes.txt
sha256 = e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5
entries = 30
```

This is recorded as a pre-existing condition. It was not refreshed.

---

## 2. Baseline unit test run

Command:

```bash
./gradlew cleanTest test --offline --console=plain
```

`cleanTest` is required: without it, Gradle reports `Task :test UP-TO-DATE` and produces no fresh
evidence. Result:

```
BUILD SUCCESSFUL
```

Parsed from `build/test-results/test/*.xml` (not from console text):

| Metric | Value |
|---|---|
| Result files | 127 |
| Tests | **980** |
| Failures | **0** |
| Errors | **0** |
| Skipped | **0** |

**Verdict: PASS.** No pre-existing test failure exists to misattribute to AWE.

---

## 3. Baseline reference self-test

Command:

```bash
./gradlew verifyReference --offline --console=plain
```

Result:

```
PASS contract.accept
PASS contract.reject_on_mismatch
PASS zero_state_initialization
PASS production_parameter_defaults
PASS five_tick_cadence_and_input_consumption
PASS quarter_second_timer_increment
PASS pre_step_double_buffer_ordering
PASS single_cell_hand_calculation
PASS unloaded_neighbor_is_not_zero_state
PASS deterministic_output
PASS no_minecraft_runtime_startup
PASS no_production_source_modification
PASS observation_gate_mirrors_match_production
PASS single_cell_parity_with_offline_replay
PASS mining_rate_multiplier_and_aspects
PASS modal_integration_and_observation

SELF-TEST SUMMARY: passed=16 failed=0
```

**Verdict: PASS.** The headless harness reproduces production arithmetic and cadence, verifies the
pinned contract, and confirms no Minecraft runtime startup.

---

## 4. Test coverage relevant to AWE

The totals below are per result file from the same baseline run. They are grouped by the subsystems
AWE will touch. All counts are `failures=0, errors=0, skipped=0`.

### 4.1 Substrate field

| Suite | Tests |
|---|---:|
| `tension.ZeroInputBaselineTest` | 5 |
| `tension.FieldDerivativeParityTest` | 6 |
| `tension.FieldContractDynamicsTest` | 6 |
| `tension.FieldDepthDynamicsTest` | 9 |
| `tension.SubstrateStateTest` | 3 |
| `tension.SubstrateFieldPortTest` | 1 |
| `tension.RegionalBaselineTest` | 7 |
| `tension.TransportStabilityTest` | 8 |
| `tension.TransportConservationTest` | 3 |
| `tension.StructuralResistanceTest` | 11 |
| `tension.StructuralResistancePositiveFormationTest` | 6 |
| `tension.MemoryThresholdScanTest` | 17 |
| `tension.SpatialSamplerCoverageTest` | 6 |
| `tension.CrossLanguageParityTest` | 7 |
| `tension.RuntimeFidelityTest` | 2 |
| `tension.StageEAcceptanceGateTest` | 5 |
| `tension.ParameterConnectivityTest` | 2 |
| `tension.CoefficientSensitivityTest` | 1 |

Important: `ZeroInputBaselineTest` asserts the zero-input fixed point at the equation level and
documents the intended `A=M=D=B=0` trivial attractor. The AWE-0 reference experiments confirm the
same property at the full integration-loop level.

### 4.2 Substrate persistence and lifecycle

| Suite | Tests |
|---|---:|
| `tension.ChunkTensionPersistenceTest` | 24 |
| `tension.ChunkTensionSerializationRemediationTest` | 12 |
| `tension.ChunkTensionTtlPersistenceTest` | 6 |
| `tension.ChunkTensionFreezeSemanticsTest` | 4 |
| `tension.ChunkStateTransitionTest` | 5 |
| `tension.ImpulseSchedulingContractTest` | 7 |

### 4.3 Interpretation and actuators

| Suite | Tests |
|---|---:|
| `interpretation.InterpretationEngineTest` | 4 |
| `interpretation.RegionalWeatherCoordinatorTest` | 15 |
| `interpretation.DeepHistoryNormalizationTest` | 6 |
| `interpretation.SpatialSurfaceResolutionTest` | 9 |
| `field.ActuatorEvaluationTelemetryTest` | 25 |
| `field.MobBehaviorActuatorTest` | 9 |
| `field.ResourceRegenerationActuatorTest` | 11 |
| `field.SettlementStructureActuatorTest` | 23 |
| `field.VillageActuatorTest` | 4 |
| `field.PathGateTelemetryTest` | 4 |
| `field.RoadWearCompositionLatticeTest` | 7 |

There is **no** test for `WeatherActuator` execution through `FieldActuatorRegistry`, consistent
with it being registered but skipped in `actuateAll`.

### 4.4 Ecology and succession

| Suite | Tests |
|---|---:|
| `ecology.SuccessionModelTest` | 23 |
| `ecology.SuccessionStateTest` | 13 |
| `ecology.EcologySuccessionTest` | 13 |
| `ecology.LocalEcologyStateTest` | 13 |
| `ecology.SpatialEcologyTest` | 17 |
| `ecology.VisualPatternTest` | 22 |
| `ecology.RegionEcologyManagerTest` | 2 |
| `ecology.RegionEcologyRegistrationTest` | 3 |
| `ecology.RegionEcologyDisturbanceTest` | 15 |
| `ecology.RegionEcologyLocalLifecycleTest` | 10 |
| `ecology.RegionEcologyCacheLifecycleTest` | 5 |
| `ecology.RegionEcologyVisualWiringTest` | 4 |
| `ecology.RegionHistoryCounterTest` | 7 |

`SuccessionModelTest.holdWhenThereIsNeitherDisturbanceNorSupport` explicitly encodes the current
stationary behaviour that AWE-2.5 must replace with an autonomous (but condition-dependent)
process. This test must be **replaced deliberately with evidence**, not weakened.

### 4.5 Region state and persistence

| Suite | Tests |
|---|---:|
| `core.RegionPersistentStateTest` | 16 |
| `core.RegionPersistentStateSuccessionTest` | 5 |
| `core.RegionPersistentStateLocalEcologyTest` | 8 |
| `core.RegionIdentityTest` | 10 |
| `core.RegionRestorationTest` | 11 |
| `core.TerrainSystemIntegrationTest` | 9 |
| `core.TensionManagerTest` | 7 |

---

## 5. Baseline AWE-0 reference experiments

These are **new evidence**, not part of the pre-existing suite. They are separate from the 980 tests
and are not counted as tests.

Command pattern:

```bash
./gradlew runReference --offline --console=plain \
  -PrefArgs="--config analysis/AWE_ZERO_INPUT/configs/<config>.properties \
             --out analysis/AWE_ZERO_INPUT/runs/<run>"
```

| Run | Grid | Steps | Final global tension | Trajectory SHA-256 |
|---|---|---|---|---|
| `Z1_stationary_zero` | 5×5 | 400 | `0.000000000000` | `31aa07bb8ce118ef6f71158771405fee7f16299c94a7af568d433ee6375d1ef3` |
| `Z2_uniform_relaxation` | 5×5 | 400 | `0.132121724084` | `e9f826b68ffc5209c17716f31340600a4bdb45176b6004131a655599a421d465` |
| `Z3_spatial_perturbation` | 5×5 | 400 | `0.005989387418` | `4c07081c29abdab4d56a2f2bfcf7f6106ac8405ddbc14f89f1da17cdfa394a57` |

Each run reports `CONTRACT OK entries=30`. Results and interpretation are in
`analysis/AWE_EXISTING_FIELD_MATHEMATICS.md` §7.

Automated re-check:

```bash
python3 analysis/AWE_ZERO_INPUT/tools/verify_zero_input.py
```

Last result: **20 passed / 0 failed** (`analysis/AWE_ZERO_INPUT/logs/VERIFICATION_RUN.txt`).
The verifier checks the Z1 fixed point, all four analytic first-step derivatives of Z2, monotone
decay, neutral S, Z3 dissipation, and the three pinned trajectory digests.

---

## 6. What the baseline does NOT cover

| Area | Status | Note |
|---|---|---|
| AWE environmental state / processes | **NOT IMPLEMENTED** | No source, no tests |
| AWE endogenous forcing | **NOT IMPLEMENTED** | No source, no tests |
| AWE source attribution | **NOT IMPLEMENTED** | No source, no tests |
| AWE dormant evolution | **NOT IMPLEMENTED** | No source, no tests |
| Autonomous primary succession | **NOT IMPLEMENTED** | `SuccessionModel` requires disturbance/recovery input |
| Ecological succession process variables (P, G, Hs, V, N, L, C) | **NOT IMPLEMENTED** | `demo/slim/skim` §3 model is not in the code |
| S1–S10 succession experiments | **NOT IMPLEMENTED** | No experiment definitions |
| AWE scaling / pre-gameplay gate | **NOT IMPLEMENTED** | No AWE workload exists yet |
| Live Minecraft gameplay | **NOT EXERCISED** | Not launched by instruction |
| Live server registration of ecology | **NOT EXERCISED** | Registration verified in source and tests only |

---

## 7. Reproduction instructions

```bash
# 1. Baseline unit tests (fresh execution is mandatory)
./gradlew cleanTest test --offline --console=plain

# 2. Parse results, do not trust console summary
python3 - <<'PY'
import glob, xml.etree.ElementTree as ET
tests=fails=errors=skipped=0
files=glob.glob('build/test-results/test/*.xml')
for f in files:
    r=ET.parse(f).getroot()
    tests+=int(r.get('tests',0)); fails+=int(r.get('failures',0))
    errors+=int(r.get('errors',0)); skipped+=int(r.get('skipped',0))
print(f"files={len(files)} tests={tests} failures={fails} errors={errors} skipped={skipped}")
PY

# 3. Reference self-test
./gradlew verifyReference --offline --console=plain

# 4. AWE-0 zero-input experiments
for z in Z1_stationary_zero Z2_uniform_relaxation Z3_spatial_perturbation; do
  ./gradlew runReference --offline --console=plain \
    -PrefArgs="--config analysis/AWE_ZERO_INPUT/configs/$z.properties \
               --out analysis/AWE_ZERO_INPUT/runs/$z"
done
```

The parsed totals must read `files=127 tests=980 failures=0 errors=0 skipped=0` on an unchanged
checkout. Any later deviation is attributable to a deliberate change and must be explained.

---

## 8. Verdicts

| Item | Verdict |
|---|---|
| Baseline unit suite | **PASS** (980 / 0 / 0 / 0) |
| Baseline reference self-test | **PASS** (16 / 0) |
| Baseline contract verification | **PASS** (30 entries) |
| Pre-existing failures attributable to AWE | **NONE** |
| Zero-input stationary reproduction | **PASS** |
| Zero-input relaxation reproduction | **PASS** |
| Zero-input spatial dissipation reproduction | **PASS** |
| AWE functional coverage | **NOT IMPLEMENTED** |
| Live gameplay coverage | **NOT EXERCISED** |
