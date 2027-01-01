# Phase 8 — Failure Register (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Experiment status table (current evidence only)

| Experiment | Status | Key finding / caveat |
|---|---|---|
| E1 — Vanilla baseline | NOT RE-VALIDATED | Old `COMPLETED` claim lacks preserved raw evidence in current tree |
| E2 — Single agent | NOT RE-VALIDATED | Old draft had `TBD` measurements; superseded by phase2 live sessions |
| E3 — Two skeletons recovered | NOT RE-VALIDATED | No preserved session evidence |
| E4 — Three skeletons | NOT RE-VALIDATED | Old aggregate numbers unverifiable; not used |
| E5 — Same-chunk communication | `COMPLETED` (positive + controls + decay) | `E5_full_r4`, `E5_coord_off`, `E5_contribution_off`; see decision report |
| E6 — Separate chunks | `COMPLETED` (positive + spatial reversal + decay + controls) | `E6_full_r2`, `E6_no_propagation_r2` |
| E7 — Player perturbations A–E | `COMPLETED` (repeatable control demonstration) | `E7_player_perturbations_r5`; Baritone 1.10.4 used for B/C/D; client input for E |

## 2. Failures, discarded attempts, and resolutions

1. **Old architecture gap**: pre-campaign code had no skeleton contribution path. Resolved by implementing `com.utdmod.marl.comm` and routing through `SubstrateEventSink` + ledger attached to `ChunkTensionData`.
2. **Phase2 status display bug**: `/utdmarl status` reported phase1 compatibility (`compatible=false`/wrong reasons) for phase2 controller. Fixed to call `phase2Compatibility()` when `controller.isPhase2()`; live status shows `compatible=true, reason=OK`.
3. **Leftover skeletons / contamination**: `E5_full_r2` had leftover skeleton `242d6e78...`; E7 early runs loaded two skeletons from the previous ruins at tick 5 before cleanup. Resolution: scripts now run `forceload add -16 -16 32 32`, `kill @e[type=minecraft:skeleton]`, `kill @e[minecraft:armor_stand]`, then `forceload remove all` before spawning; final E7 r5 telemetry contains only two new UUIDs. Earlier attempts preserved.
4. **`NoGravity` caused execution failures**: `E5_full_r3` used `NoGravity:1b`; `VanillaSkeletonActionExecutor` navigation never progressed/applied and `executed=0, execution_failed=41+`. Resolution: do not use NoGravity; use `effect slowness infinite 255 true` and optionally per-entity `attribute @e[tag=...,limit=1] generic.movement_speed base set 0.0` (must include `limit=1`; without it command errors/fails).
5. **Syntax of attribute command**: `attribute @e[tag=phase8-exp] ...` failed silently without `limit=1`; fixed using explicit per-tag `limit=1`.
6. **Terrain/cliff and LOS**: E6 initial placement at z=8.5 near x19.5 had uneven ground/cliff and B lacked line of sight; corrected via armor-stand ground probe to `(19.5,75,0.5)`. Baritone pathing on uneven terrain produced y drops in B/C/D perturbations; documented.
7. **Client input method**: `chat.sh` using clipboard/`windowactivate` timed out in E7 attempt 2; replaced with `xdotool windowfocus` + `xdotool type` via client window. Early jump sampling at 0.45s missed jump apex; changed to `keydown space`, 0.12s hold, immediate RCON sample, catching y up to 78.25.
8. **World spawn/reload**: fresh world `world_phase8_live_skeleton_20270101` created for campaign; world preserved; `server.properties` restored afterward to point to previous `world_phase7_live_skeleton_20261231`.
9. **Cross-chunk no-propagation initial attempt**: B drifted across chunk boundary; rerun with movement_speed 0 and explicit merge phase (`E6_no_propagation_r2`).
10. **E6 initial attempt**: B emitted TARGET_INFORMATION due to missing LOS/terrain; rerun with corrected ground placement (`E6_full_r2`).

## 3. Honesty

All discarded attempts remain under `results/sessions/` with their logs/telemetry/screenshots. Successful claims rely only on `E5_full_r4`, `E5_coord_off`, `E5_contribution_off`, `E6_full_r2`, `E6_no_propagation_r2`, and `E7_player_perturbations_r5`, analyzed by `results/scripts/analyze_phase8.py` (all assertions in `results/analysis/phase8_analysis_summary.json` true).
