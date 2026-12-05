"""
Experiment D: Spatial history dependence

Use the established spatial configuration (3 cells: A→B→C).

Compare:
- Undisturbed spatial substrate
- One traversal
- Repeated traversal
- Repeated traversal + recovery

Apply the same localized test input to the same location (cell A).
Measure responses at: directly disturbed cell, immediate neighbours, distance two.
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
POST_INPUT_TICKS = 30

# Spatial transport functions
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
# Run spatial conditions
# ============================================================

def run_spatial_condition(traversal_count: int, rest_between: int = 20) -> Dict:
    """Run traversals then test input at cell 0."""
    grid = {
        0: (0.0, 0.0, 0.0, 0.0, 0.0),
        1: (0.0, 0.0, 0.0, 0.0, 0.0),
        2: (0.0, 0.0, 0.0, 0.0, 0.0),
    }
    
    # Run traversals
    for t in range(traversal_count):
        for phase_tick in range(3):
            external_inputs = [0.0, 0.0, 0.0]
            if phase_tick == 0:
                external_inputs[0] = 0.042
            elif phase_tick == 1:
                external_inputs[1] = 0.042
            else:
                external_inputs[2] = 0.042
            
            new_grid = {}
            for pos in range(3):
                A_curr, M_curr, D_curr, B_curr, S_curr = grid[pos]
                A_next, M_next, D_next, B_next, S_next = step(
                    A_curr, M_curr, D_curr, B_curr, S_curr, external_inputs[pos], p
                )
                A_trans, M_trans, D_trans, B_trans, S_trans = apply_spatial_transport(
                    A_next, M_next, D_next, B_next, S_curr, grid, pos, p)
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
                    A_curr, M_curr, D_curr, B_curr, S_curr, 0.0, p)
                A_trans, M_trans, D_trans, B_trans, S_trans = apply_spatial_transport(
                    A_trans, M_trans, D_trans, B_trans, S_curr, grid, pos, p)
                A_after = max(0.0, min(4.0, A_trans))
                M_after = max(0.0, min(4.0, M_trans))
                D_after = max(0.0, min(4.0, D_trans))
                B_after = max(0.0, min(4.0, B_trans))
                S_after = max(0.0, min(1.0, S_trans))
                new_grid[pos] = (A_after, M_after, D_after, B_after, S_after)
            grid = new_grid
    
    # Apply test input at cell 0 (localized impulse)
    A_curr, M_curr, D_curr, B_curr, S_curr = grid[0]
    A, M, D, B, S = A_curr, M_curr, D_curr, B_curr, S_curr
    trajectory = []
    for t in range(POST_INPUT_TICKS):
        ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
        A, M, D, B, S = step(A, M, D, B, S, ext, p)
        trajectory.append({"tick": t, "A": A, "M": M, "D": D, "B": B, "S": S, "external": ext})
    
    final_state = {"A": A, "M": M, "D": D, "B": B, "S": S}
    pre_test = {"A": A_curr, "M": M_curr, "D": D_curr, "B": B_curr, "S": S_curr}
    
    # Per-cell final state
    cell_states = {}
    for pos in range(3):
        cell_A, cell_M, cell_D, cell_B, cell_S = grid[pos]
        cell_states[pos] = {"A": cell_A, "M": cell_M, "D": cell_D, "B": cell_B, "S": cell_S}
    
    # Per-cell post-test trajectories
    cell_trajectories = {}
    for pos in range(3):
        # Reset that cell's A and apply test impulse
        cA, cM, cD, cB, cS = grid[pos]
        ct = []
        for t in range(POST_INPUT_TICKS):
            ext = TEST_INPUT_MAGNITUDE if t == 0 else 0.0
            cA, cM, cD, cB, cS = step(cA, cM, cD, cB, cS, ext, p)
            ct.append({"tick": t, "A": cA, "M": cM, "D": cD, "B": cB, "S": cS, "external": ext})
        cell_trajectories[pos] = ct
    
    return {
        "traversal_count": traversal_count,
        "rest_between": rest_between,
        "pre_test_state": pre_test,
        "post_input_trajectory": trajectory,
        "final_state": final_state,
        "cell_states": cell_states,
        "cell_trajectories": cell_trajectories,
    }


print("=" * 70)
print("EXPERIMENT D: Spatial history dependence")
print("=" * 70)

for count in [1, 5, 10]:
    print(f"\n--- {count} traversals (rest=20 between) ---")
    result = run_spatial_condition(count, rest_between=20)
    
    print(f"  Pre-test A (cell0): {result['pre_test_state']['A']:.8f}")
    print(f"  Pre-test D (cell0): {result['pre_test_state']['D']:.8f}")
    print(f"  Pre-test S (cell0): {result['pre_test_state']['S']:.8f}")
    print(f"  Post-tick0 A (cell0): {result['post_input_trajectory'][0]['A']:.8f}")
    print(f"  Post-tick0 S (cell0): {result['post_input_trajectory'][0]['S']:.8f}")
    print(f"  Final A (cell0): {result['final_state']['A']:.8f}, final S: {result['final_state']['S']:.8f}")
    print(f"  Cell1 (neighbour) final A: {result['cell_states'][1]['A']:.8f}, D: {result['cell_states'][1]['D']:.8f}, S: {result['cell_states'][1]['S']:.8f}")
    print(f"  Cell2 (distance 2) final A: {result['cell_states'][2]['A']:.8f}, D: {result['cell_states'][2]['D']:.8f}, S: {result['cell_states'][2]['S']:.8f}")
    
    # Compare with 1 traversal
    if count > 1:
        r1 = results_1 if 'results_1' in dir() else run_spatial_condition(1, rest_between=20)
        # Just print the values for comparison
        print(f"  vs 1 traversal: pre-A diff={result['pre_test_state']['A'] - r1['pre_test_state']['A']:.6f}")
        print(f"  vs 1 traversal: post-tick0 A diff={result['post_input_trajectory'][0]['A'] - r1['post_input_trajectory'][0]['A']:.6f}")
        print(f"  vs 1 traversal: final A diff={result['final_state']['A'] - r1['final_state']['A']:.6f}")

# Store results_1 for comparison in the loop (hack)
results_1 = run_spatial_condition(1, rest_between=20) if 'results_1' not in dir() else results_1