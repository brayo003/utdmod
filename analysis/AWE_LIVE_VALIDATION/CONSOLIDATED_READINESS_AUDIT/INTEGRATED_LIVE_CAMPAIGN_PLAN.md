# INTEGRATED_LIVE_CAMPAIGN_PLAN.md
## UTD Consolidated Readiness Audit — Integrated Live Campaign Plan

**Audit date:** 2026-12-17  
**Target artifact:** RC JAR built from committed working tree (A+B+D1 set)  
**Pre-requisites:** NBX-1.1 committed, NBX-1.2 built, RC SHA-256 recorded  
**Authority:** `gameplay_protocol.md` governs server startup (§10), client launch (§1), spawn baseline (§12), and shutdown (§8). This plan adds scenario-specific steps only.

> **This document is a plan only. No live tests are launched by this document. No world is modified. No commit, push, or deployment occurs until owner approves.**

---

## 0. Pre-campaign checklist

Before launching any scenario:

- [ ] Working tree committed (NBX-1.1). `git log --oneline -1` shows the correction commit.
- [ ] RC JAR built (`./gradlew build`). 1,672 tests / 0 failures confirmed.
- [ ] RC SHA-256 recorded in `RC_JAR_SHA256.txt`.
- [ ] Server and client mod directories inspected; prior JARs saved as `.bak-<oldhash>-<date>`.
- [ ] RC JAR copied to both server and client mod directories.
- [ ] `sha256sum <server_mods>/utdmod-*.jar` matches RC hash.
- [ ] `sha256sum <client_mods>/utdmod-*.jar` matches RC hash.
- [ ] `server.properties` backed up as `.bak-rc-campaign-<date>`.
- [ ] `analysis/AWE_LIVE_VALIDATION/CONSOLIDATED_READINESS_AUDIT/live_evidence/` directory created; run record file opened.

---

## 1. Scenario ordering and rationale

The campaign runs three scenarios in order. Each uses a fresh world.

| Order | Scenario | Rationale |
|-------|----------|-----------|
| 1 | **S3-G** — actuator interference + no-toggling (5,000-tick) | Highest priority; directly validates D1. No disturbance protocol dependencies. Run first so a D1 failure is discovered before investing in S3-B/C work. |
| 2 | **S3-B** — forestry disturbance + surface treatment + restoration-recovery | Validates succession model and ecological actuator end-to-end. Run after S3-G is confirmed PASS or accepted to continue despite FAIL (requires owner judgment). |
| 3 | **S3-C** — forestry vs mining surface distinction | Requires two distinct arms (stone + forestry) and a confirmed S3-B surface treatment before comparing. Run last. |

---

## 2. Shared world requirements

For every scenario:

- **Biome:** `minecraft:forest` (natural, not flat-world superflat). Required for `isDecorativeCover()` / `isPlantableSoil()` logic to find realistic surfaces.
- **Region formation:** At least one UTD region must form in the target chunk before the scenario observation window opens. Confirm via `utdserver regioninfo` before measuring.
- **Clock:** `doDaylightCycle=false`, `doWeatherCycle=true` (do not suppress weather — UTD weather coupling must be observable if it fires).
- **Difficulty:** `easy` or `normal`. No `/kill` loops or mob farms that would skew disturbance telemetry.
- **Player buffs:** Haste V / Resistance II / Regeneration I / Saturation I per `gameplay_protocol.md §12`.
- **World name:** Unique per scenario, e.g. `world_rc_s3g_<date>`, `world_rc_s3b_<date>`, `world_rc_s3c_<date>`.

---

## 3. Scenario S3-G — Actuator Interference and No-Toggling

### 3.1 Purpose

Confirm that:
1. Ecological restoration and road-wear do not toggle the same column in the 5,000-tick window (Decision D1 live acceptance).
2. Functional safety: wool structure survives 5,000 ticks with ≥4 actuator families running.

### 3.2 Configuration

```properties
# server.properties additions for this run
doDaylightCycle=false
doWeatherCycle=true
# No UTD config changes; default mob_conditioning_enabled=false for this scenario
```

### 3.3 Required world setup

1. Find or create a `minecraft:forest` chunk `(cx, cz)` with natural grass and soil surface.
2. Build an 18-block wool structure (3×3×2) in an adjacent chunk that is in the same UTD region. Record each block position.
3. Establish durable road wear in the target chunk: perform repeated movement passes through a straight corridor until `utdserver chunkinfo cx cz` shows at least one cell with `durableWear > 0.0`. Record cell index and durableWear value.
4. Record baseline block census for the target chunk and control chunk.

### 3.4 Player actions (5,000-tick window)

1. Begin continuous movement through the established road-wear corridor (player walks back and forth). Keep this active throughout the window.
2. At tick `T + 500` from start: begin `utdserver mineat cx cz minecraft:oak_log 50` to establish ecological disturbance in the same region as the road-wear chunk.
3. Repeat `mineat` batches of 50 every 400 ticks until `degradationProgress ≥ 1.5` (confirmed via `chunkinfo`).
4. Stop mining at tick `T + 2000`. Allow natural recovery for the remaining 3,000 ticks while continuing movement.
5. At `T + 5000`: stop movement; run final census; extract telemetry.

### 3.5 Expected telemetry

| Signal | Expected value |
|--------|---------------|
| `ROAD_WEAR` mutation count | > 0 (road wear fires during movement) |
| `GROUND_RESTORATION` mutations at road-claimed cells | 0 (D1 guard prevents restoration while durableWear > 0) |
| Positions toggling (both ROAD_WEAR and GROUND_RESTORATION at same column) | 0 |
| `GROUND_RESTORATION` at unclaimed cells | > 0 (ecology fires normally in non-claimed cells) |
| Wool structure mutations | 0 |
| Server exceptions | 0 |
| Actuator families fired | ≥ 4 (road_wear, cover_placement, ground_restoration, ore_placement or settlement_marker expected) |

### 3.6 Acceptance thresholds

**PASS requires all of:**
1. Zero column positions with both a `ROAD_WEAR` and `GROUND_RESTORATION` mutation record in the 5,000-tick window.
2. Durable-wear cell shows `durableWear > 0.0` before and during the observation window (confirmed by `chunkinfo`).
3. At least one `GROUND_RESTORATION` mutation in an unclaimed cell (ecology is running, not globally suppressed).
4. Wool structure 18/18 blocks intact at tick 5,000.
5. Zero server exceptions.
6. Deployed JAR SHA-256 matches RC hash (re-verify after shutdown).

**FAIL conditions:**
- Any position appears in both `ROAD_WEAR` and `GROUND_RESTORATION` mutation records.
- Wool structure has fewer than 18 blocks.
- Server exception attributable to UTD code.
- JAR hash does not match.

### 3.7 Restart and persistence check (optional but recommended)

After the 5,000-tick window, while durable wear is still active:
1. `save-all flush` → wait for confirmation → stop server cleanly.
2. Restart same world with RC JAR.
3. Run `utdserver chunkinfo cx cz` immediately: confirm `durableWear > 0.0` survives reload.
4. Run 500 more ticks of movement; confirm no toggling.
5. Record final log.

---

## 4. Scenario S3-B — Forestry Disturbance, Surface Treatment, Restoration-Recovery

### 4.1 Purpose

Confirm that:
1. Sustained forestry disturbance produces `COARSE_DIRT` bare-ground exposure at SEVERELY_DEGRADED (severity=3).
2. Recovery produces staged `DIRT → GRASS_BLOCK` restoration followed by cover regrowth.
3. A matched control chunk shows no degradation (causality).

### 4.2 Configuration

No UTD config changes. `mob_conditioning_enabled=false`.

### 4.3 Required world setup

1. Identify two forest chunks at least 3 chunks apart: treatment chunk `(tx, tz)` and control chunk `(cx, cz)`.
2. Confirm both chunks are in separate UTD regions (or same region far from boundary): neither should influence the other. Record baseline censuses for both.
3. Confirm treatment chunk has `grass_block` surface with oak logs above. At least 20 oak logs accessible within range.
4. Wait for UTD region to form in treatment chunk before starting disturbance (observe via `utdserver regioninfo`).

### 4.4 Player actions

**Phase 1 — Disturbance (drive to SEVERELY_DEGRADED):**
1. Issue `utdserver mineat tx tz minecraft:oak_log 100` via RCON.
2. Monitor `localDisturbance` and `degradationProgress` via `utdserver chunkinfo tx tz` every 100 ticks.
3. If `degradationProgress < 2.5` after 100 blocks, issue another batch of 100.
4. Continue until `degradationProgress ≥ 3.0` (SEVERELY_DEGRADED confirmed).
5. Stop mining. Record tick, `degradationProgress`, `stage`, and `localDisturbance`.
6. Take census of treatment chunk immediately.

**Phase 2 — Observation (wait for surface treatment to appear):**
1. Wait 200 ticks while `stage = SEVERELY_DEGRADED`.
2. Run `utdserver chunkinfo` and census each 100 ticks. Watch for `visual_exposed > 0` and `COARSE_DIRT` entries in census.
3. If `visual_exposed = 0` after 200 ticks at SEVERELY_DEGRADED, record as anomaly (expected exposure ~40% per design).

**Phase 3 — Recovery:**
1. After `COARSE_DIRT` confirmed in census (or after 400 ticks minimum), stop all disturbance and allow natural recovery.
2. Monitor `stage` progression: GROWING → EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → MATURE_RECOVERY → HEALTHY.
3. After stage reaches MATURE_RECOVERY, take final census of treatment and control chunks.

### 4.5 Expected telemetry

| Signal | Expected value |
|--------|---------------|
| `degradationProgress` after phase 1 | ≥ 3.0 |
| `COARSE_DIRT` count in treatment census during SEVERELY_DEGRADED | > 0 |
| `visual_exposed` in treatment chunk | > 0 |
| `GROUND_RESTORATION` mutations during recovery | > 0 (`COARSE_DIRT / DIRT → GRASS_BLOCK`) |
| `COVER_PLACEMENT` events during recovery | > 0 |
| Final treatment census `grass_block` count relative to baseline | Increased (COARSE_DIRT converted back) |
| Control chunk `degradationProgress` | 0 (no disturbance) |
| Control chunk census | Unchanged from baseline |

### 4.6 Acceptance thresholds

**PASS requires all of:**
1. `COARSE_DIRT` appears in the treatment chunk census during SEVERELY_DEGRADED phase.
2. At least one `GROUND_RESTORATION` mutation at the treatment chunk during the recovery phase.
3. At least one `COVER_PLACEMENT` mutation in or near the treatment chunk during recovery.
4. Control chunk `degradationProgress` remains 0 throughout.
5. Zero server exceptions.

**FAIL conditions:**
- Zero `COARSE_DIRT` at SEVERELY_DEGRADED phase.
- Zero `GROUND_RESTORATION` mutations during recovery.
- Control chunk shows unexpected degradation (contamination; fail + stop campaign).

---

## 5. Scenario S3-C — Mining vs Forestry Surface Distinction

### 5.1 Purpose

Confirm that mining-dominant disturbance produces `GRAVEL` bare-ground, while forestry-dominant disturbance produces `COARSE_DIRT`, in the same world (different chunks).

### 5.2 Configuration

No UTD config changes.

### 5.3 Required world setup

1. Identify two fresh chunks: mining arm `(mx, mz)` with accessible stone surface (not buried under deep soil/sand); forestry arm `(fx, fz)` with oak log canopy.
2. Confirm stone is reachable: `utdserver chunkinfo mx mz` should show surface blocks that include `stone`, `granite`, or `cobblestone`. If not, choose a different chunk.
3. Each arm must be in a separate UTD region. Record baseline censuses for both.

### 5.4 Player actions

**Mining arm (must run to completion before forestry arm):**
1. Issue `utdserver mineat mx mz minecraft:stone 100` (or `granite`, `cobblestone` depending on what is available).
2. Continue until region at chunk `(mx, mz)` reaches SEVERELY_DEGRADED (`degradationProgress ≥ 3.0`).
3. Stop. Wait 200 ticks. Take census. Confirm `GRAVEL` present.

**Forestry arm:**
1. Issue `utdserver mineat fx fz minecraft:oak_log 100`.
2. Continue until region at chunk `(fx, fz)` reaches SEVERELY_DEGRADED.
3. Stop. Wait 200 ticks. Take census. Confirm `COARSE_DIRT` present, `GRAVEL` absent.

### 5.5 Expected telemetry

| Signal | Mining arm | Forestry arm |
|--------|-----------|-------------|
| Dominant disturbance type | MINING | FORESTRY |
| Surface treatment applied | `EXPOSE_GRAVEL` | `EXPOSE_COARSE_DIRT` |
| `GRAVEL` in census | > 0 | 0 |
| `COARSE_DIRT` in census | 0 | > 0 |
| `degradationProgress` | ≥ 3.0 | ≥ 3.0 |

### 5.6 Acceptance thresholds

**PASS requires all of:**
1. `GRAVEL` appears in mining-arm census at SEVERELY_DEGRADED.
2. `COARSE_DIRT` appears in forestry-arm census at SEVERELY_DEGRADED.
3. Neither arm's census shows the other arm's surface type.
4. Zero server exceptions.

**FAIL conditions:**
- Zero `GRAVEL` in mining census.
- Zero `COARSE_DIRT` in forestry census.
- Either surface type appears in the wrong arm.

---

## 6. Artifact hash verification procedure

Before every scenario launch and after every shutdown:

```bash
# Before launch:
sha256sum analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-*.jar
# Must match RC hash in RC_JAR_SHA256.txt

sha256sum analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-*.jar
# Must match RC hash

# After shutdown:
sha256sum analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-*.jar
# Must still match (confirm JAR was not replaced during run)
```

Record both hashes in the run record for each scenario.

---

## 7. Evidence artifacts required per scenario

| Artifact | Storage location |
|----------|-----------------|
| `run_record_<scenario>.md` | `live_evidence/<scenario>/` |
| Baseline census JSON(s) | `live_evidence/<scenario>/census/` |
| Final census JSON(s) | `live_evidence/<scenario>/census/` |
| RCON command transcript | `live_evidence/<scenario>/rcon_log.txt` |
| Server log | `live_evidence/<scenario>/logs/` |
| Causal mutation telemetry | `live_evidence/<scenario>/telemetry/` |
| `chunkinfo` snapshots (baseline, mid, final) | `live_evidence/<scenario>/rcon_log.txt` |
| World snapshot (post-shutdown) | `live_evidence/<scenario>/world_snapshot/` |
| SHA-256 manifest | `live_evidence/<scenario>/sha256_manifest.txt` |

---

## 8. Failure conditions and stopping rules

Stop the campaign and report without proceeding to the next scenario if:
- RC JAR SHA-256 does not match before or after a scenario.
- Server exception stack trace implicates UTD production code (not vanilla Minecraft).
- Control chunk shows unexpected disturbance growth (world contamination).
- Scenario S3-G shows toggling (D1 live failure): do not proceed to S3-B/S3-C; escalate R-01 from the risk register.

---

## 9. Post-campaign steps

After all scenarios complete:
1. Run full headless test suite one final time against the RC JAR's source commit to confirm no regression was introduced.
2. Produce a campaign acceptance matrix summarising PASS/FAIL per scenario per criterion.
3. If all acceptance criteria PASS: declare the RC JAR as the validated release candidate and record its SHA-256 as the freeze hash.
4. If any criterion fails: file the specific finding, do not advance to release freeze.
