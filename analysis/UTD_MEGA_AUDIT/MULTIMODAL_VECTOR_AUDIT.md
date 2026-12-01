# Multimodal and Vector Representation Audit

## Finding

The code contains three different structures sometimes called “vectors”; they must not be conflated:

1. The evolving substrate state is five scalar coordinates `(A,M,D,B,S)` (`SubstrateState`). It is not implemented as a general multimodal vector class.
2. Modal aspects are a six-element event-contribution/intensity vector (`AspectType`, `AspectContributionTable`, `ModalState`). Active source channels are EXTRACTIVE, COMBATIVE, ARCANE and BIOLOGICAL; THERMAL and HYDROLOGICAL are explicitly reserved/inactive. Movement’s aspect vector is zero.
3. AWE ecological disturbance has six event categories in `DisturbanceInterpreter` (forestry, mining, fire, construction, hunting, farming), weighted to scalar energy plus a dominant event class. It is not the modal vector and does not preserve a separate succession trajectory per dimension. See `validation/UTD_ROAD_ECOLOGY_CLOSURE/theory/MULTIVECTOR_SOURCE_AUDIT.md`.

## Representation and transformations

Aspect contributions are nonnegative constants returned by `AspectContributionTable.forPerturbationType`; `ResearchPerturbationBridge` applies them to `ModalState`. Modal integration and persistence are conditional on modal configuration. `ModalInterpretationEngine` retains a map signature and reports dominant/secondary channels. Independently, `FieldStepContext.aspectExposure` is reduced to a saturating scalar gate in A and D ledger equations (`FieldDerivative.computeUnified`), so field dynamics do not receive an arbitrary unconstrained modality vector: channel identity is collapsed before those terms. Modal semantics retain identity for downstream consumers.

The vectors are not shown to be normalized to unit norm; event magnitudes are accumulated with decay and model-specific caps. They are operational accumulators, not a mathematically specified basis with orthogonality, metric, or invariant-preserving transforms. No temporal embedding/vector-space formalism was found.

## Candidate channels

| Candidate signal | Existing route | Classification / safe conclusion |
|---|---|---|
| Mining/extraction | Mining events, substrate impulse, EXTRACTIVE aspect, ecology counter | Implemented in multiple pathways; magnitudes and downstream routes differ; attribution required |
| Forestry/vegetation | Tree break event, forestry impulse, EXTRACTIVE + BIOLOGICAL aspect, AWE disturbance counter | Partially multimodal; distinct pathways and weighting; not a single unified vector |
| Fire | AWE `firesStarted`/disturbance; no THERMAL aspect source documented | Ecology event route exists; thermal substrate modality absent |
| Water/hydrology | HYDROLOGICAL enum only, no contributions | Reserved, not active |
| Weather/climate | Environmental context is sampled/provided for ecology; weather actuator interprets substrate | Input/response paths exist but no unified climate vector established |
| Mob populations/behaviour | Mob conditioning and mob actuator; entity lifecycle/spawn systems | Some effects/information are represented in behaviour and ecology; no explicit mob-population aspect basis established |
| Player movement | Traversal and spatial traffic ledgers plus substrate impulse; modal contribution is zero | Operational channel outside modal vector |
| Construction/settlement | Build counters, bulk-build substrate impulse, settlement-related semantics/actuators | Partial; bulk threshold differs from per-block ecological disturbance count |
| Magic/ritual | Ritual/enchant/portal events feed ARCANE/COMBATIVE channels | Native UTD ritual and event route exists; third-party spell mods have no detected adapter |
| Quest/social activity | No explicit channel found | Proposed integration only; requires validated event semantics |

No arbitrary new dimensions are recommended. Extend an existing event channel only when a well-defined native/API event, unit/normalization, and separate source attribution can be tested.
