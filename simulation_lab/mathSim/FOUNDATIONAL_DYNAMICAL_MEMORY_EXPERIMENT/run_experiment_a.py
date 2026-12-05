"""
Experiment A: Identical input, different history

Compare two substrates:
- Control A: Naive, no historical disturbance
- Treatment B: Experienced, with historical disturbance sequence

Both start from all-zero initial state, but B applies a historical sequence before
the test input. The test input is identical for both.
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

# Initial state: all zeros
INIT_A, INIT_M, INIT_D, INIT_B, INIT_S = 0.0, 0.0, 0.0, 0.0, 0.0

# Test input: 0.042 impulse at tick 0 of test phase
TEST_INPUT_MAGNITUDE = 0.042

# Simulation parameters
PRE_INPUT_TICKS = 0  # No pre-input evolution (start immediately)
POST_INPUT_TICKS = 100  # Observe 100 ticks after test input
TOTAL_TICKS = PRE_INPUT_TICKS + POST_INPUT_TICKS


# ============================================================
# Helper functions
# ============================================================

def run_substrate(
    A: float, M: float, D: float, B: float, S: float,
    historical_sequence: List[float] = None,
    test_input_ticks: List[int] = None
) -> Tuple[List[Dict], Dict]:
    """
    Run the substrate with an optional historical sequence, then test input.
    
    historical_sequence: list of external values to apply before test input
    test_input_ticks: list of tick indices (relative to test phase) where test input applies
    
    Returns: (trajectory, final_state)
    """
    A, M, D, B, S = INIT_A, INIT_M, INIT_D, INIT_B, INIT_S
    
    trajectory = []
    
    # Phase 1: Historical sequence (if any)
    if historical_sequence:
        for ext in historical_sequence:
            for t in range(1):  # 1 tick per historical value
                record = Record(t, A, M, D, B, S, ext, "historical")
                trajectory.append(record)
                A, M, D, B, S = step(A, M, D, B, S, ext, p)
    
    # Phase 2: Test input phase
    # Reset tick counter for test phase
    for t in range(POST_INPUT_TICKS):
        # Determine external input at this tick
        ext = 0.0
        if t == 0:
            ext = TEST_INPUT_MAGNITUDE  # Impulse at tick 0
        
        # Record state BEFORE the step (or after? Let me record after)
        # Actually, let me record after the step for simplicity
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        
        record = Record(t, A, M, D, B, S, ext, "test")
        trajectory.append(record)
    
    # Final state
    final_state = {
        "A": A, "M": M, "D": D, "B": B, "S": S,
        "A_final": A, "M_final": M, "D_final": D, "B_final": B, "S_final": S
    }
    
    return trajectory, final_state


# ============================================================
# Run Experiment A
# ============================================================

print("=" * 70)
print("EXPERIMENT A: Identical input, different history")
print("=" * 70)
print()

# Control A: Naive - no historical disturbance
print("Control A: Naive (no historical disturbance)")
trajectory_a, final_a = run_substrate(INIT_A, INIT_M, INIT_D, INIT_B, INIT_S, historical_sequence=None)
print(f"  Final state after 100 ticks with test input: A={final_a['A']:.8f}, M={final_a['M']:.8f}, D={final_a['D']:.8f}, B={final_a['B']:.8f}, S={final_a['S']:.8f}")

# Treatment B: Experienced - with historical disturbance
# For Experiment A, the historical sequence should be something that produces
# residual state. Based on Phase B-F findings, let me try different historical sequences.

# Option 1: S recentering only (5000 ticks autonomous from Phase B)
# This is the baseline - S grows to ~0.025 with no other changes

# Option 2: Single impulse from Phase C
# 0.042 impulse then 4900 ticks zero

# Option 3: Spatial traversal from Phase D

# For now, let me test with S-recenter history (Phase B style: 5000 ticks zero input)
# But we need a shorter history. Let me use 100 ticks of impulse + rest.

print()
print("Treatment B: Experienced (with historical disturbance)")
# Use 100 ticks of 0.042 impulse every 50 ticks (like Phase B build phase but shorter)
# Actually, let me use the Phase B autonomous evolution: 100 ticks with zero input
# This mainly recenters S

trajectory_b, final_b = run_substrate(INIT_A, INIT_M, INIT_D, INIT_B, INIT_S, historical_sequence=[0.0] * 100)
print(f"  Final state after 100 ticks historical + 100 ticks test: A={final_b['A']:.8f}, M={final_b['M']:.8f}, D={final_b['D']:.8f}, B={final_b['B']:.8f}, S={final_b['S']:.8f}")

# Actually, the historical_sequence parameter applies external input. Let me redo this properly.
# The function runs PRE_INPUT_TICKS (default 0) of historical, then POST_INPUT_TICKS (100) of test.

# Let me just run a cleaner version.
print()
print("Re-running with cleaner setup...")

# Control A: Just 100 ticks test input from naive start
A, M, D, B, S = INIT_A, INIT_M, INIT_D, INIT_B, INIT_S
trajectory_a2 = []
for t in range(100):
    ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
    A, M, D, B, S = step(A, M, D, B, S, ext, p)
    trajectory_a2.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})

final_a2 = trajectory_a2[-1]
print(f"Control A (naive, 100 ticks test input starting from 0):")
print(f"  After tick 0 (impulse): A={trajectory_a2[0]['A']:.8f}, S={trajectory_a2[0]['S']:.8f}")
print(f"  After tick 99 (end of probe): A={final_a2['A']:.8f}, M={final_a2['M']:.8f}, D={final_a2['D']:.8f}, B={final_a2['B']:.8f}, S={final_a2['S']:.8f}")

# Treatment B: 100 ticks of zero historical + 100 ticks test input (but test starts from whatever state after historical)
# Actually, let me make the historical phase be 100 ticks with zero input (mainly recenters S)
A, M, D, B, S = INIT_A, INIT_M, INIT_D, INIT_B, INIT_S
for t in range(100):
    A, M, D, B, S = step(A, M, D, B, S, 0.0, p)

# Now apply test input from this state
trajectory_b2 = []
for t in range(100):
    ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
    A, M, D, B, S = step(A, M, D, B, S, ext, p)
    trajectory_b2.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})

final_b2 = trajectory_b2[-1]
print(f"Treatment B (100 ticks zero historical, then 100 ticks test input):")
print(f"  After 100 ticks zero: A={A:.8f}, M={M:.8f}, D={D:.8f}, B={B:.8f}, S={S:.8f}")
print(f"  After tick 0 test impulse: A={trajectory_b2[0]['A']:.8f}, S={trajectory_b2[0]['S']:.8f}")
print(f"  After tick 99 test probe: A={final_b2['A']:.8f}, M={final_b2['M']:.8f}, D={final_b2['D']:.8f}, B={final_b2['B']:.8f}, S={final_b2['S']:.8f}")

# Compare
print(f"\n  Comparison:")
print(f"  Pre-test A: naive={final_a2['A']:.8f}, experienced={A:.8f} (after 100 ticks zero)")
print(f"  Pre-test S: naive={final_a2['S']:.8f}, experienced={S:.8f} (after 100 ticks zero)")
print(f"  Post-test A at tick 0: naive={trajectory_a2[0]['A']:.8f}, experienced={trajectory_b2[0]['A']:.8f}")
print(f"  Post-test S at tick 0: naive={trajectory_a2[0]['S']:.8f}, experienced={trajectory_b2[0]['S']:.8f}")
print(f"  Post-test A at tick 99: naive={final_a2['A']:.8f}, experienced={final_b2['A']:.8f}")
print(f"  Post-test S at tick 99: naive={final_a2['S']:.8f}, experienced={final_b2['S']:.8f}")