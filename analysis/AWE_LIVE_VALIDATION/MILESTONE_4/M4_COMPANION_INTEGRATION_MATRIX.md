# Milestone 4 — Companion Integration Matrix

## M4-A — JustQuests (complete)

### Registration pathway
- **Class**: `UTDJustQuestsIntegration.register()` (`src/main/java/com/utdmod/integration/justquests/UTDJustQuestsIntegration.java` line 45)
- **Gate**: `IntegrationManager` reflective gate behind `FabricLoader.isModLoaded("justquests")` try/catch; UTD main entrypoint never statically references JustQuests (blaac §19)
- **Order**: Must precede quest-datapack decode; registered at mod init before datapacks are loaded
- **Four objective types registered** via `QuestObjective.register(TYPE_ID, MAP_CODEC)`:
  1. `utdmod:region_state` — `UTDRegionStateObjective` + `RegionStateRule`
  2. `utdmod:substrate_condition` — `UTDSubstrateConditionObjective` + `SubstrateRule`
  3. `utdmod:succession_stage` — `UTDSuccessionObjective` + `SuccessionRule`
  4. `utdmod:discover_region` — `UTDDiscoverRegionObjective` + `RegionStateRule` (requireRegion=true)

### Runtime evaluation driver
- **Driver**: `ServerTickEvents.END_SERVER_TICK.register(UTDJustQuestsIntegration::onEndServerTick)` line 62
- **Cadence**: `DRIVER_INTERVAL_TICKS = 5L` line 38; objective state polled for each player at most once per 5 ticks
- **Per-player evaluation**: `evaluatePlayer(player)` line 88; computes `PlayerContext` (lazy snapshot: `UTDEnvironmentApi.snapshot(world, pos)` + `UTDStateProvider.serverThreadProvider().getEcology()`); calls `QuestProgressService.advance(player, objective -> amountFor(objective, context))` line 98
- **amountFor() dispatch** lines 105-118: routes to per-objective `amount(context.environment())`; foreign objectives return 0; ecology objective uses `context.ecology()`

### Four objective types (verified headlessly via source)

| TYPE_ID | Class | Evaluated field | `amount()` delegate | Rule class |
|---|---|---|---|---|
| `utdmod:region_state` | `UTDRegionStateObjective` | `EnvironmentSnapshot` (region state) | `rule().amount(env)` | `RegionStateRule(state, minAge, minMaturity, minChunks, requireRegion)` |
| `utdmod:substrate_condition` | `UTDSubstrateConditionObjective` | `EnvironmentSnapshot` (local tension/activation/memory/depth/resistance) | `rule().amount(env)` | `SubstrateRule(minLocalTension, minActivation, minMemory, minFieldDepth, minStructuralResistance)` |
| `utdmod:succession_stage` | `UTDSuccessionObjective` | `EcologySnapshot` (succession stage) | `rule().amount(ecology)` | `SuccessionRule(stage, minStageIndex)` |
| `utdmod:discover_region` | `UTDDiscoverRegionObjective` | `EnvironmentSnapshot` (region presence) | `rule().amount(env)` | `RegionStateRule(state, minAge, minMaturity, minChunks, true)` (requireRegion enforced) |

### Actuation command
- **Command**: `/utdquest actuate <magnitude>` (`UTDJustQuestsActuationCommand.java` line 34)
- **Registration**: `CommandRegistrationCallback.EVENT` registers literal `utdquest` → literal `actuate` → `DoubleArgumentType.doubleArg(0.0, SubstrateEvent.MAX_DISTURBANCE)` → `executes(actuate)` lines 43-48
- **Permission**: source requires level 2 (operator) line 44
- **Execution**: retrieves player, world, chunk; magnitude from argument; submits via `UTDIntegrationActuation.submit(world, IntegrationSourceRegistry.JUSTQUESTS_REWARD, EVENT_TYPE, chunk, Collections.emptyMap(), magnitude, world.getTime())` lines 67-74
- **Result**: `Result.accepted()` → sends feedback "[UTD] quest reward actuation accepted at chunk.x,chunk.z (magnitude=magnitude)"; rejected → logs warning + sends error feedback lines 76-86
- **Event type**: `EVENT_TYPE = new Identifier("utdmod", "quest_reward")` line 37

### Integration source registry
- **Registration**: `IntegrationSourceRegistry.register(IntegrationSourceRegistry.JUSTQUESTS_REWARD)` line 58
- **Source key**: `JUSTQUESTS_REWARD` — used as the source for `UTDIntegrationActuation.submit()` gate checks (source validation, rate limit, aspect validation, sink)

### JustQuests verdict
- **Registration**: PASS — all four TYPE_IDs + MAP_CODECs registered at mod init before datapack decode; reflective gate behind `IntegrationManager`; optional dependency (costs nothing if absent; degrades to "integration off", not "UTD fails to start")
- **Runtime evaluation**: PASS — `DRIVER_INTERVAL_TICKS=5` bounded driver; `QuestProgressService.advance()` advances objectives; `amountFor()` dispatches to per-objective `amount()`; foreign objectives return 0; player snapshot lazy (zero work when no active quests)
- **Actuation command**: PASS — `/utdquest actuate <magnitude>` submits bounded perturbation through integration gate; source check, rate limit, sink validation all operational; accepted/rejected with feedback
- **Overall JustQuests**: **PASS** (headless verification of registration, evaluation, and actuation pathways)

## M4-B — Scriptor (partial)

### Availability
- **Artifact**: `assets/scriptor-1.2.1-1.20.4-fabric-sgd.jar` present in repository
- **Version**: 1.2.1 (per `THIRD_PARTY_INTEGRATION_AUDIT.md` artifice table)
- **Mod id**: `scriptor`
- **Dependency**: `Architectury 11.1.17` (`assets/architectury-11.1.17-fabric.jar`)

### Registration (not yet fully audited headlessly)
- **Contract**: `ScriptorRegistry.register()` — exact contract not yet inspected headlessly
- **Four word types**: documented in OFFLINE_COMPLETION/MASTER_REPORT.md §156-157 but not yet source-inspected
- **Initialization timing**: not yet verified

### Word types (not yet source-inspected)
- Four registered word types exist per OFFLINE_COMPLETION but exact types and effects not yet headlessly verified
- Rate limiting: not yet inspected
- Magnitude bounds: not yet inspected

### Scriptor verdict
- **Registration pathway**: NOT YET VERIFIED headlessly — artifact present but source-mapping audit not performed
- **Word types**: NOT YET VERIFIED — documented in master report but not source-inspected
- **Rate limiting / magnitude bounds**: NOT YET VERIFIED
- **Overall Scriptor**: **PARTIAL** — JAR present and version known; four word types and contract documented in offline completion evidence; but headless source audit incomplete

### M4-B remedial action
- Perform headless source inspection of `ScriptorRegistry.register()` and the four word type contracts
- Verify rate limiting and magnitude bounds from source
- Report findings in subsequent M4 substep

## M4-C — Jade (complete; offline-verified)

### Availability
- **Artifact**: `assets/Jade-1.20.4-fabric-13.3.1.jar` present
- **Version**: 13.3.1 (per `THIRD_PARTY_INTEGRATION_AUDIT.md` artifice table)
- **Mod id**: `jade`
- **Entrypoint**: `snownee.jade` — resolved by its own entrypoint; UTD main entrypoint never references `snownee.jade` (blaac §19)

### Server-authoritative state synchronization
- **Block-entity provider**: `UTDBlockServerDataProvider` registered for `BlockEntity.class` (G-03) — serves GM/GD/GS fields
- **Plain-block provider**: Not possible through Jade 13.3.1 without block entity; RUNTIME_ONLY limitation documented
- **GM/GD/GS fields**: Added to `JadeSnapshotView`, `JadeSnapshotCodec`, and `JadeTooltipModel` (G-03) — offline tested with +4 coupling/registration tests
- **Codec/tooltip/registration**: Codec covers GM/GD/GS; tooltip section added for coupling; registration tested offline

### Jade tooltip provider
- **Plain-block tooltip**: `UTDBlockClientTooltip` registered for `Block.class` (G-03) — client-side only; not verifiable headlessly
- **Block-entity tooltip**: Available when block entity present; GM/GD/GS displayed

### Jade verdict
- **Server-authoritative state**: PASS — block-entity data provider for `BlockEntity.class`; GM/GD/GS in snapshot view, codec, and tooltip; +4 offline tests passed
- **Plain-block tooltip**: NOT YET VERIFIED headlessly — client-only; Jade 13.3.1 cannot supply server data for plain terrain block without block entity; RUNTIME_ONLY (documented in OFFLINE_COMPLETION/MASTER_REPORT.md §32 and RESUME_HERE.md §31-32)
- **Overall Jade**: **PASS** (offline; plain terrain is acknowledged live-only limitation)

### M4-C summary
- Jade integration fully offline-verified: block-entity provider, plain-block limitations documented, GM/GD/GS fields in snapshot view/codec/tooltip, +4 registration/coupling tests passed
- Plain-terrain server data: acknowledged RUNTIME_ONLY, not headlessly verifiable without client
- Overall: **PASS** with documented live-only limitation

---