# PRE-CAMPAIGN FINDINGS — UTD Live Campaign Run 1

**Date:** 2026-11-30
**Author:** autonomous campaign agent (Run 1)
**Governing specification:** `demo/slim/live_campaign` (v2 + amendments A–L)
**Status:** pre-launch inspection complete. No Minecraft process had been launched when this file was
written. This file is the required source-and-harness inspection record from Campaign §2 and
Amendment A, and the live-phase reconciliation required by the Run 1 execution prompt.

> Precedence used throughout: `demo/slim/live_campaign` and its amendments govern acceptance. Where
> the campaign text and the current source disagree, **the source governs the acceptance value**
> (Campaign §2, last paragraph). No threshold, equation, coefficient, rate, stage definition or
> acceptance criterion was changed. Historical evidence is preserved and is marked invalid/obsolete
> rather than rewritten.

---

## 1. Repository identity and tree state

| Item | Value |
|---|---|
| Repository | `/home/lenovo/Git/new_world` |
| Branch | `main` |
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Working tree | dirty before this phase and intentionally preserved |
| Dirty entries at inspection | 651 (`git status --porcelain`), including pre-existing modified/deleted files unrelated to this task |
| Git operations performed | none (no commit, push, reset, clean, stash, revert, force-checkout) |
| Historical evidence modified | none |

The dirty tree is the owner's pre-existing state. It is not cleaned, reset or committed. Live
evidence and reports are added only under `analysis/AWE_LIVE_VALIDATION/` and the campaign report
trees.

## 2. Runtime, build and dependency versions

### 2.1 Runtime

| Component | Required / observed |
|---|---|
| Minecraft | 1.20.4 |
| Fabric Loader | 0.18.1 (`fabric-loader-0.18.1-1.20.4`) |
| Fabric API | 0.97.3+1.20.4 |
| Java (server) | Java 17 (`/usr/lib/jvm/java-17-openjdk-amd64`) |
| Java (client launcher) | Java 17 via `runtime/launch_client_local.py` |
| UTD build artifact | `build/libs/utdmod-1.4.0-road-ecology.jar` |
| UTD SHA-256 (verified now) | `a9bb44742335a509f13e980ec7ff0ab666c867adae3de7b92ae8a3a7f626a57e` |
| UTD sources JAR SHA-256 | `9c20c5c7b983bee20a07131ce6c8a9c784ee18af1a2e2fae8a5eeae911f31622` |
| Deployed runtime JAR before this phase | `d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f` (older RERUN4 build) |
| Deployed runtime JAR for Run 1 | must be the verified `a9bb…` build (copy recorded in session logs) |

**Deployment note.** The runtime `server/mods` and `client_utd/mods` copies were the older
`d952…` RERUN4 JAR at inspection time. Run 1 must deploy the exact verified `a9bb…` build to both
sides and record the copy hash in each session log. Using the stale JAR would silently test a
different binary.

### 2.2 Companion / harness artifacts (SHA-256 computed at inspection)

| Artifact | Version | SHA-256 |
|---|---|---|
| Architectury | 11.1.17 | `0762da4c5697abe1f87997dbdd6f2823420b7cc6c05aa4768c08318252e04903` |
| Fabric API | 0.97.3+1.20.4 | `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1` |
| Jade | 13.3.1 | `1e1356fb4082610d211186fb795144e964e4cb499e31efe4a4d413b76be654da` |
| JustQuests | 0.5.3 | `a082dd3cb06e092740d5c964bd870a688c3d6bc20f404663da04e043032854f2` |
| Scriptor | 1.2.1 | `730d23d070932d91525272befabd6b4b08b143e9bf363f679fc0edd429c668ad` |
| Baritone API | 1.10.4 | `13e4928c4ee4e2d9231df0efbb47ee8b983359ab53cb03886f374ac28d30ae65` |
| Baritone standalone | 1.10.4 | `66fcb079ef67d15a0adf1b5313eb781acaaf81f8dbf6b3689e32182f01d7f611` |

The authoritative provenance table is
`analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/PROVENANCE_TABLE.md`. Baritone API and standalone
**must match at 1.10.4**; the 1.10.7 API was backed out because `mineByName` throws inside
`BlockOptionalMetaLookup` (see `gameplay_protocol.md` §1).

## 3. Exact experiment thresholds and implementation constants (read from source)

### 3.1 Substrate / region / tension

| Constant | Value | Source |
|---|---:|---|
| `TensionThresholds.CHUNK_STRAINED_THRESHOLD` | 0.35 | `tension/TensionThresholds.java` |
| `CHUNK_FRACTURED_THRESHOLD` | 0.60 | same |
| `CHUNK_DECOUPLED_THRESHOLD` | 0.72 | same |
| `CHUNK_STATE_HYSTERESIS` | 0.08 | same |
| `CHUNK_REGION_FORMATION_THRESHOLD` | 0.02 | same |
| `RegionEcologyManager.REGION_STEP` | 4 ticks | `ecology/RegionEcologyManager.java` |
| `CHUNKS_PER_REGION` | 2 | same |
| `BLOCKS_PER_CHUNK` | 2 | same |
| `MAX_STRESS` | 20 | same |
| `LOCAL_DISTURBANCE_DECAY` | 0.5 | same |
| Ancient predicate | `maturity > 2.25 && age > 3200` (strict both) | `core/Region.java:265` |

### 3.2 Vegetation establishment (`field/VegetationEstablishment.java`)

| Constant | Value |
|---|---:|
| `MIN_DEEP_HISTORY` | 0.10 |
| `MIN_MEMORY` | 0.04 |
| `MAX_STRESS` | 0.65 |
| `MIN_VEGETATION_CONDITION` | 0.35 |
| `MIN_ESTABLISHMENT_SCORE` | 0.18 |
| `WOODY_DEEP_HISTORY` | 0.55 |
| `WOODY_MEMORY` | 0.12 |
| `WOODY_PROPAGULE_PRESSURE` | 0.02 |
| `MATURE_DEEP_HISTORY` | 0.70 |
| `MATURE_SOIL` | 0.30 |
| `PROPAGULE_REFERENCE` | 0.09 |
| `MAX_CANDIDATES` | 4 |
| `MAX_PLACEMENTS_PER_EVALUATION` | 2 |
| `MIN_LIGHT` | 9 |
| `EVALUATION_INTERVAL_TICKS` | 200 |
| `PLACEMENT_COOLDOWN_TICKS` | 1200 |

### 3.3 Grass wear (`field/GrassWearActuator.java`)

| Constant | Value |
|---|---:|
| `TRAVERSAL_WEAR_THRESHOLD` | 31.0 |
| `CORRIDOR_STRENGTH_THRESHOLD` | 1e-6 |
| `ROAD_FORMATION_THRESHOLD` | 0.45 |

### 3.4 Weather (`interpretation/RegionalWeatherCoordinator.java`)

| Constant | Value |
|---|---:|
| `RAIN_STRESS_START` | 0.38 |
| `RAIN_STRESS_STOP` | 0.30 |
| `RAIN_STABILITY_START` | 0.72 |
| `RAIN_STABILITY_STOP` | 0.80 |
| `THUNDER_STRESS_START` | 0.62 |
| `THUNDER_STRESS_STOP` | 0.55 |
| `THUNDER_ACTIVATION` | 0.35 |
| `THUNDER_TRANSPORT` | 0.12 |
| `MIN_WEATHER_EVIDENCE` | 0.05 |

### 3.5 Resource regeneration (`field/ResourceRegenerationActuator.java`)

| Constant | Value |
|---|---:|
| `ORE_DEPOSIT_THRESHOLD` | 0.05 |
| `ORE_DEPOSIT_COOLDOWN_TICKS` | 600 |
| `ORE_COOLDOWN_CLEANUP_TICKS` | 1200 |
| Target Y formula | `round(-1 - 31 * clamp((potential-0.05)/(0.42-0.05), 0, 1))` → −1 at threshold, −32 at saturation |
| Vein size | `1 + floor((potential-0.05)/0.05)`, clamped 1..4 |

### 3.6 Mob conditioning (`mob/MobConditioningEngine.java`)

| Band | Bit | Trigger inputs | Mechanical output |
|---|---:|---|---|
| `BAND_AVOID` | 1 | passive `ecologicalStress` ≥0.65 (release 0.55); hostile `conflictTendency` ≥0.55 (release 0.45); villager hold/stress bands | Passive: flee corridor target 16 blocks at speed 1.15. Hostile: bounded corridor navigation target 20 blocks at speed 1.2. Villager: hold position (village actuator owns villagers). |
| `BAND_MIGRATE` | 2 | passive `migrationPressure` ≥0.55 (release 0.45); villager ≥0.60 (release 0.50) | Passive/villager: corridor navigation (24 blocks passive, villager corridor). |
| `BAND_EXPLORE` | 4 | passive `explorationTendency` ≥0.45 (release 0.35); villager trade ≥0.50 (release 0.40) | Passive/villager: corridor navigation (18 blocks passive). |
| `BAND_BREED` | 8 | passive prosperity ≥0.55 **and** stability ≥0.45; villager settle/recover/prosperity+stability | Lifts a positive breeding cooldown to 0 (`AnimalEntity.setBreedingAge(0)`); never forces love. |
| `BAND_WANDER` | 16 | passive `corridorStrength` ≥0.02 (release 0.01, i.e. almost always engaged) | Corridor navigation 10 blocks at 0.75. |
| `BAND_STRESS` | 32 | hostile `ecologicalStress` ≥0.50 **or** `territorialPressure` ≥0.30 (release 0.40/0.20) | Attribute modifiers: movement speed `+clamp(0.08*stress + 0.05*conflict, 0, 0.15)`; follow range `+clamp(8*territory, 0, 12)`; skeletons instead get attack speed `+clamp(0.30*stress + 0.20*conflict, 0, 0.50)`. |
| `BAND_MODAL` | 64 | hostile `combativeIntensity` ≥0.40 (release 0.30) and modal engaged | Movement speed `+0.12*ramp`, follow range `+12*ramp`, where ramp = clamp((combative-0.40)/0.60, 0, 1). |

Species mapping (`mob/SpeciesConditioning.java`): COW/SHEEP/PIG = PASSIVE / movement-speed target;
ZOMBIE = HOSTILE / movement-speed target; SKELETON = HOSTILE / attack-speed target; VILLAGER is
owned by the VillageActuator and is skipped by general mob conditioning.

Stable modifier UUIDs (`MobConditioningService`):

| Modifier | UUID |
|---|---|
| stress speed | `6d2c3b1d-0b0a-4c2e-9f1a-000000000001` |
| stress follow | `6d2c3b1d-0b0a-4c2e-9f1a-000000000002` |
| modal speed | `6d2c3b1d-0b0a-4c2e-9f1a-000000000003` |
| modal follow | `6d2c3b1d-0b0a-4c2e-9f1a-000000000004` |
| stress attack (skeleton) | `6d2c3b1d-0b0a-4c2e-9f1a-000000000005` |

All are `EntityAttributeModifier.Operation.ADDITION` and applied with `addTemporaryModifier`, then
removed by UUID on disengagement. A modifier is never duplicated: `setModifier` removes an existing
modifier before re-adding if the value differs, and does nothing if the value is within 1e-6.

## 4. Exact registered actuator identifiers

From `field/FieldActuatorRegistry.initialize()` (source-verified; the campaign Appendix A names
`resource_regen` and `ecological_veg` but the source IDs differ and therefore govern):

| # | ID | Class |
|---:|---|---|
| 1 | `mob_behavior` | `MobBehaviorActuator` |
| 2 | `village` | `VillageActuator` |
| 3 | `weather` | `WeatherActuator` |
| 4 | `resource_regeneration` | `ResourceRegenerationActuator` |
| 5 | `particle_visual` | `ParticleVisualActuator` |
| 6 | `grass_wear` | `GrassWearActuator` |
| 7 | `settlement_structure` | `SettlementStructureActuator` |
| 8 | `ecological_vegetation` | `EcologicalVegetationActuator` (`ID` constant) |

`FieldActuatorRegistry.actuateAll` deliberately skips `weather` in the per-chunk loop; weather is
driven by `RegionalWeatherCoordinator`. This is a coverage-matrix fact, not a defect.

## 5. Public API, event and actuation inventories

### 5.1 `UTDStateProvider` — seven snapshot methods (API_VERSION 1)

`getApiVersion()`, `getCapabilities()`, `getSubstrate(world,pos)`, `getSemantics(world,pos)`,
`getModal(world,pos)`, `getEcology(world,pos)`, `getEndogenousCoupling(world,pos)`,
`getRegion(world,pos)`, `getGlobal(world)`. The seven data methods required by Amendment F are the
seven `get*` methods excluding version/capabilities.

### 5.2 `UTDEventProvider` — seven event types

`SUCCESSION_CHANGED`, `SUBSTRATE_DISTURBED`, `ACTUATOR_EXECUTED`, `REGION_CREATED`,
`REGION_DESTROYED`, `REGION_MERGED`, `REGION_STATE_CHANGED`.
`DefaultUTDEventProvider` subscribes `EnumSet.allOf(UTDEventType.class)`; all seven are supported by
the installed build. (The readiness handover said “six”; the source has seven. Source governs.)

### 5.3 Actuation rejection reasons — seven

`NO_WORLD`, `OFF_THREAD`, `NO_CHUNK`, `CHUNK_UNLOADED`, `UNREGISTERED_SOURCE`, `RATE_LIMITED`,
`SINK_REJECTED` (`api/ActuationRejectReason.java`, mirrored in
`integration/UTDIntegrationActuation.RejectReason`).

### 5.4 Registered integration sources

- `utdmod:justquests_reward` (registered by `UTDJustQuestsIntegration.register()`)
- `utdmod:scriptor_spell` (registered by `UTDScriptorIntegration`)

## 6. JustQuests evaluation path (source-verified)

1. `UTDJustQuestsIntegration.register()` registers four UTD objective codecs:
   `utdmod:region_state`, `utdmod:substrate_condition`, `utdmod:succession_stage`,
   `utdmod:discover_region`.
2. It registers `IntegrationSourceRegistry.JUSTQUESTS_REWARD` and the
   `UTDJustQuestsActuationCommand`.
3. It registers `ServerTickEvents.END_SERVER_TICK -> UTDJustQuestsIntegration::onEndServerTick`.
4. The driver returns unless `server.getTicks() % DRIVER_INTERVAL_TICKS == 0`.
   `DRIVER_INTERVAL_TICKS = 5`.
5. For every player it builds a context from the player's current chunk/region and calls
   `QuestProgressService.advance(player, objective -> amountFor(objective, context))`.
6. `amountFor` advances only UTD objectives; each objective decides whether its condition is met.
   Completion/reward idempotency is owned by JustQuests; UTD supplies the progress amount.

Consequences for S5-A: a qualifying player must remain in the qualifying chunk for at least
`2 × 5 = 10` server ticks (the campaign says 2 × driver interval) before advancement is expected.
Movement through a chunk without an END_SERVER_TICK sample at a multiple of 5 is not sufficient.

## 7. `mob_conditioning_enabled` default

`MobConditioningConfig.enabled = false` by default and
`src/main/resources/utd-mod-config.properties` contains `mob_conditioning_enabled=false`.
This default is **not** changed for Run 1. S5-E/S5-F/S5-L need a separate enabled configuration or
runtime property change recorded with its effective tick, after the default-disabled baseline.

## 8. Companion detection and initialization behaviour

- `IntegrationManager`/`loadIfPresent` loads each companion reflectively and records it as loaded or
  absent; an absent companion returns `false` without throwing.
- JustQuests: registers only when the API classes are present; absence leaves UTD running.
- Scriptor: `UTDScriptorIntegration` registers words only when Scriptor is present; absence is
  contained.
- Jade: `UTDJadePlugin` is discovered only through Jade's `jade` entrypoint. With Jade absent the
  class is never loaded. It registers an entity data provider + entity component, a block-entity
  data provider + block component, and a plain-block client component.
- Baritone: client-only; `BaritoneClientIntegration` resolves `ClientBaritoneExecutor` reflectively.
  Absent Baritone degrades to `NOT_EXECUTED`/`UNAVAILABLE`, not a crash.
- Mob conditioning is independent of every companion and stays off unless configured.

### 8.1 Jade plain-terrain limitation

Jade's block data path invokes the server provider only when the target block has a block entity.
`UTDJadePlugin` therefore renders server-authoritative UTD data for entities and block entities, but
a **plain terrain block** cannot receive fresh server data through Jade 13.3.1. This is a documented
Jade API limitation (G-03), not a UTD crash and not a reason to fabricate values. S5-C's plain-block
walkthrough is `BLOCKED`/`INCOMPLETE` for plain terrain unless the owner accepts an explicit
deviation; the entity and block-entity tooltips remain testable.

## 9. Evidence collection and export paths

| Surface | Path |
|---|---|
| Server console/log | `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/server.log` (or session-specific log) |
| Client stdout | `analysis/AWE_LIVE_VALIDATION/runtime/client_logs/<session>.log` |
| Experiment telemetry | `logs/utd_experiments/<session>/` under the server working directory |
| Semantic telemetry | `utd_logs/semantic_telemetry/<session>/` |
| Causal mutation telemetry | `utd_logs/causal_mutations/<session>/` |
| Harness report JSON | `analysis/AWE_LIVE_VALIDATION/<HarnessRecord path>` via `/utdharness report <id>` |
| Campaign evidence bundles | `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/<criterion>/` |
| Session logs | `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-0N/` (created by this run) |
| Final manifest | `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` |

The corrected Amendment-J manifest command (exclude the manifest itself, sorted, NUL-safe) must be
used and every checksum independently verified.

## 10. Debug commands and test interfaces

### 10.1 Harness (player-required)

- `/utdharness start mining "<block>" <count> [controlDx controlDz]`
- `/utdharness start movement <steps>`
- `/utdharness start construction "<block>" <count>` — documented as `NOT_EXECUTED` (no reliable executor)
- `/utdharness list`, `status [id]`, `cancel <id>`, `report <id>`

Harness phases and defaults (`HarnessProtocol`): baseline 1,200 ticks; intervention 3,600 ticks;
observation 1,200 ticks; recovery 3,600 ticks. Observations sample every integration cadence of
5 ticks. The intervention timeout is a **harness** timeout; it does not prove the world did not
change, and the independently observed block ledger remains authoritative.

### 10.2 Server diagnostics (RCON / server console)

- `/utdserver regions`
- `/utdserver ecology`
- `/utdserver regioninfo`
- `/utdserver chunkinfo <chunkX> <chunkZ>`
- `/utdserver coupling <x> <z>` (G-02 read-only GM/GD/GS)
- `/utdserver perf`, `/utdserver perf reset`
- `/utdserver mine <block> <count> [radius]`, `/utdserver walk <passes> <length>`,
  `/utdserver mineat <cx> <cz> <block> <count>` — server-side fallbacks/test interfaces

### 10.3 Player / world diagnostics

- `/data get entity <player> Pos`
- `/execute if block <x> <y> <z> <block>` for bounded block probes (the only RCON read used by the
  census helpers)
- `/time query gametime`
- `/forceload add/remove/query`
- `/save-all flush`

## 11. Known implementation / harness discrepancies

1. **Actuator ID names differ from campaign Appendix A** (`resource_regeneration`,
   `ecological_vegetation` in source vs `resource_regen`, `ecological_veg` in the appendix). Source
   governs; coverage matrices use the source IDs.
2. **Event count is seven, not six** (the readiness prose says six). `REGION_STATE_CHANGED` is the
   seventh and must be covered by S5-J.
3. **Jade plain-terrain data is impossible** through Jade 13.3.1 without a block entity (G-03).
4. **`mob_behavior` activation is gated by `mob_conditioning_enabled=false`** by default. S3-K and
   S5-E/F/L must distinguish “actuator invoked but feature off” from “actuator failed”.
5. **Harness mining can time out** at 3,600 intervention ticks; the 1.38M-line final-gate log shows
   `Regions=0` throughout and mining timeouts. This is G-11, a harness/runtime issue, not a
   scientific result.
6. **Harness control chunk is only `target + (4,0)` by default** and is not guaranteed to have a
   distinct region identity. S3-B must explicitly verify distinct region IDs and move the control
   outside the treatment region; a merely different chunk coordinate is not an independent control.
7. **`/utdharness report` writes a JSON artifact**, but evidence also needs server-side censuses,
   log excerpts and telemetry; a report alone is not a complete bundle.
8. **Region boundaries are chunk-granular**; “no artificial rectangular edges” (S2-D/G-13) has not
   been demonstrated and may require an owner interpretation. Do not manufacture irregularity.
9. **S2-E integration actuation** now deposits ecological disturbance via G-01, but live
   confirmation is still required; offline tests alone are not runtime delivery.
10. **Modal decay** uses λ per 0.25 s step with no `dt`; measured half-life is `0.25 × ln2/λ`, not
    the continuous reading. This is an owner-decision item, not a value to change.
11. **Ancient treatment** requires `maturity > 2.25 && age > 3200`; RERUN4 reached maturity 1.06, so
    ANCIENT was never selected. Reaching a mature-looking region is not evidence that
    `applyAncient()` ran.
12. **The stale runtime JAR (`d952…`)** was present at inspection. The verified `a9bb…` build must be
    deployed before any measured run.
13. **`S3B_FINAL_GATE_CLEARANCE/` is invalid evidence**: `Regions=0`, mining timeouts, empty
    census/monitor/telemetry, failed shutdown exports. It is preserved untouched and must not be
    cited as a gate attempt or edited.

## 12. Unresolved owner decisions (recorded, not resolved unilaterally)

| ID | Decision | Effect on Run 1 |
|---|---|---|
| OD-01 | No MSPT acceptance threshold defined | S6-B can report numbers but cannot receive PASS; flag for owner. |
| OD-06 | Mob-conditioning default decision | Enabled tests depart from default; default-off baseline must be recorded first and the deviation documented. |
| WP3-B / decay | Modal decay units ambiguous (per-step, no `dt`) | Report only; do not change λ or the step. |
| WP5 / S-channel | S contribution at high maturity `INSUFFICIENT_EVIDENCE`; S disabled by default | Do not enable S-channel to obtain a pass. |
| G-13 | S2-D “no artificial rectangular edges” interpretation | Record the chunk-granular contract and seek owner acceptance; do not change region rules. |
| G-03 / S5-C | Jade plain-terrain block tooltip | Entity/block-entity cross-reference possible; plain terrain `BLOCKED` without an owner-accepted deviation or a Jade-compatible block entity. |
| G-14 / S5-D | Four missing S5-D configurations (UTD alone, +Jade, +JustQuests, +Scriptor) | Runtime configurations required; record each startup log. |

## 13. Criteria that can reuse existing evidence

The following are supported by existing live evidence and **must not be rerun merely because a new
session starts**: `S1-A`, `S1-B`, `S1-C`, `S1-D`, `S2-A`, `S2-B`, `S3-A`.
`S2-D`, `S2-E`, `S3-B` (surface-treatment part), `S5-D` (three of eight configurations) and
`S5-H` (RATE_LIMITED only) have partial/incomplete evidence and need only the missing elements, not a
blind full rerun. Historical `S3-B-original`, `S3-B-corrected-r2` and `S3-B-rerun4` are preserved as
history; they are not substitutes for the full gate.

## 14. Criterion-level reconciliation table

Status vocabulary: `EXISTING_VALID_EVIDENCE`, `EXISTING_INCOMPLETE_EVIDENCE`, `RUNTIME_REQUIRED`,
`IMPLEMENTATION_GAP`, `HARNESS_GAP`, `BLOCKED`, `OBSOLETE_OR_REDUNDANT`.
“Session” refers to `SESSION_EXECUTION_PLAN.md`.

| Criterion | Stage | Acceptance requirement (abridged) | Evidence / validity | Sufficient? | Runtime? | Session | Final status |
|---|---|---|---:|---|---|---|---|
| S1-A | 1 | Server ready, 8 actuators, companions loaded/absent, no init throwable | `STAGE1/S1-A.md` — valid live | yes | no | — | EXISTING_VALID_EVIDENCE |
| S1-B | 1 | Each companion absent one at a time; clean start | `STAGE1/S1-B.md` — valid | yes | no | — | EXISTING_VALID_EVIDENCE |
| S1-C | 1 | Jade entity tooltip vs server state; UNINITIALIZED explicit | `STAGE1/S1-C.md` — valid entity target | yes (entity) | no | — | EXISTING_VALID_EVIDENCE |
| S1-D | 1 | Baseline MSPT no-player and one-player | `STAGE1/S1-D.md` — valid | yes | no | — | EXISTING_VALID_EVIDENCE |
| S2-A | 2 | Two fresh same-seed worlds identical initialization | `STAGE2/S2-A.md` — valid, deviation recorded | yes | no | — | EXISTING_VALID_EVIDENCE |
| S2-B | 2 | Loaded autonomous development; unloaded control; heartbeat | `STAGE2/S2-B.md` — valid | yes | no | — | EXISTING_VALID_EVIDENCE |
| S2-C | 2 | GM/GD higher in developed vs bare; matched control | `STAGE2/S2-C.md` — INCONCLUSIVE; no runtime GM/GD surface | no | yes | 2 or 5 | EXISTING_INCOMPLETE_EVIDENCE |
| S2-D | 2 | Different trajectories; propagule/litter; no rectangular edges | `STAGE2/S2-D.md` — PASS with deviation; G-13 open | partial | yes (edge) | 2/4 | EXISTING_INCOMPLETE_EVIDENCE |
| S2-E | 2 | Bounded disturbance, proportional A, control, ecological disturbance, recovery, source enforcement | `STAGE2/S2-E.md` — substrate valid; ecological path gap | partial | yes | 2 | EXISTING_INCOMPLETE_EVIDENCE |
| S3-A | 3 | Vegetation block placement, cooldown, control | `STAGE3/S3-A.md` — valid | yes | no | — | EXISTING_VALID_EVIDENCE |
| S3-B | 3 | Fresh forestry cut → SEVERELY_DEGRADED; coarse dirt not gravel; dead bush staged; irregular; recovery ≤2000; independent control; save/reload | `STAGE3/S3-B*.md`, `S3B_RERUN4/` — surface fix confirmed; full gate outstanding | no | yes | 1 | RUNTIME_REQUIRED |
| S3-C | 3 | Mining GRAVEL vs forestry COARSE_DIRT visual distinction | `STAGE3/` none | no | yes | 2 | RUNTIME_REQUIRED |
| S3-D | 3 | Repeated traversal → DIRT_PATH at threshold; control unworn; ledger survives reload | none | no | yes | 2 | RUNTIME_REQUIRED |
| S3-E | 3 | Isolated mining volume → ore below surface at formula depth; control no ore | none | no | yes | 2 | RUNTIME_REQUIRED |
| S3-F | 3 | ≥3 weather cycles; rain/thunder thresholds; hysteresis; regional tracking | none | no | yes | 3 | RUNTIME_REQUIRED |
| S3-G | 3 | All eight actuators simultaneously; structure intact; no toggling; each fired | none | no | yes | 3 | RUNTIME_REQUIRED |
| S3-H | 3 | Village actuator individual trigger/output/control | none | no | yes | 4 | RUNTIME_REQUIRED |
| S3-I | 3 | Particle visual individual dispatch/rendering (client) | none | no | yes | 4 | RUNTIME_REQUIRED |
| S3-J | 3 | Settlement structure individual trigger/output/control | none | no | yes | 4 | RUNTIME_REQUIRED |
| S3-K | 3 | Mob behavior actuator individual trigger/output/control | none (conditioning service is not a substitute) | no | yes | 4 | RUNTIME_REQUIRED |
| S3-L | 3 | Ancient treatment selected at source state; block match; non-ancient control; no player overwrite | `S3B_RERUN4` — NOT OBSERVED (maturity 1.06 < 2.25) | no | yes | 4 | RUNTIME_REQUIRED |
| S3-B-original | 3 | Historical original failure | `STAGE3/S3-B.md` — preserved history | n/a | no | — | OBSOLETE_OR_REDUNDANT |
| S3-B-corrected-r2 | 3 | Historical residual failure | `STAGE3/S3-B_corrected.md` — preserved | n/a | no | — | OBSOLETE_OR_REDUNDANT |
| S3-B-rerun4 | 3 | Historical Rule N confirmation | `S3B_RERUN4/`, `S3B_FINAL_VERDICT.md` — preserved | n/a | no | — | OBSOLETE_OR_REDUNDANT |
| S3-B-final-gate | 3 | Fresh cut + independent control + save/reload | `S3B_FINAL_GATE_CLEARANCE/` — INVALID (Regions=0, timeouts, empty exports) | no | yes | 1 | RUNTIME_REQUIRED |
| S4-A | 4 | Confirmed chunk unload; 3 absence durations; force-loaded control | none | no | yes | 5 | RUNTIME_REQUIRED |
| S4-B | 4 | Four region states survive clean restart field-by-field | none | no | yes | 5 | RUNTIME_REQUIRED |
| S4-C | 4 | Evolved state preserved, not re-initialized | none | no | yes | 5 | RUNTIME_REQUIRED |
| S4-D | 4 | Restart during pending work; no partial/orphan/lost history | none | no | yes | 5 | RUNTIME_REQUIRED |
| S4-E | 4 | Split/merge identities and history contract | none | no | yes | 5 | RUNTIME_REQUIRED |
| S4-F | 4 | ProductionEpochScheduler + BoundedInterpretationScheduler lifecycle | none | no | yes | 5 | RUNTIME_REQUIRED |
| S4-G | 4 | Chunk load/unload around epochs; dimension isolation | none | no | yes | 5 | RUNTIME_REQUIRED |
| S5-A | 5 | Four JustQuests objectives, positive/negative, reward once, actuation | none (pre-step verified) | no | yes | 6 | RUNTIME_REQUIRED |
| S5-B | 5 | Four Scriptor words, rate limit, scaling, graceful failure | none (registration verified) | no | yes | 6 | RUNTIME_REQUIRED |
| S5-C | 5 | Jade tooltip fields match server; UNLOADED/UNINITIALIZED; clean without Jade | `STAGE1/S1-C.md` entity only; block target impossible | partial | yes | 6 | EXISTING_INCOMPLETE_EVIDENCE |
| S5-D | 5 | Eight optional-dependency configurations | `STAGE1/S1-B.md` covers 3 absent + all-present | partial (4 missing) | yes | 6 | EXISTING_INCOMPLETE_EVIDENCE |
| S5-E | 5 | Default off; enabled modifier UUID/op/value; reversal; no accumulation | none | no | yes | 6 | RUNTIME_REQUIRED |
| S5-F | 5 | Ecology→semantics→attribute shift→recovery | none | no | yes | 6 | RUNTIME_REQUIRED |
| S5-G | 5 | Every event type delivery, payload, world tick, restart cleanup | none | no | yes | 6 | RUNTIME_REQUIRED |
| S5-H | 5 | UNREGISTERED_SOURCE, RATE_LIMITED, post-window acceptance | `STAGE2/S2-E.md` — RATE_LIMITED only | partial | yes | 6 | EXISTING_INCOMPLETE_EVIDENCE |
| S5-I | 5 | All 7 state-provider methods incl. uninitialized/unloaded/dimension | none | no | yes | 6 | RUNTIME_REQUIRED |
| S5-J | 5 | All 7 event types, delivery, payload, cleanup | none | no | yes | 6 | RUNTIME_REQUIRED |
| S5-K | 5 | All 7 rejection reasons + no unintended change | none | no | yes | 6 | RUNTIME_REQUIRED |
| S5-L | 5 | Every mob band: trigger, mechanical change, reversal, no duplicate | none | no | yes | 6 | RUNTIME_REQUIRED |
| S6-A | 6 | ≥20,000 ticks; TPS, heap, regions, mutations, ecology stable | none | no | yes | 7 | RUNTIME_REQUIRED |
| S6-B | 6 | Five load configurations, 500-tick windows, MSPT distribution | none | no | yes | 7 | RUNTIME_REQUIRED |
| S6-C | 6 | Integrated demonstration walkthrough + screenshots | none | no | yes | 7 | RUNTIME_REQUIRED |
| S6-D | 6 | Per-sample scheduler/workload fields (Amendment H) | `SchedulerTelemetry` implemented offline; live unverified | partial | yes | 7 | RUNTIME_REQUIRED |
| PROV-1 | 0 | Build/repository provenance incl. per-companion hashes | `PROVENANCE_TABLE.md`, this file, offline manifest | yes | no | — | EXISTING_VALID_EVIDENCE |
| PROV-2 | 0 | Manifest generation + independent verification | `AWE_LIVE_MANIFEST.sha256` generated/verified offline (2,266 files) | yes (offline); regenerate after live | no | — | EXISTING_VALID_EVIDENCE |
| SOURCE-1 | 0 | Mandatory source inspection record | this file | yes | no | — | EXISTING_VALID_EVIDENCE |
| EXEC-1 | 0 | Execution-mode/authorization contradiction resolved | `demo/slim/live_campaign` top block; `OWNER_AUTHORIZATION.md` | yes | no | — | EXISTING_VALID_EVIDENCE |
| COV-1 | 0 | Every system/actuator/API/band in a coverage matrix | five offline matrices; live verdict columns still needed | partial | yes (verdicts) | all | EXISTING_INCOMPLETE_EVIDENCE |

## 15. Execution-mode decisions for Run 1

- **Client required:** S3-B (harness/Baritone forestry), S3-C/D/E (mining/traversal), S3-F/G
  (weather rendering and structure), S3-H..S3-L, S4-A (movement), S5-A/B/C/E/F/L, S6-C.
- **Server-only sufficient:** server log/telemetry/census/RCV checks, scheduler diagnostics,
  region persistence, S5-D dedicated-server configurations, S6-A/B/D samples.
- **Never** mark a client-dependent criterion PASS from server-only evidence.

## 16. Pre-launch gate

Minecraft may be launched only after:

1. This file exists (it does).
2. `SESSION_EXECUTION_PLAN.md` exists.
3. The verified `a9bb…` JAR is deployed to both runtime mod directories and the copy hash recorded.
4. The Session 0 preflight is executed before any scientific experiment.
5. G-11 (`Regions=0`, mining timeouts) is diagnosed in Session 0; a failed harness action is not a
   scientific failure.
