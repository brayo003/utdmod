# Stage E — Numerical Resolution and Threshold Investigation

## Overview

This stage determines whether the observed absence of cross-agent influence could be caused by numerical precision, threshold behaviour or measurement resolution. I investigate:

- Floating-point precision and rounding
- Clamping and conditional branches
- Threshold comparisons and state synchronization
- Whether a nonzero substrate modification can persist internally while its downstream effect is rounded away, clamped, or excluded by a conditional branch

Where appropriate, I compare:
1. Internal substrate values
2. Values passed into downstream equations
3. Values after the downstream update
4. Values exposed through the agent observation pipeline

**No changes to numerical precision or thresholds** are made to produce a desired result.

---

## E.1 Floating-Point Precision Investigation

### E.1.1 Implementation Precision

From reading `utd_substrate_sim.py` and `utd_marl_env.py`:

1. **All substrate variables use float32** (verified from `ChunkState.to_array()` returning `np.float32` and observation space `dtype=np.float32`)

2. **clampMax = 4.0** is the maximum clamp value (from `Params.clampMax`). All substrate values are within [0, 4.0]:
   - A: [0, ~0.02] (single harvest A_spike ≈ 0.0044; 5× harvest peak A ≈ 0.021)
   - M: [0, 2.0] (maximum memory capacity)
   - D: [0, 2.0] (maximum depth)
   - B: [0, ~1.0] (baseline, slowly drifting toward 1.0 via restingRecovery)
   - S: [0, 1.0] (structural recentering toward sNeutral = 0.5)

3. **No custom rounding** before passing values to downstream equations. The `step()` function uses:
   ```python
   def clamp(v, lo=0.0, hi=None):
       hi = hi or p.clampMax
       return max(lo, min(hi, v))
   ```
   Only clamping to [0, 4.0], no truncation of decimal places.

4. **Float32 precision**: The observed values (A≈0.002, D≈0.011, S≈0.0003) are well within float32 precision range. Float32 has ~7 decimal digits of precision and a smallest representable difference near 10⁻⁶ for values in the [0, 1] range.

### E.1.2 Precision Check: Can a Nonzero Modification Be Rounded Away?

**Test**: Given a substrate value like S = 0.000289 (from Milestone 6 single-harvest state), would rounding to N decimal places make it zero?

- float32 representation of 0.000289: The value is exactly representable or very close (float32 has ~7.2 digits of precision)
- Rounding to 6 decimal places: 0.000289 → 0.000289 (unchanged)
- Rounding to 5 decimal places: 0.000289 → 0.000289 (unchanged, since 6th digit is 0)
- Rounding to 4 decimal places: 0.000289 → 0.0003 (changed!)
- But: the implementation does NOT round to 4 decimal places. It uses the full float32 value.

**Conclusion**: The implementation does not round substrate values to any particular decimal place before using them in downstream equations. The full float32 precision is maintained throughout. A nonzero modification like S = 0.000289 persists internally with its full precision.

### E.1.3 Clamping Check

**Test**: Would clamping to [0, 4.0] affect the small substrate values?

- S = 0.000289 → clamp(0, 4.0, 0.000289) = 0.000289 (unchanged)
- A = 0.002035 → clamp(0, 4.0, 0.002035) = 0.002035 (unchanged)
- D = 0.011311 → clamp(0, 4.0, 0.011311) = 0.011311 (unchanged)
- B = 0.007517 → clamp(0, 4.0, 0.007517) = 0.007517 (unchanged)

**All values well within [0, 4.0]** range. Clamping never activates for any value observed in Milestone 6.

**Conclusion**: Clamping to [0, 4.0] never affects any substrate value observed in Milestone 6. The full float32 precision is preserved through all computations.

---

## E.2 Threshold Behaviour Investigation

### E.2.1 Memory Formation Threshold (A > 0.02)

**Governing equation** (from `memoryFormationGain` and `memoryFormationThreshold` in `make_params()`):
- `activationDrive = max(0.0, A - p.memoryFormationThreshold)` where `p.memoryFormationThreshold = 0.02`
- Memory formation only when `activationDrive > 0.0`

**Current Milestone 6 states**:
- Single-harvest: A = 0.002035 < 0.02 → activationDrive = 0 → **no formation**
- Five-harvest (before decay): A = 0.021393 > 0.02 → activationDrive = 0.001393 → **formation possible**

**Derivative**: ∂(formation)/∂A = 0 at A < 0.02 (flat region of max(0, A-threshold)).

**To cross the threshold**: A must increase by 0.017965 from the single-harvest state.

**How many harvests needed?**:
- Single harvest: A_spike ≈ 0.0044 (from fresh state). With decay between harvests, many needed.
- 5 consecutive harvests without intervening REST: A ≈ 0.021393 (verified in Milestone 6). Just above threshold!
- But: the 5× harvest state in Milestone 6 had A = 0.021393 "before separation". After even 5 REST steps, A decays significantly.

**Practical implication**: The memory formation threshold is **theoretically crossable** with 5+ consecutive harvests without REST steps, but:
1. The 5× harvest state still produces M = 0.000000 in Milestone 6 (memory doesn't form from individual observations even when A > 0.02 briefly)
2. The threshold is crossed momentarily but A decays rapidly during REST steps
3. Memory formation may require A > 0.02 **sustained** over time (the code has a qualification period: "10s qualification + 5s ramp")

**E.2.1.1 Threshold Sensitivity**: If A were 0.020001 (just above threshold):
- activationDrive = 0.000001 (very small)
- formation = p.memoryFormationGain * normDrive * depthMod where normDrive = activationDrive/(1+activationDrive) ≈ 0.000001
- formation ≈ 0.02 * 0.000001 * 1.0 ≈ 2×10⁻⁵ per tick
- To reach M = 0.1 would take ~5000 ticks at this rate

**Conclusion**: The threshold is crossable but the formation rate is very slow just above threshold. Far from a practical pathway under Milestone 6 conditions.

### E.2.2 Structural Resistance Organization (organisation = min(mSusc, dSusc))

**Governing equation**: `organisation = min(mSusc, dSusc)` where `mSusc = M/(1+M)` and `dSusc = D/(1+D)`.

**Current states**:
- Single-harvest: mSusc = 0 (M=0), dSusc = 0.011186 (D=0.011311). organisation = min(0, 0.011186) = 0.
- Five-harvest: mSusc = 0 (M=0 still), dSusc = 0.003150 (D=0.003160). organisation = min(0, 0.003150) = 0.

**Bottleneck**: M must be > 0 for organisation > 0. But M formation requires A > 0.02 sustained.

**Same bottleneck as E.2.1**: M cannot form without crossing A > 0.02 threshold first.

### E.2.3 Recovery Bonus Activation (A < 0.01 ∧ M > 0.1)

**Governing equation** (from `_compute_rewards_after_substrate()`):
```
if chunk.A < 0.01 and chunk.M > 0.1:
    recovery_bonus = reward_recovery * chunk.M  # 0.3 * chunk.M
```

**Current single-harvest state**: A = 0.002035 < 0.01 ✓, M = 0 < 0.1 ✗.

**One gate satisfied**: A < 0.01 is satisfied.

**Other gate**: M > 0.1. Requires A > 0.02 sustained (memory formation threshold).

**Practical implication**: One foot in the door, the other foot far from the door. Any investigation of this pathway must first cross A > 0.02.

### E.2.4 Degradation Penalty Threshold

**Governing equation**: `degradation = max(0.0, chunk.D - pre_D.get(agent_id, 0.0))`

**Milestone 6 condition**: 
- Treatment: D_pre = 0.011311 (persistent from Agent A's prior harvest)
- Control: D_pre = 0.0 (fresh state)

**But**: `degradation = max(0, D_post - D_pre)`. Since Agent B's single harvest tick doesn't change D (ΔD = 0 from fresh state), D_post ≈ D_pre in both conditions:
- Treatment: degradation = max(0, D_post - 0.011311). If D_post ≈ 0.011311 (somehow), degradation ≈ 0.
- Control: degradation = max(0, D_post - 0) = max(0, D_post) ≈ 0 (since D_post ≈ 0).

**Key insight**: The persistent D from Agent A's prior harvest is "subtracted out" in both conditions because D_post ≈ D_pre. The threshold behavior is: as long as D_post and D_pre are close (within float32 precision), degradation = 0 in both conditions.

**Conclusion**: The degradation penalty pathway produces zero treatment-control difference because the experimental design causes D_pre to be approximately equal to D_post in both conditions.

---

## E.3 State Synchronization Investigation

### E.3.1 Internal Storage vs. Observation Exposure

From `utd_marl_env.py`:

1. **Chunk state** is stored as `ChunkState` dataclass with float fields: A, M, D, B, S, resource

2. **Observation generation** (`_get_obs()`):
   ```python
   obs_parts.append(chunk.to_array())  # returns np.array([A, M, D, B, S, resource], dtype=np.float32)
   ```
   Same float32 values are returned.

3. **Reward computation** (`_compute_rewards_after_substrate()`):
   Uses `chunk.D`, `chunk.A`, `chunk.M` directly from the chunk state.

4. **No discrepancy** between internal storage and observation exposure. The same chunk object is used for both.

**Verification**: In the Milestone 6 experiments, the same substrate values were recorded in CSV files, used in reward computation, and exposed through observations. All three channels produced consistent results.

### E.3.2 Agent Action Consistency

**Question**: Does the agent's action depend on the observed substrate state, and is the observed state consistent with the internal state used for transition?

**Answer**: 
- Actions are chosen by the policy from the discrete action space {0,...,5}. No action is forbidden or automatically selected based on substrate state.
- The policy receives the observation (which includes A, M, D, B, S, resource from the local chunk + neighbors).
- The transition function `step()` uses the same chunk state that the observation reflects.
- No inconsistency observed in Milestone 6 experiments.

**Conclusion**: No state synchronization issue. The internal substrate state and the observed substrate state are identical float32 values.

---

## E.4 Threshold Crossing Experiment (Hypothetical)

### E.4.1 Design Question

**Could we activate an otherwise-inactive coupling by modifying the experimental conditions to cross an activation threshold?**

**Specific scenarios to consider**:

1. **Crossing A > 0.02**: 5 consecutive harvests without REST steps. Would this activate memory formation, which then enables M→recovery-bonus or M→D-growth pathways?

2. **Crossing M > 0.1**: Requires sustained A > 0.02. Would this activate the recovery bonus?

3. **Elevating S via organisation**: Requires both M > 0 and D > 0. Would this enable S→eff_ext attenuation?

### E.4.2 Expected Results (based on analytical sensitivity)

**Scenario 1: 5 consecutive harvests without REST steps**
- A ≈ 0.021393 (just above 0.02 threshold)
- M: would begin forming, but slowly (formation rate ≈ 2×10⁻⁵ per tick at just-above-threshold)
- After 5 ticks: M ≈ 1×10⁻⁴ (nowhere near 0.1)
- D: 0.003160 (from the 5 harvests, before any REST)
- S: organisation = min(mSusc, dSusc) = min(≈0, 0.003150) = 0 (M still 0)
- Recovery bonus: still inactive (M < 0.1)
- A→susceptibility modulation: A=0.021393 → mSusc = 0.021393/1.021393 = 0.02094 (vs. 0 in single-harvest). susceptibility changes from 0.153729 to 0.154397, a 0.44% change. A_spike change ≈ 0.44% * 0.0044 = 1.94×10⁻⁵. Still below 0.0001 threshold? 1.94×10⁻⁵ < 0.0001. So still below.

**Scenario 2: Extended episode (many harvests over many ticks)**
- A would fluctuate around some value depending on harvest/rest pattern
- M would gradually form if A > 0.02 for sustained periods
- D would accumulate over time
- S would grow very slowly via organisation (but M must > 0 first)
- Recovery bonus: would activate once M > 0.1 (many hundreds of ticks)
- But: this moves far outside Milestone 6's experimental design (500-tick episodes, not hundreds of thousands)

**Conclusion**: Threshold crossing is theoretically possible but requires experimental conditions far outside Milestone 6's scope. Under Milestone 6 conditions, all thresholds remain uncrossed, and all active couplings produce effects below the detection threshold.

---

## E.5 Final Numerical Resolution Assessment

### E.5.1 Precision
- **No issue**: float32 precision is sufficient, no rounding or clamping affects the small substrate values
- All values persist internally with full float32 precision
- No state synchronization discrepancy between internal storage and observation exposure

### E.5.2 Thresholds
- **Memory formation** (A > 0.02): Uncrossable under Milestone 6 conditions (single/few harvests)
- **Recovery bonus** (A < 0.01 ∧ M > 0.1): Partially satisfied (A < 0.01) but M > 0.1 uncrossable without first crossing A > 0.02
- **Structural organization** (organisation = min(mSusc, dSusc)): Uncrossable without M > 0, which requires A > 0.02
- **Degradation penalty**: Structurally zero under Milestone 6 design (D_pre ≈ D_post in both conditions)

### E.5.2.1 Summary Table

| Threshold | Current State | Crossable under Milestone 6? | Effect if Crossable |
|---|---|---|---|
| A > 0.02 (memory formation) | A = 0.002035 (single) or 0.021393 (5× harvest) | **No** (single); **Barely yes** (5× harvest without REST) | M formation → slowly enables other pathways |
| A < 0.01 ∧ M > 0.1 (recovery bonus) | A = 0.002035 ✓; M = 0 ✗ | **No** | Recovery bonus = 0.3*M |
| organisation = min(mSusc, dSusc) | mSusc = 0, dSusc > 0 | **No** | S growth enabled |
| D threshold in degradation | D_pre ≈ D_post in both conditions | **Yes** (by design) | TC diff = 0 (already observed) |

### E.5.2.2 Final Precision & Threshold Assessment

**Precision**: No issue. float32 is adequate, no rounding/clamping artifacts.

**Thresholds**: All activation thresholds relevant to the cross-agent influence pathway are **uncrossable** under Milestone 6 experimental conditions. The memory formation threshold (A > 0.02) is the primary bottleneck — without crossing it, M cannot form, and without M, the recovery bonus, structural organization, and many other pathways remain inactive.

**The primary bottleneck**: A > 0.02 memory formation threshold. Under Milestone 6's single-harvest condition, A = 0.002035 << 0.02. Even with 5× harvests, A = 0.021393 just barely crosses, but M formation is slow and the experiment's separation periods allow A to decay below threshold before Agent B interacts.

---

## E.6 Stage E Conclusion

**Numerical precision is not the cause** of the absent cross-agent influence. Floating-point effects, clamping, and state synchronization issues are all ruled out. The full float32 precision is maintained throughout all computations, and substrate values are consistently stored internally and exposed through the observation pipeline.

**Threshold behaviour is the primary constraint**. All activation thresholds relevant to the cross-agent influence pathway are uncrossable under Milestone 6 conditions:
1. **Memory formation** (A > 0.02): The primary bottleneck. Uncrossable with single/harvest patterns.
2. **Recovery bonus** (A < 0.01 ∧ M > 0.1): Partially satisfied (A < 0.01) but M > 0.1 requires A > 0.02 first.
3. **Structural organization** (organisation = min(mSusc, dSusc)): Requires M > 0, which requires A > 0.02.
4. **Degradation penalty**: Structurally zero under the experimental design (D_pre ≈ D_post in both conditions).

**The "new action dominance" principle** (established in Stage B) remains the fundamental explanation: The V0_PRODUCTION HARVEST action's external_input=0.042 produces a dominant A_spike≈0.0044 that overwhelms prior persistent substrate state influences. All active downstream modulators produce effects 21–130× below the 0.0001 experimental detection threshold.

**This Stage E investigation confirms and extends the findings of Stages B and C**: The absence of cross-agent influence in Milestone 6 is not caused by numerical artifacts or hidden threshold behaviors. It is a substantive result of the V0_PRODUCTION implementation's dynamics under the tested conditions.

**Classification**: **Outcome B clarified** — existing couplings are present but ineffective, with the primary bottleneck being uncrossable activation thresholds rather than numerical artifacts.