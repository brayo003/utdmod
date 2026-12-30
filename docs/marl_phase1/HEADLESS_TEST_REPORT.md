# Headless Test Report

## Environment
- Java: OpenJDK 17 (`/usr/lib/jvm/java-17-openjdk-amd64`, `org.gradle.java.home` in `gradle.properties`)
- Python: 3.10.12
- NumPy: 1.26.4
- Gradle build: offline (`--offline`), Fabric Loom 1.4.6, Minecraft 1.20.4 mappings/dependencies present in local cache
- No Minecraft client/server/world was launched; no gameplay/network/render live testing was performed.

## Commands and results
| # | Command | Exit | Result |
|---:|---|---:|---|
| 1 | `cd simulation_lab/marl_phase1/scripts && python3 export_policy.py` | 0 | Model/schemas/metadata/provenance/corpus/resource generated; SHA checks passed |
| 2 | `cd simulation_lab/marl_phase1/scripts && python3 test_reference.py` | 0 | `artifact/provenance/reference tests PASS` |
| 3 | `cd simulation_lab/marl_phase1/scripts && python3 reference_inference.py` | 0 | `Python reference corpus PASS: 27 cases, tolerance 1e-09` |
| 4 | `./gradlew compileJava compileTestJava --offline --console=plain -q` | 0 | Java main + test compile clean (deprecation notes only) |
| 5 | `./gradlew test --offline --console=plain --tests 'com.utdmod.marl.*' --tests 'com.utdmod.mob.ZombieSubstrateContributionTest' --tests 'com.utdmod.mob.SpeciesConditioningTest' --tests 'com.utdmod.field.FieldActuatorRegistryTest'` | 0 | Targeted suites pass (42 tests at that run: marl 23 + zombie 7 + species 5 + registry 7) |
| 6 | `./gradlew test --offline --console=plain` | 0 | BUILD SUCCESSFUL; 212 test suites, **1721 tests, 0 failures, 0 errors, 0 skipped** |
| 7 | `./gradlew build --offline --console=plain` | 0 | BUILD SUCCESSFUL; remapped jars built |

Build artifacts produced by `build`:
- `build/libs/utdmod-1.4.0-road-ecology.jar` (3,116,247 bytes)
- `build/libs/utdmod-1.4.0-road-ecology-sources.jar` (2,632,672 bytes)

Gradle printed benign notices that common `/usr/lib/jvm/openjdk-17/21/25` locations did not contain a java executable; the configured JDK 17 built and tested successfully.

## New/updated headless suites
| Suite | Tests | Focus |
|---|---:|---|
| `com.utdmod.marl.MarlModelInferenceTest` | 7 | bundled model load/metadata/resource byte identity; Python corpus parity; tie fixture lowest-index; invalid input (null/dim/NaN/Inf/overflow); malformed model; compatibility gate/direct historical parity; historical action mapping |
| `com.utdmod.marl.MinecraftObservationContractTest` | 4 | current+cardinal published sampling, missing-chunk zeros + presence mask, diagonal exclusion, local position, sentinel resource, metadata; non-finite rejection; authoritative data view; schema declarations |
| `com.utdmod.marl.SkeletonActionContractTest` | 5 | action IDs/preconditions; all-action allowed; missing target/LOS/bow/navigation; decision/fire cooldown; vanilla ownership/item-use suppression; null fail-closed |
| `com.utdmod.marl.MarlSkeletonControllerTest` | 6 | per-entity independent cooldown/state; recovered policy blocked/HOLD; observation/schema/non-finite/context/policy-exception fallbacks; short-circuit before policy call; bounded telemetry drop; executor null fail-closed |
| `com.utdmod.marl.HeadlessCausalIntegrationTest` | 1 | real `ChunkTensionData` integration/publication with fake world; disabled negative control; zombie impulse causally raises published observation; threshold fixture HOLD→FIRE; recovered policy stays blocked/HOLD |
| `com.utdmod.mob.ZombieSubstrateContributionTest` | 7 | defaults/disabled; property clamp; formula caps/invalid; deterministic own-chunk attribution/no spread; disabled negative control; authoritative injection + cooldown + unload; zero/null no-ops |
| `com.utdmod.mob.SpeciesConditioningTest` | 5 | updated skeleton attribute target correction (movement speed; no attack-speed target) |
| `com.utdmod.field.FieldActuatorRegistryTest` | 7 | registry now registers exactly 10 production actuators incl. `marl_skeleton` and `zombie_substrate_contribution` |

Full suite totals from `build/test-results/test/TEST-*.xml`: 212 suite files, 1721 tests, 0 failures, 0 errors, 0 skipped.

## Test design and limitations
- Tests are pure JVM/headless. World-dependent paths use constructor-bypassed fake `ServerWorld` objects supplying only `isChunkLoaded`, `PersistentStateManager`, registry key and time, matching the existing reference harness technique.
- No live `MobEntity`, skeleton AI, navigation, bow projectile, chunk-load/unload event dispatch, networking or client rendering was exercised.
- The fixture threshold policy used in the causal test is **synthetic test input**, not a recovered/trained policy.
- Direct recovered-policy inference parity is verified on historical observations; Minecraft skeleton behavior of the recovered policy is intentionally **not tested** because it fails the compatibility gate and is never applied.
- Live performance/tick-budget behavior under real mob counts is **not tested**.
- No claim of in-game transfer or behavioral effect is made from headless evidence.
