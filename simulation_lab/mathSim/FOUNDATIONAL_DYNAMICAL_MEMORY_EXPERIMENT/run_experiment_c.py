"""
Experiment C: Repeated activation and cumulative modification

Reproduce the Phase F repeated-traversal conditions, then apply identical test input.

Test: 1, 2, 5, 10 traversals of A→B→C, then test impulse.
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

# Spatial transport functions (same as Phase D)
def compute_incoming_transport(A: float, M: float, D: float, B: float,
                               nA: float, nM: float, nD: float, nB: float,
                               p: Params) -> float:
    distance = 1.0
    if p.v3DistanceDecay > 0:
        weight = math.exp(-distance / p.v3DistanceDecay)
    else:
        weight = 1.0 / (1.0 + distance)
    
    n_stim = nA / (1.0 + nA) * (1.0 + p.v2MemoryInfluence * nM / (nM + p.v2MemoryEffectK))
    l_stim = A / (1.0 + A) * (1.0 + p.v2MemoryInfluence * M / (M + p.v2MemoryEffectK))
    
    grad_boost = 1.0 + p.v3DepthGradientGain * (max(0.0, nD - D) + max(0.0, D - nD)) * 0.5
    
    local_energy_val = A + 0.35 * M + 0.20 * D + 0.15 * B
    neighbor_energy_val = nA + 0.35 * nM + 0.20 * nD + 0.15 * nB
    state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_energy_val - local_energy_val)
    
    depth_feedback = min(1.0, D / (D + p.v3FieldDepthEffectK)) if D > 0 else 0.0
    
    state_term = (0.20
                  + 0.20 * math.exp(max(0.0, local_energy_val) / (1.0 + max(0.0, local_energy_val)))
                  + 0.20 * math.exp(max(0.0, neighbor_energy_val) / (1.0 + max(0.0, neighbor_energy_val)))
                  + 0.10 * state_compatibility
                  - 0.08 * depth_feedback)
    state_term = max(0.10, min(1.20, state_term))
    
    sym_state_mod = (state_term + state_term) * 0.5
    conductance = weight * grad_boost * sym_state_mod * (n_stim + l_stim) * 0.5
    flux = conductance * (nA - A)
    return flux

def apply_spatial_transport(A: float, M: float, D: float, B: float, S: float,
                           grid: Dict[int, Tuple[float, float, float, float, float]],
                           position: int, p: Params) -> Tuple[float, float, float, float, float]:
    fluxes = []
    if position - 1 in grid:
        nA, nM, nD, nB, nS = grid[position - 1]
        flux = compute_incoming_transport(A, M, D, B, nA, nM, nD, nB, p)
        fluxes.append(flux)
    if position + 1 in grid:
        nA, nM, nD, nB, nS = grid[position + 1]
        flux = compute_incoming_transport(A, M, D, B, nA, nM, nD, nB, p)
        fluxes.append(flux)
    total_flux = sum(fluxes)
    A_next, M_next, D_next, B_next, S_next = step(A, M, D, B, S, 0.0, p)
    depth_mod = min(1.0, D_next / (D_next + p.v3FieldDepthEffectK)) if D_next > 0 else 0.0
    transport_drive = total_flux * p.transportGain * (1.0 - A_next / (1.0 + A_next)) * (1.0 + p.v3DepthTransportGain * depth_mod)
    A_after = max(0.0, A_next + transport_drive)
    M_clamped = max(0.0, min(4.0, M_next))
    D_clamped = max(0.0, min(4.0, D_next))
    B_clamped = max(0.0, min(4.0, B_next))
    S_clamped = max(0.0, min(1.0, S_next))
    return (A_after, M_clamped, D_clamped, B_clamped, S_clamped)


# ============================================================
# Repeated traversal function
# ============================================================

def run_repeated_traversals(traversal_count: int, rest_between: int = 20) -> Dict:
    """
    Run A→B→C traversals, then apply test input.
    """
    # Grid: 3 cells
    grid = {
        0: (0.0, 0.0, 0.0, 0.0, 0.0),  # cell A (location A)
        1: (0.0, 0.0, 0.0, 0.0, 0.0),  # cell B (location B)
        2: (0.0, 0.0, 0.0, 0.0, 0.0),  # cell C (location C)
    }
    
    # Run traversals
    for t in range(traversal_count):
        # Impulses at A, B, C
        for phase_tick in range(3):  # 0=A, 1=B, 2=C
            external_inputs = [0.0, 0.0, 0.0]
            if phase_tick == 0:
                external_inputs[0] = 0.042  # Cell A
            elif phase_tick == 1:
                external_inputs[1] = 0.042  # Cell B
            else:
                external_inputs[2] = 0.042  # Cell C
            
            new_grid = {}
            for pos in range(3):
                A_curr, M_curr, D_curr, B_curr, S_curr = grid[pos]
                A_next, M_next, D_next, B_next, S_next = step(
                    A_curr, M_curr, D_curr, B_curr, S_curr, external_inputs[pos], p
                )
                A_trans, M_trans, D_trans, B_trans, S_trans = apply_spatial_transport(
                    A_next, M_next, D_next, B_next, S_curr, grid, pos, p
                )
                A_after = max(0.0, min(4.0, A_trans))
                M_after = max(0.0, min(4.0, M_trans))
                D_after = max(0.0, min(4.0, D_trans))
                B_after = max(0.0, min(4.0, B_trans))
                S_after = max(0.0, min(1.0, S_trans))
                new_grid[pos] = (A_after, M_after, D_after, B_after, S_after)
            grid = new_grid
        
        # Rest between traversals
        for rest_tick in range(rest_between):
            external_inputs = [0.0, 0.0, 0.0]
            new_grid = {}
            for pos in range(3):
                A_curr, M_curr, D_curr, B_curr, S_curr = grid[pos]
                A_next, M_next, D_next, B_next, S_next = step(
                    A_curr, M_curr, D_curr, B_curr, S_curr, 0.0, p
                )
                A_trans, M_trans, D_trans, B_trans, S_trans = apply_spatial_transport(
                    A_trans, M_trans, D_trans, B_trans, S_curr, grid, pos, p
                )
                A_after = max(0.0, min(4.0, A_trans))
                M_after = max(0.0, min(4.0, M_trans))
                D_after = max(0.0, min(4.0, D_trans))
                B_after = max(0.0, min(4.0, B_trans))
                S_after = max(0.0, min(1.0, S_trans))
                new_grid[pos] = (A_after, M_after, D_after, B_after, S_after)
            grid = new_grid
    
    # Now apply test input (impulse at cell A = cell 0)
    # First, get the pre-test state
    A_curr, M_curr, D_curr, B_curr, S_curr = grid[0]
    
    # Apply test impulse and observe 50 ticks
    A, M, D, B, S = A_curr, M_curr, D_curr, B_curr, S_curr
    trajectory = []
    for t in range(POST_INPUT_TICKS):
        ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        trajectory.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
    
    final_state = {"A": A, "M": M, "D": D, "B": B, "S": S}
    
    # Also record pre-test state
    pre_test = {"A": A_curr, "M": M_curr, "D": D_curr, "B": B_curr, "S": S_curr}
    
    # Record per-cell final A, D, S
    cell_final = {
        "A_final": grid[0][0], "D_final": grid[0][2], "S_final": grid[0][4],
        "cell1_A_final": grid[1][0], "cell1_D_final": grid[1][2], "cell1_S_final": grid[1][4],
        "cell2_A_final": grid[2][0], "cell2_D_final": grid[2][2], "cell2_S_final": grid[2][4],
    }
    
    return {
        "traversal_count": traversal_count,
        "rest_between": rest_between,
        "pre_test_state": pre_test,
        "post_input_trajectory": trajectory,
        "final_state": final_state,
        "cell_final": cell_final,
    }


# ============================================================
# Run Experiment C
# ============================================================

print("=" * 70)
print("EXPERIMENT C: Repeated activation and cumulative modification")
print("=" * 70)

results = {}
for count in [1, 2, 5, 10]:
    print(f"\n--- {count} traversals ---")
    result = run_repeated_traversals(count, rest_between=20)
    results[count] = result
    
    print(f"  Pre-test A (cell0): {result['pre_test_state']['A']:.8f}")
    print(f"  Pre-test D (cell0): {result['pre_test_state']['D']:.8f}")
    print(f"  Pre-test S (cell0): {result['pre_test_state']['S']:.8f}")
    print(f"  Post-tick0 A: {result['post_input_trajectory'][0]['A']:.8f}")
    print(f"  Post-tick0 S: {result['post_input_trajectory'][0]['S']:.8f}")
    print(f"  Final A: {result['final_state']['A']:.8f}, final S: {result['final_state']['S']:.8f}")
    print(f"  Cell1 final A: {result['cell_final']['cell1_A_final']:.8f}, D: {result['cell_final']['cell1_D_final']:.8f}, S: {result['cell_final']['cell1_S_final']:.8f}")
    print(f"  Cell2 final A: {result['cell_final']['cell2_A_final']:.8f}, D: {result['cell_final']['cell2_D_final']:.8f}, S: {result['cell_final']['cell2_S_final']:.8f}")
    
    # Compare with 1-traversal baseline
    if count > 1:
        prev = results[1]
        pre_A_diff = result['pre_test_state']['A'] - prev['pre_test_state']['A']
        pre_D_diff = result['pre_test_state']['D'] - prev['pre_test_state']['D']
        pre_S_diff = result['pre_test_state']['S'] - prev['pre_test_state']['S']
        post_A_diff = result['post_input_trajectory'][0]['A'] - prev['post_input_trajectory'][0]['A']
        post_S_diff = result['post_input_trajectory'][0]['S'] - prev['post_input_trajectory'][0]['S']
        final_A_diff = result['final_state']['A'] - prev['final_state']['A']
        final_S_diff = result['final_state']['S'] - prev['final_state']['S']
        
        print(f"  vs 1 traversal:")
        print(f"    Pre-A diff: {pre_A_diff:.6f} ({(pre_A_diff/prev['pre_test_state']['A'] if prev['pre_test_state']['A'] != 0 else 'N/A'):.2%})")
        print(f"    Pre-D diff: {pre_D_diff:.6f}")
        print(f"    Pre-S diff: {pre_S_diff:.6f}")
        print(f"    Post-tick0 A diff: {post_A_diff:.6f}")
        print(f"    Post-tick0 S diff: {post_S_diff:.6f}")
        print(f"    Final A diff: {final_A_diff:.6f}")
        print(f"    Final S diff: {final_S_diff:.6f}")

# Analyze cumulative pattern
print(f"\n=== CUMULATIVE ANALYSIS ===")
for count in [1, 2, 5, 10]:
    r = results[count]
    # D accumulation is known from Phase F to be ~15.5x from 1→10
    # Let me just print the pre-test values
    print(f"{count} traversals: pre-test A={r['pre_test_state']['A']:.6f}, "
          f"D={r['pre_test_state']['D']:.6f}, S={r['pre_test_state']['S']:.6f}")

# Key question: do the pre-test state differences produce PROPORTIONAL post-response differences?
print(f"\n=== PROPORTIONALITY ANALYSIS ===")
for count in [2, 5, 10]:
    r = results[count]
    r1 = results[1]
    pre_A_ratio = r['pre_test_state']['A'] / r1['pre_test_state']['A'] if r1['pre_test_state']['A'] != 0 else 'N/A'
    pre_D_ratio = r['pre_test_state']['D'] / r1['pre_test_state']['D'] if r1['pre_test_state']['D'] != 0 else 'N/A'
    pre_S_ratio = r['pre_test_state']['S'] / r1['pre_test_state']['S'] if r1['pre_test_state']['S'] != 0 else 'N/A'
    
    post_A_ratio = r['post_input_trajectory'][0]['A'] / r1['post_input_trajectory'][0]['A'] if r1['post_input_trajectory'][0]['A'] != 0 else 'N/A'
    post_S_ratio = r['post_input_trajectory'][0]['S'] / r1['post_input_trajectory'][0]['S'] if r1['post_input_trajectory'][0]['S'] != 0 else 'N/A'
    
    final_A_ratio = r['final_state']['A'] / r1['final_state']['A'] if r1['final_state']['A'] != 0 else 'N/A'
    final_S_ratio = r['final_state']['S'] / r1['final_state']['S'] if r1['final_state']['S'] != 0 else 'N/A'
    
    print(f"{count} traversals:")
    print(f"  Pre-A ratio: {pre_A_ratio:.4f}, Post-A ratio: {post_A_ratio:.4f}, Final A ratio: {final_A_ratio:.4f}")
    print(f"  Pre-D ratio: {pre_D_ratio:.4f}, Post-S ratio: N/A (A used), Final A ratio: {final_A_ratio:.4f}")
    print(f"  Pre-S ratio: {pre_S_ratio:.4f}, Post-S ratio: {post_S_ratio:.4f}, Final S ratio: {final_S_ratio:.4f}")