"""
Phase F: Repeated spatial traversal
Test whether repeated A→B→C traversals produce cumulative effects.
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
# Spatial transport functions (production-equivalent)
# ============================================================

def compute_incoming_transport(A: float, M: float, D: float, B: float,
                               nA: float, nM: float, nD: float, nB: float,
                               p: Params) -> float:
    """
    Compute incoming transport from von Neumann neighbour using the production
    pairwise net flux algorithm.
    """
    distance = 1.0  # von Neumann neighbour distance
    
    # Weight: exponential distance decay
    if p.v3DistanceDecay > 0:
        weight = math.exp(-distance / p.v3DistanceDecay)
    else:
        weight = 1.0 / (1.0 + distance)
    
    # Neighbor stimulus
    n_stim = nA / (1.0 + nA) * (1.0 + p.v2MemoryInfluence * nM / (nM + p.v2MemoryEffectK))
    
    # Local stimulus
    l_stim = A / (1.0 + A) * (1.0 + p.v2MemoryInfluence * M / (M + p.v2MemoryEffectK))
    
    # Gradient boost
    grad_boost = 1.0 + p.v3DepthGradientGain * (max(0.0, nD - D) + max(0.0, D - nD)) * 0.5
    
    # State energy values
    local_energy_val = A + 0.35 * M + 0.20 * D + 0.15 * B
    neighbor_energy_val = nA + 0.35 * nM + 0.20 * nD + 0.15 * nB
    state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_energy_val - local_energy_val)
    
    # Depth feedback
    depth_feedback = min(1.0, D / (D + p.v3FieldDepthEffectK)) if D > 0 else 0.0
    
    # State term
    state_term = (0.20
                  + 0.20 * math.exp(max(0.0, local_energy_val) / (1.0 + max(0.0, local_energy_val)))
                  + 0.20 * math.exp(max(0.0, neighbor_energy_val) / (1.0 + max(0.0, neighbor_energy_val)))
                  + 0.10 * state_compatibility
                  - 0.08 * depth_feedback)
    state_term = max(0.10, min(1.20, state_term))  # clamp to [0.10, 1.20]
    
    # Symmetric state modifier
    sym_state_mod = (state_term + state_term) * 0.5  # both same when using clamped term
    
    # Conductance
    conductance = weight * grad_boost * sym_state_mod * (n_stim + l_stim) * 0.5
    
    # Flux: conductance * (nA - A)
    flux = conductance * (nA - A)
    
    return flux


def apply_spatial_transport(A: float, M: float, D: float, B: float, S: float,
                           grid: Dict[int, Tuple[float, float, float, float, float]],
                           position: int, p: Params) -> Tuple[float, float, float, float, float]:
    """
    Apply spatial transport for one cell at the given position in a 1D grid.
    von Neumann neighbours: left (position-1) and right (position+1).
    """
    fluxes = []
    
    # Left neighbour
    if position - 1 in grid:
        nA, nM, nD, nB, nS = grid[position - 1]
        flux = compute_incoming_transport(A, M, D, B, nA, nM, nD, nB, p)
        fluxes.append(flux)
    
    # Right neighbour
    if position + 1 in grid:
        nA, nM, nD, nB, nS = grid[position + 1]
        flux = compute_incoming_transport(A, M, D, B, nA, nM, nD, nB, p)
        fluxes.append(flux)
    
    # Total incoming transport
    total_flux = sum(fluxes)
    
    # Run standard step with external=0
    A_next, M_next, D_next, B_next, S_next = step(A, M, D, B, S, 0.0, p)
    
    # Apply transport drive to A
    # transport_drive = total_flux * transportGain * (1 - A/(1+A)) * (1 + v3DepthTransportGain * depthMod)
    depth_mod = min(1.0, D_next / (D_next + p.v3FieldDepthEffectK)) if D_next > 0 else 0.0
    
    transport_drive = total_flux * p.transportGain * (1.0 - A_next / (1.0 + A_next)) * (1.0 + p.v3DepthTransportGain * depth_mod)
    
    A_after_transport = max(0.0, A_next + transport_drive)
    
    # Clamp other variables
    M_clamped = max(0.0, min(4.0, M_next))
    D_clamped = max(0.0, min(4.0, D_next))
    B_clamped = max(0.0, min(4.0, B_next))
    S_clamped = max(0.0, min(1.0, S_next))
    
    return (A_after_transport, M_clamped, D_clamped, B_clamped, S_clamped)


# ============================================================
# Configuration
# ============================================================
GRID_SIZE = 3  # Three cells: A(0) → B(1) → C(2)
VARIANT = "V0_PRODUCTION"

# Initial state: all zeros
INIT_A, INIT_M, INIT_D, INIT_B, INIT_S = 0.0, 0.0, 0.0, 0.0, 0.0

p = make_params(VARIANT)

# ============================================================
# Single traversal function
# ============================================================

def run_traversal_sequence(traversal_count: int, rest_between: int = 20) -> Dict:
    """
    Run repeated A→B→C traversals.
    
    Each traversal: impulse at cell A, then cell B, then cell C.
    Rest between traversals: rest_bank ticks with no input.
    """
    # Grid state: 3 cells, each with (A, M, D, B, S)
    grid = {
        0: (INIT_A, INIT_M, INIT_D, INIT_B, INIT_S),
        1: (INIT_A, INIT_M, INIT_D, INIT_B, INIT_S),
        2: (INIT_A, INIT_M, INIT_D, INIT_B, INIT_S),
    }
    
    # Record A values at cell0 after each traversal
    A_after_traversals = []
    
    for t in range(traversal_count):
        # Run one traversal: impulses at A, B, C (3 phases)
        for phase_tick in range(3):  # 0=A, 1=B, 2=C
            external_inputs = [0.0, 0.0, 0.0]
            if phase_tick == 0:
                external_inputs[0] = 0.042  # Impulse at cell A
            elif phase_tick == 1:
                external_inputs[1] = 0.042  # Impulse at cell B
            else:
                external_inputs[2] = 0.042  # Impulse at cell C
            
            new_grid = {}
            for pos in range(GRID_SIZE):
                A_curr, M_curr, D_curr, B_curr, S_curr = grid[pos]
                
                # Run step with external input
                A_next, M_next, D_next, B_next, S_next = step(
                    A_curr, M_curr, D_curr, B_curr, S_curr, external_inputs[pos], p
                )
                
                # Apply spatial transport
                A_trans, M_trans, D_trans, B_trans, S_trans = apply_spatial_transport(
                    A_next, M_next, D_next, B_next, S_next, grid, pos, p
                )
                
                # Clamp values
                A_after = max(0.0, min(4.0, A_trans))
                M_after = max(0.0, min(4.0, M_trans))
                D_after = max(0.0, min(4.0, D_trans))
                B_after = max(0.0, min(4.0, B_trans))
                S_after = max(0.0, min(1.0, S_trans))
                
                new_grid[pos] = (A_after, M_after, D_after, B_after, S_after)
            
            grid = new_grid
        
        # Record cell0 A value after this traversal
        A_after_traversals.append(grid[0][0])
        
        # Rest ticks between traversals
        for rest_tick in range(rest_between):
            external_inputs = [0.0, 0.0, 0.0]
            new_grid = {}
            for pos in range(GRID_SIZE):
                A_curr, M_curr, D_curr, B_curr, S_curr = grid[pos]
                A_next, M_next, D_next, B_next, S_next = step(
                    A_curr, M_curr, D_curr, B_curr, S_curr, 0.0, p
                )
                A_trans, M_trans, D_trans, B_trans, S_trans = apply_spatial_transport(
                    A_trans, M_trans, D_trans, B_trans, S_trans, grid, pos, p
                )
                A_after = max(0.0, min(4.0, A_trans))
                M_after = max(0.0, min(4.0, M_trans))
                D_after = max(0.0, min(4.0, D_trans))
                B_after = max(0.0, min(4.0, B_trans))
                S_after = max(0.0, min(1.0, S_trans))
                new_grid[pos] = (A_after, M_after, D_after, B_after, S_after)
            grid = new_grid
    
    # Final state
    final_state = {
        "final_A": {0: grid[0][0], 1: grid[1][0], 2: grid[2][0]},
        "final_D": {0: grid[0][2], 1: grid[1][2], 2: grid[2][2]},
        "final_S": {0: grid[0][4], 1: grid[1][4], 2: grid[2][4]},
        "A_after_each": A_after_traversals,
    }
    
    return final_state, grid, trajectory if False else final_state


# ============================================================
# Run experiments: 1, 2, 5, 10 traversals
# ============================================================

TRAVERSAL_COUNTS = [1, 2, 5, 10]
REST_BETWEEN = 20

print(f"Phase F: Repeated spatial traversal ({VARIANT})")
print(f"Grid: {GRID_SIZE} cells (A=0, B=1, C=2)")
print(f"Each traversal: impulse at A→B→C")
print(f"Rest between traversals: {REST_BETWEEN} ticks")
print("=" * 60)

results = {}

for traversal_count in TRAVERSAL_COUNTS:
    print(f"\n--- {traversal_count} traversals ---")
    
    final_state, final_grid, _ = run_traversal_sequence(traversal_count, REST_BETWEEN)
    
    results[traversal_count] = final_state
    
    print(f"  Final A: cell0={final_grid[0][0]:.8f}, cell1={final_grid[1][0]:.8f}, cell2={final_grid[2][0]:.8f}")
    print(f"  Final D: cell0={final_grid[0][2]:.8f}, cell1={final_grid[1][2]:.8f}, cell2={final_grid[2][2]:.8f}")
    print(f"  Final S: cell0={final_grid[0][4]:.8f}, cell1={final_grid[1][4]:.8f}, cell2={final_grid[2][4]:.8f}")
    print(f"  A after each traversal (cell0): {[f'{x:.6f}' for x in final_state['A_after_each']]}")

# ============================================================
# Comparison and analysis
# ============================================================

print(f"\n=== COMPARISON: Repeated traversal vs single ===")
for count in sorted(results.keys()):
    r = results[count]
    print(f"{count} traversals: final cell0_A={r['final_A'][0]:.8f}, "
          f"final cell2_A={r['final_A'][2]:.8f}, "
          f"A_after_each={['%.6f' % x for x in r['A_after_each']]}")

# Write CSV summary
out_csv = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_F_REPEATED_TRAVERSAL/traversal_summary.csv'
with open(out_csv, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(["traversals", "cell0_A", "cell1_A", "cell2_A", "cell0_D", "cell1_D", "cell2_D", "cell0_S", "cell1_S", "cell2_S"])
    for count in sorted(results.keys()):
        r = results[count]
        w.writerow([
            count,
            f"{r['final_A'][0]:.8f}", f"{r['final_A'][1]:.8f}", f"{r['final_A'][2]:.8f}",
            f"{r['final_D'][0]:.8f}", f"{r['final_D'][1]:.8f}", f"{r['final_D'][2]:.8f}",
            f"{r['final_S'][0]:.8f}", f"{r['final_S'][1]:.8f}", f"{r['final_S'][2]:.8f}",
        ])
print(f"\nSummary CSV written to: {out_csv}")

# Print overall pattern
print(f"\n=== PATTERN ANALYSIS ===")
print(f"Does A accumulate with repeated traversal?")
for count in [1, 2, 5, 10]:
    r = results[count]
    cell0_A = r['final_A'][0]
    cell2_A = r['final_A'][2]
    A_after_each = r['A_after_each']
    print(f"  {count} traversals: cell0_A={cell0_A:.6f}, cell2_A={cell2_A:.6f}, "
          f"A_after_each ends at {A_after_each[-1]:.6f}, "
          f"max during sequence={max(A_after_each):.6f}")