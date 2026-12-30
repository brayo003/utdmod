# Phase 3 State Audit

**Audit date:** 2026-12-30  
**Scope:** Read-only state, implementation, artifact, provenance, and test-baseline audit before Phase 3 diagnosis/design. No production substrate, Phase 1/Phase 2 artifact, contract, or code was modified by this audit.

## 1. Repository state

| Item | Observed state |
|---|---|
| Branch | `defect-correction-baseline` |
| HEAD | `541e884238c18cfcd396ae6df5f836440382a7b4` |
| Phase 3 edits | New documentation directory `docs/marl_phase3/` only; no Phase 3 code, training run, checkpoint, environment change, or live-game action |
| Minecraft | Not launched; no world created/modified; no live entity testing |
| Git operations | No commit, push, merge, reset, or publish performed |

Tracked working-tree modifications already present before Phase 3 (Phase 1/Phase 2 integrated work, **not** Phase 3 changes):

- `build.gradle`
- `src/main/java/com/utdmod/UTDMod.java`
- `src/main/java/com/utdmod/ai/TensionHostileEscalationGoal.java`
- `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`
- `src/main/java/com/utdmod/mob/MobConditioningService.java`
- `src/main/java/com/utdmod/mob/SpeciesConditioning.java`
- `src/main/resources/utd-mod-config.properties`
- `src/test/java/com/utdmod/field/FieldActuatorRegistryTest.java`
- `src/test/java/com/utdmod/mob/SpeciesConditioningTest.java`

Untracked baseline material (already present before Phase 3):

- `docs/marl_phase1/` (9 documents), `docs/marl_phase2/` (8 documents)
- `simulation_lab/marl_phase1/`, `simulation_lab/marl_phase2/`
- `src/main/java/com/utdmod/marl/`, `src/main/resources/com/utdmod/marl/`
- `src/test/java/com/utdmod/marl/`
- `src/main/java/com/utdmod/mob/ZombieSubstrate*.java`, `src/test/java/com/utdmod/mob/ZombieSubstrateContributionTest.java`

`git diff --stat` for tracked files: 9 files, 92 insertions, 34 deletions. All changes remain uncommitted on top of the branch HEAD.

## 2. Existing implementation inventory

### Phase 1 (preserved historical/contract foundation)

- Documentation under `docs/marl_phase1/`: historical action/observation contracts, Java inference, model specification, policy recovery, skeleton controller, zombie substrate contribution, implementation report, headless test report.
- Java namespace `com.utdmod.marl`: historical model/inference (`MarlModel`, `TwoHeadInference`, `RecoveredSkeletonPolicy`), Minecraft observation adapter (`MinecraftObservationAdapter`, `MinecraftObservationContract`), skeleton controller/service/telemetry/action validation and executor (`MarlSkeletonController`, `MarlSkeletonService`, `MarlTelemetry`, `SkeletonActionContract`, `VanillaSkeletonActionExecutor`), plus Phase 2-aware opt-in hooks.
- Java tests under `src/test/java/com/utdmod/marl/` for historical model inference, observation contract, controller/action contract, and headless causal integration.
- Python lab/reference material under `simulation_lab/marl_phase1/`.
- Historical bundled policy resource `src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json`.

### Phase 2 (frozen experimental baseline)

- Documentation under `docs/marl_phase2/` (all eight required files read for this audit):
  `PHASE2_CONTRACT_AUDIT.md`, `HEADLESS_ENVIRONMENT.md`, `REWARD_AND_OBJECTIVE.md`,
  `INFERENCE_PARITY_REPORT.md`, `JAVA_POLICY_INTEGRATION.md`, `HEADLESS_INTEGRATION_REPORT.md`,
  `PHASE2_RESULTS.md`, `PHASE2_IMPLEMENTATION_REPORT.md`.
- Python lab `simulation_lab/marl_phase2/`:
  - `scripts/`: `phase2_core.py`, `combat_env.py`, `train_policy.py`, `run_training_all.py`,
    `evaluate_phase2.py`, `analyze_results.py`, `export_phase2_model.py`, `reference_inference.py`.
  - `configs/training_config.json`.
  - `artifacts/`: action/observation schemas, model metadata, frozen model, provenance.
  - `corpus/reference_corpus.json`.
  - `substrate_traces/`: `train_traces.json` (64 traces x 96 steps, generator seed 20262001),
    `eval_traces.json` (32 x 96, development seed 20262002), `heldout_traces.json` (40 x 96,
    seed 20262003), `parity_fixtures.json` (6 fixtures).
  - `tests/`: `test_environment.py`, `test_substrate_parity.py`,
    `test_training_reproducibility.py`, `test_export_reference.py`.
  - `results/`: `training_summary.json`, `phase2_results_summary.json`, `eval_summary.json`,
    `train/<label>.training.json` (15 runs), `train_logs/<label>.log` (15 logs),
    `checkpoints/<condition>_seed<seed>.model.json` (15 checkpoints),
    `eval/<label>.json` and intervention files `*_D_remove_obs.json`,
    `*_D_shuffle_obs.json`, `*_D_env_decoupled_remove_obs.json`.
- Java Phase 2 namespace `com.utdmod.marl.phase2`: 13 main classes
  (`Phase2CombatFeatures`, `Phase2Inference`, `Phase2InferenceResult`, `Phase2MlpSkeletonPolicy`,
  `Phase2Observation`, `Phase2ObservationAdapter`, `Phase2ObservationContract`,
  `Phase2PolicyCompatibilityReport`, `Phase2PolicyModel`, `Phase2PolicyOutput`,
  `Phase2SkeletonPolicy`, exceptions) plus opt-in integration in `MarlSkeletonController`,
  `MarlSkeletonService`, `MarlSkeletonConfig`, `MarlTelemetry`.
- Java Phase 2 tests under `src/test/java/com/utdmod/marl/phase2/`:
  `Phase2InferenceParityTest.java`, `Phase2ControllerTest.java`,
  `Phase2CausalIntegrationTest.java`, and test-only substrate bridge
  `Phase2SubstrateBridge.java`.
- Bundled Phase 2 model resource:
  `src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json`.

### Phase 2 environment/mechanism facts relevant to Phase 3

- Python does **not** evolve a UTD substrate. Substrate observations are read read-only from
  Java-generated trace banks produced through the real
  `ChunkTensionData.integrateAllSubstrateStates` and `MinecraftObservationAdapter` path.
- `Phase2SubstrateBridge.java` generates traces using synthetic high/low regime impulses
  (base 0.050 high / 0.006 low, regime lengths 8..24 steps, 55% high-regime probability) and
  optional extra self-chunk impulses, then integrates through the production Java path.
- Headless combat (`combat_env.py`) is a deterministic 2-D skeleton-vs-target approximation.
  Its only substrate-to-dynamics link is `trace_exposure`: a synthetic scalar computed from
  published activation fields, mapped to arrow hit probability/damage and target speed/melee
  damage/cooldown. Memory, field depth, baseline, structural resistance, presence, and
  positions have no independent causal pathway into environment dynamics or reward.
- Phase 2 observation conditions: A = 18-D combat; B = 55-D full (combat 18 + substrate 30 +
  positions 2 + presence 5, training-only standardization on substrate 18..47); C = 55-D
  architecture with substrate/presence masked to zero; D = held-out interventions on B models.
- Frozen selection rule: condition B, first pre-registered seed 2001, final checkpoint after
  3000 episodes; selection never used held-out return.

## 3. Frozen artifacts and preservation hashes

Verified with `sha256sum` during this audit:

| Artifact | SHA-256 | Status |
|---|---|---|
| `simulation_lab/marl_phase2/artifacts/phase2_B_seed2001.model.json` | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` | Matches documented frozen artifact |
| `src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json` | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` | Byte-identical to frozen artifact |
| Frozen model parameters (`parameters_sha256` in model/metadata) | `f8098415f74e523ba2e78864cfee1fe10c04ad883866c9c345877fdd49472ec1` | Preserved |
| `simulation_lab/marl_phase2/artifacts/provenance.json` | `10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90` | Preserved |
| `simulation_lab/marl_phase2/corpus/reference_corpus.json` | `f06037b166673322018faa57622f505547f881b584352533593937fc11762673` | Preserved |
| `simulation_lab/marl_phase2/substrate_traces/train_traces.json` | `a4d82f2476624b5db45cf13e1f1315baac68b6b75ad6ca513ca0f34a17b8bc2a` | Recorded in provenance |
| `simulation_lab/marl_phase2/substrate_traces/heldout_traces.json` | `d6d783b4b4477a15acd92a423696295f953f073396fef705a86573c55ce4feb0` | Recorded in provenance |
| Selected checkpoint `results/checkpoints/B_seed2001.model.json` | `af7a30d0d3405faf62f27952e55a063df17469a20fe6c056c9630a6af3cd68a3` | Recorded in training summary |
| Phase 1 historical resource `src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json` | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` | Unchanged |
| Historical Stage 5E NPZ `.../stage5e_prepublication_validation_20261228/checkpoints/A/receiver_seed2000_B.npz` | `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc` | Unchanged |

Provenance constraints recorded by Phase 2 export (unchanged): `minecraft_launched=false`,
`python_utd_substrate_evolved=false`, `stage5e_parameters_used=false`,
`stage5e_policy_modified=false`, `utd_equations_modified=false`.

## 4. Phase 2 reported baseline (for audit continuity)

Frozen evaluation: 80 held-out scenarios (seeds 610000..610079) over 40 held-out traces,
5 training seeds per condition; 3000 episodes per run; 15/15 training runs succeeded.

| Condition | Train last-100 reward (5-seed mean) | Held-out reward (5-seed mean, 95% CI) | Held-out kill | Held-out damage taken |
|---|---:|---:|---:|---:|
| A combat-only | 20.784 | 21.194 [20.480, 21.907] | 0.995 | 5.374 |
| B full UTD | 20.090 | 18.060 [14.769, 21.352] | 0.938 | 7.457 |
| C masked substrate | 20.499 | 19.521 [18.176, 20.867] | 0.968 | 6.499 |

Selected B seed 2001: held-out reward 20.225 [18.795, 21.654], kill 0.988, death 0.013.
B−A seed-level reward difference: −3.133, 95% CI [−6.727, 0.460], Cohen's dz = −1.083.
B−C seed-level: −1.461, CI [−4.013, 1.090], dz = −0.711.

Interventions (all 5 B seeds, 80 scenarios each): D_remove_obs reward 4.000 (paired
diff −14.060, CI [−37.437, 9.316]); D_shuffle_obs 18.200 (+0.140, CI
[−2.316, 2.595]); D_env_decoupled_remove_obs −30.037 (−48.097, CI
[−72.353, −23.842]); C remove-substrate control delta exactly 0 on all seeds.

## 5. Tests executed during Phase 3 audit

No code changes were made, so the same existing baseline was executed before writing this
audit; no post-change test run is applicable.

| Command | Exit | Observed result |
|---|---:|---|
| `python3 -m pytest simulation_lab/marl_phase2/tests -q` | 0 | `7 passed in 1.99s` (pytest collected the 7 unittest-style environment tests) |
| `python3 simulation_lab/marl_phase2/tests/test_environment.py` | 0 | 7/7 passed; `All 7 environment tests passed.` |
| `python3 simulation_lab/marl_phase2/tests/test_substrate_parity.py` | 0 | `Substrate parity PASS: 6 Java fixtures, 2 trace banks validated.` |
| `python3 simulation_lab/marl_phase2/tests/test_training_reproducibility.py` | 0 | `Training/environment reproducibility PASS: identical seed byte-identical, different seed differs.` |
| `python3 simulation_lab/marl_phase2/tests/test_export_reference.py` | 0 | `Export/provenance/reference PASS: hashes verified, Stage 5E resource untouched, Python reference corpus passed.` |
| `./gradlew test --tests 'com.utdmod.marl.phase2.*' --offline --console=plain` | 0 | `BUILD SUCCESSFUL`; 3 suites, 10 tests, 0 failures, 0 errors, 0 skipped (`Phase2InferenceParityTest` 4, `Phase2ControllerTest` 5, `Phase2CausalIntegrationTest` 1) |
| `./gradlew build --offline --console=plain` | 0 | `BUILD SUCCESSFUL in 39s`; Gradle XML totals: 215 suites, 1731 tests, 0 failures, 0 errors, 0 skipped |

Environment observed: OpenJDK 17 path tried by Gradle (the build uses the project toolchain),
Python 3.10.12, NumPy 1.26.4, Fabric Loom 1.4.6, offline Gradle.

## 6. Historical Stage 5E material inspected (not conflated with Phase 2)

The consolidated Stage 5E pre-publication report was inspected as historical context:
Stage 5E used an action/observation schema incompatible with Minecraft skeleton combat
(`HARVEST/REST/MOVE_*` historical actions versus Phase 1/2 skeleton combat actions), and its
policy/checkpoint are schema-incompatible with the Phase 2 skeleton controller. Its positive
historical results in its own environment concern a different task and must not be used as
evidence for Phase 2 or Phase 3 combat/multi-agent claims. Its NPZ and Phase 1 bundled
historical policy remain byte-identical.

## 7. Audit completion statement

- Inspected: branch/HEAD/worktree, all Phase 1/Phase 2 docs, Phase 2 scripts/configs/traces/
  checkpoints/eval/intervention outputs/frozen model/provenance, Java Phase 2 implementation
  and tests, and Stage 5E consolidated report.
- Modified: none of the existing baseline files. Only this new `docs/marl_phase3/` documentation
  is added by Phase 3.
- Phase 3 implementation status at audit close: **not started**; no speculative Phase 3 code,
  retraining, model overwrite, or live testing performed.
