# Fake-World Capability Audit

**Date**: 2026-12-05  
**Subject**: `Awe7World` (inner class in `Awe7Evidence.java`) — the constructor-bypassed Minecraft world used by AWE-7

---

## Capabilities provided

| Capability | Provided | Implementation |
|---|---|---|
| `getTime()` / `advance(tick)` | Yes | Mutable long field, incremented by `advance()` |
| `isChunkLoaded(ChunkPos)` | Yes | Always returns `true` |
| Chunk position resolution | Yes | Via `ChunkTensionData` keyed by `ChunkPos` |
| Substrate state storage | Yes | In-memory `ChunkTensionData` map |
| `SpatialStencil` computation | Yes | Headless, works from `ChunkTensionData` |
| `SubstrateInterpretationEngine.computeSemantics` | Yes | Headless, reads from substrate state |
| `RegionEcologyManager` local ecology state | Yes | In-memory per-unit maps |

## Capabilities not provided

| Capability | Missing | Used by | Failure mode |
|---|---|---|---|
| `getPlayers()` returning non-null list | Not populated | `ParticleVisualActuator` (spawn particles) | NPE when semantics cross visual threshold |
| `getProfiler()` returning non-null | Not populated | `VillageActuator` | NPE when prosperity threshold crossed |
| `net.minecraft.block.Blocks` registry | Not bootstrapped | `ResourceRegenerationActuator` (block placement) | `NoClassDefFoundError` / `IllegalAccessError` on ore placement |
| Real chunk data | Not present | Block-state reads/writes | Any block-level mutation is unreachable headlessly |

## Impact on AWE-7 results

Under the **corrected seed** (A=0.005), the semantics values remain below the thresholds that trigger world-touching code in `ParticleVisualActuator` and `VillageActuator`. Specifically:
- `recoveryState > 0.55` and `collapseTendency > 0.6` are not reached at low-activation semantics
- `prosperityPotential > 0.5` is not reached

`EcologicalVegetationActuator` does not access the Minecraft block registry for the decision/plan phases — only for `block_placement`, which is explicitly marked NOT_EXERCISED. The local ecology state read (`RegionEcologyManager.localEcologySnapshot`) works headlessly.

## Assessment

The fake world's missing capabilities (`players`, `profiler`, `Blocks`) are not defects in the harness design for the AWE-7 scope. AWE-7 targets the ecology actuator decision pathway, not block mutation. The NOT_EXERCISED classification for `block_placement` correctly and permanently documents this boundary. No capability extension is required.

The NPEs observed in the pre-correction run were a symptom of the wrong substrate seed (A=0.20) driving semantics into live-world-dependent code paths — not a fake-world deficiency that needs to be filled.
