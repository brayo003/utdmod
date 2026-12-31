# Phase 8 — Spatial Analysis

**Date:** 2026-12-31
**Branch:** `defect-correction-baseline`
**HEAD:** `e53085c67f42781486e11a26072510215a1b7fcd`

## 1. Experiment matrix spatial configuration

### E3 — Two skeletons (same chunk)

- **Skeleton positions**: both in the same loaded chunk initially
- **Chunk coordinates**: (cx, cz) recorded for both skeletons
- **Player target**: same position for both
- **After observation**: brought into same chunk and measurements repeated
- **Goal**: determine whether observed behavior change corresponds to a demonstrable difference in substrate access

### E4 — Three skeletons

- **Skeleton positions**: three skeletons in same chunk initially
- **Chunk coordinates**: (cx, cz) for all three
- **Player target**: same position
- **Goal**: measure group performance and compare against E2 and E3
- **Look for**: congestion, repeated navigation conflicts, redundant shooting, independent repositioning, changes in target acquisition, survival and combat effectiveness

### E5 — Shared-substrate observation

- **Skeletons in same chunk**: both in chunk (cx, cz)
- **Substrate observation masks**: both skeletons observe the same chunk's substrate features
- **Published epochs**: both observe the same epoch/tick values
- **Substrate features**: both see the same 32-D feature vector
- **Then brought into separate chunks** and measurements repeated
- **Goal**: determine whether any observed behavior change corresponds to a demonstrable difference in substrate access

### E6 — Spatial separation

- **Skeletons in separate chunks**: chunk coordinates cx1,cz1 and cx2,cz2
- **Within player-target protocol's valid range**: both skeletons within range of player target
- **Substrate observation masks**: different chunks may have different substrate features
- **Published epochs**: may differ between chunks
- **Substrate features**: may differ between chunks' 32-D feature vectors
- **Policy decisions**: recorded for both skeletons in separate chunks
- **Then brought into same chunk and repeat**: measurements repeated
- **Goal**: determine whether observed behavior change corresponds to a demonstrable difference in substrate access
- **Do not assume** that being in different chunks automatically means isolated substrate
- **Inspect the actual observation adapter and neighboring-chunk integration** (from Phase 8 Architecture audit)

## 2. Substrate access by chunk position

The `Phase2ObservationAdapter.sample()` method reads `ChunkTensionData` for the chunk containing the skeleton. Each chunk has its own independent `ChunkTensionData` instance. Therefore:

- **Skeletons in different chunks**: observe different substrate data (different chunk instances)
- **Skeletons in same chunk**: observe the same substrate data (same chunk instance)
- **Neighboring-chunk integration**: the observation adapter does NOT integrate neighboring chunks' substrate; each chunk's substrate is independent

**Key finding from Phase 8 Architecture audit**: Being in different chunks does not automatically mean isolated substrate, because the ChunkTensionData system may propagate or share data across chunks through other mechanisms. However, the default state is that each chunk has independent substrate.

**E6 expectation**: When skeletons are in separate chunks, their substrate observations will differ (different chunk data). When brought into the same chunk, their substrate observations will converge (same chunk data). Any behavior change corresponding to this substrate switch would demonstrate substrate access differentiation.

## 2. Evidence locations

- `simulation_lab/marl_phase8_skeleton_live/results/spatial_analysis.txt` (spatial configuration per experiment)
- `simulation_lab/marl_phase8_skeleton_live/results/e5_shared_substrate_*.json` (E5 experiment records)
- `simulation_lab/marl_phase8_skeleton_live/results/e6_spatial_*.json` (E6 experiment records)
- `docs/marl_phase8_skeleton_live/PHASE8_SPATIAL_ANALYSIS.md`
