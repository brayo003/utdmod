# R1_road — analysed road evidence

Source: `/home/lenovo/Git/new_world/validation/UTD_ROAD_ECOLOGY_CLOSURE/10_ROAD/R1_road_pass00_world.json` and `/home/lenovo/Git/new_world/validation/UTD_ROAD_ECOLOGY_CLOSURE/10_ROAD/R1_road_final_world.json` (read from the saved world).

## Passes

| pass | lane z | direction | ok | skipped wp | seconds |
|---|---|---|---|---|---|
| 1 | -268 | east | True | None | 23.0 |
| 2 | -268 | west | True | None | 22.7 |
| 3 | -268 | east | True | None | 21.7 |
| 4 | -268 | west | False | None | 25.7 |
| 5 | -268 | east | True | 0 | 22.9 |
| 6 | -268 | west | True | 0 | 22.6 |
| 7 | -268 | east | True | 0 | 21.5 |
| 8 | -268 | west | True | 0 | 21.5 |
| 9 | -268 | east | True | 0 | 21.6 |
| 10 | -268 | west | True | 0 | 22.8 |
| 11 | -268 | east | True | 0 | 21.6 |
| 12 | -268 | west | True | 0 | 22.7 |
| 13 | -268 | east | True | 0 | 52.4 |
| 14 | -268 | west | True | 0 | 24.9 |
| 15 | -262 | east | True | 0 | 27.3 |
| 16 | -262 | west | True | 0 | 26.1 |
| 17 | -258 | east | True | 0 | 56.9 |
| 18 | -258 | west | True | 0 | 23.8 |
| 19 | -270 | east | True | 0 | 20.3 |
| 20 | -270 | west | True | 0 | 23.5 |

## Road geometry (864..927, z=-268±4)

* covered columns: 59 / 64 (92.2%)
* mean width: 2.22 cells; max width: 4
* contiguous runs (x0..x1, length): [[864, 873, 10], [875, 899, 25], [904, 927, 24]]
* worn 4×4 cells: 15 across rows [-68, -67]
* road columns per cell: {"216,-67": 8, "217,-67": 8, "218,-67": 8, "219,-68": 11, "220,-67": 9, "221,-67": 10, "222,-67": 11, "223,-67": 9, "224,-67": 11, "226,-68": 10, "227,-68": 11, "228,-67": 10, "229,-67": 9, "230,-67": 8, "231,-67": 9}

## Surface transitions (baseline → final)

* `minecraft:grass_block->minecraft:dirt_path`: 142
* `minecraft:grass_block->minecraft:dirt`: 46

## D3 cover resolution

* covered soil columns at baseline: 521
* soil worn under cover: 45
* cover removed/changed: 0 / 28
* examples (worn under cover): [["864,-267", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["864,-266", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves"]], ["865,-267", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["866,-265", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["868,-266", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["868,-265", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["869,-267", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves"]], ["869,-266", "minecraft:grass_block", "minecraft:dirt_path", ["minecraft:oak_leaves", "minecraft:oak_leaves", "minecraft:oak_leaves"]]]

## D4 composition lattice

* band columns [0.65,0.80) with density<0.93: 86
* band → coarse_dirt: 0
* band → dirt_path (FAIL if >0): 24
* band other: 62

## D2 spatial ledger (final chunkinfo)

| chunk | exposed cells | distinct cursors | max cell exposure | stages |
|---|---|---|---|---|
| 53,-17 | 1 | [0] | 0.30 | {"NATURAL": 1} |
| 54,-17 | 15 | [0, 6, 8, 14] | 44.03 | {"NATURAL": 10, "INITIAL_WEAR": 1, "ESTABLISHED_TRAIL": 4} |
| 55,-17 | 16 | [0, 2, 10, 14] | 39.58 | {"NATURAL": 12, "ESTABLISHED_TRAIL": 4} |
| 56,-17 | 15 | [0, 6, 10, 12] | 57.04 | {"INITIAL_WEAR": 3, "ESTABLISHED_TRAIL": 3, "NATURAL": 9} |
| 57,-17 | 16 | [0, 2, 10, 12] | 44.90 | {"INITIAL_WEAR": 1, "NATURAL": 11, "ESTABLISHED_TRAIL": 4} |

