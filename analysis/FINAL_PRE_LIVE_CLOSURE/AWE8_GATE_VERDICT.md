# AWE-8 / AWE-9 Gate Verdict (post-remediation re-run)

Programme: `POST_G_COMPLETION_PROGRAMME — Final Engineering Closure`, Workstream P
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Campaign: `AWE8_FINAL_SCALE_CAMPAIGN.md` · raw: `AWE8_RAW_MEASUREMENTS.csv` / `scale/scaling.csv`

---

## Verdict

# INCOMPLETE

The re-run scale campaign executed cleanly at 16, 64, 256 and 1,024 regions on the remediated
production code, and the bounded sub-processes it exercises now behave as bounded. However, **at
least one mandatory bounded-work requirement is still unresolved and one required owner decision is
outstanding**, so the gate cannot be PASS. It is not FAIL: no criterion was measured and shown to
violate a set requirement (no numeric limit exists to violate).

Tags: `[MEASURED]` executed measurement · `[SRC]` source-verified · `[BLOCKED]` owner decision
outstanding · `[RUNTIME-UNVERIFIED]` needs the live campaign.

---

## 1. Required scales executed

`[MEASURED]` All four required scale points (16, 64, 256, 1,024) ran. No scale point was skipped, so
"cannot be executed" does not apply to any scale. (check.txt §12, PRE-18.)

## 2. Measurement requirements — coverage

| Required measurement | Status | Evidence |
|---|---|---|
| Average / P95 / P99 / max tick cost | `[MEASURED]` (headless batch) | `scale/scaling.csv` integrated rows |
| Per-subsystem execution time | `[MEASURED]` | `scale/scaling.csv` component rows |
| Per-subsystem work units | `[MEASURED]` | `scale/workload.csv` |
| Aggregate scheduler work | `[MEASURED]` | A6 `TickBudget` accounting; `A6_GLOBAL_SCHEDULER_REPORT.md` |
| Queue depth / oldest backlog / growth-recovery | `[BLOCKED]` | A6 observability exists; production dirty-queue consumption is `[BLOCKED]` on OD-02 |
| Sustained memory | `[MEASURED]` (proxy) | `post_gc_used_heap`, `post_gc_heap_delta_from_preload` rows |
| Allocation pressure | `[MEASURED]` | `integrated_thread_allocation` rows |
| Disk persistence cost | `[MEASURED]` (in-memory NBT only) | persistence rows |
| Restart and reload behaviour | `[MEASURED]` (headless) | deserialize rows; full restart is `[BLOCKED]`/`[RUNTIME-UNVERIFIED]` |
| Actuator dispatch count and cost | `[MEASURED]` (count; cost diagnostic) | `workload.csv`; actuator rows |
| Retained substrate-state cardinality | `[MEASURED]` | `workload.csv` substrate-state column |
| Active / dormant / expired / archived counts | Partial | active/dormant in `workload.csv`; expired/archived `[BLOCKED]` (A5 engine unwired) |
| Region rebuild duration and per-tick work | `[MEASURED]` (unit/test) | `D_RESUMABLE_REGION_REBUILD_REPORT.md` |
| Integration and interpretation throughput | `[MEASURED]` (headless) | `integrated_regions_per_second` rows |
| Environment / warm-up / repetitions / adapter | `[MEASURED]` | `scale/harness_notes.txt` |

## 3. Mandatory bounded-work criteria

`[SRC]` From the A7 bound ledger (`A7_BOUNDED_EXECUTION_REPORT.md:60-72`):

| Criterion | Status |
|---|---|
| Wraith spawning no longer performs unbounded full-state scans (PRE-06) | **PASS** — resumable rebuild, 256 positions/tick |
| Region diagnostics no longer perform unbounded full-state scans (PRE-08) | **PASS** — 512 entries/tick, resumable |
| Region rebuild resumable + atomic (PRE-14/15) | **PASS** — `RegionDiscoveryJob.step`, prior snapshot retained |
| Global scheduler budgets + observability (PRE-04/05) | **PASS** |
| Retention/cardinality engine (PRE-02/03) | **PASS (engine)** — bounded `step(budget)`; not yet wired into the retention call site |
| Interpretation no longer performs unbounded full-state scans (PRE-07) | **BLOCKED** — `InterpretationService.interpretWorld:28` still full-scan; depends on B/C |
| Integration candidate collection bounded (PRE-09 #5 / B) | **BLOCKED** — `collectLoadedIntegrationCandidates` still full-scan; depends on OD-02 |

## 4. Why not PASS

1. **PRE-07 is unresolved.** `[SRC]` `InterpretationService.interpretWorld` still iterates
   `data.getSubstrateStatesView().entrySet()` every 5-tick epoch, and integration candidate
   collection still scans all retained state. Spec §7 forbids a second, independent dirty queue, so
   this path cannot be closed without Workstreams B and C, which are `[BLOCKED]` on OD-02.
2. **The required measurement "queue depth / oldest backlog / growth-recovery" is `[BLOCKED]`.**
   `[SRC]` The dirty-integration queue is not consumed by production (Workstream B `[BLOCKED]`), so a
   live backlog cannot be measured.
3. **No numeric threshold is approved.** `[BLOCKED]` check.txt §12: "If OD-01 remains unapproved, the
   AWE-9 gate cannot receive an unconditional PASS." No threshold was invented. (PRE-20.)
4. **Owner decisions outstanding.** `[BLOCKED]` OD-01, OD-02, OD-09, OD-10, plus the missing
   authoritative OD-01/OD-10 decision records (PRE-20/21/22).

## 5. Why not FAIL

`[MEASURED]` No set requirement was measured and found violated. Every mandatory criterion is either
PASS, `[BLOCKED]` on an owner decision, or not-yet-evidenced — none is demonstrably failed. The
remediated bounded sub-processes (wraith, diagnostics, region rebuild, global metrics) measured
within their configured budgets.

## 6. Conditions to move to PASS

1. Resolve OD-02; complete B production wiring and C completed-epoch interpretation (closes PRE-07/09, PRE-11/12/13).
2. Approve and record an OD-01 MSPT threshold, then measure against it.
3. Disposition OD-09 and OD-10 (see `OD09_AWE3_GUARD_DISPOSITION.md`, `OD10_AWE8_PRESERVATION_INVESTIGATION.md`).
4. Re-run this campaign and record live backlog metrics.

## 7. Honesty statement

`[RUNTIME-UNVERIFIED]` No Minecraft client/server was launched; no world was modified; B-27 remains
unauthorized. This verdict does not manufacture a PASS, does not lower thresholds after seeing
results, and does not hide the blocked/unverified criteria.
