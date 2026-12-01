# F12 — Bistability and hysteresis

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F12` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F12` — Bistability and hysteresis |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F12_bistability_hysteresis/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F12/` |
| Runs | `simulation_lab/reference/phase4/runs/F12/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F12/` |
| Family verdict | **INCONCLUSIVE** |
| Failure classification | **INCONCLUSIVE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

Does the production substrate show path dependence or hysteresis between paired
ascending and descending activity schedules?

## B. Hypotheses

- **H1.** If bistability exists, the ascending and descending state curves separate
  at the same input level.
- **H2.** If no bistability exists, the curves overlap within the pre-registered
  tolerance.
- **H3.** A reproducible loop area above the deterministic noise floor is evidence of
  path dependence.
- **H4.** Any separation must persist at a matched final condition, not only during the
  ramp.

## C. Design and controls

The canonical specification is a paired ascending/descending ramp on a 1×1 grid.
The initial Phase 4 schedule was extended from the canonical 1600-tick horizon to
24000 ticks to observe relaxation; the extension is a documented horizon change, not
a parameter change.

- `F12_canonical` — the original 1600-tick single trajectory (80 s).
- `F12_ascending_relax` — eight ascending levels from `0.005` to `0.120`, each held
  90 ticks (4.5 s), then a matched `0.05` hold for 290 ticks (14.5 s), then zero input
  to 24000 ticks (1200 s).
- `F12_descending_relax` — the same levels in reverse order with the same matched hold
  and relaxation.
- `F12_ascending_altinit` / `F12_descending_altinit` — the same paired ramps from a
  different initial state `A=0.3, M=0.3, D=0.2, B=0.2, S=0.5`; a path-dependence
  control that should converge if the loop is only a transient.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F12_ascending_altinit` | 1x1 | 24000 | 5 | 1 | 0 | false |
| `F12_ascending_relax` | 1x1 | 24000 | 5 | 1 | 0 | false |
| `F12_canonical` | 1x1 | 1600 | 5 | 2 | 0 | false |
| `F12_descending_altinit` | 1x1 | 24000 | 5 | 1 | 0 | false |
| `F12_descending_relax` | 1x1 | 24000 | 5 | 1 | 0 | false |

## D. Initial conditions and parameters

Grid is 1×1, fully loaded. Canonical/relax arms start at
`A=0, M=0, D=0, B=0, S=0.5`; alt-init arms start at
`A=0.3, M=0.3, D=0.2, B=0.2, S=0.5`. Parameter hash `19c3e762…`; contract
`2f1ce0ed…`. The only differences between paired arms are the level order and, for
the alt-init pair, the initial-state hash.

## E. Schedules and controls

Levels are `0.005, 0.010, 0.020, 0.040, 0.060, 0.080, 0.100, 0.120`, each
delivered as a 90-tick block with a 10-tick gap. After the ramp, both directions hold
`0.05` for 290 ticks, then zero input for the remainder. The level state is read at
the end of each 90-tick dwell (ticks 95, 195, …, 795). The matched final condition is
tick 1100 onward; relaxation is sampled at ticks 1095, 1200, 2400, 5000, 12000 and
23995. Recording every 5 ticks.

## F. Execution and provenance

11 runs: 3 replicates for canonical, ascending-relax and descending-relax; 1 each
for the two alt-init arms. All are `status=OK` with complete provenance. All three
replicated arms are byte-identical; the alt-init arms are single runs. The paired
ramp arms have different schedule hashes by design (opposite order) and the same
initial-state hash within a pair.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F12_loop` | ramp max |S_asc − S_desc| | 0.5 | S |
| `F12_loop` | ramp max |A_asc − A_desc| | 0.135471 | A |
| `F12_loop` | ramp max |M_asc − M_desc| | 0.0373529 | M |
| `F12_loop` | ramp max |D_asc − D_desc| | 0.0143009 | D |
| `F12_loop` | ramp max |B_asc − B_desc| | 0.0557775 | B |
| `F12_loop` | ramp max |T_asc − T_desc| | 0.0569408 | local_tension |
| `F12_design` | dwell per level (s) | 4.5 | s |
| `F12_design` | dwell / D half-life | 0.00217966 | ratio |
| `F12_matched` | matched-final A separation | 2.399070e-35 | A |
| `F12_matched` | matched-final M separation | -0.00137223 | M |
| `F12_matched` | matched-final D separation | -0.0046349 | D |
| `F12_matched` | matched-final B separation | -0.00337198 | B |
| `F12_matched` | matched-final S separation | -5.865288e-04 | S |
| `F12_matched` | matched-final T separation | -0.00141488 | local_tension |
| `F12_design` | D residual / ramp separation | 0.324097 | ratio |
| `F12_design` | T residual / ramp separation | 0.0248483 | ratio |
| `F12_relaxation` | D separation monotone decay | 1 | fraction |
| `F12_altinit_loop` | alt-init ramp max S separation | 0.5 | S |
| `F12_altinit_loop` | alt-init ramp max T separation | 0.0767983 | local_tension |

## H. Quantitative analysis

**A reproducible ramp loop exists.** During the paired ramps the maximum absolute
separation is `0.5` for `S`, `0.13547` for `A`, `0.03735` for `M`, `0.01430` for
`D`, `0.05578` for `B` and `0.05694` for local tension. Replicates are byte-identical,
so the loop is above the deterministic noise floor (`~1e-15`) by many orders of
magnitude. The `S` separation reaches the full `0.5` range because one direction
still has `S≈0.5` while the other has already eroded `S` toward zero; the signed loop
area is not a clean single-sign loop, and the `S` sign consistency is `0` across
levels.

**The loop collapses at the matched final condition.** After both directions hold
`0.05` and then relax to tick 23995, the separations are: `A = 2.40e-35`,
`M = −1.372e-3`, `D = −4.635e-3`, `B = −3.372e-3`, `S = −5.865e-4`,
`T = −1.415e-3`. Relative to the ramp maximum, the residual fractions are
`A = 1.77e-34`, `M = 0.0367`, `D = 0.3241`, `B = 0.0605`, `S = 0.00117`,
`T = 0.02485`. Activation and resistance have fully merged; memory, baseline and
especially depth retain a residual.

**Depth is the unresolved slow mode.** The absolute `D` separation decreases
monotonically from `8.48e-3` at tick 1095 to `4.63e-3` at tick 23995, with monotone
fraction `1.0`. It is decaying, not stuck at a second equilibrium, but it is still
`32 %` of the ramp separation after 1195 s. The accepted F13 D half-life is
`2064.5 s`, and the 90-tick dwell is only `4.5 s`, i.e. `0.00218` of a half-life.
The ramp therefore never equilibrates the slow depth state, and the matched hold is
only `14.5 s`.

**The alt-init control converges.** Starting from a different initial state produces a
similar large ramp loop (`S` separation `0.5`, tension `0.07680`, `A` `0.23251`,
`D` `0.01428`), but the final states nearly coincide: ascending/descending final `M`
differ by `3.11e-3` and final `D` by `7.29e-4`. A genuine pair of multiple equilibria
would not be expected to collapse to the same final state from both initial
conditions; a transient or state-machine path dependence would.

**Interpretation.** The evidence supports transient hysteresis/path dependence on the
ramp timescale, not true multiple equilibria. The loop is reproducible and not a
numerical artifact (byte-identical replicates, large amplitude). But it does not
persist at the matched final condition, and the slow depth residual is unresolved.
True bistability, transient hysteresis, state-machine path dependence and a
slow numerical transient cannot be separated with the current dwell and horizon.

## I. Replication and determinism

Canonical, ascending-relax and descending-relax are byte-identical across three
replicates. The alt-init arms are single runs. Paired arms share the same initial-state
hash within a pair and differ in schedule order, as required. No measurement from one
trajectory is treated as an independent replicate; replicate agreement establishes
determinism only.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Reproducible loop area above the numeric noise floor | 0.5 | **PASS** |  |
| 2 | Residual separation decays during relaxation | 1.0 | **PASS** |  |
| 3 | Matched final condition clearly overlaps (no-hysteresis null) | 0.3240970628410827 | **INCONCLUSIVE** | INCONCLUSIVE |
| 4 | Dwell time resolves the slower relaxation | 0.0021796633744710233 | **INCONCLUSIVE** | INCONCLUSIVE |

Criterion 1 passes because the loop is far above the noise floor. Criterion 2 passes
because the absolute separations decay monotonically. Criteria 3 and 4 are
`INCONCLUSIVE`: the matched final condition is not clearly overlapping for depth
(`0.324` of the ramp), and the dwell is `0.00218` of the D half-life.

## K. Failure and limitation analysis

- The canonical 1600-tick specification is far shorter than the slow depth mode; the
  24000-tick extension is necessary to observe relaxation and is a documented horizon
  change, not a parameter change.
- The 4.5 s dwell cannot equilibrate a state with a `2064.5 s` half-life. The ramp
  curves are therefore transient curves, not equilibrium branches.
- The `S` loop reaches the full `0.5` range and changes sign across levels; a signed
  loop area is not a reliable scalar for `S`.
- The matched final condition still leaves a `32 %` depth residual after 1195 s.
  Extrapolation suggests several half-lives are needed to resolve it.
- The alt-init control supports convergence, but two initial conditions are not a
  complete basin survey.
- No production equation, default, or dwell parameter was changed.

Classification: **INCONCLUSIVE**. The family neither demonstrates true bistability nor
cleanly excludes a very slow transient.

## L. Scientific verdict

**Verdict: INCONCLUSIVE.**

A large, reproducible ramp loop exists, but it collapses at the matched final
condition and during relaxation. Activation and resistance merge completely; depth
retains a monotone-decaying residual of `32 %` of its ramp separation after 1195 s.
The dwell is `0.00218` of the fitted D half-life, so the level curves are not
equilibrium branches. The alt-init pair converges to nearly the same final state,
which favours transient/path-dependent behaviour over true multiple equilibria. The
family cannot distinguish those mechanisms with the current schedule and is therefore
inconclusive, not a demonstration of bistability.

## M. Remaining questions

1. Hold each level for several D half-lives (hours) before sampling the branch.
2. Extend the matched-condition relaxation until the D residual is below the noise
   threshold, or fit its multi-exponential decay.
3. Run a dense level sweep in both directions after equilibration, not a fixed dwell.
4. Survey additional initial conditions to map the basin of attraction.
5. Test whether the state-machine history (mode flags) explains the residual better
   than a continuous slow state.
