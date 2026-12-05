# Numerical Checkpoint Comparison

**Date**: 2026-12-05

AWE-7 exposes one main numerical checkpoint: per-chunk `chunk_semantics` rows in `numerical.csv`, plus the final `state_digest` aggregate. No per-step intermediate records are emitted; the 60-step trajectory is not persisted.

---

## Final state comparison (chunk 100,100 representative)

| Variable | Historical (`a0163ec5`) | Corrected (`a642c663`) | Direction | Explanation |
|---|---|---|---|---|
| deepHistory | 1.278188e-01 | 1.200725e-01 | ↓ ~6% | Lower seed A=0.005 → less depth accumulation in 60 steps |
| memory | 1.335070e-01 | 1.318151e-01 | ↓ ~1.3% | `memoryFormationThreshold` 0.02→0.012 changes formation dynamics |
| stress (ecologicalStress) | 4.774285e-01 | 4.731085e-01 | ↓ ~0.9% | Follows from different M/D trajectory |
| gradient | 6.202907e-05 | 6.168434e-05 | ↓ <1% | Spatial gradient, coherent with field values |

All values remain finite, in [0, 1], and physically consistent. The corrected values satisfy all authorization gates (deepHistory > 0.10, activation < 0.03 at run end).

---

## Digest values

| Run | Digest |
|---|---|
| Historical baseline (at `6a997755`) | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` |
| Failed pre-correction rerun (dirty tree, old seed) | `84204c360c9f7f109bcf3136c49d14adf79d52c436c380d326732de09067de66` |
| Corrected run (dirty tree, new seed A=0.005) | `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362` |

---

## Determinism verification

The corrected run reports `repeat_run_byte_identical = PASS` — running the same harness twice from the same seed produces identical output, confirming determinism.

---

## Why the corrected digest does not match the historical digest

The historical baseline was generated with:
- Seed A=0.20 (old harness seed)
- `memoryFormationThreshold = 0.02` (old production value)
- Authorization gate: `memory >= 0.04`

The corrected run uses:
- Seed A=0.005 (new harness seed — matching the corrected gate semantics)
- `memoryFormationThreshold = 0.012` (D-1 fix in dirty tree)
- Authorization gate: `activation <= 0.03`

Both the harness scenario and the production dynamics changed. The two digests represent different-but-both-valid test outcomes from different code states. The historical digest remains the reference for the baseline revision; the corrected digest is the proposed reference for the corrected working tree.

---

## Intermediate records

The AWE-7 harness does not expose per-step state. The earliest observable divergence is therefore at the first post-step semantic measurement (step 1 of 60). Based on the differential equations, any difference in A at t=0 produces a measurably different trajectory within 1 step because M formation, D accumulation, and all coupled terms depend on A.
