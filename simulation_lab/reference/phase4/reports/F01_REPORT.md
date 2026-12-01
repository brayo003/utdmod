# F01 — Structural resistance formation, damage and recentering

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F01` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F01` — Structural resistance formation, damage and recentering |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F01_S_formation/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F01/` |
| Runs | `simulation_lab/reference/phase4/runs/F01/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F01/` |
| Family verdict | **CONDITIONAL_RESULT** |
| Failure classification | **INCONCLUSIVE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How does structural resistance `S` build under stable memory/depth and sustained
non-bursty activity; how much impulse damage occurs above threshold; does burst-rate
change damage relative to the same total non-bursty input; and how fast does `S`
recenter toward neutral after input stops?

The question is answered only for the headless production reference model. It makes
no claim about block hardness, gameplay balance, or any live Minecraft world.

## B. Hypotheses

- **H1 (build).** Under sustained sub-threshold activity with stable `M`/`D`, `S`
  rises monotonically toward neutral or above it through the production build branch.
- **H2 (impulse discontinuity).** A single impulse above the production threshold
  causes a discontinuous `S` loss; an impulse below threshold causes none.
- **H3 (burst dependence).** Clustered (bursty) mining damages `S` more than the same
  total input delivered without clustering.
- **H4 (recentering).** With input removed, the passive recenter term drives `S`
  monotonically toward the neutral value `S = 0.5` at the production rate.

## C. Design and controls

All arms are CLASS A, use production equations and production defaults with no
overrides, and differ only in their declared initial state and input schedule.

- `F01_canonical` — the frozen canonical 600-tick schedule: periodic `WALK` plus a
  clustered `MINING_STONE`/`MINING_DIAMOND` burst.
- `F01_zero_input` — same grid/initial state with no input; null control for the
  decomposition and for passive recentering.
- `F01_spread_impulses` — the same number and types of mining events as the canonical
  burst, spread one per 40 ticks; isolates clustering from total input.
- `F01_stable_gate` — sub-burst `CUSTOM` activity every 5 ticks over 1200 ticks with an
  elevated initial depth; attempts to reach the production stability gate.
- `F01_stable_long` — sustained below-threshold mining every 20 ticks over 6000 ticks.
- `F01_long_walk` — canonical walk over 6000 ticks, zero-impulse horizon check.
- `F01_recenter_only` — zero input, two opposite `S` displacements (`0.1` and `0.9`),
  24000 ticks; clean recenter-rate fit.

The gate is a production condition (120 s stable activity); no parameter was changed
to make it reachable. Exploratory dry runs at `CUSTOM` magnitudes `0.038` and
`0.0395` are diagnostics only and are not counted as arms of this family.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F01_canonical` | 3x3 | 600 | 5 | 2 | 0 | false |
| `F01_long_walk` | 3x3 | 6000 | 5 | 1 | 0 | false |
| `F01_recenter_only` | 3x3 | 24000 | 5 | 0 | 0 | false |
| `F01_spread_impulses` | 3x3 | 600 | 5 | 1 | 0 | false |
| `F01_stable_gate` | 3x3 | 1200 | 5 | 1 | 0 | false |
| `F01_stable_long` | 3x3 | 6000 | 5 | 1 | 0 | false |
| `F01_zero_input` | 3x3 | 600 | 5 | 0 | 0 | false |

## D. Initial conditions and parameters

The canonical grid is 3×3 with every cell loaded. Initial state is
`A=0.10, M=0.20, D=0.05, B=0.10, S=0.50`; the recenter arm displaces one cell to
`S=0.10` and another to `S=0.90`. Production defaults are pinned by parameter hash
`19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`; the contract
hash is `2f1ce0ed…e58725`. `sRecenterRate` is `1/86400` per second, applied at
`dt = 0.25 s`, i.e. `1.157407407e-05` per integration step. The neutral value is
`S = 0.5`; the production impulse threshold used in the analysis is `0.060`.

## E. Schedules and controls

The canonical schedule delivers `WALK` every 10 ticks from tick 5 to 595, a
six-step `MINING_STONE` series at tick 200, and a four-step `MINING_DIAMOND` series at
tick 260. The spread arm keeps the same ten mining events but at ticks
200, 240, …, 560. The recenter arm has zero input for 24000 ticks. Recording is every
5 ticks (`integration.every = 5`), giving 121 records per 600-tick run in the
canonical arms. All schedules are pinned by `schedule.hash` in `run_info.properties`.

## F. Execution and provenance

15 runs were executed: 3 replicates each for canonical, spread and zero-input; 2 each
for recenter-only and stable-gate; 1 each for the two long arms. All 15 runs are
`status=OK`. Every run records contract `2f1ce0ed…`, reference source
`73af3e9f…`, parameter hash `19c3e762…`, the initial-state hash, the schedule hash,
and the raw `trajectory.csv`. Logs are under
`simulation_lab/reference/phase4/logs/F01_*.log`; the machine-readable index is
`simulation_lab/reference/phase4/manifests/run_index.csv`.

| Arm | Runs | Determinism | Observation |
|---|---:|---|---|
| `F01_canonical` | 3 | BYTE_IDENTICAL | build branch never active; impulse damage and recenter |
| `F01_zero_input` | 3 | BYTE_IDENTICAL | exact null |
| `F01_spread_impulses` | 3 | BYTE_IDENTICAL | same input, no clustering |
| `F01_recenter_only` | 2 | BYTE_IDENTICAL | clean opposite-displacement fit |
| `F01_stable_gate` | 2 | BYTE_IDENTICAL | gate not reached |
| `F01_stable_long` | 1 | SINGLE_RUN | long sub-threshold mining |
| `F01_long_walk` | 1 | SINGLE_RUN | zero impulse above threshold |

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F01_canonical` | max |dS − build − recenter + losses| | 2.220446e-16 | S/step |
| `F01_canonical` | cumulative build term | -6.735638e-17 | S |
| `F01_canonical` | cumulative recenter term | 3.878713e-04 | S |
| `F01_canonical` | cumulative impulse loss | 1.82925 | S |
| `F01_canonical` | cumulative burst loss | 1.219649e-04 | S |
| `F01_canonical` | maximum stability gate | 0 | gate |
| `F01_canonical` | maximum stability timer (s) | 2.5 | s |
| `F01_canonical` | records above impulse threshold | 5 | records |
| `F01_canonical` | smallest impulse that caused loss | 0.061172 | impulse |
| `F01_canonical` | final-step mean S | 0.444486 | S |
| `F01_canonical` | 600-tick horizon / recenter half-life | 0.00200374 | ratio |
| `F01_zero_input` | final-step mean S, null | 0.5 | S |
| `F01_spread_impulses` | spread cumulative impulse loss | 0.505024 | S |
| `F01_spread_impulses` | spread cumulative burst loss | 0 | S |
| `F01_recenter_only` | fitted recenter rate, S=0.1 cell | 1.157421e-05 | per step |
| `F01_recenter_only` | fitted recenter rate, S=0.9 cell | 1.157421e-05 | per step |
| `F01_recenter_only` | fitted recenter half-life (s) | 1.497181e+04 | s |
| `F01_recenter_only` | recenter monotonicity violations | 0 | steps |
| `F01_stable_gate` | maximum gate timer in reached arm (s) | 23.75 | s |
| `F01_stable_long` | long sub-threshold cumulative loss | 5.82035 | S |
| `F01_long_walk` | long walk final-step mean S | 0.5 | S |

## H. Quantitative analysis

**Build branch (H1): not tested, not falsified.** The maximum stability gate is
exactly `0` in every recorded arm; the canonical timer peaks at `2.5 s` and the
dedicated stable-gate arm peaks at `23.75 s`, both far below the production `120 s`
qualification. The `s_build` term is zero except for two round-off records
(`−6.7e-17` and `−3.2e-22`), which are numerical noise, not a build response. Because
the gate never qualifies, the canonical run cannot test monotone build. This is a
reachability limitation of the tested schedules, not evidence against the build
mechanism. Exploratory dry runs at `0.038` and `0.0395` also failed to exceed `60 s`,
so the gate is not merely missed by a small margin under these activity shapes.

**Impulse discontinuity (H2): passed.** The smallest impulse that produced a
loss-bearing step is `0.06117`, just above the production threshold `0.060`; no
record with an impulse at or below threshold produced loss. The canonical burst
produces cumulative impulse loss `1.8293` on a grid whose initial `S` is `0.5`.
This is the expected above-threshold discontinuity, not a smooth response.

**Burst dependence (H3): passed.** The clustered canonical arm loses `1.8293`; the
spread arm with the same ten mining events loses `0.5050`. The difference is `1.3242`
in favour of greater clustered damage. The canonical arm also accumulates a small
burst-loss term `1.2196e-4`, while the spread arm accumulates exactly `0`. The final
mean `S` differs by only `3.59e-5` because the runs are short relative to recentering,
so the cumulative loss, not the final mean, is the correct damage measure.

**Decomposition identity:** the per-record residual
`dS − (s_build + s_recenter − s_impulse_loss − s_burst_loss)` has maximum absolute
value `2.22e-16` in the canonical arm. The production ledger closes to machine
precision.

**Recentering (H4): passed for rate and direction; horizon-limited for recovery.**
Two opposite displaced cells give the same fitted per-step rate
`1.157420803e-05`, against the expected `1.157407407e-05`; the relative error is
`1.16e-5` (about `0.0012 %`). The fitted half-life is `14971.8 s` (`4.16 h`). Both the
low and high cells are monotone toward neutral with zero violations and correct
`dS` sign on every valid step. The 600-tick canonical horizon is `30 s`, only
`0.0020` of that half-life, so the canonical arm cannot show recovery to neutral
within its pre-registered horizon. The 24000-tick recenter arm reaches `S=0.1216`
from `0.1` and `0.8784` from `0.9`, consistent with a slow exponential; it does not
reach `0.5` either, because 1200 s is only `0.080` of one half-life.

**Long arms.** `F01_long_walk` has no impulse above threshold (maximum impulse
`0.0015`) and `S` remains exactly `0.5`, confirming that plain walking does not
damage resistance. `F01_stable_long` delivers 295 above-threshold impulses and
accumulates loss `5.8204`; its final mean `S` is `0.44445`, essentially the canonical
final value because impulse damage and slow recentering nearly balance at this
horizon.

## I. Replication and determinism

All multi-replicate arms are byte-identical across replicates: canonical (3),
zero-input (3), spread (3), recenter-only (2), stable-gate (2). The two long arms
have a single run each and therefore no replicate comparison. Replicate trajectory
hashes are recorded in `analysis/determinism.csv`; the raw hashes are in
`manifests/run_index.csv`. Seeds are `none` (deterministic). No measurement from one
trajectory is treated as an independent replicate: the reported statistics are
within-run trajectory measurements, and replicate agreement is reported separately
as a determinism property.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | S derivative sign sequence (decomposition identity) | 2.220446049250313e-16 | **PASS** |  |
| 2 | Impulse damage only above the production threshold | 0.0611719592064 | **PASS** |  |
| 3 | Clustered vs spread damage at equal mining count | 1.3242293080966165 | **PASS** |  |
| 4 | Passive recentering matches the production rate | (1.1574208034717147e-05, 1.1574208034717147e-05) | **PASS** |  |
| 5 | S rises under sustained sub-threshold activity | 0.0 | **NOT_TESTED** | INCONCLUSIVE |
| 6 | Recovery toward neutral within the pre-registered horizon | 0.0020037431123457825 | **INCONCLUSIVE** | INCONCLUSIVE |

Criterion 5 (`S rises under sustained sub-threshold activity`) is marked
`NOT_TESTED`, not `FAIL`: the production gate was never reached. Criterion 6 is
`INCONCLUSIVE` because the canonical horizon is `0.002` of the recenter half-life.

## K. Failure and limitation analysis

- The build branch is unreachable under every tested schedule. The report cannot
  distinguish a correct-but-dormant build mechanism from a defective one.
- The canonical horizon is far shorter than the recenter half-life. Recovery toward
  neutral is demonstrated only as a rate and direction, not as an achieved endpoint.
- `S` dynamics are tested on a 3×3 fully loaded grid with no unloaded boundary and no
  region/path coupling.
- The burst comparison uses one clustered and one spread schedule; it demonstrates a
  direction, not a general burst-rate law.
- No production equation, default, or gate threshold was changed to improve
  reachability.

Classification: **CONDITIONAL_RESULT**, with the build-branch uncertainty classified
**INCONCLUSIVE**. There is no numerical or implementation failure: the ledger closes
and recentering matches the production rate to `1.2e-5` relative error.

## L. Scientific verdict

**Verdict: CONDITIONAL_RESULT / INCONCLUSIVE.**

Validated: the `S` ledger identity, above-threshold impulse damage, clustered-versus-
spread damage direction, exact passive recenter rate, and zero damage from plain
walking. Not validated: monotone `S` build under sustained sub-threshold activity,
because the production stability gate was never reached. Recovery toward neutral is
directionally and quantitatively consistent with the production rate but is not
completed within the pre-registered 600-tick horizon. The family therefore does not
support a claim that `S` builds in ordinary play; it supports the damage, recenter,
and decomposition claims only.

## M. Remaining questions

1. Which activity shapes actually reach the 120 s stability gate in production
   defaults? A schedule search over cadence and magnitude is needed before the build
   branch can be tested.
2. Does the build branch, once reached, produce monotone `S` without overshoot?
3. What is the long-horizon recenter trajectory over multiple half-lives (hours), and
   does it approach `0.5` asymptotically or stop at a non-neutral floor?
4. How do unloaded boundaries and region coupling change damage and recovery?
5. Does the clustered-versus-spread ordering survive different burst definitions and
   grid sizes?
