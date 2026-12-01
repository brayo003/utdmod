# AWE-6 — Persistence and Dormant-Evolution Architecture

**Stage:** AWE-6 — Persistence and Dormant Evolution
**Baseline commit:** `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Date:** 2026-11-19
**Scope authority:** `demo/slim/uul` §9.3, §9.4, §AWE-6, §13.6; `demo/slim/skim` §11 and S8

---

## 1. What this stage adds and what it does not

AWE-6 makes the existing AWE-1..AWE-5 ecological state **temporally durable**. A chunk that stops
being simulated keeps a defensible relation to world time, and on reactivation its state is advanced
through the *same* production operators that an actively loaded chunk uses.

It adds **no second ecology model**. Every number is produced by `EnvironmentalProcess` (AWE-2) and
`SuccessionProcess` (AWE-2.5/AWE-4). The new `DormantEvolution` class is a bounded
partitioning/deferral layer around those two operators; it contains no rate constants of its own.

It adds **no new persistence store**. Local ecological units are already persisted as the additive
`localUnits` list of `RegionPersistentState`; AWE-6 changes *which timestamp* they carry and *how
long* they are retained in memory.

It does **not** touch AWE-5 block mutation. Dormant advancement is a pure state step; the only block
write path in the codebase remains `EcologicalVegetationActuator`, which AWE-6 never calls.

---

## 2. State ownership (single source of truth)

| State | Owner | Durability | AWE-6 change |
|---|---|---|---|
| Seven environmental quantities `E=(P,G,Hs,V,N,L,C)` | `EnvironmentalState` inside `LocalEcologyState` | NBT `env` inside each `localUnits` entry | none |
| Succession stage, degradation, recovery, disturbance, vegetation, regeneration, stability, soil maturity | `SuccessionState` inside `LocalEcologyState` | NBT `succ` | none |
| Recent chunk-local disturbance energy and dominant event type | `LocalEcologyState` | NBT `dist` / `type` | none |
| Local ecological update timestamp | `LocalEcologyState.lastUpdateTick` | NBT `tick` | now written from world time |
| **Environmental last-step timestamp** | `LocalEcologyState.environmentLastStepTick` | NBT `envtick` | now world time; legacy value migrated |
| **Clock-base marker** | `LocalEcologyState.timeBase` | NBT `tbase` | **new, additive** |
| Regional identity, age, maturity, membership, six history counters | `RegionPersistentState.RegionRecord` | schema-2 record | unchanged |
| Substrate fields tension/depth/memory/activation | `ChunkTensionData` | existing substrate persistence | unchanged |

There is exactly one local-unit store (`RegionEcologyManager.localEcologyByChunk`) and exactly one
durable home for it (`RegionPersistentState`). AWE-6 adds no parallel map, ledger, or file.

---

## 3. Two clocks, deliberately separated

AWE-6 depends on distinguishing a **scheduler** clock from a **simulation** clock. Conflating them
was the central hazard: the old timestamp came from `TensionServerTick.tickCounter`, which restarts at
zero with the server process.

| Clock | Source | Used for | Survives restart? |
|---|---|---|---|
| Session tick counter | `TensionServerTick.getTickCounter()` | region round-robin cadence (`tick % 4`), transient cache age, live-vs-retired bookkeeping | no (session-scoped) |
| **World simulation time** | `ServerWorld.getTime()` | `environmentLastStepTick`, dormant Δt, succession/last-update stamps | **yes** (stored in `level.dat`) |

The scheduling gate still uses the session counter. Dormant intervals use world time. Cache
retention still uses the session counter, because it measures *in-memory* age, not ecological age.

Consequence: `Δt = t_current − t_last` is meaningful across a restart only because both endpoints are
world time. A pre-AWE-6 save has a session-counter endpoint, so it is migrated rather than compared
(§6).

---

## 4. Dormant integration operator

The roadmap §9.3 requires

\[
\mathbf Z(t_{\text{current}}) = \Phi_{\Delta t}\big(\mathbf Z(t_{\text{last}})\big)
\]

with a validated, bounded operator and no naive `derivative × elapsed` step. AWE-6 implements
`Φ` as a **time-ordered composition of the existing production slices**:

\[
\Phi_{\Delta t} \;=\; S_{\delta}^{\,n}, \qquad
S_{\delta} = \text{SuccessionProcess}\big(\text{EnvironmentalProcess}(\cdot,\delta),\delta\big),
\qquad \delta \le 0.5\,\text{s},\; n\delta = \Delta t
\]

where `EnvironmentalProcess` itself integrates its internal rates with equal substeps of at most
0.5 s. The composition is interleaved per slice (environment then succession), not one coarse
environmental pass followed by one coarse succession pass.

### 4.1 Plan

`DormantEvolution.plan(lastTick, nowTick)` produces an immutable plan:

| Field | Meaning |
|---|---|
| `lastTick` | persisted world-time baseline |
| `nextTick` | `lastTick + processedTicks` — the new persisted baseline |
| `processedSeconds` | simulated seconds advanced by this invocation |
| `slices` | number of interleaved slices |
| `sliceSeconds` | `processedSeconds / slices` |
| `deferred` | more elapsed time remains after this invocation |
| `remainingTicks` | `nowTick − nextTick` |

No interval is invented when `lastTick <= 0` or `nowTick <= lastTick` (never stepped, same tick, or
non-monotonic clock). A first observation of an initialized unit records the baseline and returns
zero, matching the pre-existing AWE-2 cadence contract.

### 4.2 Bounds

| Bound | Value | Rationale |
|---|---|---|
| AWE-2 single-call horizon (unchanged) | 30 s | existing `EnvironmentalScheduler.MAX_ELAPSED_SECONDS` |
| Dormant slice | ≤ 0.5 s | exactly the existing AWE-2 substep |
| Work per invocation | ≤ 120 simulated s | bounded, ≈ 4× the AWE-2 horizon; keeps one reactivation cheap |
| Slices per invocation | ≤ 240 | `ceil(120 / 0.5)` |
| Ticks per invocation | ≤ 2400 | `120 × 20` |
| Invocations per unit per tick | 1 | explicit duplicate-catch-up guard |

Intervals at or below 30 s produce **one** slice and take the exact AWE-2/AWE-2.5 call sequence, so
normal loaded-region cadence is bit-identical to AWE-5. Only longer intervals enter the multi-slice
path; the 30 s boundary is exact (600 ticks / 20).

### 4.3 Deferral, not truncation

The plan advances `environmentLastStepTick` by **exactly** `processedTicks`. Any elapsed time beyond
the 120 s budget stays visible as `nowTick − environmentLastStepTick` and is drained by subsequent
invocations in deterministic order. This is why AWE-6 needs no second persisted counter:

- no time is lost (the remainder is the difference of two persisted timestamps);
- no time is double-counted (the baseline moves only by processed ticks);
- the drain rate is bounded (at most one invocation per unit per tick; the 20-tick cadence gate makes
  it about one per simulated second, i.e. ≤120 simulated seconds drained per second of loaded world
  time).

### 4.4 Events versus rates

Disturbance is an event, not a rate. It is applied **once per invocation**:

- single-slice (≤ 30 s) path: passed to `SuccessionProcess.step`, preserving the existing
  event-at-start semantics;
- multi-slice path: the backlog slices run with zero disturbance, then
  `SuccessionProcess.applyDisturbance` applies the observed pulse once. Catching up the backlog
  before applying an event that is observed *now* is the causally correct order and cannot multiply
  the pulse by the slice count.

### 4.5 Determinism and independence

- No RNG anywhere in the dormant path.
- Slice order is fixed (time order); no chunk iteration order enters a single unit's integration.
- The operator is world-free: it takes an already-sampled `EnvironmentContext`.
- Cross-world state cannot mix: every unit is keyed by `(worldKey, chunkX, chunkZ)`.

---

## 5. Loaded / unloaded / dormant / catch-up distinction

| Concept | Meaning in AWE-6 | Advance mechanism |
|---|---|---|
| **Loaded / active** | chunk is loaded and its region is selected this step | `stepLocalEcology` with a ≤ 30 s interval; one slice |
| **Unloaded** | chunk not loaded; no block or chunk access is permitted | no simulation; durable state retained |
| **Dormant** | an unloaded (or simply unselected) unit whose persisted timestamp is older than the current world time | state is not advanced while absent |
| **Catch-up** | reactivation: `Δt > 0` is consumed in bounded slices | `DormantEvolution.plan/step`, remainder deferred |

A dormant unit is not force-loaded. Catch-up runs only when the normal lifecycle already has a
loaded chunk and a sampled context; unloaded chunks continue to age only as a timestamp difference.

---

## 6. Migration

AWE-6 must not compare a session counter with world time, and must not discard ecology to avoid the
comparison.

### 6.1 Additive clock marker

`LocalEcologyState.toNbt` writes `tbase = 1` (world-time base). `fromNbt`:

- `tbase >= 1` → `envtick` is loaded verbatim;
- `tbase` absent (any pre-AWE-6 save) → the unit is migrated: `envtick` is set to `0`, all
  ecological state is preserved, and the next live step establishes a fresh baseline.

Clearing the timestamp is the *safe* choice: a fabricated interval would inject up to a whole
session of unearned evolution. The cost is at most one skipped dormant interval immediately after
upgrading an old save, which is reported, not hidden.

### 6.2 Schema

- `RegionPersistentState.SCHEMA_VERSION` stays `2`. `tbase` is a key inside an already-opaque
  per-unit compound, and the `localUnits` list is unchanged in shape; no schema bump is warranted.
- Unknown/extra keys are ignored; corrupt unit entries are skipped rather than trusted
  (`RegionPersistentState.fromNbt` already clamps and bounds the list).
- The list is capped at 32768 on write and on read.

### 6.3 Copy / reset / continuation

`LocalEcologyState.copy()` carries `timeBase` and `environmentLastStepTick`; `reset()` returns to a
world-time base with a cleared timestamp. A restored unit therefore continues from the persisted
baseline, and a reset unit cannot inherit a stale dormant interval.

---

## 7. Retention policy

The old rule evicted *any* local unit after a 6000-tick grace period. That is correct for disposable
cache entries and wrong for autonomous history: a region unloaded for five minutes would lose the
state AWE-6 exists to preserve.

| Class | Test | Retention |
|---|---|---|
| **Persistent autonomous state** | `environment().isInitialized()` | kept past the grace window; evicted only under the hard cap, oldest first |
| **Disposable transient state** | environment not initialized | evicted after 6000 ticks, as before |
| **Live unit** | chunk belongs to a live region this step | never evicted |

The hard cap stays at 32768 units. Eviction order under the cap is deterministic: transient units
first, then the oldest non-live persistent units, ordered by last-seen tick, world key, x, then z.
Ties cannot depend on `HashMap` iteration order.

Eviction removes only the **in-memory** cache entry. The durable copy in `RegionPersistentState`
remains until its own region retention policy retires the record, and a later hydrate restores it.
The cap therefore bounds memory, not durable history. The one bounded exception is explicit: a
persistent unit evicted by the hard cap *between* two periodic saves loses its most recent in-memory
evolution (at most one persistence interval) and resumes from the last saved copy. This can only
happen beyond 32768 retained units and is the documented price of the memory bound.

---

## 8. Invariants AWE-6 must not break

| Invariant | How it is preserved |
|---|---|
| No force-loading | no `getChunk`, `ChunkTicket`, `addTicket`, or `setChunkForced` in production; the live loop still begins with `isChunkLoaded` |
| No unloaded block access | context sampling happens only after the loaded check; dormant operator is world-free |
| No block mutation from dormancy | dormant operator cannot see `ServerWorld`, `Blocks`, `FieldActuator`, or `setBlockState` |
| No duplicate initialization | `EnvironmentalInitialization.ensureInitialized` is idempotent; catch-up never reseeds |
| No player-presence gate | catch-up depends only on world time and a loaded chunk |
| No cross-world mixing | unit key includes the world registry key |
| No uncontrolled RNG | none in the dormant path |
| No chunk-order dependence | each unit integrates its own interval; spatial work still uses the AWE-4 frozen pre-step snapshot |
| No double catch-up | one invocation per unit per tick, plus baseline monotonically advanced to `nextTick` |
| AWE-5 policy unchanged | dormant path never calls an actuator; AWE-5 guards untouched |

---

## 9. Rejected alternatives

| Alternative | Why rejected |
|---|---|
| One `derivative × Δt` step for arbitrary absence | explicitly forbidden by §9.3; unstable for long intervals and not the validated operator |
| Single `EnvironmentalProcess.step` call at 120 s | the process caps its own horizon at 30 s and would silently discard 90 s |
| New persisted "deferred work" counter | redundant: the remainder is already `nowTick − environmentLastStepTick` |
| Force-load or ticket unloaded chunks to keep them simulating | violates the acceptance criterion and the no-force-load rule |
| Bump `RegionPersistentState` schema for one additive NBT key | unnecessary risk; additive keys inside an opaque unit compound are already forward/backward compatible |
| Keep the session tick counter as the ecology clock | resets on restart, making dormant intervals meaningless |
| Evict all units after 6000 ticks (old rule) | deletes exactly the history dormant evolution must retain |

---

## 10. See also

- `analysis/AWE6_IMPLEMENTATION_REPORT.md` — files, mechanics, tests.
- `analysis/AWE6_VALIDATION_REPORT.md` — experiments, gates, regressions, verdict.
- `analysis/AWE6_PERFORMANCE_REPORT.md` — measured cost and bounds.
- `analysis/AWE6_PERSISTENCE_REPORT.md` — field-by-field persistence and migration record.
- `analysis/AWE6_VALIDATION/` — machine-readable evidence.
