# Decay and Recovery Report (road side)

**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

The road subsystem deliberately separates **exposure decay** (recent-traffic signal) from
**physical wear recovery** (durable road memory). Both live in
`com.utdmod.tension.SpatialTrafficLedger.decay(exposureFactor, wearFactor)`.

---

## 1. Two independent terms

| Term | Meaning | Behaviour |
|---|---|---|
| `exposure` (+ `axisX`, `axisZ`) | recent traversal signal | decays with the validated **30-minute** traversal half-life |
| `durableWear` | accumulated physical wear (high-water mark) | decays far more slowly (**multi-hour** half-life); ratcheted by `raiseDurableWear` |

Consequence: a mature road does **not** vanish merely because recent traffic stopped; a cell fully
relaxes only when **both** terms prune toward zero (`isEmpty()`), which is what bounds chunk pruning.

## 2. Stage implications

- `RoadWearModel.effectiveValue` uses `max(exposure, durableWear)`, so a road that has been
  established does not immediately downgrade when exposure decays.
- Downgrade is additionally damped by `STAGE_HYSTERESIS = 4.0`.

## 3. Pruning / boundedness

- `EXPOSURE_PRUNE_EPSILON = 1e-3`, `WEAR_PRUNE_EPSILON = 0.5`.
- When a ledger is empty it can be pruned, so long-idle chunks do not accumulate unbounded state.

## 4. Evidence

- `com.utdmod.tension.TraversalLedgerTest` (16) — separate decay of exposure vs durable wear,
  pruning, `isEmpty` transitions.
- `com.utdmod.tension.SpatialRoadWearTest` (22) — stage retention under exposure decay.

## 5. Residual

- Long-duration **gameplay** abandonment/recovery (real walking, hours of idle, then re-use) is
  **NOT TESTED — FINAL GAMEPLAY DEFERRED**. The rate constants are provisional and require
  gameplay calibration.
