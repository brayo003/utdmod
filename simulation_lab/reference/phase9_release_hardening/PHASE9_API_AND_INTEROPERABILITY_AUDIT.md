# Phase 9 — API and Interoperability Audit

**Status:** API usable with documented limitations
**Public surface:** `com.utdmod.api.UTDEnvironmentApi`, `SubstrateEvent`, `SubstrateEventSink`,
`SubstrateEventValidator`, example adapter
**API version:** `UTDEnvironmentApi.API_VERSION = 1`

---

## 1. What a companion mod can do [measured from source]

### 1.1 Read environmental state

`UTDEnvironmentApi.snapshot(ServerWorld, ChunkPos)` returns an immutable
`EnvironmentSnapshot` containing:

- explicit `Availability`: `AVAILABLE`, `NO_REGION`, `CHUNK_UNLOADED`, `UNAVAILABLE`;
- world id and chunk coordinates;
- local tension, activation, memory, field depth, transport, structural resistance;
- traversal exposure;
- region identity, state, age, maturity, chunk count;
- region history counters (trees, mined, fires, structures, animals, crops).

The snapshot never force-loads a chunk. Unloaded chunks return `CHUNK_UNLOADED` with zeros, and
`NO_REGION` distinguishes a loaded but unformed region from a false zero.

### 1.2 Observe region changes

`registerRegionChangeListener` returns an unregister handle. Notifications are
`CREATED`, `STATE_CHANGED`, `DESTROYED`, `MERGED` with identity, world, previous/new state, age,
chunk count and merge target.

- Listeners run on the server thread.
- A listener that throws is isolated; it cannot break other listeners or substrate integration.
- A faulty listener is tested explicitly.

### 1.3 Submit supported inputs

`SubstrateEventSink.apply(ServerWorld, SubstrateEvent)` validates and applies:

- checked `sourceId`, `eventType`, `chunk`, `mappingVersion`;
- finite, non-negative magnitudes with explicit caps;
- aspect inputs in `[0, 1]`;
- optional disturbance/burst impulse.

It never force-loads a chunk. The caller must supply a `ServerWorld`; a null world is a skipped
result, not an exception.

### 1.4 Version and missing data

`API_VERSION` is explicit. Additive fields may appear in later versions. Missing or unavailable
data is represented by an availability enum, not by a misleading "everything is zero" record.

## 2. What is not exposed / limitations

| Limitation | Consequence |
|---|---|
| Read API is chunk-at-a-time | No bulk region scan or time-series query |
| No durable exploration history API | Session-scoped exploration is not a public long-term signal |
| `SubstrateEvent` uses `AspectType` from `com.utdmod.tension` | A companion needs that enum (or string resolution) to submit aspects |
| No public write access to A/M/D/B/S | Intentional: adapters submit validated events rather than mutating field state |
| Listener callbacks are server-thread only | A companion must not block or mutate the world in a listener |
| No formal semantic-versioned event schema beyond `mappingVersion` and `SCHEMA_VERSION` | A companion must tolerate additive changes |
| No documented binary-compatibility guarantee across major UTD versions | Companion should check `API_VERSION` |
| `SubstrateEventSink` imports internal implementation classes | The public signature is stable, but the implementation is not isolated behind a service loader |

These limitations mean the API is **usable with limitations**, not "complete".

## 3. Tests [measured]

- `UTDEnvironmentApiTest` — null world/chunk unavailability, listener lifecycle, listener
  isolation, version visibility.
- `CompanionCropGrowthAdapterTest` — neutral behaviour when UTD is absent/unloaded/no region;
  bounded multiplier under region states; history bonus cap.
- Full suite: 723 tests / 104 classes / 0 failures.

## 4. Bounded integration example

`CompanionCropGrowthAdapter` consumes only `UTDEnvironmentApi`:

- returns `NEUTRAL = 1.0` when data is unavailable, unloaded, or no region;
- returns `0.55` for `FRACTURED`, `0.75` for `STRAINED`, `0.85` for `ANCIENT`,
  `0.95` for `DORMANT`, `1.05` for `GROWING`;
- adds a small bounded bonus (max `1.15`) when `cropsHarvested >= 32` in a non-stressed region;
- clamps to `[0.5, 1.15]`.

It is an example only; UTD does not register it and it changes no vanilla crop behaviour. See
`PHASE9_MOD_INTEGRATION_PROOF.md`.

## 5. Audit verdict

| Question | Answer |
|---|---|
| Can another mod read environmental state? | Yes |
| Can it identify the chunk/region? | Yes |
| Can it read history? | Yes, current counters per region |
| Can it submit supported inputs? | Yes, via validated `SubstrateEventSink` |
| Can it observe changes? | Yes, region-change listeners |
| Can it distinguish missing/transient values? | Yes, availability enum |
| Can it avoid internal implementation classes? | Mostly; `SubstrateEvent` requires `AspectType` |
| Is the API documented? | In this report and source Javadoc; no separate public API manual |
| Is it thread-safe? | Server-thread contract; no cross-thread blocking |

**Classification:** API usable with limitations. External third-party integration is deferred
(see next report), not claimed as demonstrated.

## 6. Measured evidence vs interpretation

**Measured:** method signatures, availability behaviour, listener isolation tests, adapter
multipliers, absence of force-load paths.

**Interpretation:** that this is sufficient for a companion to integrate without internal
classes. The `AspectType` dependency and missing bulk/time-series APIs are concrete caveats.
