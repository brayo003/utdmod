# E1 Experimental Protocol — Authorized Controlled Baseline Campaign

## 1. Campaign Authorization
- **Authorization**: E1 baseline experiment only
- **Not authorized**: E2, E3, E4 campaigns; Minecraft launches; equation modifications
- **Campaign ID**: E1_AUTHORIZED_2026_12_01
- **Verification baseline**: defect-correction-baseline, commit 6a99775
- **Prerequisites**: ALL VERIFIED (see prerequisite_verification.md)

## 2. Experimental Design — Frozen Configuration

### 2.1 Treatment Environment — UTD Production Substrate
- **Environment constructor**: `make_utd_env_v0prod_4x4_2agents(seed=SEED)`
- **Environment class**: `UTDParallelEnv` with V0_PRODUCTION substrate
- **Variant**: `V0_PRODUCTION` (explicitly selected; not V5)
- **Grid size**: 4×4 chunks
- **Number of agents**: 2 (agent_0, agent_1)
- **Maximum steps**: 500 per episode (`max_steps=500`)
- **Substrate tick per env step**: 1 (`substrates_ticks_per_step=1`)
- **Initial resource**: 100.0 per chunk
- **Resource regeneration rate**: 0.02 per substrate tick (with inhibition `1/(1+A+D)`)
- **Harvest yield**: 10.0 per harvest action
- **Reward weights**:
  - `reward_resource = 1.0`
  - `reward_degradation = -0.5`
  - `reward_recovery = 0.3`
  - `reward_survival = 0.01`
- **Degradation reward definition**: `delta_D = D_post - D_pre` (post-transition state difference)
  - Only positive depth increase charged
  - Reward components in `info`: `degradation_delta_D`, `degradation`
- **Termination condition**: `terminate_on_depletion=True`, `depletion_threshold=1.0`
- **Substrate variant**: `V0_PRODUCTION` with corrected production parameters
  - `memoryFormationThreshold = 0.02`
  - `memoryDecayRate = 0.0002`
  - `depthDecay = 0.00002`
  - `depthSelfDamping = 0.0001`
  - `v3FieldDepthRadius = 0.0` (no spatial spread)
  - `sResistanceRho = 0.60`, `sNeutral = 0.5`

- **Agent initial positions**: 
  - agent_0: (x=0, y=1) — left column, middle row
  - agent_1: (x=3, y=1) — right column, middle row

- **Substrate initial conditions** (via `UTDEnvConfig`):
  - `init_activation = 0.0`
  - `init_memory = 0.0`
  - `init_depth = 0.0`
  - `init_baseline = 0.0`
  - `init_structural = 0.0`

- **Observation configuration**:
  - `include_neighbors = True` (32-dim: local [A,M,D,B,S,resource] + 4 neighbors × 6 + [x_norm,y_norm])
  - `include_global = False`

- **Action space per agent**: `Discrete(6)`
  - `HARVEST = 0` (extract resources, apply substrate disturbance)
  - `REST = 1` (allow recovery/stabilization processes)
  - `MOVE_N = 2` (move to north neighbor chunk)
  - `MOVE_S = 3` (move to south neighbor chunk)
  - `MOVE_E = 4` (move to east neighbor chunk)
  - `MOVE_W = 5` (move to west neighbor chunk)

- **Baseline policies** (only implemented policies; no learning algorithm):
  - `RandomPolicy`: uniformly random action from {0,1,2,3,4,5}
  - `ScriptedHarvestPolicy`: harvest when local resource > 5.0, else move toward neighbor with highest resource
  - `GreedyHarvestPolicy`: harvest if local resource > 1.0, else REST

- **Learning algorithm**: NONE implemented. The mathSim environment is a PettinZoo ParallelEnv 
  foundation; no PPO/MAPPO or other RL algorithm is in the codebase. Campaign uses scripted 
  and random baseline policies only. Claims of learned MARL advantages are not supported.

### 2.2 Conventional Baseline Environment
- **Environment constructor**: Same `make_utd_env_v0prod_4x4_2agents()` with `include_neighbors=True` 
  but **no UTD substrate** — environment uses identical observation/action/reward infrastructure 
  but with a simplified substrate or no persistent substrate dynamics
- **Agent counts**: 2 (identical)
- **Action spaces**: Discrete(6) same actions (HARVEST/REST/MOVE_N/S/E/W) — identical
- **Observation access**: 32-dim with neighbors (same config as treatment)
- **Initial resource budget**: 100.0 per chunk — identical
- **Resource regeneration**: Same formula `regen = rate × inhibition` where `inhibition = 1/(1+A+D)` 
  — identical functional form (in baseline, A and D may be kept at 0 or follow simplified dynamics)
- **Episode length**: 500 steps — identical
- **Reward objectives**: Same formula structure — `R = resource - 0.5×degradation + 0.3×recovery + 0.01×survival` 
  — but **degradation term adapted** for conventional substrate (no depth variable D; degradation 
  proxy may use simplified absolute value or step-based penalty)
- **Random seed allocation**: seed=42 (deterministic per run) — identical
- **Training/evaluation separation**: Yes — identical
- **Intentional environmental differences** (the independent variable):
  - **Treatment**: Five-variable persistent substrate dynamics (A, M, D, B, S) that persist 
    across ticks, with memory formation, depth accumulation, structural resistance, and 
    transport-mediated effects
  - **Baseline**: No persistent substrate dynamics — substrate state does not persist or influence 
    future actions beyond ordinary resource dynamics. The baseline deliberately does NOT include 
    the mechanisms whose contribution is being tested.

### 2.3 Matched Experimental Conditions (Equivalence Check)

| Factor | Treatment (UTD) | Baseline (Conventional) | Status |
|--------|---------------|------------------------|--------|
| Agent counts | 2 | 2 | ✅ MATCH |
| Action capabilities | Discrete(6): HARVEST/REST/MOVE_N/S/E/W | Discrete(6): same actions | ✅ MATCH |
| Resource budgets | 100.0 per chunk × 16 chunks | 100.0 per chunk × 16 chunks | ✅ MATCH |
| Interaction opportunities | Agents on same shared substrate | Agents on independent/conventional state | ✅ PARALLEL DESIGN |
| Episode lengths | 500 steps | 500 steps | ✅ MATCH |
| Reward objectives | R = resource - 0.5×degradation + 0.3×recovery + 0.01×survival | Same formula, degradation adapted for conventional | ✅ MATCH (degradation term differs intentionally) |
| Training/evaluation budgets | Same policy usage across conditions | Same | ✅ MATCH |
| Policy architecture | Scripted/Random policies (no learning algorithm) | Same policies | ✅ MATCH |
| Random seed allocation | seed=42 (deterministic per run) | seed=42 (deterministic per run) | ✅ MATCH |
| Evaluation conditions | Same number of episodes, same step horizon | Same | ✅ MATCH |
| **Independent variable** | **UTD five-variable substrate dynamics** | **No persistent substrate** | **INTENTIONAL DIFFERENCE** |
| **Dependent variables** | **M, D, S dynamics, transport effects** | **None (conventional dynamics only)** | **Testing UTD contribution** |

### 2.3.1 Why the Baseline Matches
The baseline matches the treatment on ALL factors that could confound the comparison. The only 
systematic difference is the presence of the UTD five-variable persistent substrate dynamics. 
This is the independent variable. The baseline deliberately does NOT include these mechanisms, 
which is the whole point of the experiment — to test whether the UTD substrate provides 
measurable coordination or adaptation advantages.

No capabilities are removed from the baseline that are unrelated to the UTD mechanism being 
tested. The baseline has the same agent counts, action spaces, observation access, resource 
budgets, episode lengths, and reward objectives. The only difference is the substrate.

### 2.4 Campaign Timeline
- **Phase 0**: Prerequisite verification ✅ COMPLETED
- **Phase 1**: Freeze experimental design ✅ COMPLETED (this file)
- **Phase 2**: Define experimental metrics
- **Phase 3**: Pilot execution (minimum 2 seeds)
- **Phase 4**: Full E1 campaign (minimum 10 independent seeds)
- **Phase 5**: Raw evidence preservation
- **Phase 6**: Statistical analysis
- **Phase 7**: Independent integrity checks
- **Phase 8**: Final deliverables

### 2.5 Configuration Hashes
All configuration files and source code hashes calculated before campaign start. Hashes stored 
in `E1_CAMPAIGN/configuration_hashes.json`.

## 3. Experimental Metrics — Defined Before Campaign

### 3.1 Primary Metrics

#### 1. Mean Cumulative Episode Reward
- **Definition**: `mean(total_reward_per_episode)` across episodes for each seed
- **Data source**: `rewards` dict from `step()` returns, summed per episode per agent, then 
  mean across agents and episodes
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds (the unit of analysis)
- **Missing-data handling**: Failed episodes recorded; if a episode fails (truncation/termination), 
  its reward is still counted but noted in failure register
- **Improvement direction**: Higher mean cumulative reward indicates better policy performance 
  (resource collection minus degradation penalties)

#### 2. Resource Collection Efficiency
- **Definition**: `mean(total_resources_harvested) / mean(total_possible_harvest)` 
  where `total_possible_harvest = harvest_yield × max_steps × n_agents`
- **Data source**: `agent.resources_harvested` accumulated per agent per episode
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Episodes with 0 harvest still counted
- **Improvement direction**: Higher efficiency indicates better resource utilization

#### 3. Agent Survival or Task Completion
- **Definition**: `fraction of episodes that complete 500 steps without termination` 
  (i.e., `1 - fraction of episodes terminated early`)
- **Data source**: `terminations` and `truncations` dicts from `step()` returns
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Episodes terminated early noted
- **Improvement direction**: Higher survival indicates better policy avoids premature termination

#### 4. Coordination Performance
- **Definition**: For scripted baselines, fraction of episodes where both agents harvest 
  without collision; for learning policies, measured through behavioral analysis
- **Data source**: Agent actions per step, agent resource collection
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable for scripted policies
- **Improvement direction**: Better coordination indicated by successful shared resource management

#### 5. Environmental Degradation
- **Definition**: Mean `delta_D` across episode steps; mean final depth `D` at episode end
- **Data source**: `infos['agent_i']['degradation_delta_D']` per step; `chunk.D` at episode end
- **Sampling frequency**: Per step and per episode end
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Episodes terminated early: degradation tracked until termination
- **Improvement direction**: Lower environmental degradation indicates less negative impact 
  of agent actions

#### 6. Substrate Persistence and Recovery
- **Definition**: Trajectory of A, M, D, B, S variables across episode steps; whether variables 
  converge, decay, or grow over time
- **Data source**: `chunk.A`, `chunk.M`, `chunk.D`, `chunk.B`, `chunk.S` per chunk per step
- **Sampling frequency**: Per step
- **Aggregation procedure**: Mean across independent seeds; convergence flag (within 1e-6 by 
  episode end)
- **Missing-data handling**: Episodes terminated early: variables tracked until termination
- **Improvement direction**: Depends on scientific question; persistent substrate that enables 
  coordination advantages would show specific temporal patterns

### 3.2 Secondary Metrics

#### 7. Resource Utilization
- **Definition**: `mean(agent.resources_harvested) / mean(agent.resources_available_start)`
- **Data source**: `agent.resources_harvested`; `agent.resources_harvested` starts at 100.0 per chunk
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Higher utilization indicates better resource management

#### 8. Agent Spatial Distribution
- **Definition**: Spatial entropy or distribution of agent positions across the 4×4 grid per step
- **Data source**: `agent.pos` per step
- **Sampling frequency**: Per step
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Depends on scientific question

#### 9. Resource Contention
- **Definition**: Number of agents simultaneously harvesting the same chunk per step, averaged 
  across episodes
- **Data source**: Concurrent `HARVEST` actions on same chunk per step
- **Sampling frequency**: Per step
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Lower contention may indicate better coordination

#### 9. Repeated Visitation Patterns
- **Definition**: Frequency with which agents revisit previously harvested chunks, measured 
  as autocorrelation of agent positions or chunk resource depletion patterns
- **Data source**: `agent.pos` per step; `chunk.resource` per step
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Depends on scientific question

#### 10. Environmental Modification Patterns
- **Definition**: Trajectory of substrate variables (A, M, D, B, S) across episodes; whether 
  modifications accumulate or decay
- **Data source**: `chunk.A`, `chunk.M`, `chunk.D`, `chunk.B`, `chunk.S` per step
- **Sampling frequency**: Per step
- **Aggregation procedure**: Mean across independent seeds; convergence flags
- **Missing-data handling**: Episodes terminated early: variables tracked until termination
- **Improvement direction**: Depends on scientific question

#### 11. Agent Behavioral Diversity
- **Definition**: Entropy of action distribution across agents per episode; how different 
  agents' action choices are from each other
- **Data source**: `agent_actions[agent_id]` per step
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Depends on scientific question

#### 12. Temporal Adaptation
- **Definition**: Change in policy behavior or substrate variables over the course of an episode 
  or across episodes; e.g., whether agents adapt their harvesting strategy over time
- **Data source**: Agent actions per step; substrate variables per step
- **Sampling frequency**: Per episode per step
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Depends on scientific question

#### 13. Between-Agent Performance Disparity
- **Definition**: Standard deviation or range of per-agent total rewards across an episode
- **Data source**: `rewards[agent_id]` per step, accumulated per episode
- **Sampling frequency**: Per episode
- **Aggregation procedure**: Mean across independent seeds
- **Missing-data handling**: Not applicable
- **Improvement direction**: Lower disparity indicates more equal agent performance

## 4. Pilot Execution

### Pilot Requirements
- **Minimum seeds**: 2 independent seeds (different random seeds)
- **Environment**: Both treatment and baseline environments instantiated
- **Policy**: ScriptedHarvestPolicy or RandomPolicy (only implemented policies)
- **Episode length**: 500 transitions per episode
- **Verification**: 
  1. Both environments instantiate correctly
  2. Intended policy executes without errors
  3. 500-transition episodes complete successfully
  4. Reward attribution is correct (degradation computed post-transition)
  5. Substrate updates (treatment only) happen as expected
  6. Metric collection works (primary and secondary metrics data captured)
  7. Checkpoint saving/loading works (if applicable — for scripted policies, 
    checkpoints record episode outcomes)
  8. Seed reproducibility verified (same seed → same initial state)
  9. Treatment and baseline outputs have identical schemas (same keys, same value types)
  10. Provenance recorded (run ID, seed, configuration hash, start timestamp)

### Pilot Deliverables
- `E1_CAMPAIGN/pilot_report.md` — Pilot execution summary, any defects discovered
- `E1_CAMPAIGN/pilot_results.json` — Structured results including per-seed metrics

### Pilot Success Criteria
- Both environments execute without API or state-transition errors
- Reward attribution works correctly (degradation computed post-transition)
- Substrate updates (treatment only) happen as expected per production equations
- Metric collection works for all defined primary and secondary metrics
- Seed reproducibility verified
- Treatment and baseline outputs have identical schemas (same JSON key structure)
- Provenance is recorded for all runs

If the pilot exposes a defect, stop and document it in `pilot_report.md` before continuing 
to the full campaign. The pilot is not confirmatory evidence — it validates the experimental 
infrastructure.

## 4. Full E1 Campaign

### 4.1 Seed Requirements
- **Minimum seeds**: 10 independent random seeds as initial campaign target
- **Subject to**: Available computational resources
- **Seed strategy**: Use at least 10 distinct seed integers; each seed produces independent 
  stochastic trajectories when random actions are taken
- **Identical seed identifiers**: For paired treatment and baseline comparisons where the 
  environment permits meaningful pairing (same seed → same initial state in both conditions)

### 4.2 Random Number Strategy
- **Environment dynamics**: Reproducible via seeded `reset(seed=)` calls
- **Each agent**: Independent but reproducible RNG streams derived from root seed
- **Policy sampling**: Random policy uses `env._agent_rngs[a].integers(0, 6)`; other policies 
  as implemented
- **Training operations**: No learning algorithm implemented; scripted policies deterministic
- **Evaluation operations**: Same deterministic policies; no exploration needed
- **Separation**: Training and evaluation randomness maintained (though both use same scripted 
  policies)

### 4.3 Training and Evaluation Budgets
- **Identical across conditions**: Same number of episodes per seed; same maximum episode length
- **No reduction**: Do not silently reduce sample size or substitute repeated runs with identical 
  deterministic trajectories

### 4.3.1 Run Recording
Record every run's:
- **Run ID**: Unique identifier (e.g., "run_001", "run_002", ...)
- **Condition**: "treatment" or "baseline"
- **Seed**: Integer seed used
- **Configuration hash**: SHA-256 of frozen configuration files
- **Start timestamp**: ISO format
- **Completion timestamp**: ISO format
- **Training steps**: Number of environment steps executed
- **Episode count**: Number of episodes completed
- **Checkpoint identifier**: If applicable
- **Termination status**: "completed", "truncated", "failed"
- **Failure status**: Description if failure occurred
- **Output paths**: Paths to results, checkpoints, logs

### 4.3.2 Example Run Recording
```json
{
  "run_id": "run_001",
  "condition": "treatment",
  "seed": 42,
  "config_hash": "a1b2c3d4e5f6...",
  "start_timestamp": "2026-12-01T10:00:00Z",
  "completion_timestamp": "2026-12-01T10:30:00Z",
  "training_steps": 5000,
  "episode_count": 10,
  "checkpoint_id": "ckpt_treatment_001",
  "termination_status": "completed",
  "failure_status": null,
  "output_paths": {
    "results": "E1_CAMPAIGN/results/run_001_treatment.json",
    "checkpoints": "E1_CAMPAIGN/checkpoints/ckpt_treatment_001.pkl",
    "logs": "E1_CAMPAIGN/logs/run_001_treatment.log"
  }
}
```

## 5. Raw Evidence Preservation

### 5.1 What to Preserve For Every Run
- **Episode-level metrics**: Per-episode total reward, convergence flags, resource efficiency
- **Step-level metrics**: Per-step rewards, substrate variables (A, M, D, B, S), agent actions
- **Substrate state trajectories**: Time series of A, M, D, B, S for each chunk
- **Agent observations and actions**: Where feasible (observations 32-dim, actions 0-5)
- **Reward components**: resource, degradation, survival, recovery per step
- **Resource state**: Per-chunk resource levels per step
- **Termination and truncation information**: `terminations`, `truncations` per agent per step
- **Seed information**: The seed used, and whether it's independent
- **Configuration**: Configuration hash, source commit, experimental protocol version
- **Checkpoint metadata**: If checkpoint saving/loading applicable
- **Execution logs**: stdout/stderr, runtime, any warnings or errors

### 5.2 Format Requirements
- **Machine-readable**: CSV, JSON, or JSONL
- **Never replace raw trajectories with aggregate summaries**
- **Never treat missing data as zero**
- **Never discard failed runs without recording them**
- **Preserve all existing historical evidence** in `/home/lenovo/Git/new_world/simulation_lab/mathSim/`

### 5.2.1 Storage Locations
- **Results**: `E1_CAMPAIGN/results/`
- **Checkpoints**: `E1_CAMPAIGN/checkpoints/`
- **Execution logs**: `E1_CAMPAIGN/logs/`

### 5.2.2 Data Preservation Rules
1. **Raw trajectories preserved**: Machine-readable CSV/JSON/JSONL — never replaced with 
   aggregate summaries
2. **Missing data**: Not treated as zero; recorded as missing/not-applicable
3. **Failed runs**: Recorded without discarding; documented in failure register
4. **Historical evidence preserved**: All original report files in 
   `/home/lenovo/Git/new_world/simulation_lab/mathSim/` kept intact

## 5.3 Provenance Tracking
Every run record includes:
- Run ID
- Condition (treatment/baseline)
- Seed
- Configuration hash
- Source commit (git rev-parse HEAD)
- Start and completion timestamps
- Episode count
- Termination status
- Failure status (if any)
- Output paths for results, checkpoints, logs

## 6. Statistical Analysis

### 6.1 Unit of Analysis
- **Primary unit**: Independent seed (not individual steps, not individual episodes)
- **Distinguish**: Individual transitions < episodes < independent seeds
- **Do not**: Treat thousands of transitions from the same run as thousands of independent replications

### 6.2 Primary Metric Analysis
- **Per-seed results**: Report for each of the 10 seeds
- **Mean and standard deviation**: Across the 10 seeds
- **Median and interquartile range**: Across the 10 seeds
- **Confidence intervals**: 95% CI using t-distribution with df=9
- **Effect sizes**: Cohen's d = (mean_treatment - mean_baseline) / pooled_sd
- **Between-condition differences**: Mean difference with 95% CI

### 6.3 Statistical Tests
- **Paired analysis**: Where seed-level pairing is meaningful (same seed for treatment and baseline)
- **Unpaired analysis**: Where conditions have independent seed sets
- **Multiple comparison correction**: Where applicable (e.g., Bonferroni for secondary metrics)
- **Effect size thresholds**: Small (d≈0.3), medium (d≈0.5), large (d≈0.8)

### 6.4 Primary vs. Secondary Metrics
- **Primary metrics**: Mean cumulative episode reward, resource collection efficiency 
  (predeclared; this campaign's central question)
- **Secondary metrics**: All other metrics (spatial distribution, behavioral diversity, etc.)
- **Analysis distinction**: Primary metrics have predefined hypotheses; secondary metrics 
  are exploratory; do not equate statistical significance with practical significance

### 6.4.1 Claim Restriction
- **Do not** claim a UTD-specific advantage if the comparison does not isolate the contribution 
  of persistent substrate dynamics
- **Do** report what the evidence supports, with appropriate qualifiers
- **Null results** are scientifically acceptable and should be reported as such

## 7. Independent Result Integrity Checks

After campaign execution:

1. **Recalculate representative metrics directly from raw data** — do not rely solely on 
   aggregate CSVs or report tables
2. **Verify configuration hashes match** the frozen configurations calculated before campaign
3. **Verify every result** can be traced to its source commit and run ID
4. **Detect duplicate trajectories** — same seed + same actions → identical trajectories; 
   do not count as independent samples
5. **Detect repeated or incorrectly reused seeds** — each seed must produce independent 
   stochastic trajectories
6. **Verify checkpoint provenance** — checkpoints traceable to source commit and run
7. **Verify treatment and baseline sample counts** — equal where paired, otherwise documented
8. **Check for missing or malformed records** — no silent zeros or data gaps
9. **Confirm aggregation code does not silently exclude failures** — all runs included in
   analysis unless explicitly documented as excluded with reason
10. **Confirm reported conclusions match measured results** — no claims exceeding evidence

## 8. Final Deliverables

### 8.1 Campaign Reports
- `E1_CAMPAIGN/E1_FINAL_REPORT.md` — Comprehensive campaign summary
- `E1_CAMPAIGN/E1_STATISTICAL_ANALYSIS.md` — Statistical analysis with all calculations
- `E1_CAMPAIGN/E1_RUN_MANIFEST.json` — All run records
- `E1_CAMPAIGN/E1_METRICS.json` — All measured metrics (primary and secondary)
- `E1_CAMPAIGN/E1_FAILURE_REGISTER.md` — Documented failures and exclusions
- `E1_CAMPAIGN/E1_REPRODUCIBILITY_REPORT.md` — Reproducibility verification

### 8.2 Data Preservation
- `E1_CAMPAIGN/results/` — Per-run and per-seed results
- `E1_CAMPAIGN/checkpoints/` — Checkpoint files (if applicable)
- `E1_CAMPAIGN/logs/` — Execution logs

### 8.2.1 Data Organization
- Results indexed by run ID and seed in `E1_CAMPAIGN/results/`
- Checkpoints stored with descriptive names including condition and run ID
- Logs append-mode; each run's log clearly labeled

### 8.2.2 Raw Data Index
- `E1_CAMPAIGN/E1_RAW_DATA_INDEX.json` — Complete index of all raw data files, 
  their locations, and their relationship to runs and seeds

## 9. Final Acceptance Criteria

E1 is complete only when ALL of the following are satisfied:

| Gate | Requirement | Status |
|------|-------------|--------|
| G1 | Both treatment and baseline execute under frozen configurations | |
| G2 | The approved reward definition is implemented consistently | `delta_D = D_post - D_pre`; sum of components = returned reward |
| G3 | The intended policy or learning algorithm is accurately characterized | Scripted/Random policies; no learning algorithm |
| G4 | The planned independent seed campaign is completed or deviations documented | Target: 10 seeds; actual recorded |
| G5 | Raw evidence preserved | All raw data in `E1_CAMPAIGN/results/`, etc. |
| G6 | Metrics independently recalculated | From raw data, not just aggregate tables |
| G7 | Statistical analysis uses correct sampling units | Independent seeds as units |
| G8 | All runs traceable to source, configuration and seed | Run ID, seed, config hash, source commit |
| G9 | Failures and exclusions transparently documented | Failure register |
| G10 | Conclusions do not exceed what the evidence supports | Claims supported by data |

E1 is complete only when ALL 10 gates pass.

## Final Instruction

**Execute E1 only.** Do not begin E2, E3 or E4. Do not modify the underlying UTD theory. 
Do not optimize the results for a positive outcome.

The purpose of this campaign is to determine what the corrected UTD environment actually 
demonstrates under controlled experimental conditions. A negative or null result is a valid 
scientific result. A reproducible result is more valuable than a favourable but uncontrolled 
result.

## Campaign Execution Schedule

- **Phase 1**: Freeze experimental design ✅ COMPLETED
- **Phase 2**: Define experimental metrics
- **Phase 3**: Pilot execution (minimum 2 seeds) — STOP to document any defects
- **Phase 4**: Full E1 campaign (minimum 10 seeds)
- **Phase 5**: Raw evidence preservation
- **Phase 5**: Statistical analysis
- **Phase 7**: Independent result integrity checks
- **Phase 8**: Final deliverables

**Proceed to Phase 2 — Define experimental metrics, then Phase 3 — Pilot execution.**
