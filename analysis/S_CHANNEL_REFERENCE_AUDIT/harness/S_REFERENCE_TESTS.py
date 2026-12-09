#!/usr/bin/env python3
"""
S_REFERENCE_TESTS.py
====================
Isolated, read-only reference harness for the UTD structural-resistance
variable S.

Purpose
-------
Reconstruct the intended S mechanism from the frozen production source and
exercise it under controlled input sequences WITHOUT modifying any production
Python or Java file.  Two independent models are embedded:

  * JavaRefModel  — a faithful single-cell transcription of the authoritative
                    Java production mechanism:
                      - com/utdmod/tension/FieldDerivative.java
                          computeUnified(...)          [A, M, D, B, S]
                          computeFieldErosion(...)     [coherence]
                          computeFieldOrganization(...)
                          computeMemoryFormation(...)
                      - com/utdmod/tension/SubstrateState.java
                          applyUnifiedFieldStep(...)   [timers, burst EWMA, ordering]
                          rampGate(...)
                      - com/utdmod/tension/ParameterSet.java  [constants]
                    Single cell => activationLaplacian = gradient = curvature = 0
                    and incomingTransport = 0, which is the exact value the
                    production formulas take for an isolated unit (no neighbours).

  * PyMarlModel   — a faithful transcription of the Python MARL environment
                    local integrator:
                      - simulation_lab/mathSim/utd_marl_env.py  _integrate_chunk(...)
                      - uses Params from simulation_lab/utd_substrate_sim.py (V0_PRODUCTION)

No production equation, coefficient, threshold, timer or gate is changed.  The
harness re-states them verbatim so that the two implementations can be compared
on identical inputs.

Outputs (written under analysis/S_CHANNEL_REFERENCE_AUDIT/results/):
  S_REFERENCE_RESULTS.json     machine-readable experiment outcomes
  S_REFERENCE_SUMMARY.md       readable summary
  trajectories/*.csv           per-step intermediate variables for key tests
  telemetry_reconstruction.json  Test G (existing live telemetry)

Run:  python3 S_REFERENCE_TESTS.py
"""

from __future__ import annotations

import csv
import json
import math
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
RESULTS = AUDIT / "results"
TRAJ = RESULTS / "trajectories"
RESULTS.mkdir(parents=True, exist_ok=True)
TRAJ.mkdir(parents=True, exist_ok=True)

TELEMETRY_ROOT = Path(
    "/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server/logs/utd_experiments"
)

DT = 0.25  # ParameterSet.INTEGRATION_DT_SECONDS


# ===========================================================================
# 1. Java production constants  (ParameterSet.java, current working tree)
# ===========================================================================
class JavaParams:
    # --- Integration ---
    dt = 0.25
    v2ClampMax = 4.0

    # --- A susceptibility / gain ---
    sResistanceRho = 0.60
    aspectSusceptibilityGain = 0.05

    # --- Memory ---
    memoryFormationGain = 0.02
    memoryMaximum = 2.0
    memoryFormationThreshold = 0.012          # 2026-12-03 D-1 correction
    memoryDiffusionGain = 0.002
    memoryDepthRetentionGain = 0.8
    memoryDecayRate = 0.0002
    memoryQualificationSeconds = 10.0
    memoryFormationRampSeconds = 5.0

    # --- Depth ---
    depthMaximum = 2.0
    depthCapacityFromMemory = 1.0
    v3FieldDepthGain = 0.005
    depthGrowthGain = 0.04
    depthErosionGain = 0.03
    v3FieldDepthDecay = 0.00002
    depthSelfDamping = 0.0001
    v3FieldDepthDiffusionGain = 0.0002
    depthLedgerActivationGain = 0.00020
    depthLedgerMemoryGain = 0.00005
    depthLedgerFlowGain = 0.00010
    depthLedgerOrganizationGain = 0.0020
    depthLedgerBaselineGain = 0.00005
    depthLedgerAspectGain = 0.00008
    depthLedgerExtentGain = 1.5e-4
    extentK = 10000.0
    activationExposureTauSeconds = 30.0
    flowExposureTauSeconds = 20.0

    # --- Baseline ---
    baselineLocalDriveGain = 0.02
    baselineLocalActivationWeight = 0.25
    baselineLocalMemoryWeight = 0.45
    baselineLocalDepthWeight = 0.30
    baselineRegionalPullRate = 0.002
    baselineSelfDamping = 0.01
    v2BaselineRelaxation = 0.0005

    # --- S (structural resistance) ---
    sNeutral = 0.5
    sBuildGain = 0.0015
    sImpulseGain = 12.0
    sImpulseThreshold = 0.060
    sBurstGain = 1.5
    sBurstRateThreshold = 0.04
    sBurstEwmaTauSeconds = 5.0
    sRecenterRate = 1.0 / (6.0 * 3600.0 / 0.25)  # ~6h game time
    sStabilityQualificationSeconds = 120.0
    sStabilityRampSeconds = 180.0
    sStableActivationMin = 0.08
    sStableActivationMax = 1.0
    sStableMemoryMin = 0.03
    sStableDepthMin = 0.05

    # --- AWE-3 ecological S (disabled by default) ---
    ecologicalSEnabled = False

    # --- Spatial (single cell => these act on zero laplacians) ---
    v3DepthTransportGain = 0.20
    transportGain = 0.08
    v2TransportGain = 0.08


J = JavaParams()


# ===========================================================================
# 2. Java reference model  (single cell)
# ===========================================================================
def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def ramp_gate(timer_s: float, qualify_s: float, ramp_s: float) -> float:
    """SubstrateState.rampGate — verbatim."""
    if timer_s < qualify_s:
        return 0.0
    return min(1.0, (timer_s - qualify_s) / max(1e-6, ramp_s))


@dataclass
class State:
    A: float = 0.0
    M: float = 0.0
    D: float = 0.0
    B: float = 0.0
    S: float = 0.5           # Java: field-contract neutral
    mem_timer: float = 0.0
    stab_timer: float = 0.0
    burst: float = 0.0
    act_exp: float = 0.0
    flow_exp: float = 0.0
    extent: float = 0.0


def java_step(s: State, external: float, regional_target: float = 0.0) -> Tuple[State, dict]:
    """One Java integration step, single cell (isolated unit).  Returns (new, diag)."""
    p = J
    prevA, prevM, prevD, prevB, prevS = s.A, s.M, s.D, s.B, s.S

    impulse = max(0.0, external)
    alpha = min(1.0, p.dt / max(1e-6, p.sBurstEwmaTauSeconds))
    burst = s.burst + (impulse - s.burst) * alpha

    alphaA = min(1.0, p.dt / max(1e-6, p.activationExposureTauSeconds))
    act_exp = s.act_exp + (prevA - s.act_exp) * alphaA
    abs_flow = 0.0
    alphaF = min(1.0, p.dt / max(1e-6, p.flowExposureTauSeconds))
    flow_exp = s.flow_exp + (abs_flow - s.flow_exp) * alphaF

    # Memory qualification (uses pre-step A)
    if prevA >= p.memoryFormationThreshold:
        mem_timer = s.mem_timer + p.dt
    else:
        mem_timer = 0.0
    memory_gate = ramp_gate(mem_timer, p.memoryQualificationSeconds, p.memoryFormationRampSeconds)

    # Stability qualification (uses pre-step A/M/D and updated burst)
    stable = (
        prevA >= p.sStableActivationMin
        and prevA <= p.sStableActivationMax
        and prevM >= p.sStableMemoryMin
        and prevD >= p.sStableDepthMin
        and burst < p.sBurstRateThreshold
    )
    stab_timer = s.stab_timer + p.dt if stable else 0.0
    stability_gate = ramp_gate(stab_timer, p.sStabilityQualificationSeconds, p.sStabilityRampSeconds)

    # Coherence gate: single cell => no neighbours => disorder = 0
    disorder = 0.0
    coherence_gate = 1.0 / (1.0 + disorder)

    # ---- A ----
    effective_external = external * (1.0 - p.sResistanceRho * prevS)
    mS = prevM / (1.0 + prevM)
    dS_ = prevD / (1.0 + prevD)
    bS = prevB / (1.0 + prevB)
    aspect_gate = 0.0
    susceptibility = (
        0.15 + 0.35 * mS + 0.20 * dS_ + 0.20 * bS + p.aspectSusceptibilityGain * aspect_gate
    )
    input_drive = effective_external * susceptibility
    transport_drive = 0.0  # isolated unit
    response_gain = 0.70 + 0.20 * mS + 0.15 * dS_
    dissipation = (0.015 + 0.025 * mS + 0.020 * dS_) * prevA + 0.04 * prevA * prevA
    dA = response_gain * input_drive + 0.75 * transport_drive - dissipation

    # ---- M ----
    activation_drive = max(0.0, prevA - p.memoryFormationThreshold)
    if activation_drive > 0.0:
        depth_mod_m = 1.0 + p.memoryDepthRetentionGain * min(1.0, prevD / (1.0 + prevD))
        norm_drive = activation_drive / (1.0 + activation_drive)
        formation_base = p.memoryFormationGain * norm_drive * depth_mod_m
    else:
        formation_base = 0.0
    peak_strength = 0.0  # laplacian 0
    formation = formation_base * (0.30 + 0.70 * peak_strength) * memory_gate
    saturation = (1.0 - prevM / max(1e-6, p.memoryMaximum)) * formation
    activity_ff = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, prevA)))
    decay_shape = 0.3 + 0.7 * (1.0 - (prevM / max(1e-6, p.memoryMaximum)) ** 2)
    retention = 1.0 / (1.0 + p.memoryDepthRetentionGain * max(0.0, prevD))
    forgetting = -0.4 * (p.memoryDecayRate * retention) * prevM * activity_ff * decay_shape
    dM = saturation + forgetting

    # ---- D (Java ledger form) ----
    organization = 0.75  # computeFieldOrganization for an isolated unit
    erosion = 0.0
    act_gate = prevA / (1.0 + prevA)
    mem_gate = prevM / (1.0 + prevM)
    dynamic_dmax = p.depthMaximum + p.depthCapacityFromMemory * mem_gate
    growth_factor = max(0.0, 1.0 - prevD / max(1e-6, dynamic_dmax))
    baseline_persistence = 0.2 * act_gate + 0.8 * mem_gate
    a_exp_sat = act_exp / (1.0 + act_exp)
    flow_norm = flow_exp / (flow_exp + 0.002)
    flow_sat = flow_norm / (1.0 + flow_norm)
    aspect_sat = 0.0
    ledger = (
        p.depthLedgerActivationGain * a_exp_sat
        + p.depthLedgerMemoryGain * mem_gate
        + p.depthLedgerFlowGain * flow_sat
        + p.depthLedgerAspectGain * aspect_sat
        + p.depthLedgerExtentGain * s.extent
        + p.depthLedgerOrganizationGain * organization * act_gate
        + p.depthLedgerBaselineGain
        * (regional_target / (1.0 + regional_target))
        * baseline_persistence
    )
    depth_decay = (
        p.v3FieldDepthDecay * prevD
        + p.depthSelfDamping * prevD
        + p.depthErosionGain * erosion * (prevD / (0.25 + prevD))
    )
    depth_diffusion = 0.0
    dD = ledger * growth_factor - depth_decay + depth_diffusion

    # ---- B ----
    local_drive = p.baselineLocalDriveGain * (
        p.baselineLocalActivationWeight * (prevA / (1.0 + prevA))
        + p.baselineLocalMemoryWeight * (prevM / (1.0 + prevM))
        + p.baselineLocalDepthWeight * (prevD / (1.0 + prevD))
    )
    regional_pull = (regional_target - prevB) * p.baselineRegionalPullRate
    decay_b = -p.v2BaselineRelaxation * prevB - p.baselineSelfDamping * prevB
    dB = local_drive + regional_pull + decay_b

    # ---- S ----
    organisation = min(prevM / (1.0 + prevM), prevD / (1.0 + prevD))
    impulse_excess = max(0.0, impulse - p.sImpulseThreshold)
    impulse_loss = p.sImpulseGain * impulse_excess * impulse_excess
    burst_excess = max(0.0, burst - p.sBurstRateThreshold)
    rate_loss = p.sBurstGain * burst_excess * burst_excess
    organization_build = (
        p.sBuildGain * organisation * stability_gate * coherence_gate * (1.0 - prevS)
    )
    recenter = -(prevS - p.sNeutral) * p.sRecenterRate
    dS = organization_build + recenter - impulse_loss - rate_loss

    ns = State(
        A=clamp(prevA + dA, 0.0, p.v2ClampMax),
        M=clamp(prevM + dM, 0.0, p.v2ClampMax),
        D=clamp(prevD + dD, 0.0, p.v2ClampMax),
        B=clamp(prevB + dB, 0.0, p.v2ClampMax),
        S=clamp(prevS + dS, 0.0, 1.0),
        mem_timer=mem_timer,
        stab_timer=stab_timer,
        burst=burst,
        act_exp=act_exp,
        flow_exp=flow_exp,
        extent=s.extent,
    )
    diag = dict(
        external=external,
        impulse=impulse,
        burst=burst,
        stable=1 if stable else 0,
        stability_gate=stability_gate,
        coherence_gate=coherence_gate,
        memory_gate=memory_gate,
        mem_timer=mem_timer,
        stab_timer=stab_timer,
        organisation=organisation,
        organization_build=organization_build,
        recenter=recenter,
        impulse_loss=impulse_loss,
        rate_loss=rate_loss,
        dS=dS,
        dA=dA,
        dM=dM,
        dD=dD,
        dB=dB,
        effective_external=effective_external,
    )
    return ns, diag


# ===========================================================================
# 3. Python MARL environment model  (utd_marl_env.py#_integrate_chunk, single cell)
# ===========================================================================
class PyParams:
    # Params from utd_substrate_sim.py (V0_PRODUCTION) — differs from Java in some values
    memoryFormationGain = 0.02
    memoryFormationThreshold = 0.02           # NOTE: 0.02 here vs Java 0.012
    memoryMaximum = 2.0
    memoryDecayRate = 0.0002
    memoryDepthRetentionGain = 0.8
    memoryDiffusionGain = 0.002
    depthMaximum = 2.0
    depthCapacityFromMemory = 1.0
    depthGrowthGain = 0.04
    depthErosionGain = 0.03
    depthDecay = 0.00002                      # utd_substrate_sim depthDecay
    depthSelfDamping = 0.0001
    v3FieldDepthGain = 0.005
    v3FieldDepthEffectK = 0.1
    baselineRelaxation = 0.0005
    baselineResting = 0.02
    clampMax = 4.0
    transportGain = 0.08
    v3DepthTransportGain = 0.20
    sResistanceRho = 0.60
    sBuildGain = 0.0015
    sImpulseThreshold = 0.060
    sImpulseGain = 12.0
    sBurstGain = 1.5
    sBurstRateThreshold = 0.04
    sRecenterRate = 1.0 / (6.0 * 3600.0 / 0.25)
    sNeutral = 0.5
    # sustained gates present in the updated Python env
    memoryQualificationSeconds = 10.0
    memoryFormationRampSeconds = 5.0
    sStabilityQualificationSeconds = 120.0
    sStabilityRampSeconds = 180.0
    sStableActivationMin = 0.08
    sStableActivationMax = 1.0
    sStableMemoryMin = 0.03
    sStableDepthMin = 0.05
    sBurstEwmaTauSeconds = 5.0
    variant = "V0_PRODUCTION"


P = PyParams()


def py_step(s: State, external: float) -> Tuple[State, dict]:
    """Faithful transcription of utd_marl_env._integrate_chunk for an isolated cell."""
    p = P
    dt = DT
    A, M, D, Bc, S = s.A, s.M, s.D, s.B, s.S
    lapA = 0.0
    lapM = 0.0
    disorder = 0.0
    coherence_gate = 1.0 / (1.0 + disorder)

    impulse = max(0.0, external)
    alpha = min(1.0, dt / max(1e-6, p.sBurstEwmaTauSeconds))
    burst = s.burst + (impulse - s.burst) * alpha

    mem_timer = (s.mem_timer + dt) if A >= p.memoryFormationThreshold else 0.0
    memory_gate = ramp_gate(mem_timer, p.memoryQualificationSeconds, p.memoryFormationRampSeconds)

    stable = (
        p.sStableActivationMin <= A <= p.sStableActivationMax
        and M >= p.sStableMemoryMin
        and D >= p.sStableDepthMin
        and burst < p.sBurstRateThreshold
    )
    stab_timer = (s.stab_timer + dt) if stable else 0.0
    stability_gate = ramp_gate(stab_timer, p.sStabilityQualificationSeconds, p.sStabilityRampSeconds)

    eff_ext = ext_of(external, S, p)
    mS = M / (1.0 + M)
    dS_ = D / (1.0 + D)
    bS = Bc / (1.0 + Bc)
    susceptibility = 0.15 + 0.35 * mS + 0.20 * dS_ + 0.20 * bS
    input_drive = eff_ext * susceptibility
    transport_drive = 0.0
    response_gain = 0.70 + 0.20 * mS + 0.15 * dS_
    dissipation = (0.015 + 0.025 * mS + 0.020 * dS_) * A + 0.04 * A * A
    dA = response_gain * input_drive + 0.75 * transport_drive - dissipation

    activation_drive = max(0.0, A - p.memoryFormationThreshold)
    if activation_drive > 0.0:
        depth_mod_m = 1.0 + p.memoryDepthRetentionGain * min(1.0, D / (1.0 + D))
        norm_drive = activation_drive / (1.0 + activation_drive)
        formation_base = p.memoryFormationGain * norm_drive * depth_mod_m
    else:
        formation_base = 0.0
    peak_strength = 0.0
    formation = formation_base * (0.30 + 0.70 * peak_strength) * memory_gate
    saturation = (1.0 - M / max(1e-9, p.memoryMaximum)) * formation
    activity_ff = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
    decay_shape = 0.3 + 0.7 * (1.0 - (M / max(1e-9, p.memoryMaximum)) ** 2)
    retention = 1.0 / (1.0 + p.memoryDepthRetentionGain * max(0.0, D))
    forgetting = -0.4 * (p.memoryDecayRate * retention) * M * activity_ff * decay_shape
    dM = saturation + forgetting

    act_gate = A / (1.0 + A)
    mem_gate = M / (1.0 + M)
    dyn_dmax = p.depthMaximum + p.depthCapacityFromMemory * mem_gate
    growth_f = max(0.0, 1.0 - D / max(1e-9, dyn_dmax))
    organization = 0.75
    depth_growth = organization * act_gate * (p.v3FieldDepthGain + p.depthGrowthGain) * growth_f
    base_pers = 0.2 * act_gate + 0.8 * mem_gate
    coupling_d = (
        0.04 * act_gate * growth_f
        + 0.02 * mem_gate * act_gate * growth_f
        - p.depthSelfDamping * D
        + 0.01 * bS * base_pers * growth_f
    )
    dD = coupling_d + depth_growth - p.depthDecay * D

    coupling_in = 0.05 * act_gate + 0.02 * mS + 0.01 * dS_
    if p.variant == "V0_PRODUCTION":
        resting_org_gate = min(1.0, (mS + dS_) * 0.5)
        resting_recovery = p.baselineResting * (1.0 - Bc) * resting_org_gate
    else:
        resting_recovery = 0.0
    dB = coupling_in - 0.03 * Bc - p.baselineRelaxation * Bc + resting_recovery

    organisation = min(mS, dS_)
    impulse_excess = max(0.0, impulse - p.sImpulseThreshold)
    impulse_loss = p.sImpulseGain * impulse_excess * impulse_excess
    burst_excess = max(0.0, burst - p.sBurstRateThreshold)
    rate_loss = p.sBurstGain * burst_excess * burst_excess
    organization_build = (
        p.sBuildGain * organisation * stability_gate * coherence_gate * (1.0 - S)
    )
    recenter = -(S - p.sNeutral) * p.sRecenterRate
    dS = organization_build + recenter - impulse_loss - rate_loss

    ns = State(
        A=clamp(A + dA, 0.0, p.clampMax),
        M=clamp(M + dM, 0.0, p.clampMax),
        D=clamp(D + dD, 0.0, p.clampMax),
        B=clamp(Bc + dB, 0.0, p.clampMax),
        S=clamp(S + dS, 0.0, 1.0),
        mem_timer=mem_timer,
        stab_timer=stab_timer,
        burst=burst,
    )
    diag = dict(
        external=external, impulse=impulse, burst=burst, stable=1 if stable else 0,
        stability_gate=stability_gate, coherence_gate=coherence_gate,
        memory_gate=memory_gate, mem_timer=mem_timer, stab_timer=stab_timer,
        organisation=organisation, organization_build=organization_build,
        recenter=recenter, impulse_loss=impulse_loss, rate_loss=rate_loss,
        dS=dS, dA=dA, dM=dM, dD=dD, dB=dB, effective_external=eff_ext,
    )
    return ns, diag


def ext_of(external: float, S: float, p) -> float:
    return external * (1.0 - p.sResistanceRho * S)


# ===========================================================================
# 4. Experiment driver
# ===========================================================================
def run(model: Callable[[State, float], Tuple[State, dict]],
        inputs: List[float],
        init: Optional[State] = None,
        regional_target: float = 0.0,
        collect: bool = True) -> Tuple[List[dict], State]:
    s = init if init is not None else State()
    rows: List[dict] = []
    for t, ext in enumerate(inputs):
        if regional_target is not None and regional_target != 0.0:
            s, d = model(s, ext)  # single-cell models ignore regional target
        else:
            s, d = model(s, ext)
        if collect:
            r = dict(t=t)
            r.update(asdict(s))
            r.update(d)
            rows.append(r)
    return rows, s


def first_tick(rows: List[dict], pred: Callable[[dict], bool]) -> Optional[int]:
    for r in rows:
        if pred(r):
            return r["t"]
    return None


def write_csv(name: str, rows: List[dict]) -> str:
    path = TRAJ / name
    if not rows:
        return str(path)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return str(path)


# ===========================================================================
# 5. Controlled experiments A–H
# ===========================================================================
def experiment_A() -> dict:
    """Neutral stability: S at neutral, no perturbation."""
    inputs = [0.0] * 2000
    rows, s = run(java_step, inputs)
    S_vals = [r["S"] for r in rows]
    return {
        "name": "A_neutral_stability",
        "model": "JavaRef",
        "n_steps": len(inputs),
        "S_initial": 0.5,
        "S_final": s.S,
        "S_min": min(S_vals),
        "S_max": max(S_vals),
        "max_abs_dev_from_neutral": max(abs(v - 0.5) for v in S_vals),
        "verdict": "PASS" if max(abs(v - 0.5) for v in S_vals) < 1e-9 else "DEVIATES",
    }


def find_qualifying_constant_input(lo=0.0, hi=0.20, tol=1e-4) -> dict:
    """Search a constant per-step input whose steady state satisfies the Java stable
    predicate (A in [0.08,1], M>=0.03, D>=0.05, burst<0.04).  Read-only search."""
    best = None
    for i in range(0, 401):
        ext = lo + (hi - lo) * i / 400.0
        s = State()
        stable_ever = False
        for _ in range(4000):
            s, d = java_step(s, ext)
            if d["stable"]:
                stable_ever = True
        if stable_ever:
            best = {"ext": ext, "A": s.A, "M": s.M, "D": s.D, "burst": s.burst}
            break
    return best


def experiment_B(ext: float) -> dict:
    """Sustained qualifying activation at constant input ext."""
    inputs = [ext] * 9000
    rows, s = run(java_step, inputs)
    t_qual = first_tick(rows, lambda r: r["stable"] == 1)
    t_gate_pos = first_tick(rows, lambda r: r["stability_gate"] > 0.0)
    t_gate_full = first_tick(rows, lambda r: r["stability_gate"] >= 1.0)
    t_S_rise = first_tick(rows, lambda r: r["S"] > 0.5 + 1e-6)
    # rate of S accumulation and max S
    S_vals = [r["S"] for r in rows]
    write_csv("B_sustained.csv", rows)
    return {
        "name": "B_sustained_qualifying_activation",
        "model": "JavaRef",
        "input_per_step": ext,
        "n_steps": len(inputs),
        "seconds": len(inputs) * DT,
        "first_stable_tick": t_qual,
        "first_gate_positive_tick": t_gate_pos,
        "first_gate_full_tick": t_gate_full,
        "first_S_above_neutral_tick": t_S_rise,
        "A_steady": s.A, "M_steady": s.M, "D_steady": s.D, "B_steady": s.B,
        "burst_steady": s.burst,
        "S_max": max(S_vals), "S_final": s.S,
        "verdict": "S FORMED" if max(S_vals) > 0.5 + 1e-6 else "S INERT",
    }


def experiment_C() -> dict:
    """Intermittent activation alternating high/low; observe timer behaviour."""
    inputs = ([0.05] * 100 + [0.0] * 100) * 40
    rows, s = run(java_step, inputs)
    # does stability timer reset during the low phase?
    resets = 0
    for a, b in zip(rows, rows[1:]):
        if a["stab_timer"] > 0 and b["stab_timer"] == 0:
            resets += 1
    write_csv("C_intermittent.csv", rows)
    return {
        "name": "C_intermittent_activation",
        "model": "JavaRef",
        "pattern": "[0.05 x100, 0.0 x100] x40",
        "n_steps": len(inputs),
        "stability_timer_resets": resets,
        "max_stab_timer_s": max(r["stab_timer"] for r in rows),
        "max_stability_gate": max(r["stability_gate"] for r in rows),
        "max_S": max(r["S"] for r in rows),
        "S_final": s.S,
        "verdict": "S FORMED" if max(r["S"] for r in rows) > 0.5 + 1e-6 else "S INERT",
    }


def experiment_D(ext: float = 0.25) -> dict:
    """Excessive burst: high sustained input; separate gate / burst / coherence / build effects."""
    inputs = [ext] * 4000
    rows, s = run(java_step, inputs)
    write_csv("D_excessive_burst.csv", rows)
    return {
        "name": "D_excessive_burst",
        "model": "JavaRef",
        "input_per_step": ext,
        "n_steps": len(inputs),
        "A_steady": s.A, "M_steady": s.M, "D_steady": s.D,
        "burst_steady": s.burst,
        "burst_above_threshold": s.burst >= J.sBurstRateThreshold,
        "stable_fraction": sum(r["stable"] for r in rows) / len(rows),
        "max_stability_gate": max(r["stability_gate"] for r in rows),
        "max_organization_build": max(r["organization_build"] for r in rows),
        "max_rate_loss": max(r["rate_loss"] for r in rows),
        "max_impulse_loss": max(r["impulse_loss"] for r in rows),
        "S_max": max(r["S"] for r in rows), "S_final": s.S,
        "verdict": ("S SUPPRESSED BY BURST" if max(r["S"] for r in rows) <= 0.5 + 1e-6
                    else "S FORMED"),
    }


def experiment_E(ext: float = 0.05) -> dict:
    """Accumulate M,D under qualifying conditions, then remove activation."""
    warm = [ext] * 4000
    s = State()
    for e in warm:
        s, _ = java_step(s, e)
    s_warm = State(**asdict(s))
    cool = [0.0] * 6000
    rows, s2 = run(java_step, cool, init=s)
    write_csv("E_mem_depth_then_inactivity.csv", rows)
    t_reset = first_tick(rows, lambda r: r["stab_timer"] == 0.0)
    return {
        "name": "E_mem_depth_then_inactivity",
        "model": "JavaRef",
        "warm_input": ext, "warm_steps": len(warm),
        "A_after_warm": s_warm.A, "M_after_warm": s_warm.M, "D_after_warm": s_warm.D,
        "S_after_warm": s_warm.S, "stab_timer_after_warm": s_warm.stab_timer,
        "first_timer_reset_tick_in_cool": t_reset,
        "M_final": s2.M, "D_final": s2.D,
        "S_final": s2.S, "S_max_in_cool": max(r["S"] for r in rows),
        "verdict": ("M/D alone do not raise S without the stability gate"
                    if max(r["S"] for r in rows) <= s_warm.S + 1e-6 else "S CONTINUED"),
    }


def experiment_F() -> dict:
    """Recovery from a disturbed state: S high, then no input."""
    start = State(S=1.0, A=0.0, M=0.0, D=0.0, B=0.0)
    inputs = [0.0] * 4000
    rows, s = run(java_step, inputs, init=start)
    # recenter is exponential with rate sRecenterRate; predict gap closure
    gap0 = 1.0 - 0.5
    gapF = s.S - 0.5
    return {
        "name": "F_recovery",
        "model": "JavaRef",
        "S_initial": 1.0,
        "S_final": s.S,
        "gap_remaining": gapF,
        "fraction_gap_closed": 1.0 - gapF / gap0,
        "expected_gap_after_n_per_step": gap0 * (1 - J.sRecenterRate) ** len(inputs),
        "verdict": "PASS (matches documented exponential recenter)"
        if abs(gapF - gap0 * (1 - J.sRecenterRate) ** len(inputs)) < 1e-9 else "DEVIATES",
    }


def experiment_H() -> dict:
    """Boundary conditions: evaluate the stable predicate and gate near thresholds."""
    cases = []
    # A boundary at 0.08
    for A in [0.079, 0.08, 0.081]:
        for (M, D, burst) in [(0.03, 0.05, 0.0), (0.0, 0.0, 0.0)]:
            stable = (J.sStableActivationMin <= A <= J.sStableActivationMax
                      and M >= J.sStableMemoryMin and D >= J.sStableDepthMin
                      and burst < J.sBurstRateThreshold)
            cases.append({"field": "A", "A": A, "M": M, "D": D, "burst": burst, "stable": stable})
    for M in [0.029, 0.03, 0.031]:
        stable = (0.1 >= J.sStableActivationMin and M >= J.sStableMemoryMin
                  and 0.05 >= J.sStableDepthMin and 0.0 < J.sBurstRateThreshold)
        cases.append({"field": "M", "A": 0.1, "M": M, "D": 0.05, "burst": 0.0, "stable": stable})
    for D in [0.049, 0.05, 0.051]:
        stable = (0.1 >= J.sStableActivationMin and 0.03 >= J.sStableMemoryMin
                  and D >= J.sStableDepthMin and 0.0 < J.sBurstRateThreshold)
        cases.append({"field": "D", "A": 0.1, "M": 0.03, "D": D, "burst": 0.0, "stable": stable})
    for burst in [0.039, 0.04, 0.041]:
        stable = (0.1 >= J.sStableActivationMin and 0.03 >= J.sStableMemoryMin
                  and 0.05 >= J.sStableDepthMin and burst < J.sBurstRateThreshold)
        cases.append({"field": "burst", "A": 0.1, "M": 0.03, "D": 0.05, "burst": burst, "stable": stable})
    # ramp gate boundaries
    ramp_cases = []
    for t in [119.75, 120.0, 120.25, 299.75, 300.0, 300.25]:
        ramp_cases.append({"timer_s": t, "gate": ramp_gate(t, 120.0, 180.0)})
    return {
        "name": "H_boundary_conditions",
        "model": "JavaRef",
        "predicate_cases": cases,
        "ramp_gate_cases": ramp_cases,
        "notes": [
            "A window is inclusive [0.08, 1.0]; below 0.08 -> unstable.",
            "M>=0.03, D>=0.05 inclusive; burst<0.04 strict (0.04 itself fails).",
            "rampGate: 0 until timer>=qualify; then linear ramp to 1.0 at qualify+ramp.",
        ],
    }


# ===========================================================================
# 6. Test G — existing telemetry reconstruction (read-only)
# ===========================================================================
def experiment_G() -> dict:
    out = {
        "name": "G_telemetry_reconstruction",
        "source_root": str(TELEMETRY_ROOT),
        "runs": [],
        "missing_variables": [],
        "note": (
            "substrate_snapshot records A/M/D/B/S/burst_ewma/both timers/external_input "
            "for registered chunks every 20 ticks.  The Java stable predicate is "
            "re-evaluated offline from recorded values (no regeneration of telemetry)."
        ),
    }
    if not TELEMETRY_ROOT.exists():
        out["error"] = "telemetry root not found"
        return out

    runs = sorted([d for d in TELEMETRY_ROOT.iterdir() if d.is_dir()])
    agg_total = 0
    for rd in runs:
        f = rd / "experiment.jsonl"
        if not f.exists():
            continue
        snaps = []
        run_start = None
        activity = {}
        with open(f) as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                ev = r.get("event")
                if ev == "run_start":
                    run_start = {
                        "git_commit": r.get("git_commit"),
                        "world_seed": r.get("world_seed"),
                        "jar_sha256": (r.get("provenance", {})
                                       .get("executable", {}).get("running_jar_sha256")),
                        "build_id": (r.get("provenance", {}).get("source", {}).get("build_id")),
                        "git_dirty": (r.get("provenance", {}).get("source", {}).get("git_dirty_tree")),
                        "class_fingerprint_comparison": r.get("provenance", {})
                            .get("class_fingerprint_comparison"),
                        "provenance_complete": r.get("provenance", {}).get("provenance_complete"),
                    }
                    cfg = r.get("configuration", {})
                    activity["config_memory_threshold_present"] = (
                        "memoryFormationThreshold" in cfg
                    )
                elif ev == "substrate_snapshot":
                    snaps.append(r)
                elif ev == "player_action" or ev == "action":
                    key = r.get("action") or r.get("type")
                    activity[key] = activity.get(key, 0) + 1

        n = len(snaps)
        agg_total += n
        if n == 0:
            out["runs"].append({"run_id": rd.name, "snapshots": 0, "run_start": run_start})
            continue

        A = [x.get("activation", 0.0) for x in snaps]
        M = [x.get("memory", 0.0) for x in snaps]
        D = [x.get("field_depth", 0.0) for x in snaps]
        S = [x.get("structural_resistance", 0.5) for x in snaps]
        burst = [x.get("burst_ewma", 0.0) for x in snaps]
        stab_t = [x.get("stability_timer_seconds", 0.0) for x in snaps]
        mem_t = [x.get("memory_timer_seconds", 0.0) for x in snaps]
        ext = [x.get("external_input", 0.0) for x in snaps]

        def frac(pred):
            return sum(1 for x in snaps if pred(x)) / n

        stable_frac = frac(lambda x: (
            J.sStableActivationMin <= x.get("activation", 0.0) <= J.sStableActivationMax
            and x.get("memory", 0.0) >= J.sStableMemoryMin
            and x.get("field_depth", 0.0) >= J.sStableDepthMin
            and x.get("burst_ewma", 0.0) < J.sBurstRateThreshold
        ))
        out["runs"].append({
            "run_id": rd.name,
            "snapshots": n,
            "run_start": run_start,
            "A_max": max(A), "A_mean": sum(A) / n,
            "M_max": max(M), "D_max": max(D),
            "S_min": min(S), "S_max": max(S),
            "burst_max": max(burst), "ext_max": max(ext),
            "stab_timer_max": max(stab_t), "mem_timer_max": max(mem_t),
            "stab_timer_ever_positive": any(t > 0 for t in stab_t),
            "frac_A_ge_0p08": frac(lambda x: x.get("activation", 0.0) >= 0.08),
            "frac_M_ge_0p03": frac(lambda x: x.get("memory", 0.0) >= 0.03),
            "frac_D_ge_0p05": frac(lambda x: x.get("field_depth", 0.0) >= 0.05),
            "frac_burst_lt_0p04": frac(lambda x: x.get("burst_ewma", 0.0) < 0.04),
            "frac_all_four_stable": stable_frac,
            "S_ever_above_neutral": any(v > 0.5 + 1e-9 for v in S),
            "S_exactly_neutral_all": all(abs(v - 0.5) < 1e-12 for v in S),
        })
    out["aggregate_snapshots"] = agg_total
    # Identify which condition is binding: computed vs recorded
    out["missing_variables"] = [
        "discrete impulse per chunk between snapshots (external_input is sampled only every 20 ticks "
        "and is 0 at most sample points; the true per-integration-step impulse is not recorded)",
        "coherence gate / disorder (derived transiently; not serialised in substrate_snapshot)",
        "stability_gate value (derived transiently; only the raw timer is serialised)",
    ]
    return out


# ===========================================================================
# 7. Java vs Python parity on identical controlled inputs
# ===========================================================================
def parity_check() -> dict:
    ext = 0.05
    inputs = [ext] * 3000
    jrows, js = run(java_step, inputs)
    prows, ps = run(py_step, inputs)
    diffs = {}
    for k in ["A", "M", "D", "B", "S", "burst", "stab_timer"]:
        jv = [r[k] for r in jrows]
        pv = [r[k] for r in prows]
        diffs[k] = {
            "java_final": jv[-1], "python_final": pv[-1],
            "abs_diff_final": abs(jv[-1] - pv[-1]),
            "max_abs_diff": max(abs(a - b) for a, b in zip(jv, pv)),
        }
    return {
        "name": "parity_java_vs_python_constant_input",
        "input_per_step": ext, "n_steps": len(inputs),
        "per_variable": diffs,
        "java_memory_threshold": J.memoryFormationThreshold,
        "python_memory_threshold": P.memoryFormationThreshold,
        "keys_constants_differing": {
            "memoryFormationThreshold": [J.memoryFormationThreshold, P.memoryFormationThreshold],
            "D_equation": ["Java depth ledger", "Python legacy coupling_d"],
        },
    }


# ===========================================================================
# 8. main
# ===========================================================================
def main() -> None:
    results: Dict[str, object] = {}
    results["A"] = experiment_A()

    qual = find_qualifying_constant_input()
    results["B_search_qualifying_input"] = qual
    B_ext = qual["ext"] if qual else 0.035
    results["B"] = experiment_B(B_ext)

    results["C"] = experiment_C()
    results["D"] = experiment_D()
    results["E"] = experiment_E()
    results["F"] = experiment_F()
    results["H"] = experiment_H()
    results["G"] = experiment_G()
    results["parity"] = parity_check()

    with open(RESULTS / "S_REFERENCE_RESULTS.json", "w") as f:
        json.dump(results, f, indent=2, default=str)

    # readable summary
    lines = ["# S Reference Harness — Results Summary", ""]
    lines.append(f"Java memoryFormationThreshold = {J.memoryFormationThreshold}; "
                 f"Python MARL = {P.memoryFormationThreshold}")
    lines.append("")
    for key in ["A", "B", "B_search_qualifying_input", "C", "D", "E", "F", "H"]:
        lines.append(f"## {key}")
        lines.append("```json")
        lines.append(json.dumps(results[key], indent=2, default=str))
        lines.append("```")
        lines.append("")
    lines.append("## G (telemetry)")
    lines.append("```json")
    lines.append(json.dumps(results["G"], indent=2, default=str))
    lines.append("```")
    lines.append("")
    lines.append("## parity")
    lines.append("```json")
    lines.append(json.dumps(results["parity"], indent=2, default=str))
    lines.append("```")
    with open(RESULTS / "S_REFERENCE_SUMMARY.md", "w") as f:
        f.write("\n".join(lines))

    print("=== S REFERENCE HARNESS COMPLETE ===")
    print(f"A: {results['A']['verdict']}")
    print(f"B qualifying input: {J and qual}")
    print(f"B: {results['B']['verdict']}  S_max={results['B']['S_max']:.6f}  "
          f"first_stable_tick={results['B']['first_stable_tick']}")
    print(f"C: {results['C']['verdict']}  S_max={results['C']['max_S']:.6f}")
    print(f"D: {results['D']['verdict']}  burst={results['D']['burst_steady']:.4f}  "
          f"S_max={results['D']['S_max']:.6f}")
    print(f"E: {results['E']['verdict']}")
    print(f"F: {results['F']['verdict']}")
    print(f"G runs: {len(results['G']['runs'])}")
    print(f"parity S max_abs_diff={results['parity']['per_variable']['S']['max_abs_diff']:.3e}")


if __name__ == "__main__":
    main()
