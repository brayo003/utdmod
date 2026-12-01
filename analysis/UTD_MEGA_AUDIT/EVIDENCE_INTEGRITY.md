# Evidence and Manifest Integrity Findings

Checks were read-only (`sha256sum -c`) from repository root. No historical manifest was modified.

| Evidence manifest | Result | Observed condition |
|---|---|---|
| AWE-0 `analysis/AWE1_INITIALIZATION/AWE_0_MANIFEST.sha256` | FAIL | 23 manifest entries point to `analysis/AWE_ZERO_INPUT/...` or root-level analysis files absent at those paths; evidence currently appears nested under `analysis/AWE1_INITIALIZATION/AWE_ZERO_INPUT/`. This is a path/layout mismatch in historical manifest/evidence, not repaired. |
| AWE-1 `analysis/AWE1_INITIALIZATION/AWE1_MANIFEST.sha256` | FAIL | Listed `analysis/AWE1_INITIALIZATION_REPORT.md` is absent at the manifest path; one source/test digest mismatch. Existing file is nested as `analysis/AWE1_INITIALIZATION/AWE1_INITIALIZATION_REPORT.md`. |
| AWE-2 `analysis/AWE2_MANIFEST.sha256` | FAIL | Four digest mismatches, including programme status, ecology source and `build.gradle`; files exist but differ from manifest hashes. |
| AWE-2.5 `analysis/AWE25_MANIFEST.sha256` | FAIL | Five pre-existing digest mismatches in status/source/build artifacts. |
| AWE-3 `analysis/AWE3_MANIFEST.sha256` | FAIL | Four digest mismatches including `ReferenceSelfTest.java` and `build.gradle`. |
| AWE-4 `analysis/AWE4_MANIFEST.sha256` | FAIL | Four digest mismatches including status/ecology/reference/build files. |
| AWE-5 `analysis/AWE5_MANIFEST.sha256` | FAIL | Four digest mismatches including status, build, reference harness and ecology manager. |
| AWE-6 `analysis/AWE6_MANIFEST.sha256` | FAIL | Two digest mismatches: programme status and `build.gradle`. |
| AWE-7 `analysis/AWE7_MANIFEST.sha256` | PASS | All listed report, harness and evidence hashes verified in the preceding continuation and again during this audit. |

These results do not establish when mismatched files changed or who changed them. The tree was already extensively dirty at audit start. No mismatch is attributed to this audit. AWE-7’s raw evidence remains intact. AWE-7 report says 37 PASS, 0 FAIL and 1 NOT EXERCISED; digest reproduction was not performed in this theory/mod audit.
