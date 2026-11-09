# Field Contract Gap Report — Stage A

**Date:** 2026-10-28  
**Branch:** `main` (ahead of origin)  
**Runtime:** Minecraft 1.20.4 / Fabric Loom 1.4.6 / Java 17  
**Baseline:** `./gradlew test --tests 'com.utdmod.tension.*'` → **BUILD SUCCESSFUL** (pre-change)

Evidence hierarchy used: production Java + tests > `demo/hia` contracts > V9 Python probe > older reports.

Research trail: `demo/hia/` (not `demo/sinele/ha`, which holds older Phase-2 scripts).

---

## Verified current behavior

| Component | Production location | Current semantics |
|-----------|---------------------|-------------------|
| A/M/D/B/S | `SubstrateState`, `FieldDerivative.computeUnified` | All five evolve; T(x) is derived, not stored |
| Integration | `TensionServerTick` → `ChunkTensionData.integrateAllSubstrateStates` every 5 ticks | Euler step with implicit dt=1.0 per step (not wall-clock seconds) |
| Memory | `computeMemoryFormation` + timer gates | **B1 done:** sustained qualification + ramp before formation |
| Depth | explicit ledger + exposures | **B2 done:** filtered A, abs flow, capacity non-erasure |
| S | field-contract neutral 0.5 | **B1 done:** impulse/burst damage; elevated build needs stability gate; recenter to 0.5 |
| B | `B_local` + `B_region` | **B3 done:** local saturating drive + regional pull; region from M/D/fragility only |
| Aspects | six-channel `AspectType` + exposures | **C done:** API/events/persistence/migration; sparse Depth/A/B coupling; `modalEnabled` default **false** |
| Transport | `SubstrateTransport` | **B3 done:** pairwise flux conserved; A-sink/depth modifiers explicit non-conservative; abs throughput for Depth |
| Persistence | `ChunkTensionData` NBT | A/M/D/B/S + timers/exposures (`fieldContractVersion=2`); modal NBT v2 six-channel + exposures |

---

## Intended behavior not currently met

From `demo/hia/UTD_FIELD_CONTRACT_AND_COUPLING_V1.md` + handoff Stage B:

1. **M:** sustained qualification timer + ramp (`M_SUSTAIN`/`M_RAMP` in V9); brief A spikes must not form M.
2. **D:** slow ledger from filtered A, M, absolute flow, aspect exposure; capacity must not erase stored D; sparse events build D without M.
3. **S:** neutral **0.5**; impulse + burst-rate damage; elevated S only with current low-burst A + mature M/D + stability gate; passive recenter to 0.5 (not to 1.0); M/D alone must not raise S above neutral.
4. **B:** explicit local vs regional semantics.
5. **Aspects:** six-channel API with coupling into field/interpretation (beyond 2-slot modal precursor).
6. **Transport:** documented conservation / balance law with graph tests.

---

## Uncertain / untested

- Effective wall-clock timescales of Java rates vs V9 seconds (dimensional mismatch).
- Unloaded-chunk neighbor / region-boundary pulses.
- Corridor absolute-throughput Depth in production transport.
- Actuator sensitivity to raw D range if capacity/max changes.
- Multiplayer event-density scaling.

---

## Likely regression risks

- Changing S default 0→0.5 changes effective injection attenuation for all new chunks (`rho=0.60` → 30% attenuation at neutral).
- Memory timer will slow M growth vs current instant formation → actuators/HUD that expect fast M may lag.
- Rewriting Depth ledger rates without calibration can over/under-scar regions (V8→V9 already cut Depth aggressiveness).
- Existing `StructuralResistanceTest` encodes the **old** S contract and will fail under the new one by design.

---

## Proposed implementation sequence

| Stage | Scope | Status |
|-------|--------|--------|
| A | Baseline + this gap report | Done |
| B1 | Memory qualification + S contract (neutral/burst/recenter) + Gate-1/2 tests | Done (2026-10-28) |
| B2 | Depth ledger (filtered A, abs flow) + capacity non-erasure | Done (2026-10-28) |
| B3 | Transport conservation audit + B local/regional | Done (2026-10-28) |
| C | Multi-aspect API / persistence / migration | Done (2026-10-28) |
| D | Semantic telemetry + offline replay | Done (2026-10-28) |
| E | Full validation + gameplay checklist | Done (2026-10-28) |

Do **not** copy V9 coefficients into Java without mapping to the 5-tick / implicit-dt integration. Port **behaviour and structure**; calibrate later from **UTD live** gameplay traces (MineRL reward proxies are characterization only — see Stage E report).

**Post-E:** Gates 1–13 + soft #15 pass in Java/offline suites; gate #14 (multiplayer density) and live Minecraft remain checklist-only. Machine-readable: `docs/implementation/field_contract_stage_e_gates.json`.
