# Phase 8 — Telemetry and Execution Audit (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Telemetry implementation added for Phase 8

- `MarlPhase8Telemetry` writes JSONL to configured `marl_phase8_telemetry_file` when `marl_phase8_telemetry_enabled=true`; closed on server stop.
- Events per live session: `skeleton_observed`, `contribution_accepted`, `policy_decision`, `action_execution`.
- `policy_decision` fields include: tick, entity_id, chunk, published_epoch, observation_schema, policy_id, `requested_action`, `effective_action`, status/reason, `action_probabilities`, `coordination_applied`, `coordination_reason`, `coordination_recommended_action`, `coordination_salience`, `coordination_enabled`, `observed_contribution_ids`, `coordination_observed_count`, `policy_incorporated`.
- `contribution_accepted` fields include: contributor_id/type, kind, chunk, magnitude, disturbance_magnitude, expires_at_tick, source_id, event_type, applied, ledger_id.
- `action_execution` fields include: action, applied, before/after positions, before/after health, target_id.
- Audit commands `/utdmarl status`, `/utdmarl ledger <x> <z>`, `/utdmarl snapshot <x> <z>` provide live substrate/ledger/coordination counters; status includes contribution/coordination/telemetry flags and lines.

## 2. Actual live telemetry counts (validated sessions)

| Session | Lines | skeleton_observed | contribution_accepted | policy_decision | action_execution |
|---|---:|---:|---:|---:|---:|
| E5_full_r4 | 932 | 269 | 135 | 269 | 259 |
| E5_coord_off | 615 | 179 | 90 | 179 | 167 |
| E5_contribution_off | 518 | 176 | 0 | 176 | 166 |
| E6_full_r2 | 1487 | 430 | 216 | 430 | 411 |
| E6_no_propagation_r2 | 1194 | 344 | 173 | 344 | 333 |
| E7_player_perturbations_r5 | 2196 | 737 | 369 | 737 | 353 |

## 3. Execution audit

- E5_full_r4: coordinated decisions 223; matching action execution followed in 223; applied in 222. Per-entity execution counts: 92f3d065 applied 152 / failed 2; 31c21a8e applied 104 / failed 1.
- E6_full_r2: coordinated decisions 372; matching execution followed in 372; applied in 371. Per-entity: ceb19e0e applied 224 / failed 2; d853b37c applied 184 / failed 1.
- E5_coord_off: 0 coordination events; executions 164 applied / 3 failed across 167 requests; all decisions `COORDINATION_DISABLED`.
- E5_contribution_off: 0 contributions, 0 coordination; executions 164 applied / 3 failed.
- E6_no_propagation_r2: 0 coordinated decisions before merge tick 1495 (192 decisions); after same-chunk merge 150 coordinated decisions, all `SALIENCE_ABOVE_THRESHOLD`.
- E7_player_perturbations_r5: 142 coordinated decisions, all with observed IDs; 137 followed by applied matching execution (some actions not applied likely due to skeleton navigation/cooldown or frozen movement); all four contribution categories observed across the session (`TARGET_INFORMATION=124`, `THREAT_DETECTED=8`, `ENGAGEMENT_ACTIVE=230`, `ENGAGEMENT_RELEASED=7`).
- Execution telemetry logs the executor return value; frozen skeleton positions mean `applied=true` indicates the action was accepted/applied by the vanilla executor, not necessarily large displacement.

## 4. Analysis reproducibility

`python3 simulation_lab/marl_phase8_skeleton_live/results/scripts/analyze_phase8.py` reads preserved JSONL/logs and writes:
- `results/analysis/phase8_analysis_summary.json`
- `results/analysis/phase8_analysis_summary.md`

All 15 cross-session assertions in the generated summary evaluate to `true` for the preserved evidence. Raw session files are immutable evidence copies; server logs/client stdout/overlays/rcon command logs/screenshots/timelines are colocated under `results/sessions/`.
