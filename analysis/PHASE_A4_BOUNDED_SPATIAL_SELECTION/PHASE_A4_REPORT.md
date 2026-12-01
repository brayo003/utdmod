# Phase A4 — Bounded Spatial Selection

**Date:** 2026-11-21
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase A3 (`analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/`), COMPLETE
**Governing contract (owner choice):** bounded cycle-equivalent cursor, not exact per-call equivalence
**Scope:** Fourth task of Phase A. Replaces the per-call region-wide copy-and-shuffle in
`RegionEcologyManager.selectChunks` with a persistent, O(limit) cycle cursor, **without changing the
simulation's ecological behaviour**.

---

## 1. Objective

AWE-8 measured severe spatial-scaling deterioration (median 0.66 ms at 16 regions → 151.97 ms at
1,024 regions) and identified region-wide copying and shuffling as the profiling lead. AWE-9 Phase 5
requires that this be verified in production source and bounded, while preserving determinism,
unloaded-neighbour exclusion and litter-exchange conservation.

The old `selectChunks` copied all members and ran a full reverse Fisher–Yates shuffle on every region
step, using the first `limit`. Phase A4 replaces that with a persistent cycle cursor: normal calls
are O(limit); O(N) work happens only on membership change or cycle rollover.

## 2. What changed

### 2.1 New: `RegionSelectionCursor`

`src/main/java/com/utdmod/ecology/RegionSelectionCursor.java`

- Holds a shuffled cycle for one region identity plus an offset.
- `fresh(members, fingerprint, seed)` builds the first cycle with the exact legacy loop.
- `next(limit, seed, currentMembers)` returns the next `limit` members in cycle order, rolling over
  into a new cycle (rebuilt from the region's **current** canonical order, reusing the existing
  arrays so rollover adds no region-sized allocation) when the offset reaches the end.
- `isValidFor(region)` is O(1): cardinality + order-independent membership fingerprint.
- Observability: `memberCount`, `membershipFingerprint`, `offset`, `cyclesCompleted`,
  `permutationsBuilt`, `selectionsServed`, `permutationSnapshot`.

### 2.2 New: `Region.getMembershipFingerprint()`

`src/main/java/com/utdmod/core/Region.java`

- Order-independent fingerprint (sum + rotated XOR of a per-chunk mix, plus cardinality), computed
  **once** at construction. Metadata only; no simulation decision reads it. O(1) to read, so cursor
  invalidation never rescans members.

### 2.3 `RegionEcologyManager` integration

- `selectChunks(region, limit, seed)`:
  - small regions (`count <= limit`) keep the exact old "return all" behaviour and allocate no
    cursor;
  - `limit <= 0` returns empty;
  - otherwise a per-identity cursor is looked up, created (`fresh`) when absent or invalid, and
    advanced via `cursor.next(limit, seed, region.getChunks())`.
- Persistent `selectionCursorByRegion` map, cleared in `resetTransientCaches()` and pruned in
  `pruneRetiredIdentityCaches(...)` with the other identity caches.
- Runtime counters added to `runtimeSnapshot()`: `selection_cursors`, `selection_cursors_built`,
  `selection_calls`, `selection_cycle_rollovers`.

The production call site is unchanged in shape: one `selectChunks` call per region step. No new
driver or publication mode is introduced.

### 2.4 Explicitly unchanged

- thresholds, equations and coefficients;
- spatial snapshotting, neighbour sampling, propagule pressure and litter-exchange semantics;
- unloaded-chunk filtering and litter-exchange neighbour exclusion;
- region-step cadence and one-region-per-gate scheduling;
- persistence schema and cadence;
- A1 boundary semantics, A2 epoch/queue code, A3 snapshot/job code;
- no Minecraft launch, world or instance modification.

The full contract is in `SELECTION_CONTRACT.md`.

## 3. Verification

### 3.1 Full Gradle suite

- Command: `./gradlew test --offline --rerun-tasks --console=plain`
- Result: **BUILD SUCCESSFUL**
- Tests: **1,194**, failures **0**, errors **0**, skipped **0** (155 suites)
- A3 baseline: 1,182 tests. New tests: **12** (`RegionSelectionCursorTest`).
- Log: `FULL_TEST_RUN.log`

### 3.2 Reference comparison

`RegionSelectionCursorTest` contains a literal copy of the old `selectChunks`/shuffle and compares
the cursor with **zero tolerance**:

- first selection of a cycle equals `legacySelect` for 8 seeds (0, 1, -1, 12345,
  Long.MIN_VALUE, Long.MAX_VALUE, 0x5EED, 0x9E3779B97F4A7C15);
- one full cycle equals `legacyPermutation` and visits every member exactly once;
- rollover = old-cycle tail + next-cycle head, seeded by the rollover call;
- same membership continues the cycle; changed membership rebuilds;
- fingerprint is order-independent and detects representative membership changes.

### 3.3 Work accounting (the bounded-work proof)

Two tests prove the per-invocation bound:

- `workAccountingShowsOnePermutationPerCycleOverManySelections`: N=1024, limit=2, **10,000 calls** →
  `selectionsServed = 10,000`, `cyclesCompleted = 10,000 / 512 = 19`,
  `permutationsBuilt = 1 + 19 = 20`. So 10,000 selections cost 20 permutations, not 10,000.
- `managerCountersExposeBoundedSelectionWork`: the same workload through the production
  `selectChunks` yields `selection_cursors = 1`, `selection_cursors_built = 1`,
  `selection_calls = 10,000`, `selection_cycle_rollovers = 19`.

### 3.4 Test inventory (12)

1. `freshCursorFirstSelectionMatchesLegacyForEverySeed`
2. `fullCycleEqualsLegacyPermutationAndCoversEveryMemberOnce`
3. `managerUsesCycleOffsetsInsteadOfReseedingEveryCall`
4. `rolloverTakesTailThenNextCycleHeadUsingRolloverSeed`
5. `membershipChangeRebuildsButSameMembershipDoesNot`
6. `insertionOrderDoesNotChangeTheFingerprint`
7. `representativeMembershipChangesAreAlwaysDetected`
8. `smallRegionStillReturnsAllMembersWithNoCursor`
9. `zeroLimitReturnsEmpty`
10. `identicalCallSequencesAreDeterministic`
11. `workAccountingShowsOnePermutationPerCycleOverManySelections`
12. `managerCountersExposeBoundedSelectionWork`

### 3.5 AWE-7 deterministic digest

Isolated rerun in `/tmp/opencode/awe7-verify-a4` (symlinked `src` and `simulation_lab`; the
historical evidence directory was never written), against the final source state:

- 38 checks, **37 PASS / 0 FAIL / 1 NOT EXERCISED**, `integrated_chain=PASS`
- State digest `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — **unchanged**
- `numerical.csv` — **byte-identical** to the AWE-7 baseline
  (sha256 `2d06b18f…` on both sides)
- `chain.csv` — identical except the non-deterministic performance timing row
  (isolated `ns/chunk-step=4.598882e+05` vs baseline `2.438424e+05`; both PASS)

See `AWE7_DIGEST_VERIFICATION.txt`.

### 3.6 Historical evidence preserved

AWE-7 (25 files), AWE-8 (22), AWE-9 (29), A1 (12), A2 (14) and A3 (11) manifests all verify, with
zero failures. AWE-8 remains **FAIL** and AWE-9 remains **INCOMPLETE**; A4 does not reinterpret
either verdict. No historical campaign directory was written. See `REPOSITORY_PRESERVATION.md`.

## 4. Delta accounting

Phase A4 modifies two pre-existing source files (`RegionEcologyManager.java`, `Region.java`) and
adds one production class plus one test class.

`RegionEcologyManager.java` and `Region.java` both carried substantial pre-existing uncommitted
changes before A4. There is no clean pre-A4 baseline for either file, so A4 does **not** claim a
reverse-edit hash. Equivalence is proven by the literal reference oracle in the test plus the
unchanged AWE-7 digest. All ten A2 post-source hashes verify unchanged. Details in
`DELTA_ACCOUNTING.md`.

## 5. Limits and follow-ups

- Production still runs `selectChunks` once per region step; A4 bounds the per-call cost, it does not
  introduce cross-tick backlog scheduling (that is AWE-9 Phase 7 / OD-01).
- The cycle reuses the region's current canonical order at rollover. Because membership change
  invalidates the cursor, this is exactly the order `fresh` would use.
- Selection cursors are process-local and do not persist.
- No Minecraft process, client, server, world or instance was launched or modified.

## 6. Exit status

**Phase A4: COMPLETE** at the defined scope.

`selectChunks` now serves normal invocations in O(limit) from a persistent cycle cursor, with O(N)
work confined to membership change and cycle rollover. The cycle permutation is proven equal to the
legacy Fisher–Yates result; coverage, determinism, unloaded-neighbour exclusion and litter-exchange
conservation are preserved; the full suite is green; and the AWE-7 digest and numerical evidence are
unchanged.

Next: **Phase B** (wire the dirty-candidate queue to production) per the approved sequence A → B →
C → D → E → F → G.
