# SUCCESSION_MODEL_ACCEPTANCE_REVIEW

**Base:** `defect-correction-baseline` @ `316fbff`  
**Evidence classes:** SOURCE FACT, TEST RESULT, LIVE EVIDENCE, DESIGN STATEMENT, INFERENCE.

---

## 1. Source-verified recurrence

`SuccessionModel.update(SuccessionState state, double disturbance, double recoverySupport, long tick)`
(`src/main/java/com/utdmod/ecology/SuccessionModel.java:350-431`):

| Step | Exact source behavior |
|---|---|
| Null input | Returns `Transition.NULL_STATE` |
| Mature state | If `stage.isMature()` (`ANCIENT`), returns `Transition.MATURE`; no state change |
| Tick bookkeeping | `state.setLastSuccessionUpdate(tick)` |
| Elapsed ticks | `dtTicks = tick - state.historyUpdateTick()` |
| Timestep | `dt = NOMINAL_DT` (`0.8`) when `dtTicks <= 0`; else `dt = NOMINAL_DT * (dtTicks / 4.0)` |
| H injection | `b = 1 - exp(-ETAN_H * disturbance)` with `ETAN_H=1.5` |
| H injection state | `hInjected = hPrev + (1 - hPrev) * b` |
| H decay | `a = exp(-dt / TAU_H)` with `TAU_H=90.0`; `hNext = clamp(a * hInjected, 0, 1)` |
| Persist H | `setHistory(hNext)`, `setHistoryUpdateTick(tick)` |
| Recovery gate | `q = clamp(1 - hNext / H_Q, 0, 1)` with `H_Q=0.30` |
| Input sanitisation | `energy = sanitize(disturbance, 0.0, Double.MAX_VALUE, 0.0)`; `support = sanitize(recoverySupport, 0.0, 1.0, 0.0)` |
| Degrade branch | If `energy > 0`: degrade, reset `recoveryProgress=0`, return `DEGRADE` |
| Recover branch | Else if `support > 0 && D > 0`: if `q > 0` recover and return `RECOVER`, else `HOLD` |
| Dormant branch | Else return `HOLD` |
| Post-branch block | Lines 426–429 are unreachable in production because the `if` condition is the exact complement of the preceding `else if` condition at line 408 |

Constants (`SuccessionModel.java:141-189,315-320`):

- `MAX_PROGRESS=4.0`, `D_COMPLETE=1e-3`, `R_COMPLETE=3.999`, `STAGE_HYSTERESIS=0.25`.
- `DEGRADATION_RATE=1.0`, `STABILITY_RESISTANCE=0.6`.
- `GROUND_DISTURBANCE_RATE=0.35`, `VEGETATION_LOSS_RATE=0.45`,
  `REGENERATION_LOSS_RATE=0.30`, `STABILITY_LOSS_RATE=0.10`.
- `RECOVERY_RATE=0.25`, `RECOVERY_DEGRADATION_RELIEF=0.7`, `GROUND_RESTORE_RATE=0.20`,
  `VEGETATION_RESTORE_RATE=0.30`, `REGENERATION_RESTORE_RATE=0.25`,
  `STABILITY_RESTORE_RATE=0.08`.
- Stage mapping: degradation `D <1 HEALTHY`, `[1,2) EARLY_DISTURBANCE`, `[2,3) DEGRADED`,
  `[3,4) SEVERELY_DEGRADED`, `>=4 FRACTURED`; recovery ladder uses `R` bands with hysteresis.
- Degrade reserves stage via `degradationStageFor(D, previousStage)`; hysteresis prevents
  flicker on threshold boundaries. Recovery completion is D-authoritative (`D <= D_COMPLETE`
  completes HEALTHY; otherwise `MATURE_RECOVERY` with D retained).
- Persistence: `SuccessionState` stores/clamps all fields and NBT serializes them
  (`toNbt`/`fromNbt`); all setters clamp ranges via `sanitize`/`clamp`.

**SOURCE FACT — dead latency code.** `recoveryLatencyTicks`, `disturbanceFreeTicks`, and
`recoveryQualified` (`SuccessionModel.java:231-255`) have zero production call sites.
`lastDisturbanceTick` is set in `degrade()` (`:486`) and persisted, but is never read on the
recovery path. Commit history shows the predicate arrived inert in `93ae4cc` and was never wired
in any committed tree. The design archive documents this and recommends CP-8 (retire it); no owner
ratification for that retirement was found in the reviewed audit material.

---

## 2. Validation: independent transcription vs production

Evidence: `simulation/validation/VALIDATION_REPORT.md`,
`simulation/validation/branch_coverage.csv`, `structured_cases.csv`, `randomized_fuzz.csv`,
`special_inputs.csv`, `variant_self_checks.csv`.

**TEST RESULT — PASS.**

- Compare independent transcription (`updateOracle`) against real `SuccessionModel.update` in
  production `dt` / latency-unwired mode.
- Bit-exact comparison for stage, D, R, H, ground disturbance, vegetation, regeneration, stability,
  soil maturity, last succession update, last disturbance tick, history update tick, and returned
  transition.
- **34,792 update calls, 0 failures.**
- Branch coverage: `RECOVER=2244`, `DEGRADE=16738`, `HOLD=15806`, `MATURE=3`, `NULL_STATE=1`.
- Structured cases: all 7 starting presets, forced branches, healthy completion (`D <= D_COMPLETE`
  -> HEALTHY), MATURE_RECOVERY completion (D retained), exact D_COMPLETE boundary, recovery ladder,
  171 hysteresis probes, 5 clamp boundary sets, NBT round-trip, 10 dt edge-case updates, and a
  56-case non-finite/invalid input matrix all pass.
- Fuzz: 16 deterministic seeds × 2,000 steps plus 600-step backward/equal-tick trace, 0 failures.
- Diagnostic variant self-checks: production vs physical `dt` differs by exact exponential factor;
  wired latency holds D1 at tick 400 (quiet 400 < required 550) and recovers at tick 600;
  unwired recovers immediately.

**Robustness observations (SOURCE/TEST):**

| Input | Observable behavior |
|---|---|
| `disturbance = NaN` | `b` becomes NaN; clamp/sanitize causes H to reset to 0; sanitized energy 0 means no degradation, so a `NaN` disturbance looks like a quiet step with H reset |
| `disturbance = +Infinity` | `b=1`; no degradation because energy sanitises to 0, but H jumps to `a` (near 0.99) |
| `disturbance = -Infinity` or negative | H injection `b` can be negative, lowering H; sanitized energy 0 means no degradation |
| `recoverySupport = NaN/±Infinity` | Sanitized to 0, so recovery is held/dormant |
| Setters with NaN/±Infinity/out-of-range | Clamp into documented ranges |

These are robustness observations about existing behavior, not proposed edits. Whether callers can
supply such values and whether hardening is desired is **UNRESOLVED / owner or implementation
decision**, not part of the timestep/latency production change.

**Minor source hygiene finding (CONFIRMED):** `SuccessionModel.java:426-429` is unreachable and
could mislead readers into thinking a recovery-stage telemetry mutation occurs on a HOLD path.
Removing it is a future cleanup decision, not performed here.

---

## 3. Core behavior results (independent simulator)

All results below are **REPRODUCED** by `CrossAuditSuccessionSim` (`results/run_results.csv`,
`results/SUMMARY.md`). Protocol: 0.14 forestry trees/s for 600 s, recovery support 1.0, 4-tick
cadence, then 1800 s quiet.

| Config | `dt` mode | tEarly (s) | tDegraded (s) | tSevere (s) | tFractured (s) | D@stop | H@stop | Recovery onset (s) | tHealthy (s) | Final stage |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| CUR | production `0.8*dtTicks/4` | 78.6 | 128.6 | 178.6 | 221.6 | 4.0000 | 0.5077 | 12.0 | 17.0 | HEALTHY |
| PHY | physical `dtTicks/20` | 71.6 | 121.6 | 171.6 | 214.4 | 4.0000 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| CUR+LAT | production `dt`, latency wired | 64.4 | 114.4 | 164.4 | 207.2 | 4.0000 | 0.5077 | 65.0 | 70.0 | HEALTHY |
| PHY+LAT | physical `dt`, latency wired | 64.4 | 114.4 | 164.4 | 207.2 | 4.0000 | 0.7871 | 87.0 | 92.0 | HEALTHY |

**Interpretation (INFERENCE):** the core 0.14 trees/s behavior reaches FRACTURED and fully
recovers under all four diagnostic interpretations. It does not distinguish the intended model;
that is done by the low-rate, starting-state, cadence, and schedule probes.

---

## 4. Low-rate reachability

### 4.1 Onset thresholds (600 s on + 1800 s quiet, bisection)

| Config | D1 threshold (trees/s) | D2 | D3 | D4 |
|---|---:|---:|---:|---:|
| CUR | 0.106743 | 0.106816 | 0.106925 | 0.107023 |
| PHY | 0.026834 | 0.031667 | 0.041667 | 0.051667 |
| CUR+LAT | 0.059578 | 0.059578 | 0.059578 | 0.059613 |
| PHY+LAT | identical to PHY (0.026834 / 0.031667 / 0.041667 / 0.051667) | | | |

**REPRODUCED.** At rates below ~0.1067 trees/s, current production (`CUR`) never reaches
`EARLY_DISTURBANCE` in this protocol; `maxD` stays around `0.1167` at 0.10. Physical `dt`
(`PHY`) reaches FRACTURED down to ~0.052 trees/s. Diagnostic latency wiring (`CUR+LAT`) lowers
the reachable threshold to ~0.0596, because blocking between-event recovery allows accumulation.

### 4.2 Sustained equilibrium (3600 s, no quiet)

| Rate (trees/s) | CUR | PHY | CUR+LAT | PHY+LAT |
|---:|---|---|---|---|
| 0.05 | HEALTHY (`D=0.0749, H=0.3225`) | FRACTURED | HEALTHY (`D=0.0749, H=0.3225`) | FRACTURED |
| 0.10 | HEALTHY (`D=0.0667, H=0.4379`) | FRACTURED | FRACTURED | FRACTURED |
| 0.14 | FRACTURED | FRACTURED | FRACTURED | FRACTURED |
| 0.50 | FRACTURED | FRACTURED | FRACTURED | FRACTURED |

**REPRODUCED.** The production reading has a stable low-rate basin where H drains below `H_q`
between events and the H gate allows recovery after each event, so D never accumulates. Under
the physical-time reading, H decays 4× slower, keeping `q=0` between events at the same rates and
allowing degradation to accumulate. There is no intermediate persistent partial-degradation
equilibrium in these runs: outcomes are either bounded near-healthy or saturated FRACTURED.

### 4.3 Intermittent and impulse

- **Intermittent 60 s on / 60 s off at 0.14 trees/s, 600 s then quiet:** CUR maxD `0.8516`
  (never FRACTURED, healthy by quiet), PHY maxD `4.0` with tEarly `131.6`, tFractured `394.4`;
  CUR+LAT maxD `1.1398`, tEarly `298.6`; PHY+LAT maxD `4.0`, tEarly `124.4`, tFractured `387.2`.
- **Single 10-tree impulse (applied energy capped at 2.0 because 10 × 1/6 = 1.6667 < 2.0):**
  all configs reach maxD `1.1667`/EARLY; recovery onset `25.2 s` (CUR), `100.8 s` (PHY),
  `29.8 s` (CUR+LAT), `100.8 s` (PHY+LAT). Physical `dt`'s slower H decay delays recovery start
  by ~75 s even though the single-step damage is identical.

---

## 5. Starting states, cadence, concentration

### 5.1 Starting-state quiet recovery (no disturbance, support 1.0, 1800 s)

**REPRODUCED (source behavior).** Without latency, D1–D4 presets recover from the first update
onward (`recoveryOnset = 0.2 s`; tHealthy ≈ 1.2 / 2.4 / 3.6 / 4.6 s). With latency wired,
recovery onsets are delayed to `27.6 / 40.0 / 52.6 / 65.0 s` (D1–D4), with tHealthy ≈
`28.6 / 42.2 / 56.0 / 69.4 s`. `HIGH_H` (D=2, H=0.8) shows the H gate directly: CUR onset `22.2 s`
vs PHY onset `88.4 s`.

### 5.2 Starting-state stress (0.10 trees/s for 600 s + quiet)

**REPRODUCED.** CUR starting HEALTHY never reaches EARLY (`maxD 0.1167`); CUR starting from a
degraded preset recovers toward baseline instead of accumulating to FRACTURED. PHY and CUR+LAT
degrade nearly all starting presets to FRACTURED (PHY by tEarly 100–160 s depending on initial
state; CUR+LAT often already at D>=1 or reaches FRACTURED within 90–230 s). This confirms that
outcome depends on stored `D`/`H` memory and on the timestep/latency interpretation, not only on
the current rate.

### 5.3 Cadence sensitivity

At cadence `R` ticks (4, 8, 16, 64), physical elapsed is `R/20` s and production computed
`dt = 0.8 * R/4 = 0.2R` s, always 4× physical. CUR tHealthy after the core 600 s cut is
`17.0 / 22.0 / 32.0 / 91.2 s` for R=4/8/16/64; PHY is `92.0 / 96.8 / 107.2 / 168.0 s`. Both
physical interval and computed `dt` scale with cadence, so the ratio remains 4; recovery wall time
still degrades with slower cadence because `q(H)` and decay operate on fewer update steps.

### 5.4 Equal-total concentrated vs dispersed schedules (84 trees over 600 s)

**REPRODUCED.** Equal total energy does not produce equal outcomes; event grouping interacts with
`MAX_PER_STEP = 2.0` and between-event recovery:

| Schedule (84 trees total) | CUR maxD / outcome | PHY maxD / outcome |
|---|---|---|
| Continuous 0.14 trees/s | 4.0, tEarly 78.6, tFrac 221.6 | 4.0, tEarly 71.6, tFrac 214.4 |
| 84 single trees evenly spaced | 4.0, identical to continuous | 4.0, identical to continuous |
| 42 pairs of 2 trees | 4.0, tEarly 100.0, tFrac 257.2 | 4.0, tEarly 71.6, tFrac 214.4 |
| 12 bursts of 7 trees every 50 s | 0.854 (HEALTHY; recovers between bursts) | 4.0, tEarly 100.0, tFrac 250.0 |
| 4 bursts of 21 trees every 150 s | 1.493; applied energy 8.0 (requested total 14.0) | same 1.493 / 8.0 |
| One burst of 84 trees at 600 s | 1.4; applied energy 2.0 (cap), EARLY | same 1.4; recovery onset 103.6 vs 25.8 |

Event-timing boundary probes additionally confirm discrete update granularity: a single event at
ticks 0–4 is delivered at the tick-4 update; ticks 5–8 at tick 8; two events in consecutive
update buckets produce maxD `0.235`, while gaps that leave an intervening update at which recovery
runs yield maxD `0.1167`. Twenty-one trees in one update are capped to 2.0 energy and maxD `1.4`,
versus 21 stepped deliveries that deliver 3.5 energy and reach maxD `2.8`.

---

## 6. Acceptance verdict for the succession model

| Question | Verdict |
|---|---|
| Does the implementation match its own source equations, branches, clamping, persistence, and hysteresis? | **CONFIRMED / REPRODUCED** — bit-exact across 34,792 validated calls and fuzz |
| Is the timestep adequately specified and dimensionally consistent? | **No — UNRESOLVED / OWNER DECISION REQUIRED.** Formula gives 4× physical elapsed time; design archive says nominal step 0.8 s; `0.2 s` is not established as intended |
| Is the recovery-latency predicate active as documented in the original audit? | **CONTRADICTED** — dead code, never wired |
| Does low-rate behavior match design intent? | **UNRESOLVED / OWNER DECISION REQUIRED.** Under current `dt`, ≤0.10 trees/s never reaches EARLY in the 600 s protocol; under physical `dt` it degrades; wiring latency shifts the boundary and changes recovery |
| Is there internal arithmetic inconsistency? | **Yes for the `dt` semantics; no for the recurrence arithmetic itself.** Non-finite inputs expose sanitisation edge behavior |
| Are there minor code-hygiene defects? | **CONFIRMED** — unreachable lines 426–429; stale comments/tests implying latency is active; dead predicate retained |
| Is live succession acceptance demonstrated? | **No — NOT TESTED in the campaign under a controlled disturbance protocol; existing campaign statuses unchanged** |
| Does this audit justify a production fix now? | **No.** Owner decisions A–D and specified evidence are required first |
