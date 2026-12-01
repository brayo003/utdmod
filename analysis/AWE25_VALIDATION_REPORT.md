# AWE-2.5 Validation Report

**Stage:** AWE-2.5 — Primary and Secondary Ecological Succession
**Baseline HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Final HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (no commits, no resets)
**Pinned reference contract SHA:** `e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5` (unchanged)
**Overall verdict:** engineering **PASS**; live Minecraft **NOT EXERCISED**

---

## 1. What was run

| Artifact | Result |
|---|---|
| Full Gradle test suite | **1,065 tests, 0 failures, 0 errors, 0 skipped** (138 suites) |
| New AWE-2.5 unit suite (`SuccessionProcessTest`) | **17 / 17 PASS** |
| Updated persistence suite (`SuccessionStateTest`) | PASS (9-key contract) |
| AWE-2.5 reference harness (`runAwe25Validation`) | **PASS**, 10 experiments + 6 audits |
| Reference contract self-test (`verifyReference`) | **16 / 16 PASS** |
| AWE-2 process invariants re-run in harness (audit F) | **PASS** |
| AWE-2 manifest | 19 / 22 OK; 3 expected additive mismatches (not refreshed) |
| Frozen campaign manifests | closure 125/125; residuals 18/18; visual 98/99 (pre-existing untracked log mismatch) |

No Minecraft server was launched.

## 2. Evidence files and digests

All evidence is under `analysis/AWE25_VALIDATION/`.

| File | SHA-256 |
|---|---|
| `experiments.csv` | `54c0be3423b6cb945e41d3e246483d87307bf8186f8bab5bbcac85c7dc3255f6` |
| `trajectories.csv` | `cc869b5748a2d632540f464823942c7b86d1ef4c66bc3f0290821977a9274e77` |
| `audits.csv` | `c5777902cf63eda79f77798524604fc3025d57e9ac0334c195d280455dd010cb` |
| `scenarios.csv` | `962e4e7b19d3aac9a634a8912ee21a63c3578b4095a256f2c6da33aa66da6d93` |
| `parameters.csv` | `9888576f3f69fbc6f89530258d118dd945d3c65232b4df6dbd3721ea48f820b0` |
| `performance.csv` | `e9f06193961d28e6a56f81cc8181ef02e8b17f096f505b22df50112019cffc7d` |
| `SUMMARY.txt` | `8ee8e2ce9fe33b4222552351d81f25cdd87d48cdbba75963b189d4cde8791212` |

Each CSV has a matching `.sha256` file. The per-file digests were written by the harness from the
exact bytes it produced.

Reproduction:

```bash
./gradlew test --offline
./gradlew verifyReference --offline
./gradlew runAwe25Validation --offline   # rewrites AWE25 evidence + performance timings
```

Do **not** run `runAwe2Validation`: it would overwrite the frozen AWE-2 performance evidence.

## 3. S1–S10 results

All experiments invoke the production `EnvironmentalProcess` and `SuccessionProcess`. Unless stated,
the step is 1.0 s and the two processes are called in production order.

### S1 — Primary establishment

- **Initial state:** `P=G=Hs=V=0`, `N=0.50`, `L=0`, `S=0`.
- **Context / duration:** `fertile`; 600 s.
- **Final state:** `P=0.0183`, `G=0.0841`, `Hs=0.0362`, `V=0.7288`, `cover=0.8674`,
  `S=0.9951`.
- **Observation:** pioneer is `0.2296` after 60 s; cover is `0.2846` at 60 s. No player input is
  involved.
- **Criterion:** pioneer establishes from zero and cover develops.
- **Verdict: PASS.**

### S2 — Primary succession development

- **Initial state:** as S1.
- **Context / duration:** `fertile`; 2000 s.
- **Final state:** `L=0.2368`, `S=0.9960`, `C=0.4220`, `cover=0.8803`; cumulative decomposed
  `2.508`, recycled `1.379`, establishment `2.793`.
- **Observation:** litter and soil rise from zero, decomposition/recycling are active, complexity
  develops, and the community becomes tree-dominated through endogenous interactions.
- **Criterion:** organic matter, nutrients and structure evolve endogenously.
- **Verdict: PASS.**

### S3 — Secondary succession

- **Initial state:** `P=0.05`, `G=0.35`, `Hs=0.12`, `V=0.08`, `N=0.35`, `L=0.40`, `S=0.80`;
  disturbance `D=1.0`.
- **After pulse:** cover `0.333`, litter `0.490`, soil `0.359`; removed `0.267`.
- **Recovery:** to `cover ≥ 0.80` under `fertile`: legacy **123 s**, fresh matched site **181 s**,
  ratio **0.680**.
- **Criterion:** legacy recovery is distinct from primary and measurably faster.
- **Verdict: PASS.**

### S4 — Environmental differentiation

- **Initial state:** all cover 0, `N=0.50`, `L=0`, `S=0`; 2000 s per context.
- **Final composition:**

| Context | Cover | P | G | Hs | V | Soil | C |
|---|---:|---:|---:|---:|---:|---:|---:|
| fertile | 0.8803 | 0.0156 | 0.0165 | 0.0273 | 0.8209 | 0.9960 | 0.4220 |
| temperate | 0.7234 | 0.0331 | 0.6703 | 0.0152 | 0.0049 | 0.9869 | 0.1410 |
| barren | 0.0216 | 0.0156 | 0.0060 | 0.0002 | 0.00002 | 0.4075 | 0.0017 |
| desert | 0.0017 | 0.0016 | 0.0001 | 0.0000 | 0.0000 | 0.0837 | 0.00002 |
| mountain | 0.0813 | 0.0524 | 0.0222 | 0.0057 | 0.0012 | 0.6913 | 0.0067 |
| polar | 0.0717 | 0.0456 | 0.0191 | 0.0056 | 0.0015 | 0.6903 | 0.0065 |

- **Observation:** maximum pairwise composition L1 distance `2.137`. Fertile becomes woodland,
  temperate stays grassland, desert is effectively inactive, mountain/polar stay sparse.
- **Criterion:** contexts produce different establishment and community trajectories.
- **Verdict: PASS.**

### S5 — Competition and replacement

- **Initial state:** all cover 0, `N=0.50`; 2000 s in fertile and temperate.
- **Final:** fertile `V=0.8209 > G=0.0165`; temperate `G=0.6703 > V=0.0049`.
- **Pure transfer:** full-cover hostile site (`cover=1.0`, no headroom), one 0.5 s step:
  establishment `0.0`, replacement `0.0110`, cover before = after = `1.0`.
- **Criterion:** condition-dependent dominance plus cover-conserving replacement.
- **Verdict: PASS.**

### S6 — Resource limitation

- **Initial state:** all cover 0, `N ∈ {0.50, 0.02, 0.00}`, `L=0`, `S=0`; `fertile`; 300 s.
- **Final cover:** `0.8834` / `0.1160` / `0.0000`.
- **Observation:** establishment cost `0.210`; over 1000 s recycled `0.795`; nutrients remain
  positive (`0.184`). Richest establishment is about 7.6× the poor case.
- **Criterion:** establishment and growth respond to scarcity and recycling.
- **Verdict: PASS.**

### S7 — Disturbance response

- **Initial state:** `P=0.05`, `G=0.40`, `Hs=0.15`, `V=0.20`, `N=0.35`, `L=0.30`, `S=0.70`;
  `fertile`.

| `D` | Removed | Litter | Soil | Recovery to 0.80 (s) |
|---:|---:|---:|---:|---:|
| 0.10 | 0.0538 | 0.3538 | 0.6462 | 30 |
| 0.35 | 0.1689 | 0.4689 | 0.5290 | 68 |
| 0.70 | 0.2921 | 0.5921 | 0.3998 | 94 |
| 1.00 | 0.3709 | 0.6709 | 0.3145 | 107 |
| 2.00 | 0.5217 | 0.8217 | 0.1413 | 128 |

- **Retained versus reduced litter** (same cover, nutrients and `S=0.20`, `D=0.5`): initial
  `L=0.60` → litter `0.8265`, recovery **79 s**; initial `L=0.05` → litter `0.2765`, recovery
  **87 s**. The site that retains more organic matter recovers sooner.
- **Nutrient-limited:** `N=0.02`, `D=1.0` → **240 s** (vs 107 s).
- **Hostile context:** `D=1.0` then desert 600 s → cover `0.0126`.
- **Criterion:** recovery depends on severity, retained resources and context; monotone.
- **Verdict: PASS.**

### S8 — Long-term stability

- **Initial state:** all cover 0, `N=0.50`, `L=0`, `S=0`; `fertile`; 20,000 s.
- **Bounds:** cover `[0.0054, 0.8846]`, soil `[1.62e-05, 0.9962]`; tail (last 1000 s) max state
  delta `0.0`, soil delta `0.0`.
- **Barren control:** 20,000 s → cover `0.0174`, soil `0.3405`, still sparse and valid.
- **Criterion:** bounded, no numerical collapse or artificial oscillation.
- **Verdict: PASS.**

### S9 — Determinism and order independence

- Identical inputs, 2000 steps: max delta **0.0**.
- 32 chunks forward vs reverse for 500 steps: max delta **0.0**.
- **Criterion:** identical results regardless of processing order.
- **Verdict: PASS.**

### S10 — Persistence and integration

- Evolved `LocalEcologyState` → NBT write/read → compare: max delta **0.0**; 100 further steps on
  original and restored: max delta **0.0**; stage and tick fields preserved.
- Legacy migration: succession compound with `soil` removed loads with `S=0`, other fields intact.
- Empty compound: `S=0`, environment uninitialized.
- Serialized `LocalEcologyState`: 332 uncompressed bytes.
- **Criterion:** state survives serialization, resumes consistently, integrates with the lifecycle.
- **Verdict: PASS** for NBT/state logic; live world-save reload **NOT EXERCISED**.

## 4. Audits A–F

| Audit | Result | Verdict |
|---|---|---|
| **A** Zero-input / hostile controls | all-zero state + zero-suitability context: max absolute state or flux `0.0`; zero nutrients: cover `0.0`, soil `0.0` | **PASS** |
| **B** Primary/secondary distinction | same `E` and `L`, `S=0` vs `S=0.8`: tree at 300 s `0.2599` vs `0.7082`; disturbed legacy 96 s vs primary 126 s | **PASS** |
| **C** Time-step consistency | 30 s vs 60×0.5 s: max cover delta `1.47e-3`, max soil delta `2.29e-3`; 10 s and 5 s partitions smaller; 1e6 s clamped to 30 s | **PASS** |
| **D** Conservation/accounting | cover residual `7.77e-16`; nutrient residual `6.11e-16`; replacement residual `0.0`; disturbance cover residual `1.11e-16`; disturbance litter residual `0.0` | **PASS** |
| **E** Spatial determinism | initializer repeat delta `0.0`; spatial spread `0.5909`; forward/reverse processing delta `0.0` | **PASS** |
| **F** AWE-2 regression | zero fixed point `0.0`; growth `1.834`; max cover `0.7016`; stress mortality `1.055`; all fluxes finite/non-negative | **PASS** |

## 5. Unit and integration tests

| Suite | Tests | Result |
|---|---:|---|
| Full repository | 1,065 | 0 failures / 0 errors / 0 skipped |
| `com.utdmod.ecology.SuccessionProcessTest` | 17 | PASS |
| `com.utdmod.ecology.SuccessionStateTest` | existing + soil cases | PASS |
| Ecology + environment subset | 215 | PASS |

AWE-2 baseline was 1,048 tests; AWE-2.5 adds 17 test methods, for 1,065.

The 17 tests cover: primary establishment from zero, hostile arrest, no-organic/no-soil, zero
nutrients, legacy acceleration, disturbance retention/severity, condition-dependent competition,
replacement conservation, establishment nutrient cost and budget projection, bounds across contexts,
bit-exact determinism, order independence, local NBT round-trip, legacy migration, time-step
partitioning, and bounded no-ops for invalid inputs.

## 6. AWE-2 regression status

The AWE-2 process is unchanged. `EnvironmentalProcess`, `EnvironmentalScheduler`,
`EnvironmentalState` and `EnvironmentalContext` were not modified. Audit F re-runs the core AWE-2
invariants in-memory and passes. The full suite and reference self-test pass.

The AWE-2 manifest now reports 19/22 OK. The three mismatches are the expected additive AWE-2.5
changes:

- `build.gradle` — adds the `runAwe25Validation` task;
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` — adds `stepLocalEcology` and the
  combined call site;
- `src/main/java/com/utdmod/ecology/LocalEcologyState.java` — propagates `soilMaturity` through
  copy/load.

The AWE-2 manifest was **not** refreshed, so the frozen AWE-2 evidence and its original hashes remain
untouched. This is an intentional, documented state, not a silent failure.

## 7. Persistence and migration

| Case | Result |
|---|---|
| `SuccessionState` NBT round-trip with `soil` | exact |
| `LocalEcologyState` NBT round-trip after evolution | exact |
| Continued stepping after reload (100 steps) | exact |
| AWE-2-era succession compound without `soil` | loads, `soil=0`, other fields preserved |
| Empty compound | defaults, environment uninitialized |
| Copy / reset | soil included in copy; reset returns to 0 |

Live world-save compatibility is **NOT EXERCISED**.

## 8. Completion criteria (each reported separately)

| # | Criterion | Verdict | Basis |
|---:|---|---|---|
| 1 | Primary establishment in production code | **PASS** | `SuccessionProcess.step` + S1 |
| 2 | Secondary succession in production code | **PASS** | retained-state model + S3 |
| 3 | Ecological history distinguishes pathways | **PASS** | S3, audit B |
| 4 | Competition implemented and numerically validated | **PASS** | S5, S4 |
| 5 | Replacement implemented and numerically validated | **PASS** | S5, audit D |
| 6 | Disturbance response implemented | **PASS** | S7, disturbance doc |
| 7 | Resource accounting consistent with AWE-2 | **PASS** | audit D, S6 |
| 8 | Existing cover and state bounds preserved | **PASS** | S8, unit bounds test |
| 9 | Environmental context produces differentiated trajectories | **PASS** | S4 |
| 10 | Determinism demonstrated | **PASS** | S9 |
| 11 | Processing-order independence demonstrated | **PASS** | S9, audit E |
| 12 | Persistence and legacy migration tested | **PASS** (NBT/unit); live reload **NOT EXERCISED** | S10 |
| 13 | Region lifecycle integration demonstrated | **PASS** (logic/unit); live invocation **NOT EXERCISED** | `stepLocalEcology`, integration tests |
| 14 | S1–S10 evidence-backed verdicts | **PASS** | §3 |
| 15 | AWE-2 regressions pass | **PASS** | 1,065 tests, reference 16/16, audit F; 3 expected manifest mismatches |
| 16 | Performance measured and documented | **PASS** (headless) | `AWE25_PERFORMANCE_REPORT.md` |
| 17 | All required deliverables exist | **PASS** | six documents + evidence + manifest |
| 18 | Manifest verification succeeds | **PASS** | `analysis/AWE25_MANIFEST.sha256` |
| 19 | Git state and frozen evidence preserved | **PASS** | no commit/reset/clean; frozen contents untouched; see caveat |

## 9. Incomplete, failed or inconclusive items

| Item | Status |
|---|---|
| Live Minecraft execution, gameplay effects, TPS/MSPT | **NOT EXERCISED** |
| Live world-save reload after a real server session | **NOT EXERCISED** |
| AWE-3 substrate coupling (`G_endo`, `FieldDerivative`) | **NOT IMPLEMENTED** (out of scope) |
| AWE-4 spatial transport | **NOT IMPLEMENTED** |
| AWE-5 actuator/block effects | **NOT IMPLEMENTED** |
| AWE-6 dormant catch-up | **NOT IMPLEMENTED** |
| AWE-7 full integrated validation | **NOT IMPLEMENTED** (succession S1–S10 now exist) |
| AWE-8 pre-gameplay performance gate | **NOT IMPLEMENTED** (headless numbers only) |
| AWE-2 manifest 3 expected mismatches | **FAIL** by design, documented; not refreshed |
| Visual campaign `tools/logs/latest.log` manifest entry | pre-existing **FAIL**; file untracked, mtime 2026-11-18 09:45, not modified by AWE-2.5 |
| Formal one-at-a-time parameter sensitivity sweep | **NOT EXERCISED** (time-step/context/severity sensitivity reported) |

## 10. Final verdict

**AWE-2.5 is COMPLETE (engineering)** on the evidence above. All 19 criteria are satisfied at the
engineering level, with live gameplay explicitly **NOT EXERCISED**. This report does not claim that
a Minecraft world will show succession; it claims that the production process is implemented,
integrated, persistent, bounded, deterministic, and numerically validated against the required
properties.
