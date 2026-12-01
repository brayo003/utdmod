# C4 — Bounded Wraith / Serpent Spawn Scheduling

**Workstream:** C (Bounded-work remediation), C4 ("Wraith spawn scan", "RegionDiagnosticsManager",
"General scan audit")
**Specification:** `check.txt` §6 C4
**Date:** 2026-11-21
**Execution mode:** Headless engineering only. No Minecraft launch. Git read-only.
**Companion document:** `C4_RECURRING_SCAN_INVENTORY.md` (the required complete inventory).

---

## 1. Problem

`[SRC]` `TensionServerTick.tickWraithSpawns` iterated **every retained substrate state**
(`data.getSubstrateStatesView().entrySet()`) on **every tick** (20 Hz) to decide the probabilistic
Wraith spawn, and `tickSerpentSpawns` / the old presence check scanned **all entities of all worlds**
on every tick. Both are unbounded per-tick work in O(`N`) and O(entities) respectively.

## 2. Change

`[SRC]` `src/main/java/com/utdmod/core/TensionServerTick.java`. Eligibility, the spawn-probability
shape and the population cap are **unchanged**; only the *scheduling* of the evaluation changed.

### 2.1 Constants (lines 72–100)

| Constant | Value | Meaning |
|----------|-------|---------|
| `WRAITH_SCAN_BUDGET` | 64 | max eligible candidates evaluated per world per tick |
| `WRAITH_CANDIDATE_REFRESH_TICKS` | 400 | cadence at which the eligible-candidate snapshot is rebuilt |
| `WRAITH_COUNT_REFRESH_TICKS` | 20 | cadence at which the live Wraith population is counted |
| `SERPENT_PRESENCE_REFRESH_TICKS` | 20 | cadence at which live serpent presence is refreshed |

Per-world rotating scheduler state (`WraithSpawnState`) holds the candidate snapshot, an integer
`cursor`, the cached `wraithCount`, and the last-refresh tick stamps. State is keyed by
`IdentityHashMap<ServerWorld, …>` and evicted for worlds no longer present.

### 2.2 Wraith scheduling (`tickWraithSpawns`)

1. Refresh the live Wraith count via `countWraiths(sw)` only every `WRAITH_COUNT_REFRESH_TICKS`;
   skip the world entirely when the cached count is ≥ 5 (cap preserved).
2. Rebuild the deterministic eligible-candidate list via `collectWraithCandidates(data, sw)` only
   every `WRAITH_CANDIDATE_REFRESH_TICKS`. The list is **loaded, non-`STABLE`, `t > 0`** positions,
   sorted by `(x, z)` for determinism.
3. Evaluate at most `WRAITH_SCAN_BUDGET` candidates per tick through a persisted rotating `cursor`
   that wraps fairly (`if (st.cursor >= total) st.cursor = 0`), so every candidate is visited on a
   bounded schedule rather than the same prefix every tick.
4. When the eligible set exceeds the budget, the evaluated probability carries the set-to-budget
   weight `sliceWeight = min(8.0, total / BUDGET)` so the **expected spawn rate is preserved** even
   though only a slice is examined per tick.
5. `break` after the first successful spawn (unchanged: at most one spawn attempt per world per tick)
   and increment the cached count immediately.

Requirement cross-check (spec §C4 "Wraith spawn scan"):

| Requirement | Satisfied by |
|-------------|--------------|
| No forced chunk loads | candidates come from the retained view; `sw.isChunkLoaded` is a *filter*, never a load |
| No unbounded per-tick full-state iteration | per-tick loop is bounded by `WRAITH_SCAN_BUDGET`; the O(`N`) rebuild is cadence-gated to 400 ticks |
| Correct spawn eligibility | `collectWraithCandidates` reproduces the prior predicate (loaded ∧ non-STABLE ∧ `t > 0`) |
| No duplicate spawn processing | single `break` after spawn; cached count updated |
| Fairness across candidates | persisted rotating cursor with fair wrap |
| Deterministic behaviour | candidates sorted by `(x, z)`; evaluation order deterministic |
| Unloaded chunks / dimensions handled | per-`ServerWorld` state; `isChunkLoaded` filter; world-state eviction |

### 2.3 Serpent scheduling (`tickSerpentSpawns`)

- Live serpent presence is refreshed by `isSerpentPresent(server)` only every
  `SERPENT_PRESENCE_REFRESH_TICKS` instead of a per-tick all-worlds entity scan.
- On a successful roll the cached `serpentPresent` is set immediately, so no second spawn can be
  attempted before the next refresh. Threshold check and probability shape are unchanged.

### 2.4 Deliberately unchanged

- `TensionManager.triggerWraithEvent` / `triggerSerpentEvent` still select the highest-tension chunk
  with an O(`N`) scan, but they are **event-triggered** (only after a successful roll) and
  frequency-bounded by the spawn probability and the population cap. Bounding them to a candidate
  slice would change *which* chunk is chosen — a semantics change the spec forbids without evidence.
  See the inventory §2.1.
- `RegionDiagnosticsManager.refresh`: it is a 200-tick (10 s) cadence-bounded full scan whose whole
  purpose is to aggregate *all* loaded regions into the snapshot cache mob AI reads; a partial
  per-call aggregation would make the cache stale/racy. It is therefore documented and left intact
  rather than bounded (spec: "Bound it if necessary without reducing diagnostic correctness" — a
  per-call bound here *would* reduce correctness).

## 3. Verification

### 3.1 Tests — `[TEST]`

`src/test/java/com/utdmod/core/WraithSpawnBoundingTest.java`. Because `tickWraithSpawns` requires a
live `MinecraftServer`/`ServerWorld` (prohibited in this programme), the tests assert the bounding
contract structurally and via the declared constants — the same precedent used by C1's structural
tests:

- the budget and cadence constants exist, are positive and genuinely bounded;
- `tickWraithSpawns` references the per-tick budget and a persisted rotating cursor, and no longer
  copies the full substrate view in its per-tick body (that copy lives only in
  `collectWraithCandidates`);
- `tickSerpentSpawns` uses the presence cadence and no longer scans all entities per tick.

The pre-existing `SpawnProbabilityTest` (9 tests) is **unaffected**: it verifies the probability
formulas standalone and the formula shape was not changed.

### 3.2 Compilation — `[TEST]`

`./gradlew compileJava` — BUILD SUCCESSFUL (no new warnings introduced).

### 3.3 Full suite

Run as part of workstream G (`./gradlew test`); the new test count is recorded in the G report.

## 4. Disposition

- `[SRC]` Eligibility, probability shape and caps are unchanged; only scheduling changed.
- `[INFER]` Per-tick Wraith work is now O(`WRAITH_SCAN_BUDGET`); the O(`N`) rebuild is amortised to
  once per 400 ticks. Serpent work is now O(1) per tick with a 20-tick presence refresh.
- `[RUNTIME-UNVERIFIED]` No live MSPT or spawn-rate measurement (live validation prohibited here).
  The rate-preserving `sliceWeight` is a construction argument, not a measured one.

## 5. Evidence tags

- `[SRC]` constants, `tickWraithSpawns`, `countWraiths`, `collectWraithCandidates`,
  `tickSerpentSpawns`, `isSerpentPresent`.
- `[TEST]` `WraithSpawnBoundingTest`; `compileJava` success.
- `[INFER]` complexity and rate-preservation arguments.
- `[RUNTIME-UNVERIFIED]` live spawn-rate / tick-time effect.
