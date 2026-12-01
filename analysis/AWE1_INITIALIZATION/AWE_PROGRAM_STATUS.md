# AWE Program Status and Stage Plan

**Commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19
**Sources of requirements:** `demo/slim/uul` (base AWE prompt), `demo/slim/skim` (ecological
succession directive).

This file records the **actual** completion state, not the intended one. It is the answer to
`demo/slim/skim` §2.1 ("identify which stages have already been completed") and §14 ("do not repeat
completed work").

---

## 1. Actual completion state

| Stage | Required outcome | Actual state | Evidence |
|---|---|---|---|
| AWE-0 | Baseline architecture, mathematics, test results | **COMPLETE (engineering) — live NOT EXERCISED** | `AWE_0_INDEX.md`, `AWE_BASELINE_ARCHITECTURE.md`, `AWE_EXISTING_FIELD_MATHEMATICS.md`, `AWE_BASELINE_TEST_RESULTS.md`, `AWE_ZERO_INPUT/` |
| AWE-1 | Deterministic environmental initialization | **COMPLETE (engineering) — live NOT EXERCISED** | `AWE1_INITIALIZATION_REPORT.md`, `AWE1_INITIALIZATION/`, `src/main/java/com/utdmod/environment/` |
| AWE-2 | Foundational environmental processes + resource turnover | **COMPLETE (engineering) — live NOT EXERCISED** | `AWE2_ENVIRONMENTAL_PROCESS_MODEL.md`, `AWE2_RESOURCE_ACCOUNTING.md`, `AWE2_VALIDATION_REPORT.md`, `AWE2_PERFORMANCE_REPORT.md`, `AWE2_VALIDATION/`, `src/main/java/com/utdmod/environment/EnvironmentalProcess.java` |
| AWE-2.5 | Primary + secondary succession | **COMPLETE (engineering) — live NOT EXERCISED** | `AWE25_SUCCESSION_MODEL.md`, `AWE25_PRIMARY_SUCCESSION.md`, `AWE25_SECONDARY_SUCCESSION.md`, `AWE25_VALIDATION_REPORT.md`, `AWE25_PERFORMANCE_REPORT.md`, `AWE25_DISTURBANCE_MODEL.md`, `AWE25_VALIDATION/`, `SuccessionProcess.java` |
| AWE-3 | Endogenous substrate coupling | **COMPLETE (engineering) — live NOT EXERCISED** | `AWE3_COUPLING_MODEL.md`, `AWE3_SOURCE_ATTRIBUTION.md`, `AWE3_NUMERICAL_STABILITY.md`, `AWE3_VALIDATION_REPORT.md`, `AWE3_PERFORMANCE_REPORT.md`, `AWE3_VALIDATION/`, `EndogenousCoupling.java` |
| AWE-4 | Spatial transport and ecological connectivity | **COMPLETE (engineering) — live NOT EXERCISED** | `AWE4_SPATIAL_MODEL.md`, `AWE4_TRANSPORT_EQUATIONS.md`, `AWE4_NEIGHBOURHOOD_AND_BOUNDARIES.md`, `AWE4_INTEGRATION_MODEL.md`, `AWE4_VALIDATION_REPORT.md`, `AWE4_PERFORMANCE_REPORT.md`, `AWE4_VALIDATION/`, `SpatialEcologyTransport.java` |
| AWE-5 | Interpretation/actuator integration | **COMPLETE (engineering + headless production path) — live NOT EXERCISED** | `AWE5_ACTUATOR_ARCHITECTURE.md`, `AWE5_STATE_TO_WORLD_MAPPING.md`, `AWE5_WORLD_MUTATION_POLICY.md`, `AWE5_GAMEPLAY_EFFECTS.md`, `AWE5_VALIDATION_REPORT.md`, `AWE5_PERFORMANCE_REPORT.md`, `AWE5_VALIDATION/`, `EcologicalVegetationActuator.java`, `VegetationEstablishment.java` |
| AWE-6 | Persistence + dormant evolution | **COMPLETE (engineering + headless production path) — live NOT EXERCISED** | `AWE6_ARCHITECTURE.md`, `AWE6_IMPLEMENTATION_REPORT.md`, `AWE6_VALIDATION_REPORT.md`, `AWE6_PERFORMANCE_REPORT.md`, `AWE6_PERSISTENCE_REPORT.md`, `AWE6_VALIDATION/`, `DormantEvolution.java` |
| AWE-7 | Integrated numerical validation (incl. S1–S10) | **COMPLETE (engineering + headless production path) — live NOT EXERCISED**; one no-player experiment drives initialization, AWE-2/2.5, AWE-3, AWE-4, interpretation, actuator evaluation, persistence and dormant evolution | `AWE7_ARCHITECTURE.md`, `AWE7_IMPLEMENTATION_REPORT.md`, `AWE7_VALIDATION_REPORT.md`, `AWE7_PERFORMANCE_REPORT.md`, `AWE7_PERSISTENCE_REPORT.md`, `AWE7_VALIDATION/`, `Awe7Evidence.java` |
| AWE-8 | Performance / pre-gameplay gate | **NOT IMPLEMENTED** | AWE-2 and AWE-2.5 headless measurements exist; no pre-gameplay gate |

At the AWE-0 baseline commit there was no AWE package, symbol, config key, feature flag, or test. AWE-1
added `com.utdmod.environment` and composed its state into the existing local ecological unit. AWE-2
added bounded process dynamics on top of that same state and wired one production call site into the
existing region lifecycle. AWE-2.5 added `SuccessionProcess` after the AWE-2 step, one durable
`soilMaturity` scalar in `SuccessionState`, and the combined `stepLocalEcology` call site. AWE-3 added
a bounded, separately attributed endogenous source inside `FieldDerivative.computeUnified`, fed once
per chunk per integration step from the existing local ecological unit. AWE-4 added a conservative
cardinal litter exchange and a bounded neighbour propagule pressure on top of the same local unit,
using a pre-step snapshot and a single commit after the local steps. AWE-5 added one registered
production actuator (`ecological_vegetation`) that turns interpreted substrate plus existing local
ecological state into a single visible vanilla plant placed into verified air above plantable natural
soil, with a pure deterministic policy and a single guarded write. AWE-6 made that state temporally
durable: local ecology timestamps now use Minecraft world time, unloaded units keep a bounded dormant
catch-up operator over the same AWE-2/AWE-2.5 processes, and initialized units are retained past the
transient cache grace window. Live block placement, real unload/reload, world-save continuation and
player-visible observation remain `NOT EXERCISED`; AWE-7 is now integrated at the headless
production-path level, and AWE-8 remains absent.

---

## 1a. AWE-2 completion record

AWE-2 is **engineering-complete** as of 2026-11-18. It is **not** live-validated; no Minecraft server
was launched.

| Criterion | Verdict |
|---|---|
| Environmental processes implemented in production source | **PASS** |
| Initialized AWE-1 state actually consumed | **PASS** |
| Growth and mortality mathematically defined | **PASS** |
| Organic matter production and decomposition implemented | **PASS** |
| Nutrient consumption and recycling implemented | **PASS** |
| Resource accounting internally consistent | **PASS** (process-level; mass-level not claimed) |
| Environmental suitability influences process behaviour | **PASS** |
| Bounded equilibrium supported | **PASS** |
| Determinism demonstrated | **PASS** |
| Chunk order does not introduce differences | **PASS** |
| Environmental persistence verified | **PASS** (NBT; live reload NOT EXERCISED) |
| Lifecycle invokes the process at intended cadence | **PASS (logic) — live invocation NOT EXERCISED** |
| E1–E15 evidence-backed verdicts | **PASS** |
| Existing regressions controlled | **PASS** (1048 tests, 0 failures; reference 16/16) |
| Performance bounded for tested workloads | **PASS** (289–356 ns/update, 1k–100k chunks) |

New production files: `EnvironmentalProcess.java`, `EnvironmentalScheduler.java`. Modified:
`LocalEcologyState.java` (adds `environmentLastStepTick`, NBT key `envtick`) and
`RegionEcologyManager.java` (single `stepLocalEnvironment` call site). No `FieldDerivative`, substrate
equation, succession model, or actuator was changed. The pinned reference contract SHA is unchanged
(`e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5`).

Explicit non-claims for AWE-2 at its completion: no succession, no primary establishment, no
competition/replacement, no substrate `G_endo`, no spatial transport, no block placement, no dormant
catch-up. AWE-2.5 followed as a separate stage and is recorded in §1b.

---

## 1b. AWE-2.5 completion record

AWE-2.5 is **engineering-complete** as of 2026-11-18. It is **not** live-validated; no Minecraft
server was launched.

| Criterion | Verdict |
|---|---|
| Primary establishment in production source | **PASS** |
| Secondary succession in production source | **PASS** |
| Retained ecological history distinguishes the pathways | **PASS** |
| Competition implemented and numerically validated | **PASS** |
| Replacement implemented and numerically validated | **PASS** |
| Disturbance response implemented | **PASS** |
| Resource accounting consistent with AWE-2 | **PASS** |
| Cover and state bounds preserved | **PASS** |
| Environmental context produces differentiated trajectories | **PASS** |
| Determinism demonstrated | **PASS** |
| Processing-order independence demonstrated | **PASS** |
| Persistence and legacy migration tested | **PASS** (NBT; live reload **NOT EXERCISED**) |
| Region lifecycle integration demonstrated | **PASS** (logic/unit; live invocation **NOT EXERCISED**) |
| S1–S10 evidence-backed verdicts | **PASS** |
| AWE-2 regressions pass | **PASS** (1,065 tests, 0 failures; reference 16/16; audit F) |
| Performance measured and documented | **PASS** (headless) |
| Required deliverables exist | **PASS** |
| Manifest verification succeeds | **PASS** |
| Git state and frozen evidence preserved | **PASS** (no commit/reset/clean; frozen contents untouched) |

Evidence: `analysis/AWE25_VALIDATION/` (114 experiment rows, 84 trajectory rows, 38 audit rows,
performance measurements, `SUMMARY.txt`, digests) and the six `analysis/AWE25_*.md` documents.
Headline results: primary establishment reaches cover `0.2846` in 60 s from zero; legacy recovery is
123 s versus 181 s matched primary (ratio 0.680); fertile/temperate/desert endpoints are strongly
differentiated; disturbance is monotone in severity; determinism and order independence are
bit-exact; 20,000 s trajectories remain bounded; and all S1–S10 plus audits A–F pass.

New production files: `SuccessionProcess.java`. Modified: `SuccessionState.java` (soil maturity,
NBT key `soil`), `LocalEcologyState.java` (propagate soil through copy/load), `RegionEcologyManager.java`
(`stepLocalEcology` runs AWE-2.5 after AWE-2 on the same context and interval). `EnvironmentalProcess`,
`EnvironmentalScheduler`, `EnvironmentalState`, `FieldDerivative` and the substrate equations were not
changed. The pinned reference contract SHA is unchanged
(`e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5`). The AWE-2 manifest remains at
its original hashes; 3 of 22 entries are expected additive mismatches (`build.gradle`,
`RegionEcologyManager.java`, `LocalEcologyState.java`) and were deliberately not refreshed.

At AWE-2.5 closure the explicit non-claims were: no AWE-3 substrate coupling, no AWE-4 spatial
transport, no AWE-5 block placement, no AWE-6 dormant catch-up, no live Minecraft or world-save
validation, and AWE-3 had not started. AWE-3 has since been completed at engineering level; see
§1c for its record and current verdicts.

---

## 1c. AWE-3 completion record

AWE-3 is **engineering-complete** as of 2026-11-18. It is **not** live-validated; no Minecraft server
was launched.

### Coupling

The only implemented endogenous source is:

```
G_M = κ_M · σ_M · max(0, 1 − M / M_max)          κ_M = 0.0004 per 0.25 s step
G_D = κ_D · σ_D · max(0, 1 − D / D_max(M))       κ_D = 0.00004 per 0.25 s step
G_A = G_B = G_S = 0
```

with `σ_M = clamp01(0.60·L + 0.40·soil)` and
`σ_D = clamp01(0.65·soil + 0.35·min(1, V + 0.5·Hs))`. Memory receives organic legacy; Depth receives
persistent ecological structure. Activation is rejected because standing ecology must not generate
perpetual activation and physical disturbance already enters through `U_ext`. Baseline is rejected
because it is an estimator-like regional aggregate. Structural resistance is rejected because its
calibrated balance law must not be offset by ecology. Full derivation and per-term justification are
in `AWE3_COUPLING_MODEL.md`.

### Completion criteria

| Criterion | Verdict |
|---|---|
| 1. Mathematical coupling explicitly derived | **PASS** (`AWE3_COUPLING_MODEL.md`) |
| 2. Every coupling term has a justified source and destination | **PASS** (two terms; five rejections documented) |
| 3. Source attribution implemented and verified | **PASS** (`FieldAttribution`; max residual 4.3e-19) |
| 4. Existing UTD substrate dynamics remain intact | **PASS** (zero-source path bit-identical; parity 28/28) |
| 5. Coupling integrated into production substrate path | **PASS** (`FieldDerivative` → `SubstrateState` → `ChunkTensionData`) |
| 6. No duplicate or unintended source application | **PASS** (one sample per chunk-step; resumed reload exact) |
| 7. Substrate bounds and numerical stability demonstrated | **PASS** (30,000-step extremes; no clamp reliance) |
| 8. Ecological differentiation demonstrated | **PASS** (barren < grass < forest in M and D) |
| 9. Zero-coupling control reproduces existing UTD behavior | **PASS** (exact) |
| 10. Determinism demonstrated | **PASS** (bit-identical runs) |
| 11. Processing-order independence demonstrated | **PASS** (forward vs reverse exact) |
| 12. Persistence verified | **PASS** (NBT round-trip; live reload **NOT EXERCISED**) |
| 13. C1–C15 evidence-backed verdicts | **PASS** (37 checks, 0 failures) |
| 14. AWE-2 regressions pass | **PASS** (source hashes + functional invariants) |
| 15. AWE-2.5 regressions pass | **PASS** (source hashes + functional invariants) |
| 16. Performance overhead measured | **PASS** (headless; see performance report) |
| 17. All required reports exist | **PASS** |
| 18. Manifest verification succeeds | **PASS** (`AWE3_MANIFEST.sha256`) |
| 19. Git and frozen campaign preservation verified | **PASS** (no commit/reset/clean; frozen contents untouched) |

### Files and contract

New production files: `com/utdmod/coupling/EndogenousSource.java`, `EndogenousProvider.java`,
`EndogenousCoupling.java`, `com/utdmod/tension/FieldAttribution.java`,
`com/utdmod/ecology/EcologicalEndogenousCoupling.java`. Additive modifications:
`FieldDerivative.java` (source overloads, endogenous fields, optional attribution),
`SubstrateState.java` (source threading), `ChunkTensionData.java` (one sample per chunk-step),
`RegionEcologyManager.java` (provider installation, observational `peekLocal`).

The pinned reference contract was **authorizedly refreshed** because the directive permits modifying
`FieldDerivative` to accept a source term. Old manifest SHA
`e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5`; new manifest SHA
`08d93ecf21cde70eacde3684d22beb2e10f19357571bad0625e0b0a445413779` (35 entries). Changes:
`FieldDerivative`, `SubstrateState`, `ChunkTensionData`; added the five new equation files. No
coefficient, stability parameter or calibration value was changed.

Explicit non-claims: no AWE-4 spatial ecology transport, no AWE-5 block placement or actuator
redesign, no AWE-6 dormant catch-up, no gameplay or live world-save validation. AWE-4 remains
**NOT IMPLEMENTED**.

---

## 1d. AWE-4 completion record

AWE-4 is **engineering-complete** as of 2026-11-18. It is **not** live-validated; no Minecraft
server or client was launched. This record supersedes the AWE-3-closure non-claim in §1c that AWE-4
remained not implemented.

### Implemented mechanisms

1. **Conservative cardinal litter exchange.** For an unordered adjacent pair,
   `J_ij = f(L_j − L_i)`, `f = ½(1 − exp(−2kΔt))`, `k = 0.005 s⁻¹`,
   `Δt = min(elapsed_i, elapsed_j)` capped at 30 s. The pair total is invariant; equal neighbours
   exchange exactly zero; the operator is partition-invariant and order-independent.
2. **Bounded neighbour woody propagule pressure.** Source `s_j = min(1, Hs_j + V_j)`; pressure
   `p_i = 0.25·exp(−1)·mean(s_j)` over at most the four owned, loaded, initialized cardinal
   neighbours; composed with the local establishment gate as
   `1 − (1 − p_local)(1 − p_i)`. Zero pressure is bit-identical to AWE-2.5 and cannot bypass local
   soil, moisture, fertility or nutrient gates.

No nutrient, cover, soil, complexity or substrate transport was added. Details:
`AWE4_SPATIAL_MODEL.md`, `AWE4_TRANSPORT_EQUATIONS.md`,
`AWE4_NEIGHBOURHOOD_AND_BOUNDARIES.md`, `AWE4_INTEGRATION_MODEL.md`.

### Completion criteria

| Criterion | Verdict |
|---|---|
| 1. SP1 zero fixed point | **PASS** |
| 2. SP2 uniform field | **PASS** |
| 3. SP3 two-location equation | **PASS** (flux `0.0285487745892`, error `2.8e-17`) |
| 4. SP4 conservation over heterogeneous lattice | **PASS** (max error `8.9e-16`) |
| 5. SP5 spatial differentiation | **PASS** (max difference `0.0911`; range shrinks) |
| 6. SP6 symmetry | **PASS** |
| 7. SP7 processing-order independence | **PASS** (digests equal) |
| 8. SP8 determinism | **PASS** (digests equal) |
| 9. SP9 boundary and unavailable-neighbour policies | **PASS** (5/5 cases) |
| 10. SP10 neighbour-driven establishment | **PASS** (cover `0.2541 → 0.2750`) |
| 11. SP11 AWE-2 regression | **PASS** |
| 12. SP12 AWE-2.5 regression | **PASS** (zero-pressure bit-identical) |
| 13. SP13 AWE-3 regression | **PASS** (attribution errors `≈1e-17`) |
| 14. SP14 long-term stability | **PASS** (20,000 exchange + 5,000 coupled rounds) |
| 15. SP15 time-step stability | **PASS** (partition difference `2.2e-16`) |
| 16. SP16 persistence | **PASS** (NBT, legacy, continuity, no duplicate flux) |
| 17. SP17 lifecycle and exactly-once application | **PASS** |
| 18. SP18 bounded performance and scaling | **PASS** (headless; no global scan) |
| Controls A–E | **PASS** (6/6 control rows) |
| Full test suite | **PASS** (1,095 tests, 0 failures) |
| Reference / arithmetic / parity | **PASS** (16/16, 14/14, 28/28; contract 35 entries) |
| Required reports and evidence | **PASS** (`analysis/AWE4_*.md`, `analysis/AWE4_VALIDATION/`) |
| Manifest verification | **PASS** (`AWE4_MANIFEST.sha256`) |
| Git and frozen-campaign preservation | **PASS** (no commit/reset/clean/stash; frozen contents untouched) |
| Live gameplay | **NOT EXERCISED** |
| AWE-6 dormant catch-up | **NOT IMPLEMENTED** (out of scope) |
| Optional transport mechanisms | **NOT IMPLEMENTED** (16 documented entries) |

### Evidence

`analysis/AWE4_VALIDATION/` contains `experiments.csv` (53 rows), `controls.csv` (6),
`trajectories.csv` (113), `spatial_fluxes.csv` (1), `conservation.csv` (8), `performance.csv` (5),
`checks.csv` (59), `configuration.csv`, `not_implemented.csv` (16), `SUMMARY.txt` and per-file
`.sha256` digests. Headline result: `checks=59 failures=0`, `verdict=PASS`.

### Files and contract

New production file: `com/utdmod/ecology/SpatialEcologyTransport.java`. Additive modifications:
`SuccessionProcess.java` (6-argument overload; 5-argument path delegates at zero pressure),
`RegionEcologyManager.java` (snapshot, propagule pressure, exchange planning/commit, observational
counters), `build.gradle` (`runAwe4Validation`), `ReferenceSelfTest.java` (documented adapter
allowlist entry for the headless evidence harness). New tests:
`SpatialEcologyTransportTest.java`. No substrate equation, interpretation, actuator, chunk/region
ownership or persistence schema was changed. The pinned reference contract is unchanged
(`08d93ecf21cde70eacde3684d22beb2e10f19357571bad0625e0b0a445413779`, 35 entries).

### Explicit non-claims

No live gameplay, visual, TPS, multi-player or world-save validation. No AWE-5 interpretation or
actuator change. No AWE-6 dormant catch-up. No diagonal, multi-chunk, anisotropic, nutrient, cover,
soil or cross-world transport. No empirical calibration of `k`, `w` or the dispersal decay is
claimed. AWE-5 has not started.

---

## 1e. AWE-5 completion record

AWE-5 is **engineering-complete and headless-production-path complete** as of 2026-11-19 (recheck;
original record 2026-11-18). It is **not** live-validated; no Minecraft server or client was launched,
and no user world was modified. This record supersedes the AWE-4-closure non-claim in §1d that AWE-5
had not started.

The 2026-11-19 recheck found and fixed two production defects: the actuator now consumes normalised
`semantics.activation`/`semantics.memory` instead of raw unbounded substrate fields, and the single
write is now preceded by a vanilla `canPlaceAt` survival check. Evidence was strengthened so V2 drives
the real registry end-to-end, V4 proves score monotonicity/bounds, V13 exercises the live read-only
accessors, and V18 checks both fixes at source level. The harness now reports 90 checks.

### Implemented mechanism

One new registered production actuator, `ecological_vegetation`, driven by interpreted substrate
semantics (`deepHistory`, `memory`, `activation`, `ecologicalStress`, `recoveryState`,
`prosperityPotential`, `localDensity`), the existing local ecological unit
(`vegetationCondition`, `regenerationPotential`, `soilMaturity`, stage, mature/recovering) and the
existing AWE-4 neighbour propagule pressure. A pure, world-free policy
(`VegetationEstablishment`) decides among `SHORT_GRASS`, `FERN`, `OAK_SAPLING`, `MOSS_CARPET` and
`NONE`; the actuator performs one guarded `setBlockState` into verified air above
`GRASS_BLOCK`/`DIRT`/`COARSE_DIRT`, only in loaded chunks, only with an open 3×3×2 neighbourhood,
only at light ≥ 9, at most 4 candidates and 2 placements per evaluation, once per 200 ticks per chunk
with a 1200-tick post-placement cooldown. The effect is additive to the region visual layer and never
removes or replaces a block. Details: `AWE5_ACTUATOR_ARCHITECTURE.md`,
`AWE5_STATE_TO_WORLD_MAPPING.md`, `AWE5_WORLD_MUTATION_POLICY.md`, `AWE5_GAMEPLAY_EFFECTS.md`.

### Completion criteria

| Criterion | Verdict |
|---|---|
| 1. V1 no-input stability | **PASS** (3/3 checks) |
| 2. V2 state-to-actuator reachability | **PASS** (11/11 checks; production `actuateAll` end-to-end; 8 registered, 7 invoked, weather RUNTIME DISABLED) |
| 3. V3 ecological differentiation | **PASS** (4/4) |
| 4. V4 substrate differentiation | **PASS** (8/8, including monotonicity and bounds) |
| 5. V5 zero-effect conditions | **PASS** (6/6) |
| 6. V6 mutation safety | **PASS** (5/5 structural); live write **NOT EXERCISED** |
| 7. V7 idempotence | **PASS** (3/3) |
| 8. V8 determinism | **PASS** (4/4) |
| 9. V9 lifecycle | **PASS** (2/2); live unload/reload **NOT EXERCISED** |
| 10. V10 AWE-2 regression | **PASS** (2/2) |
| 11. V11 AWE-2.5 regression | **PASS** (3/3) |
| 12. V12 AWE-3 regression | **PASS** (3/3) |
| 13. V13 AWE-4 regression | **PASS** (8/8, including read-only accessors) |
| 14. V14 performance | **PASS** (6/6 headless); live TPS **NOT EXERCISED** |
| 15. V15 persistence | **PASS** (3/3; no new field) |
| 16. V16 disturbance and recovery | **PASS** (4/4) |
| 17. V17 player protection | **PASS** (4/4); live structure **NOT EXERCISED** |
| 18. V18 integration | **PASS** (7/7, including normalised semantics and `canPlaceAt`) |
| Scenarios A–E | **PASS** (15/15 headless); live **NOT EXERCISED** |
| Full test suite | **PASS** (1,110 tests, 0 failures) |
| Reference / arithmetic / parity | **PASS** (16/16, 14/14, 28/28) |
| Required reports and evidence | **PASS** (`analysis/AWE5_*.md`, `analysis/AWE5_VALIDATION/`) |
| Manifest verification | **PASS** (`AWE5_MANIFEST.sha256`) |
| Historical manifests | **PASS** (verified only; expected additive mismatches documented) |
| Frozen campaigns | **PASS** (closure 125/125, residuals 18/18, visual 98/99 pre-existing) |
| Git and user-world preservation | **PASS** (no commit/reset/clean/stash; Minecraft not launched) |
| Live gameplay / player-visible result | **NOT EXERCISED** |
| AWE-6 persistence and dormant evolution | **NOT IMPLEMENTED** (out of scope) |
| AWE-7 integrated AWE-wide validation | **NOT IMPLEMENTED** (out of scope) |

### Evidence

`analysis/AWE5_VALIDATION/` contains `experiments.csv` (90 rows), `actuator_reachability.csv` (9),
`state_to_world_mapping.csv` (12), `world_mutations.csv` (5), `gameplay_scenarios.csv` (15),
`performance.csv` (5), `configuration.csv`, `not_implemented.csv` (11), `SUMMARY.txt` and per-file
`.sha256` digests. Headline result: `experiments=90 failures=0` (86 PASS, 4 NOT EXERCISED),
`verdict=PASS`.

### Files and contract

New production files: `com/utdmod/field/VegetationEstablishment.java`,
`com/utdmod/field/EcologicalVegetationActuator.java`. Additive modifications:
`FieldActuatorRegistry.java` (registration + introspection), `TerrainMutationSafety.java`
(`isPlantableSoil`), `RegionEcologyManager.java` (read-only snapshot/propagule accessors; shared
propagule helper), `build.gradle` (`runAwe5Validation`), `ReferenceSelfTest.java` (adapter allowlist).
New test: `EcologicalVegetationActuatorTest.java` (15 tests). No substrate equation,
interpretation rule, chunk/region ownership, persistence schema or frozen campaign was changed. The
pinned reference contract is unchanged.

### Explicit non-claims

No live block write, client rendering, player observation, TPS, multiplayer or world-save
validation. No block replacement, terrain construction, biome table, forced loading or global scan.
No player-dependent progression. No AWE-6 dormant catch-up. No AWE-7 integrated gate.

---

## 1f. AWE-6 completion record

AWE-6 is **engineering-complete and headless-production-path complete** as of 2026-11-19. No commit
was created, no user world was modified, and no Minecraft server or client was launched. This record
supersedes the AWE-5-closure non-claim that AWE-6 had not started; AWE-7 and AWE-8 remain
`NOT IMPLEMENTED`.

### Implemented mechanisms

- **Persistent environmental process state** — already owned by `EnvironmentalState` inside the
  additive `RegionPersistentState.localUnits` list; AWE-6 adds no parallel store.
- **Regional history persistence** — unchanged schema-2 `RegionRecord` identity/age/maturity and six
  history counters; AWE-6 does not duplicate them.
- **Last simulation timestamp** — `LocalEcologyState.environmentLastStepTick` now records
  `ServerWorld.getTime()`, which survives restart; the session-scoped `TensionServerTick` counter
  remains only a scheduler/cache clock.
- **Dormant integration** — `DormantEvolution` composes the existing AWE-2 and AWE-2.5 operators in
  time-ordered slices of ≤0.5 s, at most 120 simulated seconds and 240 slices per invocation, with
  the remainder represented by the persisted timestamp. The ≤30 s path is a single slice and is the
  exact AWE-2/AWE-2.5 call sequence.
- **Retention-policy integration** — initialized local units are persistent autonomous history and
  survive the 6000-tick transient grace; unseeded units are still disposable; the 32768-unit hard cap
  evicts transient first, then oldest non-live persistent units, and never a live unit.
- **Safe migration** — an additive `tbase` marker inside each unit's NBT compound records world-time
  semantics; a legacy unit (no marker) keeps all ecology but has its session-counter timestamp
  cleared, so no interval is fabricated from incomparable clocks. `RegionPersistentState` schema
  stays 2.

### Completion criteria

| Criterion | Result |
|---|---|
| Save and reload | **PASS** (NBT byte round trip, 10 cycles, continuation identical) |
| Unload and reactivate | **PASS** engineering / **NOT EXERCISED** live server |
| Equivalent active versus dormant evolution | **PASS** (bit-identical to 0.5 s active substeps; 2.3e-4 max deviation from a 1 s active cadence over 1 h) |
| Long dormant intervals | **PASS** (1 h, 24 h, 7 d bounded and finite; remainder drains deterministically) |
| Repeated unload/reload | **PASS** (10 reload cycles exact) |
| State migration | **PASS** (`tbase` marker; legacy timestamp cleared, ecology preserved) |
| Pruning and retention | **PASS** (persistent vs transient vs live distinguished) |
| No duplicate initialization | **PASS** (`ensureInitialized` idempotent after evolution) |
| No force-loading, chunk tickets, unloaded block access, dormant block mutation | **PASS** (source scan + operator is world-free) |
| No uncontrolled RNG / chunk-order / cross-world mixing / duplicate catch-up / time loss | **PASS** (structural guards plus determinism and remainder tests) |
| Full suite | **PASS** (`1,131` tests, `0` failures; `+21` AWE-6 tests) |
| Reference / arithmetic / parity | **PASS** (`16/16`, `14/14`, `28/28`) |
| AWE-6 harness | **PASS** (49 checks: 48 PASS, 1 NOT EXERCISED, 0 FAIL) |
| AWE-2 / AWE-2.5 / AWE-4 / AWE-5 validations | **PASS** (AWE-2 and AWE-2.5 numeric rows unchanged; AWE-2.5 only serialized size 332→344; AWE-4 59/59; AWE-5 90 checks 0 failures) |
| AWE-3 validation harness | **FAIL (2 of 37)** — two stage-scoped guards, no behavioral failure; see below |
| Required reports and evidence | **PASS** (`analysis/AWE6_*.md`, `analysis/AWE6_VALIDATION/`) |
| Manifest verification | **PASS** (`AWE6_MANIFEST.sha256`) |
| Historical manifests | **PASS** (verified only; additive mismatches documented) |
| Frozen campaigns | **PASS** (closure 125/125, residuals 18/18, visual 98/99 pre-existing) |
| Git and user-world preservation | **PASS** (no commit/reset/clean/stash; Minecraft not launched) |
| Live gameplay / player-visible result | **NOT EXERCISED** |
| AWE-7 integrated AWE-wide validation | **NOT IMPLEMENTED** (out of scope) |
| AWE-8 pre-gameplay gate | **NOT IMPLEMENTED** (out of scope) |

### AWE-3 harness caveat (reported, not converted to PASS)

The AWE-3 evidence harness is a historical stage record. Rerun against the AWE-6 tree it reports
`checks=37 failures=2 verdict=FAIL`:

- `C12_awe25_regression.production_sources_unchanged` hashes `SuccessionProcess.java` and
  `SuccessionState.java` against the AWE-2.5 manifest. `SuccessionProcess.java` has been modified
  since AWE-2.5 by the **AWE-4** overload (documented at AWE-4 closure), not by AWE-6.
- `C13_persistence.no_new_nbt_keys` asserts the exact AWE-2.5 key set
  `[dist, env, envtick, s, tick, type]`. AWE-6 adds the documented `tbase` migration marker, so the
  assertion is correctly superseded.

All 35 other AWE-3 checks pass, including every behavioral check (`ecology_nbt_round_trip`,
substrate round trip, long-term boundedness, and the AWE-2/AWE-2.5 functional invariants). The
AWE-2.5 harness reran with byte-identical numeric rows (only `serialized_bytes` changed 332→344 for
the added key). These two guards encode "no later stage has changed this yet"; they are not
behavioral regressions and were not weakened or refreshed.

### Evidence

`analysis/AWE6_VALIDATION/` contains `experiments.csv` (49), `lifecycle.csv` (13),
`numerical.csv` (11), `persistence.csv` (9), `retention.csv` (4), `performance.csv` (11),
`configuration.csv` (10), `not_implemented.csv` (6), `SUMMARY.txt` and per-file `.sha256` digests.
Headline result: `checks=49 pass=48 fail=0 not_exercised=1 verdict=PASS`.

### Files and contract

New production file: `com/utdmod/ecology/DormantEvolution.java`. Additive modifications:
`LocalEcologyState.java` (`tbase` marker, migration, copy/reset), `RegionEcologyManager.java`
(combined bounded step, world-time clock, persistent retention, per-tick catch-up guard),
`build.gradle` (`runAwe6Validation`). New tests: `DormantEvolutionTest` (9),
`LocalEcologyStateTimeBaseTest` (5), `RegionEcologyPersistentRetentionTest` (4),
`RegionEcologyDormantStepTest` (3). No substrate equation, interpretation rule, actuator, spatial
rule, persistence schema or frozen campaign was changed.

### Explicit non-claims

No live chunk unload/reload, server restart, world-save continuation, block placement, client
rendering, player observation, TPS or multiplayer validation. No wall-clock dormancy (dormancy is
simulated world time). No AWE-7 integrated gate and no AWE-8 performance gate.

---

## 1g. AWE-7 completion record

AWE-7 is **engineering-complete and headless-production-path complete** as of 2026-11-19. No commit
was created, no user world was modified, and no Minecraft server or client was launched. This record
supersedes the AWE-6-closure statement that AWE-7 had not started; AWE-8 remains `NOT IMPLEMENTED`.

### Implemented mechanism

AWE-7 adds no production mechanism. It adds one deterministic integrated experiment that drives the
existing owners in causal order over a newly initialized 3x3 chunk field:

1. `EnvironmentalInitialization` — autonomous initialization;
2. `EnvironmentalProcess` + `SuccessionProcess` via `DormantEvolution.step` — environmental evolution;
3. the installed `RegionEcologyManager` provider + `ChunkTensionData.integrateAllSubstrateStates` —
   endogenous substrate coupling;
4. `planLitterExchanges` / `commitLitterExchanges` + `SpatialEcologyTransport` — spatial interaction;
5. `SubstrateInterpretationEngine.computeSemantics` — field interpretation;
6. `FieldActuatorRegistry.actuateAll` + `EcologicalVegetationActuator` — actuator evaluation;
7. `LocalEcologyState` + `RegionPersistentState` — persistence;
8. `DormantEvolution` — bounded dormant evolution.

The experiment injects no player impulse. `src/main/java` is unchanged.

### Acceptance evidence

| Criterion | Verdict |
|---|---|
| Integrated no-player experiment exists and runs | **PASS** |
| Autonomous initialization | **PASS** (9/9, deterministic, finite) |
| Environmental process evolution | **PASS** (9/9 changed; max delta `1.042641e-01`) |
| Endogenous substrate coupling | **PASS** (Memory `+8.889835e-05`, Depth `+4.663691e-06`, one-step paired control) |
| Spatial interaction | **PASS** (on/off environment delta `2.588955e-02`) |
| Field interpretation | **PASS** (finite, bounded, field-varying) |
| Actuator evaluation | **PASS** (`evaluations=9`, `plans=9`, `missing_local_state=0`); block placement **NOT EXERCISED** |
| Persistence | **PASS** (9 units round-trip; continuation delta `0.0`) |
| Dormant evolution | **PASS** (`120 s`/`240` slices bound; `300.0 s` exact in 3 invocations; active-vs-dormant delta `2.212903e-04`) |
| No player input | **PASS** (source scan; empty impulse ledger; zero mining/traversal/storm) |
| Reproducibility | **PASS** (repeat-run SHA-256 identical) |
| Bounds and long-run stability | **PASS** (no NaN/infinity; 30 dormant minutes bounded) |
| Full suite | **PASS** (`1,131` tests, `0` failures) |
| Reference / arithmetic / parity | **PASS** (`16/16`, `14/14`, `28/28`) |
| Phase 3 | **PASS** (`1,731` checks, `0` failures) |
| AWE-7 harness | **PASS** (38 checks: 37 PASS, 1 NOT EXERCISED, 0 FAIL) |
| AWE-1 / AWE-2 / AWE-2.5 / AWE-4 / AWE-5 / AWE-6 validations | **PASS** |
| AWE-3 validation harness | **FAIL (2 of 37)** — the same stage-scoped guards recorded at AWE-6 closure; no behavioural failure |
| Required reports and evidence | **PASS** (`analysis/AWE7_*.md`, `analysis/AWE7_VALIDATION/`) |
| Manifest verification | **PASS** (`AWE7_MANIFEST.sha256`) |
| Historical manifests | **PASS** (verified only; additive mismatches documented) |
| Frozen campaigns | **PASS** (closure 125/125, residuals 18/18, visual 98/99 pre-existing) |
| Git and user-world preservation | **PASS** (no commit/reset/clean/stash; Minecraft not launched) |
| Live gameplay / player-visible result | **NOT EXERCISED** |
| AWE-8 pre-gameplay gate | **NOT IMPLEMENTED** (out of scope) |

### AWE-3 harness caveat (reported, not converted to PASS)

Rerun against the AWE-7 tree, AWE-3 reports `checks=37 failures=2 verdict=FAIL`, identical to the
AWE-6 closure result:

- `C12_awe25_regression.production_sources_unchanged` hashes `SuccessionProcess.java` against the
  AWE-2.5 manifest. That file changed under AWE-4 (documented), not AWE-7.
- `C13_persistence.no_new_nbt_keys` asserts the exact AWE-2.5 key set; AWE-6 adds the documented
  `tbase` marker, so the assertion is superseded.

All 35 other AWE-3 checks pass, including every behavioural check. These guards were not weakened or
refreshed.

### Evidence

`analysis/AWE7_VALIDATION/` contains `chain.csv` (38 checks), `causality.csv` (4),
`numerical.csv` (12), `persistence.csv` (2), `performance.csv` (5), `configuration.csv` (11),
`limitations.csv` (7),
`SUMMARY.txt` and per-file `.sha256` digests. Headline result:
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS`.

### Files and contract

New file: `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java`. Additive
modifications: `build.gradle` (`runAwe7Validation`), `ReferenceSelfTest.java` (documented adapter
allowlist). No production source, substrate equation, interpretation rule, actuator, spatial rule,
persistence schema or frozen campaign was changed.

### Explicit non-claims

No live Fabric tick dispatch, real `ServerWorld`/context sampling, chunk unload/reload, server
restart, world-save continuation, block placement, client rendering, player observation, TPS or
multiplayer validation. No wall-clock dormancy. No physical UTD validation. AWE-8 remains out of
scope.

---

## 2. Reused substrate (must not be duplicated)

| Need | Existing component | Reuse decision |
|---|---|---|
| Dynamical field and solver | `FieldDerivative`, `SubstrateState`, `ChunkTensionData` | Extend with endogenous terms; do not fork |
| Spatial field operators | `SpatialStencil`, `SubstrateTransport`, `RegionalBaseline` | Reuse |
| Tick scheduling | `TensionServerTick`, `RegionEcologyManager` | Extend cadence inside existing handlers |
| Semantic layer | `InterpretationService`, `SubstrateInterpretationEngine` | Extend |
| World-mutation budget/safety | `FieldActuatorRegistry`, `TerrainMutationSafety`, `VisualPattern` | Reuse both paths deliberately |
| Ecological progression state | `SuccessionState`, `LocalEcologyState`, `SuccessionModel` | Extend `SuccessionState` with process variables if justified; do not create a second ecology state |
| Persistence | `ChunkTensionData` (v4), `RegionPersistentState` (schema 2) | Add bounded records; do not rely on transient caches alone |
| Numerical harness | `simulation_lab/reference/java`, `ReferenceIntegrator` | Mandated harness for all AWE experiments |

---

## 3. Skim integration decisions

The succession directive adds a process model `E = (P, G, Hs, V, N, L, C)` and S1–S10 experiments.
Decisions taken before implementation:

1. **State minimization.** Not all seven variables necessarily need independent integration.
   `C` (habitat complexity) and `L` (litter) are candidates for derivation from `V`, `Hs` and
   organic accumulation if a conservation/accounting argument supports it. This will be decided in
   AWE-2.5 with a written justification, per skim §3 ("do not introduce unnecessary state
   dimensions").
2. **No parallel ecology engine.** The new process state must live beside `SuccessionState`, not
   replace it, and must feed `SuccessionModel` rather than bypass it.
3. **Primary succession needs a source.** Currently no process can raise `degradationProgress` or
   vegetation from zero without disturbance. AWE-2.5 must add a condition-dependent establishment
   term. Fixed stage timers are forbidden by skim §4.
4. **Secondary succession must use retained state.** `SuccessionState` already retains degradation,
   ground disturbance, vegetation condition and regeneration. AWE-2.5 must make recovery depend on
   those retained values, not reset them.
5. **Substrate coupling is separate from block placement.** AWE-3 computes `G_endo`; AWE-5 decides
   whether a state change justifies a block change. AWE-2.5 must not conflate the two.
6. **Attribution is testable.** Every endogenous contribution must be separable from external
   input in telemetry and in the reference trajectory, or AWE-3 fails its own requirement.

### 3a. AWE-2.5 resolutions

The decisions above were resolved during AWE-2.5 as follows:

1. **State minimization.** Exactly one new persistent variable was added: `soilMaturity` (`soil`),
   because `L` is instantaneous, `C` is derived, and `SuccessionState` history describes disturbance
   condition rather than soil development. All other quantities remain derived.
2. **No parallel engine.** `SuccessionProcess` is a pure process called from the existing
   `RegionEcologyManager`; there is no second scheduler, world access, or state container.
3. **Primary source.** A deterministic propagule term `Π` starts establishment from zero cover; it
   requires suitability and nutrients but no timer, player, or randomness.
4. **Secondary legacy.** Disturbance converts cover 1:1 into litter and reduces soil exponentially
   without resetting it; recovery uses `S_eff = max(S, 0.6L + 0.4·cover)`.
5. **Substrate and block separation.** AWE-2.5 changes ecological state only. No `FieldDerivative`,
   substrate, interpretation or actuator code was modified.
6. **Attribution.** The harness returns a `Report` and consumes AWE-2 `FluxReport`s, so establishment,
   replacement, disturbance and AWE-2 growth/mortality remain separable in evidence.

---

## 4. Staged execution order (with dependency rationale)

```
AWE-0  baseline (this stage)
  ↓
AWE-1  deterministic environmental initialization
  ↓
AWE-2  bounded environmental processes + resource turnover
  ↓
AWE-2.5 primary/secondary succession using AWE-2 processes
  ↓
AWE-3  G_endo coupling into FieldDerivative + attribution
  ↓
AWE-4  spatial interaction of E and succession
  ↓
AWE-5  interpretation + actuator integration
  ↓
AWE-6  persistence + dormant evolution
  ↓
AWE-7  integrated validation (S1–S10 + AWE experiments)
  ↓
AWE-8  performance / pre-gameplay gate
```

Dependency notes:

- AWE-2.5 cannot precede AWE-2 because succession needs resource/organic state to depend on.
- AWE-3 cannot precede AWE-2.5 because `G_endo` needs a defined `E` to translate.
- AWE-6 must follow AWE-5 so the persisted state includes the representation decisions.
- AWE-7 must follow AWE-6 so the dormant comparison has a durable path.

---

## 5. Verdict vocabulary

All evidence uses only:

`PASS`, `FAIL`, `INCONCLUSIVE`, `NOT EXERCISED`, `NOT IMPLEMENTED`, `RUNTIME DISABLED`.

Engineering and gameplay verdicts are reported separately. No test, counter, equation, or class
existence is treated as gameplay validation. Live Minecraft remains `NOT EXERCISED` unless a
separate authorization is given.

---

## 6. Current blocking conditions

None for AWE-7 engineering and headless production-path closure. AWE-7 is green (`1,131` tests, `0`
failures; reference `16/16`; arithmetic `14/14`; parity `28/28`; Phase 3 `1,731` checks `0`
failures; AWE-7 harness 38 checks — 37 PASS, 1 NOT EXERCISED; AWE-1/2/2.5/4/5/6 validations pass,
AWE-3 has only its two documented stage-scoped guards). The next stage is **AWE-8** (performance and
pre-gameplay gate); it has not started and requires separate direction.

Live Minecraft evidence for AWE-5 remains `NOT EXERCISED` because no server or client was launched
and no user world was modified. In particular, the real `setBlockState`, player-visible vegetation,
client rendering and live TPS have not been observed.

The frozen campaigns (`validation/UTD_ROAD_ECOLOGY_CLOSURE/`,
`validation/UTD_ROAD_ECOLOGY_RESIDUALS_20261118/`, `validation/UTD_ECOLOGICAL_VISUAL_20261117/`)
were not modified: closure `125/125`, residuals `18/18`, visual `98/99`. The visual campaign's
manifest reports 98/99 because its untracked mutable `tools/logs/latest.log` no longer matches the
recorded hash; that mismatch predates AWE-2.5 and was not caused or "fixed" by this work.

Historical manifests were verified, not refreshed. Current expected additive mismatches:

- AWE-6: `31/33` — this status file, `build.gradle` (AWE-7 validation task);
- AWE-5: `30/34` — this status file, `RegionEcologyManager.java` (AWE-6 dormant integration),
  `ReferenceSelfTest.java` (AWE-7 adapter allowlist), `build.gradle` (new validation task);
- AWE-4: `30/34` — this status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java` (AWE-5 /
  AWE-7 adapter allowlist), `build.gradle`;
- AWE-3: `35/39` — this status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java`,
  `build.gradle`;
- AWE-2.5: `23/28` — this status file, `SuccessionProcess.java` (earlier AWE-4 overload),
  `LocalEcologyState.java` (AWE-6 clock marker), `RegionEcologyManager.java`, `build.gradle`;
- AWE-2: `18/22` — this status file, `LocalEcologyState.java`, `RegionEcologyManager.java`,
  `build.gradle`.
