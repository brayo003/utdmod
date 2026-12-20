# LIVE_REVALIDATION_PROTOCOL.md
## Decision D1 — Reproducible Live Revalidation Procedure

**Status:** PREPARED ONLY — NOT EXECUTED. Requires separate owner approval before deployment or
live execution.

**Candidate artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar`  
**Candidate SHA-256:** `d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`  
**Authoritative base procedure:** `gameplay_protocol.md` (dedicated server §10, setup §12,
shutdown §8; Baritone pairing §1).  
**Do not reuse or overwrite prior campaign worlds or prior forensic evidence.**

---

## 1. Purpose and scope

Verify in a live dedicated-server world that:

1. A column with an active durable wear claim (`durableWear > 0.0` in its
   `SpatialTrafficLedger` cell) is not restored from `DIRT`/`COARSE_DIRT` to `GRASS_BLOCK` by
   ecological recovery.
2. Rejected restoration emits no `GROUND_RESTORATION` mutation record for that column and the
   column remains road-worn/idempotent during repeated attempts.
3. The claim survives save/reload and a server restart.
4. After durable wear decays to zero, restoration becomes eligible again.
5. Unrelated unclaimed positions, `DIRT_PATH` protection, structures and other actuator behavior
   remain unaffected and no exceptions occur.

This protocol checks D1 arbitration; it does not reclassify S3-B, S3-C or S3-G campaign status.

---

## 2. Preconditions and isolation

- Use a **fresh** validation world name/seed (e.g. `world_d1_live_validation_<date>`) and a
  preserved backup of `server.properties` before editing. Never touch campaign worlds or
  `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/live_evidence/`.
- Preserve existing deployed JARs as `.bak-*` before copying the candidate. Record
  `sha256sum` of the candidate and deployed server/client JARs; require both equal
  `d6050b85a130cb917034df254b5ea8bf95a2d78632ef5332057a36464ced928b`.
- Record git branch/HEAD, `git status --short`, and hash of candidate before launch.
- Follow `gameplay_protocol.md` §1–§3 and §10 for dedicated server, client classpath/launch,
  and §12 for fresh spawn baseline/setup. Lock the clock and re-apply setup after any client
  relaunch. Keep all logs, RCON captures, telemetry and world snapshot in a new
  `live_evidence/` directory.
- Use the existing `utdserver chunkinfo <cx> <cz>` read-only command to inspect
  `[UTD-CHUNK-SPATIAL]` cells. Each cell prints `index=STAGE:exposure/wear:cursor` where the
  second value is `durableWear`. No code, configuration or world-edit command is added by this
  protocol.
- Record exact tick counter (`time query gametime` / telemetry ticks) and game time around every
  action.

---

## 3. Procedure

### Step 1 — Establish a claimed test column and a control column

1. In a fresh forest/grass area, choose test chunk `(cx, cz)` and control chunk `(ccx, ccz)`
   (at least one chunk away, not sharing cells/regions if possible).
2. Drive genuine movement passes (or `utdharness start movement` per existing harness
   procedure) repeatedly through a straight corridor inside chunk `(cx, cz)` until
   `utdserver chunkinfo cx cz` shows a target cell with `durableWear > 0.0` and the surface
   along that column has been converted by `ROAD_WEAR` (typically `GRASS_BLOCK → DIRT` or
   `DIRT_PATH`). Select the specific test column `(bx, bz)` whose local cell index
   (`SpatialTrafficLedger.cellIndexAt(bx, bz) = (floorMod(bz,16)/4)*4 + floorMod(bx,16)/4`)
   matches the claimed cell. Record the cell index, `durableWear` value and tick.
3. Choose a test column in the same chunk but a **different** cell (unclaimed, `durableWear == 0`)
   and a control column in the other chunk, both as `DIRT` if possible. Record baseline census
   and block states using the existing census script.
4. Confirm `DIRT_PATH` columns (if present) are already protected; note one for post-check.

### Step 2 — Create ecological restoration attempts over the claimed cell

1. Create real/synthetic local disturbance in the region using the existing validated pathway
   (e.g. `utdharness` forestry/mining activity or `utdserver mineat <cx> <cz> <block> <count>` as
   done in prior S3-C/S3-G runs) sufficient to move the region into degradation and then
   recovery/growing so `restoreGroundToGrass` is called on `DIRT`/`COARSE_DIRT` in the claimed
   cell. Do not edit production code or add commands during the run.
2. Keep the claimed corridor under repeated movement/road-wear passes while ecology recovery
   attempts occur (this reproduces the previous `GROUND_RESTORATION ↔ ROAD_WEAR` sequence).
3. Observe for at least a 5,000-tick window after the first recovery-stage transition, or until
   at least several restoration attempts would have been made in nearby unclaimed cells.
4. Extract causal mutation telemetry (`mutations.jsonl`/session output) and block telemetry:
   - Filter records for test column coordinates `(bx, bz)`.
   - Count `GROUND_RESTORATION` records whose `from` is `dirt`/`coarse_dirt` and `to` is
     `grass_block`.
   - Count `ROAD_WEAR` records and any repeated-category/toggling positions.
   - Compare with unclaimed test column / control column behavior.

### Step 3 — Persistence/reload check

1. With the claim still active (`chunkinfo` shows `durableWear > 0` in the test cell), execute
   `save-all flush`, verify `All dimensions are saved`, stop the server cleanly per
   `gameplay_protocol.md` §8, and wait for the process to exit.
2. Restart the same world/server with the same candidate JAR, rejoin/setup per §10.3/§12, and
   immediately re-run `utdserver chunkinfo cx cz` and block census. Confirm durable wear and the
   claim still exist after reload/restart.
3. Repeat Step 2 restoration attempts and confirm rejection still holds.

### Step 4 — Expiry / resumption check

1. Record the test cell's current `durableWear` and tick. Allow the server to run normally until
   the cell's `durableWear` decays to `0.0` (durable wear uses the existing
   6-hour-half-life spatial decay; below `WEAR_PRUNE_EPSILON = 0.5` it prunes to zero). If the
   initially created wear is high, this may require a prolonged bounded wait; preserve and
   resume the dedicated world rather than editing state or adding commands. Prefer generating
   a minimal claim just above zero/threshold if a short window is desired, while ensuring the
   claim was active during Step 2.
2. Once `chunkinfo` reports no active wear/absent ledger for the test cell, create restoration
   conditions on the test column (ensure it is `DIRT`/`COARSE_DIRT`, not `DIRT_PATH`) and
   observe recovery.
3. Confirm a `GROUND_RESTORATION` record (or block census `DIRT → GRASS_BLOCK`) for the
   previously claimed column after wear reaches zero, with no new road claim active.
4. Check an unrelated control position remains unaffected throughout and restore cleanup
   via normal shutdown §8; archive world snapshot, logs, telemetry and all command outputs.

---

## 4. Expected telemetry and equivalent evidence

| Observation | Expected during active claim | Expected after expiry |
|---|---|---|
| `[UTD-CHUNK-SPATIAL]` cell | `durableWear > 0.0` for cell containing `(bx,bz)` | `durableWear == 0.0` or ledger absent/pruned |
| `GROUND_RESTORATION` mutation records at `(bx,bz)` | **0** (restoration returns false; no write, no mutation record) | At least one restoration to `grass_block` once recovery eligibility and `DIRT`/`COARSE_DIRT` are present |
| `ROAD_WEAR` at `(bx,bz)` | Preserved/idempotent as road wear runs; no alternating `GROUND_RESTORATION` | No claim-driven re-wear after claim expiry unless new traffic occurs |
| Block at `(bx,bz)` during active claim | Stays `DIRT`/`DIRT_PATH`/road-worn state; never toggles back to `GRASS_BLOCK` by ecology | May become `GRASS_BLOCK` via permitted ecology restoration |
| Unclaimed column / control | Restoration behavior unchanged from baseline policy; `DIRT_PATH` never restored | Unchanged |
| Exceptions | **0** server exceptions attributable to D1 | **0** |

Because `restoreGroundToGrass` returns `false` without emitting a dedicated rejection audit
record, the authoritative evidence of rejection is the combination of: active `durableWear > 0`
at the cell, zero `GROUND_RESTORATION` records for that exact position during repeated attempts,
unchanged road-worn block state/census, and subsequent restoration only after wear reaches zero.
Do not fabricate or infer a mutation record that did not occur.

---

## 5. Acceptance criteria

All must hold to mark D1 live revalidation PASS:

1. Active claimed cell at `(bx,bz)` confirmed by `chunkinfo` before and during the observation
   window.
2. Zero `GROUND_RESTORATION` mutations at `(bx,bz)` while its claim is active; zero positions
   toggling between `ROAD_WEAR` and `GROUND_RESTORATION` within the test cell during at least a
   5,000-tick window.
3. Claim persists across clean save/restart and still rejects restoration afterward.
4. After wear decays to zero, restoration is observed (or eligibility proven by an accepted
   restoration when recovery conditions are present).
5. Unclaimed columns and `DIRT_PATH` protection are unchanged; structure safety checks (if a
   structure is present) pass; no server exceptions.
6. Deployed server/client JAR SHA-256 matches the approved candidate; logs/world snapshot are
   preserved; no production/config edits during live run.

Any failure of criteria 1–6 is a FAIL, reported with exact tick/position/telemetry excerpts; do
not update campaign status or claim live validation based on automated tests.
