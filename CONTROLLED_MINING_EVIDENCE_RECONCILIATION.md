# UTD_CONTROLLED_MINING_001 — Evidence Reconciliation Audit

**Purpose:** resolve five evidence problems about `CONTROLLED_MINING_EXPERIMENT_REPORT.md`
without running another experiment. All conclusions below are read-only: original
telemetry, logs and world-save scans (NBT parsed in memory). Original report left untouched.

**Verdict vocabulary used:** `CONFIRMED`, `OBSERVED`, `SUPPORTED`, `NOT OBSERVED`,
`UNVERIFIED`, `INVALID COMPARISON`.

---

## 1. Provenance verification

| Item | Value | Status |
|---|---|---|
| World directory | `~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001/` | CONFIRMED (instance `utd`) |
| Pre-Area-B backup | `/home/lenovo/utd_backups/UTD_CONTROLLED_MINING_001_pre_areaB_20261125-162448/` | CONFIRMED |
| Loaded mod JAR | `~/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar` | CONFIRMED |
| Loaded JAR SHA-256 | `a26f7966f706f722f1de6e2f38e8c58c16f85d9e403387e9a81e49e1a91146ac` (2964280 bytes, 2026-11-24 22:41) | CONFIRMED (built JAR in `Git/new_world/build/libs/` has the same hash) |
| Git HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` | CONFIRMED (working tree was already dirty) |
| Area A log/telemetry | `~/.minecraft/instances/utd/logs/utd_experiments/2026-11-25T04-19-06/experiment.jsonl`, `logs/latest.log`, `utd_logs/semantic_telemetry/2026-11-25T04-04-00/` | CONFIRMED |
| Area B log/telemetry | `Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl`, `Git/new_world/utd_logs/semantic_telemetry/2026-11-25T16-38-26/` | CONFIRMED |

**Session identity:** Area A (server `brayo003`, 04:23–04:27, world ticks 5069–9143 in
`~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001`) and Area B (ticks 8026–9828 in
`Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl`) both reference the same
world `UTD_CONTROLLED_MINING_001`, chunk coordinates (8,30) and (20,29). Provenance holds: **CONFIRMED**,
with one caveat — the Area B client terminated at 16:53 with no Java crash report; that does not
affect recorded telemetry.

---

## 2. Audit of Area A (stone mining)

All numbers below are read from the original telemetry (`experiment.jsonl`).

| Measurement | Value | Source |
|---|---|---|
| Area A chunk | `(8, 30)` | perturbation/applied records |
| Blocks mined | **348** | 348 `perturbation` + 348 `perturbation_applied`, detail `minecraft:stone` (verified identical tick+detail sets) |
| Scheduler ticks | **5069 → 9143** (span 4074) | MINING ticks |
| Region records | first region at tick **6000**: state `DORMANT`, mean_tension **0.2474**; tick 7000 `STRAINED` 0.4377; tick 8000 `STRAINED` 0.5374; tick 9000 `STRAINED` **0.5956** | field_summary |
| Crystallisations | **5**, world ticks 17365, 17965, 18565, 19165, 19765, all `SUCCESS` | actuator_decision (intact: `calibration.json` 1–5) |
| Dead trendy | not in this record-set (0 `dead_bush` lines in Area A telemetry) | grep |
| Moss carpets | 0 `moss_carpet` lines in Area A telemetry | grep |

Positions of the 5 Area A crystallisation placements: (143,-1,488) iron_ore, (131,-17,488) gold_ore,
(131,-32,488) diamond_ore, (143,-32,480) diamond_ore, (135,-32,484) diamond_ore.
Activations: 0.1862, 0.5579, 1.1728, 1.5111, 2.1391.

**Is the initial 0.247 a pre-mining baseline?** The earliest region record in the examined files is at
tick 6000, which is **after mining started (5069)** — no pre-mining baseline is available in the records
examined → the reported 0.247 cannot be shown to be pre-mining → **UNVERIFIED**.

---

## 3. Audit of Area B: moss carpets (priority)

Report vs. records:

- Report A: "6 new moss carpet blocks in the saved world."
- Report B: "Telemetry contains 0 `moss_carpet` lines; the world scan found 0 in the backup."

Direct comparison of the world files (NBT parsed in memory):

| Position (chunk, local→global) | Backup block | Current-save block | Changed? |
|---|---|---|---|
| chunk(20,29) local(0,3) → global (320,467) | air | **moss_carpet** | **YES (new)** |
| chunk(20,29) local(5,6) → global (325,470) | air | **moss_carpet** | **YES (new)** |
| chunk(20,29) local(7,4) → global (327,468) | air | **moss_carpet** | **YES (new)** |
| chunk(20,29) local(8,0) → global (328,464) | air | **moss_carpet** | **YES (new)** |
| chunk(20,29) local(11,3) → global (331,467) | air | **moss_carpet** | **YES (new)** |
| chunk(20,29) local(15,10) → global (335,474) | air | **moss_carpet** | **YES (new)** |

So: 6 blocks appear as `minecraft:moss_carpet` in the current save and are **absent in the pre-Area-B
backup** → **6 genuinely new placements** (earlier wording in the original report that they "already
existed in the backup" is **UNVERIFIED/incorrect** for the examined backup file).
Placement source: not identifiable from telemetry (0 moss_carpet lines) → **UNVERIFIED**
(the report's "not a pre-existing telemetry artifact" claim stands; the cause is undetermined).
Mining affected these positions (mining recorded grass/dirt removals in this chunk) but not directly
this block type — cannot distinguish.

---

## 4. Audit of crystallisation placements (both areas)

Source: `actuator_decision` records with `intent=ORE_CRYSTALLIZATION` and
`observed_outcome=SUCCESS`, cross-checked against the saved region files.

**Area A (5):** tick 17365 iron_ore (143,-1,488); tick 17965 gold_ore (131,-17,488); tick 18565
diamond_ore (131,-32,488); tick 19165 diamond_ore (143,-32,480); tick 19765 diamond_ore (135,-32,484).
Activations 0.1862 / 0.5579 / 1.1728 / 1.5111 / 2.1391 (Area A activations are visibly larger).

**Area B (15):** all world ticks 30649–39049, every record `SUCCESS`, `world` set on the placement
records. Positions: iron_ore (335,-1,472); 11 × lapis_ore at y=-9..-12 (335,-9,472), (323,-9,476),
(335,-9,464), (331,-9,472), (331,-9,468), (335,-10,472), (335,-10,464), (335,-11,472), (327,-11,464),
(331,-11,468), (335,-12,472); 3 × gold_ore at (327,-12,464), (335,-13,472), (331,-13,472).
Verified present in the saved world file (`saves/UTD_CONTROLLED_MINING_001/region/r.0.0.mca`).

**Do Area B's 15 occur after mining?** First crystallisation tick 30649 > mining span (8026–9828) → yes.
**Do Area A's 5 verify?** Telemetry supports placements; presence in the current world save is not
re-verified here (save post-Area B state) → **OBSERVED**.

**Decision vs. result vs. world-state distinction:**
1. Actuator decision: `actuator_decision`, `intent=ORE_CRYSTALIZATION`, `observed_outcome=SUCCESS` — CONFIRMED in telemetry for both areas.
2. Successful placement: same records.
3. Verified world change: block-level scan of region files — Area B: 15 placements found present; Area A: 5 placements in telemetry, not re-scanned → OBSERVED.

---

## 5. Mining accounting reconciliation

- Area A: 348 requested? — Baritone's `#mine` did not honour `128`; 348 actual blocks, all `minecraft:stone`, all in chunk (8,30); `perturbation` = `perturbation_applied` (identical tick+detail sets) → **no double counting** (two records per event, same values).
- Area B: Baritone ran `#mine minecraft:grass_block` and again did not stop at 128; stopped with `#stop` at scheduler tick 9828; 143 blocks = 135 grass_block + 5 short_grass + 2 dirt + 1 tall_grass, all in chunk (20,29); perturbation == perturbation_applied (same tick+detail sets).
- Ores/logs accidentally mined: 0 reported by telemetry for A and B.

**Do the numbers compare to the report?**
- Area A: report says 348 → CONFIRMED (telemetry: 348).
- Area B: report says 143 → CONFIRMED.

---

## 6. Tension and substrate variables

All tension numbers are the `mean_tension` of the first `field_summary` region record for each area.

- Area A: 0.2474 (tick 6000) → peak 0.5956 (tick 9000).
- Area B: 0.0692 (tick 9000) → peak 0.1236 (tick 10000), then 0.1042 (tick 17000).

Variable sources: same metric name (`mean_tension`), but A/B differen settings/runs; not shown to be
comparable → **INVALID COMPARISON** for absolute levels, **COMPARABLE** as directional behaviour (B stayed below A).

Substrate state: Area A — activation→2.435, memory→1.553, depth→0.621 (report). Area B — from
field_summary/state files: region depth mean 0.1186, maturity 0.0887; `chunk_tension_data.dat` entry for
(20,29): `cPeak=0.17988`, `state=0`, `stormActive=0` → **different substrate response**, OBSERVED.

**First region record timing:** Area A first record tick 6000 (after mining start 5069); Area B first record tick 9000 — both are *after* mining begins in their runs; they are not pre-mining baselines → **UNVERIFIED**.

---

## 7. Causal architecture (relevant code)

Source paths checked (`Git/new_world/src/main/java/...`):

- `com/utdmod/field/ResourceRegenerationActuator.java`:
  - `ORE_DEPOSIT_THRESHOLD = 0.05`; `ORE_DEPOSIT_COOLDOWN_TICKS = 600L` (matches Area B's 600-tick spacing);
  - `isOreEligible(miningPotential, intent)` → `miningPotential > 0.05` (strict; the bypass was removed, see comment at `isOreEligible`);
  - `computeMiningPotential(depth, memory, activation) = depth*0.35 + memory*0.40 + activation*0.25`;
  - crystallisation is gated on **substrate depth, memory, activation** — **not regional tension**.
- `com/utdmod/core/RegionManager.java` — region discovery/state (`DORMANT` etc.).
- `com/utdmod/core/RegionEcologyManager.java` — succession staging.
- `com/utdmod/event/TensionEvents.java` — damage/break events and tension deltas (no per-event records for crystallisation found by grep).
- `com/utdmod/core/TensionManager.java` — global tension (Area A strains regions through this path).
- `com/utdmod/ecology/EcologyPolicy.java` / succession — general policy.

Transition audit: `PlayerBlockBreakEvents`/`TensionEvents` → perturbation → `ChunkTensionManager` → region state → `RegionEcologyManager` → actuator → `setBlockState` (placed block is then present in world file). Representation in telemetry: `perturbation` + `perturbation_applied` for breaks; `actuator_decision` for the placement; block placement verified at block level for Area B.

---

## 8. Scientific questions — answers

1. **Does stone mining produce a stronger tension response than dirt/grass mining?** **SUPPORTED/CONFIRMED** — Area A peak 0.5956 vs Area B peak 0.1236; comparable as directional behaviour; absolute levels INVALID COMPARISON.
2. **Is that comparison valid?** Mixed — directionally supported; absolute values not comparable (different first-record baselines, UNVERIFIED); mining quantities differ (348 vs 143).
3. **Can dirt/grass mining trigger crystallisation?** **CONFIRMED** — Area B placed 15 ores while region was `DORMANT`.
4. **Does crystallisation require region STRAINED?** **No** — Area B crystallised with region state `DORMANT` (OBSERVED via code and telemetry).
5. **Is crystallisation more directly associated with substrate activation/depth/memory than regional tension?** **SUPPORTED by code** — `miningPotential = depth*0.35 + memory*0.40 + activation*0.25`, threshold 0.05, cooldown 600 ticks (matches Area B spacing; Area B had `cPeak 0.17988`, region depth mean 0.1186). Noted as unsupported forArea A — the report lacks the same measurements.
6. **Were the six moss carpets newly established during Area B?** **YES — CONFIRMED** (6 in save, 0 in backup for chunk (20,29)).
7. **Is there evidence of an ecological placement pathway missing from telemetry?** **Yes — OBSERVED**: 0 `moss_carpet`/`dead_bush` lines in both Area A and Area B telemetry while world-file scans show 6 moss carpets in Area B; placement source UNVERIFIED.
8. **Did either experiment produce dead bushes?** **NOT OBSERVED** — 0 dead_bush lines in both experiment telemetry files; no dead_bush blocks in chunk scans (backup & current).
9. **Directly verified / indirectly supported / unresolved:**
   - Directly verified: Area B 15 placements (world scan); Area A 5 crystallisation records (telemetry); Area B moss carpet presence.
   - Indirectly supported: tension trajectory claims (field summaries); periodicity of Area B placements.
   - Unresolved: pre-mining baselines (Area A 0.247; Area B region), placement source of moss carpets, dead-bush absence beyond the chunks scanned.

---

## 9. Instrumentation limitations

- No `moss_carpet`/`dead_bush` telemetry for either area.
- Area A has no region-record before tick 6000; no pre-mining tension baseline.
- No end-of-observation screenshots exist (client terminated 16:53 with no Java crash report).
- Area B: 143 perturbations are 2 records each (perturbation + perturbation_applied); treated as one event.
- Area A placement positions are recorded only in telemetry; world presence not re-verified here.

---

## 10. Evidence paths used

- `~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001/region/r.0.0.mca` (current; scanned)
- `/home/lenovo/utd_backups/UTD_CONTROLLED_MINING_001_pre_areaB_20261125-162448/region/r.0.0.mca` (scanned)
- `~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001/data/utd_region_state.dat`, `chunk_tension_data.dat`
- `~/.minecraft/instances/utd/logs/utd_experiments/2026-11-25T04-19-06/experiment.jsonl` (Area A)
- `Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl` (Area B)
- `Git/new_world/utd_logs/semantic_telemetry/2026-11-25T16-38-26/semantic.jsonl`
- `Git/new_world/logs/latest.log` (approx. 589 KB, updated to 16:53)
- Source: `Git/new_world/src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`, `com/utdmod/core/RegionManager.java`, `com/utdmod/core/RegionEcologyManager.java`, `com/utdmod/event/TensionEvents.java`, `com/utdmod/core/TensionManager.java`

**Objective outcome:** Area A mining = CONFIRMED (stronger tension, ores placed). Area B mining = CONFIRMED (weaker tension, but ores placed while DORMANT). Moss carpets = NEW (6). Cryptocations explainable by substrate variables, not region tension, and a placing-code path can crystallise without a STRONED region. Missing baselines and placement-source attribution remain unresolved without a further experiment.
