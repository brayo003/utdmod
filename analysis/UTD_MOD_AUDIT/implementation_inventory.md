# UTD Mod Implementation Inventory

Status classes describe source evidence, not scientific validity.

| Area | Main components | Production connection observed | Evidence / limits |
|---|---|---|---|
| Bootstrap | `UTDMod.onInitialize` | Registers blocks/items, events, packets, actuator registry, tick/ecology managers, lifecycle persistence | `src/main/java/com/utdmod/UTDMod.java` |
| Inputs | `TensionEvents`, `TensionServerTick`, `ResearchPerturbationBridge`, event callbacks | Server events and player movement feed perturbation paths; break ledger callback is registered in bootstrap | `src/main/java/com/utdmod/event/TensionEvents.java`; `UTDMod.java:onInitialize`; not live-run here |
| Substrate state | `ChunkTensionData`, `SubstrateState`, `ChunkTensionManager` | `TensionServerTick.tickSubstrate` gathers loaded integration candidates and calls production integrator | `src/main/java/com/utdmod/core/TensionServerTick.java:tickSubstrate`; persistence via Minecraft persistent state |
| Field calculation | `FieldDerivative.computeUnified` | Called by substrate integration path | `src/main/java/com/utdmod/tension/FieldDerivative.java`; this audit does not adjudicate theory correspondence |
| Regions | `RegionManager`, `Region`, `RegionPersistentState` | refresh every 20 server ticks; persist on server stop and periodic path | `src/main/java/com/utdmod/core/TensionServerTick.java:onEndServerTick`; `RegionManager.java` |
| Ecology | `RegionEcologyManager`, `Environmental*`, `Succession*`, `SpatialEcology*`, `DormantEvolution` | `RegionEcologyManager.register()` called at bootstrap; end-tick registration/cadence in manager | Production handler exists; source path not all individually audited in this bounded report |
| Interpretation | `InterpretationService`, `SubstrateInterpretationEngine`, `ModalInterpretationEngine` | World interpretation follows each substrate integration pass | `src/main/java/com/utdmod/core/TensionServerTick.java:tickSubstrate` |
| Actuation | `FieldActuatorRegistry` and eight registered actuator classes | Iterates loaded candidates after interpretation, catches failures and logs outcomes | `src/main/java/com/utdmod/field/FieldActuatorRegistry.java`; actual world effects require runtime evidence |
| API | `UTDEnvironmentApi`, `SubstrateEventSink`, validator | Snapshot and event publication surfaces exist; companion consumer not found in this repository | `src/main/java/com/utdmod/api`; example adapter is source-only |
| Telemetry/replay | `ExperimentLogger`, `SemanticTelemetry`, `OfflineFieldReplay`, provenance | bootstrap, tick pipeline and optional config connect instrumentation | Persistence/config switches present; runtime throughput untested here |
| Research agents | client/server research controllers, protocols, experiments | command/packet/bootstrap paths register management | Auxiliary research tooling, not evidence of autonomous ecology or an external AI integration |
| Legacy/unclear | `CompositeTickHandler`, `OptimizedTickHandler`, `AutoMiningValidator`, `TensionMobHooks` | `AutoMiningValidator` and `TensionMobHooks.register()` are commented out in bootstrap; other tick handlers require caller audit | Do not treat these as active based on class existence |

## Production versus evidence

`TensionServerTick.register()` binds `END_SERVER_TICK`; `tickSubstrate` runs every five ticks and invokes integration, interpretation, weather/presentation and actuator passes over loaded substrate candidates. `RegionManager.refresh` runs every 20 ticks. `RegionEcologyManager.register()` is explicitly invoked from bootstrap. AWE-7’s `Awe7Evidence` is a controlled constructor-bypassed harness and excludes a real Minecraft server/world, block sampling and confirmed placement; see `analysis/AWE7_IMPLEMENTATION_REPORT.md` and `analysis/AWE7_VALIDATION_REPORT.md`.

An imported class, a registered listener, and a successful headless harness establish different things. Live event order and world mutations remain NOT EXERCISED.
