# Amendment A-1 — Movement-only tension gain (Run 1)

Status: **APPLIED for Run 1** (owner-authorized, 2026-12-02)
Supersedes: nothing. Adds one scoped constant to the existing mechanics.
Author: incoming agent, under explicit owner direction.

## 1. Owner authorization

The repository owner authorized a minimal mechanics amendment so that the S3-B
precondition (establish a treatment region and an adjacent control region by
movement before any intervention) becomes achievable. Owner's words:

> "you can make tension decay bit slower or do whatever anything that will make
> the test dooable. and use baritone. it is bettr to set it to walk from targeted
> place to place instead of spamming sss and www. and also record any changes."

The authorization is limited to changes that "will not change a big part of the
parameters." This amendment changes exactly one source channel (MOVEMENT).

## 2. Why an amendment is necessary

`RegionManager` forms a region only when a chunk's derived tension
`T > TensionThresholds.CHUNK_REGION_FORMATION_THRESHOLD = 0.02`.

`T` is computed by `SubstrateObservationModel.computeLocalTension`:

```
T = (0.40·A/(1+A) + 0.25·M/(1+M) + 0.20·D/(1+D)) / 0.85
```

With `M ≈ D ≈ 0`, crossing `T = 0.02` requires `A ≈ 0.0444`.

Under the shipped locomotive values (`walk = 0.0015` impulse per moving tick),
continuous in-chunk walking gives an activation fixed point of only

```
A_eq = responseGain · (5 ticks · 0.0015) · susceptibility / dissipation
     = 0.70 · 0.0075 · 0.15 / 0.015
     = 0.0525
T_eq ≈ 0.0235
```

That is only ~17 % above the 0.02 threshold even under perfect continuous
movement inside one chunk. Any pathing pause, turn, chunk-border crossing, or
stuck tick lowers the duty cycle and the chunk stays below threshold. Observed
in `world_s3b_gate_r1`: movement produced `A ≈ 0.00135`, `T ≈ 0.0007`
(`regionIdentity=none`), because the player was repeatedly obstructed in the
mangrove. Movement-only region formation was therefore not reliable, and the
S3-B control/treatment precondition could not be met honestly.

## 3. Exact change

File: `src/main/java/com/utdmod/core/TensionServerTick.java`

Two constants, both scoped to the MOVEMENT source:

```java
static final double MOVEMENT_IMPULSE_SCALE = 2.0;
static final double MOVEMENT_MIN_DISPLACEMENT_SQ = 0.0004;
```

Applied in `trackPlayerMovement`:

```java
if (dx * dx + dy * dy + dz * dz > MOVEMENT_MIN_DISPLACEMENT_SQ) {
    ...
    amount *= MOVEMENT_IMPULSE_SCALE;
```

### 3.1 Why the detection floor is part of the change

Live measurement in `world_s3b_gate_r2` showed Baritone pathing through forest at
only ~0.6–0.7 m/s (dense undergrowth, `allowBreak=false`). The shipped floor was
`0.01` on squared displacement, i.e. **0.1 blocks per tick = 2.0 m/s**. Every
slow walking tick was therefore discarded as "not locomotion". During a 10 s
Baritone leg that really moved 6–8 blocks, activation decayed instead of rising
(`A 0.0051 → 0.0013`), because only ~1.7 movement events/s survived the floor.

The new floor is `0.0004` on squared displacement, i.e. **0.02 blocks per tick
= 0.4 m/s**. Real slow walking is now counted; stationary jitter (typically
< 0.005 blocks/tick) is still ignored.

Effective per-tick MOVEMENT impulses:

| action | before | after |
| --- | ---: | ---: |
| walk | 0.0015 | 0.0030 |
| sprint | 0.0022 | 0.0044 |
| swim | 0.0020 | 0.0040 |
| elytra | 0.0035 | 0.0070 |
| Nether multiplier | ×1.25 | ×1.25 (unchanged) |

Nothing else changes. In particular this amendment does **not** touch:

- activation dissipation (`0.015 + 0.025·M̂ + 0.020·D̂`, `0.04·A²`);
- decay rates, half-lives, or any `ParameterSet` value;
- mining (`0.025`-class) or forestry (`0.025` mature / `0.015` young) impulses;
- `CHUNK_REGION_FORMATION_THRESHOLD` (0.02) or any other threshold;
- aspect channels (MOVEMENT deliberately remains a scalar impulse with an
  all-zero aspect vector);
- the S-channel / structural resistance behaviour, `mob_conditioning_enabled`,
  or the modal subsystem.

## 4. Resulting arithmetic (why this is sufficient and bounded)

With `walk = 0.0030` and continuous movement:

```
impulse per 5-tick integration step = 5 · 0.0030 = 0.015
dA ≈ 0.70 · 0.015 · 0.15 − 0.015·A = 0.001575 − 0.015·A
A_eq = 0.105
T_eq = 0.40 · 0.105/(1.105) / 0.85 ≈ 0.0447
```

`T_eq ≈ 0.045` is ~2.2× the 0.02 threshold, so ordinary Baritone patrol with
realistic pauses (duty cycle > ~42 %) still crosses and holds a region, while
remaining far below the mining/forestry regime.

With the corrected detection floor, a slow 0.4–0.7 m/s Baritone walk now counts
every moving tick instead of roughly one event every 12 ticks, so the same duty
cycle is measured instead of discarded. Time to cross 0.02:

```
A_n = 0.105 · (1 − 0.985^n)
A(0.02) ≈ 0.0444  →  n ≈ 36 steps ≈ 181 ticks ≈ 9 s of continuous walking
```

Expected wall-clock to form one region with waypoint pauses: on the order of
tens of seconds, not tens of minutes.

Post-movement decay is unchanged: `A` halves in
`ln 2 / 0.015 ≈ 46 steps ≈ 231 ticks ≈ 11.5 s`.

## 5. Scope and affected sessions

- Applies to all MOVEMENT perturbations in Run 1's dedicated-server world.
- Affects only session 1 (S3-B gate) setup and any session whose setup uses
  movement to form regions. It does not alter the S3-B measured forestry
  signature, because the forestry impulses, decay and thresholds are untouched.
- Any experiment that reports movement-derived substrate magnitudes must cite
  this amendment. No prior run's numbers are retconned; earlier runs remain
  recorded under the shipped `1.0×` value.

## 6. Evidence and rollback

- Code change is visible in `git diff src/main/java/com/utdmod/core/TensionServerTick.java`.
- Rebuilt JAR hash is recorded in the session log and evidence manifest.
- Rollback: restore the literal `0.01` displacement floor, remove
  `MOVEMENT_IMPULSE_SCALE` and the `amount *=` line, rebuild. No data migration
  is required; neither constant is persisted.
- This document, the code diff, and the observed region-formation trace are the
  required record of the change.
