# Owner Approval Record

**Date**: 2026-12-05  
**Repository**: defect-correction-baseline @ a63713e  
**Purpose**: Explicit owner decision fields for all four outstanding decisions.  
**Ratification date**: 2026-12-05  
**Ratification status**: ALL FOUR DECISIONS `OWNER_APPROVED`

This document exists to make it impossible to mistake an agent recommendation for an owner
decision. All four decisions below have been explicitly approved by the owner on 2026-12-05.
The documentation action for modal decay units has been authorized and implemented.

---

## How to use this document

1. Read the corresponding decision document for each item.
2. Fill in the "Owner decision" field with one of the listed options.
3. Sign and date the approval.
4. Authorize implementation separately — approval of a decision does not automatically authorize
   the implementation of that decision.

**Status vocabulary**:
- `INVESTIGATED` — source trace and evidence complete
- `RECOMMENDATION_READY` — recommendation produced; awaiting owner review
- `OWNER_APPROVED` — owner has explicitly approved an option
- `OWNER_REJECTED` — owner has rejected all proposed options
- `DEFERRED` — owner has explicitly deferred the decision
- `IMPLEMENTATION_AUTHORIZED` — owner has authorized the specific implementation action
- `IMPLEMENTED` — the decision has been implemented (not applicable during this task)
- `VALIDATED` — the decision has been verified in a live run (not applicable during this task)

---

---

# Decision 1: OD-01 — Live MSPT Acceptance Threshold

**Current status**: `RECOMMENDATION_READY`  
**Detail document**: `OD_01_MSPT_DECISION.md`

## Recommended option

**Option A**: median MSPT ≤ 25 ms, P99 ≤ 45 ms, TPS ≥ 19.0, budget exhaustions = 0, at 64
loaded regions, over a 500-tick measurement window, after S1-D BASELINE_MSPT is established.

PASS rule: median ≤ 25 ms AND P99 ≤ 45 ms AND TPS ≥ 19.0 AND exhaustions = 0.  
FAIL rule: median > 25 ms OR P99 > 45 ms OR TPS < 18.5 sustained.  
INCONCLUSIVE: TPS 18.5–19.0 or P99 45–50 ms.

## Alternative option

**Option B**: median ≤ 40 ms, P99 ≤ 50 ms, TPS ≥ 18.0, exhaustions ≤ 10, at 64 regions.

## Owner decision

| Field | Owner fills in |
|---|---|
| **Decision** | **APPROVED — Option A** |
| **Approval date** | 2026-12-05 |
| **Owner signature / initials** | Owner (recorded via prompt 2026-12-05) |

## Implementation authorization (separate from approval)

| Field | Owner fills in |
|---|---|
| **Implementation authorization** | **AUTHORIZED** — apply approved threshold to S6-B results |
| **Authorization date** | 2026-12-05 |

## Consequences of approval

Applying Option A: S6-B receives a PASS, FAIL, or INCONCLUSIVE verdict based on measured
live MSPT at 64 regions. The 1,024-region campaign remains blocked until a 256-region live run
is available and the owner sets a separate threshold for that scale.

## Consequences of deferral

S6-B cannot receive a PASS verdict. The campaign closes with S6-B marked INCONCLUSIVE /
OWNER_APPROVAL_PENDING. All other stages can proceed.

---

---

# Decision 2: OD-06 — Mob Conditioning Default

**Current status**: `RECOMMENDATION_READY`  
**Detail document**: `OD_06_MOB_CONDITIONING_DECISION.md`

## Recommended option

**Option 3**: retain `mob_conditioning_enabled = false` as the production default. Treat enabled
conditioning as opt-in experimental capability. No code change required. After S5-E and S5-F
pass live, the owner may revisit enabling by default.

## Alternative option

**Option 2**: enable by default — requires S5-E and S5-F to pass first, then a separate
production code change.

## Owner decision

| Field | Owner fills in |
|---|---|
| **Decision** | **APPROVED — Option 3** (retain disabled default; treat enabled conditioning as opt-in experimental) |
| **Approval date** | 2026-12-05 |
| **Owner signature / initials** | Owner (recorded via prompt 2026-12-05) |

## Implementation authorization (separate from approval)

| Field | Owner fills in |
|---|---|
| **Implementation authorization** | Option 3 requires no code change — approval sufficient. |
| **Authorization date** | 2026-12-05 |

## Consequences of approval (Option 3)

The disabled default is confirmed as intentional. S5-E runs with `enabled=false` for steps 1–4,
then `enabled=true` for steps 5–13. No production change is made. The disabled state is the
out-of-the-box experience.

## Consequences of deferral

The disabled default remains unchanged (the code is already `false`). No impact on the campaign.

---

---

# Decision 3: Modal Decay Units

**Current status**: `RECOMMENDATION_READY`  
**Detail document**: `MODAL_DECAY_UNITS_DECISION.md`

## Recommended option

**Option X**: formalise Formulation A. λ is declared to be a dimensionless per-step parameter
(0.25 s per step). Half-life = 0.25 × ln(2) / λ. Documentation updated; no production code
change. Existing numerical behaviour preserved exactly.

EXTRACTIVE half-life at λ=0.001: **173.3 s (≈ 2.9 min)**  
COMBATIVE half-life at λ=0.002: **86.7 s (≈ 1.4 min)**

## Alternative option

**Option Y**: adopt Formulation B (continuous-time λ, units s⁻¹). Requires production code
change (`- params.decayRate(aspect) * I` → `- params.decayRate(aspect) * dt * I`), coefficient
conversion (all λ values × 4), test updates, and AWE-7 re-verification. Must NOT be implemented
during the live campaign.

## Owner decision

| Field | Owner fills in |
|---|---|
| **Decision** | **APPROVED — Option X** (Formulation A; formalise per-step λ; documentation update only) |
| **Approval date** | 2026-12-05 |
| **Owner signature / initials** | Owner (recorded via prompt 2026-12-05) |

## Implementation authorization (separate from approval)

| Field | Owner fills in |
|---|---|
| **Implementation authorization** | **AUTHORIZED** — update javadoc in `ModalState.java` and `AspectType.java` |
| **Authorization date** | 2026-12-05 |
| **Implementation status** | `IMPLEMENTED` — documentation updated; runtime recurrence and all λ values unchanged; 1,659 tests pass |

## Consequences of approval (Option X)

The ambiguity is resolved by documentation. No numerical change. Historical experiments and the
AWE-7 reference remain valid.

## Consequences of deferral

The ambiguity remains. This creates no immediate risk, but any future parameter tuning of λ
may inadvertently assume the wrong units.

---

---

# Decision 4: S-Channel Default

**Current status**: `RECOMMENDATION_READY`  
**Detail document**: `S_CHANNEL_DEFAULT_DECISION.md`

## Recommended option

**Option R**: retain `substrateEcologicalStructuralResistanceEnabled = false`. The ecological S
contribution remains off by default. No code change. After the live campaign, if the owner
wishes to test ecological S, it may be enabled for a designated experiment. High-structure
identifiability is deferred.

## Alternative option

**Option Q**: enable the ecological S contribution by default. Requires acknowledging that the
historical baseline shifts and that the high-structure behaviour is not fully characterised.

## Owner decision

| Field | Owner fills in |
|---|---|
| **Decision** | **APPROVED — Option R** (retain disabled default; defer high-structure resolution post-campaign) |
| **Approval date** | 2026-12-05 |
| **Owner signature / initials** | Owner (recorded via prompt 2026-12-05) |

## Implementation authorization (separate from approval)

| Field | Owner fills in |
|---|---|
| **Implementation authorization** | Option R requires no code change — approval sufficient. |
| **Authorization date** | 2026-12-05 |

## Consequences of approval (Option R)

The disabled S-channel default is confirmed as intentional. All live experiments use the same
configuration as the WP1–WP7 headless corpus. Cross-experiment comparisons remain valid.

## Consequences of deferral

The disabled default remains unchanged. No impact on the campaign.

---

---

# Summary table

| # | Decision | Status | Code change? | Implementation status |
|---|---|---|---|---|
| OD-01 | MSPT acceptance threshold | `OWNER_APPROVED` — Option A | NO | No code change required; threshold applied to S6-B results |
| OD-06 | Mob conditioning default | `OWNER_APPROVED` — Option 3 | NO | No change needed; default is already `false` |
| Modal decay units | λ interpretation | `OWNER_APPROVED` + `IMPLEMENTATION_AUTHORIZED` | Docs only | `IMPLEMENTED` — javadoc updated in `ModalState.java` and `AspectType.java`; 1,659 tests pass |
| S-channel default | Ecological S contribution | `OWNER_APPROVED` — Option R | NO | No change needed; default is already `false` |

**All four decisions are `OWNER_APPROVED`.** The modal-decay documentation update is `IMPLEMENTED`.
No production behaviour was changed. No live Minecraft session was started.

**Final gate status**: `OWNER_DECISIONS_RATIFIED — PRE_LIVE_CAMPAIGN_APPROVAL_COMPLETE`
