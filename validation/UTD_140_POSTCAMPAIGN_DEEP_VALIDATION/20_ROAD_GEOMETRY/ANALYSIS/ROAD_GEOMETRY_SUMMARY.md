# Curved, branch and protection geometry (RQ4–RQ6)

## Curved route (RQ4)

Polyline: `(-1216,1300) (-1212,1291) (-1206,1285) (-1198,1283) (-1191,1285)
(-1186,1291) (-1184,1299) (-1184,1307)`, 16 real passes.

| Metric | Value |
|---|---:|
| Worn columns | 88 |
| `dirt_path` / `coarse_dirt` | 85 / 3 |
| Cell stages at end | 3 ROAD, 10 TRAIL, 7 INITIAL |
| Polyline samples | 64 |
| Samples ≤ 1 block | 57 (89.1 %) |
| Samples ≤ 2 blocks | 62 (96.9 %) |
| Median deviation | 0.361 blocks |
| p90 deviation | 1.16 blocks |
| Max deviation | 3.162 blocks |

The wear follows the intended arc closely; the largest deviation is at the final
northward hook where the route turns sharply. RQ4 **PASS** for curve fidelity. As on the
straight route, the surface is patchy: 40 expected columns are still pending, 47 are blocked
by `short_grass` and one by oak leaves, so it is a visible curved path rather than a continuous
one. Composition matches the final stage for 84 of 88 worn columns (95.5 %); the other 4 are
`dirt_path` where `coarse_dirt` was expected, all in the `[0.65,0.80)` trail/road material
overlap band.

## Branch route (RQ5)

`branch_run_pass10.json`, 10 real passes over trunk → north arm → south arm → trunk.

| Region | Columns | Worn | `dirt_path` | `coarse_dirt` | Stage summary |
|---|---:|---:|---:|---:|---|
| Trunk `z=1335..1343` | 288 | 81 | 62 | 19 | 140 NATURAL, 148 ROAD |
| North arm `z=1327..1337` | 99 | 16 | 12 | 4 | 65 NATURAL, 34 ROAD |
| South arm `z=1341..1351` | 99 | 10 | 9 | 1 | 55 NATURAL, 16 TRAIL, 28 ROAD |

Worn-column map (`#` = worn, x from −1274 to −1239):

```
z=1332                  ##
z=1335                  ##
z=1336 ....####...##.##.#.#######..###.....
z=1337 ....###....###.#.#.##.####...#.#....
z=1338 ....###....####.##.####.##..####....
z=1339 ....####...##.###.########..##.#....
z=1340             ##
z=1343             #
z=1345             ##
z=1347             ##
z=1350           #
```

Both arms are **recognisable as branches and are anchored at the trunk**, but each has
breaks: the north arm has no wear at `z=1333–1334` between the trunk and its `z=1332` tip,
and the south arm is a sparse dotted line with two-column gaps. There is no continuous
traversable spur. RQ5 = **PARTIAL (geometry present, connectivity FAIL)**.

## Protection (RQ6)

Controlled lane at `z=1360`; 19 surface columns replaced by stone, gravel, cobblestone, sand,
oak planks and andesite, plus a one-deep three-column water pool (`protect_setup.json`).
8 real passes along the lane.

| Check | Result |
|---|---|
| Placed non-soil columns unchanged | 19 / 19 |
| Water pool surface unchanged | 3 / 3 |
| Placed blocks converted to path/coarse | 0 |
| Adjacent untreated grass columns worn | 0 (lane traffic stage only reached INITIAL_WEAR after 8 passes) |
| Traffic actually attributed to lane chunks | exposure 124.1 (`chunk -79,85`), 64.5 (`chunk -80,85`) |

Additional natural-crossing evidence from C1: the grass lane `z=1396` crosses five natural
`stone` columns at `x=-1246..-1242`. After 12 real passes those five columns are still
`minecraft:stone`; the adjacent grass columns became `dirt_path`. See
`C1b_pass00.json` / `C1b_pass12.json`.

RQ6 **PASS**: road wear is terrain-aware for stone, gravel, cobblestone, sand, water and
player-placed planks, and does not overwrite established road surfaces. The same
surface/decoration check that protects stone and water is what blocks `short_grass` (see the
road-quality summary); this is a coherent protection rule but a road-continuity defect.
