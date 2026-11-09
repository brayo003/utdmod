# Field Contract Stage C — Multi-Aspect API and Persistence

**Date:** 2026-10-28  
**Status:** Implemented and unit-tested (production Java). Not yet validated in a live Minecraft session. `modalEnabled` still defaults **false**.

## What changed

| Area | Change |
|------|--------|
| Aspect taxonomy | Six provisional channels: `EXTRACTIVE` (industrial), `COMBATIVE` (entropic), `THERMAL`, `ARCANE`, `BIOLOGICAL`, `HYDROLOGICAL` |
| Modal state | Per-channel intensity, inputAccum, filtered **exposure**; NBT `version=2` |
| Migration | v1 `extractive`/`combative` loads into the same slots; missing channels → 0; unknown keys ignored |
| Event API | `com.utdmod.api.SubstrateEvent` + `SubstrateEventValidator` + `SubstrateEventSink` (bounded, no force-load) |
| Interpretation | `ModalSemantics` keeps legacy extractive/combative fields; adds full `aspectSignature`, secondary aspect |
| Contributions | `AspectContributionTable` returns length-6 vectors; forestry also seeds BIOLOGICAL; ritual/enchant → ARCANE |
| Field coupling | Sparse: Depth ledger `depthLedgerAspectGain`, small A `aspectSusceptibilityGain`, `B_region` aspect-history weight — all **zero-effect when exposure=0** |
| Mining/combat | Still route through the bridge; all nonzero channels applied via `applyAll` |

## Contract rules covered

1. Aspect vector survives save/reload with independent channels.
2. Equal total intensity / different vectors produce distinguishable signatures.
3. Unknown aspect ids resolve to null; malformed events rejected at the API boundary.
4. Cross-aspect default coupling remains zero unless a contribution table entry lists multiple channels.
5. Existing actuators still read `combativeIntensity` / `extractiveIntensity`.
6. A/M/D/B parity fixtures unchanged for zero aspect exposure.

## Tests

- New `MultiAspectApiTest` (independence, equal-aggregate distinction, v1→v2 migration, v2 round-trip, unknown id, event validation, Depth aspect term, B aspect history ≠ A).
- Existing modal / interpretation / MobBehavior / tension / research suites remain green.

`./gradlew test --tests 'com.utdmod.tension.*' --tests 'com.utdmod.research.*' --tests 'com.utdmod.interpretation.*' --tests 'com.utdmod.field.MobBehaviorActuatorTest'` → **BUILD SUCCESSFUL**

## Explicitly deferred

- Full `SubstrateSnapshot` / `SubstrateSemantics` gameplay policy formulas (Gate 3/4 remainder).
- Actuator migration off raw D onto `deepHistory`.
- Third-party demo adapter packaged as a separate mod.
- Live Minecraft validation of multi-aspect HUD / combat boost with six channels.

## Next

| Stage | Scope |
|-------|--------|
| D | Semantic telemetry + offline replay — **Done** (see `FIELD_CONTRACT_STAGE_D_REPORT.md`) |
| E | Full validation + gameplay checklist |
