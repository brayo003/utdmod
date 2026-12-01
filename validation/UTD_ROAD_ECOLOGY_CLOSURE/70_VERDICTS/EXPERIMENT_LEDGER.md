# Experiment ledger

All gameplay ran on the isolated dedicated server `/tmp/opencode/utd_closure/server`
(seed `utdclosure20261117`, actual seed `1265230654`) with a real Fabric client + Baritone.
Control gamerules: `doDaylightCycle=false`, `doWeatherCycle=false`, `doMobSpawning=false`,
`randomTickSpeed=0`, `doFireTick=false`, `keepInventory=true`, `difficulty=peaceful`, time 4000,
clear weather. Player staged at the true ground surface (`tools/stage.py`); no high-Y spawn.

| # | Label | Tool | Purpose | Output | Outcome |
|---|---|---|---|---|---|
| 1 | preflight | `preflight.py` | registration, seed, gamerules, idle perf | `00_PREFLIGHT/` | registered=true, 20 TPS idle |
| 2 | R0 | `run_road.py` | pilot route, 2 passes | `logs/R0_pilot_ledger.json` | timing/driver validated |
| 3 | E1 | `run_ecology.py` | ecology activation, forestry + mining | `logs/E1_ledger.json`, `20_ECOLOGY/` | region formed; 1529 blocks applied |
| 4 | R1 | `run_road2.py` | 20 road passes, 2 extra lanes | `logs/R1_road_ledger.json`, `10_ROAD/R1_analysis.json` | trail stages, 15 worn cells |
| 5 | R2 | `run_road2.py` | 12 further main-lane passes | `logs/R2_road_ledger.json`, `10_ROAD/R2_analysis.json` | road stages, lattice upgrades |
| 6 | E1b | `probe_stage.py` | live regional stage during mining | `logs/E1b_stage_probe.json` | Baritone could not path to stone; stage stayed HEALTHY; no transition captured |
| 7 | E1c | `probe_local_stage.py` | live local-unit stage | `logs/E1c_local_stage.json` | Baritone ack lost (stale log selection); no genuine mining; units FRACTURED |
| 8 | E1c2 | `probe_local_stage.py` | live local-unit stage during mining | `logs/E1c2_local_stage.json` | mined 128→140, trees 0→2, units FRACTURED throughout |
| 9 | D5-pre | save + NBT | persistence before stop | `logs/D5_pre_stop.json` | identity 1, age 312, maturity 0.03226 |
| 10 | D5-stop | `stop` | graceful shutdown | `logs/D5_post_stop.json` | identical persisted state, `live=1` |
| 11 | D5-restart | server restart | identity continuity, CREATED suppression | `logs/D5_post_restart_no_player.json` | 0 CREATED, identity/age/maturity preserved |
| 12 | D5-player | client rejoin | continuity with region loaded | `logs/D5_post_restart_with_player.json` | identity preserved, history continues |
| 13 | engineering | gradle | suite, contract, phase 3 | `logs/REFERENCE_CONTRACT_REFRESH.txt`, build reports | 896/896, 16/16, failures=0 |

## Operational incidents

Recorded in `raw/README_OPERATIONAL_INCIDENTS.md`:

* **INC-01** pass-4 operational stall in R1; pass 4 discarded from the interval statistics.
* **INC-02** `R1_road_final_world.json` overwritten by an aborted run; copy preserved as
  `raw/SUPERSEDED_R1_road_final_world_aborted_run.json`.
* **INC-03** concatenated ledger from a resumed run; analyzers select the **last** `final` entry.
* **INC-04** experimental server OOM-killed four times at 21:29; Firefox closed with user
  approval; heaps lowered to 900m (server) / 1024m (client).
* **INC-05** server and client both terminated abruptly at 22:03:11 (reason not recoverable;
  no JVM error in the log, no access to the kernel OOM log). Restarted; the crash restart
  doubled as a D5 persistence check.
* **INC-06** a probe teleported the player into spectator for staging; spectators fall through
  terrain, so the ground-level check failed. Fixed: stage in survival with resistance, and never
  use high-Y teleports.
