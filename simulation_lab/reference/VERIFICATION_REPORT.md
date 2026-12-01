# Phase 1 / Phase 2 / Phase 3 Verification Report

**Date:** 2026-11-14
**Environment:** Linux, Java 17 toolchain, Fabric Loom 1.4.6, Gradle 8.6, no Minecraft process.
**Rule:** only executed checks are reported as PASSED. Source inspection and compilation are
reported separately and are never presented as runtime verification.

Sections 1–10 are the Phase 1 record (retained verbatim below). Section 11 records Phase 2.
Section 12 records Phase 3.

Verdict categories are kept separate:

1. independent arithmetic;
2. production-class reuse;
3. orchestration parity;
4. determinism;
5. Minecraft integration fidelity.

**Minecraft integration fidelity is NOT VERIFIED.** No client or server was launched.

---

## 1. Repository preservation

Commands:

```bash
git status --porcelain > /tmp/opencode/utd_phase1/git_status_before.txt   # before edits
git status --porcelain > /tmp/opencode/utd_phase1/git_status_after.txt    # after implementation
comm -23 <(sort before) <(sort after)   # removed entries
comm -13 <(sort before) <(sort after)   # added entries
```

| Check | Result |
|---|---|
| Branch | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Dirty/untracked entries before | 249 |
| Dirty/untracked entries after | 251 |
| Entries removed or overwritten | **0** |
| Entries added | ` M build.gradle`, `?? simulation_lab/reference/` |
| Untracked `ActionBarQueue.java` preserved | yes |
| User deletions preserved | yes (0 removed entries) |

No `git clean`, `git reset`, `git checkout`, `git restore`, `git stash` or `git add -A` was run.

### Root `build.gradle`

| State | SHA-256 |
|---|---|
| Before | `0c52ce073429daccff99e72692ffe3ef8843f3b9c03722cfb9683e3315a15518` |
| After | `4ec5d5aadae424a968b894a1868f153059593128f89ae522e81d22d032fa2d17` |

Only the `reference` source set, configurations and three tasks were added; no production
configuration was altered.

### Production source modification

All twelve Phase 0 core hashes and all 30 contract hashes were re-verified after implementation.
`ContractVerifier` reports `CONTRACT OK entries=30`, so no consumed production source changed.

### Consumed sources dirty relative to HEAD

Eight consumed production files carry pre-existing user modifications. Their **working-tree**
hashes are pinned; HEAD is not the fidelity baseline.

```text
 M src/main/java/com/utdmod/core/RegionManager.java
 M src/main/java/com/utdmod/core/TensionServerTick.java
 M src/main/java/com/utdmod/event/TensionEvents.java
 M src/main/java/com/utdmod/field/GrassWearActuator.java
 M src/main/java/com/utdmod/research/ResearchPerturbationBridge.java
 M src/main/java/com/utdmod/tension/AspectType.java
 M src/main/java/com/utdmod/tension/ChunkTensionManager.java
 M src/main/java/com/utdmod/tension/TensionThresholds.java
```

The untracked `ActionBarQueue.java` is preserved but not consumed by the reference runner, so it is
not part of the equation contract.

---

## 2. Build integration

Command:

```bash
./gradlew compileReference --console=plain
```

First execution exposed five real compile errors (duplicate `aspectExposure` field, missing
`getDepth` getter in a self-test). They were fixed in reference code only. Re-run:

```text
> Task :compileReferenceJava
BUILD SUCCESSFUL in 4s
```

| Check | Result | Evidence |
|---|---|---|
| Reference source set resolves production classes | PASS | compiled against `sourceSets.main.output` |
| Mapped Minecraft classpath resolves | PASS | `ChunkPos`, `ParameterSet.runtime()` linked |
| Runner does not launch Minecraft | PASS | plain `JavaExec`, source scan, self-test property check |
| Existing test configuration unchanged | PASS | `./gradlew test` still runs 615 tests |
| No production class duplicated in reference tree | PASS | reference package contains only new classes |

---

## 3. Contract verification

Manifest: `simulation_lab/reference/contract/source_hashes.txt`
Manifest SHA-256: `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`
Entries: 30.

| Check | Command | Result | Evidence |
|---|---|---|---|
| Acceptance | `./gradlew verifyReference` | PASS | `contract.accept` |
| Mismatch rejection | self-test | PASS | mutated first hash → `CHANGED` problem, `ok=false` |
| Runner gate | `./gradlew runReference -PrefArgs="--contract-only"` | PASS | `CONTRACT OK entries=30 …` |
| No implicit refresh | source inspection | PASS | refresh exists only in `refreshReferenceContract` with confirmation property |

---

## 4. Self-test harness

Command:

```bash
./gradlew verifyReference --console=plain
```

Actual result:

```text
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
BUILD SUCCESSFUL
```

### Category mapping

| Test | Category | Notes |
|---|---|---|
| `contract.accept`, `contract.reject_on_mismatch` | independent contract check | no production execution needed |
| `zero_state_initialization` | production-class reuse | constructor defaults |
| `production_parameter_defaults` | production-class reuse | exact constants |
| `five_tick_cadence_and_input_consumption` | independent arithmetic + orchestration | impulses at ticks 1/6 consumed at 5/10 |
| `quarter_second_timer_increment` | independent arithmetic | 0 → 0.25 s after one step |
| `pre_step_double_buffer_ordering` | independent arithmetic + orchestration | right cell receives pre-step left state; value matches direct production transport call |
| `single_cell_hand_calculation` | independent arithmetic | A = 0.003087, EWMA = 0.0021, dS = 0 |
| `unloaded_neighbor_is_not_zero_state` | production-class reuse + orchestration | absent ≠ zero; persisted-unloaded still contributes |
| `deterministic_output` | determinism | two runs, identical hash |
| `no_minecraft_runtime_startup` | Minecraft fidelity guard | source scan + absent `fabric.dli.main` |
| `no_production_source_modification` | contract | all hashes match |
| `observation_gate_mirrors_match_production` | production-class reuse | reflective equality with private production helpers |
| `single_cell_parity_with_offline_replay` | consistency | matches existing `OfflineFieldReplay`; not independent correctness |
| `mining_rate_multiplier_and_aspects` | independent arithmetic | `0.042 + 0.042*1.12`; forestry aspect 0.05/0.03 |
| `modal_integration_and_observation` | production-class reuse | intensity `0.08/1.08`, exposure `intensity*0.01` |

### Independent hand calculation

Impulse `0.042` into a zero cell (`S = 0.5`):

```text
effectiveExternal = 0.042 * (1 - 0.60*0.5) = 0.0294
susceptibility    = 0.15
dA                = 0.70 * 0.0294 * 0.15 = 0.003087
burstEwma         = (0.042 - 0) * 0.05 = 0.0021
S                 = 0.5 (neutral; no stable activity, timer 0)
```

Observed: `A = 0.003087`, `burst_ewma = 0.0021`, `dS = 0`, `s_impulse_loss = 0`.

---

## 5. Smoke experiment

Command:

```bash
./gradlew runReference --console=plain
```

Actual output:

```text
CONTRACT OK entries=30 manifestSha256=2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725
EXPERIMENT: phase1_smoke [PHASE1/CLASS_A] grid=5x5 ticks=200 every=5 modal=false
integration.steps=40 records=1025 globalTension=0.000474717213
output.dir=simulation_lab/reference/reports/phase1_smoke
trajectory.sha256=9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
WARNING: modal disabled: aspect channels remain at production zero (no-op)
CONTRACT: 2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725
PARAMETERS: 19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97
BUILD SUCCESSFUL
```

Files written:

| File | Size | Purpose |
|---|---|---|
| `trajectory.csv` | 949,258 bytes | deterministic 75-column observation |
| `trajectory.sha256` | 81 bytes | output digest |
| `parameters.txt` | 3,586 bytes | effective parameter set |
| `run_info.properties` | 1,144 bytes | provenance/metadata |

Record accounting: 25 step-0 records + 40 integration steps × 25 cells = 1,025 records.

---

## 6. Fixtures executed

All seven fixtures ran headlessly through `runReference`:

| Fixture | Grid | Ticks | Steps | Records | SHA-256 |
|---|---|---|---|---|---|
| `phase1_smoke` | 5×5 | 200 | 40 | 1025 | `9212530b…d4905058` |
| `zero_state` | 1×1 | 100 | 20 | 21 | `6a72357e…680bf6c7` |
| `single_step` | 1×1 | 5 | 1 | 2 | `996c51fb…78631bda` |
| `gates_timers` | 1×1 | 25 | 5 | 6 | `1983335f…c7d79c8d` |
| `transport_symmetric` | 3×1 | 25 | 5 | 18 | `9484993c…34f700135` |
| `unloaded_boundary` | 3×1 | 25 | 5 | 6 | `c52ae7d1…8b20bdc9` |
| `modal_aspects` | 1×1 | 25 | 5 | 6 | `837371f1…9e308315` |

`zero_state` preserves `A=M=D=B=0`, `S=0.5`, global tension `0.0` for all 20 steps.
`gates_timers` starts with pre-qualified timers: memory gate `1.0`, stability gate rises
`0.001388…` after the first 0.25 s increment.

---

## 7. Determinism

Two complete runs of `phase1_smoke`:

```text
run 1: 9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
run 2: 9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
cmp: RUNS BYTE-IDENTICAL
```

Two complete runs of `modal_aspects`:

```text
837371f12b041db117ac5353bf66bd0030ea432c2c90f6be3ee4b7449e308315
837371f12b041db117ac5353bf66bd0030ea432c2c90f6be3ee4b7449e308315
diff: identical
```

The self-test additionally runs its 3×3 schedule twice and compares hashes.

Configuration hash (smoke): `e21e72f0d6a254b1de752f282438b4cf3c652ed1921fa7add510e929d9350ea7`.
Parameter hash: `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`.

---

## 8. Existing test suite

Command:

```bash
./gradlew test --console=plain
```

Result:

```text
BUILD SUCCESSFUL in 10s
```

JUnit XML totals: **88 suites, 615 tests, 0 failures, 0 errors, 0 skipped**.
No test environment or production source set was changed.

---

## 9. Minecraft launch check

| Check | Result |
|---|---|
| `runClient` / `runServer` invoked | no |
| `runReference` is a plain `JavaExec` | yes |
| `fabric.dli.main` / `fabric.gameJarPath` present during self-test | no |
| Forbidden runtime tokens in reference sources (excluding the scanner itself) | none |
| Running Minecraft/fabric process after phase | none |
| Minecraft integration fidelity | **NOT VERIFIED** |

---

## 10. Failed or unexecuted checks

| Item | Status | Reason |
|---|---|---|
| Live-world orchestration parity | NOT EXECUTED | requires Minecraft server; out of Phase 1 scope |
| Region lifecycle | MISSING | infrastructure not implemented |
| Path formation | MISSING | infrastructure not implemented |
| Ecology / actuators | MISSING | out of Phase 1 scope |
| NBT persistence round-trip | NOT EXECUTED | no save/load harness |
| Player event gating | MISSING | requires Fabric runtime |
| Global variance/max/storm observation | MISSING | only mean recorded |

No failure was hidden, weakened or worked around by changing production code.

---

## 11. Phase 2 verification

**Scope:** direct production oracle, golden parity, independent arithmetic, determinism, regression.

### 11.1 Protection and contract

| Check | Result |
|---|---|
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged) |
| Porcelain entries | 251 (unchanged) |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (unchanged) |
| `ContractVerifier` | `CONTRACT OK entries=30` on every run |
| Production source modification | none (all 30 hashes match) |
| `build.gradle` Phase 2 SHA-256 | `2f18211b11361d17066b035f4483dff2e1bb7ff1911e9fd625d6139065bff50b` |
| `build.gradle` delta | two `JavaExec` tasks only |

The pre-Phase-2 `build.gradle` hash was
`4ec5d5aadae424a968b894a1868f153059593128f89ae522e81d22d032fa2d17`; the original pre-Phase-1
hash was `0c52ce073429daccff99e72692ffe3ef8843f3b9c03722cfb9683e3315a15518`.

### 11.2 Independent arithmetic (`verifyPhase2Arithmetic`)

```text
PASS mining_base_mapping
PASS zero_input_stability
PASS single_impulse_hand_calculation
PASS mining_rate_accumulation
PASS five_tick_cadence
PASS snapshot_isolation
PASS transport_symmetry
PASS burst_ewma_decay
PASS memory_timer_qualification_and_reset
PASS modal_intensity_arithmetic
PASS forestry_centre_impulse
PASS global_mean_arithmetic
PASS structural_resistance_evolution
PASS sleep_relief_decreases_activation

PHASE 2 ARITHMETIC SUMMARY: passed=14 failed=0
```

Expected values are derived from documented equations and production constants, never from the
reference runner. Notable derivations: `dA = 0.003087`, mining accumulation `0.14112`, burst EWMA
`0.05·0.95ⁿ`, forestry centre `0.0018375`, modal `I = 0.08/1.08`.

### 11.3 Production execution (`verifyProductionParity`)

```text
CONTRACT OK entries=30 manifestSha256=2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725
PASS fixture_gates ...
...
PASS fixture_zero_state cells=698 ...
PARITY SUMMARY: fixtures=28 status=PASS
```

| Metric | Value |
|---|---|
| Fixtures | 28 (all PASS) |
| Compared values | 39,602 |
| Max absolute difference | `5.551115123125783e-17` |
| Max relative difference | `8.152982403955336e-15` |
| Largest fixture | `phase1_smoke`, 26,078 values, max abs `4.337e-19` |

The oracle executes the real `integrateAllSubstrateStates`, `ChunkTensionManager` input methods,
`ResearchPerturbationBridge` aspects and `TensionManager.recompute`. Evidence:
`reports/phase2/golden/*.csv` and `reports/phase2/parity_results.csv`.

### 11.4 Phase 1 regression

```text
SELF-TEST SUMMARY: passed=16 failed=0
```

The smoke fixture reproduced its exact Phase 1 hash:

```text
integration.steps=40 records=1025 globalTension=0.000474717213
trajectory.sha256=9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058
```

The source-scan check now exempts `ProductionOracle`/`ProductionParityHarness` from class-name
tokens and scans them for runtime-launch tokens instead; no Minecraft process is started.

### 11.5 Determinism

Two consecutive parity runs produced byte-identical CSVs across all 29 Phase 2 artifacts
(`diff` empty).

### 11.6 Existing JUnit suite

```text
BUILD SUCCESSFUL
```

JUnit XML totals: **88 suites, 615 tests, 0 failures, 0 errors, 0 skipped**.

### 11.7 Phase 2 defects closed

| Defect | Evidence | Fix |
|---|---|---|
| Mining typed block id ignored unless overridden | `p2_04` initially saw `stone` base | typed `blockId` is authoritative |
| Forestry out-of-grid neighbours dropped | `p2_16b` | materialized persisted unloaded halo states |

### 11.8 Unexecuted Phase 2 checks

| Item | Status | Reason |
|---|---|---|
| Live Minecraft event pathways | NOT VERIFIED | no runtime |
| Region/path/ecology/actuators | MISSING | infrastructure not implemented |
| NBT persistence round-trip | MISSING | no save/load harness |
| Live orchestration feedback (interpretation, weather, presentation, spawns) | NOT VERIFIED | no runtime |
| Full metric columns in `trajectory.csv` | PARTIAL | oracle proves them; CSV still writes mean only |

No production source was modified to make any check pass.

---

## 12. Phase 3 verification

**Scope:** region lifecycle, path decision layer, persistence codec, actuator decisions,
event-pathway magnitudes/aspects and the F01–F14 experiment-definition framework. No F01–F14
scientific sweep was executed.

### 12.1 Preservation and contract

| Check | Result |
|---|---|
| Branch / HEAD | `main`, `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Dirty/untracked entries before Phase 3 | 251 |
| Dirty/untracked entries after Phase 3 | 251 |
| New top-level status entries | none (Phase 3 files live under the pre-existing untracked `simulation_lab/reference/` directory) |
| Untracked `src/main/java/com/utdmod/core/ActionBarQueue.java` | preserved |
| User deletions | preserved (porcelain count unchanged) |
| Destructive git commands | none (`reset`, `clean`, `checkout`, `restore`, `stash`, `add -A`) |
| Root `build.gradle` before / after | `2f18211b11361d17066b035f4483dff2e1bb7ff1911e9fd625d6139065bff50b` / `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (unchanged) |
| Contract verification | `CONTRACT OK entries=30` |
| Production sources modified by Phase 3 | **none** |

The only tracked file changed by Phase 3 is root `build.gradle` (reference-side tasks). All other
Phase 3 work is under `simulation_lab/reference/`. Pre-existing user modifications under
`src/main/java` remain untouched; the 30 consumed sources still match their pinned hashes.

### 12.2 Mechanism results

```text
CONTRACT OK entries=30 manifestSha256=2f1ce0ed...
REGION                 units=13 checks=441 failures=0
PATH                   units=16 checks=631 failures=0
PERSISTENCE            units=12 checks=97 failures=0
ACTUATOR               units=4 checks=71 failures=0
EVENT                  units=10 checks=311 failures=0
EXPERIMENT-FRAMEWORK   units=14 checks=179 failures=0
  classes[A=13,B=1,C=0,D=0] readiness={READY=14}
PHASE 3 SUMMARY: failures=0
```

| Harness | Command | Result |
|---|---|---|
| Regions | `./gradlew verifyPhase3Regions` | 13 fixtures / 21 refreshes / 441 comparisons / 0 failures |
| Paths | `./gradlew verifyPhase3Paths` | 16 fixtures / 631 comparisons / 0 failures |
| Persistence | `./gradlew verifyPhase3Persistence` | 12 cases / 97 checks / 0 failures |
| Actuators | `./gradlew verifyPhase3Actuators` | 4 fixtures / 71 comparisons / 0 failures; 9 catalogue entries |
| Events | `./gradlew verifyPhase3Events` | 10 pathways / 311 checks / 0 failures |
| Experiments | `./gradlew verifyPhase3Experiments` | 14 specifications / 179 checks / 0 failures; no sweep |
| Combined | `./gradlew verifyPhase3` | all of the above; `failures=0` |

Evidence is under `simulation_lab/reference/reports/phase3/` (58 files): region/path/persistence/
actuator/event CSVs and per-family `run_manifest.properties` plus readiness tables.

### 12.3 Region evidence

- Candidate selection, loaded eligibility, 4-connectivity, creation, per-refresh IDs, centroid,
  size, mean/max tension, age, maturity, state classification, inheritance, split, merge,
  disappearance and reformation were compared against the real `RegionManager.refresh`.
- Regions are matched by canonical chunk-set key, never by ID. IDs are allocated per refresh and
  are not persistent; inheritance is by best chunk overlap.
- `fractured_state` classifies as `FRACTURED`; diagonal-only chunks do not merge; unloaded chunks
  are ineligible; threshold boundary is inclusive at the production comparison.

### 12.4 Path evidence

- Corridor strength, neighbour selection, transport differences, eligibility/tendency thresholds,
  `CREATE_ROAD`, direction, existing-path detection, cooldowns and loaded boundaries were compared
  against the production decision layer.
- `CREATE_ROAD` requires `corridorStrength >= 0.008`, `activation >= 0.005` and
  `persistenceTicks >= 3`; the gates were exercised at and below their boundaries.
- Block mutation is modelled by `PathMutationEmulator` (`GRASS_BLOCK→DIRT_PATH`,
  `DIRT→COARSE_DIRT`) and is explicitly **NOT VERIFIED** against Minecraft.

### 12.5 Persistence evidence

- Exact production `ChunkTensionData.writeNbt/fromNbt` and `ModalState.writeNbt/fromNbt` round-trip.
- Verified: full field round-trip; transient impulses not persisted; missing activation creates no
  substrate; missing resistance defaults to `0.5`; explicit resistance `0.0` is preserved;
  non-finite values are sanitized; invalid chunk-state ordinal → `STABLE`; legacy `localTensions`;
  v1→v2 modal migration; contract-id alias; modal tag omitted when modal is disabled; loaded
  candidate filtering.
- The file layer is a synthetic `PersistentStateManager` directory. Real world save-file I/O is
  PARTIAL / NOT VERIFIED.

### 12.6 Actuator evidence

- Ore gate is strict `> 0.05`; a potential of exactly `0.05` is ineligible and the removed
  `CONTINUE_MINING` bypass does not restore eligibility.
- Ore target Y is `-1..-32`; vein size is `1..4`.
- Cooldown is 600 ticks inclusive; cleanup removes entries strictly older than 1200 ticks.
- Crop/surface gate is `RECOVER || successionPotential > 0.42`; because the production gate is
  inline inside `actuate` and touches the block registry, this check is a **CLASS B reference-model
  versus hand-derived expectation**, written to `crop_gate_gate_vs_expected.csv` and never labelled
  production parity.
- Grass wear, settlement, village, mob, particle and weather entries are catalogued with decision/
  mutation separation; only decision arithmetic is verified. Weather is not active in the registry.

### 12.7 Event-pathway evidence

- 10 pathways / 311 checks: movement, sleep, portal, enchant, ritual, bulk build, deep mining,
  forestry, combat, external API.
- Aspect vectors were checked element-by-element against `AspectContributionTable`; modal inputs
  were applied through the production bridge.
- Forestry centre/neighbour magnitudes, combat variants, mining base mapping and rate multiplier
  were executed against a constructor-bypassed world.
- Production constants were read by reflection and source anchors were checked for inline literals.
- `SubstrateEventValidator` accept/reject rules and `SubstrateEventSink` modal/impulse writes were
  executed headlessly.
- Fidelity is split into `magnitudeFidelity`, `aspectFidelity`, `entryFidelity` and
  `overallFidelity`. Live Fabric entry hooks remain PARTIAL / CLASS D.

### 12.8 Experiment framework evidence

- 14/14 specifications load and validate all 15 points; ids are unique and complete.
- CLASS separation: 13 CLASS A, 1 CLASS B, 0 CLASS C, 0 CLASS D. CLASS_A declares no overrides;
  CLASS_B opens a guarded `ParameterOverrideSession` and restores the production singleton.
- Every reference config parses through `ReferenceConfig`; family/class/grid are consistent.
- Manifests record `framework.version = phase3-framework-v1`, contract/spec/config/initial/
  schedule/parameter hashes, seed, replication, `output.hash = not_run`,
  `verification.status = SPEC_VALIDATED_NO_SWEEP` and `sweep.status = NOT_RUN`.
- Mechanism-derived readiness matches every declared readiness; every family is READY.

### 12.9 Determinism

```bash
find simulation_lab/reference/reports/phase3 -type f | sort | xargs sha256sum > before
./gradlew verifyPhase3
find simulation_lab/reference/reports/phase3 -type f | sort | xargs sha256sum > after
diff before after
```

Result: **byte-identical across 58 Phase 3 artifacts**. Phase 2 golden determinism was also
re-checked: **byte-identical across 29 artifacts**.

### 12.10 Regression and JUnit

| Check | Command | Result |
|---|---|---|
| Phase 1 self-test | `./gradlew verifyReference` | **16 / 16 PASS** |
| Phase 2 arithmetic | `./gradlew verifyPhase2Arithmetic` | **14 / 14 PASS** |
| Production parity | `./gradlew verifyProductionParity` | **28 / 28 PASS**; max abs `5.551e-17`; max rel `8.153e-15` |
| JUnit | `./gradlew test` | **88 suites, 615 tests, 0 failures, 0 errors, 0 skipped** |
| Smoke hash | `phase1_smoke` | `9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058` |

### 12.11 Unexecuted Phase 3 checks

| Item | Status | Reason |
|---|---|---|
| F01–F14 scientific sweeps | NOT RUN (by authorization) | Phase 3 is definition/mechanism verification |
| Live Minecraft/Fabric event entry | NOT VERIFIED | no runtime |
| Block/entity mutation | NOT VERIFIED / CLASS D | block registry cannot initialize headlessly |
| Real world save-file I/O | NOT VERIFIED | synthetic `PersistentStateManager` only |
| Region diagnostics | NOT IMPLEMENTED | outside the F01–F14 dependency graph |
| Client rendering/feedback | NOT VERIFIED | no client |
| Region ID persistence | NOT APPLICABLE | production allocates IDs per refresh by design |

No production source was modified to make any check pass. No tolerance was widened in Phase 3.
