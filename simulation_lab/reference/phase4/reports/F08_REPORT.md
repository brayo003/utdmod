# F08 — Local/global tension consistency

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F08` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F08` — Local/global tension consistency |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F08_local_global_tension/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F08/` |
| Runs | `simulation_lab/reference/phase4/runs/F08/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F08/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do local tension `T(x)` and the loaded-chunk global mean respond across grids,
gradients and long runs?

## B. Hypotheses

- **H1.** Local `T` follows the production weighted substrate formula.
- **H2.** The global mean equals the loaded-cell mean of local `T`.
- **H3.** A single hotspot raises the global mean proportionally to the loaded-cell
  count.
- **H4.** Local `T` stays in `[0,1]` and the loaded set is stable.

## C. Design and controls

All arms are CLASS A production-default runs on a 5×5 fully loaded grid.

- `F08_canonical` — hotspot mining followed by walking.
- `F08_zero_activity` — same initial substrate, no input.
- `F08_single_hotspot` — 2×2 centre mining only.
- `F08_uniform` — spatially uniform nonzero state, no input.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F08_canonical` | 5x5 | 800 | 5 | 1 | 0 | false |
| `F08_single_hotspot` | 5x5 | 800 | 5 | 1 | 0 | false |
| `F08_uniform` | 5x5 | 800 | 5 | 0 | 0 | false |
| `F08_zero_activity` | 5x5 | 800 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

Canonical/zero/hotspot: `A=0.10, M=0.10, D=0.05, B=0.05, S=0.5` everywhere.
Uniform: `A=0.3, M=0.2, D=0.1, B=0.1, S=0.5`. Parameter hash `19c3e762…`;
contract `2f1ce0ed…`. The independent recomputation uses the production weights
`w_A=0.40`, `w_M=0.25`, `w_D=0.20` with normalized `x/(1+x)` and divides by
`w_A+w_M+w_D=0.85`. `B` and `S` do not enter this local tension formula.

## E. Schedules and controls

Canonical: `MINING_DIAMOND` in a 2×2 area every 10 ticks from 10 to 300, then
`WALK` in a 4×4 area every 20 ticks from 320 to 780; 800 ticks. Hotspot: the mining
range only. Zero and uniform: no input. Recording every 5 ticks.

## F. Execution and provenance

12 runs: 3 replicates for each arm. All are `status=OK` with complete provenance.
Every arm is byte-identical across its three replicates. The recomputation is done
from the raw per-cell trajectory, not from a cached aggregate.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F08_canonical` | max local T formula residual | 9.714451e-17 | T |
| `F08_canonical` | max global-mean residual | 8.326673e-17 | T |
| `F08_canonical` | minimum local T | 0.0401038 | T |
| `F08_canonical` | maximum local T | 0.155008 | T |
| `F08_canonical` | records outside [0,1] | 0 | records |
| `F08_canonical` | loaded-set changes | 0 | bool |
| `F08_zero_activity` | zero-activity global residual | 1.110223e-16 | T |
| `F08_single_hotspot` | final hotspot T | 0.0505177 | T |
| `F08_single_hotspot` | final loaded mean T | 0.0419496 | T |
| `F08_single_hotspot` | hotspot / mean ratio | 1.20425 | ratio |
| `F08_single_hotspot` | loaded cells | 25 | cells |
| `F08_uniform` | final T variance | 0 | T^2 |
| `F08_uniform` | max |local − global|, uniform | 0 | T |

## H. Quantitative analysis

**Local formula (H1, H4): passed.** The maximum absolute residual between the
recorded `local_tension` and an independent recomputation is `9.71e-17` in the
canonical arm and at most `1.39e-16` in any arm. Canonical local tension ranges from
`0.04010` to `0.15501`, entirely inside `[0,1]`, with zero out-of-interval records.
The loaded set never changes.

**Global mean (H2): passed.** The maximum absolute difference between the recorded
`global_tension` and the per-step mean of loaded-cell local tension is `8.33e-17` in
the canonical arm and at most `1.39e-16` across all arms. The uniform arm has final
variance exactly `0` and maximum local-minus-global difference exactly `0`, a clean
consistency null.

**Hotspot dilution (H3): supported, not fully parameterized.** The single-hotspot
arm ends with hotspot `T=0.05052`, loaded mean `0.04195`, and hotspot/mean ratio
`1.204` over 25 loaded cells. A hotspot is therefore visible in the mean but strongly
diluted. The family did not run multiple loaded-cell counts or hotspot amplitudes, so
the specific proportionality to loaded-cell count is not established; only the
dilution direction and the exact mean identity are.

**Zero-activity control.** The no-input arm still has nonzero local tension
(`0.04028` to `0.08072`) because the initial substrate is nonzero; it is a zero
*activity* control, not a zero-state control. Its global identity holds to
`1.11e-16`. This is a useful reminder that `T` is a state functional, not an input
counter.

## I. Replication and determinism

All four arms have three byte-identical replicates. Seeds are `none`. The
recomputation residual is identical across replicates because the trajectories are
identical; replicate agreement is determinism evidence, not independent sampling.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Local T matches the production formula | 9.71445146547012e-17 | **PASS** |  |
| 2 | Global mean equals the loaded-cell mean | 8.326672684688674e-17 | **PASS** |  |
| 3 | Local T stays in [0,1] | 0.0 | **PASS** |  |
| 4 | Loaded set stable during the run | 0.0 | **PASS** |  |

## K. Failure and limitation analysis

- The hotspot-to-loaded-count proportionality is not varied; only one 5×5 grid and
  one hotspot amplitude were run.
- The global mean is computed over loaded cells only; unloaded and boundary behavior
  is not tested.
- `T` is a diagnostic functional; no gameplay or feedback effect is claimed.
- The initial state is nonzero, so "zero activity" is not "zero tension".
- No production tension weights or defaults were changed.

Classification: **none**. All pre-registered identity and range criteria pass.

## L. Scientific verdict

**Verdict: PASS.**

Local tension matches the production weighted formula to `9.7e-17`, the global mean
matches the loaded-cell mean to `8.3e-17`, local tension stays in `[0,1]`, and the
loaded set is stable. A single hotspot raises the mean with the expected dilution
(`1.204` ratio), though the loaded-count proportionality was not swept.

## M. Remaining questions

1. Sweep loaded-cell count and hotspot amplitude to test the proportionality law.
2. How does the global mean behave with an unloaded boundary or a region mask?
3. Does aspect history enter local tension in any production mode?
4. Are there long-run drifts in the identity residuals?
5. How does tension feed back into baseline or path decisions, if at all?
