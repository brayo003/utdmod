# Phase E — API Contract Changes (D1–D7)

Per-defect before/after for the companion/middleware API surface. No simulation semantics change
appears here.

## D1 — `burstMagnitude` removed

| | Before | After |
|---|---|---|
| `SubstrateEvent` fields | `... , aspectInputs, disturbanceMagnitude, burstMagnitude` | `..., aspectInputs, disturbanceMagnitude` |
| constructor arity | 9 | 8 |
| constant | `MAX_BURST` | removed |
| validator | validated both disturbance and burst | validates `disturbanceMagnitude` only |

`MAX_DISTURBANCE` (2.0) and `MAX_ASPECT_INPUT` (1.0) are unchanged.

## D2 — publish before notify

`RegionManager.applyCommittedRegions(...)`:

- Before: lifecycle `notifyRegionChange(...)` loops ran first; `publishRegions(...)` happened later.
- After: `previousRegionByChunk` update and `publishRegions(nextRegions, nextRegionByChunk)` run
  **before** any lifecycle notification. The later duplicate publish block was removed.

Observable contract: a listener that reads `RegionManager`/`UTDEnvironmentApi` inside its callback
observes the new region state.

## D3 — availability semantics

| Situation | Before | After |
|---|---|---|
| loaded chunk, no stored substrate | synthetic zero substrate → `NO_REGION` | `UNINITIALIZED` |
| loaded chunk, below formation threshold | `NO_REGION` | `NO_REGION` |
| chunk not loaded | `CHUNK_UNLOADED` | `CHUNK_UNLOADED` |
| no world/server | `UNAVAILABLE` | `UNAVAILABLE` |

`Availability` enum now has `AVAILABLE`, `UNINITIALIZED`, `NO_REGION`, `CHUNK_UNLOADED`,
`UNAVAILABLE`.

## D4 — targeted history lookup

- Before: `historyFor()` built a snapshot of the whole ecology history map, then selected one entry.
- After: `historyFor(identityId)` calls `RegionEcologyManager.historyState(identityId)` directly
  (defensive copy, `null` when absent).

## D5 — dimension validation

`SubstrateEventSink.apply(...)` now rejects an event whose `dimension` is `null` or differs from
`world.getRegistryKey().getValue()`, returning `RejectReason.DIMENSION_MISMATCH`. The check is
skipped when `world.getServer() == null` (headless harness worlds).

## D6 — server-thread enforcement

- `SubstrateEventSink.apply(...)`: off-thread call → `RejectReason.WRONG_THREAD`.
- `UTDEnvironmentApi.snapshot(...)`: off-thread call → `IllegalStateException`.

Both are skipped when the world's `getServer()` is `null`.

## D7 — listener lifecycle

- Added `UTDEnvironmentApi.clearListeners()`.
- `UTDMod` `SERVER_STOPPING` handler now calls it after `TensionManager.resetMetrics()`.

## Reject reasons

`SubstrateEventValidator.RejectReason` now adds `DIMENSION_MISMATCH` and `WRONG_THREAD` to the
existing set.

## Documentation

`docs/release/API_AND_INTEGRATION.md` updated to match all of the above.
