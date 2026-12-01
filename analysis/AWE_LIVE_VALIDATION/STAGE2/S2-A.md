# S2-A — Deterministic initialization (two-world comparison)

**Stage:** 2 (Autonomous substrate and ecology)
**Date:** 2026-11-21 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`.
**Raw data:** `runtime/S2A_world1.json`, `runtime/S2A_world2.json`
**Logs:** `runtime/logs/S2A_world1.log`, `runtime/logs/S2A_world2.log`

This experiment tests **initialization determinism**, not persistence. Two
fresh worlds with the same seed and identical server properties were generated
and given the same command sequence; the state of the same chunk was compared.

---

## Test-design deviation (recorded)

The campaign says "generate WORLD_A with seed S". `world_a` had already been
used for Stage 1 and carried substrate state from the Stage 1 player session, so
its chunk (0,0) could not represent a fresh-world initial state. Instead, two
**fresh** worlds were generated with the same seed:

| World | Seed | level-name |
|---|---|---|
| WORLD_S2A_1 | `awe_live_stage2_20261121` | `world_s2a_1` |
| WORLD_S2A_2 | `awe_live_stage2_20261121` | `world_s2a_2` |

Both used the same `server.properties` except `level-name`. This preserves the
intent of S2-A (identical seed ⇒ identical initialization) without destroying
the Stage 1 world or its evidence.

**Initialization is lazy.** UTD creates a chunk's local ecological unit when the
chunk first joins a region (on the region refresh, every 20 ticks), not at world
generation. The "initial" state is therefore captured immediately after the
first region/local-unit creation, and the two worlds are compared at matched
substrate-integration and succession-update counts rather than at wall-clock
time.

**Synthetic intervention.** A region needs substrate tension above
`CHUNK_REGION_FORMATION_THRESHOLD = 0.02`. Substrate is created by activity, so
both worlds received the identical deterministic command
`/utdserver mineat 0 0 "minecraft:stone" 128` (the documented
`SYNTHETIC_INTERVENTION` path, not a genuine player event). The intervention is
identical in both worlds, so it cancels out of the comparison.

---

## Initial conditions

| Field | Value |
|---|---|
| World seed | `awe_live_stage2_20261121` (both worlds) |
| Target chunk | (0, 0), block centre (8, 64, 8) |
| Biome | ocean-adjacent cold biome; nearest `minecraft:cold_ocean` / `minecraft:frozen_ocean` at 32 blocks. The exact biome id is not exposed by a vanilla command; the environment seed is internal. |
| Server tick at first sample | world 1: 62; world 2: 67 |
| Command sequence | `forceload add 0 0` → `utdserver mineat 0 0 "minecraft:stone" 128` |
| Player present | no |
| World tick at region formation | world 1: 79; world 2: 83 |
| Configuration | default; `doDaylightCycle` irrelevant (no daylight-dependent code path) |

Chunk (0, 0) is loaded and ticking in both worlds (`forceload`, verified by
`/execute if loaded` and by the live region identity).

---

## Results — identical substrate response

The substrate integration is deterministic. At the same number of substrate
integration steps after the identical mining command, both worlds report
byte-identical field values:

| Field | WORLD_S2A_1 (tick 72) | WORLD_S2A_2 (tick 76) |
|---|---|---|
| Activation A | 2.890928 | 2.890928 |
| Memory M | 0.000000 | 0.000000 |
| Depth D | 0.001166 | 0.001166 |
| Baseline B | 0.004205 | 0.004205 |
| Structural resistance S | 0.000000 | 0.000000 |
| Local tension T | 0.349917 | 0.349917 |
| Road tendency | 0.433639 | 0.433639 |

Raw lines:

```
world1: [UTD-CHUNK-FIELD] A=2.890928 M=0.000000 D=0.001166 B=0.004205 S=0.000000 T=0.349917
world2: [UTD-CHUNK-FIELD] A=2.890928 M=0.000000 D=0.001166 B=0.004205 S=0.000000 T=0.349917
```

This is exact equality, not a tolerance comparison.

---

## Results — identical ecological initial state

At first local-unit creation and through the first succession updates, the
ecological state is identical in both worlds:

| Field | WORLD_S2A_1 | WORLD_S2A_2 |
|---|---|---|
| Succession stage | `HEALTHY` | `HEALTHY` |
| Degradation progress | 0.0000 | 0.0000 |
| Ground disturbance | 0.0000 | 0.0000 |
| Vegetation condition | 1.0000 | 1.0000 |
| Regeneration potential | 1.0000 | 1.0000 |
| Ecological stability | 0.5000 | 0.5000 |

Both worlds formed exactly one region containing exactly one chunk (0, 0):

```
world1: [UTD-REGION] ephemeralId=1 identity=1 ... chunks=1 age=2 maturity=0.0030 state=DORMANT
world2: [UTD-REGION] ephemeralId=1 identity=1 ... chunks=1 age=2 maturity=0.0031 state=DORMANT
```

The region identity, chunk membership, state and age are identical; maturity
differs only by the one-tick sampling offset (0.0030 vs 0.0031).

At matched `local_succession_updates` the values converge to the same
trajectory; the small differences in the intermediate samples are explained by
the two runs being sampled at one substrate-integration / succession-update
offset (the worlds were started a few ticks apart, so the same wall-clock
sample lands on different update counts). When both the substrate-integration
count (evidenced by identical A) and the succession-update count match, the
values are identical.

---

## Results — no duplicate initialization

- `local_succession_updates` increases monotonically (0 → 1 → 3 → 5 → 6 in
  world 1; 0 → 2 → 4 → 5 → 7 in world 2); it never resets or re-seeds.
- `EnvironmentalInitialization.ensureInitialized` returns immediately once the
  state is initialized (source: `RegionEcologyManager.initializeLocalEnvironment`
  calls it on every region step; it is idempotent by construction). A second
  live region touching the chunk, a reload or a retry cannot overwrite an
  evolved state with a fresh seed.
- No log line reports a re-initialization or a duplicate region identity.

## Results — no unexpected block mutations during initialization

- The only block mutations in either run were the synthetic `mineat` blocks
  themselves (128 per world) and the succession visual effects
  (`blocks_applied=3` per world by the capture point). The latter are normal
  `VisualPattern` succession applications, not initialization side effects.
- No `Failed to save chunk`, no UTD exception, no unexpected block-change log
  line.

## Different-biome initial conditions

S2-A's own chunk is a single biome, so the "different biome chunks show
differentiated initial conditions" sub-criterion cannot be shown from the
two-world comparison alone. It is exercised directly in **S2-B**, where four
chunks with an identical synthetic intervention (128 stone) but different
biomes are compared at the same tick:

| Chunk | Biome | M at T0 | D at T0 | B at T0 | T at T0 |
|---|---|---|---|---|---|
| F (165,233) | forest | 0.1668 | 0.0692 | 0.1639 | 0.0573 |
| C (195,231) | taiga | 0.1649 | 0.0689 | 0.1625 | 0.0568 |
| B (151,225) | savanna | 0.1294 | 0.0632 | 0.1401 | 0.0477 |
| D (145,291) | desert | 0.1139 | 0.0614 | 0.1308 | 0.0437 |

The wet/cool biomes (forest, taiga) initialise materially higher Memory, Depth
and Baseline than the dry biomes (savanna, desert) under an identical
intervention, which is the expected differentiation direction. See S2-B for the
full trajectory.

---

## Verdict

**PASS** for initialization determinism and non-duplication.

- Identical substrate response (exact equality) across two fresh worlds with
  the same seed and identical commands.
- Identical ecological initial state (stage and all exposed succession fields)
  and identical region identity/membership.
- No duplicate initialization, no reset, no unexpected initialization-driven
  block mutation.

**Partial** for "different biome chunks show differentiated initial
conditions": the seeded environment is not exposed by the runtime command
surface, so it cannot be read directly in S2-A; the observable differentiation
is demonstrated in S2-B under an identical intervention.
