# F07 — Aspect and modal-filter dynamics

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F07` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F07` — Aspect and modal-filter dynamics |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F07_aspect_modal_dynamics/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F07/` |
| Runs | `simulation_lab/reference/phase4/runs/F07/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F07/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do per-aspect intensity and exposure respond to scheduled aspect inputs, how do
the production filter time constants behave, and are aspects independent?

## B. Hypotheses

- **H1.** Each aspect rises only when its own input is scheduled.
- **H2.** Cross-aspect leakage stays at the production zero.
- **H3.** Exposure filters lag intensity with the configured time constants.
- **H4.** The filter response is monotone after the last input.

## C. Design and controls

All arms are CLASS A production-default runs on a 3×3 fully loaded grid.

- `F07_canonical` — modal enabled, explicit EXTRACTIVE/ARCANE/BIOLOGICAL/COMBATIVE
  aspects plus periodic `MINING_STONE`.
- `F07_modal_disabled` — identical schedule with modal integration disabled; null.
- `F07_no_aspect_inputs` — modal enabled, no explicit aspects, only
  `MINING_STONE`; tests event-derived EXTRACTIVE without aspect leakage.
- `F07_single_aspect` — one explicit EXTRACTIVE input; channel isolation.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F07_canonical` | 3x3 | 400 | 5 | 1 | 1 | true |
| `F07_modal_disabled` | 3x3 | 400 | 5 | 1 | 1 | false |
| `F07_no_aspect_inputs` | 3x3 | 400 | 5 | 1 | 0 | true |
| `F07_single_aspect` | 3x3 | 400 | 5 | 0 | 1 | true |

## D. Initial conditions and parameters

Initial state is `A=0, M=0, D=0, B=0, S=0.5` everywhere. Parameter hash
`19c3e762…`; contract `2f1ce0ed…`. Modal integration is the only switch varied
between canonical and modal-disabled; it is a declared execution mode, not a
production parameter override. The analysis reads the six production aspect channels:
industrial, entropic, thermal, arcane, biological and hydrological.

## E. Schedules and controls

Canonical: EXTRACTIVE at tick 20, ARCANE at 20, BIOLOGICAL at 120, COMBATIVE at
220 (2×1 area), plus `MINING_STONE` every 20 ticks from 20 to 380; 400 ticks.
Modal-disabled: same schedule, modal off. No-aspect: only the mining range. Single
aspect: one EXTRACTIVE input at tick 20. Recording every 5 ticks. The decay window
starts after the final mining input at tick 380; the fit uses records after tick 385.

## F. Execution and provenance

12 runs: 3 replicates for each of the four arms. All are `status=OK`, all share the
same parameter hash and contract, and all four arms are byte-identical across
replicates. Logs and raw trajectories are preserved under the F07 run directory.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F07_canonical` | industrial maximum | 0.762363 | intensity |
| `F07_canonical` | entropic maximum | 0.0909091 | intensity |
| `F07_canonical` | thermal maximum | 0 | intensity |
| `F07_canonical` | arcane maximum | 0.0384615 | intensity |
| `F07_canonical` | biological maximum | 0.047619 | intensity |
| `F07_canonical` | hydrological maximum | 0 | intensity |
| `F07_canonical` | thermal + hydrological | 0 | intensity |
| `F07_canonical` | active channel count | 4 | channels |
| `F07_canonical` | industrial intensity peak tick | 380 | ticks |
| `F07_canonical` | industrial exposure peak tick | 400 | ticks |
| `F07_canonical` | exposure lags intensity | 1 | bool |
| `F07_canonical` | post-input monotonicity violations | 0 | steps |
| `F07_modal_disabled` | all channels identically zero | 1 | bool |
| `F07_no_aspect_inputs` | industrial from mining only | 0.747515 | intensity |
| `F07_no_aspect_inputs` | other channels zero | 1 | bool |
| `F07_single_aspect` | single-aspect industrial maximum | 0.0740741 | intensity |
| `F07_single_aspect` | other channels zero | 1 | bool |

## H. Quantitative analysis

**Channel sourcing (H1, H2): passed.** The canonical arm activates exactly four
channels: industrial `0.76236`, entropic `0.090909`, arcane `0.038462`, biological
`0.047619`; thermal and hydrological remain exactly `0`. The sum of the two
sourceless channels is `0`. The no-aspect-input arm, which schedules only
`MINING_STONE`, reaches industrial `0.74752` while every other channel remains
exactly `0`. `MINING_STONE` is itself an EXTRACTIVE event source, so this is
event-derived EXTRACTIVE, not cross-aspect leakage. The single-aspect arm reaches
industrial `0.074074` and zero on all other channels. The modal-disabled arm is
identically zero on all six channels. These four arms together separate scheduling,
event derivation, and modal gating.

**Filter lag (H3): passed in the weak sense.** Industrial intensity peaks at tick
`380`, the last mining input; industrial exposure peaks at tick `400`, a lag of
20 ticks (`1.0 s`). Exposure maximum is `0.30269`. This is a measured lag, but the
family does not fit the production filter time constants. The specification asks how
the configured time constants behave; the report can say the exposure filter is
slower than intensity, not that a particular time constant was recovered.

**Monotone decay (H4): passed.** After the final input at tick 380, the industrial
intensity is non-increasing with zero violations in the window beginning at tick 385.
The other active channels follow their own forced windows; the aggregate decay check
is reported for the dominant industrial channel.

**Channel magnitudes.** Entropic is driven by the COMBATIVE aspect, arcane and
biological by one-time explicit inputs. The industrial channel dominates because it
receives both repeated mining and an explicit EXTRACTIVE input. No channel shows a
response without a scheduled source.

## I. Replication and determinism

All four arms have three byte-identical replicates. Seeds are `none`. The
modal-disabled arm shares the schedule hash with canonical but differs in the modal
execution flag, so its zero result is a gating result, not a schedule artifact.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Only scheduled aspects move | 0.0 | **PASS** |  |
| 2 | No response without modal input | 1.0 | **PASS** |  |
| 3 | Filter response is monotone | 0.0 | **PASS** |  |
| 4 | Exposure lags intensity | 1.0 | **PASS** |  |
| 5 | Event-derived EXTRACTIVE is not cross-aspect leakage | 0.747515168552493 | **PASS** |  |

Criterion 4 (exposure lag) passes on the 20-tick peak lag. No criterion requires a
numerical filter-time-constant fit, so the absence of that fit is a limitation rather
than an acceptance failure.

## K. Failure and limitation analysis

- The filter time constants are not fitted; only the peak lag is measured.
- Only four of the six channels have production event sources in this schedule.
  Thermal and hydrological are correctly zero, but their dynamics cannot be tested.
- The 3×3 grid and single aspect magnitudes do not explore nonlinear filter response.
- The no-aspect arm still receives `MINING_STONE`; it is not a truly source-free arm.
- No live event-entry hook or Minecraft event is used; aspects are scheduled inputs.
- No production modal or aspect equation was changed.

Classification: **none**. All acceptance criteria pass; the time-constant fit is a
scope limitation.

## L. Scientific verdict

**Verdict: PASS.**

Only scheduled/event-sourced aspects move, cross-aspect leakage is exactly zero, the
modal-disabled null is identically zero, exposure lags intensity by 20 ticks, and the
industrial filter decays monotonically after the final input. The event-derived
industrial response from mining alone is correctly distinguished from cross-aspect
leakage. The production filter time constants are not numerically recovered, which
limits the strength of the "configured time constants" claim but does not fail a
pre-registered criterion.

## M. Remaining questions

1. Fit the intensity and exposure filter time constants from a step or impulse
   response.
2. Add sourced thermal and hydrological schedules to exercise those channels.
3. Test simultaneous aspects for nonlinear cross-talk at higher amplitudes.
4. Does modal gating suppress only integration, or also event accumulation?
5. How do aspect histories feed the regional baseline when that coupling is enabled?
