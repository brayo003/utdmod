# 02 — UTD subsystem architecture

Engineering description of the working-tree implementation; this is not a scientific assessment. Central paths were inspected directly. The source register marks the remainder accurately as metadata-only, so this report does not imply all 289 files received semantic review.

```mermaid
flowchart TD
  MC[Minecraft / Fabric events] --> E[UTDMod and input callbacks]
  E --> C[ChunkTensionData impulses and state]
  C --> T[TensionServerTick every 5 ticks]
  T --> F[FieldDerivative A/M/D/B/S + transport + ecology source]
  F --> I[InterpretationService semantics and intent]
  I --> W[Weather and presentation coordinators]
  I --> A[FieldActuatorRegistry]
  A --> MC
  T --> R[RegionManager and persistent identity]
  R --> X[RegionEcologyManager autonomous succession]
  X --> C
  X --> MC
  MC --> X
  T --> P[telemetry, overlay, diagnostics, research]
```

## Subsystems and evidence

| Subsystem | Observed responsibility / connection | Status and limit |
|---|---|---|
| Fabric lifecycle | `UTDMod.onInitialize()` loads config, registers content/events/network/actuators/tick/ecology (`src/main/java/com/utdmod/UTDMod.java:43-119`). Metadata points to this entrypoint (`src/main/resources/fabric.mod.json`). | Production-connected in source; runtime load not shown here. |
| Player/event input | `TensionServerTick.onEndServerTick` tracks player positions and calls perturbation bridge; break event records intervention (`UTDMod.java:77-88`; `core/TensionServerTick.java`). | Partial coverage; not every vanilla action has been mapped. |
| Substrate state | `ChunkTensionData` extends Minecraft `PersistentState`, stores per-chunk substrate/impulse/modal/traversal/contamination state (`tension/ChunkTensionData.java:34,459-463`). | Connected and serialization code exists. |
| Field evolution | `FieldDerivative.computeUnified` calculates five derivatives; `SubstrateState` applies the step; integrator performs gather/apply (`tension/FieldDerivative.java:118+`; `tension/SubstrateState.java`; `tension/ChunkTensionData.java:520+`). | Production-connected through server tick; no independent scientific inference. |
| Spatial substrate | Stencils, transport, regional baseline feed integration from a state snapshot. | Connected; numerical invariants require applicable existing evidence. |
| Endogenous ecology | `RegionEcologyManager.register()` installs provider; `EndogenousCoupling.sample()` queries existing local unit; source affects M and D (`ecology/RegionEcologyManager.java:382+`; `coupling/EndogenousCoupling.java`; `tension/FieldDerivative.java`). | Connected. No direct endogenous A/B/S. |
| Environment/succession | `RegionEcologyManager` has separate END_SERVER_TICK hook, environmental scheduler/process references, local/regional succession, spatial exchange and world mutations. | Autonomous code path is present; full process cadence not exhaustively audited. |
| Interpretation | `InterpretationService.interpretWorld` snapshots substrate, computes semantics and intents for loaded candidates (`interpretation/InterpretationService.java:24-69`). | Connected. It first copies the whole retained state map. |
| Actuation | Eight classes registered in `FieldActuatorRegistry.initialize`; invoked from substrate tick (`field/FieldActuatorRegistry.java:25-70`; `core/TensionServerTick.java:263-272`). | Dispatch connected; effect is actuator-specific. Weather is skipped in generic dispatch. |
| Persistence | Chunk and region persistent state, plus player state persistence. Server-stop persists regions (`UTDMod.java:103-108`; `core/RegionPersistentState.java`). | Implementation connected; no runtime persistence claim. |
| Visualization | Client, renderer, overlay, packet, particle and presentation packages exist. | Present in source; client receive/render path not fully traced. |
| Research/telemetry | Experiment, replay, provenance, debug and research packages. | Extensive instrumentation; not equivalent to user-facing gameplay capability. |

## Strengths and risks observed

Strengths include server-authoritative lifecycle hooks; snapshot/gather-apply numerical updates; interpretation/actuator boundary with outcome telemetry; loaded-chunk guards in central paths; persistent region identity separated from transient reconstruction; and bounded vegetation candidates/cooldown.

Risks: integration and interpretation copy the full retained substrate map each cadence, so work grows with retained state even though only loaded candidate positions are processed. Static world-keyed interpretation caches have a `clearWorld` method, but its callers were not verified. Actuator storage uses `HashMap`, so dispatch ordering is not a stable contract. The registry catches `Throwable`, including serious VM errors. The current worktree is heavily modified; findings refer to current files, not guaranteed HEAD content.

Modal/aspect state is a separate channel, disabled by default in config; the scalar exposure enters field equations, while the ecological source enters M/D only. This is not evidence of a generalized, production-ready multimodal vector system.
