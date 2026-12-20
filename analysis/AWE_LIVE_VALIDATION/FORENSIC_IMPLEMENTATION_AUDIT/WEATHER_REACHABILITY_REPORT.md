# WEATHER_REACHABILITY_REPORT.md
## UTD Forensic Implementation Audit — Weather Reachability

---

## 1. Architecture (source-verified)

**World-level, not regional.** `RegionalWeatherCoordinator.applyWorldWeather()` aggregates across all loaded interpreted chunks and makes one world-level decision. There is one `setRaining()` / `setThundering()` call per evaluation, not one per region.

```java
// Aggregation over all interpreted chunks:
stressSum    += semantics.ecologicalStress;
stabilitySum += semantics.environmentalStability;
evidenceSum  += SubstrateState.computeEvidence(...);
// → one decision for the whole world
```

`WeatherActuator` (called per-chunk by `FieldActuatorRegistry`) is a **no-op** — returns `NO_CHANGE` and delegates authority to `RegionalWeatherCoordinator`. The coordinator is called once per world tick from `TensionServerTick`.

---

## 2. Decision Thresholds (source-verified)

File: `RegionalWeatherCoordinator.java`

| Parameter | Value | Meaning |
|-----------|-------|---------|
| `MIN_WEATHER_EVIDENCE` | 0.05 | No decision until mean evidence ≥ this |
| `RAIN_STRESS_START` | 0.38 | stress > 0.38 AND stability < 0.72 → start rain |
| `RAIN_STRESS_STOP` | 0.30 | stress ≤ 0.30 (or stability ≥ 0.80) → stop rain |
| `RAIN_STABILITY_START` | 0.72 | stability below this required to start |
| `RAIN_STABILITY_STOP` | 0.80 | stability above this triggers cessation |
| `THUNDER_STRESS_START` | 0.62 | Also requires activation > 0.35 AND transport > 0.12 |
| `THUNDER_STRESS_STOP` | 0.55 | Hysteresis stop |

---

## 3. Hysteresis (source-verified)

Rain uses a wider keep-band: start requires stress > 0.38 and stability < 0.72; stop requires stress ≤ 0.30 and stability ≥ 0.80. The keep region is strictly larger than the start region — a single boundary crossing cannot flip-flop. This is correctly implemented.

---

## 4. The Milestone 3 Fix (source-verified)

The original coordinator logged `START_RAIN` on every tick the decision was `RAIN`, not just on transitions. The fix introduced a testability boundary (`WeatherState`, `WeatherEventSink`, `applyDecision`) with stateless observed-state transition detection:

```java
boolean rainingBefore = state.isRaining();
// actuate …
boolean rainingAfter = state.isRaining();
if (!rainingBefore && rainingAfter) sink.logTransition(tick, "START_RAIN");
if (rainingBefore && !rainingAfter) sink.logTransition(tick, "STOP_RAIN");
```

49 headless tests cover this. Fix is confirmed in source.

---

## 5. Reachability Problems (not code defects)

**Evidence gate**: `computeEvidence()` requires real substrate history. A freshly started world produces near-zero evidence and no weather decision fires. This is a substrate calibration / live validation gap, not broken code.

**Stability cessation channel**: The Milestone 3 report documents that the stability channel (AC-3) is unreachable in S3-F substrate data — median stability ≈ 0.6557 vs. stop threshold 0.80. The thresholds are calibrated for a substrate operating range S3-F did not reach. Code is correct; live validation is the gap.

**Thunder**: Requires activation > 0.35 and transport > 0.12. Walking equilibrium produces activation ≈ 0.033–0.043 (10× below) and transport ≈ 7.2e-6 (4 orders of magnitude below). Thunder is unreachable from normal play. This is a documented design trade-off, not a defect.

---

## 6. World-Level vs. Regional Design

This is confirmed as a deliberate architectural choice. Per-region weather is not natively supported by Minecraft vanilla. Any regional weather effect would require a separate visual/audio layer (particles, sounds) rather than actual `setRaining()`. Changing to regional semantics requires an owner design decision.

---

## 7. Vanilla Weather Interference

The stateless transition detection handles vanilla interference correctly. If vanilla clears rain, the next UTD RAIN decision logs a genuine START_RAIN. If vanilla starts rain independently, UTD RAIN logs nothing (already raining). Attribution is correct.

---

## 8. Classification

| Issue | Classification |
|-------|----------------|
| START_RAIN logging defect | ✅ Fixed (Milestone 3) |
| Evidence gate not met in campaigns | Live validation / substrate calibration gap |
| Stability cessation unreachable in S3-F | Live validation gap |
| Thunder unreachable in normal play | Documented design trade-off |
| World-level vs. regional architecture | Design decision — requires owner decision to change |
| Vanilla weather interference | ✅ Handled correctly |

**Confidence: HIGH** — all code paths verified from source; all remaining gaps are substrate calibration and live validation, not implementation defects.
