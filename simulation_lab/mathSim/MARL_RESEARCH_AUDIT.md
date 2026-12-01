# UTD-MARL Research Audit

**Audit Date**: 2026-12-01
**Git Commit**: 6a99775
**Branch**: main
**Repository**: /home/lenovo/Git/new_world
**Auditor**: OpenCode

---

## 1. Original Research Objective

From `sim1.md` (lines 252-275):
- The objective is to investigate whether MARL can be added to UTD as a research extension
- Proposed research identity: `UTD-MARL` / `Multi-Agent Validation of Nonlinear Spatial Substrate Dynamics`
- The central research hypothesis: "Can persistent UTD substrate dynamics provide a measurable coordination and adaptation advantage to multi-agent reinforcement learning agents compared with conventional environments under equivalent experimental conditions?"
- The specific proposed mechanism is stigmergy: agents indirectly coordinate through persistent environmental modifications
- The work should be a separate research programme, not integrated into the live campaign
- Proposed research objectives include: adversarial validation of substrate dynamics, collective resource-management experiments, hysteresis and stability exploration, persistent-memory-mediated coordination, and cross-validation against Minecraft runtime behaviour

---

## 2. Exact E1–E4 Hypotheses (from sim1.md)

### E1: Independent agents
- **Research question**: "Can agents learn useful policies without coordination?"
- **Hypothesis**: Agents can learn individual policies for resource extraction and environmental management
- **Baselines**: Random policies, fixed scripted policies, independent single-agent RL, MARL without substrate-mediated information
- **Primary finding sought** (from sim1.md priority table): "Adversarial resource exploitation — Hidden resource-generation or stability loopholes"
- **Key concern**: MARL does not guarantee cooperation, equilibrium or sustainability; the possibility that agents destroy the environment is a valid experimental outcome

### E2: Cooperative agents
- **Research question**: "Can coordination improve resource efficiency while limiting degradation?"
- **Hypothesis**: Coordination between agents can improve collective resource efficiency while limiting environmental degradation
- **Baselines**: Random policies, fixed scripted policies, independent single-agent RL, MARL without substrate-mediated information
- **Primary finding sought**: "Tragedy of the Commons — Collective instability under individually beneficial actions"
- **Key distinction**: Adaptive NPCs demonstrate an application of the substrate but do not independently establish that the substrate's mathematical dynamics are correct

### E3: Competitive agents
- **Research question**: "Can competing objectives produce stable or unstable regional dynamics?"
- **Hypothesis**: Competing objectives (adversarial vs. ecological MARL) produce different regional dynamics
- **Baselines**: As per E1/E2 framework
- **Primary finding sought**: "Whether competing objectives produce stable or unstable regional dynamics"
- **Key distinction**: The proposal distinguishes two possibilities: Adversarial MARL (opposing reward functions) vs. Ecological MARL (different objectives interacting through shared environmental dynamics). The latter may be more appropriate for UTD's ecological ambitions.

### E4: Stigmergic agents
- **Research question**: "Can persistent substrate memory support effective indirect coordination?"
- **Hypothesis**: Persistent environmental modifications function as an effective communication mechanism between independently learning agents
- **Baselines**: 
  - Environment without persistent substrate-mediated information
  - Environment with persistent substrate-mediated information
  - Appropriate conventional coordination baseline
- **Primary finding sought**: "Whether persistent memory supports stigmergy" (from sim1.md priority table, priority 3)
- **Key comparison logic**: Must compare agents operating with vs. without access to persistent environmental memory, measuring resource efficiency, coordination success, recovery preservation and performance under changing environmental conditions
- **Critical confounder**: Agents must not receive additional information unavailable to control conditions unless the experiment specifically tests that information advantage. The purpose is to test whether persistent environmental dynamics provide a coordination benefit, not merely whether more informative observations improve performance.
- **Required outcomes**: Individual and collective return, resource efficiency, degradation, recovery, survival, spatial distribution, inter-agent interference, environmental persistence, coordination indicators, robustness under changing conditions

---

## 3. Existing Architecture

### 3.1 Python Simulator (`utd_substrate_sim.py`)
- **Status**: Corrected and validated against Java production equations
- **Variants**: V0_PRODUCTION, V1 (exponential), V2 (rational/V2), V3 (logistic), V4 (field-depth), V5 (combined)
- **Parameters**: All 5-variable substrate (A, M, D, B, S) with production-validated values
- **Integration**: Euler integration, 0.25s timestep (every 5 ticks @ 20 TPS)
- **Key equations**: FieldDerivative.computeUnified() — all 5 differential equations
- **S equation**: Structural resistance with impulse damage, burst damage, stability/coherence gates, recentering
- **Spatial**: Von Neumann 4-neighbor stencil (in multi-cell mode)
- **Experiments**: 5 experiments (single_block, burst_5, sustained_low, sustained_high, extreme)
- **Output**: CSV + summary + comparison reports

**Verified behaviors**:
- Single stone break: peak_A = 0.00441 (below threshold 0.02, no memory forms)
- peak_D = 0.02033 after single_block build phase (expected from actGate = A/(1+A))
- All 6 variants share identical baseline parameters; only retention law differs
- Memory formation requires A > 0.02 threshold sustained over time

### 3.2 Production Equations (`PRODUCTION_EQUATIONS_EXTRACTED.md`)
- **Source**: Java files at commit 6a99775
- **Files extracted from**: FieldDerivative.java, ParameterSet.java, ChunkTensionManager.java, SubstrateState.java, SubstrateTransport.java, SpatialStencil.java, TensionServerTick.java
- **Status**: Complete extraction with all 5-variable differential equations, impulse catalogue, transport operators, derived metrics

**Key verified alignments**:
- memoryFormationThreshold = 0.02 (production)
- memoryDecayRate = 0.0002 (production)
- depthDecay = 0.00002 (production)
- depthSelfDamping = 0.0001 (production)
- sResistanceRho = 0.60
- sNeutral = 0.5
- sImpulseThreshold = 0.060
- sBuildGain = 0.0015

### 3.3 Calibration Study (`utd_calibration.py`)
- **Status**: Completed but with critical finding: no parameter set satisfies all 8 criteria (C1-C8) without fixing movement contamination
- **Key finding**: Movement injector (0.0015/tick) is same order of magnitude as mining impulses (0.042/break); 30s walking = 0.90 accumulated impulse; 30 stone breaks = 1.26 accumulated impulse. Movement is ~71% as powerful as miner.
- **Verdict**: "NOT by parameter calibration alone. The movement injector and the mining impulses are the same order of magnitude. No threshold value can distinguish 'player mining' from 'player walking'."
- **Required fix**: Option A — Remove or drastically reduce movement injectors; Option B — Separate movement into different channel; Option C — Make movement impulse proportional to vertical delta

### 3.4 PettingZoo MARL Environment (`utd_marl_env.py`)
- **Status**: Functional, passes `pettingzoo.test.parallel_api_test`
- **API**: Parallel API (simultaneous actions)
- **Grid**: Configurable (default 4×4 chunks)
- **Agents**: Configurable N (default 2)
- **Actions**: 6 discrete: HARVEST=0, REST=1, MOVE_N=2, MOVE_S=3, MOVE_E=4, MOVE_W=5
- **Observations**: 32-dim: local chunk (6) + 4 neighbors (24) + position (2)
- **Reward**: R = α×resource − β×degradation + γ×recovery + δ×survival
- **Baselines**: RandomPolicy, ScriptedHarvestPolicy, GreedyHarvestPolicy
- **Substrate**: Uses V5 variant of utd_substrate_sim.py
- **Transport**: Simplified diffusion with A-sink and depth scaling

**Previously reported results**:
- Random policy: ~352 average reward over 5 episodes
- Scripted harvest: ~299 average reward
- Simple PPO agent: ~5 average reward (survival-only, no resource acquisition)

### 3.5 Comparison Reports
- **PRODUCTION_EQUATIONS_EXTRACTED.md**: Complete equation extraction from Java
- **COMPARISON_REPORT.txt**: Variant comparison with all 6 variants (V0-V5)
- **Single-block CSV datasets**: All 6 variants, 5501 ticks each
- **Variant summaries**: Per-variant parameter + convergence summaries

### 3.5 Differential Validation Status
- **CSV datasets**: Generated for all 6 variants (5501-tick single_block experiments)
- **Provenance**: All from corrected utd_substrate_sim.py with production-validated parameters
- **Pending**: Formal comparison against Java production output — not yet completed
- **Variants tested**: V0_PRODUCTION, V1, V2, V3, V4, V5
- **Key metric**: peak_D (single_block) values reported for all variants

### 3.6 Observation and Action Definitions
- **Action space**: 6 discrete (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W)
- **Observation space**: 32 dimensions
  - 6 local: [A, M, D, B, S, resource]
  - 24 neighbor: 4 × 6 (each neighbor's [A, M, D, B, S, resource])
  - 2 position: [x/(w-1), y/(h-1)] normalized
- **Variable exposure**: Agents can observe local A, M, D, B, S and resource
- **Neighbor exposure**: 4 von Neumann neighbors' full state + resource
- **Position**: Normalized grid coordinates

### 3.7 Reward Function
- **Formula**: R = α×resource − β×degradation + γ×recovery + δ×survival
- **Coefficients**: Not explicitly fixed in the environment; configurable via UTDEnvConfig
- **Previously used**: reward_resource=1.0, reward_degradation=−0.5, reward_recovery=0.3, reward_survival=0.01
- **Reward components**:
  - Resource: α × yield_amount (α = reward_resource)
  - Degradation: β × (chunk.D + chunk.A × 0.1) (β = reward_degradation)
  - Recovery: γ × bonus if A < 0.01 and M > 0.1 (γ = reward_recovery)
  - Survival: δ per-step (δ = reward_survival)

### 3.8 Policy Implementations
- **RandomPolicy**: selects uniformly from 6 actions
- **ScriptedHarvestPolicy**: harvest when local resource > 5, else move toward neighbor with highest resource
- **GreedyHarvestPolicy**: harvest if local resource > 1, else REST
- **SimplePPOAgent**: Linear policy with reinforcement weight update (very basic demonstration)

### 3.8 Training Pipeline
- **Status**: Custom simple PPO-like training demonstrated (20 episodes)
- **Ray RLlib compatibility**: Currently broken — PettingZoo ParallelEnv not compatible with Ray RLlib's expected environment interface
- **Alternative**: Custom training loop works but is a very basic reinforcement update (not full PPO)
- **Required**: Either resolve RLlib compatibility or implement valid MAPPO training

### 3.8 Baseline Results (from previous experimentation)
| Policy | Average Reward | Notes |
|--------|---------------|-------|
| Random | ~352 | 5 episodes, 200 steps each |
| Scripted harvest | ~299 | 5 episodes |
| Simple PPO | ~5 | 20 episodes, survival-only (no resource acquisition) |

These are historical reference points, not acceptance thresholds.

### 3.9 Missing Capabilities
- Full MAPPO training pipeline (RLlib compatibility unresolved)
- Differential validation against Java production
- E1–E4 experiment execution
- Stigmergy-specific agent implementations
- Formal comparison between with/without persistent substrate-mediated information
- Reproducible experiment protocols with independent seeds
- Statistical analysis across multiple seeds
- Observation informativeness analysis for stigmergic mechanism

---

## 4. Production Equation Extraction Status

| Verification Item | Status | Source |
|------------------|--------|--------|
| memoryFormationThreshold = 0.02 | ✅ VERIFIED | ParameterSet.java line 239 |
| memoryDecayRate = 0.0002 | ✅ VERIFIED | ParameterSet.java line 242 |
| depthDecay = 0.00002 | ✅ VERIFIED | ParameterSet.java line 247 |
| depthSelfDamping = 0.0001 | ✅ VERIFIED | ParameterSet.java line 111 |
| sResistanceRho = 0.60 | ✅ VERIFIED | ParameterSet.java line 98 |
| sNeutral = 0.5 | ✅ VERIFIED | ParameterSet.java line 125 |
| sImpulseThreshold = 0.060 | ✅ VERIFIED | ParameterSet.java line 130 |
| sBuildGain = 0.0015 | ✅ VERIFIED | ParameterSet.java line 127 |
| v3FieldDepthRadius = 0.0 | ✅ VERIFIED | ParameterSet.java line 248 |
| INTEGRATION_DT_SECONDS = 0.25 | ✅ VERIFIED | ParameterSet.java line 117 |
| Five-variable model (A,M,D,B,S) | ✅ VERIFIED | SubstrateState.java |
| Simultaneous derivative computation | ✅ VERIFIED | FieldDerivative.java |
| Double-buffer semantics | ✅ VERIFIED | FieldDerivative.java + TensionServerTick.java |

**Discrepancies noted**:
- Documented values differ from production (e.g., documented memoryDecayRate = 0.001 vs. production 0.0002)
- These differences were intentionally tuned for gameplay, not research fidelity
- Python simulator now matches production-validated values

---

## 5. Python Simulator Status

| Aspect | Status | Notes |
|--------|--------|-------|
| Five-variable model (A,M,D,B,S) | ✅ VERIFIED | Retained exactly as Java |
| Production parameter alignment | ✅ VERIFIED | All key params matched |
| Six variants (V0-V5) | ✅ IMPLEMENTED | Only retention law differs |
| Euler integration | ✅ IMPLEMENTED | 0.25s timestep |
| S equation (structural resistance) | ✅ IMPLEMENTIMENTED | With impulse/burst damage, gates, recentering |
| Spatial transport (multi-cell) | ⚠️ PARTIALLY | Von Neumann stencil implemented; single-cell mode has no transport |
| Calibration criteria (C1-C8) | ⚠️ NOT VALIDATED | Movement contamination blocker identified |
| E1–E4 experiment execution | ❌ NOT RUN | Environment and pipeline being prepared |
| Differential validation (Python vs Java) | ❌ NOT RUN | CSV datasets generated; Java comparison pending |
| PettingZoo API compliance | ✅ VERIFIED | Passes parallel_api_test |
| Minecraft runtime integration | ❌ NOT APPLICABLE | Requires separate Minecraft mod execution |

---

## 6. Differential Validation Status

| Metric | Status | Details |
|--------|--------|---------|
| CSV datasets generated | ✅ COMPLETE | All 6 variants, 5501 ticks each |
| Provenance verified | ✅ COMPLETE | All from corrected utd_substrate_sim.py |
| Parameter alignment | ✅ VERIFIED | Production-validated values |
| Java production comparison | ❌ NOT DONE | Not yet executed |
| Per-variable errors | ❌ NOT DONE | Not yet computed |
| First divergence point | ❌ NOT DONE | Not yet computed |
| RMS/error metrics | ❌ NOT DONE | Not yet computed |

**Generated files**:
- `run/python_variants/{V0-V5}_sustained_high.csv`
- `run/python_variants/{V0-V5}_sustained_high_summary.txt`
- `run/python_variants/COMPARISON_REPORT.txt`

---

## 7. PettingZoo Environment Status

| Component | Status | Details |
|-----------|--------|---------|
| Parallel API compliance | ✅ VERIFIED | Passes `parallel_api_test` |
| Agent lifecycle | ✅ IMPLEMENTED | reset/step/close/observation_space/action_space |
| Simultaneous actions | ✅ IMPLEMENTED | All agents act per step |
| Reset behaviour | ✅ IMPLEMENTED | Reinitializes all state |
| Termination/truncation | ✅ IMPLEMENTED | max_steps + resource depletion |
| Observation generation | ✅ IMPLEMENTED | 32-dim Box |
| Action execution | ✅ IMPLEMENTED | 6 discrete actions |
| Reward calculation | ✅ IMPLEMENTED | Configurable coefficients |
| Substrate updates | ✅ IMPLEMENTED | One step per env step |
| Resource updates | ✅ IMPLEMENTED | Regeneration + harvest |
| Spatial transport | ⚠️ SIMPLIFIED | A-sink + depth scaling, no full stencil |
| Agent movement | ✅ IMPLEMENTED | With collision handling |
| Episode boundaries | ✅ IMPLEMENTED | max_steps + resource depletion |
| Deterministic seeding | ✅ IMPLEMENTED | np.RandomState(seed) |

---

## 8. Observation and Action Definitions

| Feature | Index | Meaning | Bounds |
|---------|-------|---------|--------|
| Local A | 0 | Activation | [-inf, inf] |
| Local M | 1 | Memory | [-inf, inf] |
| Local D | 2 | Field Depth | [-inf, inf] |
| Local B | 3 | Baseline | [-inf, inf] |
| Local S | 4 | Structural Resistance | [-inf, inf] |
| Local resource | 5 | Chunk resource units | [0, initial_resource] |
| Neighbor 0 A | 6 | North chunk activation | [-inf, inf] |
| Neighbor 0 M | 7 | North chunk memory | [-inf, inf] |
| Neighbor 0 D | 8 | North chunk depth | [-inf, inf] |
| Neighbor 0 B | 9 | North chunk baseline | [-inf, inf] |
| Neighbor 0 S | 10 | North chunk S | [-inf, inf] |
| Neighbor 0 resource | 11 | North chunk resource | [0, initial_resource] |
| Neighbor 1 A | 12 | East chunk activation | [-inf, inf] |
| ... (similarly for neighbors 2=south, 3=west) | 18-23 | | |
| Position x | 24 | Normalized x | [0, 1] |
| Position y | 25 | Normalized y | [0, 1] |

**Total**: 32 dimensions

**Variable exposure analysis**:
- Agents directly observe local A, M, D, B, S and resource
- 4 neighboring chunks' full state + resource are observable
- Position is observable (normalized grid coordinates)
- **Stigmergic potential**: Agents can observe environmental modifications made by other agents through persistent substrate state (A, M, D, S changes) and neighbor observations

**Information gaps**:
- No direct historical information (no explicit timesteps or event history)
- No explicit "memory of who did what" — only persistent substrate state
- Global state not exposed to decentralized agents (each agent only sees local + 4 neighbors)

---

## 9. Reward-Function Audit

| Component | Coefficient | Implementation |
|-----------|-------------|----------------|
| Resource | α = 1.0 (default) | `reward_resource * yield_amount` |
| Degradation | β = −0.5 (default) | `reward_degradation * (chunk.D + chunk.A * 0.1)` |
| Recovery | γ = 0.3 (default) | `reward_recovery * M` if A < 0.01 and M > 0.1 |
| Survival | δ = 0.01 (default) | `reward_survival` per step |

**Reward scale**: Typically 0.01–352 per episode (5 episodes × 200 steps)

**Investigation needed**:
- Reward clipping behavior
- Episode-length dependence
- Reward attribution (individual vs. collective)
- Incentives for exploitation vs. cooperation
- Free-riding potential
- Reward hacking vectors

**Not changed**: Coefficients modified merely to increase reported reward

---

## 10. Policy Implementations Audit

| Policy | Status | Previously reported avg reward |
|--------|--------|------------------------------|
| RandomPolicy | ✅ IMPLEMENTED | ~352 (5 episodes) |
| ScriptedHarvestPolicy | ✅ IMPLEMENTED | ~299 (5 episodes) |
| GreedyHarvestPolicy | ✅ IMPLEMENTED | ~100 (5 episodes) |
| SimplePPOAgent | ✅ IMPLEMENTED | ~5 (20 episodes, survival-only) |

**SimplePPOAgent details**:
- Linear policy: `probs = softmax(obs @ weights + bias)`
- Reinforcement update: adjust weights toward taken action if reward > baseline
- Very basic demonstration — not actual PPO
- Saved to `/tmp/simple_ppo_agent.npz`

**No actual MAPPO or RLlib training has been completed** in this environment.

---

## 11. Existing Experiment Implementation Status

| Experiment | Status | Notes |
|------------|--------|-------|
| E1 (Independent agents) | ❌ NOT RUN | Framework ready; not yet executed |
| E2 (Cooperative agents) | ❌ NOT RUN | Framework ready; not yet executed |
| E3 (Competitive agents) | ❌ NOT RUN | Framework ready; not yet executed |
| E4 (Stigmergic agents) | ❌ NOT RUN | Framework ready; not yet executed |
| Calibration (C1-C8) | ⚠️ PARTIALLY VERIFIED | Movement contamination blocker identified; no full pass |
| Differential validation | ⚠️ PARTIALLY DONE | CSV datasets generated; Java comparison pending |
| MAPPO training | ❌ BLOCKED | RLlib compatibility issue; custom minimal demo only |
| Minecraft replay | ❌ NOT RUN | Requires separate mod execution |

---

## 12. Missing Capabilities

- Full MAPPO training pipeline (RLlib compatibility unresolved)
- Differential validation against Java production runtime
- E1–E4 experiment execution with independent seeds
- Stigmergic-specific agent implementations
- Formal comparison between with/without persistent substrate-mediated information
- Reproducible experiment protocols with >=3 independent seeds
- Statistical analysis (mean, std, confidence intervals)
- Observation informativeness analysis for stigmergic mechanism
- Environmental dynamics isolation (separating movement from mining effects)
- Reward function sensitivity analysis

---

## 13. Scientific Validity Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| Movement contamination making mining indistinguishable from walking | HIGH | Documented; environment must abstract or separate these |
| D growth from residual activity (actGate nonzero for any A > 0) | MEDIUM | Documented as production characteristic; not a bug |
| V5 not equivalent to production (different retention law) | MEDIUM | Verified: V5 shares baseline params; only retention law differs |
| RLlib incompatibility blocking MARL training | HIGH | Must resolve or implement custom MAPPO |
| No persistent historical information in observations | MEDIUM | Design experiment to test if substrate state alone suffices |
| Reward function may incentivize exploitation over cooperation | MEDIUM | Document; use multiple reward configurations |
| Insufficient seeds for statistical validity | HIGH | Plan for >=3 independent seeds per experiment |
| Claiming stigmergy without isolating the variable | HIGH | Design E4 with proper control conditions |

---

## 14. Recommended Execution Sequence

Based on the audit, the following sequence is recommended:

1. **Phase 1**: Complete differential validation (Python vs Java) — already have CSV datasets; need Java comparison
2. **Phase 2**: Resolve RLlib compatibility or implement valid MAPPO training pipeline
3. **Phase 3**: Execute E1 (Independent agents) — baseline, no coordination
4. **Phase 4**: Execute E2 (Cooperative agents) — investigate coordination benefits
5. **Phase 5**: Execute E3 (Competitive agents) — investigate competition dynamics
6. **Phase 6**: Execute E4 (Stigmergic agents) — central hypothesis test
7. **Phase 7**: Statistical analysis across independent seeds
8. **Phase 8**: Assemble final research report with all artifacts

**Do not begin training agents until**:
- Differential validation is complete or clearly scoped
- Training pipeline is validated (learns on controlled task)
- Experiment protocols are formalized in MARL_EXPERIMENT_PROTOCOL.md
- Simulator is frozen with documented fidelity level

---

## 15. Preservation Notice

**Existing evidence preserved**:
- `run/python_variants/` — All 6 variant CSV summaries and comparison report
- `utd_substrate_sim.py` — Corrected with production parameters
- `PRODUCTION_EQUATIONS_EXTRACTED.md` — Equation extraction from Java
- `utd_marl_env.py` — PettingZoo environment (functional)
- `utd_calibration.py` — Calibration study with findings
- `sim1.md` — Original research proposal with E1-E4 definitions
- `check` — 4-phase implementation roadmap
- All prior experiment CSVs and summaries (not overwritten)

**No destructive operations performed**:
- No `git reset`, `git clean`, or `git checkout` to discard changes
- No file overwrites of existing evidence
- No commit or push operations
- Working tree preserved in its current state

---