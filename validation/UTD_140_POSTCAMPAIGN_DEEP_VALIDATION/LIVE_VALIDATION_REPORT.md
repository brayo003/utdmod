# UTD 1.4.0 — Post-Campaign Live Validation Report

**Candidate:** `utdmod-1.4.0-road-ecology.jar`
**SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Date:** 2026-11-17
**Campaign root:** `validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/`
**Frozen prior campaign:** `validation/UTD_140_LIVE_BARITONE_20261117/` (read-only; not rerun or overwritten)
**Driver:** real Baritone 1.10.7 movement/mining/felling in a real Fabric 1.20.4 client; no
scripted walking, no synthetic tension values, no gamemode/creative flight, no automated test
counted as gameplay.

---

## A. Executive verdict

**Overall: FAIL as a road–ecology acceptance candidate.**
The candidate is healthy at runtime and its road actuator genuinely responds to real walking,
but two acceptance-critical behaviours do not hold in live play:

1. **The road is not continuous.** After 22 real passes, only 15 of 33 travelled x-columns
   carry any worn block (45.5 %), with 18 gaps and a longest gap of 4 columns. Composition is
   largely correct (33/36 worn columns), but 59 expected columns are still pending and 19 are
   permanently blocked by surface decoration.
2. **The ecology/succession subsystem does not run.** `RegionEcologyManager` and
   `TensionSpawnEcology` are commented out at `UTDMod.java:88–89`. Real felling removed 15 logs
   and attributed 2 cuts to a real region, yet `succession.updated` stayed `0`, the stage stayed
   `HEALTHY`, and no ground/vegetation change occurred.

What *does* work is real and reproducible: roads form through the documented stage ladder,
follow a curved polyline within ~1 block for 89 % of samples, protect stone/water/placed
blocks, keep saved geometry exactly across a clean restart, and the server stays at 20 TPS.

| Headline claim | Observation | Verdict |
|---|---|---|
| Real walking forms road wear | 0 → 36 worn columns over 22 passes; stage thresholds crossed at ≈6/10/18 passes | **PASS** |
| Road is a coherent traversable surface | 45.5 % x-column coverage, 18 gaps, longest 4 | **FAIL** |
| Composition matches final stage | 33/36 worn columns (91.7 %); 3 late-stage path/coarse mismatches | **PASS (minor limitation)** |
| Curved route is followed | 57/64 samples ≤1 block, 62/64 ≤2, median 0.361 | **PASS** |
| Branches connect to trunk | recognisable and anchored, but north arm has a 2-block break, south arm is dotted | **FAIL (connectivity)** |
| Terrain-aware protection | 19/19 placed columns + 3/3 water unchanged; 5/5 natural stone unchanged | **PASS** |
| Real mining creates regions | 82 stone → identity 2, chunk `[3,0]` | **PASS** |
| Real felling drives succession | 15 logs removed, 2 attributed, `succession.updated=0`, stage `HEALTHY` | **FAIL** |
| Succession ladder reachable | disconnected by construction (`UTDMod.java:88–89`) | **FAIL** |
| Recovery runs after disturbance | no state change; `lowTensionTicks=0` | **NOT EXERCISED** |
| Road exists inside a live region | 22 path columns, 3 in owned chunk, region identity stable | **PASS** |
| Road survives idle abandonment | 25 path columns stable for 248 s | **PASS** |
| Road survives active recovery | cannot be tested while ecology is disabled | **INCONCLUSIVE** |
| Server performance | idle 7.70 ms mean, loaded 8.87 ms mean, 20 TPS | **PASS** |
| Save/restart fidelity | 0 per-column diffs; regions/local units identical | **PASS** |
| Live regions survive restart | `regions total=0`; records rewritten `live=0` | **FAIL** |
| No UTD runtime exception | none found; only benign/third-party noise | **PASS** |

---

## B. Scope, environment and controls

### B.1 What was tested

| Area | Site | Runs |
|---|---|---|
| Straight road | plains `x=-1272..-1240, z≈1339` | 22 real passes |
| Curved road | `x=-1216..-1184, z=1283..1307` | 16 real passes |
| Branch road | trunk `z1339`, north arm `x=-1256→z1331`, south arm `x=-1264→z1351` | 10 real passes |
| Protection | fixture lane `z=1360`; natural stone crossing `z=1396, x=-1246..-1242` | 8 + 12 real passes |
| Forest baseline | taiga box `x=32..80, z=0..48` | census |
| Region bootstrap | stone outcrop `x≈55, z≈12`; `x≈-1244, z≈1401` | 80 s + 100 s real mining |
| Felling | `(56.5,69,8.5)` | 130 s real `#mine spruce_log` |
| Recovery | forest and C1 lane | 120 s + 248 s idle |
| Performance | server tick query | 2 × 60 s windows |
| Persistence | four boxes + two regions | clean stop/restart |

### B.2 Environment

| Item | Value |
|---|---|
| Server | Fabric 1.20.4, Java 17, `-Xms768m -Xmx1536m`, G1GC, `127.0.0.1:25565`, RCON 25585, fresh world seed `utd140postcampaign` |
| Client | Fabric 1.20.4, Baritone 1.10.7, candidate JAR, `-Xmx1100m`, render 3, simulation 4, 20 FPS cap, fast graphics |
| Gamerules | daylight/weather cycles off, mob spawning off, Peaceful, `randomTickSpeed=3` |
| Server dir | `/tmp/opencode/utd140pc/server` (separate; no user world touched) |

### B.3 Controls

- **Candidate frozen.** Hash verified at preflight and re-verified after all runs. No source,
  config, threshold or JAR edit; no commit/reset/stash/clean.
- **No UTD state seeded.** `chunk_tension_data.dat` and `utd_region_state.dat` were never
  written by the campaign. All regions, exposure, wear and local units came from real play.
- **Admin fixtures limited and documented.** Tool grants (diamond pickaxe/axe, bread, torches),
  positioning teleports, and the R6 protection-lane block fixture. None touches a UTD field.
  Full record: `00_PREFLIGHT/admin_actions.txt`.
- **Read-only measurement.** Block/stage reconstruction reads saved region files
  (`tools/anvil.py`, `tools/roadstate.py`); live queries use RCON only.

### B.4 Deviations and incidents

| Incident | Effect | Handling |
|---|---|---|
| Two abrupt client exits under 7.6 GiB host RAM | interrupted run, no crash report or OOM line | relaunched with lower heap/render distance; server stayed up; only server-side measurements used |
| Baritone `BlockOptionalMeta` NPE during a resource reload (18:08:19) | one transient position read returned nothing; mining continued | third-party, no UTD frame; recorded, not counted as a mod defect |
| First C1 bootstrap stalled at y=65 | `regions total=0` for that attempt | retained as negative control; C1 rerun at a natural outcrop |
| Pre-experiment server exit at tick 960 | world regenerated before any experiment | preserved in `logs/00_SERVER_RUN1_UNCLEAN_EXIT.log`; not used as evidence |
| Baritone felling dispersed across chunks | only 2 of 15 cuts attributed to the owned chunk | limitation recorded; cannot change `succession.updated=0` |

---

## C. Road formation and quality

### C.1 Formation is real and threshold-driven

Straight lane, 8 checkpoints:

| Passes | Worn | `dirt_path` | `coarse_dirt` | `dirt` | Cell stages |
|---:|---:|---:|---:|---:|---|
| 0–2 | 0 | 0 | 0 | 0 | none |
| 6 | 0 | 0 | 0 | 20 | 8 INITIAL_WEAR |
| 10 | 2 | 2 | 0 | 18 | 7 INITIAL_WEAR, 1 ESTABLISHED_TRAIL |
| 14 | 24 | 24 | 0 | 10 | 8 ESTABLISHED_TRAIL |
| 18 | 26 | 24 | 2 | 9 | 7 TRAIL, 1 ROAD |
| 22 | 36 | 26 | 10 | 4 | 1 TRAIL, 7 ROAD |

The first two passes deposit no visible wear; `INITIAL_WEAR` appears at 6, the first
`ESTABLISHED_TRAIL` at 10 and the first `ESTABLISHED_ROAD` at 18. That is ≈4.7 wear units per
pass against the 20/40/72 thresholds — the documented ladder, observed in play.

### C.2 The road is patchy, not traversable

| Metric | Straight | Arc | Branch trunk |
|---|---:|---:|---:|
| Covered x-columns | 15/33 (45.5 %) | 88 worn columns | 23/33 (69.7 %) |
| Mean width | 2.40 | — | 3.39 |
| Max width | 4 | — | 6 |
| Gaps | 18 | — | 10 |
| Longest gap | 4 | — | 3 |

The straight road consists of five separate worn runs with 18 gaps. The curved route has
better fidelity but the same patchiness (85 columns already worn, 47 still blocked by
`short_grass`). A player cannot follow either as a continuous path.

### C.3 Two independent causes

1. **Bounded sampler coverage.** `GrassWearActuator` advances one shared per-chunk cursor by
   `2` for every eligible cell. For a chunk with `E` eligible cells the cursor advances `2E`
   per tick, so each cell can only reach `2·16/gcd(2E,16)` of 16 column slots: 8 for `E=2`,
   **4 for `E=4`**, 2 for `E=8`. The straight route's worst chunk `(-79,83)` has `E=4`, and
   36 of its 60 expected columns were still `pending` after 22 passes.
2. **Surface decoration shadowing.** The surface lookup returns the topmost non-air block and
   the wear predicate accepts only grass/dirt. A `short_grass` tuft permanently blocks the soil
   underneath. This accounts for 19 blocked columns on the straight route and 47 on the arc.

### C.4 Composition is largely correct

`wearColumnTo` is idempotent: a `dirt_path`/`coarse_dirt` column is never re-targeted. That
does produce a small timing artifact, but the final snapshot matches the stage map for almost
every worn column. Of the 114 straight-route columns with a wear expectation:

| Outcome | Columns |
|---|---:|
| `applied` (actual == final expectation) | 33 |
| material mismatch: expected coarse, already `dirt_path` | 3 |
| `pending` (eligible, never sampled) | 59 |
| blocked by `short_grass` | 19 |

33 of 36 worn columns match (91.7 %); the arc matches 84/88 (95.5 %) and the branch 85/90
(94.4 %). All 12 mismatches across the three routes are `dirt_path` where `coarse_dirt` was
expected, and **every one has material hash in `[0.65,0.80)`** — the band where
`ESTABLISHED_TRAIL` wants a path (`< 0.80`) and `ESTABLISHED_ROAD` wants coarse (`>= 0.65`).
Those columns were first sampled at trail stage and cannot be upgraded. There are no
coarse-where-path inversions.

Correction note: the checkpoint JSON stores a `status` field from an earlier analyzer that
tested "eligible for wear" before "matches expectation", so every worn column was labelled
`blocked:*` and the first reading was "0 applied". The corrected audit
(`tools/composition_check.py` → `ANALYSIS/COMPOSITION_CHECK.json`) recomputes from
`(x, z, stage, block)` and supersedes it. The composition conclusion is PASS with a minor
late-stage limitation; the continuity conclusion is unchanged.

---

## D. Road geometry

### D.1 Curved route: PASS

16 real passes over an 8-waypoint polyline. Of 64 polyline samples, 57 (89.1 %) are within
1 block of a worn column and 62 (96.9 %) within 2; median 0.361, p90 1.16, max 3.162 at the
final sharp hook. The wear follows the intended curve.

### D.2 Branches: geometry present, connectivity FAIL

| Segment | Worn | `dirt_path` | `coarse_dirt` | Continuity |
|---|---:|---:|---:|---|
| Trunk | 81 | 62 | 19 | 23/33 columns, 10 gaps, longest 3 |
| North arm | 16 | 12 | 4 | no wear at `z=1333–1334` between trunk and tip |
| South arm | 10 | 9 | 1 | dotted, 2-column gaps, 7/9 columns |

Both arms are recognisable and anchored at the trunk, but neither is a continuous spur.

### D.3 Terrain protection: PASS

The controlled fixture lane confirms the actuator is terrain-aware:

- 19/19 placed non-soil columns (stone, gravel, cobblestone, sand, oak planks, andesite)
  unchanged after 8 passes; 3/3 water surfaces unchanged.
- `protect_run_pass08.json` explicitly records `blocked:stone/cobblestone/sand/water/oak_planks`
  for fixture columns whose cell stage expected wear.
- On the natural crossing, 5/5 `minecraft:stone` columns at `x=-1246..-1242, z=1396` remained
  stone after 12 passes, while adjacent grass columns became `dirt_path`.

The same surface rule that protects stone also treats `short_grass` as non-wearable, which is
coherent protection behaviour but is the direct cause of the largest continuity defect.

---

## E. Forestry ecology and succession

### E.1 Baseline and region formation

The forest box was pristine before the experiment: no owned chunk, no forest region, only the
road-site region from earlier work. Real `#mine stone` at the natural outcrop created region
identity 2 on chunk `[3,0]` with 82 blocks mined, maturity 0.0265. Both region formation and
the pristine control are confirmed.

### E.2 Real felling does not produce ecological damage

130 s of real `#mine spruce_log`:

| Measure | Before | After |
|---|---:|---:|
| Surface spruce logs | 245 | 230 |
| Spruce leaves | 2211 | 2149 |
| Region `blocksMined` | 115 | 128 |
| Region `treesCut` | 0 | 2 |
| Succession stage | HEALTHY | HEALTHY |
| `succession.updated` | 0 | **0** |
| `degrade` / `ground` / `veg` | 0 / 0 / 1.0 | 0 / 0 / 1.0 |
| Local unit type | mining | forestry |

The local unit correctly reclassifies the disturbance as `forestry`, so the event path and the
local layer work. But the region-level succession model never consumes the history:
`succession.updated` is still zero. No ground treatment, leaf litter, coarse dirt or gravel
appears.

### E.3 Root cause

`src/main/java/com/utdmod/UTDMod.java` lines 88–89:

```java
// Independent ecology/supplemental spawn systems are disabled in the deterministic substrate validation path.
// TensionSpawnEcology.register();
// RegionEcologyManager.register();
```

`RegionEcologyManager` owns the only `END_SERVER_TICK` consumer of `treesCut`/`blocksMined`
history and the only caller of `SuccessionModel.update`. Unregistered, it cannot step regions,
cannot raise degradation, cannot count `lowTensionTicks`, and cannot run recovery. Every
persisted region in this campaign has `succession.updated = 0` and `lowTensionTicks = 0`, which
is the runtime fingerprint of this source state.

The succession ladder and recovery are therefore **not testable** in this build: this is a
failure of availability, not a missed threshold.

---

## F. Combined systems

| Check | Result |
|---|---|
| Road forms inside a live region | PASS — 22 path columns after 12 passes, 3 inside the owned chunk |
| Region survives road traffic | PASS — identity 1 and chunk `[-78,87]` present at every checkpoint |
| Road survives idle abandonment | PASS — 25 path columns stable for 248 s, none reverted |
| Road survives active recovery | **INCONCLUSIVE** — recovery cannot run with the manager disabled |

C2's idle persistence is genuine evidence that paths do not decay spontaneously. It is *not*
evidence that ecology recovery spares roads, because no recovery occurred. The earlier campaign
claimed the latter; this campaign does not repeat that inference.

---

## G. Performance, persistence, regression

### G.1 Performance: PASS

| Metric | Idle | Loaded (real mining) |
|---|---:|---:|
| Mean tick, average | 7.70 ms | 8.87 ms |
| Mean tick, worst sample | 8.9 ms | 13.8 ms |
| P95 worst | 15.4 ms | 33.4 ms |
| P99 worst | 49.3 ms | 52.3 ms |
| Target TPS | 20.0 | 20.0 |

Both windows stay far inside the 50 ms budget; no sample drops below 20 TPS.

### G.2 Persistence: saved data PASS, live continuity FAIL

| Claim | Verdict |
|---|---|
| Blocks, composition and stage histograms survive clean restart | **PASS** — main 85 (66/19), branch 90 (71/19), C1 25, forest unchanged; 0 per-column diffs |
| Region records, identities, histories and local units survive | **PASS** — identical records for identities 1 and 2 |
| Persisted regions are live after restart | **FAIL** — `regions total=0` after loading both owned chunks; records later `live=0` |
| Succession/recovery continues across restart | **NOT APPLICABLE** — manager never registered |

`RegionManager.refresh` rebuilds live regions only from currently loaded substrate chunks with
local tension `> 0.02`; it does not rebuild from a persisted `RegionRecord`. A `DORMANT`
region therefore has no path back to live status merely because its chunk loads. This is a
specification gap at minimum, and a continuity defect if persistence is meant to preserve
regional identity across sessions.

### G.3 Regression: PASS

No `com.utdmod` stack frame, no UTD crash report, no contract-violation log across 22 + 16 + 10
+ 8 + 12 real passes, two mining bootstraps and 130 s of felling. The only errors are benign
DFU warnings, a third-party Baritone NPE on resource reload, offline-auth 401s, one clamped
client option, and host-level client/server deaths.

---

## H. Acceptance matrix and recommendation

| Acceptance area | Status | Reason |
|---|---|---|
| Candidate integrity / isolation | **PASS** | frozen hash, fresh world, no source change |
| Real road formation | **PASS** | stage ladder observed from real walking |
| Road continuity | **FAIL** | 45.5 % coverage, 18 gaps |
| Road composition | **PASS (minor limitation)** | 91.7 % of worn columns match; 12 late-stage path/coarse artifacts across all routes |
| Curved geometry | **PASS** | 89 % ≤1 block |
| Branch geometry | **FAIL** | arms anchored but disconnected |
| Terrain protection | **PASS** | stone/water/placed blocks untouched |
| Region formation from mining | **PASS** | real region created |
| Forestry disturbance recording | **PARTIAL** | local unit reclassifies; region counter records 2 |
| Succession degradation | **FAIL** | manager unregistered; zero updates |
| Recovery | **NOT EXERCISED** | same cause; cannot observe |
| Road + live region coexistence | **PASS** | identity stable through traffic |
| Road vs active recovery | **INCONCLUSIVE** | recovery unavailable |
| Performance | **PASS** | 20 TPS, <14 ms mean |
| Save/restart fidelity | **PASS** | 0 diffs |
| Live-region continuity | **FAIL** | not rehydrated after restart |
| Runtime stability | **PASS** | no UTD exception |

**Recommendation.** Do not accept this build as a complete road–ecology implementation. Accept
the road actuator as functional-but-incomplete and the substrate/persistence layer as sound.
Before re-validation:

1. Register or explicitly gate the ecology managers for the gameplay build; a build where the
   headline subsystem is silently disabled must not be labelled road-ecology.
2. Fix per-cell sampler coverage (one cursor per cell, or proportional advance) and add the
   cursor/coverage counters to a command (IG3/IG4).
3. Decide and document decoration semantics: clear/hide `short_grass` under a `CREATE_ROAD`
   intent, or explicitly declare decorated soil non-wearable and lower the continuity claim.
4. Make composition transition-aware (upgrade `dirt_path`→`coarse_dirt` when a cell becomes a
   road) or document the `[0.65,0.80)` late-stage artifact as accepted; it affects only 12 of
   214 worn columns but is deterministic and testable.
5. Specify live-region rehydration after restart (rehydrate from record vs decay to history)
   and expose persisted records in a command (IG1/IG2).

All supporting measurements, checkpoints and the per-experiment ledger are in
`EXPERIMENT_LEDGER.md`; implementation details are in `IMPLEMENTATION_DIAGNOSIS.md`; observability
gaps are in `INSTRUMENTATION_GAP_REPORT.md`.
