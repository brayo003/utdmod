# Seed 101001 — reciprocal acceptance failure

The 30,000-episode PPO run and all checkpoints are retained at `training/runs/phase10_seed101001_20270101T184835Z` and `checkpoints/phase10_seed101001_20270101T184835Z`. Held-out validation across all 20 checkpoints scored A→B 100% and B→A 49.2%. The selected final model's independent primary test scored B→A 50.8%, below the 85% gate. This run is not a successful reciprocal policy.
