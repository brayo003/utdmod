# Stage 2b-B — PREREGISTRATION: Opportunity-Validated PPO Discovery

**Written BEFORE any Stage 2b-B training. No post-hoc relaxation permitted.**
Companion to `STAGE2B_B_IMPLEMENTATION_PLAN.md`. This file fixes the experimental
configuration, budget, controls, and the minimum learning evidence.

## 0. Provenance and immutability

- Opportunity calibration is inherited from Stage 2b-A **and is part of this preregistration**,
  not a justification to change configuration after seeing PPO results.
- Selected condition (fixed): **patch centre (16,16); start distance D=6; horizon H=800;**
  calibrated discovery random 0.54 / blind 0.88 / scripted 0.97.
- Frozen sources (`java_faithful_substrate.py` `52bacdac…`, `faithful_marl_env.py` `e06d3878…`),
  reward coefficients, and PPO hyperparameters are not modified.
- No Git operations.

## 1. Design (fixed)

- **Arms:** A `resource_only`; B `full`; C spatially permuted sham; D `m_ablation`.
- **Seeds:** 3 independent seeds `{0,1,2}` × 4 arms = **12 runs**.
- **Training:** `T=16` episodes per run, 800 steps each, harvesting structurally disabled.
- **Starts:** fixed cyclic schedule over the 8 compass starts at D=6
  `[N(16,10), NE(20,12), E(22,16), SE(20,20), S(16,22), SW(12,20), W(10,16), NW(12,12)]`;
  training episode `e` uses start `e mod 8`. Identical schedule for every arm and seed.
- **Evaluation:** 3 greedy episodes per run on the fixed cardinal starts `[N, E, S]`
  (compass indices `[0,2,4]`), chosen before execution.
- **Snapshot:** single Stage 1b farmer snapshot at (16,16), byte-identical across all arms/seeds.
- **Farmer:** rests at (16,16) and blocks it; only the four arm cells are reachable patch targets.
- **PPO:** Stage 2a architecture and frozen hyperparameters; 5-action head; matched per-seed
  actor initialisation hash across arms.
- **Baselines:**
  - *Initial-policy baseline:* arm B's untrained actor evaluated on the 3 eval starts, per seed,
    before training.
  - *Random-policy baseline:* uniform 5-action policy evaluated on the same eval starts from the
    action-independent field (many reps, non-PPO).
- **Primary outcome:** per-episode recovery capture (sum of the frozen `r_recovery`) on the 3
  greedy eval episodes, aggregated per arm/seed; secondary: discovery, eligible steps,
  steps-on-patch, action distribution, entropy.

## 2. Execution gate (timing only)

Benchmark one arm-B run; `projected = bench_B × (1 + ceil(11/4))`. If `projected > 560 s`,
**abort before the campaign** (report benchmark only). Hard ceiling 600 s. No silent reduction of
`T`, seeds, eval episodes, or arms is allowed. Run status classified completed/failed/skipped;
the gate below applies only if **all 12 runs are completed**.

## 3. Minimum learning evidence (fixed before execution)

The run-level unit is a seed (arms paired within seed). Let `R_B` be arm B mean eval recovery,
`R_X` control mean, `D_B` B eval discovery rate, `S_B` B mean eval steps-on-patch.

**L1 — Discovery.** `D_B ≥ 0.50` (the calibrated random opportunity) in ≥2 of 3 seeds.
Discovery alone is insufficient for any positive claim.

**L2 — Beats controls.** `R_B > R_A`, `R_B > R_C`, and `R_B > R_D`; and for each control the
paired per-seed difference `R_B − R_X > 0` in ≥2 of 3 seeds.

**L3 — Beats baselines.** `R_B >` B's initial-policy baseline recovery **and** `R_B >` the
random-policy recovery baseline, each in ≥2 of 3 seeds.

**L4 — Patch occupancy.** B's mean eval recovery-eligible steps and steps-on-patch exceed the
maximum over A, C, D and exceed B's initial baseline, in ≥2 of 3 seeds.

**L5 — Reproducibility.** Every one of L2–L4 holds in ≥2 of 3 seeds, and there is no seed in which
B is below all controls.

### Decision labels

- **LEARNED EXPLOITATION (preliminary positive):** L1 ∧ L2 ∧ L3 ∧ L4 ∧ L5.
- **STRONG PRELIMINARY POSITIVE:** preliminary positive *and* L2–L4 hold in **3/3** seeds *and*
  B's eval action distribution has total-variation distance ≥ 0.10 from its own initial
  distribution.
- **PARTIAL / AMBIGUOUS:** L1 holds but the exploitation criteria (L2–L4) do not.
- **NO EVIDENCE:** L1 fails (B does not reach the calibrated discovery baseline).
- **INCONCLUSIVE:** any run failed/skipped, controls invalid (initial-state mismatch, init-hash
  mismatch), or opportunity precondition not reproduced.

## 4. Controls (must pass, reported explicitly)

- Initial physical state identical across A/B/C/D at every episode start (hash), per seed.
- Actor-init hash identical across arms within each seed.
- Independent processes (≤4, single-threaded); per-episode action RNG; independent sham and
  baseline generators; seeds recorded.
- Subsequent divergence measured. Expected **exactly 0** for activation, memory, and resource
  because harvesting is disabled (action-invariant substrate); this isolates the observation
  channel and is not a failure.
- Snapshot hash identical to the Stage 2b-A snapshot.

## 5. Reporting requirements (fixed)

Results MUST be reported at three levels — **per seed, per start, and aggregate** — for every arm:

- **Per-seed:** eval recovery, discovery rate, eligible steps, steps-on-patch, action
  distribution, entropy for each arm; paired B−A/C/D per seed.
- **Per-start:** the three eval starts `[N,E,S]` reported separately for each arm/seed, plus the
  cyclic training-start schedule coverage. Per-start results are reported **alongside** the
  aggregate, never replaced by it.
- **Aggregate:** means over eval episodes and seeds, with the L1–L5 verdict.

Rationale (binding): the cyclic training schedule and the three cardinal eval starts are **not
interchangeable samples of one start distribution**. Per-start reporting is required to reveal
whether any learned advantage is broadly useful or depends on particular starting geometry.
A positive aggregate that is carried by one start must be reported as such.

## 6. Interpretation boundary

A preliminary positive would establish that, under this fixed condition, PPO learns to occupy the
memory patch and capture more recovery than resource-only, sham, memory-ablated, initial, and
random baselines — i.e., learned exploitation of spatially organised memory in this substrate. It
would **not** establish generalisation (Stage 2b-C: unseen farmer paths, starts, seeds) nor any
claim of general UTD utility. A negative or partial outcome is bounded to this configuration and
budget.

**Three seeds support only a preliminary result.** A 2/3 pass is the registered minimum, not strong
evidence of generality; it must be labelled preliminary. Any failed/skipped run or invalid control
(initial-state mismatch, init-hash mismatch) makes the campaign **INCONCLUSIVE** regardless of the
apparent outcome. No threshold may be relaxed and no inconvenient seed may be excluded.

## 7. Out of scope

No coefficient/hyperparameter tuning; no frozen-source edits; no Git; no Stage 2b-C or Stage 3
work. Changes to any of the above after execution constitute a new experiment and must be
pre-registered separately.
