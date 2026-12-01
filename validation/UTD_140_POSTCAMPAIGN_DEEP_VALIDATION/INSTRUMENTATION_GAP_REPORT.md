# UTD 1.4.0 — Instrumentation Gap Report

**Candidate:** `utdmod-1.4.0-road-ecology.jar` (SHA-256 `1b5c695e…846cd4e`)
**Campaign:** post-campaign deep validation, 2026-11-17
**Scope:** observability of the candidate as shipped. No diagnostic build was used; all
findings come from the frozen JAR, its logs, RCON commands and read-only saved data.

This report lists every point where the campaign could not measure a behaviour directly, what
proxy was used instead, the risk of misclassification, and the smallest change that would close
the gap. Gaps are ordered by how much they obstruct acceptance.

---

## Summary

| ID | Gap | Priority | Blocked/changed conclusion |
|---|---|---|---|
| IG1 | `/utdserver regions` shows live regions only; persisted records invisible | **High** | P4b initially looked like data loss |
| IG2 | No command exposes substrate/ecology internals (`meanTension`, `lowTensionTicks`, `succession.updated`, …) | **High** | D1/E3/E4 required NBT inspection |
| IG3 | No road-wear metrics endpoint despite `RoadWearMetrics` counters | **High** | sampler/decoration causes inferred, not observed |
| IG4 | No per-cell traffic dump (cursor, exposure, durable wear) | **Medium** | cursor-coverage math reconstructed from source |
| IG5 | No ecology registration/heartbeat signal | **High** | disabled manager found only by source + bytecode |
| IG6 | HUD region count can disagree with `/utdserver regions` | **Medium** | ambiguous region existence |
| IG7 | Client-side death has no artifact (no exit code, RSS high-water, coredump) | **Medium** | host-OOM inference, not evidence |
| IG8 | No instrumented/diagnostic build; source conclusions not confirmed by in-JAR counters | **Low** (deliberate) | conclusions rest on runtime + bytecode |

---

## IG1 — Live-only region command hides persisted records

**What is missing.** `/utdserver regions` and `/utdserver regioninfo` are backed by
`RegionManager.getRegions()`, which contains only regions rebuilt from currently loaded chunks
whose local tension exceeds the 0.02 formation threshold. There is no command to list
`utd_region_state.dat` records, their `live` flag, `lastSeenTick` or retention window.

**What happened.** After the clean restart, both commands returned `total=0` even though the
save file still held identities 1 and 2. Teleporting into the owned chunks did not change the
result, and the next persistence capture rewrote the records with `live=0`. Without reading NBT
this is indistinguishable from data loss.

**Proxy used.** `nbtlib` read of `world/data/utd_region_state.dat` (read-only), plus
`chunkinfo` for `regionIdentity`.

**Risk.** An operator or future validation can report "regions do not persist" when the records
do persist and only live continuity is missing. Conversely, a real record loss could be
mistaken for normal decay.

**Recommendation.** Add `/utdserver regions [all|live|stale]` and print one line per record:
`identity, world, chunks, state, live, lastSeenTick, age`. Keep `regions` defaulting to live for
compatibility, but make the total line say `live=N records=M`.

---

## IG2 — No region substrate/ecology internals in any command

**What is missing.** `regioninfo` prints identity, chunks, age, maturity, state, history
counters and stress, but not:

- `meanTension`, `meanDepth`, `meanMemory`, `meanActivation`
- `lowTensionTicks`
- `succession.stage`, `succession.updated`, `degrade`, `recover`, `ground`, `veg`, `regen`,
  `stability`
- local unit `type`, `disturbance`, `lastUpdate`

**What happened.** During E3/C2 the decisive fact — that the disturbance was recorded but never
consumed — could only be established by reading `utd_region_state.dat`. A live observer cannot
distinguish:

- "no disturbance" from "disturbance recorded but never interpreted";
- "recovery gated at 40 low-tension ticks" from "the recovery manager is not registered".

**Proxy used.** Read-only NBT inspection after each checkpoint.

**Risk.** High. Without NBT, the campaign would have reported E3 as "no observable effect" and
might have classified it INCONCLUSIVE instead of FAIL with a root cause. The distinction
between a threshold miss and a disconnected subsystem depends entirely on this gap.

**Recommendation.** Extend `regioninfo` (and a compact per-region line in `regions`) with:
`meanTension`, `lowTensionTicks`, `successionUpdated`, `stage`, `degrade`, `recover`, `ground`,
`veg`. This is the single highest-value instrumentation change.

---

## IG3 — Road-wear metrics exist but are not exposed

**What is missing.** `RoadWearMetrics` already maintains:

`movementSamples`, `cellsUpdated`, `cellsEligibleForWear`, `mutationsAttempted`,
`mutationsCompleted`, `invalidSurfacesSkipped`, `chunksWearProcessed`, `lastUpdateNanos`,
`maxUpdateNanos`.

No command or log line reads `snapshot()`.

**What happened.** The sampler-coverage defect (D2) and decoration shadowing (D3) were inferred
from block censuses and source reading. `invalidSurfacesSkipped` would have shown thousands of
rejected mutation attempts immediately; `mutationsCompleted / mutationsAttempted` would have
quantified sampling loss per chunk.

**Proxy used.** Per-column reconstruction: expected composition vs actual block, cell stage
from `chunk_tension_data.dat`, pending/blocked counts.

**Risk.** Medium–high: the diagnosis is correct but the causal split between "never sampled"
and "sampled but ineligible" is inferred, not counted.

**Recommendation.** Add `/utdserver roadwear [reset]` printing the snapshot, and include it in
`/utdserver perf`. Log a 1-hour `[UTD-ROADWEAR]` line alongside `[UTD-PERF]`.

---

## IG4 — No per-cell spatial-traffic dump

**What is missing.** `chunkinfo` prints one aggregate `exposure`, `axisX`, `axisZ`, `corridor`
and `road` per chunk. It does not print the 4×4 cell array, the persisted `sampleCursor`, or
per-cell durable wear. The cursor is written to `chunk_tension_data.dat`
(`spatialTraffic.cursor`) but not surfaced by any command.

**What happened.** Diagnosing "a cell can reach only 4 of 16 slots when E=4" required reading
`GrassWearActuator`, `SpatialTrafficLedger` and `RoadWearModel`, then reconstructing the cursor
arithmetic and checking it against pending counts.

**Proxy used.** Source math + per-chunk pending counts. The predicted pattern (E=4 worst, E=8
worst on the arc) matches the observations, but the cursor value itself was never read live.

**Risk.** Medium: an operator cannot see *why* a cell is not wearing, and a future regression in
cursor handling would be invisible.

**Recommendation.** Add `/utdserver chunkinfo <x> <z> cells`: one line per cell with
`index, exposure, durable, stage, cursor`. Also print `cursor=` in the aggregate line.

---

## IG5 — No registration or ecology-heartbeat signal

**What is missing.** Nothing at startup or runtime states whether `RegionEcologyManager` /
`TensionSpawnEcology` are registered, which region a step processed, or that a step occurred.
The only trace is the absence of data.

**What happened.** The disabled managers were found by source inspection (`UTDMod.java:88-89`)
and confirmed by bytecode (`javap` shows no `invokestatic ...register`). `succession.updated=0`
is ambiguous between "never stepped" and "stepped at tick 0".

**Proxy used.** Source + candidate bytecode + persisted zero fields.

**Risk.** High: a release-blocking subsystem can be absent with no operator-visible signal. This
is exactly the failure mode that made the prior campaign's ecology conclusions unreliable.

**Recommendation.** Log one line at startup:
`[UTD-ECOLOGY] RegionEcologyManager=registered TensionSpawnEcology=registered`. Add a periodic
(or per-step trace) `[UTD-ECOLOGY] step region=<id> tick=<n> updated=<n> stage=<stage>` behind
the existing trace flag. Add `/utdserver ecology` status.

---

## IG6 — HUD and command region counts can disagree

**What is missing.** The action-bar HUD derives its region display from a client-side cache;
`/utdserver regions` reads live server state. During early phases the HUD showed
`Region 0 DORMANT 1 chunks` while the command reported `total=0`. Neither surface says which is
authoritative or how old its data is.

**Proxy used.** Treated the server command as authoritative for all measurements; HUD used only
for screenshots.

**Risk.** Medium: invites false conclusions about region existence and persistence, especially
right after a restart or teleport.

**Recommendation.** Make the HUD show the same live/recorded counts as the command, with a
`stale` marker and the tick/timestamp of the last server update. At minimum, distinguish
"no live region" from "client cache not yet synced".

---

## IG7 — Client failures leave no artifact

**What is missing.** Two client processes exited abruptly (17:16 and 17:47) with no crash
report, no `hs_err_pid`, no OOM line in the accessible logs, and no recorded exit code or RSS
high-water mark. `dmesg` was not readable by the campaign user.

**What happened.** The campaign inferred host memory pressure because the server stayed up and
the host had little free RAM. That is a plausible inference, not evidence.

**Proxy used.** Process observation, server-side continuity, relaunch with lower heap/render
distance.

**Risk.** Medium: a mod-triggered client exit could be misattributed to the host, or vice versa.

**Recommendation.** Wrap the client launch in a supervisor that records exit code, signal, peak
RSS (`/proc/<pid>/status` `VmHWM` sampling or `wait4` rusage) and stdout/stderr. Optionally add
`-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=...`.

---

## IG8 — No instrumented build; conclusions rest on runtime + bytecode

**What is missing.** The campaign used the frozen candidate JAR and read-only persisted NBT by
design; no diagnostic fork with additional counters was built. Therefore:

- D2 (cursor coverage) is derived from source math plus pending counts, not from a live
  cursor/slot histogram.
- D1 (disabled manager) is confirmed by bytecode absence of the `register` call and by zero
  `succession.updated`, not by an in-JAR "manager disabled" counter.
- D3 (decoration blocking) is confirmed by block census + `blocked:*` reconstruction, not by
  `invalidSurfacesSkipped`.

**Proxy used.** As above.

**Risk.** Low for the conclusions drawn (they are consistent across source, bytecode and
runtime), but the evidence is indirect. A future campaign should use a separately identified and
separately hashed diagnostic build to count these directly.

**Recommendation.** If a diagnostic build is permitted, add the IG3/IG4/IG5 counters to it and
hash it separately. Never mix its measurements with the frozen candidate's.

---

## What the existing instrumentation did well

- `[UTD-PERF]` windows and `tick query` made P3 cheap and reliable (60 s per window).
- `chunkinfo` exposure/axis values were enough to prove traffic attribution on the protection
  lane and C1 lane.
- `regioninfo` history counters correctly showed `treesCut`/`blocksMined`, which localized the
  failure to the succession step rather than the event recorders.
- `chunk_tension_data.dat`/`utd_region_state.dat` are well-structured and readable; the
  persistence layer is diagnosable even without commands.
- Read-only checkpoint capture (world files + RCON) never perturbed the experiment.

---

## Priority order for the next iteration

1. **IG2 + IG5** — expose succession internals and registration/heartbeat. These directly
   distinguish "disabled" from "no disturbance" and are prerequisites for any ecology
   acceptance.
2. **IG3 + IG4** — expose road-wear counters and per-cell cursor/durable state. These turn the
   continuity diagnosis from inference into measurement.
3. **IG1** — persisted-record view. Needed to specify and test live-region continuity.
4. **IG6** — reconcile HUD and command state.
5. **IG7** — client supervisor artifact.
6. **IG8** — optional separate diagnostic build.
