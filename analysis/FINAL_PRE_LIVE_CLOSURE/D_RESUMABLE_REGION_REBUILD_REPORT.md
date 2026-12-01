# Workstream D — Resumable region rebuild production wiring

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: D (check.txt §10)
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Tag discipline: `[SRC]` source fact · `[TEST]` automated test observed · `[MEASURED]` executed harness · `[INFER]` architectural inference · `[BLOCKED]` owner decision outstanding · `[RUNTIME-UNVERIFIED]` not executed in a live server.

---

## 1. Objective (check.txt §10)

> Connect the existing `RegionDiscoveryJob` to the production scheduler.
> Historical audits indicate that `RegionManager.refresh()` currently invokes
> `runToCompletion()`, allowing an entire graph rebuild to occur synchronously in one tick.

The resumable discovery infrastructure already existed on disk; the workstream is
independently actionable and consists of proving the production refresh path is genuinely
**bounded, resumable, atomic and cancellation-safe**, and of producing the required tests.

---

## 2. Historic finding vs current state

| Item | Historical audit claim | Current production state | Basis |
| --- | --- | --- | --- |
| `RegionManager.refresh()` completion | invoked `runToCompletion()` (whole graph in one tick) | advances a persisted job by an explicit node/edge budget | `[SRC]` |
| In-flight job persistence | none | `private static volatile RegionDiscoveryJob activeJob;` | `[SRC]` |
| Per-refresh bound | `O(N)` | `O(nodeBudget + edgeBudget)` = `O(4096 + 16384)` | `[SRC]` |
| Previous snapshot visibility | n/a | previous `publishedRegions` retained until commit (`OD-04`) | `[SRC]` |
| Shutdown cleanup | n/a | `SERVER_STOPPING` → `RegionManager.abortPendingRegionBuild()` | `[SRC]` |

**Conclusion:** the synchronous `runToCompletion()` call has been removed from the recurring
production refresh path. The `runToCompletion()` entry point still exists on
`RegionDiscoveryJob` and is used only by the single-shot reference path in tests and harnesses,
never by `refresh(...)`. `[SRC]`

---

## 3. Production wiring (source facts)

### 3.1 Failure to resume is structurally impossible

`RegionManager.refresh(MinecraftServer, long)` [`RegionManager.java#L390-L420`]:
1. `ensureHydrated(server)`.
2. `RegionDiscoveryJob job = activeJob;` — resume the in-flight job if one exists.
3. If `job == null`, `captureDiscoverySnapshot(server, tick)` then `beginRegionBuild(snapshot)` —
   a fresh walk **only** when none is pending.
4. `job.step(discoveryNodeBudget, discoveryEdgeBudget)` — the bounded slice.
5. `TickBudget.record(REGION_DISCOVERY, Δnodes + Δedges)` — A6 accounting.
6. `if (!job.isComplete()) return;` — retain previous published snapshot (`OD-04`), resume next tick.
7. On completion, `job.commit()` in a `try/finally { endRegionBuild(job); }`, then
   `applyCommittedRegions(server, tick, committed)` — publication is atomic and same-call.

### 3.2 Budgets

`[SRC]` `DEFAULT_DISCOVERY_NODE_BUDGET = 4096`, `DEFAULT_DISCOVERY_EDGE_BUDGET = 16384`
(`RegionManager.java#L89-L92`). The docstring records that the pre-existing single-shot path
stepped `runToCompletion()` with the same `4096/16384`, so the per-call bound is **not a new
performance envelope** — it is the same work moved from one tick to many.

### 3.3 Test seams

`setDiscoveryBudgetForTesting(int,int)` clamps to `max(1,·)` (`RegionManager.java#L441-L444`);
`resetDiscoveryBudget()` restores production values (`#L447-L450`). These are package-private and
used only by tests and the headless oracle harness.

### 3.4 Cancellation and shutdown

- `abortPendingRegionBuild()` (`RegionManager.java#L429-L438`): if a job is `OPEN`, `job.abort()`,
  then `endRegionBuild(job)`. No-op when nothing is pending.
- Wired into server shutdown at `UTDMod.java#L119-L123`:
  `ServerLifecycleEvents.SERVER_STOPPING` → `RegionManager.abortPendingRegionBuild()` before
  `persistNow(server)`, so a partially-built graph cannot survive into a later same-JVM server.

### 3.5 Atomicity and no partial visibility

`[SRC]` Publication happens only through `applyCommittedRegions(...)`, after `job.commit()`
returns a fully-built `Commit`. Before that, `getRegionForChunk(...)`/`getRegions()` continue
serving the previous `publishedRegions` object.

---

## 4. Changes arriving during a rebuild — contract (check.txt requirement)

check.txt requires: *"Handle newly changed substrate state while a rebuild is in progress.
Define whether such changes invalidate, restart or queue another rebuild."*

**Defined behaviour: QUEUE (defer to the next refresh after commit).** `[SRC]`

- The walk operates on a **frozen** `RegionDiscoverySnapshot` captured at job start
  (`captureDiscoverySnapshot(...)`), so live state changes cannot corrupt an in-flight walk.
- While `activeJob != null`, `refresh(...)` resumes the same job and does **not** re-capture;
  a second `beginRegionBuild(...)` throws `IllegalStateException` (single in-flight build).
- Therefore a change arriving mid-rebuild is not partially published and does not start a
  concurrent build: it is observed by the **next** refresh, which runs on a fresh snapshot after
  the current job commits.
- **Semantic implication (disclosed):** the published graph reflects the snapshot frozen when the
  job started and may lag by the number of ticks the job takes. This lag is a property of the
  existing bounded design, not of this workstream; it changes *when* a result is published, never
  *what* the deterministic walk produces for the same frozen inputs.

No change was made to region connectivity rules, merge/split semantics or identity rules.

---

## 5. Determinism / differential equivalence

`[MEASURED]` Headless harness `RegionBoundedDiscoveryEvidence`
(`simulation_lab/reference/java/com/utdmod/reference/region/RegionBoundedDiscoveryEvidence.java`,
run via `./gradlew runRegionBoundedDiscovery`), 48×48 = 2304 connected chunks, bounded budget
50 nodes / 200 edges vs effectively unbounded single-shot:

```
BOUNDED-DISCOVERY: refreshes=47 pending_observed=true bounded_regions=1 single_shot_regions=1 equivalent=true
BOUNDED-DISCOVERY: PASS
```

The bounded multi-slice result is field-level equivalent (chunk membership, count,
mean/max tension, state) to the single-shot reference. Per-refresh log
(`analysis/POST_G_COMPLETION_PROGRAMME/data/region_bounded_discovery.csv`, sha256
`5e10dc5f02970e3793a5a095c6d8a48accdc32034a9047c0ecffae3ce2ea4327`):
47 refreshes report `pending=true, published_regions=0` (nothing published while in flight),
the 48th commits `published_regions=1, published_chunks=2304`, then `single_shot` also
`1` region / `2304` chunks. This is the strongest available differential for D. `[MEASURED]`

`[MEASURED]` The whole-programme AWE-7 re-validation remains byte-identical:
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS integrated_chain=PASS live_minecraft=NOT EXERCISED`;
`analysis/AWE7_VALIDATION/numerical.csv` sha256 `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`
and `SUMMARY.txt` sha256 `f4ee705cd7aefb61a9041412b6b5f68ca9af8dce28ee3a1488b49cb25468f0fb`
unchanged from pre-programme evidence.

---

## 6. Required tests (check.txt §10) — mapping

| # | Required test | Providing test(s) | Result |
| --- | --- | --- | --- |
| 1 | Small graph completion | `RegionDiscoveryJobTest.emptySnapshotCompletesImmediatelyAndCommitsNothing`, `budgetedJobMatchesSynchronousReferenceAtEveryBudget` (small `sampleSnapshot`) | `[TEST]` pass |
| 2 | Large graph over multiple ticks | `RegionDiscoveryBoundedWorkTest.graphLargerThanTheBudgetCompletesAcrossMultipleSlicesAndMatchesSingleShot` (70×70=4900 > budget) | `[TEST]` pass |
| 3 | Node-budget enforcement | `RegionDiscoveryJobTest.nodeBudgetAloneStillPreservesPopOrderAndSums`, `zeroBudgetsMakeNoProgress` | `[TEST]` pass |
| 4 | Edge-budget enforcement | `RegionDiscoveryJobTest.budgetedJobMatchesSynchronousReferenceAtEveryBudget` (varies node+edge budgets) | `[TEST]` pass |
| 5 | Snapshot stability during rebuild | `RegionDiscoveryBoundedWorkTest.pendingBuildKeepsPreviousPublishedSnapshotVisible`, `RegionDiscoveryJobTest.pendingBuildKeepsLastCommittedSnapshotVisible` | `[TEST]` pass |
| 6 | Atomic publication | harness (§5) + `pendingBuildKeepsPreviousPublishedSnapshotVisible` (`getRegions()` unchanged until commit) | `[TEST]`/`[MEASURED]` pass |
| 7 | Changes arriving during rebuild | `RegionDiscoveryBoundedWorkTest.changesArrivingDuringRebuildAreQueuedNotPartiallyPublished` (queued, no second concurrent build, no partial publish) | `[TEST]` pass |
| 8 | Failed rebuild | `RegionDiscoveryJobTest.commitIsRejectedUntilTheWalkCompletes` (incomplete walk cannot commit → nothing published) | `[TEST]` pass |
| 9 | Cancellation | `RegionDiscoveryJobTest.abortDiscardsStagedWorkAndLeavesTheSnapshotUntouched`, `RegionDiscoveryBoundedWorkTest.abortPendingRegionBuildDiscardsAnInFlightJob` | `[TEST]` pass |
| 10 | Server shutdown | `RegionDiscoveryBoundedWorkTest.abortIsWiredIntoServerShutdown` (asserts `UTDMod` hook) | `[TEST]` pass |
| 11 | Deterministic output vs synchronous | `RegionDiscoveryJobTest.budgetedJobMatchesSynchronousReferenceAtEveryBudget`, `oneWorkUnitAtATimeIsEquivalentToSingleRun`, harness `equivalent=true` | `[TEST]`/`[MEASURED]` pass |

Total: `RegionDiscoveryJobTest` 12 tests + `RegionDiscoveryBoundedWorkTest` 10 tests = **22 tests, 0 failures**.
Full-suite run and per-test evidence: see `D_REGION_REBUILD_TEST_EVIDENCE.md`.

---

## 7. Acceptance

| Criterion | Status |
| --- | --- |
| PRE-14 Region rebuild uses resumable bounded execution | **PASS** |
| PRE-15 Previous region snapshot remains visible until atomic publication | **PASS** |

Neither criterion depends on an outstanding owner decision.

---

## 8. Limitations / honest gaps

- The D differential (`equivalent=true`) compares bounded multi-slice output to a single-shot
  walk of the **same frozen snapshot**. It does not independently re-derive the walk against a
  distinct reference implementation; the reference is the legacy `runToCompletion()` order.
  This is a strong but bounded differential. `[INFER]`
- Live-server behaviour (tick timing under a real scheduler, world-set churn during a rebuild)
  is `[RUNTIME-UNVERIFIED]`; no Minecraft server was launched (B-27 unauthorized).
- The "changes arriving during rebuild" contract is **queue/defer**; the alternative
  (invalidate/restart on change) was not implemented because the frozen-snapshot design already
  prevents partial visibility and preserves determinism. This is a design disposition, recorded
  here for the owner, not an unresolved defect.
