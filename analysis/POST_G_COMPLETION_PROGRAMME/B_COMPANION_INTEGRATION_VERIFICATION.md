# B — Companion Integration Verification (JustQuests / Scriptor / Jade / mob)

**Workstream:** B (Companion integration verification + optional-dependency isolation)
**Specification:** `check.txt` workstream list ("Workstream B: Companion integration verification
(JustQuests/Scriptor/Jade/mob isolation) + tests"); blaac §18/§19 (optional dependencies must never
become hard requirements; client-only types stay isolated)
**Date:** 2026-11-21
**Execution mode:** Headless engineering only. No Minecraft launch. Git read-only.
**Verification command:** `./gradlew test --tests 'com.utdmod.integration.*'` → BUILD SUCCESSFUL

---

## 1. Objective

Confirm that each optional companion integration (JustQuests, Scriptor, Jade) and the UTD-native mob
conditioning system is (a) functionally correct against its own contract and (b) isolated, so that an
absent companion can never break UTD startup or resolve a companion-typed class.

The core isolation property under test:

> With no companion mod present — and, in the headless unit-test runtime, with Fabric Loader itself
> absent — the optional-integration bootstrap must complete normally, resolving **no** companion
> integration class.

## 2. Isolation architecture `[SRC]`

| Layer | File | Mechanism |
|-------|------|-----------|
| Bootstrap | `src/main/java/com/utdmod/integration/IntegrationManager.java` | `registerOptionalIntegrations()` is the only call made by the main entrypoint. It never references a companion type; per companion it calls `loadIfPresent(modId, className)`, which short-circuits on `isModLoaded(modId)` and only then resolves the class via `Class.forName(...)` + reflective `register()`. |
| Loader guard | `IntegrationManager.isModLoaded` | Returns `false` on any `Throwable` (in particular `NoClassDefFoundError`/absent `FabricLoader`), so the headless runtime degrades to "nothing loaded". |
| Declared softness | `src/main/resources/fabric.mod.json` | Companions appear only under `"suggests"` (never `"depends"`), plus a dedicated `"jade"` entrypoint that Jade alone resolves. |
| Jade entrypoint | `fabric.mod.json` → `"jade": ["com.utdmod.integration.jade.UTDJadePlugin"]` | Jade resolves this via `FabricLoader.getEntrypointContainers("jade", IWailaPlugin.class)`. When Jade is absent the class is never loaded. |
| Compile-only jars | `build.gradle` lines 82–85 | `modCompileOnly files(...)` for the sanitized JustQuests copy, Scriptor, Jade and Architectury. None are on the test **runtime** classpath. |

### 2.1 JustQuests remapping fix `[SRC]`

`build.gradle` lines 25–56 document and implement the sanitized-copy workaround: Loom 1.4.6 hard-rejects
any jar whose manifest declares the newer `Fabric-Loom-Mixin-Remap-Type` attribute (introduced by the
Loom version used to build JustQuests 0.5.3). A build-tree **copy** is produced with that single
manifest attribute stripped; the installed artifact is never modified. This is the only companion jar
that cannot be consumed as-is.

## 3. Test coverage `[TEST]`

All counts below are read from the executed JUnit XML under `build/test-results/test/`.

### 3.1 Integration package

| Suite | Tests | What it proves |
|-------|-------|----------------|
| `IntegrationManagerTest` | **3** | Isolation: `isModLoaded` is false for every companion; `loadIfPresent` returns false without resolving the class; `registerOptionalIntegrations()` is a safe no-op with no companion and no Fabric Loader. |
| `IntegrationActuationCoreTest` | **10** | The shared 7-step `UTDIntegrationActuation` validation chain (source registration, bounds, rate limit, magnitude). |
| `JustQuestsRuleTest` | **10** | Companion-free predicates behind the JustQuests objectives (`RegionStateRule`, `SuccessionRule`, `SubstrateRule`): region-state matching, case-insensitivity, succession thresholds, substrate conditions. |
| `ScriptorActuationTest` | **15** | Companion-free spell policy (`SpellSubstrateMath`): eligibility, tension-response amplification clamping, infuse-region magnitude bounds; plus structural anchors on the Scriptor adapter classes. |
| `JadeIntegrationTest` | **13** | Companion-free presentation (`JadeTooltipModel`) and wire codec (`JadeSnapshotCodec`), including degradation to `UNAVAILABLE` for unknown enum names / absent ecology — plus structural isolation assertions (§4). |

Integration total: **51** tests, 0 failures.

### 3.2 UTD-native mob conditioning

| Suite | Tests |
|-------|-------|
| `MobConditioningEngineTest` | 23 |
| `ConditioningBandTest` | 12 |
| `MobConditioningServiceTest` | 7 |
| `MobConditioningConfigTest` | 6 |
| `SpeciesConditioningTest` | 5 |
| `MobConditioningMetricsTest` | 5 |
| **Subtotal** | **58** |

The mob system is UTD-native (not a companion), but it is included here per the workstream title. The
conditioning engine runs on a bounded tick interval and never performs a full-world entity scan
(project-memory hard constraint); the band/config tests pin the bounded, clamped behaviour.

## 4. Isolation evidence `[TEST]`

Structural assertions in `JadeIntegrationTest` that anchor the isolation contract to source:

- `fabricMetadataDeclaresTheJadeEntrypoint` — `fabric.mod.json` contains the `"jade"` entrypoint
  pointing at `com.utdmod.integration.jade.UTDJadePlugin`, and declares `"suggests"` (soft, not hard).
- `pluginRegistersAgainstTheEntityTargetOnTheCorrectLifecycles` — `registerEntityDataProvider`
  (server) and `registerEntityComponent` (client) are both installed; `@WailaPlugin` present.
- `serverProviderNeverForceLoadsAndReadsOnlyAuthoritativeApis` — provider checks `isChunkLoaded`,
  never calls `getChunk(...)`, reads only `UTDEnvironmentApi.snapshot` / `getEcology`.
- `clientTooltipIsAnIsolatedClassReadingOnlySynchronizedData` — client-only types live in their own
  class and never read `UTDEnvironmentApi` directly.
- `mainEntrypointDoesNotReferenceJadeTypes` — `UTDMod.java` contains neither `snownee.jade` nor
  `UTDJadePlugin`, proving Jade is discovered only through its own entrypoint.

The newly added `fullBootstrapIsASafeNoOpWhenNoCompanionIsPresent` closes the last gap: the earlier two
`IntegrationManagerTest` cases exercised `loadIfPresent`/`isModLoaded` in isolation, but nothing called
the actual entrypoint (`registerOptionalIntegrations()`) to prove the *combined* path is a clean no-op.

## 5. Verdict

| Item | Status |
|------|--------|
| JustQuests integration + rule tests | **PASS** `[TEST]` |
| Scriptor integration + policy tests | **PASS** `[TEST]` |
| Jade integration + codec/presentation tests | **PASS** `[TEST]` |
| Mob conditioning tests | **PASS** `[TEST]` |
| Optional-dependency isolation (bootstrap no-op) | **PASS** `[TEST]` |
| Companion-free runtime classload (no companion type resolved) | **PASS** `[INFER]` (proven via `loadIfPresent` returning false + Fabric Loader absent) |
| Live in-game companion behaviour | **`[RUNTIME-UNVERIFIED]`** — requires a Minecraft launch, out of scope for this headless phase |

No companion is a hard dependency; the compiled production jar carries no companion-typed reference on
any eagerly-loaded path.
