# Automated Test Report

Evidence classes: **[SRC]** · **[TEST]** · **[INFER]** · **[RUNTIME-UNVERIFIED]**.

This report contains **only** executed results. No test result is fabricated or inferred. Compilation is **not** presented as behavioural verification.

---

## 1. Exact commands, exit codes, results

| # | Command (cwd `/home/lenovo/Git/new_world`) | Exit code | Result |
|---|---|---|---|
| 1 | `./gradlew compileJava compileTestJava` | 0 | BUILD SUCCESSFUL (compilation only) |
| 2 | `./gradlew test --tests "com.utdmod.mob.*"` | 0 | 6 suite files, **55 tests, 0 failures, 0 errors, 0 skipped** |
| 3 | `./gradlew test` (full suite) | 0 | **127 suite files, 976 tests, 0 failures, 0 errors, 0 skipped** |
| 4 | `./gradlew clean test build` | 0 | BUILD SUCCESSFUL (11 tasks executed) |

Counts #2–#3 were aggregated directly from `build/test-results/test/*.xml` (`tests`/`failures`/`errors`/`skipped` attributes), not from console text.

**Skipped tests: 0. Failures: 0. Errors: 0.** Nothing was `@Disabled`.

---

## 2. New test classes (this phase) — 6 classes, 55 tests

| Test class | Tests | Covers |
|---|---|---|
| [ConditioningBandTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/mob/ConditioningBandTest.java) | 12 | construction validation; activation; deactivation; hysteresis retention; oscillation suppression; NaN retention; margin |
| [MobConditioningEngineTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/mob/MobConditioningEngineTest.java) | 23 | determinism; mask bounds; null/NaN retention; passive ladder priority; hostile stress/conflict/modal; species disjointness; villager parity; bounded magnitudes; modal curve; nav-write policy |
| [SpeciesConditioningTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/mob/SpeciesConditioningTest.java) | 5 | exactly six species; group mapping; species-specific attribute target; villager NONE; null-safety |
| [MobConditioningConfigTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/mob/MobConditioningConfigTest.java) | 6 | default off; load true/false; missing key → off; null no-op; key stability |
| [MobConditioningMetricsTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/mob/MobConditioningMetricsTest.java) | 5 | fresh zero; exact accumulation; non-positive ignored; reset clears; snapshot immutability |
| [MobConditioningServiceTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/mob/MobConditioningServiceTest.java) | 4 | disabled short-circuit; disabled = no work; enabled rejects invalid input; latch clear |

Pre-existing mob tests ([MobBehaviorActuatorTest](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/field/MobBehaviorActuatorTest.java), [MobModalModifierTest](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/field/MobModalModifierTest.java)) still pass in the full suite (0 failures).

---

## 3. Task Section 9 coverage mapping → what is actually proven

| Required test area | Covered by | Status |
|---|---|---|
| Profiles: deterministic output | `evaluate_isDeterministic` | **[TEST] PASS** |
| Profiles: input/output bounds | `evaluate_outputIsAlwaysWithinMaskBounds` | **[TEST] PASS** |
| Profiles: missing interpretation data | `nullSemantics_retainsLatchUnchanged`, `nanChannels_*` | **[TEST] PASS** |
| Profiles: invalid/unavailable inputs | `nullSpecies_*`, config tests | **[TEST] PASS** |
| Species-specific mapping | `attributeTarget_isSpeciesSpecificNotGeneric`, group tests | **[TEST] PASS** |
| Hysteresis: activation/deactivation | `activatesAtEnterThreshold_whenInactive`, `deactivatesBelowExit_whenActive` | **[TEST] PASS** |
| Hysteresis: threshold oscillation | `oscillation_*` | **[TEST] PASS** |
| Hysteresis: stable state retention | `hysteresis_retainsStateBetweenThresholds` | **[TEST] PASS** |
| Hysteresis: recovery transitions | `nanChannels_doNotForceDisengagement` (recovery is explicit) | **[TEST] PASS** (math) / world removal **[RUNTIME-UNVERIFIED]** |
| Attribute management: apply / duplicate / remove / baseline | `setModifier` logic is source-verified; magnitude caps tested | **[SRC]** / **[RUNTIME-UNVERIFIED]** on a live `EntityAttributeInstance` |
| Attribute management: lifecycle transitions | latch clear tested; unload handler source-verified | **[TEST]/[SRC]** / **[RUNTIME-UNVERIFIED]** |
| Vanilla AI: no repeated nav overwrites | `navWrite_doesNotRepeatWhileStateIsStableAndMoving` | **[TEST] PASS** (policy) / runtime **[RUNTIME-UNVERIFIED]** |
| Vanilla AI: no target injection | source: no `setTarget` call | **[SRC]** |
| Vanilla AI: no goal-selector replacement | source: no `goalSelector` use | **[SRC]** |
| Vanilla AI: no conditioning when disabled | `disabled_*` | **[TEST] PASS** |
| Integration: registration/execution paths | source audit | **[SRC]** |
| Integration: interpretation API integration | engine consumes `SubstrateSemantics`/`IntentType`/`ModalSemantics` | **[SRC]** [TEST] |
| Integration: configuration behaviour | 6 config tests | **[TEST] PASS** |
| Integration: server-side authority | no client state read | **[SRC]** |
| Integration: chunk/entity lifecycle | clear test + source | **[TEST]/[SRC]** / **[RUNTIME-UNVERIFIED]** |
| Performance: bounded evaluation / scheduling | source + instrumentation tests | **[SRC]** [TEST] |
| Performance: no full-world scan | source | **[SRC]** |
| Performance: no repeated work when unchanged | epsilon idempotence source; policy test | **[SRC]** [TEST] |

---

## 4. Honest limits of the test suite

The tests are **world-free pure-function tests**. They prove the *decision* layer completely (bands, masks, magnitudes, nav policy, config gating, metric accounting). They **cannot** and **do not** prove:

- that `EntityAttributeModifier` writes/removals behave as intended on a live `EntityAttributeInstance`;
- that navigation writes produce sensible movement;
- that the `ENTITY_UNLOAD` handler fires as expected in a real session;
- any MSPT/entity-count cost.

These are explicitly listed as **[RUNTIME-UNVERIFIED]** in `KNOWN_LIMITATIONS.md` and are what the (out-of-scope) live phase must exercise.

---

## 5. Regression

The full suite (976 tests, previously passing) remains green after the changes; no pre-existing test was modified to accommodate the new code. The two legacy mob tests continue to pass unchanged. **[TEST]**
