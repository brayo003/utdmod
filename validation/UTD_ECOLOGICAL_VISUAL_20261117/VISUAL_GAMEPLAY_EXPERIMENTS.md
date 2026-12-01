# Visual gameplay experiments

Candidate: SHA-256 `899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76`
Pre-fix candidate: SHA-256 `941382951eb1409df0683e9d0a906841ab89d74cc91ad89f8586d937898dce20`
Pre-fix defect record: `PRE_FIX_FLOWER_DEFECT.md`

## 1. Environment

| Item | Value |
|---|---|
| Server | dedicated Fabric 1.20.4 server, isolated directory `/tmp/opencode/utd_visual/server` |
| World | fresh `world_fixed`, seed `utdvisual20261118` (`level.dat` seed 1224142958) |
| Ports | server 25566, RCON 25586 |
| Client | real Fabric client, 1280×720, render distance 8, joined `localhost:25566` as `brayo003` |
| Server mods | candidate + fabric-api 0.97.3 |
| Gamerules | `doDaylightCycle=false`, `doWeatherCycle=false`, `doMobSpawning=false`, `randomTickSpeed=0`, `doFireTick=false`, `keepInventory=true` |
| Difficulty | peaceful; time 4000; weather clear |
| Host | 7.8 GB RAM, Firefox closed for the run with user approval |

The player was staged at real ground level, never spawned at height and never dropped:

1. spectator teleport to the site, chunk load, `save-all flush`;
2. ground height read from the saved world (`stage.ground_y`);
3. survival teleport to `ground + 1`:
   - initial site `(-504.5, 64.0, -488.5)`, ground 63;
   - spawn point set to `(-504, 64, -488)`;
   - health 20.0, resistance IV applied for the whole run;
4. position and health re-read by RCON after every teleport.

No fall death, no respawn at world spawn, no unplanned travel.

## 2. Disturbance method

Genuine client gameplay through Baritone, not a command that edits blocks:

```
#mine minecraft:grass_block
```

The player breaks blocks through the normal client/server path
(`PlayerBlockBreakEvents.AFTER` → perturbation → substrate → region → ecology). Baritone was
stopped with `#stop` at the end of each burst.

**Disclosed staging:** because a bare-hand break rate was too slow to accumulate disturbance
before substrate tension decayed, the player was given a staged tool and effect:

- `netherite_shovel` with Efficiency V;
- `haste` IX for the duration of the run.

These affect only break speed. They place no blocks, edit no world state and contribute no
disturbance themselves. The blocks were broken by the player character.

## 3. Measurement

All composition numbers come from the **saved Anvil world**, not from mod counters:

- box: `x -544..-465`, `z -528..-449` (80×80 = 6 400 columns, five by five chunks);
- every column stack read to depth 10; ground = first non-cover block from the top;
- classification: `grass_bare`, `grass_cover`, `dirt`, `coarse`, `gravel`, `path`, `water`,
  `other`; cover census includes flowers, dead bush, short/tall grass, ferns, moss, saplings,
  mushrooms, canopy leaves;
- patch metrics: 4-connected components ≥ 5 columns; `perimeter / (4·√area)` where a perfect
  rectangle = 1.0 and a ragged shape > 1.0;
- maps: `plot_analysis.py` renders every column to a PNG, chunk grid overlaid.

Distinguishing player from ecology:

| Written block | Writer |
|---|---|
| air above a one-block-lower surface | player mining |
| `dirt` at `y−1` | player mining (grass block removed) |
| `gravel` | ecology, mining treatment only |
| `coarse_dirt` | ecology, fire/forestry/hunting treatment |
| `dead_bush` | ecology |
| removed short/tall grass/fern | ecology thinning or player support removal |

## 4. Phases and results

| Phase | Wall time | What happened | Ecology counters at capture |
|---|---|---|---|
| A0 baseline | 04:41:07 | untouched site, no regions | 0 columns, 0 regions |
| A1 light | 04:43:16 | first mining burst, ~180 blocks, 3-chunk region | 1 136 columns, 64 thinned, 131 exposed, 158 dead bush, 43 restored |
| A2 heavy | 04:45:48 | second burst in a second spot, region age 217 | 4 172 columns, 91 thinned, 228 exposed, 425 dead bush |
| A3 recovery early | 04:47:37 | mining stopped; local states still finishing | 6 352 columns, 91 thinned, 232 exposed, 527 dead bush |
| A3 recovery late | 04:50:41 | 3 more minutes of recovery support | 9 256 columns, 152 restored, 73 regrown, 582 dead bush |
| A4 renewed | 04:52:53 | third mining burst on the recovered area | 107 thinned, 233 exposed, 615 dead bush, restored frozen at 155 |
| A5 reload 1 | 04:56:03 | server stopped and restarted, no region active | 0 new columns |
| A6 reload 2 | 04:58:23 | second stop/restart, no region active | 0 new columns |

### 4.1 Composition (box totals)

| Metric | A0 | A1 light | A2 heavy | A3 recovery late | A4 renewed |
|---|---|---|---|---|---|
| grass columns | 6 381 | 6 038 | 5 708 | 5 811 | 5 754 |
| grass with cover | 1 722 | 1 667 | 1 582 | 1 610 | 1 613 |
| degraded ground (dirt+coarse+gravel) | 0 | 325 | 638 | 531 | 585 |
| degraded fraction of soil | 0.0 % | 5.1 % | 10.0 % | 8.4 % | 9.2 % |
| of which gravel (ecology only) | 0 | 93 | 163 | 166 | 166 |
| dead bush | 0 | 136 | 190 | 144 | 164 |
| flowers | 50 | 50 | 50 | 58 | 59 |
| canopy blocks | 804 | 804 | 804 | 804 | 804 |

### 4.2 Patch structure

| Phase | Degraded components ≥5 | Largest patches | perimeter / rectangle (mean / max) |
|---|---|---|---|
| A1 | 3 | 293, 17, 12 | 1.658 / 1.718 |
| A2 | 3 | 490, 110, 35 | 1.827 / 2.078 |
| A4 | 2 | 541, 35 | 1.901 / 2.164 |

A perfect upscaled chunk rectangle would be 1.0. The measured shapes are ragged, cut across
chunk boundaries and contain intact islands (see the maps).

### 4.3 Refuges

Within 8 blocks of the 165 ecology-written degraded columns at A2:

- 1 237 columns in the neighbourhood;
- 723 (58.4 %) are **unmined intact grass**;
- 195 (15.8 %) still carry ground cover;
- 2 flower columns survive within 2 blocks of degraded ground; no flower was lost.

The bare core is bounded by intact grass and cover in every direction, not only at the box edge.

### 4.4 Recovery

Between A2 and A3-late, with no further disturbance:

- degraded ground 638 → 531 (−107 columns, all `dirt → grass`);
- dead bush 190 → 144;
- cover columns 1 582 → 1 610;
- flowers 50 → 58 (eight new flower columns, all placed on intact grass that previously had no
  cover);
- `visual_restored` 46 → 152, `visual_regrown` 15 → 73.

Recovery is not monotonic in its first minute: dead bush rose to 201 at A3-early because local
succession states were still finishing their degradation when mining stopped. It turned over
after that. Gravel did **not** decrease (166 → 166): mining spoil is durable by design.

### 4.5 Renewed disturbance

Between A3-late and A4:

- degraded ground 531 → 585 (+54 `dirt`, all from new player breaks);
- dead bush 144 → 164;
- thinned 91 → 107;
- `visual_restored` froze at 155 during the burst;
- no flower was lost (58 → 59).

### 4.6 Reload determinism

The world was saved, the server stopped, restarted and captured at A5, then stopped and
restarted again and captured at A6.

**A4, A5 and A6 are column-for-column identical: 0 changed columns** out of 6 400, with zero new
`gravel`, `dirt`, dead bush or flower changes. No block reverted and no visual decision
re-rolled on reload.

Caveat stated plainly: at reload time no region was active (`regions total=0`, tension had
decayed), so this proves **persistence and absence of reload flicker**, not an active re-derivation
of plans against a live degrading state. Field determinism itself is covered by the 22 unit
tests; it is not claimed as gameplay proof.

### 4.7 Visual observation

Screenshots at three fixed ground viewpoints (`south_rim_north`, `west_rim_east`,
`centre_north`) are stored per phase. A2 and later show, in one frame:

- a grey gravel field with scattered dead bushes (degraded core);
- bare grass and intact grass at the edges (transition and intact ground);
- dark-green cover patches and yellow flower dots surviving on the right-hand slope (refuges);
- no uniform dirt conversion and no chunk-aligned rectangle.

Weather: rain streaks are visible in some frames despite `weather clear` + `doWeatherCycle=false`.
This is cosmetic and does not affect any block measurement; it is disclosed rather than edited
out.

## 5. Confounds and how they were handled

1. **The player mined the same chunks that degrade.** Local succession is driven by breaks in the
   chunk, so the core is necessarily player-touched. Ecological writes are identified by material
   signature (`gravel`, `coarse_dirt`, `dead_bush`, thinned cover) and by the visual counters, and
   the report never treats a player-made hole as an ecological effect.
2. **Other mod subsystems touch the surface.** `ResourceRegenerationActuator` can convert a
   single `coarse_dirt` column per chunk back to grass when recovery state ≥ 0.5. There were only
   2 `coarse_dirt` columns in the box, so the effect on the totals is negligible; recovery claims
   are anchored on `dirt → grass` and cover/dead-bush changes plus counters, not on coarse dirt.
3. **Cross-run flower baseline differs** (54 in the pre-fix world, 50 in the final world, same
   nominal seed). The cause was not established. All verdicts use within-run comparisons only.
4. **Region lifetime.** Tension decayed after each burst and the region shrank from 3 chunks to 1
   and then 0. The visual system only acts while a region exists; this is existing architecture,
   not a new gate.

## 6. Pre-fix run (candidate 94138295)

A shorter run on a separate fresh world (`world`) exercised the same method in two phases
(baseline and one mining burst). Spatial behaviour was already correct, but two flower columns
were destroyed by ecological ground exposure. Full detail, including the preserved region file
and the exact columns, is in `PRE_FIX_FLOWER_DEFECT.md`. That run is **not** used for any
acceptance verdict of the final candidate.
