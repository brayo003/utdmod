# Seed 101002 — reciprocal acceptance failure

The 60,000-episode PPO run and all checkpoints are retained at `training/runs/phase10_seed101002_20270101T190520Z` and `checkpoints/phase10_seed101002_20270101T190520Z`. Training was unstable. Held-out validation across 39 checkpoints kept B→A at 49.2%, with late checkpoints also reducing A→B. The run did not meet the reciprocal 85% gates and is not used for a live run.
