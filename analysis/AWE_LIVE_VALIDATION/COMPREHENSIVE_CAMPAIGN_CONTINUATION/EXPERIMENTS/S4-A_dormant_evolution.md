# S4-A — Dormant evolution (chunk unload path)

**Batch:** COMPREHENSIVE_CAMPAIGN_CONTINUATION (batch 2, server-observable)
**Date:** 2026-12-05
**World:** `world_run1_s3b` (seed 20261205), region identity=1, 0 players
**Evidence:** LIVE OBSERVED (RCON snapshots + server log)
**Raw:** `RAW/S4G_live_census_20261205.txt`, `RAW/S3E_ore_census_20261205.txt`

## Observation
With **no players connected** and **no force-loaded chunks** (`forceload query` →
"No force loaded chunks were found in minecraft:overworld"), the region continued to be
processed and evolved:

| Quantity | At restart (08:20) | Later census | Change |
|---|---|---|---|
| region age | 2192 | 27734 | +25542 |
| maturity | 0.2764 | 0.3465 | +0.0701 |
| chunk -30,24 M | 0.504974 | 0.569396 | +0.0644 |
| chunk -30,24 D | 0.167880 | 0.288299 | +0.1204 |
| chunk -30,24 B | 0.334723 | 0.399526 | +0.0648 |
| chunk -30,23 M | 0.506535 | 0.570547 | +0.0640 |

Substrate evolved in **all five** member chunks, and the resource-regeneration actuator
kept writing blocks (133 ore deposits). This is the dormant/unloaded processing path:
evolution and actuation continue for an unloaded region without any player.

## Verdict: **PARTIAL PASS**
- Dormant evolution is **observed**: an unloaded region (no player, no force-load) evolves
  its substrate and succession and runs actuators over wall-clock time. This is the core
  S4-A mechanism and it works.
- S4-A's full acceptance is **not** met in this batch because the spec requires:
  1. an **explicit chunk-unload event confirmed in the server log** from a move-away/return
     cycle (Baritone), not merely "0 players";
  2. **three absence durations** (≈200 / 2000 / 10000 ticks);
  3. a **force-loaded control** trajectory compared within AWE-6 tolerance.
  None of these three were executed (no client/Baritone launched).

## Finding to flag (class E/F)
Dormancy produces **block writes** (ore deposits). S4-A's acceptance says "No unexpected
block writes during dormancy." Whether resource-regeneration writes during dormancy are
*expected* is a design question for the owner; here they are observed, not hidden.

## Blocked follow-up
Making S4-A fully conclusive requires the client + Baritone walk-away/return and
chunk-unload log confirmation.
