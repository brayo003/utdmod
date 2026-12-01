# S3-B Recovery Correction — Phase 0 Work Log

Started: 2026-11-26T19:53:04Z  
Completed Phase 0 inventory: 2026-11-26T20:12:00Z  
Repo: `/home/lenovo/Git/new_world`  
Branch: `main`  
HEAD before correction work: `6a997755b235f5bd84590bc8d583b8cd8560973e`  
Porcelain entries at baseline: 642 (pre-existing dirty tree; **not** discarded, reset, or cleaned)  
Governing campaign: `demo/slim/live_campaign` (repo copy; `/mnt/data/live_campaign` ABSENT)

## Pre-existing work preserved

- All staged renames/deletes under `docs/` left untouched.
- All unstaged modifications left untouched.
- Untracked ecology sources (`SuccessionModel.java`, `SpatialEcology.java`,
  `S3BRecoveryCorrectionTest.java`, etc.) preserved as found.
- Failed S3-B evidence trees (`S3B_RERUN3`, `S3B_POST_IMPL_LIVE`,
  `runtime/server/world_b`, prior disposable worlds) not overwritten.

## World preservation

| Artifact | Path | Notes |
|---|---|---|
| Live failed world | `runtime/server/world_b` | NOT used as next treatment world |
| Original S3-B baseline | `runtime/preserved/world_b_s3b_baseline` | digest match with live |
| This-task backup | `runtime/preserved/world_b_s3b_correction_baseline_20261126` | created Phase 0 |
| Prior R2 final | `runtime/preserved/world_s3b_r2_final` | preserved |
| Disposable priors | `runtime/server/world_s3b_*` | left intact |

`utd_region_state.dat` SHA-256 (live = baseline = this-task backup):
`b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef`

## Installed runtime JAR (pre-correction)

- Path: `runtime/server/mods/utdmod-1.4.0-road-ecology.jar`
- SHA-256: `9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f`
- Build id: `20261126_014234` (`utd_build_provenance.properties`)
- Bytecode of `SuccessionModel.transitionZoneNeighbourPressure`:  
  `if (own < mean - 1e-6) return pressure; else return 0;`  
  (no undisturbed-only gate — this is the RERUN3 ping-pong rule)

## Key evidence hashes

See `PHASE0_HASHES.txt` in this directory.

## Campaign status verified against evidence (not assumed)

- S1–S2 / S3-A: reported PASS in `FINAL_REPORT.md`.
- S3-B: NOT PASSED — confirmed by RERUN3 census (`-20,-13` coarse 64→63;
  cover actuator `THRESHOLD_NOT_MET`; succession ping-pong DEGRADE resets).
- Forestry scarring as coarse dirt (not gravel) observed on target.
- Broad RECOVERY policy engagement observed (`REGION_RECOVERING` ×304 in RERUN3 log).
- S3-C onward held.

## Phase 0 gate

No source edits or live world interventions performed until this inventory was complete.
After Phase 0, work proceeds to Phase 1 audit using the evidence above.
