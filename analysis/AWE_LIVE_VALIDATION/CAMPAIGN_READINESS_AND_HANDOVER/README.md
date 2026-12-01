# Campaign readiness and handover — UTD live Minecraft validation

**Created:** 2026-11-29 (UTC)
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD at audit:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Governing specification:** `demo/slim/live_campaign` (Campaign v2 + amendments A–L)
**Status of Run 1:** stopped at S3-B; **not complete** and **not** declared complete here.

---

## 1. What this package is

This is an offline consolidation and readiness audit of the live validation campaign. It:

- classifies every campaign criterion, including criteria derived from amendments C, D, E, F, G, H, I, J and L;
- separates valid existing evidence from incomplete evidence, implementation gaps, harness gaps and genuine runtime work;
- records the pre-existing S3-B final-gate attempt without treating it as valid evidence;
- documents the instrumentation improvements made in this task;
- proposes a consolidated live-session plan that minimises the number of Minecraft launches.

It does **not**:

- launch Minecraft, a client, a server, Baritone or the campaign harness;
- change any simulation equation, coefficient, threshold, acceptance criterion or stage definition;
- delete, overwrite or regenerate historical evidence;
- commit, reset, clean or discard repository work;
- claim that the campaign is complete.

All live evidence referenced here predates this task. The only execution performed in this task was
headless Gradle compilation, JUnit, and offline evidence tooling.

---

## 2. Read in this order

| # | Document | Purpose |
|---|---|---|
| 1 | `RESUME_HERE.md` | The single entry point for the next agent. Current state, next action, stop conditions. |
| 2 | `CAMPAIGN_READINESS_REPORT.md` | Executive readiness verdict and classification counts. |
| 3 | `CRITERION_INVENTORY.csv` | One row per criterion with exactly one classification. |
| 4 | `EVIDENCE_ASSESSMENT.md` | Per-criterion evidence quality, deviations and the S3-B evidence ledger. |
| 5 | `IMPLEMENTATION_AND_HARNESS_GAPS.md` | Concrete offline work items, with file references and what was fixed here. |
| 6 | `CONSOLIDATED_RUNTIME_PLAN.md` | Proposed consolidated live sessions, sequencing and stop conditions. |
| 7 | `README.md` | This file: scope, conventions and tooling. |

Generated artifacts:

- `evidence_evaluation.json` — machine audit of structured evidence bundles.
- `evidence_evaluation.md` — human-readable rendering of the same audit.

Both are produced by `./gradlew runCampaignEvidenceAudit` and currently report `NOT_RUN` for every
catalogued experiment criterion (45 of the 53 inventory rows) because no structured
`CAMPAIGN_EVIDENCE/<criterion>/` bundles exist yet. That is the honest result: the historical
evidence is prose plus logs, not the machine-checkable layout. The remaining eight inventory rows
are process or historical records (`PROV-1`, `PROV-2`, `SOURCE-1`, `EXEC-1`, `COV-1` and the three
superseded S3-B records) and are not experiment bundles.

---

## 3. Classification vocabulary

Every criterion has exactly one classification in `CRITERION_INVENTORY.csv`:

| Classification | Meaning |
|---|---|
| `EXISTING_VALID_EVIDENCE` | Live evidence exists and satisfies the criterion as written, including recorded deviations that preserve intent. No rerun needed unless the criterion is reopened. |
| `EXISTING_INCOMPLETE_EVIDENCE` | Some live evidence exists, but at least one required element is missing or the result is partial. |
| `IMPLEMENTATION_GAP` | A production or campaign-tooling behaviour is missing or not wired, so the criterion cannot be satisfied by rerunning alone. |
| `HARNESS_GAP` | The harness, telemetry or observability surface cannot construct or measure the required condition. |
| `RUNTIME_REQUIRED` | Implementation and harness are believed sufficient; the criterion needs a live Minecraft session. |
| `OBSOLETE_OR_REDUNDANT` | Historical iteration superseded by a later correction; preserved for provenance, not a current criterion. |

The evidence evaluator uses a different, deliberately orthogonal vocabulary for bundle structure:
`PASS`, `FAIL`, `UNVERIFIED`, `NOT_RUN`, `NOT_APPLICABLE`. A structural `PASS` never means a
scientific criterion passed.

---

## 4. Evidence bundle convention (for future runs)

Future live runs should deposit machine-checkable evidence under:

```
analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/<criterion>/
  metadata.json      # run_id, campaign context, provenance
  records.jsonl      # one JSON object per observation
  completion.json    # {"status":"COMPLETE","complete":true}
  baseline.json      # optional, when a before/after comparison is required
  post_run.json      # optional, when a before/after comparison is required
  control.json       # optional, when an independent control is required
```

`ExperimentLogger` now accepts campaign identity through system properties:

```
-Dutd.campaign.id=<campaign-run-id>
-Dutd.campaign.stage=S3
-Dutd.campaign.criterion=S3-B
-Dutd.campaign.run_label=<short-label>
```

When supplied, the context is written into `run_start`, `metadata.json`, `build.txt` and
`manifest.txt`. When absent, existing output is unchanged.

The evaluator never auto-passes on file existence. It requires parseable records, required fields,
a single run identity, provenance, non-regressing ticks, no duplicates, a baseline before the
post-run sample, and a control that is distinct from the treatment.

---

## 5. Repository hygiene

The working tree was already heavily dirty before this task (untracked analysis, deleted legacy
documents, modified sources and tests). Nothing was reverted, cleaned, stashed or discarded.
This package is additive. The only modified tracked files are:

- `src/main/java/com/utdmod/experiment/ExperimentLogger.java` (instrumentation reliability and
  optional campaign context);
- `build.gradle` (one additive offline audit task);
- new files listed in `IMPLEMENTATION_AND_HARNESS_GAPS.md` §6.

Historical evidence under `analysis/AWE_LIVE_VALIDATION/STAGE1`, `STAGE2`, `STAGE3`, `S3B_RERUN4`,
`S3B_FINAL_GATE_CLEARANCE` and the existing manifests/reports was not modified.
