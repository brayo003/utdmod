# Production Trace Verification

## Scope and status language

This report traces source-level connectivity in the present working tree. The tree has pre-existing modifications; findings may differ from HEAD. Source connectivity is not proof that a runtime callback occurred. No Minecraft process was launched.

## Trace from bootstrap to observable effect

| Stage | Independently verified source path | Status and boundary |
|---|---|---|
| Bootstrap | `UTDMod.onInitialize()` (`src/main/java/com/utdmod/UTDMod.java:44+`) calls event, tick, spawn ecology and `RegionEcologyManager.register()`; some registrations remain commented. | Registration code exists. Loader discovery/callback execution not observed. |
| Native inputs | `TensionEvents.registerEvents()` and block-break callback in `UTDMod`; movement sampled by `TensionServerTick`. Event bridges call manager/perturbation code. | Source route exists for selected native events. Does not mean every candidate modality or external mod event is observed. |
| Ecology initialization/evolution | `RegionEcologyManager.register()` drives local ecology/environment/succession work; environment and succession classes provide process steps. | Source reports/harnesses cover modeled paths; live world sampling and long-running ecological trajectory not demonstrated here. |
| Endogenous substrate coupling | `EcologicalEndogenousCoupling` provides a source consumed by `FieldDerivative.computeUnified`; derivative appends nonzero M and D sources (`FieldDerivative.java:181-186, 224-227`). | Numerical causal path exists in source. Which worlds supply source and exact orchestration must be checked at each caller; not physical evidence. |
| Spatial interaction | `ChunkTensionData.integrateAllSubstrateStates` builds neighborhood/stencil inputs; `SubstrateTransport` and ecology spatial transport are separate systems. | Source-connected operators; substrate transport and ecology pairwise exchange must not be conflated. Loaded-neighbor boundaries and full runtime topology remain partly unverified. |
| Substrate integration | `TensionServerTick` END_SERVER_TICK handler (`:93-97`); gate reaches integration at five-tick cadence; loaded candidate predicate calls `sw.isChunkLoaded`; then `integrateAllSubstrateStates` (`:253-261`). | Source-level production entry is verified. No benchmark or runtime invocation evidence from this audit. The loaded check is evidence against intended force-load path here, not a global proof that no other code force-loads. |
| Interpretation | Same tick method calls `InterpretationService.interpretWorld` after integration (`TensionServerTick.java:264`); service checks `world.isChunkLoaded` (`InterpretationService.java:24+`, `:40`). | Connected on this route; read-only semantic calculation does not prove correctness of semantics. |
| Actuator dispatch | Tick path calls weather coordinator and `FieldActuatorRegistry.actuateAll` per candidate (`TensionServerTick.java:265-271`). Registry initializes eight actuator implementations (`FieldActuatorRegistry.java:63-70`) and itself checks loaded chunk (`:25-30`). | Evaluation/dispatch is connected in source. Registration alone would not establish execution; caller does. Successful mutation is conditional per actuator and remains unproven live. |
| World modification | Individual actuators contain guarded block/entity/weather mutation calls; AWE-7 report says actual block placement NOT EXERCISED. | A code path capable of attempting effects is not a demonstrated successful gameplay effect. No live world effect observed. |
| Feedback | Native events can later record block/entity/player/environment changes into ecology or substrate. | Partial pathways; no end-to-end experiment proves actuator effect → native observation → changed environmental state → subsequent substrate response without confounds. |
| Persistence/dormancy | Persistent-state codecs and dormant evolution functions exist; AWE-6/7 reports numerical/accounting tests. | Unit/headless persistence evidence is not actual Minecraft unload/reload lifecycle proof. |

## Key distinctions

- **Registration vs execution:** `FieldActuatorRegistry.initialize()` registers classes, while `TensionServerTick` calls `actuateAll`; the latter is source evidence of a reachable call chain, not proof the server ran it.
- **Evaluation vs mutation:** an `ActuatorOutcome` or plan can describe an attempted/eligible action; only a successful world API result establishes mutation, and only observed runtime establishes gameplay outcome.
- **Headless vs live:** AWE-7 integrated numerical evidence supports a headless causal chain. It does not validate Fabric callbacks, chunk lifecycle, Minecraft TPS, or actual block placement.
- **No force-load claim:** loaded checks are visible in the tick candidate and interpretation/actuator paths. A global no-force-load claim requires repository-wide API search plus runtime instrumentation; it is not proved by these selected sites.

## Production transitions counted

Seven source-connected transitions were counted: bootstrap/registration, selected input capture, ecology evolution, ecology-to-substrate coupling, spatial/substrate integration, interpretation, actuator dispatch. World mutation and closed-loop feedback are not counted as verified transitions because no live effect evidence was found. The count is a verification-scope measure, not a claim about all code paths.
