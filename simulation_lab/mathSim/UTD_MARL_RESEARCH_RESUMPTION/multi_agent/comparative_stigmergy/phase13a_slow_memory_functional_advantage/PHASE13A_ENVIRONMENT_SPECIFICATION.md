# Phase 13A — Environment Specification

This file defines E1–E4 and R1–R4 exactly as pre-registered. Implementation:
`phase13a_maps.py` and `phase13a_env.py`.

---

## 1. Common task

| Property | Value |
|---|---|
| Grid | 32 × 32, coordinates (x, y), x east, y south |
| Agents | 2 |
| Episode horizon | 600 steps |
| Action set | HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W |
| Harvest yield | min(0.10, current cell resource) |
| Movement cost | 0 |
| Harvest action cost | 0 |
| Resource regeneration | local capacity × regeneration-rate fraction per step |
| Reward | 0.01 survival per agent-step + 1.0 × harvested yield |
| Substrate reward | none |
| Collision | simultaneous proposals; a destination proposed by more than one agent is rejected and all proposers stay |
| Termination | fixed horizon, 600 steps |
| Total initial resource | 120.0 in every environment and seed |

Resource is a non-negative per-cell scalar. Resource is capped by the cell's current
capacity. Harvesting a cell below zero is impossible.

### Step order

1. Update E3 capacity schedule (only E3, from t ≥ 60); clamp resource to new capacity.
2. Record pre-step resource, trace, and age at each agent's decision cell.
3. Resolve simultaneous movement and collisions.
4. Harvest; subtract yield from the destination cell.
5. Call `substrate.deposit(agent, position, action, yield)` for every agent.
6. Call `substrate.evolve()` once.
7. Regenerate resource by `rate × capacity`, capped at capacity.
8. Compute the common reward.
9. Update per-agent last-visit memory.
10. Record the step and advance time.

The order of steps 3–6 matches the validated Phase 12A `ComparativeEnv` and frozen
production `FaithfulMARLEnv`. The substrate cannot affect steps 3, 4, 7, or 8.

## 2. Initial resource maps

Every map has exactly **120.0** total initial capacity and initial resource. Maps are
identical across A1/A2/B/C/D for the same (environment, seed). Seeds 13001–13012 are used.

### E1 — approximately uniform

- Every cell has positive capacity.
- Capacities are independently jittered by U(0.8, 1.2), then multiplied by
  `120 / sum`.
- All 1024 cells bear resource.
- Purpose: baseline where spatial memory and revisitation scheduling should have limited
  value because resource is everywhere and local depletion is shallow.

### E2 — patchy

- Eight 4×4 patches, each cell capacity = 120 / 128 = 0.9375.
- Patch top-left origins:
  `(3,3), (14,3), (25,3), (3,14), (25,14), (3,25), (14,25), (25,25)`.
- The entire patch set is translated by a seed-dependent offset in {−1,0,1}². Patches
  remain separated and inside the grid.
- All other cells have capacity 0 and never regenerate.
- Purpose: separated depletable patches with empty regions between them; tests whether
  local memory distinguishes depleted from unexplored space.

### E3 — dynamic patches

- At t = 0 identical to E2 for the same seed.
- For t ≥ 60, each patch's capacity is:

  `cap_i(t) = (120/128) × max(0, 0.6 + 0.4 cos(2π(t−60)/240 + φ_i))`

  where φ_i are seed-dependent phases drawn uniformly from [0, 2π).
- The capacity field is updated at the start of the step; resource is clipped to the new
  capacity.
- Purpose: productivity moves between patches during an episode; tests whether memory
  supports adaptation to changing resource availability.

### E4 — sparse

- 64 isolated cells on an 8×8 lattice with spacing 4.
- Base coordinates `(2,6,10,14,18,22,26,30)²`, translated by a seed-dependent offset in
  {0,1,2,3} (mod 32).
- Each cell capacity = 120 / 64 = 1.875.
- Purpose: discovery and search efficiency, not only revisitation.

## 3. Starting positions

| Environment | Agent 0 | Agent 1 |
|---|---|---|
| E1 | (8,16) | (23,16) |
| E2 | (8,16) | (24,16) |
| E3 | (8,16) | (24,16) |
| E4 | (2,2) | (31,31) |

Starts are fixed and paired across backends. E2/E3 starts lie on zero-capacity cells, so the
agents must explore before their first harvest.

## 4. Regeneration regimes

Rates are fractions of **local cell capacity** per step. This makes the four regimes
comparable across cells with different capacities.

| Regime | Fraction per step | Time to refill from 0 |
|---|---:|---:|
| R1 none | 0.0 | never |
| R2 slow | 0.0005 | 2,000 steps |
| R3 intermediate | 0.002 | 500 steps |
| R4 rapid | 0.008 | 125 steps |

Rationale: R1 tests pure depletion; R2 is slower than the 600-step episode; R3 is close to
the episode scale; R4 is much faster. The set spans qualitatively different revisit
economics. Rates were fixed before the main run and are not selected per backend.

## 5. Map manifest and reproducibility

`results/map_manifest.json` records, for every environment and seed:

- total initial capacity;
- number of resource-bearing cells;
- minimum nonzero and maximum capacity;
- unique capacity count;
- SHA-256 of the float64 capacity array.

The map generator is deterministic in (environment, seed). No backend can alter maps.
