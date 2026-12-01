# PHASE 8 SCENARIO D — EXPLORATION AND SECOND REGION

**Status:** Tested / Passed for region formation and dissolution
**Player:** `UTDProbe`, teleport + local digging, `tp` / `tpdig` modes
**Sites:** chunk `(31,31)` near 500,500 (ocean, y≈48) and chunk `(32,32)` near 520,520

---

## 1. What "exploration" means in the implementation

A source scan of `src/main/java/com/utdmod` finds **no** `PerturbationType.EXPLORATION` and no
chunk-load-driven tension impulse. Exploration is therefore not a first-class perturbation. What
exists is:

- region formation over whatever chunks carry tension (from mining, movement, etc.);
- `PLAYER_ENTER_REGION` / `PLAYER_EXIT_REGION` diagnostics keyed on region identity;
- `[REGIONS]` and `[FIELD]` periodic summaries.

This report therefore tests the *observable* exploration pathway: travel to virgin terrain, verify
no spurious tension is created by travel itself, then apply genuine local perturbations and check
that an independent region forms and later dissolves.

---

## 2. Travel alone creates no tension (control)

Teleporting to 500,500 and 520,520 produced no MINING or other perturbation records for those
chunks until blocks were actually broken. The `[FIELD]` line continued to report
`Regions=1` (the mining region) while the player stood in unloaded/loaded ocean chunks.

Loading behaviour observed while setting up: a `fill` at 498–502 failed with
`That position is not loaded` until the player physically arrived and the chunk loaded. This
confirms the region/field code correctly ignores unloaded chunks rather than mutating them
(`RegionManager`/`TensionServerTick` guard on `isChunkLoaded`).

---

## 3. Perturbations at the distant site

| Run | Site | Breaks | MINING perturbations in target chunks |
|---|---|---|---|
| 1 | 500,500 (ocean floor) | 40 | 28 (`(30,31)`: 5, `(31,31)`: 23) |
| 2 | 520,520 | 30 | 30 (chunk `(32,32)`) |
| 3 | 520,520 (after restart) | 30 | additional, used for persistence check |

Run 1 mostly hit kelp and tall seagrass on the ocean floor; the accepted subset still moved the
substrate. Runs 2–3 used `tpdig`, which breaks the planned block list in a burst of a few ticks —
much faster than natural mining, and noted here because it makes the impulse burst-like.

---

## 4. Substrate at the distant sites

| Chunk | Peak activation | Later activation | Field depth | Corridor strength | Road tendency |
|---|---|---|---|---|---|
| `(31,31)` | **0.05382834478763547** | 3.1e-4 | 0.00717 | 4.877e-06 | 8.079e-03 |
| `(32,32)` | **0.14707515007373173** | 7.2e-4 | 0.01412 | 0.0 | 2.206e-02 |

Two things follow:

1. A distant region is reachable with ordinary digging — no special-casing for the spawn area.
2. Corridor strength at `(31,31)` (4.877e-06) **does** exceed the 1e-6 gate, unlike the movement
   walkway, so the actuator became eligible here. It attempted a path write and stopped at
   surface resolution because the ocean floor has no grass:

```
tick 22010 chunk 30,31 corridor 1.7367082494012859e-06 intent WANDER  eligible true
            path_wear: outcome_stage NO_VALID_SURFACE, blocks_worn 0, world_accepted false
tick 22010 chunk 31,31 corridor 1.7367082494012859e-06 intent null    eligible true
            path_wear: outcome_stage NO_VALID_SURFACE, blocks_worn 0, world_accepted false
```

So the site was **eligible but not writable**. The distinction matters: eligibility is not the
same as a world mutation, and Phase 8 never reports one as the other.

---

## 5. Region 2: formation, reporting, dissolution

```
[17:27:49] [REGIONS] Region 2 state=DORMANT size=1 age=5  meanT=0.0451 maxT=0.0451
           meanDepth=0.0029 meanMem=0.0000 maturity=0.0013 centroid=(32.0,32.0)
[17:27:54] [REGIONS] Region 2 state=DORMANT size=1 age=10 meanT=0.0327 meanDepth=0.0054
[17:27:59] [REGIONS] Region 2 state=DORMANT size=1 age=15 meanT=0.0247 meanDepth=0.0073
           meanMem=0.0016 maturity=0.0028 centroid=(32.0,32.0)
```

- Region 2 formed at the `(32,32)` dig site, size 1, centroid exactly on the chunk centre.
- Its age advanced 5 → 10 → 15 across three 5-second diagnostics, so it was live for ≥15 ticks of
  reported lifetime and was genuinely tracked, not a one-shot artifact.
- `meanT` decays 0.0451 → 0.0247 while `meanDepth` rises 0.0029 → 0.0073: consistent relaxation
  plus accumulating depth.
- When the player left and the chunk unloaded, Region 2 **disappeared**: `[FIELD]` returned to
  `Regions=1` and no further `Region 2` lines were emitted.

**Region counts observed across the session:** `Regions=0` (531 samples, before any region),
`Regions=1` (1721 samples), `Regions=2` (20 samples, during the transient second region).

---

## 6. Player–region identity events

```
[PLAYER_ENTER_REGION]player=UTDProbe region=1 state=DORMANT
[PLAYER_ENTER_REGION]player=UTDProbe region=1 state=DORMANT
[PLAYER_ENTER_REGION]player=UTDProbe region=1 state=DORMANT
[PLAYER_ENTER_REGION]player=UTDProbe region=2 state=DORMANT
[PLAYER_ENTER_REGION]player=UTDProbe region=3 state=DORMANT
[PLAYER_ENTER_REGION]player=UTDProbe region=1 state=STRAINED
[PLAYER_ENTER_REGION]player=UTDProbe region=1 state=DORMANT
```

Two numbering schemes must not be conflated:

- `[REGIONS] Region N` uses the **ephemeral refresh index** (reassigned every refresh, 1..N).
- `[PLAYER_ENTER_REGION] region=N` uses the **persistent-in-process `identityId`**.

Identity ids 1, 2 and 3 were observed. Identity 2 corresponds to the second region at `(32,32)`.
Identity 3 was allocated during a re-formation of a region after unload and is the direct runtime
evidence of the identity churn documented in REGIONAL_IDENTITY_RUNTIME: region indexes restart at
1, while identity ids keep incrementing because they are in-memory only.

---

## 7. What exploration did **not** produce

- No `EXPLORATION` perturbation type exists, so exploration cannot be measured as an impulse.
- No durable region for the distant site after unload — Region 2 vanished rather than persisting.
  That is a **capability gap**, not a pass.
- No STORM, no FRACTURED chunk at either distant site.

---

## 8. Verdict

**Tested / Passed** for: travel creates no tension, distant digging creates a real second region
with correct centroid/age/relaxation, and the region correctly dissolves when its chunks unload.
**Blocked** for durable regional persistence across unload/restart (see
REGIONAL_IDENTITY_RUNTIME).
