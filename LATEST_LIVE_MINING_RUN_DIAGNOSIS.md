# Latest Live Mining Harness Run — Diagnosis

**Run:** `utd-1-mining` (protocol `MINING`, `mining:minecraft:stone:64`)
**Verdict:** `final=FAILED reason=intervention timed out`
**Scope:** Diagnosis only. No source, coefficient, or gameplay-equation changes were made.

This document reconstructs the `utd-1-mining` run from recorded evidence (harness artifacts and the
SKlauncher instance log), audits the responsible source, and separates confirmed findings from
unresolved questions.

---

## 1. Run identity and artifact paths

### 1.1 Environment
| Item | Value | Evidence |
|---|---|---|
| Minecraft | 1.20.4 | `latest.log` mod list |
| Fabric Loader | 0.18.1 | `latest.log` |
| Fabric API | 0.97.3+1.20.4 | `latest.log` |
| UTD | 1.3 | `mods/utdmod-1.3.jar` |
| Baritone | `baritone-api-fabric-1.10.7.jar` (4808368 bytes, Oct 31 04:36) | instance `mods/` |
| Instance | `/home/lenovo/.minecraft/instances/utd` | task statement |
| World seed | `6523143218906621209` | `report.md`, matched by provenance dir |

### 1.2 Artifact paths (all outside the git workspace; read-only)
- Harness run dir: `/home/lenovo/.minecraft/instances/utd/logs/utd_harness/utd-1-mining/`
  - `report.md` (131 lines) — human-readable summary
  - `record.json` (1 867 236 bytes, Oct 31 04:53) — full serialized run + analysis
- Instance log: `/home/lenovo/.minecraft/instances/utd/logs/latest.log`
- Provenance-matched telemetry dir: `/home/lenovo/.minecraft/instances/utd/logs/utd_experiments/2026-10-31T04-46-39/`
  - `experiment.jsonl` (14.8 MB), `perturbations.csv`, `summary.json`, `cover_sheet.txt`,
    `manifest.txt`, `build.txt`, `metadata.json`, `configuration.json`, `region_summary.csv`,
    `actuator_counts.csv`

### 1.3 Build/identity verification
- Report `provenance_id`:
  `artifact=file;jar=6f4f2e309e7960a68f1a1d80ce725be3b0e359b822291d7aced58c2cd4865b3a;complete=true;verified=true`
- `mods/utdmod-1.3.jar` SHA-256 is identical to that jar hash → **the run used the repaired build**
  (the one whose Baritone bridge and client-linked operator were introduced).
- Operator line (`latest.log:756`):
  `operator=client-linked baritone operator (player=2c15296c-98cc-331c-9e40-41125b877f66)`
  → the earlier `operator=noop` defect is **not** present in this run.
- `record.provenance_id` is `null` at the top level; provenance lives in `record.metadata` and is
  printed by `report.md`. `manifest.txt` reports `world_seed: -1` and `git_commit: unknown`
  (telemetry-dir metadata is incomplete — see §6). These are serialization/metadata gaps, not run-identity
  ambiguity; the harness record, world seed, and timestamp all agree.

### 1.4 Protocol and geometry (from `report.md`)
- Protocol id: `mining:minecraft:stone:64` (block `minecraft:stone`, requested count **64**)
- Target chunk `(1,1)`; observation ring `[(2,1),(0,1),(1,2),(1,0)]`; control `(5,1)`
- Start coordinates `19, 72, 26`
- Lifecycle transitions recorded:
  `NONE → INITIALIZING @3551` · `INITIALIZING → BASELINE @3552` · `BASELINE → INTERVENTION @4752` ·
  `INTERVENTION → FAILED @8352`
- Tick budgets: baseline 1200, intervention 3600, observation 1200, recovery 3600
- Intervention window = 4752 → 8352 = exactly 3600 ticks.

---

## 2. Evidence-based intervention timeline

Times are from `latest.log` (client wall clock). All statements are marked **[direct]** (present in an
artifact) or **[inference]**.

| Time | Event | Evidence |
|---|---|---|
| 04:46:39 | Telemetry run `2026-10-31T04-46-39` starts (provenance-matched) | dir name, `experiment.jsonl` `run_start` |
| ~04:49:50 | `brayo003` logs in, entity id 98 at `(19.5, 72.0, 26.5)` | `latest.log:314-315` **[direct]** |
| 04:49:50 | Harness starts: `Started experiment utd-1-mining (MINING) target=(1,1) operator=client-linked baritone operator (player=…)` | `latest.log:756` **[direct]** |
| 04:50:25 / 04:50:39 | `utd-1-mining state=BASELINE chunks=6 phase=BASELINE` | `latest.log:830,860` **[direct]** |
| 04:50:50 | `Reloading ResourceManager: vanilla` on Render thread | `latest.log:871` **[direct]** |
| 04:50:50 | **Client exception at intervention start** (see §3.1) | `latest.log:884-932` **[direct]** |
| 04:50:51 | Baritone pathfinding: `145024 movements considered`, `Path goes for 7.0 blocks` | `latest.log:935-1001` **[direct]** |
| 04:50:55 | Baritone pathfinding: `1610752 movements considered`, `Path goes for 6.4031… blocks` | `latest.log` **[direct]** |
| tick 4752 → 8352 | 26 `MINING` perturbations by `brayo003`, chunk `(1,1)`, y descending 71→64, 25/26 `detail=minecraft:stone` | `perturbations.csv`, `experiment.jsonl` **[direct]** |
| 04:53:54 | `[brayo003: Gave 1 [Diamond Pickaxe] to brayo003]` | `latest.log:1817-1818` **[direct]** |
| 04:55:07 | `utd-1-mining [FAILED] mining:minecraft:stone:64` | `latest.log:2031-2032` **[direct]** |
| 04:55:23 | `final=FAILED reason=intervention timed out observations=5772` | `latest.log:2097-2098` **[direct]** |
| 05:09:05 | `brayo003 lost connection: Disconnected` | `latest.log:4857` **[direct]** |

### 2.1 Answers to the specific §2 questions

| Question | Answer | Basis |
|---|---|---|
| When was the intervention requested? | tick `4752` (BASELINE→INTERVENTION) | `report.md` transitions **[direct]** |
| Was it acknowledged? | Yes — client reported `ACKNOWLEDGED` | `HarnessInterventionClient.startIntervention:150` runs before the throw **[direct in source + inference from records]** |
| Did state reach `RUNNING`? | **No accepted `RUNNING` report is visible in the record** | runner stayed non-terminal for the full 3600 ticks **[inference, strongly supported]** |
| Did Baritone actually start a mining process? | Yes — pathfinding + 26 matching removals | `latest.log` + `perturbations.csv` **[direct]** |
| Were matching blocks removed? | Yes — 26 `MINING` events, 25 `minecraft:stone` | `experiment.jsonl` **[direct]** |
| How many matching removals did the server ledger observe? | **Not recorded.** `verification={}`, `counts_available=false` | `record.json` outcome **[direct — i.e. the ledger result was discarded]** |
| Was the requested quantity of 64 reached? | No — 26 < 64 | `perturbations.csv` count=26 **[direct]** |
| Why did the harness consider it incomplete? | `runner.poll()` never returned a terminal outcome, so the harness-level 3600-tick timeout fired | §3.2 **[direct in source]** |
| Missing completion signal, missing removal events, or insufficient mining? | **Missing completion signal** (client-side exception broke the report path). Removal events *were* produced but never routed to the completion decision. Insufficient mining (26<64) is incidental, not the trigger. | §3 **[direct + inference]** |

### 2.2 Missing instrumentation (explicitly identified)
- **No UTD log line exists for client ACK / RUNNING / COMPLETED / FAILED reports.**
  `HarnessInterventionClient.report()` does not log; there is no chat or file trace of the client
  state machine. The ACK itself is therefore inferred from source order, not from a recorded event.
- **The `InterventionBlockLedger` result is never persisted on the timeout path.** The harness builds
  its own FAILED outcome and drops the ledger, so the server-observed removal count is unrecoverable
  from the record. The best available proxy (26 `MINING` perturbations) comes from the *telemetry*
  channel, not the ledger.

---

## 3. Audit of the completion logic against live behavior

### 3.1 The client-side exception (root defect)

`latest.log:884-932` (04:50:50, Render thread) — decisive stack, innermost to outermost:

```
Caused by: java.util.concurrent.ExecutionException: java.lang.NullPointerException
Caused by: java.lang.NullPointerException
    at java.util.Objects.requireNonNull
    at net.minecraft.class_60.handler$zlm000$fabric-resource-conditions-api-v1$runAsync(class_60.java:1063)
    at net.minecraft.class_60.method_51189
    at java.util.concurrent.CompletableFuture$AsyncRun.run
...
java.lang.RuntimeException: java.util.concurrent.ExecutionException: java.lang.NullPointerException
    at baritone.api.utils.BlockOptionalMeta.getManager
    at baritone.api.utils.BlockOptionalMeta.lambda$drops$10
    at java.util.HashMap.computeIfAbsent
    at baritone.api.utils.BlockOptionalMeta.drops
    at baritone.api.utils.BlockOptionalMeta.lambda$getStackHashes$5
    ...
    at baritone.api.utils.BlockOptionalMeta.getStackHashes
    at baritone.api.utils.BlockOptionalMeta.<init>
    at baritone.api.utils.BlockOptionalMetaLookup.<init>
    at baritone.en.mineByName
    at com.utdmod.client.research.ClientBaritoneExecutor.mineBlocks(ClientBaritoneExecutor.java:52)
    at com.utdmod.client.research.HarnessInterventionClient.startIntervention(HarnessInterventionClient.java:154)
    at com.utdmod.client.research.HarnessInterventionClient.onRequest(HarnessInterventionClient.java:111)
    at com.utdmod.network.HarnessInterventionRequestPacket.lambda$registerClient$0(HarnessInterventionRequestPacket.java:73)
    at net.minecraft.class_1255.method_18859(class_1255.java:156)
    at net.minecraft.class_4093.method_18859(class_4093.java:23)
```

Reading the call chain against the source:

1. Server sends the intervention request; `HarnessInterventionRequestPacket.registerClient` dispatches it
   on the client tick thread via `client.execute(...)` → `HarnessInterventionClient.onRequest`
   ([HarnessInterventionRequestPacket.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/network/HarnessInterventionRequestPacket.java)).
2. `startIntervention` reports `ACKNOWLEDGED`
   ([HarnessInterventionClient.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/HarnessInterventionClient.java#L150)),
   then calls `executor.mineBlocks(blockId, targetCount)` at
   [line 154](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/HarnessInterventionClient.java#L150-L158).
3. `mineBlocks` calls `mine.mineByName(count, blockId)` at
   [ClientBaritoneExecutor.java:52](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/ClientBaritoneExecutor.java#L42-L56).
4. Baritone's `mineByName` constructs a `BlockOptionalMetaLookup`, whose `BlockOptionalMeta` constructor
   calls `getManager()` → `drops()` → `getStackHashes()`, which reads the item registry. During
   `Reloading ResourceManager: vanilla` (04:50:50), that registry lookup NPE'd
   (`Objects.requireNonNull` inside `class_60` = `Registry`).

The exception propagated out of `startIntervention` and was **swallowed by the thread executor**
(`class_4093.method_18859`, i.e. `ThreadExecutor`), so the game did **not** crash — but the client's
`startIntervention` body was aborted after the `ACKNOWLEDGED` report and **before any `RUNNING` report
could be generated**.

Bytecode confirmation: `javap -p -c baritone/en.class` shows `mineByName(int, String...)` constructs
`BlockOptionalMetaLookup` **before** invoking `mine(int, lookup)`:

```
0: aload_0
1: iload_1
2: new  #26 // class baritone/api/utils/BlockOptionalMetaLookup
5: dup
6: aload_2
7: invokespecial #153 // BlockOptionalMetaLookup."<init>":([Ljava/lang/String;)V
10: invokevirtual #194 // Method mine:(ILbaritone/api/utils/BlockOptionalMetaLookup;)V
13: return
```

→ the constructor threw, so `mine(...)` was never invoked. (See the unresolved question in §8 about why
mining nonetheless occurred.)

### 3.2 The harness completion logic (why the timeout fired)

`ExperimentHarness.processIntervention`
([ExperimentHarness.java:151-193](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/ExperimentHarness.java#L151-L193)):

```java
HarnessInterventionOutcome outcome = runner.poll(tick);
if (outcome == null) {
  if (tick - interventionStartTick >= protocol.interventionTicks()) {      // 3600
    runner.cancel(tick);
    record.outcome = new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.FAILED, true, false, 0, 0, 0,    // <-- literal zeros
        interventionStartTick, tick,
        "intervention exceeded " + protocol.interventionTicks() + " ticks without completion",
        List.of());                                                        // <-- empty verification
    transitionTo(HarnessLifecycleState.FAILED, tick, "intervention timed out");
    return true;
  }
  return false;
}
```

Two defects are visible here:

1. **The harness synthesizes its own FAILED outcome** instead of asking the runner to finalize. It
   hardcodes `blocks_mined=0`, `blocks_placed=0`, `chunks_traversed=0`, `counts_available=false`, and an
   **empty `verification` map** — so the `InterventionBlockLedger` measurement is discarded even though
   the ledger was `begin`-ed and could have been `end`-ed to yield a real count.
   This matches `record.json` exactly:
   `outcome = {status FAILED, executed true, counts_available false, blocks_mined 0, blocks_placed 0,
   chunks_traversed 0, started_tick 4752, ended_tick 8352, failure_reason "…exceeded 3600 ticks…",
   affected_coordinates [], verification {}}`.

2. **The 3600-tick harness timeout fires before the runner's own terminal logic can.** In
   `ClientLinkedHarnessInterventionRunner`, `poll(tick)` only fails on its own after
   `HARD_TIMEOUT_TICKS = 6000` (and only fails early on `PENDING > 100` / `ACKNOWLEDGED > 400`).
   The harness's 3600 is smaller, so whichever state the runner was in, the harness timer wins.

### 3.3 Why `poll` returned non-terminal

`poll` transitions to a terminal outcome only when it observes a terminal registry state. The registry
(`HarnessInterventionRegistry`) accepts a state change only via a client report that (a) matches a known
intervention id and (b) matches the session's target player. The client side emits those reports only from
`HarnessInterventionClient.tick`:

```java
boolean active = executor != null && !executor.isIdle();
if (active) { ... report(RUNNING, ...) ... }
if (observedActive) { report(COMPLETED, ...) ... }
if (startWorldTick >= 0 && now - startWorldTick > START_GRACE_TICKS) {
  report(FAILED, "baritone task never started within 400 ticks", ...);
}
```

Because `startIntervention` threw at line 154 **after** reporting ACKNOWLEDGED but **before** the executor
could be observed as busy or idle, the client never reported `RUNNING`, never reported `COMPLETED`, and —
critically — the `START_GRACE_TICKS` (400) FAILED branch requires `observedActive == false` **and** the
0.4 s grace to elapse while `activeInterventionId` is still set. The records show the run ran the full
3600 ticks and then the harness timer fired, i.e. **from the server's perspective no terminal client report
ever arrived.**

Note the ambiguity flagged in §8: the runner's 400-tick START_TIMEOUT should have terminated the
intervention around tick ~5152 if the registry state were `ACKNOWLEDGED` for that long. That it did **not**
means either (i) the registry state never actually advanced past `PENDING` server-side (the report did not
reach/apply), or (ii) the `ACKNOWLEDGED`-branch timeout was somehow bypassed. No log line exists to
disambiguate — this is the single biggest instrumentation gap.

### 3.4 Does the harness require 64 server-observed removals?

**No — and the timeout path never even evaluates that requirement.** Reading
`ClientLinkedHarnessInterventionRunner.completedOutcome(...)`, the *normal* completion path is tolerant:

- It calls `InterventionBlockLedger.end(id)` to get the observed removal count.
- It sets `COMPLETED` only if `removed > 0`; otherwise `FAILED`
  (`"baritone task stopped but no matching block removals were observed"`).
- It does **not** require `removed == requestedCount` (64). Reaching 64 is not a hard gate.

So the harness would have accepted a *stopped-but-non-empty* result. The reason it did not is that the
client never reported the task as running/stopped (§3.3), so `poll` never reached `completedOutcome` at
all. The "64 not reached" fact (26 recorded removals) is orthogonal to the failure.

### 3.5 Can ledger/task events be lost or disconnected from the experiment id?

**Yes — two concrete disconnects exist:**
- **The exception path silently drops the completion signal.** There is no `try/catch` around
  `executor.mineBlocks(...)` in `startIntervention`, and no `try/catch` in `ClientBaritoneExecutor.mineBlocks`,
  so a Baritone-side runtime failure eliminates the RUNNING transition entirely.
- **The timeout path discards the ledger.** `processIntervention` constructs its own outcome and never
  calls the runner's finalizer, so the authoritative server-side removal count is thrown away. The
  `verification` map is written as `{}` and `counts_available=false`, which is indistinguishable from
  "zero removals observed."

The id correlation itself is sound: `interventionId = <experimentId>#<sequence>` (e.g. `utd-1-mining#1`),
and the registry matches on id + player. There is no evidence of a mis-routed report; the problem is that
the report was never *sent*.

---

## 4. Observation and control setup

`report.md` reports:
- valid BASELINE 241, valid INTERVENTION 721
- invalid BASELINE 1205, invalid INTERVENTION 3605
- `invalid_reasons: {"no substrate state at chunk": 4810}`
- `has_missing_data: true`, `missing_data_warnings: []`
- Spatial section lists only the `(1,1)` target row; the control row is absent.

Root cause of the invalid samples:
- `ServerHarnessObservationSource` **does not create** substrate state. It returns
  `HarnessObservation.missing(..., "no substrate state at chunk")` when `ChunkTensionData.getSubstrateState`
  is absent.
- Substrate state is only created (`getOrCreateSubstrateState`, `computeIfAbsent`) for chunks that
  receive impulses or for the **player's current chunk** (`TensionServerTick` creates it for the player's
  chunk every 40 ticks).
- The harness samples the target `(1,1)` plus the neighbour ring `[(2,1),(0,1),(1,2),(1,0)]` plus control
  `(5,1)`. Only `(1,1)` ever gets a substrate state (it is the player's chunk); the ring/control chunks
  never do, producing the 4810 invalid samples.

**Does this affect intervention completion?** **No.** Observation invalidity is confined to
`capturePhase` → `record.addObservation`, which feeds analysis/report only. The intervention-completion
decision is a separate path (`runner.poll` + lifecycle transitions). The missing control row and the
4810 invalid samples degrade the *analysis* (no valid control comparison, no neighbour-ring deltas), not
the completion accounting. They are a real defect for experiment value, but not the cause of this FAILED.

---

## 5. Is visible mining consistent with the recorded failure?

**Yes, and both are simultaneously true.** The user observed real mining; the harness still failed.

Confirmed mining (direct evidence):
- Post-throw Baritone pathfinding at 04:50:51 (`Path goes for 7.0 blocks`, 145 024 movements) and
  04:50:55 (`Path goes for 6.4031… blocks`, 1 610 752 movements) — i.e. Baritone was actively pathfinding
  *after* the exception.
- 26 `MINING` perturbations by `brayo003` in chunk `(1,1)`, ticks 4889–8320 (inside the 4752–8352
  intervention window), y descending 71→64 (a real vertical shaft), 25/26 `detail=minecraft:stone`
  (one `minecraft:snow` at tick 4889 — first block of the shaft).
- A Diamond Pickaxe granted to `brayo003` at 04:53:54.

This is internally consistent: the mining happened, but the **completion signal** never reached the
server, so the harness timed out regardless. The failure message "intervention timed out" describes the
*harness's* view (no terminal report), not the absence of mining.

Equally, the timeout does **not** prove mining failed, and the mining does **not** prove the harness
worked. Both statements are independent.

---

## 6. Reliable vs invalid/missing data

### Reliable
- Run identity: experiment id, protocol id, world seed, start coords, lifecycle tick stamps (`report.md`,
  `record.json.transitions`).
- Build provenance: jar SHA-256 `6f4f2e30…4865b3a`, `complete=true`, `verified=true`.
- Operator wiring: `operator=client-linked baritone operator`.
- Client exception stack (`latest.log:884-932`).
- Baritone activity: pathfinding lines, 26 `MINING` perturbations, pickaxe grant.
- Final classification: `FAILED` / `intervention timed out` (`latest.log:2097`).

### Invalid or missing
- **`outcome.verification = {}`, `counts_available=false`, `blocks_mined=0`** — these are *hardcoded
  timeout-path defaults*, not measurements. Do not read them as "no mining."
- **4810 observation samples** (`no substrate state at chunk`) — invalid; ring/control chunks have no
  substrate state. Analysis-only impact.
- **Control-row spatial data absent** — cannot compare intervention vs control from the record.
- **`record.provenance_id = null`** at top level (present under `metadata`; `report.md` prints it).
- **Telemetry-dir metadata incomplete**: `manifest.txt world_seed=-1`, `git_commit=unknown`,
  `build.txt`/`metadata.json` `utd_version=dev`, `minecraft_version=unknown`. `cover_sheet.txt`:
  `Run completed cleanly: NO`, `Regions formed: 0`, `Determinism: NOT_MEASURED`.
- **No client-side state-machine log** (ACK/RUNNING/COMPLETED/FAILED) exists — the missing signal cannot
  be reconstructed from a log; it is inferred from source plus the 3600-tick timeout.
- **`record.completion_reason`** is `null` while `analysis.completion_reason` = `"intervention timed out"`
  (a serialization inconsistency, minor).

---

## 7. Smallest corrective change (identified — NOT implemented)

Two defects are demonstrated; each has a minimal fix. **Neither was applied in this task.**

1. **Guard the client Baritone call and report failure instead of letting the exception escape.**
   In `HarnessInterventionClient.startIntervention`, wrap
   `executor.mineBlocks(blockId, targetCount)` (line 154) in a `try/catch (Throwable t)` and, on failure,
   send `report(HarnessInterventionState.FAILED, false, "mining start failed: " + t, client)`.
   This converts a silent, swallowed exception into a **terminal client report** so the server
   short-circuits instead of running the full 3600 ticks.
   *(Optional hardening: also guard `ClientBaritoneExecutor.mineBlocks` so a Baritone-internal NPE cannot
   propagate.)*

2. **Stop discarding the ledger on the timeout path.**
   In `ExperimentHarness.processIntervention` (lines 161-168), instead of constructing a fresh outcome
   with literal zeros, ask the runner to finalize and capture the ledger result (e.g. call
   `runner.cancel(tick)` plus a finalize/`end` that runs `InterventionBlockLedger.end(id)`), or have the
   timeout outcome carry the ledger's `observed/removed/block_id/affected_chunks` in `verification`.
   This makes the record *truthful*: it will show the removals that really occurred.

Fix (1) addresses the root cause (the missing completion signal). Fix (2) addresses the reporting defect
(false zeros). If only one change is permitted, **fix (1)** is the causal repair; **fix (2)** is the
honesty repair. The observation/control invalidity (§4) is a third, independent, analysis-only issue and
is out of scope for this failure.

---

## 8. Confirmed findings vs unresolved questions

### Confirmed (direct evidence)
1. The run used the repaired build: `utdmod-1.3.jar` SHA-256 `6f4f2e30…4865b3a`, matches report
   `provenance_id`; `baritone-api-fabric-1.10.7.jar` installed; `operator=client-linked baritone operator`.
2. A client-side exception occurred at intervention start (04:50:50) inside
   `BlockOptionalMeta`/`BlockOptionalMetaLookup` construction, surfaced from
   `ClientBaritoneExecutor.mineBlocks:52` via `HarnessInterventionClient.startIntervention:154`.
   Immediate trigger: `Reloading ResourceManager: vanilla`; NPE at registry
   `Objects.requireNonNull`. The exception was swallowed by Minecraft's thread executor — **not a crash**.
3. Baritone genuinely mined: post-throw pathfinding (04:50:51 / 04:50:55), 26 `MINING` perturbations by
   `brayo003` in chunk `(1,1)`, ticks 4889–8320, y 71→64, 25/26 `minecraft:stone`, plus a Diamond Pickaxe
   grant (04:53:54).
4. The harness failed via its own 3600-tick timeout in `ExperimentHarness.processIntervention`, which
   **fabricated** `blocks_mined=0`, `counts_available=false`, `verification={}`, discarding the
   `InterventionBlockLedger`. Those zeros are defaults, not measurements.
5. The normal completion path does **not** require 64 removals; it only requires `removed > 0`. The
   26<64 shortfall is not the failure trigger.
6. 4810 invalid observations (`no substrate state at chunk`) are confined to neighbour-ring/control
   chunks and affect analysis/report only, not intervention completion.
7. Bytecode (`javap` of `baritone/en.mineByName`) proves the `BlockOptionalMetaLookup` **constructor** runs
   before `mine(int, lookup)`; the constructor threw first.

### Unresolved (evidence insufficient)
- **Why did Baritone keep mining after its `mineByName` threw before `mine(...)` was called?**
  Plausible mechanisms (no direct log proof): a previously-started or concurrently-running Baritone
  process, or the resource-reload race resolving and a subsequent goal being set by another code path.
  No artifact records a second `mine` invocation.
- **Did the server ever register the `ACKNOWLEDGED` state?** The registry's `ACKNOWLEDGED`-branch
  START_TIMEOUT (400 ticks) *should* have ended the run near tick ~5152 if the state were ACKNOWLEDGED;
  it ran the full 3600. Either the ACK did not apply server-side (state stayed `PENDING`) or the branch
  was bypassed. **No client state-machine log exists to disambiguate** — this is the top instrumentation
  gap to close.
- **How many matching removals did the server ledger *actually* observe** (vs the 26 telemetry
  perturbations, vs the ledger's potentially different count)? The ledger result was discarded; only the
  telemetry subset is recoverable.

### Non-findings (explicitly rejected)
- This is **not** an "operator=noop" run.
- This is **not** a case of "Baritone never mined."
- This is **not** a case where the 64-count requirement caused the failure.
- This is **not** an observation-invalidity-caused failure.

---

*Diagnosis only. No gameplay equations, substrate coefficients, or unrelated systems were modified, and no
code was changed.*
