# PHASE 6 FINAL REPORT

**Project:** UTD — Substrate X Theory of Information Gravity (Minecraft 1.20.4 / Fabric)
**Phase:** 6 — evidence-backed defect extraction, prioritised correction, regression and parity
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged)
**Date:** 2026-11-15

---

## 1. Executive summary

Phase 6 reconciled Phases 1–5 with live-runtime evidence, produced a classified issue register,
implemented five justified corrections, corrected two experiments, and re-verified the production
contract.

**No P0 defect was found.** Five P1 issues were implemented and three regression tests added. Seven
P2 items are documented; four are explicitly blocked on authorization (gameplay tuning, live
runtime, forestry attribution, ecology activation). No production equation, coefficient, default,
threshold or gameplay magnitude was changed.

**Minecraft was not launched.** No CLASS D mutation occurred. No ecology manager was activated.

---

## 2. Baseline and scope discipline

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Porcelain entries at start | 251 |
| Porcelain entries at close | 256 |
| `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` (unchanged) |
| Old contract manifest | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (preserved) |
| New contract manifest | `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99` |
| Contract entries | 30 |

The 251 → 256 raw porcelain change includes three new test files; Phase 6 reports, fixtures, runs and the contract copy live inside the already-untracked `simulation_lab/reference/` tree and do not add separate entries. The residual count includes test-run byproducts and was not individually attributed. No pre-existing user change was reset, cleaned, stashed, checked out, deleted or staged, and no production-source file outside the documented change set was edited. No commit was made. Historical Phase 1–5 reports, raw records, simulators, fixtures and scripts were not edited.

---

## 3. Evidence base

- **CLASS A:** 16 new corrected reference trajectories (5 F04 + 11 F01) plus 2 determinism repeats,
  all with production defaults and class isolation.
- **LIVE:** historical session `2026-11-12T18-22-32` — 8,995 perturbations (7,936 movement / 760
  mining / 299 forestry), 76 crystallisation records / 186 blocks, 19 successful path wears, 75,677
  path evaluations with 0 eligible, max `S=0.5`, stability timer 0, max `D=0.015253`, max
  `A=0.272052`, max corridor strength `3.288e-07`.
- **SOURCE:** direct read-site tracing for every disputed mechanism, including the inert parameter
  cluster.
- **UNIT:** 3 new regression classes (7 tests).

Evidence classes were never merged in an argument. Live evidence explains what happened; CLASS A
explains what the equations can do; source explains why.

---

## 4. Issue register and dispositions

| ID | Issue | Class | Priority | Disposition |
|---|---|---|---|---|
| P1-1 | Ephemeral region identity reused for lifecycle/ecology/player state | `IMPLEMENTATION_DEFECT` | P1 | **Implemented** — additive stable `identityId` |
| P1-2 | Memory config keys disconnected from live equation | `PARAMETER_CONNECTIVITY_DEFECT` | P1 | **Implemented** — mapping added, defaults identical |
| P1-3 | Actuator telemetry double-counts invocations/successes | `IMPLEMENTATION_DEFECT` | P1 | **Implemented** — chunk decisions no longer count |
| P1-4 | Provenance exports ignore embedded manifest | `IMPLEMENTATION_DEFECT` | P1 | **Implemented** — manifest fallback |
| P1-5 | Cover-sheet labels report final snapshot as session aggregate | `IMPLEMENTATION_DEFECT` | P1 | **Implemented** — cumulative/active/peak/mean separated |
| P2-1 | Inert legacy parameter cluster | `OBSOLETE_OR_REDUNDANT_CONFIGURATION` | P2 | Documented in `analysis/FACTOR_READ_SITES.md`; not removed or wired |
| P2-2 | Elevated S not reachable under realistic live input | `GAMEPLAY_TUNING_CANDIDATE` + `INSUFFICIENT_RUNTIME_EVIDENCE` | P2 | No production change; runtime test designed |
| P2-3 | F04 depth "overshoot" / mis-sized arms | `EXPECTED_BEHAVIOUR` + `EXPERIMENT_DESIGN_DEFECT` | P2 | Experiment corrected to 3×3; no equation change |
| P2-4 | Persisted-unloaded ring freezes boundary state | `BOUNDARY_CONDITION_DESIGN` | P2 | Documented; parity fixtures cited |
| P2-5 | Equilibrium drift / no demonstrated bistability / recovery | `UNRESOLVED_DESIGN_DECISION` + `EXPECTED_BEHAVIOUR` | P2 | Open; no bistability introduced |
| P2-6 | Path eligibility failed at historical movement distribution | `GAMEPLAY_TUNING_CANDIDATE` + `INSUFFICIENT_RUNTIME_EVIDENCE` | P2 | No threshold change; live procedure designed |
| P2-7 | Forestry attribution indeterminate | `INSUFFICIENT_RUNTIME_EVIDENCE` | P2 | Open; isolated segment planned |
| P2-8 | Region ecology activation boundary | `UNRESOLVED_DESIGN_DECISION` | P2 | No activation |

Full rationale, read paths and verification obligations are in `PHASE_6_ISSUE_REGISTER.md` and
`PHASE_6_PRIORITY_MATRIX.md`.

---

## 5. Implemented corrections

1. **Stable region identity (P1-1).** `Region` gains additive `identityId`; `RegionManager` allocates
   a monotonic identity, inherits it from the best-overlap predecessor, keys lifecycle diagnostics on
   it, and counts cumulative formations. `TensionServerTick` and `RegionEcologyManager` key on it.
   Telemetry adds `region_identity` while retaining `region_id`. The ephemeral `id` 1..N contract is
   untouched, so `RegionParityHarness` still enforces it.

2. **Memory config connectivity (P1-2).** `applyConfigOverrides` now maps
   `substrateMemoryGain → memoryFormationGain` and `substrateMemoryDecay → memoryDecayRate`. Defaults
   are identical (`0.02` / `0.0002`), so this is behaviour-neutral at defaults. Legacy inert mappings
   are retained and documented.

3. **Actuator accounting (P1-3).** Chunk-scoped `logActuatorDecision` no longer increments
   invocation/success/failure/timing; the registry invocation remains the single owner. World-scoped
   decisions keep accounting because they replace an invocation record. This explains the historical
   76 records → 152 successes.

4. **Provenance fallback (P1-4).** `git_commit` / `utd_version` resolve system property → embedded
   `utd_build_provenance.properties` → fallback in `run_start`, `build.txt` and `manifest.txt`.

5. **Cover-sheet semantics (P1-5).** Distinguishes cumulative regions formed, active at end, session
   peaks and final-snapshot mean. Session peaks are sampled at field-summary cadence and reset per
   session.

No public API was removed. `Region.id`, `region_id`, config keys and legacy constructors remain.

---

## 6. Corrected experiments (no production change)

### 6.1 F04 — pre-registered 3×3 geometry

Phase 5 executed four arms as 1×1 although the binding pre-registration specified 3×3. Phase 6
re-ran the correct geometry:

| Arm | max D | D / dynamic capacity | final D |
|---|---|---|---|
| `P6_growth_long_3x3` | 0.016396 | 0.0077 | 0.007132 |
| `P6_growth_continuous_3x3` | 0.011009 | 0.0055 | 0.003513 |
| `P6_saturation_strong_3x3` | 0.011009 | 0.0055 | 0.003513 |
| `P6_custom_0p042_3x3` | 0.011205 | 0.0056 | 0.003571 |
| `P6_erosion_long_3x3` (240k ticks) | 1.900000 (initial) | 0.9500 | 0.005985 |

- The 1×1 `D=2.042594` result is not a production saturation defect: `depthMaximum=2.0` is the base
  of a dynamic capacity `2.0 + M/(1+M)`, while the state clamp is `v2ClampMax=4.0`. Existing depth is
  never clamped downward.
- Erosion fit: 48,001 points, half-life **1443.97 s**, `r² = 1.000000000`.
- Conclusion: `EXPECTED_BEHAVIOUR`; the Phase 5 failure was an experiment-design/geometry and
  criterion-wording issue.

### 6.2 F01 — realistic live-like schedules

| Arm group | max S | max timer | Result |
|---|---|---|---|
| walk / mining / forestry / mixed, cell-local and all-cell | 0.5 | 0 s | No live-like arm raised S |
| `P6_stable_band_math` (single cell) | 0.5 | 0 s | Depth gate fails (`D=0.0121`) |
| `P6_stable_band_all_cells` | **0.991889** | **2914.25 s** | Gate mathematically reachable |

Conclusion: the S gate is not broken; ordinary historical activity never satisfied it. This is a
`GAMEPLAY_TUNING_CANDIDATE`, not a code defect. No threshold was changed.

---

## 7. Regression and parity results

| Check | Result |
|---|---|
| `./gradlew test --offline -q` | 91 classes / **622 tests** / 0 failures / 0 errors / 0 skipped |
| `verifyPhase3Regions` | 13 fixtures / 441 comparisons / 0 failures |
| `verifyPhase3Paths` | 16 fixtures / 631 comparisons / 0 failures |
| `verifyPhase3Actuators` | 4 fixtures / 71 comparisons / 0 failures |
| `verifyReference` | 16/16 |
| `verifyPhase2Arithmetic` | 14/14 |
| `verifyProductionParity` | 28/28, max relative error ≤ `8.2e-15` |
| Determinism | Repeat trajectories byte-identical (`753da76c…`, `720d40ad…`) |
| Contract | `CONTRACT OK entries=30` with new manifest |

Expected output differences (telemetry/provenance/labels) are documented in
`PHASE_6_REGRESSION_REPORT.md` §4.2. No trajectory-level field difference was observed.

---

## 8. Fidelity statement

- Field dynamics (A/M/D/B/S, transport, stencil, baseline, clamps): **EXACT**, unchanged.
- Region formation/lifecycle: **PARTIAL** — identity semantics improved and unit/parity tested, but
  live cross-refresh composition not executed.
- Path decisions, actuator decisions, orchestration, measurement: **PARTIAL**.
- Live event dispatch, save I/O, world mutation, ecology activation: **MISSING**.
- Production telemetry: **PARTIAL** implementation / **MISSING** live artifact.
- Config→parameter connectivity: **PARTIAL** (source + unit; live effect unobserved).

No mechanism was upgraded to EXACT on the basis of source presence or a passing decision function.

See `PHASE_6_FIDELITY_UPDATE.md`.

---

## 9. Runtime validation status

`PHASE_6_RUNTIME_VALIDATION_PLAN.md` specifies procedures for:

1. region identity across refresh (§2),
2. actuator accounting (§3),
3. provenance exports (§4),
4. cover-sheet semantics (§5),
5. optional Memory tuning observability (§6),
6. live S reachability (§7),
7. live path eligibility and mutation (§8),
8. forestry attribution (§9),
9. ecology activation (§10 — blocked).

**None were executed.** They require explicit authorization to launch Minecraft. The plan separates
eligibility from world mutation and requires block-diff evidence for any mutation claim.

---

## 10. Open design decisions and recommendations

| Decision | Recommendation | Blocking condition |
|---|---|---|
| Should ordinary play reach elevated S? | Keep defaults; run an authorized live activity campaign first | Gameplay tuning authorization |
| Should path threshold change? | Keep `1e-6`; test sustained asymmetric movement live before any change | Live authorization |
| Remove inert legacy parameters? | Do not remove yet; document and plan a config migration | Migration policy |
| Introduce hysteresis/bistability? | Do not; no bistability was demonstrated | Design decision + evidence |
| Activate region ecology? | Do not; registration remains disabled | Explicit ecology authorization |
| Long-horizon drift | Plan ≥10,000 s multi-cell study | Experimental budget |

---

## 11. Close-out state

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Porcelain entries | **256** (raw; three new test files are the only deliberate new entries outside the untracked reference tree; see §2 note) |
| `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest SHA-256 | `60e71da50148e3ed6faf26e2716890551d7d0d1d542c03deac5f355829a32d99` |
| Contract entries | 30 |
| Production defaults | unchanged |
| Equation coefficients | unchanged |
| Minecraft launched | **no** |
| Ecology activated | **no** |
| CLASS D run | **no** |
| Commit made | **no** |
| Graduation / historical artifacts altered | **no** |

**Deliverables:** ten reports in `simulation_lab/reference/phase6/`, plus fixtures, 18 trajectories,
analysis tables, a preserved pre-Phase-6 contract, and an explicit contract-update record.

---

## 12. Final verdict

Phase 6 successfully separated evidence-backed implementation defects from experiment-design
mistakes and gameplay-tuning questions. It corrected the former, re-ran the latter, and left
production gameplay untouched where the evidence did not justify change.

**Production corrections: complete and regression-clean.**
**Live-runtime confirmation: pending explicit authorization.**
**Gameplay tuning: recommendation only, no defaults changed.**
