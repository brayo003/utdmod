# Phase 6E — Decision Report

**Date:** 2026-12-31
**Cohort:** `phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
**Branch:** `defect-correction-baseline`
**HEAD:** `00109fa` (at reporting time)

---

## Phase statuses

### Phase 6E-A: Production-path headless integration

**`PASS`**

The 80-trial cohort executed on the production Fabric server pathway. All 80 trials completed
with verified world-state changes. The primary causal contrast is large and significant.
Two implementation defects (spawn short-circuit, receiver-invisible race) were diagnosed and
repaired before the main cohort. Pre-repair evidence is preserved separately.

### Phase 6E-B: Real Fabric server integration

**`PASS`**

All trials ran on actual disposable dedicated Fabric servers. Three entity types constructed
and spawned per trial. Role assignment, coordinator scheduling, substrate contribution,
observation publication, frozen model inference, and objective execution were all verified
through the production pathway. Durable JSONL telemetry confirmed per trial.

### Phase 6E-C: Pre-live readiness gate

**`PARTIAL`**

Server-side pathway: fully verified. Configuration isolation: verified. Restart recovery:
verified. Skeleton audit: explicit result (HOLD — correct compatibility behaviour). All eight
conditions and all ten seeds: verified.

Partial because client-side protocol steps (player setup, window focus, screenshots, fresh-world
biome baseline, client-close resume) require a Minecraft client and were not tested in Phase 6E.
These are protocol verification steps, not implementation defects. No blocking implementation
issue remains.

---

## Overall status

**`PARTIAL`**

`PRE_LIVE_READY` requires all three phases to pass. Phase 6E-C is PARTIAL due to untested
client-side protocol, not due to any server-side defect. The server-side Task D pathway is
ready for the live campaign.

---

## Causal results

| Statistic | Value |
|-----------|-------|
| Primary contrast | B_SHARED − D_RELAY_WRONG |
| n seeds | 10 |
| Mean diff joint_success | 0.800 |
| SE | 0.133 |
| t (df=9) | 6.000 |
| 95% CI joint_success | [0.498, 1.102] |
| Mean diff collective_reward | 2.000 |
| 95% CI collective_reward | [1.246, 2.754] |
| Cohen's d | 1.897 |
| All 7 secondary contrasts | t > 2.262 (all significant) |

---

## Per-seed primary contrast

| Seed | Δ joint_success | Δ collective_reward |
|-----:|:---------------:|:-------------------:|
| 4101 | +1 | +2.5 |
| 4102 | +1 | +2.5 |
| 4103 | +1 | +2.5 |
| 4104 | +1 | +2.5 |
| 4105 |  0 |  0.0 (degenerate) |
| 4106 | +1 | +2.5 |
| 4107 | +1 | +2.5 |
| 4108 |  0 |  0.0 (chance agreement) |
| 4109 | +1 | +2.5 |
| 4110 | +1 | +2.5 |

---

## Defects found and resolved during Phase 6E

| Defect | Classification | Resolution |
|--------|---------------|-----------|
| `world.spawnEntity` short-circuit | Production runtime defect | Fixed before cohort: three independent spawn calls |
| Receiver-invisible race condition | Production runtime defect | Fixed before cohort: UUID readiness gate |
| `TaskDTelemetry` Gson static-init crash on restart | Production restart defect | Fixed before cohort: Gson field moved before singleton field; regression check added |

---

## Skeleton controller result

The Stage 5E historical policy (`stage5e_A_seed2000_B_receiver_two_head_v1`) correctly returned
HOLD through the schema compatibility gate. Zero skeleton actions were dispatched. This is the
correct compatibility behaviour.

The skeleton controller is operationally registered and can construct observations. No compatible
combat policy was tested; demonstrating learned skeleton combat requires a separately trained
compatible policy and a separate evaluation outside the scope of Phase 6E.

---

## Git state

| Item | Value |
|------|-------|
| Branch | `defect-correction-baseline` |
| HEAD (reporting) | `00109fa` |
| Starting commit (Phase 6E) | `a1c3875` |
| Remote | `git@github.com:brayo003/utdmod.git` |

---

## Report inventory

| Report | Status |
|--------|--------|
| `PHASE6E_BASELINE_AND_SOURCE_AUDIT.md` | Complete |
| `PHASE6E_PRODUCTION_PATH_ARCHITECTURE.md` | Updated — causally validated |
| `PHASE6E_HEADLESS_INTEGRATION_REPORT.md` | Updated — PASS |
| `PHASE6E_HEADLESS_CAUSAL_EVALUATION.md` | Updated — full cohort statistics |
| `PHASE6E_SEED_LEVEL_RESULTS.md` | Updated — all 80 trials |
| `PHASE6E_FABRIC_SERVER_SETUP_REPORT.md` | Updated — 80-trial evidence |
| `PHASE6E_ENTITY_RUNTIME_REPORT.md` | Updated — PASS |
| `PHASE6E_SCHEDULER_AND_LIFECYCLE_REPORT.md` | Updated — PASS |
| `PHASE6E_SUBSTRATE_OBSERVATION_REPORT.md` | Updated — PASS |
| `PHASE6E_OBJECTIVE_EXECUTION_REPORT.md` | Updated — PASS |
| `PHASE6E_TELEMETRY_AND_RECOVERY_REPORT.md` | Updated — PASS |
| `PHASE6E_SKELETON_INTEGRATION_REPORT.md` | Updated — HOLD (correct) |
| `PHASE6E_CONFIGURATION_ISOLATION_REPORT.md` | Updated — verified |
| `PHASE6E_EXPERIMENTAL_COVERAGE_REPORT.md` | Updated — all 8 conditions verified |
| `PHASE6E_GAMEPLAY_PROTOCOL_REPORT.md` | Updated — server-side verified |
| `PHASE6E_LIVE_READINESS_REPORT.md` | Updated — PARTIAL |
| `PHASE6E_DECISION_REPORT.md` | This document |

---

## Outstanding before live campaign authorization

1. Client-side protocol verification (player setup, window focus, screenshots, biome baseline,
   client-close resume) — requires Minecraft client session.
2. Persistent-world substrate baseline — recommended to establish pre-campaign field state before
   the live experiment begins.

---

## Final statement

**The live experimental campaign was not started.**

No Minecraft client was launched during Phase 6E. The existing experimental world and normal
Minecraft instance were not accessed or modified. The disposable test server used an entirely
separate directory and world.

The server-side Task D causal pathway is verified. The primary contrast B_SHARED − D_RELAY_WRONG
is significant (t=6.000, d=1.897) across the 10-seed cohort on real Fabric infrastructure.
The system is ready for the server-side component of the live campaign, pending client-side
protocol verification.
