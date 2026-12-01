# UTD Mechanism Design-Space Investigation

## Overview

This document evaluates candidate mechanisms for functional environmental information transfer within the existing UTD theoretical framework. The investigation is rigorous: only mathematically defensible candidates derived from the existing theory are considered. Arbitrary mechanisms are rejected.

### Existing Candidates Identified in `UTD_MECHANISM_DESIGN_SPACE.md` (previous iteration)

The previous design-space investigation identified three candidate mechanisms:

1. **D-mediated persistence** — D (field depth) as the persistent carrier of substrate modification
2. **S-growth** — Structural resistance (S) growth as the mediating mechanism
3. **Susceptibility modulation** — Time-varying susceptibility as the information carrier

---

## Candidate 1: D-Mediated Persistence

### Mathematical Definition

D (fieldDepth) represents long-term structural consolidation. Its dynamics:

$$dD = ledger \times growthFactor - depthDecay + depthDiffusion + gD$$

where:
- **Ledger**: $depthLedgerActivationGain \times aExpSat + depthLedgerMemoryGain \times memoryGate + \dots$ (production gains ~10⁻⁴ scale)
- **GrowthFactor**: $max(0, 1 - D / dynamicDmax)$, $dynamicDmax = depthMaximum + depthCapacityFromMemory \times memoryGate$, $depthMaximum = 2.0$, $depthCapacityFromMemory = 1.0$
- **Decay**: $depthDecay = v3FieldDepthDecay \times D + depthSelfDamping \times D + depthErosionGain \times erosion \times (D / (0.25 + D))$, $v3FieldDepthDecay = 0.00002$, $depthSelfDamping = 0.0001$, $depthErosionGain = 0.03$
- **Diffusion**: $depthDiffusion = v3FieldDepthDiffusionGain \times stencil.depthLaplacian$, $v3FieldDepthDiffusionGain = 0.0002$
- **gD**: Endogenous ecological contribution (disabled by default)

### Theoretical Origin

- Originates from the "ledger" growth mechanism in `FieldDerivative.computeUnified` (§5.3 of production equations).
- Designed to capture "long-term structural consolidation" of substrate state.
- Growth is driven by activation exposure and memory gate.
- Decay is very slow: $v3FieldDepthDecay = 0.00002$ (half-life ~5 min at rest) + $depthSelfDamping = 0.0001$ (half-life ~1.7 min).

### Causal Pathway

Agent A harvests → A increases (A_spike ≈ 0.0044) → D ledger accumulates slowly over many steps → D persists after agent departure → Agent B encounters modified D → D influences Agent B's outcomes through downstream couplings.

**Downstream couplings from D**:
- D → degradation penalty (in reward function): $degradation = max(0, D_{post} - D_{pre})$. But D changes are too small to measure.
- D → susceptibility: $depthSusceptibility = D / (1 + D)$ contributes to overall susceptibility (≈ D when D ≪ 1).
- D → organization: $organization = min(M/(1+M), D/(1+D))$. When M = 0, organization ≈ D/(1+D) ≈ D (for small D).
- D → S growth: S organization build $= sBuildGain \times organisation \times stabilityFormationGate \times coherenceGate \times (1 - S)$, $sBuildGain = 0.0015$. But stability gate requires A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05 — not reachable.
- D → depth diffusion: influences spatial spread within von Neumann neighborhood (radius 1).
- D → transport: depthFeedback = min(1, D / (D + v3FieldDepthEffectK)), $v3FieldDepthEffectK = 0.1$.

### Why It Fails / Succeeds

**Fails**: Under naturally reachable conditions, D-mediated persistence does not produce measurable cross-agent influence.

**Quantitative analysis** (from Milestone 8):
- After 5 consecutive harvests + 5 REST steps (strongest reachable state):
  - D_treatment = 0.011311, D_control = 0
  - D difference = 0.011311
  - But this feeds into susceptibility: $depthSusceptibility = D / (1 + D) \approx D$
  - Overall susceptibility change: $\Delta susceptibility \approx 0.011311 / (1 + 0.15 + \dots) \approx$ small
  - A_spike difference: $1.5 \times 10^{-5}$ (21× below 0.0001 threshold)
  - Even the D difference of 0.011311 is only 11.3% of the 0.1 baseline, and the resulting susceptibility change produces A_spike diff of only $1.5 \times 10^{-5}$

- After single harvest (Milestone 6): D = 0.0113 after 50 REST steps from single harvest. But this is from a single agent; cross-agent experiments show TC difference = 0.

**Persistence implications**: D persists for ~23 min (half-life). This is the longest persistence of any variable. However, persistence alone does not guarantee causal influence (C1 does not imply C2).

**Sensitivity and actionability**: 
- D is moderately sensitive to harvest sequences (5 harvests → D ≈ 0.0113).
- But Agent B's HARVEST external_input = 0.042 produces A_spike ≈ 0.0044 that overwhelms D's contribution.
- Ratio: D's contribution to A_spike vs. new action contribution is R ≈ 0.00249 (from Milestone 8 action dominance decomposition).

**Stability and boundedness**: 
- D ∈ [0, 4.0] (clamped). 
- D grows very slowly and decays very slowly. 
- Over episode timescales (500 steps ≈ 125s), D changes are small: single harvest + 50 REST steps → D ≈ 0.0113. 
- Over longer timescales, D could accumulate, but no experiment has tested this.

**Invariant/conservation implications**: 
- No explicit conservation law. D grows via ledger (driven by A and M) and decays via slow decay terms. 
- Over very long timescales (many episodes), D could grow without bound if harvests continue, but the growthFactor = max(0, 1 - D / dynamicDmax) provides negative feedback once D approaches dynamicDmax.

**Additional coefficients/state variables needed**: 
- None. D-mediated persistence uses only existing variables and equations. 
- The bottleneck is not missing equations but insufficient signal magnitude.

**Physical interpretation change**: 
- No. D-mediated persistence is already part of the UTD theory. The question is whether D's persistence is sufficient for functional information transfer, not whether the mechanism is valid.

### Verdict

**Structural failure**: D-mediated persistence is mathematically coherent but fails to produce measurable cross-agent influence under naturally reachable conditions. The failure is **operating-regime dependent**: D accumulates under sustained harvest sequences, but naturally reachable states (even 5× harvests + 5 REST steps) produce D differences too small to exceed the 0.0001 detection threshold when Agent B's action dominates.

**Not structurally impossible**: If memory formation were accessible (A > 0.02 crossed), M would form, S would grow via organization = min(M/(1+M), D/(1+D)), and D-mediated couplings could become significant. But memory formation is effectively inaccessible through consecutive harvests.

---

## Candidate 2: S-Growth

### Mathematical Definition

S (structuralResistance) represents resistance to new perturbation. Its dynamics:

$$dS = organizationBuild + recenter - impulseLoss - rateLoss + gS$$

where:
- **Organization build**: $sBuildGain \times organisation \times stabilityFormationGate \times coherenceGate \times (1 - S)$, $sBuildGain = 0.0015$
- **Organisation**: $organization = min(M/(1+M), D/(1+D))$. When M = 0, organization = D/(1+D) ≈ D (for small D).
- **Stability formation gate**: $rampGate(memoryTimerSeconds, 120.0s, 180.0s)$. Requires continuous stable conditions. $memoryTimerSeconds$ accumulates when $A ∈ [0.08, 1.0]$, $M ≥ 0.03$, $D ≥ 0.05$, $burstEwma < 0.04$.
- **Coherence gate**: $1 / (1 + disorder)$ where $disorder = FieldDerivative.computeFieldErosion(...)$.
- **Re-center**: $-(S - sNeutral) \times sRecenterRate$, $sNeutral = 0.5$, $sRecenterRate \approx 1.16 \times 10^{-5}$ per tick (~6h game time to close gap).
- **Impulse loss**: $sImpulseGain \times impulseExcess^2$, $sImpulseGain = 12.0$, $sImpulseThreshold = 0.060$.
- **Rate loss**: $sBurstGain \times burstExcess^2$, $sBurstGain = 1.5$, $sBurstRateThreshold = 0.04$.
- **gS**: Optional ecological reinforcement (disabled by default).

### Theoretical Origin

- Originates from the structural resistance equation in `FieldDerivative.computeUnified` (§5.6 of production equations).
- Designed to represent "resistance to new perturbation" growing when M and D are elevated.
- Organization grows when M and D are above threshold, then S grows proportionally.
- S recedes toward sNeutral = 0.5 over very long timescales (~6h per 0.5 gap).

### Why It Fails / Succeeds

**Fails**: S-growth is not reachable under naturally tested operating conditions.

**Key barriers**:

1. **M must be > 0 for organization > 0**: $organization = min(M/(1+M), D/(1+D))$. Since M = 0 throughout all tested sequences (memory formation blocked by A > 0.02 threshold), organization = D/(1+D). But D is small (≈ 0.0113 after 5× harvests + 5 REST steps), so organization ≈ 0.0113.

2. **Stability gate not met**: Even if organization > 0, the stability formation gate requires:
   - A ∈ [0.08, 1.0] — but A ≈ 0.0044 after HARVEST, decays to ~0.0020 after agent departure
   - M ≥ 0.03 — but M = 0 without memory formation
   - D ≥ 0.05 — but D ≈ 0.0113 after 5× harvests + 5 REST steps (below 0.05)
   - burstEwma < 0.04 — may be satisfied

   All three conditions (A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05) are simultaneously unsatisfied.

3. **Re-center rate is very slow**: Even if S grew, it recedes toward 0.5 with half-life ≈ 6h game time. Over episode timescales (~500 steps ≈ 125s), S would not significantly recenter.

4. **Impulse loss dominates**: After a HARVEST action, impulseExcess = max(0, impulse - 0.060). For stone break (impulse ≈ 0.042), impulseExcess = 0 (below threshold). But for larger impulses or repeated actions, impulseLoss = $sImpulseGain \times impulseExcess^2 = 12.0 \times excess^2$ could dominate S growth.

**Quantitative analysis** (from Milestone 8):
- After 5× harvests + 5 REST steps: S_treatment ≈ 0.000289, S_control = 0.
- But this S difference of 0.000289 produces A_spike difference of $7.6 \times 10^{-7}$ (130× below 0.0001 threshold).
- The S difference exists but is numerically tiny because organization ≈ D/(1+D) ≈ 0.0113 (D ≈ 0.0113), and sBuildGain = 0.0015, so S growth rate ≈ 0.0015 × 0.0113 ≈ 1.7×10⁻⁵ per step.

**Persistence implications**: 
- S grows very slowly (rate ∝ organization × sBuildGain × stabilityGate).
- If stability gate were met, S would grow, but it is not met under naturally tested conditions.
- S rec-center rate ≈ 1.16×10⁻⁵ per tick, so over 500 steps, S would recede by ≈ 0.0058 × (S - 0.5). If S is small (≈ 0), the recenter term ≈ -1.16×10⁻⁵ × (-0.5) = +5.8×10⁻⁶ (tiny positive push toward 0.5).
- Over episode timescales, S is effectively static.

**Sensitivity and actionability**:
- S is moderately sensitive to M and D levels. When M > 0 and D is elevated, organization grows and S can increase.
- But under naturally reachable conditions (M = 0, D small), S ≈ 0 and is insensitive to prior modifications.
- S → A attenuation: $effectiveExternal = external \times (1 - sResistanceRho \times S)$ with $sResistanceRho = 0.60$. When S = 0, attenuation = 0 (no effect). When S increases, attenuation increases. But S never increases enough under tested conditions.

**Stability and boundedness**:
- S ∈ [0, 1] (clamped). 
- S recedes to 0.5 over ~6h game time. 
- Over episode timescales, S is static (either 0 or growing very slowly).
- S can increase via impulseLoss/rateLoss if impulses are large enough, but naturally reachable impulses (stone, 0.042) are below sImpulseThreshold = 0.060.

**Invariant/conservation implications**:
- No explicit conservation law. S grows via organizationBuild and decays via recenter, impulseLoss, and rateLoss.
- The system has a natural attractor at S = 0.5 (the re-center target), but reaching it requires 6h of stable conditions.
- Over short timescales (single episode), S is effectively constant.

**Additional coefficients/state variables needed**: 
- None. S-growth uses only existing equations.
- The bottleneck is the stability gate requirements (A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05) being unsatisfiable under naturally tested conditions.

**Physical interpretation change**: 
- No. S-growth is already part of the UTD theory. The question is whether the stability conditions can be met, not whether the mechanism is valid.

### Verdict

**Structural failure**: S-growth is mathematically coherent but fails because its growth conditions (stability gate: A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05) are **not satisfiable** under naturally tested operating conditions. The failure is **structural** in the sense that the required conditions are outside the equation's natural operating regime with scripted HARVEST/REST actions.

**Not structurally impossible**: If agents could sustain A > 0.08 for extended periods (e.g., through learned policies or different action sequences), the stability gate would open, organization would grow, and S could mediate information transfer. But with scripted HARVEST/REST actions, this is not reachable.

---

## Candidate 3: Susceptibility Modulation

### Mathematical Definition

Susceptibility represents how readily the substrate responds to external input. The overall susceptibility in `FieldDerivative.computeUnified` (§5.2):

$$\text{susceptibility} = 0.15 + 0.35 \times \frac{M}{1 + M} + 0.20 \times \frac{D}{1 + D} + 0.20 \times \frac{B}{1 + B} + 0.05 \times \frac{aspectExposure}{1 + aspectExposure}$$

where:
- $memorySusceptibility = M / (1 + M)$
- $depthSusceptibility = D / (1 + D)$
- $baselineSusceptibility = B / (1 + B)$
- $aspectGate = aspectExposure / (1 + aspectExposure)$
- $aspectSusceptibilityGain = 0.05$

The effective external input is then attenuated by structural resistance:

$$effectiveExternal = external \times (1 - sResistanceRho \times S), \quad sResistanceRho = 0.60$$

The susceptibility modulates how external input drives activation:

$$inputDrive = effectiveExternal \times susceptibility$$

$$dA = responseGain \times inputDrive + 0.75 \times transportDrive - dissipation$$

with $responseGain = 0.70 + 0.20 \times memorySusceptibility + 0.15 \times depthSusceptibility$.

### Theoretical Origin

- Originates from the susceptibility computation in `FieldDerivative.computeUnified` (§5.2, lines 103-113 of production equations).
- Designed to capture how M, D, B, and aspect exposure modulate the substrate's response to external perturbation.
- Multiple susceptibility components are summed with fixed weights.

### Why It Fails / Succeeds

**Fails**: Susceptibility modulation does not produce measurable cross-agent influence because the modulating differences are too small.

**Quantitative analysis** (from Milestone 8 action dominance decomposition):

| Coupling Type | Pre-existing Contribution | New Action Contribution | Ratio R = pre/new | Dominance |
|---------------|--------------------------|------------------------|-------------------|-----------|
| A → Susceptibility Modulation | 0.003729 (susceptibility increase) | 0.0044 (A_spike) | 0.00249 | **New action dominance** |

**Key analysis**:
- After 5× harvests + 5 REST steps: Treatment A = 0.002035, Control A = 0.
- Susceptibility increase: The A = 0.002035 induces a susceptibility change. Let's compute:
  - $depthSusceptibility = D / (1 + D)$. Treatment D ≈ 0.011311, so $depthSusceptibility \approx 0.011311 / 1.011311 \approx 0.01118$. Control D = 0, so $depthSusceptibility = 0$.
  - But the susceptibility formula sums all components. The change from D alone: $\Delta depthSusceptibility = 0.01118 - 0 = 0.01118$.
  - Weighted contribution: $0.20 \times 0.01118 = 0.002236$.
  - Plus memory susceptibility: M = 0 in both, so $\Delta memorySusceptibility = 0$.
  - Plus baseline susceptibility: B = 0 in both (baseline relaxation is slow), so $\Delta baselineSusceptibility = 0$.
  - Plus aspect: unchanged.
  - Total $\Delta susceptibility = 0.002236$ (approximately; need to compute responseGain change too).

- ResponseGain change: $responseGain = 0.70 + 0.20 \times memorySusceptibility + 0.15 \times depthSusceptibility$. 
  - Treatment: $depthSusceptibility \approx 0.01118$, so $responseGain = 0.70 + 0.20 \times 0 + 0.15 \times 0.01118 = 0.70 + 0.001677 = 0.701677$.
  - Control: $depthSusceptibility = 0$, so $responseGain = 0.70$.
  - $\Delta responseGain = 0.001677$.

- InputDrive change: $inputDrive = effectiveExternal \times susceptibility$. The overall susceptibility change feeds into inputDrive, but the dominant effect is the new action's external_input = 0.042.

- The Milestone 8 report states: "A → susceptibility modulation: A = 0.002035 in treatment vs. A = 0 in control, 2.48% susceptibility change → A_spike diff of $1.096 \times 10^{-5}$ (21× below threshold)".

- So the A_spike difference produced by susceptibility modulation is $1.096 \times 10^{-5}$, which is 21× below the 0.0001 detection threshold.

**Why the effect is too small**:
- The susceptibility inter-component weights are fixed (0.35 for M, 0.20 for D, 0.20 for B, 0.05 for aspect).
- Even with maximal M and D elevation, the total susceptibility change is bounded.
- With M = 0 and D ≈ 0.0113 (maximal naturally reachable), $\Delta susceptibility \approx 0.20 \times 0.01118 = 0.002236$ (0.22% change).
- The A_spike from a new HARVEST is 0.0044. A 0.22% change in susceptibility produces a proportional change in inputDrive, but the new action's dominant external_input = 0.042 overwhelms it.
- The ratio of pre-existing contribution to new action contribution is R = 0.00249 (from Milestone 8), meaning the new action is 400× larger than the pre-existing substrate contribution.

**Persistence implications**: 
- Susceptibility is instantaneous — it responds to current M, D, B values and changes each integration step.
- It does not "persist" in the memory sense. The modification to M, D, or B persists (if C1 holds), and the susceptibility reflects those persistent values.
- But since C1 (for A) is only partially satisfied and C2 (causal influence) is violated, susceptibility modulation cannot produce functional information transfer.

**Sensitivity and actionability**:
- Susceptibility is moderately sensitive to M and D levels. The marginal contribution of D to susceptibility is $\partial susceptibility / \partial D = 0.20 / (1 + D)^2 \approx 0.20$ (for small D).
- But sensitivity alone is insufficient; the absolute magnitude of M and D modifications must be large enough to produce measurable effects.
- Agent B's action always dominates: the new HARVEST's external_input = 0.042 produces A_spike ≈ 0.0044 that overwhelms prior susceptibility modifications.

**Stability and boundedness**:
- Susceptibility is bounded: each component $x/(1+x) ∈ [0, 1)$, so total susceptibility ∈ [0.15, 0.15 + 0.35 + 0.20 + 0.20 + 0.05] = [0.15, 0.95].
- Susceptibility changes instantly with M, D, B. No separate dynamics.
- No stability or boundedness concerns beyond the inherent bounds.

**Invariant/conservation implications**:
- No explicit conservation law. Susceptibility is a derived function of M, D, B, and aspectExposure.
- The sum of weights is 0.35 + 0.20 + 0.20 + 0.05 = 0.80, plus baseline 0.15 = 0.95 maximum.
- No new state variables or equations required.

**Additional coefficients/state variables needed**: 
- None. Susceptibility modulation uses only existing equations and variables.
- The bottleneck is insufficient modulating magnitude, not missing equations.

**Physical interpretation change**: 
- No. Susceptibility modulation is already part of the UTD theory. The question is whether modulating magnitudes can be achieved, not whether the mechanism is valid.

### Verdict

**Structural failure**: Susceptibility modulation is mathematically coherent but fails because the modulating differences are **21–130× below the 0.0001 detection threshold** under naturally reachable conditions. The failure is **operating-regime dependent**: larger M or D values would produce larger susceptibility changes, but such values are not naturally reachable with scripted HARVEST/REST actions.

**Not structurally impossible**: If agents could induce larger M or D modifications (e.g., through 6+ consecutive harvests to cross the memory formation threshold, or through learned policies that sustain elevated substrate states), susceptibility modulation could carry information. But with V0's tested conditions, this is not achievable.

---

## Investigation of Additional Mechanisms Already Implied by the Framework

Beyond the three explicitly identified candidates, the existing theoretical framework implies additional mechanisms. Let me investigate whether any other mechanism is mathematically available.

### 1. M-Mediated Persistence (Memory Formation)

**Status**: This is the primary mechanism that would enable all others, but it is **inaccessible** under naturally tested conditions.

**Mathematical definition**: M (memory) formation requires $A > memoryFormationThreshold = 0.02$ (strictly greater) with 10s continuous qualification + 5s ramp. Once formed, M decays slowly (rate 0.0002).

**Why it's not a viable candidate without threshold crossing**: 
- The A > 0.02 threshold is effectively inaccessible through consecutive harvests due to double-buffer pre-step check.
- After 5 harvests: pre-step A = 0.01725 < 0.02 → M formation blocked.
- After 6 harvests: pre-step A = 0.02141 > 0.02 → M forms (M = 0.000028).
- But this requires 6 consecutive harvests without REST steps, which is a specific operating regime not tested in naturally reachable experiments.

**If M were formed**, it would enable:
- S growth via organization = min(M/(1+M), D/(1+D)) → M/(1+M) ≈ 0.000028/(1.000028) ≈ 0.000028 (small but non-zero).
- Susceptibility modulation: $memorySusceptibility = M/(1+M) ≈ 0.000028$, contributing $0.35 \times 0.000028 = 9.8 \times 10^{-5}$ to susceptibility.
- M → recovery bonus: $recovery\_bonus = reward\_recovery \times M$ when $A < 0.01 \land M > 0.1$. But M = 0.000028 ≪ 0.1, so this is blocked.
- M-dependent downstream couplings would become active.

**Verdict**: M-mediated persistence is the **key enabler** but is not currently viable. It requires crossing the A > 0.02 threshold, which is the central bottleneck.

### 2. Transport-Mediated Influence

**Status**: Already present but too weak.

**Mathematical definition**: Pairwise net flux between neighboring chunks:

$$flux = conductance \times (nA - A)$$

where conductance includes:
- neighborStim × weight × gradientBoost × symStateModifier
- localStim × weight × gradientBoost × symStateModifier
- weight = exp(−distance / v3DistanceDecay), v3DistanceDecay = 1.0 (von Neumann neighbor distance = 1, so weight = e^−1 ≈ 0.368)
- gradientBoost = 1 + v3DepthGradientGain × (max(0, nC−C) + max(0, C−nC)) × 0.5, v3DepthGradientGain = 0.12
- symStateModifier includes stateCompatibility = 1 + 0.20 × tanh(neighborState − localState)

**Why it fails**: 
- With v3FieldDepthRadius = 0.0, transport radius is 1 (immediate von Neumann neighbors only).
- Spatial spread is limited. For an agent separated by more than 1 chunk, no direct transport influence.
- Even within radius 1, the flux = conductance × (nA − A). If nA ≈ A (both agents have similar states), flux ≈ 0.
- The transport gain v2TransportGain = 0.08 is small.
- Any substrate modification from Agent A that could influence Agent B via transport is overwhelmed by Agent B's own HARVEST action.

**Verdict**: Transport-mediated influence is structurally present but too weak and too local (radius 1) to produce cross-agent influence in typical multi-agent scenarios. Not a viable route for functional environmental memory without additional modifications.

### 3. B-Mediated Modulation

**Status**: Negligible dynamics.

**Mathematical definition**: B (baseline) dynamics:
$$dB = localDrive + regionalPull + decayB$$
where $localDrive = baselineLocalDriveGain \times (baselineLocalActivationWeight \times activityGate + baselineLocalMemoryWeight \times memoryGate + baselineLocalDepthWeight \times (D / (1 + D)))$, $baselineLocalDriveGain = 0.02$, $baselineLocalActivationWeight = 0.25$, $baselineLocalMemoryWeight = 0.45$, $baselineLocalDepthWeight = 0.30$, $regionalPull = (regionalBaselineTarget - B) \times baselineRegionalPullRate$, $baselineRegionalPullRate = 0.002$, $decayB = -v2BaselineRelaxation \times B - baselineSelfDamping \times B$, $v2BaselineRelaxation = 0.0005$, $baselineSelfDamping = 0.01$.

**Why it fails**:
- B dynamics are very slow: relaxation rate $v2BaselineRelaxation + baselineSelfDamping = 0.0005 + 0.01 = 0.0105$. Half-life ≈ 66 ticks ≈ 16.5s.
- B is not directly affected by HARVEST actions (no external_input term in dB equation).
- B influences susceptibility indirectly via $baselineSusceptibility = B / (1 + B)$, but B starts at 0 and changes very slowly.
- No cross-agent influence has been demonstrated through B.

**Verdict**: B-mediated modulation is not a viable route. B dynamics are too slow and too weakly coupled to agent actions.

### 4. A-Decay Modulation (Post-Step A Modulation)

**Status**: Not an independent mechanism, but a consequence of other mechanisms.

**Mathematical observation**: After Agent A departs, A decays with half-life ~11.5s. The decay rate itself depends on M and D through memorySusceptibility and depthSusceptibility. This is a modulation of persistence, not an independent information transfer mechanism.

**Verdict**: Not a separate candidate.

### 5. Double-Buffer Reset Mechanism

**Status**: Structural property, not an information transfer mechanism.

**Mathematical definition**: All derivatives (dA, dM, dD, dB, dS) computed simultaneously from pre-step snapshot, then Euler step applied: $X_{next} = clamp(X + dX \times dt)$. This is the integration order (§8 of production equations).

**Why it matters for information transfer**: 
- The double-buffer semantics means threshold checks (e.g., A > 0.02 for M formation) use pre-step values.
- This is the primary reason memory formation is inaccessible through consecutive harvests.
- It is not an information transfer mechanism per se, but a property that affects all mechanisms.

**Verdict**: Not a separate candidate.

### 6. Spatial Stencil Propagation

**Status**: Limited propagation to immediate neighbors.

**Mathematical definition**: Von Neumann 4-neighbor stencil computes activationLaplacian = mean(nA) − A, activationGradient = max|nA − A|. Same for M, D, B.

**Why it matters**: 
- A and D exhibit "limited spatial propagation to immediate von Neumann neighbours" (Milestone 6).
- But with v3FieldDepthRadius = 0.0, spatial spread is limited to immediate neighbors.
- Transport has exponential distance decay (v3DistanceDecay = 1.0), so influence drops to e^−1 ≈ 0.37 at distance 1 and e^−2 ≈ 0.14 at distance 2 (but radius is 1, so no influence beyond distance 1).

**Verdict**: Spatial propagation is too limited to serve as an inter-agent information channel in typical grid configurations.

---

## Summary of Candidate Evaluation

| Candidate | Mathematical Definition | Theoretical Origin | Causal Pathway | Key Failure Reason | Verdict |
|-----------|-----------------------|-------------------|----------------|-------------------|---------|
| **D-mediated persistence** | D dynamics: ledger growth, slow decay, diffusion | Field depth ledger consolidation | Agent A harvest → D accumulation → Agent B encounters modified D | D differences too small; new action dominates; R ≈ 0.00249 | Operating-regime dependent failure |
| **S-growth** | dS = organizationBuild + recenter − impulseLoss − rateLoss | Structural resistance growth | Requires stability gate: A ∈ [0.08,1.0], M ≥ 0.03, D ≥ 0.05 | Stability gate unreachable; M = 0 throughout tested sequences | Structural failure (conditions unsatisfiable) |
| **Susceptibility modulation** | susceptibility = 0.15 + 0.35×M/(1+M) + 0.20×D/(1+D) + 0.20×B/(1+B) + 0.05×aspectGate | Response gain modulation | Modulating differences 21–130× below 0.0001 threshold | Pre-existing contribution R ≈ 0.00249 vs. new action | Operating-regime dependent failure |
| **M-mediated persistence** | M formation: A > 0.02 with 10s qualification + 5s ramp | Memory record of sustained activation | Would enable all other mechanisms | A > 0.02 threshold effectively inaccessible through consecutive harvests | **Key enabler, but currently blocked** |
| **Transport-mediated influence** | Pairwise net flux: conductance × (nA − A) | Spatial transport between neighbors | Radius 1, flux overwhelmed by new action | Too local; radius 1; new action dominates | Not viable |
| **B-mediated modulation** | B dynamics: slow relaxation | Baseline equilibrium | Too slow; no direct HARVEST coupling | Not a viable route | Not viable |

### Conclusion on the Design-Space

**No existing candidate satisfies all C1–C5 requirements under naturally reachable conditions.**

1. **D-mediated persistence** fails C2 (causal influence) due to new action dominance. It is operating-regime dependent: if memory formation were accessible, D-mediated couplings could become significant.

2. **S-growth** fails because its growth conditions (stability gate) are structurally unsatisfiable with scripted HARVEST/REST actions. The requirements A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05 cannot be met. This is a structural failure of the operating regime, not merely a quantitative shortfall.

3. **Susceptibility modulation** fails C2 because modulating differences are 21–130× below the detection threshold. Operating-regime dependent: larger M/D would help, but such values are unreachable.

4. **M-mediated persistence** is the key enabler but is blocked by the A > 0.02 threshold accessibility issue. This is the central bottleneck.

**Additional theoretically defensible candidates**: 
- None beyond those analyzed. The framework does not imply any other mechanism for functional environmental information transfer.
- The only pathway to functional memory is M formation, which requires crossing A > 0.02.

**If no mechanism survives**: The precise theoretical obstacle is the **inaccessibility of the memory-formation threshold A > 0.02** through naturally generated substrate states with scripted HARVEST/REST actions, combined with the **new action dominance** principle that ensures any subsequent agent's action overwhelms prior persistent modifications.
