# Complete Causal Execution Trace

## End-to-end path supported by source

```text
Fabric bootstrap
  ├─ native player/entity/sleep/block callbacks ──┐
  ├─ server tick movement sampling ──────────────┤
  └─ ecology manager registration ───────────────┤
                                                  ▼
       event / environment context → queued substrate inputs
       environment initialization and process/succession evolution
       ecological endogenous provider + spatial operators
                                                  ▼
       every 5 server ticks: loaded substrate candidates
       → snapshot stencils / transport / FieldDerivative
       → A/M/D/B/S update and modal update
                                                  ▼
       interpretation semantics + intents
       → regional weather coordinator / presentation
       → per-loaded-chunk actuator registry
       → outcome telemetry / chunk classification
                                                  ▼
       world changes where actuator accepts and successfully applies them
       → later native block/entity events may record feedback
       → ecological and substrate paths on their own cadences
```

## Verified transitions

| Transition | Caller/path evidence | What is established | What is not |
|---|---|---|---|
| Bootstrap → event registration | `UTDMod.onInitialize` calls `TensionEvents.registerEvents`, installs block-break callback, registers tick/ecology managers | Source registration is present | Runtime loader callback order not observed |
| Player action → substrate input | `TensionEvents`/`ResearchPerturbationBridge` to `ChunkTensionManager`; movement from `TensionServerTick.trackPlayerMovement` | Production methods are connected | No live campaign in this audit |
| Environmental context → initialization | AWE environmental initializer and ecology manager local-state access | Deterministic initialization API and production manager call paths exist | Real biome/block context sampling not demonstrated by numerical harness |
| Ecology → succession | `RegionEcologyManager` invokes environment/succession process and tracks local/region history | AWE-1/2/2.5 implementation and headless evidence exist | Live vegetation trajectory untested |
| Ecology → substrate | `EcologicalEndogenousCoupling` provider consumed by `FieldDerivative.computeUnified`; only M/D sources accepted | Causal software coupling exists; zero-source path intended bit-exact | Physical interpretation and live ecological source rates unvalidated |
| Region ecology → spatial exchange | `RegionEcologyManager` plan/commit and `SpatialEcologyTransport` | Headless conservation/propagation tests and AWE-4 evidence exist | Full world neighborhood/unloaded boundaries remain runtime concern |
| Server tick → substrate | `TensionServerTick` every-five-tick gate → loaded candidates → `integrateAllSubstrateStates` | Production entry path and snapshot integration code exist | Server timing at scale not measured here |
| Substrate → semantics | `InterpretationService.interpretWorld` after integration; `SubstrateInterpretationEngine` | Source-connected deterministic read-only semantic conversion | Semantic validity is not physical validation |
| Semantics → actuators | `FieldActuatorRegistry.actuateAll` on each loaded candidate; weather separate | Eight registered implementations are reachable | AWE-7 explicitly leaves actual block placement NOT EXERCISED; per-actuator successful mutation incomplete |
| World effect → feedback | Fabric event pathways and ecological counters exist | Some event-to-input routes are wired | No complete live closed-loop proof across all actuators |
| Persistence → dormant continuation | Minecraft persistent state codecs and AWE-6 dormant operator | Numerical round-trip/accounting evidence in reports | Real world unload/reload lifecycle and long-term disk behavior need live validation |

## Causal attribution warning

Several actions have parallel paths (e.g. mining may change substrate directly and increment ecology counters). A downstream response must be attributed to each path separately. AWE multi-vector source audit specifically notes mining/forestry/hunting substrate impulses differ from fire/farming ecology-only channels. Equal weighted ecological disturbance does not equalize substrate input.
