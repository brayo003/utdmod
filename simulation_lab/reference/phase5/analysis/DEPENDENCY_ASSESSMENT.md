# Dependency Assessment — Phase 5

## 1. Objective

Map each Phase 5 targeted family (F01, F12, F14, F11, F13, F05, F04) to the exact production
mechanisms it depends on, state the evidence classification of each mechanism, and decide
whether the family is eligible for a targeted Phase 5 experiment. The purpose is to prevent a
family from making a claim whose mechanism has not been verified in the architecture audit.

## 2. Scope

In scope:

- The seven targeted families and the specific Phase 4 issue each one must resolve.
- Production/reference mechanisms exercised by those families.
- The classifications in `phase5/architecture_audit/FIDELITY_MATRIX.md`.
- Execution eligibility: what the Phase 5 runner can and cannot execute.

Out of scope:

- Re-auditing mechanisms already classified in Stage 2.
- Region lifecycle, path formation, actuators, Fabric event registration, real save-file I/O and
  world mutation as *sources of a Phase 5 claim*.
- Any production equation, default or gameplay change.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository | `/home/lenovo/Git/new_world` |
| Branch / HEAD | `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Working-tree porcelain entries | 251 |
| Root `build.gradle` SHA-256 | `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` |
| Contract manifest SHA-256 | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` (110 parameters) |
| Integration dt | `ParameterSet.INTEGRATION_DT_SECONDS = 0.25` s |
| Integration cadence | every 5 server ticks |
| Fidelity matrix | `phase5/architecture_audit/FIDELITY_MATRIX.md` |
| Architecture audit | `phase5/architecture_audit/ARCHITECTURE_FIDELITY_AUDIT.md` |

## 4. Method

1. For each targeted family, extract the Phase 4 criteria that failed, were inconclusive or were
   not tested.
2. Enumerate the production mechanisms implied by those criteria.
3. Look up each mechanism in the fidelity matrix.
4. Reject or scope any mechanism classified `PARTIAL`, `REFERENCE_ONLY`, `MISSING`,
   `NOT_VERIFIED` or `INVALID` for a field-run claim.
5. Check whether the Phase 5 runner can execute the required configuration (grid, schedule,
   initial state, timers, modal, overrides).
6. Record the mechanism dependency set, eligibility, and the claims that must remain excluded.

## 5. Actual Execution Evidence

Inputs to this assessment:

- Phase 4 family reports F01, F04, F05, F11, F12, F13, F14 (acceptance tables and remaining
  questions).
- Phase 4 analysis `acceptance.csv`, `metrics_all.csv`, `family_verdicts.csv`.
- `phase5/phase4_reconciliation/PHASE_4_EVIDENCE_RECONCILIATION.md`.
- `phase5/architecture_audit/FIDELITY_MATRIX.md`.
- Independent verification: 11/11 fixtures PASS, max absolute difference `2.776e-17`.
- Source inspections of `SubstrateState`, `FieldDerivative`, `RegionalBaseline`, `SubstrateTransport`
  and `ReferenceIntegrator` performed for this assessment.

No experiment was executed for this stage; it is a dependency decision derived from verified
mechanisms and Phase 4 evidence.

## 6. Quantitative Results

### 6.1 Per-family dependency map

| Family | Phase 4 issue to resolve | Required mechanisms | Classification | Eligible for Phase 5? |
|---|---|---|---|---|
| **F01** | Build branch never exercised; gate never reached (`NOT_TESTED`); recovery horizon too short (`INCONCLUSIVE`) | Coupled A/M/D/B/S; production stability condition (A/M/D/burst); `rampGate`; S build/recenter/loss ledger; exposure low-pass; impulse magnitude | Field core **EXACT**; gate is inside `SubstrateState.applyUnifiedFieldStep` **EXACT** | **YES** — local field dynamics only |
| **F12** | Loop may be a transient; dwell `0.00218` of D half-life | Coupled A/M/D/B/S; slow M/D/B modes; feedforward scheduled forcing; timers | Field core **EXACT** | **YES** — 1×1/3×3 field dynamics only |
| **F14** | Declared factor `v2ActivationDecay` is dynamically inert; only one factor | Active parameter read paths (`memoryFormationGain`, `memoryDecayRate`, `v3FieldDepthDecay`, `v2TransportGain`, `baselineRegionalPullRate`, `sBuildGain`, `sRecenterRate`); `ParameterOverrideSession` | Parameter override isolation **EXACT**; active reads **EXACT** (source-verified) | **YES** — CLASS B only, active factors only |
| **F11** | No fixed point reached; sustained arm is a 20-tick impulse train, not constant forcing | Coupled A/M/D/B/S; equidistant fixed point; local perturbation decay; sustained forcing response | Field core **EXACT** | **YES** — field dynamics only |
| **F13** | M/D non-monotone; horizon covers only `4.8 %` of the slow mode | Coupled A/M/D/B/S; exposure/flow low-pass initialization; multi-exponential recovery | Field core **EXACT**; exposure and timer restoration **EXACT** | **YES** — field dynamics only |
| **F05** | Boundary attenuation `NOT_TESTED` because every arm loaded the full 5×5 grid | `RegionalBaseline.mooreNeighborhoodTarget`; missing-neighbour omission; `SubstrateState` B pull; transport; grid materialization | Local regional target **EXACT**; region *lifecycle* **PARTIAL** (Phase 3 only) | **YES for local target**; NO for region lifecycle |
| **F04** | Growth non-monotone (`FAIL`); saturation `INCONCLUSIVE`; reported range conflated initial/final | D ledger (exposure, memory gate, flow, organization, regional target); erosion; diffusion; dynamic capacity | Field core **EXACT** | **YES** — field dynamics only |

### 6.2 Mechanisms explicitly *not* eligible to support a Phase 5 claim

| Mechanism | Classification | Consequence |
|---|---|---|
| `RegionManager.refresh` formation/merge/split/disappearance | **PARTIAL** | F05 may not claim region identity lifecycle; only the local Moore target |
| Path eligibility/wear | **PARTIAL** | No Phase 5 family may claim path formation |
| Actuator decisions | **PARTIAL** | No Phase 5 family may claim world mutation |
| Fabric event registration / dispatch | **MISSING** | Event *magnitudes* are reproduced, event *delivery* is not |
| Real save-file I/O | **MISSING** | Persistence claims are limited to in-memory restoration |
| World block/entity mutation | **MISSING** (CLASS D) | Excluded entirely |
| Production telemetry (`ExperimentLogger`) | **MISSING** in the oracle | All analysis uses the CSV pipeline |

### 6.3 Family-to-runner capability check

| Requirement | Runner capability | Families affected |
|---|---|---|
| 1×1 through 5×5 explicit grids | yes | F01, F12, F14, F11, F13, F05, F04 |
| Explicit loaded/unloaded cells | yes (`grid.loaded`) | F05 |
| Materialized vs absent neighbours | yes (`initial.materialize`, `initial.cell`) | F05 |
| Zero, sustained, piecewise and every-tick schedules | yes | all |
| Initial A/M/D/B/S | yes (`initial.default`, `initial.cell`) | all |
| Initial timers/exposures | yes (`initial.timers`) | F13 (diagnostic only) |
| Parameter overrides | yes, CLASS B only, via `--override` | F14 |
| Region refresh execution | **no** (hook counted only) | F05 must not claim it |
| Path/actuator execution | **no** | none may claim it |
| Live Minecraft events | **no** | none may claim it |

## 7. Acceptance Criteria

For this assessment:

- Every targeted family must name each production mechanism it relies on.
- Every named mechanism must appear in the fidelity matrix with a classification.
- A family may be declared eligible only if all mechanisms needed for its stated claim are
  `EXACT`.
- Any `PARTIAL`/`MISSING` mechanism must be listed as an excluded claim, not silently used.
- The assessment must state what the Phase 5 runner cannot execute.
- No production source, default or Phase 4 artifact may be modified.

## 8. Findings

1. **All seven targeted families are field-dynamics families.** Their Phase 4 failures are
   reachability, horizon, dwell or parameter-selection issues, not provenance failures. Each
   depends on the `EXACT` field core.
2. **F01 is eligible and Phase 4's "unreachable gate" is a schedule/grid limitation, not a
   verified impossibility.** The gate condition is local (`prevA`, `prevM`, `prevD`,
   `burstEwma`). Phase 4 drove only the centre of a 3×3 grid; transport/Laplacian losses pulled
   centre activation out of range. A 1×1 or a symmetric multi-cell drive avoids that loss and is
   still production-executed. This is the primary targeted investigation.
3. **F12 is eligible but can only be resolved by a dwell of several slow-mode half-lives.** The
   slow mode is depth (erosion half-life `1444 s`, long-relax fit `2064.5 s`). A dwell of
   `4.5 s` cannot equilibrate it. Phase 5 must use long holds and a two-initial-condition
   attractor test.
4. **F14 is eligible only with dynamically active parameters.** `v2ActivationDecay` is stored,
   copied and hashed but not read by any derivative. Phase 5 must declare factors that are read
   on the executed path and must show the response numerically.
5. **F11 is eligible.** The missing fixed point and the impulse-train forcing are both addressable
   with a longer horizon and an every-tick (near-continuous) schedule.
6. **F13 is eligible.** The early depth rise is consistent with the activation/flow exposure
   low-pass starting at zero; the runner can pre-warm those exposures via `initial.timers`, which
   converts the hypothesis into a controlled test rather than speculation.
7. **F05 is eligible for the local regional target only.** `RegionalBaseline` omits missing
   neighbours rather than zero-filling them. That makes the boundary direction an empirical
   question, not an assumption. Region identity/lifecycle remains `PARTIAL` and outside the
   claim.
8. **F04 is eligible.** The D ledger is production-executed; the overshoot and saturation questions
   need longer horizons and stronger schedules, not new mechanisms.
9. **No family is eligible to claim live-server, region-lifecycle, path, actuator or save-file
   behaviour.** Those claims remain blocked.

## 9. Limitations

- Eligibility is based on mechanism classification, not on a guarantee that a new schedule will
  reach the target regime. A family can be eligible and still return `NOT_SUPPORTED`.
- Parameter read paths for F14 are established by source inspection; the executed response is
  the confirmatory test.
- The Phase 5 runner counts region refresh but does not execute it, so F05 cannot be composed
  with region lifecycle.
- Long-horizon runs are still finite; F12/F13 may remain horizon-limited even after extension.
- The assessment does not re-verify the Phase 3 region/path/actuator harnesses.

## 10. Verdict

**PASS for dependency eligibility of the field-dynamics subset.**

All seven targeted families are eligible within the `EXACT` field core. F05 is restricted to the
local regional-target mechanism; region lifecycle, paths, actuators, live events and save I/O are
explicitly excluded from every Phase 5 claim. F01 has a concrete, production-legal route to the
stability gate that Phase 4 did not test.

## 11. Outstanding Dependencies

- Pre-registered acceptance criteria must be written before each experiment is executed.
- F01 must demonstrate gate reachability without pinning timers or bypassing conditions.
- F12 must demonstrate quasi-stationarity before comparing branches.
- F14 must confirm each factor is dynamically read, not merely hashed.
- F05 must separate local regional coupling from region lifecycle.
- Long horizons must be reported as finite, with the fraction of the slow mode covered.
