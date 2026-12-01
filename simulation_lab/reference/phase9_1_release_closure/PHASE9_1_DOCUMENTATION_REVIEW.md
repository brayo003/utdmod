# PHASE 9.1 — DOCUMENTATION REVIEW (G-07, G-18, G-20, G-21, G-24)

## 1. Provenance

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Candidate JAR | SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |

## 2. G-07 — Release documentation — **PASS**

Release documentation set present under `docs/release/`:

| # | Required section | Document |
|---|---|---|
| 1 | Installation instructions | `docs/release/INSTALLATION.md` |
| 2 | MC + Fabric version requirements | `docs/release/INSTALLATION.md` |
| 3 | Java requirements | `docs/release/INSTALLATION.md` (Java 17) |
| 4 | Server/client compatibility | `docs/release/INSTALLATION.md` (`environment:"*"`, no runtime Baritone) |
| 5 | Configuration instructions | `docs/release/CONFIGURATION.md` |
| 6 | Commands and arguments | `docs/release/COMMANDS.md` |
| 7 | Public API and integration | `docs/release/API_AND_INTEGRATION.md` |
| 8 | Third-party integration example | `docs/release/API_AND_INTEGRATION.md` |
| 9 | Gameplay mechanics / player-facing behaviour | `docs/release/GAMEPLAY_AND_REGIONS.md` |
| 10 | Region creation, persistence, lifecycle | `docs/release/GAMEPLAY_AND_REGIONS.md` |
| 11 | Known limitations | `docs/release/KNOWN_LIMITATIONS.md` |
| 12 | Performance characteristics + measurement limits | `docs/release/PERFORMANCE.md` |
| 13 | Changelog | `CHANGELOG.md` |
| 14 | Updated README + index | `README.md`, `docs/INDEX.md` |
| 15 | Corrected `START_HERE.md` | `START_HERE.md` (rewritten) |

### Verification performed

- Commands in `COMMANDS.md` were checked against the registered server/headless command surface
  (`/utdserver mine|mineat|walk|regions|regioninfo|chunkinfo|perf`; `/utdheadless simulate_mining|test_ore|report`).
- API statements checked against `com/utdmod/api/UTDEnvironmentApi` and the reflective Baritone
  bridge; no undocumented command or API behaviour was invented.
- Version claims (MC 1.20.4, Fabric Loader 0.15.10 runtime 0.18.1, Fabric API `0.92.1+1.20.4`,
  Java 17) checked against `build.gradle` and `INSTALLATION.md`.
- `START_HERE.md` no longer describes the misleading debug build (25× mining injection, lowered
  thresholds). The obsolete text is **preserved as historical evidence** at
  `docs/archive/START_HERE_DEBUG_BUILD.md` and superseded, not erased.

## 3. G-18 — HUD density and terminology review — **NOT TESTED**

HUD wording/layout was changed in source (see `PHASE9_1_IMPLEMENTATION_CHANGES.md` §5), but the
prompt requires validation *"at normal gameplay resolution and a smaller supported resolution"* in a
graphical client. **No graphical client was launched in this pass**, so no density/terminology review
against a rendered HUD was performed and none is claimed. See `screenshots/NOTE.md`.

## 4. G-20 — Dead mixins and build warnings — **PASS**

- **Registered mixins**: `utdmod.mixins.json` lists exactly one — `SpawnHelperMixin`
  (`injectors.defaultRequire=1`).
- **Dead mixins**: six never-registered sources removed — `PiglinBrainMixin`,
  `VillagerEntityTradeMixin`, `CatEntityPhantomMixin`, `EndermanEntityMixin`, `LootTableMixin`,
  `RaidManagerMixin`. `src/main/java/com/utdmod/mixin/` now contains only `SpawnHelperMixin.java`.
- **No active injection behaviour was altered** to reduce a warning count.
- The full gate suite was re-run after the removal with no regression (see `PHASE9_1_TEST_RESULTS.md`).

## 5. G-21 — Phase 8 termination cause — **DEFERRED (UNKNOWN)**

**Investigated**: available logs, crash reports, process records and the Phase 9 evidence were
inspected. **No cause can be established** from the available evidence, so the cause is preserved as
**UNKNOWN**. Per the prompt, the absence of recurrence in Phase 9 is explicitly **not** treated as
proof of the original cause. **Type: insufficient evidence (not a demonstrated defect).**
**What would close it**: a reproducible termination with a captured crash report/JVM exit record.

## 6. G-24 — Session-scoped exploration — **PASS (documented)**

Exploration state is **session-scoped by design** and documented in
`docs/release/GAMEPLAY_AND_REGIONS.md`. It is intentionally **not** persisted and is clearly
distinguished from persistent regional state. Persistence was **not** added merely to make the gap
disappear. **Type: intentional design decision.**
