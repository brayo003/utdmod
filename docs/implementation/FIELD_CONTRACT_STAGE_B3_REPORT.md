# Field Contract Stage B3 — Transport Conservation + Baseline Local/Regional

**Date:** 2026-10-28  
**Status:** Implemented and unit-tested (production Java). Not yet validated in a live Minecraft session.

## What changed

| Area | Change |
|------|--------|
| Transport split | `computePairwiseNetFlux` (conservative edge flux) vs `computeIncoming` (pairwise + intentional A-sink / depth local modifiers) |
| Absolute throughput | Still `computeAbsoluteThroughput` (sum of \|flux\|) for Depth ledger; shared edge accumulator with pairwise path |
| B_local | Saturating local drive from A/M/D (A weight weak) + self-damping; resting-org recovery removed |
| B_region | `RegionalBaseline` — Moore mean of persistent M/D/fragility only; **never** transient A; unloaded neighbors skipped (not zero-filled) |
| Integration | `ChunkTensionData` passes `mooreNeighborhoodTarget` into `integrateCopy` / `FieldStepContext.regionalBaselineTarget` |
| Depth ledger | Baseline persistence term uses `B_region`, not local B storage |
| Params | `baselineLocalDriveGain`, `baselineLocal*Weight`, `baselineRegionalPullRate`, `baselineSelfDamping`, `baselineRegionRadius` |

## Contract rules covered

1. Pairwise production flux is antisymmetric and graph-sum conserves on a closed loaded grid.
2. Local incoming modifiers (A-sink, depth scale) are documented non-conservative — by design.
3. Single-chunk Activation spike does not move `B_region`.
4. Missing / unloaded neighbors are omitted from the regional mean.
5. `B_local` pulls toward `B_region`; weak B→A susceptibility feedback stays bounded.
6. Depth ledger B term responds to regional target, not only local B.

## Tests

- New `TransportConservationTest` (3×3 graph sum, edge antisymmetry, modifiers break incoming sum).
- New `RegionalBaselineTest` (A exclusion, unload skip, Moore mean, regional pull, spike ΔB, bounded feedback, Depth ledger uses region).
- Refreshed `CrossLanguageParityTest` / `ZeroInputBaselineTest` dB fixtures for B3 equation.
- `MemoryThresholdScanTest` stone-mining bound eased to `M > 0.05` (weaker A→B drive lowers susceptibility-mediated A slightly).

`./gradlew test --tests 'com.utdmod.tension.*' --tests 'com.utdmod.research.*'` → **BUILD SUCCESSFUL**

## Calibration note

`baselineRegionalPullRate` (0.002 / step) is a structural default for Gate-2 visibility, not V9 hour-scale `TAU_B`. Map to gameplay timescales from traces before treating magnitudes as final.

## Next

| Stage | Scope |
|-------|--------|
| C | Multi-aspect API / persistence / migration — **Done** (see `FIELD_CONTRACT_STAGE_C_REPORT.md`) |
| D | Semantic telemetry + offline replay |
| E | Full validation + gameplay checklist |
