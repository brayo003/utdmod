# Phase 4 Validation Report

**Implementation version:** `utd-marl-phase4-v1`  
**Scope:** Validation of contracts, schema, Java–Python parity, deterministic replay,
lifecycle/state isolation, invalid-action handling, real production causal path, ablation and
intervention integrity, feature audit, frozen-artifact preservation, and reproducibility for
the headless Phase 4 substrate experiment. No Minecraft client/server was launched.

**Status labels:** all validation below is **Implemented / Tested / Headless-validated** unless
explicitly marked **Not established**, **Blocked**, or **Requires live Minecraft validation**.

## 1. Baseline tests before Phase 4 changes

From the frozen Phase 3 state audit (re-verified artifact hashes; Phase 3 itself made no
code changes):

| Check | Baseline result |
|---|---|
| Python Phase 2 tests | passed (exit 0) |
| Java Phase 2 targeted (`Phase2CausalIntegrationTest`, `Phase2ControllerTest`, `Phase2InferenceParityTest`) | 3 suites, 10 tests, 0 failures/errors/skips |
| Full Java build (`./gradlew build --offline --console=plain`) | 215 suites, 1731 tests, 0 failures/errors/skips |
| Frozen Phase 1/2 hashes and Stage 5E NPZ | unchanged |

These baseline facts were established in the preceding Phase 3 audit; Phase 4 added only
additive test-source files, Python tooling, docs/artifacts, and additive Gradle tasks. No
pre-existing production/Phase 1/2/3 source or artifact was edited by Phase 4 (pre-existing
uncommitted baseline modifications in the working tree were preserved untouched).

## 2. Commands actually executed and exits

| Command | Exit | Result / evidence |
|---|---|---|
| `./gradlew testClasses writePhase4Classpath --offline --console=plain` | 0 | Compiled Phase 4 Java test sources; wrote `build/phase4-classpath.txt` |
| `python3 simulation_lab/marl_phase4/scripts/generate_phase4_fixtures.py` | 0 | Wrote parity fixtures; SHA-256 `c4b6f009627d44ba0a94014245ebea32fc28271a915340b6015be21b30d7f05c` |
| `python3 -m pytest simulation_lab/marl_phase2/tests simulation_lab/marl_phase4/tests -q` | 0 | **15 passed** (Phase 2 7 + Phase 4 8; standalone Phase 4 `unittest` also 8/8 passed) |
| `./gradlew test --tests 'com.utdmod.marl.phase4.Phase4CausalPathwayTest' --offline --console=plain` | 0 | **10 tests, 0 failures/errors/skips** |
| `./gradlew test --tests 'com.utdmod.marl.phase2.*' --tests 'com.utdmod.marl.phase4.Phase4CausalPathwayTest' --offline --console=plain` | 0 | **4 suites, 20 tests, 0 failures/errors/skips** (Phase 2: 5+4+1=10; Phase 4: 10) |
| `./gradlew build --offline --console=plain` | 0 | **216 suites, 1741 tests, 0 failures/errors/skips**; baseline 215/1731 + Phase 4 10 |
| `cd simulation_lab/marl_phase4/scripts && python3 train_phase4.py > ../results/train/train_stdout.log 2>&1` | 0 | 240 checkpoints frozen; manifest `frozen_models.json` SHA-256 `dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186` |
| Held-out evaluation: parallel per-task/seed `eval_phase4.py` processes (logs in `results/eval/logs/`) | all completed | 550 files present: 100 greedy + 10 stochastic per task × 5 tasks; no tracebacks; logs complete |
| `cd simulation_lab/marl_phase4/scripts && python3 analyze_phase4.py` | 0 | Wrote `results/analysis_summary.json`; also collected probe cohorts `[probe] collected ...` for A–E |
| Development diagnostic script (primary seed, 64 scenarios) | 0 | Wrote `results/dev_diagnostic.json`; diagnostic only, not selection |
| Frozen artifact `sha256sum` checks | 0 | Match expected hashes (Section 7) |

Notes for reproducibility:

- Task C held-out evaluation was split across ten parallel per-seed processes
  (`eval_C_4101.log` … `eval_C_4110.log`) because each seed runs 110 evaluations × 200
  scenarios × 7 real Java checkpoints. The per-process manifest
  `results/eval/eval_run_manifest_C__1seeds.json` therefore reflects the last process tag,
  while all 110 per-task C files (and both greedy/stochastic modes) are present and were
  consumed by `analyze_phase4.py`. Tasks A/B/D/E each ran as a 10-seed process with manifests
  `eval_run_manifest_{A,B,D,E}__10seeds.json`.
- Stochastic held-out diagnostic was intentionally restricted to primary seed 4101 (10 files
  per task = 50 files) per frozen protocol/run manifest; greedy primary covers all 10 seeds
  (100 files per task = 500).
- No code changes were made after the final full build and test runs except documentation;
  `analyze_phase4.py`/`analysis_summary.json` were finalized before the provenance refresh
  recorded in `results/provenance.json`.

## 3. Requirement-to-test coverage map

| Required validation property | Test(s) actually executed | Path exercised |
|---|---|---|
| Real contribution integration/publication | `Phase4CausalPathwayTest.realContributionFlowsToIndependentReceiverObservation`, `ablationAndControlIntegrity`; Python parity fixtures | Real `ZombieSubstrateContributionService.applyCounts` → `ChunkTensionData.addInstantaneousImpulse` → `integrateAllSubstrateStates` → published epoch |
| Independent receiver observation | Same Java test (ordinary obs equal across hidden seeds, substrate differs; impulse/epoch/chunks positive); parity tests | Production `MinecraftObservationAdapter.sample` compacted to policy obs; no hidden/producer fields |
| Cross-agent retrieval | Task D `multiAgentRepeatedInteractionThroughRealRelaySeam`; analysis probes (A/B/C/D 1.000) | A1 relay contribution → production seam/integration → A2 observes relay chunk; probe on substrate-only slice |
| Temporal persistence/decay | `temporalPersistenceAndDecayAcrossRetentionCheckpoints`; Task C probe/retention curves | Real Java ticks across Δ {0,5,10,20,40,80,160}; activation decays, memory persists; probe 1.000 at all Δ |
| Spatial separation | `spatialSeparationShowsDistanceDependentAccessibility`; Task E probe/dist curves | Event seed scan; d0 positive > d3; absent-event zero impulse/substrate; probe d0/d1 1.000, d2/d3 chance |
| Multi-agent repeated interaction | `multiAgentRepeatedInteractionThroughRealRelaySeam`; Task D held-out evaluation | Correct vs wrong relay changes A2 observed W/E side; collective reward/joint success present; separate A1/A2 policies |
| Ablation + intervention integrity | `ablationAndControlIntegrity`; Python parity on C_ABLATION/C_DELAYED/A_BASELINE; held-out telemetry | Disabled seam zero impulse; cleared observed slice zero with impulse >0; irrelevant constant; delayed 0 before / >0 after; wrong site reverses W/E; intervention impulse >1.5× shared |
| Schema validation | Java `contractsAndSchemaObservationDimensions`; Python `Phase4ContractTests.test_observation_schema_validation_rejects_bad_inputs`, `test_model_schema_validation` | Schema IDs, 4 vs 10 dims, finite values, action names, model dimension/shape; bad requests raise errors |
| Java–Python parity | Python `test_hello_contract_matches_python`, `test_java_python_environment_parity_on_fixture_runs`, `test_python_inference_matches_java_infer_fixture` | Fixture replay over bridge: obs within 1e-12, rewards/info/telemetry exact fields; Java `infer` vs NumPy within 1e-10 |
| Deterministic replay | Java `deterministicReplayAndLifecycleStateIsolation`; Python `test_deterministic_replay_and_invalid_action_handling` | Independent envs replay identical obs/reward; multiple tasks/conditions seeded identically |
| Policy export–inference parity | Python `test_policy_export_inference_parity_on_actual_frozen_checkpoint`, `test_python_inference_matches_java_infer_fixture`; Java `javaInferenceIsDeterministicAndDimensionChecked` | Actual frozen checkpoint `A_B_SHARED_seed4101.model.json`: Java vs Python logits/probs/greedy within 1e-10; Java rejects wrong dim |
| Invalid/blocked handling | Java `invalidActionIsBlockedAndHandledDeterministically`; Python `test_deterministic_replay_and_invalid_action_handling` | Action 99 / −1 → `action_valid=false`, `blocked_reason=ACTION_OUT_OF_RANGE`, effective 0, reward −1, done; stepping done throws; no crash |
| Lifecycle + state isolation | Java `deterministicReplayAndLifecycleStateIsolation`; Python bridge tests (`close`, bad commands/schema/batch errors) | Fresh env per episode; clean substrate after other envs/conditions; bridge fails closed on malformed commands |
| Bridge request validation | Python `test_java_bridge_rejects_bad_schema_and_batch_requests` | Unknown task/condition, batch length mismatch, unknown command → RuntimeError |

**Not covered by tests (must not be overclaimed):** live Minecraft client/server scheduling,
chunk loading/entities/mobs, NBT/persistent-state save-load across JVM server restarts,
network/multiplayer, production contribution defaults under real zombies, and emergent
learned-Agent-A behavior. These remain **Requires live Minecraft validation** or **Not
established** as appropriate.

## 4. Schema, leakage, and feature audit results

- Observation schema `utd-phase4-agent-obs-v1`: 4 ordinary features + 6 compact substrate
  features (full 10-D) for `B_SHARED`, `C_ABLATION`, `D_INTERVENTION`, and B-policy controls;
  `A_BASELINE` 4-D ordinary only. Action schema `utd-phase4-action-v1`: 3 actions per
  task/phase.
- No hidden bit, source/site identity, event presence, future event, ground-truth label,
  producer internal action, or evaluation-only variable appears in policy observations.
  `public_cue_a` contains only public task context (receiver site / Δ fraction / distance
  fraction) and is constant zero in A/D where it would otherwise leak task structure.
  Telemetry is post-hoc and never used as policy input.
- Normalization frozen on training calibration only: offset 0, ordinary scale 1, substrate
  scale `1/max(train_std, 1e-4)`, no upper clamp. Structural zeros are documented and scaled
  deterministically (e.g., Task B W/E/memory zeros, Task A/D `public_cue_a` zeros, Task E
  memory zeros). Feature audit in `analysis_summary.json` records min/max/nonzero fraction on
  held-out observations; no feature saturates at clamp bounds (no clamp exists) and no
  hidden-label leakage was found.
- Known ordinary constants: `role_is_receiver` = 1.0 always; `phase_norm` only 0/1 in D;
  `public_noise` is a seed-derived nuisance with small held-out range (~0.73–0.84). These are
  explicitly documented as non-informative/ordinary context, not causal UTD features.

## 5. Anti-pathology and evaluation integrity

- Greedy held-out policies: invalid action rate 0.000 in all labels/tasks; `B_SHARED` NOOP
  rate 0.000 in A/B/C/E and Task D A1/A2; Task E `D_INTERVENTION` had NOOP rate 0.021.
- Catastrophic episode rate (mean reward ≤ −0.9) 0; rewards bounded; no reward-exploitation
  or task-avoidance loop observed. Task C and D ceilings documented rather than hidden.
- Frozen checkpoints verified by SHA-256 against `frozen_models.json` before evaluation;
  config hash verified; no held-out selection; dev diagnostic not used for selection.
- Null/negative results retained: Task E `B_SHARED` loses to `C_WRONG`; Task D `C_WRONG`
  double-flip artifact; zero-variance contrasts marked degenerate without t-test/dz.

## 6. Reproducibility artifacts

| Artifact | Path | SHA-256 / note |
|---|---|---|
| Frozen protocol | `simulation_lab/marl_phase4/configs/phase4_protocol_frozen.json` | `38a1a8277b0fa165d0dbb5d96aa380c0b1b37434bbcbf44c4fdb7a635e417d08` |
| Frozen models manifest | `simulation_lab/marl_phase4/results/frozen_models.json` | `dfc535c6f8306e23bd97d3b0fa161e47f2b6582790f465e22978ec0129acf186` |
| Normalization | `simulation_lab/marl_phase4/results/normalization.json` | training-cohort only |
| Parity fixtures | `simulation_lab/marl_phase4/fixtures/phase4_parity_fixtures.json` | `c4b6f009627d44ba0a94014245ebea32fc28271a915340b6015be21b30d7f05c` |
| Training summaries/log | `simulation_lab/marl_phase4/results/train/` | per-checkpoint JSON + `train_stdout.log` |
| Held-out evaluation | `simulation_lab/marl_phase4/results/eval/` | 550 JSON files + run manifests + logs |
| Dev diagnostic | `simulation_lab/marl_phase4/results/dev_diagnostic.json` | diagnostic only |
| Analysis summary | `simulation_lab/marl_phase4/results/analysis_summary.json` | authoritative contrasts/curves/probes/audit |
| Provenance | `simulation_lab/marl_phase4/results/provenance.json` | code/config/model/classpath/frozen-artifact hashes and commands/exits |

## 7. Frozen artifact preservation checks

Re-hashed and verified unchanged during Phase 4 validation:

| Artifact | SHA-256 |
|---|---|
| Phase 2 model `simulation_lab/marl_phase2/artifacts/phase2_B_seed2001.model.json` | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` |
| Packaged Phase 2 model `src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json` | same `cebe20a1…` |
| Embedded Phase 2 `parameters_sha256` | `f8098415f74e523ba2e78864cfee1fe10c04ad883866c9c345877fdd49472ec1` |
| Phase 2 provenance | `10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90` |
| Phase 2 corpus | `f06037b166673322018faa57622f505547f881b584352533593937fc11762673` |
| Phase 1 resource artifact | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` |
| Packaged Phase 1 resource | same `74fd9164…` |
| Stage 5E NPZ | `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc` |

Production UTD equations/coefficients/integration order/substrate semantics and production
configuration defaults were not modified. Phase 4 Java code lives only in test sources;
Gradle changes are additive tasks (`writePhase4Classpath`, `phase4Bridge`).

## 8. Validation limitations / boundary

- **Headless only.** All executed tests and experiments are JVM headless; no Minecraft
  client/server was launched. Live behavior, transfer, and real server persistence remain
  **Requires live Minecraft validation**.
- **Constructed tasks.** The task environments/controls/rewards/observations are synthetic
  Phase 4 constructs around the real production substrate path; their external validity is
  **Not established**.
- **Documented control limitations.** Task E `C_WRONG` geometry and Task D `C_WRONG`
  double-manipulation are known confounds; they do not block headless validation of the
  infrastructure but must be redesigned for confirmatory specificity tests.
- **No production-semantics blocker was encountered** for the headless scope, so the
  architectural boundary did not require stopping; any change to production equations,
  defaults, or live multi-agent integration would require explicit separate authorization and
  decision.
