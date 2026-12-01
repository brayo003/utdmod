# F14 — CLASS B parameter sensitivity

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F14` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F14` — CLASS B parameter sensitivity |
| Authorized class | CLASS B |
| Frozen specification | `simulation_lab/reference/experiments/F14_parameter_sensitivity/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F14/` |
| Runs | `simulation_lab/reference/phase4/runs/F14/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F14/` |
| Family verdict | **INCONCLUSIVE** |
| Failure classification | **EXPERIMENT_DESIGN_FAILURE** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How sensitive are the substrate trajectories to one-factor and multi-factor changes
in production parameters, with every effective parameter set pinned by a hash?

## B. Hypotheses

- **H1.** A small parameter change produces a reproducible, directional trajectory
  change.
- **H2.** One-factor effects do not automatically compose into the multi-factor
  effect.
- **H3.** Every arm's effective parameter set is pinned by a hash, and the CLASS A
  baseline is the exact comparison point.
- **H4.** CLASS B results are never merged with CLASS A production-default evidence.

## C. Design and controls

F14 is the only authorized CLASS B family. It has two arms:

- `F14_baseline_classA` — the production-default baseline, labelled
  `CLASS_A_BASELINE` so it cannot be mistaken for a CLASS A family result.
- `F14_v2ActivationDecay_0.018` — the single declared guarded override
  `v2ActivationDecay=0.018`.

Both arms use the same 3×3 grid, initial state, schedule, integration cadence and
replication. Only the declared parameter differs. No multi-factor arm was authorized
or declared.

| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |
|---|---|---:|---:|---:|---:|---|
| `F14_baseline_classA` | 3x3 | 600 | 5 | 1 | 0 | false |
| `F14_v2ActivationDecay_0.018` | 3x3 | 600 | 5 | 1 | 0 | false |

## D. Initial conditions and parameters

Both arms start at `A=0.10, M=0.10, D=0.05, B=0.05, S=0.5`, fully loaded 3×3.
The baseline parameter hash is
`19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`; the CLASS B
hash is `f32423a1abb59b7299cd14e5700bcccad96bcc0e66953dbb427de71400ff4abf`.
Both share contract `2f1ce0ed…`, reference source `73af3e9f…`,
initial-state hash `9e6e9de1…` and schedule hash `33e29af6…`. The default
`v2ActivationDecay` is `0.45`; the declared experimental value is `0.018`.

## E. Schedules and controls

Both arms run 600 ticks with `MINING_STONE` every 10 ticks from 10 to 300, then
`WALK` every 20 ticks from 320 to 580. Recording every 5 ticks, giving 1089 aligned
records per arm. The schedule and initial state are byte-identical by hash; only the
parameter hash differs.

## F. Execution and provenance

6 runs: 3 baseline and 3 CLASS B, all `status=OK`. The baseline is explicitly
labelled `CLASS_A_BASELINE`; the experimental arm is `CLASS_B`. The run index records
the parameter hash, default hash, override string, initial hash and schedule hash for
every run. All three replicates within each arm are byte-identical. No CLASS A family
result is merged into F14, and no F14 result is used to adjust a production default.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `F14_baseline_classA` | baseline max A | 0.140309 | A |
| `F14_baseline_classA` | baseline max M | 0.123003 | M |
| `F14_baseline_classA` | baseline final mean S | 0.44448 | S |
| `F14_baseline_classA` | baseline final mean T | 0.0477394 | T |
| `F14_v2ActivationDecay_0.018` | CLASS B max A | 0.140309 | A |
| `F14_sensitivity` | max |ΔA| | 0 | A |
| `F14_sensitivity` | max |ΔM| | 0 | M |
| `F14_sensitivity` | max |ΔD| | 0 | D |
| `F14_sensitivity` | max |ΔB| | 0 | B |
| `F14_sensitivity` | max |ΔS| | 0 | S |
| `F14_sensitivity` | max |ΔT| | 0 | local_tension |
| `F14_sensitivity` | aligned records | 1089 | records |
| `F14_sensitivity` | declared parameters | 1 | parameters |
| `F14_sensitivity` | effective parameters | 0 | parameters |
| `F14_sensitivity` | multi-factor testable | 0 | bool |

## H. Quantitative analysis

**Zero numerical effect.** Every state difference between the baseline and the
declared CLASS B arm is exactly `0.0`: all 65 numeric trajectory columns (`A`, `M`,
`D`, `B`, `S`, local tension and the rest) are identical over 1089 aligned records.
The file-level SHA-256 values differ only because the metadata columns
`experiment_id`, `class` and `parameter_hash` are embedded in every row; the numbers
themselves are bit-identical. The baseline and CLASS B arms are therefore numerically
identical, despite having different parameter hashes.

**Why the override cannot act.** `v2ActivationDecay` is a field in `ParameterSet`; it
is assigned the production default `0.45`, copied by `ParameterSet.copy()`, and read
from the configuration into the parameter object. A repository-wide search finds no
read of `v2ActivationDecay` in the production derivative path (`FieldDerivative`) or
in `SubstrateTransport`. It is stored, copied and hashed, but it is not consumed by
the equations that produce the trajectory. Setting it to `0.018` therefore changes
the parameter hash without changing the dynamics. This is a property of the production
code, not a runner defect.

**One-factor and multi-factor.** Only one factor is declared, so the experiment has
one effective factor count of zero. A one-factor sensitivity cannot be estimated, and
the interaction question ("one-factor effects do not automatically compose") cannot
be tested at all: there is no second factor and no multi-factor arm. The specification
asks for both, but Phase 4 authorized only the single declared override. This is an
experiment-design failure, not a production-default finding.

**CLASS separation.** The baseline is labelled `CLASS_A_BASELINE`, not CLASS A
family evidence. The CLASS B arm is reported separately and is not merged into any
CLASS A conclusion. No production default is changed or recommended on the basis of
this result.

## I. Replication and determinism

Each arm has three byte-identical replicates. Across arms, all 65 numeric
trajectory columns are exactly equal; only the embedded metadata columns
(`experiment_id`, `class`, `parameter_hash`) differ, so the file hashes differ while
the dynamics are identical. That numerical equality is the central result, not a
determinism claim across parameter sets. Seeds are `none`. Parameter hashes are stable
within each arm and differ between arms, confirming that the override was applied to
the parameter object even though it had no dynamical effect.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Reproducible directional response at the declared level | 0.0 | **INCONCLUSIVE** | EXPERIMENT_DESIGN_FAILURE |
| 2 | Declared parameter is effective in the production path | 0.0 | **INCONCLUSIVE** | EXPERIMENT_DESIGN_FAILURE |
| 3 | One-factor versus multi-factor difference is documented | 0.0 | **INCONCLUSIVE** | EXPERIMENT_DESIGN_FAILURE |

All three criteria are `INCONCLUSIVE` with classification
`EXPERIMENT_DESIGN_FAILURE`. There is no hash drift and no unreproducible sign; the
failure is that the declared factor is dynamically inert and only one factor exists.

## K. Failure and limitation analysis

- The declared parameter is stored but not consumed by the derivative path, so the
  experiment cannot measure sensitivity. This is the primary design failure.
- Only one factor is declared; multi-factor interaction and composition cannot be
  tested.
- A zero difference does not mean the production parameter is "safe" or "irrelevant";
  it means this particular code path does not read it. It may be used elsewhere, now
  or in a future version.
- The result is CLASS B only and must never be cited as a production-default result.
- No production parameter default or equation was changed.

Classification: **EXPERIMENT_DESIGN_FAILURE**. The experiment is reproducible and its
provenance is complete; it simply cannot answer the sensitivity question it was
designed to answer.

## L. Scientific verdict

**Verdict: INCONCLUSIVE / EXPERIMENT_DESIGN_FAILURE.**

The declared CLASS B override `v2ActivationDecay=0.018` has exactly zero numerical
effect over 1089 aligned records for all state fields. The parameter is stored, copied
and hashed but is not read by the production derivative path. Only one factor was
declared, so neither one-factor sensitivity nor multi-factor composition is
identifiable. The experiment is reproducible and its CLASS A/B separation is clean,
but it cannot support any sensitivity claim.

## M. Remaining questions

1. Select parameters that are actually read by the derivative path and verify the
   read path before declaring the arm.
2. Declare at least two factors and run a full factorial or interaction design.
3. Estimate a normalized sensitivity with replication spread, not only a sign.
4. Record the parameter read-set as part of the provenance manifest.
5. Keep all future CLASS B results separate from CLASS A production-default evidence.
