# Memory-Dormancy Contradiction — Resolution Report

**Scope:** Stage C calibration, `UTD_MARL_RESEARCH_RESUMPTION`
**Status:** READ-ONLY diagnostic. No frozen file, Stage B integration, Stage C spec, checkpoint, or calibration record was modified.
**Date:** 2026-12-09

---

## 1. Verdict (one paragraph)

The contradiction is **fully resolved, and there is no implementation defect**. The memory field is exactly `0.0` at every visited and every whole-grid cell during *evaluation* — because activation (peaking at `0.022`, but only at ≈3 cells) never stays above the `0.012` formation threshold for the required `10 s` qualification (max sustained = `4.75 s`). Consequently `B_full` and `M_ablation` observations are **byte-identical at evaluation**. Yet memory *does* form transiently during **training** (first at episode 6, peak `M ≈ 0.003`), entering `B_full`'s observation. Because the two arms are seeded identically and start from identical weights, that first training-time observation difference makes the PPO gradients — and therefore the learned weights — diverge at exactly episode 6. The final `B` vs `M` behavioural difference is thus a **training-time perturbation by a sub-threshold memory signal**, not evidence that memory is a functional, reward-relevant channel at evaluation.

---

## 2. The paradox, and why it mattered

If `M(x,y,t) = 0 ∀ x,y,t`, then `B` and `M` observations are identical, so (given arm-independent seeding) training must be bit-identical and their checkpoints could not differ. But calibration records *do* differ (`B` vs `M` T_shift `0.0181`; `||B−M||₂ = 5.80` on agent-0 parameters). The reported spatial probe then measured `M_at_harvest = M_overall = recovery_rate = 0.0000` for all 32 runs. That made the "memory is the most separable component" reading suspect.

The prompt correctly identified the requirement: **do not conclude from zero memory at visited cells; establish whether nonzero memory actually entered the observations used during training and evaluation.**

## 3. Required checks vs. what was run

| Required diagnostic (from prompt §4) | Run? | Result |
|---|---|---|
| Whole-grid maximum `M` | ✅ | Eval: `0.0`; training: `0.00296` |
| Whole-grid nonzero fraction | ✅ | Eval: `0/1024`; training: forms from ep 6 |
| Max `M` across checkpoints / time | ✅ (all-32 probe + seed-0 replay) | Eval `M≡0` all arms |
| `M` at agent cell + 4 neighbours | ✅ | Eval observed memory channel max = `0.0` |
| `B` vs `M` observation comparison | ✅ | Byte-identical during eval; diverge at ep 6 in training |
| Exact mask implementation | ✅ | Only channel index `1` zeroed; rewards invariant |
| Replay same state + fixed policy, byte compare | ✅ | Identical eval obs; weights are what differ |

New artifacts (all under `diagnostics/`):
- `memory_dormancy_diagnostic.py` → `memory_dormancy_diagnostic.json`
- `memory_training_probe.py` → `memory_training_probe_seed0.json`

---

## 4. Evidence

### PART 1 — Eval-window whole-grid replay (accelerated backend, seed 0, 2 episodes)

| Arm | grid max A | grid max M | cells A ≥ 0.012 | cells M > 0 | max memory-timer | observed M channel |
|---|---|---|---|---|---|---|
| `B_full` | 0.02212 | **0.00000000** | 3 | 0 | **4.75 s** | **0.00000000** |
| `M_ablation` | 0.02336 | **0.00000000** | 3 | 0 | 4.75 s | 0.00000000 |

Interpretation: activation briefly exceeds the `0.012` threshold at a handful of cells, but never for the `10 s` qualification window (**4.75 s < 10 s**), so the memory gate never opens. Memory is exactly zero on the whole grid and therefore in every observation. (Consistent with the all-32-run probe: `M≡0`.)

### PART 2 — Exact mask + reward invariance (same deterministic trajectory)

| Check | Result |
|---|---|
| Rewards identical full vs m_ablation | **True** |
| Rewards identical full vs resource_only | **True** |
| full vs m_ablation, memory-channel max abs diff | **0.0** |
| full vs m_ablation, all other channels max abs diff | **0.0** |
| m_ablation memory channel always zero | **True** |
| resource_only substrate all zero | **True** |
| memory indices verified | `[1, 7, 13, 19, 25]` |

Interpretation: the ablation is clean. `m_ablation` touches only the memory entry of each of the 5 observation blocks; the task/reward is identical; and on the eval trajectory the “full” memory channel is itself zero, so the two input vectors are byte-identical.

### PART 3 — Substrate capability + backend parity (sustained harvest at fixed cells, 500 steps)

| Backend | max A | max M | cells M>0 (final) | max timer | max gate | first M>0 |
|---|---|---|---|---|---|---|
| accelerated | 0.06944 | **0.17091** | 1024 / 1024 | 123.5 s | 1.000 | step 46 |
| reference | 0.06944 | **0.17091** | 1024 / 1024 | 123.5 s | 1.000 | step 46 |

Interpretation: memory formation works and is **bit-identical on both backends**. The accelerated substrate is not the cause. Memory *can* reach large values when activation is sustained; the eval policy simply never sustains it.

### PART 4 — Actual PPO training, instrumented (exact frozen `train_run`, `run_seed=0`, first 10,000 steps = 20 episodes)

| Quantity | Value |
|---|---|
| Whole-grid max memory during training | **0.00296489** |
| Max memory entry shown to an agent | **0.00280242** |
| First step observed memory > 0 | **episode 6, step 54** (global step 3054) |
| Episodes with grid memory (of 20) | **13 / 20** |
| First `B` vs `M` **observation-checksum** divergence | **episode 6** |
| First `B` vs `M` **weight** divergence | **episode 6** |
| `B` vs `M` action-stream divergence (10k steps) | none (0 / 10000) |

Interpretation — this is the decisive causal chain:

1. Memory first becomes nonzero during training at **episode 6** (peak `≈0.003`).
2. `B`'s observation checksum diverges from `M`'s at **episode 6**.
3. The actor **weights** diverge at **episode 6**.
4. Sampled actions happened to stay identical for 10k steps (a tiny logit change does not always move the sampled quantile) — but the **gradients/weights** already differ, and over the full 100,000-step run that difference compounds into the different final policies seen in calibration.

### Checkpoint and provenance checks

- Frozen `java_faithful_substrate.py` SHA-256 = `52bacdac…` ✅ (matches the frozen reference).
- Frozen `faithful_marl_env.py` SHA-256 = `e06d3878…` ✅.
- Agent-0 parameter vectors: `B==M` bitwise = **False**; `||B−M||₂ = 5.80`; `||B−S||₂ = 9.64`.

---

## 5. Why `B` and `M` differ even though eval memory is zero

The resolution hinges on the **training / evaluation separation**:

- **Training (100k steps):** memory forms transiently (ep 6 onward, `M≈0.003`). `B_full` observes it; `M_ablation` does not. Identical seeding + identical initial weights means this is the *only* thing that can make them diverge — and they do, at exactly episode 6.
- **Evaluation:** the final policies never sustain activation ≥ 0.012 for 10 s, so `M ≡ 0`. `B` and `M` observations are now byte-identical, and the residual behavioural difference is entirely carried by their **differently-learned weights**.

So the memory-ablation effect is real *as a training-time perturbation*, but it is **not** an evaluation-time use of memory.

## 6. Scientific consequence for the Stage C memory result

Map to the prompt's three outcomes:

- **Outcome 1 (memory zero everywhere):** ✗ — memory forms during training.
- **Outcome 2 (memory exists, agents never encounter it):** partially true — true for *evaluation*.
- **Outcome 3 (memory enters observations, mechanism testable):** ✓ during training, but only at a **microscopic, sub-threshold level** (`≈0.003`, i.e. ~30× below `sStableMemoryMin = 0.03` and ~33× below the recovery gate `M > 0.1`). `recovery_rate = 0` for every arm confirms memory never contributed reward.

Therefore:

- The claim **"memory is the most behaviourally separable component"** is **not supported as a mechanistic result**. What is supported is weaker: *a tiny transient memory signal in early training is sufficient to perturb the learned policy through gradient sensitivity.*
- This is fully consistent with **winner's-curse / chaotic-divergence** concerns: a sub-threshold input acts as an infinitesimal seed, not a used channel.
- The `B` vs `M` return difference (`+79.5`) and T_shift (`0.0181`) remain **descriptive** and should not be attributed to memory *function*.

## 7. What this changes about the “spatial stigmergy probe”

The eval-side probe is now correctly interpretable: **any** `B` vs `M` difference it measures at evaluation is a *policy/weights* difference, not an eval-time memory-use difference (since eval `B` and `M` inputs are byte-identical). It remains worth running for spatial organisation of behaviour, but it **cannot** establish that memory is used. To test memory *function* you would need the eval regime to reach memory-relevant levels — the current task never does (`recovery_rate = 0` across all arms).

## 8. Recommended next step (concrete)

The bottleneck is **not** statistical power on the memory arm; it is that **memory is reward-inert in the tested regime** (never exceeds `0.1` in eval). Before spending the ~29-seed/116-run calibration:

1. **Do not treat the memory-ablation result as a functional finding.** Re-label it as a training-time sensitivity to a sub-threshold signal.
2. If memory function is the scientific target, choose a task/initialisation/policy regime where memory reaches `≥ 0.1` *during evaluation* (so the recovery term is actually exercised), and confirm `recovery_rate > 0`. Otherwise the memory channel stays inert by construction and no amount of seeds will show usable memory.
3. Keep the spatial probe (inference-only) for the spatial-organisation question, with the caveat in §7.
4. The 0.05 threshold should not be chased; the current result already answers the design question — the substrate/memory is not being exploited, and that is a task/regime issue, not a power issue.

---

## 9. Reproduction

```bash
cd simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics
python3 memory_dormancy_diagnostic.py                 # parts 1-3 (~80 s)
BUDGET_STEPS=10000 RUN_SEED=0 python3 memory_training_probe.py   # part 4 (~145 s)
```

All outputs are JSON next to the scripts. The frozen reference, Stage B integration, Stage C specification and all calibration artifacts are untouched.
