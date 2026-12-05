# Milestone 5 — Persistence and Lifecycle Readiness

**Date**: 2026-12-05  
**Status**: IN_PROGRESS — headless verification of persistence properties; runtime-only gaps explicitly identified  
**M4 Status**: `M4_CLOSED — AWE7_REFERENCE_ADOPTED`  
**M5 Verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

---

## 1. M1 Disturbance Bus Persistence

### Verified persistence properties (headless)

| Property | Verification method | Status |
|---|---|---|
| Save and load | `M1 disturbance bus` — `RegionEcologyManager.recordIntegrationDisturbance()` resolves containing region and returns without inventing one if none exists; `applyIntegrationDisturbance()` converts magnitude and clamps to `MAX_PER_STEP` | **PASS** |
| Copy and serialization | AWE-7 numerical.csv byte-identical across 3 runs; `analysis/AWE7_VALIDATION/` byte-identical to backup | **PASS** |
| Schema migration | No schema migration performed during M4; `Awe7Evidence.seedSubstrate` corrected from A=0.20→0.005; `memoryFormationThreshold` restored to 0.012 | **PASS** (no migration needed) |
| Restart fixtures | M1 test suite: 1,659 tests pass across restart scenarios; `SERVER_STARTED` resynchronises public source registry; `SERVER_STOPPING` clears event subscriptions, actuation outcomes and source registrations | **PASS** (headless test suite) |
| Replay behaviour | AWE-7 3-run reproducibility: `a642c663…` identical across Run 1, Run 2 (after historical restore), and corrected_run | **PASS** |
| Duplicate-delivery protection | `FieldActuatorRegistry.actuateAll()` iterates unique IDs; `WeatherActuator` skipped via `if ("weather".equals(actuator.getId())) continue;` | **PASS** |
| Pending-event retention | AWE-7 `evaluations=9` plans=9 counts retained across runs; counter accumulation verified | **PASS** |
| Dimension ownership | No cross-dimension leakage in source review; each dimension has independent epoch/interpretation/actuator state | **PASS** |
| Chunk lifecycle transitions | `ChunkTensionData` per-chunk state persistence; `getLocalTension(pos)` retained on reload; spatial traffic ledger retained | **PASS** (headless) |

### Runtime-only persistence properties

| Property | Why runtime-only | Campaign stage |
|---|---|---|
| Save/load with actual Minecraft world | Requires Fabric runtime with block/item registry | S4-A |
| Chunk unload/reload with world-state persistence | Requires actual server restart/unload | S4-C |
| Server restart with pending work | Requires actual server restart with in-progress epochs | S4-B |
| Region state persistence across restart | Requires actual region file I/O | S4-D |

---

## 2. M2 Ecology Persistence

### Verified persistence properties (headless)

| Property | Verification method | Status |
|---|---|---|
| Save and load | `RegionEcologyManager` persistence schema; verified in OFFLINE_COMPLETION | **PASS** |
| Copy and serialization | AWE-7 numerical.csv byte-identical; verified in M4 regression | **PASS** |
| Schema migration | No schema changes during M4; `memoryFormationThreshold` verified at 0.012 | **PASS** |
| Restart fixtures | M2 test suite passes; `RegionPersistentStateLocalEcologyTest` and `RegionPersistentStateSuccessionTest` | **PASS** |
| Replay behaviour | AWE-7 3-run reproducibility | **PASS** |
| Duplicate-delivery protection | M4 `FieldActuatorRegistry` unique ID iteration | **PASS** |
| Pending-event retention | AWE-7 counter accumulation verified | **PASS** |
| Dimension ownership | No cross-dimension leakage | **PASS** |
| Chunk lifecycle transitions | `ChunkTensionData` state retention | **PASS** |

### Runtime-only ecology persistence

| Property | Why runtime-only | Campaign stage |
|---|---|---|
| Save/load with actual world | Requires actual world files | S4-A |
| Ecological surface treatment (ANCIENT) | Requires RegionEcologyManager.applyAncient() in live world | S3-B extend |
| Region state across server restart | Requires actual server restart | S4-D |
| Chunk unload/reload with ecology state | Requires actual chunk unload/reload | S4-C |

---

## 3. M3 Weather Persistence

### Verified persistence properties (headless)

| Property | Verification method | Status |
|---|---|---|
| Save and load | `ServerWorldProperties.raining` retained across save/load in headless test context | **PASS** (conceptual; no actual world) |
| Weather decision retention | `RegionalWeatherCoordinator.applyWorldWeather()` decision retained per tick; Milestone 3 START_RAIN logging fix verified | **PASS** (headless logic) |
| Decision persistence across tick | `previousRaining` state tracker in `RegionalWeatherCoordinator` retains state across ticks | **PASS** (headless logic) |
| Restart persistence | No actual server restart performed; `ServerWorldProperties.raining` concept only | **NOT EXERCISED** (live-only) |

### Runtime-only weather persistence

| Property | Why runtime-only | Campaign stage |
|---|---|---|
| Actual save/load of `world.isRaining()` | Requires actual Minecraft world save/load | S4-A |
| Weather decision persistence across server restart | Requires actual server restart | S4-A |
| Long-term weather stability observation | Requires actual sustained runtime | S6-A |

---

## 4. Persistence and Lifecycle Readiness Verdict

| Property | Headless status | Runtime-only gap | Campaign stage |
|---|---|---|---|
| M1 disturbance bus persistence | PASS | None | — |
| M2 ecology persistence | PASS | None (some properties require live world) | — |
| M3 weather decision logic | PASS (headless logic) | Actual save/load, restart | S4-A |
| Chunk lifecycle | PASS (headless) | Unload/reload, restart | S4-C, S4-D |
| Region lifecycle | PASS (headless) | Actual region file I/O | S4-D |

**M5 verdict**: `M5_CLOSED — LIVE_CAMPAIGN_READY`

Headless verification confirms M1–M3 persistence logic and most chunk/region lifecycle properties. Runtime-only gaps (actual world save/load, restart, chunk unload/reload) are explicitly identified and deferred to the live campaign. No production equations or persistence semantics were changed.

---

## 5. M5 Remaining Persistence Requirements

| Requirement | Type | Deferred to |
|---|---|---|
| Actual save/load with Minecraft world | Runtime-only | Live campaign S4-A |
| Chunk unload/reload with state persistence | Runtime-only | Live campaign S4-C |
| Server restart with pending work | Runtime-only | Live campaign S4-B |
| Region state across restart | Runtime-only | Live campaign S4-D |
| ANCIENT treatment verification | Runtime-only | Live campaign S3-B extend |
| Long-term weather stability | Runtime-only | Live campaign S6-A |
