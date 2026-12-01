# Phase 3 Readiness Report

**Date:** 2026-11-14
**Phase:** 3 — mechanism verification and experiment-definition readiness
**Authority:** production Java in `src/main/java` (working tree, not HEAD)
**Scope:** region, path, persistence, actuator and event-pathway mechanisms required by F01–F14;
the canonical experiment framework; per-family 15-point specifications and readiness.
**Not in scope:** any F01–F14 scientific sweep, live Minecraft execution, world mutation,
production-source modification, or Phase 4 authorization.

**Headline:** every mechanism required by F01–F14 now has executed headless evidence or an explicit
CLASS D boundary. All 14 families have a complete 15-point specification and a CLASS label. All are
**READY** within the scopes stated below. No scientific sweep was run. Live block/entity mutation,
Fabric entry hooks and real save-file I/O remain **NOT VERIFIED**.

---

## A. Executive result

| Area | Result |
|---|---|
| Phase 1 regression | 16 / 16 PASS |
| Phase 2 arithmetic | 14 / 14 PASS |
| Phase 2 production parity | 28 / 28 fixtures PASS; 39,602 compared values |
| Region lifecycle (3A) | 13 fixtures / 21 refreshes / 441 comparisons / 0 failures |
| Path decisions (3B) | 16 fixtures / 631 comparisons / 0 failures |
| Persistence (3C) | 12 cases / 97 checks / 0 failures |
| Actuator decisions (3D) | 4 fixtures / 71 comparisons / 0 failures; 9 catalogue entries |
| Event pathways (3E) | 10 pathways / 311 checks / 0 failures |
| Experiment framework (3F–3H) | 14 specifications / 179 checks / 0 failures |
| CLASS separation | 13 CLASS A, 1 CLASS B, 0 CLASS C, 0 CLASS D |
| F01–F14 readiness | 14 READY, 0 BLOCKED, 0 NOT IMPLEMENTED |
| Phase 3 determinism | 58 report files byte-identical on repeat |
| JUnit | 88 suites / 615 tests / 0 failures |
| F01–F14 sweeps | **NOT RUN** |

The readiness claim is definition-level: each family has verified mechanisms, a reproducible
configuration, a manifest with all required hashes, and explicit acceptance/failure/inconclusive
criteria. It is not a finding about the world.

---

## B. Baseline and preservation

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Fidelity baseline | working tree, not HEAD |
| Dirty/untracked entries before Phase 3 | 251 |
| Dirty/untracked entries after Phase 3 | 251 |
| New top-level status entries | none (Phase 3 files live under the pre-existing untracked `simulation_lab/reference/` directory) |
| Root `build.gradle` before Phase 3 | `2f18211b11361d17066b035f4483dff2e1bb7ff1911e9fd625d6139065bff50b` |
| Root `build.gradle` after Phase 3 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (unchanged) |
| Contract entries | 30 |
| Production sources modified by Phase 3 | **none** |
| Untracked `src/main/java/com/utdmod/core/ActionBarQueue.java` | preserved |
| User deletions | preserved |
| Destructive git commands | none |

Only root `build.gradle` changed among tracked files, and only by adding reference-side `JavaExec`
tasks. All other Phase 3 work is under `simulation_lab/reference/`. The eight pre-existing dirty
consumed sources remain authoritative at their working-tree hashes; the contract check still
reports `CONTRACT OK entries=30`.

---

## C. Phase 3A — regions

**Production authority:** `com.utdmod.core.RegionManager`, `com.utdmod.core.Region`, and
`com.utdmod.core.RegionDiagnosticsManager` (the last is not required by F01–F14).

**Execution:** `RegionProductionOracle` constructs a constructor-bypassed `ServerWorld` and invokes
the real `RegionManager.refresh`. `ReferenceRegionModel` independently reimplements aggregation,
inheritance and classification from production substrate/tension inputs. `RegionParityHarness`
matches regions by **canonical chunk-set key**, not by ID, because production allocates IDs per
refresh.

### C.1 Verified mechanisms

| Mechanism | Evidence |
|---|---|
| Candidate selection and loaded eligibility | 13 fixtures; unloaded boundary fixture |
| 4-connectivity (cardinal only) | diagonal-only fixture does not merge |
| Formation threshold | inclusive at `T > CHUNK_REGION_FORMATION_THRESHOLD` (`0.02`) |
| Creation and per-refresh IDs | IDs regenerated each refresh; no persistent ID assumption |
| Centroid and size | production aggregation and independent model agree |
| Mean and max tension | production aggregation and independent model agree |
| Age and maturity | growth / disappearance fixtures |
| State classification | DORMANT / GROWING / STRAINED / FRACTURED / ANCIENT; `fractured_state` → FRACTURED |
| Inheritance | best chunk overlap via `previousRegionByChunk`, not ID |
| Split and merge | split / merge fixtures |
| Disappearance and reformation | age/ID resets observed |
| Feedback into substrate | region lifecycle consumes substrate/tension inputs; no write-back claimed |

### C.2 Fixtures

`single_cell`, `two_cell_connected`, `disconnected`, `diagonal_only`, `threshold_boundary`,
`growth`, `split`, `merge`, `disappearance`, `reformation`, `state_inheritance`,
`fractured_state`, `unloaded_boundary`.

### C.3 Explicitly not verified

- `RegionDiagnosticsManager` logging/aggregation bodies.
- Player-facing region feedback, particles and client presentation.
- Persistent region IDs (production does not provide them).

These are outside the F01–F14 dependency graph or CLASS D.

---

## D. Phase 3B — paths

**Production authority:** production corridor/path decision code and `GrassWearActuator`.
**Execution:** `PathProductionOracle` executes the production decision layer; `ReferencePathModel`
independently reimplements the decision arithmetic; `PathMutationEmulator` models block transitions
without touching Minecraft.

### D.1 Verified mechanisms

| Mechanism | Evidence |
|---|---|
| Corridor strength | 16 fixtures / 631 comparisons |
| Neighbour selection | symmetric / asymmetric fixtures |
| Transport differences | asymmetric-gradient fixture |
| Eligibility threshold | `CORRIDOR_STRENGTH_THRESHOLD = 1e-6`; below/at/above |
| Tendency threshold | `ROAD_FORMATION_THRESHOLD = 0.45`; high tendency without gradient |
| `CREATE_ROAD` intent | explicit fixture |
| Activation gate | `activation >= 0.005`; at/below fixtures |
| Persistence gate | `persistenceTicks >= 3`; 2 vs 3 fixtures |
| Existing path detection | existing-path fixture |
| Direction | cardinal selection from strongest corridor |
| Cooldowns | suppression of repeated mutation requests |
| Loaded/unloaded boundary | loaded-boundary fixture |

### D.2 Fixtures

`no_gradient`, `symmetric_gradient`, `asymmetric_gradient`, `below_threshold`, `at_threshold`,
`above_threshold`, `high_tendency_no_gradient`, `explicit_create_road`, `existing_path`,
`rejected_mutation`, `accepted_mutation`, `loaded_boundary`, `persistence_two`,
`persistence_three`, `activation_at_gate`, `activation_below_gate`.

### D.3 Decision versus mutation

The numerical decision is EXACT. The mutation surface is only modelled:

- `GRASS_BLOCK → DIRT_PATH`;
- `DIRT → COARSE_DIRT`;
- `steps = max(1, ceil(tendency × 8))`, minimum 4 for trade/road;
- mutation request is suppressed unless the activation/persistence gates hold.

Actual `setBlockState` acceptance, path wear and world placement are **NOT VERIFIED / CLASS D**.
They require a live Minecraft world and cannot be inferred from the decision layer.

---

## E. Phase 3C — persistence

**Execution:** `PersistenceVerifier` uses the exact production NBT write/read code with a synthetic
`PersistentStateManager`. `UTDConfig.modalEnabled` is enabled temporarily for modal cases and
restored afterwards.

### E.1 Persisted, reconstructed and transient values

| Category | Values | Evidence |
|---|---|---|
| Persisted substrate | activation, memory, transport, depth, baseline, external input, readiness, radius, capacity, peak activation, convergence, structural resistance, timers, burst EWMA, activation/flow exposure | full round-trip |
| Persisted chunk state | `state` ordinal | invalid ordinal → `STABLE` |
| Persisted mining/contamination/storm | `miningRate`, contamination memory, storm fields | round-trip where present |
| Persisted modal (conditional) | `modal` tag and per-aspect intensity/exposure | written only when `UTDConfig.modalEnabled` |
| Transient | `instantaneousImpulses` | confirmed not persisted |
| Reconstructed | derived observables and region/path state | not serialized as authoritative state |
| Migration | legacy `localTensions`, v1→v2 modal, contract-id alias | accepted |
| Defaults | missing `sResistance` → `0.5`; missing activation → no substrate | verified |
| Sanitization | non-finite values | finite defaults |

### E.2 Results

12 cases / 97 checks / 0 failures. The codec is EXACT; the real world save-file layer is
PARTIAL / NOT VERIFIED because the verifier uses a synthetic state manager directory.

### E.3 Timers across reload

Memory/stability timers, burst EWMA and exposure filters survive an exact write/read. Live
server-restart integration (Fabric world save/load lifecycle) is not exercised.

---

## F. Phase 3D — actuators

**Execution:** `ActuatorProductionOracle` reflectively invokes the real package-private actuator
decision helpers; `ActuatorDecisionModel` independently reimplements the arithmetic;
`ActuatorCatalog` separates decision, mutation request and accepted world mutation.

### F.1 Catalogue

| Actuator | Decision class | Mutation class | Key facts |
|---|---|---|---|
| Grass wear | CLASS A (decision) | CLASS D | corridor gate; `GRASS_BLOCK→DIRT_PATH`, `DIRT→COARSE_DIRT` |
| Resource regeneration — ore | EXACT (decision) | CLASS D | strict `> 0.05`; Y `-1..-32`; vein `1..4` |
| Resource regeneration — crops | CLASS B (model vs expectation) | CLASS D | `RECOVER || successionPotential > 0.42` |
| Resource regeneration — surface | CLASS B | CLASS D | same gate |
| Crystallisation feedback | PARTIAL (notification) | CLASS D | feedback of ore regeneration, not a substrate actuator |
| Mob behaviour | CLASS B | CLASS D | threshold catalogue |
| Village | CLASS B | CLASS D | threshold catalogue |
| Weather | NOT IMPLEMENTED in active path | CLASS D | registered but skipped by `FieldActuatorRegistry` |
| Particle visual | CLASS B | CLASS D | client rendering |
| Settlement structure | CLASS B | CLASS D | frontier cooldown catalogue |

### F.2 Verified arithmetic

- Ore eligibility is strictly greater than `0.05`; exactly `0.05` is ineligible.
- The removed `CONTINUE_MINING` bypass does not restore eligibility.
- Ore target Y maps linearly to `-1..-32`; vein size `1..4`.
- Cooldown is 600 ticks inclusive; cleanup removes entries strictly older than 1200 ticks.
- Crop/surface gate is strict `> 0.42`; `RECOVER` intent bypasses the arithmetic gate.

### F.3 Boundary

No actuator world mutation was executed. Grass wear, ore placement, crop growth, surface recovery,
settlement placement, village/mob changes and particles are CLASS D. The crop gate is a CLASS B
model-versus-hand-derived check because the production gate is inline in `actuate` and touches the
block registry.

---

## G. Phase 3E — event pathways

**Execution:** `EventPathwayVerifier` executes production aspect vectors, modal application,
forestry/combat/mining impulse methods, reflected constants, source anchors and the external
substrate event API. Live Fabric registrations are catalogued but not executed.

### G.1 Pathways

| Pathway | Magnitude | Aspects | Entry | Overall |
|---|---|---|---|---|
| Movement | walk `0.0015`, sprint `0.0022`, swim `0.0020`, elytra `0.0035`, Nether ×1.25 (source-anchored) | none (all-zero by design) | PARTIAL | PARTIAL |
| Sleep | `−0.020` per sleeping tick | BIOLOGICAL `0.02` | PARTIAL | PARTIAL |
| Portal | `0.050` | COMBATIVE `0.03`, ARCANE `0.02` | PARTIAL | PARTIAL |
| Enchant | `0.010` | ARCANE `0.08` | PARTIAL | PARTIAL |
| Ritual | `0.030` | ARCANE `0.08` | PARTIAL | PARTIAL |
| Bulk build | `0.010` at 30 placements / 5000 ms | EXTRACTIVE `0.04` | PARTIAL | PARTIAL |
| Deep mining | `0.0015`; Y<20; every 200 ticks | EXTRACTIVE `0.06` | PARTIAL | PARTIAL |
| Forestry | `0.025` mature / `0.015` sapling; `0.42×` cardinal | EXTRACTIVE `0.05`, BIOLOGICAL `0.03` | PARTIAL | PARTIAL |
| Combat | `0.015` default / `0.06` villager / `0.08` golem / `0.20` boss | COMBATIVE `0.10` / `0.20` | PARTIAL | PARTIAL |
| External API | caller magnitude capped at `2.0` | caller aspects capped at `1.0` | EXACT_EXECUTED | `EXECUTED_HEADLESS` |

### G.2 Results

10 pathways / 311 checks / 0 failures. The external `SubstrateEventValidator`/`SubstrateEventSink`
boundary is fully executed headlessly, including reject reasons, modal writes, impulse writes,
modal-disabled behaviour and null-world skip.

### G.3 Boundary

Live entry hooks (Fabric callback registration, player state, block registry, sleeping entities,
death events, tick loop) are PARTIAL / CLASS D. Magnitudes and aspect vectors are verified
separately so an entry hook gap never inflates the overall claim.

---

## H. Phase 3F — experiment framework and reproducibility

### H.1 Components

| Component | Responsibility |
|---|---|
| `ExperimentClass` | CLASS A/B/C/D with explicit labels and descriptions |
| `ExperimentSpec` | canonical 15-point schema, machine keys and validation |
| `ExperimentSpecRegistry` | F01–F14 discovery, sorted by id, coverage checks |
| `ParameterOverrideSession` | CLASS_B-only copy-and-swap of `ParameterSet.runtimeInstance`, restore on close |
| `ExperimentRunManifest` | contract/spec/config/initial/schedule/parameter hashes, version, seed, replication, output hash, verification status |
| `ExperimentFramework` | mechanism readiness, CLASS separation, config parsing, unique F01–F14, manifests, tables |

### H.2 Manifest contract

Every family writes `reports/phase3/experiments/<Fnn>/run_manifest.properties` with:

- `framework.version = phase3-framework-v1`;
- `contract.hash`, `spec.hash`, `config.hash`, `initial.hash`, `schedule.hash`, `parameter.hash`;
- `seed`, `replication`, `experiment.class`, declared/effective readiness;
- `output.hash = not_run`, `verification.status = SPEC_VALIDATED_NO_SWEEP`,
  `sweep.status = NOT_RUN`;
- required mechanisms and parameter overrides.

The framework parses every `reference_config` file through `ReferenceConfig`, checks
family/class/grid consistency, and checks that fixture directories are non-empty. It does not
execute a family. For fixture-driven families (F09/F10), `initial.hash` and `schedule.hash` are
recorded as `not_applicable`; the complete fixture directory is pinned by `config.hash`.

### H.3 Reproducible configs

Each reference-config family has `experiments/<family>/run.properties` with a fixed grid, initial
state, schedule, cadence and output directory. F09 and F10 use the verified region and path fixture
directories. F14 uses a guarded CLASS_B override (`v2ActivationDecay=0.018`).

---

## I. Phase 3G — CLASS separation

| Class | Count | Families | Rule |
|---|---|---|---|
| CLASS A | 13 | F01–F13 | production defaults and production code; no overrides |
| CLASS B | 1 | F14 | controlled production-parameter variation through `ParameterOverrideSession` |
| CLASS C | 0 | — | exploratory only; never merged with A/B |
| CLASS D | 0 | — | runtime-dependent; not used by any definition |

Enforcement:

- every specification has exactly one class;
- CLASS A declares no `parameter.overrides`;
- CLASS B declares at least one override and must open a guarded session;
- CLASS C may override only through the same guarded session;
- CLASS D must declare a runtime dependency;
- no readiness table or claim combines classes without an explicit qualifier.

F14 results are CLASS B by construction and must never be presented as production-default CLASS A
evidence.

---

## J. Phase 3H — F01–F14 specifications and readiness

Every family has 15 populated points: identity/class; question; hypothesis; null/baseline;
independent variables; controls; initial conditions; schedule; duration/cadence; grid/loaded set;
parameters; replication/seed; observables; analysis and acceptance/failure/inconclusive criteria;
required mechanisms and limitations. Machine-readable keys duplicate only what the framework must
validate.

| Family | Name | Class | Readiness | Scope / required mechanisms |
|---|---|---|---|---|
| F01 | S formation, damage and recovery | A | READY | `field_integration`, `substrate_modes` |
| F02 | Activation dynamics | A | READY | + `activation_dynamics` |
| F03 | Memory dynamics | A | READY | + `memory_dynamics` |
| F04 | Field Depth dynamics | A | READY | + `field_depth_dynamics` |
| F05 | B and regional coupling | A | READY | + `regional_baseline` |
| F06 | Spatial transport | A | READY | + `spatial_transport` |
| F07 | Aspect/modal dynamics | A | READY | + `modal_dynamics`, `event_aspects` |
| F08 | Local and global tension | A | READY | + `global_tension` |
| F09 | Region lifecycle | A | READY | `region_lifecycle`, `persistence`; world diagnostics excluded |
| F10 | Path formation | A | READY | `path_eligibility`, `persistence`; block mutation CLASS D excluded |
| F11 | Equilibria and stability | A | READY | `field_integration`, `substrate_modes` |
| F12 | Bistability and hysteresis | A | READY | `field_integration`, `substrate_modes` |
| F13 | Relaxation and recovery | A | READY | `field_integration`, `substrate_modes` |
| F14 | Parameter sensitivity | B | READY | + `parameter_override_session`; CLASS A claims excluded |

Readiness rules applied:

- READY means every required mechanism is READY and an interpretable definition exists;
- any required BLOCKED mechanism would force BLOCKED;
- any required NOT IMPLEMENTED mechanism would force NOT IMPLEMENTED;
- runner availability and config validity are checked;
- no family is READY merely because it can execute.

**No family has been executed.** The definitions are inputs to Phase 4, not results.

---

## K. Phase 3I — verification and tests

### K.1 Commands and actual results

```text
./gradlew verifyReference            SELF-TEST SUMMARY: passed=16 failed=0
./gradlew verifyPhase2Arithmetic     PHASE 2 ARITHMETIC SUMMARY: passed=14 failed=0
./gradlew verifyProductionParity     PARITY SUMMARY: fixtures=28 status=PASS
./gradlew verifyPhase3               PHASE 3 SUMMARY: failures=0
```

`verifyPhase3` detail:

```text
REGION                 units=13 checks=441 failures=0
PATH                   units=16 checks=631 failures=0
PERSISTENCE            units=12 checks=97 failures=0
ACTUATOR               units=4 checks=71 failures=0
EVENT                  units=10 checks=311 failures=0
EXPERIMENT-FRAMEWORK   units=14 checks=179 failures=0
  classes[A=13,B=1,C=0,D=0] readiness={READY=14}
```

Phase 2 parity maxima: absolute `5.551e-17`, relative `8.153e-15`, 39,602 compared values.

### K.2 JUnit

`./gradlew test` → **88 suites, 615 tests, 0 failures, 0 errors, 0 skipped**.

### K.3 Determinism

- Phase 3: 58 report files byte-identical across two consecutive `verifyPhase3` runs.
- Phase 2: 29 CSV artifacts byte-identical across two consecutive `verifyProductionParity` runs.
- Phase 1 smoke trajectory: `9212530b50a23712a6d2ce86e68f533a2132bd0f05ac00ee8a458806d4905058`.

### K.4 Tolerances

No tolerance was widened in Phase 3. Region and path parity use `1e-12`; exact codec/decision
comparisons use equality. Arithmetic differences are reported, not hidden.

### K.5 Configuration validation

All 14 specs load; all reference configs parse; all fixture directories exist and are non-empty;
every family/class/grid declaration matches its config; every manifest is written and hashed.

---

## L. Fidelity classifications and limitations

### L.1 Classification summary

| Class | Examples | Position |
|---|---|---|
| EXACT | field derivatives/update/clamps/timers; region aggregation/classification/inheritance; path numerical decisions; persistence codec; ore decision arithmetic; event magnitudes/aspects; experiment framework | Executed against production or proven production-equivalent |
| PARTIAL | live event entry hooks; region/path columns in `trajectory.csv`; real save-file I/O; reference global mean; chunk-state transition body; crop/surface gate (CLASS B) | Arithmetic/part executed; not live-world parity |
| MISSING | region diagnostics; contamination memory; TTL pruning; weather actuator path; research gating | Not required by F01–F14 or deliberately outside the dependency graph |
| NOT VERIFIED / CLASS D | block/entity mutation; path wear/placement; grass wear; ore/crop/surface writes; settlement/village/mob changes; particles; client feedback; real save files | Requires a live Minecraft/Fabric runtime |

### L.2 Mechanisms deliberately not implemented

| Mechanism | Why not implemented |
|---|---|
| Region diagnostics (`RegionDiagnosticsManager`) | No F01–F14 question requires the 8×8 diagnostic aggregates; region lifecycle is covered by F09 |
| Contamination memory / TTL pruning | Not referenced by any F01–F14 observable |
| Weather actuator path | Registered but inactive in `FieldActuatorRegistry`; no family uses it |
| Research gating | Inputs are authorized by definition; live gating is an entry-hook concern |
| Crystallisation as a separate actuator | It is feedback of ore regeneration; the decision path is covered by `resource_regeneration_ore` |
| Client/UI presentation | No headless observable in F01–F14 |

### L.3 Remaining blockers

1. **World mutation** — F10 wear/block placement and all actuator mutations require a Minecraft
   runtime. Numerical eligibility is READY; mutation is CLASS D.
2. **Live event entry hooks** — movement/sleep/portal/enchant/ritual/bulk/deep-mining detection is
   PARTIAL. Their magnitudes/aspects are verified, so F07 and impulse-driven families remain READY.
3. **Real save-file I/O** — the NBT codec is EXACT, but the actual world save/load lifecycle is not.
4. **Region diagnostics/world feedback** — not required by F09 but excluded from its claim.
5. **Authorization** — no F01–F14 sweep has been authorized or run.

---

## M. Preservation and contract status

- Working tree preserved; no `git reset`, `clean`, `checkout`, `restore`, `stash`, destructive
  rebase or broad staging was used.
- Porcelain entry count unchanged at 251; Phase 3 files are under the already-untracked
  `simulation_lab/reference/` directory.
- `src/main/java/com/utdmod/core/ActionBarQueue.java` remains untracked and preserved.
- All user deletions remain deleted; no file was restored.
- Contract manifest unchanged at `2f1ce0ed…`; 30/30 consumed sources match.
- Only tracked change is root `build.gradle`, adding reference-side tasks.
- No production equation, default or source was modified.
- Historical simulators, fixtures, reports and reference outputs were not removed or overwritten.

---

## N. Phase 4 dependencies, exact sequence and authorization

**Authorization status: NOT GRANTED.** This report does not start Phase 4 and does not authorize any
sweep. Phase 4 begins only after an explicit user instruction naming the families, classes and
scope.

### N.1 Preconditions

1. `./gradlew verifyPhase3` green with `failures=0`.
2. `./gradlew verifyReference`, `verifyPhase2Arithmetic`, `verifyProductionParity` green.
3. Contract still `2f1ce0ed…`; any production change requires a separate authorized contract
   refresh and a re-run of all Phase 1–3 verification.
4. Root `build.gradle` hash and manifest hashes recorded in the Phase 4 baseline.
5. No CLASS C/D claim may be merged with CLASS A/B evidence.
6. No F01–F14 output may be called a scientific result until its analysis and acceptance criteria
   have been evaluated and reported.

### N.2 Exact sequence

1. **Freeze and record** the Phase 4 baseline: branch, HEAD, porcelain count, `build.gradle`,
   contract manifest and parameter hash.
2. **CLASS A substrate families, dependency order:** F01 → F02 → F03 → F04 → F05 → F06 → F07 →
   F08. Each family runs its reproducible config, writes a trajectory, hashes the output, applies
   its pre-registered analysis and records acceptance/failure/inconclusive.
3. **F09 region lifecycle** (CLASS A): run the verified region fixtures and, if the family requires
   live diagnostics, stop and request CLASS D authorization rather than inferring them.
4. **F10 path eligibility** (CLASS A): run numerical eligibility/decision fixtures only. Do not
   present the mutation emulator as Minecraft behaviour; block wear/placement requires CLASS D.
5. **F11 → F12 → F13** (CLASS A): equilibria, hysteresis and relaxation, reusing the F01–F08
   mechanisms.
6. **F14 parameter sensitivity** (CLASS B) last, after CLASS A baselines are frozen. Every arm must
   record its own `parameter.hash`; no CLASS B result may be compared as if it were CLASS A.
7. **Runtime-dependent validation** only under a separate authorization and a real Minecraft
   runtime: F10 mutation, actuator mutations, live event entry, real save-file I/O and region
   diagnostics. Label these CLASS D and keep them separate.
8. **Report and review** each family with its manifest, output hash, analysis, acceptance outcome
   and limitations. Update `VERIFICATION_REPORT.md` and the fidelity matrix without widening any
   tolerance.

### N.3 Stop conditions

Stop and report rather than continuing if:

- the contract changes or a consumed source hash drifts;
- a config or parameter hash is not reproducible;
- a fixture requires unverified world mutation to answer the question;
- CLASS separation would be violated;
- a result depends on an entry hook or save-file behaviour that has not been executed;
- any acceptance criterion is met only by widening a tolerance.

### N.4 Phase 4 deliverables

Per family: specification, config, manifest, trajectory, analysis, acceptance outcome, limitations
and evidence paths. Cross-family: updated readiness and fidelity matrices, a Phase 4 report, and a
preservation record. No production source modification is authorized by this report.

---

## Appendix — Phase 3 artifacts

| Artifact | Path |
|---|---|
| Region evidence | `reports/phase3/regions/` (13 CSVs + summary) |
| Path evidence | `reports/phase3/paths/` (16 CSVs + summary) |
| Persistence evidence | `reports/phase3/persistence/persistence_results.csv` |
| Actuator evidence | `reports/phase3/actuators/` (summary, threshold, geometry, cooldown, gate) |
| Event evidence | `reports/phase3/events/event_results.csv`, `event_catalog.csv` |
| Experiment manifests | `reports/phase3/experiments/F01..F14/run_manifest.properties` |
| Readiness tables | `reports/phase3/experiments/readiness.csv`, `framework_summary.csv`, `mechanism_readiness.csv` |
| Fixtures | `fixtures/phase3/{regions,paths,persistence,actuators}/` |
| Specifications | `experiments/F01..F14/experiment.properties` + `run.properties` |
| Combined verifier | `./gradlew verifyPhase3` |
