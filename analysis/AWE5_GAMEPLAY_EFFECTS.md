# AWE-5 Gameplay Effects

**Stage:** AWE-5 — Interpretation and Actuator Integration
**Date:** 2026-11-19 (recheck; original AWE-5 record dated 2026-11-18)
**Machine-readable companion:** `analysis/AWE5_VALIDATION/gameplay_scenarios.csv`

This document describes the player-facing effects AWE-5 introduces, the causal chain that produces
them, and precisely what has and has not been demonstrated. Engineering, headless production-path and
live/player-visible verdicts are kept separate throughout.

---

## 1. The effect in one sentence

Where the interpreted UTD substrate records enough accumulated history and memory, where the local
ecological unit is not barren or degrading, and where the world presents a genuinely open natural
ground column, the world may gain a single vanilla plant — short grass, fern, an oak sapling or moss
carpet — as a visible expression of that subsurface state.

The effect is **additive**: it never removes, restores or replaces anything. It is a new *expression*
of the same substrate that already drives ore regeneration, road wear and settlement traces, not a
new simulation.

---

## 2. Causal chain

```
player-independent substrate field (A, M, D, transport, baseline, resistance)
        │  existing PDE integration + AWE-2/2.5/3/4 ecology processes
        ▼
ChunkInterpretation.semantics   (deepHistory, memory, activation, stress, recovery, …)
        │
        ├── existing AWE-4 neighbour propagule pressure (bounded, read-only)
        ├── existing local ecological unit (succession stage, soil, vegetation, regeneration)
        ▼
VegetationEstablishment.decide  (pure, deterministic)
        │
        ▼
EcologicalVegetationActuator    (bounded world inspection + one guarded write)
        │
        ▼
visible vanilla plant in the world
```

Every arrow is an existing production interface except the last two, which AWE-5 adds.

---

## 3. Observable effects

| Effect | Trigger (abridged) | Visible result | What a player would see |
|---|---|---|---|
| colonisation | substrate authorised, score ≥ 0.18 | `SHORT_GRASS` in one air block | sparse grass appearing on open natural ground |
| established herbaceous cover | score ≥ 0.50, no woody gate | `FERN` | denser herbaceous cover in older areas |
| woody establishment | deep history ≥ 0.55, memory ≥ 0.12, propagule or developed soil, score ≥ 0.45 | `OAK_SAPLING` | saplings appearing where the substrate and a seed source support them |
| mature ground cover | mature unit, deep history ≥ 0.70, soil ≥ 0.30, score ≥ 0.55 | `MOSS_CARPET` | mossy ground in ancient, stable areas |
| suppression | stress > 0.65, barren unit, thin substrate, darkness, occupied or obstructed site | nothing | no new vegetation; existing blocks untouched |

The four covers are ordinary vanilla blocks. They participate in vanilla growth, trampling,
harvesting and persistence. AWE-5 does not add a custom block, item, entity or GUI.

---

## 4. Scenario evidence (A–E)

`gameplay_scenarios.csv` contains 15 scenario steps. Each row records the interpreted inputs, the
computed score, the actual cover, the expectation and two verdicts: a headless decision verdict and a
live verdict. All 15 headless verdicts are `PASS`; every live verdict is `NOT EXERCISED`.

### Scenario A — ecological development in a new area

| Step | D | M | score | cover | Verdict |
|---|---|---|---|---|---|
| 0 | 0.02 | 0.01 | 0.000 | `NONE` | **PASS** |
| 1 | 0.12 | 0.05 | 0.2065 | `SHORT_GRASS` | **PASS** |
| 2 | 0.35 | 0.12 | 0.3156 | `SHORT_GRASS` | **PASS** |
| 3 | 0.70 | 0.25 | 0.5131 | `OAK_SAPLING` | **PASS** |

The same area progresses from nothing to coloniser to herbaceous to woody as substrate history and
memory accumulate. This is the direct observable consequence of autonomous substrate evolution.

### Scenario B — disturbance and recovery

| Step | Area | Inputs | Result | Verdict |
|---|---|---|---|---|
| 0 | developed | mature, low stress | `MOSS_CARPET` | **PASS** |
| 1 | thin | immature | `SHORT_GRASS` | **PASS** |
| 2 | developed | stress 0.85, vegetation 0.20 | `NONE` | **PASS** |
| 3 | thin | stress 0.85 | `NONE` | **PASS** |
| 4 | developed | recovering, D 0.60 | `OAK_SAPLING` | **PASS** |
| 5 | thin | recovering, D 0.25 | `SHORT_GRASS` | **PASS** |

Disturbance suppresses establishment; recovery restores it. The developed area recovers to woody
cover, the thin area only to herbaceous cover — recovery is bounded by the substrate, not by a stage
label.

### Scenario C — spatial influence

| Step | Area | Propagule | Result | Verdict |
|---|---|---|---|---|
| 0 | isolated | 0.00 | `SHORT_GRASS` (no woody) | **PASS** |
| 1 | next to woodland | 0.06 | `OAK_SAPLING` | **PASS** |

Identical local substrate, different outcome solely because a bounded AWE-4 neighbour seed source
exists. The spatial layer has a visible consequence.

### Scenario D — substrate response

| Step | Substrate | Result | Verdict |
|---|---|---|---|
| 0 | thin (D 0.20) | `SHORT_GRASS` | **PASS** |
| 1 | deep (D 0.70) | `OAK_SAPLING` | **PASS** |
| 2 | ancient (D 0.85, mature, soil 0.60) | `MOSS_CARPET` | **PASS** |

The visible composition differentiates by substrate depth and maturity rather than by a fixed biome
or palette.

### Scenario E — player safety

| Site | Rejection | Applied | Verdict |
|---|---|---|---|
| player planks surface | `SURFACE_NOT_PLANTABLE` | `NOT EXERCISED` | **PASS** |
| player torch in neighbourhood | `OBSTRUCTED` | `NOT EXERCISED` | **PASS** |
| existing flower | `TARGET_NOT_AIR` | `NOT EXERCISED` | **PASS** |
| unloaded edge | `NOT_LOADED` | `NOT EXERCISED` | **PASS** |
| live structure at (4,70,4) | `OBSTRUCTED` | `NOT EXERCISED` | **PASS** |

Every protection case is decided correctly at the policy level. None of them claims a live world
trial; the live structure test is explicitly `NOT EXERCISED`.

---

## 5. Player-visible behaviour: what can be claimed

| Category | Verdict | Basis |
|---|---|---|
| Engineering: policy, determinism, bounds, site safety | **PASS** | 15 unit tests + 90 evidence rows |
| Headless production path: registration, invocation, cadence, state access, decision | **PASS** | V2 (11 rows), V18 (7 rows) |
| Production source integration: single write site, existing logging, no bypath | **PASS** | V6, V18, `verifyReference` |
| Live Minecraft execution of `setBlockState` | **NOT EXERCISED** | block registry unavailable headlessly; no server launch |
| Player-visible vegetation observed by a player | **NOT EXERCISED** | requires the live execution above |
| Client rendering / multiplayer / chunk unload-reload | **NOT EXERCISED** | requires a running client/server |
| TPS impact | **NOT EXERCISED** | headless microbenchmark only; see performance report |

A bare decision is never presented as a live gameplay result. The live column in every scenario row
says `NOT EXERCISED`, not "pass".

---

## 6. How the effect would be observed in an authorised live run

If a live run is separately authorised, the effect is observable through existing channels with no
new tooling:

1. **World observation:** open natural ground in an area with sustained substrate history; look for
   short grass/fern/sapling/moss appearing without player action.
2. **Causal log:**
   `[CAUSAL-CHAIN] Vegetation establishment tick=... chunk=... pos=... cover=... score=...
   deepHistory=... memory=... stress=... propagule=... stage=...`
3. **Actuator accounting:** one `actuator_invocation` with `actuator=ecological_vegetation` and
   `outcome=SUCCESS`, plus an `actuator_decision` with
   `decision=VEGETATION_ESTABLISHMENT` and `execution=setBlockState(minecraft:...)`.
4. **Counters:** `EcologicalVegetationActuator.runtimeSnapshot()` reports evaluations, plans,
   placements, occupied/unsafe skips and timing. It is read-only and never influences a decision.

---

## 7. Interaction with existing visible systems

- **Region ecology visual layer:** existing degradation/recovery visuals still happen on their own
  cadence. AWE-5 adds cover into empty columns; it does not thin, restore or re-colour ground. When
  both target the same column, the first to write air wins and the second sees a non-air target.
- **Road wear:** dirt paths are never plantable, so vegetation does not appear on or beside an
  established road footprint. Road wear is not undone.
- **Resource regeneration and settlement structures:** placed ores, hay, campfires and torches are
  either non-plantable surfaces or neighbourhood obstructions; AWE-5 never converts them.
- **AWE-4 transport:** propagule pressure is consumed read-only. AWE-5 does not write back to the
  ecological state, so it cannot feed its own future decisions.

---

## 8. Deferred and explicitly unimplemented gameplay

| Item | Verdict | Reason |
|---|---|---|
| custom trees / multi-block construction | **NOT IMPLEMENTED** | would replace terrain and exceed the single-block policy |
| biome palette / hardcoded biome rules | **NOT IMPLEMENTED** | would duplicate vanilla biome mechanics; site suitability is read from the world |
| player-placement provenance | **NOT IMPLEMENTED** | not exposed by Minecraft; safety is air-only + open neighbourhood |
| persistent mutation ledger | **NOT IMPLEMENTED** | idempotence is structural; persistence belongs to AWE-6 |
| global diffusion / world-wide spread | **NOT IMPLEMENTED** | AWE-4 cardinal transport already owns spatial coupling |
| forced chunk loading | **NOT IMPLEMENTED** | unloaded chunks and neighbours are refused |
| weather rewrite / mob spawning / settlement construction | **NOT IMPLEMENTED** | existing systems remain authoritative |
| live Minecraft gameplay | **NOT EXERCISED** | no server was launched and no user world was modified |
| AWE-6 persistence / dormant evolution | **NOT IMPLEMENTED** | out of scope by directive |

AWE-6 and AWE-7 have not been started.
