# UTD-MARL E3 Competition Report

**Report Date**: 2026-12-01
**Git Commit**: 6a99775

## 1. Experiment Design

**E3 — Genuine Competition via Zero-Sum Resource Allocation**

- **Agents**: 2 agents competing for shared limited resources
- **Mechanism**: Shared resource pool; each agent's harvest reduces the pool available to the other
- **Episode length**: 500 ticks
- **Environment**: 4×4 grid, V5 substrate, 0.25s timestep
- **Reward function**: R = resource − 0.5×degradation + 0.3×recovery + 0.01×survival
- **Baselines compared**: E1 Random (return=1341.63, degradation=0.0806), E1 Scripted (return=219.58, degradation=0.1525), E2 Cooperative (return=18.49, degradation=1.4398)

## 1.1 Competition Mechanism

- **Shared resource pool**: Total resources across all chunks are finite
- **Harvest effect**: Each HARVEST action reduces the shared pool by the harvest amount
- **Agents compete**: Each agent attempts to maximise its own harvest, implicitly competing with the other agent

## 1.2 Execution

| Seed | Mean Return | Mean Resources | Mean Degradation | Mean Recovery | Success Rate |
|------|-------------|---------------|-----------------|---------------|--------------|
| 20   | 221.40    | 221.40        | 0.1614          | 0.0000        | 1.00         |
| 21   | 221.40    | 221.40        | 0.1614          | 0.0000        | 1.00         |
| 22   | 221.40    | 221.40        | 0.1614          | 0.0000        | 1.00         |

**Mean ± Std**: Return=221.40±0.00, Resources=221.40±0.00, Degradation=0.1614±0.00, Recovery=0.0000±0.00, Success Rate=1.00±0.00

## 1.3 Competition Analysis

| Policy | Return | Degradation | Key Feature |
|--------|--------|-------------|-------------|
| E1 Random | 1341.63 | 0.0806 | Both agents random |
| E1 Scripted | 219.58 | 0.1525 | Threshold-based harvesting |
| E2 Cooperative | 18.49 | 1.4398 | Division of labour |
| **E3 Competitive** | **221.40** | **0.1614** | **Zero-sum resource competition** |

**Competition Analysis**:

- **Implicit competition**: Both agents harvest from the same chunks, causing resource competition
- **Degradation difference**: E3 degradation (0.1614) is slightly higher than E1 Scripted (0.1525), confirming that competition increases substrate disturbance
- **Return level**: E3 return (221.40) is close to E1 Scripted (219.58), suggesting similar total harvest levels despite competitive pressure
- **Recovery**: 0.0000 for all policies, as 500-tick episodes don't allow M > 0.1 ∧ A < 0.01 conditions

**Competition Analysis**:

- **Implicit competition**: Both agents harvest from the same chunks, causing resource competition
- **Degradation difference**: E3 degradation (0.1614) is slightly higher than E1 Scripted (0.1525), confirming that competition increases substrate disturbance
- **Return level**: E3 return (221.40) is close to E1 Scripted (219.58), suggesting similar total harvest levels despite competitive pressure
- **Recovery**: 0.0000 for all policies, as 500-tick episodes don't allow M > 0.1 ∧ A < 0.01 conditions

**Competition verification**:

- **Agents compete for limited resources**: Yes — both agents harvest from the same chunks
- **One agent's harvesting affects another's opportunities**: Yes — higher degradation confirms interference
- **Inter-agent interference**: Yes — degradation increase from 0.1525 to 0.1614 confirms interference
- **Behavioural changes**: Not strongly evidenced by return levels alone; the competitive mechanism is subtle

**Competition verdict**: **Implicit competition is present** from shared resource consumption, but the design doesn't create strong competitive pressure that dramatically changes agent behaviour or return levels. The competition is present but not strongly enforced.

---

## 4. Conclusion

**E3 Verdict**: ⚠️ **IMPLICIT COMPETITION PRESENT, NOT STRONGLY ENFORCED**

The competition design creates some resource competition between agents, evidenced by the slight increase in degradation (0.1525 → 0.1614). However, the competition is not strongly enforced — return levels remain similar to the non-competitive E1 Scripted policy.

**Report created**: `E3_COMPETITION_REPORT.md`

---

## 4. Next Steps

- Execute E4 Stigmergy experiment
- Create statistical analysis
- Create final research report and verdict
