# PERFORMANCE_RESULTS.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`
Data: `data/sustained_load_performance.csv`

Tags: `[MEASURED]` headless component timings — not live MSPT

---

## 1. Summary

300-step sustained-load campaign. All 300 epochs committed at every scale. Backlog depth = 1
(keep-up). No aborts. P99 ≤ 50 ms (provisional criterion) satisfied at ≤256 regions.

---

## 2. Results

| Regions | Chunks | SYNC wall (ms) | PROD wall (ms) | P99 (ms) | MaxBacklog | Committed |
|---|---|---|---|---|---|---|
| 16 | 144 | 1709 | 567 | 2.0 | 1 | 300/300 |
| 64 | 576 | 2391 | 1084 | 4.0 | 1 | 300/300 |
| 256 | 2304 | 5455 | 3803 | 14.4 | 1 | 300/300 |
| 1024 | 9216 | 24224 | 19082 | 59.6 | 1 | 300/300 |

---

## 3. Comparison with 60-step campaign

P99 values are lower in the 300-step run at most scales (JIT warm-up amortised over more steps):

| Regions | P99 60-step (ms) | P99 300-step (ms) | Change |
|---|---|---|---|
| 16 | 3.4 | 2.0 | −41% |
| 64 | 7.9 | 4.0 | −49% |
| 256 | 17.6 | 14.4 | −18% |
| 1024 | 75.4 | 59.6 | −21% |

No progressive degradation over 300 steps. Backlog remains stable.

---

## 4. Limitations

Headless timings only. Live MSPT adds entity ticking, chunk I/O, GC, networking on top.
1024-region P99 of 60 ms is the integration slice alone — full UTD tick cost is higher.
See `OD01_STATUS.md` for provisional criterion evaluation.
