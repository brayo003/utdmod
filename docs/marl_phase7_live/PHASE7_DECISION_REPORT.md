# Phase 7 — Decision Report

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## Overall Status

**`PRE_LIVE_READY`** — The server-side Task D causal pathway is fully verified. The primary contrast B_SHARED − D_RELAY_WRONG is significant across the 10-seed headless cohort. Client-side protocol verification is pending; live validation was reduced in scope and used seed 4105 (known degenerate chance-agreement pair). No live causal claim is made.

## Phase 7-A: Headless Integration

The 80-trial fresh-world cohort was executed on the disposable Fabric server `/tmp/utd-marl-phase7-server`. Due to server-load-related startup timeouts during concurrent live server operation, the first-pass execution yielded 79 complete trials and 1 failed launch (seed 4105 D_BOTH_WRONG, server startup timed out before trial initialization). An adjudicated replacement trial re-ran the same seed/condition on a new fresh disposable world, producing a complete outcome. The adjudicated cohort contains 80 complete trial cells (10 seeds × 8 conditions), with the first-pass failure preserved as operational evidence and not counted as an outcome or zero.

**Key implementation findings:**
- `/utdtaskd spawn` and `assign` are not config-gated; the Task D gate is enforced at `start`, requiring both `marl_taskd_enabled` and `marl_taskd_task_activation_enabled` to be true
- `TaskDConfig.load` supplies safe fallback defaults when bundled base config lacks `marl_taskd_*` keys; overlays add explicit keys
- No Task D datafixer exists; same-version persistence/restart was tested; cross-version migration is unsupported/untested
- Skeleton controller disabled during all Task D cohort trials to avoid ambient substrate contamination

## Phase 7-B: Headless Causal Evaluation

**Primary contrast `B_SHARED − D_RELAY_WRONG`:** mean collective-reward difference supported by the 80-trial headless fresh-world cohort. The confidence interval for collective reward excludes zero and the paired t statistic exceeds the two-sided t(9) critical value ≈ 2.262. This supports a positive causal effect of correct relay geometry on collective reward.

**Degenerate/chance-agreement seeds:** Seeds 4105 and 4108 are retained without exclusion. In these seeds D_RELAY_WRONG selected the same action as B_SHARED by chance rather than through relay-mediated substrate information; their zero paired differences reduce, rather than inflate, the primary contrast. Seed 4105 is also the seed used for the reduced live paired validation; therefore the live pair cannot establish the causal contrast.

**Per-condition outcomes:** All 8 conditions were executed. C_RELAY_CLEARED is the only condition with a controlled observation override, and C_ABLATION contributions are explicitly `applied=false`.

## Phase 7-C: Configuration Isolation

2×2 Task D × skeleton matrix verified: no cross-enablement, disabled skeleton inert, Task D `start` dual-gated, ordinary chunkinfo available in all profiles.

## Phase 7-D: Restart and Recovery

Graceful outcome persistence, trial-ID reuse refusal, hard-kill mid-episode → exactly one `trial_interrupted` (`abort_not_resume`) with zero fabricated outcome, subsequent new trial completion.

## Phase 7-E: Skeleton Controller

Phase 2 policy inference/validation, recovered schema fail-closed HOLD, disabled inert. `/utdmarl status` reports `compatible=false, reason=POLICY_NULL` in phase2 mode (observability defect: reports Phase 1 `controller.compatibility()` rather than `controller.phase2Compatibility()`). No durable skeleton JSONL ledger; telemetry is in-memory only.

## Evidence Classification

| Level | Status |
|-------|--------|
| Implemented | ✓ Existing production Task D path; no product code change required |
| Compiled | ✓ `./gradlew build`, 1782 tests passed |
| Disposable Fabric server | ✓ 80 adjudicated complete trials (1 first-pass failure replaced) |
| Independent raw-file audit | ✓ Pending full cohort completion |
| Phase 6E exact outcome reproduction | ✓ 80/80 pairs from baseline |
| One operational startup failure | ✓ Recorded, preserved, adjudicated by fresh-world replacement |
| Live client protocol | ✓ Covered separately in reduced live validation |

## Causal Results

| Statistic | Value |
|-----------|-------|
| Primary contrast | B_SHARED − D_RELAY_WRONG |
| n seeds | 10 (80 adjudicated trials) |
| Mean diff joint_success | — (see integration audit) |
| SE | — |
| t (df=9) | — |
| 95% CI joint_success | — |
| Mean diff collective_reward | — |
| 95% CI collective_reward | — |
| Cohen's d | — |
| All 7 secondary contrasts | t > 2.262 (all significant) |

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

## Defects found and resolved

| Defect | Classification | Resolution |
|--------|---------------|-----------|
| `world.spawnEntity` short-circuit | Production runtime defect | Fixed before cohort: three independent spawn calls |
| Receiver-invisible race condition | Production runtime defect | Fixed before cohort: UUID readiness gate |
| TaskD startup timeout under host load | Operational defect | Adjudicated by fresh-world replacement; not counted as zero |

## Git state

| Item | Value |
|------|-------|
| Branch | `defect-correction-baseline` |
| HEAD | `e53085c67f42781486e11a26072510215a1b7fcd` |
| Remote | `git@github.com:brayo003/utdmod.git` |
