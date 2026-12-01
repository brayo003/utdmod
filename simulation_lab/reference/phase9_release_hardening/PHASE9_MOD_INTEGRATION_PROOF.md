# Phase 9 — Mod Integration Proof

**Status:** **Integration deferred** (external third-party mod unavailable offline)
**Example adapter:** `CompanionCropGrowthAdapter` (not registered, not a third-party mod)

---

## 1. Selection attempt [measured]

A bounded third-party integration was attempted under the offline constraint. No suitable
third-party crop/forestry/wildlife mod JAR was available locally with a verifiable 1.20.4 Fabric
build and license review. Fetching one was not possible in the offline environment, and adding an
unreviewed mod to the disposable server would not have produced a defensible comparison.

No mod was selected merely because it is popular. The Phase 9 result is therefore explicitly
deferred rather than fabricated.

## 2. What was delivered instead

### 2.1 Public read API

`UTDEnvironmentApi` (see `PHASE9_API_AND_INTEROPERABILITY_AUDIT.md`) exposes chunk and region
state, history counters and region-change events with an explicit availability contract.

### 2.2 Example companion adapter

`CompanionCropGrowthAdapter.growthMultiplier(snapshot)` demonstrates a bounded crop-growth rule:

| Snapshot condition | Multiplier |
|---|---:|
| null / unavailable / unloaded / no region | 1.00 |
| `FRACTURED` | 0.55 |
| `STRAINED` | 0.75 |
| `ANCIENT` | 0.85 |
| `DORMANT` | 0.95 |
| `GROWING` | 1.05 |
| `cropsHarvested >= 32` in non-stressed region | up to 1.15 |

The adapter imports only `com.utdmod.api.UTDEnvironmentApi`; it does not import core, ecology or
tension implementation classes. It is example code and is not registered by UTD.

### 2.3 Behaviour comparison (headless)

`CompanionCropGrowthAdapterTest` verifies:

- **without UTD / unavailable data:** exactly neutral (`1.0`) — a companion behaves like vanilla;
- **unloaded chunk:** neutral;
- **no region:** neutral;
- **with UTD region state:** bounded change according to the table;
- **history influence:** the crop-history bonus applies only in non-stressed regions and is
  capped;
- **range:** result always in `[0.5, 1.15]`.

This is a **contract comparison in tests**, not a with-UTD versus without-UTD run of a real
third-party mod.

## 3. Required integration criteria

| Criterion | Status |
|---|---|
| Third-party mod works without UTD | NOT TESTED (no mod selected) |
| Integration absent/disabled in baseline | PASS by construction (example not registered) |
| UTD supplies a real signal | PASS (API snapshot; tested) |
| Integration consumes signal through documented interface | PASS (adapter test) |
| Third-party mechanic behaves differently with UTD | **NOT TESTED** |
| Difference reproducible | NOT TESTED for a real third-party mod |
| Integration tolerates missing/unavailable UTD data | PASS (neutral fallback tests) |
| Disabling integration restores normal behaviour | PASS for the unregistered example; NOT TESTED for a real mod |

## 4. Classification

**Integration deferred.**

Reasons:

- no offline-compatible, license-reviewed third-party mod was available;
- a real comparison requires the third-party mod's own growth hook and a controlled world;
- the example adapter proves the API shape, not an ecosystem.

The UTD core remains independently usable and has no mandatory third-party dependency.

## 5. What would complete this gate

A later phase should:

1. select a specific 1.20.4 Fabric crop/forestry mod with a documented growth API;
2. run a controlled with-UTD / without-UTD crop-growth comparison;
3. verify the mod still works when UTD is absent;
4. verify disabling the adapter restores vanilla behavior;
5. record the mod version, license and JAR hash.

## 6. Measured evidence vs interpretation

**Measured:** API signatures, adapter multipliers, neutral fallback tests, full test suite.

**Interpretation:** that the API is shaped correctly for such an integration. No claim is made
that a real third-party integration was demonstrated.
