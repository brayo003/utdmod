# SCALABILITY_ASSESSMENT.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[MEASURED]` established by executed measurement

---

## 1. What was tested

| Regions | Substrate chunks | SYNC wall (ms) | PROD wall (ms) | P99 slice (µs) | Keep-up |
|---|---|---|---|---|---|
| 16 | 144 | 667 | 185 | 3387 | Yes |
| 64 | 576 | 689 | 373 | 7903 | Yes |
| 256 | 2304 | 1338 | 922 | 17550 | Yes |
| 1024 | 9216 | 5052 | 4200 | 75350 | Yes* |

*Keep-up = backlog depth ≤ 1, all 60 epochs committed. At 1024 regions P99 slice time is
75 ms, which exceeds the 50 ms per-tick budget on a 20 TPS server. Keep-up is maintained
in the headless harness (no other tick work competes), but may not hold under live load.

---

## 2. Scaling behaviour

Wall time scales approximately linearly with chunk count:

- 144 → 576 chunks (4×): PROD 185 → 373 ms (2.0×)
- 576 → 2304 chunks (4×): PROD 373 → 922 ms (2.5×)
- 2304 → 9216 chunks (4×): PROD 922 → 4200 ms (4.6×)

The growth is super-linear at large N, suggesting cache effects or GC pressure dominating
at 9216 chunks. The synchronous reference shows similar scaling (667→689→1338→5052 ms).

---

## 3. Measured simulation capacity (UTD substrate only)

| Scale | Verdict |
|---|---|
| ≤ 64 regions / ≤ 576 chunks | Comfortable — P99 < 8 ms per integration step |
| ≤ 256 regions / ≤ 2304 chunks | Feasible — P99 ~18 ms; leaves ~32 ms per tick for other work |
| 1024 regions / 9216 chunks | Borderline — P99 75 ms exceeds typical tick budget headless; live margin unknown |

These are substrate integration costs only. Live Minecraft adds entity ticking, chunk I/O,
networking, and GC on top. The practical limit for live servers is lower than the headless
numbers suggest.

---

## 4. What this programme does not establish

- **Player count.** Region count ≠ player count. Each player affects 1–N regions depending
  on activity. A 64-region server might support 5–20 concurrent active players depending on
  movement patterns.
- **1000-player capability.** This programme does not support any claim about large-scale
  multi-player capacity. 1024 regions is a substrate simulation stress test, not a player
  concurrency test.
- **Live MSPT.** All timings are headless. Live MSPT includes entity ticking (~5–15 ms on
  a vanilla server with 20 players), chunk loading, and GC. UTD's substrate integration
  would add to this, not replace it.

---

## 5. Architectural limits and next steps

The current architecture processes all loaded substrate chunks every 5 ticks in a single
epoch. For N > ~2000 chunks, the per-epoch cost begins to constrain the tick budget.

The `ProductionEpochScheduler` supports `divisor > 1` to distribute work across multiple
ticks. With `divisor=2`, each epoch would take 2 ticks to complete (10 server ticks per
logical step), halving peak per-tick integration time at the cost of a 2× lag in published
state freshness.

Enabling `divisor > 1` requires:
1. Making `tickSubstrate` callable every tick (currently gated to every 5 ticks).
2. Owner decision on acceptable published-state lag for downstream systems.
3. Performance validation at divisor=2 and divisor=4 under the new call pattern.

This is not in scope for the current programme but the architecture is ready for it.
