# S2-B — Loaded autonomous development (no player)

**Stage:** 2 (Autonomous substrate and ecology)
**World:** `world_s2` (`WORLD_S2B`), seed `awe_live_stage2b_20261121`
**Date:** 2026-11-21 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`.
**Raw data:** `runtime/S2B_observations.json`
**Server log:** `runtime/server/logs/S2_world_setup.log`

**Requirement:** UTD must evolve inside loaded chunks with **no player
interaction**, and a control chunk that is *not* loaded must not evolve. Chunk
loaded/ticking status is verified at every measurement.

---

## Test-design notes (deviations recorded)

**World choice.** `world_a` had already been used for Stage 1 and for an earlier
attempt at this experiment; it carried old near-spawn regions and unequal mining
histories, so a fresh world `world_s2` was generated for Stage 2 (seed
`awe_live_stage2b_20261121`). This is a test-design deviation from "use
WORLD_A"; it preserves the intent (a clean, equal starting point) and avoids
destroying earlier evidence.

**Identical synthetic intervention.** UTD creates substrate only from activity,
and a region forms only where local tension exceeds
`CHUNK_REGION_FORMATION_THRESHOLD = 0.02`. To give all test chunks the same
substrate starting point, each received exactly the same command:

```
/utdserver mineat <cx> <cz> "minecraft:stone" 128
```

The intervention is identical in all chunks, so any subsequent divergence is
attributable to the environment (biome) and the endogenous ecology, not to
different inputs. This is the documented `SYNTHETIC_INTERVENTION` path (it does
not fire `PlayerBlockBreakEvents.AFTER`); it is used here only to *create* the
substrate, not to test live player mining (that is Stage 3, via `/utdharness`).

**No player.** No client was connected at any point during this experiment. The
only chunk-loading mechanism is `/forceload`. The server spawn is near (0,0);
all test chunks are more than 12 chunks away, so nothing is loaded incidentally.

---

## Initial conditions

| Field | Value |
|---|---|
| World | `world_s2` |
| Seed | `awe_live_stage2b_20261121` |
| World tick at T0 | 6656 |
| Player present | none (verified: no client connection in log) |
| Configuration | default JAR config (`mob_conditioning_enabled=false`); `doWeatherCycle=true`, `doDaylightCycle=true`; no storm triggered during the run (`StormChunks=0` in every `[FIELD]` line) |
| Chunk-loading mechanism | `/forceload` only |
| Synthetic intervention | `mineat ... "minecraft:stone" 128` in each test chunk and in the control, at ticks 2534–2537 |

### Test chunks

| Chunk | Role | Chunk coords | Block centre | Biome (verified by `/locate biome`) | Force-loaded |
|---|---|---|---|---|---|
| F | fertile | (165, 233) | 2648, 64, 3736 | `minecraft:forest` (0 blocks) | yes |
| D | dry | (145, 291) | 2328, 64, 4664 | `minecraft:desert` (0 blocks) | yes |
| C | cold | (195, 231) | 3128, 64, 3704 | `minecraft:taiga` (0 blocks) | yes |
| B | initially bare/dry | (151, 225) | 2424, 64, 3608 | `minecraft:savanna` (0 blocks) | yes |
| CTRL | forest control | (-200, 175) | -3192, 64, 2808 | `minecraft:forest` (0 blocks) | **no** (force-load removed before T0) |

The control was force-loaded only long enough to receive the same 128-stone
intervention, then its force-load was removed and unloading was verified
(`/execute if loaded` returns nothing; `chunkinfo` reports `regionIdentity=none`
and no `[UTD-CHUNK-ECO]` block).

Biome identification: `locate biome` reports distance 0 for each chunk's block
centre, i.e. the centre block is inside the named biome. Note that a 16×16
chunk can straddle a biome border; F's *centre* is forest but parts of the chunk
are taiga (the nearest taiga is 45 blocks from the centre). This is recorded
because it matters for interpreting F-vs-C similarity.

### Region formation

All five chunks formed exactly one single-chunk region each, at the same age and
maturity, before the control was unloaded:

```
[UTD-REGION-INFO] identity=1 ... members=-200,175   (CTRL)
[UTD-REGION-INFO] identity=2 ... members=145,291    (D)
[UTD-REGION-INFO] identity=3 ... members=151,225    (B)
[UTD-REGION-INFO] identity=4 ... members=165,233    (F)
[UTD-REGION-INFO] identity=5 ... members=195,231    (C)
```

Each region contains exactly one chunk, so in S2-B there are **no neighbours**
and therefore no spatial exchange (the spatial counters are zero throughout —
see S2-D for the multi-chunk case).

---

## Measurements

Sampling points: T0, T0+100, T0+500, T0+1000, T0+5000, T0+20000 world ticks.
At each point, for every chunk, the harness recorded:
`/execute if loaded` at the block centre, `/utdserver chunkinfo <cx> <cz>`
(full substrate field A/M/D/B/S/T, region identity, succession state),
`/utdserver regions`, `/utdserver regioninfo` and `/utdserver ecology`.

Chunk-loaded status at every measurement: F, D, C, B = **loaded and ticking**
(all six samples); CTRL = **not loaded** (all six samples).

---

## Results

### Trajectories (no player, force-loaded)

| Tick | F M | F D | F T | D M | D D | D T | C M | C D | C T | B M | B D | B T | CTRL M | CTRL D | CTRL T |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6656 | 0.166847 | 0.069202 | 0.057285 | 0.113862 | 0.061363 | 0.043669 | 0.164858 | 0.068850 | 0.056782 | 0.129401 | 0.063167 | 0.047678 | 0.063382 | 0.051886 | 0.037414 |
| 6757 | 0.170016 | 0.069689 | 0.058068 | 0.116182 | 0.061656 | 0.044279 | 0.168082 | 0.069333 | 0.057578 | 0.132187 | 0.063521 | 0.048393 | 0.063382 | 0.051886 | 0.037414 |
| 7160 | 0.182652 | 0.071684 | 0.061163 | 0.125589 | 0.062882 | 0.046737 | 0.180962 | 0.071313 | 0.060731 | 0.143480 | 0.064999 | 0.051265 | 0.063382 | 0.051886 | 0.037414 |
| 7663 | 0.197787 | 0.074187 | 0.064817 | 0.137142 | 0.064474 | 0.049723 | 0.196434 | 0.073803 | 0.064461 | 0.157349 | 0.066904 | 0.054742 | 0.063382 | 0.051886 | 0.037414 |
| 11683 | 0.299972 | 0.095183 | 0.088318 | 0.217986 | 0.079090 | 0.069884 | 0.301767 | 0.094802 | 0.088555 | 0.255976 | 0.084104 | 0.078197 | 0.063382 | 0.051886 | 0.037414 |
| 26658 | 0.484750 | 0.169352 | 0.130102 | 0.321233 | 0.130312 | 0.098636 | 0.492949 | 0.169633 | 0.131238 | 0.411313 | 0.147174 | 0.115904 | 0.063382 | 0.051886 | 0.037414 |

(`M` = Memory, `D` = Depth, `T` = local tension. All values are the raw
`[UTD-CHUNK-FIELD]` output.)

### Full final substrate state (tick 26658)

| Chunk | A | M | D | B | S | T | Region state | Succession stage |
|---|---|---|---|---|---|---|---|---|
| F (forest) | 0.000000 | 0.484750 | 0.169352 | 0.354344 | 0.026725 | 0.130102 | STRAINED | HEALTHY |
| C (taiga) | 0.000000 | 0.492949 | 0.169633 | 0.357296 | 0.026719 | 0.131238 | STRAINED | HEALTHY |
| B (savanna) | 0.000000 | 0.411313 | 0.147174 | 0.318797 | 0.026719 | 0.115904 | STRAINED | HEALTHY |
| D (desert) | 0.000000 | 0.321233 | 0.130312 | 0.274978 | 0.026719 | 0.098636 | STRAINED | HEALTHY |
| CTRL (forest, unloaded) | 0.017904 | 0.063382 | 0.051886 | 0.106588 | 0.000590 | 0.037414 | — (no region) | — (no eco unit) |

All succession sub-fields were constant for every loaded chunk at every
sample: `degradation=0.0000 ground=0.0000 vegetation=1.0000 regeneration=1.0000
stability=0.5000`, stage `HEALTHY`. Activation `A` is exactly 0 in all four
loaded chunks at every sample (the initial mining impulse had fully decayed long
before T0), so the growth observed in M, D and B is **endogenous**, not residual
mining activation.

### Measurable ecological change without any player action

- Chunk F: M 0.166847 → 0.484750 (+0.318), D 0.069202 → 0.169352 (+0.100),
  B 0.163897 → 0.354344 (+0.190), T 0.057285 → 0.130102 (+0.073).
- The four loaded chunks accumulated 129 real block placements by
  `world.setBlockState` (`blocks_applied=129`, `visual_regrown=129`,
  `visual_thinned/exposed/dead_bush=0`). Placements only ever target an air block
  above a natural surface (`placeCover` refuses non-air), so no existing block
  was overwritten.
- The rate is decreasing, consistent with an asymptotic approach rather than a
  runaway: F's M grew 0.0265 per 1000 ticks over the first 5,027 ticks and
  0.0123 per 1000 ticks over the next 14,975 ticks.

### Control chunk (not force-loaded)

The control's field values are **bit-identical at all six samples**
(`A=0.017904 M=0.063382 D=0.051886 B=0.106588 S=0.000590 T=0.037414`), and
`chunkinfo` reports `regionIdentity=none` with no `[UTD-CHUNK-ECO]` line. The
control therefore did **not** evolve: with no force-load and no player nearby,
the chunk was never loaded and the server never ticked it. This is the expected
loaded-vs-dormant distinction; dormant advancement is tested separately in
S4-A.

### Biome differentiation

Under the *identical* 128-stone intervention the four biomes start from
measurably different substrate states and keep their ordering:

| Chunk | Biome | M at T0 | M at T0+20000 | M gain |
|---|---|---|---|---|
| C | taiga | 0.164858 | 0.492949 | +0.328091 |
| F | forest | 0.166847 | 0.484750 | +0.317903 |
| B | savanna | 0.129401 | 0.411313 | +0.281912 |
| D | desert | 0.113862 | 0.321233 | +0.207371 |

Wet/cool biomes (forest, taiga) start higher and grow faster than the dry biomes
(savanna, desert); the desert is consistently the lowest. **F vs C:** the two
are statistically indistinguishable (0.6 % apart at T0+20000), with C
marginally ahead. The campaign's expected direction was "C constrained by
environmental suitability"; the actual model treats taiga and forest almost
identically in `EnvironmentalInitialization`, so the recorded result is
"F ≈ C, both above B and D", not "F > C". This is recorded as observed rather
than forced to the expected ordering. (F's centre is forest but part of the
chunk is taiga — see the test-design note — which also explains the closeness.)

### Saturation check

Every variable stayed inside [0, 1] at every sample. The largest value reached
was M = 0.492949 (C) and B = 0.357296 (C); no field approached or exceeded 1.0.
The declining growth rate is consistent with a bounded, saturating trajectory.

### Heartbeat

`[ECOLOGY-RUNTIME]` was emitted exactly every 60 s = 1200 ticks for the whole
run (318 occurrences over the full session; e.g. 11:07:03, 11:08:03, 11:09:03
… 16:22:03, 16:23:03), proving the ecology tick is live and is the source of the
observed evolution.

### Server log

No UTD exception, no `Failed to save chunk`, no `Missing global metric
contribution`. The only `ERROR` lines are the known platform data-fixer notices
(`projectile`, `colorful_sheep`, `tension_wraith`, `tension_serpent`). Three
`Can't keep up!` warnings occur during initial world generation
(11:05–11:06), before the measurement window.

---

## Verdict

**PASS.**

- Chunk F shows large measurable ecological change with no player action
  (M +0.318, D +0.100, 129 real block placements).
- Memory and Depth in F are clearly above D and B; F and C are equal within
  0.6 % (recorded as observed, with the reason).
- No ecological saturation: all values remain in [0, 1], with a declining
  growth rate.
- The heartbeat appears exactly every 1200 ticks.
- The unloaded control does not evolve at all (bit-identical values across
  20,002 ticks), confirming the loaded/dormant distinction.
- Stage remained `HEALTHY` throughout, because the model has no
  pioneer→grass→shrub progression and no disturbance occurred; this is a model
  characteristic, not a failure of the experiment.

---

## Limitations recorded

- `organicMemoryForcing` (GM) and `structuralDepthForcing` (GD) are computed by
  `EcologicalEndogenousCoupling` from litter, soil maturity, tree and shrub
  cover. None of those inputs, and neither GM nor GD, is exposed by any runtime
  command. Adding a diagnostic command would be a production source change,
  which the campaign forbids during an active experiment, so this experiment
  records the substrate observables (M, D, A, S, T) and the exposed succession
  fields instead. S2-C records the same limitation and uses the observables as
  proxies.
- The exposed ecological fields are: succession stage, degradation progress,
  ground disturbance, vegetation condition, regeneration potential, ecological
  stability. The finer fields named in the campaign (pioneer/grass/shrub/tree
  cover, nutrients, litter, habitat complexity, soil maturity) are internal and
  are not part of the command surface.
- The succession model implemented in `SuccessionModel` is
  `HEALTHY → EARLY_DISTURBANCE → DEGRADED → SEVERELY_DEGRADED → FRACTURED` and
  `EARLY_RECOVERY → … → ANCIENT`. It is **not** a pioneer→grass→shrub
  progression. Without disturbance the stage remains `HEALTHY` while the
  substrate fields grow. The campaign's "expected trajectories" text describes a
  different model; the actual model is recorded here as observed.
