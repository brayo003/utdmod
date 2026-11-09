# Field Contract Stage B2 — Depth Ledger

**Date:** 2026-10-28  
**Status:** Implemented and unit-tested (production Java). Not yet validated in a live Minecraft session.

## What changed

| Area | Change |
|------|--------|
| Depth equation | Explicit slow ledger `L_D` from filtered Activation, Memory, absolute flow, organization×A, baseline; capacity attenuates **positive growth only** |
| Exposures | Persistent low-pass `activationExposure` (τ≈30s) and `flowExposure` (τ≈20s) on `SubstrateState` |
| Transport | `SubstrateTransport.computeAbsoluteThroughput` — sum of \|pairwise flux\| so corridor traffic does not cancel |
| Integration | `ChunkTensionData.integrateAllSubstrateStates` passes absolute throughput into `integrateCopy` |
| Persistence | NBT: `sActivationExposure`, `sFlowExposure`; `fieldContractVersion=2` |

## Contract rules covered

1. Sparse / corridor Activation builds Depth **without** sustained Memory (filtered `E_A` term).
2. Absolute flow history builds Depth when **net** transport is zero.
3. `D_max(M)` does not erase stored Depth above capacity.
4. Single mining-scale impulse still leaves negligible ΔD (Gate 1 carry-over).

## Tests

- Extended `FieldDepthDynamicsTest` (filtered-A without M, abs-flow, capacity non-erasure, exposure raises dD).
- Refreshed `CrossLanguageParityTest` / `ZeroInputBaselineTest` dD fixtures for the ledger (direct `computeUnified` still uses zero exposures unless `FieldStepContext.withExposures` is set).

`./gradlew test --tests 'com.utdmod.tension.*'` → **BUILD SUCCESSFUL**

## Calibration note

Ledger gains (`depthLedger*Gain`) are structural defaults, not V9 coefficients. Depth accumulation is intentionally slower than the pre-B2 organization×activity growth term. Tune from gameplay / replay traces before treating magnitudes as final.

## Next

| Stage | Scope |
|-------|--------|
| B3 | Transport conservation audit + B local/regional — **Done** (see `FIELD_CONTRACT_STAGE_B3_REPORT.md`) |
| C | Multi-aspect API / persistence / migration |
