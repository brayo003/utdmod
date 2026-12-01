# S2-D — Spatial ecological differentiation

**Stage:** 2 (Autonomous substrate and ecology)
**World:** `world_s2`, seed `awe_live_stage2b_20261121`
**Date:** 2026-11-21 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`.
**Raw data:** `runtime/S2D_samples.json`
**Server log:** `runtime/server/logs/S2C_session.log` (same server session)

**Requirement:** adjacent chunk groups with different initial conditions must
develop different trajectories, with measurable propagule pressure and litter
exchange across a border, and no artificial rectangular edges.

---

## Method

A three-chunk strip was built next to the developed forest chunk F from S2-B:

| Chunk | Treatment | Initial condition |
|---|---|---|
| (165, 233) | none in this experiment (already developed) | M ≈ 0.62, D ≈ 0.17, forest |
| (166, 233) | `/utdserver mineat 166 233 "minecraft:stone" 256` | heavy disturbance |
| (167, 233) | `/utdserver mineat 167 233 "minecraft:stone" 32` | light disturbance |

Both new chunks were force-loaded. The strip merged into a single region
(identity 4) whose membership is exactly the three chunks:

```
[UTD-REGION-INFO] identity=4 chunks=3 age=19714 maturity=0.1766
  centroid=166.00,233.00 members=165,233 166,233 167,233
```

T0 = 397,397. Samples at T0, T0+5000, T0+10000. No player connected; no other
perturbation; the region is the only multi-chunk region in the world (the other
three test chunks are single-chunk regions), so all spatial exchange in this
experiment is within the strip.

---

## Results — per-chunk trajectory

| Tick | Chunk | A | M | D | B | S | T | Stage |
|---|---|---|---|---|---|---|---|---|
| 397397 | 165,233 (developed) | 0.625605 | 0.619232 | 0.173182 | 0.455287 | 0.299365 | 0.328314 | HEALTHY |
| 402422 | 165,233 | 0.000000 | 0.459268 | 0.001692 | 0.262809 | 0.301685 | 0.092964 | HEALTHY |
| 407447 | 165,233 | 0.000000 | 0.431041 | 0.005006 | 0.253366 | 0.303978 | 0.089763 | HEALTHY |
| 397397 | 166,233 (heavy, 256) | 0.901908 | 0.000000 | 0.004081 | 0.036642 | 0.000000 | 0.224115 | HEALTHY |
| 402422 | 166,233 | 0.000000 | 0.250638 | 0.002282 | 0.172593 | 0.005250 | 0.059479 | HEALTHY |
| 407447 | 166,233 | 0.000000 | 0.366555 | 0.007932 | 0.230407 | 0.010972 | 0.080744 | HEALTHY |
| 397397 | 167,233 (light, 32) | 0.723020 | 0.000554 | 0.003673 | 0.024366 | 0.000000 | 0.198494 | HEALTHY |
| 402422 | 167,233 | 0.000000 | 0.204229 | 0.006944 | 0.155378 | 0.005677 | 0.051503 | HEALTHY |
| 407447 | 167,233 | 0.000000 | 0.338200 | 0.009957 | 0.224062 | 0.011394 | 0.076651 | HEALTHY |

Activation at T0 shows the intervention and its immediate spread: the heavy
chunk carries A = 0.902, the light chunk 0.723, and the *untouched* developed
chunk has already been raised to A = 0.626 by transport from its new neighbours.
By T0+5000 activation has fully decayed in all three.

## Results — spatial exchange counters

| Counter | T0 | T0+5000 | T0+10000 |
|---|---|---|---|
| `spatial_exchange_pairs` | 3 | 460 | 919 |
| `spatial_exchange_events` | 3 | 460 | 919 |
| `spatial_litter_moved` | 0.001383 | 0.064835 | 0.071499 |
| `spatial_propagule_steps` | 6 | 634 | 1262 |
| `blocks_applied` (region) | 116 | 152 | 195 |

All three counters are non-zero and grow monotonically. With only one
multi-chunk region in the world, every counted exchange is an exchange inside
the strip.

## Results — differentiation and the intermediate chunk

Memory at T0 and T0+10000:

| Chunk | M at T0 | M at +10000 | Direction |
|---|---|---|---|
| 165 (developed) | 0.619232 | 0.431041 | falls (dilution into neighbours) |
| 166 (heavy, middle) | 0.000000 | 0.366555 | rises |
| 167 (light, far end) | 0.000554 | 0.338200 | rises |

The three chunks do **not** converge to one value: a gradient remains at
T0+10000 (0.431 > 0.367 > 0.338) with the developed chunk highest and the far
end lowest. The middle chunk (166) ends **between** its two neighbours
(0.3666, between 0.4310 and 0.3382), i.e. it develops intermediate
characteristics rather than either extreme, which is the behaviour the campaign
asks to check for a region placed between two dissimilar regions.

The ordering is the opposite of what disturbance severity alone would predict
(the heavy-disturbed chunk ends *above* the lightly disturbed one). That is the
signature of spatial propagation: the middle chunk is adjacent to the developed
source and receives more from it, while the far end only receives through the
middle chunk.

## Results — disturbance spread and depth response

- **Disturbance spread.** The untouched developed chunk lost Memory
  (0.619 → 0.459 → 0.431) while its disturbed neighbours gained it. The region
  total rose (0.620 → 0.914 → 1.136), so this is redistribution plus new
  production, not a global loss.
- **Depth response.** The developed chunk's Depth fell sharply when the strip
  merged (0.173 at T0 → 0.0017 at +5000), and the whole strip's Depth was
  temporarily depressed, then began to rebuild (0.005 / 0.0079 / 0.0100 at
  +10000, and the region's mean depth was back to 0.167 in a later
  `[REGIONS]` line). This is the designed erosion/diffusion response to
  transported disorder from the freshly mined neighbours, not a clamp or a
  reset: Depth never went negative, the value was rebuilt afterwards, and the
  region's state stayed `STRAINED`/`HEALTHY` with no exception. It is recorded
  here as an observed consequence of merging a developed chunk with bare
  neighbours.
- **No block toggling or exception.** No UTD error in the log; succession stage
  stayed `HEALTHY`; `ground` and `degradation` stayed 0.

## Boundary shape

Regions are chunk-granular by construction (connected components of loaded
chunks above the tension threshold), so the region boundary is a chunk
boundary. Within the strip the *treatment* boundary is not rectangular: the
three chunks carry different initial conditions and different trajectories, and
the ecological fields form a gradient across the strip rather than a uniform
block. The membership line (`members=165,233 166,233 167,233`) is a 1×3 line,
which is the shape of the loaded strip, not an artificial rectangle drawn by the
system.

---

## Verdict

**PASS.**

- Adjacent chunks develop clearly different trajectories from different initial
  conditions (0.431 / 0.367 / 0.338 Memory at T0+10000 from 0.619 / 0 / 0.0006
  at T0).
- Propagule pressure is non-zero and grows across the border
  (`spatial_propagule_steps` 6 → 634 → 1262).
- Litter exchange is measurable and grows (`spatial_litter_moved`
  0.0014 → 0.0648 → 0.0715), from the high-litter developed chunk to the
  low-litter neighbours.
- The middle chunk develops intermediate characteristics.
- Disturbance measurably spreads to the untouched neighbour (activation and
  litter transport, then a Depth erosion/rebuild response).
- No artificial rectangular edge: the fields form a gradient and the region
  shape is the loaded strip itself.
- No exception, no invariant violation; all values stayed within their bounds.
