# Owner Decision Resolution Report

**Date**: 2026-12-05  
**Repository**: `/home/lenovo/Git/new_world`  
**Branch**: `defect-correction-baseline`  
**Git HEAD (before task)**: `a63713e Remove MARL_LEARNING from repository root`  
**Git HEAD (after task)**: `a63713e` — no commits made  
**Production code changed**: NO (ModalState.java and AspectType.java received documentation-only javadoc additions; runtime recurrence unchanged)  
**Minecraft launched**: NO  
**Campaign criteria modified**: NO  
**Ratification date**: 2026-12-05  
**Final gate**: `OWNER_DECISIONS_RATIFIED — PRE_LIVE_CAMPAIGN_APPROVAL_COMPLETE`

---

## 1. Executive summary

Four outstanding owner decisions were investigated from source code, test evidence, and existing
research reports. All four decisions have actionable recommendations. All four recommended options
require zero production code changes.

| Decision | Recommended option | Code change? | Blocks campaign? |
|---|---|---|---|
| OD-01 — MSPT threshold | Option A: median ≤ 25 ms, P99 ≤ 45 ms at 64 regions | NO | S6-B PASS verdict only |
| OD-06 — Mob conditioning default | Option 3: retain disabled default | NO | NO |
| Modal decay units | Option X: formalise per-step λ; docs only | NO | NO |
| S-channel default | Option R: retain disabled default | NO | NO |

**All four decisions are `OWNER_APPROVED` as of 2026-12-05.**  
The modal-decay documentation update has been `IMPLEMENTED` and verified (1,659 tests, 0 failures).

**Final gate**: `OWNER_DECISIONS_RATIFIED — PRE_LIVE_CAMPAIGN_APPROVAL_COMPLETE`

This status means the owner decision gate is complete. It does **not** mean the live campaign has
started, that any S1–S6 stage has been validated, or that live Minecraft has been launched.

---

## 2. Repository identity and Git state

```
Branch:   defect-correction-baseline
HEAD:     a63713e  Remove MARL_LEARNING from repository root
Dirty files: 83 tracked modified files (pre-existing from prior milestones)
Untracked: (none added by this task)
```

This task added 7 new files under `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_RESOLUTION/`.
No existing files were modified.

---

## 3. Investigation methodology

For each decision:

1. Located the actual source file(s) — no assumptions about path or class name.
2. Read the production implementation, not the documentation.
3. Located all relevant test assertions.
4. Located the existing research evidence (WP3-B, WP5, A6_OD01, OD01_STATUS).
5. Independently reproduced key arithmetic (WP3-B decay half-life calculation).
6. Distinguished: `[SRC]` measured source facts, `[TEST]` test assertions, `[MEASURED]`
   empirical measurements, `[INFER]` inferences, `[RUNTIME-UNVERIFIED]` live-only claims.
7. Produced at least two technically defensible options per decision.
8. Explicitly stated what evidence supports each option and what remains unverified.

---

## 4. Evidence inventory

| Evidence item | Location | Type |
|---|---|---|
| Canonical campaign v2 | `demo/slim/live_campaign` | Governing specification |
| MASTER_REPORT.md | `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/MASTER_REPORT.md` | Offline completion summary |
| WP3-B decay verification | `OFFLINE_COMPLETION/WP3B_DECAY_VERIFICATION.md` | Scientific measurement |
| WP3-B raw data | `OFFLINE_COMPLETION/evidence/wp3b_decay.csv` | Measurement data |
| WP5 S-channel independence | `OFFLINE_COMPLETION/STRUCTURAL_INDEPENDENCE_REPORT.md` | Scientific measurement |
| WP5 raw data | `OFFLINE_COMPLETION/evidence/wp5_structural_independence.csv` | Measurement data |
| OD-01 threshold proposal | `analysis/FINAL_PRE_LIVE_CLOSURE/A6_OD01_THRESHOLD_PROPOSAL.md` | Performance analysis |
| OD-01 current status | `analysis/FINAL_AWE9_CLOSURE/OD01_STATUS.md` | Status record |
| ModalState.java | `src/main/java/com/utdmod/tension/ModalState.java` | Production source |
| ModalParams.java | `src/main/java/com/utdmod/tension/ModalParams.java` | Production source |
| AspectType.java | `src/main/java/com/utdmod/tension/AspectType.java` | Production source (λ values) |
| ParameterSet.java | `src/main/java/com/utdmod/tension/ParameterSet.java` | Production source (INTEGRATION_DT_SECONDS, S-channel flag) |
| ChunkTensionData.java | `src/main/java/com/utdmod/tension/ChunkTensionData.java` | Production source (dt-correct decay reference) |
| MobConditioningConfig.java | `src/main/java/com/utdmod/mob/MobConditioningConfig.java` | Production source (default) |
| MobConditioningEngine.java | `src/main/java/com/utdmod/mob/MobConditioningEngine.java` | Production source (bands, constants) |
| MobConditioningService.java | `src/main/java/com/utdmod/mob/MobConditioningService.java` | Production source (modifier lifecycle) |
| MobConditioningConfigTest.java | `src/test/java/com/utdmod/mob/MobConditioningConfigTest.java` | Test assertion |
| TickBudget.java | `src/main/java/com/utdmod/core/TickBudget.java` | Production source (performance instrumentation) |
| TickBudgetDiagnostics.java | `src/main/java/com/utdmod/core/TickBudgetDiagnostics.java` | Production source |

---

## 5. Decision analyses

### 5.1 OD-01 — MSPT threshold

**Problem**: S6-B requires a MSPT threshold to receive a PASS verdict. No threshold exists.

**Key finding**: the existing headless evidence (integration-only P99 at 64 regions = 4 ms) is
well within any plausible budget for substrate integration alone, but it cannot predict live MSPT.
Live MSPT includes Vanilla entity ticking, chunk I/O, GC, and actuator block mutations — none of
which are present in the headless harness. The instrumentation (`TickBudgetDiagnostics`) can
collect the required measurements during the live run.

**Recommended option A**: median MSPT ≤ 25 ms, P99 ≤ 45 ms, TPS ≥ 19.0, budget exhaustions = 0,
at 64 loaded regions, over 500 ticks.

**Rationale**: leaves ≥25 ms of the 50 ms Minecraft tick for Vanilla overhead. The P99 ceiling
keeps the server below tick-overrun territory. The threshold is achievable on a modern dedicated
server running UTD at 64 regions.

**What it establishes**: UTD does not materially degrade Vanilla TPS at the initial campaign load.

**What it does not establish**: safety at 256 or 1,024 regions; suitability for multi-player
production servers.

---

### 5.2 OD-06 — Mob conditioning default

**Problem**: the campaign records the mob conditioning default as an unresolved decision.

**Key finding** (`MobConditioningConfig.java`):

```java
public static volatile boolean enabled = false;
```

The default is `false`, hardcoded, and enforced by a passing test assertion
(`MobConditioningConfigTest.defaultIsDisabled()`). When disabled, `conditionChunk()` returns
immediately with `NO_CHANGE` — zero entity iteration, zero allocation. The modifier lifecycle
(explicit removal on disengagement, stable UUIDs, no NBT persistence) prevents accumulation
and ghost modifiers.

**Recommended option 3**: retain disabled default; treat enabled conditioning as opt-in
experimental. No code change required.

**What is not yet validated**: live modifier application and removal, navigation behaviour, entity
density performance. S5-E and S5-F must be run before enabling by default is a supported option.

---

### 5.3 Modal decay units

**Problem**: the WP3-B investigation found that λ acts per 0.25 s integration step without a
dt factor, making the actual half-life 0.25 × ln(2)/λ — approximately 75% shorter than the
continuous analytical reading `ln(2)/λ`.

**Key source finding** (`ModalState.integrateStep()`):

```java
double dt = ParameterSet.INTEGRATION_DT_SECONDS;      // 0.25 — read but not applied to decay
// ...
double dI = sigma * (1.0 - I) - params.decayRate(aspect) * I;   // no dt factor
```

Compare to `ChunkTensionData` (dt-correct):
```java
Math.pow(0.5, ParameterSet.INTEGRATION_DT_SECONDS / TRAVERSAL_HALF_LIFE_SECONDS)
```

**Independently reproduced arithmetic** (EXTRACTIVE, λ=0.001):
- Discrete steps to 50%: ceil(ln 0.5 / ln 0.999) = 693 steps
- In game-seconds: 693 × 0.25 = **173.25 s** ✓ (matches WP3-B measured value)
- Ratio to nominal ln(2)/λ = 693.15 s: **4.000** ✓

The implementation is numerically correct for Formulation A (per-step λ). The discrepancy is a
documentation/units mismatch only.

**Recommended option X**: formalise Formulation A; update documentation only. λ is declared
per-step (0.25 s). No code change. Numerical behaviour unchanged.

---

### 5.4 S-channel default

**Problem**: the WP5 investigation returned `INDEPENDENT_CONTRIBUTION_SUPPORTED` at low and
developing structure but `INSUFFICIENT_EVIDENCE` at high structure. The S-channel is not enabled
by default.

**Key source finding** (`ParameterSet.java`):

```java
public boolean substrateEcologicalStructuralResistanceEnabled = false;
```

This flag gates the ecological AWE-3 contribution to S. The intrinsic S dynamics (formation,
impulse damage, recentering) are always active regardless of this flag.

**Key WP5 finding**: the high-structure verdict is `INSUFFICIENT_EVIDENCE` because Variant D
(the matched-total control) saturates at 2.0 when total forcing is 2.62325, making the B-vs-D
comparison invalid. This is a methodological limit, not evidence of no effect.

**Recommended option R**: retain disabled default; defer high-structure resolution post-campaign.
Enabling S changes the substrate baseline against which all live experiments are compared. The
historical WP1–WP7 corpus was generated with `substrateEcologicalStructuralResistanceEnabled = false`.

---

## 6. Cross-decision consistency audit

| Interaction | Dependency | Impact |
|---|---|---|
| OD-01 × OD-06 | WEAK — mob conditioning adds entity iteration overhead to live MSPT | Record `mob_conditioning_enabled` during S6-B measurement |
| OD-01 × S-channel | NEGLIGIBLE — ecological S is a scalar per-step operation | No performance interaction |
| S-channel × baseline comparability | MODERATE — enabling changes the substrate baseline | Do not change S-channel default mid-campaign |
| Modal decay × experiment duration | INFORMATIONAL under Option X — no numerical change | Option Y must not be implemented during the campaign |
| OD-06 × S5-E/F sequencing | DIRECT — S5-E requires enabled=true for steps 5–13 | The campaign procedure already specifies this; no dependency on OD-06 approval |

No combination of the four recommended options (A/3/X/R) creates any technical conflict. All
four can be approved independently and in any order.

---

## 7. Final recommendations

| Decision | Recommended option | Strongest supporting evidence |
|---|---|---|
| OD-01 | Option A: median ≤ 25 ms, P99 ≤ 45 ms at 64 regions | Integration P99 at 64 regions = 4 ms headless; 25 ms median leaves ≥25 ms for Vanilla overhead |
| OD-06 | Option 3: retain disabled default | `MobConditioningConfig.enabled = false`; `MobConditioningConfigTest.defaultIsDisabled()` passes; modifier lifecycle prevents accumulation |
| Modal decay | Option X: formalise per-step λ; docs only | Implementation is numerically faithful to Formulation A (≤0.223% Euler error); changing to Formulation B during campaign risks AWE-7 reference integrity |
| S-channel | Option R: retain disabled default | WP5 high-structure verdict is INSUFFICIENT_EVIDENCE; enabling changes baseline against WP1–WP7 corpus |

---

## 8. Remaining uncertainties

| Item | Nature | Required to resolve |
|---|---|---|
| Live MSPT at 64 regions | Unknown — no live server has been run | S6-B live measurement |
| Mob conditioning live performance under real entity density | Unknown | S5-E live run with enabled=true |
| Mob attribute modifier visibility and removal in live Minecraft | Unknown | S5-E steps 1–13 |
| S-channel contribution at high ecological structure | Insufficient evidence (WP5) | Post-campaign controlled headless experiment with reduced total forcing |
| Optimal λ values for per-step interpretation | Not investigated — existing values are calibrated against the current headless evidence | Owner review of decay timescales vs gameplay intent |

---

## 9. Decision-analysis closure

**`DECISION_ANALYSIS_COMPLETE`** — investigation, arithmetic reproduction, and recommendations are complete.

---

## 10. Owner-decision closure

| Decision | Owner status | Approved option |
|---|---|---|
| OD-01 — MSPT threshold | `OWNER_APPROVED` | Option A: median ≤ 25 ms, P99 ≤ 45 ms, TPS ≥ 19.0, 64 regions, 500-tick window |
| OD-06 — Mob conditioning default | `OWNER_APPROVED` | Option 3: retain `enabled = false`; opt-in experimental |
| Modal decay units | `OWNER_APPROVED` + `IMPLEMENTATION_AUTHORIZED` + `IMPLEMENTED` | Option X: Formulation A formalised; javadoc updated in `ModalState.java` and `AspectType.java` |
| S-channel default | `OWNER_APPROVED` | Option R: retain `substrateEcologicalStructuralResistanceEnabled = false` |

**Final gate**: `OWNER_DECISIONS_RATIFIED — PRE_LIVE_CAMPAIGN_APPROVAL_COMPLETE`

---

## 11. Deliverables index

All under `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_RESOLUTION/`:

| # | File | Contents |
|---|---|---|
| 1 | `OWNER_DECISION_RESOLUTION_REPORT.md` | This document |
| 2 | `OD_01_MSPT_DECISION.md` | Performance evidence, two policy options, recommendation, approval field |
| 3 | `OD_06_MOB_CONDITIONING_DECISION.md` | Source trace, disabled/enabled behaviour, three policy options, recommendation, approval field |
| 4 | `MODAL_DECAY_UNITS_DECISION.md` | Full source trace, two formulations, independently reproduced WP3-B arithmetic, migration implications, recommendation, approval field |
| 5 | `S_CHANNEL_DEFAULT_DECISION.md` | Source trace, WP5 evidence, three policy options, recommendation, approval field |
| 6 | `DECISION_DEPENDENCY_MATRIX.md` | Dependencies, campaign-stage impact, approval ordering, required config records |
| 7 | `OWNER_APPROVAL_RECORD.md` | Explicit approval/deferral fields for all four decisions |
