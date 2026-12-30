# Phase 1 Implementation Report — UTD-MARL to Minecraft Skeleton Headless Port

## Executive summary
Phase 1 headless infrastructure is implemented and verified: the protocol-selected Stage 5E policy was frozen from its original NPZ with SHA-256/provenance checks, versioned historical/Minecraft observation and action contracts were defined, deterministic Java inference matches the independent Python reference corpus, a separate opt-in MARL skeleton controller and a bounded opt-in zombie substrate contribution were implemented and wired into the existing Java substrate/actuator lifecycle, skeleton conditioning was corrected for Minecraft 1.20.4, and headless tests demonstrate causality through the real `ChunkTensionData` integration/publication path.

The recovered historical policy is explicitly **schema-incompatible** with Minecraft skeleton combat (unsupported resource channel, different position semantics, no target/LOS/aim/fire/evade actions). It was not relabeled, and no substitute/random policy was presented as trained. The controller classifies it `POLICY_INCOMPATIBLE` and emits `HOLD` only. Live Minecraft verification and policy fine-tuning/retraining were intentionally not performed.

## Exact status table
| Work item | Status |
|---|---|
| Protocol-selected policy recovery/freeze | COMPLETE |
| Artifact metadata/schemas/provenance/SHA-256/corpus | COMPLETE |
| Python reference implementation and parity tests | COMPLETE |
| Historical observation/action contracts | COMPLETE |
| Minecraft observation/action contracts | COMPLETE |
| Java two-head inference and validation | COMPLETE |
| Skeleton conditioning correction (vanilla 1.20.4 attribute) | COMPLETE |
| Separate MARL skeleton controller/telemetry/lifecycle | COMPLETE |
| Recovered-policy Minecraft skeleton deployment | BLOCKED |
| Zombie substrate contribution | COMPLETE |
| Runtime wiring (UTDMod, registry, config properties) | COMPLETE |
| Headless causal integration test | COMPLETE |
| Java compile/test/build verification | COMPLETE |
| Required documentation | COMPLETE |
| Live Minecraft verification | NOT PERFORMED |
| Policy fine-tuning or retraining | NOT PERFORMED |
| Substitution of a compatible trained skeleton combat policy | NOT IMPLEMENTED |
| Live in-game behavioral transfer verification | NOT TESTED |

## 12 decision-gate answers
1. **Was the policy recovered from the protocol-selected checkpoint without retraining, fine-tuning, or parameter changes?** **YES.** `stage5e/checkpoints/A/receiver_seed2000_B.npz` (experiment A, first pre-registered seed 2000, condition B receiver) was read only and copied unchanged; selection was by protocol position, not test return.
2. **Are source and artifact provenance verified with SHA-256?** **YES.** Source SHA-256 `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc`; model artifact/resource SHA-256 `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a`; `provenance.json` and Python/Java tests verify hashes and byte identity.
3. **Does Java inference match the independent Python reference corpus?** **YES.** 27/27 cases (23 recovered + 4 synthetic tie fixture) pass within `1e-9`; synthetic tie cases select lowest index; invalid inputs fail closed with typed exceptions.
4. **Are historical observation and action contracts preserved and versioned?** **YES.** `utd-marl-historical-obs-v1` (32-D, 5×6 + position, resource/position semantics) and `utd-marl-historical-action-v1` (4 direction + 2 exploit heads, action IDs 0–5) are documented and emitted as JSON schemas.
5. **Is the recovered policy schema-compatible with Minecraft skeleton combat?** **NO — BLOCKED.** Resource channel is unsupported, position semantics differ, and no historical action maps to combat actions. The compatibility gate rejects it; no relabeling was done.
6. **Does the Minecraft observation contract read only the authoritative Java substrate publication and handle missing/non-finite data?** **YES.** `MinecraftObservationAdapter` samples only `ChunkTensionData`'s published view (documented startup fallback before first epoch), sets missing cardinal chunks to zeros with presence-mask bits, uses explicit `resource_norm=0.0` unsupported sentinel, local in-chunk position, and rejects non-finite data.
7. **Is the Minecraft action contract complete and fail-closed?** **YES.** Seven actions (`HOLD..EVADE`), target/LOS/bow/navigation checks, default 5-tick decision cooldown, 20-tick fire cooldown, vanilla ownership/item-use arbitration, and fallback to `HOLD`.
8. **Is the MARL skeleton controller separate, opt-in, per-entity and free of hidden inter-agent sharing?** **YES.** Separate field actuator `marl_skeleton`, disabled by default, per-UUID state only, stateless policy interface, bounded telemetry, unload/stop cleanup, never removes vanilla goals or injects targets.
9. **Is the skeleton conditioning correction applied while preserving zombie behavior?** **YES.** `SKELETON` now targets existing `GENERIC_MOVEMENT_SPEED`; invalid `ATTACK_SPEED` target/branch removed; zombie condition unchanged and covered by tests.
10. **Is zombie substrate contribution opt-in, exact-species, bounded, cooldown-gated and routed through the existing authoritative impulse path?** **YES.** Default disabled; exact `EntityType.ZOMBIE`; per-zombie `0.001`, max 8 zombies, max `0.008`/chunk, cooldown 5 ticks; own-chunk attribution only; injected only via `ChunkTensionData.addInstantaneousImpulse`.
11. **Do headless tests demonstrate causal effect through the real substrate integration/publication without a parallel substrate?** **YES.** `HeadlessCausalIntegrationTest` runs real `ChunkTensionData.integrateAllSubstrateStates`; enabled zombie contribution raises published activation vs disabled control, drives fixture `HOLD→FIRE`, and recovered policy remains blocked/HOLD.
12. **Was live Minecraft gameplay/server verification or policy fine-tuning performed?** **NO.** Both are **NOT PERFORMED**; full headless Java build/tests passed (1721 tests, 0 failures/errors/skips) but in-game behavioral transfer remains **NOT TESTED**.

## Constraints and branch discipline
- Branch inspected: `defect-correction-baseline`, baseline HEAD `541e884`; working tree was clean before Phase 1 edits.
- No commit, merge, reset, push, publish, or release performed.
- No Minecraft launch, server, world or gameplay test performed.
- No policy fine-tuning/retraining, new experiments, parameter changes, or modification of historical Stage 5E checkpoint/results.
- No UTD equation/coefficient/integration-order/state/reward/observation-semantics changes.
- Existing deterministic UTD-conditioned zombie path preserved; new MARL skeleton controller is separate; Java substrate remains authoritative with no parallel substrate; no hidden inter-agent state sharing.
- New switches (`marl_skeleton_controller_enabled`, `zombie_substrate_contribution_enabled`) default false; existing `mob_conditioning_enabled=true` preserved.

## Verification commands and exact results
| Command | Exit | Result summary |
|---|---:|---|
| `cd simulation_lab/marl_phase1/scripts && python3 export_policy.py` | 0 | Frozen artifact/schemas/metadata/provenance/corpus/resource; source SHA checked |
| `cd simulation_lab/marl_phase1/scripts && python3 test_reference.py` | 0 | `artifact/provenance/reference tests PASS` |
| `cd simulation_lab/marl_phase1/scripts && python3 reference_inference.py` | 0 | `Python reference corpus PASS: 27 cases, tolerance 1e-09` |
| `./gradlew compileJava --offline --console=plain -q` | 0 | Main compile pass |
| `./gradlew compileJava compileTestJava --offline --console=plain -q` | 0 | Main + test compile pass (deprecation notes only) |
| `./gradlew test --offline --console=plain --tests 'com.utdmod.marl.*' --tests 'com.utdmod.mob.ZombieSubstrateContributionTest' --tests 'com.utdmod.mob.SpeciesConditioningTest' --tests 'com.utdmod.field.FieldActuatorRegistryTest'` | 0 | Targeted suites pass (42 tests at that run) |
| `./gradlew test --offline --console=plain` | 0 | BUILD SUCCESSFUL; 212 suites, 1721 tests, 0 failures, 0 errors, 0 skipped |
| `./gradlew build --offline --console=plain` | 0 | BUILD SUCCESSFUL; jars produced (`utdmod-1.4.0-road-ecology.jar` 3,116,247 bytes; sources jar 2,632,672 bytes) |

Environment: OpenJDK 17, Python 3.10.12, NumPy 1.26.4, Gradle offline with existing cached Minecraft 1.20.4/Fabric Loom 1.4.6 dependencies. Gradle emitted benign notices about absent common JDK locations; configured JDK 17 succeeded.

## Recovered artifact summary
- Model: `simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.model.json` (SHA-256 `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a`, 7741 bytes), packaged byte-identically at `src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json`.
- Metadata: seed 2000, condition B, experiment A, receiver, baseline `1.7809326783906`, seen updates `2560`.
- Corpus: 23 recovered cases + 4 synthetic tie cases; tolerance `1e-9`.
- Model type: two independent linear softmax heads (direction 4×32, exploit 2×32), float64, stable clipped softmax, lowest-index greedy tie break.

## Changed / created / deleted file inventory
Deleted files: none.

### Modified tracked files (8)
- `src/main/java/com/utdmod/UTDMod.java` (M)
- `src/main/java/com/utdmod/ai/TensionHostileEscalationGoal.java` (M)
- `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` (M)
- `src/main/java/com/utdmod/mob/MobConditioningService.java` (M)
- `src/main/java/com/utdmod/mob/SpeciesConditioning.java` (M)
- `src/main/resources/utd-mod-config.properties` (M)
- `src/test/java/com/utdmod/field/FieldActuatorRegistryTest.java` (M)
- `src/test/java/com/utdmod/mob/SpeciesConditioningTest.java` (M)

### Created files (58)
- `docs/marl_phase1/HEADLESS_TEST_REPORT.md`
- `docs/marl_phase1/MARL_ACTION_CONTRACT.md`
- `docs/marl_phase1/MARL_JAVA_INFERENCE.md`
- `docs/marl_phase1/MARL_MODEL_SPECIFICATION.md`
- `docs/marl_phase1/MARL_OBSERVATION_CONTRACT.md`
- `docs/marl_phase1/MARL_POLICY_RECOVERY.md`
- `docs/marl_phase1/MARL_SKELETON_CONTROLLER.md`
- `docs/marl_phase1/ZOMBIE_SUBSTRATE_CONTRIBUTION.md`
- `simulation_lab/marl_phase1/artifacts/action_schema_historical_v1.json`
- `simulation_lab/marl_phase1/artifacts/action_schema_minecraft_v1.json`
- `simulation_lab/marl_phase1/artifacts/observation_schema_historical_v1.json`
- `simulation_lab/marl_phase1/artifacts/observation_schema_minecraft_v1.json`
- `simulation_lab/marl_phase1/artifacts/provenance.json`
- `simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.metadata.json`
- `simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.model.json`
- `simulation_lab/marl_phase1/corpus/reference_corpus.json`
- `simulation_lab/marl_phase1/scripts/export_policy.py`
- `simulation_lab/marl_phase1/scripts/reference_inference.py`
- `simulation_lab/marl_phase1/scripts/test_reference.py`
- `src/main/java/com/utdmod/marl/DecisionStatus.java`
- `src/main/java/com/utdmod/marl/HistoricalActionContract.java`
- `src/main/java/com/utdmod/marl/HistoricalObservationContract.java`
- `src/main/java/com/utdmod/marl/MarlInferenceException.java`
- `src/main/java/com/utdmod/marl/MarlInferenceResult.java`
- `src/main/java/com/utdmod/marl/MarlModel.java`
- `src/main/java/com/utdmod/marl/MarlModelException.java`
- `src/main/java/com/utdmod/marl/MarlSkeletonActuator.java`
- `src/main/java/com/utdmod/marl/MarlSkeletonConfig.java`
- `src/main/java/com/utdmod/marl/MarlSkeletonController.java`
- `src/main/java/com/utdmod/marl/MarlSkeletonService.java`
- `src/main/java/com/utdmod/marl/MarlTelemetry.java`
- `src/main/java/com/utdmod/marl/MinecraftObservation.java`
- `src/main/java/com/utdmod/marl/MinecraftObservationAdapter.java`
- `src/main/java/com/utdmod/marl/MinecraftObservationContract.java`
- `src/main/java/com/utdmod/marl/MinecraftPolicyOutput.java`
- `src/main/java/com/utdmod/marl/MinecraftSkeletonPolicy.java`
- `src/main/java/com/utdmod/marl/ObservationContractException.java`
- `src/main/java/com/utdmod/marl/PolicyCompatibilityReport.java`
- `src/main/java/com/utdmod/marl/RecoveredSkeletonPolicy.java`
- `src/main/java/com/utdmod/marl/SkeletonAction.java`
- `src/main/java/com/utdmod/marl/SkeletonActionContext.java`
- `src/main/java/com/utdmod/marl/SkeletonActionContract.java`
- `src/main/java/com/utdmod/marl/SkeletonDecision.java`
- `src/main/java/com/utdmod/marl/TwoHeadInference.java`
- `src/main/java/com/utdmod/marl/VanillaSkeletonActionExecutor.java`
- `src/main/java/com/utdmod/mob/ZombieSubstrateActuator.java`
- `src/main/java/com/utdmod/mob/ZombieSubstrateContribution.java`
- `src/main/java/com/utdmod/mob/ZombieSubstrateContributionConfig.java`
- `src/main/java/com/utdmod/mob/ZombieSubstrateContributionMetrics.java`
- `src/main/java/com/utdmod/mob/ZombieSubstrateContributionService.java`
- `src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json`
- `src/test/java/com/utdmod/marl/HeadlessCausalIntegrationTest.java`
- `src/test/java/com/utdmod/marl/MarlModelInferenceTest.java`
- `src/test/java/com/utdmod/marl/MarlSkeletonControllerTest.java`
- `src/test/java/com/utdmod/marl/MinecraftObservationContractTest.java`
- `src/test/java/com/utdmod/marl/SkeletonActionContractTest.java`
- `src/test/java/com/utdmod/mob/ZombieSubstrateContributionTest.java`

## Residual risks and limitations
- Recovered Stage 5E policy cannot be deployed as a Minecraft skeleton combat policy without inventing semantics; this is the deployment blocker.
- No live Minecraft test was run, so actual entity/AI/navigation/bow behavior, event dispatch, tick budget and in-game telemetry are unknown.
- Headless causal test uses a constructor-bypassed fake `ServerWorld` only to satisfy the existing substrate API; no live chunk/world systems were exercised.
- New config switches are off by default; enabling the controller currently still yields `HOLD` because the bundled recovered policy fails the compatibility gate.
- Live performance and multi-entity scaling remain NOT TESTED.

## Recommendation
**BLOCKED**

The headless Phase 1 infrastructure is complete and build-verified, and the zombie-contribution/controller mechanisms are ready for a separate carefully scoped live-infrastructure check. However, the recovered Stage 5E policy is schema-incompatible with Minecraft skeleton combat, and substituting or relabeling another policy is forbidden; therefore the trained-policy deployment/live-verification gate is **BLOCKED** pending a separately approved, schema-compatible policy artifact/training phase.
