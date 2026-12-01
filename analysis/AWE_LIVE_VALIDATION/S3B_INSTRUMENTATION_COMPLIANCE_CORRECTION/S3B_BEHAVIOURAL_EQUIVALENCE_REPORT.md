# S3-B Instrumentation Compliance Correction — Behavioural Equivalence Report

Spec §10 requires demonstrating that the compliance correction does **not** change simulation
behaviour, and running 12 listed verification checks, with two hard invariants (AWE-7 digest and
`numerical.csv`). This correction is **instrumentation-only**: it changes *how telemetry is
persisted and what it records*, never *what the simulation computes*.

Status: **PASS** — both invariants match; the full and focused suites pass with zero failures.

---

## 1. The nine behaviours §10 requires to be unchanged

| # | Behaviour | Basis for "unchanged" | Result |
|---|---|---|---|
| 1 | Succession decisions | `SuccessionModel.java` not in the changed-file set; ladder inputs unchanged; Level-A on/off scenario bit-identical (existing test retained) | unchanged |
| 2 | Disturbance accumulation / consumption | `LocalEcologyState.consumeFreshDisturbance()` semantics untouched; observability reads `freshDisturbance()` only | unchanged |
| 3 | Neighbour-pressure gating (Rule N) | spread-only gate in `SuccessionModel.java` untouched; instrumentation reads pre-gate/after-gate values only | unchanged |
| 4 | Recovery support | `requireEnergy*` / support values not modified; correction adds recording only | unchanged |
| 5 | Regeneration | regeneration bootstrap not modified; AWE-7 chain unchanged | unchanged |
| 6 | Ground-restoration eligibility / action selection | Req-B adds **not-evaluated** records at the existing decision points; no branch condition, threshold or action selection altered | unchanged |
| 7 | AWE-5 gate decisions | `MIN_VEGETATION_CONDITION` gate logic unchanged; `Awe5Trace` observation-only | unchanged |
| 8 | Scheduler selection and cadence | Req-D records `SELECTED_EXECUTED` / `SELECTED_SKIPPED` / `SELECTION_NOT_SELECTED` at the existing boundary; `REGION_STEP`, `CHUNKS_PER_REGION`, ranking and budget untouched | unchanged |
| 9 | Persistence semantics | Req-A changes only *telemetry* disk-write strategy; `snapshotLocalForPersistence` / NBT key semantics untouched | unchanged |

Structural basis for all nine: every correction is guarded by `SuccessionTelemetry.enabled()` /
`SemanticTelemetry.isEnabled()`; the disabled path allocates nothing and emits nothing; no branch
condition, threshold, ordering, RNG draw or scheduler decision is modified
(`S3B_NONBLOCKING_WRITER_REPORT.md`, `S3B_GROUND_RESTORATION_ACCOUNTING_REPORT.md`,
`S3B_TERRAIN_PERSISTENCE_OBSERVABILITY_REPORT.md`, `S3B_SCHEDULER_COVERAGE_REPORT.md`).

---

## 2. The twelve §10 checks

| # | Check | Command / evidence | Result |
|---|---|---|---|
| 1 | Full offline Gradle test suite | `./gradlew cleanTest test --offline` → `logs/FULL_SUITE_RUN.log` | **179 classes / 1462 tests / 0 failures / 0 errors / 0 skipped** — PASS |
| 2 | Focused ecological + instrumentation suites | `./gradlew cleanTest test --offline --tests <7 classes>` → `logs/FOCUSED_SUITE_RUN.log` | **7 classes / 57 tests / 0/0/0** — PASS |
| 3 | Telemetry schema & serialization tests | `S3BInstrumentationTelemetryTest` (18 tests incl. schema/serialization) | PASS |
| 4 | Queue saturation / overflow tests | `S3BInstrumentationQueueOverflowTest` (2) + `S3BNonBlockingPersistTest#saturationDoesNotBlockProducerAndOverflowIsCounted` | PASS |
| 5 | Writer failure tests | `S3BNonBlockingPersistTest#writerFailureIsVisibleAndRecordsAreAccountedNotLost` | PASS |
| 6 | Shutdown / drain tests | `S3BNonBlockingPersistTest#acceptedEventOrderingIsPreservedAcrossCleanShutdown` (drain within `PERSIST_DRAIN_TIMEOUT_MILLIS`) | PASS |
| 7 | Event ordering tests | `S3BNonBlockingPersistTest` (order preserved for accepted records) | PASS |
| 8 | Production call-site coverage tests | `S3B_PRODUCTION_CALLSITE_COVERAGE.md` + production-driven tests | PASS (see that report for the documented residual limits) |
| 9 | Behavioural-equivalence checks | Level-A on/off scenarios in `S3BInstrumentationTelemetryTest` | PASS (bit-identical, delta == 0.0) |
| 10 | Isolated AWE-7 digest comparison | direct `Awe7Evidence` run under a disposable `user.dir` → `logs/AWE7_ISOLATED_RUN.log`, `logs/AWE7_ISOLATED_HASHES.txt` | **PASS**, digest `a0163ec5…` MATCH |
| 11 | `numerical.csv` SHA-256 comparison | isolated output + repository copy hashed | **MATCH**, `2d06b18f…` |
| 12 | Build and source provenance checks | `S3B_INSTRUMENTATION_BUILD_PROVENANCE.md` (this package), HEAD `6a997755…` | PASS |

---

## 3. Hard invariants (§10)

| Invariant | Expected | Observed | Result |
|---|---|---|---|
| AWE-7 state digest (`D_determinism,state_digest`) | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` | identical | **MATCH** |
| `numerical.csv` SHA-256 | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` | identical | **MATCH** |

AWE-7 run summary (isolated, disposable output dir; the repository `analysis/AWE7_VALIDATION/`
was **not** written to): `checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS
integrated_chain=PASS`. The historical `analysis/AWE7_VALIDATION/numerical.csv` was re-hashed after
the run and still equals `2d06b18f…`.

Because both invariants match, the §10 stop condition ("if either changes, stop and report") is
**not** triggered.

---

## 4. Scope honesty

- The on/off comparison is performed at the **unit/fixture level** using the existing test
  infrastructure. The live-server on/off comparison for terrain/actuator/scheduler/persistence
  outputs still requires launching Minecraft and deploying a JAR, both forbidden by §14; it is
  **not** claimed here and remains deferred to a separately-authorized live stage.
- The Req-A async writer is *telemetry infrastructure*, not simulation code; its equivalence
  obligation is that it never changes simulation output, which §3 above and the AWE-7/system
  invariants establish.

---

## 5. Verdict

All nine §10 behaviours are unchanged; all twelve §10 checks were executed and pass; both hard
invariants match. **§10 behavioural equivalence: PASS** within the authorized offline scope.
