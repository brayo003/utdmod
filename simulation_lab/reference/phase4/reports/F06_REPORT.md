# F06 — Spatial transport direction and boundary semantics

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F06` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F06` — Spatial transport direction and boundary semantics |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F06_spatial_transport/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F06/` |
| Runs | `simulation_lab/reference/phase4/runs/F06/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F06/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do pairwise incoming flux, absolute throughput, gradients/Laplacians and loaded
boundaries behave along a controlled strip?

## B. Hypotheses

- **H1.** Transport moves activation from high to low cells.
- **H2.** Throughput is symmetric for a symmetric gradient.
- **H3.** An unloaded boundary is never treated as a zero-state cell.
- **H4.** A steeper gradient delivers more transport to the steeper side.

## C. Design and controls

All arms are CLASS A production-default runs on a 5×1 strip.

- `F06_canonical` — centre `A=1.0`, neighbours `A=0.2`, symmetric.
- `F06_zero_gradient` — uniform state, zero gradient; null.
- `F06_asymmetric` — centre `A=1.0`, left `A=0.2`, right `A=0.6`; direction check.
- `F06_unloaded_boundary` — end cell persisted but unloaded with `A=0.2`.
- `F06_absent_boundary` — end cell absent (four loaded cells).
- `F06_zero_neighbor` — end cell persisted, unloaded, and explicitly zero (`A=0`).

The absent and zero-neighbour arms are diagnostic controls added after the initial
sweep. They separate "absent", "persisted unloaded with nonzero state", and
"persisted unloaded zero state".

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F06_absent_boundary` | 5x1 | 200 | 5 | 0 | 0 | false |
| `F06_asymmetric` | 5x1 | 200 | 5 | 0 | 0 | false |
| `F06_canonical` | 5x1 | 400 | 5 | 0 | 0 | false |
| `F06_unloaded_boundary` | 5x1 | 200 | 5 | 0 | 0 | false |
| `F06_zero_gradient` | 5x1 | 400 | 5 | 0 | 0 | false |
| `F06_zero_neighbor` | 5x1 | 200 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

Canonical: 5×1, all loaded; centre `A=1.0, M=0.5, D=0.1, B=0.2, S=0.5`; immediate
neighbours `A=0.2, M=0.1, D=0.02, B=0.05, S=0.5`; end cells `A=0`. Zero-gradient:
uniform `A=0.5, M=0.2, D=0.05, B=0.1, S=0.5`. Boundary arms: loaded set is
`(0,0)…(3,0)`; in the unloaded arm cell `(4,0)` is persisted with
`A=0.2, M=0.1, D=0.02, B=0.05`; in the zero arm it is persisted with all zero
`A/M/D/B`; in the absent arm it does not exist. Parameter hash `19c3e762…`;
contract `2f1ce0ed…`.

## E. Schedules and controls

Canonical and zero-gradient: 400 ticks, no input. Asymmetric: 200 ticks, no input.
Boundary arms: 200 ticks, no input. Recording every 5 ticks. The direction and
symmetry checks use the first integration step after initialization; the boundary
comparison aligns the three boundary arms by integration step and cell coordinate.

## F. Execution and provenance

16 runs: 3 each for canonical, zero-gradient, asymmetric and unloaded; 2 each for
absent and zero-neighbour. All are `status=OK` with complete provenance. Every
multi-replicate arm is byte-identical. The diagnostic arms have their own configs,
initial-state hashes and run directories; no prior run was overwritten.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F06_canonical` | step-1 incoming at x=0 | 4.965912e-04 | transport |
| `F06_canonical` | step-1 incoming at x=1 | 0.00874272 | transport |
| `F06_canonical` | step-1 incoming at x=2 (source) | -0.0117144 | transport |
| `F06_canonical` | step-1 incoming at x=3 | 0.00874272 | transport |
| `F06_canonical` | step-1 incoming at x=4 | 4.965912e-04 | transport |
| `F06_canonical` | direction check | 1 | bool |
| `F06_canonical` | source cell loses A | 1 | bool |
| `F06_canonical` | mirror A difference | 0 | A |
| `F06_zero_gradient` | uniform incoming | 0 | transport |
| `F06_asymmetric` | left incoming (steeper) | 0.0113756 | transport |
| `F06_asymmetric` | right incoming (shallower) | 0.00408398 | transport |
| `F06_absent_boundary` | cell 3 A, end absent | 0.243745 | A |
| `F06_zero_neighbor` | cell 3 A, end zero-state | 0.217174 | A |
| `F06_unloaded_boundary` | cell 3 A, end unloaded A=0.2 | 0.222745 | A |
| `F06_boundary_comparison` | max |A zero − A absent| | 0.110563 | A |
| `F06_boundary_comparison` | max |A unloaded − A absent| | 0.0726606 | A |
| `F06_boundary_comparison` | unloaded != zero-state | 1 | bool |
| `F06_boundary_comparison` | zero-state != absent | 1 | bool |

## H. Quantitative analysis

**Direction (H1): passed.** At the first integration step the source cell
`x=2` receives `−0.011714` (it loses activation), the adjacent cells `x=1` and `x=3`
receive `+0.008743`, and the end cells `x=0` and `x=4` receive `+0.000497`. The
source cell's activation falls from its initial value. Transport is down-gradient.

**Symmetry (H2): passed exactly.** Mirror cells `(0,4)` and `(1,3)` have a maximum
absolute activation difference of `0.0` over the sampled steps. The zero-gradient arm
has incoming transport exactly `0.0` everywhere, so the symmetric result is not an
artifact of a nonzero uniform flux.

**Asymmetry (H4): passed.** With left `A=0.2`, centre `A=1.0`, right `A=0.6`, the
left incoming is `+0.011376` and the right is `+0.004084`. The steeper side receives
more, as expected.

**Boundary semantics (H3): passed, with a subtle regional effect.** At cell `x=3`,
step 1 activation is `0.243745` when the end cell is absent, `0.217174` when the end
cell is a persisted zero-state, and `0.222745` when the end cell is persisted unloaded
with `A=0.2`. The maximum activation difference is `0.11056` (zero versus absent) and
`0.07266` (unloaded versus absent). Both differences are far above numerical noise.
The unloaded cell keeps its persisted `A=0.2` exactly (`range = 0`) and has
`loaded = false`; the zero-state cell keeps `A=0`. The two are not equivalent:
`unloaded_differs_from_zero_state = 1` and `zero_state_differs_from_absent = 1`.

The regional target at cell 3 also differs: `0.090909` (absent), `0.060606` (zero
state), `0.073131` (unloaded `A=0.2`). That is expected because the regional target
averages persistent `M`/`D`/fragility over available neighbours: the absent cell
changes the neighbour count, the zero cell contributes nothing persistent, and the
unloaded `A=0.2` cell contributes nonzero `M`/`D`. The boundary is therefore not a
zero-fill, but it is also not invisible to the regional baseline. Both statements are
true and must not be conflated.

## I. Replication and determinism

Canonical, zero-gradient, asymmetric and unloaded arms have three byte-identical
replicates; absent and zero-neighbour have two each. All trajectory hashes within an
arm match. The diagnostic arms share the same schedule hash (no input) but differ in
initial-state hash, as intended. Seeds are `none`.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Transport direction follows the gradient | 1.0 | **PASS** |  |
| 2 | Symmetric controls stay symmetric | 0.0 | **PASS** |  |
| 3 | Unloaded cells are not treated as zero-state | (1.0, 1.0) | **PASS** |  |

## K. Failure and limitation analysis

- The strip is one-dimensional; diagonal transport and 2-D Laplacians are not
  tested.
- The boundary comparison shows both transport and regional-target differences. It
  supports the claim that unloaded cells are not zero-filled, but it does not isolate
  transport from the regional baseline contribution.
- The persisted unloaded cell's `A` is not integrated (range `0`), which is the
  intended persistence semantic; it still influences neighbour fluxes through its
  persistent state.
- No world block, chunk-loading, or save-file behavior is claimed.
- No production transport equation or default was changed.

Classification: **none**. All pre-registered criteria pass. The boundary result is
reported with its regional-baseline caveat rather than as a pure transport claim.

## L. Scientific verdict

**Verdict: PASS.**

Transport follows the gradient, is exactly symmetric for a symmetric gradient, is
stronger on the steeper side, and never treats an unloaded cell as zero state. The
three-way absent / zero-state / unloaded comparison is decisive: unloaded `A=0.2`
behaves differently from both absence and a persisted zero. The regional target also
changes across these boundary conditions, which is a real coupling effect, not a
transport-creation effect.

## M. Remaining questions

1. Repeat the boundary comparison on a 2-D grid with cardinal and diagonal
   neighbours.
2. Separate the transport contribution from the regional-baseline contribution at the
   boundary with a state that has zero persistent fields.
3. Is pairwise flux conservative on a closed loaded graph once the A-sink and depth
   scaling are removed?
4. How do multiple simultaneous sources interact?
5. Does the unloaded persisted cell ever get re-integrated after a load transition?
