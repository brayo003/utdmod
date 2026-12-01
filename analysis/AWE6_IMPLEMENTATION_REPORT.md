# AWE-6 — Implementation Report

**Stage:** AWE-6 — Persistence and Dormant Evolution
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (no commit created)
**Date:** 2026-11-19
**Design:** `analysis/AWE6_ARCHITECTURE.md`

---

## 1. Summary

AWE-6 makes unloaded ecological units retain and advance an autonomous history without loading
their chunks. It does this by:

1. moving the local-ecology timestamp onto **Minecraft world simulation time**;
2. adding a **bounded dormant catch-up operator** around the existing AWE-2 and AWE-2.5 processes;
3. retaining **initialized** local units past the transient cache grace window;
4. migrating legacy session-counter timestamps **safely** with an additive NBT marker.

No new simulation model, persistence store, scheduler, or block-write path was introduced.

---

## 2. Change inventory

| File | Type | Change |
|---|---|---|
| `src/main/java/com/utdmod/ecology/DormantEvolution.java` | **new** | Bounded, world-free dormant catch-up planner/operator |
| `src/main/java/com/utdmod/ecology/LocalEcologyState.java` | modified | Additive `tbase` clock marker; legacy migration; copy/reset support |
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | modified | Production step now uses `DormantEvolution`; world-time clock; persistent retention; duplicate-catch-up guard |
| `src/test/java/com/utdmod/ecology/DormantEvolutionTest.java` | **new** | 9 operator/bounds/determinism tests |
| `src/test/java/com/utdmod/ecology/LocalEcologyStateTimeBaseTest.java` | **new** | 5 clock-base and migration tests |
| `src/test/java/com/utdmod/ecology/RegionEcologyPersistentRetentionTest.java` | **new** | 4 retention-policy tests |
| `src/test/java/com/utdmod/ecology/RegionEcologyDormantStepTest.java` | **new** | 3 production-seam guard tests |
| `simulation_lab/reference/java/com/utdmod/ecology/Awe6Evidence.java` | **new** | Headless evidence harness (`E1`..`E15`) |
| `build.gradle` | modified | `runAwe6Validation` JavaExec task |
| `analysis/AWE6_*` | **new** | Reports, evidence, manifest |
| `analysis/AWE1_INITIALIZATION/AWE_PROGRAM_STATUS.md` | modified | Authoritative status only |

No production file was deleted or renamed. No historical evidence file was modified.

---

## 3. `DormantEvolution` — bounded operator

### 3.1 Public surface

```java
public final class DormantEvolution {
    public static final double MAX_CATCH_UP_SECONDS = 120.0;
    public static final double MAX_SLICE_SECONDS     = EnvironmentalProcess.MAX_SUBSTEP_SECONDS; // 0.5
    public static final int    MAX_SLICES            = 240;
    public static final long   MAX_CATCH_UP_TICKS    = 2400;

    public record Plan(long lastTick, long nextTick, double processedSeconds,
                       int slices, double sliceSeconds, boolean deferred,
                       long remainingTicks) { public boolean hasWork(); }

    public static Plan plan(long lastTick, long nowTick);
    public static double step(LocalEcologyState local, EnvironmentContext context, Plan plan,
                              double disturbanceEnergy, double neighbourPropagulePressure);
}
```

`MAX_SLICES` is derived (`ceil(120 / 0.5)`), not independently tuned, so the two bounds cannot drift
apart.

### 3.2 Plan selection

```
if lastTick <= 0 or nowTick <= lastTick:        empty plan
available = nowTick - lastTick
processed = available                              if available <= 600 ticks (30 s)
          = min(available, 2400 ticks / 120 s)     otherwise
slices    = 1                                      if processed <= 30 s
          = min(240, ceil(processed / 0.5 s))      otherwise
nextTick  = lastTick + processed
```

The 30 s case is a single slice with `sliceSeconds == processedSeconds`, which reproduces the
previous AWE-2/AWE-2.5 call sequence exactly.

### 3.3 Step

- Single slice: `EnvironmentalProcess.step(env, ctx, dt)` then
  `SuccessionProcess.step(env, ctx, succ, disturbance, dt, pressure)`.
- Multi-slice: repeat `EnvironmentalProcess.step(env, ctx, slice)` then
  `SuccessionProcess.step(..., 0.0, slice, pressure)` for every slice; then apply the disturbance
  once through `SuccessionProcess.applyDisturbance`.
- Null/uninitialized/empty input is a no-op returning `0.0`; no state is touched.

### 3.4 Why this is not a second model

`DormantEvolution` declares no ecological rate, threshold, or state field. It calls the same two
production operators the loaded path uses, with the same substep size. Removing it and calling the
operators in a loop would produce identical numbers.

---

## 4. `LocalEcologyState` — clock base and migration

New persisted key (inside the already-opaque per-unit NBT compound):

| Key | Type | Default | Bounds | Purpose |
|---|---|---|---|---|
| `tbase` | int | `1` (world time) | `0`/missing = legacy; `>=1` = world time | Makes `envtick` interpretable across a restart |

- `toNbt()` always writes `tbase = 1`.
- `fromNbt()` reads `envtick` only when `tbase >= 1`; otherwise clears `environmentLastStepTick` to
  `0`, preserves all ecology, and marks the unit as world-time based.
- `copy()` copies `timeBase` and `environmentLastStepTick`; `reset()` returns to a fresh world-time
  base with a cleared timestamp.
- No new top-level NBT list, no schema bump, no change to `RegionPersistentState` shape.

---

## 5. `RegionEcologyManager` — production integration

### 5.1 One combined step

Previously `stepLocalEcology` delegated to `stepLocalEnvironment` (environment only) and then ran
`SuccessionProcess` itself with `EnvironmentalScheduler.elapsedSeconds(...)`, which clamps at 30 s.
It now:

1. guards null world/pos/unit and uninitialized environment;
2. records the **first-observation baseline** when `environmentLastStepTick <= 0`;
3. requires `EnvironmentalScheduler.shouldStep(lastTick, tick)` (≥ 20 ticks), preserving the AWE-2
   cadence contract;
4. enforces **one invocation per unit per tick** via a transient `lastCatchUpTickByChunk` map;
5. samples the context **after** the loaded-chunk guard — a null context defers without advancing;
6. builds a `DormantEvolution.Plan`, runs it, and sets
   `environmentLastStepTick = plan.nextTick()` (never `tick`), so deferred time stays visible.

`stepLocalEnvironment` is retained as the environment-only cadence seam used by the existing test
suite; it is no longer the production combined path. It is not a competing integrator: the combined
path differs only by also running the existing succession step on the same interval.

### 5.2 World-time clock

`tickRegion` computes `simulationTick = world.getTime()` once and uses it for:

- `SuccessionModel.update(..., simulationTick)`;
- `local.setLastUpdateTick(simulationTick)`;
- `stepLocalEcology(..., simulationTick, ...)`;
- AWE-4 litter exchange `planLitterExchanges(..., simulationTick)`.

The session tick counter still drives the `tick % REGION_STEP` cadence and transient cache age.
That split is intentional and documented in the architecture report.

### 5.3 Retention

- New `isPersistentLocalUnit(state)` = environment initialized.
- Grace-window eviction skips persistent units; transient units are still evicted after 6000 ticks.
- Hard-cap eviction (32768) sorts transient before persistent, then oldest-first by last-seen tick,
  world, x, z. Live units are never evicted.
- Catch-up guard entries are removed whenever a unit is evicted.

### 5.4 Duplicate-catch-up guard

The baseline already advances to `nextTick`, so a second same-tick call normally fails
`shouldStep`. The explicit guard additionally prevents a retry burst in the same tick after a
deferred (null-context) call, where the baseline did **not** move. It is transient and keyed by
`(world, chunk)`.

---

## 6. Tests added (21)

| Class | Tests | Coverage |
|---|---|---|
| `DormantEvolutionTest` | 9 | empty/non-monotonic plan; active-horizon single slice; long-interval cap and remainder; repeated drain without loss or double counting; zero/uninitialized no-op; 1 h dormant equals 0.5 s active substeps bit-exactly; disturbance once per invocation; 24 h finite and bounded; deterministic replay |
| `LocalEcologyStateTimeBaseTest` | 5 | new units are world-time based; round trip and copy; legacy migration clears only the timestamp; reset; empty compound |
| `RegionEcologyPersistentRetentionTest` | 4 | persistent state survives the grace window; transient state is evicted; live state is never evicted; snapshot includes both classes |
| `RegionEcologyDormantStepTest` | 3 | null world/unit no-op; uninitialized unit gains no history; missing world defers without consuming the interval |

Existing tests were not modified. Total suite: **1,131 tests, 0 failures** (1,110 at AWE-5).

---

## 7. Evidence harness

`simulation_lab/reference/java/com/utdmod/ecology/Awe6Evidence.java` drives the production classes
only. It writes `analysis/AWE6_VALIDATION/` with per-file SHA-256 files and `SUMMARY.txt`.

Experiments:

| ID | Focus |
|---|---|
| E1 | Plan bounds, single-slice horizon, deferral, determinism |
| E2 | Long-run numerical finiteness/bounds, zero fixed point, missing-context deferral |
| E3 | Active (0.5 s and 1 s cadence) versus dormant equivalence |
| E4 | 1 h / 24 h / 7 d dormancy and repeated catch-up cycles |
| E5 | Ten unload/reload NBT cycles plus timestamp survival |
| E6 | Deferred remainder drains in bounded invocations without double counting |
| E7 | Deterministic replay, including NBT equality |
| E8 | NBT byte round trip, save/restore continuation, legacy migration, reset, region-list round trip |
| E9 | Retention policy |
| E10 | Source scan: no force-load, no chunk access, no block write in the dormant path |
| E11 | No duplicate initialization |
| E12 | AWE-3 endogenous coupling still bounded and reachable |
| E13 | AWE-4 transport invariants intact |
| E14 | AWE-5 remains the only block-write path |
| E15 | Headless microbenchmark and serialized size |

Run:

```bash
./gradlew runAwe6Validation --offline
# writes analysis/AWE6_VALIDATION/ and exits non-zero on any failed check
```

Result: **49 checks, 48 PASS, 1 NOT EXERCISED (live server unload), 0 FAIL**.

---

## 8. Explicitly unchanged

- AWE-2 `EnvironmentalProcess` rates, substep size, and 30 s horizon.
- AWE-2.5/AWE-4 `SuccessionProcess` equations and disturbance event semantics for the single-slice
  path.
- AWE-3 `EcologicalEndogenousCoupling` mapping and substrate application.
- AWE-4 frozen pre-step snapshot, neighbour rules, and litter partition.
- AWE-5 actuator, safety guards, air-only policy, and `FieldActuatorRegistry`.
- `RegionPersistentState` schema 2, record retention, and atomic-save path.
- `TensionServerTick` scheduling cadence and session counter semantics.

---

## 9. Known limitations

1. **No live Minecraft.** Real chunk unload/reload, world-save continuation, and live TPS are
   `NOT EXERCISED`.
2. **No wall-clock dormancy.** Dormancy is simulated world time. A server that is stopped for a day
   does not advance world time while stopped; the interval after restart is the world-time difference
   the save recorded, which is the intended semantics.
3. **Hard-cap loss window.** Beyond 32768 retained units, a persistent unit evicted between two
   periodic saves loses at most one persistence interval of in-memory evolution (see architecture
   report §7).
4. **Legacy saves skip one interval.** Pre-AWE-6 units get a new world-time baseline; the first
   interval after upgrade is not fabricated.
5. **Retention grace uses session ticks.** This is deliberate: it measures in-memory cache age, not
   ecological age.
