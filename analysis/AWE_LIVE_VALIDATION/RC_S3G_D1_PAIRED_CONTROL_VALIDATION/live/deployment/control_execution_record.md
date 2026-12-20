# CONTROL EXECUTION RECORD — S3-G D1 Paired-Control Validation (offline reconciliation)

All facts below were verified directly from runtime artifacts during offline reconciliation on 2026-12-20 (~06:00 local). Originals were not modified; archived items are byte copies.

## Session identity (verified)

- Session: `cmt-1797733866768` — `session.json`: `{"sessionId":"cmt-1797733866768","experimentId":"UTD_CAUSAL_ATTRIBUTION_002","startedAt":"2026-12-20T02:31:06.776Z","interrupted":false}` (02:31:06Z = 05:31:06 local, consistent with the ~05:31 server restart).
- World (verified from `runtime/server/server.properties`): `level-name=world_rc_s3g_d1_corrected_20261219_r2`, `level-seed=20261205`.
- Server restart ~05:30:45–05:31:06 (server log first line `[05:30:45] Loading Minecraft…`; `server.properties`/`ops.json`/`usercache.json` mtimes 05:31:0x; new semantic/experiment log dirs stamped 05:31:06/05:31:27).
- Client restart `[05:31:53] Loading Minecraft…`; client stop `[05:57:00] Stopping!`.
- **Halt status at reconciliation time: only partially effected.** The client stopped at 05:57:00, but server-side activity continued afterwards: server log entries run to at least `[05:59:59]`, and the causal session file continued growing during reconciliation (intra-run snapshots: 21,506 records at ~05:57 → 23,033 at ~05:59 → 23,284 at the 06:00:30 capture). The archived copies below are therefore a capture-time snapshot, not a confirmed-final state.

## Control-session mutation statistics (verified at capture time 2026-12-20 06:00:30)

Archive copy: `live/telemetry/cmt-1797733866768/mutations.jsonl` (SHA-256 `aee210a72622e64d0b3dff70ae46ea8b3919e223f653bb659c15778f83b5635b`; session.json copy hash `f4a81b472851d6ac4657b61de4d64e61c376669e78cbca74d1a9dae12e89156b`).

- Records: 23,284 = 545 `causal_mutation` + 22,739 `policy_evaluation`.
- Causal categories: `ORE_PLACEMENT` 510, `FRONTIER_MARKER` 35.
- `GROUND_RESTORATION`: **0**. `ROAD_WEAR`: **0**. Events at `(-12,66,-28)`: **0**. Events at the 18 structure coordinates: **0**.
- Tick range: `48005..82820` (session continues the same world's gametime lineage as the corrected run).
- Because the runtime file kept growing, these counts are labeled capture-time; earlier reads of the same file (21,506 and 23,033 records) are recorded here as growth evidence, not as competing statistics.

## Probe evidence (verified from the archived client log copy)

- Client log copy: `live/logs/control_client_latest.log` (SHA-256 `111f4ad5f071c9029942ef979e61544de14d252f9366245e2ba1eabc7bba5368`; covers client restart 05:31:53 through stop 05:57:00).
- The log contains read-only `utdserver chunkinfo`/region probes sweeping many chunks around spawn (observed at 05:36:56–05:36:57 across x,z ∈ {-2..2}, continuing through 05:43:31), plus repeated probes of the target chunk `(-1,-2)` (05:40:12, 05:42:00, 05:43:06) and of chunk `0,0` (05:39:54–05:42:37). This demonstrates that a target-site search occurred; it does not by itself establish any eligibility or restoration outcome.
- **One block placement succeeded**: `[05:42:15] … [Rcon: Changed the block at 5, 66, 5]`. Any claim that block placement was prevented by world-generation restrictions is therefore contradicted for at least this placement; no `setblock` failure/denial messages exist anywhere in the archived client log.
- The log contains **no** block-state probes of the evidence column `(-12,66,-28)`, no ledger (`UTD-CHUNK-SPATIAL`) output lines, and no surface-recovery or `CAUSAL-CHAIN` attempt traces.
- Server log copy: `live/logs/control_server_latest.log` (SHA-256 `7399baf30a2118a1661daa6f23953ed9005feb3a9768675689d26ad185830e2e`; spans 05:30:45 through at least 05:59:59). It contains ore-deposit activity (e.g. `[UTD ORE DEPOSIT] tick=82220 chunk=0,-5 …`) and periodic field dumps; it contains **no** `GROUND_RESTORATION`, no `regenerateSurfaceRecovery`/surface-recovery attempt lines, and no durable-wear ledger snapshots.

## Control verdicts (evidence-grounded)

- `CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.` Zero GROUND_RESTORATION events and zero ROAD_WEAR events exist in the control session; no eligible actuator restoration attempt, gate rejection, at-attempt claim-state snapshot, or target block-state observation was recorded anywhere. Blocking behaviour is therefore not demonstrated and not denied.
- `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.` The chunk probes demonstrate a target search; zero GROUND_RESTORATION events mean no successful restoration can be established. The previously stated "world-generation restrictions" rationale is removed as unsupported: one block placement demonstrably succeeded, and no placement-failure evidence exists. What remains unknown is whether any probed column satisfied the actuator's combined eligibility conditions (`intent == RECOVER || successionPotential > 0.42`, `recoveryState >= 0.5`, coarse-dirt surface at `chunkStart+4/+4`, unclaimed cell) — no record of those conditions exists for any probed site.

## Execution deviations from the approved design (documented; no retrospective approval implied)

1. **World reuse:** the approved fresh world `world_rc_s3g_d1_paired_control_validation` was not created; the execution ran on the existing corrected-run world `world_rc_s3g_d1_corrected_20261219_r2` (verified `level-name`).
2. **No per-control telemetry session archive was created during execution**; the single session `cmt-1797733866768` spans the whole execution. Session copies were archived only now, during offline reconciliation.
3. **The paired-control reports and manifest were not updated after live execution** (all pre-execution timestamps 05:18–05:26); this record and the report addenda remedy that.
4. **Halt only partially effected at reconciliation time:** client stopped 05:57:00, server-side log/telemetry activity continued past 06:00. Owner action is required to confirm/complete the server stop; this offline repair performed no runtime interaction.

## Evidence availability register

- Available and archived here: session `mutations.jsonl` + `session.json` copies (capture-time), client and server `latest.log` copies (capture-time), this record.
- Available externally, not copied (size): `runtime/server/utd_logs/semantic_telemetry/2026-12-20T05-31-27/` (436 MB) and `runtime/server/logs/utd_experiments/2026-12-20T05-31-06/` (314 MB).
- Unavailable (never produced; not reconstructed): per-control transcripts, at-attempt durable-wear claim snapshots (including any measurement of the previously cited `635.996` value — that number appears in no runtime artifact of this execution), evidence-column block-state probes, eligibility-state records (`recoveryState`, interpretation intent) at probe sites, and any surface-recovery attempt trace.

- Continued-growth observation (post-capture): at 06:06:13 local the runtime originals were still growing server-side (`mutations.jsonl` at 26,820 records / 11,846,623 bytes; server `latest.log` at 06:06:13). The archived copies therefore remain capture-time snapshots (06:00:30) of an unconfirmed-final session. The client log has been static since its 05:57:00 stop. Completing the server stop requires owner action; this offline reconciliation performed no runtime interaction.


## Final Shutdown Record (owner-authorized; per gameplay_protocol.md dedicated-server procedure)

- **Procedure executed (06:15–06:16 local):** RCON (`runtime/rcon.py`) — pre-stop `list` returned `0 of a max of 20 players online`; `save-all flush` returned `Saving the game … Saved the game`; `stop` returned `Stopping the server`.
- **Final shutdown time: 2026-12-20 06:16:43 local** — server log records `ThreadedAnvilChunkStorage … All chunks are saved` (overworld), `All chunks are saved` (`DIM-1`, `DIM1`), `ThreadedAnvilChunkStorage: All dimensions are saved`, and `Thread RCON Listener stopped`, all timestamped `[06:16:43]`.
- **Process exit verified:** no `FabricServerLauncher` process remains (`pgrep` clean after the stop).
- **Telemetry quiescence verified:** session `mutations.jsonl` final state — SHA-256 `4e56f4cf363ad02af161ef04f8af0c6e25cd5e0a67beec414bec4442c492ffcc`, 32,704 records, 14,449,298 bytes — unchanged (identical hash, size and mtime) across a 45-second post-stop observation window; server `latest.log` likewise static (1,929,536 bytes). `session.json` still reads `"interrupted":false`.
- **Archived capture-time copies remain unchanged:** `sha256sum -c deployment/archive.sha256` returns 11/11 OK after shutdown; the `live/` copies deliberately remain the 06:00:30 capture-time snapshots (their hashes are unchanged); the final runtime-session hash above is recorded here so the snapshot-to-final relationship is explicit (final file contains additional post-capture ore/frontier/policy records appended between 06:00:30 and shutdown; category conclusions are unaffected — `GROUND_RESTORATION` remains 0 session-wide).
- **No restart, no client relaunch, no control resumption, and no further live execution occurred or is authorized.**
