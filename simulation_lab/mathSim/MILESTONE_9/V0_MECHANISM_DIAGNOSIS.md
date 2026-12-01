# V0 Mechanism Diagnosis Against C1–C5 Requirements

## Diagnosis Framework

For each condition C1–C5, V0 is classified as:
- **SATISFIED**: Property fully holds under tested conditions
- **PARTIALLY SATISFIED**: Property holds in limited/conditional cases
- **VIOLATED**: Property does not hold
- **NOT ESTABLISHED**: Insufficient evidence or theoretically precluded

---

## C1 — Persistence

**Classification**: **PARTIALLY SATISFIED**

**Evidence**:
- Single-agent persistence demonstrated (Milestone 6 Stage B): After agent departure, A decays to ~0.0020, D grows to ~0.0113, B drifts to ~0.0075, S to ~0.0003.
- A and D exhibit limited spatial propagation to immediate von Neumann neighbours (Milestone 6 Stage E).
- D persists significantly longer than A (D half-life ~23 min vs. A half-life ~11.5s at rest).

**Violated constraints**:
- **A decays to near-zero after agent departure**: A ≈ 0.0020 within one epoch after agent departure. This is too small to meaningfully influence Agent B.
- **No tested delay scenario**: No experiment has measured whether modifications survive long enough for a separated Agent B to encounter them. The persistence horizon has not been established for separated agents.

**Earliest broken link**: A decays to functionally zero within seconds of agent departure. While D persists for minutes, A (the primary short-term signal) does not persist.

**Mathematical justification**: 
After agent departure (no HARVEST actions), A dissipates via:
$$dA \approx -(0.015 + 0.025 \times memorySusceptibility + 0.020 \times depthSusceptibility) \times A - 0.04 \times A^2$$
At rest (M ≈ 0, D ≈ 0): $dA \approx -0.015 \times A$. Half-life $t_{1/2} = \ln(2)/0.015 \approx 46$ ticks $\approx 11.5$s. After ~5 epochs (25s), A < 0.0005.

For D:
$$dD \approx -v3FieldDepthDecay \times D - depthSelfDamping \times D = -(0.00002 + 0.0001) \times D = -0.00012 \times D$$
Half-life $t_{1/2} = \ln(2)/0.00012 \approx 5776$ ticks $\approx 23$ min.

**Conclusion**: A does not persist long enough. D persists but is a long-term structural variable, not a short-term information carrier. **C1 is partially satisfied for D, violated for A.**

---

## C2 — Causal Influence

**Classification**: **VIOLATED**

**Evidence**:
- Cross-agent treatment-control difference = 0.0000 for all variables across all tested experiments (Milestone 8 Stage D).
- Even the strongest reachable state (5× harvest + 5 REST steps) produces TC difference = 0.
- All active modulator effects are 21–130× below the 0.0001 detection threshold (Milestone 8 Stage E).

**Why effects are too small**:
1. **New action dominance**: The new agent's HARVEST action's external_input = 0.042 produces A_spike ≈ 0.0044 that overwhelms prior persistent substrate state influences. The ratio of pre-existing contribution to new action contribution ranges from R = 1.72×10⁻⁴ to R = 0.00249 — all well below 1.

2. **Memory formation inaccessible**: The A > 0.02 threshold is effectively unreachable through consecutive harvests due to double-buffer pre-step check. Without M formation, M-dependent downstream couplings (M → recovery bonus, S formation) are blocked.

3. **S = 0 throughout all tested sequences**: Since M = 0, organization = min(0, D/(1+D)) = 0, so S remains near 0. S-mediated attenuation $effectiveExternal = external \times (1 - 0.60 \times S) = external$ carries no modulating influence.

**Earliest broken link**: Agent A's interaction → persistent substrate modification → Agent B's measurable response. The causal architecture exists (all five variables have defined downstream couplings per Milestone 7), but the couplings produce effects 21–130× below the 0.0001 detection threshold under naturally reachable conditions.

**Mathematical justification**: 
Consider the S → A attenuation coupling: $effectiveExternal = external \times (1 - sResistanceRho \times S)$ with $sResistanceRho = 0.60$. In Milestone 8's strongest reachable state:
- Treatment: S = 0.000289 (from A = 0.002035 post-harvest)
- Control: S = 0
- Attenuation difference: $0.60 \times 0.000289 = 1.734 \times 10^{-4}$
- This produces A_spike difference of $7.6 \times 10^{-7}$ (130× below 0.0001 threshold)

Similarly for A → susceptibility modulation:
- Treatment: A = 0.002035 vs. control A = 0
- 2.48% susceptibility change → A_spike difference of $1.096 \times 10^{-5}$ (21× below 0.0001 threshold)

**Conclusion**: C2 is **VIOLATED**. The causal architecture exists but all active modulator effects are structurally too small under naturally reachable conditions. The "new action dominance" principle ensures that any Agent B action overwhelms prior substrate modifications.

---

## C3 — Information Utility

**Classification**: **VIOLATED**

**Evidence**:
- Since C2 is violated (no measurable cross-agent treatment-control difference), the substrate modification carries no detectable information about Agent A's interaction for Agent B.
- Even when persistence is demonstrated (A, D persist after agent departure), the modifications do not influence Agent B's outcomes.

**Why information utility fails**:
- The modification must carry information relevant to Agent B's subsequent interaction (C3), but since the modification does not causally influence Agent B's outcomes (C2 violated), there is no information transfer.
- The new agent's action always dominates: "the new agent's HARVEST action's external_input=0.042 produces a dominant A_spike≈0.0044 that overwhelms prior persistent substrate state influences" (Milestone 8).

**Mathematical justification**: 
If $P(outcome | modified substrate) = P(outcome | unmodified substrate)$ for all observable outcomes, then the mutual information $I(modification; outcome) = 0$. The Milestone 8 paired experiments confirm this equality: treatment and control produce identical observable outcomes for Agent B.

**Conclusion**: C3 is **VIOLATED**. Information utility requires C2 (causal influence), and C2 is violated.

---

## C4 — Actionability

**Classification**: **NOT ESTABLISHED** (dependent on C2 resolution)

**Evidence**: 
- Cannot evaluate independently since C2 is violated. If Agent B's outcomes are indistinguishable between modified and unmodified substrate, then Agent B cannot exploit the information.

**Hypothetical scenario**: If C2 were satisfied (i.e., substrate modifications causally influenced Agent B's outcomes), then C4 would need to verify that Agent B can act on this information. Agent B's available actions are HARVEST, REST, MOVE_N/S/E/W. The modification would need to affect the relative likelihoods or consequences of these actions.

**Mathematical justification**: 
C4 requires $\exists \text{ action } a_B: P(a_B | \text{modified}) \neq P(a_B | \text{unmodified})$. Without C2, this is moot. If C2 were resolved, the test would compare Agent B's action selection and outcomes under modified vs. unmodified substrate.

**Conclusion**: C4 is **NOT ESTABLISHED**. Dependent on C2 being resolved first.

---

## C5 — Coordination

**Classification**: **NOT ESTABLISHED** (dependent on C2–C4 resolution)

**Evidence**:
- No cross-agent influence demonstrated (C2 violated), so coordinated behaviour is impossible.
- E4 Stigmergy Report (E4_STIGMERGY_REPORT.md) confirms: "NO EVIDENCE OF STIGMERGIC COORDINATION". Persistent substrate condition (C2) underperforms non-persistent condition (C1) by 31%.
- The reward function R = resource − 0.5×degradation + 0.3×recovery + 0.01×survival penalizes degradation, working against stigmergic information transfer.

**Mathematical justification**: 
C5 requires $|O_{collective}(\text{information transfer}) - O_{collective}(\text{no information transfer})| > \tau_{detect}$. Since no information transfer occurs (C2 violated), the collective outcome with information transfer equals the baseline, and the difference is 0.

**Conclusion**: C5 is **NOT ESTABLISHED**.

---

## Summary Classification Table

| Condition | Classification | Rationale |
|-----------|---------------|-----------|
| C1 Persistence | PARTIALLY SATISFIED | A decays to ~0 in ~11.5s; D persists for ~23 min. A fails, D barely succeeds. |
| C2 Causal influence | VIOLATED | All active modulator effects 21–130× below 0.0001 threshold. New action dominance overwhelms prior state. |
| C3 Information utility | VIOLATED | No measurable cross-agent difference → no information transfer. |
| C4 Actionability | NOT ESTABLISHED | Dependent on C2; C2 violated so C4 moot. |
| C5 Coordination | NOT ESTABLISHED | No information transfer → no coordinated behaviour possible. |

**Earliest broken link**: C2 — the causal influence from Agent A's persistent modification to Agent B's measurable response. All subsequent conditions (C3–C5) depend on C2 being satisfied.

**Central reason**: The "new action dominance" principle. The V0_PRODUCTION HARVEST action's external_input = 0.042 produces a dominant A_spike ≈ 0.0044 that overwhelms prior persistent substrate state influences. All active modulator effects are 21–130× below the 0.0001 experimental detection threshold. The primary bottleneck is the memory-formation threshold A > 0.02, which is effectively inaccessible through consecutive harvests due to the double-buffer pre-step check.
