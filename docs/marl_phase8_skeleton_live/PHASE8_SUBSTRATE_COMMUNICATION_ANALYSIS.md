# Phase 8 — Substrate Communication Analysis (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Superseding the old "no skeleton-originated pathway" finding

The 2026-12-31 draft correctly observed that the original code had **no** skeleton contribution pathway. During this campaign the permitted UTD implementation changes were made for skeleton contribution work, so the old finding is superseded:

- New `com.utdmod.marl.comm` package implements contribution kinds/config/payload/ledger/protocol/service, telemetry, coordination evaluation/layer.
- `SubstrateEventSink.apply()` accepts validated skeleton contribution payloads and updates the working ledger attached to `ChunkTensionData`.
- Ledger entries are published atomically with substrate epochs and propagated to loaded cardinal neighbors with decay/provenance.
- `MarlSkeletonService` emits contributions before decisions for phase2, evaluates coordination against published-only state, records telemetry, preserves 55-D observation contract, and preserves phase1 behavior.
- `/utdmarl ledger` and `/utdmarl snapshot` expose the ledger and substrate snapshots for audit.

## 2. Live communication evidence

### Same-chunk (E5)
- `E5_full_r4` ledger active dump shows published entries from both contributors in chunk `0,0` with `hop=0`; both UUIDs coordinated (`APPROACH→RETREAT`) and decayed after one skeleton was killed.
- `E5_coord_off` had ledger entries from both contributors but no coordination (`COORDINATION_DISABLED`); `E5_contribution_off` had no contributions and no coordination (`BELOW_THRESHOLD`).

### Cross-chunk (E6)
- `E6_full_r2` live ledger dumps show entries in chunk `0,0` with `contributor=d853b37c...` (was in chunk `1,0`) and `originChunk=1,0, chunk=0,0, hop=1`, plus reverse-direction entries in chunk `1,0` from contributor `ceb19e0e...` with `originChunk=0,0, chunk=1,0, hop=1`. Magnitudes are decayed relative to source entries.
- Spatial reversal moved `ceb19e0e` to chunk `1,0` and `d853b37c` to `0,0`; reverse-phase ledger dumps show cross-chunk entries now originating from the swapped chunks, and both entities recorded coordinated decisions in their new locations.
- `E6_no_propagation_r2` with `marl_skeleton_contribution_propagation_enabled=false`: separated-chunk ledger outputs have zero cross-chunk-origin and zero `hop=1` entries; 192 decisions before merge had 0 coordinated decisions; teleporting B into chunk `0,0` produced same-chunk coordination (150 coordinated decision events after merge) even with propagation still disabled.

## 3. Scope and limits

- Live runs used the fresh disposable world `world_phase8_live_skeleton_20270101`, midnight, `doDaylightCycle=false`, `doMobSpawning=false`, manual skeletons with bows, stationary player.
- Cross-chunk propagation verified for loaded cardinal neighbors within one hop configured (`propagation_hops=1`, `propagation_decay=0.5`). Unloaded-chunk persistence and multi-hop/multi-world behavior are covered by unit tests/persistence code but not live-validated here.
- The coordination response remains a deterministic, ablatable layer; substrate communication itself is real and visible in ledger dumps and telemetry.
