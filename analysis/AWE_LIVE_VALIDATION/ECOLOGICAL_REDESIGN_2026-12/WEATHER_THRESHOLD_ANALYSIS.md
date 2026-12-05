# Weather Threshold Analysis — Reachability, Attribution, and Regional Arbitration

Status: **INDEPENDENT AUDIT** (read-only; no threshold lowered to force a pass; S3-F **not** claimed)
Recorded: 2026-12-04
Scope: `RegionalWeatherCoordinator` thresholds, observed stress/stability distributions, candidate
configurations, thunder reachability, and the missing regional arbitration layer.

Evidence tags: `[SOURCE]`, `[DERIVATION]`, `[OBSERVATION]`, `[DESIGN]`.

> This document does **not** claim S3-F passed. It shows that the deployed controller is a single
> world-level flag driven by a global mean over all loaded interpreted chunks, that its stability
> stop channel is effectively unreachable, and that no configuration tested both avoids latching and
> avoids chattering without a regional arbitration layer.

---

## 1. Source trace

`[SOURCE]` Weather is decided once per world tick from
`TensionServerTick.runInterpretationAndActuators` (`TensionServerTick.java:454`) and applied by
`RegionalWeatherCoordinator.applyWorldWeather`.

Constants (`RegionalWeatherCoordinator.java:26-40`):

| Constant | Value |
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

Decision (`:49-71`), using strict `>` / `<`:

```
if evidence < 0.05: NONE
if stress > (thundering ? 0.55 : 0.62)
   and activation > 0.35 and transport > 0.12: THUNDER
if stress > (raining ? 0.30 : 0.38)
   and stability < (raining ? 0.80 : 0.72): RAIN
else: CLEAR
```

Aggregation (`:73-104`):

```
meanStress     = mean(semantics.ecologicalStress) over ALL loaded interpreted chunks
meanStability  = mean(semantics.environmentalStability) over the same chunks
meanActivation = mean(substrate.getActivation())
meanTransport  = mean(substrate.getTransport())
meanEvidence   = mean(SubstrateState.computeEvidence(...))
```

`[SOURCE]` The controller sets `setRaining` / `setThundering` on `ServerWorldProperties`
(`:114-149`). It **never** sets `rainTime` or `thunderTime`. It logs `START_RAIN` unconditionally
on every RAIN decision (`:126-135`), so log-line counts are sample counts, not transitions. This is
the single most common attribution error in the campaign notes.

`[SOURCE]` `SubstrateInterpretationEngine.computeSemantics` defines the inputs:

```
ecologicalStress        = clamp01(evidence·readiness·0.55 + localGradient·8.0 + (1−capacity)·0.25)
environmentalStability  = clamp01((1−readiness)·0.45 + evidence·(capacity·0.35 + convergence·0.20))
```

(`SubstrateInterpretationEngine.java:43-46`).

`[SOURCE]` `WeatherActuator` is a no-op telemetry stub; it does not drive weather. There is **one**
world-level flag, not a per-region weather system.

---

## 2. Telemetry method

`[OBSERVATION]` The raw experiment log was 3.8 GB / 10,037,740 lines with 339,386
`interpretation_snapshot` records. A replay sample of **12,259 ticks** was extracted over a run of
**12,289 s** (final tick 245,185). Snapshots are emitted every 20 ticks
(`ExperimentLogger.SUBSTRATE_SNAPSHOT_PERIOD=20`), so the sample is a 1-in-20 view, not every tick.

The replay reconstructs the `decide()` function offline from the recorded `meanStress`,
`meanStability`, `meanActivation`, `meanTransport`, `meanEvidence`, and the current `raining` /
`thundering` flags. It is a deterministic replay of the source predicate, not a live run.

A second, independent reading comes from the session-01 report
(`S3F_WEATHER_ATTRIBUTION.md`), which samples `interpretation_snapshot` through tick 95,600. The two
readings differ in absolute stability (session report ≈0.06→0.478; replay median 0.6547), but
**both** are far below `RAIN_STABILITY_STOP=0.80`. The conclusion below is robust to the
discrepancy; the exact stability level should be re-measured in the implementation run.

---

## 3. Observed distributions

`[OBSERVATION]` Replay over 12,259 sampled ticks:

| Statistic | Stress | Stability |
|---|---:|---:|
| Median | 0.5524 | 0.6547 |
| Maximum | 0.876 | 0.6557 |
| Minimum after first joint onset | 0.2193 | — |
| Maximum after first joint onset | — | 0.6557 |

`[DERIVATION]` The stability channel is nearly **constant**: median `0.6547`, maximum `0.6557`
(range ≈0.001). It therefore cannot discriminate a "release" event at any threshold in that
neighbourhood. This is the structural reason the hysteresis behaves badly.

First joint rain-start condition `[OBSERVATION]`:

| Quantity | Value |
|---|---:|
| Session tick of first `stress>0.38` and `stability<0.72` | 25,920 |
| World tick at that sample | 61,905 |
| Inferred world−session offset | 35,985 |
| First `stress≤0.30` after onset | 26,080 |
| First `stability≥0.80` after onset | **never** |
| `STOP_RAIN` decisions in session-01 report | **0** |
| `START_THUNDER` decisions in session-01 report | **0** |
| `START_RAIN` lines in session-01 report (through 95,600) | 6,116 |
| `START_RAIN` lines in full 3.8 GB log | 43,233 |

`[DERIVATION]` `START_RAIN` is logged every RAIN decision, so 6,116 lines over 33,700 ticks is a
re-assertion cadence of roughly one every 5.5 ticks, not 6,116 weather changes.

`[DERIVATION]` The replay's inferred CLEAR at 26,080 is **not** necessarily a logged `STOP_RAIN`.
The CLEAR branch logs only when `world.isRaining()` is true at that moment
(`RegionalWeatherCoordinator.java:137-146`); if vanilla or another path already cleared the flag,
the decision is still CLEAR but no `STOP_RAIN` line is emitted. This is consistent with the
session-01 report's zero `STOP_RAIN` count and is another reason log-line counts must not be read as
transition counts.

---

## 4. Why the current controller latches

`[DERIVATION]` Once raining, the predicate is

```
stress > 0.30  AND  stability < 0.80
```

Because `stability` never reaches 0.80, the second conjunct is always true; the release therefore
depends **entirely** on `stress ≤ 0.30`. The stress median is 0.552 and it only dipped below 0.30
once (at 26,080) before rising again. The result is a near-latch: 99.16% of post-onset samples are
wet, with a longest wet run of 10,803 samples.

`[DERIVATION]` This is not a bug in the boolean algebra; it is a **signal-design** defect. The
stability stop channel was intended to release rain when the substrate stabilises, but the
stability observable is saturated near 0.655 and cannot cross 0.80. The controller is effectively
"rain while stress > 0.30", with no independent release channel.

`[SOURCE]` Vanilla interference is a second, independent risk: with `doWeatherCycle=true`, vanilla
`tickWeather` can set `rainTime`/`thunderTime` and override UTD's flags. UTD never writes those
fields. The session-01 probe observed vanilla rain and thunder exactly when `clearWeatherTime`
reached 0 (`S3F_WEATHER_ATTRIBUTION.md` §3). With `doWeatherCycle=false`, UTD alone held
`raining=1` for the whole probe (§4).

---

## 5. Candidate configurations

`[OBSERVATION]` Six configurations were replayed over the same 12,259 samples. "Transitions" counts
state changes in the replay; "wet after onset" is the fraction of post-onset samples that are wet;
"longest wet/dry" are sample counts.

| ID | Start stress | Stop stress | Start stab | Stop stab | Transitions | Onsets | Stops | Wet after onset | Longest wet | Longest dry |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **C0 current** | 0.38 | 0.30 | 0.72 | 0.80 | 3 | 2 | 1 | **0.9916** | 10,803 | 1,295 |
| C1 stop-stability reachable | 0.38 | 0.30 | 0.72 | **0.60** | **8,242** | 4,121 | 4,121 | 0.2401 | 2,564 | 1,295 |
| C2 centered hysteresis | **0.55** | **0.45** | **0.70** | **0.65** | 2,951 | 1,476 | 1,475 | 0.3261 | 3,478 | 4,239 |
| C3 high start | **0.62** | **0.50** | 0.72 | 0.80 | **2** | 1 | 1 | 0.7970 | 3,728 | 6,816 |
| C4 narrow hysteresis | 0.38 | **0.36** | 0.72 | 0.80 | 3 | 2 | 1 | 0.9873 | 10,803 | 1,295 |
| C5 stability start lowered | 0.38 | 0.30 | **0.60** | **0.65** | 4 | 2 | 2 | 0.3360 | 3,615 | 7,188 |

`[DERIVATION]` Reading the table:

- **C0** latches (99.2% wet after onset).
- **C1** removes the latch but creates 8,242 transitions — chattering, because stability hovers
  around 0.655 and crosses 0.60 in both directions every few samples.
- **C2** reduces chattering to 2,951 but still oscillates; it also raises the start threshold to
  0.55, which is a **threshold change**, not a hysteresis fix.
- **C3** is the only clean config (2 transitions), but it delays onset to tick 34,320 and requires
  stress > 0.62; it is a high-stress-only policy, not the intended moderate-stress rain.
- **C4** narrows the stress hysteresis (0.38/0.36) and still latches, because the binding constraint
  is stress staying above 0.30/0.36, not the width of the band.
- **C5** lowers the start stability to 0.60 and stop to 0.65, producing 4 transitions; it works in
  this sample but is fragile because the stability signal is near-constant at 0.655 — a small
  calibration shift would reintroduce chatter.

`[DERIVATION]` No single global threshold pair both (a) keeps the intended moderate-stress onset and
(b) gives clean hysteresis, because the two observables are not independent: stress is the only
varying signal, and stability is a near-constant. The fix is architectural (regional requests +
dwell/cooldown + a responsive release signal), not a threshold tweak.

---

## 6. Thunder reachability

`[OBSERVATION]` Thunder requires **all** of:

```
stress > 0.62 (0.55 if already thundering)
activation > 0.35
transport  > 0.12
```

Recorded maxima:

| Quantity | Replay sample max | Session-01 report |
|---|---:|---:|
| Activation | 0.0366 | ≈0–0.013 (`chunkinfo`), ≈5e−22 (harness) |
| Transport | 7.2e−6 | 0.03–0.08 |
| `START_THUNDER` | 0 | 0 |

`[DERIVATION]` Both activation and transport fail their gates by one to four orders of magnitude in
every reading. Thunder is **unreachable** in Run 1, regardless of the stress threshold. The
`thundering=1` observed later in `level.dat` was vanilla, not UTD (`S3F_WEATHER_ATTRIBUTION.md` §3).

`[DERIVATION]` Lowering `THUNDER_ACTIVATION` or `THUNDER_TRANSPORT` to force thunder would be
fitting the threshold to the run, not validating the mechanism. It is not recommended.

---

## 7. Regional arbitration protocol (design)

`[DESIGN]` The current controller is a **global mean-stress controller**. It cannot attribute a
weather change to a region, and it cannot satisfy a per-region request. The following protocol makes
the regional layer explicit while acknowledging the engine limitation.

### 7.1 Per-region request

Each region `r` maintains:

```
evidence_r, stress_r, stability_r, activation_r, transport_r
```

and emits a request each evaluation:

```
THUNDER  if stress_r > 0.62 and activation_r > 0.35 and transport_r > 0.12
RAIN     if stress_r > 0.38 and stability_r < 0.72
CLEAR    if stress_r < 0.30 and stability_r > 0.80
NONE     otherwise
```

with confidence

```
c_r = evidence_r · |stress_r − threshold| / threshold     (clamped to [0,1])
```

Each region keeps its **own** hysteresis (the start/stop pairs above) and its own dwell timer.

### 7.2 Arbitration

```
W_THUNDER = Σ c_r [request_r = THUNDER]
W_RAIN    = Σ c_r [request_r ∈ {RAIN, THUNDER}]
W_CLEAR   = Σ c_r [request_r = CLEAR]
W_TOTAL   = Σ c_r [request_r ≠ NONE]
```

Decision:

1. `THUNDER` if `W_THUNDER / W_TOTAL ≥ θ_T` (e.g. 0.60) and `W_THUNDER ≥ θ_abs` (e.g. 0.20).
2. Else `RAIN` if `W_RAIN / W_TOTAL ≥ θ_R` (e.g. 0.50) and `W_RAIN ≥ θ_abs`.
3. Else `CLEAR` if `W_CLEAR / W_TOTAL ≥ θ_C` (e.g. 0.60) and no rain quorum.
4. Else hold the current state (no change).

### 7.3 Persistence and cooldown

- A decision must hold for `P` consecutive evaluations (e.g. `P=20` ticks) before actuation.
- After any actuation, a cooldown `C` (e.g. 600 ticks) blocks the opposite decision.
- The aggregate itself has hysteresis: the stop threshold is looser than the start threshold, and
  the aggregate state is sticky until a quorum of regions requests the opposite.

### 7.4 Global-vs-regional actuation limitation

`[SOURCE/DESIGN]` Minecraft weather is a **world-level** property (`ServerWorldProperties`). There
is no vanilla per-biome rain flag. Therefore:

- The coordinator can only set the world flag; "regional weather" means "world weather arbitrated
  from regional evidence", not "rain in region A only".
- True per-region weather would require a client-side renderer or a modded dimension/weather layer,
  which is out of scope.
- The audit must not claim regional validation from a global mean. A valid claim is: "the world
  flag was actuated by a quorum of regional requests, and the request set is logged per region."

### 7.5 Why this fixes the latching

`[DERIVATION]` With per-region hysteresis, a region that has relaxed below its stop threshold
requests CLEAR even while another region is still stressed. The quorum can then release the world
flag when the *majority of evidence* is quiet, instead of waiting for the global mean to fall below
0.30. The dwell/cooldown prevents the C1/C2 chattering. The stability channel is no longer a
single global near-constant; each region's stability is evaluated against its own baseline.

---

## 8. Recommendation

`[DESIGN]`

1. **Keep the start thresholds** `RAIN_STRESS_START=0.38`, `RAIN_STABILITY_START=0.72`. Do not
   lower them to force S3-F.
2. **Make the release explicit.** Either:
   - treat the stop as stress-only (`stress ≤ 0.30`) and document that the stability stop is
     inactive because stability saturates below 0.80; or
   - raise `RAIN_STABILITY_STOP` to a value above the observed maximum (e.g. `0.90`) and state the
     same; or
   - make stability responsive (rescale/normalize it) so a stop at `0.65–0.70` is meaningful, then
     re-run C1/C5.
   Do **not** set `RAIN_STABILITY_STOP` to `0.60` without rescaling stability; C1 shows it
   chatters.
3. **Add the regional arbitration layer** (§7) with per-region hysteresis, evidence-weighted
   quorum, dwell, and cooldown.
4. **Freeze vanilla weather** (`doWeatherCycle=false`) during attribution runs, or set
   `rainTime`/`thunderTime` explicitly; otherwise vanilla can override UTD and invalidate the
   attribution.
5. **Do not claim thunder validation.** Activation and transport are orders of magnitude below the
   gates; thunder is unreachable in Run 1.
6. **Re-measure stability** in the implementation run. The replay median (0.6547) and the session
   report (≈0.478) disagree; the conclusion (below 0.80) holds, but the release design depends on
   the actual distribution.

`[DERIVATION]` Under the current single global mean, the controller is a near-latching
stress-threshold switch. C3 (high start 0.62/0.50) is the only tested configuration with clean
transitions, but it changes the policy to high-stress-only. The honest conclusion is: **the deployed
weather controller does not demonstrate hysteresis, and the regional layer it claims does not
exist.** S3-F is not passed.

---

## 9. References

- `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java:26-150`
- `src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java:43-46`
- `src/main/java/com/utdmod/core/TensionServerTick.java:446-455`
- `src/main/java/com/utdmod/field/WeatherActuator.java` (no-op stub)
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-01/S3F_WEATHER_ATTRIBUTION.md`
- `/tmp/opencode/weather_replay.json` (replay output; not production evidence)
- `/tmp/opencode/weather_ticks.csv` (extracted series; not production evidence)
