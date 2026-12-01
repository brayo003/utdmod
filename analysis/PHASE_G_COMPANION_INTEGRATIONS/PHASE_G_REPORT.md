# Phase G — Companion Integrations

**Date:** 2026-11-21
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase F (`analysis/PHASE_F_STATE_PROVIDER/`), COMPLETE — 1,217 tests, AWE-7 digest `a0163ec5…`
**Governing directive:** `demo/slim/blaac` §23 (build verification), §24–28 (per-integration test requirements), §29 (documentation), §30 (report sections A–I), §31 (execution order), §32 (definition of completion)
**Gate artefact:** `JAR_INSPECTION_REPORT.md` (bytecode inspection of the installed companion JARs, delivered before any integration code was written)
**Scope:** Phase G of the approved sequence A → B → C → D → E → F → G. Add optional companion integrations for **JustQuests**, **Scriptor** and **Jade**, and audit UTD's **native mob systems**, **without** changing UTD's simulated semantics.

Evidence tags: `[SRC]` = observed in source/bytecode; `[TEST]` = produced by an automated test run in this repository; `[INFER]` = reasoned from observed evidence; `[RUNTIME-UNVERIFIED]` = not exercised without launching Minecraft.

---

## A. Files changed

### A.1 New production files (untracked additions)

Integration layer — `src/main/java/com/utdmod/integration/`:

| File | Role |
|------|------|
| `IntegrationManager.java` | companion-free bootstrap; reflective `loadIfPresent(modId, className)`; degrades to "off" on any `Throwable` |
| `IntegrationSourceRegistry.java` | allowed-source set + `Identifier.tryParse` validation; additive/idempotent |
| `UTDIntegrationActuation.java` | the single actuation gate (source → world → thread → chunk → rate limit → sink) |
| `ActuationRateLimiter.java` | per-source / per-(dimension,chunk) interval limiter, bounded, stale-pruning |

JustQuests — `src/main/java/com/utdmod/integration/justquests/` (9 files): `RegionStateRule`, `SubstrateRule`, `SuccessionRule`, `UTDRegionStateObjective`, `UTDSubstrateConditionObjective`, `UTDSuccessionObjective`, `UTDDiscoverRegionObjective`, `UTDJustQuestsIntegration`, `UTDJustQuestsActuationCommand`.

Scriptor — `src/main/java/com/utdmod/integration/scriptor/` (8 files): `ScriptorActuationConfig`, `SpellSubstrateMath`, `ScriptorSpellSupport`, `UTDInfuseRegionAction`, `UTDTensionResponseAction`, `UTDRegionalDescriptor`, `UTDRegionTargetSubject`, `UTDScriptorIntegration`.

Jade — `src/main/java/com/utdmod/integration/jade/` (6 files): `JadeSnapshotView`, `JadeTooltipModel`, `JadeSnapshotCodec`, `UTDServerDataProvider`, `UTDClientTooltip`, `UTDJadePlugin`.

Native mob systems — `src/main/java/com/utdmod/mob/` (6 files): `MobConditioningEngine`, `MobConditioningService`, `MobConditioningConfig`, `MobConditioningMetrics`, `SpeciesConditioning`, `ConditioningBand`.

- **Production additions: 33 files** (4 core + 9 JustQuests + 8 Scriptor + 6 Jade + 6 mob).

### A.2 New test files (untracked additions)

`src/test/java/com/utdmod/integration/`: `IntegrationActuationCoreTest`, `IntegrationManagerTest`, `jade/JadeIntegrationTest`, `justquests/JustQuestsRuleTest`, `scriptor/ScriptorActuationTest`.
`src/test/java/com/utdmod/mob/`: `MobConditioningEngineTest`, `MobConditioningServiceTest`, `MobConditioningConfigTest`, `MobConditioningMetricsTest`, `SpeciesConditioningTest`, `ConditioningBandTest`.

- **Test additions: 11 files.**

### A.3 Modified tracked files

| File | Change |
|------|--------|
| `build.gradle` | added companion JARs as `modCompileOnly files(...)` from `${companion_jars_dir}` (JustQuests with a sanitization block, Scriptor, Jade, architectury); **no version changes** |
| `src/main/resources/fabric.mod.json` | added `"jade"` entrypoint and a `suggests` block (`justquests`, `scriptor`, `jade`) |
| `src/main/java/com/utdmod/UTDMod.java` | `IntegrationManager.registerOptionalIntegrations()` at mod init; `ScriptorActuationConfig.load(props)` during config load |
| `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` | added `registeredIds()` / `registeredCount()` for reachability evidence |
| `src/test/java/com/utdmod/field/MobBehaviorActuatorTest.java` | +3 registration/reachability tests (9 → 12) |

### A.4 Evidence

`analysis/PHASE_G_COMPANION_INTEGRATIONS/` (this package).

No other production or test source file was modified by Phase G.

---

## B. Integration API implementation

The integration layer is **companion-free**: no `com.ssblur.*`, `snownee.*`, `com.erikedits.*` or
`net.architectury.*` type appears in these four classes, so they load and unit-test without any
companion mod present.

- **`IntegrationManager.registerOptionalIntegrations()`** — the only bootstrap. For each companion it
  calls `loadIfPresent(modId, className)`, which checks `FabricLoader.getInstance().isModLoaded(modId)`
  and then `Class.forName(className).getMethod("register").invoke(null)`. **Any** `Throwable` is
  caught and recorded as "integration off" — a missing or incompatible companion can never abort UTD
  startup and never forces eager loading of companion-typed classes. `[SRC]`
- **`IntegrationSourceRegistry`** — the closed set of sources permitted to actuate UTD state:
  `utdmod:scriptor_spell` and `utdmod:justquests_reward`. Registration is additive and idempotent and
  validates each id with `Identifier.tryParse` (malformed ids are rejected, not stored). `[SRC]`
- **`UTDIntegrationActuation.submit(...)`** — the **single** entry gate for external actuation. Order:
  registered-source check → non-null world → server-thread check → non-force-loaded, loaded chunk
  check → rate limit → delegate to `SubstrateEventSink.apply`. Returns a `Result` with
  `Status{ACCEPTED,REJECTED}` and `RejectReason{NO_WORLD,OFF_THREAD,NO_CHUNK,CHUNK_UNLOADED,UNREGISTERED_SOURCE,RATE_LIMITED,SINK_REJECTED}`. `[SRC]`
- **`ActuationRateLimiter`** — per-source and per-(dimension, chunk) minimum interval
  (`DEFAULT_INTERVAL_TICKS = 5`), bounded at `MAX_ENTRIES = 4096` with stale pruning, so a hostile or
  buggy caller cannot grow an unbounded map. `[SRC]`

Tests: `IntegrationActuationCoreTest` (10), `IntegrationManagerTest` (2). **`[TEST]`**

---

## C. JustQuests

- Custom objectives registered at **mod init** via `QuestObjective.register(String, MapCodec)` — the
  only window that precedes datapack decode (confirmed in `JAR_INSPECTION_REPORT.md` §1.2). `[SRC]`
- Four objectives: `utdmod:region_state`, `utdmod:substrate_condition`, `utdmod:succession_stage`,
  `utdmod:discover_region`. `[SRC]`
- **Evaluation is driven, not observed:** JustQuests exposes no generic `test()` path for registered
  objectives, so `UTDJustQuestsIntegration` runs a `ServerTickEvents.END_SERVER_TICK` driver at
  `DRIVER_INTERVAL_TICKS = 5` that calls
  `QuestProgressService.advance(player, objective -> <utd amount for objective>)`. `[SRC]`
- The three `*Rule` classes are companion-free and hold the amount logic, so they unit-test headlessly.
- Actuation source `utdmod:justquests_reward` is registered with the integration source registry;
  `/utdquest actuate <magnitude>` drives it through `UTDIntegrationActuation.submit(...)`. `[SRC]`

Tests: `JustQuestsRuleTest` (10). **`[TEST]`**

---

## D. Scriptor

- The binding registry **exists, is public, and is sufficient** (`ScriptorRegistry.register(Identifier,
  Word)` → `WordRegistry`), superseding the earlier blaac doubt; **no Scriptor modification was
  required.** (`JAR_INSPECTION_REPORT.md` §2) `[SRC]`
- Two `Action`s — `utdmod:infuse_region` and `utdmod:tension_response` (cost 2.0) — plus
  `utdmod:regional` (`Descriptor`, implements `CastDescriptor`) and `utdmod:region_target`
  (`Subject`). World/position resolve from `Targetable` (`getLevel()` / `getTargetBlockPos()`). `[SRC]`
- `ScriptorActuationConfig` exposes bounded operator-configurable magnitudes
  (`scriptor_actuation_enabled` = true default, `scriptor_max_magnitude`, `scriptor_tension_gain`,
  `scriptor_base_magnitude`, `scriptor_tension_reference`, `scriptor_tension_min_factor`,
  `scriptor_tension_max_factor`). `[SRC]`
- `SpellSubstrateMath` is companion-free and holds the pure magnitude/tension math
  (`hasStoredSubstrate`, `hasActiveRegion`, `clampMagnitude`, `infuseMagnitude`, `tensionFactor`,
  `tensionResponseMagnitude`), so the numeric contract is unit-testable without Scriptor. `[SRC]`
- Actuation source `utdmod:scriptor_spell` is registered with the integration source registry. `[SRC]`
- Registration happens at mod init (`UTDScriptorIntegration.register`), which is additive and survives
  datapack reloads. `[SRC]`

Tests: `ScriptorActuationTest` (15). **`[TEST]`**

---

## E. Jade

- 1.20.4 plugin: `UTDJadePlugin implements IWailaPlugin`, reached through the `jade` Fabric
  **entrypoint** added to `fabric.mod.json`. `[SRC]`
- `register(IWailaCommonRegistration)` registers the server/common data provider;
  `registerClient(IWailaClientRegistration)` registers the client component. The client-only adapter
  is a **separate class** (`UTDClientTooltip`) so client-only Jade/MC types are never resolved on a
  dedicated server. `[SRC]`
- **Server-authoritative values:** `UTDServerDataProvider` (`UID = utdmod:entity_state`) packs a
  `JadeSnapshotView` onto the wire via `appendServerData(NbtCompound, EntityAccessor)`; the client
  reads only `accessor.getServerData()` and never queries UTD state itself. `[SRC]`
- Presentation is owned by the companion-free `JadeTooltipModel` (and encoded by `JadeSnapshotCodec`),
  so the exact tooltip text is unit-testable without Jade. Missing state is never shown as a
  fabricated zero: `UNAVAILABLE`, `CHUNK_UNLOADED` and `UNINITIALIZED` are stated explicitly. `[SRC]`
- The packaged JAR carries the entrypoint and a `suggests` entry for `jade`; **Jade is not a hard
  dependency** (verified below). `[SRC]`

Tests: `JadeIntegrationTest` (13). **`[TEST]`**

---

## F. Native mob systems

- `MobConditioningEngine` is a **pure** hysteresis engine (no Minecraft types); `ConditioningBand`
  and `SpeciesConditioning` encode the banding/species policy; `MobConditioningMetrics` accumulates
  counters; `MobConditioningConfig` holds bounds. `[SRC]`
- `MobConditioningService.conditionChunk(...)` is the bounded adapter that reads regional state and
  applies conditioning; `MobBehaviorActuator` is the thin actuation adapter (`"mob_behavior"`)
  registered with `FieldActuatorRegistry`. Registry reachability is now asserted directly
  (`registeredIds()` / `registeredCount()`). `[SRC]`
- Bounded execution: a 5-tick interval and per-entity latching; no full-world entity scans
  (consistent with the standing performance constraint). `[SRC]`

Tests: `MobConditioningEngineTest` (23), `ConditioningBandTest` (12), `MobConditioningConfigTest` (6),
`MobConditioningMetricsTest` (5), `MobConditioningServiceTest` (7), `SpeciesConditioningTest` (5),
`MobBehaviorActuatorTest` (12, +3 new). **`[TEST]`**

---

## G. Build and test results

Per `demo/slim/blaac` §23 the build was verified with a **clean, from-scratch** run (not incremental),
and the produced JAR was inspected.

### G.1 Build `[TEST]`

- Command: `./gradlew -I /tmp/utd-isolated-build.init.gradle clean build --console=plain`
- Result: **BUILD SUCCESSFUL in 1m 49s**, 11 actionable tasks all executed (including `clean`,
  `compileJava`, `jar`, `remapJar`, `test`, `build`).
- Log: `BUILD_TEST_RUN.log`.
- `[INFER]` Loom's configure phase downloads the intermediary mappings jar, so `--offline` cannot be
  used for this project; the run used the network. The build directory was isolated
  (`/tmp/utd-build-isolated`) to avoid concurrent IDE interference on the shared `build/` tree.

### G.2 Full test suite `[TEST]`

- **1,305 tests, 0 failures, 0 errors, 0 skipped, 166 suites.**
- Phase F recorded baseline: 1,217.
- Phase G test classes and their counts (from the JUnit XML reports):

  | Suite | Tests |
  |-------|------:|
  | `integration.IntegrationActuationCoreTest` | 10 |
  | `integration.IntegrationManagerTest` | 2 |
  | `integration.jade.JadeIntegrationTest` | 13 |
  | `integration.justquests.JustQuestsRuleTest` | 10 |
  | `integration.scriptor.ScriptorActuationTest` | 15 |
  | `mob.MobConditioningEngineTest` | 23 |
  | `mob.ConditioningBandTest` | 12 |
  | `mob.MobConditioningConfigTest` | 6 |
  | `mob.MobConditioningMetricsTest` | 5 |
  | `mob.MobConditioningServiceTest` | 7 |
  | `mob.SpeciesConditioningTest` | 5 |
  | `field.MobBehaviorActuatorTest` (extended) | 12 |

### G.3 Packaged JAR verification `[SRC]`

- Artefact: `/tmp/utd-build-isolated/libs/utdmod-1.4.0-road-ecology.jar`
  (2,886,435 B, sha256 `cd04d13a58166c018df866d0054acfe1ff3c2ecbb69b51aa1d8fe9816227d922`).
- Packaged `fabric.mod.json` carries `main`, `client`, and the new `jade` entrypoint, plus the
  `suggests` block (`justquests`, `scriptor`, `jade`). Copy: `PACKAGED_FABRIC_MOD.json`.
- **36** `com/utdmod/integration/` class entries and **11** `com/utdmod/mob/` class entries are present.
- **No nested companion JARs** (`justquests`/`scriptor`/`jade`/`architectury`) and **no `META-INF/jars`
  entry** appear in the archive ⇒ the optional dependencies are confirmed **non-mandatory** (blaac §23).
- No companion version was changed; the companion JARs are compile-time only.

### G.4 Test-type classification (blaac §30 G, §28)

| Dimension | Status |
|-----------|--------|
| **Compiled** | YES — all 33 production + 11 test files compile (G.1) |
| **Automated test passed** | YES — 1,305 / 0 / 0 / 0 (G.2) |
| **Runtime test passed** | **NO** — no live runtime was started |
| **In-game test passed** | **NO** — Minecraft was never launched (B-27 unresolved) |
| **Not tested** | live JustQuests objective advancement, live Scriptor spell casting, live Jade tooltip rendering, live mob conditioning, world/server-bound reads |

No in-game test is claimed. Per blaac §28, an in-game test is only valid if Minecraft was launched and
the behaviour observed; that is not the case here and is explicitly out of scope (B-27).

---

## H. Remaining limitations

- The companion-typed adapters are proven by **source-contract + metadata assertions** and by
  companion-free unit tests; their **runtime behaviour under the companions is untested** (no
  Minecraft launch).
- The JustQuests driver, Scriptor actions and Jade plugin are exercised only headlessly; live
  integration requires an authorized Fabric server/client session (B-27).
- AWE-7 was **not re-run** in Phase G. Its deterministic digest (`a0163ec5…`) and numerical evidence
  were verified in Phase F; per the standing preference, history is established from existing evidence
  rather than by re-running completed campaigns. Phase G additionally changes `build.gradle`, so the
  `build.gradle` entry in `analysis/AWE7_MANIFEST.sha256` now drifts (see `REPOSITORY_PRESERVATION.md`).
  The AWE-7 verdict is **not** reinterpreted.
- The pinned reference contract carries the **same five pre-existing drift files** as before Phase G
  (`Region.java`, `RegionManager.java`, `TensionManager.java`, `ChunkTensionData.java`,
  `SubstrateState.java`); **no Phase G file is contract-pinned**. No refresh was performed (separately
  authorized). See `REFERENCE_CONTRACT_STATUS.md`.
- Phases C and D remain deferred pending OD-02/03/04; Phase B remains BLOCKED.

---

## I. Git safety

### I.1 Initial and final status

- Branch `main`; HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e` — **unchanged** across Phase G.
- No `git reset`, `git clean`, `git stash`, `git checkout`, `git restore`, branch change, commit or
  push was performed.

Measured working-tree state:

| Category | Count |
|----------|------:|
| Staged (index) changes | 10 |
| Unstaged tracked modifications | 188 |
| Untracked files | 9,143 |

### I.2 Pre-existing staged changes preserved

The **10** staged entries are all pre-existing and unrelated to Phase G, and were left untouched:

```
R100 docs/architecture_audit/*.md  ->  docs/archive/*.md   (9 renames)
D    docs/audits/CANONICAL_SUBSTRATE_AUDIT.md              (1 deletion)
```

### I.3 Ownership

Phase G claims only the 33 production files, 11 test files, the 5 modified tracked files and this
evidence directory, listed in `DELTA_ACCOUNTING.md` and hashed in `POST_G_SOURCE_HASHES.sha256`. All
other dirty and untracked content is pre-existing work from earlier phases or unrelated changes and is
**not** claimed by Phase G. No Minecraft client, server, world or instance was launched or modified.

---

## Exit status

**Phase G: COMPLETE at the defined (headless) scope.**

Companion integrations for JustQuests, Scriptor and Jade are implemented in a companion-free,
`isModLoaded`-gated layer; the native mob systems are audited and covered; the clean full build
succeeds; the suite is green (1,305 / 0 / 0 / 0); the packaged JAR carries the new entrypoint and
proves the optional dependencies non-mandatory; and all historical evidence and pre-existing dirty
state are preserved. Runtime/in-game acceptance belongs to an authorized Fabric session (B-27).
