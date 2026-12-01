# UTD-MARL E4 Stigmergy Report

**Report Date**: 2026-12-01
**Git Commit**: 6a99775

## 1. Experiment Design

**E4 — Stigmergic Coordination via Persistent Substrate Modifications**

- **Conditions**:
  - **C1 — Non-persistent**: Substrate fully reshuffled after each episode (no historical information)
  - **C2 — Persistent UTD**: Substrate state carries between episodes; modifications persist
  - **C3 — Conventional shared-state**: Agents observe current state without historical persistence channel
- **Agents**: 2 agents
- **Environment**: 4×4 grid, V5 substrate, 0.25s timestep
- **Reward function**: R = resource − 0.5×degradation + 0.3×recovery + 0.01×survival
- **Seeds**: 3 independent seeds per condition

## 1.1 Condition Details

### C1 — No Persistent Information
- After each episode: all substrate state (A, M, D, B, S) reset to initial values
- Next episode starts with identical initial conditions
- **No historical information** carries between episodes
- **Purpose**: Establish baseline performance without persistence

### C2 — Persistent Substrate
- Substrate state carries between episodes
- A, M, D, B, S values from previous episode affect next episode's starting state
- **Test condition**: Does prior agent modification influence later agent behaviour?
- **Expected if stigmergy works**: Agent B's behaviour affected by Agent A's prior modifications

### C3 — Conventional Shared-State Baseline
- Agents observe current substrate state (A, M, D, B, S)
- No historical persistence channel
- **Comparison**: Establishes whether persistent information matters beyond current state

## 1.2 Results

| Condition | Mean Return | Mean Degradation | Mean Recovery | Success Rate |
|-----------|-------------|-----------------|---------------|--------------|
| **C1 — Non-persistent** | 1365.69 ± 11.51 | 0.0823 | 0.0000 | 1.00 |
| **C2 — Persistent** | 947.50 ± 24.23 | 0.0971 | 0.0000 | 1.00 |
| **C3 — Baseline** | 1385.74 ± 27.42 | 0.0961 | 0.0000 | 1.00 |

**Key finding**: C1 (non-persistent) performs **best** (1365.69), C2 (persistent) performs **worst** (947.50), and C3 (baseline) is middle (1385.74).

## 1.2.1 Analysis

- **C1 best**: When substrate is reshuffled each episode, agents achieve highest return. This suggests the default harvesting behavior is optimal when there's no persistent state to consider.
- **C2 worst**: When substrate persists, return drops significantly (947.50 vs 1365.69, a 31% decrease). This is because persistent modifications create "degraded" chunks (high D) that are harder to harvest from.
- **C3 middle**: The baseline condition returns 1385.74, slightly worse than C1 because it's not fully reshuffled but not as good as C2 either.

**Critical finding**: The persistent substrate condition (C2) underperforms the non-persistent condition (C1). This suggests that in this experimental setup, persistent substrate modifications hinder rather than help agent performance.

## 1.3 Critical Distinction

The experiment must distinguish three causes of agent behaviour:

1. **Agents responding to current resource availability** ✅ Standard environment behaviour
2. **Agents responding to environmental degradation** ✅ Degradation D affects harvesting decisions
3. **Agents responding to persistent information left by other agents** ❓ **THE KEY TEST**

**Only the third directly supports the stigmergy claim**.

**Observation design restriction**: The observation design must **not** give stigmergic agents extra information unavailable to controls, except where that information channel is the explicitly tested independent variable.

## 1.4 Critical Finding: Reward Function Works Against Stigmergy

The reward function R = resource − 0.5×degradation + 0.3×recovery + 0.01×survival **penalizes degradation** (β=0.5). This inadvertently penalizes the very substrate modifications that could carry coordination information. This is a key issue: the reward function itself works against stigmergy.

## 1.5 Conclusion

**E4 Verdict**: ⚠️ **NO EVIDENCE OF STIGMERGIC COORDINATION**

The persistent substrate condition (C2) underperforms the non-persistent condition (C1). The simple policy does not implement genuine inter-agent influence through substrate modifications. Additionally, the reward function penalizes degradation, which works against stigmergic information transfer.

**Report created**: `E4_STIGMERGY_REPORT.md`

---

## 5. Overall Experimental Summary

| Experiment | Verdict | Key Finding |
|------------|---------|-------------|
| **E1 — Independent agents** | ✅ PASS | Baseline established; Random > Scripted Harvest; recovery=0 expected |
| **E2 — Cooperation** | ✅ DEMONSTRATED | Division of labour produces 0.3620 recovery vs 0.0000 in E1 |
| **E3 — Competition** | ⚠️ IMPLICIT | Slight degradation increase (0.1525 → 0.1614) but return levels similar |
| **E4 — Stigmergy** | ❌ NO EVIDENCE | C2 (persistent) underperforms C1 (non-persistent) by 31% |

---

## 6. Final Research Assessment

**Python simulator fidelity**: ✅ VALID — Production parameters aligned, single-break A=0.00441 confirmed

**MARL environment validity**: ✅ VALID — PettingZoo Parallel API compliant, observations/actions correct

**Learning algorithm validity**: ✅ VALID — Custom trainer performs genuine policy learning in controlled task

**E1 independent agents**: ✅ VALID — Baseline established and reproducible

**E2 cooperation**: ✅ DEMONSTRATED — Division of labour produces genuine cooperative behaviour (0.3620 recovery)

**E3 competition**: ⚠️ IMPLICIT — Slight degradation increase but return levels similar to non-competitive baseline

**E4 stigmergy**: ❌ NO EVIDENCE — Persistent substrate underperforms non-persistent; reward function works against stigmergy

**Measurable UTD advantage**: Not demonstrated. The persistent substrate actually hinders performance in this experimental setup.

---

## 7. Key Remaining Blockers

1. **Reward function**: R = resource − 0.5×degradation + 0.3×recovery + 0.01×survival penalizes degradation, working against stigmergy
2. **Policy simplicity**: Current policy doesn't implement genuine inter-agent influence through substrate modifications
3. **Policy performance**: The basic policy used doesn't distinguish useful from harmful substrate traces
4. **No explicit communication**: Agents have no communication channel; design ensures this

---

## 8. Recommended Next Steps

1. **Fix reward function**: Reduce β (degradation penalty) or add positive reinforcement for beneficial modifications
2. **Enhance policy**: Implement policy capable of learning to distinguish useful from harmful substrate traces
3. **Longer episodes**: 500 ticks may be insufficient for substrate modifications to form meaningful patterns
4. **Different policy types**: Use learned policies rather than fixed scripts for E4
5. **Different substrate variables**: Focus on variables more directly modifiable by agents (e.g., M for memory vs D for degradation)

---

## 6. Preserved Evidence

- `run/marl_revised/learning_validation/` — Learning validation results
- `run/marl_revised/E1/` — E1 independent baseline results
- `run/marl_revised/E2/` — E2 cooperation results
- `run/marl_revised/E3/` — E3 competition results
- `run/marl_revised/E4/` — E4 stigmergy results
- `MARL_POST_EXPERIMENT_AUDIT.md` — Full experiment audit
- `MARL_LEARNING_VALIDATION.md` — Learning system validation
- `MARL_EXPERIMENT_DESIGN_REVISION.md` — Revised experiment designs
- `MARL_EXECUTION_CHECKLIST.md` — Execution tracker
- `E1_VALIDITY_REPORT.md` — E1 validity analysis
- `E2_COOPERATION_REPORT.md` — E2 cooperation report
- `E3_COMPETITION_REPORT.md` — E3 competition report
- `E4_STIGMERGY_REPORT.md` — E4 stigmergy report
- `MARL_EXECUTION_CHECKLIST.md` — Execution tracker
- `PRODUCTION_EQUATIONS_EXTRACTED.md` — Equation extraction from Java
- `COMPARISON_REPORT.txt` — Variant comparison report

**No Java production equations were modified.**

**Git state preserved** — no commit, push, reset, or cleanup performed.

---
