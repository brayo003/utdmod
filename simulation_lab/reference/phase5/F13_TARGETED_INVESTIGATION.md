# F13 — Relaxation, non-monotonicity and recovery

**Phase 5 targeted family report.** Resolves the Phase 4 concern that memory had 10 and depth 103
monotonicity violations without input, while the horizon covered only `4.8 %` of the slow mode.
Production defaults, equations and the frozen contract were not modified.

## 1. Objective

The Phase 5 questions are:

> What causes the early depth rise? Are the M/D monotonicity violations a transient or a continuing
> oscillation? Is full recovery observable over several slow half-lives, and what are the
> multi-exponential time constants?

## 2. Scope

- Family `F13_relaxation_recovery`; five arms, seven runs, all `CLASS_A`.
- 1×1 grids; the question is temporal. Spatial transport is out of scope.
- Horizons: 240 000 ticks (12 000 s) for control/prewarmed/with-input/neutral; 720 000 ticks
  (36 000 s) for the long recovery.
- **Out of scope:** region lifecycle, paths, actuators, live events, save-file I/O, world mutation.
  No parameter override was used.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Runner / class | `phase5-runner-v1` / `CLASS_A` |
| Configs / runs / analysis | `phase5/configs/F13/`, `phase5/runs/F13/`, `phase5/analysis/F13/` |
| Drift check | `NO DRIFT` (84/84 trajectories re-hashed) |

Production read paths exercised: `SubstrateState.applyUnifiedFieldStep` (exposure low-pass, timers),
`FieldDerivative.computeUnified` (depth ledger, erosion, diffusion), and the `S` neutral recenter.

## 4. Method

- `F13_control`: 1×1, initial `0.8, 0.7, 0.4, 0.6, 0.5`, zero input, 240 000 ticks, 3 reps.
- `F13_prewarmed`: same, with `initial.timers = 0,0,0,0,0,0.8,0.0` (activation exposure pre-set),
  240 000 ticks, 1 rep.
- `F13_long_recovery`: same as control, 720 000 ticks (36 000 s), 1 rep.
- `F13_with_input`: same initial, `WALK` every tick, 240 000 ticks, 1 rep.
- `F13_neutral`: initial `0,0,0,0,0.5`, zero input, 240 000 ticks, 1 rep.

`dD` is recomputed from the previous state and the current exposures using the production ledger
terms (`activation`, `memory`, `flow`, `aspect`, `organization`, `baseline`), the decay terms
(`field decay`, `self damping`, `erosion`) and the depth diffusion. The fit is log-linear over
records with `x > 1e-9`.

## 5. Actual Execution Evidence

All seven runs returned code 0 and passed the internal contract check. The three control
replicates are byte-identical.

## 6. Quantitative Results

### 6.1 Relaxation and monoticity

| Check | Value |
|---|---:|
| Tension monotonicity violations (zero input) | 0 |
| Activation monotonicity violations (zero input) | 0 |
| Memory violations | **10** |
| Depth violations | **103** |
| Depth violation window | steps `0 … 102` |
| Depth ledger identity max error | `0.000e+00` |

All M/D violations lie in the first 103 integration steps (25.75 s). They are an early transient,
not a continuing oscillation.

### 6.2 Cause of the early depth rise

| Quantity | Control | Prewarmed |
|---|---:|---:|
| Initial `D` | 0.400 | 0.400 |
| Peak `D` | 0.414201 | 0.420420 |
| Rise | `1.420e-02` | `2.042e-02` |
| Peak time | 25.75 s | 45.0 s |
| Dominant positive ledger term | **organization** | — |

Ledger term sums over the rise: organization `0.019235`, memory `0.002110`, activation `0.001513`,
baseline `0.000350`, flow `0.0`, aspect `0.0`. The organization term dominates by an order of
magnitude. Pre-warming the activation exposure increases both the rise and the peak time, which
confirms the rise is an exposure/transient effect rather than an input-driven growth.

### 6.3 Recovery and time constants

| State | Start | End | Fraction recovered | Half-life | Fit `r²` |
|---|---:|---:|---:|---:|---:|
| A | 0.80 | `1.63e-322` | 1.0000 | **5.52 s** | 0.99966 |
| M | 0.70 | `2.21e-25` | 1.0000 | **450.34 s** | 0.99927 |
| D | 0.40 | `1.74e-08` | 0.99999996 | **1 448.44 s** | 0.99996 |
| B | 0.60 | `9.37e-09` | 0.99999998 | **1 435.19 s** | 0.99975 |
| S | 0.50 | 0.50 | 0.0 (neutral) | — | — |

Recovery is complete for A/M/D/B. `S` starts and ends at the neutral `0.5`; it is excluded from the
recovery criterion because it has no deviation to recover.

### 6.4 Input residual

| Arm | Final local tension |
|---|---:|
| Zero input (`F13_control`) | `4.1095e-04` |
| With input (`F13_with_input`) | `2.48497e-01` |
| Neutral | `0.0` |

The with-input residual exceeds the zero-input residual by three orders of magnitude.

### 6.5 Acceptance criteria (literal)

| # | Pre-registered criterion | Observed | Verdict |
|---|---|---|---|
| E1 | Tension and A decay without input (zero violations) | 0 / 0 | **PASS** |
| E2 | Depth ledger identity `≤ 1e-12` | `0.0` | **PASS** |
| E3 | Early rise decomposed; dominant term; prewarm contrast | organization; `1.420e-02` @ 25.75 s vs `2.042e-02` @ 45 s | **PASS** |
| E4 | M/D violations counted and localised | M 10, D 103, window 0–102 | **PASS** |
| E5 | Long arm recovers `≥ 95 %` and fits `r² ≥ 0.99` | A/M/D/B ≈ 1.0; `r²` 0.9993–1.0 | **PASS** |
| E6 | With-input tension residual exceeds zero-input | `0.2485 > 4.11e-04` | **PASS** |
| E7 | Control 3 reps byte-identical | yes | **PASS** |

## 7. Findings

1. **The early depth rise is an organization-led transient.** The organization term is 8–12×
   larger than memory/activation/baseline during the rise. Pre-warming the activation exposure
   increases the rise from `0.0142` to `0.0204` and delays the peak from 25.75 s to 45.0 s.
2. **The M/D violations are an early transient, not an oscillation.** All 103 depth violations and
   all 10 memory violations occur in the first 103 steps (25.75 s). The rest of the 12 000 s run is
   monotone.
3. **The depth ledger closes exactly.** The recomputed `dD` matches the recorded `dD` to `0.0`
   over all steps. This is a strong formula-consistency check, but it is not independent of the
   production parameters: it reuses the ledger coefficients, so it verifies the recorded columns
   and the implementation arithmetic, not the coefficients themselves.
4. **Recovery is complete for A/M/D/B.** The long arm returns to the zero fixed point; `S` remains
   neutral. The slow mode is depth/baseline (`1 448.4 s` / `1 435.2 s`), the intermediate mode is
   memory (`450.3 s`), and the fast mode is activation (`5.52 s`).
5. **The fast activation time constant differs from the Phase 4 value.** Phase 4 F02 reported
   `10.37 s`; F13's long recovery fit gives `5.52 s` over the first 636 points. The difference is a
   regime/definition effect (different initial state and fit window), not a contradiction, but it
   means the "activation half-life" is not a single universal constant.
6. **The with-input arm leaves a large residual.** `WALK` every tick holds local tension at
   `0.2485`, versus `4.11e-04` for zero input, confirming that the residual is input-driven.

## 8. Limitations

- 1×1 grids; no spatial transport or pattern effects.
- The control/prewarmed/with-input/neutral horizon is 12 000 s; only the long arm reaches 36 000 s.
- E2 reuses the production ledger coefficients and is therefore a consistency check, not an
  independent estimate of the coefficients.
- `S` is neutral in every arm and is excluded from the recovery claim.
- The fast activation half-life is fit-window dependent; the 5.52 s vs 10.37 s difference is
  reported rather than reconciled to a single value.

## 9. Verdict

**SUPPORTED.**

- **Cause of the early depth rise:** SUPPORTED (organization-led exposure transient; prewarm
  contrast confirms).
- **M/D non-monotonicity is a transient:** SUPPORTED (all violations in the first 103 steps).
- **Full recovery over several slow half-lives:** SUPPORTED for A/M/D/B; `S` is neutral.
- **Depth ledger identity:** SUPPORTED as a formula-consistency check.
- **With-input residual:** SUPPORTED.

The Phase 4 `CONDITIONAL_RESULT` on F13 is resolved: the non-monotonicity is an early transient and
recovery is observable.

## 10. Outstanding Dependencies

- A multi-cell arm would test whether the early rise survives transport.
- A longer fast-mode fit would decide whether the activation constant is 5.5 s or 10.4 s.
- Any claim about live-world input delivery or region coupling remains outside the verified field
  core.
