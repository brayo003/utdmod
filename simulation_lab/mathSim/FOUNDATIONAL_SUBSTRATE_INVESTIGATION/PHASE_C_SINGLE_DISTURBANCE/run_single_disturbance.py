"""
Phase C: Single-disturbance response
Run the UTD substrate with a single external disturbance and observe the response.
"""
import sys
import os
import math
import csv
import json
from typing import List

sys.path.insert(0, '/home/lenovo/Git/new_world/simulation_lab')
from utd_substrate_sim import make_params, step, Params, Record, write_csv, write_summary, peak, final, converged

# ============================================================
# Configuration
# ============================================================
TICKS = 5000  # Total ticks
BUILD_TICKS = 100  # Phase with disturbance
PROBE_TICKS = TICKS - BUILD_TICKS  # Phase without disturbance

VARIANT = "V0_PRODUCTION"
# Disturbance: a single impulse magnitude (one stone break equivalent)
IMPULSE_MAGNITUDE = 0.042

# Initial conditions: all zeros (fresh copy)
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0

external = 0.0
p = make_params(VARIANT)

print(f"Phase C: Single-disturbance response ({VARIANT})")
print(f"Total ticks: {TICKS}")
print(f"Build phase ({BUILD_TICKS} ticks): impulse every tick = {IMPULSE_MAGNITUDE}")
print(f"Probe phase ({PROBE_TICKS} ticks): zero input")
print(f"Initial state: A=0, M=0, D=0, B=0, S=0")
print("=" * 60)

# ============================================================
# Run the simulation
# ============================================================
A, M, D, B, S = 0.0, 0.0, 0.0, 0.0, 0.0
records: List[Record] = []

for t in range(TICKS):
    # Build phase: impulse at tick 0 only (single disturbance)
    if t < BUILD_TICKS:
        # Single impulse at tick 0
        ext = IMPULSE_MAGNITUDE if t == 0 else 0.0
    else:
        ext = 0.0  # Probe phase

    records.append(Record(t, A, M, D, B, S, ext, "build" if t < BUILD_TICKS else "probe"))
    A, M, D, B, S = step(A, M, D, B, S, ext, p)

# Final state record
records.append(Record(TICKS, A, M, D, B, S, 0.0, "probe"))

print(f"Simulation complete: {len(records)} records")
print(f"Final state: A={A:.8f}, M={M:.8f}, D={D:.8f}, B={B:.8f}, S={S:.8f}")

# ============================================================
# Analysis
# ============================================================
probe = [r for r in records if r.phase == "probe"]

print("\n=== ANALYSIS ===")
print(f"--- Build phase (with impulse) ---")
# Find the state after the impulse (tick 1)
after_impulse = next((r for r in records if r.tick == 1), None)
if after_impulse:
    print(f"State after impulse (tick 1): A={after_impulse.A:.8f}, M={after_impulse.M:.8f}, D={after_impulse.D:.8f}, B={after_impulse.B:.8f}, S={after_impulse.S:.8f}")
    print(f"  ΔA = {after_impulse.A - 0:.8f}, ΔM = {after_impulse.M - 0:.8f}, ΔD = {after_impulse.D - 0:.8f}, ΔB = {after_impulse.B - 0:.8f}, ΔS = {after_impulse.S - 0:.8f}")

print(f"\n--- Probe phase (zero input) ---")
print(f"Final state (end of probe): A={probe[-1].A:.8f}, M={probe[-1].M:.8f}, D={probe[-1].D:.8f}, B={probe[-1].B:.8f}, S={probe[-1].S:.8f}")

print(f"\n--- Change during probe phase ---")
initial_S = records[BUILD_TICKS].S  # State at end of build phase
final_S = probe[-1].S
print(f"S at end of build: {initial_S:.8f}")
print(f"S at end of probe: {final_S:.8f}")
print(f"S change during probe: {final_S - initial_S:.8f}")

initial_A = records[BUILD_TICKS].A
final_A = probe[-1].A
print(f"A at end of build: {initial_A:.8f}")
print(f"A at end of probe: {final_A:.8f}")
print(f"A change during probe: {final_A - initial_A:.8f}")

# Check convergence during probe
for var, name in [("A", "A"), ("M", "M"), ("D", "D"), ("B", "B"), ("S", "S")]:
    c = converged(records, var)
    print(f"{name} converged: {'YES' if c else 'NO'}")

# Write CSV
out_csv = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_C_SINGLE_DISTURBANCE/single_disturbance_data.csv'
write_csv(records, out_csv)
print(f"\nData written to: {out_csv}")

# Write summary
out_txt = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_C_SINGLE_DISTURBANCE/single_disturbance_summary.txt'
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
traj_path = '/home/lenovo/Git/new_world/simulation_lab/mathSim/FOUNDATIONAL_SUBSTRATE_INVESTIGATION/PHASE_C_SINGLE_DISTURBANCE/trajectory.json'
with open(traj_path, 'w') as f:
    json.dump(trajectory, f, indent=2)
print(f"Trajectory JSON written to: {traj_path}")