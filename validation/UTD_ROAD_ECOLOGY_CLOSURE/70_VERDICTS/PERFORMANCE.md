# Performance report — road–ecology closure

Measurement command: `/utdserver perf` (production tick profiler; read-only).

## Idle baseline (preflight, no player, fresh world)

* mean **5.289 ms**, p99 **41.1 ms**, 20 TPS.
* Source: `00_PREFLIGHT/baseline_perf.txt`.

## Under load (loaded region + road campaign + mining, 1381.5 s sample)

* `count=27630  mean=15.555 ms  median=12.467  p90=25.294  p95=32.657  p99=62.124  max=667.667`
* `tps=20.000  overrun50=464  warning100=90`
* Actuator timing (same sample):
  * `resource_regeneration.actuate`: mean 77.9 µs, p99 184 µs (n=100000)
  * `resource_regeneration.crop`: mean 26.1 µs, p99 65.3 µs
  * `resource_regeneration.surface`: mean 2.67 µs, p99 6.42 µs
  * `resource_regeneration.ore`: 0 invocations in this period
* Source: `logs/` console capture of the run-7 session; the two samples 8 s apart agree to
  <0.1 ms mean and <0.1 ms p99.

## Interpretation

TPS remained at 20.0, but 464 tick overruns >50 ms and 90 >100 ms occurred across the whole
sample. The sample spans world generation, a client join/leave, and the mining campaign, so it is
an upper-bound baseline rather than a steady-state ecology cost. It is the number the forthcoming
ecological visual system must not regress; the visual work must be budgeted and measured
separately (`/utdserver perf` before/after, same viewpoint and activity).
