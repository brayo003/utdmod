# Multimodal Coverage Verification

## Core finding

The implementation has multiple information-bearing structures, but the repository evidence does not establish a single formal multimodal vector architecture linking all of them to the five substrate fields. The previous report correctly warned against conflation, yet does not provide a complete per-channel/per-field coupling matrix or establish every production input route.

## Structures independently distinguished

| Structure | Representation | Relationship to five fields | Verification status |
|---|---|---|---|
| Substrate state | `SubstrateState`: scalar A, M, D, B, S | These five are the integrated state; transport is an operator/derived value, not a sixth field (`docs/architecture_audit/EQUATIONS.md:10-27`). | Implemented; theoretical ontology and physical units not established. |
| Modal/aspect state | Six named `AspectType`: EXTRACTIVE, COMBATIVE, THERMAL, ARCANE, BIOLOGICAL, HYDROLOGICAL; contributions accumulate in modal state | `FieldDerivative` receives scalar `aspectExposure`; it adds a susceptibility term to A (`:142-147`) and a ledger term to D (`:206-214`). No inspected code maps each vector coordinate separately into A/M/D/B/S derivatives. | Partial coupling; identity collapse in those derivative terms. Aspect persistence/interpretation are separate paths and configuration-dependent. |
| Ecological disturbances | Forestry, mining, fire, construction, hunting, farming categories in `DisturbanceInterpreter` | Ecology state and endogenous source may influence M/D; categories are not equivalent to AspectType. Some event types can also directly create substrate impulses. | Multiple parallel routes; magnitudes and attribution differ. Not one normalized multimodal vector. |
| Environmental state | Environmental/ecological scalar variables and context | Drives ecological process rates and initialized state; endogenous coupling can reach M/D. Weather as interpreted response is not automatically a climate input vector. | Some source and harness routes; exact biome-specific live input map remains unverified. |
| Player/mob/social/magic inputs | Native callbacks, movement/traversal ledgers, entity systems, ritual events; external mod APIs not established | Each route needs its own source, unit, normalization, and causal destination. No universal adapter contract found. | Mixed: selected native routes exist; external mods do not have verified adapters. |

## Modal source mapping limits

The source-audit materials (`demo/hia/UTD_MULTI_ASPECT_SOURCE_AUDIT_AND_PROBE_V3.md`, `validation/UTD_ROAD_ECOLOGY_CLOSURE/theory/MULTIVECTOR_SOURCE_AUDIT.md`) describe different event taxonomies and channel mappings. The prior audit reports: mining → EXTRACTIVE; forestry → EXTRACTIVE+BIOLOGICAL; combat → COMBATIVE; portal → COMBATIVE+ARCANE; enchant/ritual → ARCANE; sleep → BIOLOGICAL; thermal/hydrological have no active contribution; movement aspect vector is zero. This mapping is tied to `AspectContributionTable` and must be verified against the dirty current source before treating it as immutable. It is not a mapping from six aspects to five derivatives.

An event contribution being nonzero is not evidence of normalized modality: no common unit, norm, orthogonality, temporal embedding, or conservation rule is established by these artifacts. Per-event caps/decay and scalar exposure transforms matter and are not captured by a table listing labels alone.

## Candidate channel status

| Candidate | Theory / implementation status | Missing mapping or proof |
|---|---|---|
| Mining/geology | Native mining event and extractive aspect routes are reported; geology as a distinct state modality is not formally defined. | Separate mining rate, material, depth and terrain semantics; normalization and destination field tests. |
| Vegetation/ecology | Ecological process state and forestry disturbance exist; AWE succession is separate from modal aspect accumulator. | Full variable-to-field coupling and live ecological sampling/feedback chain. |
| Fire/thermal | Fire ecology category exists; thermal aspect is reserved/inactive in inspected reports. | Thermal source observation and justified coupling; cannot infer from fire category label. |
| Water/hydrology | Hydrological aspect name exists. | No active contribution demonstrated; water input/state mapping, scale and field coupling absent. |
| Climate/weather | Environmental forcing and weather actuator exist in separate layers. | Directional input vs output causality, sampling cadence, and field map. |
| Mob/behavior | Mob behavior actuator and entity/spawn logic exist. | Population/perception input vector and external AI APIs; no complete input→field attribution. |
| Social/settlement | Village/settlement semantics and actuators exist; construction events exist. | Social activity measure, normalization, persistence and field mapping. |
| Magic | Native ritual/enchantment/portal-related event routes are reported; ARCANE contributions exist. | Third-party spell mod event/API evidence and persistent magical activity mapping. |
| Quests | No explicit UTD channel established. | Event semantics, causal interpretation, and justification; remain proposed. |
| Movement | Traversal and traffic state paths exist; modal contribution reported zero. | Relationship between movement metrics, scalar substrate input, ecological wear, and modal identity needs a single source trace. |

## Conclusion

“Six modal aspects” means six named operational channels, not a demonstrated complete mathematical basis. Five substrate fields are a distinct state vector. Ecological disturbance types are a third taxonomy. Existing support is selective and implementation-version-sensitive. No new dimensions should be inferred from candidate gameplay events; each addition requires a theory contract, units/normalization, coupling specification, persistence semantics, and falsifiable tests.
