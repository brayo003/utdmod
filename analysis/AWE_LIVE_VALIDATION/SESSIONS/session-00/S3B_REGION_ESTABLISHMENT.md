# S3-B Region Establishment Record — world_s3b_gate_r3

Status: **CORRECTED / CURRENT**
Recorded: 2026-12-03
World: `world_s3b_gate_r3` (fresh disposable world, `allow-cheats=true`)
Seed: `awe_live_stage3_20261122`
Spawn: `-286, 64, -152`
Biome: `minecraft:forest` (verified in-client and with `execute if biome`)

This file replaces an earlier, stale record that used treatment `(-18,-10)`
identity `3` and control `(-20,-10)` identity `6`. Those values no longer describe
the live world and are not a valid basis for a measured batch. The earlier
baseline census is preserved unchanged as `census_T0.json` (historical evidence,
64-column RCON sample); it is **not** relabelled and **not** the current baseline.
The current baseline is `census_T0_identity8_13.json`.

## Amendment in force

`analysis/AWE_LIVE_VALIDATION/AMENDMENT_A1_MOVEMENT_GAIN.md`
- `MOVEMENT_IMPULSE_SCALE = 2.0` (walk 0.0030, sprint 0.0044, swim 0.0040, elytra 0.0070)
- `MOVEMENT_MIN_DISPLACEMENT_SQ = 0.0004` (0.02 blocks/tick = 0.4 m/s detection floor)

Movement-only amendment. No decay, mining, forestry, threshold, aspect or
S-channel parameter was changed.

## Live region assignment

Values captured from `utdserver regioninfo` / `utdserver ecology` after the
graceful restart that preserved the regions.

| Unit | Chunk | Identity | Chunks | State | Mean T | Maturity | Age | Gate role |
|---|---|---|---|---|---|---|---|---|
| Treatment | `(-20, -10)` | **8** | 15 | `GROWING` | 0.1139 | 0.4411 | 8628 | treatment |
| Control | `(-28, -14)` | **13** | 1 | `DORMANT` | 0.1683 | 0.1680 | 6128 | control |
| Stray | `(-24, -14)` | **10** | 1 | `DORMANT` | 0.1692 | 0.1689 | 6423 | not a gate unit |

Treatment identity 8 members (15):
`(-24,-10) (-23,-10) (-22,-10) (-21,-11) (-21,-10) (-21,-9) (-20,-12)
(-20,-11) (-20,-10) (-20,-9) (-19,-11) (-19,-10) (-18,-10) (-18,-9) (-18,-8)`.

History at record: treatment `trees=6 mined=23`; control and stray `trees=0
mined=0`. The treatment history is the residue of the failed utd-1/utd-2
attempts; it is recorded as-is, not zeroed or relabelled.

## Harness coordinate mapping

The harness control offset is `-8, -4` relative to the treatment chunk:

- treatment `(-20, -10)`
- control `(-20 - 8, -10 - 4)` = `(-28, -14)` = identity 13

Do not use the old `(-18,-10)` / `(-20,-10)` pairing: the old "control" is inside
the current treatment region.

## Restart persistence method

Regions are formed while their substrate tension is above the `0.02` formation
floor. A region created and then left below that floor in the same session can
disappear on reload; a region whose tension is above the floor persists.

Observed procedure that preserved both gate regions:

1. Keep the treatment/control chunks loaded and above the formation floor.
2. Issue a graceful server `stop` (not a kill).
3. Restart the same world.
4. Verify with `utdserver regioninfo`: identity 8 retained 15 chunks; identity
   13 retained 1 chunk; stray identity 10 also retained.

After restart, reapply the mandatory player kit/effects (`gameplay_protocol.md`
§10.3) and re-verify `allowBreak=true` before any mining.

## Current baseline census

`census_T0_identity8_13.json` — exact Amulet saved-world census, 256 columns per
chunk, after `save-all flush`. Raw output: `census_T0_identity8_13_raw.json`.

| Metric | Treatment `(-20,-10)` id 8 | Control `(-28,-14)` id 13 |
|---|---|---|
| Columns | 256 | 256 |
| Surface Y range | 62–70 | 66–70 |
| Grass block | 169 | 68 |
| Coarse dirt | 16 | 12 |
| Dirt | 8 | 8 |
| Grass path (1.20.4 `dirt_path`) | 61 | 17 |
| Sand | 0 | 151 |
| Logs (remaining) | 25 (12 oak, 13 birch) | 11 oak |
| Covers | short grass 27, fern 6, moss 3, flowers 7 | short grass 7, moss 4, flowers 4 |

Two torch columns in the treatment are counted as ground by the census script;
treat them as artifacts. The control is a mixed grass/sand shoreline, not a pure
forest floor; this is recorded as a comparability caveat, not corrected by
changing any parameter.

## Baritone configuration at record

- Movement-only region establishment used `allowBreak=false`, `allowPlace=false`.
- The isolated actuator diagnosis later required `allowBreak=true` for mining;
  current live state is `allowBreak=true`, `allowPlace=false`.
- `pauseOnLostFocus` is **not a valid setting** in Baritone 1.10.4 (the command
  returns "Expected a valid setting"). Do not rely on it.
- Actuator diagnosis: see `S3B_DIAGNOSIS_RUN1.md`. The harness oak single-log
  chain failed 0/1 in unused chunk `(-40,-10)`; direct chat-driven mining of an
  adjacent birch target completed the chain. The S3-B gate remains BLOCKED /
  NOT EXERCISED.

## Evidence

- `S3B_DIAGNOSIS_RUN1.md` — three-part diagnosis and gate verdict.
- `census_T0_identity8_13.json` — current baseline census.
- `census_T0_identity8_13_raw.json` — raw Amulet output.
- `census_T0.json` — preserved pre-correction census (historical only).
- `screenshots_gate/` — arrival, F3 biome, patrol screenshots.
- `runtime/server/logs/gate_r3_server3.log` — region discovery, restart and
  harness timeout lines.
- `utdserver regioninfo` / `utdserver ecology` output captured in the session
  transcript (2026-12-03).
