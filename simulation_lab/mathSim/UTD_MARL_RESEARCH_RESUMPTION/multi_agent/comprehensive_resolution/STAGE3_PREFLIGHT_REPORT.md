# Stage 3 Preflight Report — UTD-MARL

**Date:** 2026-12-23
**Scope:** Stage 3 preflight implementation, harness fidelity validation, statistical
implementation verification, scalar sender-only persistence validation, and
execution-clearance audit for the UTD-MARL workstream.

**Evidence labels used throughout:** `VERIFIED FROM SOURCE`, `INDEPENDENT REPRODUCTION`,
`DESIGN PROPOSAL`, `NOT TESTED`, `BLOCKED`. Synthetic/mocked tests and short production
code-path checks are not experimental results and are never presented as Stage 3 outcomes.

---

## 1. Executive Summary

All mandatory preflight deliverables were implemented and validated inside
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`.
No Protocol A `A1..A8` configuration, no Protocol B `B1..B8` configuration, no Stage 3
trajectory, and no policy training were executed. No production or protected source was
modified.

Key results:

- **Protected artifacts (`VERIFIED FROM SOURCE`):** 754 protected files checked, 0
  changed, 0 missing, 0 hash mismatches; all 72 Stage2b-D field-ablation redesign units
  present and hash-identical; 72 Stage2b-D units confirmed.
- **Deterministic tests (`DESIGN PROPOSAL` / synthetic unit tests):** 75/75 pytest tests
  passed across Protocol A, Protocol B, scalar field, observation wrappers, harness
  fidelity, and statistical implementation suites.
- **Harness fidelity (`VERIFIED FROM SOURCE`):** 23/23 source checks and 7/7 actual
  production code-path checks passed; 18 differences classified (9 required experimental
  interventions, 7 harmless implementation details, 2 disclosed potential confounds,
  0 blocking fidelity defects).
- **Statistical implementation (`DESIGN PROPOSAL`):** 19/19 synthetic self-tests passed,
  covering exact paired sign-flip tests, fixed-sequence gatekeeping, Protocol A 7-of-8
  gate and margins, Protocol B decomposition and zero-denominator handling, Gate B
  independent discovery units, and Gate C independent training-seed units.
- **Scalar sender-only preflight (`INDEPENDENT REPRODUCTION`):** frozen parameters
  unchanged; spatial fit at `t_ready=485` RMSE `0.004939`, R² `0.997574`; both UTD `M`
  and scalar `P` remain above `0.1` through the 800-step horizon; substantial temporal
  shape mismatch disclosed (post-ready RMSE `0.2422`, R² `−3.849`); no receiver data used.
- **Design clarifications (`DESIGN PROPOSAL`):** all three required clarifications
  resolved in `DESIGN_CLARIFICATIONS.md`; no frozen protocol amendment required.

**Overall preflight outcome:** all mandatory implementation, fidelity, statistical, and
artifact-integrity checks passed with no blocking issue. See §14–§15 for the final
clearance decision and its limits.

---

## 2. Scope, Non-Execution Guarantee, and Evidence Labels

**Scope (`DESIGN PROPOSAL`):**

- Work was confined to
  `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/`.
- New deliverables: `preflight/` modules, `tests/` suites, four new result JSON files,
  `manifests/preflight_manifest.json`, `DESIGN_CLARIFICATIONS.md`, and this report.
- Frozen Stage 2 documents, results, scripts, manifests, protected Stage2b-D artifacts,
  and production environment/substrate/reward sources were read only and not modified.
- No Git commits, pushes, resets, rebases, branch changes, or destructive operations were
  performed.

**Non-execution guarantee (`VERIFIED FROM SOURCE` / `DESIGN PROPOSAL`):**

- No Protocol A configuration `A1..A8` was executed. Protocol A tests use synthetic
  `MockEnv` transitions and mocked failure conditions only.
- No Protocol B configuration `B1..B8` was executed. Protocol B tests use synthetic
  configurations and short deterministic production fixtures with reduced
  generations/steps; they are not Stage 3 outcomes.
- No Stage 3 trajectories, no policy training, no receiver-versus-scalar comparison, and
  no receiver performance evaluation were run.
- The only production-environment executions were short fidelity path checks and the
  sender-only scalar persistence preflight (receiver forced `REST` at a far cell and never
  used in any metric).
- Runner CLIs default to dry-run and require an explicit `--execute` flag plus a frozen
  configuration id before any execution path could be invoked.

**Evidence labels:**

- `VERIFIED FROM SOURCE`: production mechanics, file hashes, source checks, actual
  production code-path checks.
- `INDEPENDENT REPRODUCTION`: sender-only scalar persistence preflight and its disclosed
  spatial/temporal metrics.
- `DESIGN PROPOSAL`: frozen protocol implementations, clarifications, test design,
  statistical-plan implementation verification.
- `NOT TESTED`: every Stage 3 Protocol A/B outcome, every receiver/learned-policy/scalar
  comparison, and all generalization claims beyond preflight.
- `BLOCKED`: none identified.

---

## 3. Repository State and Protected-Artifact Integrity

**Repository state (`VERIFIED FROM SOURCE`):**

| Item | Value |
|---|---|
| Repository root | `/home/lenovo/Git/new_world` |
| Branch | `defect-correction-baseline` |
| Initial HEAD | `7faec68b27d06ac9004bdcd6a55afda2580d30da` |
| Final HEAD | `7faec68b27d06ac9004bdcd6a55afda2580d30da` |
| Initial working tree | Untracked root `UTD_MARL_COMPREHENSIVE_AUDIT.md`; untracked workstream directory |
| Final working tree | Same two untracked paths; no tracked file modified |

**Protected-artifact integrity (`VERIFIED FROM SOURCE`):**

- Baseline manifest: `manifests/protected_hashes_before.json`.
- Protected files checked: **754**.
- Missing protected files: **0**.
- Hash mismatches: **0**.
- Stage2b-D units expected: **72**; units present and hash-identical: **72** (the 72
  protected JSON units under
  `diagnostics/stage2b_d_field_ablation/redesign/runs/`), with all protected
  `stage2b_d_*` paths also present and unchanged.
- Frozen Stage 2 documents, manifests, results, and scripts under the workstream were not
  modified; new files are additive only.
- No production source (`ma_env.py`, `ma_runner.py`, `ma_sender.py`,
  `faithful_marl_env.py`, `phase8_stage3_env.py`, `accelerated_substrate.py`) or
  substrate/reward implementation was modified.
- Full hashes and file listing are recorded in `manifests/preflight_manifest.json`.

---

## 4. Frozen Inputs Reviewed

The following frozen documents and manifests were read before implementation
(`VERIFIED FROM SOURCE` / `DESIGN PROPOSAL`):

- `EXPERIMENTAL_READINESS_AUDIT.md`
- `STAGE2_ECONOMIC_REPRODUCTION_REPORT.md`
- `TURNOVER_HANDOVER_STATE_SPEC.md`
- `SINGLE_CELL_ATTRIBUTION_PROTOCOL.md`
- `FOUR_GENERATION_INHERITANCE_PROTOCOL.md`
- `SCALAR_STIGMERGY_BASELINE_SPEC.md`
- `GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md`
- `manifests/protocol_A_single_cell_attribution.json`
- `manifests/protocol_B_four_generation_inheritance.json`
- `manifests/scalar_stigmergy_baseline.json`
- `manifests/observation_arms.json`
- `manifests/gates_and_statistical_plan.json`
- `manifests/protected_hashes_before.json`, `protected_hashes_after.json`,
  `workstream_manifest.json`
- Existing frozen scripts read for integration without modification:
  `scripts/turnover_handover.py`, `scripts/observation_wrappers.py`,
  `scripts/scalar_pheromone_calibration.py`, `scripts/stage2_reproduction.py`.
- Production sources read for fidelity:
  `multi_agent/ma_env.py`, `scripts/faithful_marl_env.py`,
  `scripts/phase8_stage3_env.py`, `accelerated_backend/accelerated_substrate.py`.

Frozen protocol status was respected: Stage 2 closed at `STAGE 3 STATUS: READY` with
pre-execution conditions; this preflight is the separately authorized implementation and
validation phase, not execution.

---

## 5. Protocol A Runner Implementation and Validation

**Implementation (`DESIGN PROPOSAL`):** `preflight/protocol_a_runner.py`.

- Uses production 32×32 `make_ma_env("A", seed=0, max_steps=...)` on the frozen
  accelerated backend, single-threaded.
- Preserves production movement, collision, reward, resource, sender schedule
  (`DwellThenLeave`), receiver release schedule, horizon, and resource conditions.
- Sender impulse suppression uses the existing production `_suppress` mechanism via
  `suppress_agents=(0,)`; production source is not edited.
- Loads and validates the exact frozen configurations `A1..A8` from
  `manifests/protocol_A_single_cell_attribution.json`.
- Implements all eight arms: `HARVEST_IN_PLACE`, `VACATED_TRACE`,
  `SENDER_SUPPRESSED`, `SELF_BUILD`, `SCRAMBLED_TRACE`,
  `LOCAL_M_GRADIENT_READER`, `PRIVILEGED_TARGET_ORACLE`, `NO_RECOVERY_CONTROL`.
- Records all 11 registered timeline events: `last_sender_harvest`,
  `sender_first_move_away`, `confirmed_sender_departure`, `receiver_first_movement`,
  `receiver_arrival`, `first_recovery_eligible_step`, `first_recovery_reward`,
  `last_recovery_eligible_step`, `receiver_harvest_opportunity`,
  `receiver_movement_cost`, `receiver_waiting_cost`.
- Computes the three registered primary contrasts against `VACATED_TRACE` and the
  frozen practical margin `M_c = 0.10 × R_rec^HARVEST_IN_PLACE(c)`.
- Invalid-run classification covers failure of the sender to vacate by the deadline,
  receiver inability to reach the target in the primary arm, and target not becoming
  recovery-eligible within the horizon; invalid runs count as failures and are reported.
- `PRIVILEGED_TARGET_ORACLE` is marked diagnostic-only and excluded from primary gate
  evidence; `LOCAL_M_GRADIENT_READER` is a deployable diagnostic, not a replacement;
  `NO_RECOVERY_CONTROL` is an accounting counterfactual only and does not modify
  production reward.

**Validation (`DESIGN PROPOSAL` / synthetic unit tests):** `tests/test_protocol_a.py`
covers exact configuration loading, arm registration, coordinates, sender schedule and
departure, release timing, movement/collision, resource/reward accounting, all timeline
event timestamps, eligibility detection, invalid-run classification, contrasts, margin,
gate aggregation, oracle exclusion, diagnostic/primary separation, and scrambled
observation use. No `A1..A8` production configuration was executed.

---

## 6. Protocol B Runner Implementation and Validation

**Implementation (`DESIGN PROPOSAL`):** `preflight/protocol_b_runner.py`.

- Four generations × 400 registered steps per generation; primary arms `INHERITANCE`
  and `RESET`.
- Preserves the frozen 13-field handover specification by delegating to the existing
  frozen `scripts/turnover_handover.py` wrapper; the only arm difference is substrate
  preservation versus reset across generation handovers.
- Non-substrate handover state (resource, positions, step counter, records) is matched
  across arms.
- Resource treatment API accepts only shared `"preserve"` or `"reset"`, applied to both
  arms; there is no one-arm-only reset path. Primary comparison preserves resource in
  both arms; the alternative sensitivity resets resource in both arms.
- Implements `T1_primary_scripted` as a privileged scripted mechanistic controller
  (explicitly not autonomous discovery) and `T2_secondary_local_reader` using only the
  five-cell local observation with no target/sender/global access.
- Registers configurations `B1..B8` from
  `manifests/protocol_B_four_generation_inheritance.json`.
- Implements continuous reward accounting, parked `REST`, parked reward exclusion from
  primary `W`, all-agent welfare reporting, per-generation decomposition, ΔW, relative
  effect with zero-denominator handling, exact paired sign-flip gate, and
  failure/invalid-run reporting without silently dropping units.
- Active slot alternates as `g mod 2`, and the manifest-registered per-configuration park
  at Manhattan distance 12 is applied identically in both arms; both choices are
  documented in `DESIGN_CLARIFICATIONS.md`.

**Validation (`DESIGN PROPOSAL` / synthetic and short deterministic fixtures):**
`tests/test_protocol_b.py` covers exact `B1..B8` loading, four-generation sequence,
budget enforcement, substrate preserve/reset, exactly 13 fields, non-substrate handover
equality, matched resource preserve/reset on both arms, controller reinitialization,
continuous reward accounting, parked `REST` and reward exclusion, all-agent welfare,
per-generation decomposition, ΔW, relative-effect zero-denominator handling, exact paired
sign-flip gate, failure/invalid reporting, and T1/T2 controller behavior. No `B1..B8`
production configuration was executed.

---

## 7. Scalar Field and Sender-Only Persistence Preflight

**Implementation (`DESIGN PROPOSAL`):** `preflight/scalar_field.py`.

- Frozen parameters, not refitted:
  `delta = 0.004497752612825716`, `d = 0.0006723946508132617`,
  `decay = 0.9998`.
- Update: `P_next = decay · ((1 − 4d)P + d(P_N + P_S + P_E + P_W))`, with
  zero-padded boundary and unconditional `HARVEST`-only deposition at `delta`.
- Validated initialization, unconditional deposition, four-neighbour diffusion, boundary
  zeros/no wrap-around, decay, spatial profile, temporal persistence, numerical
  stability, and deterministic reproducibility.

**Sender-only persistence preflight (`INDEPENDENT REPRODUCTION`):**
`results/scalar_persistence_preflight.json`.

- Sender-only D=400 dwell, 8-step move-away, 800-step post-departure horizon; receiver
  forced `REST` at far cell and never used in any metric; no receiver performance data.
- Time to threshold: UTD `M > 0.1` at step 96; UTD recovery-eligible at step 485;
  scalar `P > 0.1` at step 23.
- Spatial profile at recovery-ready step 485: RMSE `0.004939`, R² `0.997574`, max
  absolute residual `0.019690`, near-field radial ordering preserved.
- Persistence: both UTD `M` and scalar `P` remain above `0.1` for all 800 horizon steps;
  UTD `M` at horizon end `0.51515`, scalar `P` `0.22864`; UTD recovery-eligible for 716
  horizon steps.
- Disclosed temporal-shape mismatch: wait-window RMSE `0.1270` / R² `−4.633`;
  post-ready-to-horizon RMSE `0.2422` / R² `−3.849`; full-horizon RMSE `0.2306` /
  R² `−2.417`. Scalar rises earlier, peaks higher/earlier, and decays faster after
  `t_ready`; far tail beyond radius 3 is broader.
- Boundary check: zero-padded no-wrap true; boundary reference update max absolute error
  `0.0`; boundary value at horizon end effectively zero.
- Frozen parameters were not changed; temporal and tail mismatches are explicitly
  disclosed as pre-registered limitations (see `DESIGN_CLARIFICATIONS.md` §2).

---

## 8. Observation Wrappers and Deployable Local Reader Validation

**Implementation (`DESIGN PROPOSAL`):**
`preflight/scalar_observation_wrapper.py`.

- UTD observation arms: `RAW`, `LOG`, `BLIND`, `M_ONLY`, `B_ONLY`, `A_ONLY`, `D_ONLY`,
  `SCRAMBLED`.
- Scalar observation wrapper provides the same five-cell local geometry
  (`self, N, S, W, E`), same resource and normalized-position information, boundary zeros,
  and identical `RAW`/`LOG` scaling transforms, with one scalar `P` channel replacing the
  five UTD substrate fields (12-dim scalar observation versus 32-dim UTD observation).
- Wrappers accept only `(obs, arm)` signatures, copy inputs, never mutate production
  observations, and never receive target coordinates, sender position, or global field
  maps.
- `LocalMGradientController` is a deployable local reader using only the five-cell
  observation block (no target/sender/global access).

**Validation (`DESIGN PROPOSAL` / synthetic unit tests):**
`tests/test_observation_wrappers.py` verifies all UTD arms including `SCRAMBLED`, all
scalar arms, five-cell geometry, boundary zeros, no target/sender/global leakage, channel
selection, scaling, action compatibility, shape/dtype, determinism, non-mutation of
production observations, and deployable-policy operation purely from local inputs.

---

## 9. Harness Fidelity Audit

**Implementation and result (`VERIFIED FROM SOURCE`):**
`preflight/harness_fidelity.py`, `results/harness_fidelity_report.json`.

- 23/23 source-grounded checks passed against production files.
- 7/7 actual short production code-path checks passed:
  initialization/grid/substrate/resource, movement/collision/boundary, HARVEST
  reward/resource/substrate and `_suppress`, REST and recovery eligibility/reward,
  episode termination, observation generation and wrappers, and Protocol B handover
  actual code path.
- 18 differences were classified:
  - 9 `required_experimental_intervention`: substrate initialization, resource
    initialization, agent initialization, harvest semantics, rest semantics, reward
    calculation, episode termination, observation generation, handover park location.
  - 7 `harmless_implementation_detail`: environment initialization, grid dimensions,
    movement, collision resolution, substrate updates, recovery eligibility,
    generation active slot.
  - 2 `potential_confound`: sender-suppression resource regeneration difference; scalar
    field far-tail and temporal-shape mismatch.
  - 0 `blocking_fidelity_defect`.
- Actual handover code path confirms inheritance preserves all 13 fields, reset yields
  the blank production grid, non-substrate state is matched, matched resource reset works
  in both arms, and exactly 13 fields are present.
- Actual suppression code path confirms `_suppress=(0,)` withholds substrate impulses
  while preserving yield and direct harvest depletion; post-step regeneration at the
  target can differ slightly because the suppressed blank substrate removes production
  activation/depth regeneration inhibition (disclosed potential confound, not blocking).

---

## 10. Statistical Verification and Inference Scope

**Implementation (`DESIGN PROPOSAL`):** `preflight/statistical_validation.py`,
`results/statistical_validation.json` (19/19 synthetic self-tests pass).

- Exact paired sign-flip permutation tests enumerate all sign assignments; for 8 units,
  256 permutations and minimum one-sided `p = 1/256`.
- Fixed-sequence gatekeeping at `α = 0.05` stops at the first non-rejection.
- Protocol A implementation: 8 frozen configuration units, three contrasts, frozen
  margin, 7-of-8 gate criterion, invalid runs counted as failures, diagnostic arms
  excluded.
- Protocol B implementation: 8 matched units, exact sign-flip at `α = 0.05`, 10% margin,
  zero-denominator handling, per-generation/agent decomposition, parked exclusion,
  invalid reporting.
- Gate B implementation: independent configuration/seed discovery units, absolute rates
  with Wilson uncertainty intervals, ratio versus blind, duplicate unit rows rejected,
  oracle excluded from deployable evidence.
- Gate C implementation: independent training seeds as units, episodes averaged within
  seed and never counted as extra seeds, at least four successful seeds, registered
  multiplicity rule, oracle-fraction and margin criteria.
- No registered test, threshold, or multiplicity rule was altered; all self-test values
  are synthetic and labeled non-experimental.

**Inference scope (`DESIGN PROPOSAL`):** exact inference applies to the frozen eight
configurations; generalization to independently sampled configurations, new random
seeds, or other substrate-parameter regimes requires new registered independent units.
Timesteps, cells, repeated measurements, and episodes never inflate N.

---

## 11. Deterministic Test Suite Results

**Result (`DESIGN PROPOSAL` / synthetic and mocked unit tests):**
`results/preflight_test_results.json`.

| Suite | File | Result |
|---|---|---|
| Protocol A | `tests/test_protocol_a.py` | PASS |
| Protocol B | `tests/test_protocol_b.py` | PASS |
| Scalar field | `tests/test_scalar_field.py` | PASS |
| Observation wrappers | `tests/test_observation_wrappers.py` | PASS |
| Harness fidelity | `tests/test_harness_fidelity.py` | PASS |
| Statistics | `tests/test_statistics.py` | PASS |
| **Total** | **75 tests** | **75 passed, 0 failed, 0 errors, 0 skipped** |

The result file is explicitly labeled
`SYNTHETIC_AND_MOCKED_UNIT_TEST_SUITE_NOT_EXPERIMENTAL_RESULT`, with
`experimental_result: false` and `stage3_configurations_executed: false`.

---

## 12. Design Clarifications and Resolutions

All three required clarifications are recorded in `DESIGN_CLARIFICATIONS.md`
(`DESIGN PROPOSAL`):

1. **`HARVEST_IN_PLACE` scope:** retained as the harvest-only upper benchmark placed at
   target; no movement-matched conversion or new primary arm added because frozen
   `SENDER_SUPPRESSED` already provides the matched sender-movement/no-trace control. No
   contrast or protocol amendment required. Sender-suppression regeneration difference is
   disclosed as a potential confound.
2. **Scalar validation scope and frozen parameters:** implementation, spatial profile,
   temporal persistence, and observation wrapper were validated separately from
   receiver/learned-policy comparisons. Frozen parameters remain acceptable under the
   frozen sender-only stopping rule and 800-step persistence requirement; the substantial
   temporal-shape and far-tail mismatches are explicitly disclosed. No refit against
   receiver outcomes and no silent parameter change. Any future scalar-model change
   requires versioned amendment and sender-only recalibration before receiver comparison.
3. **Statistical inference scope:** exact inference over frozen 8 configurations is
   distinguished from generalization to independently sampled configurations, seed
   replication, and substrate-parameter regimes. N is never inflated by timesteps, cells,
   repeated measurements, or episodes; registered tests/thresholds are unchanged.

Additional resolved implementation details are documented in §6 and in
`DESIGN_CLARIFICATIONS.md` §4 (per-configuration park at Manhattan distance 12 applied
identically to both Protocol B arms; alternating active slot `g mod 2`; shared-only
resource treatment; 13-field handover; resource conditions; observation arms; evidence
labels).

---

## 13. Failure Reporting, Invalid Runs, and Diagnostic Separation

**Protocol A (`DESIGN PROPOSAL`):**

- Invalid conditions are classified and reported; invalid configurations count as
  failures and are not dropped. Gate aggregation uses zero effective evidence for invalid
  units.
- Primary arms are `HARVEST_IN_PLACE`, `VACATED_TRACE`, `SELF_BUILD`, and
  `SENDER_SUPPRESSED`.
- `PRIVILEGED_TARGET_ORACLE` is diagnostic upper-bound only and excluded from primary
  evidence; `LOCAL_M_GRADIENT_READER` is a deployable diagnostic, not a replacement;
  `NO_RECOVERY_CONTROL` is accounting-only; `SCRAMBLED_TRACE` is an interface-level
  spatial-correspondence diagnostic.

**Protocol B (`DESIGN PROPOSAL`):**

- Arm failures are caught, recorded in `invalid_reasons`, and the unit is marked invalid
  and failed; no silent dropping.
- Parked-agent rewards are reported separately and excluded from primary `W`; all-agent
  welfare including parked rewards is reported alongside.
- Primary resource treatment is preserve in both arms; alternative sensitivity resets
  resource in both arms; one-arm-only reset is not accepted by the API.

**Diagnostic separation (`DESIGN PROPOSAL`):** oracle, local-reader, scrambled, and
no-recovery diagnostics are never presented as deployable policy evidence or as primary
gate outcomes.

---

## 14. Disclosed Limitations, Potential Confounds, and Execution Preconditions

**Disclosed limitations and potential confounds (`INDEPENDENT REPRODUCTION` /
`DESIGN PROPOSAL`):**

1. **Scalar temporal shape and far tail:** scalar `P` differs substantially from UTD `M`
   in temporal shape after `t_ready` (post-ready RMSE `0.2422`, R² `−3.849`) and has a
   broader far tail beyond radius 3, although it satisfies the frozen spatial calibration
   criteria and remains above `0.1` through the 800-step horizon. This is disclosed as a
   pre-registered limitation of the matched scalar baseline for any future Stage 7
   comparison; no receiver/learned-policy comparison has been run.
2. **Sender-suppression regeneration coupling:** production resource regeneration is
   inhibited by activation/depth. Suppressing sender impulses removes that inhibition at
   the target, so post-step resource can differ slightly between `VACATED_TRACE` and
   `SENDER_SUPPRESSED` even though pre-step resource, yield, and direct depletion are
   identical. This is inherent to the frozen `_suppress` mechanism and is reported as a
   potential confound, not a blocking defect.
3. **Inference scope:** exact sign-flip inference over eight frozen configurations does
   not by itself establish generalization to new configurations, seeds, or substrate
   regimes; separate registered replication is required.
4. **Preflight non-execution:** no Stage 3 outcome exists yet; all runner behavior is
   validated on synthetic/mocked fixtures or short production fidelity checks, not on
   `A1..A8` or `B1..B8`.

**Execution preconditions (`DESIGN PROPOSAL`):**

- Separate explicit authorization for Stage 3 execution is required; this preflight
  report does not authorize execution.
- Immediately before any authorized execution, re-verify branch/HEAD, working tree,
  protected hashes, and all 72 Stage2b-D units; abort on drift.
- Re-confirm frozen protocol manifests and thresholds have not changed; record
  provenance of any execution run.
- Continue to keep oracle and diagnostic arms separate from primary deployable evidence
  and to report invalid/failed units rather than dropping them.

---

## 15. Final Preflight Clearance Decision

**Decision rationale (`DESIGN PROPOSAL`):**

- All mandatory preflight modules and tests are implemented and pass (75/75 tests).
- Harness fidelity source and actual code-path checks pass with zero blocking defects.
- Statistical implementation verification passes with no altered tests/thresholds.
- Scalar implementation, spatial profile, persistence, and observation wrapper validation
  are complete, with substantial temporal-shape mismatch explicitly disclosed and frozen
  parameters retained without receiver-based tuning.
- Protected artifacts remain intact: 754/754 protected files unchanged, 0 missing,
  0 mismatches, and 72/72 Stage2b-D units present.
- Work is confined to the authorized workstream directory; branch and HEAD are unchanged;
  no Stage 3 configuration, trajectory, training, or receiver/scalar comparison was
  executed.
- The three design clarifications are resolved; no blocking issue remains.

**Clearance status:** All mandatory preflight checks pass and no blocking defect remains.
This clearance is limited to Stage 3 preflight readiness and does **not** authorize Stage 3
execution; execution requires separate explicit authorization and a fresh protected-state
integrity check.

STAGE 3 PREFLIGHT: PASS
