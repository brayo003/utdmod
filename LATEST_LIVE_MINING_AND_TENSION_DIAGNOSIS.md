# Latest Live Mining Run and Global/Local Tension Co-movement — Diagnosis

Scope: read-only inspection of the latest SKlauncher (live instance) mining harness run and a
source-level investigation of the observed co-movement of *global tension* and *local tension*.
No source code, substrate equation, parameter, telemetry cadence, or gameplay behavior was modified.

Evidence base (live instance only; no development-run telemetry substituted):

- Harness output: `/home/lenovo/.minecraft/instances/utd/logs/utd_harness/utd-1-mining/{record.json, report.md}`
- Telemetry session: `/home/lenovo/.minecraft/instances/utd/logs/utd_experiments/2026-10-31T06-26-25/`
  (`experiment.jsonl`, `manifest.txt`, `configuration.json`, `summary.json`, `cover_sheet.txt`, `perturbations.csv`)
- Runtime log: `/home/lenovo/.minecraft/instances/utd/logs/latest.log`
- Deployed artifact: `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.3.jar`
- Source: `/home/lenovo/Git/new_world/src/main/java/...`

---

## 1. Exact run identity and provenance

| field | value |
|---|---|
| experiment id | `utd-1-mining` (the only run directory under `logs/utd_harness/`) |
| protocol / protocol_id | `MINING` / `mining:minecraft:stone:64` |
| world seed | `7503214041950617778` |
| dimension | `minecraft:overworld` |
| MC / Loader / API / UTD | 1.20.4 / 0.18.1 / 0.97.3+1.20.4 / 1.3 |
| provenance_id | `artifact=file;jar=76835f04bf73bf6aaae9a884136f07817f6746a3b24eacef31ba16ab121c5930;complete=true;verified=true` |
| start coordinates | 6, 73, -9 |
| start_tick / end_tick | 9977 / 14778 |
| target chunk | (0, -1) |
| observation chunks | (1,-1), (-1,-1), (0,0), (0,-2) |
| control chunk | (4, -1) |
| protocol budgets | baseline 1200, intervention 3600, observation 1200, recovery 3600 ticks |
| final_state | `FAILED` — completion_reason `intervention timed out` |

Lifecycle transitions (from `record.json` / `report.md`):

| from → to | tick | reason |
|---|---|---|
| NONE → INITIALIZING | 9977 | experiment created |
| INITIALIZING → BASELINE | 9978 | initialized |
| BASELINE → INTERVENTION | 11178 | baseline complete |
| INTERVENTION → FAILED | 14778 | intervention timed out |

Note: these ticks are experiment ticks. The telemetry session `2026-10-31T06-26-25`
(`run_id` = 2026-10-31T06-26-25, UTC 03:26:25 → 03:39:23, `final_tick` 15190) uses the same
server-tick basis — verified by exact agreement between `[FIELD]tick=…GlobalT=…` in `latest.log`
and `substrate_snapshot` ticks in `experiment.jsonl` (e.g. tick 11220 → 0.0008 in both).
**The OBSERVATION and RECOVERY phases were never entered** (the run terminated in INTERVENTION).

**Provenance is verified, and the live artifact is the repaired build.** The deployed
`mods/utdmod-1.3.jar` (2,516,014 bytes) hashes to
`76835f04bf73bf6aaae9a884136f07817f6746a3b24eacef31ba16ab121c5930`, identical to
`build/libs/utdmod-1.3.jar` and to the `provenance_id` jar hash. `artifact=file` (not the dev
"unavailable" case). Disassembly of the deployed class confirms the timeout-repair boundary is
present (see §4).

Two metadata gaps, both cosmetic and unrelated to this diagnosis: the telemetry `manifest.txt`
reports `world_seed -1` and `build.txt` reports `utd_version "dev"` / `git_commit unknown`.
The authoritative run metadata (`record.json`, `report.md`) carries the correct seed and version.

---

## 2. Mining timeline and actual observed removal count

### Intervention bridge timeline

- Request issued by `ExperimentHarness.processIntervention` at the BASELINE→INTERVENTION
  transition (tick 11178); `intervention_id = utd-1-mining#1`.
- Client acknowledged (ACKNOWLEDGED) then advanced to RUNNING; the server-side harness recorded
  `transport_state = RUNNING` for the whole intervention window.
- At tick 14778 the 3600-tick intervention budget expired with the runner still RUNNING.
- Terminal: `ABORTED/FAILED` — `failure_reason = "intervention exceeded 3600 ticks without completion"`.

### Requested vs. server-observed

- **Requested:** `minecraft:stone`, target count **64** (chunk (0,-1)).
- **Server-observed removals** (`InterventionBlockLedger`, via `PlayerBlockBreakEvents.AFTER`):
  **276 matching `minecraft:stone` blocks**, `counts_available = true`.
- **Independent cross-check** from `experiment.jsonl` `perturbation_applied`: 281 total applied
  perturbations, **all in chunk (0,-1)**:

  | block | count |
  |---|---|
  | `minecraft:stone` | **276** |
  | `minecraft:dirt` | 4 |
  | `minecraft:grass_block` | 1 |

  The 276 `minecraft:stone` `perturbation_applied` events equal the ledger count exactly. The
  5 non-stone blocks are incidental block-breaks Baritone performed while reaching/exposing stone.

- **Agreement with observation:** the ledger (276 stone) matches the user's visual estimate of
  ~4 stacks (~256 blocks) within a stack; 276 ≈ 4.3 stacks. This is a genuine
  *server-observed block-removal* count, not a Baritone status, not an inventory estimate.

### Why requested (64) ≠ observed (276)

These counters measure different things:

- `target_block_count = 64` is a **request parameter** passed to Baritone
  (`mineByName(64, "minecraft:stone")`).
- `blocks_mined = 276` is the harness's **server-observed** removal count
  (`InterventionBlockLedger`), which is the authoritative measurement.

The harness is deliberately built so that a *requested* action is never assumed completed:
completion is driven exclusively by the runner-reported terminal state
(`ExperimentHarness.java`, class javadoc: "never treats a requested intervention as completed").
The intervention is judged COMPLETED only when the runner reports COMPLETED
(`processIntervention` → `outcome.status`). Because Baritone never reported a terminal COMPLETED,
the harness kept polling until the 3600-tick budget expired — regardless of the fact that
276 ≥ 64 removals had already been observed. The harness does **not** compare observed ≥ requested.

*Hypothesis (not proven from these logs):* `mineByName(quantity, …)` uses an item/quantity
semantics; plain stone drops `minecraft:cobblestone`, so a "64 stone" criterion may never be
satisfied without Silk Touch, causing Baritone to keep mining and overshoot to 276. This is
consistent with the observed overshoot but is not established by the artifacts alone.

---

## 3. Harness terminal outcome and reporting correctness

- **Terminal outcome:** `FAILED` / `intervention timed out`. This is *not* a claim that no mining
  occurred — mining demonstrably occurred (276 server-observed removals).
- **Requested-vs-observed accounting is now truthful.** The repaired timeout path preserved real
  evidence instead of fabricating a zero:
  - `report.md` completion line: `counts_available=true, blocks_mined=276, …`,
    with a full `verification` map (`blocks_removed=276, requested_block_count=64, verified=true,
    resulting_state=minecraft:air, affected_chunks=[0,-1]`).
  - `record.json` serialized the same: `outcome.counts_available=true`, `blocks_mined=276`,
    `intervention_id=utd-1-mining#1`, and the `verification` block verified in both the
    `record.outcome` and `analysis.intervention_completion` sections.
  - Runtime: `latest.log` line 3995
    `[Server thread/WARN]: harness intervention timeout exp=utd-1-mining intervention=utd-1-mining#1 tick=14778 reason=intervention exceeded 3600 ticks without completion observed_removals=276 counts_available=true`
    — the repair's timeout WARN fired with the preserved count.
- **The repaired timeout/reporting path was exercised (not avoided).** This is a *successful*
  validation of the prior repair: a run that timed out did not lose its ledger evidence.

### Residual nuance (bounded, unresolved): the startup NPE

`latest.log` (06:36:01) shows a startup exception whose stack terminates at the mining call:

```
java.lang.RuntimeException: java.util.concurrent.ExecutionException: java.lang.NullPointerException
  … baritone.api.utils.BlockOptionalMeta.getManager …
  … baritone.en.mineByName
  … com.utdmod.client.research.ClientBaritoneExecutor.mineBlocks(ClientBaritoneExecutor.java:52)
  … com.utdmod.client.research.HarnessInterventionClient.startIntervention(HarnessInterventionClient.java:207)
  … HarnessInterventionClient.onRequest(HarnessInterventionClient.java:156)
  … HarnessInterventionRequestPacket.lambda$registerClient$0(HarnessInterventionRequestPacket.java:73)
  … Minecraft render thread
```

immediately after `[Render thread/INFO]: Reloading ResourceManager: vanilla`. Root cause is a
resource-reload race (recipe/block manager null; the `fabric-resource-conditions-api` handler
frame appears in the `Caused by`).

Confirmed facts:
- The deployed class **does** contain the exception boundary. `javap -c` on the deployed
  `HarnessInterventionClient.class` shows `Exception table: from 216 to 292 target 295 Class
  java/lang/Throwable`, with handler bytecode (offsets 295–356) calling `startupFailureDetail`,
  `LOGGER.warn("harness executor startup threw …")`, `report(FAILED, …)`, and `clearActive()`.
- Nevertheless the run produced **no** `harness executor startup threw` WARN and **no** FAILED
  report from the client (the harness's final reason is *timed out*, not *intervention failed*),
  and Baritone subsequently mined 276 stone (first removal at tick 11239).

Interpretation: the printed stack is the exception's *creation-time* stack (a caught exception
retains all caller frames), so its presence does not by itself prove escape through the repaired
boundary. All observed terminal-state evidence (RUNNING transport, timeout reason, real mining)
is consistent with the startup failure being **non-terminal** — either swallowed inside Baritone's
`BlockOptionalMeta` path or absorbed before reaching the UTD boundary — while the UTD call path
continued/returned normally. This remains an open, bounded observability question; it did not
corrupt the mining accounting. It is recorded as a hypothesis, not a demonstrated defect.

---

## 4. Definitions and equations — global vs. local tension

These are two *different names*; tracing them to source is required, because they do **not** map to
two independent dynamic states.

**Local tension `T(x)`** — pure observation model, no dynamics
([SubstrateObservationModel.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SubstrateObservationModel.java#L16-L31)):

```
T(x) = ( wA·A' + wM·M' + wD·D' ) / (wA + wM + wD)
   A' = A/(1+A),  M' = M/(1+M),  D' = D/(1+D)
   wA = tensionActivationWeight, wM = tensionMemoryWeight, wD = tensionDepthWeight
```

The runtime weights are 0.40 / 0.25 / 0.20 (wSum = 0.85). This was confirmed empirically: the
reconstruction below using 0.40/0.25/0.20 reproduces the runtime `[FIELD]…GlobalT=` values to
4 decimals at multiple independent ticks (§5), so the effective weights in this run are
0.40 / 0.25 / 0.20.

**Global tension `T_global`** — read-only aggregate, no ODE
([TensionManager.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionManager.java#L17-L23), `recompute`, L50–88):

```
T_global = ( Σ over substrate states of loaded chunks  T(x) ) / N_chunks
```

The class javadoc states it explicitly: *"Global tension is not an independently evolving state.
It is recomputed each tick from the substrate field."* `getTension()` returns `globalMeanTension`
(an arithmetic **mean**, not a sum or weighted blend).

**Where each is computed / displayed:**

| quantity | server source | telemetry/UI |
|---|---|---|
| global tension | [`TensionServerTick.java`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L147) `TensionManager.getTension()` | `DiagnosticLogs.fieldSummary(...)` → `[FIELD]…GlobalT=`; `TensionSyncPacket.sendToAllPlayers(server, TensionManager.getTension(), …)` |
| local tension | [`TensionServerTick.java`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L143-L145) `computeLocalTension(getOrCreateSubstrateState(world, playerChunk))` | `TensionSyncPacket` local field → `TensionSyncState.CLIENT_LOCAL_TENSION`; HUD shows `Tension: %.2f (local %.2f \| feel %.2f)` |

Client mirror ([TensionSyncState.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/TensionSyncState.java#L94-L101)):
`CLIENT_TENSION` (global) and `CLIENT_LOCAL_TENSION` (local) are exponentially smoothed at
**different rates** (`aG = 0.07`, `aL = 0.11`) and applied in `perceivedTension()` as
`max(smoothedGlobal, smoothedLocal*0.92, substrateFeel*0.85)`.

---

## 5. Aligned numerical comparison (same run, same time basis)

Both series are taken on the **server-tick basis** (experiment/telemetry ticks agree exactly).
Global tension is reconstructed as the mean of `T(x)` over the substrate states actually present;
local tension is `T(x)` at the player's chunk. Because the run only ever had one substrate chunk,
the two alignments collapse to the same series (§6).

Substrate series for chunk (0,-1) from `experiment.jsonl` `substrate_snapshot` (1,669 snapshots,
tick 60–15180; A/M/D → T via §4):

| phase (ticks) | n | mean A | mean M | mean D | mean T | max T |
|---|---|---|---|---|---|---|
| pre-intervention (≤11178) | 556 | 0.0000 | 0.0000 | 0.0000 | **0.0000** | 0.0000 |
| intervention (11179–14778) | 1092 | 0.2997 | 0.3195 | 0.1099 | **0.1910** | 0.3201 |
| after harness end (>14778) | 21 | 0.1289 | 0.7557 | 0.2728 | 0.2272 | 0.3115 |

Selected aligned points (global `[FIELD]GlobalT` from `latest.log` vs reconstructed `T(0,-1)`):

| tick | GlobalT (runtime) | T(0,-1) (reconstructed) | A | M | D |
|---|---|---|---|---|---|
| 11220 | 0.0008 | 0.0008 | 0.0011 | 0.0000 | 0.0000 |
| 12000 | 0.1268 | 0.1268 | 0.2630 | 0.0813 | 0.0000 |
| 13000 | 0.2113 | 0.2113 | 0.3304 | 0.3220 | — |
| 14000 | 0.2788 | 0.2788 | 0.4010 | 0.5634 | — |
| 15000 | 0.2108 | 0.2108 | 0.0758 | 0.7598 | 0.2745 |
| 15180 (last) | 0.1886 | 0.1886 | 0.0236 | 0.7558 | 0.2780 |

Shape: baseline 0.0000; monotonic rise through the intervention to a **peak T = 0.3201 at tick
14772** (A = 0.4507, M = 0.7388, D = 0.2622); then a slow decay after mining stopped.

Initial values, increments, peak and end values are therefore **identical** for the two series,
to 4 decimals, at every sampled tick.

---

## 6. Correlation / lag analysis

Because the global aggregate and the local value are computed from the same single substrate
chunk, the two series are the **same series**:

- Pearson correlation (global vs. local, tick-aligned): **1.000000**.
- Lagged self-correlation (a sanity upper bound only): lag 1 → 0.99980, lag 5 → 0.99899,
  lag 20 → 0.99464.

This is not statistical evidence that two processes co-move; it is an identity. Both equal
`T(0,-1)`. Any lead/lag between them is exactly zero in the raw server data.

The **only** place a difference can appear is the client HUD, where global and local are smoothed
at different rates (`aG = 0.07` vs `aL = 0.11`) from identical inputs. That yields a small
*transient* lag (local tracking slightly ahead), never a steady-state difference. It is a
presentation effect on one shared signal — not two distinct signals.

### Why the aggregate set has exactly one element (three independent confirmations)

1. **Substrate snapshots:** all 1,669 `substrate_snapshot` events are for chunk (0,-1); the set of
   distinct chunks per tick is always `{ (0,-1) }`.
2. **Field summary identity:** `field_summary.activation_mean` equals the single chunk's
   activation *exactly* at every non-zero sample (e.g. tick 12000: 0.2629833210208592). If the
   global set had size ≥ 2, the mean would be diluted (e.g. ≈ A/2).
3. **Displayed global equals local:** runtime `[FIELD]…GlobalT` equals reconstructed `T(0,-1)`
   (0.1268 / 0.2108 / 0.1886 at ticks 12000 / 15000 / 15180).

### 10-point checklist (as required)

1. **Source files/methods:** `SubstrateObservationModel.computeLocalTension`;
   `TensionManager.recompute`/`getTension`; `TensionServerTick` lines 143–147; `TensionSyncPacket`
   lines 62–96; `TensionSyncState`.
2. **Series extracted:** yes — from `experiment.jsonl` (per-tick A/M/D → T) and from `latest.log`
   `[FIELD]GlobalT`.
3. **Alignment:** server game tick (the `[FIELD]` log and `substrate_snapshot` share the tick basis);
   integration steps are every 5 ticks and snapshots are post-step.
4. **Initial/increments/peak/end:** identical for both (§5).
5. **Correlation/lag:** r = 1.000000; no meaningful lag structure exists (§6).
6. **Aggregation type:** global is an **arithmetic mean** of per-chunk `T(x)` over loaded substrate
   chunks — not a sum, not independent state.
7. **Coupling:** there is no coupling term. Global is *defined as* the aggregate of the same
   `T(x)` values; local is one term of that aggregate. They share the identical forcing
   (`A/M/D` of the same chunk). Neither is derived from the other by an equation — they are the
   same function evaluated over the same one-element set.
8. **Same chunk/region/window:** yes. Global aggregates chunks with substrate state; the only such
   chunk is (0,-1), which is also the player's chunk (and the target chunk). The player never left
   chunk (0,-1) during the run (all 281 applied perturbations are in (0,-1)).
9. **Normalization/clamping/smoothing/visualization:** the two are sampled on the same cadence and
   share the nonlinear squash `v/(1+v)`. The only differential transform is client smoothing
   (aG vs aL) — a transient presentation effect, not a source of steady-state identity.
10. **Target/neighbor/control:** only the **target** chunk (0,-1) has valid observations. All four
    observation chunks and the control chunk are **invalid — `no substrate state at chunk`**
    (4,810 invalid observations; 962 valid, all target). No neighbor/control comparison is
    possible for this run.

---

## 7. Source-level explanation of the co-movement

Global tension and local tension were observed to rise together because, in this run, they are
**the same number**:

- Global tension is the mean of `T(x)` over all loaded substrate chunks.
- Exactly one chunk ever had a substrate state: chunk (0,-1) — the same chunk the player occupied
  and the same chunk the intervention targeted.
- Local tension is `T(x)` of the player's chunk.
- Mean over a one-element set = that element. Hence `T_global ≡ T(0,-1) ≡ T_local`.

The two names describe an *aggregate* and a *member of that aggregate*; when the aggregate has one
member they coincide. The common upward movement is simply the shared forcing: mining raises
activation (and later memory/depth) in chunk (0,-1), which raises `T(0,-1)`, which is
simultaneously the local value and the entire global value.

**Important architectural observation (not a defect for this run):** the global set is "chunks
with a substrate state", and a chunk acquires a state not only through substrate integration but
also through the display path — `TensionServerTick` line 144 calls
`getOrCreateSubstrateState(world, playerChunk)` every 40 ticks. Consequently, a player standing in
a previously-zero chunk can add a zero-state member to the global aggregate and *dilute* global
tension toward zero, while local tension moves. This did **not** manifest here only because
player chunk = target chunk. It is a real observability consideration worth recording.

---

## 8. Verdict and confidence

**Verdict: expected consequence of the implemented equations, given this run's geometry — not a
substrate-model defect and not primarily a telemetry/visualization artifact.**

- Confirmed facts:
  - Global tension is an arithmetic mean over loaded substrate chunks, recomputed each tick; it is
    not independent state.
  - In this run the substrate set contained exactly one chunk, (0,-1), which is also the player's
    and target chunk (three independent confirmations, §6).
  - Therefore global ≡ local by construction; r = 1.000000. The co-movement is mathematically
    necessary, not diagnostic of coupling.
  - Mining did occur: 276 server-observed `minecraft:stone` removals, ledger == telemetry.
  - The repaired timeout path preserved that evidence (`counts_available=true`).
- Hypotheses (not proven):
  - The 64 → 276 overshoot is caused by Baritone's quantity semantics (stone → cobblestone drop)
    rather than by a harness counting error.
  - The startup `BlockOptionalMeta` NPE was non-terminal and was absorbed before the repaired UTD
    boundary; its exact absorption path is unresolved.

**Confidence:** HIGH that the co-movement is a single-signal identity in this run (three
independent numerical confirmations). HIGH that mining and the repaired reporting are correct.
MEDIUM on the Baritone-overshoot and startup-NPE mechanics (plausible, not proven from artifacts).

**Explicit non-claims:** this single gameplay run does **not** validate the UTD theory, does not
establish that global and local tension are equivalent in general (they are equivalent only when
the loaded substrate set has one member), and does not establish causation between mining and
tension beyond the observed co-movement.

---

## 9. Corrective action

No corrective action is demonstrated as required by this inspection:

- The global/local identity is a consequence of the aggregation definition plus a one-chunk
  substrate set — the equations behave as documented. **Do not** alter substrate equations,
  coefficients, or telemetry cadence.
- The timeout/reporting behavior is correct (evidence preserved).

Two items are recorded for future (non-blocking) consideration rather than actioned here:

1. **Observability:** when only one chunk has substrate state, "global" and "local" tension are
   necessarily identical and the two HUD numbers carry no independent information. If desired,
   this could be surfaced as a UI/summary note (e.g. N_chunks alongside global tension) — a
   display-only change, not a model change.
2. **Startup-race robustness:** the `BlockOptionalMeta` resource-reload NPE warrants confirming,
   in a later run with client debug logging enabled, whether it reaches the repaired FAILED boundary
   or is absorbed by Baritone. This is a verification item, not a change to make now.

---

## 10. Limitations, invalid samples, unresolved questions

- **Single environment:** exactly one run directory (`utd-1-mining`) exists; `run_count = 1`. No
  repetition, no independent variation, no control.
- **One-chunk substrate set:** the target/observed/control comparison is impossible — all four
  observation chunks and the control chunk returned `no substrate state at chunk` (4,810 invalid
  observations, 0 valid non-target observations).
- **No OBSERVATION / RECOVERY phases:** the run FAILED inside INTERVENTION. The `report.md`
  "Recovery" block (`mean_final_activation 0.4322`, `residual_fraction_of_peak 0.9589`) is computed
  from the last intervention ticks (`recovery_start_tick = null`), **not** from a true
  post-intervention stillness phase; it must not be read as a measured recovery.
- **Movement perturbations not applied:** `experiment.jsonl` records 631 MOVEMENT perturbations
  (sprint 536, walk 95) but only 281 `perturbation_applied` events (all MINING). Movement is
  recorded but not reflected in the substrate series; whether walking should perturb the substrate
  in this protocol is unaddressed by this run.
- **Metadata gaps:** telemetry `manifest.txt` seed `-1` and `build.txt` `utd_version "dev"`
  disagree with the authoritative run metadata; the run metadata is used here.
- **Depicted tension is the server value:** this analysis uses server-side global/local values;
  the client HUD additionally applies different-rate smoothing (§6), which the artifacts do not
  capture tick-by-tick.
- **Unresolved:** exact path by which the startup `BlockOptionalMeta` NPE was absorbed; exact
  Baritone mechanism producing the 64 → 276 overshoot.

---

### One-line answer

Global tension and local tension rose together because, in this run, the loaded substrate set
contained exactly one chunk — the target/player chunk (0,-1) — so `T_global = mean{T(x)} = T(0,-1)
= T_local` is the *same* observation-model value by definition; the co-movement is a mathematical
identity, not independent coupling. Mining was real (276 server-observed stone removals), and the
repaired timeout path correctly preserved that evidence despite the run ending `FAILED`.
