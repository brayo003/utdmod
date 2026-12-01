# AWE-1 — Deterministic Environmental Initialization

**Repository:** `/home/lenovo/Git/new_world`
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (uncommitted work continues on top)
**Date:** 2026-11-18
**Stage:** AWE-1 of the AWE program (`demo/slim/uul` §AWE-1), extended by `demo/slim/skim`.
**Preceding stage:** AWE-0, closed in `analysis/AWE_0_INDEX.md`.

---

## 1. Objective and scope

AWE-1 must give every chunk a deterministic, context-sensitive **starting** environmental
condition, so later stages have an `E` to evolve. It must not:

- generate a second world,
- overwrite an evolved state on reload,
- seed a chunk that is not loaded,
- change `SuccessionState`, substrate dynamics, or vegetation visuals.

AWE-1 therefore implements **initialization only**. The environmental state is inert until
AWE-2/AWE-2.5 consume it. Any claim that succession or substrate coupling now works is explicitly
out of scope and is not made here.

---

## 2. What was implemented

### 2.1 New package: `com.utdmod.environment`

| File | Responsibility |
|---|---|
| `DeterministicNoise.java` | Pure seeded 2-D value noise / fBm. No `java.util.Random`, no global state, bounded output, spatially coherent. |
| `EnvironmentContext.java` | Immutable normalized context record `(temperature, moisture, elevation, substrateQuality, waterProximity)`, clamped to `[0,1]`, with `temperate()`, `fertile()`, `barren()` presets. Contains no Minecraft types. |
| `EnvironmentalState.java` | Bounded `E = (P, G, Hs, V, N, L, C)` container, fractional-cover partition, `initialized` flag, copy/reset/sanitize, optional-field NBT. |
| `EnvironmentalInitializer.java` | Pure function `(worldSeed, chunkX, chunkZ, context) → EnvironmentalState`. |
| `EnvironmentalInitialization.java` | Seed-once lifecycle wrapper and explicit deferral when no context is available. |
| `MinecraftEnvironmentContextSource.java` | The only world-reading adapter: biome temperature/precipitation, heightmap elevation, surface material classification, sea-level proximity. Never force-loads a chunk. |

### 2.2 Composition into existing state (no parallel store)

`LocalEcologyState` — the existing per-chunk ecological unit — now owns an `EnvironmentalState`:

- field: `private final EnvironmentalState environment;`
- accessor: `environment()`
- `copy()` copies it,
- `reset()` clears it,
- `toNbt()` writes it under the additive key `env`,
- `fromNbt()` reads it when present and leaves an older save uninitialized when absent.

Because `RegionPersistentState.LocalUnitRecord` already serialises `LocalEcologyState`, the
environment flows through the existing durable path with no schema fork.

### 2.3 Production call sites

`RegionEcologyManager` now calls one helper in both places a local unit becomes live:

```java
static void initializeLocalEnvironment(ServerWorld world, ChunkPos pos, LocalEcologyState local)
```

1. `recordHistory(...)` — when a disturbance event touches a chunk.
2. The region step — when a chunk is selected for local succession.

The helper is guarded three ways: null world/pos/state, already-initialized state, and a `null`
context (chunk not loaded). A `null` context **defers** seeding; it does not force-load the chunk
and does not substitute a guessed context.

---

## 3. Initialization model (as implemented)

Inputs: `worldSeed`, `chunkX`, `chunkZ`, normalized context.

```
patch   = fbm(seed ^ SALT_PATCH,   x, z, 12.0 chunks, 3 octaves)
texture = fbm(seed ^ SALT_TEXTURE, x, z,  3.0 chunks, 2 octaves)

temperatureSuitability = clamp01(1 - |T - 0.55| / 0.55)
moistureSuitability    = clamp01(M)
elevationSuitability   = clamp01(1 - max(0, elevation - 0.75) / 0.25)

fertility = clamp01(0.45·substrate + 0.25·moisture
                  + 0.15·temperature + 0.10·water + 0.05·patch)

establishment = clamp01(0.50·fertility + 0.20·moisture
                      + 0.15·temperature + 0.15·patch)

stress = clamp01(1 - fertility)

P  = establishment · (0.20 + 0.50·stress)   · (0.75 + 0.25·texture)
G  = establishment · (0.30 + 0.55·fertility) · (0.70 + 0.30·texture)
Hs = G · (0.20 + 0.60·fertility) · (0.60 + 0.40·patch) · elevationSuitability
V  = fertility^1.35 · (0.25 + 0.55·moisture) · (0.55 + 0.45·patch)
     · elevationSuitability · (1 - 0.35·water) · (0.85 + 0.15·texture)

N = clamp01(0.10 + 0.55·fertility + 0.20·water + 0.15·patch)
L = clamp01(0.55·V + 0.30·Hs + 0.15·G + 0.05·N)
C = clamp01(0.50·V + 0.30·Hs + 0.20·G)
```

Then the **fractional cover partition** is enforced: if `P + G + Hs + V > 1`, the four vegetation
classes are scaled proportionally so the sum is exactly 1. One unit of ground is never counted as
two fully covering classes.

**Status of the coefficients:** they are documented modelling assumptions, not measured ecological
constants. `analysis/AWE_SUCCESSION_PARAMETER_AUDIT.md` (AWE-2.5) is where they must be audited and,
if necessary, replaced. AWE-1 only requires determinism, differentiation, coherence and bounds.

`moisture` in the production adapter is a coarse proxy (biome precipitation flag plus temperature)
because Minecraft 1.20.4 exposes no public downfall accessor. This is stated in the source and is
**not** claimed to be measured humidity.

---

## 4. Lifecycle guarantees

| Guarantee | Implementation | Evidence |
|---|---|---|
| Same seed + coords + context ⇒ identical state | Pure functions only | `EnvironmentalInitializerTest.sameInputsProduceIdenticalState`; evidence P1 |
| Chunk load order cannot matter | No carried state, no RNG object | `resultIsIndependentOfChunkLoadOrder`; evidence P2 |
| Seeded once, never overwritten | `isInitialized()` checked before seeding | `isIdempotentAndNeverReseeds`, `evolvedStateSurvivesReinitialization`; evidence P3 |
| Unloaded chunk is deferred, not guessed | `sample()` returns `null`; `ensureInitialized` returns `false` | `absentContextDefersInitialization`; evidence P4 |
| Bounded and valid | Per-field clamp + cover partition + `isValid` | `everyInitializedStateIsBoundedAndValid`; evidence P5 |
| Legacy save migrates | Missing `env` compound ⇒ uninitialized ⇒ seeded on first live access | `legacyUnitWithoutEnvironmentLoadsUninitializedAndSeedsOnFirstUse` |
| Persistence is additive | `env` key inside the existing local unit; every field optional | `nbtRoundTripPreservesEnvironment`, `outOfRangeNbtIsSanitizedOnLoad` |
| AWE-1 does not change succession | No call to `SuccessionModel` or `SuccessionState` mutation | `environmentDoesNotAlterSuccessionDefaults` |

---

## 5. Evidence

### 5.1 Unit tests

Command:

```bash
./gradlew cleanTest test verifyReference --offline --console=plain
```

Result parsed from `build/test-results/test/*.xml`:

| Metric | Baseline (AWE-0) | After AWE-1 |
|---|---:|---:|
| Result files | 127 | **134** |
| Tests | 980 | **1022** |
| Failures | 0 | **0** |
| Errors | 0 | **0** |
| Skipped | 0 | **0** |

New AWE-1 suites (42 tests, all passing):

| Suite | Tests |
|---|---:|
| `environment.DeterministicNoiseTest` | 7 |
| `environment.EnvironmentContextTest` | 3 |
| `environment.EnvironmentalStateTest` | 9 |
| `environment.EnvironmentalInitializerTest` | 8 |
| `environment.EnvironmentalInitializationTest` | 6 |
| `environment.MinecraftEnvironmentContextSourceTest` | 3 |
| `ecology.LocalEcologyStateEnvironmentTest` | 6 |

`verifyReference`: **16 / 16 PASS**, including `contract.accept` and
`no_production_source_modification`.

### 5.2 Deterministic initialization experiment

New headless task (no Minecraft runtime):

```bash
./gradlew runAwe1Initialization --offline --console=plain
```

It drives the **production** `EnvironmentalInitializer` / `EnvironmentalState` classes and writes:

- `analysis/AWE1_INITIALIZATION/initialization.csv` — 231 deterministic rows (15×15 temperate
  chunk window plus six contexts at chunk `0,0`),
- `analysis/AWE1_INITIALIZATION/initialization.sha256`,
- `analysis/AWE1_INITIALIZATION/SUMMARY.txt`.

Result: **PASS**, seed `1592594337`, table digest
`07cbc5c8c68a32b00ff34e002567504529dabae46f54c6e46606b6cf4b9054e9`.

| Check | Result | Observed |
|---|---|---|
| P1 same inputs identical | PASS | exact array equality |
| P2 load-order independent | PASS | 5 chunks in both orders |
| P3 seed-once / evolved state preserved | PASS | second call is a no-op |
| P4 absent context defers | PASS | `initialized=false` |
| P5 bounds and cover ≤ 1 | PASS | 6 contexts × 441 chunks |
| P6 context sensitivity | PASS | fertile N `0.808772` > barren `0.333772` |
| P7 spatial coherence | PASS | near distance `0.012026` < far `0.032465` |
| P8 NBT round-trip | PASS | state preserved exactly |
| P9 table reconstruction | PASS | identical SHA-256 |
| P10 noise bounded | PASS | `0.509699612707` |

Example context differentiation at chunk `0,0`:

| Context | P | G | Hs | V | N | Cover |
|---|---:|---:|---:|---:|---:|---:|
| temperate | 0.1951 | 0.3791 | 0.2033 | 0.2225 | 0.6689 | 1.000 |
| fertile | 0.1374 | 0.3782 | 0.2308 | 0.2536 | 0.8088 | 1.000 |
| barren | 0.1583 | 0.1114 | 0.0194 | 0.0206 | 0.3338 | 0.310 |
| desert | 0.1182 | 0.0767 | 0.0208 | 0.0229 | 0.3071 | 0.239 |
| mountain | 0.1851 | 0.1542 | 0.0041 | 0.0060 | 0.3877 | 0.349 |

### 5.3 Contract integrity

`simulation_lab/reference/contract/source_hashes.txt` is unchanged:

```
e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5
```

`verifyReference` still reports `contract.accept` and
`no_production_source_modification`. No pinned file was edited. The new reference class is additive;
`build.gradle` gained one task.

---

## 6. What AWE-1 deliberately did **not** change

| Item | State after AWE-1 |
|---|---|
| `SuccessionModel` / `SuccessionState` behaviour | **Unchanged.** Still disturbance-reactive and stationary at zero input. |
| Substrate field `FieldDerivative` | **Unchanged.** No endogenous term. |
| Block placement / vegetation visuals | **Unchanged.** Environment initialization places no blocks. |
| Interpretation and actuators | **Unchanged.** They do not read `E` yet. |
| Dormant evolution | **Not implemented.** E is seeded, not advanced. |
| AWE-2 resource turnover, AWE-2.5 succession | **Not implemented.** |

This is the intended inert hand-off: AWE-2/2.5 consume `E`; AWE-3 couples it to the substrate.

---

## 7. Verdicts

Engineering verdicts:

| Item | Verdict | Basis |
|---|---|---|
| Deterministic initialization implemented | **PASS** | Source + 42 tests + headless evidence task |
| Seed-once lifecycle (no overwrite of evolved state) | **PASS** | Unit test + evidence P3 |
| Chunk-load-order independence | **PASS** | Unit test + evidence P2 |
| Deferral on unavailable chunk | **PASS** | Unit test + evidence P4 |
| Bounds / cover partition | **PASS** | Unit tests + evidence P5 |
| NBT persistence and legacy migration | **PASS** | Unit tests + evidence P8 |
| Existing test suite preserved | **PASS** | 1022 / 0 / 0 / 0 |
| Pinned contract preserved | **PASS** | `contract.accept`, unchanged SHA |
| Live server initialization observed | **NOT EXERCISED** | Minecraft was not launched |
| Live chunk load/unload/reload observed | **NOT EXERCISED** | Requires a running server |
| Environmental realism of the coefficients | **INCONCLUSIVE** | Values are documented assumptions pending AWE-2.5 audit |
| Autonomous environmental evolution | **NOT IMPLEMENTED** | AWE-2 onward |
| Primary/secondary succession | **NOT IMPLEMENTED** | AWE-2.5 |

Gameplay verdicts:

| Item | Verdict |
|---|---|
| Player-visible ecological difference from initialization | **NOT EXERCISED** |
| Performance impact on a live server | **NOT EXERCISED** |

No test, counter, equation, or class existence is presented as gameplay validation.

---

## 8. Known limitations and risks

1. **Sample point.** The context is sampled at the chunk centre column only. A chunk that straddles
   a biome boundary therefore receives one context. This is adequate for initialization but is not a
   spatial field; AWE-4 is where spatial variation becomes explicit.
2. **Coarse moisture.** Precipitation is a boolean and downfall is not public in 1.20.4; moisture is
   a documented proxy.
3. **Seeding is demand-driven.** A chunk is initialized only when a live region step or a recorded
   disturbance touches it. A chunk that is never touched remains unseeded. This is deliberate (no
   world scan), but it means initialization coverage is a function of player/world activity and must
   be quantified during AWE-6/AWE-7.
4. **No dormant advancement.** Because only live access seeds, there is no catch-up behaviour yet;
   that arrives in AWE-6.
5. **`E` is not yet read.** Until AWE-2/2.5, the initialized values have no behavioural effect by
   design.

---

## 9. Reproduction

```bash
# Full regression suite + reference self-test
./gradlew cleanTest test verifyReference --offline --console=plain

# Deterministic initialization evidence
./gradlew runAwe1Initialization --offline --console=plain

# Verify the evidence digest
cd analysis/AWE1_INITIALIZATION && sha256sum -c initialization.sha256
```

Expected: `tests=1022 failures=0 errors=0 skipped=0`, `SELF-TEST passed=16 failed=0`, AWE-1
evidence `result=PASS`.

---

## 10. Next stage

**AWE-2 — bounded environmental processes and resource turnover.** It will define the derivative
`dE/dt` (per-step map, not scaled by elapsed time) over the initialized `E`, with bounded rates and
no fixed stage timers. AWE-2.5 then makes primary and secondary succession depend on `E` and on
retained `SuccessionState` history.
