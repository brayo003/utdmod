# AWE-8 Regression and Historical Validation Report

## Results

The Gradle test task and validation tasks ran with Gradle 8.6, Java 17, offline cache and no build-file edits. Validation outputs were directed to `/tmp/awe8-regression` by a temporary Gradle init script. The AWE-8 harness remains under `analysis/AWE8_VALIDATION/harness`.

| Validation | Result |
|---|---|
| Full Gradle test suite | 1,131 tests; 0 failures, 0 errors, 0 skipped; 148 XML suite files |
| AWE-1 initialization | PASS; 231 rows |
| AWE-2 | PASS; 60 experiment rows, 41 trajectory rows |
| AWE-2.5 | PASS; 114 experiments, 84 trajectories, 38 audits, 29 parameters |
| AWE-3 | FAIL; 37 checks, 2 failures |
| AWE-4 | PASS; 59 checks |
| AWE-5 | PASS; 90 experiments, 0 failures |
| AWE-6 | 48 PASS, 0 FAIL, 1 NOT EXERCISED |
| AWE-7 | 37 PASS, 0 FAIL, 1 NOT EXERCISED |
| Reference arithmetic | PASS after harness relocation; independent self-test 16/16 |
| Phase 2 arithmetic | PASS; 14 checks |
| Production parity | PASS; 28 fixtures |
| Phase 3 regions | PASS; 13 fixtures, 21 refreshes, 441 comparisons |
| Phase 3 paths | PASS; 16 fixtures, 631 comparisons |
| Phase 3 actuators | PASS; 4 fixtures, 71 comparisons, 9 catalog entries |
| Phase 3 events | PASS; 10 pathways, 311 checks |
| Phase 3 persistence | PASS; 12 cases, 98 checks |
| Phase 3 experiment framework | PASS; 14 experiments, 179 checks |
| Combined Phase 3 | PASS; zero module failures |

## AWE-3 historical guard failures

1. `C12_awe25_regression.production_sources_unchanged`: stage guard hashes no longer match the later repository source state. This is a historical provenance guard, not an AWE-8 production edit; AWE-8 did not modify production source.
2. `C13_persistence.no_new_nbt_keys`: later AWE persistence includes `[dist, env, envtick, s, tbase, tick, type]`, so the old assertion that no new keys exist does not hold against subsequent-stage state.

Both failures are reported; historical tests were not changed or suppressed.

## AWE-7 replay and evidence

Replay: 38 checks, 37 PASS, 0 FAIL, 1 NOT EXERCISED. Digest matches supplied baseline:

`a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`

Runtime timing artifacts `chain.csv` and `performance.csv` naturally differ. Deterministic numerical and causal checks match. The existing AWE-7 manifest verified 8/8 entries; no historical evidence was modified.

## Scope limits

Tests and headless harnesses do not establish live Fabric execution, successful actual block placement, Minecraft TPS/MSPT, or scientific validity. The combined Gradle run initially tripped the reference guard when the new harness was temporarily located in the guarded reference source directory. It was moved to this evidence folder and reference validation then passed. No guard or historical test was changed.
