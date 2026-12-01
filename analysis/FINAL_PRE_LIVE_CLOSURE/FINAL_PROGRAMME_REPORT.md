# FINAL_PROGRAMME_REPORT

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`
Full title: UTD — Final Pre-Live Engineering Closure Programme / AWE-9 Performance Hardening,
Bounded-Work Production Wiring and Verification
Spec: `check.txt`
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`), captured 2026-11-21.

Tag legend: `[SRC]` verified in current production source · `[TEST]` verified by an automated test ·
`[MEASURED]` established by an executed measurement · `[INFER]` architectural inference ·
`[BLOCKED]` dependent on an owner decision · `[RUNTIME-UNVERIFIED]` requires the separate live campaign.

---

## 0. Purpose of this report

This is the final programme report required by `check.txt` §15. It must distinguish, for every
workstream: **Implemented**, **Tested**, **Differentially verified**, **Performance measured**,
**Owner-approved**, **Blocked**, and **Runtime-unverified**. It does not restate the per-workstream
reports; it classifies their outcomes against those seven categories and states the readiness verdict.

The required outcome is not a successful build. It is a defensible demonstration that the UTD
implementation is bounded, deterministic where required, historically safe, regression-tested and
sufficiently characterized at scale to proceed to a **separate** live campaign.

---

## 1. Workstream inventory and headline status

| Workstream | Spec | Primary deliverables | Headline status |
|---|---|---|---|
| Initial audit (PRE-01) | §4 | `INITIAL_SOURCE_AND_EVIDENCE_AUDIT.md`, `BASELINE_*.txt` | Audited + preserved |
| A5 retention & cardinality | §5 | `A5_RETENTION_AND_CARDINALITY_REPORT.md`, `A5_RETENTION_TEST_EVIDENCE.md` | Engine implemented + tested; production wiring `[BLOCKED]` |
| A6 scheduler budgets + observability | §6 | `A6_GLOBAL_SCHEDULER_REPORT.md`, `A6_OD01_THRESHOLD_PROPOSAL.md`, `A6_SCHEDULER_TEST_EVIDENCE.md` | Implemented + tested; OD-01 proposal only `[BLOCKED]` |
| A7.1 wraith spawning | §7 | `A7_FULL_TRAVERSAL_AUDIT.md`, `A7_BOUNDED_EXECUTION_REPORT.md`, `A7_DIFFERENTIAL_TEST_EVIDENCE.md` | Remediated (resumable 256/tick) + tested |
| A7.3 region diagnostics | §7 | (same) | Remediated (resumable 512/tick) + tested |
| A7.2 interpretation | §7 | (same) | **`[BLOCKED]`** on B/C (OD-02) — still full-scan |
| A8 execution contracts | §11 | `A8_EXECUTION_CONTRACTS.md`, `A8_DIFFERENTIAL_VERIFICATION_REPORT.md` | Documented; differential PARTIAL |
| B dirty-integration wiring | §8 | `B_DIRTY_INTEGRATION_IMPLEMENTATION.md`, `B_OD02_DIVERGENCE_EVIDENCE.md`, `B_OD02_APPROVAL_RECORD.md`, `B_DIFFERENTIAL_TEST_EVIDENCE.md` | Differential measured; production switch **`[BLOCKED]`** (OD-02) |
| C completed-epoch interpretation | §9 | `C_COMPLETED_EPOCH_IMPLEMENTATION.md`, `C_EPOCH_TEST_EVIDENCE.md` | **`[BLOCKED]`** on B |
| D resumable region rebuild | §10 | `D_RESUMABLE_REGION_REBUILD_REPORT.md`, `D_REGION_REBUILD_TEST_EVIDENCE.md` | Already wired (POST_G), now verified + 22 tests |
| P scale campaign × AWE-9 closure | §12 | `AWE8_FINAL_SCALE_CAMPAIGN.md`, `AWE8_RAW_MEASUREMENTS.csv`, `AWE8_GATE_VERDICT.md`, `AWE9_FINAL_CLOSURE_REPORT.md` | Run at 16/64/256/1024; gate **INCOMPLETE** |
| OD-09 / OD-10 | §13 | `OD09_AWE3_GUARD_DISPOSITION.md`, `OD10_AWE8_PRESERVATION_INVESTIGATION.md` | Investigated; disposition proposals; `[BLOCKED]` on owner acceptance |

ADR/tag references in this report are only to the tagged reports above.

---

## 2. Category ledger (check.txt §15 classification)

### 2.1 Implemented `[SRC]`

Production source present and wired in the current tree:

- **A5** — `RetentionLifecycle`, `SubstrateArchive`, `SubstrateRetentionManager`
  (`src/main/java/com/utdmod/tension/`). Four-state lifecycle (ACTIVE/DORMANT/EXPIRED/ARCHIVED),
  lossless archive, bounded `step(ctx, budget, nowTick)` with persisted cursor.
  **Limitation:** `productionDefault()` is non-enforcing (`maxResident = 0`, `UNBOUNDED` archive) and
  the manager is **not yet invoked from the tick loop**; the retention pass is infrastructure only.
- **A6** — `TickBudget`, `TickBudgetDiagnostics` (`src/main/java/com/utdmod/core/`). Per-subsystem
  ceilings, non-binding aggregate cap (sum of finite ceilings = 21,313), deferral/rejection
  accounting, cadence-gated bounded log line. Wired at `TensionServerTick.onEndServerTick`
  (`begin`/`recordDuration`/`maybeLog`) and via `record(...)` from `RegionManager.refresh`,
  `RegionDiagnosticsManager.refresh`, `tickWraithSpawns`, `tickSerpentSpawns`.
- **A7.1** — wraith candidate rebuild replaced with a resumable `WraithCandidateRebuild`
  (`WRAITH_CANDIDATE_SCAN_BUDGET = 256` positions/tick; previous candidate list kept until the new
  one completes → no partial visibility).
- **A7.3** — `RegionDiagnosticsManager.refresh` replaced synchronous full rebuild with a resumable
  `RefreshJob` (`DEFAULT_SCAN_BUDGET = 512` entries/tick); `CACHE` replaced only on completion.
- **D** — `RegionManager.refresh` steps the pre-existing resumable `RegionDiscoveryJob`
  (4096 nodes / 16384 edges per call), retains the previous published snapshot until atomic commit,
  aborts the in-flight job at `SERVER_STOPPING`.
- **B / C** — **no production source was modified.** The `DirtyIntegrationQueue` remains
  observability-only; interpretation still reads the live working map.

New production source files created by this programme (untracked, see `REPOSITORY_PRESERVATION.md`):
`TickBudget.java`, `TickBudgetDiagnostics.java`, `RetentionLifecycle.java`, `SubstrateArchive.java`,
`SubstrateRetentionManager.java`. New harness: `Awe9PerformanceEvidence.java`.

### 2.2 Tested `[TEST]`

- **A5** — `SubstrateRetentionManagerTest` (lifecycle transitions, bounded pass, archival integrity,
  duplicate suppression, deterministic order, restore).
- **A6** — `TickBudgetTest` (`record` never truncated; `tryConsume` clamps and records deferral;
  reset per tick).
- **A7.1** — `WraithSpawnBoundingTest` (cadence, budget, deterministic order, no force-load).
- **A7.3** — `RegionDiagnosticsBoundedWorkTest` (in-flight refresh, no partial publication, budget).
- **D** — `RegionDiscoveryJobTest` (12) + `RegionDiscoveryBoundedWorkTest` (10) = **22 tests, 0 failures**.
- **Cross-system regression (§14)** — see §4; **1,376 tests, 0 failures**.

Tests **NOT RUN** (recorded, not claimed as PASS): the B post-wiring regression (B5) and C's required
tests — both gated on the unapplied production switch (OD-02).

### 2.3 Differentially verified

Per `A8_DIFFERENTIAL_VERIFICATION_REPORT.md`:

| Changed path | Reference | Strength |
|---|---|---|
| D region discovery | legacy `runToCompletion()` single-shot walk | **STRONG** (`assertCommitEquals` + harness `equivalent=true`) |
| B dirty-candidate integration | full-scan `FULL` reference | **STRONG evidence** (7 scenarios × 3 variants) — but switch `[BLOCKED]` |
| Global integrated chain | pre-programme AWE-7 digest | **STRONG** (byte-identical) |
| A7.3 region diagnostics | legacy synchronous full-scan (removed in place) | **WEAK** (documented gap) |
| A7.1 wraith rebuild | legacy synchronous full-state rebuild (removed in place) | **WEAK** (documented gap) |
| A6 scheduler budget | n/a (accounting only) | Behaviour-preserving by construction |

Global numerical differential: `runAwe7Validation` →
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS integrated_chain=PASS live_minecraft=NOT EXERCISED`;
isolated `AWE7_ISOLATED_NUMERICAL.csv` / `AWE7_ISOLATED_SUMMARY.txt` are **byte-identical** to the
frozen pre-programme evidence.

**Not exercised (gaps, disclosed):** region merge/split pressure; queue saturation.

### 2.4 Performance measured `[MEASURED]`

`AWE8_FINAL_SCALE_CAMPAIGN.md` / `AWE8_RAW_MEASUREMENTS.csv` (`scale/raw_samples.csv`, 1,264 rows).
All four required scale points ran (16 / 64 / 256 / 1,024 regions).
Integrated headless batch (median / p95 / p99 / max, ms): 16 → 16.11/58.07/79.66/79.66;
64 → 20.99/44.20/58.92/58.92; 256 → 66.46/215.85/260.92/260.92; 1,024 → 165.91/229.89/305.19/305.19.
Per-region step: 1007.16 / 327.95 / 259.61 / 162.02 µs (sub-linear). Allocation per batch:
0.859 / 3.42 / 13.19 / 52.23 MB. Environment: OpenJDK 17.0.17, Linux 6.17.4, 4 processors,
heap 2,051,014,656 B; warm-up 8, steady-state 40 samples; single process.

**These are headless component-batch timings, not live MSPT/TPS.** The harness exercises the real
production component logic but mocks the Minecraft world interface and does not include Fabric
`ServerTickEvents` dispatch, real `ServerWorld` sampling, disk I/O or real block mutation.

### 2.5 Owner-approved

**None.** No owner decision was obtained during this programme. Specifically not approved:
OD-01 (MSPT threshold), OD-02 (dirty-integration divergence tolerance + production switch),
OD-09 (AWE-3 guard disposition), OD-10 (AWE-8 preservation anomaly disposition).

### 2.6 Blocked `[BLOCKED]`

| Blocker | Effect |
|---|---|
| **OD-02** unapproved | B production switch unapplied → C unimplemented → interpretation (PRE-07) and integration candidate collection (PRE-09 #5) remain unbounded |
| **OD-01** unapproved | No MSPT threshold; AWE-9 gate cannot be an unconditional PASS; A5 cardinality enforcement left unbounded |
| **OD-09** disposition pending | PRE-21 open |
| **OD-10** disposition pending | PRE-22 open |
| OD-01 / OD-10 authoritative decision records | **not recovered**; must not be reconstructed |

### 2.7 Runtime-unverified `[RUNTIME-UNVERIFIED]`

No Minecraft client or server was launched at any point. Live MSPT, live backlog/queue-depth, live
retention populations, live actuator cost and live region churn behaviour remain unverified. B-27
remains unauthorized.

---

## 3. AWE-9 gate verdict

`AWE8_GATE_VERDICT.md` and `AWE9_FINAL_CLOSURE_REPORT.md` both record **INCOMPLETE** — not PASS
(PRE-07 unresolved; queue-depth measurement `[BLOCKED]`; no OD-01 threshold) and not FAIL (no set
requirement was measured and shown violated).

---

## 4. Cross-system regression (check.txt §14)

`[TEST]` `./gradlew --offline test` → **BUILD SUCCESSFUL**; JUnit XML aggregate across
`build/test-results/test/*.xml` = **suites=173, tests=1,376, failures=0, errors=0, skipped=0**.

Scope covered via the existing suites named in `INITIAL_SOURCE_AND_EVIDENCE_AUDIT.md` §7 and the
Phase-G companion suites (JustQuests, Scriptor, Jade, native mob service): substrate evolution;
memory and depth; transport; region formation/continuity; region merge/split; ecological succession;
endogenous coupling; ecological memory/depth feedback; environmental actuators; disturbance and
recovery; public state snapshots; public actuation API; event subscriptions; source-registry
reconciliation; the three companion adapters; native mob-conditioning service; persistence;
scheduler lifecycle; restart behaviour.

The mob-conditioning default was **preserved OFF**; it was not enabled. No completed companion
integration work was altered.

---

## 5. Outstanding owner decisions (check.txt §13 / §16)

| ID | Subject | Status | Consequence |
|---|---|---|---|
| OD-01 | MSPT threshold at a loaded-region count | Proposal only (`A6_OD01_THRESHOLD_PROPOSAL.md`) | No threshold; gate cannot PASS; PRE-20 `[BLOCKED]` |
| OD-02 | Dirty-integration divergence tolerance | Not approved (`B_OD02_APPROVAL_RECORD.md`) | B/C unapplied; PRE-07/09/11/12/13 `[BLOCKED]` |
| OD-09 | AWE-3 historical guard | Disposition proposal (`OD09_AWE3_GUARD_DISPOSITION.md`) | PRE-21 `[BLOCKED]` |
| OD-10 | AWE-8 preservation anomaly | Investigation (`OD10_AWE8_PRESERVATION_INVESTIGATION.md`) | PRE-22 `[BLOCKED]` |
| OD-01/OD-10 records | Authoritative definitions | **Not recovered** | Require owner clarification; not reconstructed |

No decision was invented, inferred from historical reports, or adopted from a suggested value.

---

## 6. Readiness verdict (check.txt §18)

# NOT READY

Rationale (spec-literal): the NOT READY definition is *"One or more mandatory engineering,
correctness, retention, scheduler or performance requirements remain unresolved."* The following
mandatory requirements remain unresolved:

1. **PRE-07 — interpretation still performs an unbounded full-state scan.**
   `[SRC]` `InterpretationService.interpretWorld` iterates `data.getSubstrateStatesView().entrySet()`
   every 5-tick epoch (`InterpretationService.java:28`). Spec §7 forbids a second, independent dirty
   queue, so this can only be closed through Workstreams B/C, which are `[BLOCKED]` on OD-02.
2. **PRE-09 — bounded substrate integration candidate collection unresolved.**
   `[SRC]` `ChunkTensionData.collectLoadedIntegrationCandidates` still scans all retained state
   (inventory row #5); gated on OD-02.
3. **Performance gate not PASS.** Spec §12: *"If OD-01 remains unapproved, the AWE-9 gate cannot
   receive an unconditional PASS."* OD-01 is unapproved; PRE-19 live MSPT is **NOT VERIFIED**.
4. **Retention production wiring absent** (A5 is infrastructure only; enforcement is OD-gated).

**This is not a claim of demonstrated defect.** Every completed bounded-work path measured within
its configured budget; no set requirement was measured and violated. The blockers are
owner-decision-gated, not engineering failures. It would be **CONDITIONALLY READY** only if the
residual items were non-critical evidence/decision items; because PRE-07 is a mandatory bounded-work
requirement, the spec-literal verdict is NOT READY.

**Path to CONDITIONALLY READY / READY FOR OWNER AUTHORIZATION:** resolve OD-02 (approve tolerance,
wire B, complete C → closes PRE-07/09/11/12/13), approve and record OD-01, disposition OD-09 and
OD-10, then re-run the scale campaign and record live backlog metrics against the approved threshold.

B-27 remains unauthorized. No Minecraft execution occurred.

---

## 7. Honesty statement

`[RUNTIME-UNVERIFIED]` No Minecraft client/server was launched; no world or instance was modified.
No historical manifest was refreshed; no hash was rewritten to force a pass. No historical evidence
was deleted or regenerated to make inventories match. No `git reset/clean/stash/checkout/branch/
commit/push` was executed. Production source **was** modified by this programme (see
`REPOSITORY_PRESERVATION.md`); the repository is therefore not claimed to be unchanged. The
programme does not manufacture an unconditional PASS; the readiness verdict is NOT READY.
