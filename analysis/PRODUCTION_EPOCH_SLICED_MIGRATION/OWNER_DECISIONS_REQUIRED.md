# OWNER_DECISIONS_REQUIRED.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

---

## 1. Decisions resolved by this programme

### OD-02 — Production switch from dirty-only to epoch-sliced integration

**Resolved.** The epoch-sliced design is now the production path. `ProductionEpochScheduler`
(divisor=1) is wired into `tickSubstrate`. `DirtyIntegrationQueue` no longer has candidate
authority. Differential equivalence: maxAbs = 0.0 across all 17 scenarios.

---

## 2. Decisions carried forward (status unchanged)

### OD-01 — MSPT threshold at a loaded-region count

**Status: Proposal only. Not approved.**

Proposal: `analysis/FINAL_PRE_LIVE_CLOSURE/A6_OD01_THRESHOLD_PROPOSAL.md`

This programme adds headless P99 data: at 1024 regions / 9216 chunks, P99 slice time is
75 ms (headless), which exceeds a 50 ms tick budget. At 256 regions / 2304 chunks, P99
is 18 ms, which is feasible. An owner decision on the MSPT threshold would establish the
supported region count for production deployment.

This decision still blocks an unconditional PASS for the AWE-9 performance gate.

### OD-09 — AWE-3 historical guard disposition

**Status: Proposal not accepted. Unchanged.**

Blocks: PRE-21.

### OD-10 — AWE-8 preservation anomaly disposition

**Status: Investigation complete, not accepted. Unchanged.**

Blocks: PRE-22.

---

## 3. New decisions raised by this programme

### None.

The scheduler migration, bounded publication, and interpretation copy elimination required
no numerical tolerance decisions or architectural trade-offs that need owner sign-off.
The divisor=1 default is numerically equivalent to the original synchronous path and was
adopted without a separate owner decision (it is a configuration choice, not a numerical
contract change).

---

## 4. Summary table

| Decision | Status after this programme | Blocks |
|---|---|---|
| OD-01 MSPT threshold | Unchanged — proposal only, not approved | AWE-9 gate PASS |
| OD-02 epoch-sliced production switch | **Resolved** | — |
| OD-09 AWE-3 guard | Unchanged — proposal not accepted | PRE-21 |
| OD-10 AWE-8 anomaly | Unchanged — not accepted | PRE-22 |
