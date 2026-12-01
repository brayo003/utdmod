# Phase 5 — E2, E3 and E4 Implementation and Executability

## Executive Summary
The mathSim directory contains validity/report files for E2 (cooperation), E3 (competition), and 
E4 (stigmergy), but no actual experiment runners that execute the full E1-E4 campaigns. The 
existing reports (E2_COOPERATION_REPORT.md, E4_STIGMERGY_REPORT.md) are descriptive analyses of 
theoretical designs, not executed experimental results. This phase documents the current state and 
what would be needed to make E2-E4 experiments executable.

## Current State of E2–E4 Experiments

### E2 — Cooperation
**File**: `mathSim/E2_COOPERATION_REPORT.md`

**Scientific Hypothesis**: "Can agents learn useful policies without coordination?"

**Current Status**: ⚠️ **NOT IMPLEMENTED** — The report exists as a validity analysis but no 
experiment runner executes E2. The report notes that "a fixed role schedule is not evidence of 
learned cooperation" and that "agent interactions, resource sharing, role adaptation and policy 
learning are implemented as claimed" — but inspection confirms these are not actually implemented 
in the mathSim codebase.

**Intended Independent Variable**: Agent cooperation (emergent or learned)

**Intended Dependent Variables**: 
- Resource sharing rates
- Role adaptation frequency
- Policy convergence toward cooperative behaviors
- Mean episode returns

**Control Conditions**: 
- Fixed role schedules (not evidence of learned cooperation)
- Hard-coded cooperative policies (not tested)
- Manually scheduled resource sharing (not implemented)

**What Would Make E2 Executable**:
1. An experiment runner script that:
   - Constructs the UTD environment with V0_PRODUCTION substrate
   - Trains two policies using a learning algorithm (PPO/MAPPO or other)
   - Evaluates cooperation emergence over multiple seeds
   - Ablates the substrate (compare with conventional baseline)
   - Measures resource sharing, role adaptation, policy adaptation

2. Policy implementations that could benefit from persistent substrate information:
   - Actors that use M (memory) to remember which neighbor last provided resources
   - Critics that use D (depth) to assess region organization
   - Policies that adapt roles based on S (structural resistance) states

3. Ablation controls:
   - E2 with substrate disabled (conventional baseline)
   - E2 with substrate but randomized M, D, S values
   - E2 with only subset of substrate variables

### E3 — Competition
**File**: Not present as dedicated report in mathSim (references in MARL_EXPERIMENT_PROTOCOL.md)

**Current Status**: ⚠️ **NOT IMPLEMENTED** — No E3 experiment runner exists.

**Scientific Hypothesis**: Competitive conditions with shared vs. independent resources

**Intended Independent Variable**: Resource allocation regime (shared vs. independent)

**Dependent Variables**:
- Total resource harvested per episode
- Per-agent resource distribution
- Equilibrium states under competition
- Degradation under competitive harvesting

**Control Conditions**:
- Equivalent total resource budgets (unless protocol specifies otherwise)
- Initial resource quantity: same in both regimes
- Regeneration rate: same in both regimes
- Number of agents: same in both regimes
- Episode duration: same in both regimes
- Harvest limits: same in both regimes
- Reward structure: same in both regimes

**Key Question**: "Establish whether comparisons preserve equivalent total resource budgets unless 
the approved protocol explicitly specifies otherwise."

**What Would Make E3 Executable**:
1. Runner that constructs UTD environments with:
   - **Shared resource regime**: Both agents harvest from same chunks
   - **Independent resource regime**: Each agent has dedicated chunks
2. Verify total resource budgets are equivalent:
   - Initial resources × number of chunks same in both regimes
   - Regeneration rates identical
   - Same episode duration
3. Measure competitive outcomes:
   - Per-agent harvest rates
   - Total system harvest
   - Degradation trajectories
   - Equilibrium depth/structural states

### E4 — Adaptation and Environmental Information
**File**: `mathSim/E4_STIGMERGY_REPORT.md`

**Current Status**: ⚠️ **NOT IMPLEMENTED** — The report exists as a descriptive analysis but 
no experiment runner executes E4. The report acknowledges that "a manually written threshold 
policy is not evidence of learned stigmergic coordination" and that "training and evaluation 
establish" learned stigmergy.

**Scientific Hypothesis**: Policies can use persistent substrate information to adapt behavior

**Intended Independent Variable**: Presence/absence of persistent substrate information

**Dependent Variables**:
- Policy behavioral differences when substrate information available vs. neutralized
- Whether agents distinguish substrate-mediated information from ordinary resource information
- Whether historical state persists and influences decisions
- Whether policy actually uses substrate-mediated information

**Test Conditions**:
- **Substrate available**: Normal UTD environment with V0_PRODUCTION
- **Substrate removed**: Conventional baseline (no A, M, D, B, S)
- **Substrate perturbed**: Randomized M, D, S values while preserving A
- **Historical state preserved**: Compare policies with and without memory of prior substrate states

**What Would Make E4 Executable**:
1. Runner that constructs UTD environments and tests agent responses to:
   - **Full substrate**: Normal A, M, D, B, S dynamics
   - **Substrate-neutralized**: A only (M, D, S randomized or fixed at 0)
   - **Perturbed substrate**: M, D, S values shuffled across chunks
   - **Historical state test**: Policies trained on one seed, evaluated on different seed

2. Verification that agents respond differently:
   - Policy π_full takes actions based on full substrate information
   - Policy π_neutral takes actions with neutralized substrate
   - π_full ≠ π_neutral (statistically significant difference)
   - Difference attributable to substrate-mediated information, not ordinary resources

3. Isolation of substrate's contribution:
   - Compare π_full against policy π_resource-only that only sees resource levels
   - If π_full ≠ π_resource-only, substrate contributes beyond ordinary resources
   - If π_full ≈ π_resource-only, no stigmergic contribution detected

## Experiment Execution Matrix

| Experiment | Implemented | Executable | Tested | Evidence |
|------------|-------------|------------|--------|----------|
| E2 — Cooperation | ❌ No | ❌ No | ❌ No | Validity report only |
| E3 — Competition | ❌ No | ⅈ No | ⅈ No | Protocol references only |
| E4 — Stigmergy | ❌ No | ⅈ No | ⅈ No | Descriptive report only |

## Required Infrastructure for E2–E4 Executability

### 1. Experiment Runner Scripts
Each experiment needs a runner script with:
- Environment construction (UTD with V0_PRODUCTION or conventional baseline)
- Policy construction (learning algorithms or baseline policies)
- Seed management (independent seeds per run)
- Episode loop (max 500 steps per episode, multiple episodes per seed)
- Output logging (states, actions, rewards, substrate variables)
- Checkpoint management (if learning involved)

### 2. Policy Implementations
- **Baseline policies** (already exist): Random, ScriptedHarvest, GreedyHarvest
- **Learning policies** (to be developed): PPO/MAPPO or other RL algorithms
- **Substrate-aware policies**: That explicitly use A, M, D, B, S information

### 3. Output Schema
Standardized output files per experiment:
- Per-episode data: observations, actions, rewards, substrate states
- Per-run data: mean returns, convergence metrics, substrate trajectories
- Per-seed data: aggregated metrics with confidence intervals
- Raw data files (not just summaries)

### 4. Statistical Analysis Pipeline
- Independent seed handling (each seed = independent replication)
- Duplicate trajectory avoidance
- Missing observation handling
- Confidence interval calculation
- Effect size computation
- Baseline vs. treatment comparison

## Summary — E2–E4 Executability Status

| Requirement | Status | Notes |
|-------------|--------|-------|
| E2 runner script | ❌ Not present | Would need to be created |
| E3 runner script | ❌ Not present | Would need to be created |
| E4 runner script | ❌ Not present | Would need to be created |
| Learning algorithms | ❌ Not implemented | mathSim is environment foundation only |
| Baseline policies | ✅ Present | Random, ScriptedHarvest, GreedyHarvest |
| Ablation controls | ❌ Not present | Would need to be added |
| Output schema | ❌ Not defined | Would need to be created |
| Statistical pipeline | ❌ Not defined | Would need to be created |

## Conclusion

E2–E4 are **not currently executable** as full experiments. The mathSim foundation correctly 
implements the UTD substrate dynamics and MARL environment, but the experiment runners, 
learning algorithms, and statistical pipelines needed for E2–E4 campaigns are absent. 

The existing validity reports (E2_COOPERATION_REPORT.md, E4_STIGMERGY_REPORT.md) provide 
theoretical guidance but lack executable implementations. Full E1–E4 campaign authorization 
would require:

1. Creating experiment runner scripts for E2–E4
2. Implementing or integrating a learning algorithm
3. Designing ablation controls (substrate disabled/perturbed)
4. Establishing the output schema and statistical pipeline
5. Running bounded smoke tests to validate the full pipeline

**Current authorization status**: ✅ E1 foundation verified and ready. ⚠️ E2–E4 require 
separate development and authorization.

## Deliverables

- `verification/E2_E3_E4_implementation_report.md` — This report
- `verification/experiment_execution_matrix.json` — Structured matrix
- `verification/tests/test_experiment_execution.py` — Smoke test suite (to be created)

## Conclusion

The UTD-MARL infrastructure has verified foundations (Gates G1–G8 pass, E1 readiness confirmed), 
but E2–E4 experiments are not yet executable. The project currently functions as a verified 
MARL environment foundation (E1) with descriptive audit reports for higher-level experiments. 
Full E2–E4 campaign execution requires separate development and authorization after the 
foundation is proven technically defensible.
