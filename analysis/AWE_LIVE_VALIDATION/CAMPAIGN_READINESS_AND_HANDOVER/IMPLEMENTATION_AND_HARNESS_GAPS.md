# Implementation and harness gaps — UTD live campaign

**Date:** 2026-11-29 (UTC)
**Rule:** no simulation equation, coefficient, threshold, rate or acceptance criterion may change.
Only instrumentation, evidence tooling and clearly non-semantic wiring may be fixed offline.

> **Status note (2026-11-30):** the statuses below are the pre-offline-completion register and are
> retained for history. The authoritative post-phase verdict for every G-01…G-14 item is in
> `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/WP1_CLOSURE.md`. G-01, G-03, G-05, G-06 and G-12
> are now closed offline; G-02/G-04 are implemented but need live confirmation; G-11/G-14 are
> runtime-only; G-13 remains unresolved.

---

## 1. Summary

| ID | Gap | Type | Status |
|---|---|---|---|
| G-01 | Integration actuation does not feed ecological `recordHistory`, so S2-E's ecological `localDisturbance` is never demonstrated | Implementation / semantic decision | **Open** |
| G-02 | GM/GD are not observable at runtime; S2-C's Condition C control is not constructible | Harness / observability | **Open** |
| G-03 | Jade integration is entity-only; no block-target tooltip or coupling field for S5-C | Implementation / spec mismatch | **Open** |
| G-04 | S6-D per-sample scheduler/work-unit telemetry is absent | Harness / instrumentation | **Open** |
| G-05 | `AWE_LIVE_MANIFEST.sha256` does not exist | Evidence tooling | **Open** |
| G-06 | Per-actuator / per-API / per-event / per-band coverage matrices are absent | Evidence tooling | **Partially addressed** |
| G-07 | Shutdown exports fail if the session directory disappears | Instrumentation | **Fixed** |
| G-08 | Cover-sheet export dereferences a null server | Instrumentation | **Fixed** |
| G-09 | Campaign stage/criterion identity is not recorded in telemetry | Instrumentation | **Fixed** |
| G-10 | No offline evidence evaluator | Evidence tooling | **Fixed** |
| G-11 | Pre-existing final-gate attempt shows `Regions=0` and harness mining timeouts | Runtime / harness diagnosis | **Open** |
| G-12 | Per-companion and Baritone SHA-256 are not in one authoritative table | Evidence tooling | **Open** |
| G-13 | S2-D "no artificial rectangular edges" not demonstrated | Design / acceptance interpretation | **Open** |
| G-14 | S5-D is missing five of eight configurations | Runtime coverage | **Open** |

---

## 2. G-01 — ecological disturbance is not recorded by integration actuation

**Symptom.** S2-E demonstrates the substrate response, proportionality, control and rate limit, but
the ecological `localDisturbance` signal is never demonstrated. The integration actuation path does
not call the ecological `recordHistory` path.

**Why it matters.** The criterion is "controlled perturbation and recovery" through the registered
`utdmod:justquests_reward` source. A substrate-only response is weaker than the criterion's
ecological claim.

**Minimal safe fix.** Decide, with the owner, whether integration-sourced actuation should update
ecological history. If yes, add the call at the integration boundary and add a headless test that
proves exactly one ecological history update per accepted actuation. This is a semantic decision:
do not apply it unilaterally.

**Status:** open. Not changed in this task.

---

## 3. G-02 — GM/GD observability and the S2-C control

**Symptom.** `EcologicalEndogenousCoupling` computes organic memory forcing (GM) and structural
depth forcing (GD), but no runtime command exposes the inputs or the outputs. The Condition C
control could not be constructed and GD could not be isolated.

**Why it matters.** S2-C claims endogenous coupling with a matched control. The report honestly
records that F was approximately C (0.6% apart) rather than F>C.

**Minimal safe fix.** Add a read-only diagnostic surface (for example `/utdserver coupling`) that
prints the two forcing values and their inputs. This is observational and does not alter the model.
It should be added between experiments, with a rebuild and full regression, not mid-session.

**Status:** open. Not changed in this task.

---

## 4. G-03 — Jade is entity-only

**Symptom.** `UTDJadePlugin` registers an entity data provider/component. There is no block-target
tooltip and no `EndogenousCoupling` field. S5-C asks the agent to open Jade on a block.

**Options.**

1. Implement a block component (requires a block entity or a different Jade integration path).
2. Obtain an explicit owner-accepted deviation that the entity tooltip is the UTD surface and that
   S5-C is satisfied by hovering an entity in the target chunk.

**Status:** open. Do not rewrite S5-C silently.

---

## 5. G-04 — S6-D scheduler and workload telemetry

**Symptom.** Amendment H requires every performance sample to record:

- loaded chunks, ticking chunks;
- loaded regions, active regions;
- substrate candidate count;
- integration/publication/interpretation work units;
- integration/interpretation committed epochs;
- interpretation staleness;
- superseded/completed interpretation jobs;
- integration/interpretation backlog;
- MSPT distribution;
- `TickBudgetDiagnostics` output.

`ExperimentLogger` currently records region/chunk summaries and actuator counts, but not the
scheduler work units, committed epochs, staleness, job counts, backlogs or tick-budget diagnostics.

**Minimal safe fix.** Add a read-only per-sample telemetry record that copies these values from the
existing scheduler diagnostics. Do not invent a staleness threshold. Add a headless test with a
fake scheduler snapshot.

**Status:** open. This is the largest remaining offline instrumentation task.

---

## 6. G-05 — evidence manifest

**Symptom.** `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` does not exist.

**Required command (amendment J):**

```bash
find analysis/AWE_LIVE_VALIDATION -type f \
  ! -name 'AWE_LIVE_MANIFEST.sha256' \
  -print0 | sort -z | xargs -0 sha256sum \
  > analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256
```

Then verify every listed checksum independently. Do this only after the evidence package is final;
do not generate it over a moving tree and treat it as authoritative.

**Status:** open. Not generated in this task because evidence is still being added.

---

## 7. G-06 — coverage matrices

**Symptom.** Amendment L requires every implemented system, registered actuator, public API method,
event type, companion integration and mob-conditioning band to appear in a coverage matrix.
`CRITERION_INVENTORY.csv` now maps criteria, but the per-item matrices do not exist.

**Required matrices.**

- **Actuators (8):** `mob_behavior`, `village`, `weather`, `resource_regeneration`,
  `particle_visual`, `grass_wear`, `settlement_structure`, `ecological_vegetation`.
- **State provider (7):** `getSubstrate`, `getSemantics`, `getModal`, `getEcology`,
  `getEndogenousCoupling`, `getRegion`, `getGlobal`.
- **Event provider (6):** `SUCCESSION_CHANGED`, `SUBSTRATE_DISTURBED`, `ACTUATOR_EXECUTED`,
  `REGION_CREATED`, `REGION_DESTROYED`, `REGION_MERGED`.
- **Actuation rejection (7):** `NO_WORLD`, `OFF_THREAD`, `NO_CHUNK`, `CHUNK_UNLOADED`,
  `UNREGISTERED_SOURCE`, `RATE_LIMITED`, `SINK_REJECTED`.
- **Mob bands (7):** `AVOID`, `MIGRATE`, `EXPLORE`, `BREED`, `WANDER`, `STRESS`, `MODAL`.

**Status:** criterion-level map complete; item-level matrices open. They belong in the evidence
bundles for S3-H..S3-L, S5-I..S5-L.

---

## 8. G-07 — shutdown export durability (fixed)

**Symptom.** The pre-existing final-gate run logged:

```
Failed to export metadata: logs/utd_experiments/2026-11-27T11-52-08/metadata.json
Failed to export configuration: ...
Failed to export build info: ...
...
```

The session directory was absent at shutdown, so every `Files.writeString` failed with a bare path
message.

**Fix.** `ExperimentLogger` now:

- re-creates the session directory before each export (`prepareExport`);
- routes writes through `writeExport`, which catches `IOException` and `RuntimeException`;
- skips with a labelled message when no session is active.

**File:** `src/main/java/com/utdmod/experiment/ExperimentLogger.java`.

**Test:** `src/test/java/com/utdmod/experiment/ExperimentLoggerExportResilienceTest.java`
(`shutdownExportsAreRecreatedWhenRunDirectoryWasRemoved`).

**Status:** fixed.

---

## 9. G-08 — null server in cover-sheet export (fixed)

**Symptom.** `exportCoverSheet` iterated `server.getWorlds()` without a null check. A shutdown path
with no server would throw an uncaught `NullPointerException` outside the `IOException` handler.

**Fix.** The region-statistics loop is guarded by `server != null`.

**File:** same as G-07.

**Status:** fixed.

---

## 10. G-09 — campaign identity in telemetry (fixed)

**Symptom.** Telemetry recorded `run_id`, world seed, provenance and configuration, but not which
campaign stage/criterion produced the session. Evidence correlation was manual.

**Fix.** Optional system properties:

```
-Dutd.campaign.id=...
-Dutd.campaign.stage=...
-Dutd.campaign.criterion=...
-Dutd.campaign.run_label=...
```

When supplied, the context is written to `run_start`, `metadata.json`, `build.txt` and
`manifest.txt`. When absent, output is unchanged.

**File:** same as G-07.

**Test:** `ExperimentLoggerExportResilienceTest.campaignContextIsRecordedOnlyWhenSupplied`.

**Status:** fixed.

---

## 11. G-10 — offline evidence evaluator (added)

**Purpose.** Prevent the next agent from marking a criterion PASS because a file or directory
exists.

**Behaviour.** `EvidenceEvaluator.evaluate(spec, bundleRoot)` returns exactly one of:

- `PASS` — every configured structural check passed; records parsed, identity/provenance present,
  ticks non-regressing, no duplicates, baseline before post-run, control distinct;
- `FAIL` — malformed records, duplicate unique keys, tick regression, multiple run ids, future
  timestamps, post-run before baseline, non-independent control, failed completion marker;
- `UNVERIFIED` — missing artifact/records/fields/provenance, or insufficient records;
- `NOT_RUN` — no evidence directory or empty directory;
- `NOT_APPLICABLE` — criterion outside the run's scope.

A `PASS` is structural only. It never asserts a scientific outcome and never compares a value to a
hardcoded expected result.

**Files added.**

- `src/main/java/com/utdmod/validation/evidence/Json.java`
- `src/main/java/com/utdmod/validation/evidence/CriterionSpec.java`
- `src/main/java/com/utdmod/validation/evidence/EvidenceEvaluator.java`
- `src/main/java/com/utdmod/validation/evidence/CampaignCriterionCatalog.java`
- `simulation_lab/reference/java/com/utdmod/reference/evidence/CampaignEvidenceAudit.java`
- `src/test/java/com/utdmod/validation/evidence/EvidenceEvaluatorTest.java`

**Gradle task added.** `./gradlew runCampaignEvidenceAudit` (offline; does not launch Minecraft).

**Status:** added.

---

## 12. G-11 — final-gate harness timeouts (open diagnosis)

**Symptom.** In `S3B_FINAL_GATE_CLEARANCE/`:

- `Regions=0` throughout;
- `utd-1-mining` timed out after 24 removals;
- `utd-2-mining` timed out after 0 removals.

**Interpretation.** This is a harness/runtime symptom, not proof that the Rule N fix failed. It
must be diagnosed before the next gate.

**Suggested diagnosis (offline planning only).** Reproduce with a short mining task on a throwaway
world; record requested vs removed blocks, start/end ticks, region formation, and whether the
harness client was connected. Do not change thresholds to make it pass.

**Status:** open.

---

## 13. G-12 — provenance table

**Symptom.** `PRE_CAMPAIGN_FINDINGS.md` records the UTD JAR SHA-256 and companion versions, but not
a single authoritative table of per-companion JAR SHA-256 and Baritone SHA-256.

**Minimal safe fix.** Add a provenance table to the next session's `metadata.json`/manifest and to
`PROVENANCE.md`. Do not rewrite historical hashes.

**Status:** open.

---

## 14. G-13 — S2-D edge irregularity

**Symptom.** Region boundaries are chunk-granular; the "no artificial rectangular edges" element
was not demonstrated.

**Options.** Demonstrate that the ecological field (not the block boundary) is irregular at
sub-chunk scale; or obtain an owner-accepted interpretation that chunk-granular region boundaries
are the documented contract.

**Status:** open. Do not change the model to manufacture irregularity.

---

## 15. G-14 — S5-D missing configurations

**Covered by S1-B:** all-present, Jade absent, JustQuests absent, Scriptor absent.

**Missing:** UTD alone, UTD+Jade, UTD+JustQuests, UTD+Scriptor.

**Status:** open; runtime.

---

## 16. Changes made in this task

### Modified

| File | Change |
|---|---|
| `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | Export durability, null-safe cover sheet, optional campaign context. |
| `build.gradle` | Added `runCampaignEvidenceAudit` task. |

### Added

| File | Purpose |
|---|---|
| `src/main/java/com/utdmod/validation/evidence/Json.java` | Minimal JSON reader for evidence bundles. |
| `src/main/java/com/utdmod/validation/evidence/CriterionSpec.java` | Structural requirements per criterion. |
| `src/main/java/com/utdmod/validation/evidence/EvidenceEvaluator.java` | PASS/FAIL/UNVERIFIED/NOT_RUN/NOT_APPLICABLE evaluator. |
| `src/main/java/com/utdmod/validation/evidence/CampaignCriterionCatalog.java` | Campaign-derived spec catalog. |
| `simulation_lab/reference/java/com/utdmod/reference/evidence/CampaignEvidenceAudit.java` | Offline audit CLI. |
| `src/test/java/com/utdmod/validation/evidence/EvidenceEvaluatorTest.java` | 18 evaluator tests. |
| `src/test/java/com/utdmod/experiment/ExperimentLoggerExportResilienceTest.java` | 2 export/context tests. |
| `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_READINESS_AND_HANDOVER/*` | This handover package. |

### Not modified

- Any simulation equation, coefficient, threshold, rate or acceptance criterion.
- Any historical evidence under `STAGE1`, `STAGE2`, `STAGE3`, `S3B_RERUN4`,
  `S3B_FINAL_GATE_CLEARANCE`.
- Any pre-existing dirty-tree file unrelated to the two modified files above.

---

## 17. Verification performed

| Check | Result |
|---|---|
| `./gradlew compileJava compileTestJava` | Success |
| Targeted tests (evaluator + logger) | 26 tests, 0 failures |
| Full `./gradlew test` | **1,506 tests, 0 failures, 0 errors, 0 skipped** |
| `./gradlew build -x test` | Success; `build/libs/utdmod-1.4.0-road-ecology.jar` produced |
| `./gradlew runCampaignEvidenceAudit` | Success; wrote `evidence_evaluation.json` and `.md` |
| Minecraft launched | **No** |
| Model/criteria changed | **No** |

The test count increased from the pre-existing 1,486 to 1,506 because of the 20 new tests.
