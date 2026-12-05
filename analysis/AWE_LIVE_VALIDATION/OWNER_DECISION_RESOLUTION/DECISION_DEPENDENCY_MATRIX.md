# Decision Dependency Matrix

**Date**: 2026-12-05  
**Status**: All four decisions `OWNER_APPROVED` — 2026-12-05  
**Gate**: `OWNER_DECISIONS_RATIFIED — PRE_LIVE_CAMPAIGN_APPROVAL_COMPLETE`

---

## 1. Decision interactions

### OD-01 × OD-06 (mob conditioning)

**Dependency**: WEAK.

Enabling mob conditioning adds per-tick entity iteration over loaded chunks. This increases live
MSPT relative to a conditioning-disabled baseline. The magnitude depends on entity density.

Source: `MobConditioningService.conditionChunk()` iterates all `MobEntity` instances in a 16×16
chunk area each pass. At zero entity density the cost is negligible; at high density it could be
measurable.

**Implication for OD-01**: the OD-01 threshold must be measured with `mob_conditioning_enabled`
in its final intended state for the relevant experiment. S6-B must record whether conditioning
was enabled during measurement. If the threshold is set against a disabled-conditioning baseline
and conditioning is later enabled, the threshold may not hold.

**Blocking relation**: neither decision blocks the other. Both can be approved independently.

---

### OD-01 × S-channel default

**Dependency**: NEGLIGIBLE for performance.

Enabling the ecological S contribution adds one scalar operation per integration step per chunk.
This is not a material MSPT contributor at any tested scale (O(1) per chunk, no entity
iteration, no world access).

---

### S-channel default × substrate baseline

**Dependency**: MODERATE for experiment comparability.

Enabling the ecological S pathway changes S values in regions with elevated ecological structure.
This shifts the substrate baseline against which all live experiment results are compared. Any
experiment compared against the WP1–WP7 headless corpus or the AWE-7 reference would require a
fresh baseline if the S-channel default changes.

**Implication**: the S-channel decision should be fixed before the campaign starts to stabilise
the baseline.

---

### Modal decay semantics × experiment duration

**Dependency**: INFORMATIONAL only under the recommended Option X.

Under Option X (documentation only, no code change): half-lives are unchanged. Experiment
observation windows need no adjustment.

Under Option Y (Formulation B, convert coefficients): if λ values are not correctly converted,
half-lives change by 4×. Experiment observation windows for modal state recovery would need
revision. This is why Option Y must not be implemented during the campaign.

---

## 2. Decision-dependency matrix

| Decision | Affected subsystem | Affected experiments | Required approval point | Blocks all live work? | Blocks specific experiments | Required config record |
|---|---|---|---|---|---|---|
| OD-01 — MSPT threshold (**APPROVED Option A**) | Performance measurement; S6-B verdict | S6-B | Before S6-B PASS/FAIL verdict (**approved**) | NO | S6-B PASS verdict only | MSPT statistics, measurement window, region count |
| OD-06 — Mob conditioning default (**APPROVED Option 3**) | Entity tick cost; modifier lifecycle | S5-E, S5-F (need enabled=true); S6-B (must record conditioning state) | Before S5-E/F; before S6-B if conditioning enabled during measurement (**approved**) | NO | S5-E, S5-F | `mob_conditioning_enabled` value per experiment |
| Modal decay units (**APPROVED Option X — IMPLEMENTED**) | ModalState; modal intensity consumers | S2, S3, S5-E/F (modal state involved) | Before campaign start (**completed**) | NO | None | λ values from `AspectType.defaultDecayRate` |
| S-channel default (**APPROVED Option R**) | Substrate S field; ecological actuators | Any experiment compared to historical headless baseline | Before campaign start (**approved**) | NO | Baseline comparability for all S2–S6 | `substrateEcologicalStructuralResistanceEnabled` |

---

## 3. Required approval ordering

| Approval | Required before | Rationale |
|---|---|---|
| Modal decay units (Option X) | Campaign start | Removes ambiguity at zero risk; documentation only |
| S-channel default (Option R confirmation) | Campaign start | Stabilises the baseline |
| OD-06 (keep disabled confirmation) | S5-E/F begin | Records intent; no code change needed |
| OD-01 (MSPT threshold) | S6-B PASS/FAIL verdict | Cannot be deferred past S6-B evaluation |

**S1 through S5-D can proceed without any of these four decisions being finalized.**

---

## 4. Configuration values required in every experiment record

```
mob_conditioning_enabled = <true|false>
substrateEcologicalStructuralResistanceEnabled = <true|false>
modalExtractiveDecayRate = <value or "default: 0.001">
modalCombativeDecayRate = <value or "default: 0.002">
substrateGameplayTuningEnabled = <true|false>
loaded_regions_at_measurement = <count>
```

---

## 5. Combinations that would complicate reproducibility

| Combination | Risk |
|---|---|
| S-channel enabled mid-campaign | Substrate baseline shifts; before/after comparisons invalid without fresh headless reference |
| Mob conditioning enabled during S6-B + no entity density record | MSPT not attributable to substrate vs conditioning overhead |
| OD-01 threshold set post-hoc after S6-B numbers are known | Threshold selection biased toward passing the already-known result |
| Modal decay Option Y mid-campaign | AWE-7 reference needs re-verification; historical comparisons need revision |
