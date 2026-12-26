#!/usr/bin/env python3
"""Pure-Python scalar one-step reconstruction of the frozen/accelerated UTD substrate equations.

This is a read-only forensic re-expression used only to expose derivative terms and check
one-step residuals against the untouched accelerated backend. It does not modify source.
All arithmetic follows accelerated_substrate._cell_step lines/order and the frozen reference.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

JP = SimpleNamespace(
    v2TransportGain=0.08, v2MemoryInfluence=2.0, v2MemoryEffectK=0.1,
    v3DepthTransportGain=0.20, v3DistanceDecay=1.0, v3FieldDepthRadius=0.0,
    v3FieldDepthEffectK=0.1, v3DepthGradientGain=0.12,
    memoryFormationGain=0.02, memoryMaximum=2.0, memoryFormationThreshold=0.012,
    memoryDiffusionGain=0.002, memoryDepthRetentionGain=0.8, memoryDecayRate=0.0002,
    memoryQualificationSeconds=10.0, memoryFormationRampSeconds=5.0,
    depthMaximum=2.0, depthCapacityFromMemory=1.0, depthErosionGain=0.03,
    v3FieldDepthDecay=2e-5, v3FieldDepthDiffusionGain=2e-4, depthSelfDamping=1e-4,
    v2ClampMax=4.0, sResistanceRho=0.60, sNeutral=0.5, sBuildGain=0.0015,
    sImpulseGain=12.0, sImpulseThreshold=0.060, sBurstGain=1.5,
    sBurstRateThreshold=0.04, sBurstEwmaTauSeconds=5.0,
    sStabilityQualificationSeconds=120.0, sStabilityRampSeconds=180.0,
    sStableActivationMin=0.08, sStableActivationMax=1.0, sStableMemoryMin=0.03,
    sStableDepthMin=0.05, INTEGRATION_DT_SECONDS=0.25,
    activationExposureTauSeconds=30.0, flowExposureTauSeconds=20.0,
    depthLedgerActivationGain=0.00020, depthLedgerMemoryGain=0.00005,
    depthLedgerFlowGain=0.00010, depthLedgerOrganizationGain=0.0020,
    depthLedgerBaselineGain=0.00005, depthLedgerAspectGain=0.00008,
    depthLedgerExtentGain=1.5e-4, extentK=10000.0, aspectSusceptibilityGain=0.05,
    baselineLocalDriveGain=0.02, baselineLocalActivationWeight=0.25,
    baselineLocalMemoryWeight=0.45, baselineLocalDepthWeight=0.30,
    baselineRegionalPullRate=0.002, baselineSelfDamping=0.01,
    v2BaselineRelaxation=0.0005, baselineRegionRadius=1,
    sRecenterRate=0.25 / (6.0 * 3600.0),
)

F_ACT, F_MEM, F_TRANS, F_DEP, F_BAS, F_EXT, F_SRES = 0, 1, 2, 3, 4, 5, 6
F_MTIM, F_STIM, F_BURST, F_AEXP, F_FEXP, F_EEXT = 7, 8, 9, 10, 11, 12


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def clamp01(v):
    return max(0.0, min(1.0, v))


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def ramp_gate(timer, qualify, ramp):
    if timer < qualify:
        return 0.0
    r = max(1e-6, ramp)
    return min(1.0, (timer - qualify) / r)


def depth_modulation(depth, k):
    sat = max(0.0, depth)
    scale = max(1e-6, k)
    return min(1.0, sat / (sat + scale))


def depth_feedback(depth, k):
    scale = max(1e-6, k)
    return min(1.0, depth / (depth + scale))


def transport_modifier(A, M, D, B, nA, nM, nD, nB, k):
    local_state = A + 0.35 * M + 0.20 * D + 0.15 * B
    neighbor_state = nA + 0.35 * nM + 0.20 * nD + 0.15 * nB
    state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_state - local_state)
    local_energy = sigmoid(local_state)
    neighbor_energy = sigmoid(neighbor_state)
    dfb = depth_feedback(D, k)
    state_term = 0.20 + 0.20 * local_energy + 0.20 * neighbor_energy + 0.10 * state_compatibility - 0.08 * dfb
    return clamp(state_term, 0.10, 1.20)


def persistent_contribution(M, D, S):
    return 0.40 * (M / (1.0 + M)) + 0.40 * (D / (1.0 + D)) + 0.20 * (max(0.0, 0.5 - S) * 2.0)


def field_organization(act_lap, act_grad, dep_grad, transport):
    spatial_coherence = 1.0 / (1.0 + abs(act_lap))
    transport_efficiency = transport / (1.0 + transport)
    flow_alignment = 1.0 / (1.0 + abs(act_grad - max(0.0, transport)))
    neighborhood_agreement = 1.0 / (1.0 + abs(act_grad))
    structural_smoothness = 1.0 / (1.0 + abs(dep_grad))
    org = (0.30 * spatial_coherence + 0.25 * transport_efficiency + 0.20 * flow_alignment
           + 0.15 * neighborhood_agreement + 0.10 * structural_smoothness)
    return clamp(org, 0.0, 1.0)


def field_erosion(act_lap, act_grad, act_curv, mem_lap, mem_grad, mem_curv):
    local_disorder = min(1.0, abs(act_lap) + abs(mem_lap))
    fragmentation = min(1.0, abs(act_grad) + abs(mem_grad))
    rapid = min(1.0, abs(act_curv) + abs(mem_curv))
    return clamp(0.45 * local_disorder + 0.35 * fragmentation + 0.20 * rapid, 0.0, 1.0)


def memory_formation(A, D, gain, threshold, retention_gain):
    drive = max(0.0, A - threshold)
    if drive <= 0.0:
        return 0.0
    dm = 1.0 + retention_gain * min(1.0, D / (1.0 + D))
    return gain * (drive / (1.0 + drive)) * dm


def memory_decay_rate(D, decay_rate, retention_gain):
    return decay_rate / (1.0 + retention_gain * max(0.0, D))


def reconstruct_cell(src, W, H, x, z, imp_val, exta_val, p=JP):
    """Reconstruct one cell's derivatives and predicted 13-field post state from pre-state `src`."""
    A = float(src[F_ACT, x, z]); M = float(src[F_MEM, x, z]); D = float(src[F_DEP, x, z])
    B = float(src[F_BAS, x, z]); S = float(src[F_SRES, x, z])
    depth_effect_k = p.v3FieldDepthEffectK

    sumA = sumM = sumD = sumB = 0.0
    maxDiffA = maxDiffM = maxDiffD = maxDiffB = 0.0
    count = 0
    for dx, dz in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        nx, nz = x + dx, z + dz
        if 0 <= nx < W and 0 <= nz < H:
            nA = float(src[F_ACT, nx, nz]); nM = float(src[F_MEM, nx, nz])
            nD = float(src[F_DEP, nx, nz]); nB = float(src[F_BAS, nx, nz])
            sumA += nA; sumM += nM; sumD += nD; sumB += nB
            maxDiffA = max(maxDiffA, abs(nA - A)); maxDiffM = max(maxDiffM, abs(nM - M))
            maxDiffD = max(maxDiffD, abs(nD - D)); maxDiffB = max(maxDiffB, abs(nB - B))
            count += 1
    if count > 0:
        actLap = (sumA / count) - A; memLap = (sumM / count) - M; depLap = (sumD / count) - D
    else:
        actLap = memLap = depLap = 0.0
    actGrad = maxDiffA; memGrad = maxDiffM; depGrad = maxDiffD
    actCurv = -actLap; memCurv = -memLap

    # transport flux (radius = 1 + floor(v3FieldDepthRadius) = 1)
    max_r = 1 + int(math.floor(p.v3FieldDepthRadius))
    accum_signed = 0.0; accum_abs = 0.0
    for dz in range(-max_r, max_r + 1):
        for dx in range(-max_r, max_r + 1):
            if dx == 0 and dz == 0:
                continue
            distance = math.hypot(float(dx), float(dz))
            if distance > max_r:
                continue
            jx, jz = x + dx, z + dz
            if jx < 0 or jx >= W or jz < 0 or jz >= H:
                continue
            nA = float(src[F_ACT, jx, jz]); nM = float(src[F_MEM, jx, jz])
            nD = float(src[F_DEP, jx, jz]); nB = float(src[F_BAS, jx, jz])
            source_radius = 1 + int(math.floor(p.v3FieldDepthRadius * nD / (nD + depth_effect_k)))
            dest_radius = 1 + int(math.floor(p.v3FieldDepthRadius * D / (D + depth_effect_k)))
            if distance > min(source_radius, dest_radius):
                continue
            neighbor_stim = nA / (1.0 + nA)
            neighbor_stim *= (1.0 + p.v2MemoryInfluence * (nM / (nM + p.v2MemoryEffectK)))
            local_stim = A / (1.0 + A)
            local_stim *= (1.0 + p.v2MemoryInfluence * (M / (M + p.v2MemoryEffectK)))
            if p.v3DistanceDecay > 0.0:
                weight = math.exp(-distance / p.v3DistanceDecay)
            else:
                weight = 1.0 / (1.0 + distance)
            depth_diff_from = max(0.0, nD - D); depth_diff_to = max(0.0, D - nD)
            gradient_boost = 1.0 + p.v3DepthGradientGain * (depth_diff_from + depth_diff_to) * 0.5
            sm = transport_modifier(A, M, D, B, nA, nM, nD, nB, depth_effect_k)
            smr = transport_modifier(nA, nM, nD, nB, A, M, D, B, depth_effect_k)
            sym = (sm + smr) * 0.5
            k_ij = neighbor_stim * weight * gradient_boost * sym
            k_ji = local_stim * weight * gradient_boost * sym
            conductance = (k_ij + k_ji) * 0.5
            flux = conductance * (nA - A)
            accum_signed += flux; accum_abs += abs(flux)
    incoming = accum_signed * p.v2TransportGain
    incoming *= (1.0 - A / (1.0 + A))
    incoming *= (1.0 + p.v3DepthTransportGain * depth_modulation(D, depth_effect_k))
    abs_throughput = accum_abs * p.v2TransportGain
    abs_throughput *= (1.0 + p.v3DepthTransportGain * depth_modulation(D, depth_effect_k))

    # regional baseline Moore neighborhood (radius baselineRegionRadius = 1)
    radius = int(p.baselineRegionRadius)
    fallback = persistent_contribution(M, D, S)
    total = 0.0; n = 0
    for dz in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx == 0 and dz == 0:
                m = persistent_contribution(M, D, S)
            else:
                jx, jz = x + dx, z + dz
                if jx < 0 or jx >= W or jz < 0 or jz >= H:
                    continue
                m = persistent_contribution(float(src[F_MEM, jx, jz]), float(src[F_DEP, jx, jz]),
                                            float(src[F_SRES, jx, jz]))
            total += m; n += 1
    regional_b = fallback if n == 0 else total / n
    external = imp_val
    extent_blocks = exta_val

    prevA, prevM, prevD, prevB, prevS = A, M, D, B, S
    extent_e = float(src[F_EEXT, x, z])
    extent_delta = max(0.0, extent_blocks)
    if extent_delta > 0.0:
        k = max(1.0, p.extentK)
        extent_e = 1.0 - (1.0 - extent_e) * math.exp(-extent_delta / k)
        if extent_e > 1.0:
            extent_e = 1.0
    dt = p.INTEGRATION_DT_SECONDS
    impulse = max(0.0, external)
    abs_flow = max(0.0, abs_throughput)
    burst_ewma = float(src[F_BURST, x, z])
    alpha = min(1.0, dt / max(1e-6, p.sBurstEwmaTauSeconds))
    burst_ewma = burst_ewma + (impulse - burst_ewma) * alpha
    act_exp = float(src[F_AEXP, x, z])
    alpha_a = min(1.0, dt / max(1e-6, p.activationExposureTauSeconds))
    act_exp = act_exp + (prevA - act_exp) * alpha_a
    flow_exp = float(src[F_FEXP, x, z])
    alpha_f = min(1.0, dt / max(1e-6, p.flowExposureTauSeconds))
    flow_exp = flow_exp + (abs_flow - flow_exp) * alpha_f
    mem_timer = float(src[F_MTIM, x, z])
    if prevA >= p.memoryFormationThreshold:
        mem_timer = mem_timer + dt
    else:
        mem_timer = 0.0
    memory_gate = ramp_gate(mem_timer, p.memoryQualificationSeconds, p.memoryFormationRampSeconds)
    stab_timer = float(src[F_STIM, x, z])
    stable = (prevA >= p.sStableActivationMin and prevA <= p.sStableActivationMax
              and prevM >= p.sStableMemoryMin and prevD >= p.sStableDepthMin
              and burst_ewma < p.sBurstRateThreshold)
    if stable:
        stab_timer = stab_timer + dt
    else:
        stab_timer = 0.0
    stability_gate = ramp_gate(stab_timer, p.sStabilityQualificationSeconds, p.sStabilityRampSeconds)
    disorder = field_erosion(actLap, actGrad, actCurv, memLap, memGrad, memCurv)
    coherence_gate = 1.0 / (1.0 + disorder)
    memory_gate = clamp01(memory_gate); stability_gate = clamp01(stability_gate)
    burst_ewma_c = max(0.0, burst_ewma); coherence_gate = clamp01(coherence_gate)
    discrete_impulse = max(0.0, impulse); act_exp_c = max(0.0, act_exp)
    flow_exp_c = max(0.0, flow_exp); regional_b_c = max(0.0, regional_b)
    aspect_exposure = 0.0; extent_c = clamp01(extent_e)

    # derivatives
    effective_external = external * (1.0 - p.sResistanceRho * prevS)
    memory_susceptibility = prevM / (1.0 + prevM)
    depth_susceptibility = prevD / (1.0 + prevD)
    baseline_susceptibility = prevB / (1.0 + prevB)
    diffusion_a = p.v3DepthTransportGain * actLap
    aspect_gate = aspect_exposure / (1.0 + aspect_exposure)
    susceptibility = (0.15 + 0.35 * memory_susceptibility + 0.20 * depth_susceptibility
                      + 0.20 * baseline_susceptibility
                      + p.aspectSusceptibilityGain * aspect_gate)
    input_drive = effective_external * susceptibility
    transport_drive = incoming + 0.35 * diffusion_a
    response_gain = 0.70 + 0.20 * memory_susceptibility + 0.15 * depth_susceptibility
    dissipation = ((0.015 + 0.025 * memory_susceptibility + 0.020 * depth_susceptibility) * prevA
                   + 0.04 * prevA * prevA)
    dA = response_gain * input_drive + 0.75 * transport_drive - dissipation

    activation_peak_strength = max(0.0, -actLap) / (0.1 + abs(actLap))
    mem_form_raw = memory_formation(prevA, prevD, p.memoryFormationGain,
                                    p.memoryFormationThreshold, p.memoryDepthRetentionGain)
    formation_term = mem_form_raw * (0.30 + 0.70 * activation_peak_strength) * memory_gate
    mmax = max(1e-6, p.memoryMaximum)
    saturation = (1.0 - (prevM / mmax)) * formation_term
    activity_forgetting_factor = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, prevA)))
    decay_shape_factor = 0.3 + 0.7 * (1.0 - (prevM / mmax) ** 2)
    forgetting = (-0.4 * memory_decay_rate(prevD, p.memoryDecayRate, p.memoryDepthRetentionGain)
                  * prevM * activity_forgetting_factor * decay_shape_factor)
    activity_gate_for_spatial_m = prevA / (1.0 + prevA)
    anti_diffusion = (-0.15 * p.memoryFormationGain * activity_gate_for_spatial_m * memLap)
    diffusion_m = 0.25 * p.memoryDiffusionGain * memLap
    dM = saturation + forgetting + anti_diffusion + diffusion_m

    organization = field_organization(actLap, actGrad, depGrad, incoming)
    erosion = disorder
    activity_gate = prevA / (1.0 + prevA)
    memory_gate_d = prevM / (1.0 + prevM)
    dynamic_dmax = p.depthMaximum + p.depthCapacityFromMemory * memory_gate_d
    growth_factor = max(0.0, 1.0 - prevD / max(1e-6, dynamic_dmax))
    baseline_persistence = 0.2 * activity_gate + 0.8 * memory_gate_d
    a_exp_sat = act_exp_c / (1.0 + act_exp_c)
    flow_norm = flow_exp_c / (flow_exp_c + 0.002)
    flow_sat = flow_norm / (1.0 + flow_norm)
    aspect_sat = aspect_exposure / (1.0 + aspect_exposure)
    ledger_terms = {
        "activation": p.depthLedgerActivationGain * a_exp_sat,
        "memory": p.depthLedgerMemoryGain * memory_gate_d,
        "flow": p.depthLedgerFlowGain * flow_sat,
        "aspect": p.depthLedgerAspectGain * aspect_sat,
        "extent": p.depthLedgerExtentGain * extent_c,
        "organization": p.depthLedgerOrganizationGain * organization * activity_gate,
        "baseline": p.depthLedgerBaselineGain * (regional_b_c / (1.0 + regional_b_c)) * baseline_persistence,
    }
    ledger = sum(ledger_terms.values())
    depth_decay = (p.v3FieldDepthDecay * prevD + p.depthSelfDamping * prevD
                   + p.depthErosionGain * erosion * (prevD / (0.25 + prevD)))
    depth_diffusion = p.v3FieldDepthDiffusionGain * depLap
    dD = ledger * growth_factor - depth_decay + depth_diffusion

    local_drive = p.baselineLocalDriveGain * (
        p.baselineLocalActivationWeight * (prevA / (1.0 + prevA))
        + p.baselineLocalMemoryWeight * (prevM / (1.0 + prevM))
        + p.baselineLocalDepthWeight * (prevD / (1.0 + prevD)))
    regional_pull = (regional_b_c - prevB) * p.baselineRegionalPullRate
    decay_b = -p.v2BaselineRelaxation * prevB - p.baselineSelfDamping * prevB
    dB = local_drive + regional_pull + decay_b

    organisation = min(prevM / (1.0 + prevM), prevD / (1.0 + prevD))
    impulse_excess = max(0.0, discrete_impulse - p.sImpulseThreshold)
    impulse_loss = p.sImpulseGain * impulse_excess * impulse_excess
    burst_excess = max(0.0, burst_ewma_c - p.sBurstRateThreshold)
    rate_loss = p.sBurstGain * burst_excess * burst_excess
    organization_build = (p.sBuildGain * organisation * stability_gate * coherence_gate * (1.0 - prevS))
    recenter = -(prevS - p.sNeutral) * p.sRecenterRate
    dS = organization_build + recenter - impulse_loss - rate_loss

    vmax = p.v2ClampMax
    post = {
        "activation": clamp(prevA + dA, 0.0, vmax),
        "memory": clamp(prevM + dM, 0.0, vmax),
        "transport": max(0.0, incoming),
        "fieldDepth": clamp(prevD + dD, 0.0, vmax),
        "baseline": clamp(prevB + dB, 0.0, vmax),
        "externalInput": external,
        "structuralResistance": clamp(prevS + dS, 0.0, 1.0),
        "memoryTimerSeconds": mem_timer,
        "stabilityTimerSeconds": stab_timer,
        "burstEwma": burst_ewma,
        "activationExposure": act_exp,
        "flowExposure": flow_exp,
        "extentE": extent_e,
    }
    terms = {
        "dA": dA, "activation_input_drive": input_drive, "activation_transport_drive": transport_drive,
        "activation_dissipation": dissipation, "effective_external": effective_external,
        "activation_susceptibility": susceptibility, "incoming": incoming,
        "actLap": actLap, "memLap": memLap, "depLap": depLap, "actGrad": actGrad,
        "memGrad": memGrad, "depGrad": depGrad, "disorder": disorder,
        "coherence_gate": coherence_gate, "organization": organization,
        "dM": dM, "memory_gate": memory_gate, "memory_timer_new": mem_timer,
        "memory_formation_raw": mem_form_raw, "memory_formation_term": formation_term,
        "memory_saturation_term": saturation, "memory_forgetting_term": forgetting,
        "memory_anti_diffusion_term": anti_diffusion, "memory_diffusion_term": diffusion_m,
        "dD": dD, "depth_ledger": ledger, "depth_ledger_terms": ledger_terms,
        "depth_growth_factor": growth_factor, "depth_decay": depth_decay,
        "depth_diffusion": depth_diffusion,
        "dB": dB, "baseline_local_drive": local_drive, "baseline_regional_pull": regional_pull,
        "baseline_decay": decay_b,
        "dS": dS, "stability_gate": stability_gate, "stability_timer_new": stab_timer,
        "stability_stable_predicate": bool(stable),
        "organization_build": organization_build, "resistance_recenter": recenter,
        "impulse_loss": impulse_loss, "rate_loss": rate_loss,
        "burst_ewma_new": burst_ewma, "flow_exposure_new": flow_exp,
        "activation_exposure_new": act_exp, "extent_e_new": extent_e,
        "regional_b": regional_b, "abs_throughput": abs_throughput,
        "susceptibility_terms": {
            "memory": memory_susceptibility, "depth": depth_susceptibility,
            "baseline": baseline_susceptibility,
        },
    }
    return post, terms
