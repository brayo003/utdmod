# AWE-9 Final Closure Report

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

This report closes the AWE-9 performance-hardening gate for this programme. The programme re-opened
the AWE-9 work after the earlier AWE-9 gate closed as **INCOMPLETE** (`analysis/AWE9_VALIDATION/AWE9_FINAL_VERDICT.md`),
and implemented the remaining bounded-work architecture that did not require an unresolved owner
decision.

---

## 1. AWE-9 gate verdict

# INCOMPLETE

`[MEASURED]` See `AWE8_GATE_VERDICT.md` for the itemised `PASS` / `BLOCKED` / not-evidenced breakdown.
Multiple mandatory bounded-work requirements are now satisfied that were open at the earlier AWE-9
close; the residual blockers are an unresolved owner decision (OD-02) and a consequently unwired
production path (interpretation + integration candidate collection), plus the unapproved MSPT
threshold (OD-01).

## 2. What this programme established (delta vs earlier AWE-9 INCOMPLETE)

`[SRC]` `[TEST]` `[MEASURED]`

| Workstream | Deliverable | Status |
|---|---|---|
| A5 retention & cardinality | `A5_RETENTION_AND_CARDINALITY_REPORT.md`, `A5_RETENTION_TEST_EVIDENCE.md` | implemented (bounded engine) + tested |
| A6 scheduler budgets + observability | `A6_GLOBAL_SCHEDULER_REPORT.md`, `A6_OD01_THRESHOLD_PROPOSAL.md`, `A6_SCHEDULER_TEST_EVIDENCE.md` | implemented + tested; OD-01 proposal only |
| A7.1 wraith rebuild | `A7_FULL_TRAVERSAL_AUDIT.md`, `A7_BOUNDED_EXECUTION_REPORT.md` | `[SRC]` resumable 256/tick |
| A7.3 region diagnostics | (same) | `[SRC]` resumable 512/tick |
| A7.2 interpretation | (same) | `[BLOCKED]` on B/C (OD-02) |
| A8 execution contracts | `A8_EXECUTION_CONTRACTS.md`, `A8_DIFFERENTIAL_VERIFICATION_REPORT.md` | documented; PRE-16 PASS, PRE-17 PARTIAL |
| D resumable region rebuild | `D_RESUMABLE_REGION_REBUILD_REPORT.md`, `D_REGION_REBUILD_TEST_EVIDENCE.md` | implemented + 22 tests; PRE-14/15 PASS |
| B dirty-integration wiring | `B_DIRTY_INTEGRATION_IMPLEMENTATION.md`, `B_OD02_*`, `B_DIFFERENTIAL_TEST_EVIDENCE.md` | measured; **switch `[BLOCKED]`** (OD-02) |
| C completed-epoch interpretation | `C_COMPLETED_EPOCH_IMPLEMENTATION.md`, `C_EPOCH_TEST_EVIDENCE.md` | `[BLOCKED]` on B |
| P scale re-run | `AWE8_FINAL_SCALE_CAMPAIGN.md`, `AWE8_RAW_MEASUREMENTS.csv`, `AWE8_GATE_VERDICT.md` | run at 16/64/256/1024 |

## 3. Scale evidence headline

`[MEASURED]` Integrated headless batch median at 16 / 64 / 256 / 1,024 regions:
**16.11 / 20.99 / 66.46 / 165.91 ms**; per-region step **1007.16 / 327.95 / 259.61 / 162.02 µs**;
allocation **0.859 / 3.42 / 13.19 / 52.23 MB per batch**. Substrate integration, interpretation and
persistence scale sub-quadratically; the previously-reported 1,024-region spatial blow-up is gone
after the indexed-lookup and bounded-work remediation. These are headless batch figures, **not live
MSPT/TPS** (`AWE8_FINAL_SCALE_CAMPAIGN.md §4-6`).

## 4. Residual full-state work (the reason the gate is not PASS)

`[SRC]` Two production paths still traverse all retained state on a recurring cadence:
1. `InterpretationService.interpretWorld` (`InterpretationService.java:28`) — every 5-tick epoch.
2. `ChunkTensionData.collectLoadedIntegrationCandidates` — every 5-tick epoch (the integration
   candidate scan).

Both are coupled to Workstreams B/C and cannot be closed without the OD-02 owner decision, because the
spec forbids introducing a second, independent queue and requires the production switch to be
owner-approved. `[BLOCKED]`

One documented residual also remains: an O(N) frozen-reference copy per bounded diagnostics/region
cycle (recorded in the A7/D reports). `[SRC]`

## 5. Decisions required to close the gate

| ID | Required | Effect on AWE-9 closure |
|---|---|---|
| OD-01 | Approve an MSPT threshold | Without it the gate cannot be an unconditional PASS (check.txt §12) |
| OD-02 | Approve divergence tolerance + production switch | Unblocks B → C → PRE-07/09/11/12/13 |
| OD-09 | Disposition AWE-3 historical guard | PRE-21 |
| OD-10 | Disposition AWE-8 preservation anomaly | PRE-22 |
| OD-01/OD-10 records | Supply authoritative decision definitions | Currently **not recovered**; must not be reconstructed |

## 6. Honesty statement

`[RUNTIME-UNVERIFIED]` No Minecraft client/server was launched; no world was modified. No historical
manifest was refreshed; no hash was rewritten to force a pass. B-27 remains unauthorized. The gate is
reported as INCOMPLETE, not PASS.
