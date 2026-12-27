# Steps 1 and 2: PASS
Substrate code: utdmod commit 67d1e28 (read only). Deterministic runs.

## 1 Trace production
Protocol: sender harvests on one cell, then leaves. Same result at 3 positions.
| Dwell steps | Memory at leave | Memory 800 steps later | Usable for recovery |
|---|---|---|---|
| 50 | 0.004 | 0.013 | never |
| 200 | 0.377 | 0.219 | from step 83 |
| 400 | 0.914 | 0.518 | from step 85 |
Rule (dwell 400): met.

## 2 Observability
Memory visible in the five-cell observation (log10 gap > 0.5 against no trace) up to distance 3 at departure,
distance 4 after 200 steps. Nothing useful at distance 6.

## Extra: sender still on its site (800 steps)
Sender gone, receiver rests on site: 156.2. Sender stays, receiver rests next to it: 36.8.
Harvesting elsewhere: 88.0. The trace pays only if the sender leaves.
