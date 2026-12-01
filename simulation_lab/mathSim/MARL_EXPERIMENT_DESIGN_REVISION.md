# UTD-MARL Experiment Design Revision

**Revision Date**: 2026-12-01
**Git Commit**: 6a99775

---

## 1. Purpose

Revise E1–E4 experiment designs to genuinely test their stated research questions, based on findings from the post-experiment audit and learning validation.

---

## 2. E1 — Independent Behaviour (Retained with Clarifications)

### 2.1 Retained Design Elements
- **Agents**: 2 independent agents, no explicit communication
- **Environment**: 4×4 grid, V5 substrate, 500-tick episodes
- **Policies**: Random (uniform), Scripted Harvest (resource > 5 threshold)
- **Metrics**: Return, resources harvested, degradation, recovery, success rate
- **Seeds**: 3 independent seeds, results reported as mean ± std

### 2.1.1 Clarifications
- **Resource vs Return**: Return ≈ Resources − 0.5×degradation×steps + 0.01×success_rate×steps. Both are reported separately.
- **Recovery = 0 expected**: 500-tick episodes insufficient for M > 0.1 ∧ A < 0.01 condition.
- **Success rate = 1.00**: Both policies complete 500 steps without termination.

### 2.1.2 Enhancements
- Report individual seed results (not just means)
- Report per-step resource acquisition trend
- Include degradation trend over time
- Document the Return ≈ Resources ≈ Resources − 0.5×degradation×steps + 0.01×steps relationship

### 2.1.2 What E1 Does NOT Test
- No cooperation or competition mechanisms
- No stigmergic information transfer
- No policy learning or adaptation
- Agents act myopically (one-step decision)

---

## 3. E2 — Genuine Cooperation

### 3.1 Design Revision Rationale
E2 previously had **no demonstrated cooperation** because the policy was identical to E1's Scripted Harvest. This revision introduces genuine cooperation mechanisms.

### 3.2 Cooperation Mechanism Options

| Mechanism | Description | Implementation Complexity |
|-----------|-------------|------------------------|
| **Complementary Collection** | Agent 0 harvests resource type A, Agent 1 harvests resource type B | Medium — requires resource type discrimination |
| **Spatial Task Allocation** | Agents divide grid regions; each agent harvests its allocated region | Medium — requires spatial coordination |
| **Division of Labour** | One agent harvests, one agent rests/guards | Low — simplest cooperation mechanism |
| **Joint Actions** | Specific action combinations produce better outcomes (e.g., HARVEST by both, then REST) | High — requires action-space coordination |

### 3.3 Recommended Design: Division of Labour

**Design**: Agent 0 always HARVESTs, Agent 1 always RESTs. Then swap roles after 250 steps. 

**Rationale**:
- Clear division of labour
- Easy to understand and verify
- Can compare individual vs. collective rewards
- Can test if role-swap improves or hinders total return

**Implementation**:
```python
def division_of_labour_policy(agent_id, step_count, obs):
    """Agent 0 harvests first 250 steps, then rests. Agent 1 does opposite."""
    if agent_id == 'agent_0':
        if step_count < 250:
            return 0  # HARVEST
        else:
            return 1  # REST
    else:  # agent_1
        if step_count < 250:
            return 1  # REST
        else:
            return 0  # HARVEST
```

**Comparison Baselines**:
- **E1 Random**: Both agents random → baseline
- **E1 Scripted**: Both use threshold policy → baseline
- **E2 Division of Labour**: Role-swapping agents → cooperation test

**Expected Outcomes if Cooperation Emerges**:
- Higher total return than independent agents (E1)
- Role-swap at step 250 causes return change (testing adaptability)
- Collective return > sum of individual returns (if cooperation effective)

### 3.3 Alternative: Complementary Collection (More Complex)

**Design**: 
- Agent 0 harvests "high-value" resources (diamond, ancient debris)
- Agent 1 harvests "low-value" resources (stone, coal)
- Both agents observe resource type via obs[...] (if available) or via spatial patterns

**Rationale**: More realistic cooperation scenario, but requires resource-type discrimination.

**Rationale for Recommended Design**: Division of labour is simpler, clearer, and more directly tests cooperation without requiring resource-type discrimination.

---

## 4. E3 — Genuine Competition

### 4.1 Design Revision Rationale
E3 previously had **implicit competition** from shared resource consumption without designed competitive objectives. This revision introduces genuine competitive structures.

### 4.1.1 Competition Mechanisms

| Mechanism | Description | Implementation |
|-----------|-------------|----------------|
| **Zero-Sum Resource** | Agent 0's harvest reduces Agent 1's available resources | Harvest amount subtracted from shared pool |
| **Spatial Competition** | Agents compete for same-grid regions | Agents penalized for overlapping regions |
| **Opposing Reward Functions** | Agent 0 maximizes harvest, Agent 1 maximizes avoidance | Different reward shaping |

### 3.2 Recommended Design: Zero-Sum Resource Competition

**Design**: 
- Shared resource pool: total resources = 100.0 across all chunks
- Agent 0's harvest reduces the shared pool
- Agent 1's harvest also reduces the shared pool
- Each agent observes the shared pool level in its observation

**Implementation**:
```python
# In environment step():
shared_pool = total_resources_across_all_chunks
# When agent harvests:
shared_pool -= harvest_amount
# Observation includes:
obs = [A, M, D, B, S, resource_per_chunk, shared_pool_level, ...]
```

**Comparison Baselines**:
- **E1 Random**: Both random, shared pool depletes randomly
- **E1 Scripted**: Threshold policy, shared pool depletes predictably
- **E3 Competitive**: Zero-sum resource competition → genuine conflict

**Expected Outcomes**:
- Agents harvest less total resources than E1 (competition)
- Higher degradation (more frequent harvesting to compete)
- Lower individual returns (each agent gets less)
- Possible adaptive behavior (agents learn to harvest at different times)

### 3.3 Alternative: Spatial Competition

**Design**: 
- 4×4 grid, each agent "owns" a region
- Overlap region penalized (negative reward)
- Agents can move to "claim" new regions

**Rationale**: More realistic spatial competition, but more complex to implement.

**Rationale for Recommended Design**: Zero-sum resource competition is simpler and more directly tests the competition hypothesis.

---

## 5. E4 — Stigmergic Agents (Central Research Experiment)

### 5.1 E4 Design Revision Rationale
E4 previously suffered from **no demonstrated inter-agent stigmergic coordination**. This revision introduces controlled conditions that isolate persistent substrate-mediated information.

### 5.2 Required Conditions

| Condition | Purpose | Key Difference |
|-----------|---------|----------------|
| **Condition A — No Persistent Information** | Baseline: environmental modifications do not carry between episodes | Substrate fully reshuffled after each episode |
| **Condition B — Persistent Substrate** | Test condition: modifications persist and affect later agents | Substrate state carries between episodes |
| **Condition C — Conventional Shared-State Baseline** | Compare against ordinary shared state | Agents observe current state but no historical persistence channel |
| **Condition D — Persistence Ablation** *(optional)* | Remove historical information while preserving current conditions | Selective removal of historical channel |

### 5.3 Critical Distinction (Mandatory)

**The experiment must distinguish three causes of agent behaviour**:

1. **Agents responding to current resource availability**: ✅ Standard environment behaviour
2. **Agents responding to environmental degradation**: ✅ Degradation D affects harvesting decisions
3. **Agents responding to persistent information left by other agents**: ❓ **THE KEY TEST**

**Only the third directly supports the stigmergy claim**.

**Observation Design Restriction**: 
The observation design must **not** give stigmergic agents extra information unavailable to controls, except where that information channel is the explicitly tested independent variable.

### 5.3.1 Condition Details

**Condition A — No Persistent Information**:
- After each episode: all substrate state (A, M, D, B, S) reset to initial values
- Next episode starts with identical initial conditions
- **No historical information** carries between episodes
- **Control**: Establishes baseline performance without persistence

**Condition B — Persistent Substrate**:
- Substrate state carries between episodes
- A, M, D, B, S values from previous episode affect the next episode
- **Test condition**: Does prior agent modification influence later agent behaviour?
- **Expected if stigmergy works**: Agent B's behaviour affected by Agent A's prior modifications

**Condition C — Conventional Shared-State Baseline**:
- Agents observe current substrate state (A, M, D, B, S)
- No historical persistence channel
- **Comparison**: Establishes whether persistent information matters beyond current state
- **Expected**: If C2 > C3, persistent information provides advantage

**Condition D — Persistence Ablation** (optional):
- Preserve current substrate conditions (A, M, D, B, S values)
- But selectively remove the historical information channel
- E.g., shuffle only M (memory) while keeping A, D, B, S fixed
- **Tests**: Which substrate variable carries the stigmergic information?

### 5.4 Agent Policy Design for E4

**Policy must be capable of**:

1. Detecting relevant substrate changes (A, M, D, B, S variations)
2. Distinguishing potentially useful traces from harmful changes
3. Altering movement or harvesting decisions based on those traces
4. Leaving modifications that can influence subsequent agents
5. Adapting when environmental conditions change

**Prohibited**: 
- Hardcoding a successful route or predetermined coordination pattern
- Explicit communication between agents
- Using information unavailable to control conditions

**Policy Example (Learning-Compatible)**:
```python
def stigmergic_policy_v2(obs, condition_history):
    """
    Policy that can learn to respond to persistent substrate information.
    
    obs: current 32-dim observation
    condition_history: info about which condition this episode is
    """
    # Extract relevant features
    d_val = obs[2]    # Degradation
    m_val = obs[1]    # Memory
    resource = obs[5] # Resource
    
    # Policy logic (to be learned, not hardcoded)
    if condition == 'C2':  # Persistent substrate
        # Check if this is a "previously harvested but recovering" chunk
        if d_val > 0.1 and m_val > 0.05:
            return 1  # REST - wait for recovery
        elif d_val < 0.05 and m_val > 0.0:
            return 0  # HARVEST - recently active but recovering
    elif condition == 'C1':  # No persistence
        # Random or threshold-based (no persistent info)
        if resource > 5.0:
            return 0  # HARVEST
        else:
            return 1  # REST
    elif condition == 'C3':  # Baseline/random
        return np.random.randint(0, 6)
    
    return np.random.randint(0, 6)
```

### 5.5 E4 Experimental Sequence

| Step | Action | Purpose |
|------|--------|-----------|
| 1 | Run Condition A (no persistence) × 3 seeds | Establish baseline |
| 2 | Run Condition B (persistent) × 3 seeds | Test stigmergy hypothesis |
| 3 | Run Condition C (baseline) × 3 seeds | Compare against controls |
| 4 | Analyse: Does B > A + B > C? | Evidence for/against stigmergy |

**Success Criterion**: Condition B shows statistically significant advantage over Condition A AND Condition C, specifically in behavioural changes attributable to persistent substrate information.

### 5.5 Confounders and Mitigations

| Confounder | Mitigation |
|------------|------------|
| Movement contamination | Same harvest threshold for all conditions; document in report |
| No explicit communication | Ensure agents have no communication channel; test only substrate-mediated effects |
| Policy confounds | Use identical policies across conditions (only condition variable differs) |
| Episode length | 500 steps sufficient for substrate modifications to form/be detected |
| Resource variability | Fixed initial resource (100.0 per chunk); same across conditions |

---

## 5.5 Revised Experiment Sequence

| Phase | Experiment | Status |
|-------|------------|--------|
| **Phase 1** | E1 — Independent behaviour | ✅ Completed (validated) |
| **Phase 2** | E2 — Genuine cooperation | 🔄 Design revision needed |
| **Phase 3** | E3 — Genuine competition | 🔄 Design revision needed |
| **Phase 3** | E4 — Stigmergic coordination | 🔄 Design revision needed (controlled conditions) |

---

## 6. Revised Experimental Sequence

| Phase | Experiment | Key Changes | Priority |
|-------|------------|-------------|----------|
| **Phase 1** | E1 — Independent behaviour | Retain with clarified metrics | ✅ Complete |
| **Phase 2** | E2 — Cooperation | Division of labour mechanism | 🔄 High |
| **Phase 3** | E3 — Competition | Zero-sum resource competition | 🔄 High |
| **Phase 4** | E4 — Stigmergy | Controlled conditions A/B/C/D | 🔄 Highest |

---

## 7. Revised Reproducibility Requirements

| Requirement | Detail |
|-------------|--------|
| Per-experiment recording | Git commit, simulator hash, environment hash, parameter config, reward config, agent architecture, training config, random seeds, dependency versions |
| Never overwrite | Use new run identifiers; preserve prior results |
| Separate training/evaluation seeds | Different seeds for training vs. evaluation |
| Statistical reporting | Mean ± std, individual seed outcomes, confidence intervals, effect sizes |
| Failed runs | Document; do not remove without technical reason |
| No post-hoc tuning | Do not tune conditions after examining results |

---

## 8. Output Directory Structure (Revised)

```
run/experiments/
├── E1/
│   ├── E1_seed0/
│   │   └── results.json
│   ├── E1_seed1/
│   │   └── ...
│   └── E1_seed2/
│       └── ...
├── E2/
│   ├── E2_seed0/
│   │   └── ... (division of labour mechanism)
│   ├── E2_seed1/
│   │   └── ...
│   └── E2_seed2/
│       └── ...
├── E3/
│   ├── E3_seed0/
│   │   └── ... (zero-sum resource competition)
│   ├── E3_seed1/
│   │   └── ...
│   └── E3_seed2/
│       └── ...
└── E4/
    ├── E4_C1_seed0/    # No persistence
    │   └── ...
    ├── E4_C2_seed0/    # Persistent substrate
    │   └── ...
    ├── E4_C3_seed0/    # Baseline
    │   └── ...
    └── E4_C4_seed0/    # Persistence ablation (optional)
        └── ...
```

---

## 8. Revised Statistical Analysis Plan

For each experiment:
- Report mean and standard deviation across ≥3 seeds
- Report individual seed outcomes (do not remove unfavourable runs)
- Calculate 95% confidence intervals where appropriate
- Use suitable statistical comparisons (t-test for Condition A vs B in E4)
- Report effect sizes (Cohen's d or similar)
- Distinguish statistical significance from practical significance
- Identify failed or unstable runs and document reasons
- Use separate training and evaluation seeds

---

## 9. Revised Scientific Interpretation Guidelines

**Separate**:
- What the code implements
- What the simulator represents
- What the agents learned (if learning occurred)
- What the experiments measured
- What the statistical results support
- What remains speculative

**Do NOT**:
- Claim that MARL proves UTD's underlying physical or mathematical theory
- Claim that stigmergy has been demonstrated merely because agents interact with a persistent environment
- Describe a training pipeline as validated merely because it completes without errors
- Claim emergent cooperation without measurable evidence
- Claim UTD outperforms conventional environments without a controlled comparison

---

## 10. Final Check Before Experiment Execution

Before running revised E1–E4:

- [ ] E1: Baseline validated; metrics clarified
- [ ] E2: Division of labour mechanism designed
- [ ] E3: Zero-sum resource competition designed
- [ ] E4: Conditions A/B/C designed; policy capable of responding to persistent substrate
- [ ] Learning system validated (or rule-based baselines confirmed adequate)
- [ ] Statistical analysis plan documented
- [ ] Reproducibility requirements documented
- [ ] No Java production equations modified
- [ ] Git state preserved (no commit/push/reset/discard)

---

## 10. Execution Order

1. **E1** — Baseline independent behaviour (retain with clarified metrics)
2. **E2** — Cooperation (division of labour mechanism)
3. **E3** — Competition (zero-sum resource competition)
4. **E4** — Stigmergy (controlled conditions A/B/C)

**Stop if**: Foundational environment defect makes subsequent experiments uninterpretable. Document the defect and evidence.

---