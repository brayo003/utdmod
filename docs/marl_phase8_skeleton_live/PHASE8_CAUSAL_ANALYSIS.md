# Phase 8 — Causal Analysis (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Causal question

Does a skeleton-originated contribution enter the authoritative UTD substrate, get published/propagated, get observed by another skeleton, and change that skeleton's coordinated action through a recorded pathway?

## 2. Updated verdict with evidence

| Link | Old pre-implementation draft | Current live evidence |
|---|---|---|
| Skeleton A contribution enters substrate | NOT ESTABLISHED | **ESTABLISHED**: `contribution_accepted` events with `applied=true`, `ledger_id`, `source_id=utdmod:skeleton_<uuid>`, kinds `ENGAGEMENT_ACTIVE`/`THREAT_DETECTED`/`TARGET_INFORMATION`/`ENGAGEMENT_RELEASED` (E5/E6 telemetry) |
| Published/propagated ledger visible to receiver | No pathway | **ESTABLISHED in E5 same chunk and E6 cross-chunk hop=1** (`results/sessions/E6_full_r2_console.log` ledger dumps include `originChunk != chunk`, `hop=1` entries with contributor UUIDs; E6 receiver decisions observe IDs not explained by local accepted IDs) |
| Receiver observes contribution and policy decision records it | N/A | **ESTABLISHED**: 223/223 E5 coordinated decisions and 372/372 E6 coordinated decisions had `observed_contribution_ids` non-empty |
| Deterministic coordination evaluates published state only and changes action | N/A | **ESTABLISHED**: documented code path + telemetry shows `requested_action=APPROACH` → `effective_action=RETREAT`, `coordination_applied=true`, `coordination_reason=SALIENCE_ABOVE_THRESHOLD` |
| Action execution follows coordinated decision | N/A | **ESTABLISHED in telemetry**: 222/223 E5 and 371/372 E6 coordinated decisions followed by matching action execution reported applied; one unapplied execution each in those sessions |
| Decay/expiry removes coordination | N/A | **ESTABLISHED**: E5 after killing B, remaining A transitions to `BELOW_THRESHOLD`; E6 after killing B, A in chunk 1,0 transitions to `BELOW_THRESHOLD` after TTL |
| Reverse direction | N/A | **ESTABLISHED**: both contributor UUIDs coordinated in E5 and E6; E6 spatial reversal swapped tagged skeletons between chunks and coordination followed them in reversed chunks |
| Controls rule out trivial confounds | N/A | **PARTIAL/STRONG**: coordination-off and contribution-off controls show zero coordination; propagation-off control shows zero separated coordination but immediate same-chunk coordination on merge. Still only one world/seed and deterministic layer |

## 3. Directionality and provenance

- Each contribution carries contributor UUID/type, category, chunk, magnitude, expiry tick, source ID, and ledger ID.
- Cardinal neighbor propagation records `origin` ID, `originChunk`, receiving `chunk`, hop count, decayed magnitude, and propagated tick; observed in E6 positive both directions across `0,0` and `1,0`.
- Coordination layer evaluates only published ledger/substrate data and explicitly excludes the evaluating entity from ledger salience; `observed_contribution_ids` and salience are recorded per decision.
- Per E6 negative control, when propagation is disabled, separated chunks have only local `hop=0` entries and no coordinated decisions; merging B into chunk `0,0` restores coordination without propagation. This isolates the spatial/propagation dependency.

## 4. Honest limits on causal claim

- The causal pathway is real and live-recorded, but the response is implemented by an inspectable deterministic coordination layer (thresholded retreat override), not by learned policy weights alone. The learned policy would otherwise request `APPROACH`; the override metadata makes the distinction explicit.
- Skeleton action execution evidence is command-application evidence from the mod's executor; frozen skeletons (`slowness 255`, and in some sessions `movement_speed 0.0`) do not necessarily move visibly even when execution is reported applied.
- Earlier failed attempts and setup problems are documented in `PHASE8_FAILURE_REGISTER.md`; they are not counted as successes.
