# Phase 8 — Spatial Analysis (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Spatial conditions actually tested

### E5 — same chunk `0,0`
- Two skeletons at approximately `(5.5, 77, 8.5)` and `(9.5, 77, 8.5)` in chunk `0,0` with player `Dev` between them (`8.5,77,8.5`).
- Both observed shared published ledger/substrate and coordinated (`coord=true`, `SALIENCE_ABOVE_THRESHOLD`). `observed_contribution_ids` matched accepted ledger IDs (0 unexplained IDs in analysis summary), confirming same-chunk published ledger visibility.

### E6 — separate chunks `0,0` and `1,0`
- Skeleton A (`ceb19e0e...`) in chunk `0,0` at x≈6.5; skeleton B (`d853b37c...`) in chunk `1,0` at x≈19.5, z≈0.5, y≈75 (ground probed with falling armor stand; initial attempt at z≈8.5 had terrain/cliff and missing LOS).
- Propagation ON: bidirectional hop-1 entries appeared in both chunks (`E6_full_r2` console ledger dumps). Both entities coordinated in separate chunks.
- Propagation OFF control (`E6_no_propagation_r2`): local-only entries, no cross-chunk coordination while separated (0/192 pre-merge decisions coordinated); same-chunk merge restored coordination.

## 2. Spatial reversal (E6)

- After active phase, tagged A and B were teleported to swap chunks: A moved to chunk `1,0` position `(19.5, 75, 0.5)`, B moved to chunk `0,0` position `(6.5, 77, 8.5)`.
- `E6_full_r2` reverse ledger dumps confirm cross-chunk entries now flow in the new direction (`chunk=0,0` receives from `originChunk=1,0` contributor `ceb19e0e`; `chunk=1,0` receives from `originChunk=0,0` contributor `d853b37c`). Coordinated decisions continue in both new chunks, demonstrating spatial rather than hardcoded-entity directionality.
- Screenshot: `E6_full_r2_reverse.png`.

## 3. Decay and lifecycle

- E6 after killing B (in chunk `0,0` post-swap), A remained in chunk `1,0`; snapshots at ~4.5s and ~9.5s post-kill show its recent decisions changing to `BELOW_THRESHOLD`, and ledger entries expire after TTL (80 ticks configured). Screenshot `E6_full_r2_decay.png`.
- E5 same-chunk decay similarly transitioned remaining skeleton to `BELOW_THRESHOLD`; screenshot `E5_full_r4_decay.png`.

## 4. Terrain/setup limitations observed live

- Ground probe in the fresh world showed uneven terrain: `(19.5,8.5)` y=72, `(19.5,0.5)` y=75, `(19.5,4.5)` y=72, `(19.5,12.5)` y=73, `(19.5,15.5)` y=69, `(4.5,24.5)` y=69, etc. First E6 attempt placed B at an unfavorable/cliff location and lacked LOS; corrected B placement used `(19.5, 75, 0.5)`.
- Player perturbation B/C/D Baritone paths crossed drops (`y` decreased by ~6–7 blocks); recorded honestly rather than interpreted as flat-ground movement.
- No multi-seed or larger spatial grid was tested.
