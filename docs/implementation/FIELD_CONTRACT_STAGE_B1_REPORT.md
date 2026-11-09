# Field Contract Stage B1 — Memory Qualification + Structural Resistance

**Date:** 2026-10-28  
**Status:** Implemented and unit-tested (production Java). Not yet validated in a live Minecraft session.

## What changed

| Area | Change |
|------|--------|
| Memory | Sustained-exposure timer (`memoryTimerSeconds`) + qualification/ramp gates before formation |
| S | Neutral **0.5**; impulse + burst-EWMA damage; elevated build only with stability gate; passive recenter to 0.5 |
| Persistence | NBT: `sMemoryTimer`, `sStabilityTimer`, `sBurstEwma`, `fieldContractVersion=1`; missing `sResistance` → 0.5 |
| Params | New contract params on `ParameterSet` (seconds-based timers; per-step S rates) |

## Files

- `FieldStepContext.java` (new)
- `FieldDerivative.java`, `SubstrateState.java`, `ParameterSet.java`, `ChunkTensionData.java`
- Tests: `FieldContractDynamicsTest.java` (new), `StructuralResistanceTest.java`, `CrossLanguageParityTest.java`, `TransportStabilityTest.java`
- Docs: `FIELD_CONTRACT_GAP_REPORT_STAGE_A.md`

## Timescales

- Integration step = **0.25 s** game time (`ParameterSet.INTEGRATION_DT_SECONDS`)
- Default Memory qualify **10 s**, ramp **5 s**
- S recenter ≈ **6 h** game time to close the gap to neutral
- V9 probe coefficients were **not** copied blindly for A/M/D rates; S impulse/burst gains follow V9 structure and need gameplay calibration

## Validated

```bash
./gradlew test --tests 'com.utdmod.tension.*'
# BUILD SUCCESSFUL (2026-10-28)
```

## Not validated

- Live Minecraft survival session
- Depth ledger (filtered A / abs-flow) — Stage B2
- Regional baseline — Stage B3
- Multi-aspect API — Stage C
- Transport pairwise conservation proof — Stage B3

## Next gate

**B2 — Depth ledger:** add filtered Activation exposure and absolute transport throughput so sparse/corridor activity can accumulate D without requiring sustained Memory.
