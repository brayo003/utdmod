"""
accelerated_substrate.py — array backend for the frozen UTD substrate step
==========================================================================

PURPOSE
-------
Execute the *same mathematics* as the frozen `java_faithful_substrate.Grid.integrate`
reference, without the per-cell Python object churn. This module does NOT define a new
model; it is a float64 re-expression of the reference equations evaluated once per cell,
JIT-compiled with Numba (`fastmath=False`), double-buffered, operation order preserved.

GOVERNANCE
----------
* The frozen reference `scripts/java_faithful_substrate.py` is IMPORTED, never modified.
* This backend is a SEPARATE artifact. It is not wired into Stage C by default.
* `AccelGrid` is a drop-in for `Grid` (same `.p`, `.coords`, `.states`, `.integrate`).

STATE PACKING
-------------
Authoritative state is a contiguous float64 array of shape (13, W, H), field order:
    0 activation, 1 memory, 2 transport, 3 fieldDepth, 4 baseline, 5 externalInput,
    6 structuralResistance, 7 memoryTimerSeconds, 8 stabilityTimerSeconds, 9 burstEwma,
    10 activationExposure, 11 flowExposure, 12 extentE
A dict of `java_faithful_substrate.State` objects mirrors the 13 fields each step so the
frozen environment (which reads `grid.states[(x, z)].<field>`) is unchanged.

PARAMETERS
----------
JParams are packed once, in a fixed order (`PARAM_NAMES`). Kernel code indexes the packed
vector through module-level integer constants (I_*), so the naming/order is single-sourced.
"""

from __future__ import annotations

import math
import os
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np
import numba as nb

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS = os.path.normpath(os.path.join(_HERE, "..", "scripts"))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

# FROZEN reference — imported read-only for JParams + State (types only; no math reused).
from java_faithful_substrate import JParams, State  # noqa: E402

Pos = Tuple[int, int]

# ----------------------------------------------------------------------------- field indices
F_ACT, F_MEM, F_TRANS, F_DEP, F_BAS, F_EXT, F_SRES = 0, 1, 2, 3, 4, 5, 6
F_MTIM, F_STIM, F_BURST, F_AEXP, F_FEXP, F_EEXT = 7, 8, 9, 10, 11, 12
NF = 13

# ----------------------------------------------------------------------------- parameter packing
PARAM_NAMES: List[str] = [
    "v2TransportGain", "v2MemoryInfluence", "v2MemoryEffectK", "v3DepthTransportGain",
    "v3DistanceDecay", "v3FieldDepthRadius", "v3FieldDepthEffectK", "v3DepthGradientGain",
    "memoryFormationGain", "memoryMaximum", "memoryFormationThreshold", "memoryDiffusionGain",
    "memoryDepthRetentionGain", "memoryDecayRate", "memoryQualificationSeconds",
    "memoryFormationRampSeconds", "depthMaximum", "depthCapacityFromMemory", "depthErosionGain",
    "v3FieldDepthDecay", "v3FieldDepthDiffusionGain", "depthSelfDamping", "v2ClampMax",
    "sResistanceRho", "sNeutral", "sBuildGain", "sImpulseGain", "sImpulseThreshold",
    "sBurstGain", "sBurstRateThreshold", "sBurstEwmaTauSeconds", "sStabilityQualificationSeconds",
    "sStabilityRampSeconds", "sStableActivationMin", "sStableActivationMax", "sStableMemoryMin",
    "sStableDepthMin", "sRecenterRate", "INTEGRATION_DT_SECONDS", "activationExposureTauSeconds",
    "flowExposureTauSeconds", "depthLedgerActivationGain", "depthLedgerMemoryGain",
    "depthLedgerFlowGain", "depthLedgerOrganizationGain", "depthLedgerBaselineGain",
    "depthLedgerAspectGain", "depthLedgerExtentGain", "extentK", "aspectSusceptibilityGain",
    "baselineLocalDriveGain", "baselineLocalActivationWeight", "baselineLocalMemoryWeight",
    "baselineLocalDepthWeight", "baselineRegionalPullRate", "baselineSelfDamping",
    "v2BaselineRelaxation", "baselineRegionRadius",
]

# Single-sourced integer indices (compile-time constants inside the Numba kernels).
(I_v2TransportGain, I_v2MemoryInfluence, I_v2MemoryEffectK, I_v3DepthTransportGain,
 I_v3DistanceDecay, I_v3FieldDepthRadius, I_v3FieldDepthEffectK, I_v3DepthGradientGain,
 I_memoryFormationGain, I_memoryMaximum, I_memoryFormationThreshold, I_memoryDiffusionGain,
 I_memoryDepthRetentionGain, I_memoryDecayRate, I_memoryQualificationSeconds,
 I_memoryFormationRampSeconds, I_depthMaximum, I_depthCapacityFromMemory, I_depthErosionGain,
 I_v3FieldDepthDecay, I_v3FieldDepthDiffusionGain, I_depthSelfDamping, I_v2ClampMax,
 I_sResistanceRho, I_sNeutral, I_sBuildGain, I_sImpulseGain, I_sImpulseThreshold,
 I_sBurstGain, I_sBurstRateThreshold, I_sBurstEwmaTauSeconds, I_sStabilityQualificationSeconds,
 I_sStabilityRampSeconds, I_sStableActivationMin, I_sStableActivationMax, I_sStableMemoryMin,
 I_sStableDepthMin, I_sRecenterRate, I_INTEGRATION_DT_SECONDS, I_activationExposureTauSeconds,
 I_flowExposureTauSeconds, I_depthLedgerActivationGain, I_depthLedgerMemoryGain,
 I_depthLedgerFlowGain, I_depthLedgerOrganizationGain, I_depthLedgerBaselineGain,
 I_depthLedgerAspectGain, I_depthLedgerExtentGain, I_extentK, I_aspectSusceptibilityGain,
 I_baselineLocalDriveGain, I_baselineLocalActivationWeight, I_baselineLocalMemoryWeight,
 I_baselineLocalDepthWeight, I_baselineRegionalPullRate, I_baselineSelfDamping,
 I_v2BaselineRelaxation, I_baselineRegionRadius) = range(len(PARAM_NAMES))


def pack_params(p: JParams) -> np.ndarray:
    """Pack JParams into a float64 vector in PARAM_NAMES order (single source of truth)."""
    return np.array([float(getattr(p, n)) for n in PARAM_NAMES], dtype=np.float64)


# ============================================================================ scalar helpers
@nb.njit(cache=True, fastmath=False)
def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


@nb.njit(cache=True, fastmath=False)
def _clamp01(v):
    return max(0.0, min(1.0, v))


@nb.njit(cache=True, fastmath=False)
def _sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


@nb.njit(cache=True, fastmath=False)
def _ramp_gate(timer, qualify, ramp):
    if timer < qualify:
        return 0.0
    r = max(1e-6, ramp)
    return min(1.0, (timer - qualify) / r)


@nb.njit(cache=True, fastmath=False)
def _depth_modulation(depth, depth_effect_k):
    sat = max(0.0, depth)
    scale = max(1e-6, depth_effect_k)
    return min(1.0, sat / (sat + scale))


@nb.njit(cache=True, fastmath=False)
def _depth_feedback(depth, depth_effect_k):
    scale = max(1e-6, depth_effect_k)
    return min(1.0, depth / (depth + scale))


@nb.njit(cache=True, fastmath=False)
def _transport_modifier(activation, memory, depth, baseline,
                        n_act, n_mem, n_dep, n_bas, depth_effect_k):
    local_state = activation + 0.35 * memory + 0.20 * depth + 0.15 * baseline
    neighbor_state = n_act + 0.35 * n_mem + 0.20 * n_dep + 0.15 * n_bas
    state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_state - local_state)
    local_energy = _sigmoid(local_state)
    neighbor_energy = _sigmoid(neighbor_state)
    depth_feedback = _depth_feedback(depth, depth_effect_k)
    state_term = (0.20 + 0.20 * local_energy + 0.20 * neighbor_energy
                  + 0.10 * state_compatibility - 0.08 * depth_feedback)
    return _clamp(state_term, 0.10, 1.20)


@nb.njit(cache=True, fastmath=False)
def _persistent_contribution(mem, dep, sres):
    norm_m = mem / (1.0 + mem)
    norm_d = dep / (1.0 + dep)
    fragility = max(0.0, 0.5 - sres) * 2.0
    return 0.40 * norm_m + 0.40 * norm_d + 0.20 * fragility


@nb.njit(cache=True, fastmath=False)
def _field_organization(stencil_act_lap, stencil_act_grad, stencil_dep_grad, transport):
    spatial_coherence = 1.0 / (1.0 + abs(stencil_act_lap))
    transport_efficiency = transport / (1.0 + transport)
    flow_alignment = 1.0 / (1.0 + abs(stencil_act_grad - max(0.0, transport)))
    neighborhood_agreement = 1.0 / (1.0 + abs(stencil_act_grad))
    structural_smoothness = 1.0 / (1.0 + abs(stencil_dep_grad))
    organization = (0.30 * spatial_coherence
                    + 0.25 * transport_efficiency
                    + 0.20 * flow_alignment
                    + 0.15 * neighborhood_agreement
                    + 0.10 * structural_smoothness)
    return _clamp(organization, 0.0, 1.0)


@nb.njit(cache=True, fastmath=False)
def _field_erosion(act_lap, act_grad, act_curv, mem_lap, mem_grad, mem_curv):
    local_disorder = min(1.0, abs(act_lap) + abs(mem_lap))
    fragmentation = min(1.0, abs(act_grad) + abs(mem_grad))
    rapid_fluctuation = min(1.0, abs(act_curv) + abs(mem_curv))
    erosion = 0.45 * local_disorder + 0.35 * fragmentation + 0.20 * rapid_fluctuation
    return _clamp(erosion, 0.0, 1.0)


@nb.njit(cache=True, fastmath=False)
def _memory_formation(activation, depth, gain, threshold, retention_gain):
    activation_drive = max(0.0, activation - threshold)
    if activation_drive <= 0.0:
        return 0.0
    depth_modulation = 1.0 + retention_gain * min(1.0, depth / (1.0 + depth))
    normalized_drive = activation_drive / (1.0 + activation_drive)
    return gain * normalized_drive * depth_modulation


@nb.njit(cache=True, fastmath=False)
def _memory_decay_rate(depth, decay_rate, retention_gain):
    retention = 1.0 / (1.0 + retention_gain * max(0.0, depth))
    return decay_rate * retention


# ============================================================================ per-cell step
@nb.njit(cache=True, fastmath=False)
def _cell_step(src, dst, imp, exta, x, z, W, H, pv):
    dl = abs(x + 0)  # no-op to keep x used even in degenerate grids

    A = src[F_ACT, x, z]
    M = src[F_MEM, x, z]
    C = src[F_DEP, x, z]
    B = src[F_BAS, x, z]
    S = src[F_SRES, x, z]

    depth_effect_k = pv[I_v3FieldDepthEffectK]

    # ---- Stencil (4-neighbour, fixed order (0,-1),(0,1),(-1,0),(1,0)) ----
    sumA = 0.0; sumM = 0.0; sumD = 0.0; sumB = 0.0
    maxDiffA = 0.0; maxDiffM = 0.0; maxDiffD = 0.0; maxDiffB = 0.0
    count = 0
    # neighbor 0: (0,-1)
    nx = x + 0; nz = z - 1
    if 0 <= nx < W and 0 <= nz < H:
        nA = src[F_ACT, nx, nz]; nM = src[F_MEM, nx, nz]
        nD = src[F_DEP, nx, nz]; nB = src[F_BAS, nx, nz]
        sumA += nA; sumM += nM; sumD += nD; sumB += nB
        maxDiffA = max(maxDiffA, abs(nA - A)); maxDiffM = max(maxDiffM, abs(nM - M))
        maxDiffD = max(maxDiffD, abs(nD - C)); maxDiffB = max(maxDiffB, abs(nB - B))
        count += 1
    # neighbor 1: (0,1)
    nx = x + 0; nz = z + 1
    if 0 <= nx < W and 0 <= nz < H:
        nA = src[F_ACT, nx, nz]; nM = src[F_MEM, nx, nz]
        nD = src[F_DEP, nx, nz]; nB = src[F_BAS, nx, nz]
        sumA += nA; sumM += nM; sumD += nD; sumB += nB
        maxDiffA = max(maxDiffA, abs(nA - A)); maxDiffM = max(maxDiffM, abs(nM - M))
        maxDiffD = max(maxDiffD, abs(nD - C)); maxDiffB = max(maxDiffB, abs(nB - B))
        count += 1
    # neighbor 2: (-1,0)
    nx = x - 1; nz = z + 0
    if 0 <= nx < W and 0 <= nz < H:
        nA = src[F_ACT, nx, nz]; nM = src[F_MEM, nx, nz]
        nD = src[F_DEP, nx, nz]; nB = src[F_BAS, nx, nz]
        sumA += nA; sumM += nM; sumD += nD; sumB += nB
        maxDiffA = max(maxDiffA, abs(nA - A)); maxDiffM = max(maxDiffM, abs(nM - M))
        maxDiffD = max(maxDiffD, abs(nD - C)); maxDiffB = max(maxDiffB, abs(nB - B))
        count += 1
    # neighbor 3: (1,0)
    nx = x + 1; nz = z + 0
    if 0 <= nx < W and 0 <= nz < H:
        nA = src[F_ACT, nx, nz]; nM = src[F_MEM, nx, nz]
        nD = src[F_DEP, nx, nz]; nB = src[F_BAS, nx, nz]
        sumA += nA; sumM += nM; sumD += nD; sumB += nB
        maxDiffA = max(maxDiffA, abs(nA - A)); maxDiffM = max(maxDiffM, abs(nM - M))
        maxDiffD = max(maxDiffD, abs(nD - C)); maxDiffB = max(maxDiffB, abs(nB - B))
        count += 1

    actLap = 0.0; memLap = 0.0; depLap = 0.0
    if count > 0:
        actLap = (sumA / count) - A
        memLap = (sumM / count) - M
        depLap = (sumD / count) - C
    actGrad = maxDiffA; memGrad = maxDiffM; depGrad = maxDiffD
    actCurv = -actLap; memCurv = -memLap

    # ---- Transport flux: signed and absolute in a single ordered pass ----
    v3FieldDepthRadius = pv[I_v3FieldDepthRadius]
    max_r = 1 + int(math.floor(v3FieldDepthRadius))
    accum_signed = 0.0
    accum_abs = 0.0
    for dz in range(-max_r, max_r + 1):
        for dx in range(-max_r, max_r + 1):
            if dx == 0 and dz == 0:
                continue
            distance = math.hypot(float(dx), float(dz))
            if distance > max_r:
                continue
            jx = x + dx; jz = z + dz
            if jx < 0 or jx >= W or jz < 0 or jz >= H:
                continue
            nA = src[F_ACT, jx, jz]; nM = src[F_MEM, jx, jz]
            nC = src[F_DEP, jx, jz]; nB = src[F_BAS, jx, jz]

            source_radius = 1 + int(math.floor(v3FieldDepthRadius * nC / (nC + depth_effect_k)))
            dest_radius = 1 + int(math.floor(v3FieldDepthRadius * C / (C + depth_effect_k)))
            mutual_radius = min(source_radius, dest_radius)
            if distance > mutual_radius:
                continue

            neighbor_stim = nA / (1.0 + nA)
            neighbor_stim *= (1.0 + pv[I_v2MemoryInfluence] * (nM / (nM + pv[I_v2MemoryEffectK])))
            local_stim = A / (1.0 + A)
            local_stim *= (1.0 + pv[I_v2MemoryInfluence] * (M / (M + pv[I_v2MemoryEffectK])))

            if pv[I_v3DistanceDecay] > 0.0:
                weight = math.exp(-distance / pv[I_v3DistanceDecay])
            else:
                weight = 1.0 / (1.0 + distance)

            depth_diff_from = max(0.0, nC - C)
            depth_diff_to = max(0.0, C - nC)
            gradient_boost = 1.0 + pv[I_v3DepthGradientGain] * (depth_diff_from + depth_diff_to) * 0.5

            sm = _transport_modifier(A, M, C, B, nA, nM, nC, nB, depth_effect_k)
            smr = _transport_modifier(nA, nM, nC, nB, A, M, C, B, depth_effect_k)
            sym = (sm + smr) * 0.5

            k_ij = neighbor_stim * weight * gradient_boost * sym
            k_ji = local_stim * weight * gradient_boost * sym
            conductance = (k_ij + k_ji) * 0.5
            flux = conductance * (nA - A)
            accum_signed += flux
            accum_abs += abs(flux)

    # compute_incoming (signed) — _apply_local_incoming_modifiers order preserved
    incoming = accum_signed * pv[I_v2TransportGain]
    incoming *= (1.0 - A / (1.0 + A))
    incoming *= (1.0 + pv[I_v3DepthTransportGain] * _depth_modulation(C, depth_effect_k))
    # compute_absolute_throughput
    abs_throughput = accum_abs * pv[I_v2TransportGain]
    abs_throughput *= (1.0 + pv[I_v3DepthTransportGain] * _depth_modulation(C, depth_effect_k))

    # ---- Moore neighbourhood regional baseline (radius = baselineRegionRadius) ----
    radius = int(pv[I_baselineRegionRadius])
    fallback = _persistent_contribution(M, C, S)
    total = 0.0
    n = 0
    for dz in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx == 0 and dz == 0:
                m = _persistent_contribution(M, C, S)
            else:
                jx = x + dx; jz = z + dz
                if jx < 0 or jx >= W or jz < 0 or jz >= H:
                    continue
                m = _persistent_contribution(src[F_MEM, jx, jz], src[F_DEP, jx, jz],
                                             src[F_SRES, jx, jz])
            total += m
            n += 1
    regional_b = fallback if n == 0 else total / n

    external = imp[x, z]
    extent_blocks = exta[x, z]

    # ==================================================================== apply_unified_field_step
    prevA = A; prevM = M; prevD = C
    prevB = B; prevS = S

    # carry-over fields
    dst[F_TRANS, x, z] = 0.0
    dst[F_EXT, x, z] = 0.0

    # extent ledger
    extent_e = src[F_EEXT, x, z]
    extent_delta = max(0.0, extent_blocks)
    if extent_delta > 0.0:
        k = max(1.0, pv[I_extentK])
        extent_e = 1.0 - (1.0 - extent_e) * math.exp(-extent_delta / k)
        if extent_e > 1.0:
            extent_e = 1.0

    dt = pv[I_INTEGRATION_DT_SECONDS]
    impulse = max(0.0, external)
    abs_flow = max(0.0, abs_throughput)

    burst_ewma = src[F_BURST, x, z]
    alpha = min(1.0, dt / max(1e-6, pv[I_sBurstEwmaTauSeconds]))
    burst_ewma = burst_ewma + (impulse - burst_ewma) * alpha

    act_exp = src[F_AEXP, x, z]
    alpha_a = min(1.0, dt / max(1e-6, pv[I_activationExposureTauSeconds]))
    act_exp = act_exp + (prevA - act_exp) * alpha_a

    flow_exp = src[F_FEXP, x, z]
    alpha_f = min(1.0, dt / max(1e-6, pv[I_flowExposureTauSeconds]))
    flow_exp = flow_exp + (abs_flow - flow_exp) * alpha_f

    mem_timer = src[F_MTIM, x, z]
    if prevA >= pv[I_memoryFormationThreshold]:
        mem_timer = mem_timer + dt
    else:
        mem_timer = 0.0
    memory_gate = _ramp_gate(mem_timer, pv[I_memoryQualificationSeconds],
                             pv[I_memoryFormationRampSeconds])

    stab_timer = src[F_STIM, x, z]
    stable = (prevA >= pv[I_sStableActivationMin]
              and prevA <= pv[I_sStableActivationMax]
              and prevM >= pv[I_sStableMemoryMin]
              and prevD >= pv[I_sStableDepthMin]
              and burst_ewma < pv[I_sBurstRateThreshold])
    if stable:
        stab_timer = stab_timer + dt
    else:
        stab_timer = 0.0
    stability_gate = _ramp_gate(stab_timer, pv[I_sStabilityQualificationSeconds],
                                pv[I_sStabilityRampSeconds])

    # disorder uses _field_erosion(prevA, prevB, prevD, stencil, externalInput, incomingTransport, p)
    disorder = _field_erosion(actLap, actGrad, actCurv, memLap, memGrad, memCurv)
    coherence_gate = 1.0 / (1.0 + disorder)

    # Ctx.__post_init__ clamps
    memory_gate = _clamp01(memory_gate)
    stability_gate = _clamp01(stability_gate)
    burst_ewma_c = max(0.0, burst_ewma)
    coherence_gate = _clamp01(coherence_gate)
    discrete_impulse = max(0.0, impulse)
    act_exp_c = max(0.0, act_exp)
    flow_exp_c = max(0.0, flow_exp)
    regional_b_c = max(0.0, regional_b)
    aspect_exposure = 0.0            # Grid.integrate passes aspectExposure = 0.0
    aspect_exposure = _clamp01(aspect_exposure)
    extent_c = _clamp01(extent_e)

    # ==================================================================== compute_unified
    effective_external = external * (1.0 - pv[I_sResistanceRho] * prevS)
    memory_susceptibility = prevM / (1.0 + prevM)
    depth_susceptibility = prevD / (1.0 + prevD)
    baseline_susceptibility = prevB / (1.0 + prevB)

    # activation
    diffusion_a = pv[I_v3DepthTransportGain] * actLap
    aspect_gate = aspect_exposure / (1.0 + aspect_exposure)
    susceptibility = (0.15
                      + 0.35 * memory_susceptibility
                      + 0.20 * depth_susceptibility
                      + 0.20 * baseline_susceptibility
                      + pv[I_aspectSusceptibilityGain] * aspect_gate)
    input_drive = effective_external * susceptibility
    transport_drive = incoming + 0.35 * diffusion_a
    response_gain = 0.70 + 0.20 * memory_susceptibility + 0.15 * depth_susceptibility
    dissipation = ((0.015 + 0.025 * memory_susceptibility + 0.020 * depth_susceptibility) * prevA
                   + 0.04 * prevA * prevA)
    dA = response_gain * input_drive + 0.75 * transport_drive - dissipation

    # memory
    activation_peak_strength = (max(0.0, -actLap) / (0.1 + abs(actLap)))
    formation = (_memory_formation(prevA, prevD, pv[I_memoryFormationGain],
                                   pv[I_memoryFormationThreshold], pv[I_memoryDepthRetentionGain])
                 * (0.30 + 0.70 * activation_peak_strength)
                 * memory_gate)
    mmax = max(1e-6, pv[I_memoryMaximum])
    saturation = (1.0 - (prevM / mmax)) * formation
    activity_forgetting_factor = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, prevA)))
    decay_shape_factor = 0.3 + 0.7 * (1.0 - (prevM / mmax) ** 2)
    forgetting = (-0.4 * _memory_decay_rate(prevD, pv[I_memoryDecayRate],
                                            pv[I_memoryDepthRetentionGain]) * prevM
                  * activity_forgetting_factor * decay_shape_factor)
    activity_gate_for_spatial_m = prevA / (1.0 + prevA)
    anti_diffusion = (-0.15 * pv[I_memoryFormationGain]
                      * activity_gate_for_spatial_m * memLap)
    diffusion_m = 0.25 * pv[I_memoryDiffusionGain] * memLap
    dM = saturation + forgetting + anti_diffusion + diffusion_m

    # field depth
    organization = _field_organization(actLap, actGrad, depGrad, incoming)
    erosion = disorder  # identical inputs to the reference's second _field_erosion call
    activity_gate = prevA / (1.0 + prevA)
    memory_gate_d = prevM / (1.0 + prevM)
    dynamic_dmax = pv[I_depthMaximum] + pv[I_depthCapacityFromMemory] * memory_gate_d
    growth_factor = max(0.0, 1.0 - prevD / max(1e-6, dynamic_dmax))
    baseline_persistence = 0.2 * activity_gate + 0.8 * memory_gate_d

    a_exp_sat = act_exp_c / (1.0 + act_exp_c)
    flow_norm = flow_exp_c / (flow_exp_c + 0.002)
    flow_sat = flow_norm / (1.0 + flow_norm)
    aspect_sat = aspect_exposure / (1.0 + aspect_exposure)
    ledger = (pv[I_depthLedgerActivationGain] * a_exp_sat
              + pv[I_depthLedgerMemoryGain] * memory_gate_d
              + pv[I_depthLedgerFlowGain] * flow_sat
              + pv[I_depthLedgerAspectGain] * aspect_sat
              + pv[I_depthLedgerExtentGain] * extent_c
              + pv[I_depthLedgerOrganizationGain] * organization * activity_gate
              + pv[I_depthLedgerBaselineGain]
                * (regional_b_c / (1.0 + regional_b_c)) * baseline_persistence)
    depth_decay = (pv[I_v3FieldDepthDecay] * prevD
                   + pv[I_depthSelfDamping] * prevD
                   + pv[I_depthErosionGain] * erosion * (prevD / (0.25 + prevD)))
    depth_diffusion = pv[I_v3FieldDepthDiffusionGain] * depLap
    dD = ledger * growth_factor - depth_decay + depth_diffusion

    # baseline
    local_drive = pv[I_baselineLocalDriveGain] * (
        pv[I_baselineLocalActivationWeight] * (prevA / (1.0 + prevA))
        + pv[I_baselineLocalMemoryWeight] * (prevM / (1.0 + prevM))
        + pv[I_baselineLocalDepthWeight] * (prevD / (1.0 + prevD)))
    regional_pull = (regional_b_c - prevB) * pv[I_baselineRegionalPullRate]
    decay_b = -pv[I_v2BaselineRelaxation] * prevB - pv[I_baselineSelfDamping] * prevB
    dB = local_drive + regional_pull + decay_b

    # structural resistance
    organisation = min(prevM / (1.0 + prevM), prevD / (1.0 + prevD))
    impulse_excess = max(0.0, discrete_impulse - pv[I_sImpulseThreshold])
    impulse_loss = pv[I_sImpulseGain] * impulse_excess * impulse_excess
    burst_excess = max(0.0, burst_ewma_c - pv[I_sBurstRateThreshold])
    rate_loss = pv[I_sBurstGain] * burst_excess * burst_excess
    organization_build = (pv[I_sBuildGain] * organisation
                          * stability_gate * coherence_gate * (1.0 - prevS))
    recenter = -(prevS - pv[I_sNeutral]) * pv[I_sRecenterRate]
    dS = organization_build + recenter - impulse_loss - rate_loss

    # ---- integrate ----
    v2ClampMax = pv[I_v2ClampMax]
    dst[F_ACT, x, z] = _clamp(prevA + dA, 0.0, v2ClampMax)
    dst[F_MEM, x, z] = _clamp(prevM + dM, 0.0, v2ClampMax)
    dst[F_DEP, x, z] = _clamp(prevD + dD, 0.0, v2ClampMax)
    dst[F_BAS, x, z] = _clamp(prevB + dB, 0.0, v2ClampMax)
    dst[F_SRES, x, z] = _clamp(prevS + dS, 0.0, 1.0)
    dst[F_TRANS, x, z] = max(0.0, incoming)
    dst[F_EXT, x, z] = external
    dst[F_MTIM, x, z] = mem_timer
    dst[F_STIM, x, z] = stab_timer
    dst[F_BURST, x, z] = burst_ewma
    dst[F_AEXP, x, z] = act_exp
    dst[F_FEXP, x, z] = flow_exp
    dst[F_EEXT, x, z] = extent_e


@nb.njit(cache=True, fastmath=False, parallel=True)
def integrate_step(src, dst, imp, exta, W, H, pv):
    for idx in nb.prange(W * H):
        x = idx // H
        z = idx % H
        _cell_step(src, dst, imp, exta, x, z, W, H, pv)


@nb.njit(cache=True, fastmath=False)
def integrate_step_serial(src, dst, imp, exta, W, H, pv):
    for x in range(W):
        for z in range(H):
            _cell_step(src, dst, imp, exta, x, z, W, H, pv)


# ============================================================================ grid wrapper
_STATE_ATTRS = ("activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
                "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                "activationExposure", "flowExposure", "extentE")
_FIELD_INDEX = {name: i for i, name in enumerate(_STATE_ATTRS)}


class AccelGrid:
    """Drop-in replacement for `java_faithful_substrate.Grid` (same interface)."""

    def __init__(self, coords, p: Optional[JParams] = None):
        self.p = p or JParams()
        self.coords: List[Pos] = list(coords)
        self.W = max(x for x, _ in self.coords) + 1
        self.H = max(z for _, z in self.coords) + 1
        self._pv = pack_params(self.p)

        self._src = np.zeros((NF, self.W, self.H), np.float64)
        self._dst = np.zeros((NF, self.W, self.H), np.float64)
        self._src[F_SRES, :, :] = 0.5  # State default structuralResistance
        self._dst[F_SRES, :, :] = 0.5
        self._imp = np.zeros((self.W, self.H), np.float64)
        self._ext = np.zeros((self.W, self.H), np.float64)

        # Dict of frozen State objects, kept as a faithful mirror of the arrays.
        self.states: Dict[Pos, State] = {c: State() for c in self.coords}
        self._sync_to_states(self._src)

    # ---- construction helpers -------------------------------------------------
    @classmethod
    def from_states(cls, coords, p: JParams, states: Dict[Pos, State]) -> "AccelGrid":
        g = cls(coords, p)
        for pos, st in states.items():
            x, z = pos
            for name, i in _FIELD_INDEX.items():
                g._src[i, x, z] = float(getattr(st, name))
        g._dst[:] = g._src
        g._sync_to_states(g._src)
        return g

    def state_matrix(self) -> np.ndarray:
        """Return the (13, W, H) authoritative state array (read-only view semantics)."""
        return self._src

    def field_arrays(self) -> Dict[str, np.ndarray]:
        return {name: self._src[i] for name, i in _FIELD_INDEX.items()}

    # ---- sync -----------------------------------------------------------------
    def _sync_to_states(self, S: np.ndarray) -> None:
        a = S[F_ACT]; m = S[F_MEM]; t = S[F_TRANS]; d = S[F_DEP]; b = S[F_BAS]
        e = S[F_EXT]; s = S[F_SRES]; mt = S[F_MTIM]; stt = S[F_STIM]; bu = S[F_BURST]
        ae = S[F_AEXP]; fe = S[F_FEXP]; ee = S[F_EEXT]
        for (x, z), st in self.states.items():
            st.activation = a[x, z]
            st.memory = m[x, z]
            st.transport = t[x, z]
            st.fieldDepth = d[x, z]
            st.baseline = b[x, z]
            st.externalInput = e[x, z]
            st.structuralResistance = s[x, z]
            st.memoryTimerSeconds = mt[x, z]
            st.stabilityTimerSeconds = stt[x, z]
            st.burstEwma = bu[x, z]
            st.activationExposure = ae[x, z]
            st.flowExposure = fe[x, z]
            st.extentE = ee[x, z]

    # ---- integration ----------------------------------------------------------
    def integrate(self, impulse_fn, extent_fn) -> None:
        imp = self._imp; ext = self._ext
        for (x, z) in self.coords:
            imp[x, z] = impulse_fn((x, z))
            ext[x, z] = extent_fn((x, z))
        integrate_step(self._src, self._dst, imp, ext, self.W, self.H, self._pv)
        self._src, self._dst = self._dst, self._src
        self._sync_to_states(self._src)


if __name__ == "__main__":
    # Minimal smoke test: one step matches the frozen reference on a small grid.
    import java_faithful_substrate as ref
    coords = [(x, z) for x in range(8) for z in range(8)]
    p = ref.JParams()
    g_ref = ref.Grid(coords, p)
    # deterministic non-trivial impulse/extent
    imp_map = {(3, 3): 0.037, (4, 4): 0.037, (0, 0): 0.037}
    ext_map = {(3, 3): 1.0, (4, 4): 1.0, (0, 0): 1.0}
    for _ in range(5):
        g_ref.integrate(lambda q: imp_map.get(q, 0.0), lambda q: ext_map.get(q, 0.0))
    g_acc = AccelGrid.from_states(coords, p, g_ref.states)
    g_ref.integrate(lambda q: imp_map.get(q, 0.0), lambda q: ext_map.get(q, 0.0))
    g_acc.integrate(lambda q: imp_map.get(q, 0.0), lambda q: ext_map.get(q, 0.0))
    maxdiff = 0.0
    for pos in coords:
        rs = g_ref.states[pos]; as_ = g_acc.states[pos]
        for name in _STATE_ATTRS:
            maxdiff = max(maxdiff, abs(float(getattr(rs, name)) - float(getattr(as_, name))))
    print("max |Δ| over all fields/cells:", maxdiff)
    print("BIT-IDENTICAL" if maxdiff == 0.0 else "DIVERGENCE")
