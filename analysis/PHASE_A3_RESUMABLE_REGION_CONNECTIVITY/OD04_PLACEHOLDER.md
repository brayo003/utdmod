# OD-04 — Region Queries During a Pending Build: DECIDED

**Status:** DECIDED by owner 2026-11-21
**Implementation:** `RegionManager.getRegionForChunk(...)`, `RegionManager.isRegionBuildPending()`
**Test:** `RegionDiscoveryJobTest.pendingBuildKeepsLastCommittedSnapshotVisible`

---

## Owner decision (recorded 2026-11-21)

**Option A: old committed snapshot until replacement is complete.**

The previous provisional behaviour (last committed snapshot while a job is pending) is now the
confirmed permanent contract, not a placeholder.

### Full decision rationale

Consider a region splitting into two regions. During the rebuild:

- Some chunks may already have been assigned to the first new region.
- Others may still belong to the old region.
- The second new region may not yet exist.

If external systems query this intermediate state they can receive contradictory region identities.
A quest might conclude the player has entered a new region while Jade still shows the old identity.
An ecological actuator could act on an incomplete region classification.

**The confirmed contract is:**

1. Keep the old region graph published throughout a split/merge job.
2. Build the replacement graph entirely in a separate staging area.
3. Validate the replacement graph completely.
4. Commit the new graph atomically as a single logical transition.
5. Notify listeners **after** publication (consistent with Phase E D2 fix).

All ordinary queries continue seeing a complete, internally consistent region graph at all times.

The old snapshot must be clearly identifiable as the last committed topology, not misrepresented
as the newest calculation. Region information may temporarily lag behind actual substrate changes —
this lag is explicitly accepted as preferable to an internally inconsistent region graph.

---

## Confirmed behaviour

While a `RegionDiscoveryJob` is pending:

- `RegionManager.getRegionForChunk(world, chunk)` returns the **last atomically committed**
  region for that chunk.
- `RegionManager.getRegions()` returns the last committed immutable list.
- Neither ever returns a partial component or transitions `null` solely because a build is in
  flight.
- Publication happens only at commit; the previous snapshot remains internally consistent until
  then.

`RegionManager.isRegionBuildPending()` exposes the pending state for callers that want to observe
it without changing the query result.

---

## Interaction with OD-02 and OD-03

The two-layer state model established by OD-03 (published vs working) applies here too. The last
committed region graph is the published layer. The in-progress job builds the working layer.
Commit is the atomic transition from working to published.

OD-02's epoch identifier requirement applies: the committed region snapshot should carry or be
associated with the epoch at which it was committed, so telemetry can correlate region topology
with substrate state precisely.

---

## What is now decided and closed

- Region queries return the last committed snapshot during a pending build. ✔
- Listeners are notified after publication, not before. ✔
- The old snapshot is not misrepresented as current. ✔
- Lag between substrate changes and published region topology is accepted. ✔
- Atomic commit on job completion is required. ✔
