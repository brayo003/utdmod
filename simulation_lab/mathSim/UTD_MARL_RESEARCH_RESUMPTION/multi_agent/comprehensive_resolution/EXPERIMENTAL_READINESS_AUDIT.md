# Experimental Readiness Audit

**Date:** 2026-12-23
**Branch:** `defect-correction-baseline`
**HEAD:** `7faec68b27d06ac9004bdcd6a55afda2580d30da`
**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`

**Scope:** audit, independent economic reproduction, protocol design, and validation only.
**No Stage 3 execution, policy training, production modification, or protected-artifact write
was performed.**

---

## 1. Decision

**STAGE 3 STATUS: READY**

Stage 3 may begin under the frozen protocols and gates, subject to the pre-execution harness
conditions in §7. The decision is based on completed reproduction/validation and frozen
protocols, not merely on the existence of documents. Known limitations are explicitly
disclosed in §4; none is a blocking defect in the Stage 2 reproduction or protocol design.

---

## 2. Deliverables completed

| Required deliverable | Path | Status |
|---|---|---|
| Stage 2 economic reproduction report | `STAGE2_ECONOMIC_REPRODUCTION_REPORT.md` | Complete |
| Stage 2 reproduction manifest | `STAGE2_REPRODUCTION_MANIFEST.json` | Complete |
| Turnover handover state spec | `TURNOVER_HANDOVER_STATE_SPEC.md` | Complete |
| Scalar stigmergy baseline spec | `SCALAR_STIGMERGY_BASELINE_SPEC.md` | Complete |
| Single-cell attribution protocol (Protocol A) | `SINGLE_CELL_ATTRIBUTION_PROTOCOL.md` | Complete |
| Four-generation inheritance protocol (Protocol B) | `FOUR_GENERATION_INHERITANCE_PROTOCOL.md` | Complete |
| Gate definitions and statistical plan | `GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md` | Complete |
| Experimental readiness audit | `EXPERIMENTAL_READINESS_AUDIT.md` | This document |
| Machine-readable protocol configs | `manifests/protocol_A_single_cell_attribution.json`, `manifests/protocol_B_four_generation_inheritance.json`, `manifests/gates_and_statistical_plan.json`, `manifests/observation_arms.json`, `manifests/scalar_stigmergy_baseline.json` | Complete |
| Reproduction/validation artifacts | `scripts/`, `results/`, `manifests/protected_hashes_before.json`, `manifests/protected_hashes_after.json` | Complete |

All new files are under the workstream directory. The root
`UTD_MARL_COMPREHENSIVE_AUDIT.md` is a pre-existing Stage 0/1 artifact created before the
confinement instruction; it is byte-identical to the workstream copy and was not modified by
this task.

---

## 3. Design issues resolved

1. **Original economic scripts unavailable — handled transparently.**
   `econ1.py`–`econ4.py` and `gen_vt.py` were not found in the repository or Git history.
   Stage 2 is labelled `INDEPENDENT REPRODUCTION`, never `REPRODUCED FROM ORIGINAL SCRIPT`.
2. **Stage 2 reference cases reproduced or discrepancies explained.**
   Lone frontier, vacated concentrated trace, joint independent/transfer totals, horizon sweep,
   k-sensitivity lone/partner columns, and turnover totals were reproduced to rounding precision
   or with documented small discrepancies (see §5).
3. **Single-cell attribution separated from multi-generation inheritance.**
   Protocol A is a mechanistic single-cell experiment; Protocol B is the primary four-generation
   turnover experiment. Neither is used to claim the other's conclusion.
4. **Handover-state matching specified and tested.**
   `TURNOVER_HANDOVER_STATE_SPEC.md` and `scripts/turnover_handover.py` define all 13 substrate
   fields, resource treatment, positions, budget, reward accounting, RNG, and step state.
   Validation confirms inheritance preserves all fields, reset yields blank production state,
   and only substrate differs.
5. **Resource treatment ambiguity resolved.**
   Stage 2 reference 176.0 reset requires matched resource reset in both arms; matched resource
   preserve gives 140.927. Protocol B primary freezes preserve in both arms and documents
   matched-reset as an alternative sensitivity condition; resetting one arm only is forbidden.
6. **Scalar pheromone baseline calibrated without receiver leakage.**
   Sender-only D=400 profile at `t_ready=485` within radius 6 gives
   `delta=0.004497752612825716`, `d=0.0006723946508132617`, `decay=0.9998`,
   R²=0.99757, RMSE=0.00494. No receiver performance data entered calibration.
7. **Observation arms isolated and validated.**
   `scripts/observation_wrappers.py` implements `RAW`, `LOG`, `BLIND`, `M_ONLY`, `B_ONLY`,
   `A_ONLY`, `D_ONLY` on the 32-dim observation only; no privileged coordinates/sender/global
   map arguments; boundary zeros preserved.
8. **Gates and statistics made unambiguous.**
   Gate A (7/8 configs, ≥10% matched harvest-only margin, three controls, real movement and
   collision, invalid runs count as failures), Gate B (≥2× blind discovery at distance 6,
   absolute rates and uncertainty), Gate C (≥50% scripted-oracle return in ≥4 independent
   training seeds; unit = training seed; fixed-sequence gatekeeping or ≥8 seeds).
9. **RG-2 reconciled, not replaced or misrepresented.**
   RG-2 remains advisory, non-binding, unexecuted, and unchanged. Protocol A explicitly cites
   and documents all differences in `SINGLE_CELL_ATTRIBUTION_PROTOCOL.md` §7.
10. **Experiment D joint-welfare estimand and regime matrix integrated.**
    `ΔW = W_transfer − W_best_feasible_independent` with equivalent constraints and
    pre-registered regimes (short-horizon, late-arrival, heterogeneous capability,
    site-constrained) is specified in Protocol B and the gate plan.
11. **Protected artifacts and repository state verified.**
    754 protected files hashed before/after; 0 changed, 0 missing; all 72 Stage2b-D evaluation
    units present; no production source or protected path modified.

---

## 4. Unresolved or disclosed limitations

| Item | Classification | Status / handling |
|---|---|---|
| Original economic scripts absent | `UNAVAILABLE` | Cannot reproduce from original scripts; independent reproduction accepted with explicit label. |
| Spread-trace exact geometry/order unspecified | `REPORTED BUT UNVERIFIED` (exact 56.6) | Five candidate geometries tested (totals 14.06–57.02, all below harvest-only 88.0); exact 56.6 / `t=578` not exactly matched. |
| Turnover generation-1 87.9 vs 87.727; total 266.3 vs 266.093 | `INDEPENDENT REPRODUCTION` discrepancy | Explained by unspecified eligibility-check/teleport timing; gens 2–3 and reset total match to rounding. |
| L600 best 77.1 at `T_h=375` vs coarse max 77.347 at `T_h=350` | `INDEPENDENT REPRODUCTION` discrepancy | Original `T_h` grid not supplied; at `T_h=375` reproduced 77.095. |
| Stage 2 receiver exploitation assumes arrival at trace (no travel/collision) | `NOT TESTED` in Stage 2 | Deliberately addressed by Protocol A with real movement/collision; not yet executed. |
| Field profile A/D/B radial table and blind-discovery probabilities from supplied audit | `REPORTED BUT UNVERIFIED` / `NOT TESTED` | Not re-derived in this task; only M radial profile was used for scalar calibration. |
| Scalar tail beyond radius 3 broader than UTD M | `INDEPENDENT REPRODUCTION` finding | Disclosed; cannot be tuned against receiver outcomes; if stricter tail matching is required, amend before receiver runs. |
| Scalar persistence time-series comparison and scalar observation wrapper | `NOT TESTED` / `DESIGN PROPOSAL` | Must be implemented and validated with same access rules before Stage 4 scalar comparison. |
| Full Protocol A/B execution runners | `NOT TESTED` | Protocols are frozen; runner harnesses must be implemented and fidelity-tested before the first Stage 3 step (see §7). |
| Root `UTD_MARL_COMPREHENSIVE_AUDIT.md` outside workstream | Pre-existing Stage 0/1 artifact | Not created/modified by this task; workstream copy exists. |

---

## 5. Original/reference numbers: reproduced vs unverified

### 5.1 Reproduced (`INDEPENDENT REPRODUCTION`)

- Lone frontier: harvest-only 87.995 (ref 88.0); best self-conditioning 124.864 (ref 124.9);
  full `T_h` sweep to rounding.
- Vacated concentrated trace: all `D=200..800` `t_ready` exact (283, 385, 485, 584, 683, 880);
  D=400 receiver total 168.748 (ref 168.8); all totals to rounding.
- Joint independent two-agent simulation: 249.727 (ref 249.7); analytical sum reported separately.
- One-way transfer totals: D=300/400/500 = 202.893/218.918/220.121 (ref 202.9/218.9/220.1),
  with actual two-agent simulation under teleport-on-ready assumption.
- Horizon partner sweep D=400: L=100..600 totals 26.875/51.847/75.046/96.603/135.273
  (ref 26.9/51.9/75.1/96.6/135.3); harvest-only L=400 43.996 (ref 44.0).
- k-sensitivity lone and concentrated-partner columns to rounding.
- Turnover primary matched-resource-reset: inheritance 266.093 (ref 266.3), reset 175.982
  (ref 176.0), gens 0/2/3 match to rounding; gen 1 87.727 vs 87.9.
- Turnover matched-resource-preserve variant: reset 140.927 (new documented finding).
- Scalar calibration fit: R² 0.99757, RMSE 0.00494 (sender-only independent fit).

### 5.2 Not exactly reproduced / remain unverified

- Spread trace exact 56.6 and `t=578` / M≈0.12–0.15: geometry unspecified; qualitative
  below-harvest-only result reproduced; exact geometry remains unverified.
- Turnover gen-1 exact 87.9 and total 266.3: small timing discrepancy explained.
- L600 exact best 77.1 at `T_h=375`: coarse grid gives 77.347 at 350; 77.095 at 375.
- Supplied audit field profile A/D/B and blind-discovery probabilities: not re-derived.
- Original scripts remain unavailable.

---

## 6. Validation results

Full output: `results/validation_results.json` — **ALL_PASS = true**.

| Test | Result |
|---|---|
| Reproduction tests (lone, vacated, spread qualitative, joint independent, joint transfer, horizon, L600, k-sensitivity, turnover) | PASS |
| Handover-state matching (all 13 substrate fields, positions, resource, reward accounting, matched resource reset) | PASS |
| Reset arm differs only in specified substrate fields | PASS |
| Resource/reward accounting identity (60 accumulators, `total = survival+harvest+recovery+degradation`) | PASS |
| Scalar calibration sender-only provenance / no receiver leakage | PASS |
| Observation wrappers: no privileged inputs, consistent LOG, BLIND/single-channel zeroing, boundary zeros | PASS |
| Workstream confinement (no tracked modifications; only workstream plus pre-existing root audit untracked) | PASS |
| Protected artifacts: 754 files unchanged, 72 Stage2b-D units present | PASS |

**Failed tests:** none.

Protected hashes: `manifests/protected_hashes_before.json` vs
`manifests/protected_hashes_after.json` — 754 checked, 0 changed, 0 missing, 72/72 units.

---

## 7. Authorization and exact pre-execution conditions

Stage 3 is authorized to begin **only if** all of the following are satisfied before the first
experimental trajectory is run:

1. **Repository/protected state re-check.** Re-verify branch, HEAD, working tree, 72 Stage2b-D
   units, and protected hashes immediately before execution; abort on any drift.
2. **Implement and fidelity-test Protocol A runner.** Before executing configs `A1..A8`, test
   against the production environment: sender `DwellThenLeave` schedule, receiver release
   schedule, real movement/collision, `_suppress=(0,)` sender-impulse suppression, target-zero
   resource override applied identically in all arms, scripted route, event logging, and
   reward/resource accounting identity. Any failed preflight blocks execution.
3. **Implement and fidelity-test Protocol B runner.** Before executing `B1..B8`, test handover
   wrapper (`apply_handover`, `snapshot_handover_state`) for all 13 fields, reset-arm-only
   substrate difference, matched resource/positions/budget/RNG, continuous reward accounting,
   and parked-agent isolation. Any failed preflight blocks execution.
4. **Validate scalar observation wrapper.** Implement scalar `P` observation access with the
   same five-cell block and RAW/LOG transforms, verify no privileged inputs and no receiver
   performance in calibration; run sender-only persistence time-series comparison and report
   the tail mismatch. Do not tune scalar parameters against receiver outcomes.
5. **Freeze manifests and thresholds.** Do not change configurations, thresholds, arms,
   exclusions, or primary endpoints after inspecting outcomes. Any change requires a versioned
   pre-execution amendment.
6. **Stage discipline.** Run Gate A first. Do not run Gate B to compensate for Gate A failure;
   do not run Gate C unless Gate A and Gate B pass; do not run Stage 6 unless Gate C passes.
   No sender training during Stage 3. Report all invalid/failed configurations; never drop them
   silently.
7. **Write confinement.** All new scripts, results, and manifests must remain under
   `comprehensive_resolution/`; never write to `diagnostics/stage2b_d_*`, frozen substrate,
   production reward, `ma_env.py`, `ma_runner.py`, or `ma_sender.py`.

If any condition cannot be met, Stage 3 must stop and the status reverts to NOT READY for the
affected component.

---

## 8. Final statement

The Stage 2 economic baseline is independently reproduced or its discrepancies are explicitly
explained; the turnover handover state is fully specified and matched; the scalar stigmergy
baseline is calibrated on sender-only data without receiver leakage; single-cell attribution is
separated from four-generation inheritance; gates and statistical procedures are unambiguous;
and all protected artifacts are unchanged.

**STAGE 3 STATUS: READY**
