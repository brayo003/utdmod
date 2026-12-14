# Phase 12A — Model Formulations

Exact, reproducible statements of every backend in the comparative benchmark. Production UTD
equations are **not** restated here — Model C delegates to the frozen
`scripts/java_faithful_substrate.py` (see its module docstring).

---

## Model A — Continuous spatial pheromone  (`models/virtual_pheromone.py`)

**Primary rule (A1, constant deposition — APPROVED primary).**

```
Q_t(x) = q          if a successful harvest occurred at x this step
       = 0          otherwise

P_{t+1}(x) = (1 − rho) P_t(x) + D · Σ_{n ∈ N(x)} ( P_t(n) − P_t(x) ) + Q_t(x)
```
- `N(x)` = von Neumann neighbours of range 1; reflecting (Neumann) boundaries.
- Default `rho = 0.05`, `D = 0.20`, `q = 1.0`.
- **Stability / non-negativity:** the self-coefficient is `(1 − rho) − 4D`, so non-negative
  convex combination requires **`D ≤ (1 − rho)/4`**. The naive `D ≤ 0.25` is only the `rho = 0`
  special case. Enforced in the constructor and tested in `tests/test_numerical_dynamics.py`.

**Secondary rule (A2, quality-dependent reinforcement — REPORTED SEPARATELY).**
```
Q_t(x) = q · min(1, yield / yield_ref)   on a successful harvest (ACO-style), else 0
```
Labelled an adaptation (see bibliography [D-S04]); never merged with A1.

Deposition is buffered in `deposit()` and applied once inside `evolve()` (production convention).

---

## Model B — Environmental stigmergy, attraction/repulsion
(`models/environmental_stigmergy.py`) — **ADAPTED REFERENCE MODEL**

Two continuous fields, both with the [H-W06] update of Model A:

```
Tplus_{t+1}  = (1 − rho) Tplus_t  + D · Lap(Tplus_t)  + Qplus_t
Tminus_{t+1} = (1 − rho) Tminus_t + D · Lap(Tminus_t) + Qminus_t

Qplus_t (x)  = q_attract   if a successful harvest occurred at x this step, else 0
Qminus_t (x) = q_repel     if an agent occupied x this step, else 0
```
- Default `rho = 0.05`, `D = 0.20`, `q_attract = q_repel = 1.0`; reflecting boundaries.

**Source vs adaptation (explicit).**
- *From the literature:* the attraction/repulsion virtual-pheromone **concept** (Payton et al.
  2001 [P01]); the evaporation+diffusion **field discretisation** (Hamann & Wörn 2006 [H-W06]).
- *Adapted here (not from any single paper):* the fixed-cell two-channel grid form; the per-cell
  deposit rules (T+ on harvest, T− on occupation); the two fields sharing one `rho`/`D`.
- **Sensing/response** (gradient ascent on T+, descent on T−) is a **policy** concern and is
  documented but **not enforced** by the substrate — the substrate only exposes `T+`, `T−` per
  cell. Payton's canonical mechanism is a **robot-relayed** pheromone, so this grid version must
  not be presented as canonical.

---

## Model C — UTD adapter (`models/utd_adapter.py`)

Wraps the **frozen** substrate (`java_faithful_substrate.Grid`, optional `AccelGrid`) behind the
`Substrate` contract. It re-expresses ONLY the production impulse interface that
`FaithfulMARLEnv` feeds to `Grid.integrate` (`ext[(x,y)] += impulse_magnitude`,
`ext_blocks[(x,y)] += 1`, action-gated on HARVEST, independent of yield). No equation,
coefficient, or update order is altered. Exposes the five observable fields
`(activation, memory, fieldDepth, baseline, structuralResistance)` and the Tier-2 hook
`inhibition_fields(x,y) -> (activation, fieldDepth)`. Bit-parity verified in
`tests/test_utd_parity.py` against `FaithfulMARLEnv`, `MATwoAgentEnv`, and the W2-coupled
`Stage3Env` **separately**.

---

## Model D — No substrate (`models/no_substrate.py`)

`deposit()` / `evolve()` are no-ops; no channels. The independent-agent control. Task, resources,
actions and reward are provided by the harness (unchanged).

---

## Two environment tiers (`environment/comparative_environment.py`)

| | Tier 1 — `common` (primary) | Tier 2 — `utd_native` (UTD only) |
|---|---|---|
| movement / collision / harvest | identical to production | identical to production |
| resource regeneration | **NEUTRAL** (`min(cap, res + rate)`, substrate-independent) | production inhibition `inh = 1/(1+A+D)` (+ optional W2 coupling) |
| reward | **common task reward** (survival + harvest), identical A/B/C/D | **production reward** (survival + harvest + degradation + recovery) |
| substrate | each keeps its own deposition/evolution/observation | UTD frozen |
| result merging | Tier-1 ranking ONLY | **never merged** with Tier 1 |

**Tested invariant:** in Tier 1 the task state (positions + resource) is substrate-invariant —
A/B/C/D evolve identically for a fixed action sequence; only the observation differs.

---

## Observation — capacity-controlled representation (32-D)

One **common task channel** (normalised resource) + **five substrate slots** per sampled cell;
5 sampled cells + 2 position values → `OBS_DIM = 5·6 + 2 = 32`.

| channel | UTD (C) | Pheromone (A) | Stigmergy (B) | No-substrate (D) |
|---|---|---|---|---|
| resource | resource | resource | resource | resource |
| slot 1 | Activation | P | T+ | zero |
| slot 2 | Memory | zero | T− | zero |
| slot 3 | Field depth | zero | zero | zero |
| slot 4 | Baseline | zero | zero | zero |
| slot 5 | Structural resistance | zero | zero | zero |

Structural zeros carry an **explicit mask** (`observation_adapter.slot_mask`): a `False` slot is
exactly 0.0 by construction and must be masked/ignored, never read as a measured zero.

**Native mode** (`observation_adapter.native_observe`) keeps each substrate's own representation
+ per-cell resource + position; dimensions DIFFER by model (C=32, A=12, B=17, D=7). A shared
policy must not silently force native representations into one architecture without this
documented adapter.

---

## Reward architecture (four distinct mechanisms — never conflated)

1. **Substrate deposition** — an agent ACTION modifies the environment.
2. **Substrate evolution** — the modification persists / spreads / decays.
3. **Agent reward** — the optimisation signal (`reward_adapter`).
4. **Policy learning** — behaviour change from experience (out of scope; no training).

A pheromone deposit is **not** a reward; UTD's recovery reward is **not** equivalent to
substrate deposition. The Tier-1 comparison uses the common task reward for every backend;
native reward configurations (UTD production reward) are a **separate experimental factor**.
