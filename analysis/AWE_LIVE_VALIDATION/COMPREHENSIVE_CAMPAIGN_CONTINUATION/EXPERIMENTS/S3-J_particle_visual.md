# S3-J — Individual actuator coverage: `particle_visual` (subtle environmental particles)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 3i)
**Date:** 2026-12-05 (session `2026-12-05T15-36-33`)
**World:** `world_run1_s3b` · **Build:** `utdmod-1.4.0-road-ecology` (sha256 `c62004a8…cd7605`, server==client==build)
**Site:** live `particle_visual` dispatch captured world-wide; target chunk (189,186) = player chunk (region identity=10, GROWING/HEALTHY), `AWEAgent` at (3032.5,80,2984.5)
**Governing spec:** `check.txt` §5 (all eight registered actuators need explicit trigger + live-output evidence; "do not claim an actuator works merely because it registered")
**Evidence:**
- TELEMETRY CORROBORATED — run-long **1,261,105** `particle_visual` invocations, **100 % `SUCCESS`**, **0 `THRESHOLD_NOT_MET`**
- TELEMETRY CORROBORATED — chunk (189,186) semantics (from `interpretation_snapshot`) satisfy **3 of 5** branches (SMOKE/HAPPY_VILLAGER/COMPOSTER) → SUCCESS consistent
- TELEMETRY CORROBORATED — world-wide branch qualification over **328,848** snapshots (COMPOSTER 100 %, HAPPY 80 %, SMOKE 62 %, CLOUD 1, ASH 0)
- NOT VERIFIED — rendered particle visual (no instrumented readback; class E)
**Raw:** `RAW/s3j_particle_visual.txt`

## Source / trigger / threshold / output map (mandatory pre-step)

| Aspect | Value | Source |
|---|---|---|
| Registry key | `"particle_visual"` | [ParticleVisualActuator.java L75-L78](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L75-L78) |
| Registration | `FieldActuatorRegistry.initialize()` registers `new ParticleVisualActuator()` (8/8 actuators) | [FieldActuatorRegistry.java L69-L79](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L69-L79) |
| Dispatch | `actuateAll()` runs every registered actuator per interpreted, loaded chunk each cycle — **except it `continue`s `"weather"`** | [FieldActuatorRegistry.java L25-L67](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L25-L67) |
| **Gate** | **none** — always active (no config switch; `particle_visual` is *not* in the skip list) | [FieldActuatorRegistry.java L33-L36](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L33-L36) |
| Guard | null world/interpretation/semantics/chunkPos, or chunk unloaded → `THRESHOLD_NOT_MET` | [ParticleVisualActuator.java L19-L25](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L19-L25) |
| **Branch** SMOKE | `ecologicalStress > 0.55` → spawn `SMOKE` ×(stress·3) | [ParticleVisualActuator.java L32-L35](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L32-L35) |
| **Branch** HAPPY_VILLAGER | `prosperityPotential > 0.5` → spawn `HAPPY_VILLAGER` ×(prosperity·2) | [ParticleVisualActuator.java L36-L39](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L36-L39) |
| **Branch** CLOUD | `corridorStrength > 0.03` → spawn `CLOUD` ×1 at a corridor-direction drift cell | [ParticleVisualActuator.java L40-L49](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L40-L49) |
| **Branch** COMPOSTER | `recoveryState > 0.55` → spawn `COMPOSTER` ×1 | [ParticleVisualActuator.java L50-L53](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L50-L53) |
| **Branch** ASH | `collapseTendency > 0.6` → spawn `ASH` ×2 | [ParticleVisualActuator.java L54-L57](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L54-L57) |
| **Output** | `SUCCESS` iff ≥1 branch spawned (chunk loaded); else `THRESHOLD_NOT_MET` | [ParticleVisualActuator.java L58-L59](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L58-L59) |
| Side effect | `world.spawnParticles(particle, x,y,z, 1, 0,0.02,0, 0.01)` per particle | [ParticleVisualActuator.java L62-L73](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/ParticleVisualActuator.java#L62-L73) |
| Semantics source | all five thresholds read from read-only substrate semantics | [SubstrateInterpretationEngine.java L43-L60](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java#L43-L60) |

## What was observed (live)

### 1. Dispatch / reachability — PASS
The actuator is **registered and dispatched every cycle**: the session telemetry holds **1,261,105**
`"actuator":"particle_visual"` invocation records — all `SUCCESS`, **zero `THRESHOLD_NOT_MET`**. The
gate-free dispatch path is confirmed (contrast: `weather` is `continue`d and produces zero records — §Cross-ref).

### 2. Trigger occurred — PASS
The exact branch thresholds can be evaluated because the mod emits an `interpretation_snapshot` event
(every 20 ticks per chunk) carrying the derived semantics. For the player chunk (189,186), latest
snapshot (tick 277740):

| branch | quantity | value | threshold | fires? |
|---|---|---|---|---|
| SMOKE | `ecologicalStress` | 0.655677 | > 0.55 | **yes** |
| HAPPY_VILLAGER | `prosperityPotential` | 0.530353 | > 0.50 | **yes** |
| CLOUD | `corridorStrength` | 0.000000 | > 0.03 | no |
| COMPOSTER | `recoveryState` | 0.778693 | > 0.55 | **yes** |
| ASH | `collapseTendency` | 0.354952 | > 0.60 | no |

**3 of 5 branches qualify** → the actuator must return `SUCCESS`, matching the observed outcome.

### 3. Intended live output — PARTIAL
The contract's output is the `world.spawnParticles` side effect. That action is **confirmed on the
server side** (every invocation is `SUCCESS`, which is returned only when ≥1 branch set `spawned=true`
on a loaded chunk; a thrown exception would have produced `FAILED`, of which there are none).
However, the **rendered** particles are server→client packets with **no instrumented readback** — no
log, telemetry field, or RCON command exposes particle activity — so the human-visible visual is **not
independently observed** (class E observability limitation).

### 4. World-wide branch reachability (328,848 `interpretation_snapshot` samples)

| branch | qualifying snapshots | share |
|---|---|---|
| COMPOSTER (recovery>0.55) | 328,848 | **100.0 %** |
| HAPPY_VILLAGER (prosperity>0.5) | 263,152 | 80.0 % |
| SMOKE (stress>0.55) | 205,230 | 62.4 % |
| CLOUD (corridor>0.03) | 1 | 0.0003 % |
| ASH (collapse>0.6) | 0 | 0 % |

## Verdict

| sub-criterion | verdict | evidence |
|---|---|---|
| Registered + dispatched (trigger occurred) | **PASS** | 1,261,105 invocation records in-session |
| Branch-threshold evaluation (trigger proven) | **PASS** | chunk (189,186) snapshot → 3/5 branches qualify → SUCCESS |
| Server-side output action (`spawnParticles` invoked) | **PASS** | 100 % `SUCCESS`; no `FAILED`; guard logic requires a fired branch |
| Human-visible particle rendering | **NOT VERIFIED** | no instrumented particle readback (class E) |
| Negative control (`THRESHOLD_NOT_MET`) | **NOT AVAILABLE** | COMPOSTER qualifies on 100 % of chunks — see Occurrence notes |
| CLOUD / ASH-specific branches | **NOT EXERCISED** | corridor≈0 world-wide (1/328,848); collapse never > 0.6 |

**Overall: `particle_visual` = PARTIAL PASS — the trigger occurred and the server-side spawn action was
produced on every dispatched chunk; the rendered visual is not independently instrumented, and the
negative control is unreachable because one branch (COMPOSTER) fires universally.**

## Occurrence notes (per the whole-run fidelity requirement)

- **Semantic degeneracy (design/semantic, class F — reported, not "fixed"):** `recoveryState` floors at
  ~0.40 from the `(1 − M/(M+1))·0.40` term alone and adds `capacity·0.35` with capacity saturating to
  ~1.0, so it is ≈0.75 in essentially every chunk → the `COMPOSTER` branch (`recoveryState>0.55`) fires on
  **100 %** of chunks. Consequently `particle_visual` is `SUCCESS` on every invocation and the
  `THRESHOLD_NOT_MET` path is unreachable in this world. Reported as a weak-discrimination observation;
  no equations/thresholds were changed.
- **Two distinct "stress" quantities:** region read-out shows `stress=0`, yet chunk
  `semantics.ecologicalStress = 0.656`. The region `stressState` and the chunk-level semantic
  `ecologicalStress` are different quantities — a naming collision worth noting for readers.
- **`corridorStrength ≈ 0` world-wide:** only **1** of 328,848 snapshots exceeded 0.03, so the CLOUD
  branch is effectively dead in this world. Neutral observation.
- **`collapseTendency` never > 0.6:** the ASH branch never fires (consistent with a world containing no
  COLLAPSED/ANCIENT regions — cf. S4-B single-region limitation).
- **Observability naming nit:** `ExperimentLogger.logActuatorInvocation` stores the actuator **outcome**
  in the field named `intent` and stores the primary intent in the field named `reason`
  ([ExperimentLogger.java L178-L216](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/ExperimentLogger.java#L178-L216) + [FieldActuatorRegistry.java L47-L56](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/FieldActuatorRegistry.java#L47-L56)). Cosmetic, but a trap for downstream parsers.
- **Cross-reference (feeds `weather` coverage):** `actuateAll` hard-`continue`s the `"weather"`
  actuator; `WeatherActuator` is referenced elsewhere only by its registration and unit tests, so it
  emits **zero** live invocations.
- **No anomaly / no corruption:** this batch performed **no world mutation** and **no fixtures** — it is a
  read-only census of telemetry from the unmodified running build. No exceptions attributable to
  `particle_visual`.

## Consequences / next

- `particle_visual` is the **7th of 8 actuators** to receive individual coverage. Covered so far:
  `resource_regen`, `grass_wear`, `ecological_veg`, `settlement` (S3-G combined), `mob_behavior`
  (S3-H, PARTIAL), `village` (S3-I, PASS), `particle_visual` (S3-J, PARTIAL PASS).
- Remaining individual actuator: **`weather`** (BLOCKED — hard-skipped in live dispatch per §Cross-ref;
  also previously INCONCLUSIVE per A11/S3-F).
