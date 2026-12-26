# Receiver exploitation test (written before any training run)
Change under test: receiver actions are held (HARVEST x25, REST x25, MOVE x1). Substrate and reward unchanged.
Observation: five local cells (A,M,D,B,S,resource) + elapsed time. No position, no target direction.
Starts: 24 offsets at distance 1-3 from the sender site; 12 train, 12 held out (fixed split).
Arms (5 seeds): A = sender-built site; B = no sender. Control C (3 seeds): sender, single-step actions.
Evaluation: deterministic, held-out starts, 800 steps.
PASS if in >=4 of 5 arm-A seeds: recovery earned within 1 cell of the site > 50, AND return with sender
exceeds by >=20 both (i) the same policy without sender and (ii) max(arm-B mean, 93.9 scripted no-sender best).

AMENDMENT 1 (after development seed 0 only): REST held 100 steps; entropy bonus annealed 0.15->0.02; actor lr 7e-4.
Seed 0 is now development only. Confirmation uses seeds 1-5. Pass rule unchanged.
AMENDMENT 2 (seed 0 only): exploring starts - half of the first 800 TRAINING episodes start on the site cell, in all arms. Evaluation starts unchanged.
AMENDMENT 3 (seed 0 only): actor logits bounded to +/-3 to stop early saturation.
AMENDMENT 4 (before any demonstration run). Policy and critic are first fitted to a scripted teacher that uses only the
observation (move to the neighbour with most memory; rest on a strong local peak; otherwise harvest), on TRAIN starts,
half with sender and half without. Then PPO, 640 episodes, lr 3e-4, entropy 0.01, no exploring starts.
Arm A continues with the sender, arm B continues without, from the SAME cloned weights. Seeds 1-5 confirm.
Pass rule unchanged. Single-step control C is not run in this phase. Result must be labelled "learned with demonstrations".
Zero-memory observation is reported as a descriptive ablation.
