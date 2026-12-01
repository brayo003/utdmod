# Actuation Rejection Coverage Matrix (Amendment F / G-06)

**Generated:** 2026-11-30 (UTC)
**Rule:** exercise every production validation rejection reason exposed by the public actuation
contract. The public gate owns seven primary reasons; the sink validator owns a finer sub-reason
set.

## 1. Public gate reasons (`ActuationRejectReason`)

The validation order is: source → world → server thread → chunk presence/load → rate limit → sink
validation/apply.

| Reason | Enum constant | Source check | Testable offline? | Live tested? | Evidence | Status |
|---|---|---|---|---|---|---|
| Unregistered source | `UNREGISTERED_SOURCE` | `IntegrationSourceRegistry.isRegistered` | Yes | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |
| No world | `NO_WORLD` | `UTDIntegrationActuation.preCheck` | Yes | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |
| Off server thread | `OFF_THREAD` | owning-thread check | Hard (needs a real server thread) | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |
| No target chunk | `NO_CHUNK` | `preCheck` chunk null check | Yes | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |
| Chunk not loaded | `CHUNK_UNLOADED` | `isChunkLoaded`, never force-loads | Hard (needs a real world) | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |
| Rate limited | `RATE_LIMITED` | `ActuationRateLimiter` | Yes for the limiter; live for the full gate | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |
| Sink rejected | `SINK_REJECTED` | validator + sink apply; one reason for steps 6–7 | Yes for the validator | No | `CAMPAIGN_EVIDENCE/S5-H/` | ❌ NOT_EXERCISED |

`validate()` is a read-only dry run and does not consume a rate-limit slot. `submit()` consumes the
slot only after all earlier checks pass. The sink never partially applies an event.

## 2. Sink validator sub-reasons (`SubstrateEventValidator.RejectReason`)

The validator declares 14 enum values. The pure validation path actually produces the first ten
below; the final four are gate/sink lifecycle values and may be reported instead of a raw validator
value.

| Validator reason | Trigger | Produced by pure validator? |
|---|---|---|
| `NULL_EVENT` | event is null | Yes |
| `MISSING_SOURCE` | `sourceId` absent | Yes |
| `MISSING_EVENT_TYPE` | `eventType` absent | Yes |
| `MISSING_CHUNK` | chunk absent | Yes |
| `BAD_MAPPING_VERSION` | `mappingVersion < 1` | Yes |
| `NON_FINITE_MAGNITUDE` | magnitude NaN/infinite | Yes |
| `NEGATIVE_MAGNITUDE` | magnitude < 0 | Yes |
| `MAGNITUDE_OVER_CAP` | magnitude > API cap | Yes |
| `UNKNOWN_ASPECT_KEY` | null aspect key | Yes |
| `BAD_ASPECT_VALUE` | aspect null, non-finite, < 0 or > 1 | Yes |
| `DIMENSION_MISMATCH` | event dimension ≠ world dimension | Declared; gate-level |
| `WRONG_THREAD` | wrong server thread | Declared; gate-level |
| `UNREGISTERED_SOURCE` | source not registered | Declared; gate-level |
| `RATE_LIMITED` | rate window | Declared; gate-level |

`SINK_REJECTED` is the public reason that wraps any of these; the detail string carries the finer
reason. A live test must verify both the public reason and the detail.

## 3. Offline boundary

- The pure validator and the rate limiter can be unit-tested without a world.
- `NO_WORLD`, `NO_CHUNK`, `UNREGISTERED_SOURCE` and validator bounds are structurally testable.
- `OFF_THREAD` and `CHUNK_UNLOADED` need a real server/world and remain runtime-only.
- No live rejection has been observed. The matrix is a coverage target, not a pass.

## 4. Status

- **Public reasons:** 7
- **Validator sub-reasons:** 14 declared (10 produced by the pure validator)
- **Exercised live:** 0
- **Evidence bundle required:** `CAMPAIGN_EVIDENCE/S5-H/`

See `demo/slim/live_campaign` Amendment F for the exact specification.
