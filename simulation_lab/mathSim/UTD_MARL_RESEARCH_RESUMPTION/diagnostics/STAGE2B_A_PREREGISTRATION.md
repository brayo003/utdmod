# Stage 2b-A — PREREGISTRATION: Opportunity Calibration (read-only)

**Written BEFORE running. No result may change these criteria.**
Artifact to be produced: `stage2b_a_opportunity.py`, `stage2b_a_opportunity.json`,
`STAGE2B_A_REPORT.md`.

## Objective
Establish whether a seeker can reliably **reach** the existing Stage 1b farmer-generated memory
patch under a range of starting distances and episode horizons, using three policies, so that a
later PPO screen (Stage 2b-B) has a realistic opportunity to receive recovery reward.

## Substrate / snapshot
Reuse the Stage 1b farmer snapshot: plus-shaped 5-cell patch centred at (16,16), built with
`impulse=0.12`, `harvest_yield=0.1`, `regen=0.02`, dwell 140/cell + 160 cooldown.
Agent 0 (farmer) rests at the patch centre `(16,16)` for the whole seeker phase and **blocks that
cell** (movement collision resolves to "stay"). The seeker never harvests. Therefore the substrate
field evolves independently of the seeker's actions (verified: Stage 2a divergence = 0), so the
field time series is precomputed once with zero impulse; reachability is evaluated exactly from it.

## Policies (identical movement/collision rules)
- **Random** — uniform over the 5-action set `{REST, N, S, E, W}` (20% REST). Uninformed stochastic
  search. 10 independent repetitions per start.
- **Observation-blind** — deterministic serpentine (lawnmower) sweep from the start, ignoring the
  field entirely. Uninformed systematic search. 1 run per start.
- **Scripted (Stage 1b)** — the Stage 1b seeker rule on the genuine local A,M field: REST when
  `A<0.01 ∧ M>0.333` (economic gate); REST when `M>0.15 ∧ A≥0.01`; else move up the local observed
  M gradient (self + 4 neighbours); else a uniform-random fallback move. 10 repetitions per start
  (fallback is stochastic).

## Sweep (fixed)
- Distances `D ∈ {4, 6, 8, 10, 14}` (Euclidean, patch centre → start).
- Horizons `H ∈ {300, 500, 800}` steps.
- Starts: 8 compass directions per D (clipped to grid; patch cells excluded).
- Discovery = the seeker ever occupies one of the **4 reachable patch arm cells**
  `(16,15),(16,17),(15,16),(17,16)` within H steps (centre is blocked).

## Success criteria (fixed BEFORE seeing results)
A configuration `(D,H)` is **OPPORTUNITY-VALID** iff, over its runs:
- **C1 (positive control exploitable):** scripted discovery rate ≥ **0.90**
- **C2 (uninformed stochastic reachability):** random discovery rate ≥ **0.50**
- **C3 (uninformed systematic reachability):** blind discovery rate ≥ **0.50**

## Selection rule (fixed BEFORE seeing results)
If at least one config is OPPORTUNITY-VALID, select the valid config with the **largest D**
(farthest start; hardest) and, among ties, the **smallest H** (shortest horizon). That config is
the recommended opportunity-valid training condition for Stage 2b-B.
If none is valid, **Stage 2b-A FAILS**: Stage 2b-B (PPO) is **not** justified.

## Boundaries
Read-only; frozen files untouched; no training; no Git; wall-clock ceiling 600 s. Thresholds and
selection rule above are immutable for this experiment. Any future change is a new pre-registered
experiment.
