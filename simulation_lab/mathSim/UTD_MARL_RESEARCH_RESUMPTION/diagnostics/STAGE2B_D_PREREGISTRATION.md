# Stage 2b-D — PREREGISTRATION: Two-Gate Learned Substrate Use

**Written BEFORE any Stage 2b-D training. No post-hoc relaxation permitted.**
Companion to [STAGE2B_D_DESIGN_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/STAGE2B_D_DESIGN_AUDIT.md). This file fixes the experimental
question, the two gates, the budget, the controls, the statistical decision rules, and the runtime
gate. It **replaces** the Stage 2b-B/C L1–L5 rules for this task (those were appropriate to the
fixed-location configuration and are not carried over unexamined).

---

## 0. Provenance and immutability

- Frozen sources (`java_faithful_substrate.py` `52bacdac…`, `faithful_marl_env.py` `e06d3878…`),
  reward coefficients, action/observation contracts (32-dim obs; `Discrete` actions; training head
  = 5 actions `{REST, N, S, E, W}`, HARVEST structurally disabled), and the PPO architecture are
  **not modified**. No coefficient, hyperparameter, threshold, or seed of the *reference*
  configuration is tuned.
- Stage 2b-B (`stage2b_b_runs/`) and Stage 2b-C (`stage2b_c_runs/`) archives remain untouched and
  are **never merged** with Stage 2b-D.
- No Git operations. All persistence is atomic (temp + `os.replace`); per-run and periodic
  checkpoints are mandatory.
- Budget-sufficiency is treated as an **object to be established**, not assumed (this is the F7
  lesson): the tested 16-episode budget was not demonstrated sufficient.

## 1. Objective and primary question

**Primary question:** *Does access to genuine spatially-organised memory improve learned task
performance, relative to matched controls, once position is prevented from independently
identifying the target?* The answer must be established **conditionally on first establishing that
the learning system can solve the (easier) task at all.**

This is deliberately split into two **sequential** gates. Passing Gate 1 does **not** establish
Gate 2; it only licenses running it.

| Gate | Question | Configuration |
|---|---|---|
| **Gate 1** | Can the learning system solve the basic navigation+reward task under a validated budget? | **fixed** patch location, **position visible** |
| **Gate 2** | Can the agent exploit genuine memory rather than position / geometry / action bias? | **randomized** patch location, **position retained**, balanced starts |

## 2. Gate 1 — Learnability control (run first; blocking)

**Design.** Arm **A** (`resource_only`, position retained; no memory observable). Patch fixed at the
snapshot centre. Same reward and action structure as all arms. Trained for the **full Stage 2b-D
budget** (§4). Because the reward is computed by the environment and is identical across arms, arm A
*can* collect recovery reward when it reaches the eligible cells — it simply cannot *see* memory. If
A learns to navigate to the patch and collect recovery, the task/budget is learnable.

**Gate 1 success (all must hold):**
- **G1-a** A's **sampled-policy** eval recovery exceeds its **initial-policy** baseline and the
  **random-policy** baseline, in **≥ 4/5 seeds**.
- **G1-b** A's sampled-policy **discovery rate** ≥ the calibrated blind-opportunity value for the
  chosen start distance (Stage 2b-D-A, §3), in **≥ 4/5 seeds**.
- **G1-c** The learning curve shows improvement: mean recovery at the **final checkpoint ≥ the 16-
  episode checkpoint** (paired, same sign in ≥ 4/5 seeds).

**Gate 1 decision.**
- **PASS** → proceed to Gate 2.
- **FAIL** → **STOP.** Report "task/budget not demonstrated learnable"; do **not** run Gate 2 and do
  **not** interpret any memory-attribution result. A failure here is a statement about the
  *environment/budget*, not about substrate memory.

## 3. Gate 2 — Memory attribution (run only if Gate 1 PASSES)

**Design (fixed after Gate 1, before any Gate-2 training).**
- **Patch location randomized per episode** (see calibration below). The whole farmer+patch snapshot
  is translated to the drawn centre; the farmer occupies the randomised centre cell.
- **Position retained** in every arm (needed for navigation; removing it adds a navigation confound).
- **Arms:** **A** `resource_only`; **B** `full`; **C** spatially-permuted sham (joint cell
  permutation of the five fields A,M,D,B,S; `res` and position unpermuted); **D** `m_ablation`.
- **Starting positions:** **balanced and calibrated** (below).
- **Seeds:** **5** independent training seeds (arms paired within seed).

**Calibration — Stage 2b-D-A (precondition, not part of Gate 2 training).**
- Measure the observation signal horizon and the blind-walk discovery window (the Stage 2b-D design
  audit gives: `signal_horizon_manhattan = 3`; blind discovery 0.79/0.60/0.51/0.46 at d = 2/4/6/8).
- Fix the **start-distance band** so that (i) starts lie where a memory-bearing encounter is
  realistically reachable within the horizon `H`, and (ii) the patch cannot be predicted from the
  start coordinates. Target: calibrated blind discovery ≈ **0.5–0.6** at the chosen `H`.
- Fix `H` (steps/episode) and the episode count from the measured full-training throughput (§5), not
  from replay speed.
- **The chosen centre set, start band, and `H` are frozen before Gate-2 training begins.**

> **Precondition VALIDATED (Stage 2b-D-A, `stage2b_d_randomized_opportunity.json`, base snapshot
> `5889ebc7e3ee20b5`).** Translating the localised patch window to five centres
> `{(16,16),(12,13),(20,14),(13,20),(19,19)}` is detectability- and opportunity-preserving:
> the observation signal footprint is **centre-invariant** (`max_manhattan = 2`, `13` cells at every
> centre, identical to the fixed-centre audit), and blind-walk discovery is **centre-invariant**
> (mean ± std over centres: d=2 → `0.801 ± 0.010`, d=4 → `0.605 ± 0.018`, d=6 → `0.529 ± 0.035`),
> matching the fixed-centre audit values (0.79/0.60/0.51) within sampling noise. Randomized location
> therefore carries the same information-access geometry as the fixed-location task; the
> `d = 4` band (blind ≈ 0.6) is the calibrated starting-position band.

**Evaluation (both required).**
- **Sampled-policy** and **greedy-policy** evaluation on **held-out** patch locations/starts (not in
  the training set) — sampled is primary; greedy is reported alongside and must never replace it.
- Report per arm: **recovery captured**, **discovery probability**, **steps on recovery-eligible
  cells**, **action distribution**, **action entropy**.

**Primary estimator (pre-registered).** Per-seed paired difference in **sampled-policy eval
recovery**: `Δ_X = recovery(B) − recovery(X)` for **X ∈ {A, C, D}**. Primary family = the three
paired comparisons `{B−A, B−C, B−D}`; **Holm–Bonferroni** correction at α = 0.05 over this family.
Test = paired sign-flip permutation over the 5 seeds. A one-sided **sampled-policy** improvement of
B is the hypothesis; greedy is secondary and not eligible for the primary claim.

**Information attribution is the decisiveness condition.** `B > A` alone is **insufficient**: B must
exceed **all three** controls (A, C, D) under matched conditions.

**Evidence tiers (declared before execution — do not collapse into a single label):**
- **Tier 1 — Preliminary directional evidence:** aggregate `Δ_X > 0` for all X, but not consistent
  per-seed.
- **Tier 2 — Consistent paired improvement:** for **each** X, `Δ_X > 0` in **≥ 4/5 seeds** and the
  pairwise median has the same sign.
- **Tier 3 — Strong:** Tier 2 **and** all three `Δ_X` remain significant after Holm–Bonferroni
  **and** B's advantage **generalizes** to held-out centres/starts (Tier-2 pattern reproduced on the
  hold-out evaluation set).
- **NO EVIDENCE:** no `Δ_X` reliably positive. **INCONCLUSIVE:** any run failed/skipped, any control
  invalid, or the Gate-2 opportunity precondition not reproduced.

**Generalization.** A trained policy is evaluated on patch locations and start configurations **not
encountered during training**. Memorising a finite set of coordinates must not be mistaken for
reading the substrate.

## 4. Budget

- **Episodes/run:** **≥ 500** (with learning-curve checkpoints at **16 / 64 / 128 / 256 / 500**).
- **Steps/episode (`H`):** fixed by Stage 2b-D-A calibration, floor **500**.
- **Seeds:** **5** (arms paired within seed).
- **Arms:** A, B, C, D (Gate 2); A only (Gate 1).
- **Checkpointing:** periodic; atomic writes; a valid completed run artifact is never overwritten.

The 500-episode floor is a **minimum, not a guarantee of sufficiency**; §5's runtime gate and the
learning curves determine whether the executed budget actually supports a Tier-2/Tier-3 claim.

## 5. Runtime gate (timing only — fixes the schedule, never the science)

- Benchmark the **actual full training workload** (one arm-A Gate-1 run, and one arm-B Gate-2 run),
  measuring wall time per training step for the complete loop.
- The worker count and the run schedule are set so the campaign fits the session ceiling; if it
  cannot, the **episode count is not silently reduced** — the campaign is either scheduled across
  pre-declared blocks or reported as budget-limited (INCONCLUSIVE for the top tier).
- **No L1–L5-style rule is carried over**: the decision rules are those in §3.
- Replay/determinism speed is **not** a proxy for training speed and must not be used to project the
  schedule.

## 6. Reporting requirements (fixed)

Results reported at four levels — **per seed, per checkpoint, per start, and aggregate** — for every
arm, for **both** sampled and greedy evaluation:
- **Per seed:** recovery, discovery, eligible steps, action distribution, action entropy, policy-shift
  (TV distance from init), and paired `Δ_X`.
- **Per checkpoint:** recovery/success at 16/64/128/256/500 episodes (learning curve).
- **Per start / per held-out centre:** reported alongside, never replaced by, the aggregate.
- **Aggregate:** means over eval episodes/seeds with the Gate-2 tier verdict and the Holm–Bonferroni
  family result.
- **Gate 1** results are reported in full and **before** Gate 2, regardless of outcome.

Explicitly required interpretation distinctions: **observed measurement** vs **implementation fact**
vs **interpretation**; `LIVE OBSERVED` / `CODE-CONFIRMED` / `INHERITED` tags on quantitative claims.

## 7. Controls (must pass; reported explicitly)

- Initial physical state identical across arms at every episode start (hash); actor-init hash
  identical across arms within a seed.
- Independent processes (single-threaded workers); per-episode action RNG; recorded seeds.
- Harvesting structurally disabled ⇒ substrate is action-invariant; divergence across arms is
  expected to be exactly **0** for activation/memory/resource (this isolates the observation channel
  and is not a failure). Any nonzero divergence is investigated, not ignored.
- Sham marginals preserved exactly; sham spatial-disruption gate evaluated under the pre-registered
  `D_f` criterion before examining sham-arm outcomes.
- A failed/skipped run or an invalid control ⇒ **INCONCLUSIVE**, regardless of apparent outcome.

## 8. Interpretation boundary

A Tier-2/3 Gate-2 result would establish learned exploitation of spatially-organised memory **in this
frozen substrate, under this configuration and budget, at these held-out locations** — i.e. that the
agent uses genuine memory information beyond position/geometry/action bias. It would **not** establish
general UTD utility, real-world or multi-agent claims, or that memory is the *only* possible solution.
A negative/partial result is bounded to this configuration and budget and must not be generalised to
"PPO cannot learn this" without the Gate-1 and budget-sufficiency context.

## 9. Out of scope

No coefficient/hyperparameter tuning of the reference configuration; no frozen-source edits; no Git;
no merging with Stage 2b-B/C; no Minecraft/in-game path (out of scope by the Rev 2 ledger boundary).
Any change to §1–§7 after execution constitutes a new experiment and must be pre-registered
separately.

---

## 10. AMENDMENT — Rev 4 (2026-12-10): Gate-2 under-specified parameters

**Status:** SIGNED OFF (2026-12-10) — decision points D1/D2/D3 resolved; see §10.11. Gate-2
implementation may proceed. No Gate-2 training has been run yet under this amendment.

**Trigger.** The mandatory pre-execution audit (Gate-2 mandate §1) found that §3–§4 above reference
several Gate-2 design parameters that are **not specified anywhere in the authoritative text**, and
one registered statistical requirement that the registered seed count **cannot satisfy**. This
amendment fixes only those items.

**Scope.** §10 does **not** alter §1–§9, the Gate-1 result, or the Stage 2b-B/C archives. It does not
change any substrate equation or coefficient, memory formation/decay, harvesting mechanics, reward,
the 32-dim observation contract, the 5-action training head, the PPO architecture/hyperparameters,
the arm definitions A/B/C/D, the ≥500-episode floor, or the primary/secondary evaluation endpoints.

### 10.1 Audit findings this amendment resolves

- **A1 — No Gate-2 training runner.** The only checkpointed trainer (`stage2b_d_ckpt_harness.py`)
  drives the fixed-centre `stage2b_b_ppo.run_episode`, whose `restore_episode` hard-codes
  `FARMER = CENTER` and whose discovery test uses fixed `ARM_CELLS` at (16,16). Randomized-centre
  training exists only as a timing prototype in `stage2b_d_runtime_gate.py`. A Gate-2 runner must be
  written.
- **A2 — Checkpoint cannot represent a randomized centre.** `stage2b_d_ckpt.snapshot` stores
  `env_state = {arm, episode_index}` only; there is no centre field and no centre RNG. Resolved by
  §10.9 (deterministic geometry), which needs no schema change.
- **A3 — Referenced-but-unregistered design parameters.** The per-episode centre draw rule, the
  cross-arm centre coupling (required by the §7 "initial state identical across arms at every episode
  start" control), the 5 seed identities, the exact balanced start set, and the training/held-out
  split are all absent from the authoritative text. Fixed by §10.4–§10.8.
- **A4 — Underpowered registered design.** With the registered 5 seeds the minimum attainable
  one-sided sign-flip p-value is `2⁻⁵ = 0.03125`; Holm–Bonferroni over the 3-comparison family gives
  a smallest corrected p of `3 × 0.03125 = 0.09375 > α = 0.05`. **Tier 3 is therefore unreachable at
  n = 5 regardless of effect size.** Fixed by §10.7/§10.10 (decision point D1).

### 10.2 Frozen patch-centre set (from the validated precondition Stage 2b-D-A)

```
CENTRES = [(16,16), (12,13), (20,14), (13,20), (19,19)]      # all ≥ 7 cells from every border
R_WINDOW = 7                                                 # half-width of the translated window
```

Validated centre-invariant in `stage2b_d_randomized_opportunity.json` (base snapshot `5889ebc7e3ee20b5`):
signal footprint `max_manhattan = 2` (13 cells) at every centre; blind discovery `d=4 → 0.605 ± 0.018`.
A randomized centre is realised by translating the localized snapshot window (`R_WINDOW = 7`) from the
base centre (16,16) to the drawn centre; the farm agent (agent 0) occupies the drawn centre.

### 10.3 Per-episode geometry (offset) sets

```
D4_EVEN = [(4,0),(0,4),(-4,0),(0,-4),(2,2),(2,-2),(-2,2),(-2,-2)]   # TRAINING; Manhattan 4
D4_ODD  = [(3,1),(1,3),(-1,3),(-3,1),(-3,-1),(-1,-3),(1,-3),(3,-1)] # HELD-OUT starts; Manhattan 4
```

Start (agent 1) = `clamp(centre + offset, 0, 31)` per axis. Training uses only `D4_EVEN`; `D4_ODD`
is reserved for the primary evaluation set (§10.8) and is never used in training.

### 10.4 Train / held-out centre split  (D2 resolved: **4 / 1**)

- **Training centres** `T = [(16,16),(12,13),(20,14),(13,20)]` (4 of the 5 validated centres).
- **Held-out centre** `HO = (19,19)` (1 of the 5; never used in training).

All five centres are centre-invariant (Stage 2b-D-A), so holding out a centre is a clean test of
whether the policy relies on absolute patch coordinates.

### 10.5 Per-episode centre+start schedule (balanced, arm-coupled, resumable)

Define the **training pool** `G = T × D4_EVEN` (`|G| = |T|·8 = 32`). For seed `s` and pool-block index
`b ≥ 0`, the block order is `perm_b = numpy.random.default_rng([CENTRE_BASE, s, b]).permutation(|G|)`,
with the new constant

```
CENTRE_BASE = 700000        # distinct from ACTION_BASE=200000, SHAM_BASE=300000,
                            # NP_BASE=500000, EVAL_BASE=600000, POLICY_INIT_BASE=100000
```

The flattened schedule is `G[perm_0] ‖ G[perm_1] ‖ …`; training episode `e` (global 0-based) uses
`G[perm_{e // |G|}[e mod |G|]]`. Properties: exactly balanced per block (each geometry appears once
per `|G|` episodes), randomized order, and a **pure deterministic function of `(seed, e)`** —
hence reconstructible on resume (§10.9) and identical across arms (§10.6).

### 10.6 Cross-arm coupling (satisfies §7 controls)

The geometry depends only on `(seed, e)`, **not on the arm**. For every `(seed, e)` all four arms
A/B/C/D start from the **identical** centre and start cell, so the §7 requirement "initial physical
state identical across arms at every episode start" holds by construction and is hash-verified per
episode.

### 10.7 Registered seeds  (D1 resolved: **n = 6**)

- **`SEEDS = [0, 1, 2, 3, 4, 5]` (n = 6)** — the minimum n for which the preregistered Tier-3
  requirement is attainable (smallest Holm-corrected p = `3·2⁻⁶ = 0.046875 ≤ 0.05`). At n = 5 Tier 3
  is a priori unreachable (§10.10). Adding the sixth seed does **not** reduce the episode budget; it
  increases the campaign to 4 × 6 = 24 runs.

Tier-2/Tier-3 per-seed consistency thresholds read **5 of 6** seeds (the "(n−1)-of-n" generalisation
of the registered "4/5").

### 10.8 Evaluation protocol — two-tier held-out  (D3 resolved: **two-tier**)

**Tier A — primary evaluation set** `E_prim = T × D4_ODD` = 4 training centres × 8 unseen (odd)
starts = **32 geometries**: *seen patch locations, unseen start configurations at the calibrated
d = 4 band*. This is the endpoint for the primary estimator `Δ_X` (Tiers 1–2).

**Tier B — generalization evaluation set** `E_gen = HO × D4_EVEN` = 1 held-out centre × 8 starts =
**8 geometries**: *fully unseen patch location* at the trained band. Endpoint for Tier-3 only.

- **Sampled-policy** = primary (torch seeded `EVAL_BASE + 10_000·seed + ep_key`, inside the existing
  `_rng_guard()`); **greedy-policy** = secondary. Both run on `E_prim` and `E_gen`.
- **Discovery** is measured on the **centre-relative** patch cells
  `P(centre) = {(cx,cy−1),(cx,cy+1),(cx−1,cy),(cx+1,cy)}` (as in Stage 2b-D-A), not the fixed
  `ARM_CELLS`.
- **Per-geometry and aggregate** reporting (never aggregate-only): recovery, discovery rate, eligible
  steps, occupancy ratio, action distribution, action entropy, policy-shift TV (vs init).
- **Learning-curve checkpoints** at 16/64/128/256/500 episodes on `E_prim` (sampled + greedy); the
  final checkpoint is additionally evaluated on `E_gen`.
- **Tier-3 generalization rule:** in addition to Tier 2 on `E_prim`, the Tier-2 pattern must be
  **reproduced on `E_gen`** — i.e. `Δ_X(E_gen) > 0` in ≥ 5/6 seeds for **each** X ∈ {A, C, D}, so
  B's advantage is not specific to the training patch locations.

### 10.9 Checkpoint / resume representation (resolves A2)

Because the geometry is a pure function of `(seed, e)` (§10.5), no new checkpoint state is required:
`e` for the next episode is the already-stored `progress.episodes_done`, and the arm identity is
already stored. The sham arm's cross-episode counter `_episode_index` is already checkpointed. The
existing schema `stage2b_d-ckpt-1` therefore remains sufficient; the Gate-2 runner must reconstruct
the geometry from `(seed, episodes_done)` instead of the hard-coded centre. Resume remains
episode-boundary-only, with the same config-fingerprint and snapshot-hash verification.

### 10.10 Statistical procedure (unchanged) + power fix

Procedure is exactly as §3: paired sign-flip permutation over the seeds, family `{B−A, B−C, B−D}`,
Holm–Bonferroni at α = 0.05, one-sided sampled-policy recovery. The only change is n (D1):

| n | min one-sided p | min Holm-corrected p | Tier-3 attainable |
|---|---|---|---|
| 5 | 0.03125 | 0.09375 | **no** |
| 6 | 0.015625 | 0.046875 | **yes** |

### 10.11 Decision points — RESOLVED (sign-off recorded 2026-12-10)

- **D1 — seed count:** **n = 6**, `SEEDS = [0,1,2,3,4,5]` (Tier 3 attainable: `3·2⁻⁶ = 0.046875 ≤ 0.05`).
- **D2 — train/hold-out split:** **4 train / 1 hold-out** (§10.4).
- **D3 — held-out evaluation:** **two-tier** (§10.8) — primary on training centres × unseen starts
  (`E_prim`); Tier-3 generalization on the unseen patch location (`E_gen`).

Resulting campaign size: **4 arms × 6 seeds = 24 runs × 500 episodes = 12,000 episodes** (one worker,
sequential, block-scheduled with validated checkpoint/resume). Episode budget unchanged.

### 10.12 Non-changes (explicit)

Substrate equations/coefficients, memory formation/decay, harvesting mechanics, reward, 32-dim
observation contract, 5-action head, PPO architecture/hyperparameters, arms A/B/C/D, the ≥500-episode
floor, the primary estimator `Δ_X`, the sign-flip + Holm–Bonferroni procedure, and the evidence tiers
are **unchanged**. Gate-1 results, `stage2b_d_gate1_runs/`, and Stage 2b-B/C archives are untouched.

Any change to this amendment after Gate-2 training begins constitutes a new experiment.
