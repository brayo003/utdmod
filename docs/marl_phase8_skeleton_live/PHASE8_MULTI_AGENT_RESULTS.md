# Phase 8 — Multi-Agent Results (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Status correction for E3/E4

The previous draft marked E4 `COMPLETED` and reported aggregate decisions (e.g., 6554 decisions, 4681 for E3) while leaving many metrics `TBD`. Those raw session artifacts are **not present** in the preserved results tree and cannot be independently verified from this campaign. E3/E4 are therefore **NOT RE-VALIDATED** here; treat any old numbers as historical claims, not validated evidence.

## 2. E5 — two skeletons, same chunk (new validated live results)

- Positive `E5_full_r4`:
  - UUIDs: A `92f3d065-e769-435a-a280-94cd62a76a6f` (spawned at x5.5), B `31c21a8e-1be3-4e25-9cff-23b553927914` (spawned at x9.5); both chunk `0,0`.
  - Telemetry: 932 lines; 135 accepted contributions; 269 decisions; 259 executions.
  - Contributions: A `THREAT_DETECTED=1, ENGAGEMENT_ACTIVE=79`; B `THREAT_DETECTED=1, ENGAGEMENT_ACTIVE=54`.
  - Coordination: A 118 coordinated decisions; B 105 coordinated decisions; all coordinated reasons `SALIENCE_ABOVE_THRESHOLD`; requested `APPROACH` overridden to effective `RETREAT`; observed contribution IDs present in all 223 coordinated decisions; matching execution after coordinated decision in 223, with 222 applied and 1 unapplied.
  - Decay: B killed (last observed tick 1535); A remaining transitioned to `BELOW_THRESHOLD` (decisions from ~1605 onward; `AFTER_9_5S` snapshot shows all recent `BELOW_THRESHOLD`).
  - Screenshots: `E5_full_r4_active.png`, `E5_full_r4_decay.png`.
- Negative controls:
  - `E5_coord_off`: contributions 90 accepted, ledger populated (working_total=76), 0 coordinated decisions, all `COORDINATION_DISABLED`; executions 164 (163 applied/3 failed total across entities? exact per summary: 83/1 and 81/2 = 164 applied? telemetry execution totals 167: 164 applied + 3 failed).
  - `E5_contribution_off`: 0 contributions, 0 coordinated decisions, all `BELOW_THRESHOLD`.
- Earlier E5 attempts `E5_full`, `E5_full_r2`, `E5_full_r3` are preserved but discarded as primary: leftover skeleton contamination, initial world load contamination, or `NoGravity` causing all movement executions to fail (`executed=0, execution_failed=41+` in r3).

## 3. E6 — two skeletons, separate chunks (new validated live results)

- Positive `E6_full_r2`:
  - UUIDs: A `ceb19e0e-a65e-4444-8a4c-08b87838c98d` chunk `0,0`; B `d853b37c-867b-44f6-ad4e-e2103f09c038` chunk `1,0`.
  - Telemetry: 1487 lines; 216 accepted contributions (`ENGAGEMENT_ACTIVE=211`, `THREAT_DETECTED=3`, `TARGET_INFORMATION=1`, `ENGAGEMENT_RELEASED=1`); 430 decisions; 411 executions.
  - Coordination: A 188 coordinated, B 184 coordinated; all 372 coordinated decisions had observed IDs and `SALIENCE_ABOVE_THRESHOLD`; 371 matching executions applied.
  - Propagation: active ledger dumps show hop-1 cross-chunk entries both directions; spatial swap reverses direction; decay after kill transitions remaining skeleton to `BELOW_THRESHOLD`.
  - Screenshots: `E6_full_r2_active.png`, `E6_full_r2_reverse.png`, `E6_full_r2_decay.png`.
- Negative `E6_no_propagation_r2`:
  - UUIDs A `760d642a-35bc-4f7c-91e6-0c656a9bcf62` chunk `0,0`, B `340cbb44-6f32-46c9-a24c-b585cf1e2e71` chunk `1,0`.
  - Telemetry: 1194 lines; 173 contributions; 344 decisions; 333 executions. 0/192 decisions before merge tick 1495 were coordinated; ledger dumps have no cross-chunk/hop entries while separated; after B teleported into chunk `0,0`, coordination occurred (150 coordinated decisions after merge, all `SALIENCE_ABOVE_THRESHOLD`).
  - Earlier `E6_full` attempt discarded as primary (B lacked LOS/target information and ended as TARGET_INFORMATION not cooperation; B crossed chunk boundary in earlier no-propagation attempt).

## 4. What is and is not claimed

- Claimed: two-skeleton UTD contribution→substrate→publication/propagation→observation→coordination→execution pathway works live in same-chunk and cross-chunk conditions with controls and decay.
- Not claimed: learned cooperative policy or vanilla-AI-independent group performance improvement. The coordination is a deterministic threshold/override layer; vanilla skeleton AI remains active and skeleton/player visibility correlation is not used as coordination evidence.
