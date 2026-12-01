# F11 — Equilibrium, contraction and sustained forcing

**Phase 5 targeted family report.** Resolves the Phase 4 concern that no zero-input fixed point was
reached within the horizon and that the "sustained" arm was a 20-tick impulse train rather than a
near-continuous forcing. Production defaults, equations and the frozen contract were not modified.

## 1. Objective

The Phase 5 questions are:

> Does the zero-input state converge to a fixed point over several slow-mode half-lives? Do small
> perturbations in each state direction decay? Is a near-continuous forcing bounded, and is it a
> fixed point, a limit cycle, or a slow drift?

Contraction and perturbation decay are the two independent signatures of a stable equilibrium; a
bounded sustained response is classified rather than assumed.

## 2. Scope

- Family `F11_equilibrium_stability`; eight arms, ten runs, all `CLASS_A`.
- 1×1 grids; the question is temporal. Spatial pattern formation is out of scope.
- Horizons: 720 000 ticks (36 000 s) for the zero-input arm; 240 000 ticks (12 000 s) for the
  perturbation, constant-input and train arms.
- **Out of scope:** region lifecycle, paths, actuators, live events, save-file I/O, world mutation.
  No parameter override was used.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Repository / branch / HEAD | `/home/lenovo/Git/new_world` / `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Runner / class | `phase5-runner-v1` / `CLASS_A` |
| Configs / runs / analysis | `phase5/configs/F11/`, `phase5/runs/F11/`, `phase5/analysis/F11/` |
| Drift check | `NO DRIFT` (84/84 trajectories re-hashed) |

Production read paths exercised: `SubstrateState.applyUnifiedFieldStep` and
`FieldDerivative.computeUnified` (coupled A/M/D/B/S), the `v2ClampMax = 4.0` state bound, and the
`S` neutral recenter.

## 4. Method

- `F11_zero_long`: 1×1, initial `0.8, 0.7, 0.4, 0.6, 0.5`, zero input, 720 000 ticks, 1 rep.
- `F11_perturb_base`: 1×1, initial `0.2, 0.2, 0.1, 0.1, 0.5`, zero input, 240 000 ticks, 1 rep.
- `F11_perturb_A/_M/_D/_B`: same as base with `+1e-4` on the named state, 240 000 ticks, 1 rep each.
- `F11_constant_input`: same initial as base, `CUSTOM 0.005` every tick, 240 000 ticks, 3 reps.
- `F11_sustained_train`: same initial, `CUSTOM 0.05` every 20 ticks, 240 000 ticks, 1 rep.

Criteria: F11-1 fixed point (`< 1e-6` over the last 1 000 ticks); F11-2 monotone contraction
(≤ 5 % window violations); F11-3 perturbation decay and non-increasing envelope; F11-4
bounded/finite and classified; F11-5 report the every-tick vs 20-tick steady difference; F11-6
constant-input 3 reps byte-identical.

## 5. Actual Execution Evidence

All ten runs returned code 0 and passed the internal contract check. The three constant-input
replicates are byte-identical (`55b1217581d5…`).

## 6. Quantitative Results

### 6.1 Zero-input fixed point

| State | Change over last 1 000 ticks | Per-step max change |
|---|---:|---:|
| A | `0.000e+00` | `0.000e+00` |
| M | `1.840e-26` | `9.573e-29` |
| D | `4.217e-10` | `2.134e-12` |
| B | `2.276e-10` | `1.151e-12` |
| S | `0.000e+00` | `0.000e+00` |

Per-1 000-tick change norm: first `4.617e-02`, last `4.792e-10`, **0** violations of the 5 %
non-increase allowance. The zero-input state is a fixed point for every practical purpose:
`A = M = D = B = 0`, `S = 0.5` (the neutral value).

### 6.2 Perturbation decay

| Perturbation | Initial difference | Final difference | First envelope | Last envelope | Envelope violations |
|---|---:|---:|---:|---:|---:|
| A | `1.0e-04` | `0.0` | `7.008e-07` | `0.0` | 0 |
| M | `1.0e-04` | `6.809e-13` | `9.203e-05` | `6.809e-13` | 0 |
| D | `1.0e-04` | `3.164e-07` | `9.636e-05` | `3.164e-07` | 0 |
| B | `1.0e-04` | `0.0` | `8.080e-06` | `0.0` | 0 |

All four perturbations decay below `1e-6` with a non-increasing envelope. The depth perturbation
is the slowest, ending at `3.16e-07` — below threshold but not machine zero.

### 6.3 Sustained forcing

| Quantity | Value |
|---|---:|
| Bounded (`0 ≤ x ≤ 4`) | yes |
| Finite | yes |
| Pre-terminal 1 000-tick span (max over states) | `4.069e-06` |
| Pre-terminal peak-to-peak (max over states) | `1.531e-04` |
| Direction reversals (last 10 %, pre-terminal) | 0 for every state |
| Classification | **`quasi_fixed_point_slow_drift`** |
| Terminal external input | `0.020` (4 ticks × 0.005) instead of `0.025` |
| Span including terminal step | `9.912e-04` |

The terminal integration step is a schedule-boundary artefact: the horizon ends mid-cadence, so
the last step receives four scheduled impulses instead of five. The pre-terminal span is two orders
of magnitude smaller (`4.07e-06` vs `9.91e-04`). The classification uses the pre-terminal window.

### 6.4 Forcing discretisation

| State | Every-tick steady | 20-tick-train steady | Difference |
|---|---:|---:|---:|
| A | 0.111333 | 0.085372 | `2.596e-02` |
| M | 1.471814 | 1.216039 | `2.558e-01` |
| D | 1.035665 | 0.899831 | `1.358e-01` |
| B | 0.773061 | 0.709516 | `6.354e-02` |
| S | 0.992530 | 0.632036 | `3.605e-01` |

The 20-tick train is not equivalent to constant forcing; the largest difference is in `S`
(`0.361`), because the train's inter-pulse gaps reset the stability/burst qualification.

### 6.5 Acceptance criteria (literal)

| # | Pre-registered criterion | Observed | Verdict |
|---|---|---|---|
| F11-1 | Zero-input end change `< 1e-6` per state over last 1 000 ticks | max `4.217e-10` | **PASS** |
| F11-2 | Per-1 000-tick change norm non-increasing | 0 violations; `4.617e-02 → 4.792e-10` | **PASS** |
| F11-3 | Each perturbation decays `< 1e-6` with non-increasing envelope | max final `3.164e-07`; 0 violations | **PASS** |
| F11-4 | Sustained forcing bounded/finite and classified | bounded, finite, `quasi_fixed_point_slow_drift` | **PASS** |
| F11-5 | Every-tick vs 20-tick train difference reported | reported (table 6.4) | **PASS** |
| F11-6 | Constant-input 3 reps byte-identical | yes | **PASS** |

## 7. Findings

1. **A zero-input fixed point is reached.** All five states stop changing at the `1e-10` level or
   below; `S` stays at the neutral `0.5`. This resolves the Phase 4 "no fixed point" concern.
2. **Contraction is monotone.** The change norm falls by eight orders of magnitude with zero
   window violations; the system is not oscillating around a slow manifold.
3. **Small perturbations in every state direction decay.** A/B reach machine zero; M/D leave a
   small positive tail (`6.8e-13`, `3.2e-07`) that is still below the `1e-6` threshold.
4. **Near-continuous forcing produces a quasi-fixed-point slow drift, not a limit cycle.** There
   are no direction reversals in the pre-terminal tail, the peak-to-peak amplitude is
   `1.5e-04`, and the state is bounded. The classification is `quasi_fixed_point_slow_drift`, not
   `fixed_point`, because the residual drift is above the strict fixed-point threshold.
5. **The terminal step is an artefact, not dynamics.** The final step receives 4/5 impulses
   (`0.020` vs `0.025`), inflating the reported span from `4.07e-06` to `9.91e-04`. The analysis
   reports both and classifies on the pre-terminal window.
6. **Forcing discretisation matters.** A 20-tick train is not constant forcing; the steady states
   differ by up to `0.361` in `S`. Phase 4's train arm must not be read as a constant-forcing result.

## 8. Limitations

- 1×1 grids; no spatial transport or pattern formation.
- The constant-input horizon is 12 000 s; the slow drift is small over the last 10 % but not proven
  asymptotically zero.
- The depth perturbation is still `3.16e-07` at the end; a longer horizon would be needed to decide
  whether it reaches machine zero.
- The terminal-step artefact is a schedule-boundary effect specific to this horizon/cadence.
- No parameter override was used; the result is production-default only.

## 9. Verdict

**SUPPORTED.**

- **Zero-input fixed point:** SUPPORTED.
- **Monotone contraction and perturbation decay:** SUPPORTED.
- **Sustained forcing bounded and classified:** SUPPORTED as a quasi-fixed-point slow drift; it is
  **NOT_SUPPORTED** as a limit cycle or as exact convergence within the horizon.

The Phase 4 `CONDITIONAL_RESULT` on F11 is resolved: the equilibrium exists and is stable, and the
sustained response is bounded. The only residual is the finite-horizon slow drift.

## 10. Outstanding Dependencies

- A longer constant-input horizon would decide whether the slow drift vanishes asymptotically.
- A 3×3 version would test whether spatial coupling changes the fixed point or its stability.
- Any claim about live-world forcing or event delivery remains outside the verified field core.
