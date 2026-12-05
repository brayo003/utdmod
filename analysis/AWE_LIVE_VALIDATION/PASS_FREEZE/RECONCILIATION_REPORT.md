# RECONCILIATION_REPORT — UTD Live Campaign PASS Freeze

**Report date:** 2026-12-06 EAT (Africa/Nairobi)
**Operation:** Controlled campaign-evidence freeze + additive campaign reconciliation.
**Nature:** evidence-management and scope-definition only. **Not** a defect-correction operation.
No production source changed; Minecraft was **not** launched; no failed experiment was rerun.
**Freeze package:** `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/`

---

## 1. Repository and branch provenance

| Field | Value |
|---|---|
| Repository root | `/home/lenovo/Git/new_world` |
| Remote | `origin  git@github.com:brayo003/utdmod.git` |
| Branch (checked out) | `defect-correction-baseline` |
| HEAD | `93ae4cc046b217141a82cab37641d516ed74ced8` |
| `origin/defect-correction-baseline` | `93ae4cc` (== local HEAD) |
| `origin/main` | `a63713e` |
| local `main` | `6a99775` (behind `origin/main` by 5) |
| Working tree at freeze | **CLEAN**; sole change is the untracked additive `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/` package |
| Build artifact | `build/libs/utdmod-1.4.0-road-ecology.jar` = `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` (server + client copies identical) |
| Runtime | MC `1.20.4`, Fabric Loader `0.18.1`, Fabric API `0.97.3+1.20.4`, Java `17.0.17`, Baritone `1.10.4` |

GitHub inspection was performed on the local clone's remote-tracking refs (`origin/*`), which
mirror the committed state. The PASS reports span two epochs: the Stage 1–3 historical Run 1
evidence (branch `main` lineage; the tree was recorded dirty at `a63713e` at the time of those
reports) and the Continuation batch on `defect-correction-baseline`. The tree is now committed
at `93ae4cc`.

## 2. Evidence archive provenance

- **Archive:** `~/Desktop/UTD_CAMPAIGN_EVIDENCE/UTD_ALL_RUNS_EVIDENCE/` (extracted) with sibling
  checksum file `UTD_ALL_RUNS_EVIDENCE.zip.sha256`.
- **ZIP SHA-256 recorded:** `ec0d8d1b228866e958b88ac46ac236b61877a28c7d23fed170eb34dcc607e814` —
  **matches the owner-supplied value exactly.**
- **Files:** `README_ARCHIVE.md`, `FILE_INVENTORY.tsv` (2019 evidence rows + header),
  and **2019 evidence files** (plus the README and inventory) as reported in `README_ARCHIVE.md`.
  The extracted directory contains 2022 files (2019 evidence + `README_ARCHIVE.md` +
  `FILE_INVENTORY.tsv` + the `.sha256`).
- **Exclusions honoured:** the ~22 GB `analysis/AWE_LIVE_VALIDATION/runtime/` tree and all
  `*.log` files are excluded by design; adjacent project lines (`run/`, `simulation_lab/`,
  `validation/`, `docs/`, etc.) are excluded.
- **Flagged evidence:** `S3B_FINAL_GATE_CLEARANCE/` is retained but treated as **invalid/do-not-cite**
  and is **not** used as authority anywhere in this reconciliation.

*Note:* the Dropbox share named in the task is the transport for this same archive; the local
extracted copy plus its checksum file is the verified local manifestation. No evidence was
deleted or moved during this operation.

## 3. Number of PASS experiments frozen

**19.** Stage 1: S1-A, S1-B, S1-C, S1-D; Stage 2: S2-A, S2-B, S2-C, S2-D, S2-E; Stage 3: S3-A,
S3-D, S3-E, S3-I; Stage 4: S4-C; Stage 5: S5-A, S5-B, S5-C, S5-D (reduced subset), S5-H.
Seven of these (S2-C, S2-D, S2-E, S3-I, S4-C, S5-C, S5-D) are frozen **at recorded scope** with a
preserved limitation (see `PASS_FREEZE_MANIFEST.md` §3). **No verdict was upgraded.**

## 4. Number of FAIL experiments preserved

**3.** S3-B (forestry surface gate; class F + partial D; owner decision required), S3-C (mining vs
forestry, classes F + D), S3-G (combined-actuator toggling, A12, class F; **safety sub-criterion
passed**, overall FAIL). All evidence preserved; no failure converted to PASS.

## 5. Number of PARTIAL experiments

**6.** S3-H, S3-J, S4-A, S4-B, S4-F, S4-G.

## 6. Number of INCONCLUSIVE experiments

**2.** S3-F, S4-D.

## 7. Number of BLOCKED experiments

**4.** S3-K (blocked/inconclusive), S5-E, S5-F, S5-G.

## 8. Number of NOT EXERCISED experiments

**6.** S3-L, S4-E, S6-A, S6-B, S6-C, S6-D.

> Stage 1–6 total = 40 experiments: 19 PASS · 3 FAIL · 6 PARTIAL · 2 INCONCLUSIVE · 4 BLOCKED ·
> 6 NOT EXERCISED.

## 9. Source/report discrepancies

1. **Milestone 3 weather report (checked explicitly).** The report
   `MILESTONE_3_IMPLEMENTATION_REPORT.md` claims a stateless observed-state transition detector:
   `applyDecision(WeatherDecision, WeatherState, WeatherEventSink)`, a `WeatherState` read view, a
   `WeatherEventSink` port, `rainingBefore`/`rainingAfter` detection, and the removal of
   `previousRaining`, with a 49-test file. **Verified present in the committed source**
   `src/main/java/com/utdmod/interpretation/RegionalWeatherCoordinator.java` (lines 60/71/109/114/146;
   no `previousRaining`) and `src/test/java/com/utdmod/interpretation/RegionalWeatherCoordinatorTest.java`
   (49 `@Test`). → **No discrepancy.** (Report status is "Step 1 complete"; the live acceptance
   criteria AC-1…AC-6/AC-8/AC-9 remain unexercised — consistent with S3-F INCONCLUSIVE / S3-K BLOCKED.)
2. **Working-tree state mismatch (provenance-time).** `SOURCE_AND_ENVIRONMENT.md` and
   `FINAL_REPORT_RUN1.md` record HEAD `a63713e…` with a **DIRTY** tree (owner WIP). The tree is now
   **CLEAN** and committed at `93ae4cc`. This is a later commit, not a contradiction; the historical
   snapshots remain valid for the runs they document.
3. **Build hash divergence.** `S3B_RERUN4/JAR_SHA256.txt` records `d952a9c5…2a50f`; the Run 1 /
   Continuation build is `c62004a8…cd7605`. Different rebuilds — recorded as provenance, not a defect.
4. **Stale ore-gate figure (OBS-4, resolved in the register).** A project rule cited
   `miningPotential > 0.45`; the register resolves the live gate as `ORE_DEPOSIT_THRESHOLD = 0.05`.
   Recorded as a resolved stale figure.
5. **Governing-spec path.** The task cited `/TEMPORAL_PERSISTENCE_AUDIT/live_campaign`; the actual
   canonical governing document is `/home/lenovo/Git/new_world/demo/slim/live_campaign` (tracked).
   The amendment was applied to the canonical file.
6. **Duplicate/conflicting reports.** The archive README documents 93 duplicate basenames (e.g. three
   `FINAL_REPORT` files, two `MASTER_REPORT`s, two `ACCEPTANCE_MATRIX` forms). All copies were retained;
   `S3B_FINAL_GATE_CLEARANCE/` is flagged invalid/do-not-cite.

No report was treated as proof of implementation without checking the committed source.

## 10. Updated campaign specification location

`/home/lenovo/Git/new_world/demo/slim/live_campaign` — amended additively with the dated section
**`CAMPAIGN STATUS RECONCILIATION AND PASS FREEZE`** (sections A–F), appended after the existing
documents. The original specification, criteria, thresholds, equations and owner decisions are
preserved unchanged; the pre-existing accidental end-of-file paste is preserved as-is.

## 11. Updated supporting documents

Each received a dated **additive** addendum (no historical entry deleted, no verdict altered):
- `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/ACCEPTANCE_MATRIX.md`
- `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/EXPERIMENT_INDEX.md`
- `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/MASTER_REPORT.md`
- `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/RESUME_CHECKPOINT.md`
- `analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/DEPENDENCY_AND_BLOCKER_REGISTER.md`

Plus the new freeze package:
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/PASS_FREEZE_MANIFEST.md`
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/PASS_FREEZE_SHA256.tsv`
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/PASS_FREEZE_INDEX.md`
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/RECONCILED_MASTER_MATRIX.md`
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/RECONCILIATION_REPORT.md` (this file)
- `analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/PASS_FREEZE_PACKAGE.sha256` (checksums of the new/modified documents)

## 12. Outstanding independent experiments (Category A)

**Eligible now (no semantic change, no unresolved-failure dependency):**
- **S4-A** — complete unload-event, three observation durations, independent control (>400 blocks
  from spawn).
- **S4-E** — region identity through split/merge.
- **S6-A** — long-duration endurance.
- **S6-C** — demonstration walkthrough.
- **S3-J** (rendered-visual capture only) — client-side pixel evidence.

**Eligible only with a separate approval / owner decision:**
- **S4-D**, **S4-F**, **S6-D** — require explicit epoch/backlog/abort scheduler telemetry (OBS-1).
- **S4-G** — requires a dimension-scoped view or a second-dimension region (OBS-2).
- **S6-B** — requires the OD-01 MSPT threshold.
- **S3-K** — requires a decision on the design-skipped per-chunk `weather` path (A14) and an
  isolable weather baseline (A15).

## 13. Experiments suspended by dependencies

- **A9 / S3-B dependent:** S3-L, S4-B (R3/R4 arms) — need a `SEVERELY_DEGRADED`/`ANCIENT` region.
- **A13 dependent:** S3-H (enabled output), S5-E, S5-F — `mob_conditioning_enabled=false`, no live toggle.
- **Build dependent:** S5-G — needs a diagnostic-listener build (source change).
- **Observability dependent:** S4-D, S4-F, S6-D (OBS-1), S4-G (OBS-2).
- **Owner-decision dependent:** S6-B (OD-01), plus S2-D (G-13) and OBS-3 recorded as open questions
  attached to otherwise-frozen/near-complete experiments.

## 14. Deferred defect-resolution inventory (no fixes prescribed)

1. Ecological succession / surface treatment (S3-B, S3-C) — A9 (`severity>=1` gate; forestry-only
   severity cannot reach `SEVERELY_DEGRADED` within the bound).
2. Forestry/mining treatment reachability (S3-C) — A9 + A10.
3. Actuator interference (S3-G) — A12 (recovery↔road surface-column toggling).
4. Weather coupling (S3-F, S3-K) — A14 (per-chunk path hard-skipped) + A11/A15 (no observability;
   persistent rain, effect not isolable).
5. Mob conditioning (S3-H, S5-E, S5-F) — A13 (off-by-default config, no live toggle).
6. Persistence lifecycle (S4-B, S4-D) + region-reload observation A16 (only identities {1,2}
   restored across the S5-D restarts).
7. Observability (OBS-1, OBS-2; S4-F, S4-G, S6-D).
8. Dormancy contract (OBS-3 — dormant processing performs block writes).
Plus pre-existing findings A1, A2, A4, A7, A8, G-11, G-13, WP3-B units, WP5 S-channel, OD-01.

## 15. Evidence integrity verification

- `PASS_FREEZE_SHA256.tsv` — SHA-256 for the **35** frozen PASS evidence files (report/telemetry/
  screenshot), paths relative to `analysis/AWE_LIVE_VALIDATION/`; header row + 35 data rows.
- `PASS_FREEZE_PACKAGE.sha256` — SHA-256 for the newly created/modified documents of this operation
  (freeze package + amended spec + 5 supporting docs), so the reconciliation is itself verifiable.
- Archive checksum: owner-supplied `ec0d8d1b228866e958b88ac46ac236b61877a28c7d23fed170eb34dcc607e814`
  **confirmed** against `UTD_ALL_RUNS_EVIDENCE.zip.sha256`; 2019 evidence files per inventory.
- **Old manifests preserved, not regenerated:** the top-level
  `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` was deliberately **not** regenerated
  (campaign incomplete per §11; its historical scope covers all campaign evidence as of its
  generation). The batch manifest
  `COMPREHENSIVE_CAMPAIGN_CONTINUATION/CHECKSUMS/manifest.sha256` is unchanged (historical scope:
  the continuation batch, 71 entries). Only the manifests necessary to validate the new/modified
  documents were (re)generated, under `PASS_FREEZE/`.

## 16. Repository integrity statement

No production Java source was modified. No equation, coefficient, ecological rate, actuator
threshold, default or AWE-7 reference result was changed. No acceptance criterion was altered. No
defect correction was implemented. No known-failed experiment was rerun. Minecraft was not launched.
No historical evidence was deleted or moved and no historical verdict was rewritten. No Git commit,
tag, reset, clean or revert was performed. All changes are additive documents (plus the single
additive amendment block appended to the canonical `live_campaign`).

---

## Closing statements

**PASS FREEZE:** COMPLETE

**CAMPAIGN RECONCILIATION:** COMPLETE

**READY FOR REMAINING INDEPENDENT EXPERIMENTS:** YES

The entire UTD campaign is **not** complete, and this report does **not** declare it so. Defect
correction has **not** begun; the known failures (S3-B, S3-C, S3-G) and the deferred findings in §14
are preserved for a later consolidated defect-resolution programme, to be entered only after the
remaining independent experiments in §12 have been executed and their verdicts recorded.
