# Actuator and Companion API Audit

## Registered actuator map

`FieldActuatorRegistry.initialize()` registers eight IDs: `mob_behavior`, `village`, `weather`, `resource_regeneration`, `particle_visual`, `grass_wear`, `settlement_structure`, and `ecological_vegetation` (confirm exact IDs via each `getId()` in its source). The registry is initialized during mod bootstrap. `actuateAll` is called for interpreted loaded substrate chunks after integration.

| Actuator | Main source | Current role visible in code | Evidence limit |
|---|---|---|---|
| Mob behaviour | `field/MobBehaviorActuator.java` | Interpreted-state mob conditioning/behaviour | Mob output depends on loaded entities and runtime tick cadence |
| Village | `field/VillageActuator.java` | Interpreted regional/village response | Live entity/world response unverified |
| Weather | `field/WeatherActuator.java`, `interpretation/RegionalWeatherCoordinator.java` | Regional coordinator applies weather; registry explicitly skips direct per-chunk call | Production call is present; live weather effect not audited |
| Resource regeneration | `field/ResourceRegenerationActuator.java` | Bounded candidate/site operation | Mutation success only if world checks permit; no live proof here |
| Particle visual | `field/ParticleVisualActuator.java` | Visual presentation | Client-visible result requires runtime |
| Grass wear | `field/GrassWearActuator.java` | Traversal-linked surface wear | Needs accumulated traffic and accepted world mutation |
| Settlement structure | `field/SettlementStructureActuator.java` | Structured placement plan/mutation | AWE-7 does not validate actual placement |
| Ecological vegetation | `field/EcologicalVegetationActuator.java` | Succession-linked vegetation establishment | Headless plans and live placement are distinct |

## Safety and execution contract

The registry checks chunk-loaded status before dispatch, catches per-actuator exceptions, and logs outcome/timing through `ExperimentLogger.logActuatorInvocation`. Weather is coordinated separately. This bounds one dispatch to registered actuator count per interpreted candidate, but no performance verdict is made here.

## API

`UTDEnvironmentApi` declares API version 1, immutable snapshots, availability states (`AVAILABLE`, `NO_REGION`, `CHUNK_UNLOADED`, `UNAVAILABLE`), a read-only snapshot contract, and region-change listeners. Its documentation states snapshots do not force-load chunks. Writes are intended to pass through `SubstrateEventSink` and validation. An example crop-growth adapter exists, but the repository search did not find an external consumer. The API is promising but not yet proven as a stable ecosystem contract; versioning, thread ownership and event acceptance need consumer integration tests.
