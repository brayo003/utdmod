"""
Phase E: Persistence and autonomous post-disturbance evolution
Continue from the actual final state of Phase D. Apply zero additional external input.
Observe subsequent evolution.
"""
import sys
import os
import math
import csv
import json
from typing import List

sys.path.insert(0, '/home/lenovo/Git/new_world/simulation_lab')
from utd_substrate_sim import make_params, step, Params, Record, converged, write_csv, write_summary

# ============================================================
# Configuration: Continue from Phase D final state
# ============================================================
# From Phase D final state (tick 299):
# cell0: A≈0, M≈0, D≈0.0198, B≈0.0127, S≈0.0034
# cell1: A≈0, M≈0, D≈0.0200, B≈0.0128, S≈0.0034
# cell2: A≈0, M≈0, D≈0.0202, B≈0.0130, S≈0.0034

# We'll continue from the Phase D final state with all external input zero
# The question: do modifications persist, decay, or continue evolving?

VARIANT = "V0_PRODUCTION"
TICKS = 1000  # Observe evolution over 1000 additional ticks

# Initial state: continue from Phase D final state
A, M, D, B, S = 0.0, 0.0, 0.0198, 0.0127, 0.0034  # Using cell2 values as representative

external = 0.0
p = make_params(VARIANT)

print(f"Phase E: Persistence and post-disturbance evolution ({VARIANT})")
print(f"Ticks: {TICKS}")
print(f"External input: {external} (zero - no additional disturbance)")
print(f"Initial state (from Phase D final): A={A:.8f}, M={M:.8f}, D={D:.8f}, B={B:.8f}, S={S:.8f}")
print("=" * 60)

# ============================================================
# Run the simulation (zero external input)
# ============================================================
A, M, D, B, S = 0.0, 0.0, 0.0198, 0.0127, 0.0034
records: List[Record] = []

for t in range(TICKS):
    phase = "post_disturbance_probe"
    records.append(Record(t, A, M, D, B, S, external, phase))
    A, M, D, B, S = step(A, M, D, B, S, external, p)

# Final state record
records.append(Record(TICKS, A, M, D, B, S, 0.0, "post_disturbance_probe"))

print(f"Simulation complete: {len(records)} records")
print(f"Final state: A={A:.8f}, M={M:.8f}, D={D:.8f}, B={B:.8f}, S={S:.8f}")

# ============================================================
# Analysis
# ============================================================
probe = [r for r in records if r.phase == "post_disturbance_probe"]

print("\n=== ANALYSIS ===")
print(f"--- Change during post-disturbance evolution ---")
print(f"D at start: 0.01980000, at end: {probe[-1].D:.8f}, change: {probe[-1].D - 0.0198:.8f}")
print(f"B at start: 0.01270000, at end: {probe[-1].B:.8f}, change: {probe[-1].B - 0.0127:.8f}")
print(f"S at start: 0.00340000, at end: {probe[-1].S:.8f}, change: {probe[-1].S - 0.0034:.8f}")
print(f"A at start: 0.00000000, at end: {probe[-1].A:.8f}, change: {probe[-1].A - 0.0:.8f}")
print(f"M at start: 0.00000000, at end: {probe[-1].M:.8f}, change: {probe[-1].M - 0.0:.8f}")

# Check convergence
for var, name in [("A", "A"), ("M", "M"), ("D", "D"), ("B", "B"), ("S", "S")]:
    c = converged(records, var)
    print(f"{name} converged: {'YES' if c else 'NO'}")

# Write CSV
out_csv = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_E_PERSISTENCE_AND_RECOVERY/persistence_data.csv'
write_csv(records, out_csv)
print(f"\nData written to: {out_csv}")

# Write summary
out_txt = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_E_PERSISTENCE_AND_RECOVERY/persistence_summary.txt'
write_summary(records, p, out_txt, 0)
print(f"Summary written to: {out_txt}")

# Also write trajectory JSON
trajectory = []
for r in records:
    trajectory.append({
        "tick": r.tick,
        "A": r.A, "M": r.M, "D": r.D, "B": r.B, "S": r.S,
        "external": r.external
    })
traj_path = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_E_PERSISTENCE_AND_RECOVERY/trajectory.json'
with open(traj_path, 'w') as f:
    json.dump(trajectory, f, indent=2)
print(f"Trajectory JSON written to: {traj_path}")