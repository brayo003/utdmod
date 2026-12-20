# DECISION_B_LATENCY_PREDICATE_VERDICT

**Status:** **RESOLVED FROM DOCUMENTED DESIGN INTENT — retire the inert latency predicate (CP-8).**  
**Production change implemented:** yes (dead-code and stale-documentation removal only).  
**Runtime behavior change:** none (the removed methods had zero production call sites).

## 1. Verified facts

- `recoveryQualified(SuccessionState, long)`, `recoveryLatencyTicks(double)` and
  `disturbanceFreeTicks(SuccessionState, long)`, plus
  `RECOVERY_LATENCY_BASE_TICKS = 300`, `RECOVERY_LATENCY_TICKS_PER_PROGRESS = 250`, existed in
  `SuccessionModel` with **zero production call sites**.
- Historical trace confirmed the predicate was already inert when introduced in commit `93ae4cc`;
  it was never wired into the recovery branch.
- Production recovery is selected only when `energy == 0`, `support > 0`, `D > 0` and `q > 0`,
  where `q = clamp(1 - H/H_q, 0, 1)`. `q` is computed from the post-event `H`.
- `lastDisturbanceTick` is written in `degrade()` and persisted/copied by `SuccessionState`,
  `LocalEcologyState` and `RegionPersistentState`; it remains useful persisted metadata.

## 2. Design-archive evidence

- `DESIGN_CLOSURE_CORRECTIONS.md` item **CP-8** records the latency patch as inert and recommends
  retiring it and using `q(H)`.
- `IMPLEMENTATION_AND_VALIDATION_PLAN.md` lists the patch as "delete or fully wire"; since wiring
  is a model behavior change (it lowers the low-rate threshold and delays recovery), it is not a
  pure bug fix.
- `FINAL_DESIGN_DECISIONS.md` states recovery is gated by `q(H)` and recommends retiring the
  latency patch.
- `ECOLOGICAL_DYNAMICS_DERIVATION.md` describes the latency patch as inert.
- No owner ratification record for CP-8 was found, but no contrary requirement exists. Retiring
  dead code preserves runtime behavior and removes false assurance in comments/tests; this is the
  least invasive action supported by the design record.

Wiring the predicate would have changed behavior materially (diagnostic simulations previously
showed lower onset thresholds and delayed recovery). It was **not** wired.

## 3. Implementation

`src/main/java/com/utdmod/ecology/SuccessionModel.java`:

- Removed the latency constants and the three dead predicate methods.
- Replaced the long latency rationale comment with a short statement that recovery is gated solely
  by `q(H)` and that the retired predicate was never wired (CP-8).
- Preserved `q(H)` recovery logic, `H` recurrence, all rates and thresholds.
- Preserved `lastDisturbanceTick` field/API and its persistence in `SuccessionState` and
  `LocalEcologyState`.

Tests:

- `SuccessionModelTest`: recovery tests now assert recovery timing arises solely from `H` decaying
  below `H_Q`; removed stale latency-gate comments/constants references.
- `LocalEcologyStateDisturbanceTickTest`: updated javadoc to describe `lastDisturbanceTick` as
  persisted disturbance-recency metadata rather than a driver of `recoveryQualified`.
- New `DecisionClosureSuccessionTest`: confirms recovery occurs once `H < H_Q` with no latency
  delay, and that isolated/repeated/sustained regimes recover as expected.

## 4. Why not wire or retain as debt

- **Wire (B2):** would be a deliberate model change; requires updated low-rate/recovery acceptance,
  `lastDisturbanceTick` lifecycle/persistence tests and a controlled live campaign. The design
  archive does not require wiring and explicitly recommends retirement.
- **Retain as debt (B3):** leaves misleading comments/tests implying an active gate that does not
  exist. No evidence favors keeping obsolete code over the documented CP-8 retirement.
