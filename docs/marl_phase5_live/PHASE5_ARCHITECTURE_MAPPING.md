# Phase 5 Architecture Mapping

**Final mapping gate result:** **FAILED — live Task D is not instantiable with existing
production Minecraft/mob mechanisms.**  
**Decision:** **`BLOCKED`** (see `PHASE5_DECISION_REPORT.md`).

This document separates what exists today into existing production functionality,
instrumentation, experimental scaffolding, and production functionality that would require
modification or new integration. No new mechanics were implemented.

## 1. Corrected Task D required mechanism (reference specification)

From `docs/marl_phase4_corrective/TASK_D_CONTROL_REDESIGN.md` and
`src/test/java/com/utdmod/marl/phase4corrective/CorrectiveTaskEnvironment.java`, corrected
Task D requires:

1. **Geometry:** `HUB(0,0)`, `SITE_0(-1,0)`, `SITE_1(1,0)` for producer source;
   `RELAY_SITE_0(10,0)`, `RELAY_DECIDER(11,0)`, `RELAY_SITE_1(12,0)` for relay/decider.
2. **Producer role A0:** emits bounded substrate contribution at the source chunk selected
   by the hidden bit (`SITE_hidden`), 5 substeps × 4 counts, total impulse 0.40.
3. **Relay role A1:** observes the published compact substrate at `HUB` through the 10-D
   contract (`4 ordinary + 6 substrate features`) and selects one of `{NOOP, RELAY_0,
   RELAY_1}`; the selected relay site receives 4 calls × 4 counts (total impulse 0.32)
   before A2 decides.
4. **Independent receiver role A2:** observes the published compact substrate at
   `RELAY_DECIDER(11,0)` (SELF/W/E activation and memory) through the same 10-D contract,
   with no hidden bit/private state, and selects `{NOOP, CHOOSE_0, CHOOSE_1}`.
5. **Consequential collective outcome:** joint success and collective reward depend on
   A0 source placement, A1 relay choice, relay contribution location, and A2 decision;
   `D_RELAY_WRONG` flips only the relay contribution chunk `(10,0)↔(12,0)` while matching
   source, magnitude, timing, observations before relay, policies, integration, rewards and
   seeds.
6. **Controls:** `D_SOURCE_WRONG`, `D_RELAY_WRONG`, `D_BOTH_WRONG`, `C_ABLATION`,
   `C_RELAY_CLEARED`, `C_RELAY_DELAYED`, `C_RELAY_IRRELEVANT`, each with explicit isolation
   semantics.

The receiver/producer roles are decision-level independent; the task requires real entity
actions/observations and a measurable collective outcome. It must not reuse original
confounded `C_WRONG` or direct observation injection/scripted receiver shortcuts.

## 2. Existing production functionality (current repository source)

| Path | What actually exists | Can instantiate Task D? |
|---|---|---|
| `ChunkTensionData.addInstantaneousImpulse`, `integrateAllSubstrateStates`, `publishEpochSnapshot` | Production substrate impulse, integration, atomic publication | Provides substrate transport/publication substrate only; no Task D roles |
| `ZombieSubstrateContributionService.actuateChunk` / `applyCounts` | Bounded zombie-activity impulse attributed to each zombie's **own** chunk; disabled by default | Partial actuator primitive only; no producer/relay role target control, no A0/A1/A2 logic, no task outcome |
| `FieldActuatorRegistry` / `MobBehaviorActuator` | Registers and invokes field actuators including `mob_behavior` | Generic actuator plumbing only |
| `MobConditioningService` / `MobConditioningEngine` / `SpeciesConditioning` | Adjusts movement/follow attributes, navigation, breeding from semantic state | No Task D actions `{NOOP, RELAY_0, RELAY_1}` / `{NOOP, CHOOSE_0, CHOOSE_1}`, no relay target placement, no consequential task decision |
| `MarlSkeletonService` / `MarlSkeletonController` / `VanillaSkeletonActionExecutor` | Production skeleton controller supporting only 32-D Phase 1 `HOLD`-only recovered policy or 55-D/7-action `{HOLD, APPROACH, RETREAT, REPOSITION, AIM, FIRE, EVADE}` Phase 2 policy | Incompatible with Task D 10-D observation contract and 3-action Task D contracts; not a Task D mob controller |
| `MinecraftObservationAdapter` / `MinecraftObservationContract` | Published compact substrate sampling `SELF,W,E` etc. | Supplies substrate features only; Task D 10-D ordinary+substrate contract and role wiring are not a live mob observation path |
| `TensionServerTick`, `ProductionEpochScheduler`, `InterpretationService`, `BoundedInterpretationScheduler` | Production tick/epoch/interpretation scheduling | Infrastructure only; no Task D episode/role/outcome orchestration |
| `UTDMod`, `ZombieSubstrateContributionConfig`, `MarlSkeletonConfig` | Wiring/config for current source classes | No Task D condition/role/control config; current source config has `mob_conditioning_enabled=true` uncommitted and contribution/MARL disabled by default |

## 3. Instrumentation and experimental scaffolding

| Path | Classification | Live Task D relevance |
|---|---|---|
| `src/test/java/com/utdmod/marl/phase4corrective/CorrectiveTaskEnvironment.java` | Test-source headless task environment; uses Unsafe headless `ServerWorld`/`ChunkTensionData` integration | Reference task mechanics only; not packaged/deployed as live mob behavior |
| `CorrectiveSubstrateHarness.java` | Test-source wrapper around production `applyCounts`, integration/publication and observation adapter | Headless reference pathway; not a live entity/mob runtime |
| `CorrectiveBridgeCli.java` + Python `simulation_lab/marl_phase4_corrective/scripts/` | JSON-lines bridge for headless training/evaluation/analysis | Offline validation only; cannot be treated as live Minecraft execution |
| `ServerConsoleTestCommands`, `HeadlessTestCommands`, `ExperimentCommands`, `HarnessCommands` | Server/test instrumentation and synthetic interventions | No Task D producer/relay/decider spawn/control/outcome command path; synthetic commands cannot substitute for independent live roles |
| `analysis/AWE_LIVE_VALIDATION/runtime/server/logs`, `utd_logs/causal_mutations`, `utd_experiments` | Telemetry and run history from prior live campaigns | Provenance/environment evidence only; not Task D instrumentation |

## 4. Deployed artifact versus current source

- **Deployed server and client JAR**
  `analysis/AWE_LIVE_VALIDATION/runtime/{server,client_utd}/mods/utdmod-1.4.0-road-ecology.jar`
  SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`:
  - contains `MobConditioning*` classes;
  - contains **no** `com/utdmod/marl/*` classes and **no**
    `com/utdmod/mob/ZombieSubstrate*` classes;
  - bundled config has no MARL/zombie-contribution keys and shows
    `mob_conditioning_enabled=false`.
- **Current repository build JAR**
  `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256
  `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2`:
  contains uncommitted Phase 1/2 MARL skeleton and zombie-contribution classes, but is not
  deployed and still lacks Task D live integration.
- Corrective Task D classes exist only under
  `src/test/java/com/utdmod/marl/phase4corrective/` and are not part of the production mod
  artifact or live mob behavior.

## 5. Required missing mechanisms / dependency report

To unblock a valid live Task D experiment, the following would need explicit authorization
before implementation:

1. **Production/experimental actuator path for role-targeted relay placement:** a controlled
   way for live producer/relay entities to cause bounded substrate contributions at the
   designated source/relay chunks, preserving production `ChunkTensionData` integration and
   publication semantics. Existing zombie contribution only acts in each zombie's own chunk.
2. **Task D live observation contract:** a 10-D observation assembly from published
   production substrate plus ordinary role/task features for real entities, with no hidden
   bit/private state/telemetry injection.
3. **Task D live mob controller/policy integration:** support for the frozen Task D 10-D
   observation and 3-action contracts (`{NOOP, RELAY_0, RELAY_1}` and
   `{NOOP, CHOOSE_0, CHOOSE_1}`), or an authorized revised live contract that preserves
   decision-level role independence. Existing skeleton controller contracts (32-D/1-action
   and 55-D/7-action) do not fit.
4. **Consequential task outcome mechanism:** a measurable joint/collective outcome linked to
   producer, relay placement and receiver decisions, with matched controls differing only in
   relay location and no reuse of confounded `C_WRONG`.
5. **Deployment/configuration/fresh-world decision:** build/deploy an authorized artifact,
   record hashes/config, and determine/start a fresh world consistent with
   `gameplay_protocol.md` (the current active world is already contaminated).

Because these changes would modify or add production/experimental behavior and likely a new
mob/controller/outcome path, the critical gate required stopping and reporting this dependency
rather than implementing it. Phase 5 therefore makes no code or runtime changes.
