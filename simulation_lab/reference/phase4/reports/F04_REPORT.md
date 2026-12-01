# F04 — Field-depth growth, erosion and boundedness

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F04` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F04` — Field-depth growth, erosion and boundedness |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F04_field_depth_dynamics/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F04/` |
| Runs | `simulation_lab/reference/phase4/runs/F04/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F04/` |
| Family verdict | **CONDITIONAL_RESULT** |
| Failure classification | **SCIENTIFIC_FAILURE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do depth-ledger contributions grow and saturate under controlled exposure, how
does erosion reduce depth, and how does depth diffuse?

## B. Hypotheses

- **H1.** Depth grows monotonically with repeated deep exposure.
- **H2.** Depth saturates at the production maximum under sufficiently sustained
  exposure.
- **H3.** Depth erodes monotonically when exposure stops.
- **H4.** Depth diffuses toward loaded neighbours.

## C. Design and controls

All arms are CLASS A production-default runs.

- `F04_canonical` — 1200 ticks of deep mining plus a deepslate series; canonical
  depth trajectory from `D=0.2`.
- `F04_zero_input` — null erosion from `D=0.2`.
- `F04_growth` — starts at `D=0`, sustained mining every 5 ticks for 6000 ticks;
  growth and overshoot.
- `F04_erosion_long` — starts at `D=0.5`, zero input for 24000 ticks; clean erosion
  fit.
- `F04_saturation` — starts at `D=1.9` with the same sustained input as growth;
  tests whether depth fills or relaxes at high initial depth.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F04_canonical` | 3x3 | 1200 | 5 | 2 | 0 | false |
| `F04_erosion_long` | 3x3 | 24000 | 5 | 0 | 0 | false |
| `F04_growth` | 3x3 | 6000 | 5 | 1 | 0 | false |
| `F04_saturation` | 3x3 | 6000 | 5 | 1 | 0 | false |
| `F04_zero_input` | 3x3 | 1200 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

Grid is 3×3, fully loaded. Canonical and zero-input start at
`A=0, M=0, D=0.2, B=0, S=0.5`; growth starts at `D=0`; erosion starts at `D=0.5`;
saturation starts at `D=1.9`. Parameter hash `19c3e762…`; contract `2f1ce0ed…`.
Production `depthMaximum = 2.0` for stored depth and `v2ClampMax = 4.0`; the analysis
also records the dynamic maximum `3.0` used by the Phase 4 specification. No depth
parameter was changed.

## E. Schedules and controls

Canonical: `DEEP_MINING` every 10 ticks from 10 to 400, then a six-step
`MINING_DEEPSLATE` series at tick 500, 1200 ticks total. Growth and saturation:
`MINING_STONE` every 5 ticks from 10 to 5990, 6000 ticks. Erosion: zero input,
24000 ticks. Recording every 5 ticks. The growth fit uses the centre cell; the
erosion fit uses the centre cell over the full zero-input horizon.

## F. Execution and provenance

11 runs: 3 each for canonical, zero-input and growth; 1 each for erosion-long and
saturation. All are `status=OK` with complete provenance. The three replicated arms
are byte-identical; the two long/high-depth arms are single runs. No run failed and
no trajectory was overwritten.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F04_canonical` | canonical maximum D | 0.2 | D |
| `F04_canonical` | canonical final mean D | 0.192103 | D |
| `F04_zero_input` | maximum dD without exposure | -2.332142e-05 | D/step |
| `F04_zero_input` | total D change without exposure | -0.00567818 | D |
| `F04_growth` | growth total change | 0.00563899 | D |
| `F04_growth` | growth peak D | 0.00860816 | D |
| `F04_growth` | growth final D | 0.00563899 | D |
| `F04_growth` | growth overshoot above steady state | 0.00296916 | D |
| `F04_growth` | non-monotone growth steps | 217 | steps |
| `F04_growth` | monotone fraction of growth steps | 0.819167 | fraction |
| `F04_erosion_long` | erosion half-life (s) | 1443.97 | s |
| `F04_erosion_long` | erosion fit r² | 1 | r2 |
| `F04_erosion_long` | erosion monotonicity violations | 0 | steps |
| `F04_saturation` | saturation initial D | 1.9 | D |
| `F04_saturation` | saturation final D | 0.00563813 | D |
| `F04_saturation` | saturation total change | -1.89436 | D |
| `F04_canonical` | records above dynamic max 3.0 | 0 | records |
| `F04_canonical` | records at clamp 4.0 | 0 | records |

## H. Quantitative analysis

**Boundedness (H2 support): passed.** No arm records a depth above `3.0` or a clamp
at `4.0`. The highest value in the whole family is the initialized `D=1.9` in the
saturation arm; it is an initial condition, not a generated maximum.

**Growth (H1): failed as pre-registered.** Starting from `D=0` under sustained
mining, depth rises from `0` to a peak of `0.008608`, then relaxes to a steady
`0.005639`. The overshoot is `0.002969`, or about `53 %` of the steady value. There
are 217 non-monotone steps out of 1200 (`monotone fraction 0.819`). This is not
round-off: the overshoot is three orders of magnitude above numerical noise and is
visible in the centre-cell trajectory. The depth ledger therefore has a fast
growth/relaxation mode and a slower equilibrium; a constant exposure does not produce
monotone accumulation. The pre-registered criterion "monotone growth under exposure"
is falsified for this schedule.

**Erosion (H3): passed.** With zero input, depth falls monotonically from `0.5` to
`0.28106` over 1200 s with zero violations. A pure exponential fit gives rate
`4.8003e-4 s⁻¹`, half-life `1444.0 s`, and `r² = 1.0000`. The zero-input arm from
`D=0.2` independently shows a maximum `dD` of `−2.33e-5` and a total change of
`−0.005678`, so no exposure means no growth.

**Saturation (H2): not demonstrated.** The saturation arm starts at `D=1.9` and
collapses to `0.005638` under the same sustained input that grows the `D=0` arm. This
is the same steady state as the growth arm, reached from above. Depth does not fill
toward `2.0` or `3.0`; it relaxes toward a low equilibrium set by the exposure. The
production dynamic maximum is therefore effectively unreachable under this input, and
the "saturates at the production maximum" hypothesis is not supported. The correct
statement is boundedness plus a low equilibrium, not saturation at `2.0`/`3.0`.

**Diffusion (H4): not isolated.** In the canonical arm depth ranges from `0.20000`
to `0.18899` with a final mean of `0.19210`, so the field is spatially non-uniform.
That non-uniformity is confounded with the mining footprint: the input is delivered to
specific cells, so the spread cannot be attributed to diffusion. No dedicated
depth-gradient arm was run, and the family makes no measured diffusion claim.

## I. Replication and determinism

Canonical, zero-input and growth arms each have three byte-identical replicates.
Erosion-long and saturation are single runs. Replicate agreement covers the entire
trajectory, not only the endpoint. Seeds are `none`. The growth overshoot and the
saturation collapse are deterministic features, not replicate noise.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Bounded depth | 0.0 | **PASS** |  |
| 2 | Monotone growth under sustained exposure | 217.0 | **FAIL** | SCIENTIFIC_FAILURE |
| 3 | No growth without exposure | -2.332141668471033e-05 | **PASS** |  |
| 4 | Monotone erosion without exposure | 0.0 | **PASS** |  |
| 5 | Saturation at the production maximum | 0.0086081569131852 | **INCONCLUSIVE** | INCONCLUSIVE |

Criterion 2 fails on the pre-registered monotonicity requirement. Criterion 5 is
`INCONCLUSIVE` because the observed peak is far below the dynamic maximum, so
saturation is not resolved either way.

## K. Failure and limitation analysis

- The monotone-growth criterion is falsified by a reproducible overshoot. This is a
  scientific failure of that hypothesis for the tested schedule, not a numerical or
  implementation failure.
- Saturation at the production maximum is not reached. The maximum may require
  exposure types or durations not present in the canonical/growth schedules; that is
  unknown, not disproved.
- The growth and saturation arms use `MINING_STONE` every 5 ticks, a much denser
  schedule than canonical deep mining. The low equilibrium may be schedule-specific.
- Depth diffusion was not isolated by a dedicated gradient arm.
- The 3×3 fully loaded grid has no unloaded depth boundary.
- No production depth equation, default, or maximum was changed.

Classification: **SCIENTIFIC_FAILURE** for the monotone-growth hypothesis;
boundedness, zero-input quiescence and erosion pass. Overall family verdict:
**CONDITIONAL_RESULT**.

## L. Scientific verdict

**Verdict: CONDITIONAL_RESULT / SCIENTIFIC_FAILURE.**

Depth is bounded and erodes monotonically with a clean `1444 s` half-life
(`r² = 1.0000`), and zero input produces no growth. However, sustained exposure from
`D=0` produces a reproducible overshoot (`0.00861` peak versus `0.00564` steady) and
217 non-monotone steps, so the pre-registered monotone-growth criterion fails. The
`D=1.9` saturation arm collapses to the same low steady state rather than filling
toward the production maximum. The family supports boundedness and erosion, not
monotone accumulation or saturation at the maximum.

## M. Remaining questions

1. What exposure spectrum, if any, reaches `D=2.0` or `D=3.0` in production?
2. Is the growth overshoot a deliberate fast/slow ledger structure, and what are its
   two time constants?
3. Does the steady depth depend on exposure type (stone versus deepslate/ancient
   debris) or only on event count?
4. Is depth diffusion measurable with a controlled single-cell gradient?
5. How does a persisted unloaded depth boundary behave under erosion?
