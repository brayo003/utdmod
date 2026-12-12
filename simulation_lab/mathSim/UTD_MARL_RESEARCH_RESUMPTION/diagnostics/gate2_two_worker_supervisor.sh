#!/usr/bin/env bash
# Stage 2b-D Gate-2 two-worker execution supervisor.
#
# USER-AUTHORIZED EXECUTION DEVIATION (recorded in the master evidence ledger).
# Rationale: reduce idle CPU and shorten Gate-2 wall time while preserving the registered
# experiment. The registered campaign is 4 arms {A,B,C,D} x 6 seeds {0..5} x 500 episodes
# = 24 independent, seeded, deterministic runs. Independence is preserved by splitting the
# SEED axis into two disjoint groups writing to disjoint per-run directories under the SAME
# output root; no environment/policy/reward/RNG/evaluation parameter is changed.
#
#   Worker 1 -> seeds 0,1,2   (all four arms, 12 runs)
#   Worker 2 -> seeds 3,4,5   (all four arms, 12 runs)
#
# Seed 6 is NOT included (diagnostic-only).
# After BOTH workers finish, the six-seed aggregation is executed EXACTLY ONCE:
# the default campaign re-run skips every already-evaluated run (_seed_eval_done) and
# writes the authoritative gate2_decision.json over n_seeds=6.
set -u
cd /home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics || exit 1
PY=/usr/bin/python3

echo "[supervisor] START $(date -Is)"

"$PY" stage2b_d_gate2_campaign.py --seeds 0,1,2 > gate2_worker1.log 2>&1 &
P1=$!
echo "[supervisor] worker1 seeds=0,1,2 pid=$P1 $(date -Is)"

"$PY" stage2b_d_gate2_campaign.py --seeds 3,4,5 > gate2_worker2.log 2>&1 &
P2=$!
echo "[supervisor] worker2 seeds=3,4,5 pid=$P2 $(date -Is)"

wait "$P1"; R1=$?
wait "$P2"; R2=$?
echo "[supervisor] WORKERS_DONE rc1=$R1 rc2=$R2 $(date -Is)"

echo "[supervisor] SIX_SEED_AGGREGATION START $(date -Is)"
"$PY" stage2b_d_gate2_campaign.py --seeds 0,1,2,3,4,5 > gate2_aggregate.log 2>&1
echo "[supervisor] AGGREGATE_DONE rc=$? $(date -Is)"
