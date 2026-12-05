"""
Experiment B: Recovery and history dependence

Compare four conditions with identical test input after different histories
and rest durations.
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
POST_INPUT_TICKS = 50


# ============================================================
# Helper: run substrate with rest period then test input
# ============================================================

def run_with_rest_and_test(
    A_init: float, M_init: float, D_init: float, B_init: float, S_init: float,
    rest_ticks: int,  # ticks of zero external input (rest period)
    test_input_ticks: int = POST_INPUT_TICKS,
    test_impulse_tick: int = 0
) -> Dict:
    """
    Run: rest_ticks of zero external, then test_input_ticks with impulse at test_impulse_tick.
    Returns pre-input state and post-input trajectory.
    """
    A, M, D, B, S = A_init, M_init, D_init, B_init, S_init
    
    # Rest phase (zero external)
    for t in range(rest_ticks):
        A, M, D, B, S = step(A, M, D, B, S, 0.0, p)
    
    pre_input = {"A": A, "M": M, "D": D, "B": B, "S": S}
    
    # Test input phase
    trajectory = []
    for t in range(test_input_ticks):
        ext = TEST_INPUT_MAGNITUDE if t == test_impulse_tick else 0.0
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        trajectory.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
    
    final_state = {"A": A, "M": M, "D": D, "B": B, "S": S}
    
    return {
        "rest_ticks": rest_ticks,
        "pre_input_state": pre_input,
        "post_input_trajectory": trajectory,
        "final_state": final_state,
    }


# ============================================================
# Experiment B: Four conditions, multiple rest durations
# ============================================================

print("=" * 70)
print("EXPERIMENT B: Recovery and history dependence")
print("=" * 70)

# Four conditions:
# 1. Naive: never disturbed (starts from 0,0,0,0,0, then immediate test)
# 2. Single-disturbance: one impulse sequence, then test (rest=0)
# 3. Single-disturbance + rest: one impulse, rest, then test
# 4. Repeated-disturbances + rest: multiple impulses, rest, then test

# Define the "disturbance sequences":
# Condition 2: Single impulse at tick 0 only (one stone break)
# Condition 3: Single impulse at tick 0, then rest_ticks zero
# Condition 4: 5 impulses at ticks 0, 50, 100, 150, 200, then rest_ticks zero, then test

# Actually, let me use simpler, cleaner definitions.

# Condition 1: Naive - starts from all zeros, test input immediately
c1 = run_with_rest_and_test(0.0, 0.0, 0.0, 0.0, 0.0, rest_ticks=0)

# Condition 2: Single-disturbance - 100 ticks of 0.042 impulse (sustained), then immediate test
# Actually, let me do: 1 tick of 0.042 impulse, then immediate test
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
for t in range(1):
    A, M, D, B, S = step(A, M, D, B, S, 0.042, p)
c2_pre = {"A": A, "M": M, "D": D, "B": B, "S": S}
c2 = run_with_rest_and_test(0.0, 0.0, 0.0, 0.0, 0.0, rest_ticks=0)  # but need different pre-input
# Hmm, the function always starts from 0. Let me rethink.

# Let me just manually do Conditions 2-4 by running them step by step.

print("\n--- Condition 1: Naive (never disturbed) ---")
c1 = run_with_rest_and_test(0.0, 0.0, 0.0, 0.0, 0.0, rest_ticks=0)
print(f"  Pre-input state: A={c1['pre_input_state']['A']:.8f}, S={c1['pre_input_state']['S']:.8f}")
print(f"  Post-tick0 A: {c1['post_input_trajectory'][0]['A']:.8f}, post-tick0 S: {c1['post_input_trajectory'][0]['S']:.8f}")
print(f"  Final A: {c1['final_state']['A']:.8f}, final S: {c1['final_state']['S']:.8f}")

print("\n--- Condition 2: Single-disturbance (1 tick 0.042 impulse, rest=0) ---")
# 1 tick of 0.042 from zero, then immediate test
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
A, M, D, B, S = step(A, M, D, B, S, 0.042, p)  # tick 0 impulse
# Now immediate test (rest_ticks=0 means test starts immediately)
traj2 = []
for t in range(POST_INPUT_TICKS):
    ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
    A, M, D, B, S = step(A, M, D, B, S, ext, p)
    traj2.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
print(f"  Pre-input A: {A:.8f}, pre-input S: {S:.8f}")
print(f"  Post-tick0 A: {traj2[0]['A']:.8f}, post-tick0 S: {traj2[0]['S']:.8f}")
print(f"  Final A: {traj2[-1]['A']:.8f}, final S: {traj2[-1]['S']:.8f}")

print("\n--- Condition 3: Single-disturbance + rest ---")
# 1 tick of 0.042 impulse, then rest_ticks zero, then test
rest_options = [0, 10, 20, 50, 100]
for rest in rest_options:
    # Start from zero, apply 1 tick impulse
    A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
    A, M, D, B, S = step(A, M, D, B, S, 0.042, p)  # impulse at tick 0
    
    # Then rest
    for t in range(rest):
        A, M, D, B, S = step(A, M, D, B, S, 0.0, p)
    
    # Now test input phase
    traj = []
    for t in range(POST_INPUT_TICKS):
        ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        traj.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
    
    print(f"  Rest={rest}: pre-A={A:.6f}, pre-S={S:.6f}, post-tick0 A={traj[0]['A']:.6f}, post-tick0 S={traj[0]['S']:.6f}, final A={traj[-1]['A']:.6f}, final S={traj[-1]['S']:.6f}")

print("\n--- Condition 4: Repeated-disturbances + rest ---")
# 5 impulses at ticks 0, 50, 100, 150, 200, then rest, then test
for rest in [0, 20, 50, 100]:
    # Start from zero
    A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
    
    # 5 impulses at intervals of 50 ticks
    for impulse_tick in [0, 50, 100, 150, 200]:
        # Fill ticks between impulses with zero external
        # Actually, let me just apply the impulses at the right ticks
        pass
    
    # Simpler: apply 5 impulses every 10 ticks
    for i in range(5):
        # Fill ticks before impulse with zero
        if i > 0:
            # Fill gap from previous impulse to this one with zeros
            # For simplicity, just do 10-tick intervals
            pass
        A, M, D, B, S = step(A, M, D, B, S, 0.042, p)
    
    # This is getting complicated. Let me just do 5 ticks of 0.042 impulse consecutive
    A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
    for i in range(5):
        A, M, D, B, S = step(A, M, D, B, S, 0.042, p)
    
    # Now rest
    for t in range(rest):
        A, M, D, B, S = step(A, M, D, B, S, 0.0, p)
    
    # Test
    traj = []
    for t in range(POST_INPUT_TICKS):
        ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        traj.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
    
    print(f"  Rest={rest}: pre-A={A:.6f}, pre-S={S:.6f}, post-tick0 A={traj[0]['A']:.6f}, post-tick0 S={traj[0]['S']:.6f}, final A={traj[-1]['A']:.6f}, final S={traj[-1]['S']:.6f}")