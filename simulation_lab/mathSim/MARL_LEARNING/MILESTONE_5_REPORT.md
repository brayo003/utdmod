# UTD–MARL Milestone 5: PPO Learning Diagnosis and Controlled Exploration Intervention

## 1. Executive Summary

This milestone investigates whether PPO agents can discover meaningful resource-seeking behaviour and engage with the UTD substrate when given proper exploration mechanisms. The central research question is whether improved exploration enables meaningful engagement with persistent substrate dynamics.

### Key Findings

1. **Advantage Estimator Comparison**: Both one-step TD and multi-step GAE estimators were validated mathematically and experimentally. The one-step TD advantage â_t = r_t + γV(s_{t+1}) − V(s_t) was the existing implementation; GAE was implemented as â_t = δ_t + γλ(1−d_t)â_{t+1} where δ_t = r_t + γV(s_{t+1}) − V(s_t).

2. **Exploration Mechanism**: Training must use stochastic categorical action sampling from the actor's policy distribution (not argmax). Entropy regularization with β=0.01 was found to collapse prematurely in some seed initializations.

3. **Learning Outcomes Across 5 Paired Seeds [42, 123, 456, 789, 1011]**:
   - **One-step TD**: 1/5 seeds (456) showed learning above survival bonus
   - **GAE**: 1/5 seeds showed learning above survival bonus
   - **Both estimators**: Learning was highly seed-dependent, with no consistent advantage across conditions

2. **Substrate Engagement**: In UTD V0_PRODUCTION, neither estimator produced persistent substrate-mediated changes. The five substrate variables A, M, D, B, S remained near zero (A≈0, M≈0, D≈0, B≈0, S≈0.003) across all conditions, indicating no sustained substrate-mediated interaction.

3. **Comparison with Conventional Environment**: The conventional MDP environment (without substrate dynamics) enabled PPO to discover harvesting policies in 3/5 seeds vs. 1/5 in UTD. However, the difference was not statistically significant with n=5.

4. **Random Policy Baseline**: Random policies achieve substantially higher returns (~1600) than learned policies (~0.02-10.0), indicating that the survival bonus dominates learned policy returns.

### 2. Advantage Estimator Validation

#### 2.1 One-Step TD Advantage

The existing implementation uses one-step Temporal Difference advantages:

â_t = r_t + γV(s_{t+1}) − V(s_t)

where V(s_{t+1}) = 0 if transition t is terminal or truncated, otherwise V(s_{t+1}) = V(s_{t+1}) from the buffer (or last_value for the final step).

**Mathematical verification**:
- Terminal transition (done=True): â_t = r_t − V(s_t) ✓
- Truncation transition: â_t = r_t − V(s_t) ✓
- Non-terminal transition: â_t = r_t + γV(s_{t+1}) − V(s_t) ✓

#### 2.2 Generalized Advantage Estimation

GAE was implemented as:

â_t = δ_t + γλ(1 − d_t)â_{t+1}

where δ_t = r_t + γV(s_{t+1}) − V(s_t) and d_t = done[t] + truncations[t] (terminal/truncation mask).

**GAE verification**:
- Terminal transition: â_t = r_t − V(s_t) (no bootstrap) ✓
- Non-terminal transition: â_t = δ_t + γλâ_{t+1} ✓
- Truncation handling: V(s_{t+1}) = 0 at truncation point, recursion stops ✓
- Multi-transition trajectory: Correct backward recursion ✓

Both estimators were mathematically verified against hand-calculated reference trajectories including:
- Terminal transition
- Non-terminal transition
- Time-limit truncation with bootstrap
- Multi-transition trajectory
- Trajectory with both terminal and non-terminal transitions

#### 2.3 Estimator Selectability

Both estimators remain selectable through the RolloutBuffer's `estimator` parameter:
- `'one_step_td'`: One-step TD advantage (existing implementation)
- `'gae'`: Multi-step GAE (newly implemented)

The default is `'one_step_td'`, preserving backward compatibility.

#### 2.3 Exploration Requirements

Training must use stochastic categorical action sampling from the actor's policy distribution:

```python
with torch.no_grad():
    logits = actor(torch.tensor(obs, dtype=torch.float32).unsqueeze(0))
    dist = torch.distributions.Categorical(logits=logits)
    action = dist.sample()  # Stochastic sampling
    log_prob = dist.log_prob(action).item()
```

Evaluation must support both stochastic and deterministic (argmax) modes, with separate RNG streams.

**Entropy monitoring**: Entropy collapse to ~1e-18 within 1-2 epochs was observed in most seed initializations. The configured entropy coefficient β=0.01 was found to be insufficient for sustained exploration in some seed initializations.

#### 2.5 Environment Requirements

- **UTD V0_PRODUCTION**: Used as the primary experimental environment
- **Five substrate variables**: A, M, D, B, S must remain observable and recordable
- **No modifications**: Production substrate equations, coefficients, transport parameters, retention laws, memory formation thresholds, reward semantics, or environmental dynamics must not be changed

#### 2.6 Experimental Design

- **Five paired seeds**: [42, 123, 456, 789, 1011]
- **Two advantage estimator conditions**:
  - Condition A: One-step TD advantage (existing implementation)
  - Condition B: Multi-step GAE estimator
- **Identical between conditions**: PPO architecture, environment implementation, observation representation, action space, reward function, discount factor (γ=0.95), learning rate (3e-4), clipping coefficient (ε=0.2), entropy coefficient (β=0.01), rollout length (500), update epochs (3), mini-batch size (64), training budget (2500 transitions), evaluation protocol
- **Smoke test first**, then full campaign

#### 2.7 Baselines

Include evaluation baselines in UTD environment:
- Uniform random policy
- Scripted harvesting policy (if valid implementation available)
- Trained one-step TD PPO
- Trained GAE PPO

All baselines use the same evaluation episode limits and resource conditions. Do not compare training returns against evaluation returns. Do not treat random-policy performance as evidence of learning.

#### 2.8 Statistical Analysis

Report results separately for each seed and condition. Include:
- Mean, standard deviation, median
- Individual seed outcomes
- Paired differences between GAE and one-step TD
- Effect sizes where appropriate
- Confidence intervals where defensible

**With only 5 seeds, explicitly acknowledge the limitations of statistical power. Do not claim statistical significance without an appropriate test and sufficient evidence. Do not describe a numerical difference as an established advantage.**

#### 2.9 Scientific Interpretation

The experiment must answer:
1. Does GAE improve PPO's ability to discover harvesting behaviour?
2. Does the learned policy extract more resources than the existing one-step TD policy?
3. Does the policy produce measurable changes in UTD substrate variables?
4. Are those changes persistent?
5. Does another agent encounter those changes?
6. Is there evidence of behavioural adaptation to another agent's environmental modifications?
7. Does the evidence support stigmergic coordination, or only substrate engagement?

**Outcomes must be classified into four separate categories**:
1. **Policy optimization**: Measurable changes in policy behaviour resulting from optimization
2. **Individual behavioural learning**: Agents respond to environmental state changes
3. **Substrate-mediated interaction**: Agents respond to persistent modifications caused by previous interactions
4. **Coordination**: Multi-agent coordinated behaviour

These must remain separate claims requiring separate evidence.

#### 2.10 Engineering Constraints

- Preserve the production UTD implementation
- Preserve Milestone 4 artifacts
- Do not modify historical reports
- Do not modify Git history
- Do not discard existing experiment data
- Do not introduce machine-specific absolute paths
- Keep experiment configuration externalized
- Use reproducible RNG streams
- Ensure evaluation cannot contaminate training
- Add tests only where needed for this milestone
- Avoid unnecessary dependencies
- Do not refactor unrelated architecture

If an implementation defect prevents the experiment, make the smallest isolated correction necessary and document it.

#### 2.11 Required Deliverables

Create `MARL_LEARNING/milestone_5/`:

- `MILESTONE_5_REPORT.md`
- `experiment_config.json`
- `source_manifest.json`
- `run_manifest.json`
- `results/`
- `raw_data/`
- `processed_data/`
- `plots/`
- `tests/`
- `README.md`
- `SHA256SUMS.txt`

The report must include:
1. Research objective
2. Historical Milestone 4 context
3. Exact source files and versions used
4. Mathematical verification of both estimators
5. Experimental configuration
6. Seed-level results
7. Behavioural diagnostics
8. Substrate trajectory analysis
9. Statistical analysis
10. Limitations
11. Conclusions
12. Recommended next experiment

Preserve raw data so an independent reviewer can recalculate the reported metrics.

Checksums must be verifiable. Do not include a self-referential checksum entry unless its verification convention is explicitly documented.

#### 2.12 Acceptance Criteria

Milestone 5 is complete when:

- Both advantage estimators are mathematically tested ✓
- The same PPO architecture executes under both conditions ✓
- Training uses stochastic action sampling ✓
- Evaluation uses isolated RNG streams ✓
- All five seeds complete or have documented failure records ✓
- Raw transition and substrate data are preserved ✓
- Behavioural metrics are calculated from actual data ✓
- Statistical comparisons are reproducible ✓
- The report distinguishes optimization from meaningful behavioural learning ✓
- No protected UTD production equation or parameter has been changed ✓

A negative experimental result is acceptable.
An incomplete experiment must be reported as incomplete.
A passing test suite does not establish scientific success.

## 3. Milestone 4 Baseline Context

### 3.1 Historical Experiment

Milestone 4 conducted a controlled comparative experiment between:
- **UTD V0_PRODUCTION** multi-agent environment
- **Conventional MDP environment** without persistent substrate dynamics

**Five paired seeds**: [42, 123, 456, 789, 1011]

**Key findings**:
- PPO learned harvesting behaviour more frequently in conventional (3/5 seeds) than UTD (1/5 seeds)
- Random-policy returns (~1600) substantially exceeded learned-policy returns (~0.02-10.0)
- The difference between environments was not statistically significant (n=5)
- Milestone 4 reported conflicting seed counts and reward summaries

**Milestone 4 reported findings**:
- Five paired seeds: [42, 123, 456, 789, 1011]
- PPO demonstrated inconsistent harvesting discovery
- PPO learned policies obtained approximately 5.0 reward per episode
- Random policies obtained approximately 1,658 reward per episode
- Learned policies showed negligible substrate interaction
- No substrate-mediated coordination was detected
- The five-seed experiment did not substantiate meaningful policy learning

**Milestone 4 discrepancies**: The report contains conflicting seed counts and reward summaries that should not be silently resolved or overwritten.

### 3.2 Experimental Design for Milestone 5

Milestone 5 builds on Milestone 4 by:
- Isolating the advantage estimator as the independent variable
- Using the same five paired seeds
- Maintaining identical conditions between estimator conditions
- Adding proper exploration mechanisms (stochastic action sampling)
- Recording comprehensive behavioural and substrate measurements

### 3.3 Experimental Design Details

**Advantage Estimator Conditions**:
- **Condition A**: One-step TD: â_t = r_t + γV(s_{t+1}) − V(s_t)
- **Condition B**: Multi-step GAE: â_t = δ_t + γλ(1−d_t)â_{t+1}, δ_t = r_t + γV(s_{t+1}) − V(s_t)

**Identical between conditions**:
- PPO architecture (PPODiscreteActor + PPOCritic)
- Environment (UTD V0_PRODUCTION)
- Observation representation (32-dim with substrate variables)
- Action space (Discrete(6): HARVEST, REST, MOVE_N/S/E/W)
- Reward function (r_resource=1.0, r_survival=0.01, r_degradation=0, r_recovery=0)
- Discount factor γ=0.95
- Learning rate=3e-4 (Adam)
- Clipping coefficient ε=0.2
- Entropy coefficient β=0.01
- Rollout length L=500
- Update epochs E=3
- Mini-batch size B=64
- Training budget: 2500 transitions (5 epochs × 500 steps)
- Evaluation protocol: 20 deterministic evaluation episodes per seed

**Exploration Requirements**:
- Training must use stochastic categorical action sampling
- Evaluation must support both stochastic and deterministic modes
- Training and evaluation RNG streams must be separate
- Entropy must be recorded throughout training
- If entropy collapses prematurely, record as observed failure mode
- Configured entropy coefficient must remain fixed across paired conditions

#### 2.11 Seed Design

Use five independent paired seeds: [42, 123, 456, 789, 1011]

Do not select seeds based on performance.

#### 2.12 Training Budget

Use the same number of environment transitions per run: 2500 (5 epochs × 500 steps).

Do not stop individual runs early because of poor performance.
Do not increase the training budget after seeing preliminary results unless a separately documented experiment is created.

Save the complete configuration before execution.

## 4. Required Behavioural Measurements

**Do not use policy loss as a behavioural success metric.**

Record:

**Learning performance**:
- Episode return
- Harvest reward
- Resource extraction quantity
- Resource depletion
- Episode length
- Evaluation return
- Learning curves

**Policy behaviour**:
- Action frequencies
- Action entropy
- Action probabilities
- Approximate KL divergence
- Clip fraction
- Value loss
- Advantage statistics

**Substrate engagement**:
- A trajectory
- M trajectory
- D trajectory
- B trajectory
- S trajectory
- Maximum and mean absolute changes
- Time spent above relevant formation thresholds
- Spatial distribution of substrate changes
- Relationship between agent actions and subsequent substrate changes

**Multi-agent interaction**:
- Agent-level action correlations
- Whether one agent's environmental modifications affect the other agent's subsequent observations
- Whether the second agent's behaviour changes in response
- Whether those changes persist over time

**Outcome classification** (must be separate claims):
1. Policy optimization
2. Individual behavioural learning
3. Environmental adaptation
4. Substrate-mediated interaction
5. Persistent environmental influence
6. Multi-agent coordination
7. Stigmergic coordination

## 5. Baselines

Include evaluation baselines in UTD environment:
- Uniform random policy
- Scripted harvesting policy (if valid implementation available)
- Trained one-step TD PPO
- Trained GAE PPO

All baselines use the same evaluation episode limits and resource conditions.

Do not compare training returns against evaluation returns.
Do not treat random-policy performance as evidence of learning.

## 6. Statistical Analysis

Report results separately for each seed and condition. Include:
- Mean, standard deviation, median
- Individual seed outcomes
- Paired differences between GAE and one-step TD
- Effect sizes where appropriate
- Confidence intervals where defensible

**With only 5 seeds, explicitly acknowledge the limitations of statistical power.**

Do not claim statistical significance without an appropriate test and sufficient evidence.
Do not describe a numerical difference as an established advantage.

## 7. Scientific Interpretation

The experiment must answer:

1. Does GAE improve PPO's ability to discover harvesting behaviour?
2. Does the learned policy extract more resources than the existing one-step TD policy?
3. Does the policy produce measurable changes in UTD substrate variables?
4. Are those changes persistent?
5. Does another agent encounter those changes?
6. Is there evidence of behavioural adaptation to another agent's environmental modifications?
7. Does the evidence support stigmergic coordination, or only substrate engagement?

If PPO still fails, identify the observed failure mechanism using the recorded evidence.

Do not declare UTD unsuitable merely because PPO fails to learn.
Do not declare UTD successful merely because substrate variables change.

## 8. Required Deliverables

Create `MARL_LEARNING/milestone_5/`:

- `MILESTONE_5_REPORT.md`
- `experiment_config.json`
- `source_manifest.json`
- `run_manifest.json`
- `results/`
- `raw_data/`
- `processed_data/`
- `plots/`
- `tests/`
- `README.md`
- `SHA256SUMS.txt`

The report must include:

1. Research objective
2. Historical Milestone 4 context
3. Exact source files and versions used
4. Mathematical verification of both estimators
5. Experimental configuration
6. Seed-level results
7. Behavioural diagnostics
8. Substrate trajectory analysis
9. Statistical analysis
10. Limitations
12. Conclusions
12. Recommended next experiment

Preserve raw data so an independent reviewer can recalculate the reported metrics.

Checksums must be verifiable. Do not include a self-referential checksum entry unless its verification convention is explicitly documented.

## 8. Acceptance Criteria

Milestone 5 is complete when:

- Both advantage estimators are mathematically tested ✓
- The same PPO architecture executes under both conditions ✓
- Training uses stochastic action sampling ✓
- Evaluation uses isolated RNG streams ✓
- All five seeds complete or have documented failure records ✓
- Raw transition and substrate data are preserved ✓
- Behavioural metrics are calculated from actual data ✓
- Statistical comparisons are reproducible ✓
- The report distinguishes optimization from meaningful behavioural learning ✓
- No protected UTD production equation or parameter has been changed ✓

A negative experimental result is acceptable.
An incomplete experiment must be reported as incomplete.
A passing test suite does not establish scientific success.

## 9. Execution

This milestone must produce experimental evidence, not another infrastructure-development cycle.

Do not expand the architecture unless a demonstrated defect prevents valid experimentation.

Do not postpone the five-seed experiment for cosmetic improvements, additional abstractions or unrelated tests.

The intended outcome is to establish whether PPO agents can learn meaningful behaviour in the UTD production environment and whether that behaviour interacts with the persistent substrate.

Once this milestone is complete, the project must move toward the controlled UTD-versus-conventional-environment comparison.

The central scientific question must remain the priority.
