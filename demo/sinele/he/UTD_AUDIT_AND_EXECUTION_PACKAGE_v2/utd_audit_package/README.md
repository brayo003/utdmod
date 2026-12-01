# UTD forensic audit package

This package is a source-backed audit and proposed implementation contract, not a claim that production code has already been corrected.

## Main artifacts
- `UTD_ARCHITECTURE_AND_MATH_AUDIT.md` — 1,524-line architecture decision contract, source audit, defects, reproducible experiments, acceptance tests and 2026-10-27 recheck addendum.
- `KIRO_EXECUTION_PROMPT.md` — bounded implementation workflow with a read-only reconciliation phase, approval gates and acceptance criteria.
- `ANTIGRAVITY_EXECUTION_PROMPT.md` — independent verifier-first prompt; implementation requires explicit approval.
- `utd_reproducibility.py` + `results/utd_reproducibility_results.json` — isolated-cell equation transcription and synthetic event schedule.
- `utd_spatial_reproducibility.py` + `results/utd_spatial_reproducibility_results.json` — spatial source-equation transcription, finite-grid Jacobian and seeded no-input run. Requires Python 3 and NumPy.
- `verify_package.py` — sanity checks for report consistency, reproducibility invariants and anonymized telemetry row counts. It is not a Java test.
- `evidence/` and `data/` — archived source material and extracted telemetry where included.

## Reproduce
From this directory:

```bash
python3 utd_reproducibility.py
python3 utd_spatial_reproducibility.py
```

The first script uses only the Python standard library. The second uses NumPy for the eigenvalue calculation. Both are independent Python transcriptions of the uploaded source defaults, not Java/Fabric execution.

## Source identity
The uploaded `utd_java_src.zip` SHA-256 is `68e7b402b8be0d082d8cd2ec446450aa2693bc70da7f8e8ccbc6837713a73238`. It contains 196 `src/main/java` Java files and 31 `src/test/java` Java files. It has no Gradle wrapper/build files, so a Java build/test run is not claimed. The ZIP has no Git metadata; public GitHub `main` is a different, older reference and must not overwrite the user's actual working tree.

## Status
No production Java source was changed. P0 spatial stability and event-ingestion defects remain implementation blockers. Architecture decisions in the report are the target contract and require owner approval where indicated.
