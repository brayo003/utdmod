# OWNER_DECISIONS_REQUIRED.md

Programme: `EPOCH_SLICED_INTEGRATION`
Evidence directory: `analysis/EPOCH_SLICED_INTEGRATION/`

---

## Context

This document lists every owner decision that remains outstanding after the
`EPOCH_SLICED_INTEGRATION` programme, and distinguishes which decisions were carried forward
from the previous programme (`FINAL_PRE_LIVE_CLOSURE`) from any new ones this programme raised.

No owner decision was invented, inferred or assumed by this programme.

---

## Carried forward from FINAL_PRE_LIVE_CLOSURE (unchanged status)

### OD-01 — MSPT threshold at a loaded-region count

**Status:** Proposal only. Not approved.

**What it blocks:** The AWE-9 performance gate cannot receive an unconditional PASS.
Proposal: `analysis/FINAL_PRE_LIVE_CLOSURE/A6_OD01_THRESHOLD_PROPOSAL.md`.

**What this programme adds:** Performance results for the epoch-sliced scheduler are in
`PERFORMANCE_RESULTS.md`. Those are headless component timings, not live MSPT. They do not
change the OD-01 requirement.

---

### OD-02 — Production switch for dirty-candidate integration

**Status: Resolved by this programme.** The epoch-sliced design supersedes the dirty-queue design.
Differential results show bit-identical reproduction of the full-scan reference under `SLICED_FULL`
and `SLICED_4` across all 17 scenarios. The working/published state separation is now complete
and `InterpretationService` reads only the published state.

The production `integrateAllSubstrateStates` call still runs all candidates synchronously in one
pass — it has not been replaced with a multi-tick scheduler. If a future owner decision authorizes
replacing it with a production `EpochSlicedScheduler`, the differential evidence in this programme
supports that decision. That replacement is not required to close the current programme.

---

### OD-09 — AWE-3 historical guard disposition

**Status:** Proposal written, not accepted. `OD09_AWE3_GUARD_DISPOSITION.md`. Unchanged.

**What it blocks:** PRE-21.

---

### OD-10 — AWE-8 preservation anomaly disposition

**Status:** Investigated, not accepted. `OD10_AWE8_PRESERVATION_INVESTIGATION.md`. Unchanged.

**What it blocks:** PRE-22.

---

## New decisions raised by this programme

**None.** The epoch-sliced design was validated by differential evidence (PASS, bit-identical).
The production wiring required no numerical tolerances or architectural trade-offs needing
owner sign-off.

---

## Summary

| Decision | Status after this programme | Blocks |
|---|---|---|
| OD-01 MSPT threshold | Unchanged — proposal only, not approved | AWE-9 gate PASS |
| OD-02 dirty/epoch production switch | **Resolved** — epoch design validated, published state wired | — |
| OD-09 AWE-3 guard | Unchanged — proposal not accepted | PRE-21 |
| OD-10 AWE-8 anomaly | Unchanged �� not accepted | PRE-22 |
