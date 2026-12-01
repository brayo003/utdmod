# Changelog

## 1.3.1-phase9.1 — 2026-11-16 (Phase 9.1 release-closure candidate)

Release-closure pass on top of the Phase 9 baseline (`utdmod-1.3.jar`, SHA-256
`afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`). No theoretical
coefficient, threshold, equation or established gameplay mechanic was changed.

### Fixed

- **Custom sounds now load.** Removed the top-level `_comment` string from
  `assets/utdmod/sounds.json`, which vanilla interprets as an event object and rejects, causing
  the whole resource pack sound registry to fail (`Invalid sounds.json`). All event definitions
  and referenced files were re-checked.
- **`tension_stabilizer` renders.** Added
  `assets/utdmod/models/item/tension_stabilizer.json` and
  `assets/utdmod/textures/item/tension_stabilizer.png` (Damping Rod).
- **Crash-safe region persistence.** `RegionPersistentState.save(File)` now writes a complete
  temporary file, forces it to disk and atomically moves it over `utd_region_state.dat`. A hard
  kill during a save leaves either the previous complete file or the new complete file.
- **Future-schema downgrade safety.** A state file written by a newer schema keeps its newer
  schema marker when re-emitted, so quarantined records are not silently reinterpreted by an
  older build.

### Added

- **Tick-time instrumentation (G-09).** `TickTimeProfiler` records per-tick durations, emits a
  60-second `[UTD-PERF] mspt ...` distribution (mean/median/p90/p95/p99/max, TPS, overruns) and
  exposes `/utdserver perf` and `/utdserver perf reset`.
- **Actuator timing instrumentation (G-08).** Per-invocation distributions for overall
  `actuate`, ore regeneration, crop regeneration and surface recovery, with a bounded ring
  buffer and period logging.
- **Formed-region HUD.** The default HUD now shows `Region <id> <STATE> <n> chunks age <n>` when
  a region is active at the player's position, and `No region here` otherwise. The detailed
  research overlay is unchanged but hidden behind `H`.
- **Keybind translations.** Added missing `en_us` labels for the UTD keybinds and category.
- **Release documentation set** under `docs/release/`: installation, configuration, commands,
  API/integration, gameplay/regions, limitations and performance.
- **Persistence regression tests** for atomic save and future-schema preservation.

### Removed

- Six dead, unregistered mixin source files (`PiglinBrainMixin`, `VillagerEntityTradeMixin`,
  `CatEntityPhantomMixin`, `EndermanEntityMixin`, `LootTableMixin`, `RaidManagerMixin`). They
  were never listed in `utdmod.mixins.json` and had no runtime effect. `SpawnHelperMixin` remains
  the only registered mixin.

### Documentation

- Root `START_HERE.md` now describes the actual release workflow. The previous debug-build
  instructions are preserved verbatim at `docs/archive/START_HERE_DEBUG_BUILD.md`.
- `docs/INDEX.md` points to the release documentation.
- `README.md` links the release notes and states the current release status.

## 1.3.0 — Phase 9 baseline

See `simulation_lab/reference/phase9_release_hardening/` for the full Phase 9 evidence set. That
artifact remains unchanged and is not superseded as historical evidence.
