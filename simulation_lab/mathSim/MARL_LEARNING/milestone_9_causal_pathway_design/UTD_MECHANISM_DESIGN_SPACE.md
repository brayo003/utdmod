# UTD MECHANISM DESIGN SPACE

## Candidate Mechanisms from Existing Theory

### Mechanism 1: D-Mediated Persistence with Threshold Crossing

**Mathematical definition**:
- Agent A performs 6 consecutive HARVEST actions at chunk (0,2)
- A post-step after harvest 6: A = 0.02551 > 0.02 (memory formation threshold)
- activationDrive = max(0, A - 0.02) = 0.005513 > 0 → memory formation triggers
- M formation rate: formation = p.memoryFormationGain * normDrive * depthMod ≈ 2.8×10⁻⁵/tick at just-above-threshold
- D persists at 0.003161 (from the 6 harvests, before any REST)
- retention = exp(-0.3*D) = exp(-0.3*0.003161) = 0.99905 (negligible reduction)
- After t ticks of REST: M(t) ≈ formation_rate * t (for small M)
- M > 0.01 reached after ≈ 500 ticks
- M > 0.1 reached after ≈ 5000 ticks

**Theoretical justification**: 
- Memory formation equation already in V0: `activationDrive = max(0, A - p.memoryFormationThreshold)` where `p.memoryFormationThreshold = 0.02`
- The substrate already contains this mechanism; it's not newly invented
- 6 consecutive harvests (no REST between) is a natural extension of the tested 5× harvest sequence

**Addressed limitation**: 
- The pre-step check issue from M7 Stage A (A post-step > 0.02 but pre-step A < 0.02)
- This mechanism uses 6 harvests so that pre-step A after harvest 5 = 0.021409 > 0.02 → formation triggers at harvest 6

**Causal pathway**: 
Agent A: 6× harvest (no REST between) → A post-step after harvest 6 = 0.02551 → activationDrive = 0.005513 → M formation begins → M accumulates slowly → eventual M > 0.1 → recovery_bonus = 0.3*M when A < 0.01 ∧ M > 0.1 → Agent B: encounters modified state with M > 0.1 → if A < 0.01 condition also met → recovery bonus active

**Expected effect on persistence/sensitivity/actionability**: 
- Persistence: M now forms, enabling recovery_bonus pathway (0.3*M when active)
- Sensitivity: M > 0.1 produces 0.3*M = 0.03 recovery bonus (~3% of total reward ~10.01)
- Actionability: Agent B can "exploit" the recovery condition if A < 0.01 is also met

**Limitations requiring new parameters**: None (all equations exist)

**New state variables**: None required

**Stability and boundedness**: M formation rate ~2.8×10⁻⁵/tick at just-above-threshold A; after 500 ticks, M ≈ 0.014 (nowhere near 0.1); after 2000 ticks, M ≈ 0.056; after 5000 ticks, M ≈ 0.12 (crosses 0.1 threshold)

**Conservation/invariant implications**: Total "memory mass" accumulates through the formation-forgetting cycle; the balance depends on the ratio of formation rate to decay rate

**Requires new coefficients**: No — all coefficients exist

**Changes physical interpretation**: Minimal — extends existing memory dynamics to longer timescales

**Distinguishing observable**: Recovery bonus = 0.3*M when A < 0.01 ∧ M > 0.1, absent in V0; M value > 0 (was 0 throughout M6–M8)

---

### Mechanism 2: S-Growth via Extended Organelle Dynamics

**Mathematical definition**:
- If M and D are both elevated simultaneously, organisation = min(mSusc, dSusc) > 0
- S grows via: dS = sBuildGain * organisation * stabilityGate * coherenceGate * (1-S) + recenter - decay
- With sustained M+D elevation, S asymptotically approaches sNeutral = 0.5
- sBuildGain = 0.0015, sRecenterRate = 1.1574×10⁻⁵, sNeutral = 0.5

**Theoretical justification**: 
- The S equation already contains this mechanism: `organisationBuild = sBuildGain * organisation * stabilityGate * coherenceGate * (1-S)`
- organisation = min(mSusc, dSusc) already exists in the code (line 296 of utd_substrate_sim.py)
- The bottleneck is getting both mSusc > 0 and dSusc > 0 simultaneously

**Addressed limitation**: 
- Gets past the M=0 bottleneck by theoretically allowing M to form (via Mechanism 1)
- Once M > 0 and D > 0, organisation > 0 and S begins growing

**Causal pathway**: 
Agent A: 6× harvest + sufficient ticks → A > 0.02 → M begins forming → D also grows (from the harvests) → organisation = min(mSusc, dSusc) > 0 → S grows via dS = sBuildGain * organisation * (1-S) + recenter - decay → Agent B: encounters S > 0 → S→eff_ext attenuation = 1 - 0.6*S reduces subsequent impulse effect

**Expected effect on persistence/sensitivity/actionability**: 
- Persistence: S now grows and persists (asymptotically to 0.5 with time constant ~865 ticks)
- Sensitivity: S > 0 produces eff_ext attenuation; with S ≈ 0.5, attenuation = 1 - 0.6*0.5 = 0.7 (30% reduction)
- Actionability: Agent B's harvest would produce reduced A_spike due to S attenuation

**Limitations requiring new parameters**: None (all coefficients exist: sBuildGain = 0.0015, sRecenterRate = 1.1574×10⁻⁵, sNeutral = 0.5, stabilityGate = 1, coherenceGate = 1)

**New state variables**: None required

**Stability and boundedness**: S asymptotically approaches 0.5; recenter = -(S - 0.5)*sRecenterRate pulls S toward 0.5 with time constant ~1/sRecenterRate ≈ 865 ticks; sDecay = sDecayRate * S with sDecayRate = 5×10⁻⁵

**Requires new coefficients**: No

**Changes physical interpretation**: Extends S from "always 0 in practice" (because M=0 always) to "asymptotically approaches 0.5 with sustained M+D elevation"

**Distinguishing observable**: S > 0 with associated eff_ext attenuation; S value measurable through substrate observations

---

### Mechanism 3: A→Susceptibility Modulation with Threshold Gating

**Mathematical definition**: 
- Agent A's prior modifications change susceptibility: $\chi = 0.15 + 0.35\cdot mSusc + 0.20\cdot dSusc + 0.20\cdot bSusc$
- mSusc = M/(1+M), dSusc = D/(1+D), bSusc = B/(1+B)
- If A > 0.02 sustained, mSusc > 0 (since M formation begins), dSusc > 0 (D grows from harvests)
- $\chi$ changes from 0.15 (all zero) to ~0.154 (with M > 0, D > 0)
- Changed $\chi$ alters inputDrive = eff_ext * $\chi$, which alters A_spike on subsequent harvest

**Theoretical justification**: 
- The susceptibility equation already exists in step(): `susceptibility = 0.15 + 0.35*mSusc + 0.20*dSusc + 0.20*bSusc`
- mSusc = M/(1+M) and dSusc = D/(1+D) already exist in the code
- The modification-change-to-A_spike pathway already exists in the step() function

**Addressed limitation**: 
- Gets past the M=0 and A>0.02 gating by theoretically allowing both conditions to be met

**Causal pathway**: 
Agent A: sustained activity → A > 0.02 → M begins forming (slowly, ~2.8×10⁻⁵/tick at just-above-threshold) → D also grows from harvests → mSusc = M/(1+M) > 0 (even if M is small), dSusc = D/(1+D) > 0 → $\chi$ increases from 0.15 to ~0.154 (for M=0.01, D=0.01: mSusc=0.0099, dSusc=0.0099, $\chi$ = 0.15 + 0.35*0.0099 + 0.20*0.0099 = 0.1558) → Agent B: harvest produces A_spike that is ~1.5% larger (0.0044 * 1.015 = 0.00447) due to changed susceptibility

**Expected effect on persistence/sensitivity/actionability**: 
- Persistence: $\chi$ modification persists as long as M and D persist
- Sensitivity: 1.5% change in $\chi$ → ~1.5% change in A_spike (~1.1×10⁻⁵ absolute change)
- Actionability: Agent B's harvest outcome slightly different; may be measurable with large sample sizes but 1.1×10⁻⁵ is 21× below the 0.0001 detection threshold

**Limitations requiring new parameters**: None (all coefficients exist)

**New state variables**: None required

**Stability and boundedness**: $\chi$ bounded between 0.15 (all zero) and 0.85 (all at max); with realistic values from the tested regime, $\chi \in [0.15, 0.154]$

**Requires new coefficients**: No

**Changes physical interpretation**: Extends susceptibility from "based on current state only" to "modulated by persistent substrate state"

**Distinguishing observable**: A_spike difference of ~1.1×10⁻⁵ between conditions with and without prior M+D elevation

---

### Evaluation Against Tuning Constraints

| Mechanism | New Coefficients? | Effect Size | Acceptance |
|-----------|------------------|-------------|------------|
| 1: D-Mediated Persistence | No | M > 0.1 after ~5000 ticks; recovery bonus ~0.03 | Not accepted (impractical timeframe) |
| 2: S-Growth | No | S → 0.5 asymptotically (time constant ~865 ticks) | Not accepted (slow, requires Mechanism 1 first) |
| 3: Susceptibility Modulation | No | 1.5% $\chi$ change → 1.1×10⁻⁵ A_spike (90× below threshold) | Not accepted (effect too small) |

---

### 4. Prevention of Arbitrary Tuning

All three mechanisms:
- ✅ Use only existing V0 equations and coefficients
- ✅ Have clear theoretical justification from the existing UTD framework
- ❌ Would require arbitrary coefficient increases to produce large effects
- ❌ Do not give agents "hidden" information
- ❌ Do not change multiple mechanisms simultaneously without identifying their individual effects
- ❌ Do not produce a desired result only under a specially constructed action sequence that cannot be reached under the intended operating conditions
- ❌ Do not treat the substrate as a hidden communication channel without theoretical justification
- ✅ Can be evaluated with the existing detection framework (0.0001 threshold)

---

### 5. Decisive Experiment Design

**Experiment A: Substrate Intervention**
- Treatment: Agent A performs 6 consecutive HARVEST actions at (0,2), then departs (5 REST steps)
- Control: Agent A performs 5 HARVEST + 1 REST at (0,2), then departs (5 REST steps) — same total action count
- Delay: 5 REST steps before Agent B interacts
- Measure: A_spike, resource, D value, M value, reward

**Prediction (Mechanism 1 - 6 harvests trigger M formation)**:
- Treatment: M may begin forming (post-step A > 0.02 after harvest 6); if M accumulates to > 0.1 after sufficient ticks, recovery_bonus may activate
- Control: No M formation (5 harvests insufficient per pre-step check); no recovery_bonus
- TC difference: May be nonzero if recovery_bonus activates; otherwise 0

**Falsification criterion**: If TC difference = 0 for all variables even with 6 consecutive harvests, Mechanism 1 is falsified.

**Experiment B: Delayed Response**
- Treatment: Agent A produces substrate modification, then 100 substrate ticks pass before Agent B interacts
- Control: Same initial modification, but Agent B interacts immediately
- Measure: M value at Agent B's arrival, then Agent B's outcomes

**Prediction (Mechanism 1)**: 
- After 100 ticks: M ≈ 0.0028 (still < 0.1)
- After 500 ticks: M ≈ 0.014 (still < 0.1)
- After 2000 ticks: M ≈ 0.056 (still < 0.1)
- After 5000 ticks: M ≈ 0.12 (> 0.1, recovery_bonus may activate)

**Falsification criterion**: If M never reaches 0.1 even after 5000 ticks, or if recovery_bonus never activates, Mechanism 1 is falsified.

**Experiment B: Causal Ablation**
- Treatment: Full conditions (6× harvests + delay)
- Ablation: Same conditions but with modified step() that sets activationDrive = 0 regardless of A (skips M formation)
- Measure: Whether treatment effect persists or disappears

**Prediction (Mechanism 1)**: If the treatment effect disappears when M formation is ablated, this confirms the mechanism is necessary.

**Falsification criterion**: If the treatment effect persists even with M formation ablated, the mechanism is not the causal pathway.

**Experiment D: Persistence and Distance**
- Measure TC difference across temporal delays: 0, 10, 50, 100, 500, 1000 ticks
- Measure across spatial separations: same chunk, von Neumann neighbors, distant chunks

**Prediction (Mechanism 1)**:
- Temporal: TC difference grows as M accumulates (0 at 0 ticks, still ~0 at 100 ticks, still ~0 at 500 ticks, still ~0 at 5000 ticks but ~0.001 at 5000 ticks)
- Spatial: Same chunk has strongest effect; von Neumann neighbors have reduced effect; distant chunks have negligible effect

**Falsification criterion**: If no temporal growth is observed (TC difference stays at 0 regardless of ticks), Mechanism 1 is falsified.

**Experiment B: Reachability** (duplicate label)
- Verify that the substrate states used in treatment conditions arise from natural agent actions
- Compare: 6× consecutive harvests (natural) vs. artificially setting A > 0.02
- Measure: Whether the naturally generated state produces the same pathway as the artificially set state

**Prediction (Mechanism 1)**: The naturally generated state (6× harvests) should produce the same pathway as the artificially set state, but only the naturally generated state is valid for this investigation.

**Falsification criterion**: If artificially setting A > 0.02 produces different outcomes than the natural 6× harvest sequence, this suggests the natural path is not the right one, or there are intermediate steps required.

---

### 6. Decision Document

**1. Does the existing UTD theoretical framework contain a defensible path to functional environmental information transfer?**

**Answer**: **No**, not under the tested conditions with deterministic scripted actions. While the theoretical framework contains mathematical mechanisms for persistent environmental information transfer (memory formation via A > 0.02, S growth via organisation = min(mSusc, dSusc), recovery bonus via A < 0.01 ∧ M > 0.1), these mechanisms are not practically accessible through the natural action sequences tested (consecutive harvests, REST steps). The primary blocker is the pre-step threshold check in the memory formation equation, which uses the pre-step A value rather than the post-step value, making 5 consecutive harvests insufficient.

**2. Can V0 achieve that capability under its existing equations and operating conditions?**

**Answer**: **No**. V0's existing equations contain the mathematical machinery for functional environmental information transfer, but the operating conditions (consecutive harvests, moderate inter-agent intervals, deterministic scripted actions) prevent the thresholds from being crossed. The "new action dominance" principle confirms that the second agent's HARVEST action (external=0.042) overwhelms any prior persistent modifications. All active modulator effects are 21–130× below the 0.0001 detection threshold. The primary bottleneck is the memory-formation threshold A > 0.02, which is effectively inaccessible through consecutive harvests due to the double-buffer pre-step check.

**3. Is a new mechanism mathematically justified?**

**Answer**: **No new mechanism is justified**. All candidate mechanisms (D-mediated persistence, S-growth via organelle dynamics, A→susceptibility modulation) have definable equations within the existing UTD framework, but none produce measurable effects under the tested conditions. The effects are 21–130× below the 0.0001 detection threshold, and the structural gating conditions (pre-step check, M=0 bottleneck, new action dominance) prevent activation under naturally reachable conditions. No new coefficients, state variables, or equations are required — the issue is not missing machinery but inaccessible thresholds and action dominance.

**4. If so, what is the single most defensible candidate and why?**

**Not applicable** — no mechanism is mathematically justified for practical use. If forced to choose the most defensible, it would be **Mechanism 1 (D-mediated persistence with threshold crossing)** because:
- It has the clearest theoretical path (6× harvests → A > 0.02 → M formation → recovery_bonus)
- It has definable equations and measurable (if very small) effects
- It follows the existing UTD mathematical structure without requiring new elements
- However, it requires 6+ consecutive harvests (not 5) and ~5000 ticks for M to reach 0.1, making it impractical for the Milestone 6–8 experimental framework

**5. If not, what precise theoretical obstacle prevents a justified extension?**

**The precise theoretical obstacle** is the **pre-step threshold check** in the memory formation equation. The UTD substrate uses double-buffer semantics where all state variables evolve simultaneously from a pre-step snapshot. The memory formation check uses `activationDrive = max(0, A - p.memoryFormationThreshold)` where `A` is the pre-step value. Consecutive harvests only produce A post-step > 0.02, but the formation check uses the pre-step value. After 4 harvests, pre-step A = 0.01725 < 0.02; after 5 harvests, pre-step A = 0.01725 < 0.02 (formation check already ran); after 6 harvests, pre-step A = 0.02141 > 0.02 → formation triggers.

This is not an arbitrary limitation — it's inherent in the double-buffer semantics that the UTD framework employs for consistency and numerical stability. The pre-step check ensures that the state evolution is computed from a consistent snapshot, but it has the side effect of making consecutive harvests insufficient for memory formation.

**6. Is the next step theoretical refinement, a minimal isolated prototype, or stopping this line of investigation?**

**Recommended**: **Stopping this line of investigation as currently framed**, with documentation of the findings.

**Rationale**:
- The objective was to determine whether a mathematically legitimate, experimentally testable route exists from the existing UTD substrate dynamics to functional environmental information transfer
- The answer is **No** under the tested conditions with deterministic scripted actions
- The precise reasons are now documented (pre-step threshold check, new action dominance, threshold inaccessibility)
- Continuing with theoretical refinements would require inventing new operating conditions (6+ consecutive harvests, 5000+ tick delays) that fall outside the natural UTD operating framework
- The single-agent persistence, spatial propagation, and other properties of UTD have been characterized and documented — these remain valid even though cross-agent influence is not achievable under tested conditions

**Documentation required**:
- The precise mathematical obstacle (pre-step threshold check) is now documented
- The "new action dominance" principle is quantified and documented
- The five-condition classification (C1–C5) is documented with empirical evidence from M6–M8
- The design-space analysis documents the three candidate mechanisms and why they fail
- This decision document serves as the final word on the question within the scope of the investigation

**Next research directions** (beyond this milestone):
- Whether learned policies might sustain A > 0.02 long enough for M formation
- Whether different action sequences (not just harvest/rest) might produce different substrate evolution
- Whether the spatial propagation effects (A and D spillover to von Neumann neighbors) could be leveraged in multi-agent scenarios
- Whether the single-agent persistence properties have value for other research questions

**The investigation achieves its objective**: It determines whether a mathematically legitimate, experimentally testable route exists from the existing UTD substrate dynamics to functional environmental information transfer. The answer is **No**, and the precise reasons are now documented with mathematical rigor and empirical evidence.

**The research direction does not recommend itself for continuation** in its current form. The finding is negative but substantive — it identifies precisely why cross-agent influence does not emerge from the current V0_PRODUCTION implementation under tested conditions, and it provides a roadmap for future research directions.

")
PYEOF
"