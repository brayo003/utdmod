# AWE-7 Reference Adoption Proposal

**Date**: 2026-12-05  
**Status**: ADOPTED — owner approved 2026-12-05 03:35 UTC+3  
**Manifest updated**: `analysis/AWE7_MANIFEST.sha256`

---

## Decision summary

| Item | Historical | Candidate |
|---|---|---|
| Digest | `a0163ec5…` | `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362` |
| Code revision | `6a997755` (clean) | dirty `a63713e` + D-1/D-9 corrections |
| Authorization gate | `memory >= 0.04` | `activation <= 0.03` |
| Seed scenario | A=0.20 (freshly active chunk) | A=0.005 (historically disturbed, now calm) |
| AWE-7 result | 36 PASS / 1 FAIL (evaluations=0) | 37 PASS / 0 FAIL (evaluations=9) |
| Reproducible | Yes | Yes — 3 independent runs, numerical output byte-identical |

---

## Why the digests differ

Confirmed by the 4-way attribution matrix (see `NUMERICAL_ATTRIBUTION_MATRIX.md`): the digest change is caused by the **seed scenario correction alone**.

- threshold=0.020, seed=0.005 → `a642c663…` (Row C)
- threshold=0.012, seed=0.005 → `a642c663…` (Row D — candidate)

The D-1 `memoryFormationThreshold` change (0.020→0.012) has zero numerical effect at A=0.005 because activation at 0.005 is below both thresholds, producing zero memory formation drive regardless. Rows C and D are byte-identical.

---

## What adopting the candidate means

The AWE-7 scenario will test a "historically disturbed, now calm" chunk — the scenario the D-9 gate was designed to authorize. The historical evidence at `analysis/AWE7_VALIDATION/` is not deleted; it remains a record of the earlier implementation and scenario. Its digest `a0163ec5…` remains valid for revision `6a997755`.

---

## Proposed manifest changes

**File**: `analysis/AWE7_MANIFEST.sha256`

The following lines must change. Do not apply until owner approves.

```
# REMOVE (historical):
f4ee705cd7aefb61a9041412b6b5f68ca9af8dce28ee3a1488b49cb25468f0fb  analysis/AWE7_VALIDATION/SUMMARY.txt
a4b35fc8874c3bea616ef86b2b13bb7e1ade9874e3fe12cb82504b94519bab56  analysis/AWE7_VALIDATION/causality.csv
97ee4f72df7c25bf2413332d001bfbdd53eba67ebce7078eecdbd67d6ae0c07e  analysis/AWE7_VALIDATION/configuration.csv
2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba  analysis/AWE7_VALIDATION/numerical.csv
d7ed0e8912c3d0e07ef9be9a6e290cc9e63279acd34ee7aee85fd10dea082807  analysis/AWE7_VALIDATION/persistence.csv
89b5687a5117b08f47fbd7af6683ebb357b1c713eb104b4c903b3648282c5fc3  simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java

# REPLACE WITH (corrected — stable hashes only):
f4ee705cd7aefb61a9041412b6b5f68ca9af8dce28ee3a1488b49cb25468f0fb  analysis/AWE7_VALIDATION/SUMMARY.txt  [unchanged]
94e463982bc3e494a49db5463de4f827082f5f0c2338226620743a382e380647  analysis/AWE7_VALIDATION/causality.csv
e80e733009c50c01c55cfa54091bc4f93bb0ae623f9c08e5830b19b6e7392e97  analysis/AWE7_VALIDATION/configuration.csv
3895538526486075d586d58cbf72aef61c091c67ee834cb8210fd995572f45ae  analysis/AWE7_VALIDATION/numerical.csv
fe6b082ef27adf30fd07735bbe50f17a04aa69b14112cca226070690fbaeeab7  analysis/AWE7_VALIDATION/persistence.csv
4655bd24bae78232625ea4137686a13cb141f993c0914bdfd9dc4e96db832cb1  simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java
```

**Note**: `chain.csv` and `performance.csv` contain ns/step timing that varies between runs. At adoption time, run `./gradlew runAwe7Validation` once to produce a designated reference copy of `analysis/AWE7_VALIDATION/`, then hash all files for the manifest. `numerical.csv` will always be `3895538526…`.

---

## Evidence location

| Artifact | Path |
|---|---|
| Run 1 evidence | `FINAL_CLOSURE/awe7_run1/` |
| Run 2 evidence | `FINAL_CLOSURE/awe7_run2/` |
| Previous corrected run | `AWE7_DIVERGENCE_RESOLUTION/corrected_run/` |
| Attribution matrix | `FINAL_CLOSURE/NUMERICAL_ATTRIBUTION_MATRIX.md` |
| Historical evidence (preserved) | `analysis/AWE7_VALIDATION/` |

---

## Owner response options

**Approve**: Reply with explicit approval. The manifest will be updated, `analysis/AWE7_VALIDATION/` replaced with the corrected run output, and M4 verdict becomes `M4_CLOSED — AWE7_REFERENCE_ADOPTED`.

**Defer**: Historical reference remains active. M4 verdict is `M4_ENGINEERING_CLOSED — HISTORICAL_REFERENCE_PRESERVED`. M5 may proceed under this verdict.

**Reject**: State the reason. If the D-9 gate semantics are to be reverted, that is a separate owner-directed production change outside this proposal's scope.
