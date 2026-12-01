# F05 — Baseline and regional coupling

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F05` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F05` — Baseline and regional coupling |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F05_b_regional_coupling/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F05/` |
| Runs | `simulation_lab/reference/phase4/runs/F05/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F05/` |
| Family verdict | **CONDITIONAL_RESULT** |
| Failure classification | **INCONCLUSIVE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do local baseline drive, regional pull and aspect-history coupling move the
baseline `B` across multi-cell neighbourhoods?

## B. Hypotheses

- **H1.** A disturbed centre raises neighbouring baselines through regional pull.
- **H2.** The centre-to-edge gradient smooths over time.
- **H3.** The neighbourhood response is weaker at the loaded boundary.
- **H4 (mechanism).** The regional target is driven by persistent `M`/`D`/fragility
  states, not by transient activation or by `B` itself.

## C. Design and controls

All arms are CLASS A production-default runs on a 5×5 fully loaded grid.

- `F05_canonical` — canonical 2×2 mining followed by walking.
- `F05_zero_input` — uniform baseline, no input.
- `F05_center_only` — 2×2 centre mining only, no walking.
- `F05_initial_center` — `B=0.6` at the centre, `B=0.1` elsewhere, no input. This is
  the B-only perturbation: it tests whether `B` itself creates regional pull.
- `F05_persistent_center` — `M=0.5`, `D=0.3` at the centre, blank baseline, no input.
  This is the correct regional-pull test because the regional target consumes
  persistent M/D/fragility.

The B-only and persistent-centre arms are diagnostic arms added after the initial
sweep. They change only initial state, not production parameters.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F05_canonical` | 5x5 | 800 | 5 | 1 | 0 | false |
| `F05_center_only` | 5x5 | 800 | 5 | 1 | 0 | false |
| `F05_initial_center` | 5x5 | 800 | 5 | 0 | 0 | false |
| `F05_persistent_center` | 5x5 | 800 | 5 | 0 | 0 | false |
| `F05_zero_input` | 5x5 | 800 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

Canonical: `A=0, M=0, D=0, B=0.30, S=0.5` everywhere. B-only centre:
`B=0.60` at `(2,2)`, `B=0.10` elsewhere, all persistent fields zero. Persistent centre:
`M=0.50`, `D=0.30` at `(2,2)`, all other fields zero and `B=0` initially. Parameter
hash `19c3e762…`; contract `2f1ce0ed…`. The regional baseline uses a Moore
neighbourhood including the centre and skips null/unloaded samples; it never
zero-fills a missing neighbour. `B` is not a term in `persistentContribution`.

## E. Schedules and controls

Canonical: `MINING_STONE` in a 2×2 area every 5 ticks from 10 to 300, then `WALK`
in a 2×2 area every 10 ticks from 320 to 700; 800 ticks. Centre-only: the same mining
without walking. B-only and persistent-centre: no input, 800 ticks. Recording every
5 ticks.

## F. Execution and provenance

14 runs: 3 each for canonical, zero-input, centre-only and B-only; 2 for the
persistent-centre diagnostic. All are `status=OK` with complete provenance. All
multi-replicate arms are byte-identical. No run was overwritten and no production
default was changed.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F05_canonical` | canonical maximum regional target | 0.0228112 | B |
| `F05_canonical` | final regional-target spread | 0.0222607 | B |
| `F05_zero_input` | zero-input regional target | 0 | B |
| `F05_initial_center` | regional target from B-only perturbation | 0 | B |
| `F05_initial_center` | B change at B-only centre | -0.519816 | B |
| `F05_initial_center` | B change at cardinal neighbour, B-only | -0.086636 | B |
| `F05_persistent_center` | B change at persistent centre | 0.20561 | B |
| `F05_persistent_center` | B change at cardinal neighbour | 0.00551545 | B |
| `F05_persistent_center` | B change at corner | 1.088477e-06 | B |
| `F05_persistent_center` | corner / adjacent response | 1.973504e-04 | ratio |
| `F05_persistent_center` | centre regional target, initial | 0.0213105 | B |
| `F05_persistent_center` | centre regional target, final | 0.0128055 | B |
| `F05_persistent_center` | adjacent regional target, final | 0.0121449 | B |
| `F05_persistent_center` | corner regional target, final | 1.510573e-05 | B |

## H. Quantitative analysis

**Mechanism (H4): passed as a negative result.** A B-only centre perturbation of
`+0.5` produces `regional_target = 0.0` everywhere at every step. `B` itself does not
create regional pull, exactly as the production `RegionalBaseline` contract requires:
the target is a mean of normalized `M`, normalized `D`, and fragility `(0.5 − S)+`.
The B-only arm still relaxes locally: the centre falls from `0.60` to about `0.0802`
(`ΔB = −0.5198`), and every non-centre cell falls from `0.10` to `0.01336`
(`ΔB = −0.08664`). That uniform local relaxation is not a regional response; it is
the baseline's own decay toward its local target. Reporting it as "regional coupling"
would be wrong.

**Regional pull (H1): passed with the persistent perturbation.** The M/D centre
raises the centre baseline by `+0.20561`, the cardinal neighbour by `+0.005515`, and
the corner by `+1.09e-6`. The corner/adjacent ratio is `1.97e-4`, so the response is
strongly distance-decaying. The centre and adjacent cells both rise; the sign is
correct.

**Gradient smoothing (H2): supported but not fitted.** The centre regional target
starts at `0.02131` and falls to `0.01281` over 800 ticks; the adjacent target falls
from `0.02131` to `0.01214`; the corner rises from `0` to `1.51e-5`. This is
consistent with smoothing and spreading, but the family did not pre-register a
gradient half-life and no exponential fit is claimed. The canonical final regional
spread is `0.02226`.

**Boundary attenuation (H3): not tested.** Every F05 arm loads the full 5×5 grid.
There is no unloaded boundary, so the specification's "weaker response at the loaded
boundary" criterion has no contrast. It is recorded as `NOT_TESTED` and is the reason
the family cannot be a clean PASS even though the interior coupling result is strong.

## I. Replication and determinism

Canonical, zero-input, centre-only and B-only each have three byte-identical
replicates; persistent-centre has two. All trajectory hashes within an arm match. The
B-only and persistent-centre arms use the same schedule hash (no input) but different
initial-state hashes, which is correct: the perturbation is an initial condition, not
a schedule difference. Seeds are `none`.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | A B-only perturbation creates no regional target | 0.0 | **PASS** |  |
| 2 | Neighbourhood baseline response with correct sign | (1.0, 1.0) | **PASS** |  |
| 3 | Weaker response with distance | 0.00019735044990080213 | **PASS** |  |
| 4 | Weaker response at the loaded boundary | nan | **NOT_TESTED** | INCONCLUSIVE |

Criterion 4 is `NOT_TESTED` because no arm has an unloaded boundary. The family
therefore cannot satisfy the full pre-registered design, even though the interior
mechanism criteria pass.

## K. Failure and limitation analysis

- The original canonical and B-only arms cannot test regional pull; only the
  post-sweep persistent M/D arm does. This is documented rather than hidden.
- The B-only arm is a useful negative control: it shows `B` is not an input to the
  regional target, but its local decay must not be mistaken for regional coupling.
- Boundary attenuation is untested because every arm loads the full grid.
- The 5×5 grid is small relative to the Moore radius; a 5×5 neighbourhood overlaps
  heavily, so the corner response is a weak, partially diluted signal.
- Aspect-history coupling was not activated in any arm.
- No production baseline equation or default was changed.

Classification: **INCONCLUSIVE** for the family because the boundary criterion is
untested. The interior regional-pull mechanism itself passes.

## L. Scientific verdict

**Verdict: CONDITIONAL_RESULT / INCONCLUSIVE.**

The interior regional-pull mechanism is validated: a persistent M/D centre raises the
centre and its neighbours with the correct sign and a steep distance decay
(`corner/adjacent = 1.97e-4`), while a B-only perturbation produces no regional target
at all. The B-only arm also documents the expected local baseline decay and must not
be interpreted as coupling. The pre-registered boundary-attenuation criterion cannot
be evaluated because all arms load the full 5×5 grid. The family is therefore
conditional, not a clean pass.

## M. Remaining questions

1. Add a loaded-boundary arm with an unloaded ring and measure the same centre
   response at the boundary.
2. How does the regional response scale with Moore radius and grid size?
3. Does aspect history move the regional target when the aspect weight is enabled?
4. What is the time constant of regional-target smoothing after a step change?
5. Are edge and corner cells systematically weaker after controlling for distance?
