# UTD 1.4.0 — Live Gameplay Acceptance Report

**Campaign:** `utdmod-1.4.0-road-ecology.jar` (organic roads + ecological succession)
**Date:** 2026-11-17
**Evidence root:** `validation/UTD_140_LIVE_BARITONE_20261117/`
**Candidate SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` (verified before and after the campaign)
**Motion driver:** Baritone 1.10.7 in a real 1.20.4 Fabric client, connected to a dedicated Fabric server; no scripted teleport-walking, no synthetic tension calls, no automated tests counted as gameplay.

---

## A. Executive result

**Overall: PASS for the tested acceptance scope, with explicit gaps.** The candidate is the frozen build and behaves as a coherent gameplay system in a live world: real walking produces a progressive, irregular, patchy dirt-path road; real forestry alone does **not** bootstrap an ecology region, while real mining does; in-region forestry is recorded once a region exists; road and ecology share a region without the ecology destroying the established road surface; and the world survives a full server restart with road geometry, substrate exposure and region history intact.

Headline evidence:

| Claim | Observation |
|---|---|
| Organic road forms from real walking | 0 → 69/145 measured columns (47.6%), mean width 1.88, max 4, 130 `dirt_path` columns after 17 Baritone passes |
| Road is organic, not a clean stripe | 20 separate road runs, 20 gaps (max 17 columns), centre-line SD 1.74, 71 width changes over 145 columns |
| Forestry alone is insufficient for a region | 190 logs / 192 log-break events over 13 chunks → local tension max **0.0086** (< 0.02 formation threshold); `regions total=0` throughout |
| Mining bootstraps the first region | 224 stone → region grows 2→6 chunks, maturity 0.0017→0.0768, local tension max 0.208 |
| In-region forestry is counted | `trees=0→2`, `mined=224→259`, maturity 0.0978→0.1029 while the region was live |
| Road + ecology coexist | 16 real passes inside sustained region `identity=4`; region alive at every checkpoint (maturity 0.0544→0.0647) |
| Ecology does not erase the road | `dirt_path` 32→37 and stable at **37 for 96 s** of recovery; zero path columns reverted |
| Performance | 20 TPS; loaded median 11.2 ms, p99 121.6 ms (idle p99 71.1 ms) |
| Persistence | post-restart geometry identical (69/145, mean 0.897, max 4); region/exposure rehydrated |

**Not proven in this campaign:** curved routes, branch formation, road-through-water/stone terrain safety, long-horizon abandonment decay, fire/hunting/construction/farming ecology, and the coarse-dirt margin reclamation path (no `coarse_dirt` was emitted in the tested corridor). These are reported as NOT RUN or INCONCLUSIVE rather than inferred.

---

## B. Environment and method

### B.1 World and processes

| Item | Value | Evidence |
|---|---|---|
| Server | Fabric 1.20.4, loader 0.15.10, Java 17.0.17, `localhost:25565`, RCON 25585 | `00_PREFLIGHT/environment.txt` |
| Client | Minecraft 1.20.4, Fabric loader 0.18.1, Java 25, 58 mods | `00_PREFLIGHT/client_mods.txt`, client logs |
| Mods loaded | `baritone 1.10.7`, `utdmod 1.4.0-road-ecology`, fabric-api 0.97.3 | client log (`Loading 58 mods`) |
| World | dedicated fresh world, seed `-761473072` (`/seed`), survival | `00_PREFLIGHT/world_seed.txt` |
| Server dir | `/tmp/opencode/utd140/server` (isolated; no existing world touched) | `00_PREFLIGHT/environment.txt` |
| Gamerules | daylight/weather cycles off, time fixed, `randomTickSpeed=3`, `keepInventory=false` | `00_PREFLIGHT/gamerules.txt` |
| Server launch | `java -Xms1G -Xmx2G -XX:+UseG1GC -jar fabric-server-launch.jar nogui` | process args |
| Client launch | SkLauncher-replicated Fabric `KnotClient` command | `tools/build_client_cmd.py` |

### B.2 Controls and invariants

- **Candidate unchanged.** SHA-256 verified before play and re-verified at report time: `1b5c695e…846cd4e`. No UTD source, thresholds, rates, configuration or candidate JAR was modified.
- **One loadable `utdmod`.** Server `mods/` contains only `utdmod-1.4.0-road-ecology.jar` + fabric-api. Client `mods/` contains the same candidate plus non-loadable `.bak` files and Baritone jars; the loaded mod list reports a single `utdmod 1.4.0-road-ecology`.
- **Real player actions only.** Movement and block breaking were performed by Baritone through chat commands in the live client. Teleports were used only for positioning, aerial screenshots and issue recovery; teleports deposit no wear because `TensionServerTick` discards displacements >4 blocks and spectator/creative ticks are ignored.
- **Read-only world measurement.** `tools/anvil.py` reads saved region files directly and was validated against live block positions (e.g. grass at y=73). Measurement never writes to the world.
- **Git untouched.** No commit, reset, stash or clean was performed. Pre-existing working-tree changes in the repository were left as found; this campaign only added the evidence directory.
- **Evidence discipline.** Every experiment has its own log/ledger; pass/fail/inconclusive status is recorded in `EXPERIMENT_LEDGER.md`. Screenshots are copied out of the client screenshot folder into `screenshots/`.

### B.3 Method per subsystem

- **Road:** the pristine corridor `z=-320`, `x=-232…-88` (chunk row `cz=-20`, chunks `cx=-15…-6`) was verified to have 0 road columns before play. Baritone walked it as a chain of 16-block `#goto` waypoints to prevent wide pathfinder detours. Each pass alternates direction. Checkpoints save the world, measure a 9-row strip (`z=-324…-316`) from disk, query `utdserver chunkinfo` for both adjacent chunk rows, and save a screenshot.
- **Ecology:** Baritone `#mine oak_log` and `#mine stone` batches at forest/stone sites; `/utdserver regions`, `chunkinfo`, `regioninfo` and `[TENSION_TRACE]`/`[ECOLOGY]` stdout are the telemetry. Ground state is measured from saved chunks as a census.
- **Combined:** a sustained region was bootstrapped with real stone mining, then a short real road was walked inside the same chunk; region state and ground census were sampled during a recovery window.
- **Persistence:** `save-all flush`, `/stop`, clean restart with identical JVM/args, disk-hash and geometry comparison, then live client reconnect.

### B.4 Deviations from the ideal run

- Host memory is 7.8 GB total; the client was OOM-killed twice. After the second kill the client was relaunched with render distance 4, simulation distance 5, fast graphics and `-Xmx1800m`; no result from before an OOM is used to claim a pass that was not observed.
- The player fell to their death once (survival switched at y=120 for an aerial screenshot). The starting axe was lost; a diamond pickaxe/axe were re-granted for the remaining mining test. This is an operator incident, not a mod behaviour.
- R2 pass 1 lost most exposure attribution to client chunk-load stalls; passes 2–17 are the usable series. Pass 1 is still reported for honesty and excluded from the formation curve.

---

## C. Experiments performed

| ID | What was actually done | Result | Status |
|---|---|---|---|
| P0–P3 | Hash, mod inventory, Baritone check, zero-region/zero-road baseline | candidate and baseline confirmed | PASS |
| R2 | 17 real Baritone passes on pristine z=-320; checkpoints at 1,2,4,8,12,17 | road forms progressively and irregularly | PASS |
| R1/R0 | First pass and earlier z=-352 pilot | exposure attribution hurt by client stalls; excluded | INCONCLUSIVE |
| E1 | Pristine forest baseline | 0 regions, 0 exposure | PASS |
| E2b | 245.7 s forestry-only batch (190 oak logs) | no region; local T max 0.0086 | PASS (negative) |
| E4a | 156.8 s stone-mining batch (224 stone) | region bootstrapped, 2→6 chunks | PASS |
| E2c | 157.6 s forestry inside the formed region | trees 0→2, mined 224→259 | PASS |
| E3 | Spatial distribution of log breaks | 192 breaks across 13 chunks | PASS |
| E5 | Return to ecology site ~40 min later | no active region; no measurable ground recovery | INCONCLUSIVE |
| C1 | Mining bootstrap + 16 real passes inside region `identity=4` | road forms inside a live region | PASS |
| C2 | 96 s recovery observation after C1 | `dirt_path` 37→37, never reduced | PASS |
| PF1 | Idle `utdserver perf` baseline | 12.25 ms mean, p99 71.1 ms | PASS |
| PF2 | Loaded perf during/after gameplay | 20 TPS, loaded p90 51.2 ms | PASS (caveat) |
| PS1 | Full server save/stop/restart | geometry identical, region/exposure persisted | PASS |
| RG1 | Server + client log review | no UTD runtime exceptions | PASS |
| R3, R4, R6, R7, E6 | curved, branch, terrain/protection, abandonment, fire/hunting/etc. | not executed in this campaign | NOT RUN |

---

## D. Road findings

### D.1 Baseline

`10_ROAD/R2_baseline.json` (pristine z=-320 corridor, 145 measured x columns, strip 9 rows wide):

- road columns: **0/145**; `dirt_path` = 0, `coarse_dirt` = 0
- surface census over the site box: stone 326,408; dirt 51,983; grass 19,062; gravel 6,218; water 163
- terrain: all 145 columns are natural soil (no water/stone/gravel in the strip); surface y 54–73

### D.2 Formation curve (real Baritone walking)

Checkpoints measured from disk immediately after the named pass. Values use the 9-row strip (`z=-324…-316`).

| Pass | Road columns | Coverage | Mean width (where present) | Max width | Road block mix | New surface evidence |
|---|---|---|---|---|---|---|
| 1 | 0 | 0% | 0 | 0 | — | no visible wear (exposure attribution partially lost) |
| 2 | 0 | 0% | 0 | 0 | — | no visible wear |
| 4 | 0 | 0% | 0 | 0 | — | no visible wear |
| 8 | 0 | 0% | 0 | 0 | — | **60 `dirt` columns** (INITIAL_WEAR), spread over z −324…−317 |
| 12 | 38 | 26.2% | 1.737 | 4 | 66 `dirt_path` | first established trail surface |
| 17 | **69** | **47.6%** | **1.884** | **4** | **130 `dirt_path`** | mature-looking but still discontinuous |

Source: `10_ROAD/R2_summary.txt`; pass files `R2_pass01/02/04/08/12/17.json`.

Interpretation, grounded in the model thresholds (`NATURAL → INITIAL_WEAR 20 → ESTABLISHED_TRAIL 40 → ESTABLISHED_ROAD 72` with 4.0 hysteresis):

- Passes 5–8 crossed the first threshold: sparse exposed dirt appeared, exactly as the `INITIAL_WEAR` composition predicts. No `dirt_path` is expected at this stage.
- Passes 9–12 crossed the trail threshold after the effective wear caught up: `dirt_path` appeared and 38 columns were covered.
- By pass 17 the corridor had crossed the established-road threshold in many cells (130 `dirt_path` columns), but only 47.6% of the x-range is covered: the road is a **network of patches and runs**, not a continuous lane. This matches the specification's organic intent rather than a cosmetic straight road.

### D.3 Geometry and irregularity

From `analyze_road.py` on `R2_pass17.json`:

- measured columns: 145; covered 69 (47.6%)
- width histogram: width 0 → 76 columns, 1 → 28, 2 → 25, 3 → 12, 4 → 4
- mean width where present 1.884; SD 0.893; 71 width changes along 145 columns
- centre-line SD in z: **1.735** blocks (route intended z=-320)
- 20 contiguous road runs; 20 gaps; longest gap 17 columns; every road column is `dirt_path` (0 `coarse_dirt`)

The width and centre jitter are the expected consequence of real pathfinding around terrain plus the 4×4 cell smoothing; the result is visibly organic. Screenshots: `road_before_R2_*`, `road_after_R2_*`, `R2_pass12`, `R2_pass17`.

### D.4 Exposure attribution

`chunkinfo` at checkpoint 17 (cumulative traversal exposure, both rows):

```
-15,-20 97.7   -14,-20 217.4  -13,-20 213.8  -12,-20 214.9  -11,-20 131.6
-10,-20 153.7  -9,-20 164.6   -8,-20 105.1   -7,-20 150.8   -6,-20 106.6
cz=-21 row mostly 0–118 (the route straddles the cz=-20/-21 boundary)
```

Exposure far exceeds the reported `traversalThreshold=31.0` in every walked chunk, consistent with the observed surface. The split across `cz=-20/-21` comes from the route sitting on/near the chunk boundary (`z=-319.5` is chunk −20, while the start teleport at `z=-320.5` is chunk −21); 4×4 cell wear is unaffected, but per-chunk aggregates are split.

### D.5 Instrumentation caveat (road)

`utdserver chunkinfo` reports `road=` values of only ~1e-5…2.5e-4 even when the saved surface contains 130 `dirt_path` columns. That field does not expose the per-cell road stage/effective wear used by `RoadWearModel`, so surface evidence was taken from saved blocks. This is a **missing readout**, not evidence that wear was absent.

### D.6 What this does and does not prove

Proven: natural walking alone creates a progressive, irregular road with the predicted stage sequence; the surface is durable enough to survive a restart.

Not proven: curved-route fidelity (R3), branch splitting (R4), formation on hostile terrain / protection of player-placed blocks (R6), and long-horizon abandonment decay (R7).

---

## E. Ecology findings

### E.1 Pristine baseline

`20_ECOLOGY/E1_baseline.txt`: `/utdserver regions` = `total=0`; all sampled chunks exposure 0.000, `regionIdentity=none`; forest/jungle site at chunk `(-18,-11)`.

### E.2 Forestry alone does not bootstrap a region

`logs/E2b_oak_ledger.json` (+ `ECOLOGY_SUMMARY.txt`):

- duration 245.7 s; 190 oak logs mined (inventory count 24→214)
- 192 `LOG_BREAK` traces across 13 chunks (`20_ECOLOGY/E3_felling_distribution.txt`)
- `regions before = total=0`, `regions after = total=0` (checked every ~20 s during the run)
- peak local tension from `[TENSION_TRACE]` in that window: **0.00863**, below the 0.02 formation threshold

This is the cleanest negative result of the campaign: a realistic forestry session in a live world does not create a region, because each log break deposits a small impulse that decays before the next refresh.

### E.3 Mining bootstraps the first region

`logs/E4a_stone_ledger.json`, `20_ECOLOGY/ECOLOGY_SUMMARY.txt`:

| t (s) | region chunks | maturity | blocks mined (history) |
|---|---|---|---|
| 20 | 2 | 0.0017 | 16 |
| 43 | 3 | 0.0090 | 51 |
| 61 | 5 | 0.0170 | 78 |
| 83 | 5 | 0.0296 | 114 |
| 101 | 5 | 0.0403 | 142 |
| 124 | 6 | 0.0555 | 175 |
| 141 | 6 | 0.0658 | 201 |
| end | 6 | 0.0768 | 224 |

`[FIELD]` confirmed `Regions=1`, `LargestRegion=6`, `AverageRegionMaturity=0.0761`, `GlobalT=0.0002→0.0075`. Peak local tension 0.208.

### E.4 Forestry inside an existing region

`logs/E2c_forestry_in_region_ledger.json`:

- start: region `identity=1`, 5 chunks, maturity 0.0978, `mined=224`, `trees=0`
- after 157.6 s: `trees=2`, `mined=259`, `maturity=0.1029` (later decayed to 0.1010)
- 118 logs were mined in total, but Baritone dispersed west to x≈−376; only 2 tree cuts landed in region chunks. The remaining log breaks (128 traces across 10 chunks, mostly `(-23,-10/-11)`) were outside the region and therefore not added to its history.

This exposes the **bootstrapping gap** in `RegionEcologyManager`: history is recorded only for chunks that already belong to a region, so the first disturbance in an unclaimed chunk is invisible. It also shows that `#mine oak_log` is not a precise sampling tool — it seeks nearest logs and can leave the region.

### E.5 Return / recovery observation

`20_ECOLOGY/E5_after_return.txt` (~40 min after E2c, after the player had been away):

- chunk `(-18,-11)`: `exposure=56.394`, `eligible=true`, `regionIdentity=none`
- `/utdserver regions` showed no region at this site (local tension had decayed below 0.02 while chunks were unloaded)
- census vs pre-E2c: oak logs −18, oak leaves −151 (the felling itself), grass +1; no new coarse/dirt/path transitions

No ground recovery could be demonstrated because the region was not active. This is consistent with the code path that only refreshes regions for loaded chunks (`RegionManager.refresh` filters on `world.isChunkLoaded`), and it is reported as INCONCLUSIVE rather than a failure.

### E.6 Instrumentation gaps (ecology)

- `[TENSION_TRACE]` hardcodes `category=MINING` for all block breaks; there is **no `FORESTRY` category**, so log cutting cannot be separated from mining by category alone (detail strings/actions still distinguish log breaks).
- No command exposes per-chunk local tension, effective succession stage, or selected `EcologyPolicy`. `/utdserver regions` shows region state/maturity/history but not the local ladder.
- The `trees=` counter reflects only in-region tree cuts, which is correct behaviour but easy to misread as "forestry did nothing".
- Region identity/history is persisted, but region membership is recomputed from loaded chunks; regions can appear to "disappear" when the player walks away.

---

## F. Combined-system findings

### F.1 Walking can create a transient region by itself

During R2, at 15:40:14 (`server_console_session1.log`), `/utdserver regions` reported:

```
[UTD-REGION] ephemeralId=1 identity=2 ... chunks=2 age=416 maturity=0.0418
state=DORMANT trees=0 mined=0 fires=0 structures=0 animals=0 crops=0 stress=0
```

This region was created by dense road walking near chunks that had just recorded exposure, not by mining or forestry. Later in the same run `total=0`: it dissolved when those chunks unloaded. So movement is a **third, weaker region source** — real, but transient compared with sustained mining.

### F.2 C1 — road built inside a sustained region

Setup: real `#mine stone` at the exposed outcrop near `(-150, 40, -342)` (chunk `(-10,-22)`) for 80 s, then a 30 s relax, then 16 real Baritone passes on the flat grass line `x=-154`, `z=-350…-339` in the same chunk.

- region `identity=4`: 9 chunks, maturity 0.0395, `mined=161` immediately after mining
- at every road checkpoint the region was alive: 4 chunks at pass 4, maturity 0.0544 → 0.0612 at pass 16; 3 chunks during recovery, maturity 0.0634 → 0.0647
- 16 passes averaged 3.9 s each (61.9 s total walking)
- ground census in `(-168,-352)-(136,-320)` (box includes the tail of the R2 road at z=-320, hence the 18–22 baseline `dirt_path`):

| sample | dirt_path | coarse_dirt | dirt | grass |
|---|---|---|---|---|
| before mining | 18 | 0 | 0 | 989 |
| after mining | 20 | 0 | 0 | 984 |
| line start | 22 | 0 | 0 | 983 |
| pass 4 | 22 | 0 | 0 | 984 |
| pass 8 | 22 | 0 | 0 | 975 |
| pass 12 | 32 | 0 | 0 | 964 |
| pass 16 | 32 | 0 | 0 | 964 |
| recovery +30 s | 37 | 0 | 0 | 956 |
| recovery +63 s | 37 | 0 | 0 | 957 |
| recovery +96 s | 37 | 0 | 0 | 958 |

Interpretation: a real road surface formed inside a region whose ecology was active (maturity rising through the run). The line only appears at pass 12, which is the same threshold behaviour seen on the long corridor; that is a feature of wear accumulation, not of the region.

### F.3 C2 — recovery does not erase `dirt_path`

`dirt_path` **never decreased** (32 → 37, stable at 37 for the full 96 s window), while grass declined 964 → 958. This matches the ownership contract in `TerrainMutationSafety`: `DIRT_PATH` classifies as `ROAD_SURFACE`, is excluded from `isNaturalSoil`, `findSurfacePos` returns null for a road column, and `restoreGroundToGrass` re-reads the block and refuses to convert road surface.

**Limitation:** `coarse_dirt` was never observed in this corridor (130/130 columns at pass 17 were `dirt_path`; C1 likewise 0 coarse). Therefore the predicted interaction "recovery reclaims coarse-dirt margins but keeps the path" was **not exercised** by this run. It remains a design inference from the code, not a gameplay observation.

### F.4 What "same region" means here

R2's own road corridor region (`identity=2`) was too short-lived to overlap the ecology recovery window; that is why the combined test was deliberately rebuilt as C1 with mining-sustained `identity=4`. The C1 result is the stronger evidence: the road and the ecology history counter were simultaneously present in one region for the whole test.

---

## G. Performance and persistence

### G.1 Performance

All figures from `/utdserver perf`. The server target is 20 TPS.

| Window | ticks | mean ms | median ms | p90 | p95 | p99 | max | overrun>50 ms | warning>100 ms |
|---|---|---|---|---|---|---|---|---|---|
| PF1 idle, pre-gameplay (2493 s) | 49,869 | 12.25 | 10.92 | 15.95 | 21.88 | 71.07 | 1062.3 | 837 (1.68%) | 245 (0.49%) |
| PF2 loaded, clean 59.1 s walking run | 1,181 | 21.93 | 11.17 | 51.25 | 66.60 | 121.58 | 267.3 | 129 (10.92%) | 19 (1.61%) |
| PF2 loaded, mid-R2 (204 s, includes startup/reconnect spikes) | 4,079 | 16.59 | 2.48 | 43.67 | 66.35 | 147.41 | 585.8 | 332 | 104 |

TPS remained 20.000 in every window. Loaded play widens the tail (p90 51 ms vs 16 ms idle) but the median stays near 11 ms. The clean window is short and includes chunk streaming, so the tail is reported as a **finding**, not a regression verdict. Resource-regen actuator means stayed in the tens of microseconds (`actuate` mean 67.5 µs, p99 182 µs, max 16.2 ms in the clean window).

### G.2 Persistence

`50_PERSISTENCE/PS1_SUMMARY.txt`:

- pre-restart: region `identity=4`, 2 chunks, maturity 0.0588, `mined=161`; road chunk `(-15,-20)` exposure 73.209; geometry 69/145, mean 0.897, max 4
- `save-all flush` → `/stop` → clean exit → identical JVM/args restart → `Done (15.281s)` and RCON up
- post-restart, no player online: region rehydrated as `identity=4`, 1 chunk, age 515, maturity 0.0541, `mined=161`; exposure 71.440; geometry identical (69/145, 0.897, 4)
- strip diff: **exactly one column changed** (`grass_block → dirt`); every `dirt_path` column identical; `level.dat` and region/data hashes changed as expected from a normal save
- live reconnect: exposure 67.385, region still present; screenshot `road_after_restart_mid.png`

Region membership dropped 2→1 chunk and maturity decayed slightly; both are consistent with loaded-chunk-only refresh and normal decay. The road itself is persistent.

---

## H. Failures, incidents and limitations

### H.1 Operational incidents (not candidate defects)

1. **Client OOM-kill #1** at ~15:40:21 (mid pass 3). Host had ~1.3 GB available for a 2.4 GB-heap client. Recovered by freeing memory and relaunching. No crash report/hs_err was produced (SIGKILL).
2. **Launcher main-class bug** on first relaunch: `build_client_cmd.py` used `net.minecraft.client.main.Main` from the recorded command line instead of Fabric's `KnotClient`; the client joined with **no mods** and `#goto` was sent as plain chat. Fixed and verified (58 mods, Baritone 1.10.7); the bad session is preserved in `logs/`.
3. **Player death**: survival was enabled at y=120 after an aerial screenshot; fall damage killed the player and `keepInventory=false` lost the starting axe. Tools were re-granted for the remaining mining test. No world rollback.
4. **Runner bug**: `waypoints()` double-negated the step on westbound passes, aborting R2 after pass 1. Fixed; R2 resumed with `--pass-offset`.
5. **Client log path drift**: a relaunch with a different CWD wrote `logs/latest.log` elsewhere, so command echo verification failed even though Baritone was working. `mcctl.py` now picks the newest candidate log.
6. **Client OOM-kill #2** at 16:03:55, after the aerial screenshots. Relaunched with render distance 4 / fast graphics / `-Xmx1800m`; all subsequent evidence (C1, recovery, restart, reconnect) was collected on that stable configuration.

### H.2 Evidence limitations

- **First R2 pass is not valid formation evidence.** Client chunk-generation stalls made server-side position jumps exceed the 4-block discontinuity rule, so most movement ticks were discarded. After the corridor was warm, passes 2–17 recorded normally (verified by 54 traces over 15 blocks in a control walk and by 8–23 exposure per chunk per pass).
- **No per-cell wear/stage readout.** Surface composition is taken from saved blocks; `chunkinfo road=` is not the road stage.
- **No ecology policy/stage readout.** Region state (`DORMANT`), maturity and history are visible; the selected `EcologyPolicy` and local succession stage are not.
- **No FORESTRY trace category** (hardcoded `MINING` for block breaks).
- **`coarse_dirt` absent** in both road tests, so only the `dirt_path` protection half of C2 was exercised.
- **Recovery window is short** (96 s) and one biome/seed; results should not be extrapolated to long-horizon succession.
- **Region transience** means a single snapshot of `regions` can under-report ecology activity; conclusions rely on multiple checkpoints and on `IDENTITY`/history continuity.
- **Client-driven timing**: pass durations (43–51 s) reflect real pathfinding and terrain, not a fixed script; reproducibility is behavioural, not tick-exact.

### H.3 Not run

| Area | Why |
|---|---|
| R3 curved route | time budget after OOM recovery; straight-corridor formation was the priority |
| R4 branches | requires a second sustained traffic line; not attempted |
| R6 water/stone crossing, player-block protection | corridor deliberately pristine natural soil; no hostile segment walked |
| R7 long abandonment/decay | would need hours of real time; only restart-time decay observed |
| E6 fire/hunting/construction/farming | no defensible live source mapping was exercised; would require separate instrumented scenarios |
| Multiplayer, other biomes/seeds, difficulty scaling | out of scope for this campaign |

---

## I. Acceptance matrix

| # | Criterion | Verdict | Basis |
|---|---|---|---|
| 1 | Candidate is the frozen build; one loadable `utdmod` | **PASS** | hash pre/post; `00_PREFLIGHT/` |
| 2 | Baritone drives real movement/mining | **PASS** | ledgers + client chat echo + screenshots |
| 3 | Pristine baseline has no regions/road | **PASS** | `baseline_regions.txt`, `R2_baseline.json` |
| 4 | Walking alone forms an organic road | **PASS** | 0 → 69/145, 130 `dirt_path` |
| 5 | Road is irregular/patchy, not a clean stripe | **PASS** | width hist, 20 runs/gaps, centre SD 1.74 |
| 6 | Road stage progression is staged (dirt → path) | **PASS** | pass 8 dirt, pass 12/17 path |
| 7 | Curved route geometry | **NOT RUN** | §H.3 |
| 8 | Branch formation | **NOT RUN** | §H.3 |
| 9 | Terrain safety / protection of non-soil blocks | **INCONCLUSIVE** | no hostile segment walked |
| 10 | Abandonment decay | **INCONCLUSIVE** | no multi-hour window |
| 11 | Forestry alone does not form a region | **PASS** | T max 0.0086 < 0.02; total=0 |
| 12 | Mining bootstraps a region | **PASS** | 224 stone → 6 chunks, maturity 0.0768 |
| 13 | In-region forestry updates history | **PASS** | trees 0→2, mined 224→259 |
| 14 | Felling has a measurable spatial distribution | **PASS** | 192 traces / 13 chunks |
| 15 | Recovery after cessation is observable | **INCONCLUSIVE** | region inactive on return |
| 16 | Fire/hunting/construction/farming responses | **NOT RUN** | §H.3 |
| 17 | Road traffic and ecology coexist in one region | **PASS** | `identity=4` live through 16 passes |
| 18 | Ecology recovery does not erase `dirt_path` | **PASS** | 37→37 over 96 s |
| 19 | Coarse-dirt margin reclamation | **NOT EXERCISED** | no coarse emitted |
| 20 | Performance under loaded gameplay | **PASS (caveat)** | 20 TPS; p90 51 ms, short window |
| 21 | Save/restart persistence | **PASS** | identical geometry; rehydrated region/exposure |
| 22 | No UTD runtime exceptions/contract violations | **PASS** | 520k server lines, 2 benign startup lines |
| 23 | Instrumentation sufficiency for audit | **FAIL (gap)** | no per-cell stage, no ecology policy, no FORESTRY category |

---

## J. Remaining work

1. **R3/R4** — curved and branching routes with the same real-walking method; verify that geometry follows the walked path rather than cell grid artefacts.
2. **R6** — walk a corridor through water/shallow ravine and past player-placed blocks; verify `canWearAsRoad` and `isNaturalSoil` protection in live gameplay (not just code).
3. **R7** — long abandonment with the region kept loaded (or with a re-entry protocol) to measure durable-wear and exposure half-lives in practice.
4. **C2 completion** — find or construct a corridor where `ESTABLISHED_ROAD` emits the 35% `coarse_dirt` fraction, then verify recovery converts margins to grass while leaving `dirt_path`.
5. **E6** — fire, hunting, construction, farming scenarios with real sources; the bridge already has channels but no exercised gameplay mapping.
6. **Instrumentation** — expose per-cell road stage/effective wear, per-chunk local tension and selected ecology policy (read-only commands); add a `FORESTRY` trace category or a structured action field.
7. **Ecology bootstrapping** — decide whether first disturbance in an unclaimed chunk should be buffered, so forestry-heavy play can eventually form a region without mining. Current behaviour is documented, not judged.
8. **Multiplayer validation** — concurrent players and region ownership/attribution.

---

## K. Evidence inventory

Root: `validation/UTD_140_LIVE_BARITONE_20261117/` (93 files, ~36 MB at report time).

```
00_PREFLIGHT/
  jar_hashes.txt  environment.txt  server_properties.txt  server_mods.txt
  client_mods.txt  world_seed.txt  gamerules.txt  baseline_regions.txt
  baseline_perf.txt  baseline_chunkinfo_route.txt  player_state.txt
  players.txt  biome_here.txt  world_time.txt
10_ROAD/
  R2_baseline.json  R1_baseline.json  R1_single_pass01.json  PILOT_z352_baseline.json
  R2_pass01.json R2_pass02.json R2_pass04.json R2_pass08.json R2_pass12.json R2_pass17.json
  R2_summary.txt
20_ECOLOGY/
  E1_baseline.txt  E2c_before_region.json  E5_after_return.json/.txt
  E3_felling_distribution.txt  ECOLOGY_SUMMARY.txt
30_COMBINED/
  C1_mine00/01.json  C1_pass00/04/08/12/16.json
  C1_recovery_030/063/096.json  C1_C2_SUMMARY.txt
40_PERFORMANCE/
  PF1_idle.txt  PF2_loaded_midrun.txt  PF2_loaded_after_R2.txt
  PF2_loaded_clean.txt  PF2_loaded_final.txt  PERFORMANCE_SUMMARY.txt
50_PERSISTENCE/
  PS1_pre_restart.txt  PS1_post_restart.txt  PS1_live_after_restart.txt
  PS1_road_before.json  PS1_road_after.json  PS1_pre_sha256_*.txt  PS1_post_sha256.txt
  PS1_SUMMARY.txt
60_REGRESSION/
  RG1_log_review.txt  client_log_oom_1603.log  client_log_before_restart_1540.log
logs/
  R2_ledger.json  C1_ledger.json  E2b_oak_ledger.json  E2c_forestry_in_region_ledger.json
  E4a_stone_ledger.json  R1_single_ledger.json
  R2_stdout_part1.log  R2_stdout_part2.log  C1_stdout.log  E2c_stdout.log  E4a_stdout.log
  server_console_session1.log (520,282 lines)  server_console_session2.log
  R2_client_crash_1540.log
screenshots/ (30)
  road_before_aerial_*  road_before_R2_*  road_after_R2_*  road_after_restart_mid
  R1_single_pass01  R2_pass01/02/04/08/12/17  test_baritone_help
  ecology_before_ground  ecology_after_return
  C1_mine00/01  C1_pass00/04/08/12/16  C1_recovery_030/063/096
tools/
  anvil.py measure.py analyze_road.py run_route.py eco_run.py c1_run.py
  mcctl.py rcon.py preflight.py build_client_cmd.py
EXPERIMENT_LEDGER.md
LIVE_GAMEPLAY_ACCEPTANCE_REPORT.md
```

**Hash:** `/tmp/opencode/utd140/server/mods/utdmod-1.4.0-road-ecology.jar` = `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e` (2,651,192 bytes), also recorded in `00_PREFLIGHT/jar_hashes.txt` and unchanged at report time.

**What was actually accomplished (plain summary):** a real player walked and mined in a live world under Baritone; a pristine corridor was turned into a patchy, 1–4-block-wide dirt-path road over 17 passes; forestry-only play was shown insufficient to form an ecology region while mining formed one and grew it to six chunks; forestry inside that region was counted; movement itself was observed forming a short-lived region; a second road was built inside a mining-sustained region and its `dirt_path` survived a 96-second recovery window; the world was restarted and the road, exposure and region history came back intact; and the whole run left per-experiment logs, JSON measurements, 30 screenshots and a full ledger behind.
