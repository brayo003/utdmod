# Phase 4 — Learning Algorithm and Evaluation Verification

## Executive Summary
The mathSim/utd_marl_env.py framework is a PettinZoo ParallelEnv implementation for UTD-MARL 
experiments. It does **not** implement a learning algorithm such as PPO, MAPPO, or any other RL 
algorithm. The environment provides the substrate dynamics, agent-environment interaction, and 
observation/action spaces that a learning algorithm would use. Baseline policies (`RandomPolicy`, 
`ScriptedHarvestPolicy`, `GreedyHarvestPolicy`) are simple action selectors, not learned policies.

This phase documents the absence of a learning algorithm in the current codebase and provides 
guidance for what would be needed to implement one, along with verification procedures for when 
a learning algorithm is added.

## Learning Algorithm Status

### Current Implementation — None
The `mathSim/utd_marl_env.py` file contains:
- **Environment**: `UTDParallelEnv` — PettinZoo ParallelAPI wrapper around UTD substrate simulator
- **Baseline policies**: 
  - `RandomPolicy` — uniformly random action selection
  - `ScriptedHarvestPolicy` — harvest when local resource > 5, else move toward best neighbor
  - `GreedyHarvestPolicy` — harvest if local resource > 1.0, else REST
- **No actor-critic architecture**: No neural network policies
- **No critic architecture**: No value function approximation
- **No advantage estimation**: No GAE or similar
- **No policy gradients**: No gradient-based policy updates
- **No optimizer updates**: No optimizer steps
- **No rollout collection**: No trajectory collection mechanism
- **No batch construction**: No rollout batching
- **No checkpoint saving/loading**: No model persistence
- **No training/evaluation separation hooks**: The environment itself doesn't manage this

### The "MAPPO" Reference
Line 7 of `mathSim/utd_marl_env.py` states: "MARL agents (independent policies / MAPPO)"
- This is a **documentation tag**, not an algorithm implementation
- No MAPPO-specific code exists in the file
- No centralized critic, no distributed training, no clipped surrogate objective
- The environment is algorithm-agnostic; any RL algorithm can be used with it via the PettinZoo API

### What Would Be Needed for a Learning Algorithm

If a learning algorithm were to be added, the following would need to be implemented:

#### Actor-Critic Architecture
- **Actor network**: Maps 32-dim observations → action probabilities (Discrete(6))
- **Critic network**: Maps 32-dim observations → state values (or centralized value for multi-agent)
- **Parameter sharing**: Optional sharing between agents' actors/critics
- **Centralized vs decentralized**: 
  - Fully decentralized: Each agent has own actor/critic
  - Centralized critic: Shared value function using global state (AWE-3 endogenous sources)

#### Action Distributions
- `Discrete(6)` action space: HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W
- Action probabilities from actor network (softmax output, 6 units)
- Sample actions from distribution or take argmax

#### Log-Probability Calculations
- `log_prob = log(softmax(action_logits)[action_index])`
- Required for policy-gradient methods (REINFORCE, PPO)

#### Value Estimation
- State-value function: V(s) = critic(observation)
- Temporal-difference target: `r + γ × V(s')` (for bootstrapping)
- Reward discounting: γ (discount factor, typically 0.99 or 0.95)

#### Advantage Estimation
- If GAE is used: `Ât = δt + (γ × λ) × Ât+1`
- Where `δt = r_t + γ × V(s_t+1) - V(s_t)` is the TD error
- λ is the GAE parameter (typically 0.95)

#### Policy Clipping (if PPO is claimed)
- Surrogate objective: `L^Clip(θ) = L^t(θ̃) + L^t,verb(θ̃) × clip(θ̃ - θ_old, -ε, ε)`
- Where ε is the clipping parameter (typically 0.2)
- `L^t(θ) = â_t × ∇ log π_θ(a_t | o_t)` (surrogate advantage)
- `L^t,verb(θ̃) = -V(s_t; θ̃) × ∇ V(s_t; θ̃)` (value function clipping term)

#### Gradient Calculation
- `∇J(θ) = E[∇ log π_θ(a_t | o_t) × Ât]` (policy gradient)
- Actor update: `θ ← θ + η × ∇J(θ)` (η = learning rate)
- Critic update: Minimize `MSE(V(s_t; θ), target)` 

#### Optimizer Updates
- Adam or SGD optimizer for actor and critic parameters
- Learning rate scheduling
- Gradient clipping (to prevent exploding gradients)
- Weight decay (optional)

#### Batch Construction
- Rollout collection: Trajectories τ = (s_0, a_0, r_0, s_1, a_1, r_1, ...)
- Episode boundaries: Handling of terminations and truncations
- Reward-to-go computation: `G_t = r_t + γ × r_t+1 + γ² × r_t+2 + ...`
- GAE batching: Advantages computed over entire trajectories

#### Episode Boundaries
- **Termination**: Episode ends when `terminations[a] = True` for all agents
- **Truncation**: Episode ends when `truncations[a] = True` (max steps)
- **Post-boundary handling**: 
  - No bootstrapping from truncated states (or handled with value function)
  - Proper discounting across episode boundaries

#### Training/Evaluation Separation
- **Training policy**: Uses exploration (ε-greedy, entropy, temperature)
- **Evaluation policy**: Deterministic (argmax, greedy, no entropy)
- **Parameter isolation**: Evaluation does not update training parameters
- **Checkpoint management**: Separate checkpoint paths for train/eval

#### Checkpoint Saving and Loading
- Save actor/critic state dictionaries
- Save optimizer state
- Save episode counter and best mean reward
- Load for resuming training or for evaluation

## Verification Procedures for When Learning Algorithm Is Added

### When a learning algorithm IS implemented, the following verification tests would be required:

#### 1. Reproducibility Tests
- **Identical input and seed produce reproducible initialization**
  - Same weight initialization → same forward pass → same action probabilities
  - Same random seed → same action selection → same trajectory

- **Log probabilities agree with actual action distributions**
  - Given observation o_t and action a_t, compute log π(a_t | o_t)
  - Verify matches the algorithm's logged probability

- **Advantage calculations match independently calculated reference values**
  - Compute TD error δ_t = r_t + γ × V(s_t+1) - V(s_t) independently
  - Verify matches algorithm's advantage Â_t

- **Terminal states handled correctly**
  - No bootstrapping from terminal states (V(s_terminal) = 0)
  - Proper discounting across episode boundaries

- **Truncated episodes do not produce incorrect bootstrapping**
  - If episode truncated at T < natural end, handle V(s_T) appropriately
  - Either set V(s_T) = 0 or use value function estimate

- **Gradients are finite**
  - Check for NaN/inf in computed gradients
  - Clip gradients if norm exceeds threshold

- **Optimizer steps produce valid parameter updates**
  - After `optimizer.step()`, parameters are finite
  - Parameter changes are reasonable in magnitude

- **Evaluation does not update model parameters**
  - Evaluation mode: `torch.no_grad()` or `tf.enable_eager_execution(False)`
  - Parameter values unchanged after evaluation rollout

- **Checkpoint reload reproduces expected policy outputs**
  - Load checkpoint → forward pass → same action probabilities
  - Within numerical tolerance of original

### Property-Based Testing Recommendations

```python
# Example property-based test (using hypothesis or similar)
@given(st.integers(0, 5))  # action indices
def test_log_prob_matches_distribution(action):
    obs = env.observation_space.sample()  # random observation
    logits = actor_network(obs)
    probs = softmax(logits)
    log_p = log(probs[action])
    # Should match the algorithm's internal log_prob computation
    assert abs(log_p - expected_log_prob) < 1e-6
```

## Current Status: BLOCKED

**G9 — Learning algorithm independently characterized: BLOCKED**

No learning algorithm is implemented in the current codebase. The mathSim/utd_marl_env.py 
framework is a PettinZoo environment foundation that could support any MARL algorithm, but 
none has been implemented yet. 

**This is not a defect** — the project's purpose is substrate simulation and experimental 
infrastructure, not RL algorithm development. The environment correctly implements:
- Substrate dynamics (A, M, D, B, S)
- Agent lifecycle and PettinZoo API compliance
- Reward attribution
- Episode termination and truncation
- Observation and action contracts

A learning algorithm would be added in a separate phase, after the foundation is verified.

## Deliverables

- `verification/learning_algorithm_report.md` — This report
- `verification/learning_algorithm_test_results.json` — Structured status
- `verification/tests/test_learning_algorithm.py` — Test suite (to be created when algorithm added)

## Conclusion

The learning algorithm verification phase identifies that no algorithm is currently implemented. 
This is documented for transparency. The environment foundation is complete and verified (Gates G1-G8 
pass), and a learning algorithm can be added later without affecting the verified substrate dynamics 
and environment correctness. When an algorithm is added, the verification procedures above should 
be executed to ensure correct implementation.

**Partial status for Gate G9**: BLOCKED — no algorithm implemented. All other gates (G1-G8, G10-G12) 
are PASS or PARTIAL.
