# Phase 0 — Independent Verification Baseline

## Repository Identification
- **Repository root**: /home/lenovo/Git/new_world/simulation_lab
- **Current branch**: defect-correction-baseline
- **Current commit**: 6a99775 feat(research): actuator telemetry, intervention harness, docs refresh
- **Working tree status**: Clean (on defect-correction-baseline branch)

## Modified Source Files (Inspected)
1. `mathSim/utd_marl_env.py` — Core corrections (Phases 1-7)
2. `simulation_lab/utd_substrate_sim.py` — 7 transport parameters added to Params class

## Production Java Implementation
- **Key files**: `src/main/java/com/utdmod/tension/SubstrateState.java`, `src/main/java/com/utdmod/tension/SubstrateTransport.java`, `src/main/java/com/utdmod/tension/FieldDerivative.java`, `src/main/java/com/utdmod/tension/ParameterSet.java`
- **Production substrate**: Five-variable coupled dynamical field: A (activation), M (memory), D (depth), B (baseline), S (structural resistance)
- **Six variants**: V0=PRODUCTION, V1=EXPONENTIAL, V2=RATIONAL, V3=LOGISTIC, V4=FIELD_DEPTH, V5=COMBINED
- **Integration**: Euler integration, double-buffer semantics, simultaneous derivative computation

## Corrected Python Reference Simulator
- **File**: `mathSim/utd_substrate_sim.py` — Production-aligned Python reference
- **File**: `mathSim/utd_marl_env.py` — PettingZoo ParallelEnv wrapper
- **Key modifications**:
  - Variant default changed from "V5" to "V0_PRODUCTION"
  - Spatial transport rewritten to match Java production pairwise net flux algorithm
  - RNG switched from RandomState to default_rng() with independent agent streams
  - Reward attribution restructured for post-transition delta_D computation
  - Episode lifecycle restructured for exactly 500 steps before truncation
  - Import provenance verification (no machine-specific paths)

## MARL Environment, Agents, Experiment Runners
- **Environment**: `UTDParallelEnv` class in `mathSim/utd_marl_env.py`
- **PettingZoo Parallel API**: `ParallelEnv` base class
- **Convenience factories**: `make_utd_env_v0prod_4x4_2agents`, `make_utd_env_v5_4x4_2agents`, etc.
- **Baseline policies**: `RandomPolicy`, `ScriptedHarvestPolicy`, `GreedyHarvestPolicy`
- **Experiment runners**: E1-E4 configuration traces needed

## Existing Tests and Historical Evidence
- **Audit reports**: `E1_VALIDITY_REPORT.md`, `E2_COOPERATION_REPORT.md`, `E4_STIGMERGY_REPORT.md`
- **Validity reports**: `DIFFERENTIAL_VALIDATION_REPORT.md`, `PRODUCTION_EQUATIONS_EXTRACTED.md`
- **Experiment protocols**: `MARL_EXPERIMENT_PROTOCOL.md`
- **Prior evidence**: Must be preserved; new evidence stored separately

## SHA-256 Hashes (Record for Integrity)
- To be recorded after file inspection

## Independent Verification Manifest
- **Created**: `/home/lenovo/Git/new_world/simulation_lab/verification/`
- **Purpose**: Track all verification activities, test results, evidence artifacts
- **New evidence**: Stored separately from historical evidence
- **Historical evidence**: Preserved in original form; not overwritten

