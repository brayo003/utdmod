# DECISION_A_TIMESTEP_VERDICT

**Status:** **RESOLVED FROM DOCUMENTED DESIGN INTENT — physical elapsed seconds.**  
**Production change implemented:** yes (isolated to timestep computation and documentation).  
**Coefficients/thresholds tuned:** none.

## 1. Question

What does `dt` mean in `SuccessionModel.update`? Production computed

```
dt = NOMINAL_DT * (dtTicks / 4.0) = 0.8 * dtTicks / 4 = 0.2 * dtTicks
```

At Minecraft's 20 TPS, physical elapsed time is `dtTicks / 20 = 0.05 * dtTicks`, so the old
formula was exactly **4× physical elapsed time** at every positive cadence.

## 2. Design-archive evidence (decisive)

1. **Observed cadence is physical ticks.** `ECOLOGICAL_DYNAMICS_DERIVATION.md` §4 records the
   observed local cadence as **mean 15.85 ticks, median 16 ticks → 1.262 steps/s**, and derives
   `Δt ≈ 0.79 s` per step. At 20 TPS, `15.85 / 20 = 0.7925 s` exactly.
2. **The design step is 0.8 physical seconds.** `FINAL_DESIGN_DECISIONS.md` §4.1 and
   `DESIGN_CLOSURE_CORRECTIONS.md` state the design step `dt = 0.8 s` with observed mean
   `0.7925 s`. The design simulations used `Δt = 0.8 s` per step at that observed cadence.
3. **Event-rate calibration requires physical seconds.** The design uses
   `T = 1/(λ·dt) = 1/(0.14·0.8) = 8.93 ≈ 9` steps between events so that the event interval is
   `9 · 0.8 s = 7.2 s ≈ 1/0.14 s`. If `dt` were 4× physical, 9 steps would span ~28.8 physical
   seconds and the tree-rate calibration would be off by 4×.
4. **Recovery-onset target matches physical dt.** Design §8.4 expects recovery onset near step 96
   after a 40-tree sequence (~77 s at 0.8 s/step). The corrected simulation gives onset ~87 s
   (PHY) versus ~12 s under the old 4× formula.
5. **Design constants are in seconds.** `tau_H = 90 s`, regrowth/repair time constants and
   equilibria are expressed in physical seconds.

The old code comment claimed "4 ticks per region step at the design TPS gives dt = 0.8 s" — which
would require 5 TPS. Minecraft is 20 TPS. The `4` in the divisor is a unit error: the design step
of 0.8 s corresponds to ~16 ticks, not 4.

**Conclusion:** the timestep formula was dimensionally inconsistent with the documented design.
This is not merely an intuitive preference for physical time; the calibration in the archive only
closes under physical elapsed seconds.

## 3. Comparison of interpretations

| Interpretation | Dimensional consistency | Calibration/test compatibility | Verdict |
|---|---|---|---|
| **Physical elapsed (`dtTicks / 20`)** | Consistent: 1 tick = 0.05 s, 16 ticks = 0.8 s | Matches design `T=9` steps at λ=0.14/s, design `0.8 s` step and recovery-onset scale | **Selected (documented intent)** |
| **Current scaled step (`0.8·dtTicks/4`)** | Inconsistent: 4 ticks = 0.8 s (5 TPS) | Only compatible with its own encoded tests/comments; conflicts with archive | Rejected |
| **Alternative explicit mapping** | Requires owner-specified time base | No additional mapping is documented in the archive | Not supported by evidence |

## 4. Consequences and calibration review

- H decays according to physical seconds (`a = exp(-dt/90)`); the 4× over-decay is removed.
- Low-rate accumulation and recovery onset change materially. Under the corrected timestep,
  sustained 0.05/0.10/0.14 trees/s reach FRACTURED; 600 s onset thresholds become
  D1 `0.026834`, D2 `0.031667`, D3 `0.041667`, D4 `0.051667` trees/s (matching the simulator's
  former `PHY` configuration, now equal to production).
- Existing degradation/recovery increments are per-step (not multiplied by `dt`); only the H
  recurrence consumed `dt`. No coefficient, weight, threshold, cap or scheduler value was changed.
- Design calibration was performed at `dt = 0.8 s` per local step (~16 ticks). Correcting the
  mapping moves production toward that calibration rather than away from it. Recalibration is not
  authorized or performed here; any future coefficient change would require separate owner
  approval.

## 5. Implementation

`src/main/java/com/utdmod/ecology/SuccessionModel.java`:

- added `public static final double TICKS_PER_SECOND = 20.0;`
- `dt = dtTicks / TICKS_PER_SECOND` for positive `dtTicks`; `NOMINAL_DT` remains the fallback for
  first update / non-positive gaps (`dtTicks <= 0`).
- updated class and method comments to state physical seconds and the ~16-tick correspondence.

Tests updated to the corrected semantics:

- `SuccessionModelTest`: 4 ticks now treated as 0.2 s; long quiet gaps raised to ~2,200–2,300
  ticks so H decays below `H_Q` (≈110 s physical, consistent with `tau_H = 90 s`); stale latency
  comments removed. No assertion was weakened or removed.
- New `DecisionClosureSuccessionTest`: pins 4 ticks = 0.2 s, 16 ticks = 0.8 s, fallback behavior,
  and rejects the old 4× mapping.
- `LocalEcologyStateDisturbanceTickTest`: javadoc only.

## 6. Validation

- Corrected independent simulator transcription: **34,792 update calls, 0 failures**, bit-exact
  against production (see `simulation/validation/VALIDATION_REPORT.md`).
- Branch coverage: `RECOVER=2144`, `DEGRADE=16738`, `HOLD=15906`, `MATURE=3`, `NULL_STATE=1`.
- Full suite: **1,664 tests, 0 failures, 0 errors, 0 skipped** (forced rerun).
