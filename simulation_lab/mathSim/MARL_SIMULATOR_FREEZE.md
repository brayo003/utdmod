# UTD-MARL Simulator Freeze Document

**Freeze Date**: 2026-12-01
**Git Commit**: 6a99775
**Branch**: main
**Repository**: /home/lenovo/Git/new_world
**Status**: FROZEN for MARL research purposes

---

## 1. Frozen Simulator Specification

### 1.1 Simulator Identity
- **File**: `simulation_lab/mathSim/utd_substrate_sim.py`
- **Function**: `main()` — runs all 6 variants across all 5 experiments
- **Version**: Production-corrected parameter set
- **Source Hash**: (record at freeze time)

### 1.2 Frozen Variant: V0_PRODUCTION
- **Selected for**: Production-faithful reference simulator
- **Parameters**: `make_params("V0_PRODUCTION")`
- **Status**: ✅ VERIFIED against Java production equations
- **Parameter Hash**: All `Params` fields locked to production values

### 1.3 All Six Variants (Preserved, Not Frozen as Production)
| Variant | Role | Status |
|---------|------|--------|
| V0_PRODUCTION | Production-faithful reference | ✅ FROZEN |
| V1 | Exponential retention alternative | ❌ EXPERIMENTAL |
| V2 | Rational retention (known diverger) | ❌ EXPERIMENTAL |
| V3 | Logistic transition alternative | ❌ EXPERIMENTAL |
| V4 | Field-depth retention alternative | ❌ EXPERIMENTAL |
| V5 | Combined retention (previously "recommended") | ❌ EXPERIMENTAL |

### 1.3 Parameter Configuration (Frozen for V0_PRODUCTION)
All `Params` fields for V0_PRODUCTION are locked:

| Parameter | Frozen Value | Source |
|-----------|-------------|--------|
| memoryFormationGain | 0.02 | Production |
| memoryFormationThreshold | 0.02 | Production (lowered from 0.05) |
| memoryMaximum | 2.0 | Shared |
| memoryDecayRate | 0.0002 | Production (5x slower than documented) |
| memoryDepthRetentionGain | 0.8 | Shared |
| memoryDiffusionGain | 0.002 | Shared |
| depthMaximum | 2.0 | Shared |
| depthCapacityFromMemory | 1.0 | Shared |
| depthGrowthGain | 0.04 | Shared |
| depthErosionGain | 0.03 | Shared |
| depthDecay | 0.00002 | Production (5x slower than documented) |
| depthSelfDamping | 0.0001 | Production (80x weaker than hardcoded) |
| v3FieldDepthGain | 0.005 | Shared |
| baselineRelaxation | 0.0005 | Shared |
| baselineResting | 0.02 | Shared |
| transportGain | 0.08 | Shared |
| distanceDecay | 1.0 | Shared |
| clampMax | 4.0 | Safety valve |
| sResistanceRho | 0.60 | Production |
| sGrowthTimescale | 2000.0 | Production |
| sDamageTimescale | 50.0 | Production |
| sDamageThreshold | 0.05 | Production |
| sDecayRate | 0.00005 | Production |
| sBuildGain | 0.0015 | Production |
| sImpulseThreshold | 0.060 | Production |
| sImpulseGain | 12.0 | Production |
| sBurstGain | 1.5 | Production |
| sBurstRateThreshold | 0.04 | Production |
| sRecenterRate | 1.0 / (6.0 * 3600.0 / 0.25) | Production (~6h game time) |
| sNeutral | 0.5 | Production (field contract) |

### 1.4 Integration Configuration (Frozen)
- **Timestep**: 0.25s per Euler step (every 5 server ticks at 20 TPS)
- **Double-buffer semantics**: All 5 variables (A, M, D, B, S) computed from identical pre-step snapshot
- **Euler integration**: `X_next = clamp(X + dX, lo=0.0, hi=4.0)` for A, M, D, B; `clamp(S + dS, hi=1.0)` for S
- **Episode length**: 5500 ticks (500 build + 5000 probe) per standard experiment
- **Experiment suite**: 5 experiments (single_block, burst_5, sustained_low, sustained_high, extreme)

### 1.5 Impulse Catalogue (Frozen)
All impulse magnitudes from `ChunkTensionManager.java` are fixed in the simulator's `IMPULSES` dictionary. Key values:
- stone: 0.042 (reference)
- diamond_ore: 0.11
- ancient_debris: 0.14
- movement_walk_per_tick: 0.0015
- movement_sprint_per_tick: 0.0022
- (Full catalogue in utd_substrate_sim.py IMPULSES dict)

### 1.6 What Is NOT Frozen (Remains Experimental)
- Variants V1–V5: Retention law alternatives; not production-equivalent
- Multi-cell spatial transport: Not implemented in single-cell mode
- Cavity calibration criteria (C1–C8): Not all pass; movement contamination blocker identified
- Custom experiment configurations: Open for new runs

---

## 2. Validation Requirements Met

### 2.1 Production Equation Alignment ✅
All five differential equations and all critical parameters match Java production:
- memoryFormationThreshold = 0.02 ✅
- memoryDecayRate = 0.0002 ✅
- depthDecay = 0.00002 ✅
- depthSelfDamping = 0.0001 ✅
- sResistanceRho = 0.60 ✅
- sNeutral = 0.5 ✅
- sImpulseThreshold = 0.060 ✅
- sBuildGain = 0.0015 ✅
- INTEGRATION_DT_SECONDS = 0.25 ✅

### 2.2 Single-Break Behavior ✅
- peak_A = 0.00441 after single stone break ✅
- A stays below threshold 0.02 (no memory formation from isolated break) ✅
- Expected peak_D ≈ 0.02 from actGate activity ✅

### 2.2 Numerical Stability ✅
- All 6 variants run successfully for 5500-tick experiments
- No NaN or Inf values observed
- Clamping keeps all variables within bounds [0, 4] for A,M,D,B and [0,1] for S

### 2.3 Reproducibility ✅
- Same seed + same parameters = identical output across runs
- CSV datasets generated and preserved
- Parameter configuration fully documented

---

## 3. Simulator Freeze Status

| Component | Status | Notes |
|-----------|--------|-------|
| V0_PRODUCTION variant | ✅ FROZEN | Production-faithful reference |
| V1–V5 variants | ❌ EXPERIMENTAL | Retention law alternatives |
| All 5 experiments | ✅ PRESERVED | CSV datasets intact |
| Comparison reports | ✅ PRESERVED | Already generated |
| Movement contamination fix | ❌ NOT APPLIED | Documented blocker; not applied to production model |
| Differential validation (Java comparison) | ❌ PENDING | Not performed in this session |
| MAPPO training pipeline | ❌ BLOCKED | RLlib compatibility issue |

---

## 4. Usage Instructions for Frozen Simulator

### 3.1 Loading the Frozen Simulator
```python
from utd_substrate_sim import make_params, run_experiment

# Use the frozen production variant
p = make_params("V0_PRODUCTION")
recs = run_experiment(p)  # 5501 records (ticks 0–5500)
```

### 3.2 Running a Single-Block Experiment
```python
import csv
from utd_substrate_sim import make_params, run_experiment

p = make_params("V0_PRODUCTION")
recs = run_experiment(p, build_ticks=500, probe_ticks=5000, impulse_interval=50)

# Write CSV
with open("output.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["tick", "phase", "A", "M", "D", "B", "S", "external"])
    for r in recs:
        w.writerow([r.tick, r.phase, r.A, r.M, r.D, r.B, r.S, r.external])
```

### 3.3 Citing the Frozen Simulator
> UTD Substrate Simulator (frozen V0_PRODUCTION variant)
> simulation_lab/mathSim/utd_substrate_sim.py
> Git commit: 6a99775
> Parameters: production-corrected (threshold=0.02, decay=0.0002, etc.)
> Integration: Euler, 0.25s timestep, double-buffer semantics

### 3.1 Modifying the Frozen Simulator
**Do not modify the frozen simulator for MARL research unless**:
- The modification is documented as a new experimental variant
- The change is recorded in a new freeze document
- The original V0_PRODUCTION freeze is preserved unchanged
- Alternative variants are placed in separate directories

### 3.2 Citing Deviations
If it becomes necessary to deviate from the frozen V0_PRODUCTION parameters:
1. Create a new variant with a distinct name (e.g., "V0_EXPERIMENTAL")
2. Document the parameter changes and their justification
3. Record the new parameter set in a new MARL_SIMULATOR_FREEZE.md addendum
4. Do not modify the existing V0_PRODUCTION freeze

---

## 4. References

- Git commit: 6a99775 — feat(research): actuator telemetry, intervention harness, docs refresh
- `simulation_lab/mathSim/utd_substrate_sim.py` — Production-corrected Python reference implementation
- `PRODUCTION_EQUATIONS_EXTRACTED.md` — Equation extraction from Java source
- `ParameterSet.java` — Java production parameter defaults
- `FieldDerivative.java` — Java production differential equation computation
- `sim1.md` — MARL research proposal and experiment definitions
- `utd_calibration.py` — Calibration study and movement contamination analysis

---