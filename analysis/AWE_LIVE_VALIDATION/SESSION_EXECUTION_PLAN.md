# SESSION EXECUTION PLAN — UTD Live Campaign Run 1

**Date:** 2026-11-30
**Governing specification:** `demo/slim/live_campaign` v2 + amendments A–L
**Companion document:** `PRE_CAMPAIGN_FINDINGS.md`
**Scope:** Run 1 only, disposable local worlds, ≤64 loaded regions, no production/shared server, stop
at the end of Run 1. No Git mutation.

This plan assigns every outstanding runtime criterion to a session, states what shares a Minecraft
launch, what shares a world, what needs a separate location, what needs a fresh world, and why the
grouping preserves experimental validity. **Experimental independence outranks launch efficiency.**
A session may be split into sub-sessions (A/B) when a configuration, world-generation condition or
restart makes sharing invalid; that is not “one launch per criterion”.

---

## 1. Global rules

1. **Session 0 is mandatory before any science.** A failed preflight harness action is a harness
   defect, not a scientific FAIL.
2. **One server + one client per world.** Never run competing clients/servers against the same world.
3. **Fresh world for each destructive group.** Never reuse `world_s3b_final`, `world_s3b_r4`,
   `world_s3b_fix`, `world_b`, `world_a`, `world_s2*` or any personal/production world for Run 1.
4. **Back up the world before every destructive sub-experiment** (copy the world directory) and
   record the copy hash.
5. **Record at every measurement:** world identity and seed; chunk coordinates; gametime; loaded
   and ticking status; A/M/D/B/S; ecological state; GM/GD/GS; region identity/state/age/maturity;
   actuator output; configuration; and the experiment/session ID.
6. **Missing data is not zero.** Unloaded/absent/uninitialized is recorded as such.
7. **No `/setblock`/`/fill` as a measured intervention.** Direct world manipulation is allowed only
   for campaign-approved setup (e.g. a clearly identified 3×3 wool test structure in S3-G, or a
   player-built structure required by the criterion), never for the action being measured.
8. **Fallback order for non-Baritone actions:** `/utd debug`/server commands → `ServerConsoleTestCommands`
   → `UTDIntegrationActuation.submit()` via a test listener → direct setup only. If none is valid,
   mark `BLOCKED`; do not invent a workaround.
9. **Configuration changes** (notably `mob_conditioning_enabled`) are recorded with the exact tick
   they take effect. Default values are not changed to obtain a pass.
10. **Evidence bundle per criterion:** `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/<criterion>/`.
    Each bundle has its own index, baseline, control, observations, log excerpts, acceptance mapping
    and verdict. A shared session log is allowed but never replaces per-criterion attribution.
11. **Session log:** `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-0N/` with start state, world,
    seed, JAR hashes, commands, deviations and end state.
12. **Stop conditions:** criterion met; failure established; evidence unavailable; control
    contaminated; runtime unreliable; scope exceeded; owner decision required. A failed gate is not
    bypassed to run later experiments.

---

## 2. Session map (summary)

| Session | World | Criteria | Client? | Fresh world? | Restarts? |
|---|---|---|---|---|---|
| 0 | `world_run1_preflight` | harness/runtime preflight; G-11 diagnosis | yes | yes | save/reload identity only |
| 1 | `world_s3b_gate_r1` | S3-B full gate | yes | yes | one save/reload |
| 2A | `world_s2_resume` | S2-C, S2-D (edge check), S2-E | optional (server diagnostics suffice; client for visual gradient) | yes | no |
| 2B | `world_s3_effects` | S3-C, S3-D, S3-E | yes | yes | one reload for S3-D ledger |
| 3 | `world_s3_weather_iface` | S3-F, S3-G | yes | yes | no |
| 4A | `world_s3_actuators` | S3-H, S3-I, S3-J, S3-K | yes | yes | no |
| 4B | `world_s3_ancient` | S3-L | yes | yes | no |
| 5 | `world_s4_lifecycle` | S4-A..S4-G | yes for S4-A | yes | multiple clean restarts |
| 6A | `world_s5_companions` | S5-A, S5-B, S5-C, S5-G, S5-H, S5-I, S5-J, S5-K, S5-E baseline | yes | yes | restart for S5-G cleanup |
| 6B | `world_s5_companions` (same world, enabled config) | S5-E enabled, S5-F, S5-L | yes | no (same world, recorded tick) | restart with enabled configuration |
| 6C | no science world needed (startup logs) | S5-D eight configurations | no (startup only) | per-config disposable `world_s5d_cfgN` or throwaway | restart per mod set |
| 7 | `WORLD_E` (`world_s6_endurance`) | S6-A, S6-B, S6-D | no for A/B/D; yes for C | yes | no |
| 7C | `WORLD_E` continuation | S6-C | yes | no | no |

`Session 2A` is added because S2-C/S2-D/S2-E are outstanding runtime corroborations and must not be
contaminated by the destructive S3 mining/forestry work. `Session 4` is split because S3-L needs a
long maturity run in a world whose initial state must not be disturbed by the actuator tests.

---

## 3. Session 0 — runtime and harness preflight (no science)

**World:** fresh disposable `world_run1_preflight`, seed `awe_live_run1_20261130`.
**Launch:** one dedicated server + one repo-local client. This launch is not reused for any
scientific experiment.

### Checks

1. Deploy the verified UTD JAR (`a9bb4474…`) to `runtime/server/mods` and `runtime/client_utd/mods`;
   record SHA-256 on both sides. Remove/rename inert `.bak-*` UTD JARs in the active mod folders (or
   verify Fabric only loads the exact JAR) and record the active mod list.
2. Start the dedicated server; verify `Done (`, no startup ERROR/Throwable, 8 actuator IDs, three
   companions loaded, UTD init messages.
3. RCON `list`; connect the client as `Dev`; verify `Dev joined the game`.
4. Verify the client has Baritone 1.10.4 API + standalone and the harness bridge is alive.
5. Establish a treatment chunk and a distinct control chunk **by movement only** until both have
   regions with different `identityId`; record `utdserver regions`, `utdserver chunkinfo` for both.
6. Prove independent observation: run a short, bounded `/utdharness start mining "minecraft:dirt" 5`
   in the treatment chunk. Verify the server-side block ledger/removal count, not just Baritone's
   report. Confirm the control chunk did not change.
7. Verify the evidence logger writes and exports: `logs/utd_experiments/<session>/`,
   `utd_logs/semantic_telemetry/<session>/`, `/utdharness report <id>` JSON, server log.
8. Save/reload identity: record gametime and chunk state, `/save-all flush`, stop, restart the same
   world, verify world identity/seed/state and that the same chunk/region identity is restored.
9. **G-11 diagnosis:** if `Regions=0` or mining times out, capture requested vs observed removals,
   start/end tick, player position, client bridge status, Baritone state and whether chunks were
   loaded. Diagnose and repair only permitted harness defects (no simulation semantics). Retest the
   failed component. If it cannot be made reliable, mark dependent experiments `BLOCKED`.

**Exit gate:** server/client/harness/telemetry/region identity/control distinction all demonstrated.
No S3-B until this gate clears.

**Evidence:** `CAMPAIGN_EVIDENCE/SESSION-0-PREFLIGHT/` plus `SESSIONS/session-00/`.

---

## 4. Session 1 — S3-B full gate (fresh forestry cut)

**World:** fresh disposable `world_s3b_gate_r1`, seed `awe_live_stage3_20261122` (same fixed seed as
the Stage-3 set for comparability; world is newly generated, not a copy of an old world).
**Launch:** dedicated server + client. One save/reload at the end. No other experiment shares this
world.

### Protocol

1. Record world name, seed, generation time, mod set, JAR hashes, configuration.
2. Establish target region and an **adjacent same-biome control region with a distinct
   `identityId`**. Record region identities, chunk sets, distance and biome. If identities match,
   move the control farther and re-check; do not proceed with a non-independent control.
3. Census baseline for both areas: surface blocks/covers, A/M/D/B/S, ecological state
   (succession stage, degradation/recovery), region state/age/maturity, GM/GD/GS.
4. Use forestry alone: `/utdharness start mining "minecraft:oak_log" N` (or the dominant log type
   recorded from the baseline; birch/spruce if that is dominant). Record the harness ID, requested
   count, observed removals, exact start/stop ticks. Do not use `/setblock`/`/fill`.
5. Continue forestry until the target region reaches `SEVERELY_DEGRADED` from forestry alone.
   Record the exact tick at which intervention stops — **this is T0**. Do not cut after T0.
6. Sample at **T0, T0+500, T0+1000, T0+1500, T0+2000, T0+5000** ticks. At each sample record:
   gametime; target/control loaded+ticking; surface census (GRASS_BLOCK, COARSE_DIRT, GRAVEL,
   DEAD_BUSH, covers); A/M/D/B/S; ecological/region state; accepted `coarse_dirt→grass_block`
   mutation tick (first restoration); first cover re-establishment tick.
7. Verify:
   - COARSE_DIRT appears where GRASS_BLOCK was exposed; **no** GRAVEL from forestry.
   - DEAD_BUSH only at STRAINED-or-worse, not at HEALTHY.
   - Surface pattern is irregular (VisualPattern intactness), not a uniform rectangle.
   - Ground restores before cover re-establishes.
   - **First ground restoration ≤ T0+2000** (literal bound).
   - Control region unchanged: same region identity, no coarse-dirt increase, no covers lost.
8. Save/reload: `/save-all flush`, clean stop, restart the same world, verify target/control region
   identities and surface/ecological state persist; no re-initialization.
9. Ancient is **not** required inside S3-B; S3-L is separate. If ancient is incidentally observed,
   record it in S3-L's context but do not substitute it for S3-L.

**Verdict:** PASS only if every mandatory item above is supported by valid evidence. A marginal
2000-tick miss is `FAIL (marginal)`/`INCONCLUSIVE`, not PASS. If `Regions=0` or mining times out,
stop and follow the G-11 path from Session 0; do not mark a scientific failure.

**Dependency:** Sessions 2–7 are suspended if S3-B does not clear, unless the campaign's stage-gate
rules permit an independent criterion (e.g. S4/S5/S6 are not downstream of S3-B by the campaign's
explicit suspension list, but the Run 1 prompt says do not proceed to dependent experiments merely
to complete more tests; non-dependent experiments may proceed only if the S3-B failure is a
harness/runtime block and is documented). Record any such decision explicitly.

**Evidence:** `CAMPAIGN_EVIDENCE/S3-B/session-01/` and `CAMPAIGN_EVIDENCE/S3-B-final-gate/session-01/`.

---

## 5. Session 2A — Stage 2 runtime residuals (S2-C, S2-D edge, S2-E)

**World:** fresh `world_s2_resume`, seed fixed `awe_live_stage2_20261130`. No destructive S3 work.
**Launch:** dedicated server; client optional (server diagnostics give GM/GD/GS and substrate;
client needed only for a visual gradient screenshot).

- **S2-C:** use `/utdserver coupling` (G-02) to record GM/GD/GS and inputs at developed and
  bare/disturbed chunks over 5 intervals/2,000 ticks. Construct Condition C with two chunks of
  nearly identical initial substrate but different ecology. Verify A>B in GM/GD and M/D growth, and
  that the difference is not explained by transport. Record the provider is the ecological provider.
- **S2-D:** record 3 adjacent regions' trajectories over 10,000 ticks; propagule/litter exchange at
  a developed/bare border; record whether the **ecological field** is irregular at sub-chunk scale.
  Chunk-granular region boundaries are the documented contract; G-13 remains an owner decision, not
  a model change.
- **S2-E:** submit a bounded 0.3 disturbance from `utdmod:justquests_reward` via
  `UTDIntegrationActuation` or the registered `/utd` path; record A within 5 ticks, proportionality,
  control no-step, ecological `localDisturbance` (G-01), recovery after the single perturbation, and
  rejection of an unregistered source.

**Contamination:** use separate regions for C/D/E; do not run S2-E's disturbance near S2-C's matched
control. Back up the world before S2-E.

**Evidence:** `CAMPAIGN_EVIDENCE/S2-C/`, `S2-D/`, `S2-E/` with `session-02A/`.

---

## 6. Session 2B — S3-C, S3-D, S3-E (destructive physical effects)

**World:** fresh `world_s3_effects`, seed fixed for Stage 3. **Launch:** dedicated server + client.
**Rule:** one world, but **separate measured locations**; each experiment gets its own baseline and
control. Back up before each destructive sub-experiment.

- **S3-C:** mining area (stone/ore, 200 blocks) → GRAVEL; adjacent forestry area → COARSE_DIRT.
  Record exact block states and coordinates; compare visually. Mining and forestry areas must be
  spatially separated so one does not become the other's control.
- **S3-D:** run `/utdharness start movement 8` at least 10 round-trips on a fixed route; record each
  harness report; verify `TRAVERSAL_WEAR_THRESHOLD=31.0`, DIRT_PATH on the most-traversed segment,
  DIRT at edges, a parallel unwalked control route with no wear; reload and verify the traversal
  ledger persists.
- **S3-E:** isolated 3×3×3 stone removal at Y=−10 in a clean test volume with no natural ore; record
  substrate; wait for `ORE_DEPOSIT_THRESHOLD=0.05`/mining potential; verify ore below surface at the
  formula depth (`-1` at 0.05, `-32` at 0.42), only in the abandoned area, never at/above Y=−1, and
  no ore in the control volume.

**Contamination:** S3-C's mining area and S3-D's route must not overlap S3-E's clean volume. S3-D's
route must not cross S3-C's forestry/mining plots. If overlap is unavoidable, split into a second
world rather than weakening controls.

**Evidence:** `CAMPAIGN_EVIDENCE/S3-C/session-02B/`, `S3-D/`, `S3-E/`.

---

## 7. Session 3 — S3-F (weather) and S3-G (interference/safety)

**World:** fresh `world_s3_weather_iface`, seed fixed for Stage 3. **Launch:** dedicated server +
client. Fresh world because earlier S3-C/D/E disturbance would bias weather stress and actuator
baselines.

- **S3-F:** record regional substrate/semantics; set clear weather; apply sustained disturbance to
  push stress through `RAIN_STRESS_START=0.38`, `RAIN_STOP=0.30`, then
  `THUNDER_STRESS_START=0.62` with activation >0.35 and transport >0.12; observe rain/thunder; stop
  disturbance and verify decay below stop thresholds; record **≥3 cycles**; verify hysteresis and
  regional (not global) tracking.
- **S3-G:** create a zone meeting all conditions; place a clearly identified 3×3 wool structure
  (setup only); run 5,000 ticks without player intervention; record all block changes, mob
  attributes, actuator firings; verify no overwrite, cooldowns, no toggling, structure intact, no
  exceptions. `mob_behavior` must be enabled for this test (record the exact enable tick and the
  deviation from default); if it cannot be enabled safely, record that actuator's individual result
  as `BLOCKED`/`NOT EXERCISED` rather than claiming all eight fired.
- **S3-I (particle visual)** may be observed here if the dispatch/rendering can be attributed to
  `particle_visual`; otherwise keep it in Session 4A for explicit individual coverage.

**Contamination:** S3-F's disturbance cycles must not overlap S3-G's test zone; use distant regions.
If the weather disturbance changes the S3-G zone's baseline, split S3-G into a separate world.

**Evidence:** `CAMPAIGN_EVIDENCE/S3-F/session-03/`, `S3-G/`.

---

## 8. Session 4A — S3-H, S3-I, S3-J, S3-K (individual actuator coverage)

**World:** fresh `world_s3_actuators`, seed fixed for Stage 3. **Launch:** dedicated server +
client (S3-I and S3-K need a client). Separate locations per actuator; each has a control.

- **S3-H `village`:** trigger with a village/ villager context; record exact before/after blocks or
  villager state; verify output and control. Do not substitute VillageActuator with general mob
  conditioning.
- **S3-I `particle_visual`:** record actual client rendering or an authoritative dispatch
  observation (event/log) attributable to `particle_visual`; include a screenshot/video frame or
  `client_render_evidence.json`. Server-only dispatch is not rendering evidence.
- **S3-J `settlement_structure`:** record exact before/after block states and positions; control
  location unchanged.
- **S3-K `mob_behavior`:** with conditioning enabled (record tick), observe the actuator's own
  invocation/outcome and an approved mob's mechanical change; confirm this is distinct from
  `MobConditioningService`-only coverage. If the default-disabled state prevents firing, record the
  default result and the enabled result separately.

**Evidence:** `CAMPAIGN_EVIDENCE/S3-H/`, `S3-I/`, `S3-J/`, `S3-K/` (session-04A).

---

## 9. Session 4B — S3-L ancient treatment

**World:** fresh `world_s3_ancient`, seed fixed for Stage 3. **Launch:** dedicated server + client;
long-running world. Separate because reaching `maturity > 2.25 && age > 3200` requires a long
undisturbed maturity run, and prior actuator disturbance would prevent a clean ancient control.

- Drive a region to the source-defined ancient state (do not lower the threshold).
- Verify `applyAncient()` is actually selected (policy/local mature stage), exact before/after block
  states and positions, an adjacent non-ancient control receives no ancient treatment, and no
  player-placed block is overwritten.
- If maturity never reaches the source threshold within the authorized runtime, record
  `NOT OBSERVED` / `BLOCKED` with the measured maturity and age; do not fabricate.

**Evidence:** `CAMPAIGN_EVIDENCE/S3-L/session-04B/`.

---

## 10. Session 5 — Stage 4 lifecycle and structural integrity

**World:** fresh `world_s4_lifecycle` (`WORLD_C` equivalent), seed fixed for Stage 4. **Launch:**
dedicated server + client; multiple clean restarts are part of the experiment. One world, multiple
restart cycles, separate regions R1–R4 and a force-loaded control.

- **S4-A:** develop a chunk; move ≥20 chunks away with Baritone; confirm unload in the log; run
  short/medium/long absences (200/2,000/10,000+ ticks equivalent); return; compare with a
  force-loaded control. If unload cannot be confirmed, `BLOCKED`, do not pretend.
- **S4-C:** record evolved state; save/reload; verify identical state and that it differs from the
  S2-A initial state.
- **S4-E:** create region A, split it, record new identities/history; merge A1 with B; record
  identity/history contract; save/restart after each step.
- **S4-B:** four regions (GROWING, DORMANT, STRAINED, ANCIENT) across a clean stop/restart; compare
  every field and history counter.
- **S4-D:** trigger a region rebuild; restart while pending (verify in log); check no partial
  publication, orphan/duplicate chunk or lost history. If not reproducible, `BLOCKED`.
- **S4-F:** observe `ProductionEpochScheduler` and `BoundedInterpretationScheduler`; confirm no
  silent synchronous fallback, active epoch/job, no partial/duplicate commit, coherent next epoch,
  accurate backlog/abort diagnostics. Restart with work pending if safe.
- **S4-G:** load/unload around an epoch; verify no duplicate processing/lost evolution; no
  cross-dimension contamination; independent per-dimension scheduler/publication state; cleanup.

**Contamination:** R1–R4 are spatially separate; the force-loaded control must be outside every
region under test. Restart cycles are recorded with world identity and tick.

**Evidence:** `CAMPAIGN_EVIDENCE/S4-A/` … `S4-G/` (session-05), plus a restart ledger.

---

## 11. Session 6 — Stage 5 companions, API, mobs

### 6A — all companions, default mob conditioning off (`world_s5_companions`)

- **S5-A:** four JustQuests objective types; positive/negative; stand ≥2×`DRIVER_INTERVAL_TICKS`
  (=10 ticks); duplicate completion; reward-once; completion actuation; no JustQuests re-test.
- **S5-B:** four Scriptor words; rate limit (5 ticks), tension scaling, regional difference,
  graceful no-region failure, unloaded-chunk rejection, `utdmod:scriptor_spell` enforcement.
- **S5-C:** entity and block-entity Jade tooltips cross-referenced field-by-field against server
  ground truth; unloaded vs uninitialized; clean server without Jade. Plain-terrain block target is
  `BLOCKED`/incomplete per G-03 unless an owner deviation exists; do not fabricate.
- **S5-E baseline:** default `mob_conditioning_enabled=false`; place hostile/passive mobs in a
  high-tension chunk; verify no UTD modifiers.
- **S5-G:** diagnostic listener for **all seven** event types; payload/world tick; `SERVER_STOPPING`
  cleanup after restart.
- **S5-H:** unregistered source rejection; 5-tick rate limit; post-window acceptance; no unintended
  substrate change.
- **S5-I:** seven state-provider methods against initialized, uninitialized, unloaded and another
  dimension; authoritative correspondence, immutability, no fabricated neutral values.
- **S5-J:** seven event types, production triggers, delivery, payload, listener cleanup.
- **S5-K:** seven rejection reasons (`NO_WORLD`, `OFF_THREAD`, `NO_CHUNK`, `CHUNK_UNLOADED`,
  `UNREGISTERED_SOURCE`, `RATE_LIMITED`, `SINK_REJECTED`) + no unintended change.

### 6B — same world, conditioning enabled (record exact tick) for S5-E/S5-F/S5-L

- **S5-E enabled:** verify exact modifier UUID/operation/value; remove trigger → removal not
  accumulation; five cycles; no duplicates.
- **S5-F:** ecology → semantics → attribute shift → recovery; correlate with semantic values.
- **S5-L:** every band AVOID/MIGRATE/EXPLORE/BREED/WANDER/STRESS/MODAL; trigger, mechanical change,
  reversal, no duplicate modifiers. Attribute changes and AI/navigation changes are recorded
  separately; one is not proof of the other.

### 6C — S5-D optional dependency matrix (8 configurations)

Configurations: UTD alone; +Jade; +JustQuests; +Scriptor; +all; Jade absent; JustQuests absent;
Scriptor absent. Each requires its own startup (mod set change), so these are separate launches or
restarts with the mod set recorded. Use a throwaway/startup-only world; do not mix with measured
S5-A/B/E/F/L evidence. The three absent cases + all-present are already in S1-B; only the four
missing cases (UTD alone, +Jade, +JustQuests, +Scriptor) need new evidence (G-14), plus a dedicated
server without a Jade client.

**Evidence:** `CAMPAIGN_EVIDENCE/S5-A/` … `S5-L/`, `S5-D/config-1..8/`.

---

## 12. Session 7 — Stage 6 sustained runtime, performance, demonstration

**World:** fresh `world_s6_endurance` (`WORLD_E`), seed fixed for Stage 6. **Launch:** dedicated
server; client for S6-C only. No science world reuse.

- **S6-A:** force-load 20 chunks (mixed biomes/development); run ≥20,000 ticks; sample every 1,000
  ticks: TPS/MSPT (median/peak), heap/post-GC, active regions, loaded substrate states, cumulative
  mutations, exceptions, five fixed chunks. Verify TPS ≥18 sustained, heap plateaus, bounded
  mutation rate, no orphan regions/stale states, ecology advancing, no post-startup exceptions.
- **S6-B:** five load configurations (20/50/100 chunks no player; 20 chunks + player; 50 chunks +
  all companions), 500-tick windows, median/p95/p99/max MSPT and TPS. Report the first load
  exceeding 10 ms sustained. **OD-01 unresolved: report numbers, do not invent a PASS threshold.**
- **S6-D:** per-sample scheduler/workload fields required by Amendment H (loaded/ticking chunks,
  loaded/active regions, substrate candidates, integration/publication/interpretation work units,
  committed epochs, staleness, superseded/completed jobs, backlogs, MSPT distribution,
  `TickBudgetDiagnostics`). Verify `SchedulerTelemetry` is actually emitted; report staleness
  distribution/max; no invented bound.
- **S6-C:** continuation of `WORLD_E`: forestry cut, leave 5,000 ticks, return; path formation,
  COARSE_DIRT/DEAD_BUSH, edge regrowth, elevated stress, heavier weather, stressed mobs; adjacent
  undisturbed forest calmer; Jade comparison; JustQuests objective; Scriptor spell; screenshots.
  Record failures rather than editing the narrative.

**Loaded-region cap:** stay ≤64 loaded regions at all times. S6-B's 100-chunk load is a chunk count,
not a region count; verify loaded regions remain within the cap. If the cap is threatened, stop and
record.

**Evidence:** `CAMPAIGN_EVIDENCE/S6-A/`, `S6-B/`, `S6-C/`, `S6-D/` (session-07).

---

## 13. Session-sharing justification and contamination matrix

| Pair | Share launch/world? | Why / why not |
|---|---|---|
| S0 ↔ S1 | No | S0 is harness qualification; S1 needs a clean scientific world. |
| S3-B ↔ S3-C/D/E | No | S3-B needs a fresh forestry baseline with independent control; S3-C/D/E are destructive and would contaminate it. |
| S3-C ↔ S3-D ↔ S3-E | Yes, same world, separate locations | Different interventions can be spatially isolated; each keeps its own baseline/control. Backup before each. |
| S3-F ↔ S3-G | Yes, same fresh world, distant regions | Weather needs clean regional stress; S3-G needs all actuators. If weather disturbance biases S3-G, split. |
| S3-H/I/J/K | Yes, same world, separate locations | Individual actuator outputs can be attributed by position/event; each has a control. |
| S3-L | No (separate world) | Long maturity; prior disturbance would prevent a clean ancient/non-ancient comparison. |
| S4-A/C/E ↔ S4-B/D/F/G | Same world, restart cycles | These are lifecycle/persistence tests; the world is the subject. Spatially separate regions and a force-loaded control. |
| S5-A/B/C/G/H/I/J/K ↔ S5-E/F/L | Same world, different configuration phase | Default-off baseline first; enabled phase is a recorded configuration change/restart. Do not mix verdicts. |
| S5-D | Separate startup-only launches | Mod set changes make runtime reuse invalid; startup logs are the evidence. |
| S6-A/B/D ↔ S6-C | Same `WORLD_E` continuation | S6-C is the integrated walkthrough on the endurance world; it must not overwrite S6-A/B/D evidence. |
| Any two criteria with incompatible initial state | Separate world/launch | Mandatory when a prior intervention irreversibly changes the baseline or contaminates the control. |

**Rule:** if a control region would be inside the treatment region, if a prior intervention changes
the required initial state, or if a mod/config change is required, the experiments do **not** share a
world/launch even if they share a session number.

---

## 14. Per-session execution checklist

Before:
1. Check this plan and the previous session's gate result.
2. Verify the correct JAR hashes on server and client.
3. Verify the world is disposable and the seed/name are recorded.
4. Verify loaded-region cap ≤64.
5. Verify evidence paths and session log are writable.
6. Record start state (gametime, player position, regions, config).

During:
1. Execute in planned order; check dependencies before each criterion.
2. Preserve independent controls; record continuously.
3. Stop on the criterion's acceptance/stop condition.
4. Do not let one experiment invalidate another's baseline.
5. Reuse the running server only when safe.

After:
1. Export/validate evidence; check each bundle is complete.
2. Assign provisional verdicts (`PASS`/`FAIL`/`BLOCKED`/`NOT EXERCISED`/`INCONCLUSIVE`).
3. Record defects and whether the next session can reuse the runtime.
4. Save/preserve the world as required.
5. Update the session log and the criterion reconciliation.

---

## 15. Final outputs and stop

After Session 7 (or earlier stop):

- `FINAL_REPORT.md`
- `ACCEPTANCE_MATRIX.csv`
- `AWE_LIVE_MANIFEST.sha256` (Amendment-J command, independently verified)
- per-criterion evidence bundles
- session logs
- updated actuator/API/event/integration/mob coverage matrices
- provenance and JAR hashes
- unresolved-issues and owner-decision register

Keep **engineering validation**, **live runtime validation** and **demonstration readiness** as three
separate verdicts. Do not claim an overall PASS if any mandatory experiment is `FAIL` or
`NOT EXERCISED`. Stop after Run 1; do not attempt Run 2.
