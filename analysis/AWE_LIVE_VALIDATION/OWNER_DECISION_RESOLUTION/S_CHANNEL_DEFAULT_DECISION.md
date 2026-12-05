# S-Channel Default Decision

**Date**: 2026-12-05  
**Status**: `OWNER_APPROVED` — Option R adopted 2026-12-05  
**Production code changed**: NO  
**Minecraft launched**: NO

---

## 1. Source trace — S-channel implementation and default

**S-channel flag** (`src/main/java/com/utdmod/tension/ParameterSet.java`):

```java
/**
 * Enables the optional endogenous ecological contribution to S. Disabled by default so the
 * existing calibrated S balance law remains the production behaviour. Independent of the
 * Memory/Depth ecological coupling, which is always active when a provider supplies a signal.
 */
public boolean substrateEcologicalStructuralResistanceEnabled = false;
```

Runtime parameter loading:
```java
runtimeInstance.substrateEcologicalStructuralResistanceEnabled =
    com.utdmod.config.UTDConfig.substrateEcologicalStructuralResistanceEnabled;
```

The default is `false`. This flag gates the ecological AWE-3 contribution to S. It is independent
of the intrinsic S balance law (formation via `sBuildGain`, damage via impulses and burst rate,
recentering via `sRecenterRate`), which is always active.

**Clarification**: there are two S pathways:
1. **Intrinsic S dynamics** (always active): `sBuildGain`, `sImpulseGain`, `sBurstGain`,
   `sRecenterRate` — S evolves based on substrate state without the ecological contribution.
2. **Ecological S contribution** (gated by `substrateEcologicalStructuralResistanceEnabled`):
   `gS * F_S * (1 - S)` applied via `EndogenousCoupling`. This is what WP5 tested.

The WP5 experiment toggled `substrateEcologicalStructuralResistanceEnabled`. The intrinsic S
dynamics were present in all four WP5 variants. The question WP5 asks is specifically whether
the **ecological contribution** to S provides an independent effect.

---

## 2. WP5 evidence summary

**Source**: `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/STRUCTURAL_INDEPENDENCE_REPORT.md`  
**Raw data**: `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/evidence/wp5_structural_independence.csv`

Four variants were tested at three structure levels (4,000-step pulse schedule, same initial state):

| Variant | GM | GD | GS | Ecological S enabled |
|---|---|---|---|---|
| A — baseline | 0 | 0 | 0 | false |
| B — full ecological | full | full | full | true |
| C — S alone | 0 | 0 | full | true |
| D — matched-total M/D only | redistributed | redistributed | 0 | false |

**Verdict by structure level**:

| Structure | Classification | Why |
|---|---|---|
| Low | `INDEPENDENT_CONTRIBUTION_SUPPORTED` | B ≠ D in all fields (ΔT: 0.0704 vs 0.0743). S path ≠ M/D path at same total forcing. |
| Developing | `INDEPENDENT_CONTRIBUTION_SUPPORTED` | B ≠ D in all fields (ΔT: 0.1294 vs 0.1518). Gap is larger than at low structure. |
| High | `INSUFFICIENT_EVIDENCE` | D saturates (requested total 2.62325 > two-channel capacity 2.0). B vs D is not a matched-total comparison. |

**What C proves**: S forcing alone (`GS` only) raises S by the same amount as full ecological B
(+0.0172 / +0.1391 / +0.2455 at low / developing / high). The S channel is functional and
independent of M/D — it does not duplicate M or D.

**What the high-structure result means**: the `INSUFFICIENT_EVIDENCE` verdict is a methodological
limit, not evidence of no contribution. At high structure, the control (Variant D) cannot be matched
in total forcing because M/D is saturated. The experiment cannot distinguish S's independent
contribution from the missing D forcing. This is documented explicitly in WP5.

**What WP5 does not establish**:
- Whether the ecological S contribution has observable gameplay effects (block placements, mob
  behaviour changes) at any structure level
- Whether enabling the ecological S pathway changes the substrate enough to materially affect
  ecological actuator decisions
- The optimal value of `substrateEcologicalStructuralResistanceGain` (default: `STRUCTURAL_RESISTANCE_GAIN_PER_STEP`)

---

## 3. Effects on other substrate fields

From WP5 Variant C (S alone, no M/D coupling):

| Structure | ΔM | ΔD | ΔT |
|---|---|---|---|
| Low | −0.000014 | −0.000011 | −0.000005 |
| Developing | −0.000132 | −0.000102 | −0.000049 |
| High | −0.000273 | −0.000211 | −0.000102 |

The ecological S contribution has a tiny secondary attenuation effect on M, D, and T (order
1e-5 to 1e-4). This is "the expected existing feedback: higher S slightly attenuates external
input" (WP5). It is not a confounding interaction — it is small and predictable.

No effect on Activation (A) or Baseline (B) is observed in WP5. Enabling the ecological S
pathway does not materially alter the other substrate fields.

---

## 4. Persistence and migration implications

The S state variable is persisted per chunk in `ChunkTensionData` NBT. The ecological S
contribution flag (`substrateEcologicalStructuralResistanceEnabled`) is a configuration switch
affecting the update equation, not the state representation. Enabling or disabling it does not
require an NBT migration. If enabled, S will grow from its current NBT-loaded value; if disabled,
S will continue evolving under only the intrinsic dynamics.

No persistence contract changes are required for any option.

---

## 5. Policy options

### Option P — Keep ecological S disabled by default (current)

The intrinsic S dynamics remain active. The ecological contribution to S is not applied.

**What WP5 supports**: the independent-contribution finding at low and developing structure
justifies the ecological pathway existing. It does not compel enabling it by default.

**What remains uncertain**: whether the ecological S contribution affects actuator decisions at
live gameplay structure levels; high-structure identifiability.

**Potential interactions**: none — the ecological S pathway is additive and small.

**Effect on existing experiments**: none. All historical experiments (WP1–WP7, AWE-7) were run
with `substrateEcologicalStructuralResistanceEnabled = false`.

**Whether the implementation is mature enough for default activation**: the implementation is
correct and tested; whether the tuning (gain constant) is appropriate for live gameplay is
unknown.

---

### Option Q — Enable ecological S by default

The ecological M/D and S contributions all become active. S grows faster in regions with elevated
ecological structure.

**What WP5 supports**: independent contribution at low and developing structure. Does not support
this at high structure.

**What remains uncertain**: high-structure behaviour; interaction with the existing intrinsic S
dynamics at scale; whether `substrateEcologicalStructuralResistanceGain` is well-calibrated.

**Effect on existing experiments**: historical baselines were taken with S disabled. Enabling S
by default changes the substrate baseline against which all future experiments are compared. This
makes it harder to compare against the AWE-7 reference and the WP1–WP7 corpus.

**Risk**: if the ecological S gain constant is too high, S may saturate quickly in high-structure
regions, changing ecological actuator decisions in ways not anticipated by the current parameter set.

---

### Option R — Keep disabled; resolve high-structure identifiability before deciding (recommended)

Identical to Option P operationally, but with a documented path to revisiting: once a valid
high-structure matched-total experiment is possible (requires a third forcing channel or reduced
total, which is a sanctioned model change), the full WP5 verdict can be completed. If that
experiment also returns `INDEPENDENT_CONTRIBUTION_SUPPORTED`, enabling by default becomes
well-evidenced at all structure levels.

**What WP5 supports**: this is the most defensible reading of a mixed low/developing PASS,
high INSUFFICIENT_EVIDENCE result.

**Effect on existing experiments**: none.

**What it requires**: no code change now. After the live campaign, if the owner wishes to revisit,
a targeted headless experiment can test a reduced high-structure scenario.

---

## 6. Recommendation

**Recommended**: **Option R — Keep ecological S disabled by default; defer high-structure
resolution to post-campaign.**

**Rationale**:
1. The historical baseline (all prior experiments) was taken with `substrateEcologicalStructuralResistanceEnabled = false`. Changing the default would shift the baseline against which
   live campaign results are compared, making before/after comparisons harder.
2. The WP5 high-structure verdict is `INSUFFICIENT_EVIDENCE`. Enabling a feature by default
   before its behaviour at high structure is established is premature.
3. The intrinsic S dynamics are already active and exercised. The ecological S contribution is
   an optional extension; there is no urgency to enable it.
4. If the owner wants to test the ecological S pathway in the live campaign, it can be enabled
   for a designated experiment (e.g., a separate S5-X experiment) without changing the default.

**The recommendation does not require a code change.** The current default is already `false`.

---

## 7. Owner approval

| Field | Value |
|---|---|
| **Status** | `RECOMMENDATION_READY` |
| **Current default** | `false` (`ParameterSet.substrateEcologicalStructuralResistanceEnabled`) |
| **Recommended option** | Option R — retain disabled default; defer post-campaign |
| **Alternative** | Option Q — enable by default (requires acknowledging the high-structure limitation and baseline shift) |
| **Owner decision** | ☐ APPROVE Option R (keep disabled) / ☐ APPROVE Option Q (enable by default, requires acknowledged risks) / ☐ SPECIFY ALTERNATIVE |
| **Approval date** | _(to be filled by owner)_ |
| **Implementation authorization** | No code change required for Option R. Option Q requires separate authorization to change the production default and re-run baseline experiments. |
| **Blocks** | Neither option blocks any live campaign experiment. If the owner wishes to test the ecological S pathway live, it can be enabled for a specific designated experiment without changing the default. |
| **Configuration records required** | All live experiments must record `substrateEcologicalStructuralResistanceEnabled` in their configuration section. |

---
**RATIFICATION NOTE (2026-12-05)**: Owner approved Option R. Default remains `false`. Campaign may test ecological S as a separately identified experiment only.
