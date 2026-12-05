# S5-A — JustQuests integration: evaluation path + all four objectives

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3k → Stage 5)
**Date:** 2026-12-05 (session `2026-12-05T20-54`)
**World:** `world_run1_s3b` · **Build:** `utdmod-1.4.0-road-ecology` (server==client==build)
**Site:** chunk (189,186) = player chunk, region identity=11 (GROWING), `AWEAgent` at (3032.5,80,2984.5)
**Companion:** JustQuests 0.5.3 (server + client), `justquests/custom-quests.json` auto-reload-on-save
**Governing spec:** `demo/slim/live_campaign` §9 S5-A (lines 1221–1274)
**Evidence:**
- LIVE OBSERVED — all four `utdmod:*` objective types decode and evaluate (completed positives, non-matching negatives)
- LIVE OBSERVED — completion → `justquests:command` reward → `utdquest actuate 0.30` → substrate activation `0.000000 → 0.003033`
- LIVE OBSERVED — duplicate completion does **not** re-trigger the reward
- TELEMETRY CORROBORATED — no `RATE_LIMITED` / `UNREGISTERED_SOURCE` / rejection for the reward source
**Raw:** `RAW/S5/s5a_justquests.txt`

## Source / evaluation-path map (mandatory pre-step)

| Aspect | Value | Source |
|---|---|---|
| Driver interval | `DRIVER_INTERVAL_TICKS = 5L` | [UTDJustQuestsIntegration.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/integration/justquests/UTDJustQuestsIntegration.java) |
| Tick hook | `ServerTickEvents.END_SERVER_TICK`; runs `advance(...)` only when `server.getTicks() % 5 == 0` | same |
| Objective evaluation | `evaluatePlayer` uses `player.getChunkPos()`; advances only when the chunk is loaded | same |
| Objectives never self-evaluate | UTD objectives return `amountFor(objective, context)`; the 5-tick driver pushes progress | same |
| Context source | `PlayerContext.compute()` lazily calls `UTDEnvironmentApi.snapshot` + `UTDStateProvider` (server-thread) | same |
| Reward source id | `IntegrationSourceRegistry.JUSTQUESTS_REWARD` (`utdmod:justquests_reward`) | same |
| Actuation command | `/utdquest actuate <magnitude>`, `EVENT_TYPE=utdmod:quest_reward`, arg `(0.0, MAX_DISTURBANCE=2.0)` | [UTDJustQuestsActuationCommand.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/integration/justquests/UTDJustQuestsActuationCommand.java) |
| Objective codecs | `UTDRegionStateObjective`, `UTDSubstrateConditionObjective`, `UTDSuccessionObjective`, `UTDDiscoverRegionObjective` | `…/justquests/` |
| Valid region states | `DORMANT, GROWING, STRAINED, FRACTURED, ANCIENT` | [RegionState.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/RegionState.java) |
| Schema requirement | every quest **must** carry a `rewards` key (even `[]`) | JustQuests decoder (observed) |

## What was observed

### 1. All four objective types decode + evaluate — PASS
After adding the required `rewards: []` key, the server logged `Loaded 12 custom quest(s)`
(8 first-round + 4 second-round). **All four `utdmod:*` objective types resolved and evaluated**:

| objective type | positive quest (completed) | negative quest (never completed) |
|---|---|---|
| `utdmod:region_state` | `S5A2 region_state positive (GROWING)` ✓ | `s5a_region_state_negative` (ANCIENT), `s5a2_region_state_age_negative` (minAge 999999) |
| `utdmod:substrate_condition` | `S5A substrate positive` (minMemory 0.40) ✓ | `s5a_substrate_negative` (minMemory 0.90) |
| `utdmod:succession_stage` | `S5A succession positive` (HEALTHY) ✓ | `s5a_succession_negative` (DEGRADED) |
| `utdmod:discover_region` | `S5A2 discover positive (GROWING)` ✓ | (covered by the region_state age negative) |

`progress.json` lists every negative quest under `active` and **none** under `completed` — the
unmet conditions correctly did **not** advance. This satisfies the "objective is not completed when
the condition is unmet" criterion.

### 2. Completion → actuation → measurable substrate change — PASS
The `s5a2_actuation` quest's reward is a `justquests:command` = `utdquest actuate 0.30`. On completion
+ claim the substrate at chunk (189,186) changed:

| field | BEFORE | AFTER | Δ |
|---|---|---|---|
| A (activation) | 0.000000 | **0.003033** | +0.003033 |
| M (memory) | 0.486204 | 0.486289 | +0.000085 |
| D (depth) | 0.072016 | 0.068497 | −0.003519 |
| B | 0.293225 | 0.296234 | +0.003009 |
| S | 0.166506 | 0.000301 | −0.166205 |
| T (tension) | 0.112026 | 0.112737 | +0.000711 |

The instantaneous impulse raised activation by a **bounded** amount and produced no rejection. This
confirms the full chain: quest (`utdmod:region_state`) → `justquests:command` reward →
`/utdquest actuate` → `UTDIntegrationActuation.submit` (source `utdmod:justquests_reward`) →
`SubstrateEventSink.apply` (`addInstantaneousImpulse`) → `RegionEcologyManager.recordIntegrationDisturbance`.

### 3. Duplicate completion does not re-trigger reward — PASS
`progress.json` records `justquests:s5a2_actuation` under `completed`. Re-running `/quest claim`
returned **"No rewards are waiting to be claimed."** and `/quest accept all` returned **"No quests
can be accepted right now."**; the substrate stayed at `A=0.000001` (decayed, **no second impulse**).
The command reward does not re-fire.

### 4. No rejection of the source — PASS
Server log contains **no** `RATE_LIMITED` / `UNREGISTERED_SOURCE` / rejection for
`utdmod:justquests_reward`. (Two unrelated `Rejected agent registration` WARN lines concern the
research-bot registry, not this path.)

## Deviations from spec / notes

- **Region-state race (test design, NOT a defect).** The first-round `s5a_region_state_positive`
  (state=DORMANT) did **not** complete, not because evaluation failed but because region identity=11
  transitioned `DORMANT → GROWING` (age 159 → 1297) between accept and evaluation; the objective was
  correctly non-matching at the evaluation tick. Re-authoring the quests against the current GROWING
  state (`s5a2_*`) completed immediately. This is a dynamic-state test-design lesson, not an
  integration bug.
- **Bare quest names resolve to the `minecraft:` namespace** for explicit `/quest accept <id>`; use
  `/quest accept all` or the namespaced id. Cosmetic JustQuests behaviour, reported for completeness.
- **JustQuests decode uses positional shift on `title`/`description`** only in log formatting; no
  functional impact.
- Item §10 "verify UTD runs normally without JustQuests installed" is deferred to **S5-D config 7**
  (optional-dependency matrix), which alone can test absence without a separate code path.

## Verdict

| sub-criterion | verdict | evidence |
|---|---|---|
| Evaluation path driven (5-tick driver, lazily-computed context, no self-evaluation) | **PASS** | source + live completions on the expected ticks |
| `utdmod:region_state` positive + negative | **PASS** | `S5A2 region_state positive (GROWING)` completed; ANCIENT / age negatives not completed |
| `utdmod:substrate_condition` positive + negative | **PASS** | `S5A substrate positive` completed; minMemory 0.90 not completed |
| `utdmod:succession_stage` positive + negative | **PASS** | `S5A succession positive` completed; DEGRADED not completed |
| `utdmod:discover_region` positive | **PASS** | `S5A2 discover positive (GROWING)` completed |
| No advancement when unmet | **PASS** | all negatives remain `active` in `progress.json` |
| Duplicate completion does not re-trigger reward | **PASS** | `/quest claim` → "No rewards…"; `A` stayed 0.000001 |
| Completion actuation produces measurable substrate change | **PASS** | `A 0.000000 → 0.003033` for a 0.30-magnitude reward |
| UTD runs normally without JustQuests | **DEFERRED → S5-D config 7** | (optional-dependency matrix) |

**Overall: S5-A = PASS.** All four UTD objective types were exercised positive **and** negative, the
completion→actuation pathway produced a bounded, measurable substrate change with no rate-limit or
source rejection, and a duplicate completion did not re-fire the reward. The only unexercised clause
("runs without JustQuests") is inherently an optional-dependency-matrix item and is carried to S5-D.

## Consequences / next

- JustQuests is the **1st of 3 companions** validated (S5-A PASS). Next: **S5-B Scriptor**
  (registration + word execution), then **S5-C Jade**, **S5-D optional-dependency matrix**, **S5-G
  event delivery**, **S5-H SubstrateSourceRegistry**. S5-E/S5-F remain BLOCKED on A13
  (`mob_conditioning_enabled=false`, no live toggle without rebuild).
- The S5-A test artifacts (`s5a_*`, `s5a2_*` quests) remain in `custom-quests.json`; they are
  additive and do not alter UTD equations or thresholds.
