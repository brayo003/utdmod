# PHASE 9.1 — TEST RESULTS

## 1. Provenance

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 (Africa/Nairobi) |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` (`main`) |
| Source-tree state | Dirty working tree; 10 pre-existing staged changes preserved |
| Candidate JAR | `build/libs/utdmod-1.3.1-phase9.1.jar` — SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| Minecraft / Fabric | MC 1.20.4; Fabric Loader 0.15.10; Fabric API `0.92.1+1.20.4` (compile) |
| Java | Java 17 |
| Raw log | `raw_logs/gradle_test_build_gates.log` |

## 2. Full headless test suite

| Metric | Phase 9 baseline | Phase 9.1 | Δ |
|---|---|---|---|
| Test classes | 104 | **104** | 0 |
| Tests | 723 | **725** | **+2** |
| Failures | 0 | **0** | 0 |
| Errors | 0 | **0** | 0 |

The +2 tests are the new **persistence regression tests** added for Phase 9.1: atomic save
(`RegionPersistentState.save(File)` temp+force+atomic-move) and future-schema preservation
(a higher `schema` marker is not downgraded on re-save). No existing test was removed or modified.

Counts derived from `build/test-results/test/*.xml` (104 files; summed `tests=725`,
`failures=0`, `errors=0`). The compile/test classes are unchanged relative to Phase 9, which is why
Gradle reported `:test UP-TO-DATE` during the gate run — the authoritative per-class XML results
were re-summed directly.

## 3. Phase 1–3 verification gates

All gates PASS. `BUILD SUCCESSFUL in 13s`.

| Gate | Result |
|---|---|
| `verifyReference` | `SELF-TEST SUMMARY: passed=16 failed=0` |
| `verifyPhase2Arithmetic` | `PHASE 2 ARITHMETIC SUMMARY: passed=14 failed=0` |
| `verifyProductionParity` | `CONTRACT OK entries=30 manifestSha256=d8c696455799383d290c6b1ed93f7869a33267be7dde5d0180b3d3071a491b74`; `PARITY SUMMARY: fixtures=28 status=PASS` |
| `verifyPhase3` | `PHASE 3 SUMMARY: failures=0` |

`verifyReference` checks (16): contract.accept, contract.reject_on_mismatch,
zero_state_initialization, production_parameter_defaults, five_tick_cadence_and_input_consumption,
quarter_second_timer_increment, pre_step_double_buffer_ordering, single_cell_hand_calculation,
unloaded_neighbor_is_not_zero_state, deterministic_output, no_minecraft_runtime_startup,
no_production_source_modification, observation_gate_mirrors_match_production,
single_cell_parity_with_offline_replay, mining_rate_multiplier_and_aspects,
modal_integration_and_observation.

`verifyPhase2Arithmetic` checks (14): mining_base_mapping, zero_input_stability,
single_impulse_hand_calculation, mining_rate_accumulation, five_tick_cadence, snapshot_isolation,
transport_symmetry, burst_ewma_decay, memory_timer_qualification_and_reset, modal_intensity_arithmetic,
forestry_centre_impulse, global_mean_arithmetic, structural_resistance_evolution,
sleep_relief_decreases_activation.

`verifyProductionParity` — 28 fixtures `status=PASS`; worst-case error across all fixtures is
`maxAbs=4.337e-19` / `maxRel=8.118e-16` (`phase1_smoke`, `metric.mean_activation`) — i.e. numerically
identical to reference at double precision. Production-source contract manifest unchanged:
`d8c696455799383d290c6b1ed93f7869a33267be7dde5d0180b3d3071a491b74`.

`verifyPhase3` unit/check counts (all `failures=0`):

| Subsystem | Units | Checks |
|---|---|---|
| REGION | 13 | 441 |
| PATH | 16 | 631 |
| PERSISTENCE | 12 | 98 |
| ACTUATOR | 4 | 71 |
| EVENT | 10 | 311 |
| EXPERIMENT-FRAMEWORK | 14 | 179 |

`classes[A=13,B=1,C=0,D=0] readiness={READY=14}`.

## 4. Resource validation

Static inspection performed:

- `src/main/resources/assets/utdmod/sounds.json` — parses; no top-level non-object keys remain.
- `assets/utdmod/models/item/tension_stabilizer.json` and
  `assets/utdmod/textures/item/tension_stabilizer.png` — present.
- `utdmod.mixins.json` — only `SpawnHelperMixin` registered; `injectors.defaultRequire=1`.

**Graphical** resource loading was not validated (no client launched) → G-05/G-06 remain
`FIXED / NOT TESTED (client)`.

## 5. Interpretation

- No gate regressed relative to Phase 9.
- The production arithmetic is unchanged (parity manifest identical, `maxRel ≤ 8.2e-16`).
- The only test-count change (+2) is additive and attributable to the new persistence regression
  tests; it is explained, not an unexplained drift.

## 6. Not run / not available

| Item | Status | Reason |
|---|---|---|
| Graphical client startup + resource-load log | NOT TESTED | client not launched in this environment |
| Two-client multiplayer test | BLOCKED | no second client environment |
| Human hand-input playtest | BLOCKED | no interactive input |
| Matched-vanilla stress MSPT comparison | NOT TESTED | only the Phase 9 idle-only comparison is retained |
