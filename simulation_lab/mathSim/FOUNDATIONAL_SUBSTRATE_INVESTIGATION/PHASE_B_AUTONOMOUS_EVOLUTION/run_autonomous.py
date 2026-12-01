"""
Phase B: Autonomous substrate evolution
Run the UTD substrate with ZERO external input and observe autonomous dynamics.
"""
import sys
import os
import math
import csv
from typing import List

# Add the simulation_lab directory to path
sys.path.insert(0, '/home/lenovo/Git/new_world/simulation_lab')
from utd_substrate_sim import make_params, step, Params, Record, write_csv, write_summary, peak, final, converged, half_life

# ============================================================
# Configuration
# ============================================================
TICKS = 5000  # Run 5000 ticks
VARIANT = "V0_PRODUCTION"  # Use production parameters

# Initial conditions: all zeros
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0

# Zero external input
external = 0.0

# Parameters
p = make_params(VARIANT)

# Storage for all records
records: List[Record] = []

print(f"Phase B: Autonomous evolution of UTD substrate ({VARIANT})")
print(f"Ticks: {TICKS}")
print(f"External input: {external} (zero)")
print(f"Initial state: A={A}, M={M}, D=0.0, B={B}, S={S}")
print("=" * 60)

# ============================================================
# Run the simulation
# ============================================================
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
records = []

for t in range(TICKS):
    phase = "autonomous"  # Zero external input
    # No impulse - external is always 0
    records.append(Record(t, A, M, D, B, S, external, phase))
    A, M, D, B, S = step(A, M, D, B, S, external, p)

# Final state record
records.append(Record(TICKS, A, M, D, B, S, 0.0, "autonomous"))

print(f"Simulation complete: {len(records)} records")
print(f"Final state: A={A:.8f}, M={M:.8f}, D={D:.8f}, B={B:.8f}, S={S:.8f}")

# ============================================================
# Analysis
# ============================================================
probe = [r for r in records if r.phase == "autonomous"]

# Print summary
print("\n=== ANALYSIS ===")
print(f"Initial A: 0.00000000")
print(f"Final A:   {A:.8f}")
print(f"ΔA:        {A - 0.0:.8f}")
print(f"Initial M: 0.00000000")
print(f"Final M:   {M:.8f}")
print(f"ΔM:        {M - 0.0:.8f}")
print(f"Initial D: 0.00000000")
print(f"Final D:   {D:.8f}")
print(f"ΔD:        {D - 0.0:.8f}")
print(f"Initial B: 0.00000000")
print(f"Final B:   {B:.8f}")
print(f"ΔB:        {B - 0.0:.8f}")
print(f"Initial S: 0.00000000")
print(f"Final S:   {S:.8f}")
print(f"ΔS:        {S - 0.0:.8f}")

# Check convergence
for var, name in [("A", "A"), ("M", "M"), ("D", "D"), ("B", "B"), ("S", "S")]:
    c = converged(records, var)
    print(f"{name} converged: {'YES' if c else 'NO'}")

# Half-lives during autonomous phase
for var in ["A", "M", "D", "B"]:
    peak_val = max(getattr(r, var) for r in probe)
    half = peak_val / 2.0
    found = False
    for r in probe:
        if getattr(r, var) <= half:
            hl_ticks = r.tick - probe[0].tick
            hl_secs = hl_ticks / 20.0
            print(f"{var} half-life: {hl_ticks} ticks ({hl_secs:.1f} s at 20 TPS)")
            found = True
            break
    if not found:
        print(f"{var} half-life: NOT REACHED within {TICKS} ticks")

# S-specific analysis: growth toward sNeutral
print(f"\nS analysis:")
print(f"  sNeutral (from params): {p.sNeutral}")
print(f"  sRecenterRate (from params): {p.sRecenterRate}")
print(f"  S growth toward sNeutral: S moves from 0 toward {p.sNeutral} via recenter term")
# Approximate: each tick adds ~sRecenterRate * (sNeutral - S)
# After 5000 ticks: ~0.0249 observed

# Write CSV
out_csv = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_B_AUTONOMOUS_EVOLUTION/autonomous_data.csv'
write_csv(records, out_csv)
print(f"\nData written to: {out_csv}")

# Write summary
out_txt = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_B_AUTONOMOUS_EVOLUTION/autonomous_summary.txt'
write_summary(records, p, out_txt, 0)
print(f"Summary written to: {out_txt}")

# Also write raw trajectory data for plotting
import json
trajectory = []
for r in records:
    trajectory.append({
        "tick": r.tick,
        "A": r.A, "M": r.M, "D": r.D, "B": r.B, "S": r.S,
        "external": r.external
    })
traj_path = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_B_AUTONOMOUS_EVOLUTION/trajectory.json'
with open(traj_path, 'w') as f:
    json.dump(trajectory, f, indent=2)
print(f"Trajectory JSON written to: {traj_path}")