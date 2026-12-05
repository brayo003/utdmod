# S3-B — Forestry disturbance surface treatment — Session 01 live run

Status: **EXECUTED — GATE NOT PASSED (BLOCKED)**
Recorded: 2026-12-04
World: `world_s3b_fresh` (seed `1393577848007321342`)
Dimension: `minecraft:overworld`
Verdict: **Disturbance really occurred; the surface treatment did not. S3-B acceptance
criteria are not reachable in the deployed baseline. This is a model-reachability
result, not a build failure and not a harness artefact.**

This file separates three things that are easy to conflate:

1. **Raw measurements** — censuses, region counters, telemetry. These are facts.
2. **Interpretation** — what the measurements mean for each acceptance criterion.
3. **Blocker** — the Section 13 change that would alter reachability was *not* applied
   and is *not* in the deployed jar.

---

## 1. Provenance and environment

| item | value |
|---|---|
| Branch | `defect-correction-baseline` |
| HEAD | `a63713efcdd286e643ed9a331043da7b9556f75f` |
| Working tree | 46 modified/untracked entries (see `FINAL_REPORT.md` §5) |
| Deployed server jar | `utdmod-1.4.0-road-ecology.jar` |
| Server jar SHA-256 | `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e` |
| Deployed build id | `20261130_173305` |
| Deployed git commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` (`dirty=true`) |
| Minecraft / Fabric | 1.20.4 / Fabric Loader 0.18.1, Fabric API 0.97.3 |
| Server RCON | `127.0.0.1:25575` |
| Client | Baritone 1.10.4, `utdmod 1.4.0-road-ecology`, `localhost:25565` |
| Player | `Dev` (UUID `380df991-f603-344c-a090-369bad2a924a`) |

The deployed jar was verified **not** to contain the uncommitted recovery-latency
symbols (`RECOVERY_LATENCY_BASE_TICKS`, `RECOVERY_LATENCY_TICKS_PER_PROGRESS`,
`lastDisturbance`); a separate working-tree `build/libs` jar does. All results below
therefore describe the **baseline** model, not the unapproved patch.

## 2. Player preparation (campaign-compliant)

Recorded in `player_prep.json` (gametime 57118). Spawn `-576, 67, -224`, plains.

- Gamemode survival.
- Night Vision + Saturation only (long-duration ambient effects, no particles).
- No Haste / Strength / Speed / Jump Boost.
- Unenchanted diamond axe, pickaxe, shovel; shears; 64 torches; 64 cooked beef;
  compass; clock.
- `doDaylightCycle=false`, time 1000, `weather clear 1000000`.

Screenshot: `screenshots/prep_plains.png`.

## 3. Region establishment

One treatment region was formed at treatment chunk **(-33,-15)** (forest; centre
`-520, 70, -232`) using the documented server-side setup lever
`/utdquest actuate 2.0` (issued three times). The exact command output is not in
the server log; the established region is directly evidenced by RCON.

Live region at end of disturbance window (gametime 103474, `final_state.json`):

```
[UTD-REGION] identity=2 chunks=21 maturity=0.3021 age=1916
  centroid=-32.62,-14.90  state=DORMANT
  history trees=26 mined=123 fires=0 structures=0 animals=0 crops=0
[UTD-ECOLOGY-REGION] identity=2
  succession=stage=HEALTHY degradation=0.0000
  ground=0.0195 vegetation=0.9833 regeneration=1.0000 stability=0.9989
  visual_exposed=0 visual_thinned=0 visual_dead_bush=0 visual_ancient=0
```

Region onset and growth were observed across the session (identity 1 → identity 2;
4 → 7 → 8 → 12 → 21 chunks). The **final 21-chunk region includes `-34,-15` but not
the control chunk `-35,-15`** (members: `-34,-17 … -34,-13`, `-33,-18 … -33,-12`,
`-32,-17 … -32,-13`, `-31,-16 … -31,-13`).

## 4. Harness intervention: failed (LIVE-ONLY actuator defect)

Command:

```
/utdharness start mining "minecraft:oak_log" 100 0 -3
```

Accepted:

```
[UTD] Started experiment utd-1-mining (MINING) target=(-33,-15)
      operator=client-linked baritone operator (player=380df991-…)
```

Result (`utd-1-mining_report.md`, `utd-1-mining_record.json`):

| field | value |
|---|---|
| final_state | **FAILED** |
| completion_reason | `intervention timed out` |
| requested | 100 `minecraft:oak_log` |
| blocks_removed | **0** |
| trees removed | **0** |
| transport_state at verification | `RUNNING` |
| baritone_available | `true` |
| verify `resulting_state` | `minecraft:air` (nothing mined) |
| start_tick / end_tick | 40105 / 44906 (observation clock) |
| control chunk in record | `-33,-18` (later found to be **aquatic** — record design flaw) |

The player never moved during the harness run: position stayed
`-527.51, 70.0, -239.48` for the whole 3,600-tick intervention window.
`provenance_id` in the record reads
`complete=false;verified=false` because the deployed jar is a dirty build.

**Classification (Section 13):** this is a real **LIVE-ONLY** actuator failure of the
client-linked harness runner (server accepts, client task never starts/executes).
It is not evidence about the ecology model. The uncommitted
`HarnessInterventionClient` change (start grace 20→90 s) was *not* used, because
it is part of the unapproved working-tree set.

## 5. Documented fallback: direct Baritone mining

Because the campaign's harness could not actuate, mining was performed through
Baritone chat (`#mine minecraft:oak_log`) after `#set allowBreak true`. This is a
**documented deviation**, not a silent substitution: the harness report is retained
as the failed actuator evidence, and the fallback is recorded here.

- Burst 1: `#mine minecraft:oak_log` from `-527.51,70,-239.48`; player moved and
  felled trees; stopped with `#stop` at gametime 86398.
- Burst 2: `tp Dev -520 70 -232`, then `#mine minecraft:oak_log`; ran ~50 s; stopped.
- Region history advanced from `trees=0 mined=0` to `trees=26 mined=123`.

This proves **actual disturbance was delivered to the region**. The delivered rate
is ≈0.1–0.15 trees/s (26 trees over the disturbance window), consistent with the
prior measured 0.140 trees/s.

## 6. Block-for-block surface census (treatment vs control)

Census = topmost non-air, non-cover block per column over Y 95→49, plus cover scan.
Script: `s3b/scan_chunk.py`. Raw JSON per chunk is retained.

### 6.1 Treatment chunk `(-33,-15)` — before vs after

| surface block | T0 (gt 74971) | POST (gt 92081) | Δ |
|---|---:|---:|---:|
| grass_block | 252 | 252 | 0 |
| dirt | 4 | 4 | 0 |
| coarse_dirt | 0 | **0** | 0 |
| gravel | 0 | **0** | 0 |
| dead_bush | 0 | **0** | 0 |
| log_blocks | 22 | 22 | 0 |
| tree_columns | 5 | 5 | 0 |

| cover | T0 | POST |
|---|---:|---:|
| short_grass | 38 | 39 |
| fern | 10 | 12 |
| moss_carpet | 7 | 7 |
| poppy | 1 | 1 |
| dandelion | 1 | 1 |
| cornflower | 2 | 2 |
| oak_sapling | 0 | 1 |

**The treatment chunk's ground did not change at all.** Cover *increased* slightly
(+1 short_grass, +2 fern, +1 sapling) — the opposite of thinning. This is despite
the region recording 26 felled trees and 123 mined blocks.

### 6.2 Mining-affected chunk `(-32,-15)` — post only

Post census at gt 93062: 249 grass_block, 7 dirt, 0 coarse_dirt, 0 gravel,
0 dead_bush, 28 log_blocks, 13 tree_columns, plus mixed flowers/fern.
No T0 census exists for this chunk, so no delta can be asserted; it is reported only
to show that the disturbance was spatially broad and that still **no mining-style
GRAVEL or forestry-style COARSE_DIRT appeared**.

### 6.3 Control chunk `(-35,-15)` — single census, outside region

Post-window census at gt 93837: 248 grass_block, 8 dirt, 0 coarse_dirt, 0 gravel,
0 dead_bush, 10 log_blocks, 2 tree_columns, 20 short_grass. Forest biome confirmed
(`execute if biome -552 70 -232 minecraft:forest` → `Test passed`); the chunk is
**never a member of region identity 2**.

Honest limitation: **there is no pre-intervention control census.** The initially
chosen control `(-33,-18)` proved to be an aquatic chunk (239 water, 17 grass at both
timepoints) and was rejected as not same-biome. The valid forest control was selected
*after* the disturbance window. The control is therefore an **out-of-region control
chunk, not an a-priori independent control region**; the "independent control region"
requirement is not satisfied.

### 6.4 Rejected aquatic candidate `(-33,-18)`

T0 (gt 76096) and POST (gt 87953) are identical: 239 water, 17 grass, 0 logs,
0 covers. This is a stable untouched chunk, but it is not a same-biome forestry
control, so it cannot support the S3-B control claim.

## 7. Live stage / degradation observations

Burst-2 monitor: 88 samples over 50 s (`s3b/burst2_monitor.json`).

- Region stage: **`HEALTHY` in all 88 samples.**
- Maximum region degradation observed: **0.0667** (stage `HEALTHY`; threshold to
  `EARLY_DISTURBANCE` is progress ≥ 1.0, to `SEVERELY_DEGRADED` ≥ 3.0).
- `visual_exposed=0`, `visual_thinned=0`, `visual_dead_bush=0`, `visual_ancient=0`.
- Final region: `degradation=0.0000`, `ground=0.0195`, `vegetation=0.9833`,
  `stability=0.9989`.

No COARSE_DIRT, GRAVEL or DEAD_BUSH was ever observed, by block census or by the
region's own visual counters.

## 8. Acceptance criterion matrix (truthful)

| # | S3-B acceptance criterion | Result | Evidence |
|---|---|---|---|
| 1 | COARSE_DIRT appears where GRASS_BLOCK was exposed | **FAIL** | treatment ground identical: 252 grass / 4 dirt before and after; coarse_dirt=0 |
| 2 | GRAVEL does not appear (mining-only) | **PASS (vacuous)** | gravel=0, but no treatment fired at all, so this is not evidence the type separation works |
| 3 | DEAD_BUSH appears at STRAINED+ severity, not HEALTHY | **NOT EXERCISED / FAIL** | stage never left HEALTHY; dead_bush=0 |
| 4 | Pattern is irregular (VisualPattern intactness) | **NOT EXERCISED** | no surface treatment to inspect |
| 5 | Recovery begins within 2,000 ticks of disturbance stopping | **NOT EXERCISED (vacuous)** | there was no degradation to recover; stability 0.9989 is absence of effect, not recovery |
| 6 | Recovery is visibly staged (ground before cover) | **NOT EXERCISED** | no scar/regrowth sequence observed |
| 7 | Control unchanged | **PARTIAL** | control `(-35,-15)` outside region and surface intact, but no pre-intervention control census and not an independent region |
| 8 | Progress reaches SEVERELY_DEGRADED | **FAIL** | max degradation 0.0667; stage HEALTHY throughout |
| 9 | ANCIENT treatment exercised | **NOT EXERCISED** | ANCIENT rule needs maturity > 2.25 AND age > 3200; region reached maturity 0.30, age 1916 |

**Gate verdict: NOT PASSED.**

## 9. Root cause of non-reachability (unchanged from Run 1)

This run reproduces the prior arithmetic (`SESSIONS/session-00/S3B_DIAGNOSIS_RUN1.md`,
`diagnosis_part2_arithmetic.json`):

- Disturbance gain per average tree ≈ +0.1489 progress.
- A full recovery step drains ≈ −0.1598.
- Local step cadence ≈ 1.262 steps/s → break-even ≈ **1.354 trees/s**.
- Baritone delivery is ≈ **0.14 trees/s** (this run ≈0.1–0.15), i.e. ≈10 % of
  break-even, ≈9.7× short.
- Even with zero recovery, reaching progress 3.0 needs ≈20 average trees *without
  intervening recovery*. Recovery runs continuously between impulses, so the gain
  is wiped before the next impulse.

This is **not** a source regression introduced in this session, and it is **not**
fixed by the harness (the harness never delivered blocks). It is a property of the
baseline `SuccessionModel` rates and the achievable player delivery rate.

## 10. Section 13 classification

- **Reachability failure** → `TEST-DESIGN`/model-reachability finding. It is already
  documented; no further source change is permitted without owner approval.
- **Harness timeout** → `LIVE-ONLY` actuator defect (client-linked runner starts but
  removes 0 blocks). Logged, not fixed here.
- **The only known change that would alter S3-B reachability** is the uncommitted
  recovery-latency patch in `SuccessionModel.java` / `SuccessionState.java`
  (`RECOVERY_LATENCY_BASE_TICKS=300`,
  `RECOVERY_LATENCY_TICKS_PER_PROGRESS=250`, persisted `lastDisturbance`). It changes
  ecological succession rates and therefore **requires owner approval under
  Section 13.2 (MUST STOP AND REPORT)**. It was not applied and is not in the
  deployed jar. It is treated as an unauthorised working-tree change, not as evidence.

## 11. What this run does establish

- The tension/substrate runtime is live and driven by actual player disturbance:
  non-zero field terms, region formation, `trees=26`, `mined=123`,
  `blocks_applied=837`, `spatial_exchange_events=25971`.
- Forestry disturbance reaches the region's history counters.
- The baseline model does **not** convert that disturbance into a degraded stage or a
  surface treatment at achievable delivery rates.
- The harness is unreliable; direct Baritone is a working fallback (documented).

## 12. What this run does not establish

- That COARSE_DIRT / DEAD_BUSH / ANCIENT behaviour is correct or incorrect.
- That recovery timing or staging works (nothing degraded).
- That the control is unchanged relative to a pre-intervention baseline (none taken).
- Any claim about the unapproved recovery-latency patch.

## 13. Raw artefacts (this session)

| artefact | contents |
|---|---|
| `s3b/census_T0_treatment.json` | treatment pre census (gt 74971) |
| `s3b/census_post_treatment.json` | treatment post census (gt 92081) |
| `s3b/census_T0_control.json` | rejected aquatic candidate pre (gt 76096) |
| `s3b/census_post_control.json` | rejected aquatic candidate post (gt 87953) |
| `s3b/census_post_mined32.json` | mined chunk `(-32,-15)` post (gt 93062) |
| `s3b/census_control_valid.json` | valid control `(-35,-15)` (gt 93837) |
| `s3b/scan_chunk.py` | census classifier |
| `s3b/pre_state.json` | substrate/region state before mining |
| `s3b/post_mining_state.json` | region/chunk state after burst 1 |
| `s3b/burst2_monitor.json` | 88-sample stage/degradation series |
| `s3b/mining_monitor_1.json` | 12-sample trees/mined/field series |
| `s3b/final_state.json` | end-of-session region + ecology |
| `s3b/harness_start.txt` | harness acceptance line |
| `s3b/harness_status_polls.json` | harness status polling |
| `s3b/utd-1-mining_report.md` / `_record.json` | failed harness report/record |
| `screenshots/prep_plains.png` | prepared player |
| `screenshots/s3b_focus.png` | mining area |
| `screenshots/s3b_mining_after_start.png` | harness start state |
