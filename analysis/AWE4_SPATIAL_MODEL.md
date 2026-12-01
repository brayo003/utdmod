# AWE-4 Spatial Model

Status: implemented, engineering-validated, live gameplay not exercised.

Baseline HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`.

This document defines the AWE-4 spatial model: which ecological quantities are treated as
mobile, which are not, how a neighbourhood is defined, and what the model deliberately refuses to
do. Equations and derivations are in `AWE4_TRANSPORT_EQUATIONS.md`; boundary and ownership rules
are in `AWE4_NEIGHBOURHOOD_AND_BOUNDARIES.md`; the production call path is in
`AWE4_INTEGRATION_MODEL.md`.

## 1. Position in the AWE chain

AWE-0/1/2/2.5/3 already provide, in order:

1. deterministic substrate state and the UTD substrate equations;
2. bounded, per-chunk environmental process state `E = (P, G, Hs, V, N, L, C)`;
3. primary and secondary succession over that state, plus durable soil maturity;
4. endogenous substrate coupling, in which ecology supplies a bounded source term to the
   substrate derivative.

Before AWE-4, every ecological unit evolved independently except for two bounded read-only
influences in `SpatialEcology`:

- neighbour disturbance (`SpatialEcology.neighbourDisturbance`);
- neighbour recovery support (`SpatialEcology.neighbourRecoverySupport`);
- effective stage blending (`SpatialEcology.effectiveStage`).

Those are *observation/interpretation* influences. They do not move material and they do not
change any neighbour's state. AWE-4 adds the missing **transport and establishment connectivity**
without duplicating them.

AWE-4 introduces exactly two mechanisms:

| Mechanism | Direction | Conserved? | Production owner |
| --- | --- | --- | --- |
| Conservative litter exchange | bidirectional, between two adjacent units | yes, pair total | `SpatialEcologyTransport` + `RegionEcologyManager` |
| Neighbour woody propagule pressure | one-way influence on establishment | n/a (probability-like) | `SpatialEcologyTransport` + `SuccessionProcess` |

## 2. State mobility classification

The AWE-1 state is `E = (P, G, Hs, V, N, L, C)`; the AWE-2.5 succession state adds
`(stage, degradation, recovery, disturbance, vegetation condition, regeneration, stability, soil
maturity)`.

| Quantity | Mobile in AWE-4? | Reason |
| --- | --- | --- |
| Litter `L` | **Yes** | It is a normalized pool of organic material produced and decomposed locally; exchanging a fraction of the neighbour difference is conservative material transfer. |
| Pioneer `P` | No | Fractional occupancy, not a mass. Diffusing it would create cover without establishment accounting. |
| Grass `G` | No | Same reason. |
| Shrub `Hs` | No | Same reason. Woody spread is represented by propagule pressure instead. |
| Tree `V` | No | Same reason. |
| Nutrients `N` | No | Availability index, not a conserved mass; no hydrology or soil-solution mechanism exists to justify a flux. |
| Habitat complexity `C` | No | Derived from current cover; it follows cover rather than being independent state. |
| Soil maturity | No | Durable site legacy; moving it would erase the primary/secondary succession distinction. |
| Succession stage / degradation / recovery | No | Local condition variables; neighbour *influence* already exists in `SpatialEcology`. |
| Local disturbance accumulator | No | Event memory local to the chunk; AWE-4 does not propagate it a second time. |
| Substrate fields (UTD) | No | Already transported by the substrate system with different units and ownership. |

The complete rejection list is in `analysis/AWE4_VALIDATION/not_implemented.csv` and is repeated
with rationale in `AWE4_VALIDATION_REPORT.md`.

## 3. Spatial geometry

- The spatial unit is the existing **chunk-local ecological unit** (`LocalEcologyState`), keyed by
  `(world, chunkX, chunkZ)`. No new lattice, grid, registry or simulator is introduced.
- The neighbourhood is the four **cardinal** chunk steps
  `{(+1,0), (-1,0), (0,+1), (0,-1)}`, in that fixed order.
- Cardinal adjacency means a shared chunk edge. Diagonal contact shares only a corner, has no
  boundary across which material can move, and would introduce an unjustified diagonal kernel.
- The neighbourhood is bounded: at most four neighbours, never a radius search, never a full-world
  scan, never a force-load.
- A unit participates only if it is owned by a live region, loaded, initialized, and has a
  positive elapsed interval. Ownership and boundary policy are defined in
  `AWE4_NEIGHBOURHOOD_AND_BOUNDARIES.md`.

`CHUNKS_PER_REGION = 2`, `REGION_STEP = 4` ticks and `MAX_LOCAL_UNITS = 32768` are unchanged from
the existing implementation. AWE-4 does not change which chunks a region selects or when.

## 4. Mechanism 1 — conservative litter exchange

For an unordered adjacent pair `(i, j)`:

```text
J_ij = f (L_j - L_i)
f    = ½ (1 - exp(-2 k Δt))
L_i' = L_i + J_ij
L_j' = L_j - J_ij
```

with `k = 0.005 s⁻¹`, `Δt = min(elapsed_i, elapsed_j)` capped at 30 simulated seconds, and
`J_ji = -J_ij`.

Properties:

- **Conservative:** the pair total `L_i + L_j` is invariant; the operator only redistributes.
- **Bounded:** `f ∈ [0, 0.5)`, and since both states are in `[0,1]`, the update is a convex
  combination, so both endpoints remain in `[0,1]`.
- **Zero for equal neighbours:** `L_i = L_j` gives `J = 0` exactly.
- **Partition-invariant:** one 30 s step equals thirty 1 s steps up to floating-point rounding,
  because `1 - 2f = exp(-2kΔt)` exactly.
- **Order-independent:** fluxes are computed from a pre-step snapshot, canonicalized per
  unordered pair, sorted, and committed once after all local steps.

The factor ½ is derived, not tuned. The pair difference `D = L_j - L_i` evolves by `-2J`, so the
first-order relaxation of `D` at rate `2k` requires `J = ½(1 - exp(-2kΔt)) D`. Using
`J = (1 - exp(-kΔt)) D` would decay the difference at `2k` while the coefficient was derived for
`k`, making the operator partition-dependent.

### Why litter and not cover

Litter is the only AWE-1 variable whose semantics are "material present at this location, produced
here and consumed here". Vegetation cover is a *partition of occupancy*: moving it would create
individuals without the establishment, competition, soil, moisture and nutrient gates that AWE-2.5
enforces. AWE-4 therefore moves dead organic material and lets live vegetation respond to
neighbour propagules through the existing establishment gate.

## 5. Mechanism 2 — neighbour woody propagule pressure

A unit with established woody cover is a seed source:

```text
s_j = min(1, Hs_j + V_j)
p_i = w · exp(-1) · mean_{j ∈ N(i)} s_j
```

with `w = 0.25` and at most four neighbours. `p_i` is clamped to `[0, 0.25]`. It is composed with
the existing local propagule gate as complementary probabilities:

```text
p_local' = 1 - (1 - p_local)(1 - p_i)
```

and the existing class-specific soil, moisture, fertility and nutrient gates still decide what can
establish. A wooded neighbour therefore supplies **propagules, not habitat**: it cannot make a
barren or dry site establish trees.

At `p_i = 0` the composition is skipped entirely, so the AWE-2.5 trajectory is bit-identical. This
is verified by SP12 and Control D.

## 6. What emerges, and what does not

Emergent behaviour is limited to what the two mechanisms imply:

- litter gradients smooth over time, but only between owned, loaded, initialized units;
- a disturbed unit with high litter can donate litter to a poorer neighbour;
- a wooded neighbour accelerates colonisation of an adjacent establishing unit;
- existing transition zones from `SpatialEcology` remain, because neighbour severity and recovery
  support still come from the frozen pre-step snapshot rather than live mid-step reads.

AWE-4 does **not** create:

- new biomes, painted transition bands, or block-level blending;
- species-specific seed banks;
- wind, water or player-directed transport;
- multi-chunk dispersal;
- disturbance or recovery propagation (already owned by `SpatialEcology`);
- any change to substrate transport or AWE-3 source equations.

## 7. Parameters

| Parameter | Value | Units | Meaning |
| --- | --- | --- | --- |
| `LITTER_EXCHANGE_RATE_PER_SECOND` | `0.005` | s⁻¹ | first-order pair relaxation rate `k` |
| `PROPAGULE_WEIGHT` | `0.25` | dimensionless | maximum neighbour propagule weight |
| `CARDINAL_DECAY_PER_CHUNK` | `exp(-1) ≈ 0.3678794412` | dimensionless | one-chunk dispersal decay |
| `MAX_ELAPSED_SECONDS` | `30.0` | s | reuse of the AWE-2 catch-up horizon |
| `MAX_NEIGHBOURS` | `4` | neighbours | cardinal bound |
| `MAX_PROPAGULE_PRESSURE` | `0.25` | dimensionless | hard upper bound on `p_i` |
| `dt` per exchange | `min(elapsed_i, elapsed_j)` | s | conservative shared interval |

`elapsed` is `EnvironmentalScheduler.elapsedSeconds(lastStepTick, tick)` in simulated seconds
(1 tick = 0.05 s, minimum cadence 20 ticks = 1 s, horizon 30 s).

## 8. Determinism and ordering

AWE-4 uses pre-step snapshot / double-buffer semantics:

1. Create and initialize every selected unit.
2. Copy the participating units and their owned, loaded cardinal neighbours into a snapshot.
3. Compute every neighbour influence and every local step from that snapshot.
4. Plan litter exchanges from the snapshot, canonicalized and sorted.
5. Commit each unordered pair exactly once to live state.
6. Only then may AWE-3 observe the committed state.

Therefore:

- chunk visit order cannot change the result;
- a later chunk cannot see an earlier chunk's post-step state;
- a pair is never exchanged twice;
- repeating the same step at the same tick has no elapsed interval and moves nothing.

SP7 (order independence), SP8 (determinism), SP15 (time-step partition), SP16 (persistence
continuity) and SP17 (exactly-once) verify these properties.

## 9. Runtime status

| Aspect | Status |
| --- | --- |
| Production wiring | enabled (single existing call path) |
| Engineering evidence | PASS (headless, 59/59 checks) |
| Live gameplay | NOT EXERCISED (no Minecraft launch performed) |
| AWE-6 dormant catch-up | NOT IMPLEMENTED (out of scope) |
| Optional transport mechanisms | NOT IMPLEMENTED (see `not_implemented.csv`) |

## 10. Known limits

- The model is a two-neighbour conservative exchange plus a one-chunk propagule kernel, not a
  general dispersal model.
- Litter exchange is isotropic and undirected; there is no wind, slope or water advection.
- The propagule kernel is fixed at one cardinal chunk step; no long-range dispersal.
- Unloaded and unowned neighbours are no-flux boundaries; this is deliberate, not a missing case.
- No live-server TPS or gameplay measurement exists for AWE-4; the performance report is a
  headless operator benchmark.
