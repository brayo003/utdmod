# Phase 2 Implementation Report — UTD-Conditioned Skeleton Policy

## Executive summary
Phase 2 implemented and verified a **new** Minecraft-skeleton-compatible UTD-MARL policy in a
separate namespace: headless Java-authoritative substrate trace generation, a Minecraft-aligned
headless combat curriculum with conditions A/B/C/D, deterministic NumPy PPO-style training
(5 seeds x 3 conditions), held-out evaluation and substrate interventions, a frozen/versioned
artifact, independent Python reference inference, Java parity, opt-in Java policy integration,
and headless causal integration through the real Java UTD substrate path.

Scientific outcome is honestly mixed/negative on the central hypothesis: all conditions learn
headless combat (held-out kill ~0.94–1.00), but condition B (55-D UTD-conditioned) does **not**
outperform combat-only A or masked C on held-out reward (B mean 18.060 vs A 21.194 vs C 19.521),
and D interventions show real input sensitivity with mixed performance effects. Phase 2 is
therefore **PARTIAL**: implementation/parity/integration succeeded, but there is no demonstrated
held-out policy-performance benefit from UTD conditioning. No Minecraft client/server was
launched. All changes remain uncommitted in the working tree.

**Final decision status: `PARTIAL`** (exactly one status).

## Requirement-by-requirement (17 required items)
| # | Required item | Result | Evidence |
|---:|---|---|---|
| 1 | Audit actual Java observation/action contracts (fields/order/norm/masks/timing, all 7 actions preconditions/validation/vanilla arbitration/requested vs executed) | DONE | `docs/marl_phase2/PHASE2_CONTRACT_AUDIT.md`; `Phase2ObservationContract`, `Phase2CombatFeatures`, `SkeletonActionContract` |
| 2 | Preserve Phase 1 adapter/contracts/controller/lifecycle/evidence/historical Stage 5E policy | DONE | Phase 1 untouched files, separate `forPhase2`/`decidePhase2`; Stage 5E NPZ/resource hashes unchanged; full 1731 tests pass |
| 3 | No UTD equation/coefficient/integration/state changes; no evolving Python substrate; no hidden agent state; no unrelated mob changes; no commit/push | DONE | Only read Java-generated published traces; `Phase2SubstrateBridge`; uncommitted; no Minecraft launch |
| 4 | Minecraft-aligned headless combat env matching Java interfaces, documenting approximations/omissions | DONE | `scripts/combat_env.py`; `docs/marl_phase2/HEADLESS_ENVIRONMENT.md`; 7 env tests |
| 5 | Defensible consequential reward + anti-exploit tests (HOLD/retreat/spam/no-target/state-farming/reset) | DONE | `docs/marl_phase2/REWARD_AND_OBJECTIVE.md`; `test_anti_exploitation_baselines_are_not_reward_positive` |
| 6 | Conditions A/B/C/D with matched scenarios/seeds, separate train/held-out, predeclared selection before held-out | DONE | `configs/training_config.json`; 15 training runs all_ok; selected B_seed2001 final checkpoint by protocol position |
| 7 | Reproducible training scripts/configs/seeds/logs/checkpoints/per-seed results | DONE | `scripts/train_policy.py`, `run_training_all.py`, `results/train/*`, `train_logs/*`, `checkpoints/*`, `training_summary.json`; reproducibility test passes |
| 8 | Held-out behavioral competence and distinctions (engage/disengage, advance/reposition, fire/withhold, retreat/hold, substrate response) | PARTIAL | `PHASE2_RESULTS.md`; high kill/fire/retreat/hold distinctions observed, but APPROACH=0 and B not better |
| 9 | Versioned frozen artifact with architecture/schemas/precision/norm/output/model version/config ref/seed/rationale/SHA-256/provenance; byte-identical Java resource | DONE | `artifacts/phase2_B_seed2001.model.json`; `artifacts/model_metadata.json`, `provenance.json`, schemas; SHA `cebe20a...`; Python/Java tests verify byte identity |
| 10 | Independent Python reference inference + Java parity on train/held-out/boundary/missing/masked/extreme/tie/nonfinite/invalid dim/schema; justified tolerances | DONE | 52 valid + 4 tie + 5 invalid cases; Python 61 PASS tol 1e-9; Java parity test passes all cases + rejections + tie |
| 11 | Java integration after export+parity: separate model ID, exact schema gate, preserve per-entity state/lifecycle/vanilla arbitration/feasibility/cooldowns/safe HOLD, telemetry requested/executed/blocked/overridden/obs/model version, opt-in disabled by default | DONE | `com.utdmod.marl.phase2`; `MarlSkeletonController.forPhase2/decidePhase2`; `MarlSkeletonConfig.isPhase2Enabled` default `recovered`; service fail-closed; tests pass |
| 12 | Headless causal integration: zombie contribution -> real Java substrate integrate/publish -> adapter -> new policy -> controller validate/execute/reject -> telemetry -> env state change -> subsequent observation; disabled/masked controls; real new policy not fixture/Stage5E | DONE | `Phase2CausalIntegrationTest`; one test covering full chain; Stage 5E incompatibility proven |
| 13 | Scientific reporting separated for train/held-out/A/B/C/D/parity/Java integration with seed stats/CIs/effect sizes, distinguishing input use vs behavior dependence vs performance benefit vs causal dependence; no AGI/live-transfer claims | DONE | `PHASE2_RESULTS.md`, `INFERENCE_PARITY_REPORT.md`, `HEADLESS_INTEGRATION_REPORT.md` |
| 14 | Required Phase 2 docs present | DONE | All 8 files under `docs/marl_phase2/` (this file + contract audit, headless env, reward, parity, Java integration, headless integration, results) |
| 15 | Python env/parity/training/export tests and Java Phase 2 parity/controller/causal tests pass | DONE | Python exit 0; Java Phase 2 10 tests pass; commands below |
| 16 | Full offline Java build/test verification with exact counts/failures/skips; no regressions | DONE | `./gradlew build --offline --console=plain` exit 0; 215 suites, 1731 tests, 0 failures, 0 errors, 0 skipped |
| 17 | Establishes whether new compatible UTD-conditioned policy merits controlled live testing | PARTIAL | Policy is new/compatible/parity-verified/headless-integrated, but no held-out benefit over controls; final status `PARTIAL` |

## Exact status table
| Work item | Status |
|---|---|
| Contract audit (observation/action/timing/arbitration) | COMPLETE |
| Phase 1 contracts/tests/historical policy preserved | COMPLETE |
| Java-authoritative substrate trace banks | COMPLETE |
| Headless combat environment + reward + anti-exploit tests | COMPLETE |
| Conditions A/B/C/D training (15 runs) | COMPLETE |
| Held-out evaluation + per-seed stats/effect sizes/behavior | COMPLETE |
| Frozen artifact + provenance + byte-identical Java resource | COMPLETE |
| Independent Python reference inference | COMPLETE |
| Java parity (52 valid + 4 tie + invalid cases) | COMPLETE |
| Java opt-in integration (separate model ID/schema gate/telemetry) | COMPLETE |
| Headless causal integration through real Java substrate | COMPLETE |
| Required Phase 2 documentation | COMPLETE |
| Held-out performance benefit of UTD conditioning (B vs A/C) | NOT DEMONSTRATED (B lower) |
| Substrate input sensitivity of B | DEMONSTRATED (mixed D performance) |
| Live Minecraft testing/launch | NOT PERFORMED |
| Commit/push/merge/reset/publish | NOT PERFORMED |

## Architecture / implementation overview
- **Python namespace** `simulation_lab/marl_phase2/`:
  - `scripts/phase2_core.py`: schemas (combat 18, full 55, action 7), read-only trace loader,
    full observation composition/masking, deterministic MLP, independent reference inference,
    validation.
  - `scripts/combat_env.py`: 2-D deterministic combat approximation mirroring Java action
    validation order/fallback, cooldowns, LOS, properties, reward.
  - `scripts/train_policy.py`: NumPy PPO-style clipped-surrogate actor-critic (GAE 0.95, tanh
    hidden 32 shared actor/value, Adam, float64, 3000 episodes, 5 seeds, conditions A/B/C).
  - `scripts/run_training_all.py`: runs all 15 configs, writes logs/checkpoints/summary.
  - `scripts/evaluate_phase2.py`: 80 held-out scenarios (base 610000), all A/B/C seeds plus D
    interventions (all B seeds) and C remove-obs control.
  - `scripts/analyze_results.py`: seed-level CIs, paired effect sizes, behavior summaries.
  - `scripts/export_phase2_model.py`: exports frozen artifact/resource/schemas/metadata/
    provenance/corpus; checks hashes; preserves Stage 5E files.
  - `scripts/reference_inference.py`: independent reference corpus runner.
- **Java Phase 2** `com.utdmod.marl.phase2`: observation contract/representation/adapter,
  live `Phase2CombatFeatures`, model loader, deterministic MLP `Phase2Inference`, policy
  wrapper, compatibility report, typed exceptions.
- **Integration**: `MarlSkeletonController` separate `forPhase2`/`decidePhase2`;
  `MarlSkeletonService` opt-in mode building/live extraction; `MarlSkeletonConfig`
  `marl_skeleton_policy_mode` default `recovered`; `MarlTelemetry.recordExecution` counters;
  `utd-mod-config.properties` documentation; `VanillaSkeletonActionExecutor` reused unchanged.
- **Test bridge**: `Phase2SubstrateBridge` (test source) generates deterministic trace banks
  and parity fixtures using real `ChunkTensionData.integrateAllSubstrateStates` and Phase 1
  `MinecraftObservationAdapter`. Trace banks: train 64x96 seed 20262001, eval 32x96 seed
  20262002 (development), heldout 40x96 seed 20262003, 6 parity fixtures.

## Key results (details in `PHASE2_RESULTS.md`)
- Held-out (80 scenarios, 5 seeds): A reward 21.194 CI [20.480, 21.907], kill 0.995; B reward
  18.060 CI [14.769, 21.352], kill 0.938; C reward 19.521 CI [18.176, 20.867], kill 0.968.
- Selected B_seed2001: reward 20.225 CI [18.795, 21.654], kill 0.988, death 0.013.
- B−A seed reward −3.133 CI [−6.727, 0.460], dz −1.083; scenario-paired −3.133 CI
  [−4.797, −1.469]. B−C seed reward −1.461 CI [−4.013, 1.090], dz −0.711.
- D (all 5 B seeds): remove_obs reward 4.000 (paired −14.060, CI [−37.437, 9.316]);
  shuffle_obs 18.200 (+0.140); env_decoupled_remove_obs −30.037 (−48.097 CI [−72.353,
  −23.842]). Fixed-state action change rate zero-obs 45.95% (CI [18.4%, 73.5%]), shuffle
  28.22% (CI [18.1%, 38.4%]). C remove-obs control delta exactly 0 for all seeds.
- Interpretation: B reads substrate input and can change behavior/performance, but shows no
  held-out reward benefit; causal integration through Java substrate is proven separately.

## Exact verification commands and outcomes
| Command | Exit | Result summary |
|---|---:|---|
| `python3 simulation_lab/marl_phase2/scripts/run_training_all.py` (final rerun after config update) | 0 | 15 runs all_ok; logs/checkpoints/summary written |
| `python3 simulation_lab/marl_phase2/scripts/evaluate_phase2.py --config simulation_lab/marl_phase2/configs/training_config.json` | 0 | All A/B/C seeds + D + C control; `eval_summary.json` written |
| `python3 simulation_lab/marl_phase2/scripts/export_phase2_model.py` | 0 | Artifact/resource/schemas/metadata/provenance/corpus; hashes verified |
| `python3 simulation_lab/marl_phase2/scripts/reference_inference.py` | 0 | `Python reference Phase 2 PASS: 61 cases, tol=1e-09` |
| `python3 simulation_lab/marl_phase2/scripts/analyze_results.py` | 0 | `phase2_results_summary.json` written |
| `python3 simulation_lab/marl_phase2/tests/test_environment.py` | 0 | 7/7 tests pass |
| `python3 simulation_lab/marl_phase2/tests/test_substrate_parity.py` | 0 | 6 Java fixtures + 2 trace banks PASS |
| `python3 simulation_lab/marl_phase2/tests/test_training_reproducibility.py` | 0 | Identical seed byte-identical; different seed differs |
| `python3 simulation_lab/marl_phase2/tests/test_export_reference.py` | 0 | Hashes/resource/Stage 5E untouched/reference PASS |
| Combined Python test run (`/tmp/opencode/p2_python_tests.out`) | 0 | All 4 test scripts pass (`exit=0`) |
| `./gradlew test --tests 'com.utdmod.marl.phase2.*' --offline --console=plain` | 0 | 3 suites, 10 tests, 0 failures, 0 errors, 0 skipped |
| `./gradlew build --offline --console=plain` | 0 | `BUILD SUCCESSFUL in 1m`; 215 suites, 1731 tests, 0 failures, 0 errors, 0 skipped |

Test count derivation from Gradle XML results: suites 215, tests 1731, failures 0, errors 0,
skipped 0 (Phase 1 baseline 212 suites/1721 tests + 3 Phase 2 suites/10 Phase 2 tests).
Environment: OpenJDK 17, Python 3.10.12, NumPy 1.26.4, Gradle offline (Loom 1.4.6).

## Hashes / unchanged historical policy
| File | SHA-256 |
|---|---|
| `simulation_lab/marl_phase2/artifacts/phase2_B_seed2001.model.json` | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` |
| `src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json` | `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e` (byte-identical) |
| `simulation_lab/marl_phase2/results/checkpoints/B_seed2001.model.json` | `af7a30d0d3405faf62f27952e55a063df17469a20fe6c056c9630a6af3cd68a3` |
| `simulation_lab/marl_phase2/artifacts/provenance.json` | `10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90` |
| `simulation_lab/marl_phase2/corpus/reference_corpus.json` | `f06037b166673322018faa57622f505547f881b584352533593937fc11762673` |
| Phase 1 historical resource `src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json` | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` (unchanged) |
| Historical Stage 5E NPZ `.../stage5e_prepublication_validation_20261228/checkpoints/A/receiver_seed2000_B.npz` | `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc` (unchanged) |

Provenance records: `minecraft_launched=false`, `python_utd_substrate_evolved=false`,
`stage5e_parameters_used=false`, `stage5e_policy_modified=false`,
`utd_equations_modified=false`; parameters SHA-256
`f8098415f74e523ba2e78864cfee1fe10c04ad883866c9c345877fdd49472ec1`.

## Git diff / working tree inventory
- Baseline branch `defect-correction-baseline`, baseline HEAD
  `541e884238c18cfcd396ae6df5f836440382a7b4`. No commit, push, merge, reset, or publish.
- All Phase 1 + Phase 2 work remains uncommitted in the working tree.
- Tracked modifications (`git diff --stat`, Phase 1 + config): `build.gradle`, `UTDMod.java`,
  `TensionHostileEscalationGoal.java`, `FieldActuatorRegistry.java`,
  `MobConditioningService.java`, `SpeciesConditioning.java`,
  `utd-mod-config.properties`, `FieldActuatorRegistryTest.java`,
  `SpeciesConditioningTest.java` (9 files, +92/−34 before Phase 2 doc additions; Phase 2 adds
  config documentation + Phase 2 wiring inside untracked `com/utdmod/marl/*` and
  `com/utdmod/marl/phase2/*`).
- Phase 2 created files:
  - `docs/marl_phase2/`: `PHASE2_CONTRACT_AUDIT.md`, `HEADLESS_ENVIRONMENT.md`,
    `REWARD_AND_OBJECTIVE.md`, `INFERENCE_PARITY_REPORT.md`, `JAVA_POLICY_INTEGRATION.md`,
    `HEADLESS_INTEGRATION_REPORT.md`, `PHASE2_RESULTS.md`, `PHASE2_IMPLEMENTATION_REPORT.md`.
  - `simulation_lab/marl_phase2/`: `artifacts/*` (7 files), `configs/training_config.json`,
    `corpus/reference_corpus.json`, `scripts/*` (9 files), `substrate_traces/*` (4 JSON files),
    `tests/*` (4 files), `results/*` and `results/train/*`, `results/train_logs/*`,
    `results/checkpoints/*`, `results/eval/*`.
  - `src/main/java/com/utdmod/marl/phase2/`: 13 Java files listed in `JAVA_POLICY_INTEGRATION.md`.
  - `src/test/java/com/utdmod/marl/phase2/`: `Phase2SubstrateBridge.java`,
    `Phase2InferenceParityTest.java`, `Phase2ControllerTest.java`,
    `Phase2CausalIntegrationTest.java`.
  - `src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json`.
- Phase 2-aware edits inside untracked Phase 1 files: `MarlSkeletonController.java`
  (`forPhase2`/`decidePhase2`), `MarlSkeletonConfig.java` (`marl_skeleton_policy_mode`,
  `isPhase2Enabled`), `MarlSkeletonService.java` (opt-in Phase 2 path), `MarlTelemetry.java`
  (`recordExecution`/counters), and tracked `utd-mod-config.properties` documentation.

## Constraints confirmation
- Minecraft client/server/world was **not launched**; all Java evidence is JUnit headless tests.
- Historical Stage 5E policy/checkpoint/result files were **not modified or used**; Phase 1
  resource and NPZ hashes verified unchanged.
- UTD equations/coefficients/integration order/state semantics were not modified; Python never
  evolves a UTD substrate (read-only Java traces).
- No hidden inter-agent communication/shared policy state: per-UUID controller state only.
- No live behavioral transfer, AGI, or performance-benefit claims.

## Final decision gate
**Status: `PARTIAL`**
Rationale: the new compatible UTD-conditioned policy, artifacts, parity, Java opt-in
integration, and headless causal substrate integration are implemented and verified, but
held-out evaluation does not show performance benefit of UTD conditioning over combat-only or
masked controls, and no live Minecraft test was performed. Controlled live testing is not
justified by the current headless performance evidence as a demonstrated improvement; if
pursued it should be treated as exploratory and separately authorized.
