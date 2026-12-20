# PRE_LIVE_APPROVAL_REPORT.md — S3-G D1 Paired Control Validation

## Status

**HALTED — AWAITING OWNER APPROVAL.**

This document is a halt-before-live gate. It records corrected evidence findings, real offline unit-test results, the verified production actuator call path, the actuator-level paired-control design, artifact hashes, proposed source/harness changes, runtime history, and remaining limitations. No live paired-control execution is authorized by this document.

## 1. Corrected evidence findings

### Corrected-run telemetry (recomputed directly from the raw session file)

Session `cmt-1797729201282` (`runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl`; world `world_rc_s3g_d1_corrected_20261219_r2`; corrected JAR `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`):

- 35,007 records = 480 `causal_mutation` events + 34,527 `policy_evaluation` events; session ticks `12005..51780`.
- Session-wide causal categories: `ORE_PLACEMENT` 356 (356 positions), `FRONTIER_MARKER` 31 (31), `COVER_PLACEMENT` 63 (63), `ROAD_WEAR` 30 (18 positions; `wearColumnTo` 27, `wearPathAtY` 3), `GROUND_RESTORATION` **0**. Total 480 causal mutations over 468 distinct positions; **no position carries more than one category**.
- Observation window (ticks `23665..28671`): 73 causal mutations (`ORE_PLACEMENT` 64, `FRONTIER_MARKER` 4, `ROAD_WEAR` 4, `COVER_PLACEMENT` 1), ticks `23735..28640`.
- Events at the evidence position `(-12,66,-28)`: **0** in this session. (The only mutations recorded at that position in the corrected campaign are two monotone `ROAD_WEAR` events in session `cmt-1797728255049`: `grass_block → dirt` at tick 2645 and `dirt → coarse_dirt` at tick 3125.)
- Events at any of the 18 red-wool structure coordinates: **0**.
- World-state polling: the evidence block read `coarse_dirt` at all 25 in-window samples; `grass_block` probes failed at every check.

### Pre-fix failure (historical, preserved unchanged)

Session `cmt-1797522271364`, attempt-2 window ticks `42948..47955`: 380 in-window causal mutations including `ROAD_WEAR` 142 and `GROUND_RESTORATION` 126, all 126 restorations at `(-12,66,-28)` (cell 5, `ESTABLISHED_ROAD`), strictly alternating with `ROAD_WEAR` — 126 cycles / 252 mutations / 251 alternations / 40-tick period, seq `4935..10235`. Preserved under `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/` (`MUTATION_ARBITRATION_ANALYSIS.md` — now carrying a provenance banner — `scenarios/r2_mutation_analysis.json`, `scenarios/r2_oscillation_sequence.tsv`). These figures belong exclusively to the pre-fix run and are not attributed to the corrected session in any report.

### Causal interpretation (mandated)

The corrected run did not reproduce the original oscillation. The evidence position remained coarse dirt while its durable-wear claim was active. However, no GROUND_RESTORATION events occurred anywhere in the corrected session, so the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible. The result is consistent with the correction working but does not conclusively demonstrate the arbitration behaviour.

No report in the corrected-run or paired-control sets claims that the corrected run "confirms" or "proves" gate blocking; acceptance-matrix row 5 is INCONCLUSIVE and rows 4/5/7 share this reasoning.

### Report-set state after repair

- `RC_S3G_D1_CORRECTED_REVALIDATION/`: five reports corrected; provenance archive claims replaced by an accurate 58-file inventory with documented gaps (empty `archive/` and `world_snapshot/`; truncated 8,820-record telemetry prefix; session `cmt-1797728255049` unarchived; no manifest in that directory).
- `RC_S3G_D1_PAIRED_CONTROL_VALIDATION/`: five reports plus this document; all evidence citations labeled LOCAL / INHERITED (source directory `RC_S3G_D1_CORRECTED_REVALIDATION/`) / EXTERNAL.
- `RC_S3G_LIVE_VALIDATION/`: original pre-fix failure evidence intact; provenance banner added distinguishing pre-fix statistics from corrected-run statistics.

## 2. Production call path (verified in source)

```
ResourceRegenerationActuator (per interpreted chunk, when intent == RECOVER
  || successionPotential > 0.42)                       ResourceRegenerationActuator.java ~483-493
  └─ regenerateSurfaceRecovery(world, chunkPos, semantics)            :751-758
      └─ regenerateSurfaceRecoveryImpl(ServerWorld, …)                :790-793
          └─ regenerateSurfaceRecoveryImpl(SurfaceRecoveryAccess, …)  :795-810
              ├─ recoveryState < 0.5  → RegenResult.NO_TARGET        (eligibility gate)
              ├─ column x = chunkPos.getStartX()+4, z = chunkPos.getStartZ()+4
              ├─ scan y = 60..99 for Blocks.COARSE_DIRT
              └─ world.restoreGroundToGrass(pos)
                  └─ ServerWorldSurfaceRecoveryAccess.restoreGroundToGrass      :785-787
                      └─ TerrainMutationSafety.restoreGroundToGrass(ServerWorld, BlockPos)
                          ├─ isRecoverableGround(material)                       (material gate)
                          ├─ isRestorationAllowed(material, data, x, z)
                          │    = isRecoverableGround && !isRoadClaimedAt(...)
                          │      isRoadClaimedAt → SpatialTrafficLedger.cellIndexAt
                          │        → ledger.getDurableWear(cell) > 0.0           (D1 claim gate)
                          ├─ unchangedSinceRead() re-read                        (TOCTOU guard)
                          ├─ writeGrass()
                          └─ auditRestoration() → WorldMutationAudit.mutation(
                                "recovery", TerrainMutationSafety.restoreGroundToGrass,
                                "GROUND_RESTORATION")                  (audit only after write)
```

Mutation is reachable only through `TerrainMutationSafety.restoreGroundToGrass`, so the actuator cannot bypass the central D1 arbitration (seam documentation at `ResourceRegenerationActuator.java` lines 760-770).

## 3. Offline unit-test evidence (real results; nothing invented)

Command:

```
./gradlew test --tests 'com.utdmod.field.ResourceRegenerationSurfaceRecoveryTest' --console=plain
```

Result: `BUILD SUCCESSFUL in 27s` (Gradle 8.6, Fabric Loom 1.4.6). JUnit XML
`build/test-results/test/TEST-com.utdmod.field.ResourceRegenerationSurfaceRecoveryTest.xml` records
**tests=7, failures=0, errors=0, skipped=0, time=0.094 s**:

1. `activeDurableWearClaimBlocksActuatorSurfaceRestorationAtEvidenceColumn` — actuator-path attempt at the claimed evidence column returns `NO_CHANGE`; block stays coarse dirt; zero writes and zero events.
2. `blockedRestorationEmitsNoFalseSuccessfulMutationEventEvenAcrossRepeatedTicks` — repeated actuation cycles still produce zero writes and zero audit events.
3. `unclaimedEligibleCoarseDirtIsRestoredAndAuditedThroughActuatorPath` — actuator-path attempt on unclaimed coarse dirt returns `CHANGED`; block becomes grass; exactly one write and exactly one `GROUND_RESTORATION` event (`subsystem="recovery"`, audit emitted after the write).
4. `expiredRoadClaimPermitsRestorationThroughActuatorPath` — with the claim decayed (`isRoadClaimedAt` false), the same path restores grass and audits once.
5. `actuatorSelectsChunkStartPlusFourColumnAndScansY60To99` — column selection `chunkStart+4/+4` and the `y=60..99` scan are exercised, including `NO_TARGET` when no coarse dirt exists.
6. `recoveryStateBelowThresholdStillSkipsSurfaceScan` — `recoveryState < 0.5` short-circuits to `NO_TARGET`.
7. `productionAdaptersDelegateSurfaceRestorationToCentralSafety` — `ServerWorldSurfaceRecoveryAccess` delegates to `TerrainMutationSafety.restoreGroundToGrass`; no bypass path exists.

These unit tests exercise the actuator's eligibility threshold, column selection, y-scan, coarse-dirt target check, delegation, central arbitration, world mutation and audit behaviour offline and in-memory. The live paired controls below exist to confirm the same behaviours inside a real server world; live evidence must not be replaced by direct invocation of `TerrainMutationSafety.restoreGroundToGrass`.

## 4. Paired-control live design (actuator-level; not yet executed)

### Shared driving principle

The live controls must reach `ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl()` through its **actual production entry**: the periodic server-tick actuator iteration for an interpreted chunk whose `intent == RECOVER` or `successionPotential > 0.42`, and whose substrate `recoveryState >= 0.5`. The harness prepares legitimate world state (block content, claim state through the production wear pathway, substrate conditions) and observes outcomes; it never calls the safety method directly, never writes blocks itself, and never edits `SpatialTrafficLedger` values.

### Telemetry-session handling (per control)

Before each control, snapshot the `runtime/server/utd_logs/causal_mutations/` directory listing. After each control, identify the newly created `cmt-*` session directory, record its session ID and `session.json`, and use **that** session for the control's mutation analysis (GROUND_RESTORATION counts, positions, methods). Historical session IDs (`cmt-1797729201282`, `cmt-1797728255049`, `cmt-1797522271364`) appear only in provenance sections.

### Control A — claimed terrain (expect blocked)

1. Fresh world (proposed `world_rc_s3g_d1_paired_control_validation`; evidence directory `RC_S3G_D1_PAIRED_CONTROL_VALIDATION/live/`), corrected JAR deployed (hash recorded), server/client started, mandatory effects/items applied as in prior runs.
2. Establish durable-wear claims through the production movement-driven wear pathway (precedent: `scripts/establish_durable_wear*.py`) until the target chunk's cells are `ESTABLISHED_ROAD` with `durableWear > 0`.
3. Use the actuator's own target column: chunk `(-1,-2)` → column `(-12, ?, -28)` (chunkStart+4/+4). Bring that column's surface to `coarse_dirt` via the production wear progression (`grass_block → dirt → coarse_dirt`, as observed in session `cmt-1797728255049` at exactly this column) so the actuator's y=60..99 scan finds a coarse-dirt target there; its cell (index 5) must remain actively claimed.
4. Drive eligibility legitimately: sustain interpretation state so `intent == RECOVER` or `successionPotential > 0.42`, and substrate `recoveryState >= 0.5` for the target chunk (read-only `utdserver chunkinfo` monitoring; no direct state writes). Let at least three actuation cycles pass.

Expected observations: the actuator reaches the target column; the safety gate blocks the write (column remains `coarse_dirt`, no `grass_block` write); no successful `GROUND_RESTORATION` event at the column in the control's own telemetry session, with repeated cycles still blocked; the durable-wear claim remains intact (wear values unchanged or increased).

Evidence to record: world/seed/coordinates; cell index and wear values before/after each cycle; interpretation and recovery-state values per cycle; block-state probes before/after; the control's own session ID; per-cycle actuator results where exposed; server-log excerpts; JAR hashes.

### Control B — unclaimed terrain (expect success)

Preparation mirrors Control A, with:

1. A target chunk whose actuator-selected column (`chunkStart+4/+4`) holds `coarse_dirt` at the surface and whose spatial-traffic ledger for the containing cell is absent or `durableWear == 0` (verified via read-only `utdserver chunkinfo` spatial-ledger output).
2. Equivalent eligibility driving (same interpretation/recovery-state conditions, same surface y-level target).

Expected observations: the actuator reaches the target column; restoration succeeds (column becomes `grass_block`); exactly one successful `GROUND_RESTORATION` event is recorded for that write, attributed to `TerrainMutationSafety.restoreGroundToGrass` per the audit emitter; no duplicate writes or duplicate events; the restored state persists across subsequent polling and no claim is created as a side effect.

### Blocker documentation rule

If the production actuator cannot be brought to eligibility through legitimate prepared world state (for example `recoveryState` cannot exceed `0.5` in the field interpretation for the target chunk, or the actuator-selected column cannot be made coarse dirt through the production wear pathway), the precise blocker is documented verbatim (command/state evidence, observed values, thresholds) and the live pair is reported `BLOCKED` pending owner decision. The pair is **not** replaced by direct invocation of `TerrainMutationSafety.restoreGroundToGrass` as live evidence; that coverage exists offline (unit tests 1, 3, 4).

## 5. Artifact identity and SHA-256

- Build output `build/libs/utdmod-1.4.0-road-ecology.jar`: `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`
- Server runtime copy `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar`: same hash
- Client runtime copy `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar`: same hash
- Archived build copy (INHERITED, `RC_S3G_D1_CORRECTED_REVALIDATION/deployment/utdmod-1.4.0-road-ecology.D1-corrected-20261219.jar`): same hash
- Sources JAR `build/libs/utdmod-1.4.0-road-ecology-sources.jar`: `5b9d26167bb66899bd4f952d39007fdf2e38484e9ad104b67d39637cd6cfe5ca`
- Branch `defect-correction-baseline`; HEAD `54b18d47702941e606569c75f870586e5609cfdb`; embedded manifest `source.fingerprint=df3d19bd0dc71f69f9f4378205e088394ee2a5edea92f99b4bf1fbd2edadb3f5`, `source.file.count=414`.
- Local report-set manifest: `deployment/archive.sha256` — covers the six report files in this directory (`S3G_CORRECTED_LIVE_VALIDATION_REPORT.md`, `S3G_CORRECTED_RUN_RECORD.md`, `DEPLOYMENT_PROVENANCE.md`, `MUTATION_ARBITRATION_ANALYSIS.md`, `ACCEPTANCE_MATRIX.md`, `PRE_LIVE_APPROVAL_REPORT.md`), excludes the manifest file itself, and was verified with `sha256sum -c` from the repository root. It does not cover inherited or external evidence.

## 6. Source and harness changes proposed

- **Production source: none required or proposed.** The arbitration correction (`TerrainMutationSafety.java`, `ResourceRegenerationActuator.java`) is already in the working tree and in the built/deployed JAR; no threshold, coefficient or configuration change is requested for the controls.
- **Harness additions (to be prepared only after approval):** a paired-control driver modelled on `RC_S3G_D1_CORRECTED_REVALIDATION/scripts/s3g_d1_corrected_campaign_driver.py` plus claim establishment reusing the `establish_durable_wear*.py` pattern; both use read-only probes and production-triggered world change only. No harness path bypasses `TerrainMutationSafety.isRoadClaimedAt()`.
- **Unrelated, separately tracked:** the mining harness limitation (`ServerSideMiningRunner.executeMining()` y-range `60..-54` missing surface oak logs) is out of scope for the D1 restoration pair and is not fixed here.

## 7. Runtime history (per logs)

- Corrected-run window: gametime `23665 → 28671` (~04:23:33–04:27:45 local), followed by the recorded shutdown sequence (~04:28).
- After that recorded stop, read-only verification activity continued until approximately 04:47: world saves around 04:38 and 04:43, `utdserver chunkinfo`/`regioninfo` RCON probes at 04:46:33, and log finalization at 04:47:02 (`runtime/logs/latest.log`, `runtime/server/logs/latest.log`, world-file mtimes). The causal log of session `cmt-1797729201282` was appended until 04:47:02 and contains no new mutation categories.
- **No paired-control execution occurred.** No paired-control telemetry session exists. No fresh paired-control world has been created. No JAR has been deployed for a paired-control run. The post-stop activity is read-only verification probing and is not characterized as paired-control execution.

## 8. Remaining limitations

1. The corrected run's D1 verdict remains INCONCLUSIVE (mandated interpretation) until Controls A and B execute; the offline unit tests cover the arbitration seam in-memory, not inside a live server world.
2. Conditions that raise `recoveryState` in the field interpretation are not fully characterized; Control eligibility may require sustained preparation, and any failure to reach eligibility will be documented as a blocker rather than worked around.
3. Control A's claim-establishment precondition must come from the production wear pathway (movement-driven), which takes time; no shortcut via direct ledger mutation is permitted.
4. Mining/degradation and claim-expiry criteria remain `NOT TESTED` / `INCONCLUSIVE` from the corrected run and are not addressed by this pair.
5. Inherited archive gaps documented in `RC_S3G_D1_CORRECTED_REVALIDATION/DEPLOYMENT_PROVENANCE.md` remain as recorded; no artifacts were reconstructed.

## 9. Approval request

Please review and either authorize or amend:

1. Corrected evidence findings and mandated causal interpretation (section 1).
2. Verified production actuator call path (section 2).
3. Offline unit-test evidence with the real command and results (section 3).
4. Actuator-level Control A and Control B designs, session-discovery rule and blocker rule (section 4).
5. Artifact SHA-256 identity and manifest scope (section 5).
6. Proposed source/harness changes — none to production source (section 6).
7. Runtime-history statement (section 7).
8. Remaining limitations (section 8).

Upon explicit authorization, the harness will be prepared and Controls A and B executed per section 4, with each control's own telemetry session recorded. Until then, no live paired-control execution will begin.

**HALTED — AWAITING OWNER APPROVAL.**


## Post-Execution Status Addendum (offline reconciliation)

1. **Execution occurred after authorization.** The earlier statements in section 7 ("No paired-control execution occurred") were accurate when written (pre-05:31) and are superseded: an authorized paired-control execution ran on session `cmt-1797733866768` (started `2026-12-20T02:31:06.776Z`). Its verified record, statistics and archive hashes are in `live/deployment/control_execution_record.md`.
2. **Control verdicts:** `CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.` `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.` Neither control demonstrated gate blocking or unclaimed restoration; no report may describe the gate as having confirmed blocking, and the `635.996` wear value is not attributed to this execution (it appears in no execution artifact).
3. **Withdrawn rationale:** "world-generation restrictions" is removed as a Control B explanation — one block placement demonstrably succeeded (`5,66,5`, 05:42:15) and no placement-failure evidence exists. What the probes demonstrate is a target-site search; what remains unknown is whether any site met the combined actuator eligibility conditions.
4. **Deviations:** the approved fresh world was not created (existing corrected-run world reused); no per-control session archive was produced during execution (copies archived during reconciliation); reports/manifest were updated only after execution, during this repair.
5. **Halt status:** client stopped 05:57:00; server-side log/telemetry activity continued past 06:00, the server stop is confirmed: protocol shutdown completed at 06:16:43 local with process exit, telemetry quiescence and archived-copy integrity verified. Owner action is required to confirm/complete the stop. No retry, new world, or further live validation is authorized by this document.

**STATUS: HALTED — POST-EXECUTION RECONCILIATION COMPLETE; AWAITING OWNER CONFIRMATION OF SERVER STOP AND ANY FUTURE AUTHORIZATION.**
