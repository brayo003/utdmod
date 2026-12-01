# Phase 9 — Movement Live Validation

**Status:** PASS (live Fabric server)
**Artifact:** `utdmod-1.3.jar`, SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**Server:** disposable Fabric 1.20.4 server, game port 25565, RCON 25585, flat grass test platform at y=95, player feet y=96.

All values in this report are **[measured]** from the real server unless marked
**[interpretation]**.

---

## 1. Method

A genuine protocol client (mineflayer) walked a straight east–west line at ordinary walking
speed. The route crossed three chunks. The target chunk was fully traversed edge to edge.

- One pass: teleport to `x=794.5`, walk west for 7.5 s to about `x=759.8` (≈34.7 blocks).
- Two passes: repeat the identical route a second time.
- Negative control: a separate fresh corridor, one pass only.
- Block verification: independent scan of the target chunk for `dirt_path`.

Exposure and eligibility were read through `utdserver chunkinfo` after each run. Block counts
were obtained by scanning the world, not by trusting the mod's log.

## 2. Positive control — two passes

| Measurement | Value |
|---|---:|
| Chunk | `48,12` |
| Passes | 2 |
| Exposure after both passes | **31.765** |
| Threshold | 31.0 |
| `eligible` | **true** |
| `dirt_path` blocks in chunk | **8** |
| Path coordinates (y=95, z=200) | x = 768, 770, 772, 774, 776, 778, 780, 782 |

The world scan independently reported `dirt_path: 8` with those coordinates. This is a real
Minecraft block mutation, not telemetry.

## 3. Negative control — one pass

| Measurement | Value |
|---|---:|
| Chunk | `19,12` |
| Passes | 1 |
| Exposure | **15.918** |
| Threshold | 31.0 |
| `eligible` | **false** |
| `dirt_path` blocks in chunk | **0** |

The same route length and speed that produces half the exposure of two passes does not form a
path. This establishes that the mechanic is not triggered by merely standing on or crossing a
block once.

## 4. Additional positive observation

A 90-second paced route produced **21 `dirt_path` blocks** across the walked corridor and
non-zero exposure. This confirms the model works over a longer ordinary route, not only the
two-pass calibration case.

## 5. Persistence and decay

- Exposure is persisted in chunk NBT; after a server stop/restart the previously walked chunks
  still reported exposure (for example `chunk 15,12 = 66.679`, `chunk 16,12 = 44.127` after a
  later session), while untouched chunks stayed at 0.
- A later read of `chunk 48,12` after several minutes showed **26.701**, below the 31.765 it had
  at creation. This is consistent with the configured 30-minute half-life.
- Path blocks remained after chunk unload, restart and re-entry.
- Two passes on a fresh corridor after the threshold change produced the 8 paths above; the
  behavior is reproducible, not a one-off.

## 6. What was not tested live

| Item | Status | Reason |
|---|---|---|
| Sprint-only corridor | NOT TESTED live | The ledger uses block distance, so sprint and walk deposit the same exposure; headless tests cover the amount selection. Live sprint was not run separately to avoid claiming more than measured. |
| Alternating walk/sprint | NOT TESTED live | Same reason. |
| Route separation across many adjacent corridors | NOT TESTED live | One positive and one negative corridor were tested; headless tests cover chunk-local separation. |
| Natural terrain / invalid surfaces | NOT TESTED live | The validation platform is flat grass; surface filtering is covered by existing actuator tests. |
| Graphical observation of the path | See `PHASE9_GRAPHICAL_CLIENT_VALIDATION.md` | Separate gate. |

## 7. Interpretation

**[interpretation]** The live result supports the diagnosis: a single pass deposits about
15.9 block-distance units in a fully crossed chunk, two passes about 31.8, and the gate at 31.0
separates them. Because the ledger stores distance rather than per-tick activation, repeated
ordinary use accumulates instead of saturating. The negative control shows the mechanism is not
a generic "player was here" painter.

The live test does not establish that every route shape, surface or sprint composition forms a
path. Those remain bounded limitations, not claims of universality.

## 8. Evidence

- `evidence/logs/two_pass_new_threshold_first.log`
- `evidence/logs/two_pass_new_threshold_second.log`
- `evidence/logs/scan_two_pass_new_threshold.log`
- `evidence/logs/single_pass_negative_control.log`
- `evidence/logs/scan_single_pass_negative.log`
- `evidence/logs/chunkinfo_after_restart.log`
- `evidence/logs/scan_paths_after_pace.log` (90-second route)
