# Phase 9 — Gameplay Demonstration

**Status:** PASS for the demonstrated server-side gameplay loop; graphical observation is a
separate gate and is not claimed here.
**Artifact:** `utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**Platform:** disposable Fabric 1.20.4 server, flat grass platform at y=95, player feet y=96,
ordinary survival client (mineflayer protocol bot).

All values below are **[measured]** from the real server unless marked **[interpretation]**.
The demonstration is a sequence of independent actions on one live world, not a scripted
movie. Each consequence was checked against the world or the persisted region state, not only
against a log line.

---

## 1. Demonstrated loop

| Step | Player action | Observable consequence | Independent check |
|---:|---|---|---|
| 1 | Walk one full chunk pass | Traversal exposure **15.918**, below the **31.0** gate | `chunkinfo` read; chunk stayed grass |
| 2 | Walk the same route a second time | Exposure **31.765**, `eligible=true` | `chunkinfo` read |
| 3 | Continue ordinary walking | **8 `dirt_path`** blocks appeared along the route | World scan returned `dirt_path: 8` at x = 768, 770, 772, 774, 776, 778, 780, 782, y = 95, z = 200 |
| 4 | Mine stone/ore in the same area | Region `mined` counter advanced; sub-surface blocks removed | Block scan and region report |
| 5 | Chop a four-log oak pillar | Region `trees=1`, three further logs labelled `felled_log` | Perturbation stream and block scan |
| 6 | Place netherrack and ignite it | Region `structures=1`, `fires=1` | World blocks contained `netherrack` and `fire` |
| 7 | Walk into fresh chunks | One `EXPLORATION` perturbation per first entry | Semantic perturbation stream |
| 8 | Stop and restart the server, re-enter the area | Region identity, age, maturity, counters and path blocks survived | `utd_region_state.dat`, restart log, world scan |

## 2. Step detail

### 2.1 Walking creates a path only after repeated use

One pass = 15.918 exposure; two passes = 31.765. At the first value the chunk is not eligible
and no path block is created. At the second value the gate opens and eight `DIRT_PATH` blocks
replace grass along the walked cardinals. The negative control (a separate corridor walked
once) produced zero paths.

**Measured:** the block mutations, exposure values and threshold.
**[interpretation]** The mechanic reads as "a route used repeatedly becomes a visible trail",
which is the intended gameplay value. It is not a generic footprint on first contact.

### 2.2 The same region accumulates a history

After the walking and mining session the region report showed:

```
identity=2 chunks=5 age=46 maturity=0.0202 state=DORMANT trees=0 mined=87
fires=0 structures=0
```

After a stop/restart the same identity was restored with `age=46` (continuing, not reset) and
`mined=87`, from `world/data/utd_region_state.dat`. A later contraction left one loaded chunk
with `age=91, maturity=0.0283, trees=1, mined=90`. The final live counter test showed
`age=158, maturity=0.0341, trees=1, mined=90, fires=1, structures=1`.

**Measured:** identity preservation across restart, monotonic age, maturity growth, persisted
counters.
**[interpretation]** The region behaves as a continuing place with a history, not a fresh
in-memory object created on every load.

### 2.3 Forestry attribution distinguishes a tree from its logs

The first block of a four-log pillar produced `mature_tree`; the remaining three produced
`felled_log`. The region `trees` counter moved by one, not four. The same test before the fix
reported `trees=4`.

### 2.4 Counters follow confirmed world changes

Placing netherrack incremented the bounded intentional-placement proxy once. Igniting it
incremented `firesStarted` once, only after the next tick observed `FIRE` at the target.
Independent block verification found both blocks.

### 2.5 Exploration is first entry, not presence

A teleport directly into a fresh chunk emitted no `EXPLORATION` trace. Walking from that
position into the adjacent fresh chunk emitted exactly one. Walking the older corridor emitted
one trace per newly entered chunk and none on revisit.

### 2.6 What a player would see

**[interpretation]** On a graphical client the player would see grass turn to a dirt path along
a repeatedly used route, mined blocks disappear, the region's age/maturity grow in the region
report, and the same region survive a restart. This report does not claim that a human observed
those pixels; the graphical gate is covered separately in
`PHASE9_GRAPHICAL_CLIENT_VALIDATION.md`.

## 3. Limits of the demonstration

- The platform is flat test terrain. Natural hills, water, cliffs and invalid surfaces were not
  walked for this demonstration.
- Only one player session and one region were active at a time.
- A true region split/merge was not staged live.
- Two simultaneous formed regions were not persisted live.
- The demonstration uses a protocol bot, not a human at a keyboard.
- Graphical appearance, HUD readability and client framerate were not part of this gate.

These limits are carried into `PHASE9_REMAINING_GAPS.md`. They do not invalidate the measured
server-side consequences; they bound what the demonstration proves.

## 4. Gate

| Gate | Verdict |
|---|---|
| A repeated route produces a visible path | PASS |
| A single pass does not | PASS |
| Mining, forestry, fire and placement update the region | PASS |
| Exploration emits on first entry only | PASS |
| Region identity/age/counters survive restart | PASS |
| Human graphical observation of the loop | NOT TESTED here (separate gate) |

## 5. Measured evidence vs interpretation

**Measured:** exposure values, threshold, block coordinates, region fields before/after restart,
perturbation labels, counter changes and independent block scans.

**Interpretation:** the claim that these combine into a coherent playable loop. The individual
consequences are measured; the "feel" of the loop and its visual presentation are not.

## 6. Evidence

- `evidence/logs/two_pass_new_threshold_first.log`
- `evidence/logs/two_pass_new_threshold_second.log`
- `evidence/logs/scan_two_pass_new_threshold.log`
- `evidence/logs/single_pass_negative_control.log`
- `evidence/logs/scan_single_pass_negative.log`
- `evidence/logs/regions_after_persistence_restart.log`
- `evidence/logs/regions_after_forestry2.log`
- `evidence/logs/regions_after_placefire.log`
- `evidence/logs/forestry_tree2.log`
- `evidence/logs/placefire.log`
- `evidence/logs/exploration_walk.log`
- `evidence/logs/exploration_traces_after_walk.log`
- `evidence/reports_meta/forestry_exploration_perturbations.jsonl`
