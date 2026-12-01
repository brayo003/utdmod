# D3 — Cover-aware surface resolution

## Defect

The road helper sampled the highest non-air block, so it treated grass, flowers, leaves, snow and
vines as "the surface". Wearing such a column wrote a road block into the cover's position
instead of the soil underneath, and could delete the cover.

## Repair (source)

`SpatialBehaviorHelper.findSurfaceBlock` / `resolveGroundY` now skip decorative cover
(`short_grass`, `tall_grass`, ferns, flowers, all leaves, vines, snow) and stop at the first
ground or obstruction. The cover block is never mutated and the road is written only into the
soil beneath it. The same resolver is used by the ecology sampler.

## Evidence (R2 corridor x864–927, z=-268±4)

| Metric | Value |
|---|---|
| road blocks written above ground | **0** |
| cover block replaced by road material | **0** |
| covered soil columns (corridor) | 217 |
| covered soil worn | 104 (47.9%) |
| open soil columns (corridor) | 350 |
| open soil worn | 144 (41.1%) |
| covered soil in active cells | 112, worn 71 (63.4%) |
| open soil in active cells | 123, worn 71 (57.7%) |

Source: `10_ROAD/R2_analysis.json` (`cover_deep`), `70_VERDICTS/R2_ANALYSIS.md`.

Covered soil is **not systematically excluded**: within cells that received wear, covered
columns are worn at a slightly *higher* rate than open columns (63.4% vs 57.7%), which is what a
cover-aware resolver should produce (cover keeps the column un-worn by foot traffic otherwise).

## Verdict

* **Engineering: PASS**
* **Gameplay: PASS** — no cover destruction, no above-ground road blocks, no exclusion bias.
