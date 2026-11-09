"""
Phase A1: Zero-Input Baseline Dynamics Characterization

Objective: Determine the actual long-run behavior of the four-variable substrate
(A=activation, M=memory, D=field depth, B=baseline) when no external perturbations are applied.

This script replicates the production FieldDerivative.computeUnified() implementation
exactly, then runs 50,000 integration steps from initial state A=M=D=B=0 with zero
external input and zero transport.
"""

import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class FieldDerivative:
    dActivation: float
    dMemory: float
    dDepth: float
    dBaseline: float


@dataclass
class SpatialStencil:
    """Represents spatial derivatives from neighboring chunks."""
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


@dataclass
class ParameterSet:
    """Production parameters from ParameterSet.java constructor."""
    v2TransportGain: float = 0.08
    v2ActivationDecay: float = 0.45
    v2MemoryInfluence: float = 2.0
    v2MemoryEffectK: float = 0.1
    memoryFormationGain: float = 0.02
    memoryMaximum: float = 2.0
    depthMaximum: float = 2.0
    depthCapacityFromMemory: float = 1.0
    memoryFormationThreshold: float = 0.05
    memoryDiffusionGain: float = 0.002
    memoryDepthRetentionGain: float = 0.8
    memoryDecayRate: float = 0.001
    v2ClampMax: float = 4.0
    v3FieldDepthGain: float = 0.005
    depthGrowthGain: float = 0.04
    depthErosionGain: float = 0.03
    v3FieldDepthDecay: float = 0.0005
    v3FieldDepthRadius: float = 0.0
    v3DistanceDecay: float = 1.0
    v3FieldDepthEffectK: float = 0.1
    v3FieldDepthDiffusionGain: float = 0.0002
    v3DepthSensitivity: float = 0.35
    v3DepthRecoveryGain: float = 0.25
    v3DepthMemoryRetentionGain: float = 0.20
    v3DepthTransportGain: float = 0.20
    v3DepthGradientGain: float = 0.12
    v3ActivationBistabilityGain: float = 0.65
    v3MemorySynchronizationGain: float = 0.012
    v3TransportStateGain: float = 0.20
    v2BaselineRelaxation: float = 0.0005
    v2BaselineResting: float = 0.02


def clamp(value: float, min_val: float, max_val: float) -> float:
    return max(min_val, min(value, max_val))


def computeMemoryFormation(activation: float, baseline: float, depth: float, params: ParameterSet) -> float:
    """From FieldDerivative.java line 172-180"""
    activationDrive = max(0.0, activation - params.memoryFormationThreshold)
    if activationDrive <= 0.0:
        return 0.0
    depthModulation = 1.0 + params.memoryDepthRetentionGain * min(1.0, depth / (1.0 + depth))
    normalizedDrive = activationDrive / (1.0 + activationDrive)
    return params.memoryFormationGain * normalizedDrive * depthModulation


def computeMemoryDecayRate(depth: float, params: ParameterSet) -> float:
    """From FieldDerivative.java line 182-185"""
    retention = 1.0 / (1.0 + params.memoryDepthRetentionGain * max(0.0, depth))
    return params.memoryDecayRate * retention


def computeFieldOrganization(activation: float, baseline: float, depth: float,
                            stencil: SpatialStencil, external: float, transport: float,
                            params: ParameterSet) -> float:
    """From FieldDerivative.java line 144-158"""
    spatialCoherence = 1.0 / (1.0 + abs(stencil.activationLaplacian))
    transportEfficiency = transport / (1.0 + transport)
    flowAlignment = 1.0 / (1.0 + abs(stencil.activationGradient - max(0.0, transport)))
    neighborhoodAgreement = 1.0 / (1.0 + abs(stencil.activationGradient))
    structuralSmoothness = 1.0 / (1.0 + abs(stencil.depthGradient))
    
    organization = (0.30 * spatialCoherence
                  + 0.25 * transportEfficiency
                  + 0.20 * flowAlignment
                  + 0.15 * neighborhoodAgreement
                  + 0.10 * structuralSmoothness)
    return clamp(organization, 0.0, 1.0)


def computeFieldErosion(activation: float, baseline: float, depth: float,
                       stencil: SpatialStencil, external: float, transport: float) -> float:
    """From FieldDerivative.java line 160-170"""
    localDisorder = min(1.0, abs(stencil.activationLaplacian) + abs(stencil.memoryLaplacian))
    fragmentation = min(1.0, abs(stencil.activationGradient) + abs(stencil.memoryGradient))
    rapidFluctuation = min(1.0, abs(stencil.activationCurvature) + abs(stencil.memoryCurvature))
    
    erosion = (0.45 * localDisorder
              + 0.35 * fragmentation
              + 0.20 * rapidFluctuation)
    return clamp(erosion, 0.0, 1.0)


def computeUnified(A: float, M: float, D: float, B: float,
                  stencil: SpatialStencil, external: float, transport: float,
                  params: ParameterSet) -> FieldDerivative:
    """
    Canonical unified field derivative from FieldDerivative.java line 40-142.
    This is a direct port of the production implementation.
    """
    # ---- Shared susceptibility terms ----
    memorySusceptibility = M / (1.0 + M)
    depthSusceptibility = D / (1.0 + D)
    baselineSusceptibility = B / (1.0 + B)
    
    # ---- Activation (A) ----
    diffusionA = params.v3DepthTransportGain * stencil.activationLaplacian
    susceptibility = (0.15
                     + 0.35 * memorySusceptibility
                     + 0.20 * depthSusceptibility
                     + 0.20 * baselineSusceptibility)
    inputDrive = external * susceptibility
    transportDrive = transport + 0.35 * diffusionA
    responseGain = (0.70
                  + 0.20 * memorySusceptibility
                  + 0.15 * depthSusceptibility)
    dissipation = ((0.015 + 0.025 * memorySusceptibility + 0.020 * depthSusceptibility) * A
                  + 0.04 * A * A)
    dA = responseGain * inputDrive + 0.75 * transportDrive - dissipation
    
    # ---- Memory (M) ----
    activationPeakStrength = max(0.0, -stencil.activationLaplacian) / (0.1 + abs(stencil.activationLaplacian))
    formation = computeMemoryFormation(A, B, D, params) * (0.30 + 0.70 * activationPeakStrength)
    saturation = (1.0 - (M / max(1e-6, params.memoryMaximum))) * formation
    activityForgettingFactor = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
    forgetting = -0.4 * computeMemoryDecayRate(D, params) * M * activityForgettingFactor
    
    activityGateForSpatialM = A / (1.0 + A)
    antiDiffusion = (-0.15 * params.memoryFormationGain
                   * activityGateForSpatialM
                   * stencil.memoryLaplacian)
    diffusionM = 0.25 * params.memoryDiffusionGain * stencil.memoryLaplacian
    
    dM = saturation + forgetting + antiDiffusion + diffusionM
    
    # ---- Field Depth (D) ----
    organization = computeFieldOrganization(A, B, D, stencil, external, transport, params)
    erosion = computeFieldErosion(A, B, D, stencil, external, transport)
    activityGate = A / (1.0 + A)
    memoryGate = M / (1.0 + M)
    dynamicDmax = params.depthMaximum + params.depthCapacityFromMemory * memoryGate
    growthFactor = max(0.0, 1.0 - D / max(1e-6, dynamicDmax))
    depthGrowth = (organization * activityGate
                  * (params.v3FieldDepthGain + params.depthGrowthGain)
                  * growthFactor)
    baselinePersistence = 0.2 * activityGate + 0.8 * memoryGate
    couplingD = (0.04 * (A / (1.0 + A)) * growthFactor
               + 0.02 * (M / (1.0 + M)) * growthFactor
               - 0.008 * D
               + 0.01 * (B / (1.0 + B)) * baselinePersistence * growthFactor)
    depthDecay = params.v3FieldDepthDecay * D + params.depthErosionGain * erosion
    depthDiffusion = params.v3FieldDepthDiffusionGain * stencil.depthLaplacian
    dD = couplingD + depthGrowth - depthDecay + depthDiffusion
    
    # ---- Baseline (B) ----
    baselineCouplingIn = (0.05 * (A / (1.0 + A))
                         + 0.02 * (M / (1.0 + M))
                         + 0.01 * (D / (1.0 + D)))
    decayB = -params.v2BaselineRelaxation * B
    restingRecovery = params.v2BaselineResting * (1.0 - B)
    dB = baselineCouplingIn - 0.03 * B + decayB + restingRecovery
    
    return FieldDerivative(dA, dM, dD, dB)


def integrate_step(A: float, M: float, D: float, B: float,
                  stencil: SpatialStencil, external: float, transport: float,
                  params: ParameterSet) -> Tuple[float, float, float, float]:
    """
    Euler integration step using production semantics from SubstrateState.java line 89-110.
    """
    deriv = computeUnified(A, M, D, B, stencil, external, transport, params)
    
    A_next = clamp(A + deriv.dActivation, 0.0, params.v2ClampMax)
    M_next = clamp(M + deriv.dMemory, 0.0, params.v2ClampMax)
    D_next = clamp(D + deriv.dDepth, 0.0, params.v2ClampMax)
    B_next = clamp(B + deriv.dBaseline, 0.0, params.v2ClampMax)
    
    return A_next, M_next, D_next, B_next


def run_zero_input_baseline(steps: int = 50000, sample_interval: int = 1000) -> List[dict]:
    """
    Run zero-input baseline experiment from A=M=D=B=0.
    
    Returns list of sample points with step count and all four variables.
    """
    params = ParameterSet()
    stencil = SpatialStencil()  # All zeros for isolated chunk
    external = 0.0
    transport = 0.0
    
    A, M, D, B = 0.0, 0.0, 0.0, 0.0
    
    samples = []
    max_A, max_M, max_D, max_B = 0.0, 0.0, 0.0, 0.0
    clamp_activated = False
    
    for step in range(steps + 1):
        if step % sample_interval == 0:
            samples.append({
                'step': step,
                'A': A,
                'M': M,
                'D': D,
                'B': B
            })
        
        # Track maxima
        max_A = max(max_A, A)
        max_M = max(max_M, M)
        max_D = max(max_D, D)
        max_B = max(max_B, B)
        
        # Check if clamp would activate
        if A >= params.v2ClampMax or M >= params.v2ClampMax or D >= params.v2ClampMax or B >= params.v2ClampMax:
            clamp_activated = True
        
        # Integrate
        A, M, D, B = integrate_step(A, M, D, B, stencil, external, transport, params)
    
    return samples, (max_A, max_M, max_D, max_B), clamp_activated


def analyze_equation_balance(A: float, M: float, D: float, B: float,
                             params: ParameterSet) -> dict:
    """
    Analyze the full balance of the baseline equation at a given state.
    Decomposes each derivative into its constituent terms.
    """
    stencil = SpatialStencil()
    external = 0.0
    transport = 0.0
    
    # Compute terms for A
    memorySusceptibility = M / (1.0 + M)
    depthSusceptibility = D / (1.0 + D)
    baselineSusceptibility = B / (1.0 + B)
    susceptibility = (0.15 + 0.35 * memorySusceptibility + 0.20 * depthSusceptibility + 0.20 * baselineSusceptibility)
    inputDrive = external * susceptibility
    transportDrive = transport
    responseGain = 0.70 + 0.20 * memorySusceptibility + 0.15 * depthSusceptibility
    dissipation = (0.015 + 0.025 * memorySusceptibility + 0.020 * depthSusceptibility) * A + 0.04 * A * A
    dA_terms = {
        'input_drive': inputDrive,
        'transport_drive': transportDrive,
        'response_gain': responseGain,
        'dissipation': -dissipation,
        'total': responseGain * inputDrive + 0.75 * transportDrive - dissipation
    }
    
    # Compute terms for M
    activationPeakStrength = max(0.0, -stencil.activationLaplacian) / (0.1 + abs(stencil.activationLaplacian))
    formation = computeMemoryFormation(A, B, D, params) * (0.30 + 0.70 * activationPeakStrength)
    saturation = (1.0 - (M / max(1e-6, params.memoryMaximum))) * formation
    activityForgettingFactor = 2.0 + 3.0 * (1.0 - min(1.0, max(0.0, A)))
    forgetting = -0.4 * computeMemoryDecayRate(D, params) * M * activityForgettingFactor
    activityGateForSpatialM = A / (1.0 + A)
    antiDiffusion = -0.15 * params.memoryFormationGain * activityGateForSpatialM * stencil.memoryLaplacian
    diffusionM = 0.25 * params.memoryDiffusionGain * stencil.memoryLaplacian
    dM_terms = {
        'formation': saturation,
        'forgetting': forgetting,
        'anti_diffusion': antiDiffusion,
        'diffusion': diffusionM,
        'total': saturation + forgetting + antiDiffusion + diffusionM
    }
    
    # Compute terms for D
    organization = computeFieldOrganization(A, B, D, stencil, external, transport, params)
    erosion = computeFieldErosion(A, B, D, stencil, external, transport)
    activityGate = A / (1.0 + A)
    memoryGate = M / (1.0 + M)
    dynamicDmax = params.depthMaximum + params.depthCapacityFromMemory * memoryGate
    growthFactor = max(0.0, 1.0 - D / max(1e-6, dynamicDmax))
    depthGrowth = organization * activityGate * (params.v3FieldDepthGain + params.depthGrowthGain) * growthFactor
    baselinePersistence = 0.2 * activityGate + 0.8 * memoryGate
    couplingD = (0.04 * (A / (1.0 + A)) * growthFactor
               + 0.02 * (M / (1.0 + M)) * growthFactor
               - 0.008 * D
               + 0.01 * (B / (1.0 + B)) * baselinePersistence * growthFactor)
    depthDecay = params.v3FieldDepthDecay * D + params.depthErosionGain * erosion
    depthDiffusion = params.v3FieldDepthDiffusionGain * stencil.depthLaplacian
    dD_terms = {
        'coupling': couplingD,
        'growth': depthGrowth,
        'decay': -depthDecay,
        'diffusion': depthDiffusion,
        'total': couplingD + depthGrowth - depthDecay + depthDiffusion
    }
    
    # Compute terms for B
    baselineCouplingIn = (0.05 * (A / (1.0 + A))
                         + 0.02 * (M / (1.0 + M))
                         + 0.01 * (D / (1.0 + D)))
    decayB = -params.v2BaselineRelaxation * B
    restingRecovery = params.v2BaselineResting * (1.0 - B)
    dB_terms = {
        'coupling_in': baselineCouplingIn,
        'self_coupling': -0.03 * B,
        'decay': decayB,
        'resting_recovery': restingRecovery,
        'total': baselineCouplingIn - 0.03 * B + decayB + restingRecovery
    }
    
    return {
        'A': dA_terms,
        'M': dM_terms,
        'D': dD_terms,
        'B': dB_terms
    }


def main():
    print("=" * 80)
    print("Phase A1: Zero-Input Baseline Dynamics Characterization")
    print("=" * 80)
    print()
    
    # Run experiment
    print("Running 50,000 integration steps from A=M=D=B=0...")
    samples, maxima, clamp_activated = run_zero_input_baseline(steps=50000, sample_interval=1000)
    print(f"Complete. Maxima: A={maxima[0]:.6e}, M={maxima[1]:.6e}, D={maxima[2]:.6e}, B={maxima[3]:.6e}")
    print(f"Clamp activated: {clamp_activated}")
    print()
    
    # Analyze initial state
    print("Equation balance at initial state (A=M=D=B=0):")
    balance_0 = analyze_equation_balance(0.0, 0.0, 0.0, 0.0, ParameterSet())
    for var, terms in balance_0.items():
        print(f"  d{var}: {terms}")
    print()
    
    # Analyze final state
    final = samples[-1]
    print(f"Equation balance at final state (step {final['step']}):")
    print(f"  A={final['A']:.6e}, M={final['M']:.6e}, D={final['D']:.6e}, B={final['B']:.6e}")
    balance_final = analyze_equation_balance(final['A'], final['M'], final['D'], final['B'], ParameterSet())
    for var, terms in balance_final.items():
        print(f"  d{var}: {terms}")
    print()
    
    # Check if variables leave zero
    nonzero_A = any(s['A'] > 1e-12 for s in samples[1:])
    nonzero_M = any(s['M'] > 1e-12 for s in samples[1:])
    nonzero_D = any(s['D'] > 1e-12 for s in samples[1:])
    nonzero_B = any(s['B'] > 1e-12 for s in samples[1:])
    
    print("Can variables leave zero under zero-input conditions?")
    print(f"  A: {'YES' if nonzero_A else 'NO'}")
    print(f"  M: {'YES' if nonzero_M else 'NO'}")
    print(f"  D: {'YES' if nonzero_D else 'NO'}")
    print(f"  B: {'YES' if nonzero_B else 'NO'}")
    print()
    
    # Determine system behavior
    initial = samples[0]
    final = samples[-1]
    
    # Check convergence
    converged = all(abs(final[var] - samples[-2][var]) < 1e-12 for var in ['A', 'M', 'D', 'B'])
    
    # Check for drift
    drifted = any(abs(final[var] - initial[var]) > 1e-6 for var in ['A', 'M', 'D', 'B'])
    
    # Check for oscillation
    if len(samples) >= 3:
        oscillating = False
        for var in ['A', 'M', 'D', 'B']:
            vals = [s[var] for s in samples[-10:]]
            if max(vals) - min(vals) > 1e-6:
                oscillating = True
                break
    else:
        oscillating = False
    
    print("System behavior classification:")
    print(f"  Converged: {converged}")
    print(f"  Drifted: {drifted}")
    print(f"  Oscillating: {oscillating}")
    print()
    
    # Detailed trajectory
    print("Trajectory summary (every 10,000 steps):")
    for i in range(0, len(samples), 10):
        if i < len(samples):
            s = samples[i]
            print(f"  Step {s['step']:5d}: A={s['A']:.6e}, M={s['M']:.6e}, D={s['D']:.6e}, B={s['B']:.6e}")
    print()
    
    # Baseline equilibrium analysis
    print("Baseline equilibrium analysis:")
    print("  At A=M=D=0, external=0, transport=0:")
    print("    - Input drive = 0 (external=0)")
    print("    - Transport drive = 0 (transport=0)")
    print("    - Dissipation = 0 (A=0)")
    print("    - dA = 0")
    print("    - Memory formation = 0 (A < threshold)")
    print("    - Forgetting = 0 (M=0)")
    print("    - dM = 0")
    print("    - Depth growth = 0 (activityGate=0)")
    print("    - Coupling to D = 0 (A=0, M=0, B=0)")
    print("    - dD = 0")
    print("    - Baseline coupling = 0 (A=0, M=0, D=0)")
    print("    - Resting recovery = v2BaselineResting * (1 - B) = 0.02 * 1 = 0.02")
    print("    - Decay = -v2BaselineRelaxation * B = 0")
    print("    - Self-coupling = -0.03 * B = 0")
    print("    - dB = 0.02")
    print()
    print("  Therefore: dB = 0.02 at B=0, which would drive B away from zero.")
    print("  dB = 0.02*(1-B) - 0.03*B - 0.0005*B = 0.02 - 0.0505*B.")
    print("  As B increases, dB decreases. B converges asymptotically to:")
    print("  B* = 0.02 / (0.02 + 0.03 + 0.0005) = 0.02 / 0.0505 ≈ 0.3960.")
    print("  The hard clamp (v2ClampMax=4.0) is never activated.")
    print()


if __name__ == "__main__":
    main()
