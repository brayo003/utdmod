# Regression Results

**Date**: 2026-12-05

---

## AWE-7 corrected run

**Command**: `./gradlew runAwe7Validation`  
**Output**: `analysis/AWE_LIVE_VALIDATION/MILESTONE_4/AWE7_DIVERGENCE_RESOLUTION/corrected_run/`

```
checks=38  pass=37  fail=0  not_exercised=1
verdict=PASS
integrated_chain=PASS
```

Key checks:
- `actuator_decision_path_executed`: **PASS** — evaluations=9 plans=9
- `repeat_run_byte_identical`: **PASS** — sha256=a642c663...
- `state_digest`: a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362
- `block_placement`: NOT_EXERCISED (unchanged — requires real ServerWorld)
- All other 36 checks: PASS

## Full Gradle test suite

**Command**: `./gradlew test`

```
BUILD SUCCESSFUL
tests=1659  skipped=0  failures=0  errors=0
```

## Historical evidence integrity

```
diff -r /tmp/AWE7_VALIDATION_backup analysis/AWE7_VALIDATION
(empty — byte-identical)
```

numerical.csv sha256: `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`

## M1/M2/M3 invariants

- M1 disturbance bus / persistence: `DisturbanceBusTest`, `RegionPersistentStateBusTest`, `LocalEcologyStateDisturbanceTickTest` — green (within 1,659)
- M2 ecology / substrate suites — green
- M3 weather: `RegionalWeatherCoordinatorTest` (49) — green
- Harness tests (111) — green
- API tests (UTDStateProvider 11, UTDEventProvider 13, UTDActuationProvider 17, SubstrateSourceRegistry 13) — green

## Unrelated files verified unchanged

The only production or harness file modified during this investigation is `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java`. All other source files are unchanged from their pre-investigation state. No commit, stash, reset, or rebase was performed.
