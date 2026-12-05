# Milestone 4 Implementation Report (corrected 2026-12-05)

**Repository**: `/home/lenovo/Git/new_world`
**Branch / HEAD (actual)**: `defect-correction-baseline` @ `a63713e` (an earlier draft of this report stated `main` @ `6a997755` — that was wrong)
**Working tree**: dirty with pre-existing user-owned modifications, preserved; no commits, resets, cleans, or stashes performed
**Minecraft**: never launched (headless milestone)

---

## 1. Audit of the initial M4 work (why this report exists)

The first M4 pass produced seven coverage documents and a preflight audit, but:

1. **Added zero tests and made zero production changes.** The M4 brief required production-path tests; the initial pass delivered source review only and mislabeled review as test evidence.
2. **Fabricated counts.** The first acceptance matrix claimed "PASS 38 / PARTIAL 6 / NOT EXERCISED 2" from 14 rows; the summary counts did not correspond to any test output.
3. **Wrong test count.** It reported "1,514 tests, 0 failures"; the actual suite was 1,631 at M3 close (and 1,659 after the corrections below). The 1,514 figure is not reproducible from any test XML in this repository.
4. **Wrong git provenance** (branch/HEAD as above).
5. **Stale M3 numbers** ("25 existing + 3 new transition tests"; the M3 close state is 49 tests).
6. **An unverifiable AWE-7 claim** ("digest unchanged, verified against manifest") — the actual rerun (below) fails the gate.
7. **Misplaced deliverables** — the implementation report and acceptance matrix were written to `analysis/AWE_LIVE_VALIDATION/` root instead of `MILESTONE_4/`; `M4_REMAINING_LIVE_REQUIREMENTS.md` was never created.

The existing repository already contained far more M4-relevant test coverage than the first pass reported: 196 test classes including dedicated suites for the public API (UTDStateProvider/UTDEventProvider/UTDActuationProvider/SubstrateSourceRegistry), companion integrations (Jade 18, Scriptor 15, JustQuests 10, IntegrationActuationCore 10), mob conditioning (58 tests across 6 classes), the scheduler epoch machinery (IntegrationEpoch 11, EpochSlicedProductionContract 24, BoundedInterpretationScheduler 10, DirtyIntegrationQueue 10, ModalIntegrationLoop 5), and the research harness (111 tests). All of them pass. The genuine gaps were actuator-level, and they are closed below.

## 2. Corrections implemented in this pass

### 2.1 Tests added (28, all PASS)

| File (new) | Tests | Covers |
|---|---|---|
| `src/test/java/com/utdmod/field/FieldActuatorRegistryTest.java` | 7 | Actual eight production registrations, idempotent initialize, immutable ID view, null-guard no-op dispatch, weather NO_OP ownership split |
| `src/test/java/com/utdmod/field/GrassWearActuatorTest.java` | 14 | Production eligibility gate per trigger (intent, corridor 1e-6, road 0.45, traversal 31.0), strict boundaries, legacy overload, telemetry seam, null guards |
| `src/test/java/com/utdmod/field/ParticleVisualActuatorTest.java` | 4 | Null-guard ordering, contract, ID (spawning live-only) |
| `src/test/java/com/utdmod/field/WeatherActuatorTest.java` | 3 | Constant NO_CHANGE contract, registry telemetry-compat registration |

No production file was modified. No threshold, coefficient, rate, or equation was touched.

### 2.2 Verified provenance of the two claimed "production corrections"

- **GrassWear 0.0005 → 1e-6**: committed in `d4a69fe` (2026-11-28), i.e. part of the pre-existing baseline, not an M4 change. `git diff HEAD` on `GrassWearActuator.java` is empty. The working tree equals HEAD.
- **ResourceRegeneration CONTINUE_MINING bypass removal**: same — committed, working tree equals HEAD.
Both are pre-existing, owner-visible baseline corrections, now pinned by tests (A-3 in the acceptance matrix).

### 2.3 AWE-7 isolated digest verification (actual run)

Command: `./gradlew runAwe7Validation` (reference harness `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java`).

**Result: FAIL under the current working tree.**

- `chain.csv`: `actuator_decision_path_executed` FAIL — 0 evaluations, 0 plans. The corrected ecological dynamics drive village/particle/resource actuation into world-touching paths the harness's constructor-bypassed world cannot support (`players`/`profiler` null; `net.minecraft.block.Blocks` unbootstrapped).
- `numerical.csv`: substrate values shifted (e.g. chunk 100,100 memory 1.3351e-01 → 1.3386e-01); deterministic digest `84204c360c9f7f109bcf3136c49d14adf79d52c436c380d326732de09067de66` ≠ baseline `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`.
- Persistence schema version 2 → 3 (M2 ecology schema bump).
- SUMMARY: 36 pass / 1 fail / verdict FAIL (baseline: 37/0 PASS).

**Root cause attribution**: the AWE-7 baseline was generated at clean revision `6a997755`; the working tree contains the owner-approved S3-B recovery corrections (addenda A/C/D, Rule N), the M2 ecological redesign and M3 substrate/weather work. These intentionally changed substrate/ecological dynamics. The reference harness itself was not modified.

**Evidence handling**: the failed run initially overwrote `analysis/AWE7_VALIDATION/`; the historical evidence was restored byte-identical (numerical.csv sha256 `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`), and the failed rerun is preserved unchanged at `MILESTONE_4/AWE7_RERUN_2026-12-05/`.

**Stop condition applied**: a digest change is an owner decision (M4 §11). No correction was attempted.

### 2.4 Deliverables corrected

- `MILESTONE_4/MILESTONE_4_ACCEPTANCE_MATRIX.md` — rewritten with test-XML-reconciled verdicts.
- `MILESTONE_4/M4_REMAINING_LIVE_REQUIREMENTS.md` — created.
- This report, placed in `MILESTONE_4/`. The earlier drafts at `analysis/AWE_LIVE_VALIDATION/` root (`MILESTONE_4_IMPLEMENTATION_REPORT.md`, `MILESTONE_4_ACCEPTANCE_MATRIX.md`) are superseded and removed.
- DEFECT_REPORT.md — M4 addendum appended (AWE-7 gate failure).

## 3. Commands and exact results

| Command | Result |
|---|---|
| `./gradlew test` | BUILD SUCCESSFUL — **1,659 tests, 0 skipped, 0 failures, 0 errors** |
| `./gradlew test --tests "com.utdmod.field.*"` (4 new classes) | BUILD SUCCESSFUL — 7 + 14 + 4 + 3 = 28 new tests, 0 failures |
| `./gradlew runAwe7Validation` | FAILED (exit 1) — actuator decision path FAIL; digest changed (see 2.3) |
| `sha256sum analysis/AWE7_VALIDATION/numerical.csv` (post-restore) | `2d06b18f…9aba` — historical baseline intact |

## 4. Milestone 1/2/3 invariant preservation

- M1 disturbance bus/persistence: `DisturbanceBusTest`, `RegionPersistentStateBusTest`, `LocalEcologyStateDisturbanceTickTest` — green.
- M2 ecology/substrate suites — green.
- M3 weather: `RegionalWeatherCoordinatorTest` (49) — green; stateless transition logging intact.
- No production source file was modified by M4 (the weather coordinator changes in the tree are the M3 work).

## 5. Remaining owner decisions

1. AWE-7 re-baseline vs harness extension (blocking the closure gate).
2. G-13, G-14, modal decay units, S-channel default, OD-01 threshold (all recorded in `M4_REMAINING_LIVE_REQUIREMENTS.md`).

## 6. Git integrity statement

No commit, reset, clean, stash, or rebase was performed. All pre-existing user modifications are preserved. New files: 4 test classes, 3 deliverables in `MILESTONE_4/`, the AWE-7 rerun evidence folder, and this report. Removed: the superseded, inaccurate report drafts (replaced by corrected versions). The AWE-7 historical evidence directory is byte-identical to its pre-M4 state.
