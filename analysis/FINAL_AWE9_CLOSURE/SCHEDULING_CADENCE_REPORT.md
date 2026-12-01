# SCHEDULING_CADENCE_REPORT.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`

Tags: `[MEASURED]` · `[SRC]` · `[CONTRACT]`

---

## 1. Production cadence

`[SRC]` Integration boundary fires every 5 server ticks (`tickCounter % 5 == 0` in
`TensionServerTick`). With `divisor=1` (default), each epoch completes in a single
`runSlice` call on the boundary tick. Cadence: one logical integration step per 5 ticks,
identical to the pre-migration synchronous path.

---

## 2. Divisor choice

**Production divisor = 1.** This is the default and the only validated configuration.

With `divisor=1`, `budget = ceil(N/1) = N`. All candidates are staged in one slice per tick.
This is numerically and temporally equivalent to the original synchronous path.

`divisor > 1` is architecturally supported but not enabled, because:
- `tickSubstrate` is currently gated to every 5 ticks (`% 5 == 0`). With `divisor > 1`,
  `runSlice` must be called every tick to make progress between boundaries. This requires
  removing the 5-tick gate from the `tickSubstrate` call site — a one-line change with
  well-understood consequences, but it has not been made and is not validated.
- Enabling `divisor > 1` without that change would cause the epoch to never make progress,
  silently accumulating backlog.
- The spec requires demonstrated equivalence before enabling a new divisor.

**Conclusion: divisor=1 is correct. divisor > 1 is deferred.**

---

## 3. Sustained-load cadence test results

`[MEASURED]` Command: `./gradlew runSustainedLoadPerformance --offline` (300 steps = 1500 ticks)

| Regions | Chunks | Committed | MaxBacklog | Aborted | SYNC wall (ms) | PROD wall (ms) |
|---|---|---|---|---|---|---|
| 16 | 144 | 300/300 | 1 | 0 | 1709 | 567 |
| 64 | 576 | 300/300 | 1 | 0 | 2391 | 1084 |
| 256 | 2304 | 300/300 | 1 | 0 | 5455 | 3803 |
| 1024 | 9216 | 300/300 | 1 | 0 | 24224 | 19082 |

**All 300 epochs committed at every scale. No silent drops. No aborts. Backlog stable at 1.**

MaxBacklog = 1 means exactly one epoch is active at any time — the boundary fires, creates
one active step, and it commits before the next boundary. This is the expected keep-up state.

---

## 4. Slice timing (sustained, 300 steps × 5 ticks = 1500 slice invocations)

| Regions | Chunks | Mean (µs) | P50 (µs) | P95 (µs) | P99 (µs) | Max (µs) |
|---|---|---|---|---|---|---|
| 16 | 144 | 249 | — | — | 1985 | — |
| 64 | 576 | 538 | — | — | 3991 | — |
| 256 | 2304 | 2028 | — | — | 14393 | — |
| 1024 | 9216 | 10215 | — | — | 59640 | — |

P99 at 1024 regions = 60 ms (headless). This is comparable to the 60-step campaign
(75 ms P99 from the previous programme, within JIT variance). The sustained-load figures
confirm no progressive degradation over 300 steps.

---

## 5. No silent epoch drops

`[MEASURED]` At all four scales over 300 steps: `committedSteps = 300`, `abortedEpochs = 0`.
Every logical integration step was committed. No epoch was silently skipped, merged, or lost.

---

## 6. What divisor > 1 would require

To enable `divisor > 1` safely:
1. Move `runSlice` call outside the `% 5` gate so it runs every tick.
2. Keep `onBoundary` inside the `% 5` gate.
3. Validate with the differential harness at the chosen divisor.
4. Confirm all N epochs commit within the new multi-tick window.

This is a future change. It is not a mandatory gate for the current programme.
