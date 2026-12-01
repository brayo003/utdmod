# F09 — Region lifecycle

**Status:** NOT IMPLEMENTED (Phase 1 placeholder).

## Objective

Region formation, maturity, split/merge, decay and lifecycle transitions. BLOCKED on region infrastructure.

## Required before implementation

- dedicated fixtures under `simulation_lab/reference/fixtures/` (or this directory);
- independent expected values where arithmetic permits, not only replay parity;
- explicit CLASS A/B/C/D label in every record;
- observation columns already supported unless new infrastructure is required;
- verification added to the Phase 1 harness or a family-specific harness;
- a signed-off report before the family is marked IMPLEMENTED.

## Notes

The Phase 1 runner already exposes the production state variables and integrates them through
real production classes. This does **not** constitute execution of F09.
