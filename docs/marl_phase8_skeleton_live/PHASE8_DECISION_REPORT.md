# Phase 8 — Decision Report

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Final outcome (scoped to evidence actually preserved here)

- `UTD_MEDIATED_AGENT_COORDINATION_DEMONSTRATED` — **SUPPORTED IN E5/E6 LIVE PROTOCOL**, with an explicit caveat: the coordination response is produced by an inspectable, deterministic, ablation-controlled layer that reads only published substrate/ledger state. It is **not** claimed as learned cooperative behavior emerging from the learned policy alone.
- `LEARNED_POLICY_PRESERVED` — **VERIFIED IN LIVE TELEMETRY**: policy requested actions and 7-action probability vectors are recorded; coordination overrides are recorded separately (`requested_action` vs `effective_action`, `coordination_applied`, `coordination_reason`, `coordination_salience`, `observed_contribution_ids`).
- `SKELETON_TO_SUBSTRATE_TO_SKELETON_PATHWAY` — **IMPLEMENTED AND OBSERVED LIVE** for same-chunk and cross-chunk conditions.
- `E5_SHARED_SUBSTRATE_PROTOCOL` — **EXECUTED** (positive + two negative controls + decay).
- `E6_CROSS_CHUNK_PROTOCOL` — **EXECUTED** (positive activation, hop-1 bidirectional propagation, spatial reversal, decay, no-propagation control, same-chunk restoration).
- `E7_PLAYER_PERTURBATIONS_A_E` — **EXECUTED** with real repo-local client; Baritone 1.10.4 was available and used for player movement B/C/D; E used real client jump/rotation input.
- `E1–E4_HISTORICAL_STATUS` — **NOT RE-VALIDATED IN THIS CAMPAIGN**. The previous 2026-12-31 drafts claimed E1/E2/E3/E4 completed, but their raw sessions/telemetry are not present in the preserved Phase 8 evidence tree and some draft sections still contain `TBD`. Those claims are not used as evidence for the decisions above and are superseded by this report.

## 2. What was actually demonstrated

### E5 same-chunk positive (`E5_full_r4`)
- Two skeletons in chunk `0,0`; both emitted accepted skeleton contributions through `SubstrateEventSink` (`utdmod:skeleton_contribution` events; kinds `ENGAGEMENT_ACTIVE`, `THREAT_DETECTED`).
- Published ledger entries from both contributors were observed by both skeleletons' policy decisions.
- 223 coordinated decisions observed published contribution IDs, all with `SALIENCE_ABOVE_THRESHOLD`; requested action was `APPROACH` and effective action was `RETREAT`; 222 of 223 had a following matching action execution reported as applied (the one exception was recorded as unapplied).
- After killing the tagged B skeleton (`31c21a8e-1be3-4e25-9cff-23b553927914`), the remaining skeleton (`92f3d065-e769-435a-a280-94cd62a76a6f`) transitioned from `SALIENCE_ABOVE_THRESHOLD` to `BELOW_THRESHOLD` as contributions decayed/expired.
- Screenshots: `E5_full_r4_active.png`, `E5_full_r4_decay.png`.
- Telemetry: 932 lines (`skeleton_observed=269`, `contribution_accepted=135`, `policy_decision=269`, `action_execution=259`).

### E5 negative controls
- `E5_coord_off` (contribution ON, coordination OFF): 90 accepted contributions (`THREAT_DETECTED=2`, `ENGAGEMENT_ACTIVE=88`), published ledger populated, yet 0 coordinated decisions; every decision recorded `COORDINATION_DISABLED`. This supports that the ledger alone does not alter actions when coordination is ablated.
- `E5_contribution_off` (contribution OFF, coordination ON): 0 accepted contributions, 0 coordinated decisions, all decisions `BELOW_THRESHOLD`; supports that coordination depends on skeleton contributions.

### E6 separate chunks positive (`E6_full_r2`)
- Skeleton A (`ceb19e0e-a65e-4444-8a4c-08b87838c98d`, chunk `0,0`) and B (`d853b37c-867b-44f6-ad4e-e2103f09c038`, chunk `1,0`).
- Console ledger dumps show hop-1 cardinal propagation in both directions with `originChunk != chunk` (`hop=1`, provenance retained): 4 cross-chunk visible entries in chunk `0,0` and 2 in chunk `1,0` during active phase; reverse phase shows 3 in chunk `0,0` and 2 in chunk `1,0`.
- Both UUIDs showed coordination across chunks (`APPROACH→RETREAT`, `coord=true`, `SALIENCE_ABOVE_THRESHOLD`). 372 coordinated decision events all observed contribution IDs; 371 had a following matching execution reported as applied.
- Spatial reversal: tags were swapped across chunks (`A` moved to chunk `1,0`, `B` to `0,0`); coordinated decisions were then recorded in both new chunks for the moved entities, demonstrating direction follows spatial position/ledger provenance rather than fixed entity identity.
- Killing `B` after reversal left `A` in chunk `1,0`; its decisions transitioned to `BELOW_THRESHOLD` after TTL expiry (`DECAY_4_5S_SNAP10`, `DECAY_9_5S_SNAP10`).
- Screenshots: `E6_full_r2_active.png`, `E6_full_r2_reverse.png`, `E6_full_r2_decay.png`.

### E6 no-propagation control (`E6_no_propagation_r2`)
- Propagation disabled: separate chunks showed only local `hop=0` entries; ledger dumps report 0 cross-chunk-origin entries and 0 hop-1 entries in `LEDGER_00_SEPARATE`/`LEDGER_10_SEPARATE`.
- Before merging (separated chunks, 192 decisions before merge tick 1495): 0 coordinated decisions.
- After teleporting B into chunk `0,0` with propagation still disabled: same-chunk coordination immediately occurred (`SALIENCE_ABOVE_THRESHOLD`), 150 coordinated decision events over the session (all after local same-chunk co-location), confirming cross-chunk coordination required propagation.

### E7 player perturbations A–E
- Real client joined (`Dev`), Baritone confirmed loaded (`baritone 1.10.4`) and used via client chat commands: `#goto 7 8`, `#cancel`, `#goto 10 8`, `#cancel`, `#goto 8 11`, `#cancel`.
- Repeatable phases recorded in `E7_player_perturbations_r5_timeline.json`:
  - A stationary: 0 horizontal displacement, 0 yaw change.
  - B Baritone approach: ~2.51 blocks horizontal displacement toward target.
  - C Baritone retreat: ~3.93 blocks horizontal displacement away.
  - D Baritone strafe: ~3.03 blocks along z.
  - E client jump/rotation: 6 jump samples above start y (max y 78.25 vs start y 77.0), yaw changed 60 degrees in sampled endpoints (continuous sweep 12 degrees per mouse step); note terrain drops affected A–D y positions because the test area has uneven ground/cliffs.
- This demonstrates repeatable perturbation control and that the contribution/coordination telemetry responds under player motion; it is not a new statistical effect-size claim.

## 3. Causal chain evidence (strict separation)

Recorded chain per coordinated decision:
1. `contribution_accepted`: skeleton observation → validated `SkeletonContributionPayload` → `SubstrateEventSink.apply()` accepted into working ledger, with `ledger_id`, contributor UUID, kind, magnitude, expiry, provenance `source_id`.
2. Substrate integration/publication: ledger lifecycle/decay/expiry/propagation on the substrate integration boundary; published `ChunkTensionData` epoch snapshot replacement.
3. `policy_decision`: policy requested action + probabilities recorded; `observed_contribution_ids` recorded from the published ledger (and for E6 receiver chunks, IDs not explained by local telemetry-accepted entries — consistent with propagated ledger IDs).
4. Coordination layer evaluates ONLY published ledger + published substrate activation, excludes self, computes salience, and records override/reason/salience.
5. `action_execution`: effective action executed; matching execution after coordinated decision verified in telemetry.

No direct skeleton→skeleton message objects, no shared Java agent messages, no direct controller writes into published `ChunkTensionData`, and no artificial unrecorded action changes were used. Coordination default is OFF in bundled config and was enabled only through disposable live overlays.

## 4. Limitations and honesty notes

- The deterministic coordination layer currently overrides requested action to `RETREAT` above threshold; it is substrate/ledger-conditioned and ablatable, but it is not a learned multi-agent policy. Do not describe it as emergent learned cooperation.
- Skeletons were often frozen with `slowness 255`; in some runs `attribute movement_speed base set 0.0` was used (requires `limit=1` for entity selector; without it the command fails silently). Freezing keeps positions stable but means "execution applied" may reflect navigation command acceptance rather than observed displacement. Earlier `NoGravity` runs caused movement action failures and were discarded as primary evidence.
- Terrain at the test coordinates is uneven; Baritone pathing produced y drops/cliffs in B/C/D, and one E7 probe position had no ground entity result (armor stand fell/despawned).
- Earlier live attempts (`E5_full`, `E5_full_r2`, `E5_full_r3`, `E6_full`, `E6_no_propagation`, E7 attempts 1–4) are preserved for audit but are not primary evidence: they suffered leftover skeletons, a state bug, `NoGravity` execution failures, missing LOS/target contribution, or moved across chunk boundaries.
- Single world (`world_phase8_live_skeleton_20270101`), short runs, manual seeds/summons, no repetition across worlds/seeds; no broad statistical inference.
- `/utdmarl status` previously printed phase1 compatibility for phase2 controllers; fixed to report `phase2Compatibility()` (`compatible=true, reason=OK` in live logs). Jar rebuilt/redeployed accordingly.
- Runtime cleanup: `server.properties` restored from `results/artifacts/server.properties.pre-phase8` (points back to `world_phase7_live_skeleton_20261231`); disposable `server/config/utd-mod-config.properties` removed; fresh world `world_phase8_live_skeleton_20270101` preserved.
- Final verification: `./gradlew test --offline` passed after the status fix and before live/documentation work; code unchanged since then except docs/evidence scripts.

## 5. Evidence map
- `results/sessions/E5_full_r4_*` (positive + decay)
- `results/sessions/E5_coord_off_*`, `E5_contribution_off_*`
- `results/sessions/E6_full_r2_*`
- `results/sessions/E6_no_propagation_r2_*`
- `results/sessions/E7_player_perturbations_r5_*` (clean run; earlier attempts preserved separately)
- `results/scripts/live_harness.py`, `results/scripts/analyze_phase8.py`
- `results/analysis/phase8_analysis_summary.json` / `.md` (all listed assertions true)
