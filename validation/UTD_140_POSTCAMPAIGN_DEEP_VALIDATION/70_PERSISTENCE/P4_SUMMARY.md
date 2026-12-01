# P4 — save / stop / restart persistence

Sequence: `save-all flush` → RCON `stop` (clean shutdown, all dimensions saved) → new JVM
started from the same world directory → client reconnected → read-only checkpoint capture of
the same four boxes.

Raw: `PS_before_restart.json`, `PS_after_restart.json`.

| Box | Before | After | Verdict |
|---|---|---|---|
| Main road | 85 worn = 66 path + 19 coarse; 392 NATURAL / 28 TRAIL / 140 ROAD | identical | exact |
| Branch road | 90 worn = 71 path + 19 coarse; 968 NATURAL / 48 TRAIL / 144 ROAD | identical | exact |
| C1 lane | 25 path; 573 NATURAL / 64 INITIAL / 128 TRAIL | identical | exact |
| Forest | 36 baseline village paths, 175 dirt, 2401 NATURAL | identical | exact |
| Per-column solid diff (main) | — | **0 differences** | exact |
| Regions | identity 1 `[-78,87]`, identity 2 `[3,0]`; histories `mined 149` and `trees 2 / mined 128`; both DORMANT | identical | exact |
| Local units | `[-78,87] mining dist 2.0`, `[3,0] forestry dist 2.0` | identical | exact |
| `lowTensionTicks` / succession | 0 / HEALTHY / updated 0 | identical | exact (state preserved; manager still disabled) |

Geometry, composition, region identity, history counters and local disturbance units all
rehydrate exactly across a clean restart. **P4a (saved-data fidelity) PASS.**

## P4b — live region continuity after restart: FAIL

The two persisted regions were **not** rehydrated as live regions. Immediately after restart
`/utdserver regions` returned `total=0`. Teleporting into the owned chunk of region 1
(`chunk -78,87`, C1 lane, x=-1240) for 10 s and then into the owned chunk of region 2
(`chunk 3,0`, forest, x=55) for 8 s still returned `total=0`, with `regionIdentity=none` in
`chunkinfo`. The save file still held both records, and after the next 30 s persistence capture
they were rewritten with `live=0`.

Cause (source-confirmed): `RegionManager.refresh` rebuilds live regions only from currently
loaded substrate chunks whose `computeLocalTension(state) > 0.02`. It does not reconstruct a
live `Region` from a persisted `RegionRecord`. These two regions were already `DORMANT` with
low tension, so after the restart downtime their local tension was below the formation entry
threshold and they could not re-form. This is a **live-continuity gap**: historical records and
identity ids survive, but the region is not an active entity merely because its chunk loads.
At minimum the behaviour needs to be specified (decay vs rehydrate) and exposed (see IG1/IG2).

| Persistence claim | Verdict |
|---|---|
| Road geometry/composition survives restart | **PASS** |
| Region history, local units, identity ids survive as records | **PASS** |
| Region remains a live region after restart | **FAIL** (not rehydrated; file record later `live=0`) |
| Succession/recovery continues across restart | **NOT APPLICABLE** (manager never registered) |

