# Protocol amendment 01 — D4 acceptance wording

Registered: 2026-11-17, before the R1/R2 composition analysis was run.
Status: additive erratum. No threshold, coefficient or definition is changed.

## What was registered

`EXPERIMENT_PROTOCOL.md`, matrix row R2, column "Primary acceptance" reads:

> band `[0.65,0.80)` → `coarse_dirt`, zero `dirt_path` in road-stage cells

The falsification rule for D4 reads:

> D4 FAILS if any road-stage band column remains `dirt_path`, or if a `coarse_dirt`
> column is downgraded to `dirt_path`.

## Why the second clause is withdrawn

`RoadWearModel.compositionFor` is the production definition of road composition:

* `ESTABLISHED_ROAD`: `material < 0.65 → DIRT_PATH`, otherwise `COARSE_DIRT` (for `density < 0.93`);
* `ESTABLISHED_TRAIL`: `material < 0.80 → DIRT_PATH`, otherwise `EXPOSED_DIRT`.

A road-stage cell therefore *legitimately* contains `dirt_path` columns wherever
`material < 0.65`. Requiring "zero `dirt_path` in road-stage cells" would fail a correct
implementation. The falsification rule is the operationally meaningful criterion and is the
one used.

## Primary acceptance actually applied for R2 / D4

1. Every column with `0.65 ≤ material < 0.80` and `density < 0.93` in a road-stage cell must
   end as `coarse_dirt` (it is `dirt_path` at trail stage and must be upgraded).
2. No column that reached `coarse_dirt` may be `dirt_path` or `dirt` afterwards (no downgrade).
3. Descriptive (not pass/fail): `dirt_path` fraction among road-stage worn columns must be
   compatible with the `material < 0.65` share.

All criteria are evaluated from the saved world (`measure.py composition`), not from mod
counters.
