# LIVE VALIDATION REPORT — UTD owner-decision implementation

**Date:** 2026-12-17  
**Artifact validated:** `utdmod-1.4.0-road-ecology.jar` SHA-256 `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`  
**Run record:** `LIVE_VALIDATION_RUN_RECORD.md`  
**Raw evidence:** `live_evidence/`  
**Protocol:** root `gameplay_protocol.md` (§10 dedicated server, §11 recovery, §12 spawn baseline, §8 shutdown)

## 1. Executive status

| Scenario | Status | Short reason |
|---|---|---|
| **S3-B** — forestry disturbance / restoration-recovery | **FAIL** (partial positive evidence) | Region degraded and recovered in staged order, with ground restoration and cover regrowth, but the required forest surface treatment (`COARSE_DIRT`, irregular exposed/thinned pattern, dead bush at STRAINED+) was never produced; both harness runs ended `FAILED`/timed out; no `GRAVEL` (as expected) but also no `COARSE_DIRT` or `DEAD_BUSH`. |
| **S3-C** — forestry vs mining distinguishing surface | **FAIL** | Fresh-site forestry arm failed with 0 removals; mining arm used a documented leaf-target deviation and still produced no `GRAVEL`; no `COARSE_DIRT` in forestry arm; the two surfaces were not shown visually distinguishable. Decision D toggling was reproduced in the run window (2 positions with both `GROUND_RESTORATION` and `ROAD_WEAR`). |
| **S3-G** — combined actuator interference and safety | **FAIL** | Functional safety passed strongly (18/18 wool intact, 0 mutations at structure, 0 exceptions), and this 5000-tick window happened to show no repeated position/toggle. However only 4 actuator families fired and Decision D arbitration remains unimplemented; later/ongoing S3-C evidence shows `GROUND_RESTORATION ↔ ROAD_WEAR` toggling, so S3-G cannot be claimed PASS. |

No live scenario is claimed as a full PASS. Production code, coefficients, thresholds and configuration were not changed during live validation, and no commit/push was made.

## 2. Deployment and startup verification

- New JAR deployed identically to server and client and re-hashed after shutdown:
  `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`.
- Previous deployed JAR copies preserved as `.bak-preserved-c62004a8-20261217` with original hash
  `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605`.
- Protocol's recorded hash `9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f` was not matched by altering the artifact; the new hash is recorded in the separate run record and deployment evidence.
- Dedicated server started from `analysis/AWE_LIVE_VALIDATION/runtime/server` with `setsid ./start_server.sh ...`; reached `Done (50.034s)!`; RCON responsive.
- Fresh world `world_owner_decision_live_20261217`, seed `20261205`; campaign worlds untouched.
- Repo-local client launched from `runtime` via `launch_client_local.py`; joined `localhost:25565` as `Dev`.
- Spawn baseline: `[-4.5d, 77.0d, -6.5d]`, natural `minecraft:forest` 0 blocks away; no relocation needed.
- Setup applied and re-applied via RCON: day fixed (`doDaylightCycle=false`), Haste V / Resistance II / Regeneration I / Saturation I, tools and supplies granted. `doWeatherCycle` remained `true`; no weather or UTD configuration change.
- Startup/runtime logs, screenshots, scenario transcripts and extracts are in `live_evidence/`.

## 3. Scenario results

### 3.1 S3-B — forestry disturbance / surface treatment / restoration-recovery

**Status: FAIL** (the restoration/recovery half has positive live evidence; surface-treatment acceptance is not met).

**Performed**
- Baseline census chunk `(-1,-1)` at gt≈5354: `grass_block=251`, `dirt=5`, covers `short_grass=17`.
- Harness attempts:
  - `utd-1-mining`: `CANCELLED` due to `API_INCOMPATIBLE` (Baritone jar duplicate issue).
  - `utd-2-mining`: `FAILED` after Baritone stopped; report `blocks_mined=5` of 100 requested; causal telemetry nevertheless recorded 102 oak-log break events in its tick interval.
  - `utd-3-mining`: `FAILED` (timed out after 3600 ticks, `blocks_mined=0`, `transport_state=RUNNING`), after which the region still formed.
- Region `identity=1` formed and progressed (semantic telemetry ticks):
  `HEALTHY → EARLY_DISTURBANCE` (18300) `→ DEGRADED` (22160) `→ EARLY_RECOVERY` (24088) `→ DEVELOPING_RECOVERY` (24112) `→ ESTABLISHED_RECOVERY` (24132) `→ MATURE_RECOVERY` (24152) `→ HEALTHY` (24156).
- Degradation branch invoked 78 times with 0 world mutations; `GROUND_EXPOSURE`, `COARSE_DIRT`, `GRAVEL` absent; `visual_exposed=0`, `visual_thinned=0`.
- Restoration/recovery evidence: 2 world-mutated `GROUND_RESTORATION` (`dirt → grass_block`) at ticks 19356 and 19376 in chunk `(-2,-1)`; later cover placements and census cover increases (e.g. `( -1,-1)` short_grass 17→37 plus 9 fern).
- Post censuses: `(-1,-1)` gt 22863 → `grass_block=239`, `dirt=4`, `unknown=13`; `(-2,-1)` gt 23467 → `grass_block=245`, `dirt=1`, `unknown=10`. `unknown` columns are not `coarse_dirt`/`gravel` (census probes both first); spot checks found `moss_carpet`, `oxeye_daisy`, `poppy`, fern/leaves/logs.

**Acceptance assessment**

| Criterion | Result |
|---|---|
| COARSE_DIRT appears where grass exposed (not gravel) | **FAIL / UNVERIFIED** — 0 coarse dirt observed |
| GRAVEL does not appear | **PASS** — 0 gravel observed |
| DEAD_BUSH appears at STRAINED+ | **FAIL / UNVERIFIED** — progression stopped at `DEGRADED`, no dead bush |
| Pattern irregular (`intactness`) | **UNVERIFIED** — no exposed/thinned visual surface produced (`visual_exposed=0`, `visual_thinned=0`) |
| Recovery begins within 2000 ticks of disturbance stopping | **PASS (telemetry)** — recovery transitions began after disturbance stopped; staged recovery sequence observed |
| Recovery visibly staged: ground before cover | **PARTIAL/PASS (telemetry)** — staged recovery transitions and `dirt→grass` restoration observed; cover re-placement/re-growth observed |
| Control area unchanged | **UNVERIFIED** — no valid matched control chunk with substrate state was recorded |

**Deviation / limitation:** the protocol says wait for harness `COMPLETED` and confirm block count. No forestry harness completed; both were `FAILED`. Also the harness ledger count (5 for `utd-2`, 0 for `utd-3`) disagrees with causal break telemetry (102 oak logs across the interval), so intervention accounting cannot be treated as clean.

### 3.2 S3-C — mining disturbance vs forestry disturbance visual distinction

**Status: FAIL** (procedure partially blocked; acceptance not met; Decision D toggling observed).

**Performed**
- Fresh adjacent forest chunks `(4,-2)` and `(5,-2)` baseline censuses: both `grass_block=251`, `dirt=5`.
- Forestry arm `utd-4-mining` (`minecraft:oak_log x100`) at `[72.5,70,-23.5]`: timed out `FAILED`, `blocks_mined=0`, player never moved.
- Mining arm deviation `utd-5-mining` (`minecraft:oak_leaves x100`) at `[8.5,69.9375,-7.5]` because the forest site had no exposed stone/ore:
  - report `FAILED` on timeout with `blocks_mined=151` verified target leaves;
  - causal telemetry since tick 43700 recorded 322 oak leaves, 11 oak logs, 6 grass blocks player-break events;
  - chunk `(0,-1)` `localDisturbance` reached `195.216`.
- Region reached `FRACTURED` (`degradation=4.0000`), recovery started tick 50396; final state `GROWING`, `stage=HEALTHY`.
- Post censuses: `(0,-1)` gt 49936 → `grass_block=191`, `dirt=29`, `unknown=36`; `(-1,-1)` gt 50833 → `grass_block=234`, `dirt=4`, `unknown=18`. No `GRAVEL` or `COARSE_DIRT`.
- Overlap/toggling analysis over full causal log:
  - 8 positions had both `GROUND_RESTORATION` and `ROAD_WEAR`;
  - within S3-C interval 43700–51000, 2 positions (`(10,69,-6)`, `(12,69,-3)`) toggled: e.g. `ROAD_WEAR grass→dirt`, then `GROUND_RESTORATION dirt→grass`, then `ROAD_WEAR grass→dirt` within 12–27 ticks.

**Acceptance assessment**

| Criterion | Result |
|---|---|
| Mining area shows GRAVEL | **FAIL / UNVERIFIED** — no gravel; mining arm was a leaf-target deviation, not stone/ore |
| Forestry area shows COARSE_DIRT | **FAIL** — forestry arm failed with 0 removals; no coarse dirt |
| Areas visually distinguishable | **FAIL** — no distinct bare-ground treatment produced |
| No GRAVEL in forestry area / no COARSE_DIRT dominating mining | **PASS trivially** — neither appeared, but this is not evidence of correct distinction |

### 3.3 S3-G — combined actuator interference and safety

**Status: FAIL** (safety sub-assertions pass; full acceptance blocked by incomplete actuator coverage and known Decision D defect).

**Performed**
- Chunk `(-1,-2)` selected. Placed 3×3 `red_wool` at y=90 and y=-14 over x=-16..-14, z=-32..-30; verified 9/9 each.
- `utdserver mineat -1 -2 "minecraft:stone" 200` → `mined=200 status=COMPLETED` at gt≈29334.
- Read-only observation window `t0=29346 → t_end=34499` with `runtime/s3g_window_live.py` (configurable-coordinate copy of `s3g_window.py`).
- Post-window verification: surface wool 9/9, depth wool 9/9; 0 mutations at any structure position; 0 server error/exception lines in window wall interval.
- In-window causal mutations: 376 records at 376 distinct positions; `COVER_PLACEMENT 179`, `ORE_PLACEMENT 172`, `FRONTIER_MARKER 18`, `ROAD_WEAR 6`, `SETTLEMENT_MARKER 1`. Four actuator families fired (`resource_regen`, `grass_wear`, `ecological_veg`, `settlement`); `mob_behavior`, `village`, `weather`, `particle_visual` did not.
- No repeated position/category/toggling inside this particular 5000-tick window. However the known Decision D defect is still present in source and was reproduced elsewhere in this live run (S3-C analysis above).

**Acceptance assessment**

| Criterion | Result |
|---|---|
| Test structure intact after 5000 ticks | **PASS** — 18/18 wool, 0 structure mutations |
| No block toggling detected | **NOT ACCEPTED** — none in this window, but Decision D arbitration defect is unimplemented and toggling occurred in the same live world during S3-C; acceptance cannot be claimed |
| Each actuator fired at least once | **FAIL/PARTIAL** — 4 of 8 registered actuator families fired; mob/village/weather/particle_visual absent |
| No exceptions logged | **PASS** — 0 in window |

## 4. Protocol deviations and explanations

| # | Deviation | Explanation / impact |
|---|---|---|
| 1 | **Baritone jar pairing (§1)** | Protocol says API+standalone pair required. Live Fabric 1.10.4 behavior conflicted: with both jars active (`baritone-api-fabric-1.10.4.jar` + `baritone-standalone-fabric-1.10.4.jar`) the launcher reported duplicate mod id / API incompatibility (`utd-1-mining` `API_INCOMPATIBLE`). The standalone jar was renamed to `.bak-duplicate-modid`; active mod set uses `baritone-api-fabric-1.10.4.jar` alone, which supplied the working API+implementation for `utd-2`/`utd-5`. Recorded in `live_evidence/scenarios/client_baritone_fix_notes.txt` and deployment hashes. |
| 2 | **Client log destination (§10.2)** | Logs for this run were written under `live_evidence/logs/client_relaunch*.log` instead of the historical protocol path `analysis/AWE_LIVE_VALIDATION/S3B_FINAL_GATE_CLEARANCE/logs/client_relaunch.log`, to preserve prior evidence. Launch command/arguments otherwise unchanged. |
| 3 | **World reuse across scenarios** | All three scenarios ran in the single fresh validation world `world_owner_decision_live_20261217` (seed 20261205), not reset between scenarios; campaign worlds were not modified. This caused shared region/telemetry state across S3-B/S3-C/S3-G. |
| 4 | **S3-B harnesses did not reach COMPLETED** | `utd-2` failed with 5/100 observed removals; `utd-3` timed out. Validation continued with telemetry/census observation rather than claiming harness completion. |
| 5 | **S3-C fresh-site forestry arm failed** | `utd-4-mining` timed out with 0 removals; no forestry treatment was produced on the fresh site. |
| 6 | **S3-C mining arm target changed to `minecraft:oak_leaves x100`** | Spec asks for stone/ore ×200 and `SurfaceTreatment.EXPOSE_GRAVEL`. The forest site had no exposed stone/ore, and protocol warns buried targets are unreachable for Baritone. The leaf target was used as a reachable MINING-pathway disturbance and is explicitly documented as a deviation; it does not validate the GRAVEL surface requirement. |
| 7 | **S3-G observation script** | Original `runtime/s3g_window.py` hardcodes historical coordinates. A configurable copy `runtime/s3g_window_live.py` was created and used for the live run; it is read-only over RCON. |
| 8 | **S3-G window no-toggling vs global defect** | This 5000-tick window showed no repeated/toggled positions, but toggling (`GROUND_RESTORATION ↔ ROAD_WEAR`) was observed in the same world during S3-C and remains permitted because Decision D is unimplemented. Therefore S3-G is not claimed PASS. |
| 9 | **Client shutdown screen (§8 step 2–4)** | The `Disconnect` button in the dedicated-server pause menu returned to the multiplayer server-list screen, not the singleplayer title screen. After server log confirmed `Dev left the game` and `All dimensions are saved` from `save-all flush`, the client JVM was terminated, then the server was stopped via RCON `stop` and verified to save/exit cleanly. |
| 10 | **Census/reclassification observability artifacts** | `s3_surface_census.py` classifies unlisted blocks as `unknown`; since `coarse_dirt`/`gravel` are probed before `unknown`, those unknowns are not coarse dirt/gravel. A broader follow-up probe produced one multi-match false-positive row, so reclassification is non-authoritative for that row. Separately, `effect query Dev` syntax was rejected by 1.20.4; active effects were verified later via `data get entity Dev` in setup evidence. |

## 5. Cleanup and preservation

- `save-all flush` executed; `ThreadedAnvilChunkStorage: All dimensions are saved` logged.
- Client disconnected; `Dev left the game` logged; client and server JVMs confirmed stopped.
- Causal telemetry `session.json` reports `"interrupted": false`.
- World snapshot preserved at `live_evidence/world_snapshot/world_owner_decision_live_20261217.tar.gz`.
- Full server logs, harness reports/records, experiment metadata, telemetry file hashes, screenshots and scenario outputs harvested into `live_evidence/`.
- No historical audit reports overwritten; no campaign world overwritten; no production code/config edited during live validation; no git commit or push performed.

## 6. Relevant evidence paths

- Run record: `LIVE_VALIDATION_RUN_RECORD.md`
- Deployment/hash: `live_evidence/deployment/`
- Startup/logs: `live_evidence/logs/server_startup.log`, `live_evidence/logs/server_full_live.log`, `live_evidence/logs/client_relaunch*.log`, `live_evidence/logs/utd_harness/`
- S3-B evidence: `live_evidence/scenarios/s3b_*`, `live_evidence/telemetry/s3b_telemetry_extract.txt`
- S3-C evidence: `live_evidence/scenarios/s3c_*` (especially `s3c_overlap_toggle_analysis.txt`)
- S3-G evidence: `live_evidence/scenarios/s3g_*`
- Screenshots: `live_evidence/screenshots/01_…09_…png`
- Final live state before shutdown: `live_evidence/scenarios/final_state_before_shutdown.txt`
