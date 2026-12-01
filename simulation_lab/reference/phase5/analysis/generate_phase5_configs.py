#!/usr/bin/env python3
"""Generate Phase 5 targeted-experiment configs and the run matrix.

Writes:
  simulation_lab/reference/phase5/configs/<FAMILY>/<ARM>.properties
  simulation_lab/reference/phase5/manifests/run_matrix.csv
  simulation_lab/reference/phase5/manifests/config_hashes.sha256

The run matrix is the authoritative execution plan. Overrides are supplied on the
Phase5Run command line for CLASS_B arms and recorded here so the plan is auditable.
"""
import csv
import hashlib
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
CONFIGS = ROOT / "configs"
MANIFESTS = ROOT / "manifests"

FAMILIES = {
    "F01": "F01_S_formation",
    "F12": "F12_bistability_hysteresis",
    "F14": "F14_parameter_sensitivity",
    "F11": "F11_equilibria_stability",
    "F13": "F13_relaxation_recovery",
    "F05": "F05_b_regional_coupling",
    "F04": "F04_field_depth_dynamics",
}

# Each arm: (arm_id, class, width, height, loaded, materialize, default, cells,
#            timers, ticks, input_lines, reps, overrides)
ARMS = []


def arm(family, arm_id, cls, width, height, default, ticks, inputs=(),
        loaded="all", materialize="loaded", cells=(), timers=(), reps=1,
        overrides=""):
    ARMS.append({
        "family": family,
        "arm": arm_id,
        "class": cls,
        "width": width,
        "height": height,
        "loaded": loaded,
        "materialize": materialize,
        "default": default,
        "cells": list(cells),
        "timers": list(timers),
        "ticks": ticks,
        "inputs": list(inputs),
        "reps": reps,
        "overrides": overrides,
    })


# ---------------- F01 ----------------
arm("F01", "F01_gate_pristine", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 48000,
    ["input.range = 5,47995,5,0,0,CUSTOM,0.039"], reps=3)
arm("F01", "F01_gate_preelevated", "CLASS_A", 1, 1, "0.10,0.20,0.50,0.10,0.5", 24000,
    ["input.range = 5,23995,5,0,0,CUSTOM,0.039"], reps=2)
arm("F01", "F01_gate_symmetric_grid", "CLASS_A", 3, 3, "0.10,0.20,0.50,0.10,0.5", 24000,
    [f"input.range = 5,23995,5,{x},{z},CUSTOM,0.039" for x in range(3) for z in range(3)],
    reps=2)
arm("F01", "F01_center_only_grid", "CLASS_A", 3, 3, "0.10,0.20,0.50,0.10,0.5", 24000,
    ["input.range = 5,23995,5,1,1,CUSTOM,0.039"], reps=2)
arm("F01", "F01_gate_burst_blocked", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 12000,
    ["input.range = 5,11995,5,0,0,CUSTOM,0.080"], reps=2)
arm("F01", "F01_zero_input", "CLASS_A", 1, 1, "0.10,0.20,0.50,0.10,0.5", 12000, reps=1)

# ---------------- F12 ----------------
arm("F12", "F12_low_from_zero", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 240000,
    ["input.range = 5,239995,10,0,0,CUSTOM,0.02"], reps=3)
arm("F12", "F12_low_from_high", "CLASS_A", 1, 1, "0.20,1.50,1.00,0.80,0.5", 240000,
    ["input.range = 5,239995,10,0,0,CUSTOM,0.02"], reps=1)
arm("F12", "F12_high_from_zero", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 240000,
    ["input.range = 5,239995,10,0,0,CUSTOM,0.10"], reps=3)
arm("F12", "F12_high_from_high", "CLASS_A", 1, 1, "0.20,1.50,1.00,0.80,0.5", 240000,
    ["input.range = 5,239995,10,0,0,CUSTOM,0.10"], reps=1)
arm("F12", "F12_loop_long", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 360000,
    ["input.range = 5,119995,10,0,0,CUSTOM,0.02",
     "input.range = 120005,239995,10,0,0,CUSTOM,0.10",
     "input.range = 240005,359995,10,0,0,CUSTOM,0.02"], reps=1)

# ---------------- F14 ----------------
MEMFORM_INPUT = ["input.range = 5,4795,5,0,0,CUSTOM,0.039"]
MEMFORM_INIT = "0.30,0.00,0.10,0.00,0.5"
MEMDECAY_INIT = "0.00,0.80,0.10,0.00,0.5"
DEPTHDECAY_INIT = "0.00,0.00,0.80,0.00,0.5"
arm("F14", "F14_baseline_memform", "CLASS_A_BASELINE", 1, 1, MEMFORM_INIT, 4800,
    MEMFORM_INPUT, reps=3)
arm("F14", "F14_memFormationGain_low", "CLASS_B", 1, 1, MEMFORM_INIT, 4800,
    MEMFORM_INPUT, reps=2, overrides="memoryFormationGain=0.01")
arm("F14", "F14_memFormationGain_high", "CLASS_B", 1, 1, MEMFORM_INIT, 4800,
    MEMFORM_INPUT, reps=2, overrides="memoryFormationGain=0.03")
arm("F14", "F14_baseline_memdecay", "CLASS_A_BASELINE", 1, 1, MEMDECAY_INIT, 24000,
    reps=3)
arm("F14", "F14_memoryDecayRate_low", "CLASS_B", 1, 1, MEMDECAY_INIT, 24000,
    reps=2, overrides="memoryDecayRate=0.0001")
arm("F14", "F14_memoryDecayRate_high", "CLASS_B", 1, 1, MEMDECAY_INIT, 24000,
    reps=2, overrides="memoryDecayRate=0.0004")
arm("F14", "F14_baseline_depthdecay", "CLASS_A_BASELINE", 1, 1, DEPTHDECAY_INIT, 24000,
    reps=3)
arm("F14", "F14_v3FieldDepthDecay_low", "CLASS_B", 1, 1, DEPTHDECAY_INIT, 24000,
    reps=2, overrides="v3FieldDepthDecay=0.00001")
arm("F14", "F14_v3FieldDepthDecay_high", "CLASS_B", 1, 1, DEPTHDECAY_INIT, 24000,
    reps=2, overrides="v3FieldDepthDecay=0.00004")
for label, f, d in [
    ("lo_lo", "0.01", "0.0001"),
    ("lo_hi", "0.01", "0.0004"),
    ("hi_lo", "0.03", "0.0001"),
    ("hi_hi", "0.03", "0.0004"),
]:
    arm("F14", f"F14_fact_{label}", "CLASS_B", 1, 1, MEMFORM_INIT, 4800,
        MEMFORM_INPUT, reps=1,
        overrides=f"memoryFormationGain={f},memoryDecayRate={d}")

# ---------------- F11 ----------------
arm("F11", "F11_zero_long", "CLASS_A", 1, 1, "0.80,0.70,0.40,0.60,0.5", 720000, reps=1)
for suffix, a, m, d, b in [
    ("base", "0.20", "0.20", "0.10", "0.10"),
    ("A", "0.2001", "0.20", "0.10", "0.10"),
    ("M", "0.20", "0.2001", "0.10", "0.10"),
    ("D", "0.20", "0.20", "0.1001", "0.10"),
    ("B", "0.20", "0.20", "0.10", "0.1001"),
]:
    arm("F11", f"F11_perturb_{suffix}", "CLASS_A", 1, 1, f"{a},{m},{d},{b},0.5", 240000, reps=1)
arm("F11", "F11_constant_input", "CLASS_A", 1, 1, "0.20,0.20,0.10,0.10,0.5", 240000,
    ["input.range = 1,239999,1,0,0,CUSTOM,0.005"], reps=3)
arm("F11", "F11_sustained_train", "CLASS_A", 1, 1, "0.20,0.20,0.10,0.10,0.5", 240000,
    ["input.range = 10,239990,20,0,0,CUSTOM,0.05"], reps=1)

# ---------------- F13 ----------------
F13_INIT = "0.80,0.70,0.40,0.60,0.5"
arm("F13", "F13_control", "CLASS_A", 1, 1, F13_INIT, 240000, reps=3)
arm("F13", "F13_prewarmed", "CLASS_A", 1, 1, F13_INIT, 240000,
    timers=["initial.timers = 0,0,0,0,0,0.8,0.0"], reps=1)
arm("F13", "F13_long_recovery", "CLASS_A", 1, 1, F13_INIT, 720000, reps=1)
arm("F13", "F13_with_input", "CLASS_A", 1, 1, F13_INIT, 240000,
    ["input.range = 1,239999,1,0,0,WALK"], reps=1)
arm("F13", "F13_neutral", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 240000, reps=1)

# ---------------- F05 ----------------
CENTER_SEED = "initial.cell = 2,2,0.0,0.5,0.3,0.0,0.5"
CENTRAL_3X3 = "1,1;1,2;1,3;2,1;2,2;2,3;3,1;3,2;3,3"
arm("F05", "F05_full_center", "CLASS_A", 5, 5, "0.00,0.00,0.00,0.00,0.5", 2000,
    cells=[CENTER_SEED], reps=3)
arm("F05", "F05_ring_center", "CLASS_A", 5, 5, "0.00,0.00,0.00,0.00,0.5", 2000,
    loaded=CENTRAL_3X3, cells=[CENTER_SEED], reps=3)
ring_cells = []
for x in range(5):
    for z in range(5):
        if (x, z) == (2, 2):
            ring_cells.append("initial.cell = 2,2,0.0,0.5,0.3,0.0,0.5")
        else:
            ring_cells.append(f"initial.cell = {x},{z},0.0,0.0,0.0,0.0,0.5")
arm("F05", "F05_ring_persisted", "CLASS_A", 5, 5, "0.00,0.00,0.00,0.00,0.5", 2000,
    loaded=CENTRAL_3X3, cells=ring_cells, reps=1)
arm("F05", "F05_b_only", "CLASS_A", 5, 5, "0.00,0.00,0.00,0.10,0.5", 2000,
    cells=["initial.cell = 2,2,0.0,0.0,0.0,0.6,0.5"], reps=1)
arm("F05", "F05_zero_control", "CLASS_A", 5, 5, "0.00,0.00,0.00,0.00,0.5", 2000, reps=1)
arm("F05", "F05_single_cell", "CLASS_A", 5, 5, "0.00,0.00,0.00,0.00,0.5", 2000,
    loaded="2,2", cells=[CENTER_SEED], reps=1)

# ---------------- F04 ----------------
arm("F04", "F04_growth_long", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 48000,
    ["input.range = 10,47990,5,0,0,MINING_STONE"], reps=3)
arm("F04", "F04_growth_grid", "CLASS_A", 3, 3, "0.00,0.00,0.00,0.00,0.5", 24000,
    ["input.range = 10,23990,5,1,1,MINING_STONE"], reps=2)
arm("F04", "F04_growth_continuous", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 48000,
    ["input.range = 1,47999,1,0,0,CUSTOM,0.0078"], reps=1)
arm("F04", "F04_saturation_strong", "CLASS_A", 1, 1, "0.00,0.00,0.00,0.00,0.5", 48000,
    ["input.range = 5,47995,5,0,0,CUSTOM,0.039"], reps=2)
arm("F04", "F04_erosion_long", "CLASS_A", 1, 1, "0.00,0.00,1.90,0.00,0.5", 240000, reps=1)
arm("F04", "F04_zero_input", "CLASS_A", 3, 3, "0.00,0.00,0.20,0.00,0.5", 24000, reps=2)


def render(entry):
    lines = [
        f"# Phase 5 {entry['family']} arm: {entry['arm']}",
        f"experiment.id = {entry['arm']}",
        f"experiment.family = {FAMILIES[entry['family']]}",
        f"experiment.class = {entry['class']}",
        f"grid.width = {entry['width']}",
        f"grid.height = {entry['height']}",
        f"grid.loaded = {entry['loaded']}",
        f"initial.materialize = {entry['materialize']}",
        f"initial.default = {entry['default']}",
    ]
    lines.extend(entry["cells"])
    lines.extend(entry["timers"])
    lines.extend([
        f"ticks = {entry['ticks']}",
        "integration.every = 5",
        "snapshot.mode = integration",
        "modal.enabled = false",
    ])
    lines.extend(entry["inputs"])
    if entry["overrides"]:
        lines.append(f"# overrides (supplied via --override): {entry['overrides']}")
    return "\n".join(lines) + "\n"


def main():
    CONFIGS.mkdir(parents=True, exist_ok=True)
    MANIFESTS.mkdir(parents=True, exist_ok=True)
    for entry in ARMS:
        directory = CONFIGS / entry["family"]
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{entry['arm']}.properties"
        path.write_text(render(entry))
    rows = []
    for entry in ARMS:
        config = CONFIGS / entry["family"] / f"{entry['arm']}.properties"
        for rep in range(1, entry["reps"] + 1):
            rows.append({
                "run_id": f"{entry['arm']}_rep{rep}",
                "family": entry["family"],
                "arm": entry["arm"],
                "rep": rep,
                "class": entry["class"],
                "config": str(config),
                "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
                "output_dir": str(ROOT / "runs" / entry["family"] / entry["arm"] / f"rep{rep}"),
                "overrides": entry["overrides"],
                "ticks": entry["ticks"],
            })
    with open(MANIFESTS / "run_matrix.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    hashes = []
    for path in sorted(CONFIGS.rglob("*.properties")):
        hashes.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path}")
    (MANIFESTS / "config_hashes.sha256").write_text("\n".join(hashes) + "\n")
    print(f"arms={len(ARMS)} runs={len(rows)}")
    for family in FAMILIES:
        fam_runs = [r for r in rows if r["family"] == family]
        print(f"  {family}: arms={len({r['arm'] for r in fam_runs})} runs={len(fam_runs)}")


if __name__ == "__main__":
    main()
