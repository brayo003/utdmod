# LOW_RATE_DISTURBANCE_REPRODUCTION

**Purpose:** independently reproduce whether the production succession model fails to accumulate
disturbance at low sustained forestry rates, quantify thresholds/equilibria, and determine
whether this is a defect or a decision about intended model semantics.  
**Method:** independent Java transcription validated bit-exact against real
`SuccessionModel.update` (34,792 update calls, 0 failures; see
`simulation/validation/VALIDATION_REPORT.md`). No production tuning or changes.

All numerical results below are **REPRODUCED** deterministic outputs in `simulation/results/`
(`run_results.csv`, `onset_thresholds.csv`, `event_timing.csv`, `SUMMARY.md`).

---

## 1. Recipe reproduced

The audited event flow is:

1. Forestry event carries `FORESTRY` weight `1.0`; `DisturbanceInterpreter` normalizes by
   `REFERENCE=6.0`, giving `1/6 ≈ 0.166667` energy per tree.
2. Energy for one regional update is the counter increment since the previous update, converted
   to normalized energy, capped at `MAX_PER_STEP=2.0`.
3. `SuccessionModel.update(state, energy, support, tick)`:
   - injects H with `b = 1 - exp(-1.5 * energy)`, then decays `H *= exp(-dt/90)`;
   - sets `q = clamp(1 - H/0.30, 0, 1)`;
   - if energy > 0, degrades D, resets R;
   - else if support > 0 and D > 0, recovers only if `q > 0`, otherwise HOLD;
   - recovery completion is D-authoritative.

A rate of `0.14 trees/s` with cadence 4 ticks (0.2 s physical) means one tree per two updates on
average; the model's `CUR` dt computes 0.8 s per update.

**Note on event timing (SOURCE/REPRODUCED):** the simulation batches events by update boundary
(`event_timing.csv`). A single event at ticks 0–4 delivers at tick 4; ticks 5–8 at tick 8.
Two events whose gap leaves an intervening update where recovery runs can produce a lower peak D
(`0.1167`) than two events in consecutive buckets (`0.235`). The low-rate thresholds are therefore
a property of the scheduler/update grid plus the recurrence, reproduced deterministically.

---

## 2. Core production result at 0.14 trees/s

Protocol: 0.14 trees/s for 600 s, then 1800 s quiet, support 1.0, cadence 4 ticks.

| Config | tEarly (s) | tDegraded | tSevere | tFractured | D@stop | H@stop | Recovery onset (s) | tHealthy (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CUR (production) | 78.6 | 128.6 | 178.6 | 221.6 | 4.0000 | 0.5077 | 12.0 | 17.0 |
| PHY (physical dt) | 71.6 | 121.6 | 171.6 | 214.4 | 4.0000 | 0.7871 | 87.0 | 92.0 |
| CUR+LAT (diagnostic) | 64.4 | 114.4 | 164.4 | 207.2 | 4.0000 | 0.5077 | 65.0 | 70.0 |
| PHY+LAT (diagnostic) | 64.4 | 114.4 | 164.4 | 207.2 | 4.0000 | 0.7871 | 87.0 | 92.0 |

**Conclusion:** the earlier prior-simulator result is reproduced. At moderate sustained cutting,
production degrades to FRACTURED and recovers within the quiet window. The difference between
`CUR` and `PHY` here is mainly recovery timing (H decay 4× slower in `PHY`) and small stage-time
shifts.

---

## 3. Low-rate blind spot and boundary thresholds

### 3.1 Sustained equilibrium (3600 s continuous, no quiet)

| Rate (trees/s) | CUR final D / H / stage | PHY final D / H / stage | CUR+LAT final stage |
|---:|---|---|---|
| 0.05 | 0.0749 / 0.3225 / HEALTHY | 4.000 / 0.5864 / FRACTURED | HEALTHY |
| 0.10 | 0.0667 / 0.4379 / HEALTHY | 4.000 / 0.7282 / FRACTURED | FRACTURED |
| 0.14 | 4.000 / 0.5077 / FRACTURED | 4.000 / 0.7871 / FRACTURED | FRACTURED |
| 0.50 | 4.000 / 0.7627 / FRACTURED | 4.000 / 0.9261 / FRACTURED | FRACTURED |

**REPRODUCED.** Production never leaves HEALTHY at 0.05 or 0.10 trees/s sustained for 3600 s,
and reaches FRACTURED at 0.14 and 0.50. Physical-time interpretation reaches FRACTURED even at
0.05. Wiring the retired latency predicate changes production's 0.10 outcome to FRACTURED while
0.05 stays HEALTHY. Therefore the presence/position of the low-rate boundary is controlled by the
dt and latency semantics, not solely by the degradation/recovery coefficients.

### 3.2 Bisection onset thresholds (600 s on + 1800 s quiet)

| Config | D1 (EARLY) | D2 (DEGRADED) | D3 (SEVERE) | D4 (FRACTURED) |
|---|---:|---:|---:|---:|
| CUR | 0.106743 | 0.106816 | 0.106925 | 0.107023 |
| PHY | 0.026834 | 0.031667 | 0.041667 | 0.051667 |
| CUR+LAT | 0.059578 | 0.059578 | 0.059578 | 0.059613 |
| PHY+LAT | 0.026834 | 0.031667 | 0.041667 | 0.051667 |

Broad rate sweep (selected; full table in `results/run_results.csv`):
- `CUR` at 0.10: no stage reached, maxD `0.1167`; at 0.115: reaches all stages including
  FRACTURED (tEarly 113.2, tDegraded 174.0, tFractured 287.0); at 0.14 core; at 1.0: tEarly 10.0,
  tDegraded 17.0, tSevere 24.0, tFractured 30.0.
- `PHY` at 0.05: maxD `3.8836` (SEVERELY_DEGRADED, no FRACTURED in this 600 s protocol), tEarly
  220.0; at 0.06: reaches FRACTURED (maxD 4.0, tEarly 166.8, tFractured 500.0). The 3600 s
  sustained run at 0.05 does reach FRACTURED because accumulation continues beyond 600 s.

**REPRODUCED threshold effect:** production's effective low-rate boundary is ~0.1067 trees/s for
all stages in this protocol; physical-time behavior lowers the D1 threshold by 4× (to ~0.0268)
and D4 to ~0.0517. Wiring latency shifts `CUR` threshold to ~0.0596 (roughly half of production,
not the same as physical dt, because latency acts on ticks independent of dt). `PHY+LAT`
matches `PHY` thresholds; latency wiring is masked once H decay already keeps q suppressed.

---

## 4. Starting-state and schedule interactions (reproduced)

### 4.1 Starting-state memory

- No new disturbance, support 1.0, 1800 s quiet:
  - Without latency, D1–D4 start states recover from first update (`onset 0.2 s`, tHealthy 1.2 /
    2.4 / 3.6 / 4.6 s).
  - With latency wired, recovery is delayed (onset 27.6 / 40.0 / 52.6 / 65.0 s; tHealthy 28.6 /
    42.2 / 56.0 / 69.4 s).
  - `HIGH_H` start (D=2, H=0.8) delays recovery onset to 22.2 s (`CUR`) vs 88.4 s (`PHY`).
- Starting states under 0.10 trees/s stress:
  - `CUR` from HEALTHY never reaches EARLY (maxD `0.116667`); degraded start states recover toward
    baseline (final D down to ~0.07–0.09) despite ongoing 0.10 trees/s.
  - `PHY` degrades all starts to FRACTURED; `CUR+LAT` degrades all starts to FRACTURED (already
    D>=1 starts often at t=0.2 s and FRACTURED by 90–230 s).

**INFERENCE:** at rates between the production boundary and the physical/latency boundary, the
current production model can "heal" a degraded unit under ongoing light cutting, whereas the
alternate readings accumulate to FRACTURED. This is the central observable consequence of Decision
A/C.

### 4.2 Equal-total schedules: concentration vs dispersion

84 trees over 600 s (total requested energy 84×1/6 = 14.0 if uncapped):

| Schedule | CUR result | PHY result |
|---|---|---|
| Continuous 0.14/s | tEarly 78.6, FRACTURED, Hstop 0.5077 | tEarly 71.6, FRACTURED, Hstop 0.7871 |
| 84 singles evenly | identical to continuous | identical to continuous |
| 42 pairs | tEarly 100.0, FRACTURED 257.2 | tEarly 71.6, FRACTURED 214.4 |
| 12×7 bursts (50 s) | maxD 0.854, HEALTHY (recovers between bursts) | FRACTURED, tEarly 100, tFrac 250 |
| 4×21 bursts (150 s) | maxD 1.493, applied energy 8.0 (requested 14.0) | same maxD 1.493 / 8.0 |
| 1×84 burst at 600 s | maxD 1.4, applied energy 2.0 (cap), EARLY, Hstop 0.9418 | same maxD 1.4, Hstop 0.9481 |

**REPRODUCED.** Event grouping and `MAX_PER_STEP=2.0` truncation matter. Equal total energy does
not guarantee equal outcomes; grouped bursts can be capped, while dispersed singles equal
continuous input under current recurrence because there is no event-timing phase beyond the
update grid. This is an existing model property, not a tuning target in this audit.

### 4.3 Intermittent 60 s on / 60 s off at 0.14 trees/s

- `CUR`: maxD `0.8516`, never FRACTURED, final HEALTHY (recovers during off periods).
- `PHY`: maxD `4.0`, tEarly `131.6`, tFractured `394.4`.
- `CUR+LAT`: maxD `1.1398`, tEarly `298.6`.
- `PHY+LAT`: maxD `4.0`, tEarly `124.4`, tFractured `387.2`.

**REPRODUCED.** The off-period recovery fully prevents FRACTURED in production at this cycle;
faster physical-time H decay? Actually physical `dt` means slower H decay -> H stays high ->
suppresses between-pulse recovery -> accumulates to FRACTURED. Diagnostic latency wiring also
blocks between-pulse recovery. This confirms the effective boundary is H persistence across the
off interval.

---

## 5. Interpretation against intent

### What is established
- **CONFIRMED / REPRODUCED:** the current production model has a low-rate blind spot in the
  tested protocol: at 0.10 trees/s and below (600 s on, 1800 s quiet) it never reaches
  EARLY_DISTURBANCE; sustained 0.10 trees/s stays HEALTHY for 3600 s; at 0.14 trees/s it
  saturates and recovers.
- **CONFIRMED:** the low-rate outcome is inverted/neutralized by changing only the `dt` reading
  (`PHY`) or by wiring the dead latency predicate (`CUR+LAT`), with no coefficient changes. All
  three are implemented-model facts/ counterfactuals, not proposals.
- **CONFIRMED:** model memory (`H`, `D`) and initial state affect whether a unit degrades; it is
  not a simple instantaneous threshold on rate.
- **CONFIRMED:** concentrated bursts capped by `MAX_PER_STEP=2.0` and event spacing/discrete
  update boundaries materially change outcomes.

### What is not established
- **UNRESOLVED:** whether the low-rate blind spot is a defect against design intent. The design
  archive's recorded intent includes separating sustained from light disturbance using a
  recovery gate and describes a nominal `dt=0.8 s`; but the original audit's description of the
  latency predicate as active is contradicted by source, and the timestep expression is
  4× physical. Without owner resolution of Decision A (timestep) and Decision B (latency), there
  is no single authoritative baseline from which to label 0.10 trees/s behavior "correct" or
  "wrong".
- **NOT TESTED:** live game-play under a controlled low-rate forestry protocol (the campaign
  matrix has no such pass). Existing campaign statuses are unchanged.
- **INFERENCE:** if the owner intends light selective logging to recover between events, the
  current `CUR` behavior at ≤0.10 trees/s is consistent with that intent, but then the
  `0.14`/`0.10` boundary and `dt` semantics should be explicitly documented and tested. If the
  owner intends continuous low-rate cutting to accumulate (as `PHY`/`CUR+LAT` do), the current
  production behavior is a reachability defect requiring a model change after owner decision.
- **INFERENCE:** merely lowering a threshold or tuning `DEGRADATION_RATE` to force low-rate
  accumulation would not resolve the dimensional ambiguity and is explicitly not recommended by
  this audit; no coefficients were changed.

---

## 6. Required evidence before any production fix

1. Owner Decision A (timestep semantics) and Decision C (accept or change low-rate behavior),
   with explicit acceptance range for light vs sustained rates and duration.
2. Decision B on latency predicate: retire (with cleanup of comments/tests) or wire (with
   persistence fix for `lastDisturbanceTick` and acceptance tests) — not both.
3. Controlled protocol definition for low-rate acceptance (rate grid including <=0.05, 0.10,
   0.14; duration; cadence; support; starting states) fixed before tuning.
4. Re-run validated simulator across that protocol plus updated unit tests and full 1,659-test
   suite if any production change is authorized.
5. Live campaign evidence at the chosen protocol; current live record does not exercise
   succession at controlled rates.
