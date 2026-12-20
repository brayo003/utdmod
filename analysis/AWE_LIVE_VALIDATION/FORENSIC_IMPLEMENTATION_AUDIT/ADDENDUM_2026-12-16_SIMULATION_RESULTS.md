# Deterministic Succession Reachability Simulation (2026-12-16)

**Purpose**: quantify the two addendum findings under the actual `REGION_STEP = 4` cadence, without changing production code or coefficients.

**Model**: direct transcription of `SuccessionModel.update()` (`SuccessionModel.java:350-435`), using the real `SuccessionModel` constants and the real `SuccessionModel.update()` for the production baseline. Disturbance is one forestry event = `1.0/6.0` normalized energy, capped at `MAX_PER_STEP = 2.0` per step, delivered at the requested trees/second. `recoverySupport` is held constant per run (controlled comparison).

**Cadence**: one update per `REGION_STEP = 4` ticks (0.2 s at 20 TPS) for the core runs. The region round-robin processes one region per 4 ticks; a target region among R regions is revisited every 4R ticks. The cadence sensitivity section shows that both the physical interval and the production `dt` scale with R, so the 4:1 ratio is preserved.

**Configurations**

- `CUR`: production `dt = 0.8` (i.e. `NOMINAL_DT * dtTicks / 4`), latency predicate not wired.
- `PHY`: physical `dt = dtTicks / 20 = 0.2` at 4 ticks, latency not wired.
- `CUR+LAT`: production `dt`, latency predicate wired into the recovery branch (counterfactual; design archive recommends retiring it).
- `PHY+LAT`: physical `dt` plus latency predicate (counterfactual).

**Validation**: VALIDATION PASSED: transcription matches SuccessionModel.update exactly (5 regimes, 4000 steps each; D/R/H/stage/ground/vegetation/regeneration/stability/lastDisturbanceTick).

> Interpretation warning: `0.8` is documented as the design step (`FINAL_DESIGN_DECISIONS.md:775-780`, observed mean `0.7925 s`). `PHY` is not assumed to be the intended correction; it is the elapsed-physical-time reading. See the cadence table for why the distinction matters.

## 1. Core comparison — sustained 0.14 trees/s for 600 s, then 1800 s quiet (support = 1.0)

Times are seconds from disturbance onset. `H@stop` is disturbance history at the moment cutting stops. `Recovery onset` is the first recovery step after cutting stops. `t(HEALTHY)` is measured from cutting stop. `—` means not reached within the run.

| Config | t(EARLY) | t(DEGRADED) | t(SEVERE) | t(FRACTURED) | D@stop | H@stop | Recovery onset | t(HEALTHY) | final D | final H | final stage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| CUR | 78.6 | 128.6 | 178.6 | 221.6 | 4.000 | 0.5077 | 12.0 | 17.0 | 0.0000 | 0.0000 | HEALTHY |
| PHY | 71.6 | 121.6 | 171.6 | 214.4 | 4.000 | 0.7871 | 87.0 | 92.0 | 0.0000 | 0.0000 | HEALTHY |
| CUR+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.5077 | 65.0 | 70.0 | 0.0000 | 0.0000 | HEALTHY |
| PHY+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.7871 | 87.0 | 92.0 | 0.0000 | 0.0000 | HEALTHY |

### H trajectory (core run)

| Time (s) | CUR | PHY | CUR+LAT | PHY+LAT |
|---:|---:|---:|---:|---:|
| at stop (600 s) | 0.5077 | 0.7871 | 0.5077 | 0.7871 |
| +10 s | 0.3255 | 0.7044 | 0.3255 | 0.7044 |
| +30 s | 0.1338 | 0.5640 | 0.1338 | 0.5640 |
| +60 s | 0.0353 | 0.4041 | 0.0353 | 0.4041 |
| +120 s | 0.0025 | 0.2075 | 0.0025 | 0.2075 |
| +300 s | 0.0000 | 0.0281 | 0.0000 | 0.0281 |

## 2. Disturbance intensity sensitivity (600 s on, 1800 s quiet, support = 1.0)

| Value | Config | t(EARLY) | t(DEGRADED) | t(SEVERE) | t(FRACTURED) | max D | H@stop | Recovery onset | t(HEALTHY) | final stage |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0.05 | CUR | — | — | — | — | 0.117 | 0.3225 | 1.8 | 1.8 | HEALTHY |
| 0.05 | PHY | 220.0 | 360.0 | 500.0 | — | 3.884 | 0.5864 | 60.4 | 65.2 | HEALTHY |
| 0.05 | CUR+LAT | — | — | — | — | 0.117 | 0.3225 | 16.4 | 16.4 | HEALTHY |
| 0.05 | PHY+LAT | 220.0 | 360.0 | 500.0 | — | 3.884 | 0.5864 | 63.6 | 68.4 | HEALTHY |
| 0.10 | CUR | — | — | — | — | 0.117 | 0.4379 | 8.6 | 8.6 | HEALTHY |
| 0.10 | PHY | 100.0 | 170.0 | 240.0 | 300.0 | 4.000 | 0.7282 | 80.0 | 85.0 | HEALTHY |
| 0.10 | CUR+LAT | 90.0 | 160.0 | 230.0 | 290.0 | 4.000 | 0.4379 | 65.0 | 70.0 | HEALTHY |
| 0.10 | PHY+LAT | 90.0 | 160.0 | 230.0 | 290.0 | 4.000 | 0.7282 | 80.0 | 85.0 | HEALTHY |
| 0.14 | CUR | 78.6 | 128.6 | 178.6 | 221.6 | 4.000 | 0.5077 | 12.0 | 17.0 | HEALTHY |
| 0.14 | PHY | 71.6 | 121.6 | 171.6 | 214.4 | 4.000 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 0.14 | CUR+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.5077 | 65.0 | 70.0 | HEALTHY |
| 0.14 | PHY+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 0.25 | CUR | 40.0 | 68.0 | 96.0 | 120.0 | 4.000 | 0.6299 | 16.8 | 21.8 | HEALTHY |
| 0.25 | PHY | 40.0 | 68.0 | 96.0 | 120.0 | 4.000 | 0.8653 | 95.4 | 100.4 | HEALTHY |
| 0.25 | CUR+LAT | 36.0 | 64.0 | 92.0 | 116.0 | 4.000 | 0.6299 | 65.0 | 70.0 | HEALTHY |
| 0.25 | PHY+LAT | 36.0 | 64.0 | 92.0 | 116.0 | 4.000 | 0.8653 | 95.4 | 100.4 | HEALTHY |
| 0.50 | CUR | 20.0 | 34.0 | 48.0 | 60.0 | 4.000 | 0.7627 | 21.0 | 26.0 | HEALTHY |
| 0.50 | PHY | 20.0 | 34.0 | 48.0 | 60.0 | 4.000 | 0.9261 | 101.6 | 106.6 | HEALTHY |
| 0.50 | CUR+LAT | 18.0 | 32.0 | 46.0 | 58.0 | 4.000 | 0.7627 | 65.0 | 70.0 | HEALTHY |
| 0.50 | PHY+LAT | 18.0 | 32.0 | 46.0 | 58.0 | 4.000 | 0.9261 | 101.6 | 106.6 | HEALTHY |
| 1.00 | CUR | 10.0 | 17.0 | 24.0 | 30.0 | 4.000 | 0.8596 | 23.8 | 28.8 | HEALTHY |
| 1.00 | PHY | 10.0 | 17.0 | 24.0 | 30.0 | 4.000 | 0.9604 | 104.8 | 109.8 | HEALTHY |
| 1.00 | CUR+LAT | 9.0 | 16.0 | 23.0 | 29.0 | 4.000 | 0.8596 | 65.0 | 70.0 | HEALTHY |
| 1.00 | PHY+LAT | 9.0 | 16.0 | 23.0 | 29.0 | 4.000 | 0.9604 | 104.8 | 109.8 | HEALTHY |

## 3. Fine intensity sweep — locating the production onset threshold

| Trees/s | Config | t(EARLY) | t(DEGRADED) | max D | H@stop | final stage |
|---:|---|---:|---:|---:|---:|---|
| 0.060 | CUR | — | — | 0.117 | 0.3492 | HEALTHY |
| 0.060 | PHY | 166.8 | 283.4 | 4.000 | 0.6258 | HEALTHY |
| 0.060 | CUR+LAT | 150.0 | 266.8 | 4.000 | 0.3492 | HEALTHY |
| 0.060 | PHY+LAT | 150.0 | 266.8 | 4.000 | 0.6258 | HEALTHY |
| 0.080 | CUR | — | — | 0.117 | 0.3969 | HEALTHY |
| 0.080 | PHY | 125.0 | 212.6 | 4.000 | 0.6853 | HEALTHY |
| 0.080 | CUR+LAT | 112.6 | 200.0 | 4.000 | 0.3969 | HEALTHY |
| 0.080 | PHY+LAT | 112.6 | 200.0 | 4.000 | 0.6853 | HEALTHY |
| 0.100 | CUR | — | — | 0.117 | 0.4379 | HEALTHY |
| 0.100 | PHY | 100.0 | 170.0 | 4.000 | 0.7282 | HEALTHY |
| 0.100 | CUR+LAT | 90.0 | 160.0 | 4.000 | 0.4379 | HEALTHY |
| 0.100 | PHY+LAT | 90.0 | 160.0 | 4.000 | 0.7282 | HEALTHY |
| 0.115 | CUR | 113.2 | 174.0 | 4.000 | 0.4670 | HEALTHY |
| 0.115 | PHY | 87.0 | 148.0 | 4.000 | 0.7542 | HEALTHY |
| 0.115 | CUR+LAT | 78.4 | 139.2 | 4.000 | 0.4670 | HEALTHY |
| 0.115 | PHY+LAT | 78.4 | 139.2 | 4.000 | 0.7542 | HEALTHY |
| 0.125 | CUR | 96.0 | 152.0 | 4.000 | 0.4827 | HEALTHY |
| 0.125 | PHY | 80.0 | 136.0 | 4.000 | 0.7678 | HEALTHY |
| 0.125 | CUR+LAT | 72.0 | 128.0 | 4.000 | 0.4827 | HEALTHY |
| 0.125 | PHY+LAT | 72.0 | 128.0 | 4.000 | 0.7678 | HEALTHY |
| 0.140 | CUR | 78.6 | 128.6 | 4.000 | 0.5077 | HEALTHY |
| 0.140 | PHY | 71.6 | 121.6 | 4.000 | 0.7871 | HEALTHY |
| 0.140 | CUR+LAT | 64.4 | 114.4 | 4.000 | 0.5077 | HEALTHY |
| 0.140 | PHY+LAT | 64.4 | 114.4 | 4.000 | 0.7871 | HEALTHY |
| 0.160 | CUR | 68.8 | 112.6 | 4.000 | 0.5357 | HEALTHY |
| 0.160 | PHY | 62.6 | 106.4 | 4.000 | 0.8076 | HEALTHY |
| 0.160 | CUR+LAT | 56.4 | 100.0 | 4.000 | 0.5357 | HEALTHY |
| 0.160 | PHY+LAT | 56.4 | 100.0 | 4.000 | 0.8076 | HEALTHY |
| 0.180 | CUR | 61.2 | 100.0 | 4.000 | 0.5616 | HEALTHY |
| 0.180 | PHY | 55.6 | 94.6 | 4.000 | 0.8248 | HEALTHY |
| 0.180 | CUR+LAT | 50.0 | 89.0 | 4.000 | 0.5616 | HEALTHY |
| 0.180 | PHY+LAT | 50.0 | 89.0 | 4.000 | 0.8248 | HEALTHY |
| 0.200 | CUR | 55.0 | 90.0 | 4.000 | 0.5825 | HEALTHY |
| 0.200 | PHY | 50.0 | 85.0 | 4.000 | 0.8383 | HEALTHY |
| 0.200 | CUR+LAT | 45.0 | 80.0 | 4.000 | 0.5825 | HEALTHY |
| 0.200 | PHY+LAT | 45.0 | 80.0 | 4.000 | 0.8383 | HEALTHY |

## 4. Long-run equilibrium under sustained cutting (3600 s, no quiet)

| Trees/s | Config | D at 3600 s | H at 3600 s | R at 3600 s | stability | stage at 3600 s |
|---:|---|---:|---:|---:|---:|---|
| 0.050 | CUR | 0.0749 | 0.3225 | 0.0000 | 0.9010 | HEALTHY |
| 0.050 | PHY | 4.0000 | 0.5864 | 0.0000 | 0.0000 | FRACTURED |
| 0.050 | CUR+LAT | 0.0749 | 0.3225 | 0.0000 | 0.9010 | HEALTHY |
| 0.050 | PHY+LAT | 4.0000 | 0.5864 | 0.0000 | 0.0000 | FRACTURED |
| 0.100 | CUR | 0.0667 | 0.4379 | 0.0000 | 0.9833 | HEALTHY |
| 0.100 | PHY | 4.0000 | 0.7282 | 0.0000 | 0.0000 | FRACTURED |
| 0.100 | CUR+LAT | 4.0000 | 0.4379 | 0.0000 | 0.0000 | FRACTURED |
| 0.100 | PHY+LAT | 4.0000 | 0.7282 | 0.0000 | 0.0000 | FRACTURED |
| 0.140 | CUR | 4.0000 | 0.5077 | 0.0000 | 0.0000 | FRACTURED |
| 0.140 | PHY | 4.0000 | 0.7871 | 0.0000 | 0.0000 | FRACTURED |
| 0.140 | CUR+LAT | 4.0000 | 0.5077 | 0.0000 | 0.0000 | FRACTURED |
| 0.140 | PHY+LAT | 4.0000 | 0.7871 | 0.0000 | 0.0000 | FRACTURED |
| 0.500 | CUR | 4.0000 | 0.7627 | 0.0000 | 0.0000 | FRACTURED |
| 0.500 | PHY | 4.0000 | 0.9261 | 0.0000 | 0.0000 | FRACTURED |
| 0.500 | CUR+LAT | 4.0000 | 0.7627 | 0.0000 | 0.0000 | FRACTURED |
| 0.500 | PHY+LAT | 4.0000 | 0.9261 | 0.0000 | 0.0000 | FRACTURED |

## 5. Disturbance duration sensitivity at 0.14 trees/s (1800 s quiet)

| Value | Config | t(EARLY) | t(DEGRADED) | t(SEVERE) | t(FRACTURED) | max D | H@stop | Recovery onset | t(HEALTHY) | final stage |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 30 | CUR | — | — | — | — | 0.234 | 0.4276 | 8.0 | 8.2 | HEALTHY |
| 30 | PHY | — | — | — | — | 0.354 | 0.5674 | 57.4 | 57.8 | HEALTHY |
| 30 | CUR+LAT | — | — | — | — | 0.477 | 0.4276 | 19.6 | 20.0 | HEALTHY |
| 30 | PHY+LAT | — | — | — | — | 0.477 | 0.5674 | 57.4 | 57.8 | HEALTHY |
| 60 | CUR | — | — | — | — | 0.722 | 0.4423 | 8.8 | 9.6 | HEALTHY |
| 60 | PHY | — | — | — | — | 0.850 | 0.7078 | 77.4 | 78.4 | HEALTHY |
| 60 | CUR+LAT | — | — | — | — | 0.980 | 0.4423 | 24.6 | 25.8 | HEALTHY |
| 60 | PHY+LAT | — | — | — | — | 0.980 | 0.7078 | 77.4 | 78.6 | HEALTHY |
| 120 | CUR | 78.6 | — | — | — | 1.778 | 0.3942 | 6.2 | 8.4 | HEALTHY |
| 120 | PHY | 71.6 | — | — | — | 1.922 | 0.7350 | 80.8 | 83.2 | HEALTHY |
| 120 | CUR+LAT | 64.4 | 114.4 | — | — | 2.067 | 0.3942 | 35.4 | 38.0 | HEALTHY |
| 120 | PHY+LAT | 64.4 | 114.4 | — | — | 2.067 | 0.7350 | 80.8 | 83.4 | HEALTHY |
| 300 | CUR | 78.6 | 128.6 | 178.6 | 221.6 | 4.000 | 0.5077 | 12.0 | 17.0 | HEALTHY |
| 300 | PHY | 71.6 | 121.6 | 171.6 | 214.4 | 4.000 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 300 | CUR+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.5077 | 65.0 | 70.0 | HEALTHY |
| 300 | PHY+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 600 | CUR | 78.6 | 128.6 | 178.6 | 221.6 | 4.000 | 0.5077 | 12.0 | 17.0 | HEALTHY |
| 600 | PHY | 71.6 | 121.6 | 171.6 | 214.4 | 4.000 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 600 | CUR+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.5077 | 65.0 | 70.0 | HEALTHY |
| 600 | PHY+LAT | 64.4 | 114.4 | 164.4 | 207.2 | 4.000 | 0.7871 | 87.0 | 92.0 | HEALTHY |

## 6. Intermittent disturbance — 60 s on / 60 s off at 0.14 trees/s, 600 s total

| Config | max D | H@stop | Recovery onset | t(HEALTHY) | final D | final H | final stage |
|---|---:|---:|---:|---:|---:|---:|---|
| CUR-INT | 0.852 | 0.0351 | — | 0.0 | 0.0000 | 0.0000 | HEALTHY |
| PHY-INT | 4.000 | 0.3936 | 24.6 | 29.6 | 0.0000 | 0.0000 | HEALTHY |
| CUR+LAT-INT | 1.140 | 0.0351 | — | 0.0 | 0.0000 | 0.0000 | HEALTHY |
| PHY+LAT-INT | 4.000 | 0.3936 | 24.6 | 29.6 | 0.0000 | 0.0000 | HEALTHY |

## 7. Single impulse — 10 trees in one step, then 1800 s quiet

| Config | max D | H@stop | Recovery onset | t(HEALTHY) | final D | final H | final stage |
|---|---:|---:|---:|---:|---:|---:|---|
| CUR-IMP | 1.167 | 0.9098 | 25.2 | 26.6 | 0.0000 | 0.0000 | HEALTHY |
| PHY-IMP | 1.167 | 0.9159 | 100.8 | 102.2 | 0.0000 | 0.0000 | HEALTHY |
| CUR+LAT-IMP | 1.167 | 0.9098 | 29.8 | 31.2 | 0.0000 | 0.0000 | HEALTHY |
| PHY+LAT-IMP | 1.167 | 0.9159 | 100.8 | 102.2 | 0.0000 | 0.0000 | HEALTHY |

## 8. Recovery-support sensitivity at 0.14 trees/s (600 s on, 1800 s quiet)

| Support | Config | H@stop | Recovery onset | t(HEALTHY) | final D | final stage |
|---:|---|---:|---:|---:|---:|---|
| 0.25 | CUR | 0.5077 | 12.0 | 31.8 | 0.0000 | HEALTHY |
| 0.25 | PHY | 0.7871 | 87.0 | 106.8 | 0.0000 | HEALTHY |
| 0.25 | CUR+LAT | 0.5077 | 65.0 | 84.8 | 0.0000 | HEALTHY |
| 0.25 | PHY+LAT | 0.7871 | 87.0 | 106.8 | 0.0000 | HEALTHY |
| 0.50 | CUR | 0.5077 | 12.0 | 21.8 | 0.0000 | HEALTHY |
| 0.50 | PHY | 0.7871 | 87.0 | 96.8 | 0.0000 | HEALTHY |
| 0.50 | CUR+LAT | 0.5077 | 65.0 | 74.8 | 0.0000 | HEALTHY |
| 0.50 | PHY+LAT | 0.7871 | 87.0 | 96.8 | 0.0000 | HEALTHY |
| 1.00 | CUR | 0.5077 | 12.0 | 17.0 | 0.0000 | HEALTHY |
| 1.00 | PHY | 0.7871 | 87.0 | 92.0 | 0.0000 | HEALTHY |
| 1.00 | CUR+LAT | 0.5077 | 65.0 | 70.0 | 0.0000 | HEALTHY |
| 1.00 | PHY+LAT | 0.7871 | 87.0 | 92.0 | 0.0000 | HEALTHY |

## 9. Cadence / interpretation sensitivity at 0.14 trees/s

A target region among `R` regions is revisited every `4R` ticks. `PHY` uses the physical interval; `CUR` uses the production expression. At cadence 16 ticks (0.8 s, matching the design archive's observed mean of 0.7925 s), production computes 3.2 s, not 0.8 s.

| Cadence ticks | Physical step (s) | Config | t(EARLY) | t(DEGRADED) | H@stop | Recovery onset | t(HEALTHY) | final stage |
|---:|---:|---|---:|---:|---:|---:|---:|---|
| 4 | 0.20 | CUR | 78.6 | 128.6 | 0.5077 | 12.0 | 17.0 | HEALTHY |
| 4 | 0.20 | PHY | 71.6 | 121.6 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 4 | 0.20 | CUR+LAT | 64.4 | 114.4 | 0.5077 | 65.0 | 70.0 | HEALTHY |
| 4 | 0.20 | PHY+LAT | 64.4 | 114.4 | 0.7871 | 87.0 | 92.0 | HEALTHY |
| 16 | 0.80 | CUR | 79.2 | 128.8 | 0.5014 | 12.0 | 32.0 | HEALTHY |
| 16 | 0.80 | PHY | 72.0 | 121.6 | 0.7851 | 87.2 | 107.2 | HEALTHY |
| 16 | 0.80 | CUR+LAT | 64.8 | 114.4 | 0.5014 | 65.6 | 85.6 | HEALTHY |
| 16 | 0.80 | PHY+LAT | 64.8 | 114.4 | 0.7851 | 87.2 | 107.2 | HEALTHY |
| 64 | 3.20 | CUR | 80.0 | 131.2 | 0.3310 | 4.8 | 84.8 | HEALTHY |
| 64 | 3.20 | PHY | 73.6 | 121.6 | 0.7058 | 81.6 | 161.6 | HEALTHY |
| 64 | 3.20 | CUR+LAT | 67.2 | 115.2 | 0.3310 | 62.4 | 142.4 | HEALTHY |
| 64 | 3.20 | PHY+LAT | 67.2 | 115.2 | 0.7058 | 81.6 | 161.6 | HEALTHY |

## 10. What the numbers establish

- The transcription matches production exactly; the baseline is the real model, not an approximation.
- The H gate, not the inert latency predicate, is what production actually uses.
- **Production has a low-rate blind spot.** At 0.14 trees/s, `CUR` reaches FRACTURED in ~222 s and clears to HEALTHY in ~17 s after cutting stops. At 0.10 trees/s and below it never reaches EARLY_DISTURBANCE (max D ~0.117), because H drains below H_q between events and the between-event recovery erases each tree. The fine sweep places the production onset threshold between 0.100 and 0.115 trees/s for this protocol. The same rates reach SEVERE/FRACTURED under `PHY`.
- **The threshold is a memory effect, not a damage effect.** The per-tree increment is identical in both readings; what differs is how long H stays above H_q. Slower H decay keeps recovery suppressed between events, so a light, steady cut accumulates under `PHY` but not under `CUR`.
- **Recovery speed is dominated by the dt interpretation.** After the same 600 s cut, `CUR` H@stop is 0.51 and recovery starts ~12 s later; `PHY` H@stop is 0.79 and recovery starts ~87 s later. That is the 4:1 H time-constant difference showing up directly.
- **Wiring the retired latency predicate changes degradation, not just recovery.** At low rates it blocks the between-event recovery that production currently allows, so `CUR+LAT` accumulates more than `CUR`; after cutting stops it delays recovery to ~65 s. It is a different model, not a bug fix.
- **The cadence table exposes the interpretation problem.** At 16 ticks (the design archive's observed ~0.8 s), production computes 3.2 s of H decay per step. If the design step is 0.8 s, that is a 4x over-decay; if it is elapsed physical time, the formula is 4x over the 0.8 s interval. Either way the current expression is inconsistent at that cadence.
- Equilibria: sustained cutting either saturates at D = 4 (FRACTURED) or the unit oscillates near HEALTHY, depending on whether H stays above H_q between events. There is no intermediate persistent equilibrium in these runs.

**Not established**: that 0.2 s is the intended correction. The design archive records 0.8 s as the design step; choosing between the interpretations is an owner/model decision. What the simulation establishes is that the choice is behaviourally decisive, not cosmetic.
