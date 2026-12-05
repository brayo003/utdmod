# S4-B / S4-C — Persistence across server restart & save-reload

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (bounded checkpoint batch)
**Date:** 2026-12-05
**Server:** Fabric dedicated server, `utdmod 1.4.0-road-ecology`, `world_run1_s3b`, seed `20261205`
**World:** region identity=1 only (single region present)
**Evidence level:** LIVE OBSERVED (RCON on running server) + TELEMETRY CORROBORATED (server log)

## Procedure actually executed

1. Live dedicated server (PID 303083) running `world_run1_s3b`, 0 players, RCON responsive.
2. Captured pre-restart snapshot of region identity=1 and its 5 member chunks.
3. `/save-all flush` (atomic persistence via `[UTD-PERSIST] atomic_save_ok`).
4. Clean `stop` via RCON (NOT kill). Confirmed PID 303083 exited, `Thread RCON Listener stopped`.
   `utd_region_state.dat` flushed 08:18 (1350 bytes, SHA-256 `a94554a9…2096be15`).
5. Restarted server with identical config (PID 345226), boot `Done (14.569s)`.
6. Captured post-restart snapshot of the same region and chunks immediately after reload.

Raw evidence:
- `RAW/S4_pre_restart_rcon.txt`, `RAW/S4_pre_restart_chunks.txt`, `RAW/S4_pre_shutdown_serverlog_tail.txt`
- `RAW/S4_post_restart_rcon.txt`, `RAW/S4_post_restart_chunks.txt`
- `CHECKSUMS/S4_evidence.sha256`

## Field-by-field comparison — region identity=1

| Field | Pre-restart | Post-restart | Result |
|---|---|---|---|
| ephemeralId | 1 | 1 | preserved |
| identity | 1 | 1 | preserved |
| world | minecraft:overworld | minecraft:overworld | preserved |
| chunks | 5 | 5 | preserved |
| members | `-31,24 -30,23 -30,24 -30,25 -29,24` | `-31,24 -30,23 -30,24 -30,25 -29,24` | preserved |
| centroid | -30.00,24.00 | -30.00,24.00 | preserved |
| state | DORMANT | DORMANT | preserved |
| trees (history) | 5 | 5 | preserved |
| mined (history) | 100 | 100 | preserved |
| stress | 0 | 0 | preserved |
| age | 2134 | 2192 | advanced monotonically (+58), no regression |
| maturity | 0.2737 | 0.2764 | advanced, consistent |
| succession stage | HEALTHY | HEALTHY | preserved |
| degradation | 0.0000 | 0.0000 | preserved |
| ground | 0.3392 | 0.3392 | preserved (exact) |
| vegetation | 0.9787 | 0.9787 | preserved (exact) |
| regeneration | 1.0000 | 1.0000 | preserved |
| stability | 0.4776 | 0.4776 | preserved (exact) |

## Field-by-field comparison — substrate (treated chunk -30,24)

| Field | Pre-restart | Post-restart | Result |
|---|---|---|---|
| A | 0.000000 | 0.000000 | preserved |
| M | 0.503328 | 0.504974 | preserved (small drift) |
| D | 0.164855 | 0.167880 | preserved (small drift) |
| B | 0.332901 | 0.334723 | preserved (small drift) |
| S | 0.500000 | 0.500000 | preserved (exact) |
| T | 0.131773 | 0.132510 | preserved (small drift) |
| coupling GM/GD/GS | 0.607902 / 0.959239 / 0.756911 | 0.607798 / 0.959240 / 0.756887 | preserved |
| spatial INITIAL_WEAR | `1=20.443/20.443`, `9=23.359/23.359` | `1=20.443/20.443`, `9=23.359/23.359` | wear magnitude preserved (exact) |

Small substrate drift is consistent with continued ecological integration during ~26 s of live ticks
between reload and observation; it is NOT a reset.

## Quantities deliberately NOT persisted (runtime accumulators)

`[UTD-ECOLOGY]` runtime globals reset at each server start (by design — they are process-lifetime counters):
region_steps 4424→129, local_succession_updates 8840→250, blocks_applied 283→11,
last_processed_tick 17696→516. These are telemetry counters, not ecological state.

## Verdicts

**S4-B (Persistence across server restart): PARTIAL PASS.**
The persistence mechanism is PROVEN for the single region that exists in this world: identity,
chunk membership, state, ecological succession vector, substrate fields, spatial wear magnitude,
and history counters were all restored across a clean stop/restart; no field reverted to default;
timestamps advanced monotonically; history counters were not reset.
NOT fully satisfied because S4-B requires a **four-region matrix** (R1 GROWING recently disturbed,
R2 DORMANT 5000+ ticks, R3 STRAINED, R4 ANCIENT mature). This world contains only ONE region
(state=DORMANT). R1/R3/R4 were therefore not exercised. → satisfies all acceptance bullets
for the region present; the multi-state matrix is UNRESOLVED pending worlds that develop those states.

**S4-C (Persistence vs initialization): PASS.**
After save/reload the chunk/region retained its EVOLVED state (age=2134→2192, history
trees=5/mined=100, maturity=0.2737, full succession vector) rather than reverting to a freshly
initialized/zero state. This proves reload restored saved state and did not re-run initialization.

## Not in this batch

- **S4-A** (dormant evolution + chunk-unload log confirmation + 3 absence durations + force-load control):
  NOT VERIFIED. Requires Baritone movement away/back and chunk-unload log confirmation.
- **S4-D** (restart during pending region rebuild): NOT VERIFIED.
- **S4-E** (region identity through split/merge): NOT VERIFIED.
