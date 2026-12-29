"""
java_faithful_substrate.py
==========================

Bit-exact Python replica of the UTD production substrate core (Java, package com.utdmod.tension).

This module is a line-by-line port of the authoritative Java files:

    ParameterSet.java          -> JParams
    FieldDerivative.java       -> compute_unified / _field_organization / _field_erosion /
                                  _memory_formation / _memory_decay_rate
    SubstrateState.java        -> State.apply_unified_field_step / ramp_gate
    SubstrateTransport.java    -> accumulate_edge_flux / compute_incoming /
                                  compute_absolute_throughput / _transport_modifier
    SpatialStencil.java        -> Stencil.from_neighbors
    RegionalBaseline.java      -> persistent_contribution / moore_neighborhood_target
    FieldStepContext.java      -> Ctx
    ProductionEpochScheduler   -> Grid.integrate  (divisor = 1 => synchronous-equivalent path)

Every arithmetic expression preserves the Java operation order. No equations, coefficients, gates
or thresholds are altered. The AWE-3 endogenous ecological coupling is disabled (EndogenousSource
.NONE), matching the production default.

The companion Java reference harness lives in scripts/java_ref and is used to PROVE parity.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Tuple

Pos = Tuple[int, int]


# ------------------------------------------------------------------------------------------------
# ParameterSet.java  (defaults only; gameplay tuning is disabled in production)
# ------------------------------------------------------------------------------------------------
@dataclass
class JParams:
    # transport / activation
    v2TransportGain: float = 0.08
    v2MemoryInfluence: float = 2.0
    v2MemoryEffectK: float = 0.1
    v3DepthTransportGain: float = 0.20
    v3DistanceDecay: float = 1.0
    v3FieldDepthRadius: float = 0.0
    v3FieldDepthEffectK: float = 0.1
    v3DepthGradientGain: float = 0.12
    # memory
    memoryFormationGain: float = 0.02
    memoryMaximum: float = 2.0
    memoryFormationThreshold: float = 0.012
    memoryDiffusionGain: float = 0.002
    memoryDepthRetentionGain: float = 0.8
    memoryDecayRate: float = 0.0002
    memoryQualificationSeconds: float = 10.0
    memoryFormationRampSeconds: float = 5.0
    # depth
    depthMaximum: float = 2.0
    depthCapacityFromMemory: float = 1.0
    depthErosionGain: float = 0.03
    v3FieldDepthDecay: float = 0.00002
    v3FieldDepthDiffusionGain: float = 0.0002
    depthSelfDamping: float = 0.0001
    # clamp
    v2ClampMax: float = 4.0
    # structural resistance
    sResistanceRho: float = 0.60
    sNeutral: float = 0.5
    sBuildGain: float = 0.0015
    sImpulseGain: float = 12.0
    sImpulseThreshold: float = 0.060
    sBurstGain: float = 1.5
    sBurstRateThreshold: float = 0.04
    sBurstEwmaTauSeconds: float = 5.0
    sStabilityQualificationSeconds: float = 120.0
    sStabilityRampSeconds: float = 180.0
    sStableActivationMin: float = 0.08
    sStableActivationMax: float = 1.0
    sStableMemoryMin: float = 0.03
    sStableDepthMin: float = 0.05
    # integration cadence
    INTEGRATION_DT_SECONDS: float = 0.25
    # exposures
    activationExposureTauSeconds: float = 30.0
    flowExposureTauSeconds: float = 20.0
    # depth ledger gains
    depthLedgerActivationGain: float = 0.00020
    depthLedgerMemoryGain: float = 0.00005
    depthLedgerFlowGain: float = 0.00010
    depthLedgerOrganizationGain: float = 0.0020
    depthLedgerBaselineGain: float = 0.00005
    depthLedgerAspectGain: float = 0.00008
    depthLedgerExtentGain: float = 1.5e-4
    extentK: float = 10000.0
    # aspect
    aspectSusceptibilityGain: float = 0.05
    baselineAspectHistoryWeight: float = 0.15
    # baseline local / regional
    baselineLocalDriveGain: float = 0.02
    baselineLocalActivationWeight: float = 0.25
    baselineLocalMemoryWeight: float = 0.45
    baselineLocalDepthWeight: float = 0.30
    baselineRegionalPullRate: float = 0.002
    baselineSelfDamping: float = 0.01
    v2BaselineRelaxation: float = 0.0005
    baselineRegionRadius: int = 1
    # AWE-3
    substrateEcologicalStructuralResistanceEnabled: bool = False

    @property
    def sRecenterRate(self) -> float:
        return 1.0 / (6.0 * 3600.0 / self.INTEGRATION_DT_SECONDS)


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def ramp_gate(timer_seconds: float, qualify_seconds: float, ramp_seconds: float) -> float:
    if timer_seconds < qualify_seconds:
        return 0.0
    ramp = max(1e-6, ramp_seconds)
    return min(1.0, (timer_seconds - qualify_seconds) / ramp)


# ------------------------------------------------------------------------------------------------
# FieldStepContext.java
# ------------------------------------------------------------------------------------------------
@dataclass
class Ctx:
    memoryFormationGate: float
    stabilityFormationGate: float
    burstEwma: float
    coherenceGate: float
    discreteImpulse: float
    activationExposure: float
    flowExposure: float
    regionalBaselineTarget: float
    aspectExposure: float = 0.0
    extent: float = 0.0

    def __post_init__(self):
        self.memoryFormationGate = _clamp01(self.memoryFormationGate)
        self.stabilityFormationGate = _clamp01(self.stabilityFormationGate)
        self.burstEwma = max(0.0, self.burstEwma)
        self.coherenceGate = _clamp01(self.coherenceGate)
        self.discreteImpulse = max(0.0, self.discreteImpulse)
        self.activationExposure = max(0.0, self.activationExposure)
        self.flowExposure = max(0.0, self.flowExposure)
        self.regionalBaselineTarget = max(0.0, self.regionalBaselineTarget)
        self.aspectExposure = _clamp01(self.aspectExposure)
        self.extent = _clamp01(self.extent)


# ------------------------------------------------------------------------------------------------
# SpatialStencil.java
# ------------------------------------------------------------------------------------------------
@dataclass
class Stencil:
    activationGradient: float = 0.0
    memoryGradient: float = 0.0
    depthGradient: float = 0.0
    baselineGradient: float = 0.0
    activationLaplacian: float = 0.0
    memoryLaplacian: float = 0.0
    depthLaplacian: float = 0.0
    baselineLaplacian: float = 0.0
    activationCurvature: float = 0.0
    memoryCurvature: float = 0.0
    depthCurvature: float = 0.0
    baselineCurvature: float = 0.0

    @staticmethod
    def from_neighbors(pos: Pos, center: "State",
                       states: Dict[Pos, "State"]) -> "Stencil":
        A, M, D, B = center.activation, center.memory, center.fieldDepth, center.baseline
        sumA = sumM = sumD = sumB = 0.0
        maxDiffA = maxDiffM = maxDiffD = maxDiffB = 0.0
        count = 0
        neighbors = ((0, -1), (0, 1), (-1, 0), (1, 0))
        for dx, dz in neighbors:
            nb = states.get((pos[0] + dx, pos[1] + dz))
            if nb is None:
                continue
            nA, nM, nD, nB = nb.activation, nb.memory, nb.fieldDepth, nb.baseline
            sumA += nA
            sumM += nM
            sumD += nD
            sumB += nB
            maxDiffA = max(maxDiffA, abs(nA - A))
            maxDiffM = max(maxDiffM, abs(nM - M))
            maxDiffD = max(maxDiffD, abs(nD - D))
            maxDiffB = max(maxDiffB, abs(nB - B))
            count += 1
        s = Stencil()
        s.activationGradient = maxDiffA
        s.memoryGradient = maxDiffM
        s.depthGradient = maxDiffD
        s.baselineGradient = maxDiffB
        if count > 0:
            s.activationLaplacian = (sumA / count) - A
            s.memoryLaplacian = (sumM / count) - M
            s.depthLaplacian = (sumD / count) - D
            s.baselineLaplacian = (sumB / count) - B
        s.activationCurvature = -s.activationLaplacian
        s.memoryCurvature = -s.memoryLaplacian
        s.depthCurvature = -s.depthLaplacian
        s.baselineCurvature = -s.baselineLaplacian
        return s


# ------------------------------------------------------------------------------------------------
# SubstrateTransport.java
# ------------------------------------------------------------------------------------------------
def _depth_modulation(depth: float, p: JParams) -> float:
    saturating_depth = max(0.0, depth)
    depth_scale = max(1e-6, p.v3FieldDepthEffectK)
    return min(1.0, saturating_depth / (saturating_depth + depth_scale))


def _depth_feedback(depth: float, p: JParams) -> float:
    depth_scale = max(1e-6, p.v3FieldDepthEffectK)
    return min(1.0, depth / (depth + depth_scale))


def _transport_modifier(activation, memory, depth, baseline,
                        neighborActivation, neighborMemory, neighborDepth, neighborBaseline,
                        p: JParams) -> float:
    local_state = activation + 0.35 * memory + 0.20 * depth + 0.15 * baseline
    neighbor_state = neighborActivation + 0.35 * neighborMemory + 0.20 * neighborDepth + 0.15 * neighborBaseline
    state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_state - local_state)
    local_energy = _sigmoid(local_state)
    neighbor_energy = _sigmoid(neighbor_state)
    depth_feedback = _depth_feedback(depth, p)
    state_term = 0.20 + 0.20 * local_energy + 0.20 * neighbor_energy + 0.10 * state_compatibility - 0.08 * depth_feedback
    return _clamp(state_term, 0.10, 1.20)


def _accumulate_edge_flux(pos: Pos, center: "State", p: JParams,
                          lookup: Callable[[Pos], Optional["State"]],
                          absolute: bool) -> float:
    A, M, C, B = center.activation, center.memory, center.fieldDepth, center.baseline
    accum = 0.0
    max_search_radius = 1 + int(math.floor(p.v3FieldDepthRadius))
    for dz in range(-max_search_radius, max_search_radius + 1):
        for dx in range(-max_search_radius, max_search_radius + 1):
            if dx == 0 and dz == 0:
                continue
            distance = math.hypot(dx, dz)
            if distance > max_search_radius:
                continue
            neighbor = lookup((pos[0] + dx, pos[1] + dz))
            if neighbor is None:
                continue
            nA, nM, nC, nB = neighbor.activation, neighbor.memory, neighbor.fieldDepth, neighbor.baseline

            source_radius = 1 + int(math.floor(p.v3FieldDepthRadius * nC / (nC + p.v3FieldDepthEffectK)))
            dest_radius = 1 + int(math.floor(p.v3FieldDepthRadius * C / (C + p.v3FieldDepthEffectK)))
            mutual_radius = min(source_radius, dest_radius)
            if distance > mutual_radius:
                continue

            neighbor_stim = nA / (1.0 + nA)
            neighbor_stim *= (1.0 + p.v2MemoryInfluence * (nM / (nM + p.v2MemoryEffectK)))
            local_stim = A / (1.0 + A)
            local_stim *= (1.0 + p.v2MemoryInfluence * (M / (M + p.v2MemoryEffectK)))

            if p.v3DistanceDecay > 0.0:
                weight = math.exp(-distance / p.v3DistanceDecay)
            else:
                weight = 1.0 / (1.0 + distance)

            depth_diff_from = max(0.0, nC - C)
            depth_diff_to = max(0.0, C - nC)
            gradient_boost = 1.0 + p.v3DepthGradientGain * (depth_diff_from + depth_diff_to) * 0.5

            state_modifier = _transport_modifier(A, M, C, B, nA, nM, nC, nB, p)
            state_modifier_reverse = _transport_modifier(nA, nM, nC, nB, A, M, C, B, p)
            sym_state_modifier = (state_modifier + state_modifier_reverse) * 0.5

            k_ij = neighbor_stim * weight * gradient_boost * sym_state_modifier
            k_ji = local_stim * weight * gradient_boost * sym_state_modifier
            conductance = (k_ij + k_ji) * 0.5
            flux = conductance * (nA - A)
            accum += abs(flux) if absolute else flux
    return accum


def _apply_local_incoming_modifiers(pairwise_net_flux: float, activation: float,
                                    field_depth: float, p: JParams) -> float:
    net = pairwise_net_flux * p.v2TransportGain
    net *= (1.0 - activation / (1.0 + activation))
    net *= (1.0 + p.v3DepthTransportGain * _depth_modulation(field_depth, p))
    return net


def compute_incoming(pos: Pos, center: "State", p: JParams,
                     lookup: Callable[[Pos], Optional["State"]]) -> float:
    pairwise = _accumulate_edge_flux(pos, center, p, lookup, False)
    return _apply_local_incoming_modifiers(pairwise, center.activation, center.fieldDepth, p)


def compute_absolute_throughput(pos: Pos, center: "State", p: JParams,
                                lookup: Callable[[Pos], Optional["State"]]) -> float:
    abs_flux = _accumulate_edge_flux(pos, center, p, lookup, True)
    abs_flux *= p.v2TransportGain
    abs_flux *= (1.0 + p.v3DepthTransportGain * _depth_modulation(center.fieldDepth, p))
    return abs_flux


# ------------------------------------------------------------------------------------------------
# FieldDerivative.java
# ------------------------------------------------------------------------------------------------
def _field_organization(activation, baseline, depth, stencil: Stencil,
                        external, transport, p: JParams) -> float:
    spatial_coherence = 1.0 / (1.0 + abs(stencil.activationLaplacian))
    transport_efficiency = transport / (1.0 + transport)
    flow_alignment = 1.0 / (1.0 + abs(stencil.activationGradient - max(0.0, transport)))
    neighborhood_agreement = 1.0 / (1.0 + abs(stencil.activationGradient))
    structural_smoothness = 1.0 / (1.0 + abs(stencil.depthGradient))
    organization = (0.30 * spatial_coherence
                    + 0.25 * transport_efficiency
                    + 0.20 * flow_alignment
                    + 0.15 * neighborhood_agreement
                    + 0.10 * structural_smoothness)
    return _clamp(organization, 0.0, 1.0)


def _field_erosion(activation, baseline, depth, stencil: Stencil,
                   external, transport, p: JParams) -> float:
    local_disorder = min(1.0, abs(stencil.activationLaplacian) + abs(stencil.memoryLaplacian))
    fragmentation = min(1.0, abs(stencil.activationGradient) + abs(stencil.memoryGradient))
    rapid_fluctuation = min(1.0, abs(stencil.activationCurvature) + abs(stencil.memoryCurvature))
    erosion = 0.45 * local_disorder + 0.35 * fragmentation + 0.20 * rapid_fluctuation
    return _clamp(erosion, 0.0, 1.0)


def _memory_formation(activation, baseline, depth, p: JParams) -> float:
    activation_drive = max(0.0, activation - p.memoryFormationThreshold)
    if activation_drive <= 0.0:
        return 0.0
    depth_modulation = 1.0 + p.memoryDepthRetentionGain * min(1.0, depth / (1.0 + depth))
    normalized_drive = activation_drive / (1.0 + activation_drive)
    return p.memoryFormationGain * normalized_drive * depth_modulation


def _memory_decay_rate(depth, p: JParams) -> float:
    retention = 1.0 / (1.0 + p.memoryDepthRetentionGain * max(0.0, depth))
    return p.memoryDecayRate * retention


@dataclass
class Deriv:
    dA: float
    dM: float
    dD: float
    dB: float
    dS: float


def compute_unified(A, M, D, B, S, stencil: Stencil, external, transport, p: JParams,
                    ctx: Ctx) -> Deriv:
    # ---- Structural resistance attenuation to external input only ----
    effective_external = external * (1.0 - p.sResistanceRho * S)

    memory_susceptibility = M / (1.0 + M)
    depth_susceptibility = D / (1.0 + D)
    baseline_susceptibility = B / (1.0 + B)

    # ---- Activation ----
    diffusion_a = p.v3DepthTransportGain * stencil.activationLaplacian
    aspect_gate = ctx.aspectExposure / (1.0 + ctx.aspectExposure)
    susceptibility = (0.15
                      + 0.35 * memory_susceptibility
                      + 0.20 * depth_susceptibility
                      + 0.20 * baseline_susceptibility
                      + p.aspectSusceptibilityGain * aspect_gate)
    input_drive = effective_external * susceptibility
    transport_drive = transport + 0.35 * diffusion_a
    response_gain = 0.70 + 0.20 * memory_susceptibility + 0.15 * depth_susceptibility
    dissipation = ((0.015 + 0.025 * memory_susceptibility + 0.020 * depth_susceptibility) * A
                   + 0.04 * A * A)
    dA = response_gain * input_drive + 0.75 * transport_drive - dissipation

    # ---- Memory ----
    activation_peak_strength = (max(0.0, -stencil.activationLaplacian)
                                / (0.1 + abs(stencil.activationLaplacian)))
    formation = (_memory_formation(A, B, D, p)
                 * (0.30 + 0.70 * activation_peak_strength)
                 * ctx.memoryFormationGate)
    saturation = (1.0 - (M / max(1e-6, p.memoryMaximum))) * formation
    activity_forgetting_factor = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
    decay_shape_factor = 0.3 + 0.7 * (1.0 - (M / max(1e-6, p.memoryMaximum)) ** 2)
    forgetting = (-0.4 * _memory_decay_rate(D, p) * M
                  * activity_forgetting_factor * decay_shape_factor)
    activity_gate_for_spatial_m = A / (1.0 + A)
    anti_diffusion = (-0.15 * p.memoryFormationGain
                      * activity_gate_for_spatial_m
                      * stencil.memoryLaplacian)
    diffusion_m = 0.25 * p.memoryDiffusionGain * stencil.memoryLaplacian
    dM = saturation + forgetting + anti_diffusion + diffusion_m

    # ---- Field Depth ----
    organization = _field_organization(A, B, D, stencil, external, transport, p)
    erosion = _field_erosion(A, B, D, stencil, external, transport, p)
    activity_gate = A / (1.0 + A)
    memory_gate = M / (1.0 + M)
    dynamic_dmax = p.depthMaximum + p.depthCapacityFromMemory * memory_gate
    growth_factor = max(0.0, 1.0 - D / max(1e-6, dynamic_dmax))
    baseline_persistence = 0.2 * activity_gate + 0.8 * memory_gate

    a_exp = ctx.activationExposure
    f_exp = ctx.flowExposure
    a_exp_sat = a_exp / (1.0 + a_exp)
    flow_norm = f_exp / (f_exp + 0.002)
    flow_sat = flow_norm / (1.0 + flow_norm)
    aspect_sat = ctx.aspectExposure / (1.0 + ctx.aspectExposure)

    ledger = (p.depthLedgerActivationGain * a_exp_sat
              + p.depthLedgerMemoryGain * memory_gate
              + p.depthLedgerFlowGain * flow_sat
              + p.depthLedgerAspectGain * aspect_sat
              + p.depthLedgerExtentGain * ctx.extent
              + p.depthLedgerOrganizationGain * organization * activity_gate
              + p.depthLedgerBaselineGain
                * (ctx.regionalBaselineTarget / (1.0 + ctx.regionalBaselineTarget))
                * baseline_persistence)

    depth_decay = (p.v3FieldDepthDecay * D
                   + p.depthSelfDamping * D
                   + p.depthErosionGain * erosion * (D / (0.25 + D)))
    depth_diffusion = p.v3FieldDepthDiffusionGain * stencil.depthLaplacian
    dD = ledger * growth_factor - depth_decay + depth_diffusion

    # ---- Baseline ----
    local_drive = p.baselineLocalDriveGain * (
        p.baselineLocalActivationWeight * (A / (1.0 + A))
        + p.baselineLocalMemoryWeight * (M / (1.0 + M))
        + p.baselineLocalDepthWeight * (D / (1.0 + D)))
    regional_pull = (ctx.regionalBaselineTarget - B) * p.baselineRegionalPullRate
    decay_b = -p.v2BaselineRelaxation * B - p.baselineSelfDamping * B
    dB = local_drive + regional_pull + decay_b

    # ---- Structural Resistance ----
    organisation = min(M / (1.0 + M), D / (1.0 + D))
    impulse = ctx.discreteImpulse
    impulse_excess = max(0.0, impulse - p.sImpulseThreshold)
    impulse_loss = p.sImpulseGain * impulse_excess * impulse_excess
    burst_excess = max(0.0, ctx.burstEwma - p.sBurstRateThreshold)
    rate_loss = p.sBurstGain * burst_excess * burst_excess
    organization_build = (p.sBuildGain * organisation
                          * ctx.stabilityFormationGate * ctx.coherenceGate * (1.0 - S))
    recenter = -(S - p.sNeutral) * p.sRecenterRate
    dS = organization_build + recenter - impulse_loss - rate_loss

    return Deriv(dA, dM, dD, dB, dS)


# ------------------------------------------------------------------------------------------------
# RegionalBaseline.java
# ------------------------------------------------------------------------------------------------
def persistent_contribution(state: "State") -> float:
    if state is None:
        return 0.0
    norm_m = state.memory / (1.0 + state.memory)
    norm_d = state.fieldDepth / (1.0 + state.fieldDepth)
    fragility = max(0.0, 0.5 - state.structuralResistance) * 2.0
    return 0.40 * norm_m + 0.40 * norm_d + 0.20 * fragility


def moore_neighborhood_target(pos: Pos, center: "State",
                              lookup: Callable[[Pos], Optional["State"]],
                              radius: int) -> float:
    fallback = persistent_contribution(center)
    if pos is None or center is None or lookup is None or radius < 0:
        return fallback
    total = 0.0
    n = 0
    for dz in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            sample_pos = (pos[0] + dx, pos[1] + dz)
            if dx == 0 and dz == 0:
                sample = center
            else:
                sample = lookup(sample_pos)
            if sample is None:
                continue
            total += persistent_contribution(sample)
            n += 1
    return fallback if n == 0 else total / n


# ------------------------------------------------------------------------------------------------
# SubstrateState.java
# ------------------------------------------------------------------------------------------------
@dataclass
class State:
    activation: float = 0.0
    memory: float = 0.0
    transport: float = 0.0
    fieldDepth: float = 0.0
    baseline: float = 0.0
    externalInput: float = 0.0
    structuralResistance: float = 0.5
    memoryTimerSeconds: float = 0.0
    stabilityTimerSeconds: float = 0.0
    burstEwma: float = 0.0
    activationExposure: float = 0.0
    flowExposure: float = 0.0
    extentE: float = 0.0

    def copy(self) -> "State":
        return State(self.activation, self.memory, self.transport, self.fieldDepth, self.baseline,
                     self.externalInput, self.structuralResistance,
                     self.memoryTimerSeconds, self.stabilityTimerSeconds, self.burstEwma,
                     self.activationExposure, self.flowExposure, self.extentE)

    def apply_unified_field_step(self, externalInput: float, incomingTransport: float,
                                 absoluteThroughput: float, regionalBaselineTarget: float,
                                 aspectExposure: float, stencil: Stencil, p: JParams,
                                 extentAccruedBlocks: float) -> None:
        # Extent ledger (bounded monotone accumulator).
        extent_delta = max(0.0, extentAccruedBlocks)
        if extent_delta > 0.0:
            k = max(1.0, p.extentK)
            self.extentE = 1.0 - (1.0 - self.extentE) * math.exp(-extent_delta / k)
            if self.extentE > 1.0:
                self.extentE = 1.0

        prevA, prevM, prevD = self.activation, self.memory, self.fieldDepth
        prevB, prevS = self.baseline, self.structuralResistance

        dt = p.INTEGRATION_DT_SECONDS
        impulse = max(0.0, externalInput)
        abs_flow = max(0.0, absoluteThroughput)

        alpha = min(1.0, dt / max(1e-6, p.sBurstEwmaTauSeconds))
        self.burstEwma = self.burstEwma + (impulse - self.burstEwma) * alpha

        alpha_a = min(1.0, dt / max(1e-6, p.activationExposureTauSeconds))
        self.activationExposure = self.activationExposure + (prevA - self.activationExposure) * alpha_a
        alpha_f = min(1.0, dt / max(1e-6, p.flowExposureTauSeconds))
        self.flowExposure = self.flowExposure + (abs_flow - self.flowExposure) * alpha_f

        if prevA >= p.memoryFormationThreshold:
            self.memoryTimerSeconds += dt
        else:
            self.memoryTimerSeconds = 0.0
        memory_gate = ramp_gate(self.memoryTimerSeconds,
                                p.memoryQualificationSeconds, p.memoryFormationRampSeconds)

        stable = (prevA >= p.sStableActivationMin
                  and prevA <= p.sStableActivationMax
                  and prevM >= p.sStableMemoryMin
                  and prevD >= p.sStableDepthMin
                  and self.burstEwma < p.sBurstRateThreshold)
        if stable:
            self.stabilityTimerSeconds += dt
        else:
            self.stabilityTimerSeconds = 0.0
        stability_gate = ramp_gate(self.stabilityTimerSeconds,
                                   p.sStabilityQualificationSeconds, p.sStabilityRampSeconds)

        disorder = _field_erosion(prevA, prevB, prevD, stencil, externalInput, incomingTransport, p)
        coherence_gate = 1.0 / (1.0 + disorder)

        ctx = Ctx(memory_gate, stability_gate, self.burstEwma, coherence_gate, impulse,
                  self.activationExposure, self.flowExposure, max(0.0, regionalBaselineTarget),
                  max(0.0, aspectExposure), self.extentE)

        deriv = compute_unified(prevA, prevM, prevD, prevB, prevS, stencil,
                                externalInput, incomingTransport, p, ctx)

        self.activation = _clamp(prevA + deriv.dA, 0.0, p.v2ClampMax)
        self.memory = _clamp(prevM + deriv.dM, 0.0, p.v2ClampMax)
        self.fieldDepth = _clamp(prevD + deriv.dD, 0.0, p.v2ClampMax)
        self.baseline = _clamp(prevB + deriv.dB, 0.0, p.v2ClampMax)
        self.structuralResistance = _clamp(prevS + deriv.dS, 0.0, 1.0)
        self.transport = max(0.0, incomingTransport)
        self.externalInput = externalInput

    def integrate_copy(self, externalInput, incomingTransport, absoluteThroughput,
                       regionalBaselineTarget, aspectExposure, stencil, p, extentAccruedBlocks) -> "State":
        nxt = self.copy()
        nxt.apply_unified_field_step(externalInput, incomingTransport, absoluteThroughput,
                                     regionalBaselineTarget, aspectExposure, stencil, p,
                                     extentAccruedBlocks)
        return nxt


# ------------------------------------------------------------------------------------------------
# ProductionEpochScheduler  (divisor = 1 => synchronous-equivalent integration)
# ------------------------------------------------------------------------------------------------
class Grid:
    """A grid of chunks integrated synchronously, mirroring ProductionEpochScheduler."""

    def __init__(self, coords, p: Optional[JParams] = None):
        self.p = p or JParams()
        self.states: Dict[Pos, State] = {c: State() for c in coords}
        self.coords = list(coords)

    def integrate(self, impulse_fn: Callable[[Pos], float],
                  extent_fn: Callable[[Pos], float]) -> None:
        # Frozen snapshot (reads never see partially-updated neighbours).
        snapshot = {pos: st.copy() for pos, st in self.states.items()}
        lookup = snapshot.get
        staged: Dict[Pos, State] = {}
        for pos in self.coords:
            cur = snapshot[pos]
            stencil = Stencil.from_neighbors(pos, cur, snapshot)
            incoming = compute_incoming(pos, cur, self.p, lookup)
            abs_throughput = compute_absolute_throughput(pos, cur, self.p, lookup)
            regional_b = moore_neighborhood_target(pos, cur, lookup, self.p.baselineRegionRadius)
            external = impulse_fn(pos)
            extent_blocks = extent_fn(pos)
            staged[pos] = cur.integrate_copy(external, incoming, abs_throughput, regional_b,
                                             0.0, stencil, self.p, extent_blocks)
        self.states = staged


# ------------------------------------------------------------------------------------------------
# Harness replay (must match scripts/java_ref/src/harness/Harness.java exactly)
# ------------------------------------------------------------------------------------------------
N = 3
EPOCHS = 200


def _impulse_at(scenario: str, epoch: int, x: int, z: int) -> float:
    if scenario == "mining":
        if x == 1 and z == 1 and 10 <= epoch < 40:
            return 0.042
        if x == 2 and z == 1 and 60 <= epoch < 90:
            return 0.020
        if x == 1 and z == 1 and epoch == 120:
            return 0.500
        return 0.0
    if scenario == "sparse":
        if x == 1 and z == 1 and 10 <= epoch < 70 and epoch % 5 == 0:
            return 0.042
        if x == 2 and z == 1 and 60 <= epoch < 120 and epoch % 5 == 2:
            return 0.020
        return 0.0
    if scenario == "stress":
        frac = _hash_frac(epoch * 131 + 7, x, z)
        if frac < 0.35:
            return 0.0
        mag = round(frac * 1000.0) / 1000.0
        return mag * 0.042
    if scenario == "stable":
        if x == 1 and z == 1 and epoch >= 10 and epoch < EPOCHS - 5:
            return 0.030
        return 0.0
    return 0.0


def _hash_frac(a: int, x: int, z: int) -> float:
    """Deterministic pseudo-random hash in [0,1), identical across Java and Python."""
    r = math.sin(float(a * 12.9898 + x * 78.233 + z * 37.719)) * 43758.5453
    return r - math.floor(r)


def _extent_at(scenario: str, epoch: int, x: int, z: int) -> float:
    if scenario == "mining":
        return 1.0 if (x == 1 and z == 1 and 10 <= epoch < 40) else 0.0
    if scenario == "sparse":
        return 1.0 if (x == 1 and z == 1 and 10 <= epoch < 70 and epoch % 5 == 0) else 0.0
    if scenario == "stress":
        frac = _hash_frac(epoch * 197 + 3, x, z)
        return 1.0 if frac < 0.5 else 0.0
    if scenario == "stable":
        return 1.0 if (x == 1 and z == 1 and epoch >= 10 and epoch < EPOCHS - 5) else 0.0
    return 0.0


def run_scenario(scenario: str, out_path: str, epochs: int = EPOCHS, n: int = N) -> None:
    global EPOCHS, N
    EPOCHS, N = epochs, n
    coords = [(x, z) for x in range(N) for z in range(N)]
    grid = Grid(coords)
    with open(out_path, "w") as f:
        f.write("epoch,x,z,A,M,D,B,S,memTimer,stabTimer,burstEwma,aExp,fExp,extent\n")
        _dump(f, grid, 0)
        for e in range(1, EPOCHS + 1):
            grid.integrate(lambda pos, e=e, s=scenario: _impulse_at(s, e, pos[0], pos[1]),
                           lambda pos, e=e, s=scenario: _extent_at(s, e, pos[0], pos[1]))
            _dump(f, grid, e)
    print(f"Wrote {out_path} ({EPOCHS + 1} epochs x {len(coords)} chunks)")


def _dump(f, grid: Grid, epoch: int) -> None:
    for x in range(N):
        for z in range(N):
            s = grid.states[(x, z)]
            f.write("%d,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n" % (
                epoch, x, z,
                s.activation, s.memory, s.fieldDepth, s.baseline, s.structuralResistance,
                s.memoryTimerSeconds, s.stabilityTimerSeconds, s.burstEwma,
                s.activationExposure, s.flowExposure, s.extentE))


if __name__ == "__main__":
    import sys
    scen = sys.argv[1] if len(sys.argv) > 1 else "mining"
    out = sys.argv[2] if len(sys.argv) > 2 else f"py_traj_{scen}.csv"
    ep = int(sys.argv[3]) if len(sys.argv) > 3 else EPOCHS
    nn = int(sys.argv[4]) if len(sys.argv) > 4 else N
    run_scenario(scen, out, ep, nn)
