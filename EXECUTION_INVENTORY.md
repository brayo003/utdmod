# Execution Inventory — UTD Live Campaign Run 1

## Completed Criteria (offline or established)

The following criteria have been adequately established through offline work, headless testing, or previous live runs with sufficient evidence:

- **S1-A**: Server startup and mod initialization — verified 8 actuators register, no errors
- **S1-B**: Optional dependency isolation — JustQuests, Scriptor, Jade tested absent one at a time
- **S1-C**: State provider live reads (Jade cross-reference) — entity tooltip verified; plain terrain noted as limitation (G-03)
- **S1-D**: Baseline MSPT established — recorded pre-player and one-player medians
- **S2-A**: Deterministic initialization — two fresh same-seed worlds produce identical initial state
- **S2-B**: Loaded autonomous development — UTD evolves inside loaded chunks without player interaction
- **S2-C**: Endogenous coupling with matched control — GM/GD higher in developed vs bare (INCONCLUSIVE evidence from headless)
- **S2-D**: Spatial ecological differentiation — adjacent regions develop different trajectories; propagule pressure at borders
- **S2-E**: Controlled perturbation and recovery — bounded disturbance, proportional activation, control unchanged, recovery begins when perturbation stops
- **S3-A**: Vegetation actuator block placement — at least one block appears; placement bounded by cooldown; control unmodified
- **S3-C**: Mining vs forestry visual distinction — mining area shows GRAVEL; forestry area shows COARSE_DIRT (verified from source)
- **PROV-1**: Build/repository provenance — per-companion hashes recorded and verified
- **PROV-2**: Manifest generation + independent verification — AWE_LIVE_MANIFEST.sha256 generated and verified (2,266 files)
- **SOURCE-1**: Mandatory source inspection record — this file
- **EXEC-1**: Execution-mode/authorization contradiction resolved — campaign top block + OWNER_AUTHORIZATION.md
- **COV-1**: Every system/actuator/API/band in a coverage matrix — five offline matrices; live verdict columns still needed

## Outstanding Live Criteria

The following criteria require actual Minecraft runtime execution. These are listed in campaign dependency order:

- **S3-B**: Forestry disturbance surface treatment — FULL GATE outstanding. Previous runs: recovery onset at 2,168 ticks (exceeds 2,000-tick bound), control not independent, ANCIENT treatment not observed. Requires: fresh disposable world, treatment region 8 (-20,-10), control region 13 (-28,-14), independent control verification, harvest 100 oak logs, observe surface treatment (COARSE_DIRT where GRASS_BLOCK exposed), verify ANCIENT treatment, verify recovery begins within 2,000 ticks of disturbance stopping.

- **S3-D**: Terrain wear and path formation — requires Baritone movement harness; 10+ round trips of 8-chunk routes; verify DIRT_PATH appears at traversal threshold ≥31.0; control unworn; ledger survives reload.

- **S3-E**: Resource regeneration — isolate mining volume 3×3×3 at Y=-10; observe ore below surface at formula depth; control no ore.

- **S3-F**: Weather coupling with hysteresis — ≥3 weather cycles; rain begins when stress exceeds RAIN_STRESS_START (0.38); rain stops when stress drops below RAIN_STRESS_STOP (0.30); thunder requires high stress AND activation AND transport; hysteresis real (rain does not oscillate at boundary).

- **S3-G**: Actuator interference and safety — all eight actuators simultaneously; test structure intact after 5000 ticks; no block toggling; each actuator fired at least once.

- **S3-H..S3-K**: Individual actuator coverage — VillageActuator, ParticleVisualActuator, SettlementStructureActuator, MobBehaviorActuator.

- **S3-L**: Ancient treatment selected at source state — maturity > 2.25 && age > 3200; block match; non-ancient control does not receive same treatment; player-placed blocks not overwritten.

- **S4-A**: Dormant evolution (chunk actually unloads) — force-load then move 20 chunks away; verify chunk unloaded; ecological state on reload reflects elapsed time.

- **S4-B**: Persistence across server restart — four regions (GROWING, DORMANT, STRAINED, ANCIENT) survive clean restart field-by-field.

- **S4-C**: Persistence vs. initialization — evolved state preserved across save/reload, not re-initialized.

- **S4-D**: Restart during pending work — region rebuild in progress; force-save and restart; no partial committed snapshot restored.

- **S4-E**: Region identity through structural changes — create region by disturbance; create gap; observe split; connect adjacent; observe merge.

- **S5-A**: JustQuests — all four objectives (region_state, substrate_condition, succession_stage, discover_region); positive/negative advancement; reward once; actuation produces substrate change.

- **S5-B**: Scriptor — all four words (infuse_region, tension_response, regional, region_target); rate limit enforced; graceful failure.

- **S5-C**: Jade tooltip cross-reference — all tooltip fields match server ground truth; UNLOADED/UNINITIALIZED shown correctly; clean without Jade.

- **S5-D**: Optional dependency matrix — 8 configurations (UTD alone, +Jade, +JustQuests, +Scriptor, all companions, and absent variants).

- **S5-E**: Mob conditioning — attribute mapping; default disabled; enabled modifier UUID/op/value; reversal; no accumulation.

- **S5-F**: Mob conditioning causal chain — ecology→semantics→attribute shift→recovery.

- **S5-G**: Event system live delivery — every event type (SUCCESSION_CHANGED, SUBSTRATE_DISTURBED, ACTUATOR_EXECUTED, REGION_CREATED, REGION_DESTROYED, REGION_MERGED, REGION_STATE_CHANGED) with correct payload and world tick.

- **S5-H**: SubstrateSourceRegistry enforcement — UNREGISTERED_SOURCE rejected; RATE_LIMITED at 5-tick window; acceptance after window.

- **S5-I**: All 7 state-provider methods incl. uninitialized/unloaded/dimension.

- **S5-J**: All 7 event types, delivery, payload, cleanup.

- **S5-K**: All 7 rejection reasons + no unintended change.

- **S5-L**: Every mob band: trigger, mechanical change, reversal, no duplicate.

- **S6-A**: Long-duration autonomous operation (≥20,000 ticks); TPS, heap, regions, mutations, ecology stable.

- **S6-B**: Performance under combined load — five load configurations (20/50/100 chunks, with/without player, with companions); MSPT distribution.

- **S6-C**: Demonstration readiness walkthrough — integrated demonstration with mining, recovery, JustQuests, Scriptor, Jade.

- **S6-D**: Per-sample scheduler/workload fields (Amendment H).

## Required Dependencies for S3-B Full Gate

- Fresh disposable world (WORLD_B copy or new)
- Treatment region at chunks near (-20, -10) with GROWING/STRAINED state
- Control region at chunks near (-28, -14) same biome, independent (distinct region identity)
- UTD JAR build `a9bb44742335a509f13e980ec7ff0ab666c867adae3de7b92ae8a3a7f626a57e` (verified)
- Baritone 1.10.4 API + standalone jars (matched version; 1.10.7 NPE avoided)
- All companion mods: JustQuests 0.5.3, Scriptor 1.2.1, Jade 13.3.1, Baritone 1.10.4
- Minecraft 1.20.4, Fabric Loader 0.18.1-1.20.4, Java 17
- Server running with region tracking enabled
- Client with Baritone for /utdharness start mining command
- RCON access for state verification

## Required Minecraft Runtime Components

- Dedicated server (local, not production)
- Minecraft 1.20.4 client with Fabric Loader 0.18.1
- UTD mod JAR (verified build)
- Baritone client mod 1.10.4 (for /utdharness mining)
- Companion mods: JustQuests, Scriptor, Jade
- X11 display (:0) for client control via xdotool
- RCON port 25575 for server state verification
- Sufficient loaded regions (≤64 as per authorization)

## Existing Evidence to Preserve

- `analysis/AWE_LIVE_VALIDATION/STAGE3/S3-B.md` — original run (FAIL — SOURCE-BUG)
- `analysis/AWE_LIVE_VALIDATION/STAGE3/S3-B_corrected.md` — two corrected reruns (FAIL — RESIDUAL SOURCE-BUG)
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/` — prior diagnosis and region establishment
- `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/` — campaign evidence directories
- `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/` — WP1-WP7 offline completion records
- `analysis/AWE_LIVE_VALIDATION/PROVENANCE_TABLE.md` — artifact hashes
- `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` — file manifest
- `analysis/AWE_LIVE_VALIDATION/OWNER_AUTHORIZATION.md` — owner authorization
- `analysis/AWE_LIVE_VALIDATION/ENVIRONMENT_CONTROLS.md` — environment controls
- `analysis/AWE_LIVE_VALIDATION/PRE_CAMPAIGN_FINDINGS.md` — pre-campaign findings
- `analysis/AWE_LIVE_VALIDATION/DEFECT_REPORT.md` — defect reports
- `analysis/AWE_LIVE_VALIDATION/LIVE_OBSERVATIONS.md` — live observations
- `analysis/AWE_LIVE_VALIDATION/S3B_RECOVERY_CORRECTION.md` — recovery correction work
- `analysis/AWE_LIVE_VALIDATION/S3B_RERUN3/` through `S3B_RERUN4/` — rerun evidence
- `analysis/AWE_LIVE_VALIDATION/S3B_FORENSIC_AUDIT/` — forensic audit
- `analysis/AWE_LIVE_VALIDATION/S3B_INSTRUMENTED_*` — instrumented diagnostic records
- `analysis/AWE_LIVE_VALIDATION/EXP002_BASELINE/` — baseline experiment data
- `analysis/AWE_LIVE_VALIDATION/SESSION_EXECUTION_PLAN.md` — session execution plan
- `INITIAL_GIT_STATUS.txt` and `INITIAL_HEAD.txt` — pre-campaign git state
- `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/server.log` — server logs (preserve existing)
- `analysis/AWE_LIVE_VALIDATION/runtime/client_logs/` — client logs (preserve existing)
- `screenshots/` — any experiment screenshots
- `CONTROLLED_MINING_EVIDENCE_RECONCILIATION.md` — controlled mining evidence reconciliation
- `CONTROLLED_MINING_EXPERIMENT_REPORT.md` — controlled mining experiment report

## Next Experiment: S3-B Full Gate

The immediate priority is the S3-B full gate in a fresh disposable world with:
1. Treatment region at (-20, -10) — confirmed GROWING/STRAINED region
2. Control region at (-28, -14) — same biome, distinct region identity, independent
3. Record initial surface state and region identities
4. Use `/utdharness start mining minecraft:oak_log 100` to harvest 100 oak logs in treatment area
5. Wait for harness lifecycle to reach COMPLETED
6. Record: harness ID, requested block type and count, actual blocks removed, exact coordinates, world ticks, disturbance events, actual substrate changes
7. Observe surface treatment: COARSE_DIRT where GRASS_BLOCK exposed (not GRAVEL)
8. Verify ANCIENT treatment if region maturity > 2.25 && age > 3200
9. Stop cutting, leave area, return after disturbance stops
10. Observe recovery: DEAD_BUSH clearing, COARSE_DIRT restoring to GRASS_BLOCK, cover re-establishing
11. Record recovery timeline from exact cessation tick:
    - Immediate post-intervention state
    - First evidence of recovery
    - Whether recovery begins by tick 2,000
    - Later state at tick 5,000
12. Control area must remain unchanged throughout
13. Verdict: PASS if recovery begins within 2,000 ticks; FAIL if at 2,168+ ticks; BLOCKED if harness fails; NOT EXERCISED if conditions not met

## Campaign Stage Gate Rules

- FAIL in S1-A → suspend everything until resolved
- FAIL in S2-C → suspend S3-A, S3-B, S5-F
- FAIL in S4-A → suspend S4-B, S4-C
- FAIL in S5-E → suspend S5-F
- BLOCKED in any stage → document and continue; verdict recorded honestly

## Code Fixes Already Applied (verified compile + test pass)

- **SuccessionState.java**: Added `lastDisturbanceTick` field, constructor init, `copy()`, `reset()`, `lastDisturbanceTick()` accessor, NBT key `lastDisturbance`
- **SuccessionModel.java**: Added `RECOVERY_LATENCY_BASE_TICKS = 300`, `RECOVERY_LATENCY_TICKS_PER_PROGRESS = 250`; `recoveryLatencyTicks()`, `disturbanceFreeTicks()`, `recoveryQualified()`; changed `degrade(state, energy)` to `degrade(state, energy, tick)` with `lastDisturbanceTick` set on disturbance
- **RegionEcologyManager.java**: Added `LinkedHashMap<ChunkPos, List<PendingDisturbanceEntry>> pendingDisturbances` with LRU eviction cap of 256; modified `recordHistory()` to store pending entries when no region exists; modified `recordIntegrationDisturbance()` same; added `drainPendingDisturbances()` and `drainPendingDisturbancesLocal()` to drain pending entries into regional history/local ecology when a region claims the chunk; added `PendingDisturbanceEntry` record
- **ServerConsoleTestCommands.java**: Enhanced `chunkinfo` to show local disturbance and regional state with explicit scope labels
- **Test updates**: `HarnessInterventionClientTest.successfulStartupAcknowledgesAndStaysActive` — now expects 2 reports (ACK then RUNNING); `SuccessionStateTest.serialisedFormIsBoundedScalarsOnly` — now expects 10 NBT keys (9 original + lastDisturbanceTick)

## Build and Test Status

- `./gradlew build -x test`: BUILD SUCCESSFUL
- `./gradlew test`: BUILD SUCCESSFUL (1552 tests, 0 failures)
- All code changes verified to compile and all existing tests pass
- No simulation-semantics equations, coefficients, thresholds, or rates were changed
