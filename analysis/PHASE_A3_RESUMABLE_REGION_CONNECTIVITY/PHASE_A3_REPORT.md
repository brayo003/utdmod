# Phase A3 — Resumable Region Connectivity

**Date:** 2026-11-20
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase A2 (`analysis/PHASE_A2_INTEGRATION_EPOCH/`), COMPLETE
**Scope:** Third task of Phase A. Replaces the one-shot region connectivity walk with a frozen
snapshot plus a resumable, budgeted job and an atomic commit, **without changing region output**.

---

## 1. Objective

The production region builder (`RegionManager.refresh`) previously performed the entire
connected-component walk in one call over live state. It read substrate samples, chunk
classification, storm flags and predecessor identity while walking, so the work could not be
sliced, paused or observed. AWE-9 lists this as one of the remaining unbounded scans.

Phase A3 gives region connectivity the same structural contract A2 gave the substrate
integrator:

- one **frozen discovery snapshot** captured at build start;
- one **resumable job** with explicit node and edge budgets;
- **staged components** that are not visible until commit;
- **atomic identity commit** that allocates fresh identities only once;
- observability for pending state and work performed.

The governing requirement is equivalence: for identical inputs the resumable job must produce the
same components, statistics and identities as the old synchronous builder. This is verified by
reference comparison, not by inspection.

## 2. What changed

### 2.1 New: `RegionDiscoverySnapshot`

`src/main/java/com/utdmod/core/RegionDiscoverySnapshot.java`

- Per-world frozen active-chunk map. Each `ChunkSample` stores the already-derived tension used
  as the BFS key, the field depth/memory/activation samples, the chunk classification and the
  storm flag.
- Canonicalises worlds by registry-key string, and seeds by x ascending then z ascending. Map
  iteration order is never part of the contract.
- Copies the previously published chunk-to-region predecessor map and the identity allocator
  value. All accessors are unmodifiable; the snapshot is never mutated.

### 2.2 New: `RegionDiscoveryJob`

`src/main/java/com/utdmod/core/RegionDiscoveryJob.java`

- `step(nodeBudget, edgeBudget)` advances at most the stated number of node starts and adjacency
  checks. It pauses only at deterministic boundaries: before starting a node, or before checking
  the next neighbour of the node already in progress.
- The FIFO queue, neighbour order (`+x, -x, +z, -z`), seed order and world order are preserved
  exactly, so floating-point accumulation order is unchanged.
- Components are staged with their derived statistics. `commit()` resolves identities in
  discovery order against the frozen predecessor map and allocator, and returns an immutable
  result. `abort()` discards staged work and leaves the allocator untouched.
- Observability: state, staged component count, nodes visited, edges checked, slice count, start
  tick.

### 2.3 `RegionManager` integration

- `refresh` now captures a snapshot, starts a job, runs it to completion, commits, and only then
  applies the committed components.
- `applyCommittedRegions` materialises `Region` objects in committed order, advances the global
  identity allocator from the commit result, then runs the existing dormant-restoration,
  lifecycle-event and publication pipeline synchronously.
- `assignIdentityFromPredecessors(...)` is the pure identity core. The existing
  `assignIdentity(...)` is retained as a thin adapter, so the legacy test surface is unchanged.
- `isRegionBuildPending()` reports whether a job is in flight. `beginRegionBuild` /
  `endRegionBuild` are package-private seams used by `refresh` and the OD-04 test.
- `getRegionForChunk` gained a registry-key overload (the `ServerWorld` method delegates) so the
  pending-query contract is testable without a live world.

### 2.4 OD-04 placeholder

While a build is pending, `getRegionForChunk` returns the **last atomically committed snapshot** —
not a partial result and not `null` merely because a rebuild is in flight. This is documented on
the method and in `OD04_PLACEHOLDER.md` as **provisional pending OD-04**.

### 2.5 Explicitly unchanged

- Thresholds, equations, coefficients and derived statistics.
- Component/seed/world/neighbour ordering and identity tie-breaks.
- Dormant restoration rules, lifecycle events, ephemeral 1..N ids, publication atomicity.
- Persistence schema and cadence.
- A1 boundary semantics and A2 epoch/queue code.
- No Minecraft launch, world or instance modification.

## 3. Why production still runs the job to completion

OD-04 (query behaviour during a pending split/merge) is not decided. Publication therefore stays
atomic and a single refresh still drives its job to completion. The resumable structure is real
and tested, but no second publication mode is introduced. A future sliced driver can pause between
slices without changing the equivalence or publication contract; that driver belongs to a later
phase and to OD-04.

## 4. Verification

### 4.1 Full Gradle suite

- Command: `./gradlew test --offline --rerun-tasks --console=plain`
- Result: **BUILD SUCCESSFUL**
- Tests: **1,182**, failures **0**, errors **0**, skipped **0**
- A2 baseline: 1,170 tests. New tests: **12** (`RegionDiscoveryJobTest`).
- Log: `FULL_TEST_RUN.log`

### 4.2 Reference comparison

`RegionDiscoveryJobTest` contains a literal copy of the old synchronous walk
(`referenceDiscover`) and the old identity tie-break (`referenceAssign`). It compares every
committed field with the job at budgets `(1,1)`, `(1,2)`, `(2,1)`, `(2,3)`, `(7,7)`, `(1,64)`,
`(64,1)` and effectively unbounded:

- component count and order;
- world key and chunk membership;
- every statistic (mean/max/variance/active fraction/field means/classification counts/centroid);
- identity, inherited flag, age, maturity and post-commit allocator.

The doubles are compared with **zero tolerance**: the accumulation order is identical, so the
result must be bit-identical. A one-work-unit-at-a-time run is also compared with a single
`runToCompletion()` and with the reference.

### 4.3 Test inventory (12)

1. `budgetedJobMatchesSynchronousReferenceAtEveryBudget`
2. `oneWorkUnitAtATimeIsEquivalentToSingleRun`
3. `nodeBudgetAloneStillPreservesPopOrderAndSums`
4. `worldAndSeedOrderAreTakenFromTheSnapshotContract`
5. `committedWorkIsStagedUntilCommitAndCommitIsIdempotent`
6. `commitIsRejectedUntilTheWalkCompletes`
7. `abortDiscardsStagedWorkAndLeavesTheSnapshotUntouched`
8. `zeroBudgetsMakeNoProgress`
9. `identityAdapterMatchesThePurePredecessorHelper`
10. `emptySnapshotCompletesImmediatelyAndCommitsNothing`
11. `snapshotDefensivelyCopiesActiveChunksAndSeeds`
12. `pendingBuildKeepsLastCommittedSnapshotVisible` (OD-04 placeholder)

### 4.4 AWE-7 deterministic digest

Isolated rerun in `/tmp/opencode/awe7-verify-a3` (symlinked `src` and `simulation_lab`; the
historical evidence directory was never written), repeated against the final source state:

- 38 checks, **37 PASS / 0 FAIL / 1 NOT EXERCISED**, `integrated_chain=PASS`
- State digest `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — **unchanged**
- `numerical.csv`: byte-identical to the AWE-7 baseline
- `chain.csv`: identical except the non-deterministic performance timing row

See `AWE7_DIGEST_VERIFICATION.txt`.

### 4.5 Historical evidence preserved

AWE-7, AWE-8 and AWE-9 manifests verify OK, as do the A1 and A2 manifests. No historical
campaign directory was written. See `REPOSITORY_PRESERVATION.md`.

## 5. Delta accounting

Phase A3 modifies only one pre-existing source file (`RegionManager.java`) and adds two production
classes plus one test class. The A2 post hashes for all ten A2 files verify unchanged.

`RegionManager.java` carried substantial pre-existing uncommitted changes before A3 (the committed
HEAD version is 242 lines; the pre-A3 working file was 740 lines). No pre-A3 hash for that file was
recorded in A1/A2 evidence because neither phase touched it. A3 therefore does **not** claim a
reverse-edit hash against a fictional clean baseline. Equivalence is proven by the literal
reference oracle and the unchanged AWE-7 digest. Details in `DELTA_ACCOUNTING.md`.

## 6. Limits and follow-ups

- Production still completes each job inside one refresh. No mid-tick backlog scheduling is
  introduced; that needs OD-04 and a later slice-driver phase.
- Snapshot capture is still O(loaded active chunks) and copies per-chunk samples once per build.
  Bounded snapshot selection and retention remain later phases (OD-02/OD-03).
- The snapshot is process-local and does not persist.
- OD-04 remains open; the "last committed snapshot" query behaviour is provisional.
- No Minecraft process, client, server, world or instance was launched or modified.

## 7. Exit status

**Phase A3: COMPLETE** at the defined scope.

Region connectivity now has a frozen snapshot, a resumable budgeted job, staged components and an
atomic identity commit. The job's output is proven equal to the old synchronous builder across
budget sizes; the full suite is green; the AWE-7 digest and numerical evidence are unchanged; and
the pending-query behaviour is documented as a provisional OD-04 placeholder.

Next: **A4** per the approved sequence.
