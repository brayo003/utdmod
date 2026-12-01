# Research Decision — Milestone 9

## Explicit Answers to the Seven Research Questions

### 1. Does the existing UTD theory contain a defensible route to functional environmental memory?

**Answer: Partially, but the route is functionally inaccessible under naturally tested conditions.**

The UTD theory contains a mathematically coherent architecture for environmental memory with five substrate variables (A, M, D, B, S), defined dynamics, memory formation threshold (A > 0.02), persistence functions (decay rates, diffusion), and downstream couplings. The theory establishes:

- **Persistence mechanisms**: A decays with half-life ~11.5s; D persists with half-life ~23 min; M decays with half-life ~14 min at rest; S is static over episode timescales.
- **Memory formation pathway**: Requires A > 0.02 (strictly greater) with 10s continuous qualification + 5s ramp. Once formed, M decays slowly (rate 0.0002).
- **Downstream couplings**: D → degradation penalty, S → A attenuation via $effectiveExternal = external × (1 − 0.60 × S)$, A → susceptibility modulation, M → recovery bonus (when A < 0.01 ∧ M > 0.1), memory-mediated S growth via organization = min(M/(1+M), D/(1+D)).
- **Memory-formation threshold**: A > 0.02 is mathematically sufficient for M formation, and the double-buffer integration semantics are internally consistent.

However, the theory **permits** a route that is **not practically accessible** under the naturally tested operating conditions. The memory-formation threshold A > 0.02 can be crossed with 6+ consecutive HARVESTs without REST steps, but the naturally tested action sequences (5 consecutive harvests, alternating HARVEST/REST, etc.) produce pre-step A = 0.01725 < 0.02, blocking M formation. The theory **hyperbolically** supports functional environmental memory, but the **naturally generated substrate states** do not activate it.

**Verdict**: The theory contains a defensible route in principle, but the route is blocked by the integration semantics and operating regime. It is a "potential route, not an actual one" under tested conditions.

---

### 2. Can V0 achieve functional environmental memory under its existing equations and tested operating conditions?

**Answer: No.**

V0_PRODUCTION cannot achieve functional environmental memory (satisfying all C1–C5) under its existing equations and tested operating conditions with deterministic scripted actions.

**Evidence classification**: Outcome B — existing coupling mechanisms are present but ineffective under naturally reachable conditions.

**Why V0 fails all C1–C5**:

| Condition | Classification | Key Evidence |
|-----------|---------------|-------------|
| C1 Persistence | PARTIALLY SATISFIED | A decays to ~0.0020 in ~11.5s; D persists for ~23 min. A fails persistence horizon for cross-agent encounter. |
| C2 Causal influence | VIOLATED | All active modulator effects 21–130× below 0.0001 threshold. New action dominance overwhelms prior state. |
| C3 Information utility | VIOLATED | No measurable cross-agent difference → no information transfer. |
| C4 Actionability | NOT ESTABLISHED | Dependent on C2; C2 violated so C4 moot. |
| C5 Coordination | NOT ESTABLISHED | No information transfer → no coordinated behaviour possible. |

**The central reason**: The "new action dominance" principle. The V0_PRODUCTION HARVEST action's external_input = 0.042 produces a dominant A_spike ≈ 0.0044 that overwhelms prior persistent substrate state influences. All active modulator effects are 21–130× below the 0.0001 experimental detection threshold. The primary bottleneck is the memory-formation threshold A > 0.02, which is effectively inaccessible through consecutive harvests due to the double-buffer pre-step check.

**No outcome A** (existing coupling producing measurable effects under naturally generated conditions) was found. **No outcome C** (structural disconnection — couplings missing) was the actual finding; the couplings exist but are ineffective. The evidence is sufficient to classify as Outcome B.

---

### 3. Why do the three investigated mechanisms fail?

#### Candidate 1: D-Mediated Persistence
- **Failure reason**: New action dominance. D differences of 0.0113 (after 5× harvests + 5 REST steps) produce A_spike differences of only $1.5 \times 10^{-5}$ (21× below 0.0001 threshold). The ratio of pre-existing D contribution to new action contribution is R ≈ 0.00249.
- **Structural vs. operating-regime**: Operating-regime dependent. If memory formation were accessible (M formed), D-mediated couplings could become significant. But memory formation is blocked.
- **Verdict**: Fails under naturally reachable conditions. Would require M formation to become viable.

#### Candidate 2: S-Growth
- **Failure reason**: Stability gate requirements (A ∈ [0.08, 1.0], M ≥ 0.03, D ≥ 0.05) are structurally unsatisfiable with scripted HARVEST/REST actions. A ≈ 0.0044 after HARVEST (decays to ~0.0020). M = 0 throughout tested sequences. D ≈ 0.0113 after 5× harvests + 5 REST steps (below 0.05). Organization = min(M/(1+M), D/(1+D)) ≈ 0 since M = 0.
- **Structural vs. operating-regime**: **Structural failure**. The growth conditions are outside the equation's natural operating regime with scripted actions. This is not merely a quantitative shortfall; the required conditions (A > 0.08, D > 0.05, M > 0.03) cannot be met by any sequence of HARVEST/REST actions on V0's impulse magnitudes.
- **Verdict**: Structural failure. The stability gate is a hard constraint that scripted actions cannot satisfy.

#### Candidate 3: Susceptibility Modulation
- **Failure reason**: Modulating differences are 21–130× below the 0.0001 detection threshold. After 5× harvests + 5 REST steps: treatment A = 0.002035 vs. control A = 0 produces 2.48% susceptibility change → A_spike diff of $1.096 \times 10^{-5}$ (21× below threshold). The ratio of pre-existing contribution to new action contribution is R = 0.00249.
- **Structural vs. operating-regime**: Operating-regime dependent. Larger M or D values would produce larger susceptibility changes, but such values are not naturally reachable with V0's impulse magnitudes (stone = 0.042).
- **Verdict**: Operating-regime dependent failure. The mechanism is mathematically coherent but the modulating magnitudes are too small under tested conditions.

**Summary**: All three candidates fail, but for different reasons. S-growth fails structurally (conditions unsatisfiable); D-mediated persistence and susceptibility modulation fail operating-regime dependently (larger values would help but are unreachable).

---

### 4. Is another theoretically justified mechanism available?

**Answer: No, beyond M-mediated persistence which is blocked by the threshold accessibility issue.**

Beyond the three investigated candidates, the existing theoretical framework was investigated for additional mechanisms:

- **M-mediated persistence**: This is the key enabler, but it is blocked. Memory formation requires A > 0.02, which is effectively inaccessible through consecutive harvests due to the double-buffer pre-step check. The 6-harvest trigger (6 consecutive HARVESTs without REST steps) can overcome this, but this action sequence does not arise naturally in tested conditions.
- **Transport-mediated influence**: Present but too weak (radius 1, flux overwhelmed by new action). Not a viable route for cross-agent information transfer.
- **B-mediated modulation**: Too slow (half-life ~16.5s) and no direct HARVEST coupling. Not viable.
- **A-decay modulation**: Not an independent mechanism; a consequence of other dynamics.
- **Spatial stencil propagation**: Limited to immediate von Neumann neighbors (v3FieldDepthRadius = 0.0). Too localized.
- **Double-buffer reset**: Structural property, not an information transfer mechanism.

**No additional theoretically defensible candidate** emerges from the existing framework beyond M-mediated persistence. The only route to functional environmental memory is through memory formation (M > 0), and that route is blocked by the threshold accessibility issue.

**Verdict**: No alternative mechanism is available. The framework's only pathway (M formation) is blocked, and no other mechanism in the existing theory can substitute.

---

### 5. Does it justify a minimal prototype?

**Answer: No.**

A minimal prototype would be warranted only if a theoretically justified mechanism demonstrated measurable cross-agent causal influence under modified but still recognizably V0 conditions. The evidence does not support this:

- **M-mediated persistence** (the only viable route) requires 6+ consecutive HARVESTs without REST steps to cross the A > 0.02 threshold. This is a modified action sequence, not a minimal prototype of V0's naturally tested conditions.
- **D-mediated persistence**, **S-growth**, and **susceptibility modulation** all fail under naturally reachable conditions. Modified prototypes would need changes to impulse magnitudes, integration semantics, or stability gate conditions — these are not "minimal prototypes" of V0 but rather modified frameworks.
- The "new action dominance" principle is structural and would overwhelm any prior modifications in a V0 prototype. Even if M formed, the new agent's HARVEST external_input = 0.042 would dominate.

**Verdict**: No minimal prototype is justified. The research decision does not support creating V1 based on the existing V0 framework under tested conditions. Any prototype would need to fundamentally modify the threshold integration semantics, impulse magnitudes, or action sequencing — changes that place it outside the V0_PRODUCTION specification.

---

### 6. If no mechanism survives, what precise theoretical obstacle remains?

**Answer: The double-buffer integration semantics combined with the memory-formation threshold A > 0.02 (strictly greater), which makes memory formation effectively inaccessible through naturally generated substrate states, combined with the new action dominance principle that ensures any subsequent agent's action overwhelms prior persistent modifications.**

This is the **precise theoretical obstacle** with three components:

1. **Double-buffer pre-step check**: All derivatives (dA, dM, dD, dB, dS) are computed simultaneously from a pre-step snapshot. The memory-formation threshold evaluates A at the pre-step value, not the post-step value after the epoch's impulses are applied. This means that after 5 harvests, the cumulative A = 0.021409 post-step, but the pre-step A before the 5th harvest was 0.01725 < 0.02, blocking M formation.

2. **Memory-formation threshold A > 0.02 (strictly greater)**: The threshold is correctly implemented; the discrepancy is in the integration order. Five harvests naturally produce A values that cross 0.02 post-step, but the pre-step check blocks M formation. Six consecutive harvests overcome this, but this action sequence is not naturally tested.

3. **New action dominance**: Even if M formation were achieved (M = 0.000028 after 6 harvests), the subsequent agent's HARVEST action (external_input = 0.042) produces A_spike ≈ 0.0044 that overwhelms the M-mediated influence. The ratio of pre-existing M contribution to new action contribution is very small. All modulator effects are 21–130× below the 0.0001 detection threshold.

**The obstacle is fundamental to V0's implementation architecture**: It is not a bug or an error but an inherent property of the double-buffer integration semantics. The equations are internally consistent; the mismatch is between the integration order and the threshold semantics.

**No modification to the theoretical equations** (as distinct from the integration order) is needed to remove the obstacle. The equations are correct. The issue is the integration order's interaction with the threshold check.

---

### 7. What is the appropriate next research action?

**Answer: Acknowledge that V0_PRODUCTION does not provide a functional cross-agent persistent mechanism under its existing equations and tested operating conditions, and shift the research focus to the identified research directions.**

The appropriate next research action is **not** to implement V1, create endless versions, or repeat completed investigations without a specific unresolved mathematical reason. Instead:

#### Primary research direction (theoretically grounded):
**Investigate modified experimental conditions that can cross the memory-formation threshold.** This has four sub-options, listed from most to least theoretically aligned with V0's existing framework:

1. **6+ consecutive harvests without REST steps**: The minimum action sequence to trigger M formation (pre-step A = 0.02141 > 0.02 after harvest 6). This tests whether the theoretical mechanism (M-mediated persistence) is viable when the action sequence is correctly designed. If M forms and produces measurable cross-agent influence, the mechanism is validated and a research path toward V1 is opened.

2. **Larger impulse magnitudes**: Diamond (0.11) or ancient_debris (0.14) impulses produce larger A_spike values, potentially crossing the A > 0.02 threshold in 3–4 harvests instead of 6. This tests whether the threshold accessibility is an impulse-magnitude issue rather than a structural issue.

3. **Learned policies instead of scripted actions**: PPO policies might learn action sequences that sustain A > 0.02 for longer durations or that select action patterns enabling memory formation. This moves beyond scripted HARVEST/REST but stays within the V0-MARL framework.

4. **Modified integration semantics**: Investigate whether a slight modification to the threshold check (e.g., using post-step A, or a running average) would make memory formation accessible while preserving the double-buffer's numerical fidelity. This is a theoretical investigation, not an implementation change to the production Java source.

#### Secondary research direction (framework investigation):
**Apply the Milestone 6–8 investigative framework** (causal architecture mapping, dominance decomposition, effect resolution) to other UTD implementations or modified substrates. The framework developed in Milestones 6–8 is not specific to V0; it provides a template for investigating persistent substrate mechanisms in other MARL or stigmergic settings.

#### Research action that is NOT appropriate:
- **Do not implement V1** based on the existing V0 framework under tested conditions. V1 is justified only when a candidate demonstrates all 10 criteria (theoretical legitimacy, falsifiable prediction, measurable cross-agent causal influence, meaningful persistence, information utility, actionability, successful causal ablation, natural state reachability, reproducibility, scientific integrity). No candidate survives Milestone 9's investigation.
- **Do not recommend endless versions** of modified mechanisms. The three investigated candidates fail for distinct, well-characterized reasons. Further variants would need to address specific mathematical obstacles, not be created by arbitrary tuning.
- **Do not repeat completed investigations** without a specific unresolved mathematical reason. The M6–M8 evidence is fully incorporated; repeating it does not yield new information.
- **Do not claim unverified results** as independently verified. All findings are based on reproducible evidence from the existing V0_PRODUCTION implementation.

**The scientific record is complete**: Milestone 9 establishes that V0_PRODUCTION does not provide a functional cross-agent persistent mechanism under tested conditions, identifies the precise theoretical obstacle (double-buffer pre-step check + A > 0.02 threshold + new action dominance), and specifies the minimal research actions that could potentially open a path forward (6+ consecutive harvests, larger impulses, learned policies, integration semantics investigation).

**Milestone 9 is complete** when the theoretical design-space investigation is finished and RESEARCH_DECISION.md establishes whether a justified mechanism exists and whether it warrants a minimal prototype. Both conditions are met: no justified mechanism survives under tested conditions, and no minimal prototype is warranted. The research record is preserved for future investigation along the specified directions.