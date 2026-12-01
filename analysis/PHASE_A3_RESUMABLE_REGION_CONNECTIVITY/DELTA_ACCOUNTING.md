# Phase A3 Delta Accounting

## Files touched by A3

| File | Status | Role |
|------|--------|------|
| `src/main/java/com/utdmod/core/RegionManager.java` | modified | capture/job/commit wiring, pure identity helper, OD-04 seam |
| `src/main/java/com/utdmod/core/RegionDiscoverySnapshot.java` | added | frozen discovery input |
| `src/main/java/com/utdmod/core/RegionDiscoveryJob.java` | added | resumable budgeted BFS + atomic commit |
| `src/test/java/com/utdmod/core/RegionDiscoveryJobTest.java` | added | reference comparison and contract tests |
| `analysis/PHASE_A3_RESUMABLE_REGION_CONNECTIVITY/` | added | this evidence package |

No other production or test source file was modified by A3.

## Unchanged prior-phase sources

The ten files recorded in `analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256`
all verify unchanged after A3:

```
cd /home/lenovo/Git/new_world
sha256sum -c analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256
# 10/10 OK
```

That covers the A2 epoch/queue classes, the A1 boundary, `ChunkTensionData`, `SubstrateState`,
`InterpretationService`, `ResearchObserver` and their tests.

## Baseline caveat for `RegionManager.java`

`RegionManager.java` carried substantial pre-existing uncommitted changes before Phase A3:

- committed `HEAD` version: 242 lines;
- pre-A3 working version: 740 lines;
- post-A3 version: 783 lines.

Neither A1 nor A2 touched `RegionManager.java`, so their evidence packages do not contain a
pre-A3 hash for it. The committed `HEAD` file is therefore **not** a valid A3 baseline, and A3
does not claim a reverse-edit hash against it. Doing so would wrongly attribute pre-existing
working-tree changes to A3.

Instead, A3's behavioural delta is bounded by:

1. the literal old-order reference implementation embedded in `RegionDiscoveryJobTest`;
2. zero-tolerance equality of every committed component field at multiple budgets;
3. the unchanged AWE-7 deterministic digest and byte-identical `numerical.csv`;
4. the full suite passing with only A3's 12 new tests added.

## Behavioural delta summary

Unchanged:

- active-chunk condition and derived tension input;
- world/seed/neighbour/pop ordering;
- component statistics and floating-point accumulation order;
- identity tie-breaks, age/maturity inheritance, fresh allocation monotonicity;
- dormant restoration, lifecycle events, ephemeral ids, publication atomicity;
- persistence schema and cadence.

Changed structurally:

- discovery reads a frozen snapshot instead of live state;
- discovery is sliced by node/edge budgets;
- components are staged and committed atomically;
- identity allocation happens at commit, and an abort leaves the allocator untouched;
- pending state and work counters are observable;
- external queries have a documented provisional OD-04 behaviour.

## Historical work not claimed

AWE-7/AWE-8/AWE-9 campaigns, Phase A1 and Phase A2 are not A3 work. Their evidence directories and
manifests were read-only for this phase. Pre-existing dirty files elsewhere in the working tree are
also not A3 work.
