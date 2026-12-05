# PHASE 2 — MEMORY FORMATION AND DECAY: FINDINGS AND DESIGN DECISIONS

Data: `data/phase2/*.csv` (all produced by JUnit experiment classes against the
production `SubstrateState.applyUnifiedFieldStep`, commit `a63713e` + A-1 tree state).
Reproduce: `./gradlew test --tests "com.utdmod.tension.experiments.*"`.

## 1. Formation diagnosis (defect D-1) — CONFIRMED and ROOT-CAUSED

The campaign failure is reproduced headlessly by the campaign-realistic regime
(0.2 blocks/s stone mining, movement impulses discarded because Baritone pathing at
0.6–0.7 m/s fell under the 0.01 sq-displacement floor):

- At θ_M = 0.02: peak A = 0.045 but qualification never holds 10 s continuously →
  **M = 0.0036 after 1200 s** (exp2_5, `preA1_baritone_nomove_sparse`).
- At θ_M = 0.05 (the documented value): no regime with movement absent forms M at all
  (exp2_1: `walk_pre`, `mine02` → M = 0).

Root cause is therefore compound: **(a)** movement below the displacement floor
contributed zero input (fixed by the in-tree A-1 amendment: floor 0.0004, ×2 gain),
**(b)** the θ_M = 0.02 threshold leaves no margin for sparse stationary mining
(campaign peak A 0.0194 was within 3 % of the threshold).

## 2. Threshold selection (exp2_1, exp2_5, exp2_3)

Candidate thresholds 0.008 / 0.010 / 0.012 measured against steady and intermittent
regimes. Results (M formed after 1200 s):

| Regime (post-A-1 movement counted where noted) | θ=0.008 | θ=0.010 | θ=0.012 | θ=0.02 |
|---|---|---|---|---|
| 0.5 bps mining, stationary | 0.89 | 0.87 | 0.85 | 0.75 |
| 0.2 bps mining, stationary (sparse) | 0.10 | 0.06 | 0.04 | **0.0036** |
| 0.2 bps mining + walking (80 % duty) | 1.14 | 1.12 | 1.11 | 1.05 |
| Walking only | 0.86 | 0.84 | 0.82 | 0.73 |
| 1 bps machine mining | 1.66 | 1.66 | 1.65 | 1.63 |
| Isolated stone block / 60 s (negative control) | 0 | 0 | 0 | 0 |
| Zero input (negative control, 10 h) | 0 | 0 | 0 | 0 |

**Decision: θ_M = 0.012.** Justification:

1. Post-A-1, formation is robust for every regime with a present, moving player at any
   candidate including 0.02 — the change is not needed for and does not distort those.
2. Sparse *stationary* deliberate mining (0.2 bps, the historical campaign pattern)
   crosses into formation only at ≤ 0.012; at 0.012 the formed M (0.04) sits at the
   ecological gate, i.e. marginal and self-limiting — proportional, not saturating.
3. False formation is impossible at all candidates (isolated events peak at A ≈ 0.003;
   the 10 s qualification requires sustained input).
4. Campaign evidence margin: observed A max 0.0194 gives 62 % headroom at 0.012.
5. 0.008/0.010 add no new true regime (the sparse-stationary case forms at 0.012
   already) — rejected as gratuitously permissive.

This is a **threshold correction**, not a gain change: `memoryFormationGain` (0.02),
qualification window (10 s) and ramp (5 s) are all retained.

## 3. Memory decay model (exp2_2, exp2_4) — measured, no coefficient change

- Rest half-life (D = 0): 476 s ≈ 8 min. With D retained (pinned 0.5 / 1.5): 666 s /
  1046 s. Effective decay = `0.4 · memoryDecayRate (2.0E-4) · (2+3(1−A)) · shape ·
  1/(1+0.8D)` per step, as documented.
- Under light residual activity (E = 0.002/step, A ≈ 0.01) with D = 1.5, M persists at
  1.10 after 24 h — the activity-forgetting factor slows decay ~5×.
- 400-block burst (100 s): M_gate (0.0417) survives 22 min; 100-block burst over 100 s:
  ~5–6 min. Saturating single-chunk drive: M_gate survival ≈ 76 min (audit, reproduced
  qualitatively).
- **Residual M after activation stops: zero within hours** (all rest cases, 24 h
  relaxation → M = 0.000).

**Decision: retain `memoryDecayRate = 2.0E-4`.** The measured intermediate-trace
timescale (minutes–hours at rest, up to days under D retention and light activity) is
consistent with the documented role "intermediate historical trace" (README: memory over
hundreds-to-thousands of ticks). No defensible evidence exists for a different value;
the documented 0.001 (D-10) is stale documentation, not a target. The ecological
durability problem is NOT M's decay rate — it is the gate (Phase 5) and D's collapse
(Phase 3).

## 4. Structural finding feeding Phase 3 (defect D-3, D-4)

- In coupled evolution after a 400-block burst, **D returns to 0.000 within 24 h**:
  the depth ledger is exposure-driven (A/flow/organization terms), so when activity
  stops, only decay remains (effective 1.2E-4/step → hours-scale fade from realistic
  levels). D does not preserve a record of the disturbance that created it.
- Because D collapses, the D-retention that gives M day-scale persistence also
  disappears in coupled operation (pinned-D series only survive because D was pinned).

Consequence: the correction for "structural history outlasting memory" must (a) make D
formation proportional to accumulated physical disturbance (E, Phase 3) rather than
ongoing exposure alone, and (b) give D a decay timescale of weeks (Phase 3 sets the
number with a sensitivity sweep), while M stays intermediate. This is a Phase 3 design
decision recorded here as the measured motivation.

## 5. D-8 note (mining escalation)

The rate multiplier `1 + 0.12·recentRate` is bounded in production by the 0.98/step
decay (equilibrium multiplier ≈ 1 + 0.12·50·λ_bps ≈ 4 at 0.5 bps), so D-8 is
**downgraded from defect to observation**; no change. (The experiment initially
modelled it unbounded, which produced clamp-saturated A; the production decay makes
that unreachable.)

## 6. Decisions carried into the implementation specification

| Parameter | Current | Decision | Evidence |
|---|---|---|---|
| θ_M (`memoryFormationThreshold`) | 0.02 | **0.012** | exp2_5: sparse stationary mining; negative controls; campaign A margin |
| `memoryFormationGain` | 0.02 | retain | formation amplitude already saturates M ≤ 2.0 via logistic |
| `memoryQualificationSeconds` | 10 | retain | intermittency is the protection against spikes; shortening is not needed post-A-1 |
| `memoryDecayRate` | 2.0E-4 | retain | exp2_4 measured half-lives match documented intermediate role |
| Documentation θ_M (D-10) | 0.05 | update EQUATIONS.md/PARAMETER_CATALOG.md to measured values | drift correction |
