# Stage 2b-D — TARGETED DESIGN AUDIT

**Scope:** bounded to `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`. Read-only with respect
to the frozen sources and to every archived Stage 0–2b-C artifact. This audit *measures*; it trains
nothing against the spatial task and changes no coefficient, hyperparameter, threshold, or seed.

**Companion:** `STAGE2B_D_PREREGISTRATION.md` (the redesigned two-gate experiment).

**Method / provenance**
- Measurement script: [stage2b_d_audit.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_d_audit.py); raw output
  [stage2b_d_audit.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_d_audit.json) (wall 50.8 s).
- Frozen sources imported unmodified via `stage2b_b_ppo`; snapshot hash **`5889ebc7e3ee20b5`**
  (the Stage 1b/2b farmer snapshot at (16,16) — identical construction to Stage 2b-B/C).
- Observation layout verified against [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py): five 6-field blocks
  `[self, N, S, W, E]` each `[A, M, D, B, S, res]`, then 2 normalised-position values.
- Evidence classes used: **LIVE OBSERVED** (measured here), **CODE-CONFIRMED** (read from frozen
  source), **INHERITED** (from the Stage 2b-C record).

This audit exists because Stage 2b-C (F7) is a bounded negative, and the two questions that decide
whether it is *informative* are: (1) does the tested configuration cleanly isolate the intended
mechanism, and (2) was the learning system given a fair chance. Both are answered below, and both
answers feed the redesign.

---

## Part 1 — Observation pipeline (feature map per arm)

**LIVE OBSERVED.** Observed self-block (fields `[A,M,D,B,S,res]`) and feature presence at start
`(16,10)`, per arm:

| Arm | condition | substrate fields present | position present |
|---|---|---|---|
| A | resource_only | `res` only (A,M,D,B,S all zeroed, self + 4 neighbours) | **yes** |
| B | full | all of A,M,D,B,S + res | **yes** |
| C | sham | A,M,D,B,S (joint cell-permutation), res unpermuted | **yes** |
| D | m_ablation | A,D,B,S + res (M zeroed in every block) | **yes** |

**Finding 1.1 (positional shortcut) — CONFIRMED.**
The normalised absolute position vector (indices 30–31) is present in **every** arm, including
`resource_only` and `m_ablation`. Masking removes substrate information but never removes position.
Combined with an unchanged patch centre `(16,16)` and fixed cardinal eval starts, position alone can
identify the target. Any B-vs-control difference would therefore be *compatible with* a positional
route, and the experiment could not cleanly attribute behaviour to memory.
(Source: [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py) `_block` / `_obs_single`; measurement in Part 1 of the JSON.)

**Finding 1.2.** Masking is applied to all five blocks (self + four neighbours) consistently, and
the sham permutes the five fields jointly with marginals preserved while leaving `res` and position
unpermuted. The observation plumbing is correct; the defect is *what it leaves in* (position), not
*how it masks*.

---

## Part 2 — Memory detectability (the information-access problem)

**LIVE OBSERVED** on snapshot `5889ebc7e3ee20b5`.

Radial memory along the `+x` ray from the patch centre:

| Manhattan d | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| `M` | 0.302 | **0.381** | 0.0438 | 0.00301 | 5.2e-05 | 5.3e-07 |

- `max M` in the whole field = **0.381**; `M` at centre = **0.302**; recovery-eligibility threshold
  `M_rec = 0.1`.
- Recovery-eligible cells (`A < 0.01 ∧ M > 0.1`) = **5** (the centre plus the four patch cells).
- Observation is strictly local (self + 4 von-Neumann neighbours ⇒ **Chebyshev radius 1**).
- **Observable-signal footprint:** 13 cells carry an eligible memory reading; **max Manhattan = 2,
  max Chebyshev = 2**. The start-ring probe shows the signal is observable at Manhattan d = 0,1,2 and
  **invisible from d = 3 outward** (⇒ `signal_horizon_manhattan = 3`).

**Finding 2.1 (information-access problem) — CONFIRMED.**
The registered Stage 2b-C/eval starts are at **D = 6** (from the compass ring of radius 6). That is
**outside** the 2–3-cell observability horizon. From the start the agent's observation contains **no**
memory cue; the cue only appears once the agent is already effectively on the patch. Memory cannot be
used to *find* the patch if it is unobservable until the patch is found. This is an
*information-access* limitation, not merely an optimisation difficulty.

**Finding 2.2.** The signal decays ~5× per cell (0.381 → 0.0438 → 0.003). Any redesign that relies on
the memory signal must place starts inside a distance where the signal is both (a) present in a
neighbour block and (b) distinguishable from the numerical floor.

---

## Part 3 — PPO training pipeline

**CODE-CONFIRMED** (static) + **LIVE OBSERVED** (runtime):

| Property | Value |
|---|---|
| Training episodes | 16 |
| Steps/episode | 800 |
| PPO updates per episode | **1** (`policy.update(buf, epochs=4, mini_batch_size=128)`) |
| Minibatches/epoch | ⌊800/128⌋ = 6 |
| Gradient updates/episode | 6 × 4 = **24** |
| Gradient updates total (16 eps) | **384** |
| Transitions dropped each epoch | **32 / 800** (indices 768–799 never sampled) |
| Evaluation policy | **greedy `argmax` only — no sampled-policy evaluation** |
| Actor init | Xavier-uniform, zero bias; matched across arms per seed |

**Finding 3.1 (budget).** The learned-agent test exercised **384 gradient updates total**. For a
sparse-reward spatial search (reward fires only on 5 eligible cells out of 1024, reached by
navigation), this budget was **not demonstrated to be sufficient** (this is the F7 qualification
added to the ledger).

**Finding 3.2 (policy not collapsed).** Reported training entropy ≈1.3–1.5 against the **1.609**
maximum (ln 5). A repeatedly-selected greedy action is therefore consistent with `argmax` over a
near-uniform distribution, **not** a confidently collapsed policy.

**Finding 3.3 (evaluation gap).** Evaluation is greedy-only. At high entropy, greedy reporting alone
can make an exploratory policy look like a constant-action policy. Sampled-policy evaluation and
per-episode action-entropy are required to separate these.

**Finding 3.4 (replay determinism) — LIVE OBSERVED, PASS.** Two independent reconstructions of the
same snapshot + start + 200-action sequence produced the **identical** state hash
(`9243078994d4ac7f`). The accelerated replay is deterministic.

**Finding 3.5 (implementation learnability) — LIVE OBSERVED, PASS.** The **unmodified** `PPOAgent`
learned a 5-context bandit (context → distinct best action of 5): greedy accuracy
**0.20 → 0.80 → 1.00** by round 0/4/9 and held 1.00 to round 80. The PPO implementation *can* learn a
simple contextual mapping.

**Verdict (Part 3).** The negative Stage 2b-C result is **not** explained by a broken PPO
implementation (3.4, 3.5). It is consistent with an under-powered budget (3.1), a policy that
remained near-uniform (3.2), and an evaluation that cannot see exploration (3.3).

---

## Part 4 — Randomized-location opportunity window

**LIVE OBSERVED.** Blind random-walk discovery and recovery vs start distance (fixed-centre
snapshot; 200 reps; 800 steps):

| Manhattan start distance d | 2 | 4 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|---|
| blind discovery rate | 0.79 | 0.60 | 0.51 | 0.46 | 0.40 | 0.36 |
| blind recovery (mean) | 0.727 | 0.518 | 0.377 | 0.308 | 0.232 | 0.227 |

**Finding 4.1.** A blind walker discovers the patch with probability 0.51 at the registered D=6 and
only 0.36 at D=12. Discovery degrades smoothly with distance; there is no cliff, but opportunity
shrinks substantially by D≥10.

**Finding 4.2 (design implication).** For the randomized-patch Gate-2 task, a start distribution
must be chosen so that (i) the agent has a realistic chance to *encounter* the signal (Part 4), and
(ii) once nearby, memory is *informative* (Part 2). The narrow window where both hold motivates the
**balanced, calibrated start distribution** specified in the preregistration.

---

## Synthesis → redesign requirements

1. **Remove the positional shortcut.** Randomize the patch location across episodes so position
   cannot identify the target, while *retaining* position as a navigation aid (removing it entirely
   adds a navigation confound). [Parts 1, 4]
2. **Guarantee an information-gathering opportunity.** Calibrate the start distribution to the
   measured signal horizon so a memory-bearing encounter is realistically reachable. [Parts 2, 4]
3. **Test learnability before attribution.** Run a fixed-location, position-visible *learnability
   control* first (Gate 1); only if it passes, change to randomized location and test
   memory-attribution (Gate 2). [Part 3]
4. **Make the budget adequate and visible.** Use a longer budget with **intermediate learning-curve
   checkpoints**, and report **sampled and greedy** evaluation plus action entropy. [Part 3]
5. **Keep controls.** B must beat A, C, *and* D under matched conditions, and generalize to unseen
   patch locations/starts. [inherited]

These requirements are fixed as the two-gate design in
[STAGE2B_D_PREREGISTRATION.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/STAGE2B_D_PREREGISTRATION.md).

**Bounded interpretation.** Everything here is measured on the single frozen snapshot and the frozen
harness. It establishes *design* facts (shortcut present, horizon 2–3, PPO fine, opportunity map),
not any claim about learned substrate use. No frozen source was modified.
