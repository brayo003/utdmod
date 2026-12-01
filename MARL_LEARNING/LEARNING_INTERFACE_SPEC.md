# MARL Learning — Learning Interface Specification

## 1. Environment Contract

### 1.1 Instantiation
- **Function**: `make_utd_env_v0prod_4x4_2agents(seed=SEED)` or `make_utd_env_v0prod_4x4_2agents()`
- **Variant**: `V0_PRODUCTION` (default, corrected from `V5`)
- **Return**: `UTDParallelEnv` instance

### 1.2 Reset
- **Signature**: `reset(seed: Optional[int] = None, options: Optional[dict] = None)`
- **Behavior**: 
  - Sets `config.seed = seed` if provided
  - Calls `_reset_state()` 
  - Returns `(observations, infos)` per PettinZoo ParallelAPI
  - Deterministic: same seed → same initial state and observations
- **Return**: `(observations_dict, infos_dict)`
  - `observations_dict[agent_id]`: numpy array shape (32,) float32
  - `infos_dict[agent_id]`: dict with keys `degradation_delta_D`, `degradation`

### 1.3 Step
- **Signature**: `step(actions: Dict[str, int])`
- **Behavior**:
  1. Clear rewards/infos
  2. Process actions for active agents only
  3. Resolve movements (collision handling)
  4. Capture pre-transition substrate state (`pre_D`, `pre_A`)
  4. Apply harvest/rest actions (resource tracking, external input)
  5. Substrate step (500-tick episode with V0_PRODUCTION dynamics)
  5. Regenerate resources
  6. Compute rewards **after** substrate step using `degradation = max(0, D_post − D_pre)`
  6. Check termination conditions
  7. Increment `current_step`
  8. Build observations for all agents (zero-valued for terminated agents)
  8. Remove terminated agents from active set
- **Return**: `(observations, rewards, terminations, truncations, infos)`
  - `observations_dict[agent_id]`: numpy array shape (32,) float32; zero for terminated agents
  - `rewards_dict[agent_id]`: float; zero for terminated agents
  - `terminations_dict[agent_id]`: boolean
  - `truncations_dict[agent_id]`: boolean
  - `infos_dict[agent_id]`: dict with `degradation_delta_D`, `degradation`

### 1.4 Episode Lifecycle
- **500 transitions** per episode (max_steps=500)
- **Termination**: `terminations[a] = True` condition met
- **Truncation**: `truncations[a] = True` at max_steps
- **Post-truncation**: 
  - Zero-valued observations/rewards for terminated agents
  - No further processing of terminated agents' actions
- **Proper distinction**: Termination ≠ truncation

### 1.5 Observation Interface
- **Input**: numpy array float32 shape (32,) or (8,) without neighbors
- **Components**:
  - Dims 0–5: local chunk `[A, M, D, B, S, resource]`
  - Dims 6–29: 4 neighbors `[A, M, D, B, S, resource]` each (if `include_neighbors=True`)
  - Dims 30–31: normalized position `[x_norm, y_norm]`
- **Properties**:
  - All values finite (no NaN/inf)
  - Normalization preserves meaningful state differences
  - Resource information not confused with substrate state
- **Masking**: May be needed for invalid neighbor positions (out-of-bounds)

### 1.4 Action Interface
- **Input**: Integer 0–5
  - `HARVEST = 0` (extract resources, apply substrate disturbance)
  - `REST = 1` (allow recovery/stabilization processes)
  - `MOVE_N = 2` (move to north neighbor chunk)
  - `MOVE_S = 3` (move to south neighbor chunk)
  - `MOVE_E = 4` (move to east neighbor chunk)
  - `MOVE_W = 5` (move to west neighbor chunk)
- **Output**: Logits/probabilities for Discrete(6)
- **All 6 actions valid** in current environment

### 1.5 Reward Interface
- **Decomposition**: `R = r_resource + r_degradation + r_survival + r_recovery`
  - `r_resource = reward_resource × harvest_yield` (when HARVEST action)
  - `r_degradation = reward_degradation × max(0, D_post − D_pre)` (post-transition delta)
  - `r_survival = reward_survival` (per-step 0.01)
  - `r_recovery = reward_recovery × chunk.M` (when `chunk.A < 0.01 and chunk.M > 0.1`)
- **Components in `info`**: `degradation_delta_D`, `degradation`
- **Verification**: `r_resource + r_degradation + r_survival + r_recovery == returned_reward`

### 1.6 RNG Interface
- **Root seed**: `config.seed` (integer ≥ 0) or `None`
- **Agent RNG streams**: Derived from root seed using `np.random.default_rng(seed)`
- **Deterministic reset**: `reset(seed=SEED)` → same initial state and observations
- **Independent streams**: Agent RNGs independent of each other and environment RNG
- **Separation**: Training and evaluation use separate RNG streams

### 1.7 Episode Interface
- **Length**: 500 transitions (configurable via `max_steps=500`)
- **Provenance per run**:
  - Run ID
  - Condition (treatment/baseline)
  - Seed integer
  - Configuration hash (SHA-256 of frozen config)
  - Source commit (git rev-parse HEAD)
  - Start/completion timestamps
  - Episode count
  - Termination/truncation status
  - Failure status (if any)

## 2. PPO Algorithm Interface

### 2.1 Actor (Policy) Network
- **Input**: 32-dim float32 observation (or 8-dim without neighbors)
- **Output**: Categorical distribution over Discrete(6) actions
- **Logits**: 6 units (one per action)
- **Action selection**: Sample from categorical or take argmax
- **Log probability**: `log(softmax(logits)[action_index])`
- **Entropy**: `−∑ p_i log p_i`
- **Parameter sharing**: Appropriate for homogeneous agents (same architecture, shared weights)

### 2.2 Critic (Value) Network
- **Input**: 32-dim float32 observation (or centralized state if used)
- **Output**: Single value V(s) — estimated expected return from state s
- **Bootstrap**: V(s_terminal) = 0 for terminal transitions
- **Advantage**: `Â_t = δ_t + (γ × λ) Â_{t+1}` (GAE)
- **δ_t** (TD error): `r_t + γ × V(s_{t+1}) − V(s_t)` (for non-terminal)
- **δ_t** (terminal): `r_t − V(s_t)` (no bootstrap from terminal)

### 2.2.1 Centralized vs Decentralized
- **Decentralized**: Each agent has own actor/critic using its own observation
- **Centralized**: Critic receives global state (all substrate variables, all agent positions)
- **If centralized**: Must ensure critic information not leaked into actor execution
- **Recommendation**: Decentralized actor with possible centralized critic for multi-agent coordination

### 2.2.2 PPO Update Equations
- **Probability ratio**: `r_t(θ) = π_θ(a_t|o_t) / π_θ_old(a_t|o_t)`
- **Surrogate objective**: `L^π(θ) = ĥ_t(θ) − λL^V(θ)`
  - `ĥ_t(θ) = â_t(θ) × clip(r_t(θ), −ε, ε)` (clipped surrogate)
  - `â_t(θ)` = advantage estimate (GAE)
  - `L^V(θ)` = value-function loss (MSE)
- **Clipping parameter**: ε (typically 0.2)
- **Value-loss coefficient**: λ (typically 0.5)
- **Entropy coefficient**: β (typically 0.01)
- **Gradient clipping**: Global norm clip (typically 0.5 or 1.0)
- **Optimizer**: Adam or SGD with learning rate η
- **Multiple update epochs**: E epochs over same mini-batches
- **Mini-batch size**: B samples from rollout buffer

### 2.3 Rollout Buffer
- **Stores per transition**:
  - Observation o_t
  - Action a_t
  - Log probability log π(a_t|o_t)
  - Reward r_t
  - Value prediction V(s_t)
  - Termination flag t_t (1 if terminal, 0 otherwise)
  - Truncation flag tr_t (1 if truncated, 0 otherwise)
  - Agent identity
  - Episode identifier
- **Epoch sampling**: Random sampling from buffer for each update step
- **GAE computation**: 
  - `Â_T = 0`
  - `Â_t = δ_t + (γ × λ) Â_{t+1}` (backward recursion)
  - `δ_t = r_t + γ × V(s_{t+1}) × (1 − tr_t) − V(s_t)` (adjust for truncation)
  - `δ_t = r_t + γ × 0 − V(s_t)` (terminal: no bootstrap)

### 2.4 Training Configuration
- **Total environment transitions**: N
- **Rollout length**: L (transitions per collector)
- **Update epochs**: E (number of gradient steps per batch)
- **Mini-batch size**: B (samples from rollout buffer per update)
- **Discount factor**: γ (typically 0.99 or 0.95)
- **GAE parameter**: λ (typically 0.95)
- **PPO clipping parameter**: ε (typically 0.2)
- **Entropy coefficient**: β (typically 0.01)
- **Value-loss coefficient**: λ (typically 0.5) — *note: different from GAE λ*
- **Gradient clipping norm**: G (typically 0.5 or 1.0)
- **Learning rate**: η (typically 3e−4 or 1e−4)
- **Observed recording**: All parameters in run manifest

### 2.5 Evaluation Interface
- **Deterministic**: No exploration (argmax over logits, or greedy policy)
- **No parameter updates**: `torch.no_grad()` or `tf.enable_eager_execution(False)`
- **Separate RNG streams**: Evaluation RNG independent of training RNG
- **Checkpoint reload**: Should produce identical outputs for same inputs
- **Evaluation frequency**: Every N training updates
- **Evaluation episodes**: Separate from training episodes

### 2.6 Checkpoint Interface
- **Save**: Actor state dict, Critic state dict, Optimizer state dict, RNG state, Training config, Step count
- **Reload**: Restore all above; verify identical outputs for same inputs
- **Frequency**: Every K updates or every M episodes
- **Retention**: Keep best K checkpoints (by validation score)

## 3. Training Infrastructure

### 3.1 Training Runner
- **Configuration-driven**: All parameters from config file/hyperparameter dict
- **Root seed**: Explicit integer for reproducibility
- **RNG streams**: 
  - Environment RNG
  - Agent RNGs (independent)
  - Policy RNG (if needed)
  - Data sampling RNG (independent)
- **Total environment transitions**: Configurable (e.g., 1M, 10M)
- **Rollout length**: L (transitions per collector per epoch)
- **Update epochs**: E (gradient steps per batch)
- **Mini-batch size**: B (samples from buffer per update)
- **Learning rate**: η (Adam default 3e−4)
- **Discount factor**: γ (0.99 or 0.95)
- **GAE parameter**: λ (0.95)
- **PPO clipping parameter**: ε (0.2)
- **Entropy coefficient**: β (0.01)
- **Value-loss coefficient**: λ (0.5) — *note: distinct from GAE λ*
- **Gradient clipping norm**: G (0.5 or 1.0)
- **Evaluation frequency**: Every K updates
- **Checkpoint frequency**: Every M updates or episodes

### 3.2 Reproducibility Requirements
- **Explicit root seed** recorded in run manifest
- **Independent RNG streams** for environment, agents, policy, data sampling
- **Training/evaluation separation**: Different RNG streams
- **Checkpoint reproducibility**: Reload → same outputs for same inputs
- **Random seed tracking**: Each run's seed recorded

### 3.3 Run Manifest
Must record:
- Run ID
- Condition (treatment/baseline)
- Root seed
- Configuration hash (SHA-256)
- Source commit (git rev-parse HEAD)
- Start/completion timestamps
- Training steps
- Episode count
- Checkpoint identifier
- Termination status
- Failure status (if any)
- Output paths (results, checkpoints, logs)

## 4. Integration with UTD Environment

### 4.1 Verification Requirements
Every environment transition must:
1. Use V0_PRODUCTION substrate
2. Keep all five substrate variables active (A, M, D, B, S)
3. Enable spatial transport per production algorithm
4. Agent actions affect environment through existing action interface
5. Observations generated by existing observation pipeline
6. Rewards use approved decomposition (`delta_D = D_post − D_pre`)
7. Episode termination correct (proper distinction from truncation)
8. Environment RNG remains reproducible
9. Agent RNG streams remain independent
10. Learning system does not mutate substrate parameters

### 4.2 Integration Test
Must execute a complete episode using learned-policy interface:
1. Initialize environment with seed
2. Loop: select action via actor, step environment
3. Collect transition (obs, action, reward, next_obs, done)
4. Store in rollout buffer
5. After episode: compute returns, advantages
6. Perform PPO update
7. Save checkpoint if applicable
8. Execute evaluation episode (deterministic, no parameter updates)
9. Verify all above hold

### 4.3 Integration Test Deliverable
- `MARL_LEARNING/integration_test.py` — Script executing complete episode with learned policy
- Must demonstrate: environment uses V0_PRODUCTION, correct rewards, proper termination, reproducible RNG

## 5. Baseline Compatibility

### 5.1 Same Learning Implementation on Both Environments
The PPO implementation must operate on:
- **UTD production environment**: V0_PRODUCTION substrate, 5-variable dynamics
- **Conventional baseline**: No persistent substrate dynamics

**Equivalent requirements**:
- Actor architecture (same architecture, different observation scale)
- Critic architecture (same architecture, different state space)
- Training budgets (same total transitions)
- Hyperparameter search budgets (same range)
- Evaluation frequency (same intervals)
- Seed allocation (same seed pairing strategy)
- Policy initialization protocol (same weight initialization)

### 5.2 Compatibility Test
Must demonstrate equivalent training interfaces:
- Same `PPOActorCritic` class can be instantiated for both environments
- Same `train()` function can process both environments' data
- Same `evaluate()` function can evaluate both environments
- Same checkpoint format works for both environments
- Same hyperparameter search space applies to both

**Deliverable**: `MARL_LEARNING/BASELINE_COMPATIBILITY_REPORT.md`

## 6. Prohibited Modifications
Do not:
- Alter production UTD equations or coefficients
- Change the approved reward definition (`delta_D = D_post − D_pre`)
- Modify substrate transport semantics
- Add artificial cooperative behaviour
- Introduce hard-coded agent roles
- Replace the existing environment with an unrelated benchmark
- Optimize results for positive outcomes

## 7. Deliverables
- `MARL_LEARNING/LEARNING_INTERFACE_SPEC.md` — This file
- `MARL_LEARNING/LEARNING_INFRASTRUCTURE_REPORT.md` — To be created
- `MARL_LEARNING/LEARNING_GATE_MATRIX.json` — To be created
- `MARL_LEARNING/LEARNING_CONFIGURATION.json` — To be created
- `MARL_LEARNING/PILOT_REPORT.md` — To be created after pilot
- `MARL_LEARNING/BASELINE_COMPATIBILITY_REPORT.md` — To be created
- `MARL_LEARNING/DEFECT_REGISTER.md` — To be created
- `MARL_LEARNING/RUN_MANIFEST.json` — To be created after runs
- `MARL_LEARNING/tests/` — Test suite (4 test files)
- `MARL_LEARNING/checkpoints/` — After training
- `MARL_LEARNING/logs/` — After training
- `MARL_LEARNING/results/` — After training

## 8. Final Notes
- The learning infrastructure must integrate with the existing UTD environment without modifying scientific semantics
- PPO is the first learning algorithm; subsequent algorithms may follow
- The pilot establishes whether PPO can learn in this environment
- Behavioral diagnostics determine whether learned patterns reflect substrate-mediated coordination
- Baseline compatibility ensures future E2–E4 comparisons are possible
- All conclusions must be supported by directly executable evidence

