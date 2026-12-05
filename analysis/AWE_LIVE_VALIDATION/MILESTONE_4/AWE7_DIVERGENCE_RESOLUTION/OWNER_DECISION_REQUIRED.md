# Owner Decision Required

**Date**: 2026-12-05  
**Classification**: Owner decision — new AWE-7 reference digest requires explicit approval

---

## Decision required

The AWE-7 numerical digest has changed from the historical baseline due to owner-approved production corrections (D-1, D-9 fixes, 2026-12-03). The harness has been corrected to exercise the updated gate semantics. The corrected run passes all 37 exercisable checks.

**The owner must decide whether to adopt the new digest as the reference.**

---

## Evidence summary

| Item | Historical | Corrected |
|---|---|---|
| Digest | `a0163ec5…` | `a642c663…` |
| All checks pass | Yes (at `6a997755`) | Yes (at dirty `a63713e`) |
| Evaluations | 9 | 9 |
| Authorization gate | `memory >= 0.04` | `activation <= 0.03` |
| Seed scenario | A=0.20 (freshly active) | A=0.005 (historically disturbed, now calm) |
| `memoryFormationThreshold` | 0.02 | 0.012 |

---

## Options

### Option 1 — Adopt the corrected digest (recommended)

Replace the AWE-7 reference digest in `analysis/AWE7_MANIFEST.sha256` and `analysis/AWE_LIVE_MANIFEST.sha256` with `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362`.

The corrected run evidence is in `MILESTONE_4/AWE7_DIVERGENCE_RESOLUTION/corrected_run/`.

**Justification**: The digest changed because of owner-approved D-1 and D-9 corrections to the production substrate and authorization semantics. The corrected harness seed represents the scenario the corrected gate was designed to authorize. All 37 checks pass and the run is deterministic.

### Option 2 — Reject the working-tree corrections

Revert the D-1 and D-9 fixes, restore the historical production equations, and re-run. The original digest `a0163ec5…` would be restored. This is inadvisable — the D-1/D-9 fixes resolve documented production defects.

### Option 3 — Defer

Leave `analysis/AWE7_MANIFEST.sha256` unchanged until a formal re-baselining milestone is conducted. The corrected harness and evidence remain preserved for that event.

---

## What was NOT changed and requires no decision

- The harness correction (`seedSubstrate` A=0.005) is an authorized test-infrastructure change. It does not require owner approval beyond this record.
- The 1,659-test regression suite passes with 0 failures.
- Historical evidence is intact.
- No production equation, coefficient, or threshold was changed during this investigation.
