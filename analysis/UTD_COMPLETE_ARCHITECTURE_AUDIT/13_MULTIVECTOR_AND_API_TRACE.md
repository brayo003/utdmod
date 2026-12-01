# 13 — Multivector, aspect channels and API connectivity (source trace)

## Finding

UTD does contain an implemented six-channel aspect vector, with distinct persisted intensities and semantic signatures. It is not equivalent to a general multimodal vector coupled independently to the five substrate fields. It is an optional, experimental subsystem that classifies selected perturbation sources, evolves six bounded scalar intensities, compresses their mean into scalar substrate influences, and preserves the full signature for interpretation/selected consumers.

## Actual data path

```mermaid
flowchart LR
  E[Selected perturbation types] --> T[AspectContributionTable: six values]
  T --> G{modalEnabled?}
  G -->|yes| S[ModalState: inputAccum[6]]
  S --> U[per-channel intensity/exposure Euler update]
  U --> M[mean exposure scalar]
  M --> F[FieldStepContext: scalar aspectExposure]
  F --> D[Activation susceptibility + Depth ledger]
  U --> I[ModalInterpretationEngine full signature]
  I --> C[ChunkInterpretation / telemetry / mob & resource consumers]
  X[SubstrateEventSink.apply] -. no production caller found .-> S
```

### Channel definitions and source mappings

`src/main/java/com/utdmod/tension/AspectType.java` defines six channels, indices and decay defaults:

| Channel | Wired source types in `AspectContributionTable` | Runtime status in source |
|---|---|---|
| EXTRACTIVE | MINING .08; DEEP_MINING .06; FORESTRY .05; BULK_BUILD .04 | Active |
| COMBATIVE | COMBAT .10 (or .20 for villager detail); PORTAL .03 | Active |
| ARCANE | PORTAL .02; ENCHANT and RITUAL .08 | Active |
| BIOLOGICAL | FORESTRY .03; SLEEP .02 | Active |
| THERMAL | none | Reserved; zero for every perturbation type |
| HYDROLOGICAL | none | Reserved; zero for every perturbation type |

Movement, exploration, fatigue, bot and synthetic contributions are zero in `AspectContributionTable` (source comments call the lack of a MOVEMENT aspect intentional). Event magnitudes/perturbations may still affect the primary substrate impulse independently of aspect vectors.

### Evolution and normalization

`ModalState` stores three six-element arrays: `intensity`, `inputAccum`, `exposure`. `addInput` clamps only the lower bound of finite positive input; `integrateStep` consumes accumulated input, computes `sigma=x/(1+x)`, Euler-updates `I` by `sigma*(1-I)-decay*I`, clamps to [0,1], and low-pass filters exposure with `alpha=min(1,dt/tau)`. `ModalParams` uses `INTEGRATION_DT_SECONDS` and a fixed 25 second exposure time constant. Configurable decay overrides currently apply only to EXTRACTIVE and COMBATIVE; remaining channels use enum defaults.

This is per-channel normalization of accumulated source intensity, not a common unit-calibrated embedding of arbitrary environmental, social, geological or magical observations. Numeric contributions are hand-coded source weights; their calibration provenance is not established in this engineering audit.

### Coupling to substrate fields

`ChunkTensionData.integrateAllSubstrateStates` computes local `aspectExposure = localModal.meanExposure()` and supplies it to `SubstrateState.integrateCopy`. The same mean-exposure lookup feeds `RegionalBaseline.mooreNeighborhoodTarget`. In `FieldDerivative.computeUnified`, scalar aspect exposure enters Activation susceptibility and Depth ledger via saturating transforms. The derivative does not receive the six-channel vector itself. Thus aspect identity is lost for these numerical field couplings: two different channel histories with the same mean exposure produce the same scalar modal contribution to A/D and same modal-history term to regional B, all other inputs equal.

`ModalInterpretationEngine` separately preserves all six current intensities in `ModalSemantics.aspectSignature`, with dominant/secondary labels using a 0.05 dominance threshold. `TensionSyncPacket` currently serializes only legacy extractive/combative and dominant aspect for its displayed sync path; experiment telemetry writes the fuller signature. `ResourceRegenerationActuator` uses extractive intensity as a bias; `MobConditioningService` consumes modal semantics. A full per-channel actuator map is not established.

### Gate and production connectivity

- `UTDConfig.modalEnabled` defaults false; `src/main/resources/utd-mod-config.properties` also sets `modal_enabled=false`.
- `ResearchPerturbationBridge.applyAspectContributions` checks this flag and applies the table to `ChunkTensionData`; `TensionEvents` calls the bridge for selected mined/forestry/combat/portal/sleep/build/enchant events.
- Integration and interpretation are also guarded by `modalEnabled`.
- `SubstrateEvent`, `SubstrateEventValidator`, and `SubstrateEventSink` define a bounded third-party aspect/disturbance API. A repository search found `SubstrateEventSink.apply` only in `src/test/java/com/utdmod/tension/MultiAspectApiTest.java`, not in production source. No external adapter or event-bus registration was identified. Consequently the proposed write API exists but is not production-consumed by any current adapter.
- `UTDEnvironmentApi` is a read API for substrate/region snapshot and listener notifications. `RegionManager` calls `notifyRegionChange`; it exposes summary fields but not all six modal channels. Its listener boundary is production-connected internally, though no external mod consumer was found.
- `CouplingMatrix` is a mutable 4x4 A/M/D/B matrix. `ParameterSet` constructs/initializes it, but the inspected `FieldDerivative.computeUnified` uses explicit formula terms rather than applying this generic matrix. Treat it as legacy/configuration unless a live caller is found; it does not describe the six aspect-to-five-field coupling matrix.

## Modality-to-field mapping

| Information source/category | Current representation | A | M | D | B | S | Interpretation/actuator |
|---|---|---|---|---|---|---|---|
| Mining/deep mining | perturbation + EXTRACTIVE aspect | Primary impulse path; aspect mean also contributes via scalar exposure | Aspect itself no direct M term | Aspect mean enters scalar Depth ledger | Regional aspect-history scalar may affect target | no aspect-specific direct term | Extractive signature; resource regeneration bias |
| Forestry | perturbation + EXTRACTIVE and BIOLOGICAL | Same scalarized aspect route | Ecology independently supplies organic endogenous source to M | Ecology independently supplies structural source to D | regional aspect scalar; environmental regional target | none direct | semantic labels; environmental succession |
| Combat/portal | perturbation + COMBATIVE (+ ARCANE on portal) | Primary impulse; scalar mean effect | no aspect-specific M | scalarized Depth term | regional scalar term | no aspect-specific S | mob conditioning / dominance |
| Enchant/ritual/sleep/build | selected aspect categories + ordinary impulse where bridge used | ordinary event impulse and scalar modal contribution | none direct by channel | scalarized mean contribution | regional mean | none direct | no demonstrated external magic adapter |
| Thermal/hydrological | enum slots only | none | none | none | none | none | none |
| Environmental ecological processes | `EnvironmentContext`, `LocalEcologyState`, `EndogenousSource` | no endogenous A | ecological organic forcing | ecological structural forcing | no endogenous B | no endogenous S | ecological interpretation/actuation |
| Social/settlement/mob-awareness/magic mod events | no confirmed adapter mapping | NOT FOUND | NOT FOUND | NOT FOUND | NOT FOUND | NOT FOUND | Proposed integrations only |

## Architectural conclusion

The implementation supports a typed six-component event-category vector and keeps the vector distinguishable in interpretation/telemetry. It does **not** support general arbitrary modalities as equal peers in the substrate operator: no dynamic vector schema, per-channel field coupling matrix, source units, confidence/temporal/spatial embeddings, or mod registration adapter was found. Most vector identity is collapsed to `meanExposure` before field coupling. Therefore describe it as an optional multi-aspect classification/history extension, not as a complete multimodal architecture. Existing tests (e.g. `AspectChannelStatusTest`, `MultiAspectApiTest`, `ModalStateTest`, `ModalPersistenceTest`, `AspectEventWiringTest`) cover selected contracts; they were not run in this audit.

## Source references

- `src/main/java/com/utdmod/tension/AspectType.java`
- `src/main/java/com/utdmod/research/AspectContributionTable.java`
- `src/main/java/com/utdmod/tension/ModalState.java`, `ModalParams.java`
- `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java`
- `src/main/java/com/utdmod/tension/ChunkTensionData.java` (modal contribution and integration sections)
- `src/main/java/com/utdmod/tension/FieldDerivative.java` (`computeUnified`)
- `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java`, `ModalSemantics.java`
- `src/main/java/com/utdmod/api/SubstrateEvent.java`, `SubstrateEventValidator.java`, `SubstrateEventSink.java`, `UTDEnvironmentApi.java`
- `src/main/java/com/utdmod/tension/CouplingMatrix.java`, `ParameterSet.java`
