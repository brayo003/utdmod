# F02 — Activation response, clamp and decay

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F02` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F02` — Activation response, clamp and decay |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F02_activation_dynamics/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F02/` |
| Runs | `simulation_lab/reference/phase4/runs/F02/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F02/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How does activation respond to impulse magnitude, susceptibility, coupling, decay
and transport, and does the production clamp hold at the upper boundary?

## B. Hypotheses

- **H1.** Activation rises monotonically with impulse magnitude below the clamp.
- **H2.** No activation value exceeds the production clamped maximum.
- **H3.** Without input, activation decays monotonically.
- **H4.** Transport redistributes activation from a disturbed cell but never creates
  activation in an unloaded cell.

## C. Design and controls

All arms are CLASS A production-default runs.

- `F02_canonical` — magnitude ladder: stone at tick 20, diamond at 50, ancient debris
  at 80, 120 and 160, then walking.
- `F02_zero_input` — null decay from the canonical initial activation.
- `F02_single_impulse_decay` — one stone impulse at tick 20, then clean decay.
- `F02_clamp` — one `CUSTOM` impulse of magnitude `10.0`.
- `F02_clamp_strong` — one `CUSTOM` impulse of magnitude `100.0`; added after the
  first clamp arm proved too weak to reach the clamp.
- `F02_unloaded_boundary` — a persisted unloaded centre cell with a diamond impulse
  delivered to loaded neighbours.

The strong-clamp arm is a diagnostic arm added after the initial sweep. It changes
only the declared input magnitude, not any production parameter or equation.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F02_canonical` | 3x3 | 400 | 5 | 2 | 0 | false |
| `F02_clamp` | 3x3 | 100 | 5 | 1 | 0 | false |
| `F02_clamp_strong` | 3x3 | 100 | 5 | 1 | 0 | false |
| `F02_single_impulse_decay` | 3x3 | 400 | 5 | 1 | 0 | false |
| `F02_unloaded_boundary` | 3x3 | 200 | 5 | 1 | 0 | false |
| `F02_zero_input` | 3x3 | 400 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

The canonical grid is 3×3, fully loaded, with
`A=0.05, M=0, D=0, B=0, S=0.5`. The unloaded-boundary arm removes the centre chunk
from the loaded set and initializes it at `A=0`; the impulse is applied at radius `0`
so it cannot directly target the unloaded cell. Parameter hash is `19c3e762…`;
contract `2f1ce0ed…`; `v2ClampMax = 4.0`. The analysis uses tolerance `1e-12` for
clamp breaches and exact equality for a clamp hit.

## E. Schedules and controls

Canonical: 400 ticks, impulses at ticks 20/50/80/120/160, `WALK` every 10 ticks
from 240 to 300. Clamp arms: 100 ticks, one impulse at tick 20. Single-impulse arm:
400 ticks, one stone impulse at tick 20. Unloaded arm: 200 ticks, one diamond impulse
at tick 20. Recording is every 5 ticks. The decay envelope is fitted from the
single-impulse tail after tick 20.

## F. Execution and provenance

17 runs: 3 each for canonical, zero-input, single-impulse, clamp and unloaded; 2 for
the strong-clamp diagnostic. All 17 runs are `status=OK`. Contract, reference-source,
parameter, initial-state and schedule hashes are complete. The canonical arm has
three byte-identical replicates; the strong-clamp arm has two.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F02_canonical` | peak A after stone | 0.0497858 | A |
| `F02_canonical` | peak A after diamond | 0.0531521 | A |
| `F02_canonical` | peak A after ancient debris | 0.0581905 | A |
| `F02_canonical` | maximum activation | 0.063206 | A |
| `F02_canonical` | values above v2ClampMax | 0 | records |
| `F02_clamp` | maximum A, impulse 10.0 | 0.782616 | A |
| `F02_clamp_strong` | maximum A, impulse 100.0 | 4 | A |
| `F02_clamp_strong` | records at exactly A = 4.0 | 1 | records |
| `F02_single_impulse_decay` | fitted decay half-life (s) | 10.3702 | s |
| `F02_single_impulse_decay` | fitted decay rate (1/s) | 0.0668404 | 1/s |
| `F02_single_impulse_decay` | decay fit r² | 0.999299 | r2 |
| `F02_single_impulse_decay` | decay monotonicity violations | 0 | steps |
| `F02_unloaded_boundary` | unloaded centre A range | 0 | A |
| `F02_unloaded_boundary` | maximum loaded-neighbour A | 0.0516879 | A |

## H. Quantitative analysis

**Magnitude response (H1): passed.** The first-event peaks are strictly ordered
`0.04979` (stone) `< 0.05315` (diamond) `< 0.05819` (ancient debris). The canonical
maximum over the whole run is `0.06321`. The response is monotone in impulse
magnitude below the clamp; no saturation or reversal appears in this range.

**Clamp (H2): passed, but the margin matters.** An impulse of `10.0` produces a
maximum of only `0.78262`, nowhere near the clamp. The stronger `100.0` diagnostic
produces exactly `A = 4.0` on one record and zero breaches. The clamp is therefore
effective and exact at the boundary, but a "large" impulse of `10.0` does not test it;
the strong arm is necessary evidence. This is a design finding, not a numerical
failure: the clamp is applied at the production maximum, not at a soft knee.

**Decay (H3): passed.** The single-impulse tail is non-increasing with zero
violations. A pure exponential fit gives rate `0.066840 s⁻¹`, half-life
`10.370 s`, and `r² = 0.99930`. The zero-input arm independently decays from `0.05`
to `0.01358` over 20 s, consistent with the same envelope. No driven decay window
was contaminated by overlapping inputs because the single-impulse arm has only one
impulse.

**Transport and unloaded boundary (H4): passed.** The unloaded centre cell has
`loaded = false`, `A = 0.0` at every recorded step, and a range of exactly `0`.
Loaded neighbours reach `A = 0.05169`, above their initial `0.05`, so activation is
redistributed but not created in the unloaded cell. The unloaded cell is persisted and
not integrated, which is the intended boundary semantic.

## I. Replication and determinism

All five multi-replicate arms are byte-identical: canonical (3), zero-input (3),
single-impulse (3), clamp (3), unloaded (3). Strong-clamp has two byte-identical
replicates. Seeds are `none`. Replicate agreement is determinism evidence, not
independent sampling; the trajectory measurements themselves come from single
deterministic runs and are reported as such.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Monotone response below the clamp | 1.0 | **PASS** |  |
| 2 | No value above the clamped maximum; clamp exercised | (0.0, 1.0) | **PASS** |  |
| 3 | Monotone decay envelope | 0.0 | **PASS** |  |
| 4 | Transport does not create activation in an unloaded cell | (0.0, 0.0516878677915315) | **PASS** |  |

## K. Failure and limitation analysis

- The clamp is only exercised by a `100.0` impulse; the `10.0` arm is a useful
  negative control but should not be described as a clamp test.
- The magnitude ladder covers three mining types and five events; it is not a
  continuous dose-response curve.
- Decay is fitted at one initial amplitude. Amplitude-dependent decay is not tested.
- The unloaded-boundary arm tests a single persisted cell on a 3×3 grid; larger
  boundaries and diagonal neighbours are outside this family.
- No production default or equation was modified. The strong-clamp arm is an input
  change only.

Classification: **none**. All pre-registered criteria are satisfied and the only
limitations are scope, not failures.

## L. Scientific verdict

**Verdict: PASS.**

Activation responds monotonically to impulse magnitude below the clamp, never
exceeds `v2ClampMax = 4.0`, reaches the clamp exactly under a sufficient impulse,
decays monotonically with a clean `10.37 s` half-life (`r² = 0.9993`), and is not
created in a persisted unloaded cell. The `10.0` clamp arm is retained as evidence
that a merely "large" impulse is insufficient to reach the boundary; the `100.0`
diagnostic is the actual clamp test.

## M. Remaining questions

1. Where is the lower edge of the clamp? A bisection between `10.0` and `100.0`
   would locate the first clamp hit.
2. Does the decay half-life depend on initial amplitude or neighbour coupling?
3. How does transport behave with multiple simultaneous sources and a larger loaded
   boundary?
4. Do diamond/ancient peaks order identically under repeated impulses rather than
   first events?
5. Is there a soft saturation before the hard clamp that the current sampling would
   miss?
