# AWE-2 — Validation Report

**Repository:** `/home/lenovo/Git/new_world`
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (all AWE work uncommitted on top)
**Date:** 2026-11-18
**Stage:** AWE-2, bounded environmental processes and resource turnover.
**Harness:** production classes driven headlessly by
`simulation_lab/reference/java/com/utdmod/reference/environment/Awe2Evidence.java`
(Gradle task `runAwe2Validation`). No Minecraft runtime is started.
**Evidence directory:** `analysis/AWE2_VALIDATION/`

---

## 1. Evidence artifacts and digests

| Artifact | SHA-256 |
|---|---|
| `experiments.csv` | `57080e44068d7e3b23aff5236f73e4b28a2e44e82cd84a27da7e26ab6171d05e` |
| `trajectories.csv` | `c83a8c44103fe3aebaf1a58419688eec242ddc6a237c3a9592746f8fc8950e05` |
| `performance.csv` | `80ec58f79f9b26e05daed3efe206dba5a260419b082e0107292c749f51a24298` |
| `SUMMARY.txt` | `201833e5ec145ea577c41e23af092b392eeade432f4021cce7152ffee2806377` |

`experiments.csv` has 60 data rows, `trajectories.csv` has 41. `SUMMARY.txt` reports
`result=PASS` with all 16 checks `PASS`.

All experiments call the **production** `EnvironmentalProcess.step(...)` and
`EnvironmentalScheduler`. There is no second mathematical implementation used only for tests.

---

## 2. Test commands executed

```
./gradlew runAwe2Validation --offline --console=plain
./gradlew cleanTest test verifyReference --offline --console=plain
```

---

## 3. Regression totals (E15)

Parsed from `build/test-results/test/*.xml` after `cleanTest test verifyReference`:

| Metric | Value |
|---|---:|
| Test result files | 137 |
| Tests | **1048** |
| Failures | **0** |
| Errors | **0** |
| Skipped | **0** |

Reference contract (`verifyReference`):

| Check | Result |
|---|---|
| `contract.accept` | PASS |
| `contract.reject_on_mismatch` | PASS |
| 14 further contract checks | PASS |
| `no_production_source_modification` | PASS |
| `SELF-TEST SUMMARY` | **passed=16 failed=0** |

AWE-2-specific test classes:

| Test class | Tests | Result |
|---|---:|---|
| `EnvironmentalProcessTest` | 16 | PASS |
| `EnvironmentalSchedulerTest` | 6 | PASS |
| `RegionEcologyEnvironmentStepTest` | 3 | PASS |
| `LocalEcologyStateEnvironmentTest` (incl. env-tick persistence) | +1 | PASS |

No existing test was weakened or deleted. The one pre-existing AWE-1 test file that gained a case
(`LocalEcologyStateEnvironmentTest`) only **added** a persistence assertion for the new
`environmentLastStepTick` field.

---

## 4. Experiment results

Legend: **PASS** = demonstrated by the production model with quantitative evidence; **NOT EXERCISED**
= requires a live Minecraft server, which was not launched.

### E1 — Zero-process control

Configuration: `E = (0,0,0,0,0,0)`, barren context, `Δt = 1 s`, 10 000 steps.

| Metric | Value |
|---|---:|
| max absolute state-or-flux | `0.0` |

All fluxes and all state components remain exactly zero. The empty state is an exact fixed point,
not a numerically small drift. **Verdict: PASS.**

### E2 — Suitable environmental growth

Configuration: `P=0.10, G=0.15, Hs=0.05, V=0.05, N=0.70, L=0.10`, fertile, `0.5 s` steps, 1 000 s.

| Metric | Value |
|---|---:|
| total growth | `1.8344160328023877` |
| cover start | `0.35` |
| cover final | `0.7016077693176165` |
| cover max | `0.7016077693176165` |

Growth is positive, monotone-bounded, and never exceeds `1.0`. Trajectory in `trajectories.csv`
(E2 rows) shows grass expanding while pioneer declines as nutrient drawdown proceeds.
**Verdict: PASS.**

### E3 — Environmental stress

Configuration: same start as E2 but `N=0.30`, barren context, 1 000 s.

| Metric | Value |
|---|---:|
| total growth | `0.06363020578322276` |
| total mortality | `0.4080285090508466` |
| cover final | `0.00560169673238` |

Barren growth is ~3.5% of the fertile E2 growth while mortality dominates, driving cover toward
zero. This is the documented stress response, not an arbitrary kill term. **Verdict: PASS.**

### E4 — Nutrient limitation

Configuration: two otherwise identical states, `N=0.90` vs `N=0.05`, fertile, `Δt = 5 s`.

| Metric | Value |
|---|---:|
| growth (N=0.90) | `0.008926696553750724` |
| growth (N=0.05) | `0.00259529862995762` |
| ratio | `3.43956431476` |

Nutrient availability produces a >3.4× growth difference through the Monod-type `nSat` factor and
the nutrient projection. **Verdict: PASS.**

### E5 — Organic matter production

Configuration: `P=0.20, G=0.20, Hs=0.10, V=0.05, N=0.40, L=0.0`, barren, `Δt = 1 s`.

| Metric | Value |
|---|---:|
| cover removed | `0.00304096582344` |
| mortality flux | `0.00304096582344` |
| litter input | `0.00304096582344` |
| litter balance (L + decomposed + overflow) | `0.00304096582344` |

Exact 1:1 transfer with closed balance. **Verdict: PASS.**

### E6 — Decomposition

Configuration: `L=0.80, N=0.20`, zero vegetation, fertile vs barren, `Δt = 20 s`.

| Metric | Value |
|---|---:|
| decomposed (fertile) | `0.07978948886719088` |
| decomposed (barren) | `0.05063561238642181` |
| litter after (fertile) | `0.720210511133` |
| litter after (barren) | `0.749364387614` |

Fertile decomposition is ~57.6% higher than barren, and each `L_after = 0.80 − decomposed` exactly.
**Verdict: PASS.**

### E7 — Nutrient recycling

Configuration: `L=0.90, N=0.05`, zero vegetation, fertile, 200 s then 4 000 s more.

| Metric | Value |
|---|---:|
| recycled over first 200 s | `0.321898877927` |
| N start | `0.0500` |
| N maximum | `0.3013912490443469` |
| N final (4 400 s) | `0.000190888939847` |
| litter final | `2.35413235414e-10` |

Recycling raises `N` to a bounded peak, then leaching returns it toward zero once the litter source
is exhausted. Repeated cycling cannot create unlimited nutrients. **Verdict: PASS.**

### E8 — Environmental equilibrium

Configuration: `P=0.10, G=0.15, Hs=0.05, V=0.05, N=0.70, L=0.10`, fertile, 15 500 s, then a
500 s measurement window.

| Metric | Value |
|---|---:|
| cover late span | `4.14780985070e-06` |
| nutrient late span | `6.01170506720e-06` |
| litter late span | `3.89518916849e-06` |
| cover equilibrium | `0.740126747107` |
| nutrient equilibrium | `0.277821500335` |
| litter equilibrium | `0.352580832166` |

Biomass, nutrients and litter settle to a bounded interior equilibrium with sub-`1e-5` oscillation.
The equilibrium is not the same for all contexts (see E9). **Verdict: PASS.**

### E9 — Context differentiation

Configuration: six contexts from the identical initial state `P=0.10, G=0.15, Hs=0.05, V=0.05,
N=0.60, L=0.10`, 1 000 s.

| Context | cover | nutrients | litter |
|---|---:|---:|---:|
| fertile | `0.686844136475565` | `0.222926868713` | `0.313785481638` |
| temperate | `0.475450757920` | `0.220212724321` | `0.287964089185` |
| barren | `0.008232103837734282` | `0.167715338712` | `0.0528136990929` |
| desert | `0.003250415751433593` | `0.158925959357` | `0.0784092414386` |
| mountain | `0.0165521935465` | `0.174456131371` | `0.0561937619520` |
| polar | `0.0131770521414` | `0.171813390059` | `0.0708479125758` |

All six trajectories are pairwise distinct; `fertile > barren > desert` on cover. Environmental
context, not a scripted sequence, produces the differentiation. **Verdict: PASS.**

### E10 — Determinism

Configuration: two identical states, temperate, 4 000 steps of `0.5 s`.

| Metric | Value |
|---|---|
| state digest (both) | `18a7064518838d52dba86d9eb3dcd28b6eca4785557548e25cc684738d491ebc` |

Bit-identical output. **Verdict: PASS.**

### E11 — Processing-order independence

Configuration: 32 distinct states, 400 steps of `0.5 s`, evaluated forward and reverse order.

| Metric | Value |
|---|---:|
| max absolute difference | `0.0` |

Identical results regardless of processing order. There is no global mutable state and no spatial
coupling in AWE-2. **Verdict: PASS.**

### E12 — Bounds and resource accounting

Configuration: Cartesian sweep of cover/nutrient/litter start values × 6 contexts, 100 steps of
`0.75 s` each.

| Metric | Value |
|---|---:|
| states tested | `3750` |
| process steps | `375000` |
| max cover violation (`Σcover − 1`) | `0.0` |

All fluxes finite and non-negative; every state valid (`isValid()`); no cover-invariant violation.
**Verdict: PASS.**

### E13 — Persistence

Configuration: evolved state after 1 000 steps → NBT round trip → both stepped 10 s further.

| Metric | Value |
|---|---:|
| round trip exact | `1` |
| continued steps identical | `1` |
| legacy AWE-1/empty NBT remains readable and uninitialized | `1` |

All seven environmental variables survive serialization exactly. A compound without AWE keys decodes
to an uninitialized state rather than throwing, preserving legacy saves.
**Verdict: PASS** (headless NBT path). Live world-save reload **NOT EXERCISED**.

### E14 — Lifecycle integration

Configuration: cadence logic exercised directly; production call seam exercised through
`RegionEcologyManager.stepLocalEnvironment` guards.

| Check | Result |
|---|---|
| minimum interval (20 ticks / 1 s) enforced | PASS |
| same-tick double step prevented | PASS |
| elapsed time capped at 30 s | PASS |
| null world / uninitialized state is a no-op | PASS (`RegionEcologyEnvironmentStepTest`) |
| unloaded context defers without advancing tick | PASS (guard test) |
| live region invocation inside a running server | **NOT EXERCISED** |

The production wiring calls `stepLocalEnvironment` once per selected chunk in the existing region
step, consumes the AWE-1 seed, never reseeds and never force-loads. The logic is verified headlessly;
actual invocation on a running server was not observed because no Minecraft server was launched.
**Verdict: PASS (engineering logic), live invocation NOT EXERCISED.**

### E15 — Regression

| Check | Result |
|---|---|
| full test suite | `1048 / 0 failures / 0 errors / 0 skipped` |
| reference contract | `16 / 16 PASS` |
| `no_production_source_modification` | PASS |
| pinned contract hash unchanged | `e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5` |

**Verdict: PASS.**

---

## 5. Failed tests and issues encountered

1. **One intermediate JUnit failure, corrected as a test error.** The first version of
   `EnvironmentalProcessTest.e7DecompositionRecyclesNutrientsWithoutUnboundedGrowth` asserted that
   *final* `N` after 4 000 steps was greater than the initial `N`. That is wrong: once the litter
   pool empties, continued leaching drives `N` down. The model was behaving correctly; the assertion
   was measuring the wrong quantity. It was replaced with a check on the *maximum* `N` reached during
   recycling (replenishment) plus a long-run boundedness check. This is disclosed because the
   experiment harness (`Awe2Evidence.e7`) already used the correct max-based check.
2. **No failing experiment remains.** Final `runAwe2Validation` reports `result=PASS`, 16/16 checks.
3. **`errorprone`/deprecation warnings** during compilation are pre-existing and unrelated.

No unresolved functional defect is known within AWE-2 scope.

---

## 6. Engineering vs live verdicts

| Dimension | Verdict |
|---|---|
| Environmental process implementation | **PASS** (engineering) |
| Bound / accounting correctness | **PASS** (engineering) |
| Determinism / order independence | **PASS** (engineering) |
| Persistence (NBT) | **PASS** (engineering) |
| Lifecycle cadence logic | **PASS** (engineering logic) |
| Live server invocation / gameplay effect | **NOT EXERCISED** |
| Block-level visible change in a world | **NOT IMPLEMENTED** (AWE-5) |
| Succession / competition / replacement | **NOT IMPLEMENTED** (AWE-2.5) |
| Substrate coupling / `G_endo` | **NOT IMPLEMENTED** (AWE-3) |
| Dormant catch-up beyond 30 s | **NOT IMPLEMENTED** (AWE-6) |

No gameplay claim is made. A passing test suite, counter or equation is not gameplay evidence.

---

## 7. Reproduction

```
cd /home/lenovo/Git/new_world
./gradlew runAwe2Validation --offline --console=plain   # writes analysis/AWE2_VALIDATION/
sha256sum -c analysis/AWE2_VALIDATION/experiments.sha256 \
             analysis/AWE2_VALIDATION/trajectories.sha256 \
             analysis/AWE2_VALIDATION/performance.sha256
./gradlew cleanTest test verifyReference --offline --console=plain
```

Expected: `result=PASS`, 16/16 evidence checks, 1048 tests with 0 failures, reference 16/16.
