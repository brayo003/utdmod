# PHASE 6 BASELINE

**Project:** UTD — Substrate X Theory of Information Gravity / Minecraft Fabric
**Target:** Minecraft 1.20.4 / Fabric
**Branch:** `main`
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Baseline date:** 2026-11-15
**Repository:** `/home/lenovo/Git/new_world`

---

## 1. Repository state at Phase 6 start

| Item | Observed | Historical reference | Match |
|---|---|---|---|
| Branch | `main` | `main` | yes |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `6a997755b235f5bd84590bc8d583b8cd8560973e` | yes |
| Porcelain entries | **251** | 251 | yes |
| Root `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` | same | yes |
| Contract entries | 30 | 30 | yes |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` | same | yes |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` | same | yes |
| JDK | 17.0.17 | — | — |
| Gradle mode | `--offline` | — | — |

The pre-existing working tree contains **user changes and untracked work** (deletions of old
top-level reports, modified analysis data, modified production/reference files, Phase 1–5
artifacts). Phase 6 did not reset, clean, restore, stash or check out any of it. No `git add -A`
and no commit was made.

### 1.1 Scope discipline

Phase 6 touched only files required by the corrections below. Pre-existing modifications to other
files (`UTDMod.java`, `TensionEvents.java`, harness sources, several tests, etc.) were **not**
edited by Phase 6; they remain exactly as found.

Files modified by Phase 6:

- `src/main/java/com/utdmod/core/Region.java`
- `src/main/java/com/utdmod/core/RegionManager.java`
- `src/main/java/com/utdmod/core/TensionServerTick.java`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`
- `src/main/java/com/utdmod/experiment/ExperimentLogger.java`
- `src/main/java/com/utdmod/tension/ParameterSet.java`
- `simulation_lab/reference/contract/source_hashes.txt` (explicit, documented refresh)
- `simulation_lab/reference/java/com/utdmod/reference/region/RegionProductionOracle.java`
  (test-oracle reset of the new static identity counter)

Files created by Phase 6:

- `src/test/java/com/utdmod/core/RegionIdentityTest.java`
- `src/test/java/com/utdmod/experiment/ExperimentLoggerAccountingTest.java`
- `src/test/java/com/utdmod/tension/ParameterConnectivityTest.java`
- `simulation_lab/reference/phase6/**` (this report set, fixtures, runs, analysis)

No production equation, default, threshold or gameplay magnitude was changed.

---

## 2. Baseline verification before edits

`./gradlew test --offline -q` passed at the Phase 6 start (exit 0). This is the regression anchor
against which post-change results are compared.

Reference checks from earlier phases were already green at the pinned contract:

- `verifyReference`: 16/16 self-tests.
- `verifyPhase2Arithmetic`: 14/14.
- `verifyProductionParity`: 28/28 fixtures.
- `verifyPhase3Regions`: 13 fixtures / 441 comparisons / 0 failures.
- `verifyPhase3Paths`: 16 fixtures / 631 comparisons / 0 failures.
- `verifyPhase3Actuators`: 4 fixtures / 71 comparisons / 0 failures.

The equation contract (30 curated source files) was unchanged at start.

---

## 3. Evidence corpus available at start

### 3.1 Phase 5 reports (read in full)

`simulation_lab/reference/phase5/` — all 16 top-level deliverables plus `analysis/`,
`reports/`, `verification/`, `manifests/`, `runs/`.

Key verdicts carried into Phase 6:

| Family | Phase 5 verdict | Phase 6 use |
|---|---|---|
| F01 | PASS 10/10 for 1×1 and all-cell symmetric 3×3; centre-only 3×3 loses depth | Distinguish mathematical vs live reachability |
| F04 | CONDITIONALLY_SUPPORTED; four arms executed 1×1 instead of pre-registered 3×3; G1 literal fail is criterion wording | Re-run pre-registered 3×3 geometry |
| F05 | Frozen persisted ring is a boundary effect; ring gap `4.764e-05`; not a simulator defect | Classify as boundary-condition design |
| F11 | SUPPORTED equilibrium; slow drift at finite horizon | Defer longer-horizon question |
| F12 | NOT_SUPPORTED for bistability; residual explained by depth half-life | Do not introduce bistability |
| F13 | SUPPORTED recovery; half-lives coherent | Use as expected behaviour |
| F14 | Three active factors supported; `v2ActivationDecay` inert; `FACTOR_READ_SITES.md` missing | Resolve parameter integrity and documentation |

### 3.2 Live Minecraft evidence

`validation/UTD_DYNAMICAL_VALIDATION_01*` (session `2026-11-12T18-22-32`):

| Claim | Verified value | Source |
|---|---|---|
| Total perturbations | 8,995 | `perturbations.jsonl`, `summary.json` |
| MOVEMENT / MINING / FORESTRY | 7,936 / 760 / 299 | same |
| Crystallisation placement records | 76 | `crystallisation.jsonl` |
| Blocks placed | 186 | `placement.blocks_placed` sum |
| Successful path-wear records | 19 | `wear_succeeded.jsonl` |
| Phase 6 grass-wear evaluations | 75,677 | `reconciliation/phase6_grass_wear_evaluations.jsonl` |
| Phase 6 eligible path evaluations | **0** | same |
| Live max `A` | 0.272052 | full `semantic.jsonl` audit |
| Live max `S` | 0.5 (neutral; never above) | `STRUCTURAL_RESISTANCE_RECONSTRUCTION.jsonl` |
| Live stability timer | 0 s (all 29,720 records) | same |
| Live max `D` | 0.015253 | same |
| Live max path `corridorStrength` | 3.288e-07 | Phase 6 grass-wear evaluations |
| Live max `roadFormationTendency` | 0.001541 | same |

Live evidence is kept separate from CLASS A reference evidence throughout.

### 3.3 Production source

Traced direct call paths for every finding; see `PHASE_6_EVIDENCE_INDEX.md`.

---

## 4. Phase 6 close-out baseline

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged) |
| Root `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` (unchanged) |
| Old contract manifest | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (preserved at `baseline/source_hashes_before_phase6.txt`) |
| New contract manifest | `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99` |
| Contract entries | 30 |
| Porcelain entries at close | 256 (raw count; three new test files are the only deliberate new entries outside the untracked reference tree; see §4 note) |
| Production defaults | unchanged |
| Equation coefficients | unchanged |
| Minecraft launched | **no** |
| Ecology activated | **no** |
| CLASS D run | **no** |

Phase 6 added three new test files. Its reports, fixtures, runs and contract copy live inside the
already-untracked `simulation_lab/reference/` tree, so they do not add separate porcelain entries.
No pre-existing user entry was deliberately altered or deleted. A small residual change in the raw
porcelain count (251 → 256) includes test-run byproducts and was not individually attributed; it is
not a production-source change. See `analysis/P6_CLOSE_OUT_STATE.txt` for the recorded close-out.
