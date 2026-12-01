# D2 — Per-cell road sampling cursor

## Defect

The road wear sampler stored a single cursor per chunk. Every 4×4 cell therefore shared one
sampling position, and exposure accumulated unevenly: some cells were re-sampled while others
were starved. Persist/reload also had to migrate the old scalar field.

## Repair (source)

* Per-cell cursor array with additive NBT key `cursors`.
* Legacy scalar `cursor` migrated to the array on load.
* Bounded sampling (`COLUMNS_PER_CELL=2`) so a step cannot scan a whole cell.

## Evidence

Final R1/R2 spatial ledgers (`10_ROAD/R2_analysis.json`, `logs/R2_road_ledger.json`):

| Chunk | cells exposed /16 | distinct cursors | max cell exposure |
|---|---|---|---|
| 54,-17 | 15 | 0, 4, 6, 12, 14 | 82.1 |
| 55,-17 | 16 | 0, 2, 6, 12, 14 | 82.4 |
| 56,-17 | 15 | 0, 4, 8, 10, 14 | 110.1 |
| 57,-17 | 16 | 0, 8, 10, 14 | 86.8 |

* Worn columns are **not** confined to one cell row: rows `-68` and `-67`, 16 distinct cell
  columns (216–231), 19 worn cells with 7–16 worn columns each. The falsification rule for the
  single-cursor defect is therefore satisfied.
* Persistence across restart: after the mid-R2 server restart, `logs/R2_road_ledger.json`
  `R2_road_pass04` chunkinfo already shows non-zero per-cell cursors (14, 6, 8, 10, 12) instead
  of resetting to 0.

## Partial observation (documented, not repaired away)

Only chunks 54 and 56 have worn columns in **two** z-rows; chunks 55 and 57 have one. The road is
3–4 columns wide and fits inside a single 4-block cell row there. This is route geometry, not
cursor starvation: the aggregate falsification test (worn columns spread over two rows and 16
cell columns) passes.

## Verdict

* **Engineering: PASS**
* **Gameplay: PASS** (with the per-chunk row-multiplicity partial explained above)
