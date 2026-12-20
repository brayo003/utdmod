# TIMESTEP_DIMENSIONAL_ANALYSIS

**Question:** is the succession model timestep adequately specified, and does `dt = 0.8` with
`dt = NOMINAL_DT * (dtTicks / 4.0)` correspond to seconds of elapsed time?  
**Decision:** owner decision **A** — see `OWNER_DECISION_REGISTER.md`.  
**No production change was made.**

---

## 1. Exact source expression

**SOURCE FACT** — `SuccessionModel.java:315-320,368-377`:

```java
static final double NOMINAL_DT = 0.8;
...
long dtTicks = tick - state.historyUpdateTick();
double dt = NOMINAL_DT; // default: assume one region step = 0.8 s
if (dtTicks > 0) {
    // Design: 4 ticks per region step at the design TPS gives dt = 0.8 s.
    // Compute dt proportionally: dt = 0.8 * (dtTicks / 4).
    dt = NOMINAL_DT * (dtTicks / 4.0);
}
```

For positive `dtTicks`:

```
computed dt = 0.8 * dtTicks / 4 = 0.2 * dtTicks  (in the units used by exp(-dt/TAU_H))
```

At Minecraft's 20 TPS:

```
physical elapsed seconds = dtTicks / 20 = 0.05 * dtTicks
computed dt / physical elapsed = 0.2 / 0.05 = 4.0
```

The region scheduler (`RegionEcologyManager.onEndServerTick`, `:1649-1662`) processes one region
every `REGION_STEP = 4` ticks round-robin. For `N` regions, a given region is revisited every
`4N` ticks. The same 4× ratio holds for every positive interval because both physical elapsed
time and computed `dt` scale linearly with `dtTicks`.

**SOURCE FACT — tick-based latency.** The retired latency predicate uses
`RECOVERY_LATENCY_BASE_TICKS=300`, `RECOVERY_LATENCY_TICKS_PER_PROGRESS=250`, and
`disturbanceFreeTicks = tick - lastDisturbanceTick` (simulation ticks, not `dt`). It is inert, but
its units are ticks, matching the 20 TPS physical clock, not the 4× `dt` convention.

---

## 2. Cadence consequences (reproduced)

Config `CUR` = production `dt = 0.8*(dtTicks/4)`; `PHY` = physical `dtTicks/20`, both with
latency unwired. Protocol: 0.14 trees/s for 600 s then 1800 s quiet; recovery support 1.0.

| Cadence R ticks | Physical step (s) | Production computed `dt` (s) | Ratio | CUR H@stop | CUR tHealthy (s) | PHY H@stop | PHY tHealthy (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 0.20 | 0.80 | 4× | 0.5077 | 17.0 | 0.7871 | 92.0 |
| 8 | 0.40 | 1.60 | 4× | 0.5053 | 22.0 | 0.7863 | 96.8 |
| 16 | 0.80 | 3.20 | 4× | 0.5014 | 32.0 | 0.7851 | 107.2 |
| 64 | 3.20 | 12.80 | 4× | 0.4497 | 91.2 | 0.7632 | 168.0 |

**REPRODUCED.** At cadence 16 ticks the physical interval is 0.80 s — matching the design
archive's observed mean `0.7925 s` — while production computes `dt = 3.2 s`. That is a 4×
over-decay relative to physical elapsed time at that cadence. At cadence 4 ticks the physical
step is 0.2 s while production computes 0.8 s, again 4×.

**Important:** this is not a cadence-invariant constant offset in behavior; it changes the
H time constant, the recovery onset time, and the low-rate reachability boundary. At 0.14 trees/s
the core stage times differ slightly (CUR tEarly 78.6 s vs PHY 71.6 s) and recovery to healthy is
`17 s` vs `92 s` after cessation. More importantly, the sustained equilibrium and onset thresholds
differ substantially (see §4).

---

## 3. Competing interpretations

### Interpretation 1 — elapsed physical time (would imply 0.2 s for 4 ticks)
- Premise: the `disturbance` energy parameter is per update, and the H recurrence `exp(-dt/TAU_H)`
  is intended to decay in real elapsed seconds; `TAU_H = 90` means 90 physical seconds.
- Consequence: at 20 TPS, 4 ticks = 0.2 s. The current formula multiplies physical time by 4, so
  H decays far too slowly by a factor of 4.
- Supporting evidence: Minecraft runs at 20 TPS; scheduler runs every 4 server ticks; physical
  tick clock is the server's clock; `recoveryLatency` is explicitly in ticks (300 ticks = 15 s at
  20 TPS, though dead). `SuccessionModel` class comment says "the actual elapsed timestep dt
  should be used where the scheduler supports it" (`:44-45`). That statement favors actual elapsed
  seconds.
- Tension: if the correction were `dt = 0.2 s` at 4 ticks, `NOMINAL_DT=0.8` would be replaced or
  reinterpreted; the existing tests and comments assume 4 ticks = 0.8 s, and the design archive
  states `dt = 0.8 s`.

### Interpretation 2 — scaled model step (current behavior intended)
- Premise: `0.8 s` is a deliberate model timestep per region step, independent of wall-clock
  ticks; the model's rate constants (TAU_H, rates per step, thresholds) are calibrated per
  region step, not per wall-clock second.
- Supporting evidence: `NOMINAL_DT = 0.8`; `SuccessionModel.java` class comment (`:44-45`) says
  "nominal design default is Δt = 0.8 s"; `SuccessionModelTest` comments describe 4 ticks as
  "one full region step (0.8 s) per call" and step ticks by 4; design archive
  `FINAL_DESIGN_DECISIONS.md:775-780` records design step 0.8 s and observed mean 0.7925 s
  (observed ~16 ticks at 20 TPS, for which current formula computes 3.2 s, not 0.8 s!).
- Tension: if the observed mean region revisit is 0.7925 s (≈16 ticks at 20 TPS), the current
  formula computes 3.2 s per such revisit, so even the "0.8 s model step" reading does not match
  the current expression when one region is revisited less frequently than every 4 ticks. The
  current formula is only consistent with a 5 TPS-ish convention (4 ticks = 0.8 s).

### Key negative finding
**0.2 s is not established as the intended correction.** It would require also deciding whether
TAU_H, rates, thresholds, and test conventions are re-scaled or reinterpreted; the design archive
records 0.8 s as the design step. The evidence supports "the timestep is unresolved/mis-specified",
not "replace the formula with 0.2 s by default".

---

## 4. Why the choice is behaviorally decisive

| Probe | CUR (`dt=0.8*dtTicks/4`) | PHY (`dt=dtTicks/20`) |
|---|---|---|
| 0.14 trees/s 600 s core | tEarly 78.6, tFrac 221.6; recovery onset 12 s | tEarly 71.6, tFrac 214.4; recovery onset 87 s |
| Onset threshold D1 (600 s) | 0.106743 trees/s | 0.026834 trees/s |
| Onset threshold D4 | 0.107023 trees/s | 0.051667 trees/s |
| Sustained 0.05 trees/s, 3600 s | HEALTHY (D 0.0749) | FRACTURED |
| Sustained 0.10 trees/s, 3600 s | HEALTHY (D 0.0667) | FRACTURED |
| Cadence 16 ticks H decay | computes 3.2 s per 0.8 s physical | computes 0.8 s |
| Single 10-tree impulse recovery onset | 25.2 s | 100.8 s |

All numbers are deterministic outputs from `simulation/results/` and are **REPRODUCED** by the
validated independent simulator. The decision changes whether light sustained disturbance is
absorbed or accumulates to FRACTURED, so it cannot be treated as cosmetic or as a test-only
concern.

### Design-archive statements (DESIGN STATEMENT)
- `ECOLOGICAL_REDESIGN_2026-12/FINAL_DESIGN_DECISIONS.md:775-780` records design step `dt=0.8 s`,
  observed mean `0.7925 s`.
- `ECOLOGICAL_REDESIGN_2026-12/ADDENDUM...` / design corrections record the H recurrence with
  `dt` and note the current scheduler convention; the design archive does not establish `0.2 s`
  as a correction.
- Original `CORRECTION_SEQUENCE.md` "What Must NOT Be Changed" lists `dt=0.8s` as protected,
  reflecting the 0.8 s design convention. That protection is consistent with Interpretation 2,
  but does not resolve the 20 TPS conversion mismatch in the formula.

---

## 5. Verdict and required decision

| Statement | Classification |
|---|---|
| Current formula computes `dt = 0.2 * dtTicks` while physical time is `0.05 * dtTicks` at 20 TPS | **CONFIRMED** (source + arithmetic) |
| Ratio is 4× at all positive cadences | **CONFIRMED** |
| Cadence affects recovery and equilibrium outcomes | **REPRODUCED** |
| Design archive specifies nominal `0.8 s` step and observed mean `0.7925 s` | **DESIGN STATEMENT** |
| Test convention treats 4 ticks as 0.8 s | **CONFIRMED** (source comments) |
| `0.2 s` is the intended correction | **UNRESOLVED / CONTRADICTED as established**; not established by evidence |
| Timestep is adequately specified and unambiguous | **CONTRADICTED** |
| Choice of timestep semantics | **OWNER DECISION REQUIRED (Decision A)** |
| Production change to `dt` now | **NOT PERFORMED / NOT AUTHORIZED** |

**Evidence required before a production fix (Decision A):**
1. Owner selection between elapsed-physical-time semantics (`dt` in seconds, at 20 TPS = `dtTicks/20`)
   and scaled-model-step semantics (current `0.8` model step), or a third explicitly specified
   mapping. If elapsed-physical-time is chosen, state whether `NOMINAL_DT`/tests/comments change or
   whether `dt` is recomputed only at call sites.
2. Documented relation between `REGION_STEP`, region count, physical revisit interval, and
   model step (including cadence sweep 4/8/16/64 and observed mean 0.7925 s).
3. Controlled acceptance criteria for expected recovery times, initial disturbance accumulation,
   and low-rate reachability under the chosen semantics, derived before tuning.
4. Full test-suite update/review for any tests/comments that assume 4 ticks = 0.8 s.
5. If the decision is "retain current formula," record that the 4× physical discrepancy is
   intentional model scaling and update/clarify documentation and tests; if the decision is
   "use physical elapsed time," record recalibration implications for coefficients/thresholds
   before implementation.
