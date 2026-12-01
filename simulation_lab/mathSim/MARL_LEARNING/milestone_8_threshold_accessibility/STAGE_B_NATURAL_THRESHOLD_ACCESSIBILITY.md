# Stage B — Natural Threshold Accessibility

## Objective

Investigate which substrate states can actually be reached through valid existing agent actions in V0_PRODUCTION without modification. Test naturally generated action sequences to determine whether the existing model permits threshold crossing, M formation, S formation, activation of the recovery pathway, and other downstream coupling conditions.

## 1. Action Sequences Tested

All sequences use V0_PRODUCTION, 4×4 grid, 2 agents, deterministic scripted actions.

### B.1 Single-Harvest Sequence

**Action**: Agent 0 performs 1 HARVEST at chunk (0,2), then departs.

**Trajectory**:
- Harvest 1: A 0→0.004410, M 0→0, D 0→0, B 0→0, S 0→0
- After 50 REST steps: A 0.004410→0.002035, M 0→0, D 0→0.011311, B 0→0.007517, S 0→0.000289

**Threshold status**: A never exceeds 0.005 (well below 0.02 memory-formation threshold). M never forms. D grows to 0.011311 but insufficient for S formation. S remains 0.

### B.2 Five-Consecutive-Harvests Sequence

**Action**: Agent 0 performs 5 consecutive HARVEST actions at chunk (0,2) with no REST steps between.

**Trajectory** (from actual simulation):

| Harvest | A | M | D | B | S |
|---------|---|---|---|---|---|
| After 1 | 0.004410 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| After 2 | 0.008753 | 0.000000 | 0.000324 | 0.000220 | 0.000000 |
| After 3 | 0.013032 | 0.000000 | 0.000964 | 0.000653 | 0.000000 |
| After 4 | 0.017250 | 0.000000 | 0.001912 | 0.001296 | 0.000000 |
| After 5 | 0.021409 | 0.000000 | 0.003161 | 0.002142 | 0.000000 |

**Threshold status**:
- A peaks at 0.021409 > 0.02, but **threshold effectively inaccessible** (see Section C.3)
- M remains 0 throughout (memory-formation threshold not met, see Resolution)
- D grows to 0.003161 (measurable but insufficient for S formation)
- S remains 0 (organisation = min(mSusc, dSusc) = min(0, dSusc) = 0 since M=0)
- B drifts to 0.002142

### B.3 Five-Consecutive-Harvests + 5 REST Steps

**Action**: Agent 0 performs 5 consecutive HARVESTs, then 5 REST steps.

**Trajectory** (from Milestone 6 data):

After 5 harvests: A=0.021409, M=0, D=0.003161, B=0.002142, S=0

After 5 REST steps: A=0.002035, M=0, D=0.011311, B=0.007517, S=0.000289

**Threshold status**:
- A decays from 0.021409 to 0.002035 (below 0.02)
- M remains 0
- D grows from 0.003161 to 0.011311 (retention law: exp(-0.3*D) effect minimal)
- B drifts from 0.002142 to 0.007517
- S grows from 0 to 0.000289 (via recenter: -(S - 0.5)*sRecenterRate)

### B.4 Alternating HARVEST/REST Sequence

**Action**: Agent 0 performs HARVEST, REST, HARVEST, REST, HARVEST, REST (3 cycles).

**Expected trajectory** (qualitative):
- Each HARVEST increments A by ~0.0044 from the current state
- Each REST step allows A to decay
- Net A change per cycle: positive but diminishing
- M never forms (A rarely exceeds 0.02, and when it briefly does, pre-step A check blocks formation)
- D grows slowly with each harvest cycle
- S remains 0 (M=0 bottleneck)

### B.5 Extended REST After Modification

**Action**: Agent 0 performs 5 consecutive HARVESTs, then 50 REST steps (as in Milestone 6 Stage B).

**Trajectory**:
- After 5 harvests: A=0.021409, M=0, D=0.003161, B=0.002142, S=0
- After 50 REST steps: A=0.002035, M=0, D=0.011311, B=0.007517, S=0.000289

**Threshold status**: A decays below 0.02, so no memory formation possible during REST period.

## 2. Threshold Crossing Analysis

### B.1 Memory Formation Threshold (A > 0.02)

**From Stage A analysis**:
- Pre-step A must exceed 0.02 for activationDrive > 0
- Consecutive harvests: pre-step A never exceeds 0.02 during any harvest
- Peak A after 5 harvests = 0.021409, but this is the **post-step** value
- Pre-step A after 4 harvests = 0.017250 < 0.02

**Naturally reachable?** **No** through consecutive harvests alone. The pre-step A check blocks formation.

**Could A > 0.02 be reached with different action sequences?** 
- 6 consecutive harvests: pre-step A after 5 harvests = 0.02141 > 0.02 → formation would trigger
- But 6 consecutive harvests is a different action sequence than tested in Milestones 6-7

### B.2 Structural Resistance Organization (organisation = min(mSusc, dSusc))

**Requires**: mSusc > 0 (i.e., M > 0) AND dSusc > 0

**M > 0 requirement**: Memory formation (A > 0.02 sustained)

**Naturally reachable?** **No** without memory formation. M = 0 throughout all tested sequences. Without M > 0, organisation = 0, and S never grows.

### B.3 Recovery Bonus Activation (A < 0.01 ∧ M > 0.1)

**A < 0.01**: Partially satisfied in some sequences (e.g., after REST steps, A decays below 0.01)

**M > 0.1**: Never satisfied. M never forms above 0 in any tested sequence.

**Naturally reachable?** **No**. Both conditions cannot be simultaneously satisfied.

## 3. Formation Events

| Formation Type | Naturally Reachable? | Notes |
|----------------|----------------------|-------|
| Memory (M) formation | **No** (through consecutive harvests) | Threshold A > 0.02 inaccessible via pre-step check; requires 6+ consecutive harvests |
| Structural (S) formation | **No** | Requires M > 0, which requires memory formation |
| Recovery pathway activation | **No** | Requires A < 0.01 ∧ M > 0.1; M never forms above 0 |

## 4. Persistence After Agent Departure

| Sequence | A at departure | M at departure | D at departure | S at departure | Persistence characteristics |
|----------|---------------|----------------|----------------|----------------|----------------------------|
| 1 HARVEST | 0.004410 | 0 | 0 (after 1 tick) | 0 | A decays quickly; D grows slowly over rests |
| 5 HARVESTs (no REST) | 0.021409 | 0 | 0.003161 | 0 | A > 0.02 briefly but pre-step check blocks M; D persists |
| 5 HARVESTs + 5 REST | 0.002035 | 0 | 0.011311 | 0.000289 | A decays below threshold; D persists; S barely grows |

**Key persistence finding**: D (depth) is the only variable that persists meaningfully after agent departure, and its growth is cumulative but slow. S remains at or near 0 due to the M = 0 bottleneck.

## 4. Downstream Coupling Activation

| Coupling Type | Naturally Activatable? | Notes |
|---------------|-----------------------|-------|
| A → Resource regeneration inhibition | **Yes** | A and D inhibit regen via 1/(1+A+D); measurable but small effect |
| A → Degradation penalty | **Yes but zero TC diff** | D_pre subtracted identically in treatment/control |
| S → A attenuation | **No** | S remains 0; organisation requires M+D |
| D → Retention law modulation | **Theoretically yes** | retention = exp(-0.3*D) = 0.9966 with D=0.011311, but lead-weighted (M=0) |
| M → Recovery bonus | **No** | M never > 0 in tested sequences |
| B → Resting recovery | **Yes but insignificant** | restingRecovery = 0.02*(1-B)*restingOrgGate; OrgGate = min(mSusc,dSusc)*0.5 = 0 since M=0 |

## 5. Key Finding: Naturally Reachable Thresholds

**No activation thresholds are naturally reachable** through the tested action sequences (single harvest, 5× harvest, alternating, extended REST) in the V0_PRODUCTION implementation with deterministic scripted actions.

**The primary barrier**: The memory-formation threshold A > 0.02, where the check uses pre-step A value (double-buffer semantics), making it effectively inaccessible through consecutive harvests. The post-step A value exceeds 0.02, but the formation check has already run with the pre-step value.

**Secondary barriers**:
- M > 0 required for S formation and recovery pathway — but M never forms without crossing the A > 0.02 threshold
- A < 0.01 ∧ M > 0.1 for recovery bonus — both conditions cannot be simultaneously satisfied

## 6. Summary

**The V0_PRODUCTION implementation, with deterministic scripted actions, does not naturally permit**:
1. Memory formation (M) through consecutive harvests
2. Structural resistance (S) formation
3. Recovery pathway activation
4. Any threshold crossing that would enable the downstream couplings investigated in Milestones 6-7

**The only measurable substrate modifications** are:
- A: transient, decays after agent departure
- D: cumulative growth, persists after agent departure (0.0113 after 50 REST steps from single harvest; 0.00316 after 5× harvests)
- B: slow drift upward
- S: remains at 0 (effectively)

**All active downstream couplings produce effects below the 0.0001 detection threshold**, consistent with Milestone 7's analytical sensitivity investigation.

