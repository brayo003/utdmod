# Stage A — Threshold Discrepancy: Pre-Step vs. Post-Step Memory Formation

## Executive Summary

This document reconstructs the pre-step/post-step threshold discrepancy identified in Milestone 8. The core finding is that the memory-formation threshold A > 0.02 is mathematically sufficient but effectively inaccessible through consecutive harvests due to the double-buffer integration semantics: the threshold check uses the **pre-step** A value, not the post-step value. This means that after 5 harvests, A = 0.021409 (exceeds 0.02) but the pre-step value is 0.017250 (below 0.02), blocking M formation. The sixth harvest is needed to cross the threshold.

**Classification**: Outcome B — The threshold is mathematically sufficient but effectively inaccessible through the naturally tested action sequences. The double-buffer semantics are structural, not contingent on particular substrate regimes.

---

## 1. The Discrepancy: Milestone 6 vs. Milestone 7 Reports

### Milestone 6 Reported Finding

- After **5 consecutive harvests**, A = 0.021 (reported as ≈ 0.021409).
- This was interpreted as A exceeding the memory-formation threshold of 0.02.
- However, memory formation was **not observed** after 5 harvests.

### Milestone 7 Identified Problem

- The memory-formation threshold is A > 0.02 (strictly greater, not ≥ 0.02).
- The production implementation uses **double-buffer semantics**: all derivatives are computed simultaneously from a pre-step snapshot, then the Euler step is applied.
- The threshold check evaluates **pre-step A**, not post-step A.
- This creates a discrepancy between the observed post-harvest A value and the evaluated pre-step A value.

---

## 2. The Resolution: Stage A Findings

### Threshold Evaluation Sequence

| Harvest | Post-step A (after harvest) | Pre-step A (before harvest) | Threshold Check (pre-step > 0.02?) | M Formation? |
|---------|---------------------------|---------------------------|-----------------------------------|--------------|
| Initial | 0.0 | 0.0 | No | No |
| 1 | — | 0.0 | No | No |
| 2 | — | — | — | — |
| 3 | — | — | — | — |
| 4 | — | — | — | — |
| 5 | 0.021409 | 0.017250 | **No** (0.017250 < 0.02) | **Blocked** |
| 6 | 0.024711* | 0.021409 | **Yes** (0.021409 > 0.02) | **Occurs** |

\* Estimated; exact value depends on dissipation between harvests.

### Key Values (from Milestone 8 Stage A)

| Metric | Value | Status |
|--------|-------|--------|
| A after 5 harvests | 0.021409 | Exceeds 0.02 threshold |
| Pre-step A before harvest 5 | 0.017250 | **Below** 0.02 threshold |
| Pre-step A before harvest 6 | 0.021409 | **Above** 0.02 threshold |
| Memory formation during harvest 5 | **Blocked** (pre-step A < 0.02) | — |
| Memory formation during harvest 6 | **Occurs** (pre-step A > 0.02, M = 0.000028) | — |
| Threshold condition | Strictly greater than: A > 0.02 (not ≥ 0.02) | — |
| Double-buffer semantics | Threshold check uses pre-step A value, not post-step | — |

### The "Leak" Phenomenon

- **After 6 consecutive harvests**: pre-step A = 0.021409 > 0.02, and M = 0.000028 finally becomes non-zero.
- Memory formation is not impossible; it is **conditionally accessible** with 6+ consecutive harvests without REST steps.
- The "leak" is that 5 harvests (the number that produces A = 0.021409) are **insufficient** because the pre-step check blocks M formation during the 5th harvest. The system requires one additional harvest to overcome the double-buffer check.

### Why Five Harvests Are Insufficient

The update ordering creates a systematic discrepancy:

1. **Integration order** (from production equations §8):
   ```
   1. Player activity → substrate impulses (every tick)
   2. Substrate integration (every 5 ticks = 0.25s):
      - Capture epoch boundary (freeze inputs)
      - Compute spatial stencils from frozen neighbor states
      - Compute all 5 derivatives simultaneously from pre-step snapshot
      - Euler step: X_next = clamp(X + dX × dt)
      - Update derived observables
   3. Interpretation & actuators (on committed epoch)
   ```

2. **The double-buffer step**: At the moment the threshold is checked, the substrate uses the state from the **beginning** of the current epoch (pre-step). The harvest impulse applied during the epoch does not yet affect the threshold check. The impulse's effect is only visible after the Euler step is applied.

3. **Result**: After 5 harvests, the cumulative A is 0.021409 (post-step), but each threshold check during those 5 harvests evaluated the pre-step A, which was still below 0.02. Only after the 6th harvest does the pre-step A exceed 0.02, and M formation occurs.

### Mathematical Derivation of the Discrepancy

Let Aₙ be the pre-step A value before harvest n, and Aₙ' be the post-step A value after harvest n.

The update follows: Aₙ' = clamp(Aₙ + dA × dt + external_input), where external_input += 0.042 per HARVEST.

The pre-step value for harvest n+1 is Aₙ₊₁ = Aₙ' − dissipation × dt (approximately, depending on the exact integration).

After 5 harvests without dissipation between them (or with the specific dissipation present):
- Pre-step A before harvest 5: 0.017250
- Post-step A after harvest 5: 0.021409
- The difference (0.021409 − 0.017250 = 0.004159) is the net A increase from the 5th harvest's impulse minus dissipation.

Since 0.017250 < 0.02 < 0.021409, the threshold is crossed post-step but not pre-step.

After harvest 6:
- Pre-step A before harvest 6: 0.021409 > 0.02 → M formation triggers.
- M = 0.000028 (very small but non-zero).

### Implications for Memory Formation Accessibility

| Scenario | Harvests | Pre-step A before last harvest | M formation? |
|----------|----------|-------------------------------|--------------|
| Consecutive harvests only | 5 | 0.017250 < 0.02 | **Blocked** |
| Consecutive harvests only | 6 | 0.021409 > 0.02 | **Occurs** (M = 0.000028) |
| With REST steps interspersed | N/A | A decays below 0.02 between REST steps | **Blocked** (REST reduces A) |
| Learned policies | Potentially | Depends on policy | — |
| Larger impulses (diamond 0.14, ancient_debris 0.14) | Fewer needed | May cross earlier | — |

### Stage A Conclusion

**The memory-formation threshold A > 0.02 is mathematically sufficient but operating-regime dependent**.

- **Sufficiency**: If A > 0.02 is achieved, M formation will occur (given the 10s qualification + 5s ramp).
- **Inaccessibility**: With the naturally tested action sequences (consecutive HARVESTs), the double-buffer pre-step check means 5 harvests produce A = 0.021409 post-step but pre-step A = 0.017250 < 0.02, blocking M formation. Six consecutive harvests are needed.
- **The "sixth harvest trigger"**: The minimum action sequence to cross the memory-formation threshold under V0's integration semantics is 6 consecutive HARVESTs without REST steps.

**No modification to the theoretical equations is needed** to make the threshold accessible; the equations are internally consistent. The issue is that the naturally tested operating regime (scripted HARVEST/REST actions) does not produce the required action sequence (6 consecutive harvests) that would cross the threshold given the double-buffer semantics.

**Potential pathways to accessibility** (not implemented, theoretically investigable):
1. **Learned policies**: PPO agents might learn action sequences that sustain A > 0.02 for longer durations.
2. **Larger impulses**: Diamond (0.11) or ancient_debris (0.14) impulses produce larger A_spike values, potentially crossing the 0.02 threshold more readily.
3. **Extended episodes**: Longer episodes might allow cumulative substrate modification across many agent interactions, though the double-buffer check would still apply per epoch.

---

## 3. Stage A Threshold Discrepancy — Formal Summary

### The Pre-Step/Post-Step Discrepancy

| Aspect | Pre-Step Evaluation | Post-Step Observation |
|--------|-------------------|----------------------|
| When threshold is checked | At the start of each integration epoch, before applying the epoch's impulses | After the Euler step: X_next = clamp(X + dX × dt) |
| Value used | Pre-step A from the beginning of the epoch | Post-step A after the epoch's impulses are applied |
| Effect of 5 harvests | pre-step A = 0.017250 < 0.02 → M blocked | post-step A = 0.021409 > 0.02 |
| Effect of 6 harvests | pre-step A = 0.021409 > 0.02 → M forms | post-step A ≈ 0.024711 |
| Structural cause | Double-buffer semantics: all derivatives computed from pre-step snapshot | Standard Euler update visible after computation |

### The Six-Harvest Trigger

- **Minimum harvest count**: 6 consecutive HARVESTs without REST steps.
- **Trigger condition**: pre-step A before harvest 6 > 0.02 (specifically, 0.021409).
- **Result**: M formation with M = 0.000028.
- **Implication**: 5 harvests are insufficient due to the double-buffer check; 6 harvests are required.

### Operational Regime

| Action Sequence | Pre-step A before last harvest | M Formation | Memory Formed |
|----------------|-------------------------------|-------------|---------------|
| 5 × HARVEST (no REST) | 0.017250 < 0.02 | Blocked | No |
| 6 × HARVEST (no REST) | 0.021409 > 0.02 | Occurs | Yes (M = 0.000028) |
| 5 × HARVEST + 5 × REST | A decays during REST steps | Blocked | No |
| Alternating HARVEST/REST | A never accumulates above 0.02 | Blocked | No |

### Implications for Cross-Agent Influence

1. **If 6+ consecutive harvests were performed**: M would form (M = 0.000028), enabling M-dependent downstream couplings (M → recovery bonus when A < 0.01 ∧ M > 0.1 — but M = 0.000028 ≪ 0.1, so this specific coupling is still blocked; other M-dependent couplings might activate).

2. **Even with M formation**: The memory value M = 0.000028 is very small. Downstream couplings would need to be evaluated at this scale. The S→A attenuation would be $0.60 \times S$ where $S \approx organization = min(M/(1+M), D/(1+D)) ≈ min(0.000028, D/(1+D))$. If D is also elevated, S could be larger.

3. **Practical inaccessibility**: The 6-harvest sequence is unlikely in naturally occurring multi-agent scenarios. Scripted policies typically alternate HARVEST and REST. Learned policies might achieve it, but this requires moving beyond scripted actions.

### Final Stage A Determination

**The threshold discrepancy is a structural consequence of the double-buffer integration semantics**. It is not a bug or an error; it is an inherent property of the production implementation. The threshold A > 0.02 is correctly implemented; the discrepancy arises from the integration order, which evaluates thresholds on pre-step values.

The practical consequence is that **memory formation is effectively inaccessible** through the naturally tested action sequences (consecutive HARVESTs without awareness of the double-buffer check). Six consecutive harvests are the minimum requirement, and this is not a regime that arises naturally in typical multi-agent experiments.

**The six-harvest trigger is the minimum action sequence to cross the memory-formation threshold under V0's integration semantics**. Below this (5 harvests), M formation is blocked by the pre-step check. Above this (6+ harvests), M formation occurs but the memory value is very small (M = 0.000028).
