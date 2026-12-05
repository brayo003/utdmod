# S3-F — Weather coupling — Session 01 live attribution

Status: **EXECUTED — PARTIAL / INCONCLUSIVE (rain onset demonstrated; full hysteresis and thunder not exercised)**
Recorded: 2026-12-04
World: `world_s3b_fresh` (seed `1393577848007321342`)

The campaign says: "Do NOT accept a single weather change as proof. Record at least
3 cycles." This file reports exactly what was proven, what was not, and why. It does
**not** claim S3-F passed.

---

## 1. Source trace (what actually produces weather)

Weather is decided by `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java`
and applied once per world tick from `TensionServerTick.runInterpretationAndActuators`
(`applyWorldWeather`). `com/utdmod/field/WeatherActuator.java` is a **no-op telemetry
stub** (`return ActuatorOutcome.NO_CHANGE`) and does not drive weather.

Exact constants (file lines 26–40):

| constant | value |
|---|---:|
| `MIN_WEATHER_EVIDENCE` | 0.05 |
| `RAIN_STRESS_START` | 0.38 |
| `RAIN_STRESS_STOP` | 0.30 |
| `RAIN_STABILITY_START` | 0.72 |
| `RAIN_STABILITY_STOP` | 0.80 |
| `THUNDER_STRESS_START` | 0.62 |
| `THUNDER_STRESS_STOP` | 0.55 |
| `THUNDER_ACTIVATION` | 0.35 |
| `THUNDER_TRANSPORT` | 0.12 |

Decision logic (lines ~55–70):

```
thunder if  meanStress > (thundering ? 0.55 : 0.62)
        and meanActivation > 0.35
        and meanTransport  > 0.12

rain    if  meanStress > (raining ? 0.30 : 0.38)
        and meanStability < (raining ? 0.80 : 0.72)

otherwise clear
```

Applied through `ServerWorldProperties.setRaining(...)` / `setThundering(...)`.
UTD never sets `rainTime` or `thunderTime`. The coordinator logs a `weather_regional`
`actuator_decision` **every evaluation step (≈5 ticks)**, including repeated
re-assertions while already raining — so the decision count is a sample count, not a
transition count.

`meanStress`, `meanStability`, `meanActivation`, `meanTransport` are means over **all
loaded interpreted chunks** (30 at peak), not over the treatment region alone.

## 2. Substrate stress actually crossed the rain threshold

From `runtime/server/logs/utd_experiments/2026-12-04T08-12-43/experiment.jsonl`
(`interpretation_snapshot`), as mining progressed:

| interpretation tick | mean ecological_stress | mean stability |
|---:|---:|---:|
| 20 | 0.080 | 0.060 |
| 9,240 | 0.061 | 0.049 |
| 24,580 | 0.042 | 0.034 |
| 27,660 | 0.282 | 0.149 |
| 33,780 | 0.617 | 0.246 |
| 43,000 | 0.663 | 0.349 |
| 52,200 | 0.763 | 0.373 |
| 60,200 | **0.858** | 0.470 |
| 61,400 | 0.861 | 0.478 |

(The series plateaus at ≈0.86; the exact maximum depends on how far the
continuously-growing log is sampled.)

At peak, **27 of 30 loaded chunks had `ecological_stress > 0.38`**; maximum single-chunk
stress = 1.0. So the rain start condition (mean stress > 0.38 **and** mean stability
< 0.72) was satisfied by a wide margin.

### Weather decision stream

`weather_regional` decision events in the same log:

| intent | count | first tick | last tick |
|---|---:|---:|---:|
| `START_RAIN` | 6,116 | 61,905 | 95,600 |
| `START_THUNDER` | 0 | — | — |
| `STOP_RAIN` | 0 | — | — |

Two contiguous runs: `61,905–62,015` and `65,140–95,640` (all `START_RAIN`). The
repeats are the ≈5-tick re-assertion cadence described above.

**Why no thunder:** thunder needs **both** `meanActivation > 0.35` and
`meanTransport > 0.12`. Live substrate activation was ≈`5e-22` in the harness
record and `A=0.000–0.013` in `chunkinfo`/`mining_monitor_1.json`; transport `T`
stayed `0.03–0.08`. Both gates were far below threshold, so the coordinator never
selected `THUNDER`. The `thundering=1` seen later in `level.dat` was **vanilla**
(see §3).

## 3. Vanilla control — what vanilla does on its own (`weather_clear200_probe.json`)

Setup: `doWeatherCycle=true`, `weather clear 200`, then sample `level.dat` while
`clearWeatherTime` counts down.

| gt | raining | clearWeatherTime | rainTime | thundering |
|---:|---:|---:|---:|---:|
| 98,018 | 0 | 156 | 1 | 0 |
| 98,080 | 1 | 94 | 1 | 0 |
| 98,141 | 0 | 32 | 1 | 0 |
| 98,201 | 1 | **0** | **21,559** | **1** |
| 98,262 | 1 | 0 | 21,499 | 1 |
| … | 1 | 0 | decreasing | 0 |

Rain appeared **exactly when `clearWeatherTime` reached 0**, with a fresh vanilla
`rainTime≈21,559` and vanilla thunder. This is vanilla's own weather cycle, not UTD
(UTD never writes `rainTime`, and UTD emitted no `START_THUNDER`). It also shows the
interference problem: with `doWeatherCycle=true`, vanilla `tickWeather` can overwrite
or race UTD's world-level flags.

## 4. UTD isolation — vanilla cycle frozen (`weather_doWeatherCycle_false_probe.json`)

Setup: `doWeatherCycle=false`, `weather clear 600000` (clearWeatherTime frozen high),
then sample for 12 points (gt 99,507 → 100,177).

| observation | raining | rainTime | clearWeatherTime | thundering |
|---|---:|---:|---:|---:|
| i=0, gt 99,507 | 0 | 0 | 600,000 | 0 |
| i=1, gt 99,569 | **1** | 0 | 600,000 | 0 |
| i=2 … i=11 | **1** | 0 | 600,000 | 0 |

With vanilla cycling disabled, UTD alone set `raining=1` and **held it for the whole
probe** (≈670 ticks), with `rainTime=0` (UTD signature) and `thundering=0`.
This is direct evidence that **the rain was substrate-driven UTD actuation**, not
vanilla.

Screenshot: `screenshots/weather_rain_open.png` — open plains, visible rain, chat
shows `Gamerule doWeatherCycle is now set to: false`.

## 5. Three forced-clear re-assertion cycles (`weather_3_cycles.json`)

Setup: `doWeatherCycle=false`; for each cycle, `weather clear 600000`, read level.dat
immediately, wait 5 s, read again.

| cycle | immediately after clear (raining) | after 5 s (raining) | rainTime | clearWeatherTime |
|---|---:|---:|---:|---:|
| 1 | 1 | **1** | 0 | 600,000 |
| 2 | 0 | **1** | 0 | 600,000 |
| 3 | 0 | **1** | 0 | 600,000 |

In all three cycles UTD re-asserted rain within 5 s after a forced clear, with the
UTD signature `rainTime=0`. This demonstrates **rain onset re-assertion ×3**.

**Important honesty caveat:** these are **three onset re-assertions**, not three full
stress-above-start → stress-below-stop hysteresis cycles. The campaign asks for
≥3 *cycles* of weather change. The stop half was never observed (see §6).

## 6. Why the stop half and thunder were not exercised

- **No STOP_RAIN:** clear requires **not**(`meanStress > 0.30` **and**
  `meanStability < 0.80`). Stress stayed ≈0.86 (never decayed below 0.30) and
  stability only reached ≈0.48 (never rose to 0.80). So the coordinator kept
  selecting `RAIN`; no clear transition exists to measure.
- **No thunder:** activation and transport stayed below 0.35 / 0.12 (§2), regardless
  of stress.
- Consequently the hysteresis ("rain does not oscillate at the threshold") could not
  be tested at the stop boundary.

## 7. Spatial limitation (must be stated)

Weather is a **single world-level flag**. `meanStress`/`meanStability` are computed
over **all loaded interpreted chunks**, not the treatment region. The stress that
crossed 0.38 arose from the broad disturbance footprint (mining wandered across many
chunks; 30 chunks loaded at peak). Therefore:

- The run demonstrates that **substrate stress drives world rain**.
- It does **not** demonstrate that the rain was attributable to the S3-B treatment
  region specifically, as opposed to the aggregate loaded-chunk field.
- The campaign's "weather tracks regional (not global) substrate state" criterion is
  **NOT MET** as written; UTD's aggregation is global-over-loaded-chunks.

## 8. Acceptance matrix (truthful)

| # | S3-F acceptance criterion | Result | Note |
|---|---|---|---|
| 1 | Rain begins when measured stress exceeds `RAIN_STRESS_START` (0.38) | **DEMONSTRATED** | mean stress 0.86 ≫ 0.38; decisions logged; isolated rain held |
| 2 | Rain stops when stress drops below `RAIN_STRESS_STOP` (0.30) | **NOT EXERCISED** | stress never decayed below 0.30 |
| 3 | Thunder requires high stress AND activation/transport above thresholds | **NOT EXERCISED** | activation ≈0, transport ≤0.08; no `START_THUNDER`; observed thunder was vanilla |
| 4 | Hysteresis is real (no oscillation at boundary) | **NOT EXERCISED** | stop boundary never reached |
| 5 | Weather tracks regional (not global) substrate state | **NOT MET / LIMITATION** | mean is over all loaded chunks; world-level flag |
| 6 | At least 3 cycles recorded | **PARTIAL** | 3 forced-clear onset re-assertions; 0 full start→stop cycles |

**S3-F verdict: PARTIAL / INCONCLUSIVE.** Rain onset from substrate stress is
demonstrated live and isolated from vanilla. The stop half, hysteresis, thunder, and
strict regional attribution are not demonstrated. It would be incorrect to report
S3-F as PASS.

## 9. Vanilla interference and configuration note (Section 13.2 CONFIGURATION)

- With `doWeatherCycle=true`, vanilla's weather cycle races/overrides UTD's
  world-level flags (observed in §3). UTD does not set `rainTime`, so vanilla can
  clear or rain independently.
- For isolation testing, `doWeatherCycle=false` + a large `clearWeatherTime` was used.
  This is a **configuration** requirement for the experiment, flagged for owner
  awareness. It is not a source change.
- This is a genuine attribution hazard for production: UTD weather is not the sole
  author of the weather state while vanilla cycling is enabled.

## 10. Raw artefacts (this session)

| artefact | contents |
|---|---|
| `runtime/server/logs/utd_experiments/2026-12-04T08-12-43/experiment.jsonl` | `interpretation_snapshot` + `weather_regional` decisions |
| `s3b/weather_clear200_probe.json` | vanilla-controlled clear→rain transition |
| `s3b/weather_doWeatherCycle_false_probe.json` | UTD-only rain held 12 samples |
| `s3b/weather_3_cycles.json` | 3 forced-clear onset re-assertions |
| `screenshots/weather_rain_open.png` | visible rain, open plains, `doWeatherCycle=false` |
| `screenshots/weather_rain_active.png` | rain at revisit |

State was restored after probing: `doWeatherCycle=true`, `weather clear 6000`
(gametime 103143). `final_state.json` records `doWeatherCycle=true`.
