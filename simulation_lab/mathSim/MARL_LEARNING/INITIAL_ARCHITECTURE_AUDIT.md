# MARL Learning — Initial Architecture Audit

## Repository and Version
- **Repository**: /home/lenovo/Git/new_world
- **Branch**: defect-correction-baseline
- **Commit**: 6a99775 feat(research): actuator telemetry, intervention harness, docs refresh
- **Verification baseline**: All defects corrected per FINAL_DEFECT_CORRECTION_REPORT.md

## 1. Environment Inspection

### 1.1 `mathSim/utd_marl_env.py` — UTDParallelEnv
- **Class**: `UTDParallelEnv` extending `ParallelEnv` (PettingZoo)
- **API**: `make_utd_env_v0prod_4x4_2agents()`, `make_utd_env_v5_4x4_2agents()`
- **Variant**: Default `V0_PRODUCTION` (corrected from `V5`)
- **Grid size**: 4×4 chunks, 2 agents
- **Max steps**: 500 per episode
- **Action space per agent**: `Discrete(6)`
  - `HARVEST = 0`, `REST = 1`, `MOVE_N = 2`, `MOVE_S = 3`, `MOVE_E = 4`, `MOVE_W = 5`
- **Observation space per agent**: `Box(-inf, inf, (32,), float32)`
  - Dims 0–5: local chunk `[A, M, D, B, S, resource]`
  - Dims 6–29: 4 von Neumann neighbors `[A, M, D, B, S, resource]` each (6×4=24)
  - Dims 30–31: normalized position `[x_norm, y_norm]`
- **Reward decomposition** (approved):
  - `R = reward_resource × resource_obtained + reward_degradation × degradation + reward_survival + reward_recovery`
  - `degradation = max(0, D_post − D_pre)` (post-transition delta)
  - Components in `info`: `degradation_delta_D`, `degradation`
- **Episode lifecycle**:
  - Exactly 500 transitions before time-limit truncation
  - Terminated agents removed from active set; not processed
  - Truncated agents receive zero-valued observations/rewards
  - Proper distinction between termination and truncation
- **RNG**: `np.random.default_rng()` with seed derived from `config.seed`
  - Independent agent RNG streams derived from root seed
  - Deterministic reset with same seed
- **Agent lifecycle**:
  - `active_agents` set correctly maintained
  - Terminated agents receive zero rewards on subsequent steps
  - `step()` after episode completion follows PettinZoo API
- **Spatial transport**: Production pairwise net flux algorithm with A-sink, depth scaling, gradient boost

### 1.2 `simulation_lab/utd_substrate_sim.py` — Production Substrate
- **Five variables**: A (activation), M (memory), D (depth), B (baseline), S (structural resistance)
- **Production parameters** (validated against Java):
  - `memoryFormationThreshold = 0.02` (lowered from 0.05)
  - `memoryDecayRate = 0.0002` (5× slower than documented)
  - `depthDecay = 0.00002` (5× slower than 0.0001)
  - `depthSelfDamping = 0.0001` (80× weaker than hardcoded 0.008)
  - `v3FieldDepthRadius = 0.0` (no spatial spread)
  - `sResistanceRho = 0.60`, `sNeutral = 0.5`
  - `sBuildGain = 0.0015`, `sImpulseThreshold = 0.060`, `sImpulseGain = 12.0`
  - `sBurstGain = 1.5`, `sBurstRateThreshold = 0.04`
- **Spatial transport**: Production `SubstrateTransport.computeIncoming()` algorithm
  - Pairwise net flux with memory stimulus, distance decay, gradient boost
  - State compatibility modifier, A-sink (`1 − A/(1+A)`), depth scaling
  - Non-conservative: intentional graph-sum breakdown
- **Six variants**: V0_PRODUCTION, V1–V5 (V0 is production; V1–V5 experimental)

### 1.3 E1 Experimental Configuration
- **E1 treatment**: `make_utd_env_v0prod_4x4_2agents(seed=SEED)` — V0_PRODUCTION substrate
- **E1 baseline**: Conventional shared-state baseline (same observation/action/reward structure, no persistent substrate)
- **Matched factors**: Agent counts (2), action spaces (Discrete(6)), observation access (32-dim with neighbors), initial resource budget (100.0/chunk), episode length (500 steps), reward formula structure, random seed allocation (seed=42), training/evaluation separation
- **Intentional difference**: UTD five-variable persistent substrate dynamics (A, M, D, B, S) vs. conventional baseline
- **Evidence**: `verification/phase3_E1_matched_baseline_report.md`, `verification/E1_configuration_comparison.json`

## 2. Learning Algorithm Status
- **Currently implemented**: NONE
- **Baseline policies**: `RandomPolicy` (uniform random), `ScriptedHarvestPolicy` (harvest when resource > 5, else move toward best neighbor), `GreedyHarvestPolicy` (harvest if resource > 1.0, else REST)
- **No PPO, MAPPO, or other RL algorithm** implemented in `mathSim/utd_marl_env.py`
- **Environment is PettinZoo ParallelAPI compatible**
- **Environment is algorithm-agnostic** — any RL algorithm can be used via the API

## 3. Required Learning Infrastructure
- **PPO actor-critic architecture** (to be implemented)
- **Rollout buffer** for trajectory collection
- **GAE advantage estimation**
- **Training runner** with configurable hyperparameters
- **Checkpoint save/load** functionality
- **Evaluation runner** (deterministic, no parameter updates)
- **Baseline compatibility** for E1 comparisons

## 4. Key Interface Specifications

### 4.1 Observation Interface
- **Input**: 32-dim float32 numpy array (with neighbors) or 8-dim (without)
- **Components**: Local chunk [A,M,D,B,S,resource] + 4 neighbors + position
- **Properties**: All values finite (no NaN/inf); normalization preserves meaningful differences
- **Masking**: May be needed for invalid/neighbor positions

### 4.2 Action Interface
- **Input**: Integer 0–5 (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W)
- **Output**: Action logits/probabilities for Discrete(6)
- **Masking**: May be needed for invalid actions (though all 6 are valid in current environment)

### 4.3 Reward Interface
- **Decomposition**: `R = r_resource + r_degradation + r_survival + r_recovery`
- **Degradation**: `delta_D = D_post − D_pre` (post-transition, only positive increase charged)
- **Components recorded in `info`**: `degradation_delta_D`, `degradation`
- **Sum check**: `r_resource + r_degradation + r_survival + r_recovery ≈ returned_reward`

### 4.3.1 Episode Lifecycle
- **500 transitions** per episode (max_steps=500)
- **Termination**: `terminations[a] = True` condition
- **Truncation**: `truncations[a] = True` at max_steps
- **Post-truncation**: Zero-valued observations/rewards for terminated agents
- **Proper distinction** between termination and truncation

### 4.3.2 RNG Interface
- **Root seed**: Provided via `reset(seed=SEED)` or `make_utd_env_v0prod_4x4_2agents(seed=SEED)`
- **Agent RNG streams**: Independent, derived from root seed
- **Deterministic reset**: Same seed → same initial state and trajectory (with same actions)
- **Separate streams**: Agent RNGs independent of environment RNG

### 4.3.3 Episode Interface
- **Episode length**: 500 transitions (configurable via `max_steps`)
- **Termination handling**: Correct distinction from truncation
- **Agent removal**: Terminated agents removed from active set
- **Provenance**: Run ID, seed, configuration hash, source commit recorded per run

## 5. Dependency Structure
- **mathSim/utd_marl_env.py** — Core environment (PettinZoo ParallelAPI wrapper)
- **simulation_lab/utd_substrate_sim.py** — Production substrate simulator
- **No learning algorithm** currently implemented
- **No neural network dependencies** in current codebase
- **Can be integrated with**: PyTorch or TensorFlow PPO implementations

## 5. Preservation Requirements (Must Remain Unchanged)
- Production Java UTD implementation
- Five substrate variables: A, M, D, B, S
- Production equations and coefficients
- Production transport semantics
- V0_PRODUCTION behaviour
- Corrected Python substrate implementation
- Corrected spatial transport implementation
- Approved E1 reward definition
- Existing E1 historical results
- Existing verification artifacts

"Do not alter scientific coefficients, equations, reward weights, thresholds or experimental definitions simply to make tests pass."

## 5. Open Issues and Questions
1. **Learning algorithm choice**: PPO implementation required — first RL algorithm
2. **Centralized vs decentralized training**: Observation structure (32-dim local + neighbors) suggests decentralized may be appropriate, but centralized critic could use global state
3. **Parameter sharing**: Agents have homogeneous action/observation semantics → parameter sharing appropriate
4. **Continuous vs discrete actions**: Action space is Discrete(6) → categorical policy required
5. **Observation centralization**: 32-dim local observations suggest decentralized training; critic would need global state for centralized value estimation
6. **Exploration strategy**: Random policy currently; PPO with entropy regularization recommended
7. **Checkpoint protocol**: Not yet defined — need to define what to save (actor, critic, optimizer state, RNG state)

## 5. Deliverables
- `MARL_LEARNING/INITIAL_ARCHITECTURE_AUDIT.md` — This file
- `MARL_LEARNING/LEARNING_INTERFACE_SPEC.md` — To be created next

