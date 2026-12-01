# 04 — UTD capability inventory

| Capability | Source basis | Operational status | Boundary |
|---|---|---|---|
| Five fields Activation/Memory/Depth/Baseline/Structural Resistance | `tension/SubstrateState.java`, `tension/FieldDerivative.java` | IMPLEMENTED and reached by production integration | Software implementation; no scientific validation implied. |
| External/player impulses | `TensionServerTick`, event callbacks, `ChunkTensionData` | PARTIAL production-connected | Selected inputs only; coverage incomplete. |
| Spatial field transport and regional baseline | `SpatialStencil`, `SubstrateTransport`, `RegionalBaseline` | Connected | Performance/conservation require validation. |
| Endogenous ecological coupling | `EndogenousCoupling`, `EcologicalEndogenousCoupling`, ecology manager | Connected | Only M/D source; does not autonomously create inputs without ecological unit. |
| Modal/aspect channel | `ModalState`, `AspectType`, modal interpreter/config | PARTIAL, config gated | Not a unified vector with demonstrated mapping to each substrate field. |
| Environmental evolution and succession | `environment/*`, `RegionEcologyManager`, `SuccessionModel` | Source-connected autonomous tick subsystem | Full scheduler cadence/process details only partially traced. |
| Interpretation/intent | `interpretation/*` | Connected | Semantic outputs and consumer coverage need full audit. |
| Mob response | `MobBehaviorActuator`, `MobConditioningService/Engine` | Connected but default-gated | Internal bounded conditioning, not integrated with candidate AI mods. |
| Weather | `RegionalWeatherCoordinator`; registered `WeatherActuator` | Connected via coordinator | Registry skips weather; actuator returns NO_CHANGE. |
| Vegetation | `EcologicalVegetationActuator`, `VegetationEstablishment` | Connected, guarded and bounded in code | Live placement not demonstrated. |
| Other actuators (village/resource/particle/grass/settlement) | `field/*Actuator.java` | Registered | Individual effects and conditions not all fully inspected. |
| Persistence | `ChunkTensionData`, `RegionPersistentState`, research persistence | Implemented and lifecycle connected | Existing tests exist; not executed here. |
| Visualization | client overlay/renderer/network/presentation/particle packages | Present | Full client reception/rendering path not completed. |
| Research/replay/telemetry | `research`, `replay`, `experiment`, `provenance` | Broad instrumentation | Not equivalent to gameplay behavior. |
| Magic/ritual | `ritual`, blocks/items/registry | Partial internal ritual capability | No candidate external magic adapter identified. |
| Quest integration | No connection found in inspected bootstrap | Not found | JustQuests independent; integration would need event/API. |

Overall, UTD currently implements substrate evolution plus a sizable native ecological and environmental simulation and effect layer. It is not merely a generic field API. Candidate external mods should be specialist gameplay providers; none of their APIs are currently shown integrated.

## Multivector status (expanded source trace)

The implementation defines six aspect categories: EXTRACTIVE, COMBATIVE, THERMAL, ARCANE, BIOLOGICAL and HYDROLOGICAL. Four have configured event mappings; thermal and hydrological remain reserved/zero. Each has per-chunk intensity, input accumulator and exposure history. The complete state can be interpreted as a six-value signature, but the field operator receives only the scalar mean exposure. This scalar feeds Activation susceptibility, the Depth ledger and regional Baseline history. Thus it preserves a multichannel semantic record while using a lossy scalar coupling into substrate dynamics. The modal feature is off by default. `SubstrateEventSink` is a bounded write API with validation, but no production caller was found; third-party integration is not currently demonstrated. See `13_MULTIVECTOR_AND_API_TRACE.md` for source-by-source mapping.
