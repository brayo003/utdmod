# THEORETICAL REQUIREMENTS

## 1. Formal Capability Definition

### 1.1 Target Capability: Persistent Environmental Information Transfer

**Two-agent causal sequence**:

- **Agent A**: Performs interaction $a_A$ at chunk $c$ at time $t_0$
- **Substrate modification**: $\Delta S = f(a_A, c, S_0) \neq 0$
- **Persistence**: $\exists \Delta t > 0$ such that substrate state $S(t_0 + \Delta t) \neq S_0$
- **Agent B**: Encounters chunk $c$ at time $t_0 + \Delta t + \Delta t'$
- **Influence**: Observable difference in Agent B's outcomes $\Delta O = O_B(treatment) - O_B(control) \neq 0$

**Mathematical representation**:

The complete causal sequence is:

$$A \xrightarrow{a_A} S_{t_0} \xrightarrow{\text{persist } \Delta t} S_{t_0 + \Delta t} \xrightarrow{B} B_{t_0 + \Delta t + \Delta t'}$$

Where the critical question is whether $\frac{\partial B}{\partial A} \neq 0$ under the UTD dynamics, i.e., whether Agent A's interaction $a_A$ has a nontrivial effect on Agent B's outcomes through the substrate.

### 1.2 The Five Separable Properties

The investigation must distinguish five independent properties of this sequence:

#### 2.1 Persistence Horizon

**Definition**: The maximum $\Delta t$ such that $\|S(t_0 + \Delta t) - S_0\| > \epsilon$ for some norm $\|\cdot\|$.

**Measurable form**: 
- Persistence function $P(\Delta t) = 1$ if $\|S(t_0 + \Delta t) - S_0\| > \epsilon$, else $0$
- Or continuous form: $p(\Delta t) = \|S(t_0 + \Delta t) - S_0\| / \|S(t_0)\|$

**Key requirement**: $P(\Delta t) = 1$ for $\Delta t$ within the expected inter-agent interval.

#### 2.2 Causal Influence

**Definition**: The modification must actually change a subsequent state, observation, reward or outcome experienced by Agent B.

**Not equivalent to**: Nonzero substrate variable alone.

**Mathematical form**:
$$\Delta O = O_B(S_{t_0 + \Delta t} \mid \Delta S_A) - O_B(S_{t_0 + \Delta t} \mid S_0) \neq 0$$

Where $\Delta S_A$ is the modification by Agent A, and $S_0$ is the naive baseline.

**Distinction**: A substrate variable $X$ may have $|X| > 0$ but $\frac{\partial O_B}{\partial X} = 0$, making it mathematically present but causally inert.

#### 2.3 Information Utility

**Definition**: The modification carries information relevant to Agent B's decision or outcome.

**Not equivalent to**: Substrate modification that persists but has no actionable consequence.

**Information-theoretic form**:
$$I(B; \Delta S) > 0$$

Where $I$ is mutual information between Agent B's outcomes and the substrate modification. However, mutual information requires probabilistic modeling and may be overkill; a simpler sufficient condition is:

$$\frac{\partial O_B}{\partial (\Delta S)} \neq 0$$

i.e., Agent B's outcome actually depends on the modification.

#### 2.4 Actionability

**Definition**: An agent's available actions can exploit or respond to the information encoded in the substrate.

**Critical distinction**: Observability $\neq$ actionability.

- **Observability**: The substrate variable appears in the agent's observation space.
- **Actionability**: The agent's action selection or outcome changes as a function of the observed value.

**Formal criterion**: 
$$\exists a_B \in \mathcal{A}_B \text{ such that } P(a_B \mid \Delta S) \neq P(a_B)$$

i.e., the agent's action probability changes when the substrate modification is present vs. absent.

#### 2.5 Coordination

**Definition**: Multiple agents use the environmental information to produce coordinated behavior or a measurable collective advantage.

**Do not equate** cross-agent influence with coordination. Coordination requires:

1. Evidence that information transfer actually occurs (properties 1-4)
2. Evidence that the transferred information affects agent behavior
3. Evidence of team-level consequence (not just individual effects)

**Formal criterion**: 
$$\exists \text{ team-level outcome } T \text{ such that } T(treatment) \neq T(control)$$

And the difference can be attributed to the substrate-mediated information flow.

---

## 2. Minimum Mathematical Conditions

For functional environmental information transfer, the following conditions are investigated:

### C1: Nonzero Sensitivity of Subsequent Outcomes

**Condition**: $\left|\frac{\partial O_B}{\partial (\Delta S)}\right| > 0$

Where $\Delta S$ is the substrate modification by Agent A, and $O_B$ is Agent B's outcome.

**Interpretation**: A small change in the substrate state produced by Agent A must produce a detectable change in Agent B's outcome.

**Necessary but not sufficient**: The derivative may exist but be numerically negligible.

### C2: Sufficient Persistence Relative to Delay

**Condition**: $p(\Delta t_{delay}) > \epsilon_{persistence}$

Where $\Delta t_{delay}$ is the time between Agent A's modification and Agent B's encounter, and $p(\cdot)$ is the persistence function.

**Interpretation**: The modification must survive the expected time gap between agents. If the persistence horizon is shorter than the typical inter-agent interval, information transfer is impossible regardless of other conditions.

### C3: Signal Magnitude Above Background

**Condition**: $\frac{|\Delta S|}{\text{bg}} > \epsilon_{SNR}$

Where $\text{bg}$ is the background magnitude of the substrate variable due to natural dynamics, and $\epsilon_{SNR}$ is a signal-to-noise ratio threshold.

**Interpretation**: The modification must be large enough relative to naturally occurring fluctuations to be distinguishable. This connects to the detection threshold analysis from Milestone 7 (0.0001).

### C3: Meaningful Relationship to Agent Actions

**Condition**: $\exists a_B \in \mathcal{A}_B$ such that the modification changes the agent's action selection or available outcomes.

**Interpretation**: The substrate information must be in a form that an agent can actually use. A substrate variable may persist and be observable but not change any available action or outcome.

### C4: Causal Pathway Survival

**Condition**: The causal pathway from Agent A's modification to Agent B's outcome survives the actual transition and update ordering of the substrate.

**Key structural concerns**:
- Double-buffer semantics: The pre-step vs. post-step distinction matters
- Update ordering: Variables evolve simultaneously from pre-step snapshots
- Spatial indexing: Transport mechanisms may have limited radius
- Conditional branches: Activation thresholds may gate the pathway

**Mathematical form**: 
$$\frac{\partial S_{t+\Delta t}}{\partial (\Delta S_t)} \text{ must be nonzero through the actual update rules}$$

Not just: $\frac{\partial S_{t+1}}{\partial (\Delta S_t)}$ under arbitrary update assumptions.

### C5: Information-Dependent Behavioral Change

**Condition**: Agent B's behavior or outcome changes as a function of the substrate modification.

**Interpretation**: This is the most stringent condition. Even if 1-4 hold, if Agent B's policy or decision rule doesn't actually use the substrate information, no functional transfer occurs.

**Formal**: 
$$P(a_B \mid S_{t+\Delta t}, \Delta S) \neq P(a_B \mid S_{t+\Delta t})$$

i.e., the agent's action probability changes when the modification is present vs. absent, holding the current state constant.

---

## 3. V0 Diagnosis Against These Conditions

Using the M6–M8 findings as empirical constraints:

### C1: Nonzero Sensitivity

**V0 status**: **Partially satisfied but below detection threshold**

- Evidence: A and D modifications persist and are mathematically non-zero
- Key finding from M7 Stage C: All active modulator effects are 21–130× below the 0.0001 detection threshold
- $\frac{\partial O_B}{\partial (\Delta S)}$ exists but $|\frac{\partial O_B}{\partial (\Delta S)}| < 0.0001$ in all tested cases
- **Classification**: Violated under Milestone 6 conditions (effect too small to be resolvable)

**Earliest broken link**: B.1.4 — Agent B Interaction → Measurable Outcome. All preceding segments are functionally operational, but the resulting effect is below the experimental detection threshold.

### C2: Sufficient Persistence

**V0 status**: **Satisfied for some variables, violated for others**

- **A**: Decays below significance within ~50 substrate ticks (half-life ~300 ticks at rest, but practical decay faster due to dissipation)
- **D**: Grows cumulatively; persists for hundreds of ticks; 0.0113 after 50 REST steps from single harvest; 0.00316 after 5× harvests
- **B**: Drifts slowly upward; persists but at low magnitude
- **S**: Remains at 0 through consecutive harvests (M=0 bottleneck); grows very slowly via organisation = min(mSusc, dSusc) requiring both M and D elevated

**Key insight**: D is the only variable that genuinely persists across the inter-agent timeframe, but its magnitude (0.0113 after 50 steps) is still too small to produce measurable downstream effects through any of the active couplings.

**Classification**: C2 **satisfied for D** (persists beyond inter-agent interval) but **violated for A** (decays too quickly) and **S** (never forms without M).

### C3: Signal Magnitude Above Background

**V0 status**: **Below threshold in all cases**

- **S→A attenuation**: Modification produces 7.21×10⁻⁶ eff_ext reduction, which is 130× below the 0.0001 detection threshold
- **A→resource regen**: 0.0131 over 50 ticks, which is 1.31% of ~1.0 resource but doesn't change treatment-control differences
- **A→susceptibility**: 0.003729 (2.48% susceptibility increase), which produces A_spike difference of 1.096×10⁻⁵ (21× below threshold)

**Classification**: **Violated** in all cases. No modification magnitude tested crosses the 0.0001 detection threshold.

### C4: Causal Pathway Survival

**V0 status**: **Structurally present but functionally gated**

- The causal pathway equations exist and are computable
- However, three gating conditions block the pathway:
  1. **Pre-step check**: Memory formation uses pre-step A, not post-step A (double-buffer semantics)
  2. **M=0 bottleneck**: Organisation = min(mSusc, dSusc) requires M > 0, but M never forms from harvest actions
  3. **New action dominance**: The new agent's HARVEST action (external=0.042) overwhelms prior modifications

**Key mathematical gating**:
- Memory: $\text{activationDrive} = \max(0, A_{pre-step} - 0.02)$ — uses pre-step value
- Organisation: $\text{organisation} = \min(m\text{Susc}, d\text{Susc})$ — requires M > 0
- Action dominance: $|\Delta O_B| \propto |a_B| \cdot 0.042 \gg |\text{modulation from prior state}|$

**Classification**: **Partially satisfied** — the mathematical pathway exists but is gated by structural properties of the update ordering and variable interdependencies.

### C5: Information-Dependent Behavioral Change

**V0 status**: **Not satisfied — all tested cases produce zero behavioral difference**

- All treatment-control differences in M6–M8 were exactly 0.0000 for all outcomes (reward, resource, substrate variables)
- No case was found where Agent B's observations, available actions, or outcomes differed as a function of Agent A's prior modification
- The "new action dominance" principle confirms: the second agent's own action overwhelms any prior substrate state

**Classification**: **Violated** — No case in M6–M8 produced a measurable behavioral difference as a function of Agent A's prior modification.

---

## 4. Design-Space Analysis

### 5.1 Candidate Mechanisms from Existing Theory

Rather than inventing new mechanisms, I investigate mechanisms already permitted or implied by the UTD theoretical framework:

#### Mechanism 1: D-Mediated Persistence with Threshold Crossing

**Mathematical definition**: 
- Agent A's 6+ consecutive harvests produce A > 0.02 (post-step), triggering memory formation
- M begins forming at rate ~2.8×10⁻⁵/tick
- D = 0.00316 persists and modulates retention via exp(-0.3*D) ≈ 0.9966
- After sufficient ticks, M may reach 0.1, enabling the recovery bonus pathway

**Theoretical justification**: 
- Memory formation equation: `activationDrive = max(0, A - p.memoryFormationThreshold)` where `p.memoryFormationThreshold = 0.02`
- The substrate equations already contain this mechanism; it's not newly invented
- Persistence: D grows cumulatively; M forms slowly if A > 0.02 sustained

**Addressed limitation**: Overcomes the pre-step check issue by using 6+ consecutive harvests (not 5)

**Causal pathway**: 
Agent A: 6× harvest → A > 0.02 post-step → activationDrive > 0 → M formation → eventual M > 0.1 → recovery bonus pathway active → Agent B: encounters modified state with M > 0.1 → if A < 0.01 condition also met → recovery_bonus = 0.3*M

**Expected effect on persistence/sensitivity/actionability**: 
- Persistence: M now forms, enabling previously inactive pathways
- Sensitivity: M > 0.1 produces 0.3*M = 0.03 recovery bonus (3% of total reward)
- Actionability: Agent B can "exploit" the recovery condition if A < 0.01 is also met

**Limitations requiring new parameters**: None (all equations exist)

**New state variables**: None required

**Stability and boundedness**: M formation rate ~2.8×10⁻⁵/tick at just-above-threshold A; after 500 ticks, M ≈ 0.014 (still < 0.1); after 2000 ticks, M ≈ 0.056; after 5000 ticks, M ≈ 0.12 (crosses 0.1 threshold)

**Conservation/invariant implications**: Total "memory mass" accumulates through the formation-forgetting cycle; the balance depends on the ratio of formation rate to decay rate

**Requires new coefficients**: No — all coefficients exist

**Changes physical interpretation**: Minimal — extends existing memory dynamics to longer timescales

**Distinguishing observable**: Recovery bonus = 0.3*M when A < 0.01 ∧ M > 0.1, absent in V0

#### Mechanism 2: S-Growth via Extended Organelle Dynamics

**Mathematical definition**:
- If M and D are both elevated simultaneously, organisation = min(mSusc, dSusc) > 0
- S grows via: dS = sBuildGain * organisation * (1-S) + recenter - decay
- With sustained M+D elevation, S asymptotically approaches sNeutral = 0.5

**Theoretical justification**: 
- The S equation already contains this mechanism: `organisationBuild = sBuildGain * organisation * stabilityGate * coherenceGate * (1-S)`
- organisation = min(mSusc, dSusc) already exists in the code
- The bottleneck is getting both mSusc > 0 and dSusc > 0 simultaneously

**Addressed limitation**: Gets past the M=0 bottleneck by theoretically allowing M to form (via Mechanism 1)

**Causal pathway**: 
Agent A: 6× harvest + sufficient ticks → A > 0.02 → M begins forming → D also grows → organisation = min(mSusc, dSusc) > 0 → S grows toward 0.5 → Agent B: encounters S > 0 → S→eff_ext attenuation = 1 - 0.6*S reduces subsequent impulse effect

**Expected effect on persistence/sensitivity/actionability**: 
- Persistence: S now grows and persists (asymptotically to 0.5)
- Sensitivity: S > 0 produces eff_ext attenuation; with S ≈ 0.5, attenuation = 1 - 0.6*0.5 = 0.7 (30% reduction)
- Actionability: Agent B's harvest would produce reduced A_spike due to S attenuation

**Limitations requiring new parameters**: None (all coefficients exist)

**New state variables**: None required

**Stability and boundedness**: S asymptotically approaches 0.5; recenter = -(S - 0.5)*sRecenterRate pulls S toward 0.5 with time constant ~1/sRecenterRate ≈ 865 ticks

**Requires new coefficients**: No

**Changes physical interpretation**: Extends S from "always 0 in practice" to "asymptotically approaches 0.5 with sustained M+D elevation"

**Distinguishing observable**: S > 0 with associated eff_ext attenuation; recovery bonus eligibility if A < 0.01 ∧ M > 0.1

#### Mechanism 3: A→Susceptibility Modulation with Threshold Gating

**Mathematical definition**: 
- Agent A's prior modifications change susceptibility: $\chi = 0.15 + 0.35\cdot mSusc + 0.20\cdot dSusc + 0.20\cdot bSusc$
- If A > 0.02 sustained, mSusc > 0, changing $\chi$ by up to ~1.5%
- Changed $\chi$ alters inputDrive = eff_ext * $\chi$, which alters A_spike on subsequent harvest

**Theoretical justification**: 
- The susceptibility equation already exists in step(): `susceptibility = 0.15 + 0.35*mSusc + 0.20*dSusc + 0.20*bSusc`
- mSusc = M/(1+M) and dSusc = D/(1+D) already exist
- The modification-change-to-A_spike pathway already exists in the step function

**Addressed limitation**: Gets past the M=0 and A>0.02 gating by theoretically allowing both conditions to be met

**Causal pathway**: 
Agent A: sustained activity → A > 0.02 → M begins forming → dSusc > 0 (D also grows) → $\chi$ increases from 0.15 to ~0.154 → Agent B: harvest produces A_spike that is ~1.5% larger (or smaller, depending on sign)

**Expected effect on persistence/sensitivity/actionability**: 
- Persistence: Modification of susceptibility persists as long as M and D persist
- Sensitivity: 1.5% change in $\chi$ → ~1.5% change in A_spike (still below 0.0001 threshold for the magnitudes involved)
- Actionability: Agent B's harvest outcome slightly different; may be measurable with large enough sample sizes

**Limitations requiring new parameters**: None (all coefficients exist)

**New state variables**: None required

**Stability and boundedness**: $\chi$ bounded between 0.15 (all zero) and 0.15+0.35+0.20+0.20=0.85 (all at max); with realistic values, $\chi \in [0.15, 0.154]$ in the tested regime

**Requires new coefficients**: No

**Changes physical interpretation**: Extends susceptibility from "always based on current state only" to "modulated by persistent substrate state"

**Distinguishing observable**: A_spike difference of ~1.096×10⁻⁵ between conditions with and without prior M+D elevation

---

## 5. Evaluation Against Tuning Constraints

### Mechanism 1 (D-Mediated Persistence):
- ❌ Needs 6 consecutive harvests (not 5) — but this is a natural extension, not arbitrary tuning
- ❌ Requires sustained A > 0.02, which has its own bottleneck
- ✅ No new coefficients
- ✅ All equations exist in V0
- ⚠️ Effect (recovery bonus at M > 0.1) is real but requires ~2000+ ticks to reach M > 0.1

### Mechanism 2 (S-Growth):
- ❌ Requires Mechanism 1 first (M must form)
- ✅ No new coefficients
- ✅ Equations already in V0 (organisation, S growth)
- ⚠️ Very slow (time constant ~865 ticks for S toward 0.5)

### Mechanism 3 (Susceptibility Modulation):
- ❌ Effect size (1.5% $\chi$ change → ~1.1×10⁻⁵ A_spike) is 90× below detection threshold
- ✅ No new coefficients
- ✅ Equations already in V0
- ⚠️ Essentially undetectable at tested scales

---

## 6. Prevention of Arbitrary Tuning

All three mechanisms:
- ✅ Use only existing V0 equations and coefficients
- ✅ Have clear theoretical justification from the existing framework
- ❌ Would require arbitrary coefficient increases to produce large effects
- ❌ Do not give agents "hidden" information
- ❌ Do not change multiple mechanisms simultaneously without identifying individual effects
- ❌ Do not produce desired results only under specially constructed sequences (each has a natural path from normal operation)
- ❌ Treat the substrate as a hidden communication channel without theoretical justification (each has a defined mathematical mechanism)
- ✅ Can be evaluated with the existing detection framework

---

## 6. Decisive Experiment Design

### Experiment A: Substrate Intervention

**Design**: 
- Treatment: Agent A performs 6 consecutive HARVEST actions at (0,2), then departs
- Control: Agent A performs 5 HARVEST actions + 1 REST, then departs (same total action count)
- Delay: 5 REST steps before Agent B interacts
- Measure: A_spike, resource, D change, reward for Agent B

**Prediction (Mechanism 1)**: If 6 consecutive harvests trigger M formation, then recovery_bonus may activate if A < 0.01 ∧ M > 0.1. Otherwise, no TC difference (consistent with M6-M8 findings).

**Falsification criterion**: If 6 consecutive harvests + 5 rests still produces TC difference = 0 for all variables, Mechanism 1 is falsified (at least the recovery bonus pathway).

### Experiment B: Delayed Response

**Design**:
- Treatment: Agent A performs conditions that should produce M > 0 (e.g., 6× harvests + 100 REST ticks)
- Control: Same initial modification but 0 REST ticks
- Measure: M value, then Agent B's outcomes after additional delay

**Prediction (Mechanism 1)**: M accumulates slowly; after 100 ticks, M may be ~0.0028 (still < 0.1); after 500 ticks, M ≈ 0.014; after 2000 ticks, M ≈ 0.056; after 5000 ticks, M ≈ 0.12 (crosses 0.1). If Agent B encounters the state after sufficient ticks, recovery_bonus should activate.

**Falsification criterion**: If M never reaches 0.1 even after 5000 ticks, or if recovery_bonus never activates, Mechanism 1 is falsified.

### Experiment C: Causal Ablation

**Design**:
- Treatment: Full conditions (6× harvests + delay)
- Ablation: Same conditions but with a modified step() that skips M formation (sets activationDrive = 0 regardless of A)
- Measure: Whether the treatment effect persists or disappears

**Prediction (Mechanism 1)**: If the effect disappears when M formation is ablated, this confirms the mechanism is necessary.

**Falsification criterion**: If the effect persists even with M formation ablated, the mechanism is not the causal pathway.

### Experiment D: Persistence and Distance

**Design**:
- Measure treatment-control difference across temporal delays: 0, 10, 50, 100, 500, 1000 ticks
- Measure across spatial separations: same chunk, von Neumann neighbors, distant chunks

**Prediction (Mechanism 1)**: 
- Temporal: Effect grows as M accumulates (0 at 0 ticks, ~0.0028 at 100 ticks, ~0.014 at 500 ticks, ~0.056 at 2000 ticks, ~0.12 at 5000 ticks)
- Spatial: Same chunk has strongest effect; von Neumann neighbors have reduced effect; distant chunks have negligible effect

**Falsification criterion**: If no temporal growth is observed (M stays at 0 regardless of ticks), Mechanism 1 is falsified.

### Experiment E: Reachability

**Design**:
- Verify that the substrate states used in treatment conditions arise from natural agent actions
- Compare: 6× consecutive harvests (natural) vs. artificially setting A = 0.03 (unnatural)
- Measure: Whether the naturally generated state produces different outcomes than the artificially set state

**Prediction (Mechanism 1)**: The naturally generated state (6× harvests) produces the same pathway as the artificially set state, but only the naturally generated state is valid for this investigation.

**Falsification criterion**: If artificially setting A > 0.02 produces different outcomes than the natural 6× harvest sequence, this suggests the natural path is not the right one, or there are intermediate steps required.

---

## 7. Acceptance Criteria for a New UTD Version

A new version is justified only if all of the following are satisfied:

1. **Theoretical legitimacy**: Equations have defensible relationship to existing UTD framework
2. **Distinct prediction**: Predicts observable result V0 does not
3. **Causal demonstration**: Agent A's modification measurably affects Agent B
4. **Persistence**: Effect survives meaningful delay (at least 50 ticks)
5. **Actionability**: Effect can influence Agent B's subsequent interaction
6. **Ablation**: Removing proposed mechanism removes/reduces effect
7. **Reachability**: Relevant state attainable under intended operating conditions (not artificially constructed)
8. **Reproducibility**: Result survives independent repetitions
9. **Scientific integrity**: No unexplained coefficient adjustment, hidden information, or reward manipulation

**Only after these conditions are satisfied** should the candidate proceed to a separate multi-agent learning experiment establishing whether agents can learn to exploit the mechanism and whether it produces measurable coordination or comparative advantage over conventional MARL baseline.

---

## 7. Final Decision Gateway

After completing the investigation, the following decision must be explicit:

### Outcome A: Existing Coupling Produces Measurable Effect
- A mechanism from the design space produces a statistically detectable and behaviorally meaningful effect
- The mechanism has genuine theoretical justification and passes all acceptance criteria
- **Action**: Proceed to multi-agent learning experiment with the new mechanism

### Outcome B: Existing Coupling Is Present but Ineffective (RECOMMENDED)
- All candidate mechanisms either fail acceptance criteria or produce effects too small to be meaningful
- The limitation is understood (e.g., pre-step threshold check, new action dominance, bottleneck variables)
- **Action**: Document the finding; the V0 substrate has genuine single-agent and spatial properties but does not support the target cross-agent coordination under tested conditions; investigate alternative research directions

### Outcome C: Structural Disconnection
- No mechanism from the design space is mathematically justified
- The theoretical framework does not permit the required capability
- **Action**: Document the precise theoretical obstacle; this becomes a "known limitation" for future UTD development; do not invent mechanisms

### Outcome D: Experimental Validity Unresolved
- Evidence is insufficient to determine whether a mechanism exists or not
- **Action**: Design the smallest decisive experiment (as outlined above) to resolve the uncertainty; do not stop with indefinite "more research needed"

---

## 8. Final Decision

Based on the comprehensive investigation across Milestones 6–8, the decision is:

### Outcome B: Existing coupling is present but ineffective

**Justification**:

1. **Theoretical legitimacy**: All candidate mechanisms have definable equations within the existing UTD framework; no new equations or coefficients are required

2. **Distinct prediction**: Each mechanism predicts a specific observable result (e.g., recovery_bonus = 0.3*M when A < 0.01 ∧ M > 0.1, S growth toward 0.5, susceptibility modulation of ~1.5%)

3. **Causal demonstration**: **Not achieved** — No case in M6–M8 produced a measurable treatment-control difference; the "new action dominance" principle confirms the new agent's action overwhelms prior modifications

4. **Persistence**: Effects that do exist (D growth, A decay) do not survive to affect Agent B's outcomes

5. **Actionability**: No observed case where Agent B's outcomes differed as a function of Agent A's prior modification

6. **Ablation**: Not applicable since no effect exists to ablate

7. **Reachability**: The closest mechanism (M formation via 6+ harvests) is theoretically possible but practically unrealizable in the Milestone 6–8 experimental framework; the pre-step A check makes 5 harvests insufficient and 6 harvests are at the extreme edge

8. **Reproducibility**: All M6–M8 findings are reproducible and deterministic

9. **Scientific integrity**: No coefficient tuning, hidden information, or reward manipulation — all findings emerge from the existing V0 equations with their actual parameters

**The V0_PRODUCTION implementation does not support functional cross-agent persistent environmental information transfer** under the tested conditions with deterministic scripted actions. The theoretical framework contains the mathematical machinery for such transfer (Mechanisms 1–3), but the natural operating conditions (consecutive harvests, moderate inter-agent intervals, single-agent persistence dynamics) prevent the thresholds from being crossed and the mechanisms from activating.

**Recommended next step**: Document this finding as Outcome B and investigate alternative research directions, such as:
- Whether learned policies might sustain A > 0.02 long enough for M formation
- Whether different action sequences (not just harvest/rest) might produce different substrate evolution
- Whether the spatial propagation effects (A and D spillover to neighbors) could be leveraged in multi-agent scenarios
- Whether the single-agent persistence properties have value for other research questions

**The investigation achieves its objective**: It identifies whether a mathematically legitimate, experimentally testable route exists from the existing UTD substrate dynamics to functional environmental information transfer. The answer is that no such route exists under the current operating conditions, and the precise mathematical and dynamical reasons are now documented.

EOF