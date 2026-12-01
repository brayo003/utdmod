# 09 — Architectural quality and gaps

## Strengths

- A clear Fabric bootstrap and server-tick entrypoint (`UTDMod`, `TensionServerTick`).
- Explicit separation between state integration, interpretation and actuator dispatch.
- Gather/apply integration reads snapshots for neighbour values.
- `PersistentState` used for chunk and region records, with lifecycle persistence hooks.
- Loaded-chunk checks and bounded vegetation candidate/placement/cooldown controls.
- Telemetry records interpretation and actuator outcomes, supporting future diagnosis.
- Existing source tree includes tests and headless reference/AWE evidence; this audit did not execute them.

## Findings

| Severity | Finding | Evidence / consequence |
|---|---|---|
| HIGH | Hot integration and interpretation copy the entire retained substrate-state map before processing loaded candidates. | `ChunkTensionData.integrateAllSubstrateStates`; `InterpretationService.interpretWorld:27-33`. Work and temporary allocation scale with retained keys, including dormant/unloaded entries. This is a static complexity finding, not a measured bottleneck. |
| HIGH | Project declares Loader 0.15.10 while several asset candidates require newer Loader; Spell Library also declares MC ~1.20.1. | `gradle.properties`; each local JAR `fabric.mod.json`. Bundle compatibility cannot be assumed. |
| MEDIUM | No confirmed mod adapter/public extension contract for AI, magic or quest candidates. | UTD bootstrap and source search; local mod metadata/classes do not establish cross-mod calls. Integration feasibility remains unverified. |
| MEDIUM | Static caches have explicit cleanup methods but cleanup call paths are not all verified. | `InterpretationService.clearWorld`; actuator/ecology static maps. Possible lifecycle retention across world/server reloads. |
| MEDIUM | Actuator registry uses HashMap iteration; deterministic dispatch order is not guaranteed. | `FieldActuatorRegistry.ACTUATORS`; matters if actuators mutate overlapping targets. |
| MEDIUM | Generic actuator dispatch catches `Throwable`. | `FieldActuatorRegistry.java:42-45`; may convert serious VM-level errors into per-actuator failures. |
| MEDIUM | Distinction between generated plan and successful game effect remains material. | Actuator outcome contract; historical AWE-7 says actual block placement NOT EXERCISED. |
| LOW | Multiple similarly named packages (`block/blocks`, `item/items`, `net/network`) and many research packages increase navigation cost. | Inventory lists both; actual duplication/dead status needs per-file caller analysis before cleanup recommendation. |
| INFORMATIONAL | Worktree is massively dirty and source inventory has 289 current files. | Initial state; current findings describe this working tree. |

## Open engineering questions

- Which world/server lifecycle hooks clear all static world-keyed state?
- Which types of state are bounded/pruned, and which maps can grow for a long-running world?
- Are ecological mutation loops bounded at all entry points, not only vegetation actuator?
- What is the intended deterministic ordering of actuators and environmental processes?
- Which visual outputs have a client receiver and are meaningful at a glance?
- Which APIs are promised to third-party mods versus private implementation details?
- Does `run/mods`/`test_server/mods` reflect any target installation? Not established.
