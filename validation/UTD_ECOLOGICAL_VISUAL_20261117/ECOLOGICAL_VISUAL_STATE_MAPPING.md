# Ecological visual state mapping

Every transformation the visual layer can perform, with the eight facts the specification
requires: controlling variable, threshold/transition, local vs regional, reversibility, update
frequency, block eligibility, persistence requirement, and cost.

All targets are **visual presentation parameters** (`VisualPattern`), not ecological coefficients.
They are never fed back into `SuccessionModel`.

## 0. Common facts

| Fact | Value |
|---|---|
| Decision function | `VisualPattern.degradationPlan` / `VisualPattern.recoveryPlan` |
| Spatial fields | intactness (3 octaves + warp), refuge (2 octaves), recovery ground/cover (separate salts) |
| Coordinate input | stable world `x,z` plus `world.getSeed()` |
| Per-column cost | O(1): ~30 64-bit hashes for a degradation plan, ~10 for a recovery plan; no allocation, no extra world scan |
| Visit cadence | the column's chunk must be selected by the deterministic rotation (2 chunks per 4 ticks, 2 columns per chunk); outcome gates are coordinate-static, so a revisit is idempotent |
| Persistence | none added; plan is re-derived from persisted `SuccessionState`; mutated blocks persist in the chunk save |
| Eligibility | `TerrainMutationSafety.isNaturalSoil(surface)` and not `DIRT_PATH`; cover position must be air; cover removal only for natural ground cover |
| Ownership | mutates only through `TerrainMutationSafety` predicates and guarded writes; never a container, fluid, structure, road surface or functional block |

---

## 1. Ground exposure (grass -> bare material)

| Field | Value |
|---|---|
| Controlling variable | effective degradation severity `0..4`; local `groundDisturbance`; local `vegetationCondition`; intactness field; refuge field |
| Threshold / rule | `intactness < exposureTarget(severity, ground, vegetation) · (1 − 0.90·refuge)`; target = `{0, .06, .22, .40, .58}[severity] · (0.55+0.45·ground) · (0.75+0.25·(1−vegetation))` |
| Scope | local (per column), with the field providing sub-chunk structure |
| Reversible | yes for `DIRT`/`COARSE_DIRT` via recovery; `GRAVEL` (mining spoil) is deliberately durable and never restored, to avoid turning natural gravel into grass |
| Update frequency | on each visit while the effective stage is degrading; a column already at the target material is a no-op |
| Block eligibility | surface must be `GRASS_BLOCK` or `DIRT` (fractured also `COARSE_DIRT`); `DIRT_PATH` is excluded by `findSurfacePos`; bare material comes from the treatment: forestry/fire/hunting `COARSE_DIRT`, construction/farming `DIRT`, mining `GRAVEL`; **the whole column is skipped when `flowerAbove()` sees a small/tall flower directly above the surface** |
| Persistence | no extra state; the written block is the state and the ecological state is already persisted |
| Cost | ~30 hashes + one guarded `setBlockState`; observed in `visual_us_*` |

**Anti-uniformity guarantee:** the target is below 1.0 at every severity, and the field is smooth,
so exposure forms irregular patches with intact ground between them. A fractured region cannot
become a uniform dirt field.

---

## 2. Ground-cover thinning (short grass / tall grass / fern / large fern -> air)

| Field | Value |
|---|---|
| Controlling variable | severity; `vegetationCondition`; intactness; refuge |
| Threshold / rule | `intactness < thinningTarget(severity, vegetation) · (1 − 0.55·refuge)`; target = `{0, .38, .60, .78, .92}[severity] · (0.60+0.40·(1−vegetation))`; always greater than the exposure target |
| Scope | local per column |
| Reversible | yes: recovery regrows cover on a separate front |
| Update frequency | on each visit while degrading |
| Block eligibility | only `short_grass`, `tall_grass`, `fern`, `large_fern`; **flowers are never removed**; no block above the surface is ever removed |
| Persistence | none added; removal persists in the chunk save |
| Cost | same plan as §1, no extra hash |

Because the thinning target exceeds the exposure target, every bare patch is surrounded by a
sparse band. This band is the transition zone; it is not a separate painted effect.

**Flower preservation is enforced twice.** Thinning excludes flowers by type. In addition, the
ground-exposure path of §1 is skipped for any column whose block above is a flower, because
replacing the supporting block destroys the flower through vanilla support physics. The
predecessor build enforced only the first rule and lost two flowers in gameplay
(`PRE_FIX_FLOWER_DEFECT.md`); the final candidate passes both.

---

## 3. Dead-bush accent (air -> dead bush)

| Field | Value |
|---|---|
| Controlling variable | severity; thinning band; coordinate hash |
| Threshold / rule | column is in the thinning band **and** `hash01 < {0, 0, .10, .22, .34}[severity]` |
| Scope | local per column, clustered in degraded patches |
| Reversible | yes: recovery clears it (gated by the recovery ground front) |
| Update frequency | on each visit while degrading; only if the cover position is air |
| Block eligibility | target position must be air; cultivation treatment suppresses it; placed only on a column whose ground is eligible |
| Persistence | none added; the block persists |
| Cost | one extra hash |

This is the "degraded foliage variant" available in vanilla 1.20.4. It is a ground-level marker,
not a canopy change.

---

## 4. Rubble scar (air -> cobblestone, mining/other at FRACTURED)

| Field | Value |
|---|---|
| Controlling variable | severity = 4; coordinate hash; treatment |
| Threshold / rule | `thinCover && hash01 < 0.22` for mining, `0.08` for other treatments |
| Scope | local per column |
| Reversible | **no**: durable rubble signature; never overwrites a non-air block, so it cannot destroy construction. Disclosed as durable, not silently counted as recovered |
| Update frequency | on each visit while fractured |
| Block eligibility | the east neighbour position must be air; the source column must already be in the thinning band |
| Persistence | none added; block persists |
| Cost | one extra hash + neighbour read |

---

## 5. Ground restoration (dirt / coarse dirt -> grass)

| Field | Value |
|---|---|
| Controlling variable | effective recovery index `1..4`; local `regenerationPotential`; local `ecologicalStability`; recovery ground field |
| Threshold / rule | `recoveryGroundField < recoveryGroundTarget(index, regen, stability)`; target = `{.00, .28, .50, .72, .90}[index] · (0.55+0.45·regen) · (0.60+0.40·stability)` |
| Scope | local per column; different chunks have different recovery indices |
| Reversible | the restoration itself is the reversible response to renewed disturbance (renewed disturbance resets recovery progress) |
| Update frequency | on each visit while the effective stage is a recovery stage |
| Block eligibility | `TerrainMutationSafety.restoreGroundToGrass`: current block must be `DIRT`/`COARSE_DIRT`, re-read immediately before writing; `DIRT_PATH` and `GRAVEL` are refused |
| Persistence | none added; `SuccessionState.recoveryProgress` is already persisted |
| Cost | ~10 hashes + one guarded write |

Coverage rises monotonically with the recovery ladder, so an area does not revert all at once.

---

## 6. Cover regrowth (air -> staged undergrowth)

| Field | Value |
|---|---|
| Controlling variable | recovery index; regeneration; stability; recovery cover field; per-column cover roll |
| Threshold / rule | `recoveryCoverField < recoveryCoverTarget(index, regen, stability)`; target = `{.00, .10, .26, .46, .68}[index] · (0.55+0.45·regen) · (0.60+0.40·stability)`; cover palette by index: 1 grass; 2 grass/fern/flower; 3 + moss carpet; 4 + sapling |
| Scope | local per column |
| Reversible | yes: a renewed disturbance thins/removes cover again |
| Update frequency | on each visit while recovering |
| Block eligibility | position must be air; single-block plants only |
| Persistence | none added |
| Cost | ~10 hashes + one palette hash + one `setBlockState` |

Cover coverage is always below ground coverage at the same index: ground recovers first, then
undergrowth, on a different field.

---

## 7. Healthy colonisation and settled recovery

| Field | Value |
|---|---|
| Controlling variable | `GROWING` policy or `RECOVERY` policy at severity 0; local `vegetationCondition` |
| Threshold / rule | growing: `colonisationGate` (density-scaled hash) then `healthyCover`; settled recovery: `settledRecoveryGate` (90% of the ground field) restores ground and clears dead bush; colonisation gate for cover |
| Scope | local per column |
| Reversible | yes |
| Update frequency | on each visit in a healthy/recovering chunk |
| Block eligibility | ground via `restoreGroundToGrass`; cover only in air |
| Persistence | none added |
| Cost | ~10 hashes + guarded writes |

The old code returned `1` from `applyGrowing` even when it placed nothing. The visual layer
counts only actual placements, so `blocks_applied` is not inflated.

---

## 8. Ancient accents (mature condition)

| Field | Value |
|---|---|
| Controlling variable | `EcologyPolicy.ANCIENT` or mature local stage |
| Threshold / rule | independent coordinate hashes: amethyst cluster 0.125; coarse dirt -> mossy cobblestone 0.10; ancient cover palette |
| Scope | local per column |
| Reversible | no by design: a mature condition is stable and outside both ladders; accents are durable |
| Update frequency | on each visit while the condition is mature |
| Block eligibility | accent position must be air; mossy replacement only on `COARSE_DIRT`; cover only in air |
| Persistence | none added |
| Cost | 1-3 hashes + guarded writes |

ANCIENT semantics are unchanged: `SuccessionModel.markMature` is the only entry, and progression
never enters or leaves it.

---

## 9. Canopy / leaf change

**NOT IMPLEMENTED.**

Reason, verified against 1.20.4 block states:

- vanilla leaves expose only `distance`, `persistent` and `waterlogged`; there is no health,
  damage or colour state to express "deteriorated foliage";
- replacing leaves wholesale is an unowned, irreversible change and would destroy player builds
  and tree structure;
- the specification forbids arbitrary tree destruction as a visual shortcut.

The foliage requirement is carried by undergrowth and ground cover (§2, §3, §6), which do have
real degraded and healthy variants. This limitation is stated in the acceptance matrix rather
than hidden.

---

## 10. What the visual layer must never do

| Rule | Enforcement |
|---|---|
| Advance or reset succession | no `SuccessionModel.update` call, no state write |
| Declare recovery | recovery is only applied when the effective stage is already a recovery stage or the model reports healthy |
| Mutate a road surface | `findSurfacePos` rejects `DIRT_PATH`; `restoreGroundToGrass` refuses it |
| Remove player flowers | `isGroundVegetation` excludes flowers from thinning, and `flowerAbove()` skips ground exposure/replacement under any flower |
| Destroy a flower via support loss | every ground-exposure/replacement write is gated by `!flowerAbove(world, surfacePos)` |
| Replace a non-air block with cover | `placeCover` requires air |
| Turn natural gravel into grass | `restoreGroundToGrass` refuses `GRAVEL` |
| Use an unbounded scan | 4 attempts per sample, 2 samples per chunk, 2 chunks per 4 ticks |
| Flicker on reload | pure coordinate field, no persisted visual RNG |
