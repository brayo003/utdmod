# S3-B Evidence Report — Forestry Disturbance Surface Treatment

**Run:** 1 (resumed at S3-B)
**World:** `world_run1_s3b` (fresh, seed `20261205`)
**Date:** 2026-12-05
**Branch / HEAD:** `defect-correction-baseline` / `a63713efcdd286e643ed9a331043da7b9556f75f`
**Jar (server = client):** `utdmod-1.4.0-road-ecology.jar`, sha256 `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605`, size 3,043,075 B (rebuilt from the current working tree)
**Versions:** Minecraft 1.20.4, Fabric Loader 0.18.1, Fabric API 0.97.3+1.20.4, Java 17.0.17, Baritone 1.10.4

This report is additive. Prior S3-B attempts and their reports (`S3B_RERUN4`, `S3B_FINAL_*`, etc.) are preserved unchanged.

---

## 1. World and setup

| item | value |
|---|---|
| level-name | `world_run1_s3b` |
| seed | `20261205` (confirmed by RCON `seed`) |
| initial spawn | forest at `4.5, 74, 0.5` (acceptable biome) |
| relocated target | dark forest around `-480, 384` (dense dark-oak; dominant log = `minecraft:dark_oak_log`) |
| `setworldspawn` | `-472, 72, 392` |
| clock | `time set day`, `gamerule doDaylightCycle false` (only permitted gamerule change) |
| weather | untouched (`doWeatherCycle` left `true`) |
| player effects/items | Haste V, Resistance II, Regeneration I, Saturation I; netherite axe/pickaxe/shovel/sword; 16 beef; 64 torches |
| treatment chunk | `(-30,24)` — pre-count 228 `dark_oak_log` blocks |
| control chunk | `(-28,25)` — same dark-forest biome, grass-dominated, no trees cut |

The relocation loaded destination chunks early; this is recorded (protocol §12.1) and the destination is not used as an S2-A/S4-A initialisation chunk.

## 2. Treatment vs control pre-state (T0)

Surface census (`s3_surface_census.py`, topmost non-air skipping canopy/cover):

| chunk | grass | dirt | unclassified | short_grass | fern |
|---|---|---|---|---|---|
| treatment `(-30,24)` | 219 | 23 | 14 | 12 | 0 |
| control `(-28,25)` | 248 | 8 | 0 | 13 | 0 |

Substrate at T0:
- treatment `(-30,24)`: `regionalIdentity=none`, `localDisturbance=0.748`, field `A=0 M=0 D=0.00066 B=0.00036 S=0.5 T=0.00016`.
- control `(-28,25)`: no substrate state, `regionalIdentity=none`, `localDisturbance=0`.

The treatment's `localDisturbance=0.748` is the small residual from the player entering the chunk (movement exposure), not from mining.

## 3. Intervention 1 — `utd-1-mining` (the primary gate run)

Command (client chat, RCON cannot issue player commands):
`/utdharness start mining "minecraft:dark_oak_log" 100 2 1`
(control offset `2,1` ⇒ harness control chunk `(-28,25)`, matching the independently censused control.)

| field | value |
|---|---|
| start_tick | 22,337 |
| BASELINE → INTERVENTION | 23,538 |
| intervention terminal | 24,815 (`state=COMPLETED`, `baritone task stopped`) |
| OBSERVATION → RECOVERY | 26,016 |
| RECOVERY → COMPLETED | 29,616 |
| client-visible evidence | `[Baritone] Have 100 valid items` (06:27:49) |
| **server ledger** | **`blocks_removed=104`, requested `100`, `verified=true`, `affected_chunks=[-30,24]`** |
| final_state | COMPLETED (`recovery complete`) |

The independent server-side ledger (`PlayerBlockBreakEvents.AFTER` → `InterventionBlockLedger`) now credited 104 in-chunk removals. This resolves the prior failure mode where the same harness reported `observed_removals=0` and timed out: the previous deployed jar predated the harness fixes, and the previous target chunk did not contain the requested block type.

### Disturbance type (source-recorded)

Semantic telemetry contains **104 FORESTRY perturbation events** for chunk `(-30,24)`:
- `mature_tree` magnitude `0.025` (first log of a tree)
- `felled_log` magnitude `0.015` (subsequent logs of the same tree)

This satisfies S3-B step 4 (disturbance type = **FORESTRY**). The live `Breakdown[...]` display later reads `F=0.0` only because the per-step breakdown has decayed to zero by the time of the final query; the per-event telemetry is authoritative.

### Recovery (harness-measured)

| metric | value |
|---|---|
| peak activation tick | 24,313 |
| time to peak | 775 ticks |
| recovery start | 26,016 |
| disturbance stopped (`baritone task stopped`) | 24,815 |
| **recovery onset after disturbance stop** | **1,201 ticks (< 2,000)** |
| residual fraction of peak | 8.02e-8 |

## 4. Intervention 2 — `utd-2-mining` (continue-cutting step)

Same command again on the same chunk to follow S3-B step 6 ("continue cutting until SEVERELY_DEGRADED").

| field | value |
|---|---|
| start_tick | 35,893 |
| end_tick | 40,694 |
| final_state | **FAILED** (intervention timed out) |
| ledger | `blocks_removed=0`, `verified=false`, `affected_chunks=[]` |
| client | `[Baritone] Have 100 valid items` |

Interpretation: the treatment chunk had been effectively exhausted by run 1 (228 → ~124 → ~24 logs), so Baritone obtained its 100 items outside the target chunk; the in-chunk ledger correctly credited 0 and refused to launder it into a success. This is the ledger behaving as designed, and it is recorded as a FAILED supplementary run, not as successful treatment evidence.

## 5. Post-state (after both cuts)

| chunk | grass | dirt | unclassified | short_grass | fern | coarse_dirt | gravel | dead_bush |
|---|---|---|---|---|---|---|---|---|
| treatment `(-30,24)` T_final2 | 214 | 11 | 31 | 23 | 10 | **0** | **0** | **0** |
| control `(-28,25)` T_final2 | 248 | 8 | 0 | 13 | 0 | 0 | 0 | 0 |

The unclassified treatment columns are concentrated at `y ≤ 65`, i.e. in the access pits Baritone cut to reach logs (below the natural surface), not ecological surface treatment.

Region after the run (`/utdserver ecology`):
`identity=1 chunks=5 state=DORMANT maturity=0.0511 age=500 stress=0 succession=stage=HEALTHY degradation=0.0000 ground=0.3392 vegetation=0.9787 regeneration=1.0000 stability=0.4776 history=trees=5 mined=100`
Visual counters: `visual_exposed=0`, `visual_thinned=0`, `visual_dead_bush=0`, `visual_scars=0`, `visual_restored=94→114`, `visual_regrown=160→221`, `visual_ancient=0`, `blocks_applied=254→335`.

Target chunk field at final query: `A=0.0000 M=0.2955 D=0.0154 B=0.1802 S=0.5000 T=0.0707` (regional `meanT≈0.039`).

Thresholds (read from source, not assumed): `CHUNK_STRAINED_THRESHOLD=0.35`, `CHUNK_FRACTURED_THRESHOLD=0.60`, `ECOLOGY_ESCALATION_THRESHOLD=0.45`.

## 6. Control independence

- Control `(-28,25)` remains `regionalIdentity=none` with **no substrate state** after both runs.
- Treatment `(-30,24)` is a member of `regionalIdentity=1`.
- The control surface census is byte-for-byte unchanged T0 → T_final2 (`grass=248, dirt=8, short_grass=13`).
- Therefore the control is both spatially separate and region-independent of the treatment.

## 7. Acceptance matrix (S3-B)

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | Fresh disposable world | **PASS** | seed 20261205, new level-name, no prior region state |
| 2 | Treatment + independent control established before intervention | **PASS** | two chunks censused; control `identity=none` |
| 3 | Pre-intervention block census both regions | **PASS** | `treatment_t0.json`, `control_t0.json` |
| 4 | Initial regional/local substrate state | **PASS** | `pre_intervention_state.txt` |
| 5 | Forestry disturbance actually delivered through harness + Baritone | **PASS** (run 1) | 104 in-chunk removals, `[Baritone] Have 100 valid items` |
| 6 | Actual world change independently observed | **PASS** | server ledger `blocks_removed=104`, logs removed from chunk |
| 7 | Disturbance type = FORESTRY | **PASS** | 104 semantic FORESTRY events |
| 8 | COARSE_DIRT appears where grass exposed | **FAIL** | 0 coarse_dirt in post census |
| 9 | GRAVEL does not appear (forestry only) | **PASS** | 0 gravel |
| 10 | DEAD_BUSH at STRAINED+ | **NOT EXERCISED** | region never reached STRAINED (T ≤ 0.071 < 0.35) |
| 11 | Irregular (non-rectangular) pattern | **NOT EXERCISED** | no exposure treatment occurred |
| 12 | Recovery begins within 2,000 ticks of disturbance stop | **PASS** | 1,201 ticks |
| 13 | Recovery visibly staged | **PASS (partial)** | `visual_restored` precedes/with `visual_regrown`; no exposed stage to reverse |
| 14 | Control unchanged | **PASS** | identical census |
| 15 | ANCIENT treatment explicitly exercised | **NOT EXERCISED** | maturity 0.0511 / age 500 vs required `>2.25` / `>3200` |
| 16 | Player-placed blocks not overwritten | **NOT EXERCISED** | no player build placed during run |
| 17 | Screenshots + exact before/after block states | **PASS** | `screenshots/`, census JSONs |

**Overall S3-B verdict: FAIL** — the forestry causal chain (delivery → FORESTRY event → substrate/ecological response → recovery) is demonstrated end-to-end, but the required **degradation surface treatment (COARSE_DIRT / DEAD_BUSH)** did not occur in a fresh healthy region, so the surface-treatment acceptance is not met. This is not a harness or telemetry failure.

## 8. Root-cause observation (no tuning performed)

In a fresh `DORMANT` region the 100-log cut raises mean tension only to ≈0.071, far below `CHUNK_STRAINED_THRESHOLD=0.35`. The ecology policy then takes the `DORMANT` "recovery" branch because `history.mined ≥ 80` with sustained low tension, producing restoration/regrowth (`visual_restored`, `visual_regrown`) instead of `EXPOSE_DIRT`. `visual_exposed` never increments, so no coarse dirt/dead bush is selected.

This is recorded as a live behavioural observation. No equation, coefficient, threshold, rate or default was changed. Whether "a healthy fresh region recovers rather than degrading after one forestry cut" is intended behaviour or a semantic defect requires an owner decision; see `S3B_LIVE_OBSERVATION_ADDENDUM.md`.

## 9. Evidence manifest (this directory)

- `census/treatment_t0.json`, `census/control_t0.json` — pre-intervention
- `census/treatment_final.json`, `census/control_final.json` — after run 1
- `census/treatment_final2.json`, `census/control_final2.json` — after run 2
- `logs/pre_setup.txt`, `logs/pre_intervention_state.txt`, `logs/post_run_state.txt`
- `logs/run1_server.log` (full server log, 1.68 MB)
- `utd-1-mining-report.md`, `utd-2-mining-report.md`
- `screenshots/pre_forestry_overview.png`, `screenshots/post_forestry_overview.png`
- Live telemetry (server-side, retained under `runtime/server/`):
  - `utd_logs/semantic_telemetry/2026-12-05T06-11-19/semantic.jsonl` (137 MB; 104 FORESTRY events)
  - `logs/utd_experiments/2026-12-05T06-06-15/experiment.jsonl` (84 MB)
  - `utd_logs/causal_mutations/cmt-1796439975724/mutations.jsonl` (8 MB)
