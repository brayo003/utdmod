# Stage 2b-B — Implementation Plan: Opportunity-Validated PPO Discovery

**Status: PLANNING ONLY. Not authorized to execute. No PPO has been run for Stage 2b-B.**
Read-only with respect to frozen sources. `java_faithful_substrate.py` (`52bacdac…`) and
`faithful_marl_env.py` (`e06d3878…`) remain untouched. No Git operations. No coefficient
changes. No hyperparameter tuning.

This plan resolves the three items requested before execution: **training budget for 800-step
episodes, number of independent seeds, and the minimum learning evidence**. The binding
criteria are in `STAGE2B_B_PREREGISTRATION.md` and must be frozen before launch.

---

## 1. What is fixed by Stage 2b-A (cannot be changed after seeing PPO data)

From `STAGE2B_A_REPORT.md` (pre-registered selection: largest D, then smallest H):

| parameter | selected value |
|---|---|
| patch centre | (16, 16), plus-shaped, 5 cells |
| seeker start distance `D` | 6 (Euclidean, patch centre → start) |
| episode horizon | 800 steps |
| harvesting | structurally disabled (5-action head) |
| farmer | rests at patch centre, blocks (16,16) |
| snapshot | Stage 1b farmer-generated, `impulse=0.12`, `yield=0.1`, `regen=0.02`, dwell 140 + cooldown 160 |
| opportunity (calibrated) | random 0.54, blind 0.88, scripted 0.97 discovery |

The 2b-A calibration aggregated the **8 compass starts** at D=6:
`N (16,10), NE (20,12), E (22,16), SE (20,20), S (16,22), SW (12,20), W (10,16), NW (12,12)`.
Per-start random discovery ranges 0.2–0.9 (aggregate 0.54), so no single start represents the
calibrated condition. **Decision (pre-registered): training uses a fixed cyclic schedule over all
8 compass starts**, episode `e` → start `e mod 8`. This reproduces the calibrated aggregate and
prevents post-hoc start selection. Eval uses the three cardinal starts (indices `[0,2,4]` =
N, E, S), chosen geometrically before any PPO result.

**Snapshot identity:** unlike Stage 2a (which varied the centre by seed), every seed/arm in 2b-B
uses the **same** centre (16,16) snapshot, so all arms share byte-identical physics. Each worker
rebuilds it deterministically and asserts its hash equals the parent's.

---

## 2. Training-budget resolution (800-step episodes)

### 2.1 Projection model (anchored on the Stage 2a benchmark)

Stage 2a measured a single worker (seed0/armB) at **66.6 s** for
`snapshot(860 steps) + 10 train×500 + 3 eval×500 + 2 random×500`. Fitting
`t ≈ 10 s + 0.0068 s × env_steps` reproduces that (66.8 s). For 2b-B, per run:

- snapshot: 860 steps
- training: `T × 800`
- eval: `3 × 800`
- initial-policy eval: `3 × 800` on **arm B only** (B's untrained baseline)

So non-B run steps `= 860 + 800(T+3)`, B run steps `= 860 + 800(T+6)`.

### 2.2 Seed count and campaign shape

**Recommended: 3 independent seeds (0, 1, 2) × 4 arms = 12 runs.** Four workers, each
single-threaded → exactly 3 waves. Three seeds is the minimum consistent with the preregistered
"reproducible across independent seeds" requirement (effect must hold in ≥2/3 seeds). Four seeds
would require 4 waves and force `T` down to ≤12 to stay under the ceiling.

### 2.3 Projected wall time (3 seeds, 4 workers, benchmark-first)

| train eps `T` | non-B run | B run | projected campaign (bench + 3×B) | ≤560 s gate |
|---|---|---|---|---|
| 10 | 86.6 s | 102.9 s | ~412 s | yes |
| 12 | 97.5 s | 113.8 s | ~455 s | yes |
| 14 | 108.3 s | 124.7 s | ~499 s | yes |
| **16** | **119.2 s** | **135.5 s** | **~542 s** | **yes (recommended)** |
| 18 | 130.1 s | 146.4 s | ~586 s | no |

**Decision: `T = 16` training episodes**, 3 eval episodes, 3 seeds, 4 workers. Projected ~542 s,
leaving ~58 s to the 600 s ceiling. This is deliberately the largest budget that fits with margin;
18 does not fit.

**Pre-registered execution gate (timing only, never results):**
1. Check CPU/memory; cap workers at 4, each single-threaded.
2. Benchmark **one arm-B run** (the longest) and compute
   `projected = bench_B × (1 + ceil(11/4))`.
3. If `projected > 560 s`, **abort before launching the campaign** and report the benchmark run
   only. The experiment is then not run; it is not silently shrunk.
4. If it passes, launch the remaining 11 runs. Global hard deadline 600 s; any run that would
   cross it is aborted at an episode boundary and classified (never counted as completed).

No post-hoc reduction of `T`, seeds, eval episodes, or arms is permitted to rescue an overrun.

---

## 3. Experimental conditions (four arms, unchanged from 2a except where noted)

| arm | observation | purpose |
|---|---|---|
| A | `resource_only` | baseline (no substrate information) |
| B | `full` | genuine UTD information |
| C | spatially permuted sham (`ShamMARLEnv`) | spatial-correspondence control |
| D | `m_ablation` (M zeroed) | memory-channel contribution |

Kept exactly from Stage 2a:
- PPO architecture (`observation_dim=32, hidden=64, 5 actions`), frozen hyperparameters
  (`lr=3e-4, γ=0.99, λ=0.95, clip=0.2, entropy=0.01, value=0.5, grad_clip=0.5`, 4 epochs,
  minibatch 128).
- 5-action map `0→REST, 1→N, 2→S, 3→E, 4→W`; HARVEST excluded structurally.
- Matched initialisation: per-seed actor-init hash identical across arms (`POLICY_INIT_BASE+seed`).
- Per-process isolation: independent processes, single thread each; per-episode action RNG,
  independent sham generator per arm/episode, separate baseline RNGs; all seeds recorded.

Changed from Stage 2a:
- centre fixed at (16,16) for all seeds; horizon 800; `T=16`; 3 seeds; cyclic 8-start schedule;
  3 eval starts `[N,E,S]`.
- random-policy baseline is computed **outside PPO** from the action-independent field (many
  reps), not from per-run random episodes; this is cheaper and gives more reps.
- arm B additionally runs a pre-training (untrained-actor) eval of 3 episodes on the same eval
  starts, giving B's initial-policy baseline directly.

---

## 4. Harness design (`diagnostics/stage2b_b_ppo.py`)

Reuse the validated machinery from `stage2a_ppo_screen.py`:

1. `activate("accelerated")`, `limit_threads(1)`, `torch.set_num_threads(1)`.
2. Build snapshot once in the parent at centre (16,16); compute its state hash. Each worker
   rebuilds and asserts equality.
3. Precompute the action-independent field once (zero impulse) for H=800 — used only for the
   non-PPO random baseline and for an integrity check; training/eval still run through the frozen
   env so reward semantics are exact.
4. `run_job(seed, arm)`:
   - build env for the arm, restore snapshot, set farmer at (16,16), seeker at the episode start.
   - if arm B: 3 greedy eval episodes with the untrained actor → initial baseline; reset
     policy buffers/RNG after.
   - for `e in range(16)`: start = compass[e mod 8]; restore; rollout 800 steps with the arm's
     observation; add to buffer; `policy.update(...)`; record action counts, entropy, recovery,
     discovery, steps-on-patch, weight delta.
   - 3 greedy eval episodes on starts `[N,E,S]` → primary outcome.
   - write per-run atomic JSON; status `completed` only if 16/16 train + 3/3 eval (and 3/3
     initial for B) with no deadline skips.
5. Aggregation reported at three levels — **per seed, per start, and aggregate** — for every arm:
   eval recovery, discovery rate, eligible steps, steps-on-patch, action distribution, entropy;
   paired B−A/C/D per seed; B vs initial and vs random baseline. Per-start results for `[N,E,S]`
   are reported alongside the aggregate (the cyclic schedule and cardinal eval starts are not
   interchangeable samples); a positive aggregate carried by one start must be flagged. Apply the
   preregistered gate verbatim.
6. Controls asserted and reported: initial-state hash equality across arms; actor-init hash
   equality within seed; measured subsequent divergence (expected exactly 0 because harvest is
   disabled — this isolates the observation channel).

Artifacts: `stage2b_b_ppo.py`, `stage2b_b_runs/{seed}_{arm}.json` (atomic), `stage2b_b_ppo.json`,
`STAGE2B_B_REPORT.md`.

---

## 5. Minimum learning evidence (summary — full text in the preregistration)

Discovery-rate advantage is **not** sufficient. For a **preliminary positive (learned
exploitation)** all of the following must hold, with the run-level unit being a seed (paired
across arms):

- **L1 Discovery:** B eval discovery rate ≥ 0.50 (matches the calibrated random opportunity) in
  ≥2/3 seeds.
- **L2 Beats controls:** B mean eval recovery > each of A, C, D, and paired B−X > 0 in ≥2/3 seeds.
- **L3 Beats baselines:** B mean eval recovery > its own initial-policy baseline **and** > the
  calibrated random-policy recovery baseline, in ≥2/3 seeds.
- **L4 Patch occupancy:** B mean eval recovery-eligible steps (and steps-on-patch) exceed the
  maximum over A/C/D and B's initial baseline, in ≥2/3 seeds.
- **L5 Reproducibility:** L2–L4 hold in ≥2/3 independent seeds with no seed where B is below all
  controls.

**Strong preliminary positive** additionally requires all of L2–L4 in **3/3** seeds and a
distinguishable policy shift (B eval action distribution TV-distance ≥ 0.10 from its own initial
distribution).

Labels if not met: **PARTIAL/AMBIGUOUS** (L1 but not exploitation), **NO EVIDENCE** (B below
random discovery), **INCONCLUSIVE** (any run failed/skipped or controls invalid). No criterion may
be relaxed after seeing results; any post-hoc variant is a new pre-registered experiment.

---

## 6. Execution protocol (when authorized)

1. Re-verify frozen hashes and CPU/memory.
2. Run the single arm-B benchmark; apply the ≤560 s projection gate; abort if it fails.
3. Launch 11 remaining runs (4 workers); atomic per-run writes.
4. Classify every run completed/failed/skipped; if any not completed → gate = INCONCLUSIVE.
5. Apply `STAGE2B_B_PREREGISTRATION.md` verbatim; write the bounded report with per-seed,
   per-start, and aggregate results. Treat a 2/3 pass as provisional; any failed/skipped run or
   invalid control → INCONCLUSIVE.

## 7. Explicitly out of scope

No coefficient/hyperparameter changes; no frozen-source edits; no Git; no Stage 2b-C
generalisation or Stage 3 Minecraft work; no claim of general UTD utility. A pass here is a
preliminary screen, not proof.
