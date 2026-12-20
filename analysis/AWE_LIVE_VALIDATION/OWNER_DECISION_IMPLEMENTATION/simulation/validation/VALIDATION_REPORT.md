# Validation Report — independent transcription vs production `SuccessionModel.update`

- Production source: `src/main/java/com/utdmod/ecology/SuccessionModel.java` (Decision A corrected physical dt, Decision B latency retired)
- Validation scope: corrected production `dt` expression (`dtTicks / 20`, fallback `NOMINAL_DT`), latency **not** active
- Compared fields: stage, D, R, H, ground, vegetation, regeneration, stability, soilMaturity, lastSuccessionUpdate, lastDisturbanceTick, historyUpdateTick, and returned transition
- Comparison is bit-exact for all doubles (`Double.doubleToLongBits`)

## Summary

| Metric | Value |
|---|---:|
| Total update calls validated | 34792 |
| Failures | 0 |
| Result | **PASS** |
| Healthy completion path exercised | 1 |
| MATURE_RECOVERY completion (D retained) exercised | 1 |
| Hysteresis mapping probes | 171 |
| Clamp boundary checks | 5 |

## Branch coverage (production-dt oracle)

| Transition | Count |
|---|---:|
| RECOVER | 2144 |
| DEGRADE | 16738 |
| HOLD | 15906 |
| MATURE | 3 |
| NULL_STATE | 1 |

Note: `HOLD` includes both q-saturated and support=0/dormant paths. The post-branch block at
`SuccessionModel.java:426-429` is unreachable in every reachable state (its condition is the
exact complement of the preceding `else if` at :408); validation confirms no observable
difference and the oracle omits it.

## Structured cases

| Case | Update calls | Failures | Note |
|---|---:|---:|---|
| NULL_STATE | 1 | 0 | null state returns NULL_STATE |
| PRESET_HEALTHY | 300 | 0 | production-dt/no-latency exact match |
| PRESET_D1_EARLY | 300 | 0 | production-dt/no-latency exact match |
| PRESET_D2_DEGRADED | 300 | 0 | production-dt/no-latency exact match |
| PRESET_D3_SEVERE | 300 | 0 | production-dt/no-latency exact match |
| PRESET_D4_FRACTURED | 300 | 0 | production-dt/no-latency exact match |
| PRESET_RECOVERY_PARTIAL | 300 | 0 | production-dt/no-latency exact match |
| PRESET_HIGH_H | 300 | 0 | production-dt/no-latency exact match |
| DEGRADE_BASIC | 1 | 0 | forced DEGRADE |
| RECOVER_BASIC | 1 | 0 | forced RECOVER |
| HOLD_Q_ZERO | 1 | 0 | forced HOLD |
| HOLD_DORMANT | 1 | 0 | support=0, energy=0 |
| MATURE_ANCHOR | 3 | 0 | ANCIENT ignores disturbance/support |
| COMPLETE_HEALTHY | 1 | 0 | R crosses 4 with D <= D_COMPLETE -> HEALTHY, R/D reset |
| COMPLETE_MATURE_RECOVERY | 1 | 0 | R saturates with D > D_COMPLETE -> MATURE_RECOVERY, D retained |
| COMPLETE_D_BOUNDARY | 1 | 0 | D == D_COMPLETE exact boundary |
| RECOVERY_LADDER | 15 | 0 | D>0,q=1,support=1 across ladder stages |
| HYSTERESIS_MAPPING | 171 | 0 | degradationStageFor/recoveryStageFor across thresholds and previous stages |
| CLAMP_BOUNDS | 5 | 0 | NaN/±Inf/out-of-range setters remain in documented ranges |
| NBT_ROUNDTRIP | 1 | 0 | all progression fields including H/historyTick/lastDisturbanceTick |
| DT_EDGE_CASES | 10 | 0 | dtTicks = 0 / negative / non-4 / first update fallback |
| NONFINITE_INPUT_MATRIX | 56 | 0 | NaN/±Inf/negative disturbance and support; exact real-vs-transcription match |

## Randomized fuzz

| Seed / trace | Start preset | Steps | Failures |
|---|---|---:|---:|
| 1 | D1_EARLY | 2000 | 0 |
| 2 | D2_DEGRADED | 2000 | 0 |
| 3 | D3_SEVERE | 2000 | 0 |
| 4 | D4_FRACTURED | 2000 | 0 |
| 5 | RECOVERY_PARTIAL | 2000 | 0 |
| 6 | HIGH_H | 2000 | 0 |
| 7 | HEALTHY | 2000 | 0 |
| 8 | D1_EARLY | 2000 | 0 |
| 9 | D2_DEGRADED | 2000 | 0 |
| 10 | D3_SEVERE | 2000 | 0 |
| 11 | D4_FRACTURED | 2000 | 0 |
| 12 | RECOVERY_PARTIAL | 2000 | 0 |
| 13 | HIGH_H | 2000 | 0 |
| 14 | HEALTHY | 2000 | 0 |
| 15 | D1_EARLY | 2000 | 0 |
| 16 | D2_DEGRADED | 2000 | 0 |
| backward-ticks | HEALTHY | 600 | 0 |

## Non-finite / invalid input observations (real production update)

| Disturbance | Support | Transition | H after | D after | Stage after | Match oracle |
|---|---|---|---:|---:|---|---|
| NaN | NaN | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| NaN | Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| NaN | -Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| NaN | -1.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| NaN | 0.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| NaN | 0.5 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| NaN | 1.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| Infinity | NaN | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| Infinity | Infinity | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| Infinity | -Infinity | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| Infinity | -1.0 | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| Infinity | 0.0 | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| Infinity | 0.5 | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| Infinity | 1.0 | HOLD | 0.997780 | 0.000000 | HEALTHY | PASS |
| -Infinity | NaN | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -Infinity | Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -Infinity | -Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -Infinity | -1.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -Infinity | 0.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -Infinity | 0.5 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -Infinity | 1.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | NaN | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | -Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | -1.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | 0.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | 0.5 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| -1.0 | 1.0 | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| 0.0 | NaN | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| 0.0 | Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| 0.0 | -Infinity | HOLD | 0.000000 | 0.000000 | HEALTHY | PASS |
| 0.16666666666666666 | NaN | DEGRADE | 0.220708 | 0.116667 | HEALTHY | PASS |
| 0.16666666666666666 | Infinity | DEGRADE | 0.220708 | 0.116667 | HEALTHY | PASS |
| 0.16666666666666666 | -Infinity | DEGRADE | 0.220708 | 0.116667 | HEALTHY | PASS |
| 1.0 | NaN | DEGRADE | 0.775145 | 0.700000 | HEALTHY | PASS |
| 1.0 | Infinity | DEGRADE | 0.775145 | 0.700000 | HEALTHY | PASS |
| 1.0 | -Infinity | DEGRADE | 0.775145 | 0.700000 | HEALTHY | PASS |
| 10.0 | NaN | DEGRADE | 0.997780 | 4.000000 | FRACTURED | PASS |
| 10.0 | Infinity | DEGRADE | 0.997780 | 4.000000 | FRACTURED | PASS |
| 10.0 | -Infinity | DEGRADE | 0.997780 | 4.000000 | FRACTURED | PASS |

Observations:

- `disturbance=NaN` makes `b` NaN before the later `sanitize`; `clamp(NaN,0,1)` returns `0`, so **H is reset to 0** and no degradation occurs (`energy` sanitises to 0). The transcription matches this exactly.
- `disturbance=+Infinity` makes `b=1`; no degradation occurs because `sanitize` maps non-finite energy to 0, but **H jumps to `a`** (near 1). The transcription matches this exactly.
- Negative disturbance reduces `b` below 0, can reduce H before clamping, and applies no degradation because `energy` sanitises to 0. The transcription matches this exactly.
- Non-finite `recoverySupport` sanitises to 0 and holds recovery; the transcription matches this exactly.
- These are robustness/semantic observations about the existing model, not proposed changes.

## Diagnostic variant self-checks (corrected production dt == physical; retired latency counterfactual)

| Check | Detail 1 | Detail 2 | Detail 3 | Detail 4 | Result |
|---|---|---|---|---|---|
| 1 | prod_dt=0.05 | physical_dt=0.05 | 0.9994445987368581 | 0.9994445987368581 | PASS |
| 4 | prod_dt=0.2 | physical_dt=0.2 | 0.9977802450856064 | 0.9977802450856064 | PASS |
| 16 | prod_dt=0.8 | physical_dt=0.8 | 0.9911505004882849 | 0.9911505004882849 | PASS |
| 64 | prod_dt=3.2 | physical_dt=3.2 | 0.9650691177896804 | 0.9650691177896804 | PASS |
| latency_D1 | tick400/HOLD | tick600/RECOVER | quiet400_required550 | quiet600>=550 | PASS |
