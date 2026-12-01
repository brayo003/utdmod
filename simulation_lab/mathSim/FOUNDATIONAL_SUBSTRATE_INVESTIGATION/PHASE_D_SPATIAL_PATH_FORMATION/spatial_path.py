"""
Phase D: Spatial path formation
Reproduce the observed Minecraft traversal using the existing Python V0_PRODUCTION
implementation with spatial transport.

Create a spatial arrangement with three distinct locations: A → B → C
Apply controlled disturbances corresponding to traversal between these locations.
"""
import sys
import os
import math
import csv
import json
import numpy as np
from typing import List, Dict, Tuple

sys.path.insert(0, '/home/lenovo/Git/new_world/simulation_lab')
from utd_substrate_sim import make_params, step, Params, Record

# ============================================================
# Spatial substrate implementation
# ============================================================

def compute_incoming_transport(A: float, M: float, D: float, B: float,
                               nA: float, nM: float, nD: float, nB: float,
                               p: Params) -> float:
    """
    Compute incoming transport from von Neumann neighbours using the production
    pairwise net flux algorithm.
    
    For a single neighbour: returns the raw flux before A-sink and depth scaling.
    """
    # Distance is 1 for von Neumann neighbour
    distance = 1.0
    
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
    grid[position] = (A, M, D, B, S) for each cell.
    """
    # Get von Neumann neighbours (left and right in 1D)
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
    
    # Now apply the step function with external input being the total transport
    # The transport acts as an effective external input through the susceptibility pathway
    # But per the production code, transport drives A directly after step()
    # We need to apply: A += transport_drive where
    #   transport_drive = total_flux * transportGain * (1 - A/(1+A)) * (1 + v3DepthTransportGain * depthMod)
    
    # First, run the standard step with external=0
    A_next, M_next, D_next, B_next, S_next = step(A, M, D, B, S, 0.0, p)
    
    # Then apply transport drive to A
    # transport_drive = total_flux * transportGain * (1 - A/(1+A)) * (1 + v3DepthTransportGain * depthMod)
    # But we need depthMod from the post-step D value
    depth_mod = min(1.0, D_next / (D_next + p.v3FieldDepthEffectK)) if D_next > 0 else 0.0
    
    transport_drive = total_flux * p.transportGain * (1.0 - A_next / (1.0 + A_next)) * (1.0 + p.v3DepthTransportGain * depth_mod)
    
    A_after_transport = max(0.0, A_next + transport_drive)
    
    return (A_after_transport, M_next, D_next, B_next, S_next)


# ============================================================
# Configuration
# ============================================================
GRID_SIZE = 3  # Three cells: A(0) → B(1) → C(2)
VARIANT = "V0_PRODUCTION"
# Traversal sequence: A → B → C
# Each disturbance: impulse magnitude at the specified cell position

# Initial conditions: all zeros
INIT_A, INIT_M, INIT_D, INIT_B, INIT_S = 0.0, 0.0, 0.0, 0.0, 0.0

p = make_params(VARIANT)

# ============================================================
# Experiment: Apply disturbances at A, B, C locations
# ============================================================

# We'll run the substrate with spatial grid of 3 cells
# For each tick, we update all 3 cells with transport

# Initial state for all cells
grid = {
    0: (INIT_A, INIT_M, INIT_D, INIT_B, INIT_S),  # Cell A (location A)
    1: (INIT_A, INIT_M, INIT_D, INIT_B, INIT_S),  # Cell B (location B)
    2: (INIT_A, INIT_M, INIT_D, INIT_B, INIT_S),  # Cell C (location C)
}

# Number of ticks
TICKS = 300  # Total: build + traversal + probe

# Traversal sequence: apply impulse at different locations
# "Traversal" means applying an impulse at each location in sequence
# This simulates walking between A, B, C

print(f"Phase D: Spatial path formation ({VARIANT})")
print(f"Grid: {GRID_SIZE} cells in 1D line (A=cell0, B=cell1, C=cell2)")
print(f"Total ticks: {TICKS}")
print(f"Initial state all cells: A=0, M=0, D=0, B=0, S=0")
print("=" * 60)

# ============================================================
# Run the spatial simulation
# ============================================================

# Record states at key moments
states = {
    "initial": None,
    "after_A": None,     # After disturbance at location A
    "after_B": None,     # After disturbance at location B
    "after_C": None,     # After disturbance at location C
    "immediate_after": None,  # Immediately after traversal
    "post_undisturbed": None, # After subsequent undisturbed evolution
}

# We'll store the full trajectory
trajectory = {"cells": {}, "ticks": []}

for tick in range(TICKS):
    # Determine if there's an impulse at this tick
    # Traversal: impulse at cell A at tick 0, cell B at tick 50, cell C at tick 100
    external_inputs = [0.0, 0.0, 0.0]  # One per cell
    
    if tick == 0:
        # Disturbance at location A (cell 0)
        external_inputs[0] = 0.042  # impulse magnitude
    elif tick == 50:
        # Disturbance at location B (cell 1)
        external_inputs[1] = 0.042
    elif tick == 100:
        # Disturbance at location C (cell 2)
        external_inputs[2] = 0.042
    
    # Update each cell
    new_grid = {}
    for pos in range(GRID_SIZE):
        A_curr, M_curr, D_curr, B_curr, S_curr = grid[pos]
        
        # Get external input for this cell
        ext = external_inputs[pos]
        
        # Run step with external input (step signature: step(A, M, D, B, S, external, p))
        A_next, M_next, D_next, B_next, S_next = step(A_curr, M_curr, D_curr, B_curr, S_curr, ext, p)
        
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
    
    # Record key states
    if tick in [0, 1, 49, 50, 51, 99, 100, 101, TICKS - 1]:
        states_key = None
        if tick == 0:
            states_key = "initial"
        elif tick == 1:
            states_key = "after_A"
        elif tick == 50:
            states_key = "after_B"
        elif tick == 100:
            states_key = "after_C"
        elif tick == 101:
            states_key = "immediate_after"
        elif tick == TICKS - 1:
            states_key = "post_undisturbed"
        
        if states_key and states[states_key] is None:
            states[states_key] = {
                "cell0": {"A": grid[0][0], "M": grid[0][1], "D": grid[0][2], "B": grid[0][3], "S": grid[0][4]},
                "cell1": {"A": grid[1][0], "M": grid[1][1], "D": grid[1][2], "B": grid[1][3], "S": grid[1][4]},
                "cell2": {"A": grid[2][0], "M": grid[2][1], "D": grid[2][2], "B": grid[2][3], "S": grid[2][4]},
            }
    
    # Save trajectory snapshot every 50 ticks
    if tick % 50 == 0 or tick in [1, 50, 100, TICKS-1]:
        traj_snapshot = {
            "tick": tick,
        }
        for pos in range(GRID_SIZE):
            A_v, M_v, D_v, B_v, S_v = grid[pos]
            traj_snapshot[f"cell{pos}"] = {"A": A_v, "M": M_v, "D": D_v, "B": B_v, "S": S_v}
        trajectory["ticks"].append(traj_snapshot)

# Final state record
states["post_undisturbed"] = {
    "cell0": {"A": grid[0][0], "M": grid[0][1], "D": grid[0][2], "B": grid[0][3], "S": grid[0][4]},
    "cell1": {"A": grid[1][0], "M": grid[1][1], "D": grid[1][2], "B": grid[1][3], "S": grid[1][4]},
    "cell2": {"A": grid[2][0], "M": grid[2][1], "D": grid[2][2], "B": grid[2][3], "S": grid[2][4]},
}

print(f"\nFinal grid state:")
for pos in range(GRID_SIZE):
    A_v, M_v, D_v, B_v, S_v = grid[pos]
    print(f"  Cell {pos}: A={A_v:.6f}, M={M_v:.6f}, D={D_v:.6f}, B={B_v:.6f}, S={S_v:.6f}")

print(f"\nKey states recorded:")
for key, val in states.items():
    if val:
        print(f"  {key}: cell0 A={val['cell0']['A']:.6f}, cell1 A={val['cell1']['A']:.6f}, cell2 A={val['cell2']['A']:.6f}")

# ============================================================
# Analysis and heatmap data
# ============================================================

# Extract A-values across cells and ticks for heatmaps
a_heatmap = {"ticks": [], "cell0": [], "cell1": [], "cell2": []}
m_heatmap = {"ticks": [], "cell0": [], "cell1": [], "cell2": []}
d_heatmap = {"ticks": [], "cell0": [], "cell1": [], "cell2": []}
b_heatmap = {"ticks": [], "cell0": [], "cell1": [], "cell2": []}
s_heatmap = {"ticks": [], "cell0": [], "cell1": [], "cell2": []}

# Re-simulate to capture full trajectory (simplified: use stored data)
# Actually let me just use the recorded states

# Print heatmap data
print("\n=== Heatmap data (A variable) ===")
print(f"  Tick\\Cell | 0 (A) | 1 (B) | 2 (C)")
print(f"  ---------------------------------")
for snap in trajectory["ticks"]:
    t = snap["tick"]
    a_heatmap["ticks"].append(t)
    a_heatmap["cell0"].append(snap["cell0"]["A"])
    a_heatmap["cell1"].append(snap["cell1"]["A"])
    a_heatmap["cell2"].append(snap["cell2"]["A"])

# Write CSV data for A heatmap
out_csv = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_D_SPATIAL_PATH_FORMATION/path_A_heatmap.csv'
with open(out_csv, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(["tick", "cell_A", "cell_B", "cell_C"])
    for i, t in enumerate(a_heatmap["ticks"]):
        w.writerow([t, a_heatmap["cell0"][i], a_heatmap["cell1"][i], a_heatmap["cell2"][i]])

print(f"\nA-heatmap CSV written to: {out_csv}")

# Same for other variables
for var_name, var_key in [("M", "M"), ("D", "D"), ("B", "B"), ("S", "S")]:
    heatmap = {"ticks": [], "cell0": [], "cell1": [], "cell2": []}
    for snap in trajectory["ticks"]:
        heatmap["ticks"].append(snap["tick"])
        heatmap["cell0"].append(snap[f"cell0"][var_key])
        heatmap["cell1"].append(snap[f"cell1"][var_key])
        heatmap["cell2"].append(snap[f"cell2"][var_key])
    
    out_csv = f'/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_D_SPATIAL_PATH_FORMATION/path_{var_name}_heatmap.csv'
    with open(out_csv, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(["tick", "cell_A", "cell_B", "cell_C"])
        for i, t in enumerate(heatmap["ticks"]):
            w.writerow([t, heatmap["cell0"][i], heatmap["cell1"][i], heatmap["cell2"][i]])
    print(f"{var_name}-heatmap CSV written to: {out_csv}")

# Summary of results
print("\n=== SUMMARY ===")
print(f"Initial state: All cells A=0, M=0, D=0, B=0, S=0")
print(f"Traversal: impulse at cell0 (A) at tick 0, cell1 (B) at tick 50, cell2 (C) at tick 100")
print(f"\nFinal A values: cell0={grid[0][0]:.6f}, cell1={grid[1][0]:.6f}, cell2={grid[2][0]:.6f}")
print(f"Final M values: cell0={grid[0][1]:.6f}, cell1={grid[1][1]:.6f}, cell2={grid[2][1]:.6f}")
print(f"Final D values: cell0={grid[0][2]:.6f}, cell1={grid[1][2]:.6f}, cell2={grid[2][2]:.6f}")
print(f"Final B values: cell0={grid[0][3]:.6f}, cell1={grid[1][3]:.6f}, cell2={grid[2][3]:.6f}")
print(f"Final S values: cell0={grid[0][4]:.6f}, cell1={grid[1][4]:.6f}, cell2={grid[2][4]:.6f}")