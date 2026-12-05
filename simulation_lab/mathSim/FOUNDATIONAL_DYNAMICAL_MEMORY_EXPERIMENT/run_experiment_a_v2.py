"""
Experiment A: Identical input, different history (v2 - proper design)

The critical design: two substrates with DIFFERENT histories but the SAME pre-input state,
receiving the SAME test input. If post-input trajectories differ, that's functional memory.

OR: two substrates with THE SAME history but DIFFERENT pre-input states receiving the same input,
to isolate state-dependence vs. genuine memory.

H0: Differences are purely from inherited starting values.
H1: Pre-input state differences fully explain post-input differences (state-dependence, not memory).
H2: Pre-input states can be made identical, yet post-input trajectories still differ (functional memory).
"""
import sys
import os
import math
import csv
import json
from typing import List, Dict, Tuple

sys.path.insert(0, '/home/lenovo/Git/new_world/simulation_lab')
from utd_substrate_sim import make_params, step, Params, Record


# ============================================================
# Configuration
# ============================================================
p = make_params('V0_PRODUCTION')
TEST_INPUT_MAGNITUDE = 0.042
POST_INPUT_TICKS = 50  # Observe 50 ticks after test input


# ============================================================
# Core: Run substrate from given initial state with given history
# ============================================================

def run_from_state_with_history(
    A_init: float, M_init: float, D_init: float, B_init: float, S_init: float,
    historical_external: float, historical_ticks: int,
    test_input_ticks: int = POST_INPUT_TICKS,
    test_impulse_tick: int = 0
) -> Dict:
    """
    Run substrate: historical_ticks of external input, then test_input_ticks with impulse at test_impulse_tick.
    
    Returns dict with:
    - pre_input_state: (A, M, D, B, S) immediately before test input
    - post_input_trajectory: list of (tick, A, M, D, B, S, external) for post-input phase
    - final_state: (A, M, D, B, S) after post-input phase
    """
    A, M, D, B, S = A_init, M_init, D_init, B_init, S_init
    
    # Historical phase
    historical_trajectory = []
    for t in range(historical_ticks):
        ext = historical_external
        historical_trajectory.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
    
    pre_input_state = {"A": A, "M": M, "D": D, "B": B, "S": S}
    
    # Test input phase
    post_trajectory = []
    for t in range(test_input_ticks):
        # Apply test input at specified tick
        ext = TEST_INPUT_MAGNITUDE if t == test_impulse_tick else 0.0
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        post_trajectory.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
    
    final_state = {"A": A, "M": M, "D": D, "B": B, "S": S}
    
    return {
        "pre_input_state": pre_input_state,
        "post_input_trajectory": post_trajectory,
        "final_state": final_state,
        "historical_external": historical_external,
        "historical_ticks": historical_ticks,
    }


# ============================================================
# Experiment A Designs
# ============================================================

print("=" * 70)
print("EXPERIMENT A: Identical input, different history (v2)")
print("=" * 70)

# Design A1: Different histories, same pre-input state (testing for functional memory)
#   - History 1: 100 ticks of 0.042 impulse → recenters S and grows D slightly
#   - History 2: 100 ticks of 0.0 external → baseline
#   - Force same pre-input state by adjusting... hmm, this is tricky.
#   Actually, let me just compare the trajectories and analyze.

# Design A2: Same history, different pre-input states (isolating state-dependence)
#   - Both get 100 ticks of 0.042 impulse
#   - Then rest until pre-input states differ
#   - Then apply test impulse
#   This tests: does the same input produce different responses from different pre-input states?

# Design A3: The rigorous memory test
#   - Subject 1: history H1, then force pre-input state X, then test input
#   - Subject 2: history H2, then force pre-input state X, then test input
#   - If trajectories differ → functional memory
#   - If trajectories same → no memory (differences were just from state)

# Let me implement the simplest meaningful comparisons first.

# ------------------------------
# Comparison 1: Naive vs. recently active (different pre-input states)
# ------------------------------
print("\n--- Comparison 1: Naive vs. 100-tick historical impulse ---")

# Subject 1: Naive - no historical phase, test input from zero
result1 = run_from_state_with_history(0.0, 0.0, 0.0, 0.0, 0.0, historical_external=0.0, historical_ticks=0)
print(f"  Subject 1 (naive): pre-input A={result1['pre_input_state']['A']:.8f}, M={result1['pre_input_state']['M']:.8f}, D={result1['pre_input_state']['D']:.8f}, B={result1['pre_input_state']['B']:.8f}, S={result1['pre_input_state']['S']:.8f}")
print(f"  Subject 1 post-test A at tick 0: {result1['post_input_trajectory'][0]['A']:.8f}")
print(f"  Subject 1 post-test S at tick 0: {result1['post_input_trajectory'][0]['S']:.8f}")
print(f"  Subject 1 final (tick {POST_INPUT_TICKS}): A={result1['final_state']['A']:.8f}, S={result1['final_state']['S']:.8f}")

# Subject 2: 100 ticks of 0.042 impulse every tick (sustained activity)
# Actually, let me do 100 ticks of 0.042 every 50 ticks pattern from Phase B
# Or simpler: 100 ticks of sustained 0.042
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
for t in range(100):
    A, M, D, B, S = step(A, M, D, B, S, 0.042, p)
result2_pre = {"A": A, "M": M, "D": D, "B": B, "S": S}
print(f"\n  Subject 2 (100 ticks 0.042 impulse): pre-input A={A:.8f}, M={M:.8f}, D={D:.8f}, B={B:.8f}, S={S:.8f}")

# Now apply test impulse from this pre-input state
# Actually the function already does this. Let me call it properly.
result2 = run_from_state_with_history(0.0, 0.0, 0.0, 0.0, 0.0, historical_external=0.042, historical_ticks=100)
print(f"  Subject 2 post-test A at tick 0: {result2['post_input_trajectory'][0]['A']:.8f}")
print(f"  Subject 2 post-test S at tick 0: {result2['post_input_trajectory'][0]['S']:.8f}")
print(f"  Subject 2 final (tick {POST_INPUT_TICKS}): A={result2['final_state']['A']:.8f}, S={result2['final_state']['S']:.8f}")

# Compare
pre_A_diff = abs(result1['pre_input_state']['A'] - result2['pre_input_state']['A'])
pre_S_diff = abs(result1['pre_input_state']['S'] - result2['pre_input_state']['S'])
post_A_diff = abs(result1['post_input_trajectory'][0]['A'] - result2['post_input_trajectory'][0]['A'])
post_S_diff = abs(result1['post_input_trajectory'][0]['S'] - result2['post_input_trajectory'][0]['S'])
final_A_diff = abs(result1['final_state']['A'] - result2['final_state']['A'])
final_S_diff = abs(result1['final_state']['S'] - result2['final_state']['S'])

print(f"\n  Pre-input differences: A={pre_A_diff:.2e}, S={pre_S_diff:.2e}")
print(f"  Post-tick0 differences: A={post_A_diff:.2e}, S={post_S_diff:.2e}")
print(f"  Final differences: A={final_A_diff:.2e}, S={final_S_diff:.2e}")

# Key question: are the post differences PROPORTIONAL to the pre differences?
# If yes → state-dependence (H1). If no → potential memory (H2).

# Let me also check the ratios
if pre_S_diff > 0:
    post_S_ratio = post_S_diff / pre_S_diff
    print(f"  Post/S pre-S ratio for S: {post_S_ratio:.4f}")
else:
    print(f"  pre-S was 0, cannot compute ratio")

if pre_A_diff > 0:
    post_A_ratio = post_A_diff / pre_A_diff
    print(f"  Post/A pre-A ratio for A: {post_A_ratio:.4f}")
else:
    print(f"  pre-A was 0 (approximately), cannot compute ratio")


# ------------------------------
# Comparison 2: Same history, test from different pre-input states
# ------------------------------
print("\n\n--- Comparison 2: Same history, test from different pre-input states ---")

# Both subjects get 50 ticks of 0.042 impulse (same history)
# But they start from different points in the trajectory, so pre-input states differ

# Subject 1: 50 ticks of 0.042 impulse
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
for t in range(50):
    A, M, D, B, S = step(A, M, D, B, S, 0.042, p)
sub1_pre = {"A": A, "M": M, "D": D, "B": B, "S": S}

# Subject 2: 100 ticks of 0.042 impulse (different history point)
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
for t in range(100):
    A, M, D, B, S = step(A, M, D, B, S, 0.042, p)
sub2_pre = {"A": A, "M": M, "D": D, "B": B, "S": S}

print(f"  Subject 1 (50 ticks 0.042): pre-A={sub1_pre['A']:.6f}, pre-S={sub1_pre['S']:.6f}")
print(f"  Subject 2 (100 ticks 0.042): pre-A={sub2_pre['A']:.6f}, pre-S={sub2_pre['S']:.6f}")

# Now apply test impulse from each subject's pre-input state using the function
r1 = run_from_state_with_history(0.0, 0.0, 0.0, 0.0, 0.0, historical_external=0.0, historical_ticks=0)
# Actually I need to set the initial state to the pre-input state of each subject.
# Let me just manually do it.

# For Subject 1: start from sub1_pre state, apply test impulse
A1, M1, D1, B1, S1 = sub1_pre["A"], sub1_pre["M"], sub1_pre["D"], sub1_pre["B"], sub1_pre["S"]
traj1 = []
for t in range(POST_INPUT_TICKS):
    ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
    A1, M1, D1, B1, S1 = step(A1, M1, D1, B1, S1, ext, p)
    traj1.append({"tick": t, "A": A1, "M": M1, "D": D1, "B": B1, "S": S1, "external": ext})

r2 = run_from_state_with_history(0.0, 0.0, 0.0, 0.0, 0.0, historical_external=0.0, historical_ticks=0)
A2, M2, D2, B2, S2 = sub2_pre["A"], sub2_pre["M"], sub2_pre["D"], sub2_pre["B"], sub2_pre["S"]
traj2 = []
for t in range(POST_INPUT_TICKS):
    ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
    A2, M2, D2, B2, S2 = step(A2, M2, D2, B2, S2, ext, p)
    traj2.append({"tick": t, "A": A2, "M": M2, "D": D2, "B": B2, "S": S2, "external": ext})

print(f"  Subject 1 post-tick0 A: {traj1[0]['A']:.8f}, post-tick0 S: {traj1[0]['S']:.8f}")
print(f"  Subject 2 post-tick0 A: {traj2[0]['A']:.8f}, post-tick0 S: {traj2[0]['S']:.8f}")
print(f"  Subject 1 final A: {traj1[-1]['A']:.8f}, final S: {traj1[-1]['S']:.8f}")
print(f"  Subject 2 final A: {traj2[-1]['A']:.8f}, final S: {traj2[-1]['S']:.8f}")

diff_A = abs(traj1[0]['A'] - traj2[0]['A'])
diff_S = abs(traj1[0]['S'] - traj2[0]['S'])
print(f"  Post-tick0 A difference: {diff_A:.2e}")
print(f"  Post-tick0 S difference: {diff_S:.2e}")
print(f"  Pre-input A difference: {abs(sub1_pre['A'] - sub2_pre['A']):.2e}")
print(f"  Pre-input S difference: {abs(sub1_pre['S'] - sub2_pre['S']):.2e}")