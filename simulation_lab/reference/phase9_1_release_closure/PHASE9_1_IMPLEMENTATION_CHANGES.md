# PHASE 9.1 — IMPLEMENTATION CHANGES

This document lists **source-level** changes present in the Phase 9.1 candidate. Each entry states
whether it was verified in source (and where), and whether a runtime/visual validation is outstanding.

Provenance: commit `6a997755b235f5bd84590bc8d583b8cd8560973e`; candidate JAR
`build/libs/utdmod-1.3.1-phase9.1.jar` SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d`.

No theoretical coefficient, threshold, integration equation or established gameplay mechanic was
modified in this pass.

---

## 1. G-05 — `sounds.json` resource-defect fix

- **Change**: removed the top-level `_comment` string from
  `src/main/resources/assets/utdmod/sounds.json`. Vanilla deserialises every top-level key as a
  sound-event object; a bare string key aborted the whole sound registry (`Invalid sounds.json`).
- **Verified in source**: yes — the file now begins directly with a real event object
  (`"block_ritual_degrade": { … }`).
- **Outstanding**: graphical-client resource-load log / acceptance of custom events was **not**
  captured (see `screenshots/NOTE.md`). JSON validity alone is not claimed as success.

## 2. G-06 — `tension_stabilizer` model + texture

- **Change**: added
  `src/main/resources/assets/utdmod/models/item/tension_stabilizer.json` and
  `src/main/resources/assets/utdmod/textures/item/tension_stabilizer.png` (Damping Rod).
- **Verified in source**: yes — both files present (101 B model, 152 B texture).
- **Outstanding**: in-client inventory / held rendering **not** validated.

## 3. G-08 — Actuator invocation timing instrumentation

- **Change**: `com/utdmod/diag/InvocationProfiler` records per-invocation durations for overall
  `actuate`, `ore`, `crop` and `surface` regeneration with a bounded ring buffer, emitting a
  periodic `[UTD-PERF] resource_regeneration.<op> count=… min_us/mean_us/median_us/p90/p95/p99/max_us total_ms …` line.
- **Verified**: live distributions captured in `raw_logs/battery_perf.log` and
  `raw_logs/g10_crop_probe.json`.

## 4. G-09 — Tick-time instrumentation

- **Change**: `com/utdmod/diag/TickTimeProfiler` records per-tick durations and emits a 60-second
  `[UTD-PERF] mspt count=… mean_ms=… median_ms=… p90/p95/p99/max_ms … tps=… overrun50=… warning100=… sample_s=…`
  distribution; exposed via `/utdserver perf` and `/utdserver perf reset`.
- **Verified**: live idle + active distributions captured in `raw_logs/battery_perf.log`.

## 5. G-11 — Formed-region HUD (code only)

- **Change**: default HUD shows `Region <id> <STATE> <n> chunks age <n>` when a region is active at
  the player position and `No region here` otherwise; the detailed research overlay is hidden
  behind the `H` key. Missing `en_us` keybind translations were added.
- **Verified in source**: yes. **Not** validated graphically (G-11 remains NOT TESTED).

## 6. G-15 / G-16 — Region persistence hardening

- **Change**: `RegionPersistentState`:
  - `save(File)` writes a complete `.dat.tmp`, `FileChannel.force(true)`, then `ATOMIC_MOVE` over
    `utd_region_state.dat` with a non-atomic fallback. Logs `[UTD-PERSIST] atomic_save_ok file=… bytes=…`.
  - `SCHEMA_VERSION=1`, `MIN_SUPPORTED_SCHEMA_VERSION=1`, `FILE_ID="utd_region_state"`; future
    records (`schema > SCHEMA_VERSION`) are quarantined and the file's `highestSeenSchema` marker is
    preserved when re-emitted so an older build cannot silently reinterpret them.
- **Verified**: live G-15 (schema 999 quarantine+preserve, schema 0→v1) and G-16 (SIGKILL mid-save
  leaves a complete valid NBT). See `PHASE9_1_PERSISTENCE_AND_RECOVERY.md`.

## 7. G-20 — Dead-mixin removal

- **Change**: removed six never-registered mixin sources (`PiglinBrainMixin`, `VillagerEntityTradeMixin`,
  `CatEntityPhantomMixin`, `EndermanEntityMixin`, `LootTableMixin`, `RaidManagerMixin`).
  `SpawnHelperMixin` remains the only entry in `utdmod.mixins.json`.
- **Verified in source**: `src/main/java/com/utdmod/mixin/` now contains only `SpawnHelperMixin.java`;
  `utdmod.mixins.json` lists only `SpawnHelperMixin`. No runtime injection behaviour was altered.

## 8. G-07 — Release documentation set

- **Change**: added `docs/release/{README,INSTALLATION,CONFIGURATION,COMMANDS,API_AND_INTEGRATION,GAMEPLAY_AND_REGIONS,KNOWN_LIMITATIONS,PERFORMANCE}.md`,
  rewrote root `START_HERE.md`, added `CHANGELOG.md`, and archived the misleading debug-build
  instructions to `docs/archive/START_HERE_DEBUG_BUILD.md`.
- **Verified**: documented commands and API re-checked against source. See
  `PHASE9_1_DOCUMENTATION_REVIEW.md`.

---

## Files touched (verification pointers)

| Path | Status |
|---|---|
| `src/main/resources/assets/utdmod/sounds.json` | modified (comment removed) |
| `src/main/resources/assets/utdmod/models/item/tension_stabilizer.json` | added |
| `src/main/resources/assets/utdmod/textures/item/tension_stabilizer.png` | added |
| `src/main/java/com/utdmod/diag/InvocationProfiler.java` | added |
| `src/main/java/com/utdmod/diag/TickTimeProfiler.java` | added |
| `src/main/java/com/utdmod/core/RegionPersistentState.java` | modified (atomic save, schema) |
| `src/main/java/com/utdmod/client/ui/TensionHud.java` | modified (Region line) |
| `src/main/java/com/utdmod/mixin/` | 6 dead mixins removed |
| `docs/release/*` | added |
| `START_HERE.md`, `CHANGELOG.md`, `README.md` | rewritten/linked |

**Not changed**: substrate field coefficients, integration cadence, region formation threshold,
crystallization gates, HUD mechanics, telemetry schema semantics.
