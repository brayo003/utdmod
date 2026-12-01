# AWE-2.5 Disturbance Model

**Implementation:** `SuccessionProcess.applyDisturbance(...)` and the disturbance branch of
`SuccessionProcess.step(...)`
**Evidence:** `analysis/AWE25_VALIDATION/experiments.csv` (S3, S7), `audits.csv` (B, D)
**Verdict:** engineering **PASS**; live gameplay / block effects **NOT EXERCISED**

---

## 1. Purpose and scope

AWE-2.5 needs a mathematically defined disturbance interface so that secondary succession can be
tested without inventing block mutations or a second ecology engine. The interface changes only
ecological state:

- cover fractions `P, G, Hs, V`;
- litter `L`;
- nutrient availability `N` (only through the existing overflow rule);
- soil maturity `S` in `SuccessionState`;
- the existing `SuccessionState` progression fields continue to be driven by `SuccessionModel`.

It does **not**:

- place, break or replace blocks;
- write to `FieldDerivative` or the substrate;
- call an actuator;
- reset the site;
- run on its own scheduler;
- consume random numbers;
- depend on player presence.

This is the interface AWE-3/AWE-5 would later translate into substrate or block effects; AWE-2.5
stops at state.

## 2. Input

`D ≥ 0` is a normalized disturbance energy per call. In production it is the already-interpreted
local/neighbour disturbance used by the existing succession ladder
(`RegionEcologyManager`: `local.localDisturbance() + SpatialEcology.neighbourDisturbance(...)`).

The same `D` is consumed once by `SuccessionProcess.step` for cover/soil and once by
`SuccessionModel.update` for the progression ladder. The two write different state, so the event is
not double-counted as the same variable. A zero `D` is a strict no-op for cover and soil.

## 3. Equations

Given energy `D`:

\[
\text{severity} = 1 - e^{-0.90D}
\]

Per class, with vulnerabilities `v_P=0.55`, `v_G=0.70`, `v_Hs=0.85`, `v_V=0.95`:

\[
\text{removed}_i = \text{cover}_i \cdot \text{severity} \cdot v_i
\]

\[
\text{cover}_i' = \text{cover}_i - \text{removed}_i
\]

Removed cover is deposited into litter 1:1:

\[
L_{\text{raw}} = L + \sum_i \text{removed}_i
\]

The AWE-2 overflow rule is reused unchanged:

\[
\text{overflow} = \max(0, L_{\text{raw}} - 1)
\]

\[
L' = \min(1, L_{\text{raw}}), \qquad N' = \operatorname{clamp01}(N + 0.50\,\text{overflow})
\]

Soil loses memory exponentially with severity:

\[
S' = S\,e^{-0.80D}
\]

Complexity is recomputed from the surviving cover:

\[
C' = \operatorname{clamp01}(0.50V' + 0.30H_s' + 0.20G')
\]

The pulse is applied **once per `step` call**, before the bounded substep loop. Establishment,
competition and soil formation then proceed on the post-disturbance state.

## 4. Properties

1. **Monotone in severity.** Removed cover and soil loss are strictly increasing in `D`; retained
   litter is strictly increasing in `D` (S7).
2. **Cover-to-litter conservation.** The cover removed equals the litter added before overflow
   (`disturbance_litter_residual = 0.0`, audit D).
3. **Bounded.** Survivors stay in `[0,1]`; the partition is preserved; `S` stays in `[0,1]`.
4. **No automatic reset.** `S` is reduced but never zeroed by a finite pulse. A disturbed developed
   site remains secondary.
5. **No recovery timer.** Recovery depends on the surviving state and the environment. A hostile
   context can keep the site suppressed indefinitely.
6. **Class-selective.** Trees are the most vulnerable (`0.95`), pioneers the least (`0.55`). This is
   a monotone ecological assumption, not a stage order.
7. **Deterministic.** No random term; identical inputs produce identical outputs (S9).

## 5. Severity sweep (S7)

Initial state: `P=0.05`, `G=0.40`, `Hs=0.15`, `V=0.20`, `N=0.35`, `L=0.30`, `S=0.70`;
context `fertile`; recovery target `cover ≥ 0.80`.

| `D` | Removed | Litter after | Soil after | Recovery (s) |
|---:|---:|---:|---:|---:|
| 0.10 | 0.0538 | 0.3538 | 0.6462 | 30 |
| 0.35 | 0.1689 | 0.4689 | 0.5290 | 68 |
| 0.70 | 0.2921 | 0.5921 | 0.3998 | 94 |
| 1.00 | 0.3709 | 0.6709 | 0.3145 | 107 |
| 2.00 | 0.5217 | 0.8217 | 0.1413 | 128 |

All three monotonicity checks pass:
`severity_removed_monotonic=1`, `severity_soil_monotonic=1`, recovery non-decreasing.

## 6. Retained resources and suppression

### Retained versus reduced litter

Same cover, nutrients and soil (`S=0.20`), same pulse `D=0.5`:

| Initial litter | Litter after | Recovery to `cover ≥ 0.80` |
|---:|---:|---:|
| 0.60 | 0.8265 | 79 s |
| 0.05 | 0.2765 | 87 s |

The high-litter site carries a larger legacy into recovery and recovers sooner. This covers both the
"retained litter" and "reduced litter" disturbance cases without giving disturbance a recovery
timer.

### Nutrient limitation

Same severe pulse (`D=1.0`) with `N=0.02`: recovery to `cover ≥ 0.80` takes **240 s** versus **107 s**
at `N=0.35`. Establishment is nutrient-gated, so retained soil cannot substitute for a missing
nutrient budget.

### Hostile context

Same `D=1.0`, then 600 s under desert: `cover=0.0126`. Recovery remains suppressed. The model does
not force vegetation back on a schedule.

### Mild versus severe

A mild pulse (`D=0.10`) removes `0.0538` cover and leaves `S=0.646`; recovery takes 30 s. A severe
pulse (`D=2.0`) removes `0.5217` cover and leaves `S=0.141`; recovery takes 128 s. The difference in
recovery is attributable to the surviving state and resources, not to a severity timer.

## 7. Primary/secondary distinction after disturbance

- **Primary** site: `S=0`, `legacy≈0`. Disturbance cannot make it secondary because there is nothing
  to retain; recovery must rebuild soil through new organic input.
- **Secondary** site: `S>0` or retained litter/cover. Disturbance reduces but does not erase this, so
  recovery starts with an advantage.

The matched comparison in S3 (123 s versus 181 s) and the identical-`E` comparison in audit B
(tree `0.708` versus `0.260` at 300 s) quantify the distinction.

## 8. What this model does not do

- It does not create Minecraft block mutations, particles, sounds or loot.
- It does not implement fire, grazing, logging or player actions as separate disturbance types.
- It does not add a disturbance scheduler or a second disturbance accumulator.
- It does not implement AWE-3 substrate coupling.
- It does not claim that a real world event maps to a particular `D`; the production value is the
  existing interpreted local/neighbour disturbance signal.

## 9. Verdict

| Criterion | Verdict |
|---|---|
| Mathematically defined disturbance interface | **PASS** |
| Mild / moderate / severe response | **PASS** (S7) |
| Vegetation loss with retained litter | **PASS** (S3, S7 high-litter case) |
| Vegetation loss with reduced litter | **PASS** (S7 low-litter case, 79 s vs 87 s) |
| High-nutrient and nutrient-limited recovery | **PASS** (S7, S6) |
| Recovery under suitable conditions | **PASS** (S3, S7) |
| Prolonged suppression under hostile conditions | **PASS** (S7) |
| Primary/secondary distinction preserved | **PASS** (S3, audit B) |
| Live block/gameplay effects | **NOT EXERCISED** |
