# AWE-6 — Validation Report

**Stage:** AWE-6 — Persistence and Dormant Evolution
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Final commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (no commit was created)
**Date:** 2026-11-19
**Final verdict:** **PASS for engineering and headless production-path validation. Live unload/reload,
world-save continuation, real block placement, player-visible observation and live TPS are
NOT EXERCISED.**

---

## 1. Scope

Validation covers the AWE-6 deliverables in `demo/slim/uul` §AWE-6 and the numerical/equivalence
requirement in §9.3/§13.6:

1. persistent environmental process state;
2. relevant regional history persistence;
3. last simulation timestamp;
4. bounded dormant integration;
5. retention-policy integration;
6. safe migration.

Required tests: save/reload, unload/reactivate, active-vs-dormant equivalence, long dormant
intervals, repeated unload/reload, state migration, pruning/retention, no duplicate initialization.

Acceptance: *unloaded regions retain and advance autonomous histories without force-loading chunks.*
The headless evidence exercises the operator and persistence contract. A real chunk unload/reload and
a real server restart are only possible in a live server and are reported `NOT EXERCISED`.

---

## 2. Result summary

| Category | Verdict |
|---|---|
| Bounded dormant operator (plan, slice, deferral, determinism) | **PASS** |
| Active-versus-dormant equivalence | **PASS** |
| Long dormancy resilience | **PASS** |
| Save/reload and continuation | **PASS** |
| Migration of legacy timestamps | **PASS** |
| Retention policy (persistent / transient / live) | **PASS** |
| No force-load, no unloaded block access, no dormant block write | **PASS** (structural) |
| No duplicate initialization / duplicate catch-up | **PASS** |
| AWE-2 / AWE-2.5 / AWE-4 / AWE-5 behaviour preserved | **PASS** (AWE-3 harness has 2 non-behavioural guard failures; §8) |
| Full test suite | **PASS** (1,131 tests, 0 failures) |
| Reference / arithmetic / parity gates | **PASS** (16/16, 14/14, 28/28) |
| Real chunk unload/reload and server restart | **NOT EXERCISED** |
| Live TPS / player-visible gameplay | **NOT EXERCISED** |
| AWE-7 / AWE-8 | **NOT IMPLEMENTED** (out of scope) |

---

## 3. Evidence inventory

`analysis/AWE6_VALIDATION/` (every file has a sibling `.sha256`):

| File | Rows | Content |
|---|---:|---|
| `experiments.csv` | 49 | E1–E15 verdicts |
| `lifecycle.csv` | 13 | unload/reload, long dormancy, deferred remainder |
| `numerical.csv` | 11 | bounds, equivalence deltas, determinism |
| `persistence.csv` | 9 | round trip, continuation, migration, reset, size, schema |
| `retention.csv` | 4 | persistent/transient retention |
| `performance.csv` | 11 | headless timings and unit size |
| `configuration.csv` | 10 | bounds, clock base, schema |
| `not_implemented.csv` | 6 | live and future-stage non-claims |
| `SUMMARY.txt` | — | machine-readable headline |

Headline: `checks=49 pass=48 fail=0 not_exercised=1 verdict=PASS`.

Reproduce with `./gradlew runAwe6Validation --offline`.

---

## 4. Experiment results

### E1 — Bounds and plan (`PASS`, 6/6)

- zero / same-tick / non-monotonic inputs produce no work;
- a 20-tick interval is one slice and `nextTick == lastTick + 20`;
- the 30 s AWE-2 horizon is exactly one slice;
- a 1 h interval processes exactly 120 s in 240 slices and reports `remainingTicks`;
- slice size never exceeds 0.5 s;
- the same input produces a field-identical plan.

### E2 — Numerical behaviour under long dormancy (`PASS`, 6/6)

After 24 simulated hours of catch-up:

```
E = [0.0157012, 0.0165924, 0.0274815, 0.8192067, 0.1695374, 0.2374427, 0.4211663]
cover = 0.8789818   soilMaturity = 0.9959888
```

All components finite and in `[0,1]`; the cover partition stays ≤ 1; a zero state remains an exact
fixed point; a null context returns `0.0` and mutates nothing.

### E3 — Active versus dormant equivalence (`PASS`, 2/2)

Two reference integrations of the same seeded unit over 1 simulated hour:

| Reference active cadence | Max absolute delta vs dormant | Tolerance | Verdict |
|---|---:|---:|---|
| 0.5 s (production substep) | **0.0** | `1e-12` | PASS |
| 1.0 s (AWE-2 minimum interval) | **2.3338689642e-4** | `5e-3` | PASS |

Tolerance justification: the dormant plan is a composition of the exact production slice
(environment then succession at 0.5 s), so against the 0.5 s active cadence it is bit-identical.
Against a 1 s cadence both schemes are first-order in δ; the observed difference is 2.3e-4 over
3,600 s, and the 5e-3 bound leaves ≈21× headroom while still rejecting any regime change. The
dormant path is deliberately the *finer* of the two, so it cannot be criticised as a coarse
approximation.

### E4 — Long dormancy (`PASS`, 6/6)

| Absence | Invocations | Result |
|---|---:|---|
| 1 h | 30 | completes, finite, bounded |
| 24 h | 720 | completes, finite, bounded |
| 7 d | 5,040 | completes, finite, bounded |

Invocation count is `ceil(seconds / 120)`, confirming a fixed per-call budget rather than growing
work.

### E5 — Repeated unload/reload (`PASS`, 3 headless + 1 NOT EXERCISED)

Ten cycles of "advance 10 simulated minutes → NBT round trip". Final state is bit-identical to a
reference that never reloads (`maxDelta = 0.0`), and the world-time timestamp survives every cycle
(`envtick = 120500`). A real server unload is `NOT EXERCISED`.

### E6 — Deferred remainder (`PASS`, 3/3)

A 200 s interval is processed as two invocations (120 s + 80 s), total 200.0 s; the cursor lands
exactly on the requested end tick; the resulting state is bit-identical to 400 × 0.5 s production
slices. No time is lost or double-counted.

### E7 — Determinism (`PASS`, 1/1)

Two independent replays over 1 simulated hour with disturbance and propagule pressure produce equal
environment arrays, equal succession state, and equal NBT.

### E8 — Persistence and migration (`PASS`, 8/8)

- NBT byte round trip: `maxDelta = 0.0`, `envtick`, `tick`, disturbance and `tbase` preserved;
- save/restore continuation: both copies advanced 10 simulated minutes, `maxDelta = 0.0`;
- legacy NBT (no `tbase`): timestamp cleared to `0`, environment still initialized, soil identical;
- `copy()` preserves the timestamp; `reset()` clears it and returns to a world-time base;
- a `RegionPersistentState` root with one `localUnits` entry round trips with the timestamp intact;
- serialized unit: **352 bytes** uncompressed; schema stays **2**.

### E9 — Retention (`PASS`, 2 + 2 rows)

Past the 6000-tick grace window with no live regions, an initialized unit is retained and an
uninitialized unit is evicted. Both reported as PASS in `retention.csv`.

### E10 — Safety source scan (`PASS`, 5/5)

- `DormantEvolution` contains no `setBlockState`, `Blocks.`, `FieldActuator`, `ServerWorld`,
  `getChunk`, `ChunkTicket`, `addTicket`, `setChunkForced`, or `actuate`;
- production sources contain no force-load or ticket API;
- the live loop still guards with `isChunkLoaded` before `stepLocalEcology`.

### E11 — No duplicate initialization (`PASS`, 1/1)

After evolution, `EnvironmentalInitialization.ensureInitialized` returns `false` and leaves the
state unchanged.

### E12 — AWE-3 coupling (`PASS`, 3/3)

An evolved dormant unit produces a bounded, non-zero `EndogenousSource`; an uninitialized unit
produces exactly `NONE`. Dormant advancement therefore feeds the existing substrate coupling without
bypassing it.

### E13 — AWE-4 spatial invariants (`PASS`, 3/3)

Litter flux remains antisymmetric, the 30 × 1 s partition equals one 30 s step, and propagule
pressure stays within its bound. AWE-6 changed none of these equations.

### E14 — AWE-5 separation (`PASS`, 2/2)

`EcologicalVegetationActuator` still has exactly one `world.setBlockState(` call site. The dormant
operator contains no actuator or block-write symbol. Dormant state advancement cannot substitute for
AWE-5 mutation.

### E15 — Size (`PASS`, 1/1)

`LocalEcologyState` uncompressed NBT is 344 bytes without a disturbance record (352 with one). The
`tbase` marker accounts for the 12-byte growth versus AWE-2.5's 332.

---

## 5. Unit tests

Four new test classes, 21 tests, all passing:

| Class | Tests |
|---|---:|
| `DormantEvolutionTest` | 9 |
| `LocalEcologyStateTimeBaseTest` | 5 |
| `RegionEcologyPersistentRetentionTest` | 4 |
| `RegionEcologyDormantStepTest` | 3 |

Full suite: **1,131 tests, 0 failures, 0 errors, 0 skipped** (AWE-5: 1,110). No existing test was
modified or removed.

---

## 6. Gates

| Gate | Result |
|---|---|
| `./gradlew test` | **PASS** — 1,131 / 0 failures |
| `verifyReference` | **PASS** — 16/16 |
| `verifyPhase2Arithmetic` | **PASS** — 14/14 |
| `verifyProductionParity` | **PASS** — 28/28 fixtures |
| `runAwe6Validation` | **PASS** — 49 checks, 0 failures, 1 NOT EXERCISED |

Production parity reports `maxAbs ≤ 5.551e-17` and `maxRel ≤ 8.153e-15` across all 28 fixtures.

---

## 7. AWE-2..AWE-5 regression reruns

Run in a disposable copy of the working tree (`/tmp/opencode/awe6-regression`) so that historical
`analysis/AWE*_VALIDATION/` evidence in the repository was never rewritten.

| Harness | Verdict | Comparison with historical evidence |
|---|---|---|
| AWE-2 | **PASS** | `experiments.csv` and `trajectories.csv` **byte-identical** |
| AWE-2.5 | **PASS** | only `serialized_bytes` differs, 332 → **344** (the new `tbase` key); every S1–S10 numeric row, trajectory, audit, scenario and parameter row identical |
| AWE-3 | **FAIL (35/37)** | two stage-scoped guards, no behavioural check fails — see §8 |
| AWE-4 | **PASS (59/59)** | only `SP18_performance` timing rows differ; all conservation, control, configuration, spatial-flux and check verdicts identical |
| AWE-5 | **PASS (90 checks, 0 failures)** | only `V14_performance` timing rows differ; all mapping, mutation, scenario, reachability and not-implemented rows identical |

The AWE-2.5 `serialized_bytes` change is the expected, documented cost of the migration marker. It is
a metadata row, not a dynamical result.

---

## 8. AWE-3 harness deviation (reported honestly)

The AWE-3 harness is a historical stage artifact that asserts its own stage did not alter earlier
artifacts. Against the AWE-6 tree it reports **`checks=37 failures=2 verdict=FAIL`**:

1. `C12_awe25_regression.production_sources_unchanged` — hashes `SuccessionProcess.java` and
   `SuccessionState.java` against `AWE25_MANIFEST.sha256`. `SuccessionProcess.java` was changed by
   **AWE-4** (documented overload), not by AWE-6, so this guard was already violated before AWE-6.
2. `C13_persistence.no_new_nbt_keys` — asserts the key set is exactly
   `[dist, env, envtick, s, tick, type]`. AWE-6 adds `tbase`; the AWE-6 persistence report documents
   its purpose, bounds, default, migration, copy/reset and continuation tests. The assertion encodes
   the AWE-2.5 schema, which AWE-6 is chartered to extend.

All 35 other checks pass, including `ecology_nbt_round_trip`, substrate round trip, long-term
boundedness, and the AWE-2/AWE-2.5 functional invariants. The harness was **not edited and its
evidence was not refreshed**. AWE-6 does not claim this harness passes; it claims the two failing
assertions are stage-scoped and that no dynamical behaviour changed, which the AWE-2.5 rerun
supports at row level.

---

## 9. Historical manifests

Verified with `sha256sum -c`, never regenerated:

| Manifest | Result | Mismatches (all explained) |
|---|---|---|
| `AWE2_MANIFEST.sha256` | 18/22 | status file, `LocalEcologyState.java` (`tbase`), `RegionEcologyManager.java` (dormant integration), `build.gradle` (new task) |
| `AWE25_MANIFEST.sha256` | 23/28 | the same four plus `SuccessionProcess.java` (pre-existing AWE-4 overload) |
| `AWE3_MANIFEST.sha256` | 35/39 | status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java` (AWE-5 allowlist, pre-existing), `build.gradle` |
| `AWE4_MANIFEST.sha256` | 30/34 | status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java`, `build.gradle` |
| `AWE5_MANIFEST.sha256` | 31/34 | status file, `RegionEcologyManager.java`, `build.gradle` |

No historical manifest was refreshed to make it match. Every mismatch is a file that a later,
documented stage legitimately changed.

---

## 10. Frozen campaigns

| Campaign | Result |
|---|---|
| `validation/UTD_ROAD_ECOLOGY_CLOSURE/` | **125/125 OK** |
| `validation/UTD_ROAD_ECOLOGY_RESIDUALS_20261118/` | **18/18 OK** |
| `validation/UTD_ECOLOGICAL_VISUAL_20261117/` | **98/99 OK** |

The visual campaign's single mismatch is the untracked mutable `tools/logs/latest.log`, which
predates AWE-2.5 and was neither caused nor "fixed" here. `git diff HEAD -- validation` is empty.

---

## 11. Git preservation

| Check | Result |
|---|---|
| Baseline HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Final HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Commit / push | none |
| Reset / clean / stash / revert / checkout | none |
| Pre-existing stashes | 2, untouched |
| Deleted or renamed unrelated files | none |
| Minecraft launched / user world modified | no |
| Historical evidence overwritten | no (regression harnesses ran in a disposable copy) |

---

## 12. Limitations

1. **No live Minecraft.** Chunk unload/reload, server restart, world-save continuation, block
   placement, rendering and player observation are `NOT EXERCISED`.
2. **No live TPS claim.** `performance.csv` is a headless operator benchmark.
3. **Dormancy is simulated time.** A stopped server does not advance world time; the interval after
   restart is the recorded world-time difference.
4. **Hard-cap loss window.** Beyond 32768 retained units, an evicted persistent unit can lose at
   most one persistence interval of unsaved in-memory evolution. Bounded and documented.
5. **Legacy saves skip one interval.** A pre-AWE-6 timestamp is cleared rather than compared with
   world time; the first post-upgrade interval is not fabricated.
6. **AWE-3 harness guard failures** are reported as `FAIL`, not converted to `PASS`.
7. **No empirical calibration.** Tolerances bound numerical disagreement; they are not fitted to
   live gameplay.

---

## 13. Final verdict

AWE-6 is **engineering-complete and headless-production-path complete**. Unloaded ecological units
retain a world-time baseline, are retained as durable history, and advance through the existing
AWE-2/AWE-2.5 operators in bounded, deterministic slices with an explicit deferred remainder. The
full suite is green (1,131 tests), all reference/arithmetic/parity gates pass, the AWE-6 harness has
49 checks with 0 failures (48 PASS, 1 NOT EXERCISED), and AWE-2/2.5/4/5 behaviour is unchanged at row
level. The AWE-3 historical harness reports 2 stage-scoped guard failures and is reported as such.
Nothing about live Minecraft, real chunk unloading, world saves, player-visible results or TPS is
claimed.
