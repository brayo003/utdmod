# F13 — Relaxation and recovery

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F13` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F13` — Relaxation and recovery |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F13_relaxation_recovery/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F13/` |
| Runs | `simulation_lab/reference/phase4/runs/F13/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F13/` |
| Family verdict | **CONDITIONAL_RESULT** |
| Failure classification | **SCIENTIFIC_FAILURE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do activation, memory, depth, baseline and tension decay from a disturbed state,
and does ongoing low-level input slow or prevent recovery?

## B. Hypotheses

- **H1.** A disturbed state relaxes monotonically toward neutral without input.
- **H2.** The same state under ongoing low-level input reaches a higher quasi-steady
  residual.
- **H3.** The slowest recovery mode sets the required observation horizon.

## C. Design and controls

All arms are CLASS A production-default runs on a 1×1 fully loaded grid.

- `F13_canonical` — disturbed state, zero input, 2000 ticks (100 s).
- `F13_neutral_baseline` — all-zero state, zero input; null.
- `F13_with_input` — same disturbed state with periodic `WALK` input, 2000 ticks.
- `F13_long_relax` — disturbed state, zero input, 24000 ticks (1200 s).
- `F13_long_with_input` — same with periodic `WALK` to 24000 ticks.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F13_canonical` | 1x1 | 2000 | 5 | 0 | 0 | false |
| `F13_long_relax` | 1x1 | 24000 | 5 | 0 | 0 | false |
| `F13_long_with_input` | 1x1 | 24000 | 5 | 1 | 0 | false |
| `F13_neutral_baseline` | 1x1 | 2000 | 5 | 0 | 0 | false |
| `F13_with_input` | 1x1 | 2000 | 5 | 1 | 0 | false |

## D. Initial conditions and parameters

Disturbed state: `A=0.80, M=0.70, D=0.40, B=0.60, S=0.5`. Neutral baseline:
all zero. Parameter hash `19c3e762…`; contract `2f1ce0ed…`. Input arms use the
production `WALK` event at a 10-tick cadence; no parameter override is used. The
canonical horizon is `100 s`; the long horizon is `1200 s`.

## E. Schedules and controls

Canonical and with-input: 2000 ticks. Long arms: 24000 ticks. Input ranges are
`10..1990` and `10..23990` every 10 ticks. Recording every 5 ticks. Decay fits use the
full zero-input trajectory; the long-relax fit is the authoritative slow-mode fit.
`D_early_rise` is the maximum early (`t ≤ 400` ticks) value minus the initial value.

## F. Execution and provenance

11 runs: 3 each for canonical, neutral and with-input; 1 each for the two long
arms. All are `status=OK` with complete provenance. The three replicated arms are
byte-identical. The long arms are single runs. No persistence-across-restart claim is
made; only the in-run trajectory is measured.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F13_canonical` | canonical horizon (s) | 100 | s |
| `F13_canonical` | canonical final A | 1.387639e-06 | A |
| `F13_canonical` | canonical final M | 0.633655 | M |
| `F13_canonical` | canonical final D | 0.40715 | D |
| `F13_canonical` | canonical final B | 0.461168 | B |
| `F13_canonical` | canonical final T | 0.182163 | T |
| `F13_canonical` | T monotonicity violations | 0 | steps |
| `F13_canonical` | M monotonicity violations | 10 | steps |
| `F13_canonical` | D monotonicity violations | 103 | steps |
| `F13_canonical` | D early rise | 0.0139706 | D |
| `F13_long_relax` | long-relax D half-life (s) | 2064.54 | s |
| `F13_long_relax` | D fit r² | 0.997409 | r2 |
| `F13_long_relax` | long-relax T half-life (s) | 1092.47 | s |
| `F13_long_relax` | T fit r² | 0.963943 | r2 |
| `F13_long_relax` | long-relax M half-life (s) | 568.513 | s |
| `F13_design` | canonical horizon / D half-life | 0.048437 | ratio |
| `F13_input_contrast` | T residual, canonical input contrast | 0.00299923 | local_tension |
| `F13_long_input_contrast` | T residual, long input contrast | 0.00678251 | local_tension |
| `F13_long_input_contrast` | D residual, long input contrast | 0.0272177 | D |

## H. Quantitative analysis

**Tension decay (H1, partial): passed.** Local tension is monotone non-increasing
with zero violations in both the canonical and long zero-input arms. It falls from a
disturbed initial state to `0.18216` at 100 s and `0.09296` at 1200 s. Activation is
also monotone, from `0.8` to `1.39e-6` at 100 s and essentially zero at 1200 s.

**Memory and depth decay (H1, failed as pre-registered):** memory has 10 monotonicity
violations in the canonical arm and 10 in the long arm; depth has 103 violations in
both. Depth shows an early rise of `0.01397` before decaying. The activation and
memory source terms feed depth for a short interval after the disturbance, so depth
first rises and then erodes; memory shows smaller local wiggles from diffusion. These
are reproducible features of the production dynamics, not numerical noise, and they
falsify the pre-registered "monotone M and D decay without input" criterion.

**Slow-mode horizon (H3, inconclusive).** The canonical 100 s horizon is only
`0.0484` of the accepted long-relax D half-life `2064.5 s` (`r² = 0.9974`). The
canonical D fit is not identifiable (`half-life 9536 s`, `r² = 0.102`), so it must not
be quoted as a recovery time. The long-relax fits give `T` half-life `1092.5 s`
(`r² = 0.9639`), `M` `568.5 s`, `B` `1057.6 s`, and `A` `5.64 s`. The family observes
only about `0.58` of a D half-life even in the long arm; full recovery is not
demonstrated.

**Ongoing input (H2): passed.** At the canonical horizon the input arm's tension
residual is `+2.999e-3` above zero-input; at the long horizon it is `+6.783e-3`.
Memory, depth, baseline and activation residuals are all positive as well
(`+3.42e-3`, `+2.72e-2`, `+1.25e-2`, `+4.72e-3` respectively in the long arm). The
input arm is not monotone in activation, tension or depth (133, 129 and 115
violations), which is expected because the input is periodic. The correct claim is a
higher reproducible residual, not a higher equilibrium.

**Neutral baseline.** The all-zero arm remains exactly zero for every field with zero
violations, a clean null.

## I. Replication and determinism

Canonical, neutral and with-input each have three byte-identical replicates. The
long arms are single runs. Replicate agreement establishes determinism; the long
half-life fits are single-trajectory estimates and are labelled as such. No
measurement from one trajectory is treated as an independent sample.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Monotone tension decay without input | 0.0 | **PASS** |  |
| 2 | Monotone M and D decay without input | (10.0, 103.0) | **FAIL** | SCIENTIFIC_FAILURE |
| 3 | Higher reproducible residual with ongoing input | 0.0029992269881377875 | **PASS** |  |
| 4 | Horizon covers the slowest recovery | 0.04843696387713385 | **INCONCLUSIVE** | INCONCLUSIVE |

Criterion 2 fails on the pre-registered monotonicity requirement for M and D.
Criterion 4 is `INCONCLUSIVE` because the canonical horizon covers only `4.8 %` of the
slowest fitted half-life.

## K. Failure and limitation analysis

- The monotone-decay criterion is falsified by reproducible M/D non-monotonicity.
  This is a scientific failure of that hypothesis, not an implementation failure.
- The canonical D fit is unreliable (`r² = 0.102`); quoting its `9536 s` half-life
  would overstate the evidence. Only the long-relax fit is used.
- Even the long arm covers only `0.58` of a D half-life. Full recovery, and any
  claim about return to neutral, is not established.
- The ongoing input is periodic `WALK`, not a constant continuous source; the residual
  comparison is valid at matched horizons but not an equilibrium comparison.
- The 1×1 grid excludes spatial diffusion and boundary effects.
- No production equation or default was changed.

Classification: **SCIENTIFIC_FAILURE** for the monotone M/D hypothesis;
**INCONCLUSIVE** for the horizon. Overall family verdict:
**CONDITIONAL_RESULT**.

## L. Scientific verdict

**Verdict: CONDITIONAL_RESULT / SCIENTIFIC_FAILURE.**

Tension decays monotonically and ongoing input produces a higher reproducible
residual, so the coarse recovery direction is correct. But memory and depth are not
monotone: depth rises by `0.01397` before eroding and has 103 non-monotone steps,
memory has 10. The canonical horizon covers only `4.8 %` of the long-relax D half-life
(`2064.5 s`), so the family cannot claim recovery to neutral. It supports monotone
tension/activation decay and input-elevated residuals, not monotone recovery of all
states.

## M. Remaining questions

1. Run the disturbed state for several D half-lives (hours) and fit the full
   multi-exponential recovery.
2. Isolate the early depth rise: is it a source term, a diffusion influx, or a
   scheduler artifact?
3. Replace periodic `WALK` with a constant continuous input to compare quasi-steady
   residuals cleanly.
4. Test spatial disturbances on a multi-cell grid, not only a 1×1 cell.
5. Does a server restart preserve the residual state, or does persistence reset it?
