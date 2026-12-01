# Campaign readiness report — UTD live Minecraft validation

**Date:** 2026-11-29 (UTC)
**Scope:** consolidation and readiness audit of Campaign v2 + amendments A–L
**Live execution during this audit:** none
**Campaign completion claimed:** no

---

## 1. Verdict

**The campaign is not complete and is not ready to be declared complete.**
It is, however, ready to resume with a much smaller and better-defined remaining scope.

The blocking item is unchanged: **the full S3-B gate is outstanding.** The semantic recovery
defect is fixed and was confirmed live in RERUN4, but RERUN4 was a preserved-state rerun without an
independent control and its first ground restoration was 168 ticks outside the literal 2,000-tick
bound. S3-B therefore remains not-PASS.

Everything after S3-B is genuinely unexercised. The audit found **no evidence that any of those
stages is blocked by a known production defect**, with four exceptions listed in §4. The dominant
remaining category is `RUNTIME_REQUIRED`.

---

## 2. Classification counts

`CRITERION_INVENTORY.csv` contains 53 rows. Each row has exactly one classification.

| Classification | Count | Meaning |
|---|---:|---|
| `EXISTING_VALID_EVIDENCE` | **9** | Live evidence satisfies the criterion as written. No rerun needed. |
| `EXISTING_INCOMPLETE_EVIDENCE` | **6** | Partial evidence; at least one required element missing. |
| `IMPLEMENTATION_GAP` | **4** | Production or campaign tooling is missing/not wired. |
| `HARNESS_GAP` | **2** | Harness/telemetry cannot construct or measure the condition. |
| `RUNTIME_REQUIRED` | **30** | Needs a live Minecraft session; no known implementation blocker. |
| `OBSOLETE_OR_REDUNDANT` | **2** | Superseded historical iteration; preserved for provenance. |
| **Total** | **53** | |

Derived counts used in the handover:

- **No-rerun criteria:** 11 (9 valid + 2 obsolete). These do not need live execution again.
- **Instrumentation/implementation-only work:** 6 (4 implementation gaps + 2 harness gaps). These
  can be worked offline before the next launch.
- **Genuine runtime criteria:** 30. These require Minecraft, a client or the in-world harness.
- **Incomplete evidence:** 6. Some can be closed by offline corroboration (for example the missing
  companion hashes); others need a runtime session (for example S3-B's full gate).

The counts are deliberately conservative. A criterion is not counted as valid merely because a
report exists; it is counted as valid only where the report's evidence satisfies the criterion as
written, including any recorded deviation that preserves the criterion's intent.

---

## 3. Readiness by stage

| Stage | Readiness | Assessment |
|---|---|---|
| S1 — runtime smoke | **Complete** | Four criteria valid. Startup, companion isolation, state-provider cross-reference and baseline MSPT are all evidenced. |
| S2 — autonomous substrate/ecology | **Mostly complete, 3 open** | S2-A and S2-B valid. S2-C lacks a constructible control and GD isolation; S2-D lacks the no-artificial-edge demonstration; S2-E lacks ecological `localDisturbance` because the integration actuation path does not call `recordHistory`. |
| S3 — physical world effects | **Blocked at S3-B** | S3-A valid. S3-B has a confirmed fix but an outstanding full gate. S3-C..S3-G and the amendment-C/D individual actuators (S3-H..S3-L) are unexercised. |
| S4 — lifecycle/structural integrity | **Not started** | All seven criteria (S4-A..S4-G, including amendment E) are `RUNTIME_REQUIRED`. |
| S5 — companions/mobs/API | **Not started** | Pre-steps are verified from source, but the live matrices (S5-A..S5-L) are unexercised. S5-C has an implementation mismatch: the Jade integration is entity-only. |
| S6 — sustained runtime/demo | **Not started** | S6-A..S6-C are runtime. S6-D is a harness gap: the required per-sample scheduler/work-unit fields are not emitted. |

---

## 4. Key findings

### 4.1 The S3-B fix is real; the gate is not cleared

- RERUN4: 2,162 accepted `coarse_dirt -> grass_block` mutations, 2,138 columns, 54 chunks;
  `visual_restored=1978`, `visual_regrown=2036`, `visual_exposed=0`.
- Target chunk `-20,-13`: coarse dirt 64 -> 39; covers 0 -> 16.
- First ground restoration at tick 2,168 versus the 2,000-tick bound (168 over).
- Control was not independent; the run was a preserved-state rerun, not a fresh forestry cut.
- **Conclusion:** the semantic defect is fixed; the full gate still requires a fresh cut and a
  distinct control. Do not mark S3-B PASS.

### 4.2 The pre-existing final-gate attempt is invalid

`S3B_FINAL_GATE_CLEARANCE/` contains a 1.38M-line server log, but:

- `Regions=0` throughout the run;
- `utd-1-mining` timed out at tick 1,839,207 after 24 removals;
- `utd-2-mining` timed out at tick 1,891,435 after 0 removals;
- census, monitor and telemetry directories are empty;
- shutdown exports failed with bare path messages.

This is pre-existing incomplete evidence. It must not be cited as a gate attempt and must not be
edited to look valid. The export failure it exposed is now fixed in `ExperimentLogger` (§4.6).

### 4.3 Three Stage-2 criteria are weaker than their PASS labels suggest

- **S2-C:** GM/GD are not exposed by any runtime command; the Condition C control was not
  constructible; GD was not isolable; F was approximately C (0.6% apart) rather than F>C.
- **S2-D:** the gradient and transport are real, but region boundaries are chunk-granular and the
  "no artificial rectangular edges" requirement was not demonstrated.
- **S2-E:** the substrate response, proportionality, control and rate limit are real, but the
  ecological `localDisturbance` signal was never demonstrated because the integration actuation
  path does not call `recordHistory`.

These are recorded as incomplete/gap rather than silently retained as PASS.

### 4.4 Amendment C/F/G coverage was missing from the old matrix

The old 39-row matrix did not contain:

- individual coverage for `village`, `particle_visual`, `settlement_structure`, `mob_behavior`
  (amendment C) — now S3-H..S3-K;
- ancient treatment coverage (amendment D) — now S3-L;
- all seven state-provider methods (amendment F) — now S5-I;
- all event types (amendment F) — now S5-J;
- every actuation rejection reason (amendment F) — now S5-K;
- every mob-conditioning band (amendment G) — now S5-L;
- live scheduler/workload measurements (amendment H) — now S6-D.

All are now in the inventory. None is claimed as passed.

### 4.5 The Jade integration is entity-only

`UTDJadePlugin` registers an entity data provider/component. There is no block-target tooltip and
no `EndogenousCoupling` field. The campaign's S5-C walkthrough says "open Jade on a block". This is
an implementation/spec mismatch, not a runtime failure. It needs either a source change (block
component) or an explicit owner-accepted deviation. Do not silently rewrite S5-C.

### 4.6 Instrumentation improvements made in this task

- **`ExperimentLogger` export durability.** Exports now re-create the session directory and skip
  cleanly when no session is active. This directly addresses the observed
  `Failed to export metadata: <path>` cascade.
- **`ExperimentLogger` null-safe cover sheet.** A null server no longer throws during shutdown
  export.
- **Campaign context.** Optional `utd.campaign.*` system properties are written into
  `run_start`, `metadata.json`, `build.txt` and `manifest.txt`. When unset, output is unchanged.
- **Offline evidence evaluator.** `EvidenceEvaluator` returns
  `PASS/FAIL/UNVERIFIED/NOT_RUN/NOT_APPLICABLE` and never passes on file existence alone.
- **Offline audit task.** `./gradlew runCampaignEvidenceAudit` writes
  `evidence_evaluation.json` and `evidence_evaluation.md`.

These are instrumentation-only. No simulation behaviour changed.

---

## 5. Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| S3-B gate fails again on a fresh cut | Medium | High | Diagnose harness timeouts first; do not tune thresholds. Record the exact failure. |
| Harness mining times out again | Medium | High | Reproduce with a short mining task on a throwaway world before the gate; record removals and tick. |
| Control is accidentally inside the treatment region | Medium | High | Record region identity for both areas before cutting; abort if identities match. |
| Stage 4 pending-work state is not reproducible | Medium | Medium | Record `BLOCKED` as the campaign permits; do not fake a pending state. |
| Mob-conditioning enabled JAR diverges from baseline | Low | High | Build both from the same source; record both hashes; diff the only changed resource. |
| Telemetry loses scheduler/work-unit fields | High | Medium | Implement S6-D instrumentation before S6-B/S6-D. |
| Evidence is prose-only and cannot be audited | High | Medium | Use the `CAMPAIGN_EVIDENCE/<criterion>/` bundle convention for all new runs. |
| Working tree is confused with this task's changes | Medium | Medium | Keep this package additive; list changed files explicitly. |

---

## 6. What would change the verdict

The campaign can move from "stopped at S3-B" to "ready for Stage 4" only when:

1. the S3-B full gate passes on a fresh cut with an independent control, or the owner explicitly
   accepts the 168-tick overrun and the preserved-state control as a documented deviation;
2. S3-C..S3-G and S3-H..S3-L have live evidence bundles;
3. the S2-C/S2-D/S2-E gaps are either closed or explicitly accepted by the owner.

It can move to "ready for final report" only after S4, S5 and S6 are exercised, S6-D
instrumentation exists, and amendment L's coverage rule is satisfied by matrices, not prose.

---

## 7. Bottom line

- The campaign is **not complete**.
- The S3-B fix is **real**, but the full gate is **not cleared**.
- 30 criteria are genuine runtime work; 6 are offline instrumentation/implementation work; 11 need
  no rerun.
- The next action is **one fresh S3-B gate session**, not a broad relaunch.
- No Minecraft was launched during this audit, and no model, threshold or acceptance criterion was
  changed.
