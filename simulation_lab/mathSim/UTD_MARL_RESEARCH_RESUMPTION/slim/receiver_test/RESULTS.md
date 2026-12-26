# Receiver test results (confirmation seeds 1-5)

No-sender baseline used: 125.9. Pass rule met in 5/5 arm-A seeds.

| Arm | Seed | Copy only, with sender | After PPO, with sender | After PPO, without sender | With sender, memory zeroed |
|---|---|---|---|---|---|
| A | 1 | 156.2 | 156.2 | 58.2 | 55.0 |
| A | 2 | 148.5 | 156.2 | 58.2 | 63.7 |
| A | 3 | 149.0 | 156.2 | 58.2 | 34.2 |
| A | 4 | 148.6 | 156.2 | 62.2 | 79.9 |
| A | 5 | 148.5 | 156.2 | 48.0 | 62.6 |
| B | 1 | 156.2 | 173.3 | 126.2 | 87.6 |
| B | 2 | 148.5 | 164.9 | 126.0 | 87.7 |
| B | 3 | 149.0 | 177.2 | 126.0 | 87.3 |
| B | 4 | 148.6 | 167.2 | 125.2 | 87.8 |
| B | 5 | 148.5 | 169.8 | 126.0 | 85.6 |

A = PPO continued with sender. B = PPO continued without sender. Both start from the same copied weights.
Label: learned WITH DEMONSTRATIONS. Held-out starts are around one site geometry only. Control C (single-step actions) was not run.
Paths in the scripts point to a clone at /home/claude/utd_review; edit them to run elsewhere. Run order: probe.py, prep.py, go.py teacher, go.py A1 ...
