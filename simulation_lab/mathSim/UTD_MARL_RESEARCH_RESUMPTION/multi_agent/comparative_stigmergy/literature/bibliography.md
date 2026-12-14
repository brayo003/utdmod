# Phase 12A — Comparative Stigmergy: Bibliography

Primary references underpinning the conventional baselines (Models A and B). Each entry states
the exact claim taken from the source and how it is used here.

## Model A — continuous spatial pheromone

**[H-W06] Heiko Hamann and Heinz Wörn, "An Analytical and Spatial Model of Foraging in a Swarm
of Robots", Swarm Robotics (SAB 2006), LNCS 4433, pp. 43–55 (also SAB 2006 workshop).**
- Pheromone is a *continuous intensity* laid on a fixed grid of quadratic *patches* over the
  arena (patch size chosen so a patch fits the robot sensor footprint).
- Per-patch update (verbatim from the paper): the pheromone intensity is updated each step by
  `i_{t+1} = (1 − e − d) i_t + d · Σ_{n ∈ N} (i_n − i_t)`, where `e` = evaporation rate,
  `d` = diffusion rate, and `N` = the **von Neumann neighbourhood of range one**.
- Used here: Model A uses exactly this discretisation, with `rho = e`, `D = d`, reflecting
  (Neumann) boundaries. Reproduces stably for reasonable `(e, d)`.

**[D-S04] Marco Dorigo and Thomas Stützle, "Ant Colony Optimization", MIT Press, 2004.**
- Classical ACO reinforces solution-construction components (graph edges) by *solution quality*:
  `τ_ij ← (1 − ρ) τ_ij + Σ_k Δτ_ij^k`, with `Δτ_ij^k ∝` quality of ant k's solution.
- Used here: this is the basis for the **secondary** Model-A variant A2 (quality-dependent
  reinforcement). Applying it to a *spatial field* is an explicit ADAPTATION; ACO is not merely
  another name for a spatial pheromone. A1 (constant deposition) and A2 (quality-dependent) are
  reported **separately** and never merged.

## Model B — environmental stigmergy (attraction / repulsion)

**[P01] David Payton, Mike Daily, Regina Estkowski, Mike Howard, Craig Lee, "Pheromone
Robotics", Autonomous Robots 11(3): 319–324, 2001 (HRL Laboratories).**
- Virtual pheromones produce *attraction / repulsion* behaviours driven by beacon intensity:
  robots disperse using attraction/repulsion primitives; a discovered resource emits a pheromone
  message; "decrease of pheromone beacon intensity with distance provides a basis for robot
  attraction and repulsion".
- **Critical caveat:** in Payton's system the pheromones are *relayed robot-to-robot* — they are
  tied to the **robots, not to fixed locations** — and the paper gives behavioural primitives,
  not a field PDE.
- Used here: the *attraction/repulsion concept* motivates Model B's two channels (T+ attractor,
  T− repulsor). Because Payton's canonical mechanism is a mobile relay (not a fixed-cell grid
  field), the fixed-cell two-channel form implemented here is labelled an **ADAPTED REFERENCE
  MODEL**, with the field discretisation borrowed from [H-W06]. See `model_formulations.md`.

## Supporting / contextual references

**[T-D03] G. Theraulaz, J. Gautrais, S. Camazine, J.-L. Deneubourg, "The formation of spatial
patterns in social insects: from simple behaviours to complex structures", Phil. Trans. R. Soc.
Lond. A 361:1263–1282, 2003.** — two-pheromone / stigmergic pattern formation background.

**[N-Φ] (context only) diffusion + advection chemotactic swarm models (e.g. COS-Φ).** —
not used as a baseline; noted because it shows field stigmergy is a recognised modelling family.

---

### Verification status
- Model A discretisation: **matches [H-W06] directly** (von Neumann patch update; evaporation +
  diffusion). VERIFIED against the paper text.
- Model A variant A2: **matches [D-S04]** in the algorithmic sense; spatialisation is an
  adaptation (labelled).
- Model B: **[P01] verified** for the attraction/repulsion concept; the fixed-cell two-channel
  PDE is **NOT** from a single canonical publication → labelled ADAPTED REFERENCE (not canonical).
