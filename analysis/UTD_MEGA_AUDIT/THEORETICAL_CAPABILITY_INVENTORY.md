# Theoretical Capability Inventory — Repository Evidence

## Scope and provenance

The repository does not contain an identifiable, standalone formal UTD theory monograph, axiom set, or derivation corpus. The most current equation-facing source is `docs/architecture_audit/EQUATIONS.md`, explicitly extracted from code; related descriptions are in `docs/architecture_audit/02_LOCAL_FIELD.md`, archived equations, `docs/SUBSTRATE_AUDIT.md`, and AWE model documents. Therefore the table below inventories *repository-asserted constructs*, not independently established physical theory. Software equations and numerical campaigns are not proof of physical information gravity.

| Construct | Repository definition / relationship | Assumptions and constraints | Evidence class |
|---|---|---|---|
| Local substrate | Per chunk state `X=(A,M,D,B,S)` in `SubstrateState`; transport is a derived inter-chunk flux, not a sixth state equation (`docs/architecture_audit/EQUATIONS.md`, §1) | Dimensionless normalized state; A/M/D/B hard bounded `[0,4]`, S `[0,1]`; no physical units located | Implemented software construct; theoretical ontology not established here |
| Activation A | Transient response to external event input, transport/diffusion and dissipation (`FieldDerivative.computeUnified`) | Nonnegative/clamped; external events normalized through gameplay-configured magnitudes | Implemented; coefficients not externally calibrated |
| Memory M | History-like state with gated formation, saturation, forgetting and spatial terms | Formation requires sustained gate in production context; bounded numerical state | Implemented software memory; physical interpretation proposed |
| Depth D | Slow structural/history ledger with capacity, erosion and diffusion | Normalized; growth capacity depends on memory; dimensionless | Implemented software construct; no physical length dimension established |
| Baseline B | Local adaptive field pulled toward regional baseline estimator | Regional estimator uses neighbouring persistent variables; not an untouched reference baseline | Implemented software construct |
| Structural resistance S | Organisation-dependent protective state, damaged by large impulses/bursts and recentered to neutral | `S` is `[0,1]`; build gates on stability/coherence; attenuates external impulse, not transport | Implemented software construct; empirical gameplay calibration absent |
| Local observation T(x) | Normalized weighted saturations of A/M/D (`SubstrateObservationModel.computeLocalTension`) | Derived metric, excludes B/S directly | Implemented operational index, not a separate field equation |
| Transport | Neighbour contribution with distance, memory/state modifiers; stencil-based synchronous update | Missing neighbours have explicit handling; loaded/persisted population semantics vary by caller | Implemented spatial operator |
| Modal/aspect channels | Six named channels: extractive, combative, thermal, arcane, biological, hydrological (`AspectType`) | Contributions are event-weight vectors; thermal/hydrological are documented inactive; movement vector is zero | Implemented auxiliary multi-aspect mechanism, not proof of general multimodal theory |
| Ecological state E | AWE environmental state includes vegetation/resource/litter/complexity variables; AWE-2/2.5/3/4/6 models add dynamics/coupling/spatial/dormant paths | Normalized ranges, context supplied from Minecraft or harness; model assumptions listed in AWE reports | Implemented Minecraft ecology model; not a fundamental UTD postulate |
| Endogenous coupling | `EndogenousCoupling` contributes to M and D via ecological source; A/B/S contributions are rejected | Bounded source mapping, equilibrium/zero-input checks described in AWE-3 | Implemented model coupling; empirical causality outside headless evidence not established |
| Semantic interpretation | Derived indices and intents from substrate plus neighbourhood (`SubstrateInterpretationEngine`) | Deterministic and read-only; thresholds are implementation policy | Implemented interpretation layer, not a theoretical theorem |
| World actuation | State semantics select candidate gameplay effects | Loaded-world guards, cooldowns/mutation limits are implementation-specific | Proposed/implemented software effects; live validation incomplete |

## Capability boundary

The repository supports a five-scalar substrate software model, event-driven input, limited spatial transport, ecological endogenous forcing, aspect signatures and semantic/gameplay outputs. It does not establish a general vector space of arbitrary information modalities, physical dimensions/units, a unique information-gravity law, or empirical law-level validation. The six `AspectType` channels and six `DisturbanceInterpreter.EventType` categories are separate application-level taxonomies, not one unified vector basis.

Theoretical status: mostly **UNVERIFIED** as external theory; implementation status is assessed separately in `CAPABILITY_TO_EVIDENCE_MATRIX.csv`. The evidence needed to promote theory claims would include a canonical formal source with definitions/assumptions and derivations independently tied to observable predictions.
