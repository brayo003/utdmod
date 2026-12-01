# UTD-MARL Experiment Protocol

**Protocol Date**: 2026-12-01
**Git Commit**: 6a99775

---

## 1. Experiment E1: Independent Agents

### 1.1 Original Hypothesis (from sim1.md)
"Can agents learn useful policies without coordination?"

### 1.2 Research Question
Do independently acting agents acquire resources, avoid environmental degradation, and adapt to changing conditions without explicit communication or cooperation?

### 1.3 Experimental Configuration

| Component | Specification |
|-----------|---------------|
| **Agents** | 2 agents (agent_0, agent_1) |
| **Grid** | 4×4 chunks |
| **Substrate Variant** | V5 (combined retention) — production-aligned |
| **Max Steps** | 500 ticks per episode |
| **Episode Budget** | 30 episodes per seed |
| **Seeds** | 3 independent seeds (minimum for statistical baseline) |
| **Agent Policies** | 
   - Random policy: uniformly random action from {HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W}
   - Scripted harvest policy: harvest when local resource > 5, else move toward neighbor with highest resource
   - Simple PPO agent: linear policy with reinforcement weight update (previously trained for 20 episodes) |
| **Reward Function** | R = 1.0×resource − 0.5×degradation + 0.3×recovery + 0.01×survival |
| **Substrate Dynamics** | utd_substrate_sim.py V5 variant, 0.25s timestep, simultaneous Euler steps |
| **Action Space** | 6 discrete: HARVEST=0, REST=1, MOVE_N=2, MOVE_S=3, MOVE_E=4, MOVE_W=5 |
| **Observation Space** | 32 dim: local [A,M,D,B,S,resource] + 4 neighbors × 6 + position [x_norm, y_norm] |
| **Termination Conditions** | Max steps (500) OR resource depletion across all chunks < threshold (1.0) |
| **Evaluation Metrics** | 
   - Mean episode return (sum of per-step rewards)
   - Individual agent returns
   - Total resources harvested
   - Mean environmental degradation (avg D across chunks)
   - Mean recovery (fraction of chunks with A < 0.01 and M > 0.1)
   - Survival (episodes not terminated early)
   - Spatial distribution of agents |

### 1.4 Control Conditions
- **No communication**: Agents do not share policy parameters, observations, or reward signals
- **Shared environment**: Both agents act on the same substrate; agent actions modify shared chunk state
- **Identical initial conditions**: Same random seed initialization for each seed run
- **Identical action space**: Both agents have same 6-action discrete space

### 1.5 Procedure

#### 8.1 E1 Reset
1. Initialize environment with seed s
2. Record initial substrate state (A, M, D, B, S for all chunks)
3. Record initial resource levels across all chunks

#### 8.2 E1 Step Loop (per episode)
For t = 1 to 500:
1. Each agent a selects action a_t^a ∈ {HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W}
   - For Random policy: uniform random selection
   - For Scripted policy: harvest if local resource > 5, else move toward best neighbor
   - For PPO agent: select action from policy(observation_a_t^a)
2. All agents act simultaneously (Parallel API semantics)
3. Environment steps: substrate integration + resource updates
4. Record: observations, actions, rewards, terminations, substrate state changes

#### 8.3 E1 Termination
- Episode ends at t = 500, OR
- Resource depletion: total chunks resource < 1.0

#### 8.4 E1 Evaluation (per episode)
Compute:
- total_reward = Σ_t Σ_a reward_a(t)
- resources_harvested = Σ_t Σ_a harvest_amount_a(t)
- degradation = mean(D across chunks at episode end)
- recovery = fraction chunks with A < 0.01 and M > 0.1 at episode end
- survival = 1 if episode completed 500 steps without termination, 0 otherwise

### 1.6 Acceptance/Interpretation Criteria

**E1 passes if**:
- Agents can sustain episodes beyond 100 steps (demonstrating basic viability)
- Random policy achieves mean return > 0 (non-trivial learning signal)
- Scripted harvest policy achieves higher mean return than random (baseline comparison)
- Agents do not cause immediate catastrophic degradation (D remains < 1.0 after 500 steps)

**E1 interpretation** (what each outcome suggests):
- **Agents learn basic survival**: Policy successfully avoids termination, substrate remains viable
- **Agents learn resource acquisition**: Harvest increases over episodes, resources decline gradually
- **Agents cause degradation**: D increases significantly, indicating unsubsidized extraction
- **Agents fail**: Episodes terminate early, D spikes, resources collapse

### 1.7 Confounders and Limitations
- **Movement contamination**: Agent MOVE actions inject substrate impulses (�.0015 per tick for walking); may interfere with harvest signal
- **No explicit communication**: True stigmergic coordination absent by design
- **Limited observation**: Agents only see local + 4 neighbors; global substrate state not visible
- **Short horizon**: 500 ticks (~125s at 20 TPS) may be insufficient for meaningful policy learning
- **Single experiment only**: E1 tests independent agents only; no comparison conditions within this experiment

### 1.8 Required Outputs (per seed)
- Episode-level returns, resources harvested, degradation, recovery, survival
- Final substrate state (A, M, D, B, S for all chunks)
- Final resource levels across all chunks
- Per-step substrate trajectory (optional: save CSV)
- Random seed used

### 1.9 Required Outputs (across seeds)
- Mean ± std of each metric across seeds
- Individual seed results for comparison
- Identification of any seed that failed to learn or diverged

---

## 2. Experiment E2: Cooperative Agents

### 2.1 Original Hypothesis (from sim1.md)
"Can coordination improve resource efficiency while limiting degradation?"

### 2.2 Research Question
Do agents learn mutually beneficial strategies where resource acquisition is improved while environmental degradation is limited compared to independent agents?

### 2.3 Experimental Configuration (vs E1)
| Component | E1 (Independent) | E2 (Cooperative) |
|-----------|-----------------|------------------|
| **Agents** | 2 agents, independent policies | 2 agents, policies trained with shared objective |
| **Reward Function** | R_a = α×resource_a − β×degradation_a + γ×recovery_a + δ×survival_a | R_shared = α×total_resource − β×total_degradation + γ×total_recovery + δ×survival (shared across both agents) |
| **Training Procedure** | Each agent learns independently | Cooperative PPO with centralized critic (MAPPO-inspired) |
| **Evaluation** | Individual agent evaluation | Both individual and collective evaluation |

### 2.3 Procedure (Key Differences from E1)
- **Shared reward**: Both agents receive the same reward signal based on collective performance
- **Centralized critic**: During training, critic observes joint agent state; during execution, each agent acts independently with its own policy
- **Cooperation incentive**: Agents are rewarded for collective resource efficiency, not just individual gain

### 2.3 Acceptance Criteria
- E2 passes if cooperative agents achieve higher total resource harvest than independent agents (E1) at equivalent degradation levels
- OR: Cooperative agents achieve equivalent resource harvest with significantly lower degradation

### 1.9 E3: Competitive Agents

### 2.4 Original Hypothesis (from sim1.md)
"Can competing objectives produce stable or unstable regional dynamics?"

### 2.5 Research Question
Do agents competing for scarce resources produce localized depletion, adaptive behavior, or long-term environmental change?

### 2.6 Experimental Configuration
| Component | Specification |
|-----------|---------------|
| **Agents** | 2 agents with opposing reward structures |
| **Reward Structure** | Agent 0 maximizes own resource harvest; Agent 1 maximizes own resource harvest (zero-sum or limited-sum) |
| **Conflict Mechanisms** | Both agents act on same chunks; harvesting by one reduces resource for the other |
| **Comparison Baseline** | E1 random/independent agents for comparison |

### 2.6 Procedure
- Same as E1 structure but with reward structures designed to create competition
- Monitor: resource distribution, spatial agent distribution, D values in contested chunks

### 2.7 Acceptance Criteria
- E3 passes if competition produces measurable regional dynamics (e.g., resource patches, agent-free zones, D pattern changes)
- Documentation of qualitative dynamics even if quantitative metrics don't show "improvement"

### 2.8 E4: Stigmergic Agents

### 2.9 Original Hypothesis (from sim1.md)
"Can persistent substrate memory support effective indirect coordination?"

### 2.10 Research Question
Do agents indirectly coordinate through persistent substrate modifications without direct communication?

### 2.11 Experimental Configuration (vs E1)
| Component | E1 (Independent) | E4 (Stigmergic) |
|-----------|-----------------|-----------------|
| **Agents** | 2 agents, no memory of prior agent actions | 2 agents, can observe persistent substrate state |
| **Observation** | Standard 32-dim observation | Same 32-dim BUT specifically designed to expose stigmergic traces |
| **Comparison Conditions** | 
   - C1: Environment without persistent substrate-mediated information (shuffle substrate state each episode)
   - C2: Environment with persistent substrate-mediated information (standard setup)
   - C3: Appropriate conventional coordination baseline (e.g., random policy) |
| **Key Manipulation** | 
   - **Condition C1**: After each episode, reset all substrate state (A, M, D, B, S) to initial values before next episode. This destroys any persistent memory between episodes.
   - **Condition C2**: Standard setup where substrate state persists between episodes (default environment behavior).
   - **Condition C3**: Baseline where agents have no persistent information advantage.

### 2.12 Critical Confounder (Mandatory Documentation)
**"Do not allow E4 agents to receive additional information unavailable to the control agents unless the experiment is specifically testing that information advantage."**

The purpose is to test whether persistent environmental dynamics provide a coordination benefit, not merely whether more informative observations improve performance.

### 2.13 Required Outcomes (E4)
Measure:
- Individual and collective return
- Resource efficiency (total harvested / total possible)
- Degradation (mean D across chunks)
- Recovery (fraction chunks with A < 0.01 and M > 0.1)
- Survival (episodes completing 500 steps)
- Spatial distribution of agents
- Inter-agent interference indicators
- Environmental persistence (change in substrate state between episodes)
- Coordination indicators (e.g., do agents avoid previously harvested chunks?)

### 2.14 Coordination Attribution Requirement
**"A higher reward alone does not establish stigmergic coordination."**

The result must demonstrate that the advantage is attributable to persistent environmental traces and not an unrelated difference. Required comparative conditions:

1. **C1 vs C2**: If agents perform better in C2 (persistent substrate) than C1 (reshuffled substrate), this suggests persistent state provides advantage
2. **C2 vs C3**: If agents in C2 perform better than baseline C3 (random/heuristic), this suggests the substrate mechanism has value
3. **Specificity**: The advantage must correlate with specific substrate features (e.g., agents avoid chunks with high D, or seek chunks with specific M values)

### 2.15 Confounders and Limitations (E4)
- **Movement contamination**: Agent MOVE actions inject substrate impulses; may create artificial traces
- **No explicit communication**: True stigmergy requires no communication channel; design ensures this
- **Observation design**: Must not inadvertently give one condition more informative observations
- **Episode independence**: If episodes are too short, persistent traces may not have time to form or be detected
- **Single experiment**: E4 alone cannot prove stigmergy; must be part of broader research program

---

## 3. Experiment Execution Sequence

### 3.1 Phase 1: E1 — Independent Agents
**Objective**: Establish baseline behavior of agents acting without coordination
**Duration**: 3 seeds × 30 episodes = 90 episodes
**Success Criteria**: Framework operational; baseline metrics established
**Deliverables**: `run/experiments/E1/` directory with per-seed results

### 3.2 Phase 2: E2 — Cooperative Agents
**Objective**: Test whether shared reward structures improve collective outcomes
**Duration**: 3 seeds × 30 episodes = 90 episodes
**Duration**: Requires MAPPO or cooperative training variant
**Success Criteria**: Framework for cooperative training operational
**Deliverables**: `run/experiments/E2/` directory

### 3.3 Phase 3: E3 — Competitive Agents
**Objective**: Test competing objective dynamics
**Duration**: 3 seeds × 30 episodes = 90 episodes
**Success Criteria**: Competition dynamics documented
**Deliverables**: `run/experiments/E3/` directory

### 3.4 Phase 4: E4 — Stigmergic Agents
**Objective**: Test whether persistent substrate enables indirect coordination
**Duration**: 3 seeds × 30 episodes × 3 conditions (C1, C2, C3) = 270 episodes
**Success Criteria**: Stigmergy hypothesis supported or refuted with evidence
**Deliverables**: `run/experiments/E4/` directory

### 3.5 Overall Timeline
- Phase 1 (E1): 1–2 weeks
- Phase 2 (E2): 1–2 weeks (depends on training pipeline resolution)
- Phase 3 (E3): 1 week
- Phase 4 (E4): 2–3 weeks
- Phase 5 (Analysis): 1–2 weeks
- **Total estimated**: 5–8 weeks

---

## 4. Reproducibility Requirements

### 4.1 Per-Experiment Recording
Every experiment must record:
- Git commit or working-tree identity
- Simulator hash (utd_substrate_sim.py)
- Environment hash (utd_marl_env.py)
- Parameter configuration (V0_PRODUCTION or variant)
- Reward configuration (α, β, γ, δ)
- Agent architecture and weights
- Training configuration (if applicable)
- Random seeds (listed explicitly)
- Dependency versions (Ray, numpy, etc.)
- Training duration (timesteps/episodes)
- Checkpoint hashes (if applicable)
- Output hashes (CSV summaries, plots)

### 4.2 Never Overwrite
- Use new run identifiers (e.g., `E1_seed0`, `E1_seed1`, `E1_seed2`)
- Preserve prior experiment results in original directories
- Do not remove unfavourable runs without documented technical reason
- Do not tune experimental conditions after examining test-set results

### 4.2 Separate Training and Evaluation Seeds
- Training seeds: used for policy update (if RL)
- Evaluation seeds: used for assessment only, policy weights fixed
- Different seed sets for training vs. evaluation

---

## 5. Output Directory Structure

```
run/experiments/
├── E1/
│   ├── E1_seed0/
│   │   ├── results.json
│   │   ├── substrate_trajectory.csv
│   │   └── final_state.json
│   ├── E1_seed1/
│   │   ├── ...
│   └── E1_seed2/
│       └── ...
├── E2/
│   ├── E2_seed0/
│   │   └── ...
├── E3/
│   ├── E3_seed0/
│   │   └── ...
└── E4/
    ├── E4_C1_seed0/    # Condition: substrate reshuffled each episode
    │   └── ...
    ├── E4_C2_seed0/    # Condition: substrate persists between episodes
    │   └── ...
    └── E4_C3_seed0/    # Condition: baseline (random/heuristic)
        └── ...
```

---

## 6. Statistical Analysis Plan

For each experiment:
- Report mean and standard deviation across seeds
- Report individual seed outcomes (do not remove unfavourable runs without documentation)
- Calculate 95% confidence intervals where appropriate
- Use suitable statistical comparisons (e.g., t-test for C1 vs C2 in E4)
- Report effect sizes (Cohen's d or similar)
- Distinguish statistical significance from practical significance
- Identify failed or unstable runs and document reasons

Do not tune experimental conditions after examining test-set results.

Use separate training and evaluation seeds.

---

## 6. Scientific Interpretation Guidelines

Separate:
- What the code implements
- What the simulator represents
- What the agents learned
- What the experiments measured
- What the statistical results support
- What remains speculative

Do not claim that MARL proves UTD's underlying physical or mathematical theory.

Do not claim that stigmergy has been demonstrated merely because agents interact with a persistent environment.

Do not describe a training pipeline as validated merely because it completes without errors.

Do not claim emergent cooperation without measurable evidence.

---

## 7. Priority Order for Execution

1. **E1** — Baseline; framework verification; lowest risk
2. **E2** — Cooperative; requires training pipeline (Phase 6 prerequisite)
3. **E3** — Competitive; framework verification
4. **E4** — Stigmergic; central hypothesis test; highest priority but most complex

---

## 7. Stop Conditions (Per Experiment)

Pause the affected experiment if:
- Required source material is missing
- Simulator produces NaN/Inf values
- Agent learning diverges (loss becomes NaN/Inf)
- Environment violates its own specifications (state transition defects)
- Results cannot be reproduced with same seed
- Confounders cannot be isolated (especially for E4)
- A scientific or model-semantics decision requires owner authorization

---