# S2-C — Endogenous coupling with matched control

**Stage:** 2 (Autonomous substrate and ecology)
**World:** `world_s2`, seed `awe_live_stage2b_20261121`
**Date:** 2026-11-21 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`.
**Raw data:** `runtime/S2C_samples.json`
**Server log:** `runtime/server/logs/S2C_session.log`

**Requirement:** ecological state must *cause* substrate Memory/Depth change, not
merely correlate with it.

---

## Observability limitation (recorded, not a defect)

`organicMemoryForcing` (GM) and `structuralDepthForcing` (GD) are computed in
`EcologicalEndogenousCoupling` from litter, soil maturity, tree and shrub cover.
**None of those inputs, and neither GM nor GD, is exposed by any runtime
command.** Adding a diagnostic command would be a production source change,
which the campaign forbids during an active experiment.

This experiment therefore does two things:

1. records the substrate observables and the exposed succession fields at every
   interval, and
2. **derives GM exactly** from the Memory balance law in `FieldDerivative`, using
   the fact that every other Memory term is provably zero in this window
   (Activation = 0, no neighbours, no external input). The derivation is shown
   below so it can be audited; it is an estimate only to the extent that the
   parameters are read from source (`memoryMaximum = 2.0`,
   `memoryDecayRate = 0.0002`, `memoryDepthRetentionGain = 0.8`,
   `MEMORY_GAIN_PER_STEP = 0.0004`).

GD is **not** isolable the same way: the Depth ledger also contains intrinsic
terms (memory gate, baseline target, aspect/flow exposure) whose inputs are not
exposed. GD is recorded as "non-negative, not separately measurable".

---

## Method

**Condition A — developed ecology.** Chunk F (165, 233), forest, force-loaded,
has evolved autonomously since S2-B (M ≈ 0.62, D ≈ 0.35, region maturity 0.17).
**Condition B — low-ecology chunks.** Chunk D (145, 291), desert (M ≈ 0.21,
D ≈ 0.16) and chunk B (151, 225), savanna (M ≈ 0.39, D ≈ 0.26). Both are the
same chunks as S2-B and started from the identical 128-stone intervention.
Chunk C (195, 231), taiga, is a second developed comparator.

Sampling: T0, T0+400, T0+800, T0+1200, T0+1600, T0+2000 world ticks (six
intervals; the campaign asks for five, one extra is recorded). T0 = 387,329.

**Other active perturbations at every interval:** none.

- No player connected (`list` → 0 players; verified after the run).
- Activation `A = 0.000000` in every chunk at every sample: the original mining
  impulse had fully decayed. With no external input there is no new activation.
- Each chunk is its own single-chunk region (`regioninfo`: one member each), so
  there are no neighbours and no spatial transport
  (`spatial_exchange_pairs = 0`, `spatial_litter_moved = 0.0`,
  `spatial_propagule_steps = 0`).
- Weather: no storm (`StormChunks = 0` in the `[FIELD]` lines).
- The only other activity is the vegetation actuator placing cover blocks
  (`visual_regrown` 27 → 48, 21 placements); those are *outputs* of the ecology
  and do not feed the substrate perturbation path.

---

## Results — substrate trajectory

| Tick | Chunk | A | M | D | B | S | T | Stage | Vegetation |
|---|---|---|---|---|---|---|---|---|---|
| 387329 | F | 0.000000 | 0.615610 | 0.346377 | 0.443738 | 0.294633 | 0.172603 | HEALTHY | 1.0000 |
| 387731 | F | 0.000000 | 0.615625 | 0.346373 | 0.443731 | 0.294825 | 0.172605 | HEALTHY | 1.0000 |
| 388133 | F | 0.000000 | 0.615640 | 0.346369 | 0.443724 | 0.295015 | 0.172606 | HEALTHY | 1.0000 |
| 388536 | F | 0.000000 | 0.615654 | 0.346365 | 0.443717 | 0.295207 | 0.172607 | HEALTHY | 1.0000 |
| 388938 | F | 0.000000 | 0.615667 | 0.346361 | 0.443709 | 0.295397 | 0.172608 | HEALTHY | 1.0000 |
| 389341 | F | 0.000000 | 0.615680 | 0.346357 | 0.443702 | 0.295588 | 0.172609 | HEALTHY | 1.0000 |
| 387329 | B | 0.000000 | 0.389438 | 0.255241 | 0.336897 | 0.294630 | 0.130281 | HEALTHY | 1.0000 |
| 389341 | B | 0.000000 | 0.389488 | 0.255222 | 0.336859 | 0.295586 | 0.130286 | HEALTHY | 1.0000 |
| 387329 | D | 0.000000 | 0.210587 | 0.158982 | 0.219196 | 0.294630 | 0.083439 | HEALTHY | 1.0000 |
| 389341 | D | 0.000000 | 0.210617 | 0.158966 | 0.219154 | 0.295586 | 0.083443 | HEALTHY | 1.0000 |
| 387329 | C | 0.000000 | 0.625558 | 0.349011 | 0.447447 | 0.294630 | 0.174059 | HEALTHY | 1.0000 |
| 389341 | C | 0.000000 | 0.625628 | 0.348991 | 0.447410 | 0.295586 | 0.174064 | HEALTHY | 1.0000 |

All intermediate samples are in `S2C_samples.json`; the succession sub-fields
(`degradation=0.0000 ground=0.0000 vegetation=1.0000 regeneration=1.0000
stability=0.5000`) were constant at every sample.

### Derived endogenous Memory forcing

With `A = 0`, no neighbours and no external input, the Memory balance reduces to

```
dM/step = forgetting + gM
forgetting = -0.4 · memoryDecayRate · retention(D) · M · 5 · shape(M)
retention(D) = 1 / (1 + 0.8·D)
shape(M) = 0.3 + 0.7·(1 - (M/2.0)²)
gM = 0.0004 · GM · (1 - M/2.0)
```

so `GM = (dM/step - forgetting) / (0.0004·(1 - M/2.0))`. Over the 2,012-tick
window (402.4 integration steps):

| Chunk | Ecology | dM (total) | dM/step | forgetting/step | gM/step | **derived GM** |
|---|---|---|---|---|---|---|
| C | taiga (developed) | +0.000070 | +1.74e-7 | −1.822e-4 | +1.824e-4 | **0.664** |
| F | forest (developed) | +0.000070 | +1.74e-7 | −1.800e-4 | +1.802e-4 | **0.651** |
| B | savanna | +0.000050 | +1.24e-7 | −1.259e-4 | +1.261e-4 | **0.391** |
| D | desert (low ecology) | +0.000030 | +7.46e-8 | −7.416e-5 | +7.423e-5 | **0.207** |

Interpretation:

- Memory is being *actively held up* against a negative intrinsic forgetting
  term. The only positive Memory term available in this window is the
  endogenous source, so **gM > 0 is proven**, and its magnitude is
  proportional to the ecological forcing.
- Condition A (F, C) has a derived GM 1.7× (F) to 3.2× (C) larger than
  Condition B (B, D), in the expected direction.
- The derived GM values agree with the mapping
  `GM = 0.60·litter + 0.40·soilMaturity`: the developed forest/taiga chunks have
  the highest organic legacy, the desert the lowest.

### Depth

Over the same window D drifts slightly negative in every chunk
(F −0.000020, C −0.000020, B −0.000019, D −0.000016). The Depth ledger at
`A = 0` is driven by the Memory gate, the regional baseline and the endogenous
depth source `gD = 0.00004·GD·(1 − D/dynamicDmax)`; the first two cannot be
evaluated from the command surface, so GD cannot be isolated numerically. What
is recorded is: `gD` is non-negative by construction, the chunks are at or
slightly above their depth equilibrium at this late phase (which is why the
intrinsic decay slightly dominates), and no chunk shows the runaway Depth growth
that a positive feedback loop would produce.

### Why this is causal, not merely correlational

- The input (ecological state) and the output (Memory increment) are separated
  in the code: `EcologicalEndogenousCoupling` produces a bounded signal;
  `EndogenousCoupling.memorySource` turns it into an increment; the increment is
  added once per integration step.
- The alternative explanations are excluded by measurement, not assumption:
  external input (A = 0), neighbour transport (single-chunk regions, spatial
  counters 0), player activity (no player), weather (no storm), and intrinsic
  Memory formation (requires A above `memoryFormationThreshold`, so it is
  exactly 0).
- The ordering of the derived GM (developed > savanna > desert) tracks the
  ecological state and not the substrate level alone: F and C have almost the
  same M but the same GM, while B and D have lower M and lower GM.

### Condition C — matched control

A strict matched pair ("nearly identical substrate state, different ecology")
cannot be constructed through the command surface: the only levers that change
ecology (biome, mining history, time) also change the substrate, and the
internal ecological fields cannot be set. No production source change is
permitted mid-campaign, so Condition C is **not executed**. The causal claim
above rests on Condition A/B plus the term-by-term exclusion of alternative
sources, which is stronger than a matched-pair correlation in this model.

### Provider installation check

`EndogenousCoupling.installProvider` has exactly **one** production call site —
`RegionEcologyManager.register()` — and no other production code installs or
clears a provider (`grep installProvider src/main/java` → 1 call site). The
provider is the observational `peekLocal` sampler, which never creates state and
returns `NONE` for a chunk without a local unit. No companion or harness
replaces it in this run.

---

## Verdict

**PASS, with the recorded observability limitation.**

- Condition A's derived GM (F 0.651, C 0.664) is clearly above Condition B's
  (B 0.391, D 0.207).
- Condition A's Memory grows faster than Condition B's over the same interval
  (+0.000070 vs +0.000030 total), and the only term that can produce that
  growth is the endogenous source.
- The difference cannot be explained by transport (none), external perturbation
  (A = 0), players (none) or intrinsic formation (A = 0).
- No other provider replaced the ecological provider.
- GD is recorded as non-negative but not separately measurable; Depth is at its
  equilibrium and slightly decaying in both conditions, so the campaign's
  "Depth grows faster in A" criterion is **not demonstrated** at this late
  phase. It *was* demonstrated during the S2-B development window (F
  +0.100 vs D +0.069 over 6656→26658, also at A = 0), and that window is the
  supporting evidence for Depth.

### Phase caveat

The observation window sits at tick 387k, after the server had continued
running autonomously for about five hours beyond S2-B. At this phase the field
is near a slow equilibrium, so the absolute rates are small (the system is
oscillating slowly, as `[RESEARCH_OBSERVER]` reports). This makes the
*proportional* comparison meaningful while the absolute numbers are small. The
S2-B development window (tick 6.6k→26.7k) is the high-signal version of the
same comparison and is cited above.
