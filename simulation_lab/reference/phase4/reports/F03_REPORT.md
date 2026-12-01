# F03 — Memory formation, gating and diffusion

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F03` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F03` — Memory formation, gating and diffusion |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F03_memory_dynamics/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F03/` |
| Runs | `simulation_lab/reference/phase4/runs/F03/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F03/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How does memory form under sustained activity, how does it decay after input stops,
how does diffusion spread it, and when does a cell qualify against the memory gate?

## B. Hypotheses

- **H1.** Memory forms only after the production memory gate (10 s of qualifying
  activity) is satisfied.
- **H2.** Memory decays more slowly than activation after input stops.
- **H3.** Memory diffuses to loaded neighbours, with neighbour memory positive but
  below the source cell.
- **H4.** The gate qualification time depends on input intensity.

## C. Design and controls

All arms are CLASS A production-default runs.

- `F03_canonical` — 1200 ticks of sustained stone mining every 5 ticks plus two
  diamond events; formation, gate, diffusion.
- `F03_zero_input` — null control.
- `F03_initial_memory` — `M=0.5` everywhere with zero activation and zero input;
  clean memory-decay fit without a formation transient.
- `F03_short_pulse` — one stone impulse only; tests that a short pulse does not
  qualify for memory.
- `F03_long_decay` — canonical schedule extended to 24000 ticks; long decay window
  after the final input.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F03_canonical` | 3x3 | 1200 | 5 | 2 | 0 | false |
| `F03_initial_memory` | 3x3 | 2400 | 5 | 0 | 0 | false |
| `F03_long_decay` | 3x3 | 24000 | 5 | 2 | 0 | false |
| `F03_short_pulse` | 3x3 | 1200 | 5 | 1 | 0 | false |
| `F03_zero_input` | 3x3 | 1200 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

The canonical grid is 3×3, fully loaded, with
`A=0, M=0, D=0, B=0, S=0.5`. The initial-memory arm starts at `M=0.5` with no
activation. Parameter hash `19c3e762…`; contract `2f1ce0ed…`. The production memory
qualification time is `10 s`; the formation threshold is applied to activation
through the production gate. No gate or decay parameter was changed.

## E. Schedules and controls

Canonical: `MINING_STONE` every 5 ticks from 10 to 400, plus diamond at 140 and
145, then zero input to 1200. Short-pulse: one stone event at tick 20. Initial-memory:
no input, 2400 ticks. Long-decay: the canonical schedule over 24000 ticks, with the
fit window starting after the last input at tick 735 (the observed memory peak).
Recording every 5 ticks.

## F. Execution and provenance

13 runs: 3 each for canonical, zero-input, initial-memory and short-pulse; 1 for the
long-decay arm. All are `status=OK` with complete provenance. Four multi-replicate
arms are byte-identical; the long-decay arm is a single run. All runs share the same
parameter hash and contract.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F03_canonical` | first tick with M > 1e-9 | 240 | ticks |
| `F03_canonical` | memory timer at first M > 0 (s) | 10.25 | s |
| `F03_canonical` | gate value at first M > 0 | 0.05 | gate |
| `F03_canonical` | maximum centre M | 0.137555 | M |
| `F03_canonical` | maximum left-neighbour M | 0.0235561 | M |
| `F03_canonical` | maximum upper-neighbour M | 0.0235561 | M |
| `F03_canonical` | maximum diagonal-neighbour M | 0.0142788 | M |
| `F03_short_pulse` | maximum M after one pulse | 0 | M |
| `F03_initial_memory` | fitted M half-life (s) | 451.024 | s |
| `F03_initial_memory` | M decay fit r² | 0.999999 | r2 |
| `F03_initial_memory` | M monotonicity violations | 0 | steps |
| `F03_long_decay` | long-window M half-life (s) | 277.1 | s |
| `F03_long_decay` | long-window M fit r² | 0.995213 | r2 |
| `F03_long_decay` | long-window violations | 0 | steps |
| `F03_vs_F02` | M half-life / A half-life | 43.4924 | ratio |

## H. Quantitative analysis

**Gate timing (H1): passed.** The first nonzero memory appears at tick `240`, when
the memory timer is `10.25 s` and the gate is `0.05`. This is the first recorded
sample after the `10 s` qualification boundary; no memory exists before it. A single
stone pulse produces `M = 0` for the entire 1200-tick short-pulse run, confirming that
a short event does not qualify. The gate is a formation condition, not a persistence
condition: after input stops the gate falls to zero while memory persists. The
canonical arm has 697 records with gate `< 1e-12` and `M > 1e-9`, with maximum
`0.13536` at zero gate. That is expected and is not a gate violation.

**Diffusion (H3): passed.** Peak centre memory is `0.13755`; the cardinal neighbours
reach `0.02356` and the diagonal neighbour `0.01428`. All neighbours are positive and
strictly below the centre, with the diagonal weakest. Diffusion therefore spreads
memory to loaded cells without overtaking the source.

**Decay (H2): passed.** The clean initial-memory arm decays with half-life `451.0 s`
and `r² = 1.0000`, with zero monotonicity violations. The long-decay arm, fitted after
the final input at tick 735, gives half-life `277.1 s` and `r² = 0.9952`, also with
zero violations. Both are far slower than the activation half-life `10.37 s`; the
ratio using the clean initial-memory fit is `43.49`, and using the long-decay fit is
`26.7`. The two memory estimates differ because the initial-memory arm starts with a
uniform `M = 0.5` and includes neighbour diffusion, whereas the long-decay fit starts
from a spatially structured post-input profile. Neither is a violation; the
production claim is only that memory decays more slowly than activation, which holds
by a large margin.

**Gate-intensity dependence (H4): not tested.** The specification's hypothesis says
qualification time depends on input intensity, but only one qualifying intensity and
one non-qualifying short pulse were run. The data show that qualification happens just
after 10 s at the canonical intensity and does not happen for a single pulse; they do
not establish a functional dependence on intensity.

## I. Replication and determinism

Canonical, zero-input, initial-memory and short-pulse arms each have three
byte-identical replicates. Long-decay is a single run. The formation tick and
diffusion values are identical across canonical replicates; decay fits use one
trajectory per arm and are not presented as independent samples. Seeds are `none`.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Memory forms only above the 10 s production gate | 10.25 | **PASS** |  |
| 2 | Monotone post-input memory decay | (0.0, 0.0) | **PASS** |  |
| 3 | Diffusion toward loaded neighbours | (0.0235561252804726, 0.1375548106818918) | **PASS** |  |
| 4 | Memory decays more slowly than activation | 43.49241456323519 | **PASS** |  |

The acceptance criteria do not include the intensity-dependence clause of H4; it is
reported as untested rather than used to fail the family.

## K. Failure and limitation analysis

- Only one qualifying intensity was run, so H4 (intensity-dependent qualification
  time) is not established.
- The initial-memory arm is an artificial uniform state; its half-life is a clean
  decay measurement, not a formation-to-decay lifecycle.
- The long-decay arm is a single run and its fit window starts at the observed peak,
  which is a post-hoc choice; the clean initial-memory fit is the stronger decay
  evidence.
- The 3×3 fully loaded grid does not test unloaded-neighbour diffusion or boundary
  memory.
- The gate is tested at its production value only; no threshold sensitivity is
  authorized in CLASS A.

Classification: **none**. All pre-registered acceptance criteria pass; the untested
intensity clause is a scope limitation, not a failure.

## L. Scientific verdict

**Verdict: PASS.**

Memory forms only after the `10 s` production gate, a short pulse forms none, memory
diffuses to loaded neighbours in the correct order, and post-input memory decays
monotonically with a half-life of `451 s` (clean fit) or `277 s` (long window), both
far slower than the `10.37 s` activation half-life. The hypothesis that qualification
time depends on input intensity is not tested and is not claimed.

## M. Remaining questions

1. How does qualification time vary with sustained input intensity near the gate?
2. Does the memory decay half-life depend on the spatial profile at input cessation?
3. How does memory cross an unloaded boundary, and is it conserved?
4. Does repeated formation/decay cycling leave a residual memory floor?
5. Can the gate be reached by walking alone, or only by mining?
