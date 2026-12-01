# F09 — Region lifecycle aggregation

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `F09` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `F09` — Region lifecycle aggregation |
| Authorized class | CLASS A |
| Frozen specification | `simulation_lab/reference/experiments/F09_region_lifecycle/experiment.properties` |
| Configs | `simulation_lab/reference/phase4/configs/F09/` |
| Runs | `simulation_lab/reference/phase4/runs/F09/` |
| Analysis | `simulation_lab/reference/phase4/analysis/F09/` |
| Family verdict | **PASS** |
| Failure classification | **none** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.

## A. Question

How do regions form, grow, split, merge, disappear and reform, and how are state,
age, maturity and inheritance assigned across refreshes?

## B. Hypotheses

- **H1.** Regions form only from loaded chunks above the production threshold under
  4-connectivity.
- **H2.** Region state follows the production classification ladder.
- **H3.** Inheritance follows best chunk overlap rather than persistent IDs.
- **H4.** Split, merge and reformation produce the documented age resets.

## C. Design and controls

This family is a deterministic fixture suite, not a parameter sweep. It compares
the production `RegionManager.refresh` against an independent reference aggregation
over 13 lifecycle fixtures plus one state-classification table. Fixtures are sorted
by filename and executed without wall-clock dependence. The fixture directory is the
authoritative initial-condition and schedule definition.

Fixtures cover: single cell, two-cell connection, disconnected cells, diagonal-only
cells, growth, split, merge, disappearance, reformation, state inheritance, fractured
state, threshold boundary and unloaded boundary.



## D. Initial conditions and parameters

Each fixture defines its own synthetic grid, loaded set, chunk layout and initial
substrate/tension. The run records the fixture directory hash
`e279607d…e64` and the contract hash `2f1ce0ed…`. Production thresholds and defaults
are used with no parameter overrides. Because the fixture directory is both the
initial state and the schedule, the fixture hash substitutes for the per-arm
initial-state and schedule hashes that the config-driven families record; this is
documented as a provenance substitution, not a hidden gap.

## E. Schedules and controls

The suite performs 21 refreshes across the 13 lifecycle fixtures and six
state-classification comparisons. Each refresh compares the canonical chunk-set key,
region count, size, age, potential, state and inheritance source. The comparison is
by canonical chunk set, not by transient region ID, so a stable region cannot pass
merely because an ID was reused.

## F. Execution and provenance

Two full suite runs were executed (`rep1`, `rep2`) and are byte-identical; the
specification requires replication 1, so the second run is a determinism repeat, not
an independent sample. Both record 441 comparisons and 0 failures. The run metadata
records `fixtures=13`, `refreshes=21`, `comparisons=441`, contract and reference
source hashes, and the fixture hash. No Phase 3 fixture or report was modified.

## G. Raw summary

| Arm | Measurement | Value | Unit |
|---|---|---:|---|
| `fixture_suite` | summary rows | 14 | rows |
| `fixture_suite` | lifecycle fixtures | 13 | fixtures |
| `fixture_suite` | classification tables | 1 | tables |
| `fixture_suite` | total refreshes | 21 | refreshes |
| `fixture_suite` | field comparisons | 441 | comparisons |
| `fixture_suite` | failed comparisons | 0 | failures |
| `fixture_suite` | maximum absolute field difference | 0 | field |
| `merge` | merge: maximum region count | 2 | regions |
| `merge` | merge: final region count | 1 | regions |
| `split` | split: maximum region count | 2 | regions |
| `split` | split: final region count | 2 | regions |
| `disappearance` | disappearance: final region count | 0 | regions |
| `diagonal_only` | diagonal-only: region count | 2 | regions |
| `reformation` | reformation: maximum age | 1 | ticks |
| `state_inheritance` | inheritance: maximum age | 3 | ticks |
| `fractured_state` | fractured-state classification | FRACTURED | nan |
| `fractured_state` | fractured-state maximum size | 6 | chunks |

## H. Quantitative analysis

**Aggregation agreement.** All 441 compared fields agree exactly: maximum absolute
difference `0.0`, zero failed comparisons. This is stronger than a tolerance pass;
the production and reference aggregations produce identical canonical chunk sets and
identical numeric fields for every fixture refresh.

**Formation and connectivity (H1).** The diagonal-only fixture produces two
single-cell regions, not one merged region, confirming 4-connectivity rather than
8-connectivity. The disconnected fixture likewise produces two regions. The
single-cell and two-cell fixtures produce one region of size 1 and 2 respectively.
The threshold-boundary fixture produces one region with potential `0.02026`, and the
unloaded-boundary fixture produces one region of size 2, so unloaded chunks are not
silently absorbed.

**Lifecycle events (H4).** Merge goes from two regions to one over two refreshes;
split goes from one region to two; disappearance goes from one region to zero;
reformation returns to one region over three refreshes. Growth increases a region to
size 3 with age 2. These are the documented lifecycle transitions, matched exactly by
the reference model.

**Inheritance (H3).** The state-inheritance fixture runs three refreshes, reaches
size 3 and age 3, and its inheritance source is explained by chunk overlap in every
refresh. No fixture supports ID-based inheritance; the comparison is explicitly by
canonical chunk set.

**State ladder (H2): partial coverage.** The observed lifecycle states are `DORMANT`
for most fixtures and `FRACTURED` for the fractured fixture. The six state-
classification comparisons also pass exactly. The suite therefore validates the
states it exercises, but it does not exercise every production state. This is a
coverage limitation, not a mismatch.

**No world claim.** The suite is headless. It says nothing about Minecraft region
diagnostics, player feedback, particles, or world save/load behavior.

## I. Replication and determinism

The two suite runs are byte-identical (`F09_fixture_suite_rep1` and `rep2`), and
all 441 comparison outcomes match. The specification's replication is 1; the second
run is retained only as a determinism repeat. There are no independent stochastic
samples, and none are claimed.

## J. Acceptance evaluation

| # | Pre-registered criterion | Observed | Verdict | Classification |
|---:|---|---:|---|---|
| 1 | Production and reference region aggregation agree on every field | 0.0 | **PASS** |  |
| 2 | Numeric agreement tolerance | 0.0 | **PASS** |  |
| 3 | World diagnostics / player feedback / particles | nan | **NOT_TESTED** | CLASS_D_EXCLUDED |

Criterion 3 is `CLASS_D_EXCLUDED`: it is outside the headless Phase 4 claim and is
not counted as a failure.

## K. Failure and limitation analysis

- The state ladder is only partially exercised (`DORMANT`, `FRACTURED`); other
  production states are not observed in these fixtures.
- The suite uses a fixture-level hash instead of separate initial-state and schedule
  hashes. This is a documented substitution because the fixture directory defines
  both; it should be read as a provenance caveat, not as full per-arm provenance.
- The suite is headless and makes no world, save-file, or player-observation claim.
- Fixtures are synthetic; real chunk-loading and region-boundary behavior is outside
  scope.
- No production region threshold, classification rule, or aggregation code was
  changed.

Classification: **none** for the headless aggregation claim. The state-coverage and
provenance-substitution limitations are noted but do not produce a mismatch.

## L. Scientific verdict

**Verdict: PASS.**

Production and independent reference region aggregation agree on all 441 compared
fields across 13 lifecycle fixtures and 21 refreshes, with maximum absolute
difference `0.0`. Formation is 4-connected, merge/split/disappearance/reformation
transitions match, inheritance is overlap-based, and diagonal-only cells do not
merge. The state ladder is validated only for the states the fixtures exercise, and
the suite's fixture-level hash is a documented provenance substitution.

## M. Remaining questions

1. Add fixtures for the remaining production region states and maturity levels.
2. Does inheritance remain overlap-based when a region splits and later re-merges?
3. How do unloaded chunks and chunk-load transitions affect age and state?
4. Can the same suite be replayed against a real save file without changing the
   aggregation result?
5. Are region diagnostics and player feedback consistent with the headless state?
