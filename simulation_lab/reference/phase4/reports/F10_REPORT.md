# F10 — Path eligibility and decision layer

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F10` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F10` — Path eligibility and decision layer |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F10_path_formation/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F10/` |
| Runs | `simulation_lab/reference/phase4/runs/F10/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F10/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

When is a path numerically eligible, how is a corridor direction selected, how do
tendency and persistence gates interact, and when is a Minecraft mutation requested?

## B. Hypotheses

- **H1.** Path eligibility follows the production corridor-strength and
  road-tendency thresholds.
- **H2.** `CREATE_ROAD` requires the production activation and persistence gates.
- **H3.** Direction follows the strongest corridor and is cardinal, never diagonal.
- **H4.** Cooldowns suppress repeated mutation requests and existing paths are not
  recreated.

## C. Design and controls

This family is a deterministic fixture suite comparing the production decision
layer against an independent reference model. Sixteen path fixtures plus a 48-case
threshold matrix are executed. The fixtures cover no-gradient, below/at/above
threshold, high tendency without gradient, symmetric and asymmetric gradients,
activation at/below the gate, two- and three-tick persistence, accepted and rejected
mutation, explicit `CREATE_ROAD`, existing paths and a loaded boundary.

The mutation emulator is a decision-logic test double. It is never presented as a
Minecraft world mutation.



## D. Initial conditions and parameters

Each fixture defines its own substrate/tension layout, loaded set and decision
state. The fixture directory hash `52469515…34b` and contract `2f1ce0ed…` pin the
inputs. Production thresholds and defaults are used with no overrides. As with F09,
the fixture hash is the authoritative initial-state and schedule definition; this is
a provenance substitution recorded in the run metadata.

The Phase 3 harness has a hard-coded `threshold_matrix.csv` path. Phase 4 F10 runs in
a temporary symlinked repository root so the matrix is read without modifying any
Phase 3 report or fixture. This workaround is recorded in
`run_info.properties` as `execution.note`.

## E. Schedules and controls

Sixteen fixtures contribute 583 field comparisons; the threshold matrix contributes
48 eligibility cases, for 631 total comparisons. The matrix spans corridor strength
and road tendency around the production thresholds, with 40 eligible and 8 ineligible
cases. Fixture ordering is deterministic and there is no wall-clock dependence.

## F. Execution and provenance

Two full suite runs (`rep1`, `rep2`) were executed and are byte-identical; the
specification requires replication 1, so the second run is a determinism repeat. Both
record 16 fixtures, 583 fixture comparisons, 48 threshold cases, 631 total
comparisons, and 0 failures. No world state was read or written. The temporary
symlink root was removed after execution; the recorded `execution.note` preserves the
provenance of the workaround.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `fixture_suite` | path fixtures | 16 | fixtures |
| `fixture_suite` | fixture field comparisons | 583 | comparisons |
| `fixture_suite` | fixture failures | 0 | failures |
| `fixture_suite` | threshold cases | 48 | comparisons |
| `fixture_suite` | threshold failures | 0 | comparisons |
| `fixture_suite` | total comparisons | 631 | comparisons |
| `fixture_suite` | maximum absolute field difference | 0 | field |
| `fixture_suite` | eligibility checks | 46 | comparisons |
| `fixture_suite` | intent checks | 46 | comparisons |
| `fixture_suite` | direction checks | 99 | comparisons |
| `threshold_matrix` | eligible threshold cases | 40 | cases |
| `threshold_matrix` | ineligible threshold cases | 8 | cases |

## H. Quantitative analysis

**Decision agreement.** All 631 comparisons pass with maximum absolute difference
`0.0`: 583 fixture-field comparisons and 48 threshold cases, with zero failures. The
production decision layer and the independent reference model agree on eligibility,
intent, direction, mutation-request outcome and cooldown state wherever compared.

**Thresholds (H1).** The 48-case matrix has 40 eligible and 8 ineligible outcomes, and
every case matches. Cases below threshold, at threshold and above threshold are
distinguished; the high-tendency-no-gradient fixture remains ineligible, showing that
tendency alone does not create a corridor.

**Gates and intent (H2).** The activation-at-gate and activation-below-gate fixtures
separate the activation condition from the persistence condition; the two- and
three-tick persistence fixtures separate persistence duration from eligibility.
Accepted and rejected mutation fixtures show the expected `CREATE_ROAD` outcomes.
The explicit `CREATE_ROAD` fixture confirms that an explicit intent still passes
through the same gates.

**Direction (H3).** The symmetric and asymmetric gradient fixtures select the
strongest corridor and cardinal directions; all 99 direction checks pass. No diagonal
direction is selected where a cardinal direction is required.

**Cooldown and existing paths (H4).** The existing-path fixture is not recreated, and
the persistence fixtures show cooldown suppression rather than repeated mutation
requests. The mutation emulator reproduces the documented transitions, but this is a
decision-layer result only.

**No world claim.** Actual block mutation, path wear, live world placement and
Minecraft chunk mutation remain `BLOCKED/CLASS D`. Nothing in this suite verifies
that a real world would accept, persist or render the requested mutation.

## I. Replication and determinism

The two suite runs are byte-identical. The specification's replication is 1; the
second run is a determinism repeat. All 631 comparison outcomes match exactly. No
independent stochastic samples exist or are claimed.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Production decision layer and reference model agree | (0.0, 0.0) | **PASS** |  |
| 2 | Numeric agreement tolerance | 0.0 | **PASS** |  |
| 3 | Actual block mutation, path wear and world placement | nan | **NOT_TESTED** | CLASS_D_EXCLUDED |

Criteria 3 and 4 are `CLASS_D_EXCLUDED`: actual block mutation, path wear and live
world placement are outside the authorized Phase 4 claim.

## K. Failure and limitation analysis

- The suite is a decision-layer comparison, not a world-mutation test. The emulator
  is not Minecraft parity.
- The temporary symlinked root is a harness workaround for a hard-coded Phase 3 path;
  it changes no production source and no Phase 3 artifact.
- The fixture hash substitutes for separate initial-state and schedule hashes, as in
  F09.
- The threshold matrix samples 48 discrete cases; it does not map the full threshold
  surface.
- No production path threshold, gate, direction rule or cooldown was changed.

Classification: **none** for the decision-layer claim. The CLASS D world-mutation
questions remain explicitly excluded, not failed.

## L. Scientific verdict

**Verdict: PASS.**

The production path decision layer and independent reference model agree on all 631
comparisons, including 48 threshold cases, with zero mismatches. Eligibility follows
the production thresholds, `CREATE_ROAD` respects activation/persistence gates,
direction is cardinal and follows the strongest corridor, and cooldowns/existing
paths suppress repeated mutation. Actual world mutation and path wear remain CLASS D
and are not claimed.

## M. Remaining questions

1. Verify the same decisions against a live Minecraft world (CLASS D, not
   authorized here).
2. Map the full corridor-strength × tendency threshold surface rather than 48 cases.
3. How does path wear feed back into later eligibility?
4. Do existing paths alter corridor selection beyond the not-recreated rule?
5. Are cooldown semantics stable across save/load?
