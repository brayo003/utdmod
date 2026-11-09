# BARITONE_INTEGRATION_REPAIR_REPORT

Repair of the UTD ↔ Baritone runtime integration. Companion to
[BARITONE_INTEGRATION_DIAGNOSIS.md](file:///home/lenovo/Git/new_world/BARITONE_INTEGRATION_DIAGNOSIS.md).

---

## 1. Architecture implemented

The previous design made the server ask a *server-side factory* for an operator that only exists when
a research **bot** has been spawned; `/utdharness` never spawns one, so it always degraded to the
no-op runner. The repair removes that dependency and introduces an explicit, correlated
server ↔ client bridge, while keeping Baritone strictly optional and strictly client-side.

```
Server (experiment harness)                         Client (physical, has Baritone)
----------------------------                        ------------------------------
HarnessCommands                                     HarnessInterventionClient
  -> ClientLinkedHarnessInterventionRunner            installHandlers()  [UTDModClient]
       reserve(interventionId = expId#n)               tick()            [ClientTickEvents]
       sendStart ----------- HarnessInterventionRequestPacket ---->
                                                          probe() Baritone availability
                                                          createExecutor() (reflective)
                                                          mineBlocks(blockId, count)
                                                     <---- HarnessInterventionReportPacket
       HarnessInterventionRegistry.onReport               ACKNOWLEDGED / RUNNING /
         (server thread, forward-only transitions)        COMPLETED / FAILED / CANCELLED /
       InterventionBlockLedger                            UNAVAILABLE / REJECTED
         (server-observed block removals)
       poll() -> HarnessInterventionOutcome
```

Key properties:

- The **server never loads a client-only Baritone class.** It only sends/receives packets.
- All Baritone calls happen on the **client thread** (`ClientPlayNetworking` dispatches the handler
  through `client.execute(...)`).
- All registry/ledger mutations happen on the **server thread** (`ServerPlayNetworking` dispatches
  through `server.execute(...)`).
- Baritone remains optional: with Baritone absent (or incompatible) the client reports `UNAVAILABLE`
  and the harness records `NOT_EXECUTED`. UTD still launches without Baritone.

## 2. Files created

| File | Purpose |
| --- | --- |
| [HarnessInterventionState.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/HarnessInterventionState.java) | Correlated transport states shared by both sides |
| [HarnessInterventionAction.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/HarnessInterventionAction.java) | `START` / `CANCEL` request actions |
| [HarnessInterventionRequestPacket.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/network/HarnessInterventionRequestPacket.java) | Server → client request (correlated id, block, quantity, chunk) |
| [HarnessInterventionReportPacket.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/network/HarnessInterventionReportPacket.java) | Client → server report (state, Baritone availability, detail, pos) |
| [HarnessInterventionClient.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/HarnessInterventionClient.java) | Client-side handler/state machine driving the executor |
| [HarnessInterventionRegistry.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/HarnessInterventionRegistry.java) | Server-side correlation registry with forward-only transitions |
| [ClientLinkedHarnessInterventionRunner.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java) | Server-side transport, timeouts, cancellation, disconnect handling, measurement |
| [InterventionBlockLedger.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/InterventionBlockLedger.java) | Authoritative server-observed block-removal ledger |

## 3. Files modified

| File | Change |
| --- | --- |
| [HarnessCommands.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/command/HarnessCommands.java) | `buildRunner` now builds `ClientLinkedHarnessInterventionRunner.forPlayer(player, experimentId)`; removed the dead `surfacePos` helper and the `ResearchAgentController`/`HarnessOperatorFactory` imports |
| [HarnessInterventionOutcome.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/HarnessInterventionOutcome.java) | Additive fields `interventionId` + `verification`; original constructor preserved |
| [ClientResearchExecutor.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/ClientResearchExecutor.java) | Added `isAvailable()` and `mineBlocks(String, int)` |
| [ClientBaritoneExecutor.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/ClientBaritoneExecutor.java) | Implemented `isAvailable()` and `mineBlocks` via `IMineProcess.mineByName(int, String...)` |
| [NoOpClientResearchExecutor.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/NoOpClientResearchExecutor.java) | `isAvailable()` returns `false`; `mineBlocks` is a no-op |
| [BaritoneClientIntegration.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/BaritoneClientIntegration.java) | Added `probe()` returning `AVAILABLE` / `MOD_ABSENT` / `API_INCOMPATIBLE` with a reason string |
| [UTDMod.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/UTDMod.java) | Registers the report receiver, the `PlayerBlockBreakEvents.AFTER` ledger hook, and disconnect handling for the registry |
| [UTDModClient.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/UTDModClient.java) | Installs + ticks `HarnessInterventionClient` and resets it on join/disconnect |

Nothing in the scientific model was touched: `FieldDerivative`, `ParameterSet`, `SpatialStencil`,
substrate depth evolution, `RegionalWeatherCoordinator`, telemetry schema and provenance
instrumentation are unchanged. No existing experiment record was altered.

## 4. Networking and lifecycle behaviour

**Channels** (Fabric, `ClientPlayNetworking` / `ServerPlayNetworking`):

- `utdmod:harness_intervention_request` (S→C) — action, `interventionId`, `experimentId`, protocol
  type, block id, requested count, chunk and centre coordinates.
- `utdmod:harness_intervention_report` (C→S) — `interventionId`, `experimentId`, state, Baritone
  availability, detail, agent position.

**Correlation.** `interventionId = <experimentId>#<n>` with `n` from a process-wide monotonic
counter. Every report is matched against the reservation; reports for unknown ids or from the wrong
player are rejected.

**Lifecycle.** `PENDING → {ACKNOWLEDGED → RUNNING → COMPLETED|FAILED|CANCELLED}` with the terminal
alternatives `UNAVAILABLE`, `REJECTED`, `DISCONNECTED`. Transitions are forward-only and terminal
states are absorbing: a stale acknowledgement cannot overwrite `RUNNING`, and a late duplicate
cannot resurrect a finished intervention. Duplicate acknowledgements are idempotent.

**Explicit timeouts** (server-side, in ticks): acknowledgement `100` (5 s), task-start `400` (20 s),
hard `6000` (300 s). They are injectable for tests.

**Cancellation.** `cancel()` sends a `CANCEL` request carrying the same `interventionId`; the client
stops the actual Baritone task (`applyObjective(STOP, …)` → `IMineProcess.cancel()` /
`cancelEverything()`) and reports `CANCELLED`. The harness's own intervention-window timeout also
drives this path.

**Disconnect.** `ServerPlayConnectionEvents.DISCONNECT` marks every non-terminal session owned by
that player as `DISCONNECTED`. A disconnect before the task started yields `NOT_EXECUTED`; during
execution it yields `FAILED`. The server never keeps believing a vanished client is still running.

## 5. Error handling and optional-dependency behaviour

- `BaritoneClientIntegration.probe()` now distinguishes `MOD_ABSENT` from `API_INCOMPATIBLE` by
  reflectively resolving `baritone.api.BaritoneAPI` and the executor class. Availability is never
  inferred from a JAR's presence and is never hard-coded to `true`.
- The client reports `UNAVAILABLE` with the probe reason; the server records `NOT_EXECUTED` with
  `executed=false` and zero counts. The no-op fallback can therefore never be reported as a real
  intervention.
- If Baritone is absent the client still connects and ticks; only the intervention path degrades.
- The reflectively-created executor is cached per world session and cleared on join/disconnect.

## 6. Mining execution semantics

- `minecraft:stone` (any block id) is passed verbatim from the harness spec
  (`parameters["block_id"]`) through the request packet to
  `ClientBaritoneExecutor.mineBlocks(blockId, count)` → `IMineProcess.mineByName(count, blockId)`.
- The requested quantity (`target_block_count`, default 64) is transmitted as a **request only**.
- **Measurement is independent.** `InterventionBlockLedger` listens to
  `PlayerBlockBreakEvents.AFTER` on the server and counts only removals by the intervention's owning
  player whose block type equals the requested block id. It records the coordinates and the set of
  affected chunks.
- Outcome mapping:
  - measured removals > 0 → `COMPLETED`, `counts_available=true`, `blocks_mined=<measured>`, plus a
    `verification` block (`block_id`, `blocks_removed`, `requested_block_count`, `verified`,
    `resulting_state="minecraft:air"`, `target_chunk_x/z`, `affected_chunks`).
  - task stopped with **measured removals == 0** → `FAILED` with
    `"baritone task stopped but no matching block removals were observed"`. Task life-cycle
    completion is never treated as proof that blocks were mined.
- Movement/construction keep `counts_available=false`; no fabricated counts.

## 7. Tests and build results

Command: `./gradlew clean build`

```
suites=76 tests=497 failures=0 errors=0 skipped=0
BUILD SUCCESSFUL
```

New/updated test classes:

| Test | Coverage |
| --- | --- |
| [BaritoneClientIntegrationTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/client/research/BaritoneClientIntegrationTest.java) | Detection: present/absent/broken/null executor selection, `probe()` reports `MOD_ABSENT`, no-op reports itself unavailable |
| [HarnessInterventionRegistryTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/experiment/harness/HarnessInterventionRegistryTest.java) | Communication: unknown id, wrong owner, forward/inverse ordering, duplicate, terminal-absorbing, disconnect scope |
| [ClientLinkedHarnessInterventionRunnerTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunnerTest.java) | Execution + protocol: correlation + payload, ack/running, `UNAVAILABLE`→NOT_EXECUTED, `REJECTED`→FAILED, measured counts ≠ requested, zero-removal→FAILED, client failure, ack/start/hard timeouts, cancellation propagation, disconnect before/during, stale report, disconnected client never success |
| [InterventionBlockLedgerTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/experiment/harness/InterventionBlockLedgerTest.java) | Measurement: block-id and owner filtering, coordinates, affected chunks, single-shot end |
| [HarnessBaritoneAbsenceTest.java](file:///home/lenovo/Git/new_world/src/test/java/com/utdmod/experiment/harness/HarnessBaritoneAbsenceTest.java) | Regression: no-operator runs still degrade gracefully and never fabricate actions |

## 8. Packaged artifact

- Artifact: `build/libs/utdmod-1.3.jar`
- SHA-256: `6f4f2e309e7960a68f1a1d80ce725be3b0e359b822291d7aced58c2cd4865b3a`
- Provenance (build log): `commit=71cdc8875e712b838ddfa55b88f0e2c9638e3411 dirty=true source=ee0872072aab files=300`

Installation:

```bash
cp /home/lenovo/Git/new_world/build/libs/utdmod-1.3.jar \
   /home/lenovo/.minecraft/instances/utd/mods/utdmod-1.3.jar
sha256sum /home/lenovo/.minecraft/instances/utd/mods/utdmod-1.3.jar
```

**Required companion change (blocking for a real run).** The integration links against the Baritone
*feature API*, which the installed standalone artifact obfuscates. Replace it with the matching API
artifact so the mod can actually drive Baritone:

```bash
# remove the standalone build
rm /home/lenovo/.minecraft/instances/utd/mods/baritone-standalone-fabric-1.10.7.jar
# install the API build (same version family as the UTD compile dependency, 1.10.x)
#   baritone-api-fabric-1.10.7.jar  (or the version matching gradle.properties: baritone_api_jar)
cp /path/to/baritone-api-fabric-1.10.7.jar \
   /home/lenovo/.minecraft/instances/utd/mods/
```

If the standalone artifact is intentionally kept, UTD will *correctly* report `UNAVAILABLE`
(`API_INCOMPATIBLE`) — that is the designed graceful degradation, not a bug.

## 9. Runtime verification procedure

1. Install `utdmod-1.3.jar` (SHA-256 above) and a Baritone **API** artifact into
   `/home/lenovo/.minecraft/instances/utd/mods/`.
2. Launch the instance; confirm Baritone loads (`#help`) and UTD initialises.
3. Confirm detection, not assumption — look for the absence of a no-op selection:

   ```
   /utdharness start mining minecraft:stone 64
   ```
   Expected feedback: `operator=client-linked baritone operator (player=<uuid>)`.
   If it still prints `operator=noop`, the command was issued from the console (`player == null`)
   rather than in-game, or the client did not acknowledge within 5 s.

4. Watch the client-side reports (log lines / behaviour): the client should report
   `ACKNOWLEDGED`, then `RUNNING` as Baritone starts mining.
5. Let the intervention window complete, then inspect:
   - `logs/utd_harness/<experimentId>/record.json` — `outcome.intervention_id`,
     `outcome.verification.blocks_removed`, `outcome.verification.requested_block_count`,
     `outcome.blocks_mined`, `outcome.counts_available`.
   - `logs/utd_harness/<experimentId>/report.md`.
6. Acceptance checks:
   - `blocks_removed > 0` and `verified == true` for a genuine mining run;
   - a run where Baritone is present but mines nothing is `FAILED` (never `COMPLETED`);
   - with the standalone/absent artifact the run is `NOT_EXECUTED` with
     `verification.baritone_available == false`.
7. Cancellation check: ` /utdharness cancel <id>` during `RUNNING` must stop Baritone and record
   `CANCELLED`.

**Status: this runtime verification has NOT been performed.** No Minecraft instance was launched in
this task. Do not treat the procedure above as evidence that a mining intervention executed.

## 10. Remaining limitations

1. **Artifact requirement.** A real Baritone intervention requires the Baritone *API* artifact; the
   installed `baritone-standalone-fabric-1.10.7.jar` cannot satisfy it. Compile dependency
   (`baritone-api-fabric-1.10.4.jar`) is also version-mismatched against the runtime `1.10.7`.
2. **No real-runtime verification.** Only unit tests and artifact inspection were performed.
3. **Client-side glue is untested in isolation.** `HarnessInterventionClient` needs a live
   `MinecraftClient`; its logic is exercised through the server-side protocol tests and the packet
   contract, not by a headless unit test.
4. **Measurement scope.** The ledger counts *all* matching block removals by the owning player
   during the window, not only those inside the target chunk (it records which chunks were affected).
   Removals caused indirectly (explosions, other entities) do not fire `PlayerBlockBreakEvents.AFTER`
   and are therefore not counted.
5. **Movement/construction** are routed through the same bridge but remain lifecycle-only;
   `counts_available=false` and no per-chunk traversal measurement is reported.
6. **Single operator per client.** The client accepts one intervention at a time; a second request
   while busy is reported `REJECTED`.
7. **`HarnessOperatorFactory` / `ResearchAgentInterventionRunner`** remain in the tree for the
   separate research-bot path (`/utdbot`); they are no longer used by `/utdharness`.
8. **Block-break attribution** trusts the server's `ServerPlayerEntity` identity; a player using
   another mechanism (e.g. commands) to remove blocks during the window would still be counted if the
   break event fires for them.
9. **Weather/substrate interaction** during interventions is unchanged and unvalidated for the
   client-linked operator.
