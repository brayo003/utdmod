# S3-B Run 1 — Bounded Three-Part Diagnosis

Status: **COMPLETE**
Recorded: 2026-12-03
World: `world_s3b_gate_r3` (seed `awe_live_stage3_20261122`)
Verdict for the S3-B gate: **BLOCKED / NOT EXERCISED**
Stages 1–2 and S3-A remain valid achievements; they do not establish S3-B.

This diagnosis was run before any further measured forestry batch. It is
source-first; no disturbance was generated in the treatment or control region.
The only new disturbance was an actuator test in unused chunk `(-40,-10)`,
which has no region, after the pathway and reachability questions were already
resolved.

---

## Executive result

| Part | Question | Result |
|---|---|---|
| 1 | Does a forestry event reach the degradation ladder, and is it overwritten? | **Pathway intact.** No implementation defect found. |
| 2 | Is `SEVERELY_DEGRADED` reachable from forestry under existing mechanics? | **Unreachable at achievable delivery rates.** Break-even requires ≈1.35 trees/s; observed ≈0.14 trees/s (≈9.7× short). |
| 3 | Is Baritone/harness a reliable actuator? | **Harness oak single-log chain FAILED (0/1).** Baritone itself works when driven directly through chat with an adjacent target. |

Decision rule applied: Part 2 is a verified unreachability result, so the S3-B
batch is **not** run and no coefficient is tuned. Final gate status remains
**BLOCKED / NOT EXERCISED**.

---

## Part 1 — Disturbance-to-degradation pathway

### 1.1 Source trace

| Step | Implementation | What it does |
|---|---|---|
| Player action | `PlayerBlockBreakEvents.AFTER` in `src/main/java/com/utdmod/event/TensionEvents.java` (≈115–170) | Fires for a player-caused block break. Client side returns immediately; requires `ServerWorld` + `ServerPlayerEntity`. |
| Coordinate resolution | `BlockPos pos` → `new ChunkPos(pos)` | The event is attributed to the chunk containing the broken block. |
| Event classification | `state.isIn(BlockTags.LOGS)` | Logs take the forestry/dedup branch; other blocks take `MINING`. |
| Same-tree dedup | `LOG_DEDUP_TICK_WINDOW = 200`; `isAdjacentToRecentLog(pos)` | First log of a tree is `matureTree=true`; adjacent logs within 200 ticks are `matureTree=false`, labelled `felled_log`, and counted as `blocksMined` rather than a second tree. |
| Bridge + history | `ResearchPerturbationBridge.applyForestryPerturbation(...)` then `RegionEcologyManager.recordMiningHistory(...)` | The bridge records perturbation/telemetry; `recordMiningHistory` routes the event into the ecology history. |
| Chunk → region | `RegionManager.getRegionForChunk(world, chunk)` in `RegionEcologyManager.recordHistory` | **If no region exists, `recordHistory` returns immediately.** No region is created on disturbance. |
| Region counter | `getOrCreateHistory(identity)` + `recorder.accept(regHistory)` | First log increments `treesCut`; same-tree logs and non-logs increment `blocksMined`. |
| Chunk-local stamp | `local.addDisturbance(type.weight() / REFERENCE, type)` | Adds the event energy to `LocalEcologyState.freshDisturbance` **and** the bounded `localDisturbance` memory (cap `MAX_PER_STEP = 2.0`). |
| Causal record | `WorldMutationAudit.event(..., "disturbance_recorded", ...)` | Records `disturbanceType`, `regionId`, `chunk`, `blocksMined`, `treesCut`. |
| Local ladder step | `RegionEcologyManager` local step (≈1660–1700): `consumeFreshDisturbance()` → `SuccessionModel.update(local.succession(), activeDisturbance, localRecovery, tick)` | Consumes the fresh pulse once, adds gated neighbour pressure, runs exactly one succession branch, then decays `localDisturbance` by `LOCAL_DISTURBANCE_DECAY = 0.5`. |
| Region ladder step | `successionByRegion` stepped from `countSnapshot` counter deltas | The region has its **own** `SuccessionState`, stepped from the aggregate counter deltas, not from the chunk-local state. |

### 1.2 Which unit receives the event

Both units receive it, but from different data:

- **Chunk-local:** the event's normalized energy (`weight / REFERENCE`) is added
  directly to the chunk where the block was broken.
- **Region:** the same event changes the region's history counters; the region
  step converts the counter delta back into energy and feeds the region-level
  `SuccessionState`.

There is no duplication of the six regional counters into every local chunk
(the local unit keeps one bounded disturbance accumulator plus `freshDisturbance`,
as documented in `LocalEcologyState`).

### 1.3 Does the degradation update execute?

Yes. The live evidence from the failed utd-2 cut in the treatment chunk
`(-20,-10)`, region identity 8:

- Source log (`causal_mutations/cmt-1796259579325/mutations.jsonl`):
  29 `disturbance_recorded` events — 6 `FORESTRY`, 23 `MINING` — all at
  `chunk=-20,-10`, `regionId=8`, world ticks 44654–45398.
- Semantic telemetry (`semantic_telemetry/2026-12-03T03-59-56/semantic.jsonl`),
  local scope, chunk `(-20,-10)`, session ticks 32600–33456 (offset ≈ +11 998
  between world time and session tick):
  - 55 local transitions: 19 `DEGRADE`, 9 `RECOVER`, 27 `HOLD`.
  - 19 gain steps total **+0.8931** degradation progress.
  - 9 recovery steps total **−0.8931**.
  - Peak local degradation **0.2004**; stage never left `HEALTHY`
    (max stage index 0; recovery-stage `EARLY_RECOVERY` also appeared).
  - Recovery support was **1.000** on every step in the window.

The per-event gains match the source arithmetic exactly:

- First log: energy `1.0 / 6.0 = 0.1667`; increment
  `0.1667 × 1.0 × (1 − 0.6×0.5) = 0.1167`. Observed `0.0000 → 0.1167`.
- Same-tree extra log: energy `0.12 / 6.0 = 0.020`; increment `0.0140`.
  Observed `+0.0142`, `+0.0143`, `+0.0144`.
- A whole 6-log tree can land as one accumulated pulse (observed
  `disturbance_input = 0.1867` → `+0.1283` at `t=33224`).

### 1.4 Is the update overwritten, reset, or consumed?

- `freshDisturbance` is **consumed once** by `consumeFreshDisturbance()`; it is
  not reused.
- `localDisturbance` memory is **decayed by 0.5 per local step**; it is not a
  second active input.
- `degrade()` **resets `recoveryProgress` to 0** when a new disturbance lands.
- `update()` selects exactly one branch: `energy > 0` → `DEGRADE`; else
  `support > 0 && degradation > 0` → `RECOVER`; else `HOLD`. Disturbance and
  recovery cannot both run in the same step, so recovery never overwrites a
  same-step disturbance.
- Recovery **does** overwrite the accumulated gain on the next disturbance-free
  step. That is the observed `DEGRADE → RECOVER` pattern and is the mechanism
  behind Part 2's result.

### 1.5 Does `chunkinfo` report the same variable the transition reads?

**No — this is an observational mismatch, not a simulation defect.**

- `utdserver chunkinfo` builds its `succession=...` text from
  `RegionEcologyManager.successionState(identity)` (`ServerConsoleTestCommands`
  line 284), i.e. `successionByRegion` — the **region-level** aggregate.
- The chunk-local ladder that drives surface treatment is
  `LocalEcologyState.succession()`, updated at the local step and exposed only
  through semantic telemetry (`semantic_succession_transition`, `scope=local`).
- During the utd-2 cut, `chunkinfo` for the treatment chunk could show the
  region aggregate while the local ladder was at 0.2004. The numbers are not
  interchangeable, and a `chunkinfo` "degradation=0.0000" does not prove the
  local chunk never degraded.

**Part 1 conclusion: pathway intact; no defect found.** The event is captured,
resolved to the right chunk and region, recorded in both history and the local
stamp, consumed once by the local step, and the degradation update executes.
The only defect is observational: `chunkinfo` reports the region aggregate.

An additional confirmed boundary: disturbances in a chunk with **no region** are
dropped by `recordHistory` (`region == null → return`). This was observed
directly: 49 block breaks in unused chunk `(-40,-10)` produced 49
`MINING_PERTURBATION` records but **zero** `disturbance_recorded` events.

---

## Part 2 — Is `SEVERELY_DEGRADED` reachable?

Arithmetic uses the actual implementation, not the earlier `0.167 × 0.7`
approximation.

### 2.1 Constants and per-event contribution

From `DisturbanceInterpreter` and `SuccessionModel`:

| Quantity | Value |
|---|---|
| `FORESTRY` weight | `1.0` |
| `MINING` weight | `0.12` |
| `REFERENCE` | `6.0` |
| `MAX_PER_STEP` (energy cap) | `2.0` |
| `DEGRADATION_RATE` | `1.0` |
| `STABILITY_RESISTANCE` | `0.6` |
| `MAX_PROGRESS` | `4.0` |
| `SEVERELY_DEGRADED` threshold | `degradationProgress ≥ 3.0` |
| `RECOVERY_RATE` | `0.25` |
| `RECOVERY_DEGRADATION_RELIEF` | `0.7` |
| `RECOVERY_MIN_LOW_TENSION_TICKS` | `40` |
| `CHUNK_STRAINED_THRESHOLD` | `0.35` |
| `UPDATE_INTERVAL_TICKS` | `4` (local scheduling; observed cadence below) |

Per event at the observed stability ≈0.5:

- First log of a tree: `0.1667` energy × `0.7` = **+0.1167** progress.
- Each additional same-tree log: `0.02` energy × `0.7` = **+0.0140** progress.
- A 6-log tree: `0.1667 + 5×0.02 = 0.2667` energy ≈ **+0.1867** progress
  (best case; the observed run averaged less).
- Non-log block: `0.02` energy → **+0.0140**.

### 2.2 Observed run (6 trees, 19 gain steps)

From `diagnosis_part2_arithmetic.json`:

| Quantity | Observed |
|---|---|
| Trees in window | 6 |
| Total local degradation gain | `+0.8931` |
| Gain per tree | `≈ +0.1489` |
| Total recovery drain | `−0.8931` over 9 `RECOVER` steps |
| Full recovery step drain (when progress > 0.15) | mean `−0.1598` (`−0.162`, `−0.161`, `−0.161`, `−0.1552`) |
| Peak local degradation | `0.2004` |
| Recovery support | `1.000` on every step |
| Local step cadence | mean `15.85` ticks, median `16` → `1.262` steps/s at 20 tps |
| Observed tree delivery | `6 / 42.8 s ≈ 0.140` trees/s |

The recovery step follows `recover()` exactly:
`increment = 0.25 × support × regenerationPotential ≈ 0.232`; degradation
relief `= 0.232 × 0.7 ≈ 0.162`.

### 2.3 Reachability inequality

A full recovery step removes `0.1598`; one average tree adds `0.1489`.
Therefore a tree must arrive at least every:

`0.1598 / 0.1489 = 1.073` local steps

break-even rate:

`1.073 × 1.262 steps/s ≈ 1.354 trees/s`

Observed rate is `0.140 trees/s`, so the required rate is **≈9.7×** the observed
rate. Equivalently, the observed delivery is `≈0.14 / 1.354 ≈ 10%` of
break-even.

Even with **zero recovery**, reaching 3.0 requires:

- `3.0 / 0.1489 ≈ 20.2` average trees, or
- `3.0 / 0.1867 ≈ 16.1` best-case 6-log trees.

In the measured run, recovery wiped the gain before the next tree: peak was
`0.2004`, never above `EARLY_DISTURBANCE` (the local stage stayed `HEALTHY`
because 0.2004 < 1.0; `chunkinfo`'s region aggregate also read 0.0000).

### 2.4 Qualification, activation, ordering, caps

- **Qualification:** only player-caused `PlayerBlockBreakEvents.AFTER`; server
  side; a region must already exist; logs count as forestry (first log) or
  mining (same-tree extras); other blocks count as mining.
- **Recovery activation:** support is zero until `40` consecutive low-tension
  region steps; at `REGION_STEP = 4` that is at least `160` ticks (8 s) before
  support can become nonzero. After that,
  `support = clamp(1 − meanT / 0.35, 0, 1)`. In the observed window `meanT` was
  low enough that support was exactly `1.000`.
- **Ordering:** `DEGRADE` wins any step with fresh energy and resets
  `recoveryProgress`; recovery only runs on a later energy-free step.
- **Caps:** `MAX_PER_STEP = 2.0` energy per local step (not binding; a 6-log
  tree is 0.267); `MAX_PROGRESS = 4.0`; stage mapping with `0.25` hysteresis.
- **No reset/overwrite bug:** the gain is real and then legitimately removed by
  the recovery branch; nothing is silently zeroed.

**Part 2 conclusion: `SEVERELY_DEGRADED` is UNREACHABLE under existing
mechanics with the available forestry actuator at achievable delivery rates.**
This is a rate result, not a logical impossibility: a sustained rate above
≈1.35 trees/s (or 16–21 uninterrupted trees between recovery steps) would cross
3.0. No coefficient was changed to make it reachable.

---

## Part 3 — Baritone / harness actuator isolation

Location: unused forest chunk `(-40,-10)`, `regionIdentity=none`, far from
treatment identity 8 and control identity 13. This was an actuator test, not an
ecological experiment.

### 3.1 Required chain

| Link | Harness oak single-log test |
|---|---|
| Task started | **YES** — `utd-3-mining` started 06:19:09, target `(-40,-10)` |
| Target selected | **YES** — Baritone `MineProcess`: “Have 48 valid items” at 06:20:10 |
| Block broken | **NO** — server timeout at 06:23:09: `intervention exceeded 3600 ticks ... observed_removals=0 counts_available=false` |
| Block coordinates recorded | **NO** — zero `MINING_PERTURBATION` / `disturbance_recorded` for the oak task |
| Target chunk confirmed | **YES** — target chunk `(-40,-10)` |

The harness oak chain therefore **FAILS at “block broken”**. During the
intervention the client log contains no A* / path-calculation output at all;
the MineProcess accepted its candidate set but never started a path.

### 3.2 Isolation: Baritone itself is not inert

- `#set pauseOnLostFocus false` is rejected by this build:
  “Error at argument #1: Expected a valid setting”. The earlier attempted
  focus fix was a no-op.
- Chat `#goto -629 68 -146` moved the player ≈2.2 blocks
  (`-630.523,68,-146.954` → `-628.701,68,-145.702`). Pathing works.
- Chat `#mine minecraft:birch_log` ran the full chain: **49**
  `MINING_PERTURBATION` records, e.g. tick 183308 at `(-629,69,-152)`,
  `chunk=-40,-10`, `prev=block.minecraft.birch_log`; later breaks at
  `(-639,72,-158)` also `chunk=-40,-10`. Coordinates and chunk were recorded.
- Limitation: Baritone 1.10.4's `#mine` has no count argument, so this direct
  test was **not** bounded to one log. It is actuator-chain evidence only; it is
  not a measured single-log intervention and is not S3-B data.
- The 49 birch breaks produced **zero** `disturbance_recorded` events because
  chunk `(-40,-10)` has no region. This both confirms the Part 1 region gate and
  confirms the test did not contaminate the measured regions.

### 3.3 Interpretation

- Baritone pathing and mining are functional when driven through chat with a
  reachable/adjacent target.
- The **client-linked harness actuator path** is not reliable for the oak
  single-log task: it accepts the task and selects candidates, then never starts
  a path. Root cause is not established; it is not a jar-pairing failure (chat
  mining works with the active 1.10.4 jar), and it is not the invalid
  `pauseOnLostFocus` setting.
- The harness path is the one S3-B depends on, so the actuator is **not
  verified** for S3-B. This alone would keep the gate BLOCKED even if Part 2
  had been reachable.

### 3.4 Protocol check

- `gameplay_protocol.md` troubleshooting note “use api+standalone 1.10.4” was
  checked. The active client loads Baritone 1.10.4 and chat-driven mining works,
  so the observed harness failure is above the jar-pairing layer. The standalone
  jar was not introduced, because doing so would change the measured actuator
  setup without addressing the observed failure mode.
- The game window was the correct 854×480 client; `chat.sh` activates and clicks
  it, and raw `W` movement worked, so focus/key delivery is not the cause.

---

## Decision and verdict

| Decision input | Result |
|---|---|
| Disturbance path broken? | No — intact. |
| Severe degradation unreachable? | **Yes — verified under existing mechanics.** |
| Both mechanisms verified? | No. |
| Actuator verified for S3-B? | No — harness oak chain 0/1. |

Per the decision rule: severe degradation is unreachable, so **no S3-B batch is
run and no tuning is performed**. Either-way, the actuator is unresolved, so the
gate cannot be exercised.

**S3-B verdict: BLOCKED / NOT EXERCISED.**

Stages 1–2 and S3-A remain valid achievements. They do not establish S3-B. No
campaign threshold, coefficient, decay, mining, forestry, aspect or S-channel
parameter was changed. `mob_conditioning_enabled` remains false; the S-channel
remains disabled. Run 1 stops here; no Run 2 was started.

---

## Evidence index

| File | Content |
|---|---|
| `diagnosis_part2_arithmetic.json` | Exact Part 2 extraction from semantic telemetry |
| `S3B_REGION_ESTABLISHMENT.md` | Corrected treatment/control/stray record |
| `census_T0_identity8_13.json` | Fresh baseline census (treatment 8, control 13) |
| `census_T0_identity8_13_raw.json` | Raw Amulet full-chunk census output |
| `census_T0.json` | Preserved pre-correction 64-column census (historical; not a current baseline) |
| `client_gate_r3d.log` | Clean-restart client log, Baritone tests |
| `runtime/server/utd_logs/causal_mutations/cmt-1796259579325/mutations.jsonl` | 29 utd-2 disturbance records; 6 FORESTRY / 23 MINING |
| `runtime/server/utd_logs/semantic_telemetry/2026-12-03T03-59-56/semantic.jsonl` | Local and region succession transitions |
| `runtime/server/logs/gate_r3_server3.log` | Harness timeout line for `utd-3-mining#3` |
