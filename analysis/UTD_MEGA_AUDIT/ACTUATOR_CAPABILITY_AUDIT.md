# Actuator Capability Audit

Registry authority: `FieldActuatorRegistry.initialize()` registers eight actuators. `TensionServerTick.tickSubstrate` calls `actuateAll` only after loaded candidates are integrated and interpreted. Registry rejects unloaded targets, skips direct `weather` dispatch, catches exceptions and emits invocation telemetry. See `src/main/java/com/utdmod/field/FieldActuatorRegistry.java` and `src/main/java/com/utdmod/core/TensionServerTick.java:tickSubstrate`.

| Actuator | Inputs/meaning | Effect type | Production status and evidence boundary |
|---|---|---|---|
| MobBehavior | Interpreted ecological stress/modal context | Mob conditioning/behaviour | Registered and dispatched; actual entity response requires live tests |
| Village | Settlement-related semantics | Villager/village response | Registered and dispatched; runtime outcome unverified |
| Weather | Regional interpretations | Weather decision | Direct actuator skipped; `RegionalWeatherCoordinator.applyWorldWeather` is the active route; live effect unverified |
| ResourceRegeneration | Substrate/succession gates and local world candidates | Ore/crop/resource mutation | Decision paths have headless parity evidence; successful live mutation unverified |
| ParticleVisual | Interpreted state | Client particles | Registry reachable; client rendering not headless validated |
| GrassWear | Corridor/traversal/path semantics | Path/wear block mutation | Decision arithmetic parity exists; world block mutation is explicitly CLASS D in reference matrix |
| SettlementStructure | Settlement intent/eligibility/cooldowns | Structure placement | Candidate/decision evidence exists; actual placement unverified |
| EcologicalVegetation | Succession/vegetation state, bounded candidate search | Vegetation placement | Headless establishment decisions/tests exist; actual world placement remains separate |

`analysis/AWE7_VALIDATION_REPORT.md` reports actuator evaluation in a controlled integration harness but lists actual Minecraft block placement as NOT EXERCISED. Therefore no actuator is promoted to “live observable effect established.” Distinguish decision computed → candidate accepted → world mutation requested → mutation confirmed; telemetry/tests should preserve these outcome states.
