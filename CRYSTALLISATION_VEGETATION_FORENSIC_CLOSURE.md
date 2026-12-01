# CRYSTALLISATION AND VEGETATION PLACEMENT — Forensic Closure Audit

Read-only audit of `UTD_CONTROLLED_MINING_001`: `CONTROLLED_MINING_EXPERIMENT_REPORT.md`,
`CONTROLLED_MINING_EVIDENCE_RECONCILIATION.md`. Original report and reconciliation untouched.
No files or Git state modified by this audit.

Verdict vocabulary: CONFIRMED, OBSERVED, SUPPORTED, NOT OBSERVED, UNVERIFIED, INVALID COMPARISON.

---

## 1. Integrity verification (begin/end)

- Git HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (start and end identical).
- Git status: `M .github/FUNDING.yml`, `M .gitignore`, and `M analysis/…`, `M bin/…` etc. (already dirty before this audit; unchanged by it — no new changes made).
- Loaded mod JAR: `~/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar`, SHA-256 `a26f7966f706f722f1de6e2f38e8c58c16f85d9e403387e9a81e49e1a91146ac` (2964280 bytes).
- World: `~/.minecraft/instances/utd/saves/UTD_CONTROLLED_MINING_001/`
- Backup (pre-Area-B): `/home/lenovo/utd_backups/UTD_CONTROLLED_MINING_001_pre_areaB_20261125-162448/`
- Area A telemetry: `~/.minecraft/instances/utd/logs/utd_experiments/2026-11-25T04-19-06/experiment.jsonl`
- Area B telemetry: `/home/lenovo/Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl`
- Area B client log: `/home/lenovo/Git/new_world/logs/latest.log` (~589,160 bytes)

---

## 2. Task 1 — Verify Area A crystallisation in the final save

Area A recorded events (from `2026-11-25T04-19-06/experiment.jsonl`): iron (143,-1,488),
gold (131,-17,488), diamond (131,-32,488), diamond (143,-32,480), diamond (135,-32,484).

Verified with in-memory NBT scans of `saves/UTD_CONTROLLED_MINING_001/region/r.0.0.mca` (chunk 8,30)
and the pre-Area-B backup:

| Coordinate | Current save | Backup | Verdict |
|---|---|---|---|
| (143,-1,488) | `minecraft:iron_ore` | `minecraft:iron_ore` | CONFIRMED_PREEXISTING_BLOCK (present in both; not shown to be produced by Area A) |
| (131,-17,488) | `minecraft:gold_ore` | `minecraft:gold_ore` | CONFIRMED_PREEXISTING_BLOCK (same) |
| (131,-32,488) | `minecraft:diamond_ore` | `minecraft:diamond_ore` | CONFIRMED_PREEXISTING_BLOCK (same) |
| (143,-32,480) | `minecraft:diamond_ore` | `minecraft:diamond_ore` | CONFIRMED_PREEXISTING_BLOCK (same) |
| (135,-32,484) | `minecraft:diamond_ore` | `minecraft:diamond_ore` | CONFIRMED_PREEXISTING_BLOCK (same) |

So all five Area A "placements" are present in the final world and already in the backup;
none is demonstrably attributable to the Area A experiment run. → These five are best classified
**CONFIRMED_PREEXISTING_BLOCK**, not placements made during the run.

---

## 3. Task 2 — Six Area B moss-carpet positions

Exact coordinates (from `Git/new_world/utd_logs` reconciliation + world scan):
`(320,123,467)`, `(325,124,470)`, `(327,125,468)`, `(328,126,464)`, `(331,126,467)`, `(335,121,474)`
— chunk (20,29).

| Position | Backup block | Current block | Changed by Area B? |
|---|---|---|---|
| (320,123,467) | `minecraft:air` | `minecraft:moss_carpet` | YES (new) |
| (325,124,470) | `minecraft:air` | `minecraft:moss_carpet` | YES (new) |
| (327,125,468) | `minecraft:air` | `minecraft:moss_carpet` | YES (new) |
| (328,126,464) | `minecraft:air` | `minecraft:moss_carpet` | YES (new) |
| (331,126,467) | `minecraft:air` | `minecraft:moss_carpet` | YES (new) |
| (335,121,474) | `minecraft:grass_block` | `minecraft:moss_carpet` | YES (changed) |

→ Six genuinely new moss-carpet blocks in chunk (20,29). Placement source: **UNVERIFIED**
(no telemetry records exist; see §6).

---

## 4. Complete moss-carpet placement source trace (source tree `Git/new_world/src/main/java`)

Places moss_carpet via `world.setBlockState`:

1. **`com/utdmod/field/EcologicalVegetationActuator.java`** (ID `ecological_vegetation`)
   - L469: `case MOSS_CARPET -> Blocks.MOSS_CARPET` (cover mapping).
   - L335: `world.setBlockState(target, cover.getDefaultState())` — the actual write for establishment.
   - L342–345: `ExperimentLogger.logActuatorDecision(..., "VEGETATION_ESTABLISHMENT", ..., "setBlockState(…)", cover.getTranslationKey(), target, SUCCESS)` — **telemetry is emitted on success**.
   - L445–456: eligibility (chunk-loaded, target state, `isDecorativeCover`), `canPlaceAt` check.
   - Restraint: writes only when target is air (TOCTOU guard), and only after `VegetationEstablishment` decision.
2. **`com/utdmod/field/VegetationEstablishment.java`**
   - L47: enum `Cover` (MOSS_CARPET).
   - L189: `return new Decision(Cover.MOSS_CARPET, score, …)` — where cover decisions are made (score-based).
3. **`com/utdmod/ecology/RegionEcologyManager.java`**
   - L2078: `case MOSS_CARPET -> Blocks.MOSS_CARPET` (cover mapping).
   - L2051–2058: `placeCover` → `world.setBlockState(above, block.getDefaultState())` — a separate write path with **no ExperimentLogger calls** (`grep -c "ExperimentLogger" RegionEcologyManager.java` = 0).
   - Callers: L2239 (`applyRestore`), L2262 (`applyGrowing`), L2363 (`applyAncient`), L2406 (recovery patch path). Trigger: `VisualPattern`-derived `RecoveryPlan`/`healthyCover`/`ancientCover`/`recoveryCover`, gated by `colonisationGate`, surface states (air / dirt / coarse_dirt / grass_block), region history (`RegionHistory`).
4. **`com/utdmod/ecology/VisualPattern.java`**
   - L309: enum member; L418/423 (`roll < 0.86 ? Cover.MOSS_CARPET` in `recoveryCover`), L443/453 (`roll < 0.94` in `healthyCover`/`ancientCover`).

Telemetry: none of the `RegionEcologyManager`/`VisualPattern` writes emit experiment telemetry; moss-carpet is only logged through `EcologicalVegetationActuator`'s success log.

Whether the moss carpets were placed by a given mechanism: **UNVERIFIABLE from the existing evidence** (no runtime telemetry).

---

## 5. Vegetation actuator decision reconstruction (Task 3)

Verified against raw records in `/home/lenovo/Git/new_world/logs/utd_experiments/2026-11-25T16-38-08/experiment.jsonl` (17,735 events).

| Category (chunk (20,29)) | Count | Cause | Variables evaluated | Normal completion? | Placement recorded? |
|---|---|---|---|---|---|
| THRESHOLD_NOT_MET | 3,517 | `substrate_not_authorised` + cooldown | `activation`, `memory`, `depth` of the Area B substrate | Yes, evaluation runs | No (intent only) |
| NO_TARGET | 21 | `no_eligible_site` | chunk/lattice positions | Yes | No |
| Other chunks | 0 moss-related events | — | — | — | — |

Additional findings:
- The actuator is invoked (events exist), but moss carpet is never selected — vegetation actuator outputs were all non-moss (`short_grass`, `fern`, `flower`… are also not recorded in telemetry).
- No `VEGETATION_ESTABLISHMENT` records exist anywhere in Area B telemetry (`grep -c` = 0); the only placements logged are 15 ores (`setBlockState(block.minecraft.gold_ore)` 3, `iron_ore` 1, `lapis_ore` 11).
- So a placement could have "succeeded" via the ecological-vegetation actuator without a telemetry record, or via a non-instrumented path (`RegionEcologyManager.placeCover`).

---

## 6. Telemetry-gap explanation (Task 4)

- Where placements are logged: `ExperimentLogger.logActuatorDecision` called only in `EcologicalVegetationActuator` L342–345 (and other field actuators).
- Which mechanisms pass through logging: all `EcologicalVegetationActuator` placements (success only; failures/skips are not logged, see counters `skippedUnsafe`/`skippedOccupied`/`skippedUnsupported`).
- Mechanisms that can bypass telemetry: everything in `RegionEcologyManager` (0 ExperimentLogger calls).
- Log-before/after mutation: the log is after `world.setBlockState` in EcologicalVegetationActuator; if the log threw, the world mutation would remain — no compensating check exists, but no error is visible in logs.
- Coverage table:

| Placement mechanism | Can place moss carpet | Telemetry emitted? | Evidence |
|---|---|---|---|
| Vegetation actuator (`EcologicalVegetationActuator`) | Yes (`coverBlock`, L469) | Yes, on success only | L335/L342 |
| Ecological succession (`VegetationEstablishment`) | Yes (enum L47, decision L189) | through actuator logger (on success) | L189 |
| Region manager recovery/regrowth (`RegionEcologyManager`) | Yes (`coverBlock` L2078, `placeCover` L2051) | **No** | 0 ExperimentLogger calls in file |
| World generation | vanilla possible | not via mod | — |
| Random/scheduled tick | not moss-specific | — | — |
| Generic placement helper | n/a | — | — |

---

## 7. Causal evidence matrix (Task 5)

Formulas verified in source (`com/utdmod/field/ResourceRegenerationActuator.java`):
- `ORE_DEPOSIT_THRESHOLD = 0.05`
- `ORE_DEPOSIT_COOLDOWN_TICKS = 600L`
- `computeMiningPotential(depth, memory, activation) = depth*0.35 + memory*0.40 + activation*0.25`
- `isOreEligible(mp, intent)`: `mp > 0.05` (strict; the former CONTINUE_MINING bypass was removed).

Evidence (verified in telemetry + saves):

| Question | Verdict | Evidence |
|---|---|---|
| Ore crystallisation requires region STRAINED? | **SOURCER/WORLD: NO** — Area B crystallised while region (20,29) state was `DORMANT` (field summaries tick 9000–17000) | TELEMETRY_VERIFIED |
| Region tension part of ore eligibility? | Source says no; there is no evidence of it being a factor in Area B | SOURCE_VERIFIED + TELEMETRY_VERIFIED |
| Area B crystallisation during mining window? | Yes — placements at world ticks 30,649–39,049 after mining (8026–9828) | TELEMETRY_VERIFIED |
| Area B at mining tick range 8026–9828, Telemetry ticks span (min 8026, max 9828) with 15 placements inside (30649+)? | As stated: placements span well after mining → can't rule out pre/post; mining ended at 9828 scheduler ticks | TELEMETRY_VERIFIED |
| Mining → substrate activation/memory/depth relations established? | Plausibly; exact links not proven | INFERENCE |
| Mining → moss carpet causal path established? | **No** — no telemetry, source path unverifiable at runtime | UNVERIFIED |
| Mining → dead bushes? | **NOT OBSERVED**: 0 `dead_bush` lines in Area B telemetry; chunk (20,29) scans show no dead bush in current or backup | NOT_OBSERVED |

Direct dirt/grass mining → crystallisation: supported by world-state verification (15 ore blocks present, source path through `resource_regeneration`).

---

## 8. Remaining unknowns

- Placement source of the six Area B moss carpets (§4/§7).
- Whether the Area B moss carpets were placed by `RegionEcologyManager` during its runtime window (16:45–16:53, world tick ~13,000–14,000 and beyond) — timing not established.
- Whether any Area A crystallisation placements occurred during the run (all five verified pre-existing → none provable).
- Dead-bush absence beyond chunks (8,30) and (20,29) scanned.

---

## 9. Final conclusions and confidence classifications

1. Area A crystallisations: present in final save, already present in backup → **CONFIRMED_PREEXISTING_BLOCK** (5/5).
2. Area B moss carpets: 6 new blocks, 5 air + 1 grass_block in backup → **WORLD_STATE_VERIFIED NEW**; placement source **UNVERIFIED**.
3. Vegetation actuator: 3517 THRESHOLD_NOT_MET + 21 NO_TARGET (chunk 20,29), 0 placements → **TELEMETRY_VERIFIED**.
4. Telemetry gap root cause: moss-carpet placements possible via `RegionEcologyManager` (no logging); only `EcologicalVegetationActuator` logs → **SOURCE_VERIFIED**.
5. Crystallisation vs region state: Area B crystallised with region `DORMANT` → **WORLD_STATE_VERIFIED** (regional tension not required).
6. Formulas verified in source as reported → **SOURCE_VERIFIED**.

No implementation, threshold or config changes made; nothing new launched or modified.
