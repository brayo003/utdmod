# Phase A1: Zero-Input Baseline Dynamics Characterization

**Date:** 2026-10-22  
**Objective:** Determine the actual long-run behavior of the four-variable substrate when no external perturbations are applied.  
**Implementation:** Direct port of `FieldDerivative.computeUnified()` from production Java to Python, cross-checked against source.

---

## Experiment Setup

**Initial state:** A=0, M=0, D=0, B=0  
**External input:** 0  
**Transport:** 0  
**Spatial stencil:** All zeros (isolated chunk, no neighbors)  
**Integration method:** Euler with production semantics from `SubstrateState.applyUnifiedFieldStep()`  
**Parameters:** Default values from `ParameterSet()` constructor  
**Steps:** 50,000  
**Sample interval:** 1,000 steps

---

## Results

### Trajectory Summary

| Step | A | M | D | B |
|------|---|---|---|---|
| 0 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 |
| 10,000 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 | 3.960396e-01 |
| 20,000 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 | 3.960396e-01 |
| 30,000 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 | 3.960396e-01 |
| 40,000 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 | 3.960396e-01 |
| 50,000 | 0.000000e+00 | 0.000000e+00 | 0.000000e+00 | 3.960396e-01 |

**Maxima:** A=0, M=0, D=0, B=0.39604  
**Clamp activated:** No  
**Behavior classification:** Converged (B reached equilibrium), Drifted (B moved from 0), Not oscillating

---

## Key Findings

### 1. Baseline Does Not Remain at Zero

**Unexpected behavior:** B (baseline) grows from 0 to approximately 0.396 and converges, even with zero external input and zero transport.

**Root cause:** The resting recovery term `v2BaselineResting * (1 - B)` equals 0.02 when B=0, with no counteracting terms since A=M=D=0. This creates a positive derivative that drives B away from zero.

**Baseline equation at A=M=D=B=0:**
```
dB = baselineCouplingIn - 0.03*B + decayB + restingRecovery
dB = 0 - 0 - 0 + 0.02 * (1 - 0)
dB = 0.02
```

**Theoretical equilibrium:**
```
At A=M=D=0, dB = 0.02*(1-B) - 0.03*B - 0.0005*B
           = 0.02 - 0.02*B - 0.03*B - 0.0005*B
           = 0.02 - (0.02 + 0.03 + 0.0005)*B
           = 0.02 - 0.0505*B

Setting dB = 0:
  B* = 0.02 / (0.02 + 0.03 + 0.0005)
     = 0.02 / 0.0505
     ≈ 0.3960
```

**Actual equilibrium:** B ≈ 0.39604 (simulation result, 50,000 steps).

The theoretical value (0.3960) and the simulation result (3.960396e-01) agree to
better than 9 significant figures. There is no discrepancy.

**Correction note:** An earlier version of this section reported a theoretical value
of 0.6557 and claimed the discrepancy from the simulation required further investigation.
That value was wrong. It arose from evaluating the denominator as 0.03 + 0.0005 = 0.0305,
which omits the −0.02·B term that comes from expanding 0.02·(1−B) = 0.02 − 0.02·B and
moving it to the right-hand side. The correct denominator is 0.02 + 0.03 + 0.0005 = 0.0505.
No "saturation terms" or other factors are needed to explain the observed equilibrium.

### 2. Activation, Memory, and Depth Remain at Zero

**Expected behavior:** A, M, and D remain at zero.

**Verification:**
- **A:** dA = 0 (no input, no transport, no dissipation at A=0)
- **M:** dM = 0 (no formation when A < 0.05 threshold, no forgetting at M=0)
- **D:** dD = 0 (no growth when activityGate=0, no coupling when A=M=B=0)

**Result:** All three variables remain at 0 throughout the 50,000 steps, as expected.

### 3. Can Nonzero D Develop at Zero Input?

**Mathematical analysis:** At A=M=D=B=0, the depth equation has:
- growthFactor = 1.0 (since D=0 < dynamicDmax)
- activityGate = 0 (since A=0)
- depthGrowth = organization * 0 * growthFactor = 0
- couplingD = 0 (all A, M, B terms are 0)
- depthDecay = 0 (since D=0)
- depthDiffusion = 0 (stencil is all zeros)

**Result:** dD = 0. Nonzero D cannot develop at zero input.

### 4. Can A or M Leave Zero Under Zero Input?

**Mathematical analysis:**
- **A:** dA = responseGain * 0 + 0.75 * 0 - 0 = 0
- **M:** formation = 0 (since A < 0.05 threshold), forgetting = 0 (since M=0)

**Result:** Neither A nor M can leave zero under zero input conditions.

---

## Baseline Equation Balance

### At Initial State (A=M=D=B=0)

**Activation (A):**
- Input drive: 0
- Transport drive: 0
- Response gain: 0.7
- Dissipation: 0
- **Total dA: 0**

**Memory (M):**
- Formation: 0
- Forgetting: 0
- Anti-diffusion: 0
- Diffusion: 0
- **Total dM: 0**

**Depth (D):**
- Coupling: 0
- Growth: 0
- Decay: 0
- Diffusion: 0
- **Total dD: 0**

**Baseline (B):**
- Coupling in: 0
- Self-coupling: 0
- Decay: 0
- Resting recovery: 0.02
- **Total dB: 0.02**

### At Final State (A=M=D=0, B≈0.396)

**Baseline (B):**
- Coupling in: 0
- Self-coupling: -0.0119
- Decay: -0.000198
- Resting recovery: 0.0121
- **Total dB: ≈0 (converged)**

---

## Interpretation

### The Baseline Self-Activation Issue

The current baseline equation has a fundamental issue: it is not properly anchored to zero. The resting recovery term `v2BaselineResting * (1 - B)` acts as a constant positive drive when B is low, causing the baseline to self-activate even without any external perturbation or coupling from other variables.

**Intended semantics:** Baseline should represent a "ground state" or "resting level" that the system returns to when perturbations cease. It should remain at or converge to zero when no external input is applied.

**Actual behavior:** Baseline self-activates to ~0.396 and converges there, even with zero input.

**Impact:** This means the baseline is not a true "baseline" in the mathematical sense—it is a driven variable with its own autonomous dynamics. This could affect:
- Interpretation semantics (baseline is used in semantic calculations)
- Coupling dynamics (baseline couples to depth and other variables)
- Long-term stability (baseline may not return to ground state after perturbations)

### Options for Resolution

1. **Remove or zero out resting recovery:** Set `v2BaselineResting = 0` so that baseline has no autonomous drive. This would make B remain at zero at zero input.

2. **Change resting recovery to be conditional:** Make resting recovery only active when A, M, or D are above threshold, so baseline only responds to actual substrate activity.

3. **Add negative baseline drive at low values:** Introduce a term that drives B toward zero when no other variables are active, creating a true attractor at zero.

4. **Accept the current behavior:** If the current behavior is intentional (baseline represents a minimum "background activity" level), document this explicitly and adjust interpretation accordingly.

---

## Reproducibility

**Script:** `analysis/phase_a1_zero_input_baseline.py`  
**Test:** `src/test/java/com/utdmod/tension/ZeroInputBaselineTest.java`  
**Parameters:** Default values from `ParameterSet()` constructor  
**Cross-check:** Python implementation directly ported from `FieldDerivative.java`  
**Update order:** Parallel computation of all four derivatives, then simultaneous Euler update (matches `SubstrateState.applyUnifiedFieldStep()`)

### Distinction of evidence types

| Claim | Source |
|-------|--------|
| Analytical equilibrium B\* = 0.02/0.0505 | Algebraic derivation from production Java equations |
| Derivatives for all five states match equations | Direct Java test: `directDerivativeVerification_allFiveStates()` calls `FieldDerivative.computeUnified()` |
| B converges to B\*, A/M/D remain 0, no clamp | Direct Java integration test: `zeroInputBaselineIntegration_50000Steps()` runs 50,000 Euler steps using `FieldDerivative.computeUnified()` |
| Python simulation agrees with Java to 9+ significant figures | Python script `phase_a1_zero_input_baseline.py` (Python port of production equations) |

The Java integration test uses `FieldDerivative.computeUnified()` directly in an Euler loop, applying the same update and clamp arithmetic as `SubstrateState.applyUnifiedFieldStep()`. It does not invoke a Minecraft runtime.

---

## Recommendations

1. **Address baseline self-activation before proceeding with normalization or calibration.** The current baseline behavior violates the intended semantics and could affect all subsequent analysis.

2. **Document the intended baseline semantics explicitly.** If baseline is meant to represent a minimum background level, the current self-activation is correct. If baseline is meant to be a true ground state, the equation requires correction.

3. **Re-run this experiment after baseline correction** to verify that all four variables remain at zero under zero-input conditions.

---

## Appendix: Phase A2 Sleep Relief Design Decision

**Date:** 2026-10-22  
**Related task:** Phase A2 — Negative Sleep Relief Implementation

Sleep relief reduces activation through the signed external-input channel. It does not directly subtract from memory, depth, or baseline. Normal integration and activation clamping remain authoritative. Indirect changes to other variables through their existing equations are expected.

**Implementation:**
- Negative impulses are accepted by `ChunkTensionData.addInstantaneousImpulse()` and aggregated using signed addition (`Double::sum`)
- Negative external input passes through the normal integration path in `FieldDerivative.computeUnified()`
- The production clamp in `SubstrateState.applyUnifiedFieldStep()` ensures activation cannot go below zero
- Memory (M) and depth (D) are only indirectly affected through their coupling to activation (A)
- Baseline (B) has no direct external input term; it only couples through saturating forms of A, M, D

**Preserved behaviors:**
- Positive impulses continue to work as before
- Signed aggregation correctly combines same-tick positive and negative impulses
- All existing integration semantics, clamps, and server-authoritative behavior remain intact

