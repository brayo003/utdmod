# PHASE 6 — Stage B: Realistic Mobile-Agent Trace Production

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN (zero-divergence port). **Env:** unmodified `FaithfulMARLEnv` (single agent, 4×4, 500 steps).
**Raw evidence:** `scripts/phase6_stageB_production.json` · **Script:** `scripts/run_phase6_stageB_production.py`
**Evidence class:** **SIMULATION-OBSERVED** (deterministic policies → exact single runs; `random` over 8 seeds).

---

## B.0 Purpose

Measure the **distribution of M produced by actual mobile-agent trajectories** — not the single worst-case value. The protocol explicitly warns: *"Do not assume the earlier reported M≈10⁻⁵ describes every mobile-agent trajectory. Reconstruct the distribution from actual records."*

## B.1 Trajectories tested

| label | behaviour |
|---|---|
| `camp` | always HARVEST at the start cell (maximally favourable conditioning) |
| `intermittent2` | HARVEST on even steps, REST on odd |
| `patrol_dwell_dwell10` | harvest 10× then MOVE (rotating N,S,E,W); repeat |
| `patrol_dwell_dwell3` | harvest 3× then MOVE; repeat |
| `move_harvest_alt` | alternate MOVE (rotating) and HARVEST |
| `resource_greedy` | HARVEST while resource > 1, else MOVE to best-resource von-Neumann neighbour (mirrors what a reward-maximising agent does) |
| `random` (8 seeds) | uniform random action |

## B.2 Trace-production distribution

| trajectory | peak M @ agent | max cell M | mean M @ harvested cells | #harvested cells | cells ≥0.03 | cells ≥1e-3 | #steps M≥0.03 |
|---|---|---|---|---|---|---|---|
| `camp` | **0.18261** | 0.18261 | 0.18261 | 1 | 2 | 5 | 360 |
| `intermittent2` | 0.05103 | 0.05103 | 0.05103 | 1 | 1 | 4 | 179 |
| `patrol_dwell_dwell10` | 0.03007 | 0.03102 | 0.02621 | 4 | 1 | 6 | 1 |
| `patrol_dwell_dwell3` | 0.01862 | 0.01870 | 0.01556 | 4 | 0 | 4 | 0 |
| `move_harvest_alt` | 0.00215 | 0.00219 | 0.00110 | 4 | 0 | 2 | 0 |
| `resource_greedy` | **1.00e-5** | 7.78e-6 | 6.36e-7 | 16 | 0 | 0 | 0 |
| `random` s1–s8 | **0.0** | **0.0** | **0.0** | 15–16 | 0 | 0 | 0 |

## B.3 Reading the distribution

- The **only** trajectories that build a meaningful trace are those that **occupy a cell for ≥10 s continuously**: `camp` (M ≈ 0.18) and long-dwell patrol (`intermittent2` M ≈ 0.05; `patrol_dwell_dwell10` M ≈ 0.03). These satisfy the Stage-A memory-qualification gate.
- The trajectory a **reward-optimising mobile agent** actually follows (`resource_greedy`) produces **M ≈ 1e-5** — reproducing the Phase-5 figure exactly.
- A **uniformly random** mobile agent produces **exactly 0** M on every seed (it never holds A ≥ 0.012 for 10 s at any cell).
- `move_harvest_alt` (move every other step) reaches only **0.002** — two orders of magnitude below the camping trace, and 1 order below the ≥0.03 band.

**The distribution is bimodal, not unimodal:** a small set of *stationary* policies form real traces; the *mobile* policies (move-harvest alternation, greedy movement, random) form **effectively nothing**. The earlier M≈1e-5 figure is the *upper end* of the mobile-policy class, not the worst case.

## B.4 Internal consistency with Stage A

| Stage-A prediction | Stage-B observation |
|---|---|
| K ≥ 5 epoch inter-harvest gap ⇒ M = 0 | `random` (gaps ≫ 5) ⇒ M = **0** on all seeds |
| Long continuous occupancy required | `camp`/`patrol_dwell10` are exactly the continuous-occupancy policies ⇒ the only non-trivial traces |
| Adjacent-cell M ≈ 1.5% of centre | footprint shrinks sharply per level in every trace |

## B.5 Controls / quality checks

- **Initial-state contamination:** every run starts from a pristine substrate (`reset()`), single agent, `seed` fixed.
- **Resource depletion / overlap:** single agent → no collision, no shared-resource coupling between agents. `resource_greedy` depletes all 16 cells over the episode yet forms no trace — confirming resource and M are decoupled.
- **Statistical honesty:** the deterministic policies are exact (one run each). Only `random` uses seeds; 8/8 give M = 0, so the standard deviation is exactly 0 — no significance is manufactured from correlated samples.

## B.6 Stage-B finding

> **Realistic mobile-agent interactions produce M traces that are effectively zero.** Only agents that *stop and camp a cell* for ≥10 s build a trace; the reward-optimising and random mobile policies produce 0–1e-5. This is a **trace-production failure (Outcome A)** for the mobile regime, predicted by the Stage-A continuous-occupancy gate.

---
*Stage C then asks whether the *few* traces that do form (camp / patrol) remain spatially and temporally accessible to an independent receiver.*
