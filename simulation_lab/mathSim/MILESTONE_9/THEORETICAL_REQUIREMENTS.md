# Theoretical Requirements for Functional Environmental Memory

## C1 — Persistence

**Property**: The modification survives long enough to be encountered by another agent.

**Formal definition**: Given an agent's interaction at time t₀ that produces a substrate modification δ, the modification must satisfy:

$$\exists t_1 > t_0 \text{ such that } AgentB \text{ encounters modified substrate at } t_1, \text{ and } \|substrate(t_1) - substrate_{initial}(t_1)\| > \epsilon$$

**Persistence horizon**: The modification must persist for a duration $\Delta t = t_1 - t_0$ that is greater than the minimum time for another agent to traverse the encounter region. In V0_PRODUCTION, the persistence horizon is determined by the decay rates of each variable:

- A: Decays with dissipation term $\approx (0.015 + 0.025 \times memorySusceptibility + 0.020 \times depthSusceptibility) \times A + 0.04 \times A^2$. Characteristic half-life at rest: $\approx \ln(2)/0.015 \approx 46$ ticks (11.5s). Near-zero after agent departure.
- D: Decays with $v3FieldDepthDecay \times D + depthSelfDamping \times D = (0.00002 + 0.0001) \times D$. Half-life $\approx \ln(2)/0.00012 \approx 5776$ ticks ($\approx 23$ min). Persists significantly longer than A.
- B: Decays with $v2BaselineRelaxation \times B + baselineSelfDamping \times B = (0.0005 + 0.01) \times B$. Half-life $\approx \ln(2)/0.0105 \approx 66$ ticks (16.5s).
- S: Re-centers to $sNeutral = 0.5$ with rate $\approx 1.16 \times 10^{-5}$ per tick ($\approx 6$h game time). Effectively static over episode timescales.
- M: Decays with $memoryDecayRate / (1 + memoryDepthRetentionGain \times max(0, D)) \times M = 0.0002 / (1 + 0.8 \times D) \times M$. Half-life at rest $\approx \ln(2)/0.0002 \approx 3466$ ticks ($\approx 14$ min).

**Diagnostic measurement**: Measure $\|substrate(t_1) - substrate_{initial}(t_1)\|$ at increasing delays after agent departure. The persistence horizon is the maximum delay for which the modification remains detectable above the 0.0001 experimental threshold.

---

## C2 — Causal Influence

**Property**: The modification caused by Agent A changes a measurable quantity experienced by Agent B.

**Formal definition**: Let $I_A$ be the substrate modification induced by Agent A, and $O_B$ be the observable outcome for Agent B. Functional environmental memory requires:

$$\exists I_A, \exists O_B: |O_B(I_A) - O_B(\text{control})| > \tau_{detect}$$

where $\tau_{detect}$ is the detection threshold and "control" represents the identical experiment without Agent A's modification.

**Treatment-control difference**: $\Delta_{TC} = O_B(I_A) - O_B(\text{control})$. Must satisfy $|\Delta_{TC}| > \tau_{detect}$ for causal influence to be established.

In V0_PRODUCTION, $\tau_{detect} = 0.0001$ (float32 precision floor and observed noise floor from Milestone 6 experiments).

**Diagnostic measurement**: Paired experiment comparing treatment (Agent A modifies substrate, then Agent B encounters) vs. control (no Agent A modification, Agent B encounters identical conditions). The difference must exceed 0.0001.

---

## C3 — Information Utility

**Property**: The substrate modification carries information relevant to Agent B's subsequent interaction.

**Formal definition**: Persistence alone is insufficient. The modification must carry statistical information about Agent A's interaction that Agent B can use. This requires an information-theoretic quantification:

$$I(\text{modification}; \text{AgentA's interaction}) > 0$$

where $I$ is an appropriate information measure (mutual information, KL divergence, etc.).

The modification must correlate with a parameter that affects Agent B's decision or outcome in a way that is not true when the modification is absent.

**Diagnostic measurement**: Compare Agent B's outcomes when the modification is present vs. absent, controlling for all other variables. If outcomes are identical, C3 is violated regardless of persistence (C1).

---

## C4 — Actionability

**Property**: Agent B can exploit or respond to the information through its available actions.

**Formal definition**: There must exist a mapping from the substrate modification to a measurable change in Agent B's action selection or transition dynamics:

$$\exists \text{ action } a_B: P(a_B | \text{substrate modified by } A) \neq P(a_B | \text{substrate unmodified})$$

or equivalently, the modification must affect at least one of Agent B's available actions' outcomes.

In V0_PRODUCTION, Agent B's available actions are: HARVEST, REST, MOVE_N/S/E/W. The modification must affect the relative likelihoods or outcomes of these actions.

**Diagnostic measurement**: If Agent B's HARVEST yield, resource collection, or reward is statistically different under modified vs. unmodified substrate (with $|\Delta_{TC}| > 0.0001$), C4 is satisfied. Note: even if C1 and C2 hold, C4 may fail if the modification does not change the agent's action selection or its consequences.

---

## C5 — Coordination

**Property**: Multiple agents can use the environmental information to produce coordinated behavior and a measurable collective consequence.

**Formal definition**: Multiple agents can simultaneously or sequentially use the environmental information to produce a collective outcome that is measurably different from what would occur without the information transfer. This is not merely cross-agent influence but coordinated behavior.

Let $O_{collective}$ be a collective outcome (e.g., total resources harvested, degradation level, recovery rate). Coordination requires:

$$|O_{collective}(\text{information transfer}) - O_{collective}(\text{no information transfer})| > \tau_{detect}$$

and the difference must be attributable to agents responding to the same environmental modification.

**Diagnostic measurement**: Multi-agent experiment where Agent A modifies the substrate, then Agent B encounters and responds to it. The collective outcome (e.g., total resources from both agents, combined reward) must be statistically different from the baseline where no information transfer occurs. This must be distinguished from mere sequential independence (where Agent B's response does not depend on Agent A's modification).

**Distinction from cross-agent influence**: C5 requires measurable collective consequence attributable to coordinated use of information. C2 (causal influence) only requires that Agent B's measurable outcome is different from control. C5 is stricter: it requires that the information is not only causal but also used by agents to coordinate behavior.

---

## Summary of Requirements Hierarchy

| Property | Necessary | Sufficient Alone |
|----------|-----------|-----------------|
| C1 Persistence | Yes | No |
| C2 Causal influence | Yes | No (C1 alone insufficient) |
| C3 Information utility | Yes | No (C1+C2 alone insufficient) |
| C4 Actionability | Yes | No (C1+C2+C3 alone insufficient) |
| C5 Coordination | Yes | No (C1-C4 alone insufficient) |

All five properties C1–C5 must be simultaneously satisfied for functional environmental memory. No proper subset is sufficient.

---

## Theoretical Invariants and Constraints (from UTD Theory)

1. **Memory formation threshold**: $A > 0.02$ (strictly greater, not $\geq$). The memoryFormationThreshold = 0.02 is a production-lowered value from a documented 0.05.

2. **Double-buffer semantics**: All derivatives computed simultaneously from pre-step snapshot. Threshold checks use pre-step values. This is the primary reason memory formation is effectively inaccessible through consecutive harvests.

3. **New action dominance**: The HARVEST action's external_input = 0.042 produces A_spike ≈ 0.0044 that overwhelms prior persistent substrate state influences. This is structural, inherent in the equation structure with double-buffer semantics.

4. **Detection threshold**: 0.0001. Effects below this are indistinguishable from experimental noise. This corresponds to the float32 precision floor for typical substrate values.

5. **S→A attenuation**: $effectiveExternal = external \times (1 - sResistanceRho \times S)$ with $sResistanceRho = 0.60$. When S = 0, no attenuation. S grows only when M and D are elevated, which requires memory formation.

6. **Spatial spread**: v3FieldDepthRadius = 0.0 in production. Effectively no spatial spread beyond immediate von Neumann neighbors. Transport operates via pairwise net flux with exponential distance decay (v3DistanceDecay = 1.0), but with radius 1.

7. **Memory formation gate**: Requires 10s continuous above threshold + 5s ramp. QualifySeconds = 10.0 game seconds. This further constrains M formation even when A > 0.02.

8. **S stability gate**: Requires continuous stable conditions: A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05, burstEwma < 0.04. Stability timer accumulates when stable, with 120s qualification + 180s ramp. Not reachable under naturally tested conditions.

9. **Organization function**: $organization = min(M/(1+M), D/(1+D))$. When M = 0 or D is small, organization ≈ 0, so S grows very slowly (rate ∝ organization).

10. **Derivative simultaneity**: dA, dM, dD, dB, dS all computed simultaneously from pre-step snapshot. No variable is updated before all derivatives are computed. This double-buffer semantics is critical for threshold analysis.

---

## What the Theory Establishes vs. Permits vs. Hypothetical

| Category | Description |
|----------|-------------|
| **Established** | Equations, parameter values, integration order, double-buffer semantics, impulse sources, spatial stencil, memory formation threshold 0.02, S organization function, S stability gate, detection threshold 0.0001 |
| **Permitted** | Any substrate state reachable through valid agent actions within the equation structure. Memory formation with 6+ consecutive harvests. S growth under stable conditions. Transport-mediated influence within radius 1. |
| **Hypothetical** | Any mechanism not explicitly encoded in the equations. Cross-agent persistent influence without memory formation. S-mediated attenuation significant enough to affect outcomes. Information transfer without A > 0.02 threshold crossing. |
| **V0 Implementation** | Specific coefficient values, action-to-impulse mappings, observation pipeline, reward function. Does not necessarily reflect the theoretical invariants in all respects (e.g., memoryFormationGain may differ, endogenous coupling may be disabled). |

---

## What V0 Actually Implements (from Production Equations)

- **A dynamics**: dA = responseGain × inputDrive − dissipation, with inputDrive = effectiveExternal × susceptibility + transportDrive. External input from HARVEST: external_input += 0.042 per action.
- **M dynamics**: Formation requires A > 0.02 with 10s qualification + 5s ramp. Forgetting rate 0.0002 (5× slower than documented 0.001).
- **D dynamics**: Ledger-driven growth with depthMaximum = 2.0, growthFactor = max(0, 1 − D / dynamicDmax). Decay very slow.
- **B dynamics**: Slow relaxation toward regional baseline. Very gentle dynamics.
- **S dynamics**: organization = min(M/(1+M), D/(1+D)). Re-centers to 0.5 at rate ≈ 1.16×10⁻⁵ per minute. Impulse² loss and burst² loss terms.
- **Transport**: Pairwise net flux with von Neumann 4-neighbor stencil. Radius 1 (v3FieldDepthRadius = 0.0). Distance decay v3DistanceDecay = 1.0.
- **Memory formation gate**: 10s above threshold + 5s ramp.
- **S stability gate**: 120s + 180s, requires A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05.
