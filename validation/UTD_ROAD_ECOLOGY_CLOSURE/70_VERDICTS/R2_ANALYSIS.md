# R2_road — analysed road evidence

Source: `../10_ROAD/R1_road_final_world.json` and `/home/lenovo/Git/new_world/validation/UTD_ROAD_ECOLOGY_CLOSURE/10_ROAD/R2_road_final_world.json` (read from the saved world).

## Passes

| pass | lane z | direction | ok | skipped wp | seconds |
|---|---|---|---|---|---|
| 1 | -268 | east | True | 0 | 21.5 |
| 2 | -268 | west | True | 0 | 23.7 |
| 3 | -268 | east | True | 0 | 21.3 |
| 4 | -268 | west | True | 0 | 22.7 |
| 5 | -268 | east | True | 0 | 21.5 |
| 6 | -268 | west | True | 0 | 22.6 |
| 7 | -268 | east | True | 0 | 21.5 |
| 8 | -268 | west | True | 0 | 22.6 |
| 9 | -268 | east | True | 0 | 21.4 |
| 10 | -268 | west | True | 0 | 22.6 |
| 11 | -268 | east | True | 0 | 20.3 |
| 12 | -268 | west | True | 0 | 22.6 |

## Road geometry (864..927, z=-268±4)

* covered columns: 64 / 64 (100.0%)
* mean width: 3.88 cells; max width: 7
* contiguous runs (x0..x1, length): [[864, 927, 64]]
* worn 4×4 cells: 19 across rows [-68, -67]
* road columns per cell: {"216,-67": 15, "217,-67": 14, "218,-68": 7, "218,-67": 14, "219,-68": 14, "220,-67": 15, "221,-67": 15, "222,-67": 14, "223,-67": 15, "224,-68": 10, "224,-67": 14, "225,-68": 9, "225,-67": 9, "226,-68": 14, "227,-68": 15, "228,-67": 15, "229,-67": 14, "230,-67": 16, "231,-67": 9}

## Surface transitions (baseline → final)

* `minecraft:grass_block->minecraft:dirt_path`: 54
* `minecraft:grass_block->minecraft:dirt`: 29
* `minecraft:dirt_path->minecraft:coarse_dirt`: 23
* `minecraft:dirt->minecraft:coarse_dirt`: 22
* `minecraft:grass_block->minecraft:coarse_dirt`: 18
* `minecraft:dirt->minecraft:dirt_path`: 12
* `minecraft:dirt->minecraft:grass_block`: 1

## D3 cover resolution

* covered soil columns at baseline: 500
* soil worn under cover: 89
* cover removed/changed: 0 / 15
* examples (worn under cover): [["864,-267", "minecraft:dirt_path", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["864,-266", "minecraft:dirt_path", "minecraft:coarse_dirt", ["minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves"]], ["865,-267", "minecraft:dirt_path", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["865,-266", "minecraft:grass_block", "minecraft:coarse_dirt", ["minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves"]], ["865,-265", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves"]], ["866,-266", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["866,-265", "minecraft:dirt_path", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["868,-268", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves"]]]

## D3 causal checks

* road blocks above ground (must be 0): 0
* cover block replaced by road material (must be 0): 0
* corridor covered soil: 217 worn 47.9%; corridor open soil: 350 worn 41.1%
* active cells (19): covered 119 worn 87.4%; open 179 worn 80.5%

## D4 composition lattice

* band columns [0.65,0.80) with density<0.93: 86
* band → coarse_dirt: 33
* band → dirt_path (FAIL if >0): 9
* band other: 44

## D4 composition restricted to ESTABLISHED_ROAD cells

* road-stage cells observed: 14
* band columns in road-stage cells: 34
* band → coarse_dirt: 33 (PASS when equal to band count)
* band → dirt_path: 0 (FAIL if >0)
* band → other: 1
* stage ESTABLISHED_ROAD: 224 columns, 34 band, 33 coarse, 0 path
* stage ESTABLISHED_TRAIL: 80 columns, 12 band, 0 coarse, 9 path
* stage INITIAL_WEAR: 80 columns, 16 band, 0 coarse, 0 path
* stage NATURAL: 192 columns, 24 band, 0 coarse, 0 path

## D2 spatial ledger (final chunkinfo)

| chunk | exposed cells | distinct cursors | max cell exposure | stages |
|---|---|---|---|---|
| 53,-17 | 1 | [0] | 0.26 | {"NATURAL": 1} |
| 54,-17 | 15 | [0, 4, 6, 12, 14] | 82.14 | {"NATURAL": 10, "ESTABLISHED_TRAIL": 1, "ESTABLISHED_ROAD": 4} |
| 55,-17 | 16 | [0, 2, 6, 12, 14] | 82.39 | {"INITIAL_WEAR": 2, "NATURAL": 10, "ESTABLISHED_ROAD": 4} |
| 56,-17 | 15 | [0, 4, 8, 10, 14] | 110.10 | {"ESTABLISHED_TRAIL": 3, "ESTABLISHED_ROAD": 3, "NATURAL": 9} |
| 57,-17 | 16 | [0, 8, 10, 14] | 86.76 | {"INITIAL_WEAR": 3, "NATURAL": 9, "ESTABLISHED_ROAD": 3, "ESTABLISHED_TRAIL": 1} |

