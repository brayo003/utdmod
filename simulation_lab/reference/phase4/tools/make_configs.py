#!/usr/bin/env python3
"""Generate Phase 4 arm configurations from the frozen F01-F14 specifications.

Rules:
- CLASS A arms use production defaults only and never declare overrides.
- The F14 production-default baseline is a CLASS A run kept inside runs/F14 and is
  never counted as a CLASS A family result.
- The single declared CLASS B arm is v2ActivationDecay=0.018, passed by the runner.
- output.dir is omitted; each run receives an explicit unique --out directory.
"""
from __future__ import annotations

import copy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EXP = ROOT / "simulation_lab/reference/experiments"
OUT = ROOT / "simulation_lab/reference/phase4/configs"

FAMILIES = {
    "F01": "F01_S_formation",
    "F02": "F02_activation_dynamics",
    "F03": "F03_memory_dynamics",
    "F04": "F04_field_depth_dynamics",
    "F05": "F05_b_regional_coupling",
    "F06": "F06_spatial_transport",
    "F07": "F07_aspect_modal_dynamics",
    "F08": "F08_local_global_tension",
    "F11": "F11_equilibria_stability",
    "F12": "F12_bistability_hysteresis",
    "F13": "F13_relaxation_recovery",
    "F14": "F14_parameter_sensitivity",
}


def load(family: str):
    path = EXP / FAMILIES[family] / "run.properties"
    order, data = [], {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw
        if "#" in line:
            line = line[: line.index("#")]
        line = line.strip()
        if not line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key not in data:
            order.append(key)
            data[key] = []
        data[key].append(value)
    return order, data


def setv(order, data, key, values):
    if values is None:
        data.pop(key, None)
        return
    if key not in order:
        order.append(key)
    data[key] = list(values)


def emit(family, arm, note, mutate):
    order, data = load(family)
    data = copy.deepcopy(data)
    order = list(order)
    mutate(order, data)
    setv(order, data, "output.dir", None)
    lines = [
        f"# Phase 4 {family} arm: {arm}",
        f"# {note}",
        "# Generated from the frozen Phase 3F/3H specification; output.dir is supplied by the runner.",
        "",
    ]
    for key in order:
        if key not in data:
            continue
        for value in data[key]:
            lines.append(f"{key} = {value}")
    dest = OUT / family / f"{arm}.properties"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        # Never overwrite a config that may already be pinned by a completed run.
        return None
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dest


def family_configs():
    # ---------------- F01: S formation, damage, recovery ----------------
    def f01_canon(o, d):
        setv(o, d, "experiment.id", ["F01_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f01_zero(o, d):
        f01_canon(o, d)
        setv(o, d, "experiment.id", ["F01_zero_input"])
        setv(o, d, "input", None)
        setv(o, d, "input.range", None)
        setv(o, d, "input.series", None)

    def f01_spread(o, d):
        f01_canon(o, d)
        setv(o, d, "experiment.id", ["F01_spread_impulses"])
        setv(o, d, "input.range", None)
        setv(o, d, "input.series", None)
        setv(o, d, "input", [
            "200,1,1,MINING_STONE", "240,1,1,MINING_STONE", "280,1,1,MINING_STONE",
            "320,1,1,MINING_STONE", "360,1,1,MINING_STONE", "400,1,1,MINING_STONE",
            "440,1,1,MINING_DIAMOND", "480,1,1,MINING_DIAMOND",
            "520,1,1,MINING_DIAMOND", "560,1,1,MINING_DIAMOND",
        ])

    def f01_stable_long(o, d):
        f01_canon(o, d)
        setv(o, d, "experiment.id", ["F01_stable_long"])
        setv(o, d, "initial.default", ["0.10,0.20,0.20,0.10,0.5"])
        setv(o, d, "ticks", ["6000"])
        setv(o, d, "input.range", ["10,5990,20,1,1,MINING_STONE"])
        setv(o, d, "input.series", None)

    def f01_long_walk(o, d):
        f01_canon(o, d)
        setv(o, d, "experiment.id", ["F01_long_walk"])
        setv(o, d, "ticks", ["6000"])
        setv(o, d, "input.range", ["5,5995,10,1,1,WALK"])
        setv(o, d, "input.series", None)

    def f01_recenter(o, d):
        f01_zero(o, d)
        setv(o, d, "experiment.id", ["F01_recenter_only"])
        setv(o, d, "ticks", ["24000"])
        setv(o, d, "initial.default", ["0.10,0.20,0.05,0.10,0.1"])
        setv(o, d, "initial.cell", ["2,2,0.10,0.20,0.05,0.10,0.9"])

    def f01_stable_gate(o, d):
        f01_zero(o, d)
        setv(o, d, "experiment.id", ["F01_stable_gate"])
        setv(o, d, "ticks", ["1200"])
        setv(o, d, "initial.default", ["0.10,0.20,0.50,0.10,0.5"])
        setv(o, d, "input.range", ["5,1195,5,1,1,CUSTOM,0.03"])

    # ---------------- F02: activation response and clamp ----------------
    def f02_canon(o, d):
        setv(o, d, "experiment.id", ["F02_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f02_zero(o, d):
        f02_canon(o, d)
        setv(o, d, "experiment.id", ["F02_zero_input"])
        for key in ("input", "input.range", "input.series"):
            setv(o, d, key, None)

    def f02_single(o, d):
        f02_zero(o, d)
        setv(o, d, "experiment.id", ["F02_single_impulse_decay"])
        setv(o, d, "input", ["20,1,1,MINING_STONE"])

    def f02_clamp(o, d):
        f02_zero(o, d)
        setv(o, d, "experiment.id", ["F02_clamp"])
        setv(o, d, "ticks", ["100"])
        setv(o, d, "input", ["20,1,1,CUSTOM,100.0"])

    def f02_clamp_strong(o, d):
        f02_zero(o, d)
        setv(o, d, "experiment.id", ["F02_clamp_strong"])
        setv(o, d, "ticks", ["100"])
        setv(o, d, "input", ["20,1,1,CUSTOM,100.0"])

    def f02_unloaded(o, d):
        f02_zero(o, d)
        setv(o, d, "experiment.id", ["F02_unloaded_boundary"])
        setv(o, d, "ticks", ["200"])
        setv(o, d, "grid.loaded", ["0,0;1,0;2,0;0,1;2,1;0,2;1,2;2,2"])
        setv(o, d, "initial.cell", ["1,1,0.0,0.0,0.0,0.0,0.5"])
        setv(o, d, "input", ["20,1,0,MINING_DIAMOND"])

    # ---------------- F03: memory formation and decay ----------------
    def f03_canon(o, d):
        setv(o, d, "experiment.id", ["F03_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f03_zero(o, d):
        f03_canon(o, d)
        setv(o, d, "experiment.id", ["F03_zero_input"])
        for key in ("input", "input.range", "input.series"):
            setv(o, d, key, None)

    def f03_mem(o, d):
        f03_zero(o, d)
        setv(o, d, "experiment.id", ["F03_initial_memory"])
        setv(o, d, "initial.default", ["0.0,0.5,0.0,0.0,0.5"])
        setv(o, d, "ticks", ["2400"])

    def f03_short(o, d):
        f03_zero(o, d)
        setv(o, d, "experiment.id", ["F03_short_pulse"])
        setv(o, d, "input", ["20,1,1,MINING_STONE"])

    def f03_long(o, d):
        f03_canon(o, d)
        setv(o, d, "experiment.id", ["F03_long_decay"])
        setv(o, d, "ticks", ["24000"])

    # ---------------- F04: field depth ledger ----------------
    def f04_canon(o, d):
        setv(o, d, "experiment.id", ["F04_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f04_zero(o, d):
        f04_canon(o, d)
        setv(o, d, "experiment.id", ["F04_zero_input"])
        for key in ("input", "input.range", "input.series"):
            setv(o, d, key, None)

    def f04_growth(o, d):
        f04_zero(o, d)
        setv(o, d, "experiment.id", ["F04_growth"])
        setv(o, d, "initial.default", ["0.0,0.0,0.0,0.0,0.5"])
        setv(o, d, "ticks", ["6000"])
        setv(o, d, "input.range", ["10,5990,5,1,1,MINING_STONE"])

    def f04_erosion(o, d):
        f04_zero(o, d)
        setv(o, d, "experiment.id", ["F04_erosion_long"])
        setv(o, d, "initial.default", ["0.0,0.0,0.5,0.0,0.5"])
        setv(o, d, "ticks", ["24000"])

    def f04_sat(o, d):
        f04_zero(o, d)
        setv(o, d, "experiment.id", ["F04_saturation"])
        setv(o, d, "initial.default", ["0.0,0.0,1.9,0.0,0.5"])
        setv(o, d, "ticks", ["6000"])
        setv(o, d, "input.range", ["10,5990,5,1,1,MINING_STONE"])

    # ---------------- F05: baseline regional coupling ----------------
    def f05_canon(o, d):
        setv(o, d, "experiment.id", ["F05_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f05_zero(o, d):
        f05_canon(o, d)
        setv(o, d, "experiment.id", ["F05_zero_input"])
        for key in ("input", "input.range", "input.series"):
            setv(o, d, key, None)

    def f05_center(o, d):
        f05_zero(o, d)
        setv(o, d, "experiment.id", ["F05_center_only"])
        setv(o, d, "input.range", ["10,300,5,2,2,MINING_STONE"])

    def f05_init(o, d):
        f05_zero(o, d)
        setv(o, d, "experiment.id", ["F05_initial_center"])
        setv(o, d, "initial.cell", [
            "0,0,0.0,0.0,0.0,0.10,0.5", "1,0,0.0,0.0,0.0,0.10,0.5",
            "2,0,0.0,0.0,0.0,0.10,0.5", "3,0,0.0,0.0,0.0,0.10,0.5",
            "4,0,0.0,0.0,0.0,0.10,0.5", "0,1,0.0,0.0,0.0,0.10,0.5",
            "1,1,0.0,0.0,0.0,0.10,0.5", "2,1,0.0,0.0,0.0,0.10,0.5",
            "3,1,0.0,0.0,0.0,0.10,0.5", "4,1,0.0,0.0,0.0,0.10,0.5",
            "0,2,0.0,0.0,0.0,0.10,0.5", "1,2,0.0,0.0,0.0,0.10,0.5",
            "2,2,0.0,0.0,0.0,0.60,0.5", "3,2,0.0,0.0,0.0,0.10,0.5",
            "4,2,0.0,0.0,0.0,0.10,0.5", "0,3,0.0,0.0,0.0,0.10,0.5",
            "1,3,0.0,0.0,0.0,0.10,0.5", "2,3,0.0,0.0,0.0,0.10,0.5",
            "3,3,0.0,0.0,0.0,0.10,0.5", "4,3,0.0,0.0,0.0,0.10,0.5",
            "0,4,0.0,0.0,0.0,0.10,0.5", "1,4,0.0,0.0,0.0,0.10,0.5",
            "2,4,0.0,0.0,0.0,0.10,0.5", "3,4,0.0,0.0,0.0,0.10,0.5",
            "4,4,0.0,0.0,0.0,0.10,0.5",
        ])

    def f05_persistent(o, d):
        f05_zero(o, d)
        setv(o, d, "experiment.id", ["F05_persistent_center"])
        setv(o, d, "initial.default", ["0.0,0.0,0.0,0.0,0.5"])
        setv(o, d, "initial.cell", ["2,2,0.0,0.5,0.3,0.0,0.5"])

    # ---------------- F06: spatial transport ----------------
    def f06_canon(o, d):
        setv(o, d, "experiment.id", ["F06_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f06_zero(o, d):
        f06_canon(o, d)
        setv(o, d, "experiment.id", ["F06_zero_gradient"])
        setv(o, d, "initial.cell", None)
        setv(o, d, "initial.default", ["0.5,0.2,0.05,0.1,0.5"])
        for key in ("input", "input.range", "input.series"):
            setv(o, d, key, None)

    def f06_asym(o, d):
        f06_zero(o, d)
        setv(o, d, "experiment.id", ["F06_asymmetric"])
        setv(o, d, "initial.cell", [
            "2,0,1.0,0.50,0.10,0.20,0.5",
            "1,0,0.2,0.10,0.02,0.05,0.5",
            "3,0,0.6,0.30,0.06,0.10,0.5",
        ])
        setv(o, d, "ticks", ["200"])

    def f06_absent(o, d):
        f06_zero(o, d)
        setv(o, d, "experiment.id", ["F06_absent_boundary"])
        setv(o, d, "grid.loaded", ["0,0;1,0;2,0;3,0"])
        setv(o, d, "initial.cell", [
            "2,0,1.0,0.50,0.10,0.20,0.5",
            "1,0,0.2,0.10,0.02,0.05,0.5",
            "3,0,0.2,0.10,0.02,0.05,0.5",
        ])
        setv(o, d, "ticks", ["200"])

    def f06_zero_neighbor(o, d):
        f06_absent(o, d)
        setv(o, d, "experiment.id", ["F06_zero_neighbor"])
        setv(o, d, "initial.cell", [
            "2,0,1.0,0.50,0.10,0.20,0.5",
            "1,0,0.2,0.10,0.02,0.05,0.5",
            "3,0,0.2,0.10,0.02,0.05,0.5",
            "4,0,0.0,0.00,0.00,0.00,0.5",
        ])

    def f06_unloaded(o, d):
        f06_zero(o, d)
        setv(o, d, "experiment.id", ["F06_unloaded_boundary"])
        setv(o, d, "grid.loaded", ["0,0;1,0;2,0;3,0"])
        setv(o, d, "initial.cell", [
            "2,0,1.0,0.50,0.10,0.20,0.5",
            "1,0,0.2,0.10,0.02,0.05,0.5",
            "3,0,0.2,0.10,0.02,0.05,0.5",
            "4,0,0.2,0.10,0.02,0.05,0.5",
        ])
        setv(o, d, "ticks", ["200"])

    # ---------------- F07: aspects and modal filters ----------------
    def f07_canon(o, d):
        setv(o, d, "experiment.id", ["F07_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f07_disabled(o, d):
        f07_canon(o, d)
        setv(o, d, "experiment.id", ["F07_modal_disabled"])
        setv(o, d, "modal.enabled", ["false"])

    def f07_noinput(o, d):
        f07_canon(o, d)
        setv(o, d, "experiment.id", ["F07_no_aspect_inputs"])
        setv(o, d, "aspect", None)

    def f07_single(o, d):
        f07_canon(o, d)
        setv(o, d, "experiment.id", ["F07_single_aspect"])
        setv(o, d, "aspect", ["20,1,1,EXTRACTIVE,0.08"])
        setv(o, d, "input.range", None)

    # ---------------- F08: local and global tension ----------------
    def f08_canon(o, d):
        setv(o, d, "experiment.id", ["F08_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f08_zero(o, d):
        f08_canon(o, d)
        setv(o, d, "experiment.id", ["F08_zero_activity"])
        for key in ("input", "input.range", "input.series"):
            setv(o, d, key, None)

    def f08_single(o, d):
        f08_zero(o, d)
        setv(o, d, "experiment.id", ["F08_single_hotspot"])
        setv(o, d, "input.range", ["10,300,10,2,2,MINING_DIAMOND"])

    def f08_uniform(o, d):
        f08_zero(o, d)
        setv(o, d, "experiment.id", ["F08_uniform"])
        setv(o, d, "initial.default", ["0.3,0.2,0.1,0.1,0.5"])

    # ---------------- F11: equilibria and stability ----------------
    def f11_canon(o, d):
        setv(o, d, "experiment.id", ["F11_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f11_sustained(o, d):
        f11_canon(o, d)
        setv(o, d, "experiment.id", ["F11_sustained"])
        setv(o, d, "input.range", ["10,1990,20,1,1,MINING_STONE"])

    def f11_perturb(o, d):
        f11_canon(o, d)
        setv(o, d, "experiment.id", ["F11_perturbation"])
        setv(o, d, "initial.default", ["0.2001,0.20,0.05,0.10,0.5"])

    def f11_long(o, d):
        f11_canon(o, d)
        setv(o, d, "experiment.id", ["F11_long_relax"])
        setv(o, d, "ticks", ["24000"])

    def f11_long_sustained(o, d):
        f11_sustained(o, d)
        setv(o, d, "experiment.id", ["F11_long_sustained"])
        setv(o, d, "ticks", ["24000"])
        setv(o, d, "input.range", ["10,23990,20,1,1,MINING_STONE"])

    # ---------------- F12: bistability / hysteresis ----------------
    def f12_canon(o, d):
        setv(o, d, "experiment.id", ["F12_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    # Paired level schedules use CUSTOM impulses at a fixed cadence. Each level dwells 100 ticks.
    ASC = ["0.005", "0.010", "0.020", "0.040", "0.060", "0.080", "0.100", "0.120"]
    DESC = list(reversed(ASC))

    def paired(levels, name, init=None):
        def mutate(o, d):
            f12_canon(o, d)
            setv(o, d, "experiment.id", [name])
            for key in ("input", "input.range", "input.series"):
                setv(o, d, key, None)
            setv(o, d, "ticks", ["24000"])
            ranges = []
            start = 10
            for level in levels:
                ranges.append(f"{start},{start + 89},10,0,0,CUSTOM,{level}")
                start += 100
            # Matched common final condition: identical hold at 0.05 for 300 ticks.
            ranges.append(f"{start},{start + 290},10,0,0,CUSTOM,0.05")
            setv(o, d, "input.range", ranges)
            if init is not None:
                setv(o, d, "initial.default", [init])
        return mutate

    # ---------------- F13: relaxation and recovery ----------------
    def f13_canon(o, d):
        setv(o, d, "experiment.id", ["F13_canonical"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f13_neutral(o, d):
        f13_canon(o, d)
        setv(o, d, "experiment.id", ["F13_neutral_baseline"])
        setv(o, d, "initial.default", ["0.0,0.0,0.0,0.0,0.5"])

    def f13_input(o, d):
        f13_canon(o, d)
        setv(o, d, "experiment.id", ["F13_with_input"])
        setv(o, d, "input.range", ["10,1990,10,0,0,WALK"])

    def f13_long(o, d):
        f13_canon(o, d)
        setv(o, d, "experiment.id", ["F13_long_relax"])
        setv(o, d, "ticks", ["24000"])

    def f13_long_input(o, d):
        f13_input(o, d)
        setv(o, d, "experiment.id", ["F13_long_with_input"])
        setv(o, d, "ticks", ["24000"])
        setv(o, d, "input.range", ["10,23990,10,0,0,WALK"])

    # ---------------- F14: CLASS B parameter sensitivity ----------------
    def f14_base(o, d):
        setv(o, d, "experiment.id", ["F14_baseline_classA"])
        setv(o, d, "experiment.class", ["CLASS_A"])

    def f14_arm(o, d):
        setv(o, d, "experiment.id", ["F14_v2ActivationDecay_0.018"])
        setv(o, d, "experiment.class", ["CLASS_B"])

    return {
        "F01": [
            ("F01_canonical", "canonical specification; 3 replicates", f01_canon),
            ("F01_zero_input", "null zero-input control; 3 replicates", f01_zero),
            ("F01_spread_impulses", "same total mining input, non-clustered; 3 replicates", f01_spread),
            ("F01_stable_long", "sustained below-threshold mining and stable M/D; horizon 6000", f01_stable_long),
            ("F01_long_walk", "canonical walk input over 6000 ticks; reachability check", f01_long_walk),
            ("F01_recenter_only", "S displaced from neutral, zero input, 20-minute recenter fit", f01_recenter),
            ("F01_stable_gate", "sub-burst CUSTOM activity with elevated persistent state; build-gate reachability", f01_stable_gate),
        ],
        "F02": [
            ("F02_canonical", "canonical specification; 3 replicates", f02_canon),
            ("F02_zero_input", "null zero-input control; 3 replicates", f02_zero),
            ("F02_single_impulse_decay", "single impulse then clean decay; 3 replicates", f02_single),
            ("F02_clamp", "single CUSTOM impulse 10.0; mild non-clamp control", f02_clamp),
            ("F02_clamp_strong", "single CUSTOM impulse 100.0; actual clamp check", f02_clamp_strong),
            ("F02_unloaded_boundary", "persisted unloaded cell must not receive transport", f02_unloaded),
        ],
        "F03": [
            ("F03_canonical", "canonical specification; 3 replicates", f03_canon),
            ("F03_zero_input", "null zero-input control; 3 replicates", f03_zero),
            ("F03_initial_memory", "memory-only initial state, no activation; 3 replicates", f03_mem),
            ("F03_short_pulse", "single pulse below the sustained gate; 3 replicates", f03_short),
            ("F03_long_decay", "canonical schedule, 20-minute decay horizon", f03_long),
        ],
        "F04": [
            ("F04_canonical", "canonical specification; 3 replicates", f04_canon),
            ("F04_zero_input", "null erosion control from D=0.2; 3 replicates", f04_zero),
            ("F04_growth", "depth growth from D=0 under sustained input; 3 replicates", f04_growth),
            ("F04_erosion_long", "D=0.5, no input, 20-minute erosion horizon", f04_erosion),
            ("F04_saturation", "D=1.9 under sustained input; boundedness check", f04_sat),
        ],
        "F05": [
            ("F05_canonical", "canonical specification; 3 replicates", f05_canon),
            ("F05_zero_input", "uniform baseline null control; 3 replicates", f05_zero),
            ("F05_center_only", "centre mining only, no walk; 3 replicates", f05_center),
            ("F05_initial_center", "persistent B perturbation at the centre, no input; B is excluded from the regional target", f05_init),
            ("F05_persistent_center", "persistent M/D centre perturbation, blank baseline, no input; regional-pull test", f05_persistent),
        ],
        "F06": [
            ("F06_canonical", "canonical symmetric strip; 3 replicates", f06_canon),
            ("F06_zero_gradient", "uniform zero-gradient null control; 3 replicates", f06_zero),
            ("F06_asymmetric", "asymmetric gradient direction check; 3 replicates", f06_asym),
            ("F06_unloaded_boundary", "one persisted-unloaded end cell; 3 replicates", f06_unloaded),
            ("F06_absent_boundary", "same strip with the end cell absent; distinguishes absent from zero-state", f06_absent),
            ("F06_zero_neighbor", "same strip with a persisted-unloaded zero-state end cell; distinguishes absent from zero-state", f06_zero_neighbor),
        ],
        "F07": [
            ("F07_canonical", "canonical aspect schedule; 3 replicates", f07_canon),
            ("F07_modal_disabled", "modal-disabled null control; 3 replicates", f07_disabled),
            ("F07_no_aspect_inputs", "modal enabled, no aspect inputs; 3 replicates", f07_noinput),
            ("F07_single_aspect", "single EXTRACTIVE input only; 3 replicates", f07_single),
        ],
        "F08": [
            ("F08_canonical", "canonical hotspot and walk schedule; 3 replicates", f08_canon),
            ("F08_zero_activity", "uniform zero-activity null control; 3 replicates", f08_zero),
            ("F08_single_hotspot", "single centre hotspot only; 3 replicates", f08_single),
            ("F08_uniform", "spatially uniform nonzero state; 3 replicates", f08_uniform),
        ],
        "F11": [
            ("F11_canonical", "canonical zero-input relaxation; 3 replicates", f11_canon),
            ("F11_sustained", "constant sustained input; 3 replicates", f11_sustained),
            ("F11_perturbation", "small initial perturbation; 3 replicates", f11_perturb),
            ("F11_long_relax", "zero-input relaxation over 20 minutes", f11_long),
            ("F11_long_sustained", "sustained input over 20 minutes", f11_long_sustained),
        ],
        "F12": [
            ("F12_canonical", "canonical single-trajectory schedule; 3 replicates", f12_canon),
            ("F12_ascending_relax", "ascending levels, matched hold, 20-minute relaxation", paired(ASC, "F12_ascending_relax")),
            ("F12_descending_relax", "descending levels, matched hold, 20-minute relaxation", paired(DESC, "F12_descending_relax")),
            ("F12_ascending_altinit", "ascending levels from an elevated initial state", paired(ASC, "F12_ascending_altinit", "0.3,0.3,0.2,0.2,0.5")),
            ("F12_descending_altinit", "descending levels from the same elevated initial state", paired(DESC, "F12_descending_altinit", "0.3,0.3,0.2,0.2,0.5")),
        ],
        "F13": [
            ("F13_canonical", "canonical disturbed relaxation; 3 replicates", f13_canon),
            ("F13_neutral_baseline", "neutral null baseline; 3 replicates", f13_neutral),
            ("F13_with_input", "disturbed state under ongoing low-level input; 3 replicates", f13_input),
            ("F13_long_relax", "disturbed relaxation over 20 minutes", f13_long),
            ("F13_long_with_input", "ongoing input over 20 minutes", f13_long_input),
        ],
        "F14": [
            ("F14_baseline_classA", "production-default CLASS A baseline for F14 (not a CLASS A family result)", f14_base),
            ("F14_v2ActivationDecay_0.018", "CLASS B arm: v2ActivationDecay=0.018 (declared by F14)", f14_arm),
        ],
    }


def main():
    count = 0
    skipped = 0
    for family, arms in family_configs().items():
        for arm, note, mutate in arms:
            if emit(family, arm, note, mutate) is None:
                skipped += 1
            else:
                count += 1
    print(f"wrote {count} new configs under {OUT}; preserved {skipped} existing")


if __name__ == "__main__":
    main()
