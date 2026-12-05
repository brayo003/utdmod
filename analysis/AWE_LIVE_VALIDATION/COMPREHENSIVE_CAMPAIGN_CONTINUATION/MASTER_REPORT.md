# MASTER_REPORT — COMPREHENSIVE CAMPAIGN CONTINUATION (PARTIAL)

**Date:** 2026-12-05
**Status:** *Partial* — twelve bounded batches executed. This is NOT the
final consolidated assessment (check.txt §12). Campaign remains **NOT complete**.
**Batches:** (1) Stage-4 restart persistence — S4-B/C; (2) server-observable sweep —
S4-A, S4-D/F/G, S3-E; (3b) fresh-site continuation; (3c) S3-D; (3d) S3-C;
(3e) S3-F; (3f) S3-G; (3g) S3-H `mob_behavior`; (3h) S3-I `village`; (3i) S3-J `particle_visual`;
(3j) S3-K `weather`; (4) Stage-5 companion integrations — S5-A/B/C/D/H.

---

## 1. What was actually tested
- **Batch 1 — persistence:** RCON pre-snapshot → `save-all flush` → clean `stop` → restart
  → post-snapshot → field-by-field comparison of region identity=1 (S4-B/S4-C).
- **Batch 2 — server-observable sweep** on the live unattended server (0 players, no force-load):
  census of region/chunk/substrate evolution, actuator output, dimension-context probes,
  scheduler telemetry availability.

## 2. What passed
- **S4-C PASS.** Save/reload restored the *evolved* state; not re-initialized.
- **S4-B mechanism PASS (single region).** identity, chunk membership, state, succession vector,
  substrate A/M/D/B/S/T, spatial wear magnitude, history counters all restored across a clean
  restart; no field reset; timestamps monotonic.
- **S3-E PASS (live).** Resource-regeneration actuator placed **133 ore deposits**
  (127 emerald, 6 gold) into the region chunks during live operation, unattended
  (logged over the first ~1.5 h, then no further deposits — cause undetermined).
- **S4-F PARTIAL PASS.** Scheduler cadence (`[FIELD]` every 20 t, `[ECOLOGY-RUNTIME]` every 60 s)
  and the `[RESEARCH_OBSERVER]` interpretation layer are live-observable; explicit epoch-level
  telemetry is not.
- **S4-A PARTIAL PASS.** An **unloaded** region (no player, no force-load) demonstrably
  evolves substrate/succession and runs actuators over wall-clock time.

## 3. What failed
Nothing in these batches failed. The governing **S3-B** forest gate remains **FAIL** (preserved,
§5).

## 4. What was blocked and why
- **S4-F BLOCKED (observability).** The production scheduler/epoch/interpretation path emits
  **no** live telemetry (`grep` for `epoch|scheduler|interpret|backlog|abort|commit` → empty),
  so "observe an active epoch / no partial commit" cannot be established.
- **S4-D INCONCLUSIVE.** A clean restart under load is coherent, but an *in-flight epoch* cannot
  be confirmed (same observability gap).
- **S4-G PARTIAL.** No second-dimension region exists to test cross-dimension contamination;
  UTD command surface is not dimension-scoped.
- **S4-B full matrix** blocked by world content (only one region state present).
- **S3-C…S3-L** blocked behind the S3-B severity-reaching treatment world.

## 5. What was not exercised
S4-E (region identity through split/merge); S3-L (ancient treatment — reachable only via the A9
succession path); S5-D configs C2/C3/C4; S5-E/S5-F (A13) and S5-G (needs a diagnostic-listener
rebuild); Stage 6 (S6-A…S6-D). `NOT EXERCISED` ≠ evidence of function.

## 6. Genuine implementation defects
None newly established. (Pre-existing G-11 harness/NPE issues tracked separately.)

## 7. Reachability / experimental-design limitations
- S4-B four-region matrix (world lacks GROWING/STRAINED/ANCIENT regions) — class D.
- S4-G second-dimension isolation (no non-overworld region) — class D.
- S3-B: forestry-only severity not reachable within the 2,000-tick bound — class F/D.

## 8. Instrumentation / observability limitations
- **No explicit epoch-level telemetry** (epoch id / backlog / abort / commit) in the server log.
  Scheduler cadence (`[FIELD]`) and the `[RESEARCH_OBSERVER]` interpretation layer *are* emitted,
  so S4-F is partial (epoch internals unobservable). Class E for the epoch sub-items.
- Runtime accumulator globals reset on restart by design (telemetry, not ecological state).
- Spatial-ledger tick suffix re-bases on restart; wear magnitude persists.
- `utdserver regions`/`[UTD-REGION]` is **not dimension-scoped** (reports overworld under
  `execute in the_nether`/`the_end`). Class E/design.

## 9. Architectural / simulation-semantic questions
- Dormancy produces **block writes** (ore deposits) — is that "unexpected" per S4-A? Owner question.
- ~~Ore deposits logged at `potential` 0.247–0.319, below the previously recorded gate `>0.45` —
  source confirmation needed.~~ **RESOLVED (Batch 3):** authoritative source gate is
  `ORE_DEPOSIT_THRESHOLD = 0.05`; the `0.45` memory figure is stale. JAR provenance still unverified.
- Open owner decisions unchanged (S3-B interpretation, G-13, G-11, WP3-B units, WP5, OD-01).

## 10. Independently functional systems
- Ecological + substrate + history **persistence/restore** under clean restart (live-observed).
- **Resource-regeneration actuator** live output (S3-E).
- **Dormant processing** of an unloaded region (S4-A).
- Server startup with full companion mod set.

## 11. Cross-system integration problems
Stage 5 (companions) is now exercised (Batch 4). No crash or cross-system corruption was produced by
any companion in any configuration; the optional-dependency contract holds live (S5-D) and the
substrate-source gate is enforced live (S5-H). The only cross-system problem on record is the
**design-level cross-actuator conflict A12** (`GROUND_RESTORATION` ↔ `ROAD_WEAR` surface-column
toggling), which is independent of companions.

## 12. Persistence / lifecycle / scheduler — live evidence?
- Persistence (S4-B/C): **supported** for a single region.
- Dormant evolution (S4-A): **supported** (core mechanism), full spec pending Baritone unload cycle.
- Scheduler/epoch lifecycle (S4-D/F/G): **not supported** — no epoch telemetry. Blocked on observability.

## 13. Companions in actual Minecraft
Assessed live (Batch 4). **JustQuests** (S5-A PASS): all four `utdmod:*` objective types evaluate,
and a completion drives a bounded substrate change with no re-fire on duplicate. **Scriptor** (S5-B
PASS): 4 words registered and executed live. **Jade** (S5-C PASS): every tooltip field matches
independent `utdserver` ground truth on a GROWING and a DORMANT region. **Optional-dependency
matrix** (S5-D PASS, reduced subset C1/C5/C6/C7/C8): UTD boots and its ecology tick runs with
any/all companions removed. The mob-conditioning output (S5-E/F) and event delivery (S5-G) remain
blocked (A13 / needs a rebuild).

## 14. Performance vs approved criteria
**One-hour unattended baseline** captured (`[UTD-PERF]`): `count=72000`, `mean_ms=3.885`,
`median_ms=2.890`, `p90=7.929`, `p95=10.149`, `p99=14.002`, `max=151.610`, `tps=20.000`.
This meets the ratified S6-B thresholds (median ≤25, p99 ≤45, TPS ≥19) for the single-region
idle workload — but the S6-B workload (64 regions, 500-tick window) was **not** exercised,
and OD-01 remains unset.

## 15. Evidence supporting conclusions
- `RAW/` : `S4_pre_restart_*`, `S4_post_restart_*`, `S4_pre_shutdown_serverlog_tail.txt`,
  `S3E_ore_census_20261205.txt`, `S4G_live_census_20261205.txt`, `S4F_telemetry_samples.txt`.
- `CHECKSUMS/` : `S4_evidence.sha256`, `manifest.sha256`.
- Companions: `SOURCE_AND_ENVIRONMENT.md`, `EXPERIMENT_INDEX.md`, `ACCEPTANCE_MATRIX.md`,
  `DEPENDENCY_AND_BLOCKER_REGISTER.md`, `RESUME_CHECKPOINT.md`.

---

## Batch 3 — client-driven session (2026-12-05, 15:36 → ~16:00)

First **client-present, Baritone-driven** session. Player `AWEAgent` relocated to an undisturbed
forest biome; world spawn set there; whole-run state captured every 30 s. Full unfiltered census:
[`EXPERIMENTS/WHOLE_RUN_OCCURRENCE_CENSUS.md`](file:///home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENTS/WHOLE_RUN_OCCURRENCE_CENSUS.md).

**Passed / confirmed**
- **First Baritone intervention COMPLETED** — `utd-2-movement` (Baritone `available=true`,
  transport COMPLETED, 6865 observations, recovery residual ~3.6e-4). `utd-1-movement` FAILED
  (no substrate state in observed chunks) — preserved.
- **Region 2 created** by player discovery; grew to 5 chunks; succession/actuators ran.
- **Crystallization gate RESOLVED** to `0.05` (source); ore ladder respected across regions
  (emerald in high-memory region 1; iron/lapis in fresh region 2).
- **Renderer NPE fixed** in this build — `tension_wraith`/`tension_serpent` registered, no NPE.
- **No overlay corruption** — `visual_dead_bush=0`, `visual_scars=0`; all mutations semantically valid.

**Anomalies (owner disposition)** — see census §4:
- A1 player **suffocation death** `player_death:inWall` (mis-classified as COMBAT).
- A2 all trace lines log `before==after` with non-zero `delta` (observability).
- A3 spawn-retain radius keeps chunk (−19,19) loaded → **RESOLVED** (see Batch 3b).
- A4 MOVEMENT protocol actually broke 72 blocks (grass/dirt/stone) — invariant violation.
- A5 Baritone mining (`utd-2-mining`) removed 0 blocks and timed out → **RESOLVED (Batch 3b): not a defect**.

**Verdict:** client path is live and produces genuine interventions.

---

## Batch 3b — fresh-site continuation (2026-12-05, ~16:30 → ~16:45)

Relocated `AWEAgent` to an undisturbed `forest` biome at **(3000,3000)** (>2900 blocks from world
spawn; world spawn **not** changed), re-applied the §10.3 setup, and re-ran both open blockers.

**A5 — RESOLVED (not a code defect).**
- Root cause of `utd-2-mining` = **unreachable target**: it requested `dark_oak_log`, but the
  pre-positioning teleport had embedded the player in solid rock (suffocation death A1) and the
  player was then in a plains biome with no reachable dark oak → Baritone found 0 targets.
- Decisive repeat with a reachable target: **`utd-3-mining` COMPLETED** —
  `blocks_removed=16/16`, `requested=16`, `verified=true`, `affected_chunks=[187,187]`,
  `[Baritone] Have 16 valid items`. Genuine ecological response: chunk (187,187)
  `localDisturbance` 0 → **16.343**, substrate `M` 0 → 0.0255, `B` 0 → 0.0165; spatial diffusion to
  4 neighbours (ΔA 0.0146 vs target 0.0201). → **S3-B/C unblocked** where the target block is
  reachable at the site.
- **Region 3 created** at the fresh site (`identity=3 chunks=1 age=142 trees=3 mined=15`,
  `regionalIdentity=3` on chunk 187,187) — a genuine end-to-end forest-treatment→region→ecology
  cycle at an undisturbed site; `visual_dead_bush=0 visual_scars=0` (no corruption).

**A3 / S4-A — RESOLVED (PASS).**
- At the fresh site, chunk (187,187) shows a real load → **unload** (~400 blocks walk-away) →
  **reload** cycle (`RAW/s4a2_new_site.txt`), no forceloads. The original site's failure was purely
  the vanilla spawn-retain radius. → **S4-A walk-away unload now PASSES.**

**Verdict (Batch 3b):** the two client-path blockers are cleared; the live client-driven path is
**operational** for reachable targets. Remaining client-path caveats: A1 (teleport placement),
A2 (trace observability), A4 (movement path-clearing breaks blocks).

---

## Batch 3c — S3-D terrain wear / path formation (2026-12-05, ~17:00 → ~17:50)

Client-driven, at the fresh forest site (3000,3000). Ten completed movement passes
(`utd-8…17`) walked route chunks 187→195 (start chunk 188,187), teleporting back to origin each pass.

**Result: PASS.**
- chunk (187,187) traversal exposure **24.470 → 95.621**; peak spatial cell **14.182 → 42.536**.
- Real, spatially-correct wear placed: **146** `WEAR_SUCCEEDED`; 11 worn columns at (187,187);
  direct block inspection = **7 `minecraft:dirt_path` + 4 `minecraft:dirt`** (mixed
  `ESTABLISHED_TRAIL`). Wear follows the walked corridor across chunks 188–193.
- **Control route clean** `(187,179)`, `(187,195)`, `(180,187)` (zero wear records).
- **Persistence:** exposure 95.621 and the `dirt_path` surface both survived an unload→reload cycle.
- `localDisturbance` 0→72.6; region 3 DORMANT→GROWING.
- → report `EXPERIMENTS/S3-D_terrain_wear.md`.

**Anomaly A7 (class F, doc/semantic — not a code bug):** the documented
`TRAVERSAL_WEAR_THRESHOLD = 31.0` is a **chunk-sum** eligibility gate; DIRT_PATH placement is gated
per-cell by `STAGE1 = 20.0` (→DIRT) / `STAGE2 = 40.0` (→DIRT_PATH). Live proof: at chunk sum 32.491
(`eligible=true`) the peak cell was 14.182 → every evaluation `NO_VALID_SURFACE` (0 worn). The
acceptance wording should be reconciled with the two per-cell thresholds.

**Anomaly A8 (class E):** the research agent ends every movement pass at **Y=0.0** (HP 20.0f);
observability-only, no effect on wear.

**Verdict (Batch 3c):** S3-D (terrain wear / path formation) is **PASS** — DIRT_PATH + DIRT placed
in a movement-following, non-grid pattern, control clean, ledger persistent.

---

## Batch 3d — S3-C mining vs forestry (2026-12-05, ~18:00 → ~18:20)

Client-driven, fresh forest site (region identity=10, `state=GROWING`). Two **adjacent** chunks
preconditioned, one arm each. Report: `EXPERIMENTS/S3-C_mining_vs_forestry.md`.

| arm | experiment | target | result | blocks | target ΔA | localDisturbance |
|---|---|---|---|---|---|---|
| FORESTRY (oak_log) | `utd-18-mining` | (188,186) | **FAILED** (8/24) | 8 | +0.0123 | 5.773 |
| MINING (stone) | `utd-19-mining` | (189,186) | **FAILED** (timed out) | 0 | +3.5e-5 | 0.000 |

**Result: FAIL.** Block-level surface census (`execute if block`) of both chunks = **238
`grass_block`, 0 gravel, 0 coarse_dirt** — the required GRAVEL (mining) / COARSE_DIRT (forestry)
surfaces are absent and the two areas are **not** distinguishable (§7 S3-C acceptance unmet).

**Root causes (two distinct classes):**
- **A9 / class F (semantic — the campaign's central defect).** Both chunks stayed
  `stage=HEALTHY / degradation=0.0000`. Source gates surface treatment on
  `severity = Math.max(policySeverity, effectiveStage.index()) >= 1`
  ([RegionEcologyManager.java L2273-L2301](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/ecology/RegionEcologyManager.java#L2273-L2301));
  at `severity=0` the growing route runs and no treatment is applied. 8 registered tree-cuts
  (`localDisturbance=5.773`) were **insufficient to advance a GROWING chunk off HEALTHY** in the
  window. This **reproduces the S3-B stage-advance blocker at the lowest severity level** and is
  not closable by further evidence at this threshold — owner decision required.
- **A10 / class D (reachability).** The MINING arm targeted buried `minecraft:stone`; Baritone
  blacklists unreachable targets → 0 blocks mined, full 3600-tick timeout. A mining arm needs a
  **surface-exposed** outcrop.

**Observability (class E):** `utd-18`/`utd-19` produced 755/2886 `no substrate state at chunk`
invalid observations — the default control chunk (`target+(4,0)`) carried no substrate state, so
`comparison_valid=false`. Positive signal: the forestry disturbance diffused to the 4-ring
neighbours (ΔA 0.0068–0.0075), consistent with the diffusion-only neighbourhood model.

**Verdict (Batch 3d):** S3-C is **FAIL**. Its main value is diagnostic: it pins the S3-B/S3-C
surface-treatment gate to the `EARLY_DISTURBANCE` entry (A9), confirming the scale mismatch is
structural, not an artifact of the S3-B forestry setup.

---

## Batch 3e — S3-F weather coupling (2026-12-05, ~18:37)

Observational (no positive transition reachable). Report: `EXPERIMENTS/S3-F_weather_coupling.md`.

- Source thresholds ([RegionalWeatherCoordinator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L33-L47)):
  rain `meanStress>0.38`, thunder `>0.62` (with activation/transport), `MIN_WEATHER_EVIDENCE=0.05`.
- Live: regional + chunk `ecologicalStress=0` throughout (far below 0.38); `[FIELD] StormChunks=0`;
  **0** `weather_regional`/`START_RAIN`/`STOP_RAIN` events in any server log.
- **Observability gap (class E):** `execute if predicate minecraft:{clear_weather,raining,thundering}`
  → `Unknown predicate`; the whole-run capture's weather probe is therefore inert.
- **Verdict (Batch 3e): INCONCLUSIVE** — positive coupling not demonstrated because the coupling
  input (`ecologicalStress`) never approached threshold; substantial disturbance left stress at 0
  (A11, class H/E). No "endless rain" corruption occurred (no weather was generated at all).

---

## Batch 3f — S3-G combined actuator interference (2026-12-05, ~18:49)

Report: `EXPERIMENTS/S3-G_actuator_interference.md`. 5000-tick zone in chunk (189,186)
(region identity=10, `GROWING`) with two 3×3 `red_wool` test structures (surface `y=90`, depth
`y=-14`) and a 200-block synthetic mining disturbance (`utdserver mineat 189 186
"minecraft:stone" 200` → `SYNTHETIC_INTERVENTION … mined=200`). Window `t0=815170 → t_end=820184`.

- **Substrate:** `A` 0.0086→0.000001 (decay), `S` 0.00016→0.0059 (recovery rising), `M`≈0.478 stable,
  `stage=HEALTHY`, `stress=0` — no stage advance (A9 again).
- **Mutations (TELEMETRY CORROBORATED):** 367 `causal_mutation` records / 162 positions —
  ROAD_WEAR 230 · GROUND_RESTORATION 52 · ORE_PLACEMENT 50 · COVER_PLACEMENT 25 · FRONTIER_MARKER 10.
  **4 of the 8 registered actuators fired** (`resource_regen`, `grass_wear`, `ecological_veg`,
  `settlement`) + the ground-recovery path; `mob_behavior`/`village`/`weather`/`particle_visual` did not.
- **Structure safety (PASS):** all **18/18** wool blocks intact (direct `execute if block`) and **0**
  mutation records at any structure position. The `STONE`/`DEEPSLATE`-only host gate held — all 50
  deposits were `deepslate → gold_ore`, never overwriting wool/ore/fluid/player blocks.
- **Toggling (FAIL — new anomaly A12, class F):** **40 positions** oscillated between
  `GROUND_RESTORATION` (`dirt→grass_block`) and `ROAD_WEAR` (`grass_block→dirt`) — up to **9** flips
  at (3070,66,2994) (restore t=815503 → wear t=815535; restore t=818047 → wear 8 ticks later t=818055).
  Bounded (cooldown-limited, no runaway) but a genuine toggle loop.
- **Exceptions (PASS):** none in-window (only 5 startup mod-registration notices at 15:36:25).
- **Observability note (class E):** the in-window wool counter reported `3/9` per platform under rapid
  RCON polling while direct inspection found 18/18 intact — an RCON response artifact, not block loss.

**Verdict (Batch 3f):** S3-G is **FAIL** — its functional-safety half PASSES strongly, but the explicit
"no block toggling" acceptance criterion is contradicted. New record: **A12** (recovery↔road
surface-column oscillation; design/semantic; an owner arbitration decision).

---

## Batch 3g — S3-H individual actuator coverage: `mob_behavior` (2026-12-05, ~19:06)

Report: `EXPERIMENTS/S3-H_mob_behavior.md`. First of the four still-needed individual actuators
(check.txt §5 / Appendix A). `mob_behavior` = General Mobs conditioning (thin adapter →
`MobConditioningService`), gated by `MobConditioningConfig.enabled` (property
`mob_conditioning_enabled`, default **false**, read from the JAR classpath at mod init).

- **Dispatch / reachability (PASS, LIVE OBSERVED):** **1,098,505** `actuator_invocation` records this
  session carry `"actuator":"mob_behavior"`, **every one `NO_CHANGE`** — the actuator is dispatched,
  not merely registered, and with the switch off it short-circuits before any world access.
- **Disabled default (PASS, LIVE OBSERVED):** summoned cow/zombie/skeleton carry **no `Modifiers`**
  and no UTD modifier UUID (`/data get entity …`; full NBT `has_Modifiers=False`); test entities removed.
- **Enabled output (BLOCKED — class G, new record A13):** the deployed JAR is
  `mob_conditioning_enabled=false`; there is no external override file and no live toggle. Exercising
  the conditioning output requires editing the resource and rebuilding/redeploying (a different artifact
  hash) — a source/artifact change outside the current authorization. S5-E items 5–13 and all of S5-F
  are therefore **NOT EXERCISED**.
- **Observability note (class E, minor):** `/data get entity … Attributes` returned only the
  `movement_speed` entry per mob (RCON display narrowness), not a fault.

**Verdict (Batch 3g):** `mob_behavior` is **PARTIAL** — registration/dispatch and the safe disabled
default PASS; the enabled conditioning output is **BLOCKED** on a config gate (class G).

---

## Batch 3h — S3-I individual actuator coverage: `village` (2026-12-05, ~19:45)

Report: `EXPERIMENTS/S3-I_village.md`. Sixth of eight actuators to receive individual coverage;
unlike `mob_behavior` it has **no config gate** (always active).

- **Dispatch / target-absence control (PASS, LIVE OBSERVED):** **1,142,725** run-long `village`
  invocation records, **every one `NO_TARGET`** (no villagers existed in any processed chunk).
- **Trigger (PASS, LIVE OBSERVED):** two villagers placed in the player's processed chunk (189,186)
  (region identity=10, `GROWING`/`HEALTHY`) → chunk outcome flipped to **957 `SUCCESS` / 94 `NO_TARGET`**
  (world-wide new lines `30,573 NO_TARGET / 957 SUCCESS`).
- **Intended live output (PASS, LIVE OBSERVED):** breeding-age (`Age`) driven `6000 → 5797` (RECOVER
  `−200` + vanilla decay) `→ 0` within 30 s (prosperity `setBreedingAge(0)`). With Age=0, SUCCESS still
  fired — the only reachable change-branch at Age=0 is the `ecologicalStress>0.65 → navigation.stop()`
  brake (COLLAPSE/TRADE/MIGRATION excluded by tendency guards; RECOVER/SETTLEMENT/PROSPERITY gated on
  `getBreedingAge()>0`).
- **Branch coverage caveat:** COLLAPSE / TRADE / MIGRATION / SETTLEMENT / PROSPERITY-specific branches
  are **NOT EXERCISED** — their tendency thresholds are unreachable in a HEALTHY region. Scope caveat,
  not a blocker.
- **Observability note (class E, minor):** the ecological-stress branch sets `changed=true` on
  `navigation.stop()` unconditionally (can report SUCCESS with no externally visible movement change).
  **Region census side-note:** the region-level `animals` counter did **not** include the villagers
  (`animals=0` with 2 present); placing/removing them caused no region disturbance. No anomaly, no
  exception, no block change.

**Verdict (Batch 3h):** `village` is **PASS** — trigger occurred and observable live output was produced.

---

## Batch 3i — S3-J individual actuator coverage: `particle_visual` (2026-12-05, ~20:05)

Report: `EXPERIMENTS/S3-J_particle_visual.md`. Seventh of eight actuators to receive individual
coverage; **no config gate** (always active — unlike `weather`, which is hard-skipped in dispatch).
This batch made **no world mutation and no fixtures** — a read-only census of live telemetry.

- **Dispatch (PASS, TELEMETRY CORROBORATED):** **1,261,105** `"actuator":"particle_visual"`
  invocation records this session, **every one `SUCCESS`**, **0 `THRESHOLD_NOT_MET`**.
- **Trigger proven (PASS):** the mod emits `interpretation_snapshot` (every 20 ticks/chunk)
  carrying the derived semantics. For the player chunk (189,186): `ecologicalStress` 0.656 > 0.55
  (SMOKE), `prosperityPotential` 0.530 > 0.50 (HAPPY_VILLAGER), `recoveryState` 0.779 > 0.55
  (COMPOSTER) → **3/5 branches qualify** → SUCCESS, consistent with the logged outcome.
  `corridorStrength` 0.0 (no CLOUD), `collapseTendency` 0.355 (no ASH).
- **Server-side output (PASS):** SUCCESS is returned only when ≥1 branch spawned on a loaded chunk
  (a throw would log `FAILED`, of which there are none) ⇒ `world.spawnParticles` was invoked.
- **World-wide branch reachability** (328,848 snapshots): COMPOSTER **100 %**, HAPPY 80.0 %,
  SMOKE 62.4 %, CLOUD **1**, ASH **0**.
- **Rendered visual (NOT VERIFIED, class E):** particles are S2C packets with no instrumented
  readback (no log/telemetry/RCON surface).
- **Negative control NOT AVAILABLE (semantic, class F — reported):** `recoveryState` floors at ~0.40
  from the `(1 − M/(M+1))·0.40` term and adds `capacity·0.35` with capacity saturating to ~1.0, so it
  is ≈0.75 in essentially every chunk → COMPOSTER fires universally → the actuator is SUCCESS on every
  invocation and `THRESHOLD_NOT_MET` is unreachable in this world. No equations/thresholds changed.
- **Cross-reference (feeds `weather` coverage):** `FieldActuatorRegistry.actuateAll` `continue`s the
  `"weather"` actuator; `WeatherActuator` is otherwise referenced only by its registration and tests
  → the `weather` actuator emits **zero** live invocations.

**Verdict (Batch 3i):** `particle_visual` is **PARTIAL PASS** — trigger occurred and the server-side
spawn action was produced on every dispatched chunk; the rendered visual is not independently
instrumented and the negative control is unreachable.

---

## Batch 3j — S3-K individual actuator coverage: `weather` (2026-12-05, ~20:30)

Report: `EXPERIMENTS/S3-K_weather.md`. Eighth and final registered actuator to receive individual
coverage. `weather` = world-level weather authority (thin per-chunk adapter → deliberately inert).
This batch made **no world mutation and no fixture** — a read-only census of live telemetry + source
inspection + offline `level.dat` decompression.

- **Registration (PASS):** `FieldActuatorRegistry.initialize()` registers `new WeatherActuator()`
  (8/8); the unit contract asserts it stays registered with `actuate == NO_CHANGE`.
- **Per-chunk coverage (BLOCKED — A14):** `actuateAll` hard-`continue`s `"weather"` before `actuate()`
  ([FieldActuatorRegistry.java L33-L36](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L33-L36));
  `WeatherActuator.actuate()` is itself a deliberate `NO_CHANGE` no-op
  ([WeatherActuator.java L12-L16](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/WeatherActuator.java#L12-L16)).
  Live telemetry: **0** `"actuator":"weather"` invocations, and `weather` as a substring appears
  nowhere in the 4.8 GB live file (control: 11,714,605 `actuator_invocation` matches). Per-chunk
  individual coverage is therefore **not reachable as shipped**.
- **World-level authority (runs live; effect INCONCLUSIVE):** `RegionalWeatherCoordinator.applyWorldWeather`
  **is** invoked live ([TensionServerTick L454](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L454)/[L481](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L481)).
  From live `interpretation_snapshot` telemetry (420,888 snapshots): meanStress **0.594** > 0.38,
  meanStability **0.590** with **max 0.665 < 0.72 (100 % below)**, meanEvidence ≈1.0 → `decide()`
  resolves to **`RAIN` on ~every tick** (thunder needs meanStress > 0.62 — not met). But the world is
  **already raining** (`world_run1_s3b/level.dat raining=1`; the fresh pre-run baseline also `=1`), and
  `applyDecision` actuates/logs only on an actual flag flip (documented AC-7) → **0**
  `weather_regional`/`START_RAIN`/`STOP_RAIN` records anywhere. The rain candidate effect is thus
  already present and no transition ever fires, so the coordinator's causal contribution is **not
  isolable from telemetry**.
- **Observability (class E):** no weather query command; `execute if predicate
  minecraft:{clear_weather,raining,thundering}` is inert (returns empty like a bogus predicate).
  Weather state is only recoverable from `level.dat`.
- **New occurrence A15 (class E/F, owner question):** the run world is in a *persistent rain* state
  with `0` UTD weather transitions, while UTD decides `RAIN` on ~every tick. The baseline was already
  raining, so UTD did not originate it; whether UTD *sustains/pins* it (by never choosing `CLEAR`) is
  not decidable from telemetry. **A11 refinement:** the earlier "`ecologicalStress` stayed 0" was the
  *region-level* `stress`; the *chunk* `semantics.ecologicalStress` is ≈0.59 world-wide — the coupling
  input is not inert, the already-raining world is why no transition appears.

**Verdict (Batch 3j):** `weather` is **BLOCKED (per-chunk coverage not reachable as shipped — A14) /
INCONCLUSIVE (world-level authority runs but its effect is not isolable)**; registration PASSES.

---

## Batch 4 — Stage 5 companion integrations and public API (2026-12-05, ~20:54 → ~22:30)

Client-present live session. The three "spec" companion mods (JustQuests, Scriptor, Jade), the
optional-dependency matrix and the substrate-source registry gate were covered. Reports live in
`EXPERIMENTS/S5-*.md`, raw evidence in `RAW/S5/`.

**Verdicts: S5-A PASS · S5-B PASS · S5-C PASS · S5-D PASS (reduced subset) · S5-H PASS.**
S5-E/S5-F **BLOCKED** (A13); S5-G **BLOCKED** (needs a diagnostic-listener rebuild).

- **S5-A JustQuests — PASS.** All four `utdmod:*` objective types (`region_state`,
  `substrate_condition`, `succession_stage`, `discover_region`) evaluated positive **and** negative;
  completion → `justquests:command` reward → `/utdquest actuate 0.30` → bounded substrate change
  (`A 0.000000 → 0.003033`, source `utdmod:justquests_reward`); a duplicate completion did **not**
  re-fire. See `EXPERIMENTS/S5-A_justquests.md`.
- **S5-B Scriptor — PASS.** 4 words registered (`infuse_region`, `tension_response`, `regional`,
  `region_target`); all executed live (infuse `A → 0.040524`; `tension_response` scales ~6× with
  tension; `regional` fizzles on a no-region chunk; `region_target` a graceful no-op without a
  region). The 5-tick rate limit is proven on the shared gate; `CHUNK_UNLOADED`/`UNREGISTERED_SOURCE`
  are source+unit verified only. See `EXPERIMENTS/S5-B_scriptor.md`.
- **S5-C Jade — PASS.** Every tooltip field traced DTO→codec→model and matched to an independent
  `utdserver chunkinfo/coupling/regions` ground truth on a GROWING (11) and a DORMANT (12) region;
  absent state is labelled (`unavailable`/`chunk not loaded`/`uninitialized`/`none`), never a
  fabricated zero. L1: on-screen pixels not captured. See `EXPERIMENTS/S5-C_jade.md`.
- **S5-D Optional-dependency matrix — PASS (reduced subset C1/C5/C6/C7/C8).** The dedicated server
  was stopped and restarted once per config (never hot-swapped; server-only, no physical client):
  UTD boots and its ecology tick runs with any/all companions removed (`Loading` 43/47/46/47 vs
  baseline 48; every config reaches `Done`; no crash); each held-out companion's integration line is
  **absent** (gated, not eagerly referenced). **C6 provides the live proof of S5-C's "server starts
  cleanly without Jade".** C2/C3/C4 **NOT EXERCISED** (owner reduced-subset decision). Baseline
  restored afterwards (server + client relaunched). See `EXPERIMENTS/S5-D_optional_dependency.md`.
- **S5-H SubstrateSourceRegistry — PASS.** The 5-tick per-source/per-chunk rate limit is enforced
  live (accept → `RATE_LIMITED` with the exact reject detail → accept after the window);
  `UNREGISTERED_SOURCE` is source+unit verified. See `EXPERIMENTS/S5-H_registry.md`.

**Blocked:** S5-E/S5-F (mob conditioning output) — the shipped JAR has `mob_conditioning_enabled=false`
with no live toggle (A13); S5-G (event-system live delivery) — all four event types are wired
(`SUCCESSION_CHANGED`, `SUBSTRATE_DISTURBED`, `ACTUATOR_EXECUTED`, `REGION_*`) but a live subscriber
needs a diagnostic-listener build (source change + redeploy, separate approval).

**New occurrence (class E, owner question — A16):** after the S5-D restarts, only region identities
{1,2} were restored from NBT; identities 11/12 present in the pre-stop live list did not reload
(region-persistence reload observation; independent of optional dependencies and of the S5-D
criteria). Logged to the occurrence census.

---

## Interim verdicts (batch-scoped, not global)
- **Engineering validation:** persistence + dormant processing + resource-regeneration sound for
  the exercised region; **but** an inter-actuator design conflict (A12) produces bounded surface toggling.
- **Live runtime validation:** real Minecraft shows persistence, dormant evolution and actuator output
  (4/8 actuators observed firing under combined load); `mob_behavior` is dispatched (~1.10 M
  invocations) but inert by its off-by-default switch (A13); **`village` now PASSES on explicit
  trigger + live output** (957 `SUCCESS`, breeding-age regulation observed); **`particle_visual` is
  PARTIAL PASS** (1.26 M `SUCCESS` invocations, trigger proven by semantics; rendered visual
  unobservable and the negative control unreachable — COMPOSTER fires universally); **`weather` is
  BLOCKED/INCONCLUSIVE** (registered and its world-level authority runs live and decides RAIN ~every
  tick, but the per-chunk path is hard-skipped — 0 invocations, A14 — and the world is already raining
  so 0 transitions are logged and the effect is not isolable); scheduler/epoch
  lifecycle is unobservable live; the stage-advance surface treatment remains unreachable (A9).
- **Companion integration:** all three optional companions integrate live without crash —
  **JustQuests PASS (S5-A)**, **Scriptor PASS (S5-B)**, **Jade PASS (S5-C)**; the optional-dependency
  matrix **PASS (S5-D, reduced subset)** and the source-registry gate **PASS (S5-H)**. Only the
  mob-conditioning output (S5-E/F, A13) and event delivery (S5-G, needs a rebuild) remain blocked.
- **Demonstration readiness:** **NOT ready** — mandatory criteria failed/unexercised (S3-B/S3-C
  FAIL, A9); `mob_behavior` conditioning is off in the shipped artifact; Stage 6 is unexercised.

Continue from `RESUME_CHECKPOINT.md`.

---

## ADDENDUM — 2026-12-06 — PASS FREEZE AND CAMPAIGN RECONCILIATION (additive)

The interim verdicts above are unchanged. A controlled campaign-evidence freeze has been taken:
**19** experiments are frozen PASS (S1-A/B/C/D, S2-A/B/C/D/E, S3-A/D/E/I, S4-C, S5-A/B/C/D/H);
**3** FAILs are preserved (S3-B, S3-C, S3-G); the remainder are PARTIAL (6), INCONCLUSIVE (2),
BLOCKED (4) and NOT EXERCISED (6). No verdict was upgraded and no historical report was rewritten.
The reconciled matrix, scope limitations and the Category-A/Category-B split are in
`analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/`. The next phase executes only the outstanding
**independent** experiments; the known failures are deferred to consolidated defect resolution.
The exhaustive repository/evidence provenance and the 16-item reconciliation record are in
`analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/RECONCILIATION_REPORT.md`.
