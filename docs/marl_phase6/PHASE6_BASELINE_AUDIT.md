# Phase 6 Baseline Audit Report

**Authoritative Repository:** `/home/lenovo/Git/new_world` (branch: `defect-correction-baseline`, HEAD: `541e884238c18cfcd396ae6df5f836440382a7b4`)

**Report Scope:** Pre-implementation audit of repository state, Phase 5 artifacts, Phase 4 corrective specifications, and corrected Task D mechanics prior to additive implementation.

## 1. Repository Baseline

- **Current branch:** `defect-correction-baseline`
- **Current HEAD:** `541e884238c18cfcd396ae6df5f836440382a7b4`
- **Working-tree status:** 9 modified tracked files + 16 untracked paths (Phase 1–5 artifacts)
- **Pre-existing modifications:** `build.gradle`, `UTDMod.java`, `TensionHostileEscalationGoal.java`, `FieldActuatorRegistry.java`, `MobConditioningService.java`, `SpeciesConditioning.java`, `utd-mod-config.properties`, `FieldActuatorRegistryTest.java`, `SpeciesConditioningTest.java`
- **Historical Phase 1–5 artifacts:** untracked directories `docs/marl_phase*`, `simulation_lab/marl_phase*`

## 2. Phase 5 Audit Summary

- **Phase 5 protocol status:** `BLOCKED` (see `docs/marl_phase5_live/PHASE5_DECISION_REPORT.md`)
- **Phase 5 provenance verified:**
  - SHA-256: `92173e76ec27b3a3a36df4b95639f2cae1a604db41e8cab0ee4ec5d0e53af84d`
  - environment snapshot hash matching provenance: `ce921875a4099a4b6c5522ad17ba4bdb010fe85935df1d9ed49bc138cb02768b`
  - baseline status hash matches provenance
- **Phase 5 decision:** `BLOCKED at mandatory architecture mapping gate; no Minecraft launch/world modification/trials`
- **Phase 5 experiment protocol:** Prospective-not-activated; production machinery not yet integrable for live Task D

## 3. Corrected Task D Mechanics (Reference Specification)

The corrected Task D contract and geometry are defined in `src/test/java/com/utdmod/marl/phase4corrective/` source files:

### 3.1 Geometry

```
HUB(0,0), SITE_0(-1,0), SITE_1(1,0)  [producer source sites]
RELAY_SITE_0(10,0), RELAY_DECIDER(11,0), RELAY_SITE_1(12,0)  [relay/decider]
```

### 3.2 Roles

- **Producer A0:** emits bounded substrate contribution at hidden-bit-selected source site
  - 5 substeps × 4 counts = total impulse 0.40
- **Relay A1:** observes published compact substrate at HUB; relays contribution at action-selected site
- **Decider A2:** consumes 10-D observation; chooses NOOP/CHOOSE_0/CHOOSE_1

### 3.3 Observation Contract

- **Schema ID:** `utd-phase4-agent-obs-v1`
- **Feature ordering:** [role_is_receiver, phase_norm, public_cue_a, public_noise,
  self_activation, self_memory, west_activation, west_memory, east_activation, east_memory]
- **Dimensions:** 10-D full, 4 ordinary + 6 substrate
- **Normalization:** `x_norm = (x - input_offset) * input_scale`; offset = zeros; scale from training-cohort
- **Missing/unloaded handling:** explicitly raise `TaskDObservationUnavailableException`; never zero

### 3.4 Actions

- **Relay A1:** `{NOOP, RELAY_0, RELAY_1}` — execute 4-step contribution at selected site
- **Decider A2:** `{NOOP, CHOOSE_0, CHOOSE_1}` — guess hidden bit; success = guess == hiddenBit

### 3.5 Rewards

- A1 NOOP → -0.2; A1 valid guess → +1.0; A1 wrong guess → -1.0
- A2 NOOP → -0.2; A2 correct guess → +1.0; A2 wrong guess → -1.0
- Collective = A1reward + A2reward + 0.5 if joint success

### 3.6 Conditions (semantics from `CorrectiveContracts.CONDITION_SEMANTICS`)

- **B_SHARED:** Correct source and correct relay; receiver observes compact published Java substrate
- **D_SOURCE_WRONG:** Producer source at opposite site; relay at action-selected site unchanged
- **D_RELAY_WRONG:** Correct source; relay at opposite of action-selected site
- **D_BOTH_WRONG:** Source at opposite site AND relay at opposite relay site
- **C_ABLATION:** Contribution called with `enabled=false`; full observation width; zero substrate
- **C_RELAY_CLEARED:** Correct source and relay normal; A2 substrate slice explicitly cleared to zero
- **C_RELAY_DELAYED:** Relay executes only after A2 decision; matching count/magnitude/timing
- **C_RELAY_IRRELEVANT:** Symmetric 2+2 counts across both relay sites; matched total impulse

### 3.7 Frozen Model Compatibility

- **Schema:** `utd-marl-phase4-model-v1`
- **Observation schema:** `utd-phase4-agent-obs-v1` (10-D)
- **Action schema:** `utd-phase4-action-v1` (3-action)
- **Model type:** `mlp_tanh_linear_softmax`; hidden size 32; W1/b1/W2/b2/input_offset/input_scale
- **Legacy read-only:** 13 model checkpoints (seeds 4101–4110, A1/A2) under `simulation_lab/marl_phase4/results/checkpoints/`

## 4. Production Substrate Path (Authoritative Java)

The causal chain from producer through to receiver uses exactly these production classes (no reimplementation, no parallel substrate):

1. `ChunkTensionData` — stores substrate state per chunk; `addInstantaneousImpulse(ChunkPos, double)`; `integrateAllSubstrateStates(ServerWorld, Iterable)`; `getPublishedSubstrateView()`; `getPublishedEpochId()`; `getPublishedTick()`
2. `ZombieSubstrateContributionService.applyCounts(ChunkTensionData, Map, long)` — bounded contribution into data; gated by `ZombieSubstrateContributionConfig.enabled`; per-zombie/max-impulse/cooldown config; zero when disabled
3. `MinecraftObservationAdapter.sample(ChunkTensionData, int, int, double, double, long)` — reads published substrate view; returns 32-D observation with provenance metadata
4. `CorrectiveSubstrateHarness.sampleCompactSubstrate(int, int)` — extracts 6-D substrate from 32-D snapshot at specified chunk indices `{0,3,4}` (activation index base+0, memory base+1)
5. `CorrectiveTaskEnvironment` / `CorrectiveSubstrateHarness` — headless test harness wrapping the above production classes; defines task mechanics and controls; no UTD equation reimplemented
6. `UTDMod.onInitialize()` — loads `utd-mod-config.properties`; registers lifecycle; activates independently opt-in subsystems

## 5. Configuration Baseline

- `utd-mod-config.properties` (pre-existing): `mob_conditioning_enabled=true` (do not enable globally for Task D); all Task D keys absent → defaults OFF
- `ZombieSubstrateContributionConfig.enabled` defaults `false`
- `MarlSkeletonConfig.enabled` defaults `false`
- All experimental features must default disabled

## 6. Pre-Implementation Gap (Phase 5 Finding)

- Deployed runtime/server/client JARs did **not** contain Task D classes or configuration keys
- No additive experimental pathway existed between producer contribution and receiver decision
- Corrected Task D was headless test-source only (`src/test/java/com/utdmod/marl/phase4corrective/`)

## 7. Verification Against Phase 5 Provenance

- Phase 5 provenance SHA-256 `92173e76ec27b3a3a36df4b95639f2cae1a604db41e8cab0ee4ec5d0e53af84d` confirmed matching environment snapshot and baseline status hashes
- All 10 Phase 5 report files preserved untouched under `docs/marl_phase5_live/`
- No Phase 5 artifacts modified; all historical hashes verified intact

## 8. Required Phase 6 Actions (Starting from This Audit)

1. Design and implement additive `com.utdmod.marl.taskd` production classes, config, model resources
2. Implement explicit default-disabled configuration using existing `utd-mod-config.properties` conventions
3. Package frozen Phase 4 model checkpoints as versioned resources with verified schema/dimensions/action order
4. Implement production observation adapter with explicit unavailable/unloaded semantics
5. Implement independent receiver controller consuming verified 10-D observation and emitting 3 documented actions
6. Implement consequential collective task with measurable outcome and receiver action affecting outcome
7. Package all 11 Phase 6 required reports under `docs/marl_phase6/`
8. Build artifact verification: JAR path/SHA-256/build version/Minecraft/Fabric versions/relevant class/config entries
9. Test Levels A–D unit, integration, causal contrast, and artifact/runtime-path verification
10. Report final status: `PRODUCTION_INTEGRATION_COMPLETE` / `PARTIAL` / `BLOCKED` / `IMPLEMENTATION_NEGATIVE`

---

*This baseline audit preserves all Phase 1–5 evidence and frozen artifacts. No historical reports, results, policies, or provenance data have been modified.*
