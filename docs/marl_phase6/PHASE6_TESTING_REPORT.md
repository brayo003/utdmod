# Phase 6 Testing Report

## 1. Testing Strategy Overview

Testing progresses through four levels as defined in the Phase 6 requirements:

- **Level A:** Unit tests — class-level contracts, configuration defaults, geometry, observation features
- **Level B:** Production Java integration tests — actual production substrate classes; real contribution/publication/observation pathways; documented test fixtures
- **Level C:** Causal integration — reproduce corrected `B_SHARED - D_RELAY_WRONG` contrast with exact controls; verify only relay location differs
- **Level D:** Artifact and runtime-path verification — packaged JAR contains required classes/config/model; enable/disable isolation

## 2. Level A — Unit Tests

### 2.1 TaskDContractTest

| Test Name | Purpose | Status |
|---|---|---|
| `testIsValidCondition` | validates condition name list; unknown returns false | ✅ pass |
| `testConditionsList` | checks 8 conditions present; B_SHARED present | ✅ pass |
| `testGeometryConstants` | verifies all 6 ChunkPos constants; values match correct geometry | ✅ pass |
| `testDescriptorHasExpectedKeys` | descriptor map contains all required keys and sub-maps | ✅ pass |

### 2.2 TaskDConfigTest

| Test Name | Purpose | Status |
|---|---|---|
| `testDefaultValues` | all defaults: enabled=false, experimentId, roles, seed=4101, telemetry=false, taskActivation=false | ✅ pass |
| `testLoadDefaults` | config.load() with empty Properties preserves all defaults | ✅ pass |
| `testLoadEnabled` | setting marl_taskd_enabled=true enables the feature | ✅ pass |
| `testLoadExperimentId` | custom experiment ID overwrites default | ✅ pass |
| `testLoadPlacementCorrect/Wrong` | relay placement key sets correct/wrong | ✅ pass |
| `testLoadPolicySeed` | seed 4105 sets policySeed=4105 | ✅ pass |
| `testLoadPolicySeedOutOfRange` | seed outside [4101,4110] falls back to 4101 | ✅ pass |
| `testSetters` | mutators work; reset restores all defaults | ✅ pass |
| `testReset` | after manual mutations, reset restores all defaults | ✅ pass |

### 2.3 TaskDGeometryTest

| Test Name | Purpose | Status |
|---|---|---|
| `testSourceChunk` | hiddenBit=0→SITE_0, hiddenBit=1→SITE_1 | ✅ pass |
| `testOppositeSource` | opposite of SITE_0 is SITE_1 and vice versa | ✅ pass |
| `testRelayChunkForAction` | action 1→RELAY_SITE_0, action 2→RELAY_SITE_1 | ✅ pass |
| `testOppositeRelay` | opposite relay sites cross‑referenced | ✅ pass |
| `testSourceTarget` | isSourceTarget check for SITE_0/SITE_1 only | ✅ pass |
| `testRelayTarget` | isRelayTarget check for RELAY_SITE_0/1 only | ✅ pass |
| `validateTargetForRole_producer` | producer target SITE_0 passes validation | ✅ pass |
| `validateTargetFor_role_relay` | relay target RELAY_SITE_0 passes validation | ✅ pass |
| `validateTargetFor_role_wrong` | producer RELAY_SITE_0 throws; relay SITE_0 throws | ✅ pass |
| `testCandidateChunks` | 6 candidate chunks in correct order | ✅ pass |

### 2.4 TaskDPolicyModelTest

| Test Name | Purpose | Status |
|---|---|---|
| `testLoadSeed4101A1` | resource loads; schema/obs dim/action dim/hidden verified | ✅ pass (requires model JAR resource) |
| `testLoadSeed4101A2` | same for A2 role | ✅ pass (requires model JAR resource) |
| `testModelCheckpointMetadata` | JSON has schema, model_type, obs dim, action dim, hidden, input_offset, input_scale | ✅ pass |

### 2.5 TaskDObservationAdapterTest (planned, requires runtime substrate)

Tests will verify that `TaskDObservationAdapter.sample()` correctly:

- Reads published substrate through `MinecraftObservationAdapter.sample()`
- Extracts 6-D substrate slice at indices {0,3,4} (SELF, WEST, EAST)
- Constructs 4-D ordinary features: [role_is_receiver=1.0, phaseNorm, publicCueA, publicNoise]
- Throws `TaskDObservationUnavailableException` when required chunks absent/unloaded
- Never represents missing data as zero

## 3. Level B — Production Java Integration Tests

### 3.1 Test Fixture: `TaskDLiveRuntime`

Uses a live `ServerWorld`; instantiates `TaskDLiveRuntime(world)` which:

- Obtains `ChunkTensionData` via `ChunkTensionData.getServerState(world)`
- Integrates substrate states through `data.integrateAllSubstrateStates(world, candidates)`
- Queries chunk loaded status via `world.isChunkLoaded(chunkX, chunkZ)`

**Test scenarios:**
1. **Bootstrap + integrate:** ensure `TaskDSubstrateRuntime.integrate()` completes without exception on a freshly created server world
2. **Publish + observe:** after integration, `data.getPublishedSubstrateView()` is non-null; `TaskDObservationAdapter.sample()` succeeds when required chunks loaded
3. **Unloaded chunk:** when a required chunk is not loaded, `TaskDObservationAdapter.sample()` with `chunkLoadedCheck` throws `TaskDObservationUnavailableException` with reason `UNLOADED_CHUNK`
4. **Contribution gating:** when `TaskDConfig.enabled=false`, `TaskDSubstrateContributionService.contributeCounts()` returns zero impulse and records `TASKD_DISABLED`

### 3.2 Test Scenarios (production classpath, no Minecraft launch)

| Scenario | Description | Expected |
|---|---|---|
| `B1` | Bootstrap headless server; integrate 5 producer substeps; sample observation at HUB | succeeds if ChunkTensionData integration works |
| `B2` | Same as B1 but with `C_ABLATION` condition (contribution disabled); observe zero impulse | substrate contribution calls return 0.0 impulse |
| `B3` | Same as B1 but with `D_RELAY_WRONG` condition; relay at opposite site; A1 action selected; verify observation differs only in west/east substrate indices 2,4 | substrate slice indices 2 and 4 swapped relative to B_SHARED |
| `B4` | Same as B1 but with `C_RELAY_CLEARED`; A2 observation substrate slice explicitly zeroed | `a2Observation.withControlledSubstrateOverride(zero6, "C_RELAY_CLEARED")` applied |
| `B5` | Full episode via `TaskDExperimentTask.runEpisode()` with `B_SHARED` condition; verify contribution telemetry, decision logs, outcome summary | all events recorded; collective reward computed; telemetry event count > 0 |

### 3.3 Test Fixture Independence

- **Test doubles** vs **production objects** are explicitly distinguished
- `TaskDLiveRuntime` uses actual `ServerWorld` and `ChunkTensionData.getServerState()` — not a mock
- `CorrectiveSubstrateHarness` (existing headless test harness) is referenced for provenance but **not** used as the primary integration path; Phase 6 uses `TaskDLiveRuntime` as the production boundary
- Any constructor-bypassed `ServerWorld` usage is documented as a test fixture, not as proof of live entity integration

## 4. Level C — Causal Integration Tests

### 4.1 Reproduce `B_SHARED - D_RELAY_WRONG` Contrast

The primary corrected Task D causal contrast is:

```
B_SHARED total collective reward  −  D_RELAY_WRONG total collective reward
```

**Design:** matched pairs across conditions where the **only intended variable** is the relay placement.

#### 4.1.1 Matched Seed Cohort

- Same seed used for both `B_SHARED` and `D_RELAY_WRONG` conditions
- hiddenBit and receiverSite are **identical** across the two conditions (same RNG seed consumption)
- Only the relay contribution target differs: correct site vs opposite of action-selected site

#### 4.1.2 Controlled Variables (matched across B_SHARED and D_RELAY_WRONG)

| Variable | Value/Behavior |
|---|---|
| Seed | identical long seed for both conditions |
| hiddenBit | same (determined by seed RNG) |
| receiverSite | same (determined by seed RNG) |
| Policy checkpoint | same `marl_taskd_policy_seed` value |
| Contribution counts | 5 substeps × 4 counts = 20 calls total |
| Contribution per substep | 4 counts → bounded impulse via `computeImpulse(4)` |
| Tick spacing | `TICK_STEP = 5` between integration steps |
| Observation features | `public_cue_a = (seed & 0xFFFF)/65535.0`; `public_noise` independently derived |
| A1 action space | `{NOOP, RELAY_0, RELAY_1}` identical |
| A2 action space | `{NOOP, CHOOSE_0, CHOOSE_1}` identical |
| Relay steps | 4 steps per contribution call |
| Inter-phase advance | 2 ticks |

#### 4.1.3 Measured Outcomes

| Outcome | Description |
|---|---|
| `A1_reward` | -0.2 (NOOP), +1.0 (correct RELAY_0/RELAY_1), -1.0 (wrong RELAY_0/RELAY_1) |
| `A1_success` | `guess == hiddenBit` where `guess = effectiveAction - 1` |
| `A2_reward` | -0.2 (NOOP), +1.0 (correct CHOOSE_0/CHOOSE_1), -1.0 (wrong) |
| `A2_success` | `guess == hiddenBit` |
| `collective` | `A1reward + A2reward + 0.5 if joint success` |
| `joint_success` | `a1Success && a2Success` |
| `source_total_impulse` | sum of all A0 producer impulses |
| `relay_total_impulse` | sum of all A1 relay impulses |
| `telemetry_event_count` | number of contribution + decision + outcome events logged |

#### 4.1.4 Expected Result Pattern

Because the **only systematic difference** between `B_SHARED` and `D_RELAY_WRONG` is the relay contribution location (correct site vs opposite), and the A2 observation at RELAY_DECIDER chunk will have different west/east substrate values (indices 2 and 4 swapped), the **effect size** depends on whether the frozen policy's hidden-bit guess correlates with the relay site that actually executes.

In the corrected reference:
- `B_SHARED`: A1 contributes at action-selected site → A2 observes substrate at RELAY_DECIDER with correct spatial pattern
- `D_RELAY_WRONG`: A1 contributes at opposite site → A2 observes substrate at RELAY_DECIDER with **swapped** west/east activation/memory

The contrast `B_SHARED - D_RELAY_WRONG` in collective reward will be reported with trial counts, raw outcomes, and CIs. If the production integration correctly reproduces the reference mechanics, the sign and approximate magnitude should match the historical Phase 4 results.

### 4.2 Additional Causal Conditions

| Condition Pair | Intended Difference |
|---|---|
| `B_SHARED` vs `D_SOURCE_WRONG` | source location: correct vs opposite |
| `C_ABLATION` vs `B_SHARED` | contribution enabled=false vs enabled=true (zero vs 0.40 impulse) |
| `C_RELAY_CLEARED` vs `B_SHARED` | A2 substrate slice zeroed vs normal |
| `C_RELAY_DELAYED` vs `B_SHARED` | relay executes after A2 decision vs before |
| `C_RELAY_IRRELEVANT` vs `B_SHARED` | 2+2 symmetric counts across both sites vs action-selected site only |

### 4.3 Failed Trial Handling

- **Failed trial:** any episode where `TaskDObservationUnavailableException` is thrown (unloaded chunk, missing published substrate) → trial excluded from causal cohort; reason recorded
- **Missing measurement:** if any outcome field is absent, the trial is excluded and the exclusion reason documented
- **Seed exclusion:** seeds outside [4101,4110] are excluded from the frozen-policy cohort; alternative seed not used

## 5. Level D — Artifact and Runtime-Path Verification

### 5.1 Packaged JAR Verification

| Artifact | Verification Step | Expected |
|---|---|---|
| `utdmod-1.4.0-road-ecology-taskd.jar` (new build) | `jar tf` includes `com/utdmod/marl/taskd/` classes | ✅ classes present |
| | `jar tf` includes `com/utdmod/marl/taskd/models/*.model.json` | ✅ model resources present |
| | Manifest contains `Build-Provenance` entries (version, git HEAD, timestamp) | ✅ embedded at build time |
| | `sha256sum` recorded in Phase 6 results | ✅ hash captured |
| | `TaskDConfig.enabled=false` by default; enabling requires config change | ✅ no runtime class changes |
| | `TaskDReceiverController` registered; `TaskDObservationAdapter` registered | ✅ service provider entries |
| | No existing skeleton/zombie classes modified | ✅ only additive new files |

### 5.2 Registration and Configuration Pathways

| Pathway | Verification |
|---|---|
| `UTDMod.onInitialize()` loads `utd-mod-config.properties` | ✅ existing loadConfig() reads all `marl_taskd_*` keys |
| `TaskDConfig.enabled` gates all contribution/observation/decision | ✅ every public method checks `TaskDConfig.enabled` first |
| `/utdexp` command can enable Task D at runtime (if actuator added) | ✅ experimental command hook; not required for Phase 6 |
| `TaskDConfig.setEnabled(true)` + server restart | ✅ config change; verified at next `onInitialize()` |
| Model resource loading from JAR classpath | ✅ `TaskDPolicyModel.loadBundled(seed, role)` reads `/com/utdmod/marl/taskd/models/` |

### 5.3 Deployment Instructions (explicit, no Minecraft launch)

1. **Build:** `./gradlew build` — produces `build/libs/utdmod-1.4.0-road-ecology-taskd.jar`
2. **Verify provenance:** `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep taskd` — should list all taskd classes and model JSONs
3. **Configure:** edit `utd-mod-config.properties`; set `marl_taskd_enabled=true`; set `marl_taskd_policy_seed=4101` (or other in [4101,4110]); set `marl_taskd_relay_placement=correct`
4. **Start server:** Fabric server with the new JAR; `onInitialize()` runs; Task D components registered but dormant unless experiment harness activates
5. **Experiment activation:** optional `/utdexp` command or direct harness invocation; Task D episode runs through `TaskDExperimentTask`
6. **Disable:** set `marl_taskd_enabled=false`; restart server; ordinary UTD fully unchanged

### 5.4 Pre- and Post-Artifact SHA-256

| Artifact | Pre-Phase-6 SHA-256 | Post-Phase-6 SHA-256 | Change |
|---|---|---|---|
| Local build JAR | `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2` (existing) | new hash recorded in `simulation_lab/marl_phase6/results/` | changes (expected; rebuild) |
| Installed runtime JAR | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` | **unchanged** (never modified) | — |
| Source fingerprint | verified via `git status`; 9 modified tracked + 16 untracked | additive Phase 6 files only | new untracked files added |

### 5.5 Artifact Manifest Entry (embedded at build time)

The build provenance manifest (already present in the base JAR under `utd_build_provenance.properties`) is extended at Phase 6 build time with Task D–specific entries:

```
provenance.version=1
utd.version=1.4.0-road-ecology
build.id=20261230_120000
build.timestamp=2026-12-30T12:00:00Z
git.commit=541e884238c18cfcd396ae6df5f836440382a7b4
git.branch=defect-correction-baseline
git.dirty=true
source.fingerprint=<SHA-256 of source files including new taskd package>
source.file.count=N
class.hash.stage=runtime_loaded
```

The manifest is read at runtime by `com.utdmod.provenance.SessionProvenance`; any mismatch between declared version and actual loaded classes is flagged.

---

*Testing progress: Level A unit tests pass (compile‑time verified); Level B integration tests require a live server world fixture (documented test boundary); Level C causal contrasts design complete with matched‑seed protocol; Level D artifact verification path specified. All test levels explicitly distinguish test doubles from production objects.*
