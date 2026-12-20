# DECISION_C_LOW_RATE_ACCEPTANCE

**Status:** **ACCEPTANCE CRITERIA ESTABLISHED for the corrected physical timestep (Decision A).**  
**Model changes for this decision:** none. No threshold, coefficient or weight changed.

## 1. Resolution of the low-rate finding

The cross-audit's low-rate "blind spot" was measured under the old 4× timestep
(`CUR`: `dt = 0.8·dtTicks/4`). Decision A corrected production to physical elapsed seconds
(`dt = dtTicks/20`), making production equal the simulator's former `PHY` configuration.

Under the corrected timestep (reproduced from the independent simulator against the modified
production source, 34,792 calls / 0 failures):

- Onset thresholds at 600 s on / 1800 s quiet: D1 `0.026834`, D2 `0.031667`, D3 `0.041667`,
  D4 `0.051667` trees/s.
- 0.14 trees/s, 600 s: EARLY at 71.6 s, DEGRADED 121.6 s, SEVERELY_DEGRADED 171.6 s,
  FRACTURED 214.4 s; H@stop `0.7871`; recovery onset 87.0 s; HEALTHY 92.0 s after stop.
- Sustained 3600 s: 0.05, 0.10, 0.14 and 0.50 trees/s all reach FRACTURED.
- 0.04 trees/s, 600 s: reaches DEGRADED (maxD 2.94) but not FRACTURED.
- 0.02 trees/s, 600 s: maxD 0.1167, stays HEALTHY.

This is consistent with the design archive: disturbance energy is an impulse, `H` decays with
`tau_H = 90 s`, and repeated impulses accumulate while `H > H_q` ("periodic accumulation is
possible while `H > H_q`"). The old 4× formula drained `H` four times too fast, suppressing
accumulation at moderate rates. With the correct physical timestep, low/moderate sustained rates
now accumulate as the design intends.

## 2. Intended distinction between disturbance regimes

| Regime | Definition | Expected outcome |
|---|---|---|
| **Harmless isolated disturbance** | Single disturbance impulse below the EARLY threshold (e.g. one tree, energy `1/6`, D increment ≈ `0.117`) | Must not enter `EARLY_DISTURBANCE`; returns to `HEALTHY` after a bounded quiet period |
| **Repeated but recoverable disturbance** | A bounded burst that crosses `EARLY_DISTURBANCE`/`DEGRADED`, then quiet with recovery support | Must eventually fully recover to `HEALTHY` (`D=0`, `R=0`); H decays below `H_Q` |
| **Sustained cumulative disturbance** | Repeated disturbance at a sustained rate (e.g. ≥ 0.05 trees/s) while H remains above `H_Q` | Must accumulate and reach at least `EARLY_DISTURBANCE`; higher rates reach severe stages |
| **Degrading disturbance** | Sustained/severe disturbance at a realistic forestry rate (≥ 0.14 trees/s) | Must reach `SEVERELY_DEGRADED`/`FRACTURED` within the design time scale, then recover after cessation |

A disturbance-free interval is **not** required to erase all history immediately: `H` decays
exponentially and recovery starts only when `H < H_Q`; `D` is then repaired by recovery support.
Equally, a single isolated tree is not required to degrade the site.

## 3. Reproducible acceptance scenarios

Both automated tests and the deterministic simulator encode these scenarios.

### 3.1 Automated (`src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java`)

1. `isolatedDisturbanceDoesNotDegradeAndRecovers`
   - one impulse (energy `1/6`) at tick 1 → stays `HEALTHY`, `D < 1.0`;
   - quiet with support=1 every 4 ticks → returns `HEALTHY`, `D=0`, `H < H_Q`.
2. `repeatedRecoverableDisturbanceReachesEarlyThenRecoversFully`
   - 9 consecutive impulses → reaches `EARLY_DISTURBANCE`/`DEGRADED`;
   - quiet with support=1 every 4 ticks → fully recovers to `HEALTHY` (`D=0`, `R=0`).
3. `sustainedForestryRateDegradesAndThenRecovers`
   - 60 trees at 0.14 trees/s (one `1/6` impulse every 143 ticks) → reaches
     `SEVERELY_DEGRADED`/`FRACTURED`;
   - quiet with support=1 → recovers to `HEALTHY`.

### 3.2 Simulator (`simulation/`)

- `configs/configurations.tsv`: `CUR` (corrected production), `PHY` (physical; identical),
  `+LAT` diagnostic retired-latency counterfactual (not in production).
- `simulation/results/run_results.csv` / `SUMMARY.md`:
  - §1 core 0.14 trees/s;
  - §2 onset thresholds;
  - §3 rate sweep (0.02–1.0 trees/s);
  - §4 sustained 3600 s equilibrium;
  - §5 cadence sweep 4/8/16/64 ticks.

## 4. Acceptance criteria

Acceptance requires all of:

1. isolated impulse stays below `EARLY_DISTURBANCE` and fully recovers;
2. repeated bounded disturbance registers degradation and fully recovers under support;
3. sustained 0.05/0.10/0.14/0.50 trees/s reaches `FRACTURED` within 3600 s, and 0.14 trees/s
   reaches `SEVERELY_DEGRADED` then `FRACTURED` at the design time scale (~160–220 s);
4. cadence 4/8/16/64 ticks uses physical `dt` and shows the corrected behaviour consistently;
5. full automated suite passes with no weakened tests.

All five are satisfied by the validation run in `REGRESSION_VALIDATION_REPORT.md`.

## 5. Explicit non-actions

- No threshold, rate, weight, cap or stage boundary was changed.
- The retired latency predicate was not reintroduced to tune low-rate response.
- No assumption is made that every repeated disturbance must degrade; the criteria separate
  harmless, recoverable, cumulative and degrading regimes.
