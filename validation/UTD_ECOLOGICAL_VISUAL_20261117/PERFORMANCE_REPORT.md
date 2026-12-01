# Performance report — ecological visual layer

Campaign: `UTD_ECOLOGICAL_VISUAL_20261117`
Candidate: SHA-256 `899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76`

All numbers below are the server's own `[UTD-PERF]` telemetry captured in
`measurements/phaseA*_telemetry.json`, plus per-column timers recorded inside the visual
path (`visual_us_mean`, `visual_us_max`). The timers are observational; no decision path
reads them.

## 1. Headline

| Question | Answer |
|---|---|
| Does the visual layer hold 20 TPS? | Yes. `tps=20.000` at every capture, including the 911 s loaded run. |
| What does the visual path itself cost? | 15.6 µs per visited column on average; **0.154 s total** over a 911 s run with 9 840 visited columns. |
| Share of wall time | about **0.017 %** of the 911 s run. |
| Bound respected | Yes: scheduling still visits at most 4 columns per 4 ticks (1 column/tick). |

## 2. Per-phase server timing

The run starts with an empty world and ends after four disturbance/recovery phases. `count` is
MSPT samples; `visual_columns` is the cumulative number of columns visited by the visual layer.

| Phase | Wall | samples | mean ms | median | p90 | p95 | p99 | max | TPS | overrun50 | warning100 | visual_columns | visual µs mean | visual µs max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 baseline | 04:41:07 | 4 105 | 9.214 | 4.224 | 19.061 | 31.340 | 61.579 | 2 249.235 | 20.000 | 75 | 14 | 0 | 0.0 | 0.0 |
| A1 light | 04:43:16 | 6 680 | 8.988 | 6.035 | 16.678 | 24.103 | 52.355 | 2 249.235 | 20.000 | 78 | 14 | 1 136 | 33.91 | 3 732.35 |
| A2 heavy | 04:45:48 | 9 717 | 9.351 | 7.088 | 16.412 | 22.644 | 48.107 | 2 249.235 | 20.000 | 85 | 15 | 4 172 | 23.66 | 3 732.35 |
| A3 recovery early | 04:47:37 | 11 896 | 9.177 | 7.204 | 15.408 | 20.887 | 46.375 | 2 249.235 | 20.000 | 86 | 15 | 6 352 | 19.03 | 3 732.35 |
| A3 recovery late | 04:50:41 | 15 579 | 8.911 | 7.227 | 14.330 | 19.055 | 40.149 | 2 249.235 | 20.000 | 87 | 15 | 9 256 | 15.81 | 3 732.35 |
| **A4 renewed (loaded run)** | 04:52:53 | 18 220 | **8.807** | 7.190 | 14.032 | 18.553 | **37.801** | 2 249.235 | **20.000** | 90 | 15 | 9 840 | **15.63** | 3 732.35 |
| A5 reload 1 | 04:56:03 | 422 | 12.516 | 5.115 | 42.403 | 52.631 | 72.091 | 272.776 | 20.000 | 24 | 3 | 0 | 0.0 | 0.0 |
| A6 reload 2 | 04:58:23 | 165 | 23.554 | 9.356 | 58.578 | 73.359 | 119.348 | 157.971 | 20.000 | 25 | 3 | 0 | 0.0 | 0.0 |

Notes on the table:

- The single `max_ms ≈ 2 249` spike is the same value in every phase: it is one long world-save /
  startup stall captured by the cumulative histogram, not a per-tick ecology stall. It is visible
  identically at A0, before any visual column was visited.
- A5 and A6 are short post-restart windows (21 s and 8 s). Their mean and p99 are dominated by
  server startup and chunk loading, so they are reported for completeness, not used as a steady
  state. No region was active and no visual column was visited in either.
- The median stays at 7.2 ms in the loaded run while the mean is 8.8 ms: the distribution is
  right-skewed by rare save stalls, not by ecology work.

## 3. Cost of the visual path

The manager times `plan + guarded apply` per visited column.

| Metric | Value |
|---|---|
| Columns visited, whole run | 9 840 |
| Mean per column | 15.6 µs |
| Worst single column | 3 732 µs (3.73 ms) |
| Estimated total time in visual path | 9 840 × 15.6 µs ≈ **0.154 s** |
| Run length | 911 s |
| Share of run wall time | ≈ **0.017 %** |

Per-phase totals (incremental columns × mean):

| Phase | Increment | Total visual time |
|---|---|---|
| A1 | 1 136 | 38.5 ms |
| A2 | 3 036 | 98.7 ms |
| A3 early | 2 180 | 120.9 ms |
| A3 late | 2 904 | 146.4 ms |
| A4 | 584 | 153.8 ms (cumulative) |

The per-column cost is O(1) hashing with no allocation and no extra world scan beyond the
guarded block writes; it does not grow with region size or run length.

## 4. Scheduler bound

The bound is unchanged from the prior architecture and was re-verified against the source and the
counters:

| Bound | Value | Observed |
|---|---|---|
| Region step | 1 region per 4 ticks (`REGION_STEP=4`) | region steps advanced steadily, never more than one per 4 ticks |
| Chunks per step | 2 | `visual_columns` grew by at most a few per tick |
| Columns per chunk | 2 | same |
| Column-resolution attempts | ≤ 4 | bounded downward scan |
| Maximum columns per tick | **1** | consistent with 9 840 columns over ~900 s |

With a mean of 15.6 µs and a hard maximum of 1 column per tick, the expected steady-state
contribution of the visual path is ~0.016 ms per tick, far below one tick budget.

## 5. Non-regression against the prior campaign (context only)

The frozen road–ecology campaign measured a different world under a different load:

| Source | mean ms | p99 ms | TPS | overrun50 | warning100 | World / load |
|---|---|---|---|---|---|---|
| Prior campaign `70_VERDICTS/PERFORMANCE.md` | 15.555 | 62.124 | 20.000 | 464 | 90 | closure world, long loaded run |
| This campaign A4 | 8.807 | 37.801 | 20.000 | 90 | 15 | fresh `world_fixed`, 911 s loaded run |

This campaign's mean and p99 are **lower** than the prior campaign's. That is consistent with
no regression, but it is **not** a controlled A/B: the world, seed, mob load, render distance and
session length differ, and Firefox was closed for this run. It is reported as context, not as
proof that the visual layer improved performance.

Within this run the honest comparison is A0 → A4: A0 has no visual activity and still shows the
same single 2.2 s save stall and a higher mean (9.214 ms) than the loaded A4 (8.807 ms), because
A0 was captured during world generation. The visual path contributes a measured 0.017 % of wall
time and does not change the TPS outcome.

## 6. Verdict

| Criterion | Verdict | Basis |
|---|---|---|
| Bounded scheduling respected | **PASS** | source bound + at most 1 column/tick observed |
| Per-tick cost bounded and measured | **PASS** | 15.6 µs mean, 3.73 ms worst column, 0.017 % of run |
| 20 TPS sustained under load | **PASS** | `tps=20.000` at every capture |
| No performance regression vs prior campaign | **PASS (contextual)** | mean and p99 lower; not a controlled A/B |

These are engineering verdicts about measured runtime cost. They do not assert anything about
visual quality; that is judged separately in `ACCEPTANCE_MATRIX.md`.
