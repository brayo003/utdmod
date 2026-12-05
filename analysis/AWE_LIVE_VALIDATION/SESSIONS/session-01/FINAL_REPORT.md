# FINAL REPORT — UTD live Minecraft validation, Run 1 (Session 01)

**Date:** 2026-12-04
**Specification:** `demo/slim/live_campaign` v2 + amendments
**World:** `world_s3b_fresh` (seed `1393577848007321342`)
**Build under test:** `utdmod-1.4.0-road-ecology.jar`
SHA-256 `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e`
(build `20261130_173305`, commit `6a997755b235f5bd84590bc8d583b8cd8560973e`, `dirty=true`)
**Repo:** `defect-correction-baseline`, HEAD `a63713efcdd286e643ed9a331043da7b9556f75f`
**Campaign status:** **STOPPED at S3-B; S3-B NOT PASSED; S3-F PARTIAL.**

> **File-scope note (preservation):** the pre-existing top-level
> `analysis/AWE_LIVE_VALIDATION/FINAL_REPORT.md` (2026-11-24) is a historical
> Run-1 report for an earlier build. It was **not overwritten**. This file is the
> authoritative report for the 2026-12-04 Session 01 run.

---

## 1. Result in one paragraph

The deployed baseline runtime is live and genuinely substrate-driven: player mining
formed a 21-chunk region, populated substrate fields, produced 26 felled trees and
123 mined blocks, and drove world rain from ecological stress. But the S3-B
forestry surface treatment did **not** appear: the treatment chunk's ground was
block-for-block identical before and after (252 grass / 4 dirt, 0 coarse_dirt,
0 dead_bush), the region stage never left `HEALTHY`, and peak region degradation was
0.0667 (SEVERELY_DEGRADED needs ≥3.0). This is the same model-reachability limit
diagnosed previously (break-even ≈1.354 trees/s vs ≈0.10–0.15 trees/s delivered);
the one uncommitted change that would alter it is a recovery-latency patch that
changes ecological rates and therefore requires owner approval. S3-F rain onset is
demonstrated and isolated from vanilla, but the stop half, hysteresis, thunder, and
strict regional attribution were not exercised, so S3-F is not passed. The research
harness failed (0 blocks); direct Baritone was the documented fallback. No source
change was made in this session.

## 2. What was actually run (live) vs. what was not

### Live, this session

- Prepared player `Dev` on plains (survival, Night Vision + Saturation only,
  unenchanted tools; `player_prep.json`, `screenshots/prep_plains.png`).
- Formed treatment region at `(-33,-15)` with `/utdquest actuate 2.0`.
- Ran the campaign harness `utd-1-mining` (accepted, then **failed**: 0 blocks).
- Ran direct Baritone `#mine minecraft:oak_log` (two bursts); delivered real
  disturbance; region history `trees=26 mined=123`.
- Took block-for-block surface censuses of treatment, mined and control chunks.
- Monitored region stage/degradation across 88 samples.
- Traced weather source and ran a vanilla control, a UTD-only isolation probe, and
  three forced-clear re-assertion cycles.

### Not run, this session

- Gradle test suite / offline verification / AWE-7 digest. Those PASSED in the prior
  offline completion package (`OFFLINE_COMPLETION/`, 1,514 tests) but were **not
  re-executed** here and do **not** validate the current dirty working tree.
- S3-B ANCIENT, SEVERELY_DEGRADED, recovery timing/staging (unreachable; see §4).
- S3-F stop half, hysteresis, thunder (conditions not reached; see §5).
- Any change to production source. **No source file was edited this session.**

## 3. S3-B — forestry surface treatment

Full detail: `SESSIONS/session-01/S3B_SESSION01.md`.

### Disturbance delivery

| item | value |
|---|---|
| harness `utd-1-mining` | **FAILED**, `intervention timed out`, 0 blocks, player never moved |
| fallback | direct Baritone `#mine`, two bursts |
| region history at end | `trees=26 mined=123` |
| region at end | identity 2, 21 chunks, `state=DORMANT`, maturity 0.3021, age 1916 |

### Surface census — treatment `(-33,-15)`

| block | before (gt 74971) | after (gt 92081) |
|---|---:|---:|
| grass_block | 252 | 252 |
| dirt | 4 | 4 |
| coarse_dirt | 0 | **0** |
| gravel | 0 | **0** |
| dead_bush | 0 | **0** |
| logs / tree columns | 22 / 5 | 22 / 5 |
| short_grass / fern | 38 / 10 | 39 / 12 |

Cover slightly *increased*; nothing was thinned or exposed. The region's own visual
counters agreed: `visual_exposed=0`, `visual_thinned=0`, `visual_dead_bush=0`,
`visual_ancient=0`.

### Control

Valid forest control `(-35,-15)` (32 blocks west, never a region member): 248 grass,
8 dirt, 0 coarse_dirt, 0 gravel, 10 logs, 2 tree columns, 20 short_grass. The
initially chosen control `(-33,-18)` was aquatic and rejected. **Limitation:** the
valid control was censused only after the disturbance window (no pre-intervention
control census), and it is an out-of-region chunk, not an independent region.

### Criterion verdict

| criterion | result |
|---|---|
| COARSE_DIRT where grass exposed | **FAIL** |
| GRAVEL absent | PASS (vacuous) |
| DEAD_BUSH at STRAINED+ | NOT EXERCISED / FAIL |
| irregular pattern | NOT EXERCISED |
| recovery within 2,000 ticks | NOT EXERCISED (vacuous) |
| staged recovery | NOT EXERCISED |
| control unchanged | PARTIAL |
| SEVERELY_DEGRADED reached | **FAIL** (max degradation 0.0667) |
| ANCIENT treatment | NOT EXERCISED |

**S3-B: NOT PASSED.**

## 4. Root cause and Section 13 status

Prior arithmetic (unchanged): tree gain ≈ +0.1489 progress; full recovery drain
≈ −0.1598; cadence ≈1.262 steps/s → break-even ≈1.354 trees/s; delivered
≈0.14 trees/s (≈9.7× short). This run delivered ≈0.10–0.15 trees/s with the same
outcome. With continuous recovery between impulses the progress never accumulates.

**The only identified change that would alter S3-B reachability** is the uncommitted
recovery-latency patch (`SuccessionModel.java` / `SuccessionState.java`:
`RECOVERY_LATENCY_BASE_TICKS=300`,
`RECOVERY_LATENCY_TICKS_PER_PROGRESS=250`, persisted `lastDisturbance`). It changes
ecological succession rates, so under **Section 13.2 it MUST STOP AND REPORT to the
owner**; it was not applied, not built, and is not in the deployed jar. It must not be
presented as evidence of the baseline model.

**Harness failure** is classified **LIVE-ONLY**: the client-linked runner acknowledges
the task (`transport_state=RUNNING`, `baritone_available=true`) but removes 0 blocks
and times out at 3,600 ticks. It is retained as a defect observation, not folded into
the S3-B result.

## 5. S3-F — weather coupling

Full detail: `SESSIONS/session-01/S3F_WEATHER_ATTRIBUTION.md`.

Source: `RegionalWeatherCoordinator` (not the no-op `WeatherActuator`) sets
world-level rain/thunder. Thresholds: rain start stress 0.38 / stop 0.30; start
stability 0.72 / stop 0.80; thunder stress 0.62 / 0.55, activation 0.35, transport
0.12.

- **Rain onset demonstrated:** mean substrate stress rose 0.08 → 0.86; 27/30 loaded
  chunks exceeded 0.38; 6,116 `START_RAIN` decisions logged (first tick 61,905).
- **Isolated from vanilla:** with `doWeatherCycle=false` and `clearWeatherTime`
  frozen, UTD alone held `raining=1` for the whole 12-sample probe (`rainTime=0`).
- **Three forced-clear re-assertions:** rain returned within 5 s in all three cycles.
- **Vanilla control:** with `doWeatherCycle=true`, world rain appeared exactly when
  vanilla `clearWeatherTime` hit 0, with a fresh vanilla `rainTime≈21,559`; this was
  vanilla, not UTD.
- **Not exercised:** STOP_RAIN (stress never fell below 0.30, stability never reached
  0.80), thunder (activation ≈0 and transport ≤0.08, below 0.35/0.12; no
  `START_THUNDER`), hysteresis at the stop boundary.
- **Attribution limitation:** weather is one world-level flag; the mean is over all
  loaded chunks, not the treatment region. "Weather tracks regional (not global)
  state" is **NOT MET** as written.

**S3-F: PARTIAL / INCONCLUSIVE.** Onset is proven; the full ≥3-cycle hysteresis and
thunder are not.

## 6. Client / Baritone / harness evidence

- Client log confirms Minecraft 1.20.4, Fabric Loader 0.18.1, `baritone 1.10.4`,
  `utdmod 1.4.0-road-ecology`, connected to `localhost:25565`.
- Direct Baritone `#mine` works and moves the player; the harness wrapper does not.
- The harness record's provenance is `complete=false;verified=false` because the
  deployed jar is a dirty build — flagged, not hidden.
- The uncommitted `HarnessInterventionClient` start-grace change (20 s → 90 s) was
  **not** used; it belongs to the unapproved working-tree set.

## 7. Uncommitted / unauthorised changes (Section 13.2)

- 46 uncommitted entries exist (30 modified tracked files + 16 untracked entries).
- The **recovery-latency** patch in `SuccessionModel`/`SuccessionState` is an
  unapproved simulation-semantic change. It is **not** in the deployed jar.
- Other uncommitted changes (e.g. `HarnessInterventionClient`,
  `RegionEcologyManager`, tension classes, tests) were **not** individually
  adjudicated as owner-approved in this session. They must not be assumed authorised
  merely because they exist in the tree.
- No new source change was made during this run.

## 8. Configuration and environment controls

- Server: `analysis/AWE_LIVE_VALIDATION/runtime/server`, RCON `localhost:25575`.
- World: `world_s3b_fresh`, seed `1393577848007321342`.
- Player: survival; Night Vision + Saturation only; unenchanted diamond tools;
  `doDaylightCycle=false`, time 1000.
- Weather probing used `doWeatherCycle=false` + large `clearWeatherTime` for
  isolation; state restored to `doWeatherCycle=true`, `weather clear 6000`
  (gametime 103143).
- **Configuration hazard flagged:** while `doWeatherCycle=true`, vanilla can
  override/race UTD's world-level weather because UTD never writes `rainTime`.

## 9. Blocked criteria and remaining Stage 3 status

- **S3-B full gate — BLOCKED.** Cannot reach SEVERELY_DEGRADED / ANCIENT / recovery
  staging under baseline rates at achievable delivery rates. Needs an owner decision
  on the recovery-latency change (and possibly on a higher-delivery actuator).
- **S3-F — PARTIAL.** Needs a run where stress is allowed to decay below 0.30 and
  stability rise above 0.80, and where activation/transport exceed 0.35/0.12, to
  exercise STOP_RAIN, hysteresis, and thunder.
- **Not exercised at all this session:** S3-C, S3-D, S3-E, S3-G, S3-H…S3-L,
  S4-A…S4-G, S5-A…S5-H, S6-A…S6-D.
- Prior offline achievements (Stages 1–2, S3-A, offline suite PASSED) stand but do not
  establish S3-B or S3-F.

## 10. Engineering readiness (honest)

| area | assessment |
|---|---|
| Substrate/tension runtime live | **Operational** — fields, regions, crystallisation, actuators observed |
| Region formation/stability | **Operational but identity churn** (1→2; 4→21 chunks) |
| Forestry surface treatment | **Not demonstrated at achievable rates (blocked)** |
| Recovery timing/staging | **Not demonstrated** (no degradation to recover) |
| Weather onset from substrate | **Demonstrated** |
| Weather stop / hysteresis / thunder | **Not demonstrated** |
| Research harness (client-linked) | **Unreliable** (0 blocks, timeout) |
| Direct Baritone fallback | **Works** |
| Offline test suite | **PASSED on prior package; not re-run on dirty tree** |

Overall: the runtime is real and substrate-driven, but the scientific S3-B gate is
**not** met, and S3-F is only partially met. The system is **not ready** to be
declared S3-B/S3-F complete.

## 11. Artefacts

Under `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-01/`:

- `S3B_SESSION01.md`, `S3F_WEATHER_ATTRIBUTION.md`, `FINAL_REPORT.md` (this file).
- `s3b/` — all censuses, harness report/record, monitors, weather probes, state JSON.
- `screenshots/` — `prep_plains.png`, `s3b_focus.png`,
  `s3b_mining_after_start.png`, `weather_rain_active.png`, `weather_rain_open.png`.
- `player_prep.json`, `client_launch.log`, `chat.sh`.
- `EVIDENCE_INDEX.md` and `SHA256SUMS` (generated after this file).

Raw telemetry: `runtime/server/logs/utd_experiments/2026-12-04T08-12-43/experiment.jsonl`
and `runtime/server/logs/utd_harness/utd-1-mining/`.

## 12. Stop statement

Run 1 ends here. **Run 2 is not started.** The next live session requires an explicit
owner decision on the recovery-latency (and delivery-rate) question, per Section 13.
