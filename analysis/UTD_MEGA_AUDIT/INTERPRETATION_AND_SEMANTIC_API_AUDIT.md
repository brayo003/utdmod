# Interpretation and Semantic API Audit

## Interpretation products

`SubstrateInterpretationEngine.computeSemantics` reads state A/M/D/B, readiness/capacity/convergence, transport, spatial stencil and neighbour snapshot; it outputs normalized A/M, deep history, resistance, regional pressure, ecological stress, stability, migration, corridor, territorial, recovery, prosperity, exploration, conflict, settlement, road, trade, expansion and collapse tendencies, local gradient/density, neighbour transport and transport bias (`src/main/java/com/utdmod/interpretation/SubstrateInterpretationEngine.java`). It is deterministic/read-only by implementation intent.

`inferIntent` maps thresholded semantics plus persistence duration to intents such as COLLAPSE, RECOVER, CREATE_SETTLEMENT, CONTINUE_MINING, INITIATE_TRADE, CREATE_ROAD, ENGAGE_COMBAT, EXPAND_TERRITORY, EXPLORE and WANDER. `InterpretationService.interpretWorld` is invoked after each substrate integration. `ChunkInterpretation` bundles state, stencil, semantics, intent, optional modal semantics and traversal metrics.

Modal interpretation is separate: `ModalInterpretationEngine.compute` preserves all `AspectType` values in a map and derives dominant/secondary aspects with a minimum dominance threshold. Thermal/hydrological values can be present as zeros; presence in the signature is not active input.

## Public companion API

`UTDEnvironmentApi.API_VERSION = 1` provides immutable environment snapshots and region-change listeners. Availability distinguishes loaded/available, no region, unloaded and unavailable. Its contract states no force loading; listeners are server-thread callbacks. `SubstrateEventSink`/`SubstrateEventValidator` provide a controlled write path. No external consumer in the repository was identified; API consumer compatibility is therefore unverified. Example `CompanionCropGrowthAdapter` is an example, not a bundled integration.

## Information loss / concerns

- Many semantic indices are hand-weighted/clamped combinations, so source variables cannot necessarily be recovered from output.
- AWE disturbance identity is reduced to weighted scalar energy plus dominant category; intermediate composition is not a full per-vector state.
- Aspect identity survives in modal semantics, but substrate forcing receives a scalar `aspectExposure` gate in relevant equations.
- `SubstrateSemantics` is a downstream policy contract; threshold semantics and confidence values are implementation choices, not derived universal labels.
- API snapshots expose selected fields and counters, not all environmental/ecological state. No schema compatibility test with a separate mod is present in inspected material.

Recommendations: document each semantic formula/version, test determinism and persistence equivalence, and test public API through a separate consumer artifact before promising third-party stability.
