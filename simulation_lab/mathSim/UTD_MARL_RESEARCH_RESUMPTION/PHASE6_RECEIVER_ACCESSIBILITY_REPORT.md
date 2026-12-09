# PHASE 6 — Stage C: Receiver-Accessibility Window

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN. **Receiver model:** the *actual* MARL observation transform — own cell + 4 von-Neumann neighbours ([`_obs_single`](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py#L181-L191)).
**Raw evidence:** `scripts/phase6_stageC_receiver.json` · **Script:** `scripts/run_phase6_stageC_receiver.py`
**Evidence class:** **SIMULATION-OBSERVED** (deterministic → exact single runs).

---

## C.0 Purpose

A persistent trace is only useful if an **independent receiver can encounter it while it is still behaviourally relevant**. For each sender scenario: run the sender trajectory (400 steps), let the substrate rest for an interval R, then measure the M present **in the receiver's actual observation window** (own cell + 4 neighbours) for a receiver placed on any cell.

We separate:
- **Physical persistence** — max M over cells.
- **Accessibility** — max M in the receiver's real observation window.
- **Accessible footprint** — number of cells whose receiver-window M clears each level.
- **Accessibility lifetime** — the rest interval at which the accessible window falls below a level.

## C.1 `camp` (sender camps one cell; trace peak 0.138)

| rest | rest (s) | persistence max M | accessibility max M | cells win ≥0.1 | ≥0.03 | ≥1e-3 | ≥1e-5 |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 0.13824 | 0.13824 | 4 | **5** | 9 | 14 |
| 40 | 10 | 0.14036 | 0.14036 | 4 | **5** | 9 | 14 |
| 200 | 50 | 0.12344 | 0.12344 | 4 | **5** | 10 | 15 |
| 800 | 200 | 0.07707 | 0.07707 | 0 | **5** | 12 | 16 |
| 1600 | 400 | 0.04294 | 0.04294 | 0 | **4** | 13 | 16 |
| 3200 | 800 | 0.01509 | 0.01509 | 0 | 0 | 14 | 16 |
| 6400 | 1600 | 0.00257 | 0.00257 | 0 | 0 | 11 | 16 |

**Reading:** when a trace forms, it is **persistent and accessible for a long window**: M ≥ 0.1 over 4 cells for up to ~200 s of rest; M ≥ 0.03 over 5 cells for up to ~400 s; the accessible window drops below 0.03 only at ~800 s of rest. **For the camping regime, neither persistence nor spatial encounter is the bottleneck.**

> Note on the metric `adjacent_only_max_M`: it equals the persistence max in every row because the *best* receiver position is always one that stands **adjacent to the trace peak**, so the maximum over neighbours recovers the peak. The true *one-cell-away* accessibility is the Stage-A Manhattan-ring-1 value (**≈1.5% of the peak**, e.g. 0.00072 for a 0.0485 trace). A receiver standing **on** the trace sees full M; a receiver merely next to it sees ~1.5%.

## C.2 `patrol_dwell10` (dwell-10 patrol; trace peak 0.023)

| rest | rest (s) | persistence max M | accessibility max M | cells win ≥0.03 | ≥0.01 | ≥1e-3 |
|---|---|---|---|---|---|---|
| 0 | 0 | 0.02248 | 0.02248 | **0** | 10 | 10 |
| 40 | 10 | 0.02330 | 0.02330 | 0 | 10 | 10 |
| 200 | 50 | 0.02118 | 0.02118 | 0 | 10 | 10 |
| 800 | 200 | 0.01489 | 0.01489 | 0 | 10 | 14 |
| 1600 | 400 | 0.00949 | 0.00949 | 0 | 0 | 14 |
| 3200 | 800 | 0.00406 | 0.00406 | 0 | 0 | 12 |
| 6400 | 1600 | 0.00086 | 0.00086 | 0 | 0 | 0 |

**Reading:** a **4-cell patrol that dwells 10 steps per cell** never reaches the ≥0.03 band (it peaks at 0.023); it is accessible as a *weak* trace (≥0.01) for ~200 s over 10 cells, but never crosses the level that the Phase-3 amplification was measured at.

## C.3 `move_harvest_alt` and `resource_greedy`

| scenario | max accessibility M (any rest) | first level ever cleared |
|---|---|---|
| `move_harvest_alt` | 0.001306 | ≥1e-3 (6 cells) |
| `resource_greedy` | 8.45e-6 | **none** (never reaches even 1e-5) |

**Reading:** the moving-harvester trace is 2 orders of magnitude below a camping trace; the reward-greedy trace is **never accessible at any level ≥1e-5**.

## C.4 Findings

1. **Persistence/encounter is NOT the primary bottleneck.** The traces that *do* form (camp) remain spatially accessible (5 cells ≥0.03) and temporally accessible (≥400 s) far longer than any plausible interaction gap.
2. **The bottleneck is upstream: whether a trace forms at all.** For the moving-harvest, greedy and random regimes there is essentially nothing to encounter (Stage B).
3. **Accessibility is single-cell-dominant.** A receiver must stand **on** the trace cell to see the full M; one cell away it sees ~1.5%.
4. **The accessible footprint for a real mobile sender is zero** at every level ≥1e-3 for `resource_greedy`, and zero ≥0.03 for `move_harvest_alt`.

## C.5 Controls / checks

- **Boundary effects:** the 4×4 grid is fully populated; footprint counts include edge cells. No receiver window falls outside the grid (missing neighbours treated as zero M, consistent with [`_obs_single`](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py#L186-L189)).
- **Initial-state contamination:** rest intervals are applied by *continuing the same* environment through REST steps (cumulative decay), not by re-instantiating.
- **Resource depletion:** held identical to the sender run; resource is decoupled from M in this substrate.
- **Observation leakage:** none — the receiver is not simulated here; only its observation *window* is measured.

---
*Stage C shows the accessibility window is generous **when a trace forms**, and that for mobile trajectories no trace forms. Stage D then asks the decisive causal question: given a formed, accessible trace, does an independent receiver actually change behaviour because of M?*
