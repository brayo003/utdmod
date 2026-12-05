# WHOLE-RUN OCCURRENCE CENSUS — client-driven session (2026-12-05, 15:36 → ~16:00)

**World:** `world_run1_s3b` (seed `20261205`), overworld · **Build:** `utdmod-1.4.0-road-ecology`
**Player:** `AWEAgent` (client `runtime/client_utd`, Baritone 1.10.4, utdmod 1.4.0-road-ecology)
**Server cmd id:** 511565 · **Client pid:** 517197 · **whole-run capture pid:** 938710 (restarted 18:11)
**Governing brief:** `check.txt` §10/§12 · **Player protocol:** `gameplay_protocol.md`

> Purpose: this is the *unfiltered occurrence census* requested by the owner — **every** event
> category observed in the run (expected **and** unexpected), not a curated subset. Evidence-class
> labels follow the project standard: `LIVE OBSERVED` · `TELEMETRY CORROBORATED` · `UNIT TESTED`
> · `NOT VERIFIED`. Failure classes follow `check.txt` §10 (A–H).

---

## 1. What was done in this run (actions taken)

1. Read `gameplay_protocol.md` (player-side expectations) — done.
2. Investigated the crystallization-at-spawn question (see §5).
3. Ran the **first successful client-driven Baritone intervention** (`utd-2-movement`).
4. Ran an **S4-A walk-away unload probe** at the original site (see §6.1).
5. Captured whole-run state every 30 s (`RAW/live_snapshots.txt`).
6. **Continuation (fresh-site session):** relocated the player to an undisturbed `forest` biome at
   **(3000,3000)** — >2900 blocks from world spawn — re-applied the §10.3 setup, re-ran the S4-A
   unload cycle (**PASS**, §6.2), and ran the decisive A5 mining test with a reachable target
   (`utd-3-mining`, **COMPLETED**, §7).

---

## 2. Event census by stream (as captured ~16:00 Africa/Nairobi)

### 2.1 Server log (`logs/fullrun_server.log`) — tag counts

| tag | count | meaning |
|---|---|---|
| `[STDOUT]` | 8416 | mod/generic stdout |
| `[RESEARCH_OBSERVER]` | 2376 | interpretation-layer narration |
| `[FIELD]` | 1306 | 20-tick field summary (`tick= GlobalT= Regions= StormChunks= …`) |
| `[EVENT_EFFECT]` | 1009 | per-event effect block (tension delta) |
| `[TRACE]` / `[TENSION_TRACE]` | 1008 / 1008 | event-sourced disturbance trace |
| `[REGION]` | 439 | per-200-tick region summary |
| `[REGION_RECOVERING]` | 362 | recovery narration |
| `[REGIONS]` | 323 | region table |
| `[UTD-PERF]` | 53 | scheduler + actuator perf counters |
| `[UTD ORE DEPOSIT]` | 44→92 (growing) | **crystallization** log lines |
| `[UTD-REGION]` | 71 | RCON region query output |
| `[UTD-CHUNK]` | 13 | RCON chunk query output |
| `[UTD-PERSIST]` | 5 | atomic save events |
| `[STORM]` | 1 | **only** in the startup DIAG listing (capability note, not an event) |
| `[REGION_CREATED]` | 1 | region 2 birth |
| `[PLAYER_ENTER_REGION]` / `[PLAYER_EXIT_REGION]` | 2 / 1 | player region transitions |

### 2.2 `[TRACE]` event sources (event-sourced disturbance)

| source | detail | count |
|---|---|---|
| `MOVEMENT` | `walk` | 656 |
| `COMBAT` | `player_damage:inWall:amt=1.0`, `player_death:inWall` | 248 |
| `MINING` | `minecraft:grass_block` / `dirt` / `stone` (block break) | 72 |
| `DEEP_MINING` | `deep_layer_y<20` | 30 |
| `EXPLORATION` | `chunk_discovery` | 2 |

### 2.3 Causal-mutation telemetry (`utd_logs/causal_mutations/cmt-1796474193216/mutations.jsonl`)

| event / category | count | sample `prev → result` |
|---|---|---|
| `policy_evaluation` | 28148 | `regionState=DORMANT` (28303); `selectedPolicy` RECOVERY 23271 / GROWING 5032 |
| `causal_mutation: COVER_PLACEMENT` | 468 | `air → fern`(194) / `short_grass`(178) / `dandelion`(34) / `poppy`(30) / `moss_carpet`(20) / `oxeye_daisy`(7) / `cornflower`(6) |
| `causal_mutation: ORE_PLACEMENT` | 150 | `deepslate → emerald_ore` (region 1) |
| `causal_mutation: ROAD_WEAR` | 122 | `grass_block → dirt` |
| `causal_mutation: GROUND_RESTORATION` | 109 | `dirt → grass_block` |
| `causal_mutation: MINING_PERTURBATION` | 72 | `grass_block → (removed)` |
| `causal_mutation: FRONTIER_MARKER` | 24 | `air → torch` |
| `disturbance_recorded` | 62 | — |

### 2.4 Client stdout (`RAW/fullrun_client_stdout.log`)

- Mods: baritone 1.10.4, utdmod 1.4.0-road-ecology, jade, justquests, scriptor, architectury.
- **Entity renderers registered (no NPE):** `[UTDMod] Registered entity renderers: tension_wraith, tension_serpent (with wraith model layer)` — the historical renderer NPE is **fixed** in this build.
- Region presentation client side: `[REGION_PRESENTATION] id=1 … transition=0.00`, `[REGION_PRESENTATION] id=2 … transition=1.00`, plus `[REGION_PRESENTATION_EXIT]`.
- Baritone pathfinding: `181632 movements considered`, `16093 nodes/s`, `Path goes for 33.55 blocks`; later `2151424 movements considered`, `24441 nodes/s`, `Path goes for 55.0 blocks`.
- **Player death:** `AWEAgent suffocated in a wall` (15:46:02) + `[Baritone] Death position saved.`
- Advancements climbed 29→39→40→50; **`[Stone Age]`** earned 15:53:47 (confirms the player mined stone with a pickaxe).

---

## 3. Expected occurrences (by design) — all CONFIRMED

| mechanism | observed | evidence |
|---|---|---|
| Region creation on discovery | `[REGION_CREATED] id=2 chunks=1` → grew to 5 | LIVE OBSERVED |
| Succession / recovery | `visual_restored=112`, `visual_regrown=477`, ground/vegetation scores moving | TELEMETRY CORROBORATED |
| Cover placement (vegetation) | 468 COVER_PLACEMENT, all `air → plant` | TELEMETRY CORROBORATED |
| Ground restoration | 109 `dirt → grass_block` | TELEMETRY CORROBORATED |
| Road wear | 122 `grass_block → dirt` | TELEMETRY CORROBORATED |
| Ore crystallization | 92 `[UTD ORE DEPOSIT]`, ore ladder respected (see §5) | LIVE OBSERVED |
| Frontier markers | 24 `air → torch` | TELEMETRY CORROBORATED |
| Policy evaluation | 28148, all `DORMANT`, RECOVERY/GROWING | TELEMETRY CORROBORATED |

**No invalid overlay corruption this session:** `visual_dead_bush=0`, `visual_scars=0`,
`dry_bush|dead_bush` grep in server log = **0**. The owner's hypothetical "dry bush on stone"
corruption did **not** reproduce in this run.

---

## 4. UNEXPECTED / ANOMALOUS occurrences (the important part)

| # | occurrence | severity | evidence | class |
|---|---|---|---|---|
| A1 | **Player suffocation death `player_death:inWall`** — player embedded in solid blocks; death classified as `source=COMBAT` | HIGH (run-halting) | server log + client `[Baritone] Death position saved` | LIVE OBSERVED · class G/F |
| A2 | **All trace `before==after`** yet `delta≠0` — every `[TRACE]`/`[TENSION_TRACE]`/`[EVENT_EFFECT]` line prints identical before/after (e.g. `delta=0.00300 before=0.15368 after=0.15368`) | MEDIUM (observability) | 1008 lines | TELEMETRY CORROBORATED · class E |
| A3 | **Region chunks never unload near spawn** — chunk (−19,19) stays loaded with the player 6000 blocks away; a *far* chunk (6000,−6000) unloads normally. **RESOLVED** — cause = vanilla spawn-chunk retain radius; at the fresh forest site (3000,3000) the target chunk **does** unload (see §6, `RAW/s4a2_new_site.txt`) | HIGH (confounds S4-A) → resolved | `RAW/s4a_unload_cycle.txt`, `RAW/s4a2_new_site.txt` | LIVE OBSERVED · class F/G |
| A4 | **Baritone movement mined 72 block breaks** — the "movement, no mining" protocol actually broke `grass_block`/`dirt`/`stone` (source=MINING=72; region 2 `mined=72`) | MEDIUM (protocol purity) | TRACE + region history | TELEMETRY CORROBORATED · class F |
| A5 | **Baritone mining intervention fails** — `utd-2-mining` 100×`dark_oak_log`: `blocks_removed=0`, `affected_chunks=[]`, `verified=false`, timed out (3600 t). **RESOLVED — NOT a code defect**: the target `dark_oak_log` was unreachable (the pre-positioning teleport landed the player inside solid rock → suffocation death A1, then the player was moved to a plains biome with no dark oak). A repeat at the fresh forest with a reachable target `minecraft:oak_log` **succeeded** (`utd-3-mining`: `blocks_removed=16/16`, `verified=true`, `[Baritone] Have 16 valid items`) — see §7 | HIGH (blocks S3-B/C) → resolved | harness reports | LIVE OBSERVED · **class G (harness/target selection), not B** |
| A6 | **`player_damage:inWall:amt=1.0`×~240** before death — suffocation ticks | — | TRACE | TELEMETRY CORROBORATED |
| A7 | **Threshold-granularity mismatch (S3-D)** — chunk-level `TRAVERSAL_WEAR_THRESHOLD=31.0` (sum of 16 cells) grants *eligibility* but produces no wear; material placement is gated per-cell by `STAGE1=20.0` (→DIRT) and `STAGE2=40.0` (→DIRT_PATH). Live proof: chunk sum 32.491 (`eligible=true`) with peak cell 14.182 → every evaluation `NO_VALID_SURFACE`, 0 blocks worn. DIRT_PATH only appeared once a cell crossed 40 | MEDIUM (doc/semantic) | `semantic.jsonl` grass_wear + `[UTD-CHUNK-SPATIAL]` | TELEMETRY CORROBORATED · class F |
| A8 | **Research agent ends every movement pass at Y=0.0** — `pos=[3120.5d, 0.0d, 2992.5d]`, HP always 20.0f (descends to y=0 at the east end of the route). No effect on wear (traffic is X/Z; surface resolved at Y=78), recorded as a standing observation | LOW (observability) | `RAW/s3d_wear_loop.txt` | LIVE OBSERVED · class E |
| A9 | **Surface treatment unreachable at HEALTHY (S3-C core).** 8 registered tree-cuts (`localDisturbance=5.773`, target ΔA=+0.0123) did **not** advance the target chunk off `state=GROWING / stage=HEALTHY / degradation=0.0000`. Source gates treatment on `severity >= 1` (`status=Math.max(policySeverity, effectiveStage.index())`); at `severity=0` the growing route runs and no GRAVEL/COARSE_DIRT swap occurs. Reproduces the S3-B stage-advance blocker at the **lowest** severity level | HIGH (semantic, blocks S3-B/C) | surface census + `[UTD-CHUNK-ECO]` + source | LIVE OBSERVED · class **F** |
| A10 | **MINING arm could not execute (buried target).** `utd-19` mine 16×`minecraft:stone` @ (189,186) ran the full 3600-tick intervention with `blocks_mined=0` (`transport_state=RUNNING`, `intervention timed out`); `localDisturbance` stayed 0.000. Surface `stone` at a forest site is deep/buried → Baritone blacklists unreachable targets. A MINING arm must target **surface-exposed** stone/ore | MEDIUM (harness precondition) | harness `report.md` | LIVE OBSERVED · class **D** |
| A11 | **Weather coupling never armed (S3-F).** Regional + chunk `ecologicalStress=0` throughout despite substantial earlier disturbance (8 tree-cuts, traversal wear); `StormChunks=0`; **0** `weather_regional`/`START_RAIN`/`STOP_RAIN` events in any server log. Rain needs `meanStress>0.38`, thunder `>0.62` — never approached. **Observability:** `execute if predicate minecraft:{clear_weather,raining,thundering}` → `Unknown predicate`, so the whole-run capture weather probe was inert | MEDIUM (semantic + observability) | `utdserver ecology`/`chunkinfo`, `[FIELD]`, log grep | LIVE OBSERVED · class **H/E** |
| A12 | **Inter-actuator surface-column oscillation (S3-G headline).** In the 5000-tick S3-G zone, **40 positions** were mutated by *both* `GROUND_RESTORATION` (`dirt→grass_block`, recovery) and `ROAD_WEAR` (`grass_block→dirt`, road). Position (3070,66,2994) flipped **9×**: restored at t=815503, worn back at t=815535, restored t=818047, worn back **8 ticks later** t=818055. The two actuators have opposed intents on the same column with no arbitration. Bounded (cooldown-limited, no runaway) but a genuine toggle loop → violates S3-G's "no block toggling" criterion | MEDIUM (design/semantic) | `causal_mutations/cmt-1796474193216/mutations.jsonl` (367 in-window records, 162 positions) | TELEMETRY CORROBORATED · class **F** |
| A13 | **`mob_behavior` conditioning output unreachable in the shipped artifact (S3-H).** The actuator is registered and dispatched (**1,098,505** live `NO_CHANGE` invocations this session) but its master switch `mob_conditioning_enabled` is **false** in the deployed JAR's classpath config, with **no external override and no live toggle**. The disabled default is safe (summoned cow/zombie/skeleton carry **no UTD modifiers**), but the enabled conditioning output (modifier apply/remove, S5-E/S5-F) **cannot be exercised** without a config flip + rebuild — a source/artifact change outside evidence-collection authorization | LOW (harness/config gate) | `RAW/s3h_mob_behavior.txt`; `experiment.jsonl` dispatch records | LIVE OBSERVED · class **G** |

*S3-G secondary observation (class E):* the in-window wool counter reported `3/9` per platform via rapid RCON polling while direct per-position inspection found **18/18 intact** — an RCON response artifact, not block loss.

---

## 5. The crystallization question ("we only cut trees")

**Finding: crystallization is by-design and is NOT caused directly by cutting trees.**

Source of truth — [ResourceRegenerationActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ResourceRegenerationActuator.java#L48-L86):
- Gate: `ORE_DEPOSIT_THRESHOLD = 0.05`; eligible iff `miningPotential > 0.05` (the old
  `CONTINUE_MINING` intent bypass was **removed**).
- `miningPotential = depth*0.35 + memory*0.40 + activation*0.25`.
- Ore ladder by potential: ≥0.35 diamond · ≥0.25 emerald · ≥0.18 gold · ≥0.11 lapis · else iron.
- Target Y and vein size scale from the threshold (0.05) up to saturation (0.42).

Live evidence:
- Region 1 (`[REGIONS]`) carried `meanDepth=0.2572 meanMem=0.5698` →
  `0.2572*0.35 + 0.5698*0.40 ≈ 0.318` ≈ the observed emerald deposits at `potential≈0.31–0.33`.
- This memory/depth is the **accumulated substrate memory of the earlier tree-mining** (region 1
  history `mined=100`, age ≈29000), i.e. tree-cutting feeds the `MINING` disturbance source, which
  raises `memory` and `depth`; once the *accumulated* potential clears 0.05 (and the ore ladder
  tier), ore is precipitated. It is an indirect, accumulative, intended consequence.
- Fresh region 2 (low memory) crystallized the **low tiers**: `iron_ore` (~44) and `lapis_ore`
  (~37) at `potential 0.098–0.122`, while region 1 produced `emerald_ore` at `potential≈0.31` —
  exactly the ladder order. `potential` range logged this session: **0.0500 → 0.3285**.
- Cooldown: 600 ticks/chunk; only natural `STONE`/`DEEPSLATE` hosts replaced.

**Reconciliation flag (open, for owner):** project memory records the gate as
`miningPotential > 0.45`, but the current tree's authoritative constant is **0.05**. The observed
deposits (0.10–0.33) are consistent with **0.05** and inconsistent with 0.45. The deployed JAR
provenance is `jar=c62004a8…;complete=false;verified=false`, so source≠JAR is not excluded. This
resolves the earlier S3-E "open question" in favour of the 0.05 gate, pending JAR provenance check.

---

## 6. S4-A walk-away unload cycle

### 6.1 Original site — INCONCLUSIVE (environment confound)

Procedure (`RAW/s4a_unload_cycle.txt`): teleport player far → probe chunk-load → return.

- Control: far chunk (6000,−6000) **does** unload when the player leaves → server unloading works.
- Target: chunk (−19,19) stays **loaded** with the player 6000 blocks away.
- **Cause:** world spawn was set to `−337,68,305` (chunk −22,19); (−19,19) lies within the
  vanilla **spawn-chunk retain radius**, so it is permanently loaded. `forceload query` = none;
  the mod adds no chunk tickets (grep confirmed).

### 6.2 Fresh forest site (3000,3000) — **PASS** (`RAW/s4a2_new_site.txt`)

Relocated the player to an undisturbed `forest` biome at (3000,3000) — **>2900 blocks from world
spawn**, far outside the spawn-retain radius. Re-ran the cycle with the same `execute if loaded`
detector:

| step | probe | result |
|---|---|---|
| PROBE-1 | chunk (187,187) = (3000,60,3000) while player at (3000,79,3000) | **loaded = True** |
| walk-away | `tp AWEAgent 3400 90 3400` (~400 blocks ≈ 25 chunks) | — |
| PROBE-2 | chunk (187,187) after walk-away | **loaded = False → UNLOADED** |
| PROBE-2b | far chunk (3400,60,3400) now | loaded = True |
| return | `tp AWEAgent 3000 90 3000` | — |
| PROBE-3 | chunk (187,187) after return | **loaded = True → RELOADED** |

`forceload query` = "No force loaded chunks". This is a genuine load → unload → reload cycle at a
region-independent chunk: **S4-A (walk-away unload persistence) now PASSES**.
Note: S4-C (save/reload persistence) had already PASSED, so this closes the unload gap.

### 6.3 Region persistence across the S5-D restart matrix — observation (A16, class E)

During the S5-D optional-dependency matrix the server was restarted once per config (graceful
`save-all` + `stop`, never hot-swapped). After each restart `utdserver regions` restored only
**region identities {1, 2}** from NBT; the identities **11 and 12** that were present in the pre-stop
live list did **not** reload. On rejoin the player reported `region identity=1` at the forest site.

This is a *region-persistence reload observation* — independent of optional dependencies and of the
S5-D criteria — and is distinct from S4-B/S4-C (which proved round-trip persistence for region
identity=1 only). Recorded as an owner question: whether the later region identities are
session-ephemeral by design or a persistence gap is **not** decided by this datapoint. Raw:
`RAW/S5/s5d_dependency_matrix.txt`; report `EXPERIMENTS/S5-D_optional_dependency.md` (L2).

---

## 7. Harness experiment results (client-linked Baritone)

| id | protocol | result | notes |
|---|---|---|---|
| `utd-2-movement` | MOVEMENT 3 waypoints | **COMPLETED** | Baritone `available=true`, transport COMPLETED; 6865 observations; recovery residual ~3.6e-4 |
| `utd-1-movement` | MOVEMENT 3 waypoints | FAILED | "no valid baseline telemetry" — observed chunks had no substrate state |
| `utd-3-mining` | MINING 16×`oak_log` (fresh forest 187,187) | **COMPLETED** | `blocks_removed=16/16`, `verified=true`, `affected_chunks=[187,187]`; `[Baritone] Have 16 valid items`; target ΔA=0.0201, 4 neighbours ΔA=0.0146 (clean spatial diffusion) |
| `utd-2-mining` | MINING 100×`dark_oak_log` | FAILED | `blocks_removed=0`, timed out (see A5 — unreachable target) |
| `utd-1-mining` | MINING | FAILED | (prior session) |
| `utd-4…7-movement` | MOVEMENT 8 waypoints | FAILED/CANCELLED | "no valid baseline telemetry" — target chunk (195,187) had **no substrate state**; fixed by preconditioning (teleport into the target chunk to initialize it) |
| `utd-8…17-movement` | MOVEMENT 8 waypoints ×10 | **COMPLETED** | the S3-D terrain-wear series (see §7a) |

Movement detail (utd-2-movement): target (−19,19) peak activation Δ≈0.129; neighbor
(−20,19) peaked **higher** at Δ≈0.360 — a spatial anomaly worth follow-up. Control comparison
suppressed (`INCOMPLETE_MISSING_CONTROL`: the MOVEMENT protocol configures no control chunks).

Mining detail (utd-3-mining): mining 16 oak logs at the fresh forest **created Region 3**
(`identity=3 chunks=1 trees=3 mined=15`, now `regionalIdentity=3` on chunk 187,187) — a complete
forest-treatment → region-birth → ecological-response cycle at an undisturbed site.
Raw reports: `RAW/harness/utd-{1,2}-movement`, `RAW/harness/utd-{1,2}-mining`, `RAW/harness/utd-3-mining`.

---

## 7a. S3-D terrain wear — full result (`EXPERIMENTS/S3-D_terrain_wear.md`)

Ten completed movement passes (`utd-8…17`) on route chunks 187→195 from start chunk (188,187),
teleporting back to origin (3000.5,79,3000.5) each pass:

- chunk (187,187) exposure **24.470 → 95.621**; peak cell **14.182 → 42.536**.
- **Wear placed and spatially correct:** 146 `WEAR_SUCCEEDED`; 11 worn columns at (187,187);
  direct block check = **7 `dirt_path` + 4 `dirt`** (mixed `ESTABLISHED_TRAIL`). Wear spans
  chunks 188–193 following the walked corridor; chunks 194–195 unworn (cells below STAGE1).
- **Control route clean:** `(187,179)`, `(187,195)`, `(180,187)` have **zero** `grass_wear` records.
- **Persistence:** exposure 95.621 and the `dirt_path` blocks survived an unload→reload cycle.
- `localDisturbance` tracked the walking (0 → 72.6); region 3 state DORMANT → GROWING.
- **Verdict: PASS** (all four acceptance criteria met).

---

## 7b. S3-C mining-vs-forestry — full result (`EXPERIMENTS/S3-C_mining_vs_forestry.md`)

Two adjacent chunks in the fresh forest (region identity=10, `state=GROWING`) were preconditioned
and treated:

| arm | experiment | target | result | blocks | target ΔA | localDisturbance |
|---|---|---|---|---|---|---|
| FORESTRY | `utd-18-mining` oak_log×24 | (188,186) | **FAILED** (8/24) | 8 | +0.0123 | 5.773 |
| MINING | `utd-19-mining` stone×16 | (189,186) | **FAILED** (timed out) | 0 | +3.5e-5 | 0.000 |

- **Surface census (LIVE OBSERVED, `execute if block`):** both chunks **238 `grass_block`**,
  **0 gravel, 0 coarse_dirt** — the required GRAVEL/COARSE_DIRT surfaces are absent and the two
  areas are **not** distinguishable. **Verdict: FAIL** (§7 S3-C acceptance not met).
- The forestry arm's disturbance **did** propagate to the 4-ring neighbours (ΔA 0.0068–0.0075),
  but both chunks stayed `stage=HEALTHY / degradation=0.0000`.
- **A9/A10** are the two root causes (semantic severity gate; buried-target reachability). See §4.
- Observability: `utd-18` = 755 invalid observations, `utd-19` = 2886, all
  `no substrate state at chunk` — the default control chunk (`target+(4,0)`) had no substrate state
  → `comparison_valid=false`.

---

## 7c. S3-G combined actuator interference — full result (`EXPERIMENTS/S3-G_actuator_interference.md`)

5000-tick zone in chunk `(189,186)` (region identity=10, `GROWING`) with two 3×3 `red_wool` test
structures (surface `y=90`, depth `y=-14`) and a 200-block synthetic mining disturbance
(`utdserver mineat 189 186 "minecraft:stone" 200`). Window `t0=815170 → t_end=820184`.

- **Substrate:** `A` 0.0086→0.000001 (decay), `S` 0.00016→0.0059 (recovery), `M`≈0.478 stable,
  `stage=HEALTHY`, `stress=0` — no stage advance (consistent with A9).
- **367 `causal_mutation` records / 162 positions:** ROAD_WEAR 230 · GROUND_RESTORATION 52 ·
  ORE_PLACEMENT 50 · COVER_PLACEMENT 25 · FRONTIER_MARKER 10.
  **4 of 8 registered actuators fired** (resource_regen, grass_wear, ecological_veg, settlement) +
  the ground-recovery path; `mob_behavior`/`village`/`weather`/`particle_visual` did not.
- **Structure safety — PASS:** all **18/18** wool blocks intact (direct `execute if block`), and
  **0** mutation records at any structure position. The `STONE`/`DEEPSLATE`-only host gate held: all
  50 deposits were `deepslate → gold_ore`, never overwriting wool/ore/fluid/player blocks.
- **Toggling — FAIL (A12):** **40 positions** oscillated between `GROUND_RESTORATION` and `ROAD_WEAR`
  (max **9** flips at (3070,66,2994)). Violates the §3 S3-G "no block toggling" criterion.
- **Exceptions — PASS:** none during the window (only 5 startup data-fixer notices at 15:36:25).
- **Verdict: FAIL** (safety half PASS; no-toggling half FAIL, class F).

---

## 7d. S3-H `mob_behavior` individual coverage — full result (`EXPERIMENTS/S3-H_mob_behavior.md`)

First of the four "still-needed" individual actuators (per check.txt §5 / Appendix A). `mob_behavior`
is General Mobs conditioning: a thin adapter ([MobBehaviorActuator](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/MobBehaviorActuator.java))
→ [MobConditioningService](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java), gated by
`MobConditioningConfig.enabled` (property `mob_conditioning_enabled`, default **false**).

- **Dispatch / reachability — PASS (LIVE OBSERVED):** **1,098,505** `actuator_invocation` records with
  `"actuator":"mob_behavior"` this session, **every one `NO_CHANGE`** → the actuator is dispatched (not
  merely registered), and with the switch off it short-circuits before any world access.
- **Disabled default — PASS (LIVE OBSERVED):** summoned one approved passive (cow) and two approved
  hostiles (zombie, skeleton) next to the player; `/data get entity … Attributes` shows **no `Modifiers`
  array** and no UTD modifier UUID on any of them (bases are exactly the vanilla values 0.20/0.23/0.25).
  Test entities removed (`kill @e[tag=utds3h]` → 3 killed).
- **Enabled conditioning output — BLOCKED (class G / A13):** the JAR's embedded config is
  `mob_conditioning_enabled=false`; there is no external override file and no live toggle. Enabling would
  require editing the resource and rebuilding/redeploying (a different artifact hash) — outside the
  current authorization. Therefore S5-E items 5–13 and all of S5-F are **NOT EXERCISED**.
- **Verdict: PARTIAL** — dispatch + safe-default PASS; enabled output BLOCKED.

---

## 7e. S3-I `village` individual coverage — full result (`EXPERIMENTS/S3-I_village.md`)

Sixth of the eight registered actuators; unlike `mob_behavior` it has **no config gate**
([VillageActuator](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java) is always active).

- **Dispatch / target-absence control — PASS (LIVE OBSERVED):** **1,142,725** run-long `village`
  `actuator_invocation` records, **every one `NO_TARGET`** (no villagers existed in any processed chunk).
- **Trigger — PASS (LIVE OBSERVED):** two villagers placed in the player's processed chunk **(189,186)**
  (region identity=10, `GROWING`/`HEALTHY`) → chunk outcome flipped to **957 `SUCCESS` / 94 `NO_TARGET`**
  (world-wide new lines `30,573 NO_TARGET / 957 SUCCESS`). Fixture removed at the end
  (`kill @e[tag=utds3i]` → 2 killed).
- **Intended live output — PASS (LIVE OBSERVED):** breeding age (`Age`) driven `6000 → 5797`
  (RECOVER `−200` + vanilla decay) `→ 0` within 30 s (prosperity `setBreedingAge(0)`). Even at Age=0,
  SUCCESS fired; by code-path elimination the only reachable change-branch at Age=0 is the
  `ecologicalStress>0.65 → navigation.stop()` brake (COLLAPSE/TRADE/MIGRATION excluded by tendency
  guards; RECOVER/SETTLEMENT/PROSPERITY gated on `getBreedingAge()>0`).
- **Branch coverage caveat:** COLLAPSE / TRADE / MIGRATION / SETTLEMENT / PROSPERITY-specific branches are
  **NOT EXERCISED** — their thresholds are unreachable in a HEALTHY region (scope caveat, not a blocker).
- **Observability nit (class E, minor):** the ecological-stress branch sets `changed=true` on
  `navigation.stop()` unconditionally, so it can report `SUCCESS` with no externally visible movement change.
- **Region census side-note (neutral, not a defect):** with two villagers present in region identity=10,
  `utdserver regions` still reported `animals=0` — the region-level `animals` counter does not include
  villagers (whether by design is unverified). Placing/removing the villagers produced **no** region
  disturbance (`state=GROWING`, `stress=0`) and no exception.
- **Verdict: PASS** — trigger occurred and observable live output was produced.

---

## 7f. S3-J `particle_visual` individual coverage — full result (`EXPERIMENTS/S3-J_particle_visual.md`)

Seventh of the eight registered actuators; **no config gate** (always active). "Particle" actuator —
this batch made **no world mutation and no fixture**; it is a read-only census of live telemetry.

- **Dispatch — PASS (TELEMETRY CORROBORATED):** **1,261,105** `"actuator":"particle_visual"`
  `actuator_invocation` records this session, **every one `SUCCESS`**, **0 `THRESHOLD_NOT_MET`**.
- **Trigger proven — PASS:** the mod emits `interpretation_snapshot` (every 20 ticks per chunk,
  [InterpretationService.java L81](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/InterpretationService.java#L81))
  carrying the derived semantics. Player chunk **(189,186)** (region identity=10, `GROWING`):
  `ecologicalStress` 0.6557 > 0.55 → **SMOKE**, `prosperityPotential` 0.5304 > 0.50 → **HAPPY_VILLAGER**,
  `recoveryState` 0.7787 > 0.55 → **COMPOSTER** → **3/5 branches qualify** → SUCCESS (matches the log);
  `corridorStrength` 0.0 → no CLOUD; `collapseTendency` 0.3549 → no ASH.
- **Server-side output — PASS:** SUCCESS is returned only when ≥1 branch spawned on a loaded chunk
  (a throw would log `FAILED`, none present) ⇒ `world.spawnParticles` was invoked.
- **Rendered visual — NOT VERIFIED (class E):** particles are server→client packets with no instrumented
  readback (no log/telemetry/RCON surface exposes particle activity).
- **World-wide branch reachability (328,848 snapshots):** COMPOSTER **100.0 %**, HAPPY 80.0 %,
  SMOKE 62.4 %, CLOUD **1** (0.0003 %), ASH **0**.
- **Negative control NOT AVAILABLE — semantic degeneracy (class F, reported not "fixed"):**
  `recoveryState = clamp01((1 − M/(M+1))·0.40 + capacity·0.35 + convergence·0.25)`. The first term
  floors at **0.40** as M→0 and `capacity` saturates to ≈1.0, so `recoveryState` ≈ **0.75 in every
  chunk** → COMPOSTER fires universally → the actuator is SUCCESS on every invocation and the
  `THRESHOLD_NOT_MET` path is unreachable in this world. No equations/thresholds changed.
- **Observability naming nit (class E, minor):** `logActuatorInvocation` stores the **outcome** in the
  field named `intent` and the primary intent in the field named `reason` — a trap for downstream parsers.
- **Two distinct "stress" quantities:** region read-out `stress=0` vs chunk `semantics.ecologicalStress=0.656`.
- **Cross-reference occurrence — `weather` hard-skipped in live dispatch:** `FieldActuatorRegistry.actuateAll`
  `continue`s the `"weather"` actuator
  ([FieldActuatorRegistry.java L33-L36](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L33-L36));
  `WeatherActuator` is otherwise referenced only by its registration and unit tests → it emits **zero**
  live invocations (feeds the pending `weather` coverage item; record **A14** in §8).
- **No anomaly / no corruption:** no world mutation, no fixture, no exception attributable to
  `particle_visual`.
- **Verdict: PARTIAL PASS** — trigger occurred and the server-side spawn action was produced on every
  dispatched chunk; the rendered visual is not independently instrumented and the negative control is
  unreachable (COMPOSTER fires universally).

---

## 7g. S3-K `weather` individual coverage — full result (`EXPERIMENTS/S3-K_weather.md`)

Eighth and final registered actuator; **no config gate** but the per-chunk path is **hard-skipped**.
This batch made **no world mutation and no fixture** — read-only telemetry census + source inspection
+ offline `level.dat` decompression.

- **Registration — PASS:** `initialize()` registers `new WeatherActuator()` (8/8).
- **Per-chunk dispatch — BLOCKED (A14):** `actuateAll` `continue`s `"weather"`
  ([FieldActuatorRegistry.java L33-L36](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L33-L36))
  and `WeatherActuator.actuate()` is a deliberate `NO_CHANGE` no-op
  ([WeatherActuator.java L12-L16](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/WeatherActuator.java#L12-L16)).
  Live telemetry: **0** `"actuator":"weather"` invocations; the substring `weather` appears nowhere
  in the 4.8 GB live file (control `actuator_invocation` = 11,714,605 matches). → per-chunk coverage
  **not reachable as shipped**.
- **World-level authority — runs live; effect INCONCLUSIVE (class E):**
  `RegionalWeatherCoordinator.applyWorldWeather` **is** invoked live
  ([TensionServerTick L454](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L454)/[L481](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L481)).
  Live aggregate semantics (420,888 `interpretation_snapshot`): meanStress **0.594** (> 0.38),
  meanStability **0.590** with **max 0.665 < 0.72 (100 % of chunks below)**, meanEvidence ≈1.0 →
  `decide()` = **`RAIN` on ~every tick** (thunder needs meanStress > 0.62 — not met).
- **0 transitions, and why:** the world is **already raining** — `world_run1_s3b/level.dat` NBT
  `raining=1` (fresh pre-run baseline also `=1`; `UTD_CAUSAL_ATTRIBUTION_002` `=0`). `applyDecision`
  logs **only on an actual flag flip** (documented AC-7) → **0** `weather_regional`/`START_RAIN`/
  `STOP_RAIN` records anywhere. The candidate effect (rain) is already present → the coordinator's
  causal contribution is **not isolable from telemetry**.
- **Observability (class E):** no weather query command; weather predicates
  (`execute if predicate minecraft:{clear_weather,raining,thundering}`) are inert. Weather state is
  only recoverable from `level.dat`.
- **A15 (class E/F, owner question):** the run world is in a *persistent rain* state with `0` UTD
  transitions while UTD decides `RAIN` ~every tick; the baseline was already raining, so UTD did not
  originate it — whether UTD *sustains* it (by never choosing `CLEAR`) is undecidable from telemetry.
- **A11 refinement (additive, not a rewrite):** the earlier "`ecologicalStress` stayed 0" was the
  *region-level* `stress` read-out; the *chunk* `semantics.ecologicalStress` is ≈0.59 world-wide, so
  the coupling input is **not** inert at the chunk level — the already-raining world is why no
  transition appears.
- **No anomaly / no corruption:** no mutation, no fixture, no exception attributable to `weather`.
- **Verdict: BLOCKED / INCONCLUSIVE** — registered and the world-level authority runs live, but
  per-chunk coverage is not reachable as shipped and the effect is not isolable from telemetry.

---

## 8. Open questions / defects for owner disposition

**Resolved this continuation (fresh-site session at 3000,3000):**
1. ~~**A5** Baritone `mineByName` removal = 0~~ → **NOT a defect.** Reachable-target mining works
   (`utd-3-mining` 16/16). The failure was an unreachable `dark_oak_log` target. → S3-B/C unblocked
   *provided* the target block exists within reach at the run site.
2. ~~**A3** Spawn retain radius confounds S4-A~~ → **resolved**; at >2900 blocks from spawn the
   target chunk unloads normally (§6.2). S4-A now PASSES.

**Still open:**
3. **A1** Terrain-embedding suffocation death — pre-positioning teleports must avoid solid rock
   (this is what knocked out the original `dark_oak_log` run).
4. **A2** Trace `before==after` off-by-one — devalues the disturbance trace as evidence (class E).
5. **A4** MOVEMENT protocol breaks blocks — "movement, no mining" invariant is violated by Baritone
   path-clearing (class F).
6. **§5 reconciliation** gate 0.05 (source) vs 0.45 (memory) — confirm deployed JAR provenance.
7. **A7** S3-D threshold-granularity mismatch — reconcile the acceptance wording
   ("DIRT_PATH after TRAVERSAL_WEAR_THRESHOLD=31.0") with the per-cell wear gate
   (`STAGE1=20.0` → DIRT, `STAGE2=40.0` → DIRT_PATH). Not a code bug; a measurement/doc mismatch.
8. **A8** Research agent ends movement passes at Y=0.0 — cause undetermined (observability only).
9. **A9** Surface treatment unreachable at HEALTHY — a single bounded player disturbance does not
   advance a GROWING chunk to `EARLY_DISTURBANCE`, so the S3-B/S3-C surface swap never runs. This
   is the campaign's central semantic defect (class F) and requires an owner decision (spec/threshold
   review); it **cannot** be closed by more evidence at this threshold.
10. **A10** MINING arm needs surface-exposed stone/ore — harness/spec precondition (class D).
11. **A11** Weather coupling inert — `ecologicalStress` stayed 0 despite disturbance, so no
    rain/thunder could be exercised; also weather predicates are unavailable for observation
    (class H/E). Reaching `RAIN_STRESS_START=0.38` needs an owner-authorised disturbance method.
12. **A12** Inter-actuator surface-column oscillation — `GROUND_RESTORATION` (dirt→grass) and
    `ROAD_WEAR` (grass→dirt) fight over the same columns (40 positions, up to 9 flips / 5000 t),
    violating S3-G's no-toggling criterion. Bounded, but needs an owner design decision on
    arbitration/precedence between recovery and road wear (class F).
13. **A13** `mob_behavior` enabled output unreachable in the shipped artifact — the master switch
    `mob_conditioning_enabled=false` (classpath config) has no live toggle; the safe default PASSES live
    but the conditioning output (S5-E/S5-F) is BLOCKED pending an owner-authorized config flip + rebuild,
    or a runtime test seam (class G).
14. **A14** `weather` actuator hard-skipped in live dispatch — `FieldActuatorRegistry.actuateAll`
    `continue`s `"weather"` and `WeatherActuator` is referenced only by its registration/tests, so it
    emits **zero** live invocations. Its individual coverage (check.txt §5) cannot be established from
    the live path as shipped; whether the skip is intentional (disruptive-weather guard) or a defect is
    an owner decision (class F/E).
15. **A15** Persistent rain with zero UTD weather transitions — the run world is raining
    (`world_run1_s3b/level.dat raining=1`; the pre-run baseline also `=1`) and UTD logs **0**
    `weather_regional`/`START_RAIN`/`STOP_RAIN` throughout, while its coordinator decides **`RAIN` on
    ~every tick** (live meanStress 0.594, stability max 0.665 < 0.72). UTD did not originate the rain
    (baseline already raining); whether it *sustains/pins* the state (by never choosing `CLEAR`) is
    **not decidable from telemetry** (a false→true re-arm would log `START_RAIN`, of which there are
    none in-window). The owner's "rain that never stops" hypothesis is **neither confirmed nor
    refuted** (class E/F, owner question). *Additive refinement of **A11**:* the earlier
    "`ecologicalStress` stayed 0" referred to the *region-level* `stress`; the *chunk*
    `semantics.ecologicalStress` is ≈0.59 world-wide, so the coupling input is not inert — the
    already-raining world is why no transition appears.
16. **A16** Region persistence reload — after the S5-D restarts only region identities {1, 2} were
    restored from NBT; identities 11/12 present in the pre-stop live list did not reload (class E,
    owner question — by-design session-ephemeral identities vs. a persistence gap; see §6.3). Does
    **not** affect any S5-D criterion; distinct from S4-B/S4-C (single-region round-trip proven).

---

## 9. Evidence index (this census)

- `RAW/live_snapshots.txt` — 30 s RCON state capture (regions/ecology/perf/pos/weather).
- `RAW/final_live_snapshot.txt` — closing regions/ecology/perf/queries.
- `RAW/s4a_unload_cycle.txt` — S4-A unload probe, original site (inconclusive).
- `RAW/s4a2_new_site.txt` — S4-A unload cycle, fresh forest site (PASS).
- `RAW/harness/utd-{1,2}-movement/{report.md,record.json}` — movement experiments.
- `RAW/harness/utd-{1,2}-mining/{report.md,record.json}` — mining experiments (pre-relocation).
- `RAW/harness/utd-3-mining/report.md` — **decisive A5 mining success** (full record.json left in
  `runtime/server/logs/utd_harness/utd-3-mining/record.json`, 4.3 MB).
- `RAW/s3d_wear_loop.txt` — S3-D traversal-exposure trajectory (10 passes).
- `RAW/s3d_wear_verify.txt` — S3-D `grass_wear` telemetry aggregate (worn columns + outcomes).
- `EXPERIMENTS/S3-D_terrain_wear.md` — S3-D report (PASS).
- `RAW/s3c_mining_forestry.txt` — S3-C intervention log (utd-18/utd-19 lifecycle + region table).
- `RAW/s3c_census_188_186.json` / `RAW/s3c_census_189_186.json` — S3-C per-column surface census.
- `EXPERIMENTS/S3-C_mining_vs_forestry.md` — S3-C report (FAIL).
- `RAW/s3f_weather_coupling.txt` — S3-F weather/stress observation + thresholds.
- `EXPERIMENTS/S3-F_weather_coupling.md` — S3-F report (INCONCLUSIVE).
- `RAW/s3g_actuator_interference.txt` — S3-G 5000-tick window samples + final census (chunk 189,186).
- `RAW/s3g_mutation_analysis.txt` — S3-G mutation aggregate (categories, interference positions, toggle trace, ORE detail).
- `EXPERIMENTS/S3-G_actuator_interference.md` — S3-G report (FAIL; safety PASS).
- `RAW/s3h_mob_behavior.txt` — S3-H `mob_behavior` evidence (JAR config+hash, 1.10 M dispatch records, attribute dumps).
- `EXPERIMENTS/S3-H_mob_behavior.md` — S3-H report (PARTIAL; dispatch/default PASS, enabled output BLOCKED).
- `RAW/s3i_village.txt` — S3-I `village` evidence (1.14 M dispatch baseline, summon + `SUCCESS` counts, `Age` 6000→5797→0).
- `EXPERIMENTS/S3-I_village.md` — S3-I report (PASS; trigger + live breeding-age output).
- `RAW/s3j_particle_visual.txt` — S3-J `particle_visual` evidence (1.26 M dispatch/outcome counts, chunk 189,186 semantics, 328,848-snapshot branch census, `weather`-skip cross-ref).
- `EXPERIMENTS/S3-J_particle_visual.md` — S3-J report (PARTIAL PASS; trigger proven + server-side spawn PASS; rendered visual unobservable).
- `RAW/s3k_weather.txt` — S3-K `weather` evidence (source map + hard-skip, 0 invocations / 0 transitions, 420,888-snapshot semantics aggregate, `level.dat` rain flags, inert predicates).
- `EXPERIMENTS/S3-K_weather.md` — S3-K report (BLOCKED / INCONCLUSIVE; registered + world-level authority runs live; per-chunk path hard-skipped).
- `RAW/S5/s5a_justquests.txt`, `s5b_scriptor.txt`, `s5c_jade.txt`, `s5h_registry.txt` — Stage-5 companion evidence (JustQuests, Scriptor, Jade, source-registry gate).
- `RAW/S5/s5d_dependency_matrix.txt` — S5-D optional-dependency matrix (per-config startup logs; region-reload observation A16).
- `EXPERIMENTS/S5-A_justquests.md`, `S5-B_scriptor.md`, `S5-C_jade.md`, `S5-D_optional_dependency.md`, `S5-H_registry.md` — Stage-5 reports.
- harness reports: `runtime/server/logs/utd_harness/utd-18-mining/report.md`, `utd-19-mining/report.md`.
- `RAW/fullrun_client_stdout.log` — full client session stdout.
- server: `runtime/server/logs/fullrun_server.log`,
  `runtime/server/utd_logs/causal_mutations/cmt-1796474193216/mutations.jsonl`,
  `runtime/server/utd_logs/semantic_telemetry/2026-12-05T15-36-51/semantic.jsonl`.
