# V0 MECHANISM DIAGNOSIS

## Condition-by-Condition Classification Using Existing Theory and M6–M8 Evidence

### C1: Nonzero Sensitivity of Subsequent Outcomes

**Classification**: **Partially satisfied but below measurement resolution**

**Evidence**:
- All treatment-control differences = 0.0000 for all variables across 5 trials
- A_spike = 0.0044 in both treatment and control
- Resource after harvest = 90.02 in both
- D change = 0 in both
- Recovery bonus = 0 in both

**Mathematical analysis from M7 Stage C**:
- Partial derivatives exist for all downstream couplings
- But all derivatives produce effects 21–130× below the 0.0001 detection threshold
- D→degradation penalty: ∂(penalty)/∂D = 0 (D doesn't change from 1 harvest tick)
- M→recovery bonus: inactive (M<0.1)

**Classification**: **Partially satisfied but below measurement resolution**

---

### C2: Sufficient Persistence

**Classification**: **Satisfied for D; violated for A and S**

**Evidence**:
- **D**: Persists across inter-agent intervals
  - Single harvest + 50 REST steps: D = 0.011311 (113× above noise floor)
  - 5× harvests + 5 REST steps: D = 0.011311 (after 50 REST steps from 5× harvests)
  - D persistence horizon: 100+ ticks
- **A**: Decays below significance
  - Single harvest + 50 REST steps: A = 0.002035 (20× above noise, but decays quickly)
  - 5× harvests + 5 REST steps: A = 0.002035 (decayed from 0.021409)
  - A persistence horizon: ~10–30 ticks
- **S**: Effectively 0 throughout
  - Single/harvests: S = 0 (M=0 always)
  - 5× harvests + 5 REST steps: S = 0.000289 (barely above noise, from recenter)

**Persistence horizon**:
- A: ~10–30 ticks (half-life ~300 ticks at rest, but practical decay faster)
- D: 100+ ticks (0.0113 at 50 ticks, persists further)
- S: 0 through consecutive harvests; grows very slowly (time constant ~865 ticks)

**Classification**: **C2 satisfied for D; violated for A and S**

---

### C3: Signal Magnitude Above Background

**Classification**: **Violated in all cases**

**Quantitative comparison against 0.0001 threshold**:

| Modification | Effect Size | Ratio to Threshold |
|--------------|-------------|-------------------|
| S→A attenuation | 7.21×10⁻⁶ | 0.0721× (130× below) |
| D→Retention modulation | 1.5×10⁻⁵ | 0.15× (30× below) |
| A→Resource regen (50 ticks) | 9.75×10⁻⁴ | 9.75× (1.31%) |
| A→Susceptibility change | 1.096×10⁻⁵ | 0.1096× (21× below) |

**Key**: No effect exceeds the 0.0001 detection threshold.

**Classification**: **Violated**

---

### C4: Causal Pathway Survival

**Classification**: **Structurally present but functionally gated**

**Evidence**: 
- Mathematical pathway exists through V0 equations
- Three gating conditions block the pathway:
  1. **Pre-step check**: Memory formation uses pre-step A; after 4 harvests, pre-step A = 0.01725 < 0.02
  2. **M=0 bottleneck**: organisation = min(mSusc, dSusc) = min(0, dSusc) = 0 (M=0 always)
  3. **New action dominance**: New agent's HARVEST overwhelms prior modifications (21–130× below threshold)

**Classification**: **Partially satisfied** — mathematical pathway exists but is functionally gated

**Earliest broken link**: B.1.4 — Agent B Interaction → Measurable Outcome

---

### C5: Information Utility

**Classification**: **Not demonstrated**

**Reason**: A substrate modification that persists but has no actionable consequence is not functional environmental memory.

**Evidence from M6–M7**: No treatment-control differences in any outcome across M6–M7.

**Classification**: **Violated**

---

### C5: Actionability

**Classification**: **Not demonstrated**

**Reason**: Agent B's available actions do not change as a function of the substrate modification.

**Evidence**: Agent B's available actions (HARVEST, REST, MOVE) are the same regardless of substrate state.

**Classification**: **Violated**

---

### C5: Coordination

**Classification**: **Not demonstrated**

**Reason**: No evidence that multiple agents use the environmental information to produce coordinated behavior or a measurable collective advantage.

**Evidence from M6–M7**: M6 E4 (Stigmergy): C2 (persistent) underperformed C1 (non-persistent). M7: Zero treatment-control differences in all experiments.

**Classification**: **Violated**

---

### Summary Classification Table

| Condition | Classification | Key Reason |
|-----------|---------------|------------|
| C1: Nonzero sensitivity | Partially satisfied (below threshold) | Derivatives exist but < 0.0001 |
| C2: Sufficient persistence | D: satisfied; A: violated; S: violated | D persists; A decays; S never forms |
| C3: Signal above background | Violated | All effects < 0.0001 |
| C4: Causal pathway survival | Partially satisfied (structurally gated) | Pre-step check, M=0 bottleneck, new action dominance |
| C5: Information utility | Violated | No TC difference in any experiment |
| C5: Actionability | Violated | Agent B's actions unchanged |
| C5: Coordination | Violated | No team-level consequence |

---

### Overall Classification: Outcome B

**Existing coupling is present but ineffective**. The V0_PRODUCTION implementation contains downstream couplings, but under Milestone 6–8 conditions, all active couplings produce effects at least 21× below the 0.0001 detection threshold, and the one structurally zero effect (D→degradation penalty) is consistent with the experimental design.
"