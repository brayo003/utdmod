# Phase A4 Delta Accounting

## Files touched by A4

| File | Status | Role |
|------|--------|------|
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | modified | cursor map, lifecycle, `selectChunks` wiring, runtime counters |
| `src/main/java/com/utdmod/core/Region.java` | modified | `getMembershipFingerprint()` + `fingerprintMembership(...)` |
| `src/main/java/com/utdmod/ecology/RegionSelectionCursor.java` | added | persistent O(limit) cycle cursor |
| `src/test/java/com/utdmod/ecology/RegionSelectionCursorTest.java` | added | literal legacy reference + contract tests |
| `analysis/PHASE_A4_BOUNDED_SPATIAL_SELECTION/` | added | this evidence package |

No other production or test source file was modified by A4.

## Unchanged prior-phase sources

The ten files recorded in `analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256`
all verify unchanged after A4:

```
cd /home/lenovo/Git/new_world
sha256sum -c analysis/PHASE_A2_INTEGRATION_EPOCH/POST_A2_SOURCE_HASHES.sha256
# 10/10 OK
```

That covers the A1 boundary, A2 epoch/queue classes, `ChunkTensionData`, `SubstrateState`,
`InterpretationService`, `ResearchObserver` and their tests.

`POST_A4_SOURCE_HASHES.sha256` records the four A4-touched source files.

## Baseline caveat

`RegionEcologyManager.java` and `Region.java` both carried substantial pre-existing uncommitted
changes before Phase A4 (both were already listed as `M` in the working tree). There is no clean
pre-A4 hash for either file, and the committed `HEAD` versions are not a valid A4 baseline, so A4
does **not** claim a reverse-edit hash against them. Attributing their pre-existing working-tree
content to A4 would be incorrect.

Instead, A4's behavioural delta is bounded by:

1. the literal legacy implementation embedded in `RegionSelectionCursorTest` as the reference
   oracle;
2. zero-tolerance equality of the cycle permutation, coverage and rollover order;
3. the explicit, owner-approved semantic change (per-invocation reseed → persisted cycle offset);
4. the unchanged AWE-7 deterministic digest and byte-identical `numerical.csv`;
5. the full suite passing with only A4's 12 new tests added (1,182 → 1,194).

## Behavioural delta summary

Unchanged:

- small-region "return all" behaviour and zero-limit result;
- the Fisher–Yates swap sequence and canonical member order;
- thresholds, coefficients, ecological and substrate equations;
- spatial snapshotting, neighbour sampling, propagule pressure, litter-exchange semantics;
- unloaded-chunk filtering and litter-exchange neighbour exclusion;
- region-step cadence and scheduling;
- persistence schema and cadence.

Changed (structural + one approved semantic change):

- per-call O(N) copy+shuffle → persistent O(limit) cycle cursor;
- O(N) work confined to cursor creation (membership change) and cycle rollover;
- successive invocations advance within a persisted cycle instead of reseeding every tick
  (**approved A4 semantic change**), with rollover seeding the next cycle from the rollover call;
- cursor lifecycle tied to live identities and cleared on transient-cache reset;
- new observational counters (`selection_*`) in the runtime snapshot.

## Historical work not claimed

AWE-7/AWE-8/AWE-9 campaigns and Phases A1/A2/A3 are not A4 work. Their evidence directories and
manifests were read-only for this phase. Pre-existing dirty files elsewhere in the working tree are
also not A4 work.
