# UTD Mod Architecture and Ecosystem Audit

**Scope:** UTD Fabric mod implementation and bundled integration candidates only. This is not a substrate-theory audit, mathematical validation, AWE-8 campaign, implementation, or live-runtime test. No Minecraft process was launched.

**Repository snapshot:** `main`, HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`; 417 pre-existing status entries; 2 stashes. The tree was already extensively modified. All such work is treated as pre-existing. Only this audit directory was added.

## Executive finding

UTD is a substantial Fabric mod with a reachable server pipeline for player/event inputs, substrate integration, interpretation, actuator evaluation, regional/ecology processing, persistence, telemetry, and a read-only companion API. The main integrated route is visible in `src/main/java/com/utdmod/UTDMod.java:onInitialize`, `TensionServerTick.register/onEndServerTick/tickSubstrate`, `ChunkTensionData.integrateAllSubstrateStates`, `InterpretationService.interpretWorld`, and `FieldActuatorRegistry.actuateAll`.

“Reachable” does not mean every registered actuator causes an observable world mutation on every evaluation. The registry has eight IDs; `weather` is explicitly skipped there and handled through `RegionalWeatherCoordinator`. Real world mutation remains runtime-dependent. Headless AWE-7 demonstrates a controlled integrated causal path, not live Minecraft behaviour. AWE-8 is marked not implemented in `analysis/AWE1_INITIALIZATION/AWE_PROGRAM_STATUS.md` and was not run in this audit.

The source includes a companion-facing API (`UTDEnvironmentApi`, API version 1) and event sink/validator classes. Bundled mod metadata is present under `assets/`, but this is not proof that those artifacts are installed or loaded by a particular SKLauncher profile. No active profile configuration was found in the audited repository paths. A native Fabric event route is demonstrably used for player block breaks, entity lifecycle, and server ticks; the bundled magic/AI/quest mods have no detected direct references in the UTD Java source. Their integration therefore remains a future adapter question, not an existing capability.

## Findings by domain

- **Production path:** server event registration → tick input sampling → every-five-tick substrate integration → loaded candidate collection → field interpretation → regional weather/presentation → actuator evaluation → derived state classification and telemetry. Region refresh is every 20 server ticks. Ecology has a separate end-tick handler and its own cadence.
- **Inputs:** player movement, mining/block events, sleep, storm/crystal/debug stimuli and environmental/ecological processes have source-level integrations. See `implementation_inventory.md` and `production_execution_trace.md`.
- **Interpretation and action:** eight actuator IDs register in `FieldActuatorRegistry.initialize`. Actual per-actuator behaviour and evidentiary limits are in `actuator_and_api_audit.md`.
- **Mod ecosystem:** local metadata identifies Fabric artifacts for Architectury, Fabric API, MobAwareness, Nox, Mob AI Tweaks, Scriptor, The Spell Library and JustQuests. Only metadata and locally supplied JAR/extracted content were inspected. Installed status, maintenance, licence completeness and external API compatibility are not established.
- **Evidence:** historical AWE reports and their manifests are pre-existing. This audit does not rewrite them. AWE-7’s report records 37 PASS, 0 FAIL and one NOT EXERCISED, with actual Minecraft placement not exercised. That is a report claim, not independently rerun here.

## Recommendations

1. Keep UTD’s native Fabric event adapters as the canonical source for mining, placement, movement and combat events; formalize API contracts before adding third-party hooks.
2. Treat `UTDEnvironmentApi` as the strongest existing integration seam. Its snapshot contract protects against force-loading; verify actual consumers and stability guarantees before publishing it as a supported ecosystem API.
3. Keep Scriptor as the candidate primary magic system only provisionally: its metadata is a Fabric mod, but direct API feasibility was not established by source calls. The Spell Library metadata and classes suggest a shared spell framework; metadata inspection is insufficient to establish dependency status. Verify bytecode/source and resolved loader metadata before choosing one.
4. Do not pick an external AI system yet. The current audit finds no UTD source references to MobAwareness, Nox or Mob AI Tweaks. Inspect APIs and profile load logs before deciding whether they overlap or add unique hooks.
5. Treat JustQuests as optional. If used, translate explicit quest events into validated UTD events; keep quest progression outside substrate state.
6. Resume AWE-8 only after the user authorizes it; this audit does not execute it.

## Limits and status

This is a UTD mod implementation audit, deliberately excluding the requested theory-wide audit. Source-level inspection cannot establish live runtime event ordering, loaded mods, actual actuator world changes, server TPS, or external ecosystem maintenance. Those are recorded as unverified instead of inferred.

**Audit verdict: PARTIALLY COMPLETE.** The UTD mod source and local ecosystem artifacts were examined at architecture level; exhaustive per-class review and live profile validation remain open. This scope boundary follows the user's explicit instruction to audit the UTD mod only and not start a substrate theory audit.
