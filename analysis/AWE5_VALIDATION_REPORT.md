# AWE-5 Validation Report

**Stage:** AWE-5 — Interpretation and Actuator Integration
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Final commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (no commit was created)
**Date:** 2026-11-19 (recheck; original AWE-5 record dated 2026-11-18)
**Final verdict:** **PASS for engineering and headless production-path validation. Live gameplay
and player-visible observation are NOT EXERCISED.** No AWE-6 or AWE-7 work was started.

---

## 1. Scope and result summary

AWE-5 adds one production actuator, `ecological_vegetation`, that converts interpreted UTD substrate
and existing ecological state into a single visible vanilla plant in verified air above plantable
natural soil. It does not replace interpretation, bypass Memory/Depth, hardcode biome rules, create a
second engine/registry/scheduler/state store, or allow uncontrolled block placement.

| Category | Verdict |
|---|---|
| Engineering (policy, determinism, bounds, site safety, unit tests) | **PASS** |
| Headless production path (registration, invocation, cadence, accessors, decision) | **PASS** |
| Production source integration (single write site, existing logging, no bypath) | **PASS** |
| AWE-0/1/2/2.5/3/4 regressions | **PASS** |
| Persistence compatibility (no new fields; existing NBT round-trip) | **PASS** |
| Live Minecraft execution (`setBlockState`, server, client) | **NOT EXERCISED** |
| Player-visible vegetation observed by a player | **NOT EXERCISED** |
| AWE-6 persistence / dormant evolution | **NOT IMPLEMENTED** (out of scope) |
| AWE-7 integrated AWE-wide validation | **NOT IMPLEMENTED** (out of scope) |

The AWE-5 evidence harness reports `experiments=90 failures=0`, `scenarios=15`, `reachability_rows=9`,
`mapping_rows=12`, `mutation_rows=5`, `performance_rows=5`, `registered_actuators=8`,
`verdict=PASS`.

---

## 2. Files

### 2.1 New production files

| File | Lines | Role |
|---|---:|---|
| `src/main/java/com/utdmod/field/VegetationEstablishment.java` | 314 | pure establishment policy, site predicate, deterministic candidates |
| `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` | 398 | registered production actuator |

### 2.2 New tests and evidence harness

| File | Role |
|---|---|
| `src/test/java/com/utdmod/field/EcologicalVegetationActuatorTest.java` | 15 pure-logic tests |
| `simulation_lab/reference/java/com/utdmod/ecology/Awe5Evidence.java` | V1–V18, scenarios A–E, tables, digests |

### 2.3 Additive modifications

| File | Change |
|---|---|
| `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` | registers the eighth actuator; adds `registeredIds()` / `registeredCount()` |
| `src/main/java/com/utdmod/core/TerrainMutationSafety.java` | adds `isPlantableSoil(GroundMaterial)` / `isPlantableSoil(Block)` |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | adds read-only `localEcologySnapshot` / `localPropagulePressure`; factors AWE-4 propagule loop into a shared helper with identical behaviour |
| `build.gradle` | adds `runAwe5Validation` |
| `simulation_lab/reference/java/com/utdmod/reference/ReferenceSelfTest.java` | adds `Awe5Evidence.java` to the documented headless-adapter allowlist |
| `analysis/AWE1_INITIALIZATION/AWE_PROGRAM_STATUS.md` | authoritative status update (only status file touched) |

### 2.4 Reports and evidence

`analysis/AWE5_ACTUATOR_ARCHITECTURE.md`, `AWE5_STATE_TO_WORLD_MAPPING.md`,
`AWE5_WORLD_MUTATION_POLICY.md`, `AWE5_GAMEPLAY_EFFECTS.md`, `AWE5_VALIDATION_REPORT.md`,
`AWE5_PERFORMANCE_REPORT.md`, `AWE5_MANIFEST.sha256`, and
`analysis/AWE5_VALIDATION/` (`experiments.csv`, `actuator_reachability.csv`,
`state_to_world_mapping.csv`, `world_mutations.csv`, `gameplay_scenarios.csv`, `performance.csv`,
`configuration.csv`, `not_implemented.csv`, `SUMMARY.txt`, per-file `.sha256`).

---

## 3. Actuator reachability

`analysis/AWE5_VALIDATION/actuator_reachability.csv` (9 rows):

| Actuator | Registered | Invoked by `actuateAll` | Verdict |
|---|---|---|---|
| `mob_behavior` | yes | yes | **PASS** (entity mutation NOT EXERCISED) |
| `village` | yes | yes | **PASS** (live village NOT EXERCISED) |
| `weather` | yes | no (skipped by design) | **RUNTIME DISABLED** |
| `resource_regeneration` | yes | yes | **PASS** (live write NOT EXERCISED) |
| `particle_visual` | yes | yes | **PASS** (client rendering NOT EXERCISED) |
| `grass_wear` | yes | yes | **PASS** (live write NOT EXERCISED) |
| `settlement_structure` | yes | yes | **PASS** (live write NOT EXERCISED) |
| `ecological_vegetation` | yes | yes | **PASS** (live write NOT EXERCISED) |
| implemented but unregistered | — | — | **NOT IMPLEMENTED** (none exist) |

The harness replaces each registered id with a probe through the public registry API and observes
`actuateAll`: 7 of 8 are invoked, matching the design (weather is intentionally skipped). It then
restores the real registry and drives `ecological_vegetation` through the exact production entry
point (`FieldActuatorRegistry.actuateAll`, the call `TensionServerTick` makes), not by invoking the
actuator directly: the first registry call seeds the jittered cadence without evaluating, the next
interval reaches the local ecology and propagule accessors and the bounded world-inspection path,
writes no block, and a chunk without a local unit is refused without creating one. A direct call is
kept only as the cheap authorisation-gate check.

---

## 4. Effects and causal chains

The implemented effect is one vanilla plant (`SHORT_GRASS`, `FERN`, `OAK_SAPLING`, `MOSS_CARPET`)
placed into verified air above `GRASS_BLOCK`/`DIRT`/`COARSE_DIRT`, driven by interpreted
`deepHistory`, `memory`, `activation`, `ecologicalStress`, `recoveryState`, `prosperityPotential`,
`localDensity`, plus `LocalEcologySnapshot` and AWE-4 propagule pressure. The full chain is documented
in `AWE5_GAMEPLAY_EFFECTS.md` §2 and `AWE5_STATE_TO_WORLD_MAPPING.md` §2.

Causal attribution is observable through the existing channels: `[CAUSAL-CHAIN]` diagnostics,
`actuator_invocation` accounting and `actuator_decision` records with the block actually written.
No new telemetry format was introduced. V18 confirms `TensionServerTick` still calls
`InterpretationService.interpretWorld` then `FieldActuatorRegistry.actuateAll`, and that the actuator
consumes production state rather than a parallel model.

---

## 5. Mutation safety

`AWE5_WORLD_MUTATION_POLICY.md` defines the policy. The verifiable properties are:

| Property | Verdict | Evidence |
|---|---|---|
| exactly one `world.setBlockState` in the actuator | **PASS** | V6 `single_write_site` |
| write preceded by a TOCTOU air re-read | **PASS** | V6 `write_guarded_by_air` |
| chosen vanilla block must survive (`canPlaceAt`) before the write | **PASS** | V6 `vanilla_survival_checked`, V18 |
| no forced chunk load / no direct chunk access | **PASS** | V6 `no_forceload` |
| unloaded neighbour rejects the site | **PASS** | V6, V9 |
| non-plantable surface (stone/sand/gravel/path/player blocks) rejects | **PASS** | V5, V17 |
| occupied target (existing cover/vegetation) rejects | **PASS** | V5, V17 |
| obstruction (wall/torch/container/ceiling) rejects | **PASS** | V17 |
| darkness rejects | **PASS** | V5 |
| at most 4 candidates / 2 placements per evaluation | **PASS** | V14, unit tests |
| deterministic candidates, no world RNG | **PASS** | V8 |
| structural idempotence (non-air target) | **PASS** | V7 |
| live block write accepted by Minecraft | **NOT EXERCISED** | block registry unavailable headlessly |
| live player-structure test | **NOT EXERCISED** | requires a running server |

---

## 6. Lifecycle

| Property | Verdict |
|---|---|
| missing local unit is not fabricated | **PASS** (V9) |
| unloaded chunk is never mutated | **PASS** (V9) |
| per-chunk cadence seeded without evaluating | **PASS** (V2) |
| production registry call reaches the state path and writes nothing headlessly | **PASS** (V2) |
| immediate repeat is blocked; next interval evaluates again | **PASS** (V2) |
| missing local unit is refused without creation through the registry | **PASS** (V2, V9) |
| post-placement cooldown enforced | **PASS** (logic; unit tests) |
| transient cooldown map cleaned and bounded | **PASS** (code + config) |
| persistence round-trip of existing ecological state | **PASS** (V15) |
| no new persistent field | **PASS** (V15) |
| live unload/reload | **NOT EXERCISED** |

---

## 7. Performance

Full detail in `AWE5_PERFORMANCE_REPORT.md`. Headline (recheck run): score 140.04 ns, full decision
1230.16 ns, candidate batch 70.56 ns, amortised 6.50 ns per chunk per tick. World inspection is
bounded at ≤80 reads per evaluated chunk. Live TPS is **NOT EXERCISED**.

---

## 8. Experiment verdicts V1–V18

Every individual check is recorded in `analysis/AWE5_VALIDATION/experiments.csv`. The table below
lists each experiment and its checks with verdicts.

| Experiment | Checks (verdict) |
|---|---|
| **V1_no_input_stability** | zero_state_decision=PASS; zero_state_score=PASS; absent_local_unit_no_effect=PASS |
| **V2_reachability** | actuator_registered=PASS; registered_count=PASS; registry_invokes_registered_actuator=PASS; real_actuator_gate=PASS; actuate_all_seeds_cadence=PASS; actuate_all_reaches_vegetation_state_path=PASS; actuate_all_writes_no_block=PASS; actuate_all_bounded_world_inspection=PASS; cadence_blocks_immediate_repeat=PASS; cadence_allows_next_interval=PASS; missing_local_unit_refused_without_creation=PASS |
| **V3_ecological_differentiation** | healthy_establishes=PASS; barren_is_suppressed=PASS; recovering_colonises=PASS; outcomes_differ=PASS |
| **V4_substrate_differentiation** | thin_history_minimal_cover=PASS; established_history_herbaceous=PASS; deep_history_woody=PASS; ancient_history_mature=PASS; composition_ordered=PASS; score_monotone_in_deep_history=PASS; score_monotone_decreasing_in_stress=PASS; score_bounded=PASS |
| **V5_zero_effect** | high_stress=PASS; immature_substrate=PASS; barren_local_unit=PASS; non_plantable_surface=PASS; occupied_target=PASS; too_dark=PASS |
| **V6_mutation_safety** | single_write_site=PASS; write_guarded_by_air=PASS; no_forceload=PASS; unloaded_neighbour_refused=PASS; vanilla_survival_checked=PASS; live_world_write=**NOT EXERCISED** |
| **V7_idempotence** | decision_stable=PASS; candidate_stable=PASS; occupied_target_noop=PASS |
| **V8_determinism** | same_input_same_decision=PASS; same_input_same_variant=PASS; chunk_dependent_columns=PASS; no_world_rng=PASS |
| **V9_lifecycle** | absent_local_unit_returns_null=PASS; unloaded_chunk_rejected=PASS; live_unload_reload=**NOT EXERCISED** |
| **V10_awe2_regression** | deterministic=PASS; bounded_state=PASS |
| **V11_awe25_regression** | deterministic=PASS; bounded_state=PASS; zero_propagule_bitexact_path=PASS |
| **V12_awe3_regression** | signal_bounded=PASS; zero_environment_zero_signal=PASS; memory_depth_sources_bounded=PASS |
| **V13_awe4_regression** | antisymmetric=PASS; bounded_mixing=PASS; propagule_pressure_bounded=PASS; null_pressure_zero=PASS; local_snapshot_reads_seeded_unit=PASS; local_snapshot_does_not_create_unit=PASS; local_propagule_uses_owned_neighbour=PASS; unowned_chunk_supplies_no_propagules=PASS |
| **V14_performance** | score_cost=PASS; decision_cost=PASS; candidate_batch_cost=PASS; amortised_cost=PASS; bounded_candidates=PASS; world_inspection_bounded=PASS; live_tps=**NOT EXERCISED** |
| **V15_persistence** | existing_state_roundtrip=PASS; environment_roundtrip=PASS; no_new_persistent_fields=PASS |
| **V16_disturbance_recovery** | mature_establishes=PASS; disturbed_suppressed=PASS; recovered_recolonises=PASS; outcomes_traceable=PASS |
| **V17_player_protection** | player_block_surface=PASS; structure_obstruction=PASS; existing_vegetation_kept=PASS; road_surface_kept=PASS; live_structure_test=**NOT EXERCISED** |
| **V18_integration** | interpretation_drives_actuators=PASS; actuator_registered=PASS; actuator_uses_production_state=PASS; single_interpretation_source=PASS; world_operation_is_vanilla_block=PASS; decision_consumes_normalized_semantics=PASS; vanilla_survival_checked=PASS |

Summary: 90 checks, **86 PASS**, **4 NOT EXERCISED**, **0 FAIL**, **0 INCONCLUSIVE**,
**0 NOT IMPLEMENTED** within the experiment set. The four `NOT EXERCISED` checks all require a live
Minecraft runtime.

---

## 9. Scenario verdicts A–E

Individual rows are in `gameplay_scenarios.csv` and `world_mutations.csv`.

| Scenario | Steps | Headless decision verdict | Live verdict |
|---|---|---:|---|
| A — ecological development | 4 | 4× **PASS** | **NOT EXERCISED** |
| B — disturbance and recovery | 6 | 6× **PASS** | **NOT EXERCISED** |
| C — spatial influence | 2 | 2× **PASS** | **NOT EXERCISED** |
| D — substrate response | 3 | 3× **PASS** | **NOT EXERCISED** |
| E — player safety | 5 | 5× **PASS** | **NOT EXERCISED** |

No scenario claims that a block was placed. The live column is explicit in every row.

---

## 10. AWE-2/2.5/3/4 regressions

| Regression | Evidence | Verdict |
|---|---|---|
| AWE-2 environmental process determinism and bounds | V10; full suite | **PASS** |
| AWE-2.5 succession determinism, bounds, zero-pressure path | V11; full suite | **PASS** |
| AWE-3 endogenous source bounds and zero-environment behaviour | V12; full suite | **PASS** |
| AWE-4 antisymmetry, mixing, propagule pressure, missing-world safety | V13; full suite | **PASS** |
| Reference self-test | `verifyReference`: `passed=16 failed=0` | **PASS** |
| Phase-2 arithmetic | `verifyPhase2Arithmetic`: `passed=14 failed=0` | **PASS** |
| Production parity | `verifyProductionParity`: `fixtures=28 status=PASS` | **PASS** |
| Full test suite | `./gradlew test --rerun-tasks`: **1,110 tests, 0 failures, 0 errors, 0 skipped** | **PASS** |
| AWE-4 evidence harness | unchanged and still green (not re-executed as part of AWE-5) | **PASS** (preserved) |

The test count rose from 1,095 at AWE-4 closure to 1,110 because AWE-5 adds 15 pure-logic tests. No
existing test was modified or removed.

---

## 11. Persistence

| Criterion | Verdict |
|---|---|
| Existing `LocalEcologyState` NBT round-trip | **PASS** (V15) |
| Environmental state round-trip | **PASS** (V15) |
| No new persisted field or schema change | **PASS** (V15) |
| Block persistence of a placed plant | vanilla chunk persistence; **NOT EXERCISED** live |
| Dormant catch-up across reload | **NOT IMPLEMENTED** (AWE-6) |

AWE-5 deliberately adds no persisted ledger. Idempotence is structural: the target is air before the
write and non-air afterwards, so a restart cannot duplicate a placement.

---

## 12. Manifests and frozen campaigns

### 12.1 AWE-5 manifest

`analysis/AWE5_MANIFEST.sha256` covers all six reports, the evidence directory, source, tests,
harness, build changes and the status file. It is the integrity record for this stage.

### 12.2 Historical manifests (verified, never refreshed)

| Manifest | Result | Expected additive mismatches |
|---|---|---|
| `AWE4_MANIFEST.sha256` | **30/34 OK, 4 mismatched** | status file, `RegionEcologyManager.java` (read-only accessors), `ReferenceSelfTest.java` (adapter allowlist), `build.gradle` (new task) |
| `AWE3_MANIFEST.sha256` | **35/39 OK, 4 mismatched** | status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java`, `build.gradle` |
| `AWE25_MANIFEST.sha256` | **24/28 OK, 4 mismatched** | status file, `SuccessionProcess.java` (AWE-4 overload, pre-existing), `RegionEcologyManager.java`, `build.gradle` |
| `AWE2_MANIFEST.sha256` | **18/22 OK, 4 mismatched** | status file, `LocalEcologyState.java` (earlier AWE stages), `RegionEcologyManager.java`, `build.gradle` |

All mismatches are additive and were already documented at AWE-3/AWE-4 closure, except the AWE-5
changes to `RegionEcologyManager.java`, `ReferenceSelfTest.java` and `build.gradle`. No historical
evidence file was rewritten and no historical manifest was regenerated.

### 12.3 Frozen campaigns (verified, untouched)

| Campaign | Manifest result |
|---|---|
| `validation/UTD_ROAD_ECOLOGY_CLOSURE/` | **125/125 OK** |
| `validation/UTD_ROAD_ECOLOGY_RESIDUALS_20261118/` | **18/18 OK** |
| `validation/UTD_ECOLOGICAL_VISUAL_20261117/` | **98/99 OK** |

The visual campaign's single mismatch is its untracked mutable `tools/logs/latest.log`, which
predates AWE-2.5 and was not caused or "fixed" by this work. `git diff HEAD -- validation` is empty.

---

## 13. Git preservation

| Check | Result |
|---|---|
| Baseline HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Final HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Commit created | no |
| Push | no |
| Reset / clean / stash / revert / checkout | no |
| Pre-existing stashes | 2, untouched |
| Deleted unrelated files | no |
| Modified user worlds | no (Minecraft not launched) |
| Working tree | additive changes only, including the new AWE-5 files |

Some pre-existing working-tree modifications and deletions existed before this stage (398 entries at
this recheck versus 386 at baseline; the difference includes the new AWE-5 files plus pre-existing
entries). They were not touched.

---

## 14. Limitations and explicit non-claims

1. **No live Minecraft.** No server or client was launched; no user world was opened or modified.
   Every live-world and player-visible criterion is `NOT EXERCISED`.
2. **No real block write was executed.** The headless reference source set cannot initialise
   `net.minecraft.block.Blocks`; the harness deliberately leaves the block registry uninitialised.
   The write is verified structurally and the decision path is verified with a constructor-bypassed
   world adapter.
3. **No provenance protection.** Minecraft does not expose block-placement provenance. Safety is
   achieved by air-only writes and the open-neighbourhood guard, not by identifying player blocks.
4. **No biome rules.** Site suitability is read from the real world; there is no biome table and no
   biome-specific palette.
5. **No empirical calibration.** The thresholds and weights are calibrated to produce the intended
   regime separation in the evidence, not fitted to live gameplay data.
6. **No AWE-6/AWE-7.** Persistence and dormant evolution, and the integrated AWE-wide numerical
   validation gate, were not started.
7. **No TPS claim.** Performance evidence is a headless microbenchmark plus structural bounds.
8. **Scenario live column.** All scenario rows are headless decisions; none is a live world trial.
9. **Historical manifests are additive-only mismatches** and were verified, not refreshed.

---

## 15. Recheck record (2026-11-19)

A full re-audit of AWE-5 was performed after the original report. Two production defects were found
and fixed, and several evidence checks that were weaker than they claimed were strengthened.

| Recheck finding | Resolution | Evidence |
|---|---|---|
| The actuator built its `VegetationEstablishment.State` from raw `interpretation.substrate.getActivation()` / `getMemory()`, while the decision gates and weights are defined on normalised interpretation semantics. Raw field values are unbounded, so the two could disagree. | The actuator now consumes `semantics.activation` and `semantics.memory` only. | V18 `decision_consumes_normalized_semantics` (source check), V2 end-to-end decision path |
| The single write had no final vanilla survival check, so an unsupported plant could be written and then rejected by the next neighbour update. | Added `cover.getDefaultState().canPlaceAt(world, target)` immediately before the write, with a `skippedUnsupported` counter, snapshot entry and reset. | V6 / V18 `vanilla_survival_checked`, unit tests |
| V2 invoked the actuator directly rather than through the production registry call. | V2 now restores the real registry and drives `FieldActuatorRegistry.actuateAll`, checking seeding, evaluation, no-write, bounded inspection, cadence and absent-unit refusal. | V2 (11 checks) |
| V4 recorded a composition sample without proving the score is a continuous function. | Added monotonicity in deep history, monotonicity in stress and `[0,1]` bounds checks. | V4 (3 new checks) |
| V13 only checked pure transport functions, not the new read-only accessors. | Added seeded-snapshot read, no-creation, owned-neighbour propagule and unowned-chunk checks. | V13 (4 new checks) |
| V10 contained a `value_sample` check whose verdict was hard-coded `PASS`. | Removed; the sample is now detail text on `bounded_state`. | V10 (2 checks) |
| Scenario stage column was a placeholder and the mutation pass rule was vacuous. | Stage records the real `stageIndex`; the mutation rule is now `planned == (site is ELIGIBLE)`. | `gameplay_scenarios.csv`, `world_mutations.csv` |

After these changes the harness reports `experiments=90 failures=0` and `verdict=PASS`; the full
suite is still 1,110 tests with 0 failures, and the reference/arithmetic/parity gates are unchanged.

---

## 16. Final verdict

AWE-5 is **engineering-complete and headless-production-path complete**: the interpreted substrate
now causally reaches a registered actuator whose bounded, deterministic, air-only site policy can
produce a visible vanilla plant, with all mutation guards verified structurally and by unit/evidence
tests. The full suite is green (1,110 tests, 0 failures), all reference/arithmetic/parity gates pass
(16/16, 14/14, 28/28), the AWE-5 harness has 90 checks (86 PASS, 4 NOT EXERCISED) with 0 failures,
historical manifests show only expected additive mismatches, and the frozen campaigns are intact.

The live/player-visible claim is **NOT EXERCISED**, not passed. AWE-6 and AWE-7 were not started.
