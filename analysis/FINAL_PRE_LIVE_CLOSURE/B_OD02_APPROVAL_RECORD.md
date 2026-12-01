# B — OD-02 approval record

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: B (check.txt §8 B3/B4, §13 OD-02)
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Tag discipline: `[SRC]` · `[TEST]` · `[BLOCKED]`.

This document fulfils check.txt §8 B (`B_OD02_APPROVAL_RECORD.md`). It records the **approval
state** for the OD-02 production switch. It must not be read as owner approval.

---

## 1. What OD-02 requires

check.txt §13:

> **OD-02 — Dirty integration divergence tolerance.** Produce the differential evidence described
> in B. **Do not switch production integration without owner approval.**

check.txt §8 B3:

> Do not switch production integration to the dirty queue until the owner approves a measured
> divergence tolerance.

check.txt §8 B4 (production wiring) is explicitly gated: *"Only after approval: connect the dirty
queue to production integration."*

---

## 2. Decision history (as recorded on this tree)

| Date | Record | Content |
| --- | --- | --- |
| 2026-11-21 | `analysis/PHASE_B_DIRTY_CANDIDATE_WIRING/PHASE_B_BLOCKED.md` §2 | Owner recorded **"Staged Option C"**: *no production replacement until divergence is quantified, explained, and explicitly approved by the owner.* |
| 2026-11-21 | this programme | Differential evidence produced (`B_OD02_DIVERGENCE_EVIDENCE.md`). |

`[SRC]` "Staged Option C" is a **process** decision (investigate → quantify → explain → propose →
await approval). It is **not** a tolerance approval and does **not** authorise the production
switch.

---

## 3. Approval status

| Item | Status |
| --- | --- |
| Dependency investigation performed | **DONE** (`B_OD02_DIVERGENCE_EVIDENCE.md` §5) |
| Differential measurement produced | **DONE** (`B_OD02_DIVERGENCE_EVIDENCE.md`, `C2_DIRTY_QUEUE_DIVERGENCE.md`) |
| Divergence quantified and explained | **DONE** |
| **Owner approval of a divergence tolerance** | **NOT OBTAINED — BLOCKED** |
| Production integration switched to the dirty queue | **NOT APPLIED — BLOCKED** |

---

## 4. Why approval cannot be assumed

The measured divergence is pervasive and does not decay (see `B_OD02_DIVERGENCE_EVIDENCE.md`):
mean absolute Activation error ≈2e-2 and Baseline error ≈2.7e-2 against a seeded field of 0.030 —
i.e. ≈70–90% relative — on every scenario, for every bounded variant, with no material improvement
from widening the neighbourhood closure. This is not a small residual that a tolerance could
plausibly absorb without owner judgement about acceptable qualitative drift
(bistability/hysteresis/regional differentiation/ecological succession).

Per the programme rule (check.txt §16): *"A criterion requiring owner approval cannot be marked
PASS merely because a proposal exists."* Therefore:

- **PRE-10** (dirty integration differential evidence produced) → **PASS**.
- **PRE-11** (OD-02 owner approval obtained before production switch) → **BLOCKED**.
- **PRE-12** (dirty integration queue connected to production) → **BLOCKED**.

---

## 5. Required owner input to unblock

The owner must either:
1. approve a stated divergence tolerance and accept the resulting qualitative drift, **or**
2. direct that OD-02 be closed by retaining the full-scan reference (Option 1), **or**
3. commission a materially different bounded design (Option 2 — rotating bounded slice) with its
   own measurement.

No production source has been changed. The full-scan reference remains authoritative. `[SRC]`
