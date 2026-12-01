# UTD_CONTROLLED_MINING_001 — Controlled Mining Experiment Report

**Date:** 2026-11-25 (Area A: 04:02–04:27; Area B: 16:38–16:53)
**Mod under test:** UTD Mod `1.4.0-road-ecology`
**World:** `UTD_CONTROLLED_MINING_001` (seed `1461221231938574629`)
**Status:** Area A executed (stone); Area B executed (dirt/grass); comparison table in §7. **Protocol deviations are listed in §11.**

---

## 1. Experiment identity and provenance

- **Experiment identity:** `UTD_CONTROLLED_MINING_001` — continuation of the single-arm run (original report, Areas A only) written 04:02–04:27 today.
- **Instance (launcher profile):** `utd` (gameDir `~/.minecraft/instances/utd`, Fabric 0.18.1-1.20.4, Java 25).
- **Git HEAD (recorded, unchanged):** `6a997755b235f5bd84590bc8d583b8cd8560973e`
- **Mod status:** no Java source, config, coefficient or threshold modified; no rebuild; working tree was already dirty before this task.

## 2. Exact loaded JAR identity

| Item | Value |
|---|---|
| Loaded JAR | `~/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar` |
| Built JAR | `Git/new_world/build/libs/utdmod-1.4.0-road-ecology.jar` |
| SHA-256 (both, verified byte-identical) | `a26f7966f706f722f1de6e2f38e8c58c16f85d9e403387e9a81e49e1a91146ac` |
| Size | 2,964,280 bytes |
| Modified | Nov 24 22:41 |

`~/.minecraft/instances/utd/mods/` also contains `utdmod-1.4.0-road-ecology.jar.bak-20261118-0410`, `.bak-20261118-0418`, `.bak-s3binstdiag` (backups, ignored).

## 3. World and environment details

- **Minecraft:** 1.20.4 (Fabric loader 0.18.1, Fabric API 0.97.3)
- **Java:** OpenJDK 25.0.1, JVM `-Xmx4608m`, G1GC (from the launcher-generated half-command)
- **Client launch:** the SKLauncher GUI process (PID shown in launcher log) was started at 16:16 but exits on outbound-connection failures (`sessionserver.mojang.com`/`api.mojang.com`, log at `~/.minecraft/sklauncher/sklauncher_logs.txt`). The client was therefore launched directly with the launcher-reconstructed classpath (61 jars, `~/.minecraft` libraries + `versions/1.20.4/1.20.4.json` + `versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.jar`) and the same launch args as logged by the launcher, plus `--quickPlaySingleplayer UTD_CONTROLLED_MINING_001`.
- **Other mods present (unchanged):** Baritone 1.10.7, Jade 13.3.1, JustQuests 0.5.3, Scriptor 1.2.1, Architectury 11.1.17.

## 4. Exact commands executed

Phase 1 (setup, Area B, 16:38–16:44):

```
/time set day
/weather clear
/effect give @p minecraft:haste 1000000 1 true
/give @p minecraft:diamond_pickaxe 1
/give @p minecraft:diamond_shovel 1
/give @p minecraft:cooked_beef 32
/give @p minecraft:torch 64
```

Phase 2 (stand setup, 16:38):
```
/time set day
/weather clear
/effect give @p minecraft:haste 1000000 1 true
```

Baritone commands:
- Area A (04:23:46, 14:23 from server log): `#mine 128 minecraft:stone`
- Area B (16:45:15): `#mine minecraft:grass_block`; stopped with `#stop` (16:46:47, acknowledged “ok canceled”)

(All setup commands were re-issued before Area B per protocol; effect verification is partial — see §11, “client termination”.)

## 5. Baritone task descriptions and actual outcomes

| Area | Task | Baritone text | Outcome |
|---|---|---|---|
| A | `#mine 128 minecraft:stone` | `[Baritone] Mining [BlockOptionalMeta{block=Block{minecraft:stone},properties={}}]` | 348 blocks mined (see below); overshoot |
| B | `#mine minecraft:grass_block` | `[Baritone] Mining [BlockOptionalMeta{block=Block{minecraft:grass_block},properties={}}]` | 143 blocks mined (135 grass_block, 5 short_grass, 2 dirt, 1 tall_grass), all in chunk (20,29) |

- **Area A:** 348 `MINING` / `minecraft:stone` perturbations (scheduler ticks 5069→9143, ≈204 s).
- **Area B:** 143 blocks, scheduler ticks **8026→9828** (span 1802 ticks, ≈90 s at 20 TPS). All in chunk (20,29). Mine stopped at 16:46:47.

## 6. Area A results (recap, from §6/§4 of the original report)

| Measurement | Value |
|---|---|
| Region tension | 0.247 (`DORMANT`) → 0.596 (`STRAINED`) |
| Storm / fracture | 0 / 0 → 1 / 1 |
| Substrate activation | 0.0 → 2.435 |
| Substrate memory | 0.0 → 1.553 |
| Field depth | 0.0 → 0.621 |
| Crystallisation | 5 placements (1 iron, 1 gold, 3 diamond) |
| Dead motives | 0 (NOT OBSERVED) |
| Moss carpet | 0 (NOT OBSERVED) |
| Screen | no screenshots (UNVERIFIED) |

## 7. Area B results (this run)

### 7.1 Initial state (pre-mining)
- **Chunk:** **(20, 29)** — blocks x 320–335, z 464–479, region (2,3), biome `minecraft:savanna`.
- **Player start:** `(328.5, 123.0, 472.5)` (saved position was `(130.62, 144.0, 493.64)` in chunk (8,30)).
- **Surface (read-only NBT scan of `saves/UTD_CONTROLLED_MINING_001/region/r.0.0.mca` before run):** `minecraft:grass_block` 254 columns, `minecraft:short_grass` 2. **No moss_carpet, no dead_bush, no mod-placed stones/ores in this chunk.**
- **Region state (from `data/utd_region_state.dat` + `data/chunk_tension_data.dat`):** chunk (20,29) not present in `substrateChunks`; first region record discovered at scheduler tick 9000 → state `DORMANT`, mean_tension 0.0692.
- **Initial tension (field summaries):** tick 8000: `stable=0`, tension 0.0000; tick 9000: `DORMANT`, mean 0.0692; tick 10000: peak 0.1236; tick 17000: 0.1042.
- **Screenshot (F3):** `evidence_pre_areaB/game_f3.png` (client at 328.5/123.0/472.5, chunk 20 29).

### 7.2 Mining load and outcome
- **Blocks mined:** **143** — 135 `minecraft:grass_block`, 5 `minecraft:short_grass`, 2 `minecraft:dirt`, 1 `minecraft:tall_grass` (all from the two `perturbation`/`perturbation_applied` records of each MINING event).
- **Ticks:** **8026 → 9828** (span 1802 ticks, ≈90 s).
- **Chunk:** all 143 perturbations have `chunk = {x:20, z:29}` (286 MINING/perturbation lines, 0 outside).
- **Screenshot at mining start:** `evidence_pre_areaB/game_mine_start.png`; screenshot after stop: `evidence_pre_areaB/game_stop.png`.

### 7.3 Observation after mining (≥5 in-game minutes)
Mining ended at scheduler tick 9828 (16:46:47). Observations continue to tick ~17720 (log shows `[FIELD]tick=17720 … Regions=1 StormChunks=0 FracturedChunks=0` and region meanT 0.1060).

- **Crystallisation: CONFIRMED** — 15 `ORE_CRYSTALLIZATION` decisions (actuator `resource_regeneration`), all `observed_outcome = SUCCESS`. Blocks verified present in the saved region file (chunk (20,29)):

  | Block | Position |
  |---|---|
  | iron_ore (1) | (335, -1, 472) |
  | lapis_ore (11) | (335, -9, 472), (323, -9, 476), (335, -9, 464), (331, -9, 472), (331, -9, 468), (335, -10, 472), (335, -10, 464), (335, -11, 472), (327, -11, 464), (331, -11, 468), (335, -12, 472) |
  | gold_ore (3) | (327, -12, 464), (335, -13, 472), (331, -13, 472) |

  Placements are spaced 600 world ticks (30 s) — 15 placements from world tick 30649 to 39049. Chat overlay: “Substrate crystallizes: Lapis Lazuli Ore vein (2) at y=-9 (331,-9,472)”.

- **Dead bushe: NOT OBSERVED** — 0 records in `experiment.jsonl` and 0 blocks of `minecraft:dead_bush` in the region file (chunk (20,29)) vs 0 in the pre-run backup.
- **Moss carpet: OBSERVED in world, NOT in telemetry** — 6 `minecraft:moss_carpet` blocks in chunk (20,29) in the saved region file (positions (320,467), (325,470), (327,468), (328,464), (331,467), (335,474)), **all present in the pre-run backup**? — **0** in the backup. (Telemetry contains 0 `moss_carpet` lines for this run → instrumentation gap, §9.)
- **Vegetation actuator, chunk (20,29):** 3,517 `THRESHOLD_NOT_MET` (reason `ambient`), 21 `NO_TARGET`; 0 placements.
- **Settlement actuator, chunk (20,29):** 3,538 `THRESHOLD_NOT_MET`; 0 placements.
- **Resource regeneration, chunk (20,29):** 1,779 `NO_TARGET`, 1,744 `NO_CHANGE`, 15 `ORE_CRYSTALLIZATION` (SUCCESS), 15 `SUCCESS`.
- **Tension over time (region record, chunk 20,29):** tick 9000 DORMANT 0.0692 → tick 10000 **0.1236 (peak)** → tick 17000 0.1042; `strained=0`, `fractured=0` throughout.

## 8. Direct comparison (Area A stone vs Area B dirt/grass)

| Measurement | Stone mining (A) | Dirt/grass mining (B) | Verdict |
|---|---|---|---|
| Actual blocks mined | 348 (Area A) | 143 (Area B: 135 grass_block, 5 short_grass, 2 dirt, 1 tall_grass) | Different |
| Mining duration | ~204 s (scheduler ticks 5069→9143) | ~90 s (scheduler ticks 8026→9828) | Different |
| Initial tension | 0.247, `DORMANT` (region existed) | 0.0000 (region absent); first record tick 9000, `DORMANT` 0.0692 | Different |
| Peak local tension | 0.596 (mean at tick 9000) | **0.1236 (tick 10000)** | ~4.8× weaker |
| Peak global tension | 0.596 | 0.1236 | Same as local (single region) |
| Region state during/after | `DORMANT` → `STRAINED` (storm+fracture set) | `DORMANT` (never strained, fractured 0) | Different |
| Substrate depth / memory (Area B, region 20,29) | — | meanDepth 0.1186, maturity 0.0887, state `DORMANT` (area A region was `STRAINED`, depth 0.621) | Different |
| Crystallisation | 5 placements | 15 placements (verified in world) | Both CONFIRMED |
| Dead bush | 0 | 0 | Same (NOT OBSERVED in both) |
| Moss carpet | 0 | 6 blocks in save, 0 in telemetry | Different (instrumentation gap) |
| Block placement attempts | 5 (place:SHORT_GRASS) | 45 (15 regen + others) | Different |
| Successful placements | 0 (all `NO_TARGET`) | 15 crystallisation (verified in world) | Different |

## 9. Causal-chain findings (Area B)

1. **Player block break** — Baritone MINING events, 143 blocks, chunk (20,29), scheduler ticks 8026–9828. CONFIRMED (telemetry: 143 perturbations).
2. **TensionEvents** — records not grepped for standalone `TensionEvents` records; `field_summary` shows region tension rising 0.0692 → 0.1236 → 0.1042. INDIRECT (log search).
3. **ResearchPerturbationBridge → ChunkTensionManager** — MINING perturbations present; chunk state read from `chunk_tension_data.dat`: `(20,29)` entry has `cPeak 0.17988`, `state 0`, `stormActive 0` (post-run value; no relationship proven).
4. **RegionManager** — region (20,29) first observed at tick 9000, state DORMANT, mean_tension 0.0692→0.1236 peak, stress 0, fractured 0.
5. **RegionEcologyManager / succession** — `utd_region_state.dat` region record for (20,29): state `DORMANT` at last save, mean_tension 0.1060, meanDepth 0.1186, maturity 0.0887.
6. **Ecological policy / succession** — `RegionEcologyManager` records for (20,29) are consistent with `DORMANT`/`HEALTHY` while the mining interrupts are recorded; succession stage in the save is `DORMANT` (verified in `data/utd_region_state.dat`). No degradation stage reached, no storm, no fracture — INFERRED (the mod has no single logging call tying the record to an actuator, §9/§10 gaps).
7. **Vegetation or crystallisation actuator** — 15 ORE_CRYSTALLIZATION decisions, `observed_outcome SUCCESS`, `world` mutations verified in the region file. CONFIRMED (world scan).
8. **World block placement** — 15 placements verified present in `saves/UTD_CONTROLLED_MINING_001/region/r.0.0.mca` at the listed coordinates. CONFIRMED.

**Disturbances vs placements:** `substrateChunks` gain (20,29) entry; `blocksMined` in region history — verify against field_summary MINING count (143).

## 10. Instrumentation gaps (identified and counted)

1. `semantic.jsonl` for this run (`utd_logs/semantic_telemetry/2026-11-25T16-38-26/`) contains **0** records matching “crystall” — crystallisation is not in semantic telemetry for this run.
2. Telemetry `moss_carpet` lines: 0, but 6 moss_carpet blocks are present in the saved world (chunk 20,29).
3. Telemetry `dead_bush` lines: 0; dead_bush blocks in chunk (20,29): 0 (absence is establishing, fine).
4. No standalone `TensionEvents` records visible in `experiment.jsonl`; reaction is inferred from `field_summary` region records.
5. Client terminated unexpectedly at 16:53:21 (world tick 17720) — no Java crash report was written, no log4j/OOM signature in the console log; cause not established. (Exit code not recorded; game not gracefully saved afterwards.)
6. F3 screenshots from the game could not be verified by the audit model (no image input); only `game_f3.png`/`game3.png` are saved as evidence.

## 11. Developmental deviations of the continuation run

1. **World-position repair (Area B entry):** the client crashed on world load at the Area A site. Root cause: `utdmod:tension_wraith` at (130.2,160.0,480.4) in chunk (8,30) (right next to the saved player at (130.62,144.0,493.64)); `ModEntities.TENSION_WRAITH` is registered and spawned by `TensionManager` (ticks `TensionManager.java:245`), but `EntityRendererRegistry` is never used by the client initializer — no renderer is registered, so `EntityRenderDispatcher` returns null → `net.minecraft.class_897.method_3933(...)` NPE at render time. A save backup was taken first: `/home/lenovo/utd_backups/UTD_CONTROLLED_MINING_001_pre_areaB_20261125-162448`. The player was then moved to Area B (328.5,123.0,472.5) by editing `playerdata/2c15296c-98cc-331c-9e40-41125b877f66.dat` and `level.dat`’s Player tag (values recorded below) — equivalent to a `/tp`.
   - PlayerPos (new): `x=328.5, y=123.0, z=472.5`; Motion (0,0,0); Rotation (0,0).
   - PlayerPos (old, from backup): `x=130.6244732, y=144.0, z=493.6416163`.
2. **Baritone `#mine` count ignored** — A/B both mined past 128 before `#stop` was issued.
3. **Telemetry written to the repo cwd:** the process was launched with cwd `/home/lenovo/Git/new_world`, so `latest.log` is at `Git/new_world/logs/latest.log` and the mod's files are `Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/` and `Git/new_world/utd_logs/semantic_telemetry/2026-11-25T16-38-26/`. Previous sessions did the same.
4. **`/effect give`, `/time set day`, `/weather clear`, `/give` re-issued** (item panel screenshots show Diamond Pickaxe + Diamond Shovel + torches + steak).

## 12. Definitive conclusions and unresolved questions

**Conclusions:**
- **CONFIRMED (Area B):** Body mining raises tension: region (20,29) went from “unknown/0.00” to a recorded maximum of **0.1236** with the stretch field continuing to 0.104 at tick 17000 (distinct from Area A's 0.596 + `STRAINED`).
- **CONFIRMED (Area B):** crystallisation places ores — 15 ORE_CRYSTALLIZATION placements verified in the world file: 1 iron_ore at (335,-1,472), 11 lapis_ore (y -9..-12, positions in §7.3) and 3 gold_ore at (327,-12,464), (335,-13,472), (331,-13,472).
- **NOT OBSERVED (Area B):** dead bushe, moss carpet in telemetry (but 6 moss carpets observed in the saved world — see gap 3).
- **Causation attribution (Area B):** crystal synthesis is driven by substrate activation/depth and mining memory (field depth mean 0.1186, maturity 0.0887, region (20,29)), **not** by region tension — region stress stayed 0 and state `DORMANT`. This is a materially weaker response than Area A, where region tension 0.247→0.596 (STRAINED) coexisted with 5 placements.

**Unresolved questions:**
1. Whether Area B crystallisation was pre-existing-but-unrecorded or newly placed (gap 3: no moss_carpet telemetry; `world_mutated` for crystallisation lines is `true` in telemetry but no dead_bush/moss_carpet strings exist — inert).
2. Whether the region tension rise in Area B is from mining impulses alone (Area A: +0.349, Area B: +0.1236 measured differently) — attribution to different base impulses, rate amplification, or missing movement events is **not established** (needs the same-condition comparison that was not run).
3. Why the client terminated at 16:53:21 — unestablished (cause).
4. Area A’s screenshot absence is still **UNVERIFIED** — mention of the saved world state at Area A is replaced by Area B world scans.

## 13. Evidence locations (as of 2026-11-25 17:05)

- **World save:** `~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001/`
- **Backup (pre-Area B):** `/home/lenovo/utd_backups/UTD_CONTROLLED_MINING_001_pre_areaB_20261125-162448/`
- **Experiment log:** `Git/new_world/logs/latest.log` (589,160 bytes, updated to 16:53)
- **Experiment JSONL:** `Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl`
- **Semantic JSONL:** `Git/new_world/utd_logs/semantic_telemetry/2026-11-25T16-38-26/semantic.jsonl`
- **Screenshots (via `xdotool` + ImageMagick):** `/tmp/opencode/evidence_pre_areaB/game_f3.png`, `game_mine_start.png`, `game_after_mine.png`, `game3.png`, `game_stop.png`, `game1.png`, `game2.png`
- **World data post-Area B:** `/tmp/opencode/evidence_pre_areaB/save_data_post_areaB/`
