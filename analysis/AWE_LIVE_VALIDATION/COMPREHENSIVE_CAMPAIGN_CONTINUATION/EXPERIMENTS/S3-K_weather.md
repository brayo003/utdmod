# S3-K — Individual actuator coverage: `weather` (world-level weather authority)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3j)
**Date:** 2026-12-05 (live session `2026-12-05T15-36-33`, still running)
**World:** `world_run1_s3b` · **Build:** `utdmod-1.4.0-road-ecology` (sha256 `c62004a8…cd7605`, server==client==build)
**Site:** world-wide; player `AWEAgent` at (3032.5,80,2984.5) → chunk (189,186), region identity=10, GROWING/HEALTHY
**Governing spec:** `check.txt` §5 (all eight registered actuators need explicit trigger + live-output evidence; "do not claim an actuator works merely because it registered")
**Evidence:**
- LIVE OBSERVED — `WeatherActuator.actuate()` is a deliberate per-chunk `NO_CHANGE` no-op; `actuateAll` hard-`continue`s `"weather"`
- TELEMETRY CORROBORATED — **0** `"actuator":"weather"` invocations and **0** `weather_regional`/`START_RAIN`/`STOP_RAIN` records in *all* server logs (control: 11,714,605 `actuator_invocation` matches in the same 4.8 GB file)
- TELEMETRY CORROBORATED — live aggregate semantics (420,888 snapshots): meanStress **0.594**, meanStability **0.590**, stability **max 0.665 < 0.72** → `decide()` yields `RAIN` on ~every tick
- LIVE OBSERVED — `level.dat` NBT: `world_run1_s3b` `raining=1`; the pre-run baseline also `raining=1`
- NOT VERIFIED — any live weather *transition* (none logged; not isolable from telemetry; class E)
**Raw:** `RAW/s3k_weather.txt`

## Source / trigger / threshold / output map (mandatory pre-step)

| Aspect | Value | Source |
|---|---|---|
| Registry key | `"weather"` | [WeatherActuator.java L19-L21](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/WeatherActuator.java#L19-L21) |
| Registration | `FieldActuatorRegistry.initialize()` registers `new WeatherActuator()` (8/8) | [FieldActuatorRegistry.java L69-L79](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L69-L79) |
| **Dispatch (per-chunk)** | **HARD-SKIPPED** — the dispatch loop `continue`s `"weather"` before `actuate()` | [FieldActuatorRegistry.java L33-L36](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L33-L36) |
| Per-chunk output | **`NO_CHANGE` always** — deliberate no-op (regional weather handled elsewhere) | [WeatherActuator.java L12-L16](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/WeatherActuator.java#L12-L16) |
| Real authority | `RegionalWeatherCoordinator.applyWorldWeather(ServerWorld, Map<ChunkPos,ChunkInterpretation>)` | [RegionalWeatherCoordinator.java L191-L257](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L191-L257) |
| Live call sites | `applyWorldWeather(...)` invoked per interpreted tick set | [TensionServerTick.java L454](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L454), [L481](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L481) |
| Inputs | mean over all chunk interpretations of `semantics.ecologicalStress` + `semantics.environmentalStability` + substrate activation/transport + `computeEvidence` | [RegionalWeatherCoordinator.java L195-L219](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L195-L219) |
| **Gate** | `MIN_WEATHER_EVIDENCE = 0.05` (no recorded history → `NONE`, no actuation/log) | [RegionalWeatherCoordinator.java L33](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L33) |
| Rain thresholds | `RAIN_STRESS_START = 0.38` / `RAIN_STRESS_STOP = 0.30`; `RAIN_STABILITY_START = 0.72` / `STOP = 0.80` | [RegionalWeatherCoordinator.java L44-L47](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L44-L47) |
| Thunder thresholds | `THUNDER_STRESS_START = 0.62` / `STOP = 0.55`; `ACTIVATION = 0.35`; `TRANSPORT = 0.12` | [RegionalWeatherCoordinator.java L36-L39](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L36-L39) |
| **Decision** | `decide()` → `NONE`/`THUNDER`/`RAIN`/`CLEAR` | [RegionalWeatherCoordinator.java L163-L185](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L163-L185) |
| **Output** | `setRaining/setThundering` on `ServerWorldProperties`; log `weather_regional` **only on an actual flag flip** | [RegionalWeatherCoordinator.java L109-L153](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L109-L153) |

## What was observed (live)

### 1. Registration — PASS
`initialize()` registers all eight actuators including `WeatherActuator` (8/8); the unit contract
`weatherActuatorRemainsRegisteredButIsPerChunkNoOp` asserts it stays registered and `actuate == NO_CHANGE`
([FieldActuatorRegistryTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/field/FieldActuatorRegistryTest.java#L80-L98)).

### 2. Per-chunk individual coverage — BLOCKED (by design, as shipped)
`actuateAll` `continue`s `"weather"` before calling `actuate()`
([FieldActuatorRegistry.java L33-L36](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L33-L36)).
Consequence, confirmed on live telemetry: **zero** `"actuator":"weather"` invocation records exist in
this session (and `weather` as a substring appears nowhere in the 4.8 GB live file — control
`actuator_invocation` = 11,714,605 matches). The per-chunk actuator therefore has **no** live trigger
and **no** live output to observe. (Record **A14**.)

### 3. World-level path — runs live, but its effect is not isolable (INCONCLUSIVE)
`RegionalWeatherCoordinator.applyWorldWeather(...)` **is** invoked live from `TensionServerTick`
(L454/L481). The live decision input is measurable from `interpretation_snapshot` telemetry
(420,888 snapshots):

| quantity | value | gate | result |
|---|---|---|---|
| meanStress | **0.594094** | > `RAIN_STRESS_START` 0.38 | satisfied (91.4 % of snapshots > 0.38) |
| meanStability | **0.590178** | < `RAIN_STABILITY_START` 0.72 | satisfied — **100 %** of snapshots (max 0.6649 < 0.72) |
| meanEvidence | ≈1.0 (magnitude 0.975 / ref 0.05) | ≥ `MIN_WEATHER_EVIDENCE` 0.05 | satisfied |
| thunder | meanStress 0.594 | > 0.62 | **not** met |

⇒ `decide(...)` returns **`RAIN` on essentially every tick**. But `applyDecision` actuates
`setRaining(true)` only *if not already raining* and logs a transition **only on an actual flip**
([L146-L152](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java#L146-L152),
documented AC-7 "already-raining → no onset").

The world **is already raining** — `world_run1_s3b/level.dat` NBT shows `raining = 1` (and the fresh
pre-run baseline also `raining = 1`; `UTD_CAUSAL_ATTRIBUTION_002` shows `raining = 0`). Therefore
`rainingBefore == rainingAfter == true` → **no `weather_regional`/`START_RAIN`/`STOP_RAIN` record is
emitted**, which is exactly what the telemetry shows (zero such records anywhere). The absence of
transition logs is **consistent with** the coordinator actively deciding RAIN; it is **not** evidence
that the coordinator is inactive. Because the candidate effect (rain) is already present and no
transition ever fires, the coordinator's *causal contribution* cannot be isolated from telemetry
alone.

### 4. Command-surface observability — absent
No weather query exists (`utdserver` needs a subcommand); `execute if predicate
minecraft:{clear_weather,raining,thundering}` is **inert** (returns empty, exactly like a bogus
predicate). Weather state is only recoverable from `level.dat` (class E).

## Verdict

| sub-criterion | verdict | evidence |
|---|---|---|
| Registered (8/8) | **PASS** | `initialize()` + unit contract |
| Dispatched / triggered (per-chunk) | **BLOCKED** | `actuateAll` `continue`s `weather`; **0** live invocations (A14) |
| Per-chunk intended output | **NOT APPLICABLE** | `actuate()` is a deliberate `NO_CHANGE` no-op |
| World-level machine invoked live | **PASS** | `applyWorldWeather` at TensionServerTick L454/L481 |
| World-level decision reached (RAIN) | **SUPPORTED (telemetry)** | aggregate semantics satisfy RAIN on ~every tick |
| World-level **effect** observed (transition) | **INCONCLUSIVE** | 0 transitions; world already raining (level.dat) → not isolable |
| Observability of weather state via commands | **NOT AVAILABLE** | predicates inert; no weather command (class E) |

**Overall: `weather` = BLOCKED (per-chunk coverage not reachable as shipped — A14) / INCONCLUSIVE
(the world-level authority runs but its effect cannot be isolated because the world is already
raining and no transition is ever logged).** Registration itself PASSES.

## Occurrence notes (per the whole-run fidelity requirement)

- **A14 — `weather` hard-skipped in live dispatch (class F/E).** `FieldActuatorRegistry.actuateAll`
  `continue`s the actuator, so its §5 individual-coverage evidence cannot be produced from the live
  path as shipped. Whether the skip is an intentional disruptive-weather guard or a defect is an
  owner decision.
- **A15 — persistent rain, zero UTD weather transitions (class E/F, owner question).** The run world
  is raining (`level.dat raining=1`) with no `START_RAIN`/`STOP_RAIN` throughout, while UTD's decision
  resolves to `RAIN` on ~every tick. The fresh pre-run baseline was *also* raining, so UTD did not
  originate the rain; whether UTD **sustains/pins** it (by never choosing `CLEAR`) is not decidable
  from telemetry (a false→true re-arm would log `START_RAIN`, of which there are none in-window).
  Reported neutrally: the owner's hypothetical "rain that never stops" is **not contradicted**, but is
  also **not proven** by this evidence.
- **Refinement of A11 (weather-coupling input).** A11 was framed as "`ecologicalStress` stayed 0".
  That `0` was the **region-level `stress`** read-out (`utdserver ecology`), a *different quantity*
  from the **chunk `semantics.ecologicalStress`**, which telemetry shows is **≈0.59 world-wide**. So
  the coupling input is **not** inert at the chunk level — it is well above `RAIN_STRESS_START`. The
  reason no weather *transition* is observed is the already-raining world (§3), not a zero input.
  (This is the same region-vs-chunk naming collision noted in S3-J.) A11 is **not rewritten**; this
  is an additive downstream clarification.
- **No mutation / no fixture / no corruption introduced.** Read-only census + source inspection +
  offline `level.dat` decompression. No exceptions attributable to `weather`.

## Consequences / next

- `weather` is the **8th of 8** registered actuators to receive an individual verdict. Coverage now:
  `resource_regen`, `grass_wear`, `ecological_veg`, `settlement` (S3-G combined); `mob_behavior`
  (S3-H, PARTIAL); `village` (S3-I, PASS); `particle_visual` (S3-J, PARTIAL PASS); **`weather`
  (S3-K, BLOCKED/INCONCLUSIVE)**.
- With `weather` closed (as far as the shipped artifact allows), the remaining Stage-3 item is
  **S3-L (ancient ecological treatment)** — reachable only via the A9 succession-path defect;
  Stages 5 (companions/API) and 6 (endurance) remain unexercised.
