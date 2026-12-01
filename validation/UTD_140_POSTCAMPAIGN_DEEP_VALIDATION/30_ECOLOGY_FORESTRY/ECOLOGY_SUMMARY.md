# Forestry ecology and succession (E1–E5)

Site: taiga/forest tile around `x=32..80, z=0..48` (spruce, 245 surface log columns at
baseline). Neighbouring stone outcrop at `x≈55, z≈12` used for a real region bootstrap.
All movement, stone mining and log felling were real Baritone survival actions.

## E1 — pristine baseline (PASS)

`E1_baseline.json` (18:44): the forest box contained **no owned chunk, no region identity and
zero road exposure**; the only region in the save was the road-site region 1 at `chunk -78,87`.
245 spruce log columns, 2211 spruce leaves, 1385 grass blocks. Baseline is pristine for this
site.

## E2 — region bootstrap by real mining (PASS)

Teleport to the natural stone outcrop and `#mine stone` for 80 s. Baritone mined 82 stone and
created region **identity 2, chunk `[3,0]`, 82 blocks mined, maturity 0.027, state DORMANT**
(`E1_mine01.json`). After the later felling epoch the same region recorded 128 blocks mined.
Region formation from real mining is confirmed.

## E3 — concentrated real felling (FAIL)

`#mine spruce_log` for 130 s from `(56,69,8)`, checkpoints at 60 s and 120 s plus end.

| Observation | Before felling | After felling |
|---|---:|---:|
| Surface spruce logs in box | 245 | 230 |
| Spruce leaves in box | 2211 | 2149 |
| Region 2 `treesCut` | 0 | **2** |
| Region 2 `blocksMined` | 115 | 128 |
| Region 2 succession stage | HEALTHY | HEALTHY |
| Region 2 `succession.updated` | 0 | **0** |
| Region 2 `degrade` / `ground` / `veg` | 0 / 0 / 1.0 | 0 / 0 / 1.0 |
| Local unit `[3,0]` type | mining | **forestry** |
| Local unit `[3,0]` stage / degrade | HEALTHY / 0 | HEALTHY / 0 |

Fifteen log blocks were removed, but Baritone wandered out of the region-owned chunk and only
two tree cuts were attributed to region 2. Even those two produced **no succession update**:
the persisted `succession.updated` field is still `0`, the stage is still `HEALTHY`, and
ground/vegetation condition are unchanged. No ground degradation, no leaf/ground treatment
and no `coarse_dirt`/gravel/rubble appeared. E3 **FAIL**: real forestry does not drive the
succession model.

### Root cause (source-confirmed)

`src/main/java/com/utdmod/UTDMod.java` lines 88–89:

```java
// Independent ecology/supplemental spawn systems are disabled in the deterministic substrate validation path.
// TensionSpawnEcology.register();
// RegionEcologyManager.register();
```

`RegionEcologyManager` is the only component that consumes `treesCut`/`blocksMined` history
and calls `SuccessionModel.update`. Because its `END_SERVER_TICK` hook is never registered,
history counters and local disturbance stamps accumulate, but are never interpreted. This is
consistent with every persisted region in this campaign having `succession.updated = 0` and
`lowTensionTicks = 0`.

## E4 — succession degradation ladder (FAIL by construction)

The ladder `HEALTHY → EARLY_DISTURBANCE → DEGRADED → SEVERELY_DEGRADED → FRACTURED` cannot be
entered while `RegionEcologyManager` is unregistered. With the manager disabled there is no
path from a felled tree to `SuccessionModel.degrade()`. This is a not-exercisable subsystem,
not a threshold that was merely missed: 2 attributed cuts inside the region produced exactly
zero update calls.

## E5 — recovery (NOT EXERCISED)

120 s of recovery observation after felling (`E1_recovery_060/123.json`) changed nothing:
region 2 stayed `HEALTHY`, `succession.updated = 0`, `lowTensionTicks = 0`, ground 0, veg 1.0,
`treesCut` 2. Recovery requires `lowTensionTicks >= 40` and `recoverySupport > 0`; with the
manager unregistered the counter never advances. The underlying road/ecology recovery
interaction (C2) therefore cannot be tested in this candidate build.

## Limitations

- Baritone's nearest-log choice dispersed 15 cuts across several chunks; only 2 landed in the
  owned chunk. A tighter felling pattern would raise the attributed count, but cannot change
  the `succession.updated = 0` result while the manager is disabled.
- The forest box contains a village path west of the outcrop (36 `dirt_path` columns at
  baseline), so only the log/leaf/grass counts are used as ecology evidence, never those paths.
