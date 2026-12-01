# D — AWE-9 Closure Documentation (Gate Status + Owner-Decision Registry)

**Workstream:** D (AWE-9 closure documentation)
**Specification:** `check.txt` workstream list ("Workstream D: AWE-9 closure documentation
(OD-01/02/09/10, gate status)")
**Date:** 2026-11-21
**Execution mode:** Headless documentation only. No Minecraft launch. Git read-only.

Scope is the closure *record*: the authoritative AWE-9 gate status, the owner decisions that gate it,
and an explicit reconciliation of which AWE-9 acceptance criteria the POST_G_COMPLETION_PROGRAMME
moved. This document does not re-run or overwrite any AWE-9 evidence under `analysis/AWE9_VALIDATION/`.

---

## 1. Authoritative AWE-9 gate status

Source of record: `analysis/AWE9_VALIDATION/AWE9_FINAL_VERDICT.md` and `ACCEPTANCE_MATRIX.csv`.

**Verdict: INCOMPLETE.** `[SRC]`

The AWE-9 roadmap contained no numeric performance threshold and none was invented. The gate fails on
the *production bounded-work architecture* criteria (mandatory scheduler budgets, resumable
integration/connectivity, and a substrate retention/admission policy), not on the localized
optimizations that were completed. `AWE9_FINAL_VERDICT.md` records that "the overall gate is
**INCOMPLETE**, despite the localized fixes and scaling improvement."

## 2. Owner-decision (OD) registry

| ID | Subject | Status | Source of record |
|----|---------|--------|------------------|
| OD-01 | *Not recovered from the current tree.* | **NOT RECOVERED** — owner clarification required | — |
| OD-02 | Numerical divergence policy | **DECIDED — "Staged Option C"** (2026-11-21). No production replacement of the full-scan substrate integrator until divergence is quantified, explained, and the owner approves stated tolerances. | `PHASE_B_DIRTY_CANDIDATE_WIRING/PHASE_B_BLOCKED.md` §2; measured in `C2_DIRTY_QUEUE_DIVERGENCE.md` |
| OD-03 | Integration epoch visibility | **DECIDED — Option A** (previous completed epoch only; two-layer published/working state with an epoch id). | `PHASE_B_DIRTY_CANDIDATE_WIRING/PHASE_B_BLOCKED.md` §2 |
| OD-04 | Region rebuild — atomic publication | **DECIDED & IMPLEMENTED.** Region state remains the previous published snapshot until an atomic commit. | `PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/OD04_PLACEHOLDER.md`; implemented in `C1_BOUNDED_REGION_DISCOVERY.md` |
| OD-06 | Mob-conditioning API exposure | **OPEN.** Mob conditioning is not exposed through the public API (deferred item D4). | `api/DEFERRED_API_WORK.md` (D4); `A4_DEFERRED_API_DECISIONS.md` |
| OD-09 | Historical-provenance guard | **CONSTRAINT (acknowledged).** Legitimate subsequent source changes make a historical hash manifest mismatch; the historical manifest must not be rewritten. | `check.txt` §D3 log entry; observed against `AWE9_MANIFEST.sha256` |
| OD-10 | *Not recovered from the current tree.* | **NOT RECOVERED** — owner clarification required | — |

> **Note on OD-01 / OD-10.** The workstream title enumerates OD-01/02/09/10, but OD-01 and OD-10 do not
> appear in any recovered artifact (source, report, directive, or session log) on this tree. Per the
> project's no-fabrication rule they are recorded as **not recovered** rather than reconstructed.
> OD-02, OD-03, OD-04, OD-06 and OD-09 are documented above with their sources.

## 3. Reconciliation: which AWE-9 acceptance criteria the programme moved

The AWE-9 `ACCEPTANCE_MATRIX.csv` (19 rows) was written before this programme. This table records
only the rows whose status changed, with the programme evidence. Unlisted rows are unchanged.

| AWE-9 criterion | Prior status | Now | Evidence |
|-----------------|--------------|-----|----------|
| Region connectivity jobs resumable | FAIL | **PASS** | `C1_BOUNDED_REGION_DISCOVERY.md` — `RegionManager.refresh` now advances a persisted `RegionDiscoveryJob` by an explicit per-refresh budget with OD-04 atomic publication. |
| (new) Recurring Wraith/serpent scans bounded | (not a matrix row; part of "ordinary tick" FAIL) | **PASS (scoped)** | `C4_WRAITH_SERPENT_BOUNDING.md` — `tickWraithSpawns` bounded to `WRAITH_SCAN_BUDGET=64`/world; serpent presence scan bounded. |
| Full Gradle regression suite passes | PASS (1,137) | **PASS (1,345)** | `G_DETERMINISM_AND_PERFORMANCE.md` §1 — 170 suites, 1,345 tests, 0 failures (1,346 including this workstream's E test). |
| AWE-7 deterministic replay preserved | PASS | **PASS (re-confirmed)** | `G_DETERMINISM_AND_PERFORMANCE.md` §2 — digest `a0163ec5…` byte-identical. |
| No unloaded chunk force-loading | INCONCLUSIVE | **INCONCLUSIVE (structural proof added)** | `B_COMPANION_INTEGRATION_VERIFICATION.md` §4 — Jade provider proven never to call `getChunk(...)`. Runtime still unverified. |

### 3.1 Criteria that remain unmet

These are the reasons AWE-9 stays **INCOMPLETE**; none are silently resolved by the programme:

- **Ordinary tick has no complete retained-state traversal — still FAIL.** The full-scan substrate
  integration and interpretation (`TensionServerTick.tickSubstrate`) remain O(N) and are deliberately
  **frozen under OD-02** (`C4_RECURRING_SCAN_INVENTORY.md` rows 2–3).
- **Integration candidates discovered incrementally — still FAIL.** Same freeze; `C2` quantifies the
  divergence a dirty-only scheduler would introduce and recommends a tolerance, but production is not
  switched.
- **Per-invocation work bounded (incl. internal cost) / unified scheduler budget — still FAIL.**
  No global production budget exists (OD-01 territory; not recovered).
- **Deferred backlog progresses and remains stable — NOT EXERCISED.** No deferred-work scheduler exists.
- **Substrate retention/admission/archive policy — still FAIL.** No cardinality cap or archive layer.
- **Retention-under-overflow, persistence continuation, disk cost, long-run memory, live MSPT —
  INCONCLUSIVE / NOT EXERCISED.** All require a live server or a sustained run, both out of scope
  here (`[RUNTIME-UNVERIFIED]`).

## 4. Closure statement

- The **programme** (POST_G_COMPLETION_PROGRAMME) is closed: it bounds the region-discovery and
  Wraith/serpent scans, documents the remaining recurring scans, verifies companion integrations and
  isolation, and re-confirms determinism/regression with byte-identical AWE-7 output.
- The **AWE-9 gate** remains **INCOMPLETE**, blocked on: (a) an owner-approved divergence tolerance
  for the OD-02 frozen full-scan integration, (b) a unified scheduler budget/backlog (OD-01, not
  recovered), and (c) a lossless substrate retention/admission policy.
- Two decisions (OD-01, OD-10) cannot be resolved from the tree and require owner input.

## 5. Evidence tags

- `[SRC]` gate verdict, acceptance rows, and OD statements are read from the cited files on this tree.
- `[TEST]` the moved regression/determinism rows cite executed JUnit XML and the isolated AWE-7 run.
- `[INFER]` the status-delta table cross-references the programme's own reports.
- `[RUNTIME-UNVERIFIED]` every criterion requiring a live server or sustained run.
