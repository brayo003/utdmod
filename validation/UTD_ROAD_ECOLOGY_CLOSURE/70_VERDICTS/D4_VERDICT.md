# D4 — Monotone road composition lattice

## Defect

The composition table was not monotone: a cell at a later stage could be re-written to an
earlier material, so a mature road could revert to `dirt_path` (or grass) when re-sampled.

## Repair (source)

`RoadWearModel.compositionFor` now uses the monotone lattice
`NONE(0) < EXPOSED_DIRT(1) < DIRT_PATH(2) < COARSE_DIRT(3)`.
A column may only move to an equal or later target; earlier targets are refused.

## Protocol amendment

`PROTOCOL_AMENDMENT_01.md` withdrew the original "zero `dirt_path` in road-stage cells" clause:
`dirt_path` is the correct stage-2 band material, and the falsification condition is the
monotone rule (no downgrade), evaluated on the band plus the world diff.

## Evidence

Restricted to cells whose final stage is `ESTABLISHED_ROAD` (`10_ROAD/R2_analysis.json`,
`composition_by_stage`):

* road-stage cells: **14**
* band columns: **34**
* band → `coarse_dirt`: **33**
* band → `dirt_path`: **0**
* band → other: **1** (one column that never received a band write; left unsampled)

World-diff transitions confirm no downgrade in the band:

* `dirt_path → coarse_dirt`: 23
* `dirt → coarse_dirt`: 22
* `grass_block → coarse_dirt`: 18
* `dirt_path → grass_block` / `coarse_dirt → dirt_path` / `coarse_dirt → dirt`: **0**

The one `dirt → grass_block` transition in the diff is outside the band write set and is
reported as unexplained rather than silently ignored (`R2_ANALYSIS.md`, `PROTOCOL_AMENDMENT_01.md`).

## Verdict

* **Engineering: PASS**
* **Gameplay: PASS** — 33/34 band columns at the final lattice material, zero downgrades.
  The single unsampled band column is disclosed.
