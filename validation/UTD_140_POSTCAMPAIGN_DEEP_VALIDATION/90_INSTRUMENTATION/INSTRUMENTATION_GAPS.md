# Instrumentation gaps encountered during deep validation

These are observability failures and command-surface gaps, not (necessarily) gameplay bugs.
Each item says what could not be measured directly, what proxy was used, and the risk of
misclassification.

## IG1 — `/utdserver regions` reports live regions only, with no persisted-record view

`/utdserver regions` and `/utdserver regioninfo` are backed by `RegionManager.getRegions()`
(live region objects rebuilt from *currently loaded* chunks whose local tension is above
0.02). After the P4 clean restart, both commands returned `total=0` while
`world/data/utd_region_state.dat` still contained identities 1 and 2 (later marked
`live=0`). Teleporting into the owned chunk and waiting did not rehydrate them, because their
substrate tension had decayed below the formation threshold.

Consequences:

- "Region persistence" cannot be verified from RCON; it requires NBT inspection.
- A restart + `/utdserver regions` can look like data loss when it is actually live-region
  decay.
- There is no command to list stale/non-live records or their retention window.

## IG2 — No command exposes region substrate/ecology internals

`regioninfo` prints identity, chunks, age, maturity, state, history counters and stress, but
**not** `meanTension`, `meanDepth`, `meanMemory`, `meanActivation`, `lowTensionTicks`,
`succession.stage`, `succession.updated`, `degrade`, `recover`, `ground`, `veg`, `regen` or
`stability`. During E3/C2 the decisive fact (succession never stepped) could only be obtained
by reading `utd_region_state.dat`. A live observer cannot distinguish:

- "no disturbance" from "disturbance recorded but never consumed";
- "recovery gated at 40 low-tension ticks" from "recovery manager not registered".

A `regioninfo` extension (one line per region, including `successionUpdated`,
`lowTensionTicks`, `meanTension`) is the single highest-value instrumentation addition.

## IG3 — No road-wear metrics endpoint

`RoadWearMetrics` already maintains `mutations_attempted`, `mutations_completed`,
`invalid_surfaces_skipped`, `cells_eligible_for_wear`, `chunks_wear_processed`,
`last_update_nanos` and `max_update_nanos`, but no command reads `snapshot()`. The sampler
coverage defect (IG4) therefore had to be inferred from terrain + cell-stage reconstruction.
A `/utdserver perf` section or `/utdserver roadwear` command should print these counters; the
"invalid surfaces skipped" count alone would have flagged the grass-tuft blocking earlier.

## IG4 — No per-cell spatial-traffic dump (cursor, exposure, durable wear)

`chunkinfo` prints one aggregate `exposure`/`axisX`/`axisZ` plus `road`, not the 4×4 cell
array, and not the persisted `sampleCursor`. The cursor is written into
`chunk_tension_data.dat` (`spatialTraffic.cursor`), but no command surfaces it. Diagnosing
"only 4 of 16 column slots per cell are reachable when E=4" required source reading and
manual hash reconstruction. A dump of `cell i: exposure, durable, cursor` would make the
bounded-sampling behavior directly observable.

## IG5 — No explicit ecology-tick/heartbeat signal

There is no log line or command that says `RegionEcologyManager` stepped a region, which
region identity it stepped, or when. `succession.updated = 0` is only visible in NBT and is
ambiguous between "never stepped" and "stepped at tick 0". Registration failure was found by
source inspection (`// RegionEcologyManager.register();`); a startup line such as
`[UTD-ECOLOGY] registered` / `disabled` would have made it immediate.

## IG6 — HUD/region-count inconsistency

The action-bar HUD showed `Region 0 DORMANT 1 chunks` while `/utdserver regions` reported
`total=0` (observed in preflight/early road phase). The two surfaces derive from different
state (client HUD cache vs live region list), and neither says which is authoritative. This
invites false conclusions about region existence. At minimum the HUD should show the same
live count and a timestamp/`stale` marker.

## IG7 — Client-side failure has no artifact

Two client exits (17:16 and 17:47) produced no crash report, no `hs_err_pid`, and nothing in
syslog (dmesg is not readable by the campaign user). The failure mode is indistinguishable
from a mod-triggered exit. The campaign treats them as host OOM because the server stayed up
and the host had ~1.6 GiB free with 1.2 GiB swap in use, but this is inference, not evidence.
A wrapper that records exit code/signal and RSS high-water mark would close the gap.

## IG8 — No isolation/diagnostic build used

The campaign deliberately used the frozen candidate JAR (hash `1b5c69…cd4e`) and read-only
persisted NBT. No diagnostic fork was built, so source-line conclusions about the disabled
`RegionEcologyManager.register()` and the sampler cursor are confirmed by runtime evidence
(`succession.updated = 0`; 59 pending columns at E=4) but not by instrumented counters inside
the running JAR. This is a limitation of the evidence, not a contradiction.
