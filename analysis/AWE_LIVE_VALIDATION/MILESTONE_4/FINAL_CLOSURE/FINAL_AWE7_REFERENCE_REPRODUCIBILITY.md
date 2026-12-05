# AWE-7 Reference Reproducibility

**Date**: 2026-12-05  
**Repository**: defect-correction-baseline @ a63713e  
**Historical digest**: `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`  
**Candidate digest**: `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362`

---

## Two independent runs

Both runs used:
- Production classes from the current dirty working tree
- Corrected harness seed A=0.005 (Awe7Evidence.seedSubstrate)
- `memoryFormationThreshold = 0.012` (D-1 fix)
- Authorization gate `activation <= CALM_ACTIVATION_MAX (0.03)` (D-9 fix)
- 60 integration steps, STEP_TICKS=20, BASE_TICK=6000
- Same deterministic execution ordering

| Run | Command | Output | state_digest | verdict |
|---|---|---|---|---|
| Run 1 | `./gradlew runAwe7Validation` | `FINAL_CLOSURE/awe7_run1/` | `a642c663…` | PASS 37/0/1 |
| Run 2 | `./gradlew runAwe7Validation` (after historical restore) | `FINAL_CLOSURE/awe7_run2/` | `a642c663…` | PASS 37/0/1 |

**Both runs produce exactly the same digest.**

## Numerical identity

```
diff awe7_run1/numerical.csv awe7_run2/numerical.csv
(empty — byte-identical)
diff awe7_run1/numerical.csv AWE7_DIVERGENCE_RESOLUTION/corrected_run/numerical.csv
(empty — byte-identical)
```

Three independent runs all produce byte-identical numerical output.

## Timing variance (non-deterministic, expected)

`chain.csv` and `performance.csv` contain ns/step timing measurements that differ between runs. This is expected; timing is non-deterministic by JVM design. All numerical rows and all check verdicts are identical.

## Historical evidence

```
diff -r /tmp/AWE7_VALIDATION_backup analysis/AWE7_VALIDATION
(empty — byte-identical)
```

The historical evidence at `analysis/AWE7_VALIDATION/` is byte-identical to its backup before and after all runs. No historical file was overwritten.

## Reproducibility verdict

**PASS** — The candidate digest `a642c663…` is reproducible. Three independent runs (preceding investigation run + run1 + run2) all produce identical numerical output and the same digest.
