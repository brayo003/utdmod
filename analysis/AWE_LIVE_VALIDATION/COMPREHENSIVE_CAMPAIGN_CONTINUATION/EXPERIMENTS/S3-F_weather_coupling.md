# S3-F — Weather coupling (substrate-driven weather)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3e — observational)
**Date:** 2026-12-05 ~18:37 (session `2026-12-05T15-36-51`)
**World:** `world_run1_s3b` (seed 20261205), overworld · **Build:** `utdmod-1.4.0-road-ecology`
**Evidence:**
- LIVE OBSERVED — `utdserver ecology` / `utdserver chunkinfo` regional+chunk `stress`
- TELEMETRY CORROBORATED — `[FIELD]` `StormChunks=0`; server log has **0** `weather_regional`/`START_RAIN`/`STOP_RAIN` events
- NOT VERIFIED — no positive rain/thunder transition at threshold
**Raw:** `RAW/s3f_weather_coupling.txt`

## Thresholds (read from source — read-only)
[RegionalWeatherCoordinator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L33-L47):
`MIN_WEATHER_EVIDENCE=0.05`; rain `RAIN_STRESS_START=0.38` / `RAIN_STRESS_STOP=0.30`,
`RAIN_STABILITY_START=0.72`; thunder `THUNDER_STRESS_START=0.62` / `THUNDER_STRESS_STOP=0.55`,
`THUNDER_ACTIVATION=0.35`, `THUNDER_TRANSPORT=0.12`. `decide()` returns `NONE` when
`meanEvidence < 0.05` (no recorded history) and `CLEAR` when no threshold is exceeded; transitions
are logged only when the observed world flag actually flips.

## Procedure executed (adapted — observational)
The spec's procedure calls for cycling stress up to `RAIN_STRESS_START`, then down, ≥3 times, after
setting weather clear. Because the coupling variable is the region/chunk `ecologicalStress` field,
the live run proceeded observationally:
1. Read live region + chunk substrate (`utdserver ecology` / `chunkinfo`).
2. Recorded `[FIELD]` `StormChunks` and grepped the server log for weather-transition events.
3. Correlated with the disturbance already applied earlier in the session (8 tree-cuts at
   `utd-18`, traversal wear in S3-D).

## Observations
| observable | value | source |
|---|---|---|
| region identity=1 stress | **0** | `utdserver ecology` |
| region identity=2 stress | **0** | `utdserver ecology` |
| chunk (188,186)/(189,186) stress | **0** | `utdserver chunkinfo` |
| chunk stability | 0.4963 | `utdserver chunkinfo` |
| `StormChunks` | **0** (steady) | `[FIELD]` tick 216080 |
| weather transition events | **0** | grep `weather_regional\|START_RAIN\|STOP_RAIN` |

`stress=0` sits far below `RAIN_STRESS_START=0.38` and `THUNDER_STRESS_START=0.62`, and the
region also lacks the recorded evidence/thunder activation to arm the state machine. The weather
decision therefore resolves to `CLEAR`/`NONE` and **no transition is emitted** — observed and
telemetry-consistent.

## Verdict: **INCONCLUSIVE** (positive coupling not demonstrated)
- Rain-at-threshold, rain-stop, thunder, and hysteresis were **not** exercised: the coupling input
  (`ecologicalStress`) never approached any threshold within the run.
- Not reachable by the disturbance applied this session — substantial mining/tree-cutting left
  regional `stress` at **0**, i.e. the disturbance→`ecologicalStress` path did not register at the
  strength/scale used. Class **H** (insufficient evidence) with a class **F** question about how
  `ecologicalStress` is driven.

## Whole-run occurrences (fidelity)
- **Observability gap (class E):** `execute if predicate minecraft:clear_weather|raining|thundering`
  returns `Unknown predicate` on this server, so the whole-run capture's weather probe
  (`RAW/live_snapshots.txt`, `[weather_clear]`) never captured any weather state. Weather could only
  be inferred from `[FIELD] StormChunks` and the (absent) transition log.
- **No storm/weather anomaly:** unlike the owner's hypothetical "rain that never stops," no weather
  event was generated at all — `StormChunks=0` throughout. No corruption of this class occurred.
